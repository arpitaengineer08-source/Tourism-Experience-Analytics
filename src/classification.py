"""Visit-mode classification: 3 models + baseline, class-imbalance handling, CV selection, artifacts."""
from __future__ import annotations

import time

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.utils.class_weight import compute_sample_weight

from .config import FIG_DIR, METRICS_DIR, MODELS_DIR, MODE_ORDER, RANDOM_STATE, TEST_SIZE
from .evaluation import (classification_metrics, plot_confusion, plot_importance, plot_model_comparison, save_json)
from .preprocessing import CLF_INPUT, feature_names, make_pipeline


def candidate_models() -> dict:
    """Each entry: (estimator, fit-kwargs-builder). Imbalance is handled with balanced class/sample weights."""
    return {
        "Logistic Regression": (LogisticRegression(max_iter=500, class_weight="balanced"), False),
        "Random Forest": (RandomForestClassifier(n_estimators=100, min_samples_leaf=10, max_features=0.3,
                                                 class_weight="balanced_subsample", n_jobs=-1,
                                                 random_state=RANDOM_STATE), False),
        "Gradient Boosting": (GradientBoostingClassifier(n_estimators=100, max_depth=3, subsample=0.8,
                                                         random_state=RANDOM_STATE), True),
    }


def _fit(pipe, X, y, use_sw):
    if use_sw:
        pipe.fit(X, y, model__sample_weight=compute_sample_weight("balanced", y))
    else:
        pipe.fit(X, y)
    return pipe


def train_classification(df: pd.DataFrame, cv_folds: int = 3, verbose: bool = True) -> dict:
    train, test = train_test_split(df, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=df["VisitModeName"])
    X_tr, y_tr, X_te, y_te = train[CLF_INPUT], train["VisitModeName"], test[CLF_INPUT], test["VisitModeName"]
    cv = StratifiedKFold(cv_folds, shuffle=True, random_state=RANDOM_STATE)
    dist = y_tr.value_counts(normalize=True).to_dict()

    maj = DummyClassifier(strategy="most_frequent").fit(X_tr, y_tr)
    base_m = classification_metrics(y_te, maj.predict(X_te))
    strat = DummyClassifier(strategy="stratified", random_state=RANDOM_STATE).fit(X_tr, y_tr)
    strat_m = classification_metrics(y_te, strat.predict(X_te))

    results, fitted = [], {}
    for name, (est, use_sw) in candidate_models().items():
        t0 = time.time()
        cv_f1, cv_acc = [], []
        for tr_idx, va_idx in cv.split(X_tr, y_tr):
            p = _fit(make_pipeline("classification", _clone(est)), X_tr.iloc[tr_idx], y_tr.iloc[tr_idx], use_sw)
            pr = p.predict(X_tr.iloc[va_idx])
            m = classification_metrics(y_tr.iloc[va_idx], pr)
            cv_f1.append(m["F1_macro"]); cv_acc.append(m["Accuracy"])
        pipe = _fit(make_pipeline("classification", est), X_tr, y_tr, use_sw)
        pred = pipe.predict(X_te)
        m = classification_metrics(y_te, pred)
        row = {"model": name, "cv_F1_macro": float(np.mean(cv_f1)), "cv_Accuracy": float(np.mean(cv_acc)),
               **{f"test_{k}": v for k, v in m.items()}, "train_seconds": round(time.time() - t0, 1)}
        results.append(row); fitted[name] = (pipe, pred)
        if verbose:
            print(f"[classification] {name}: cv_F1={row['cv_F1_macro']:.4f} test_acc={m['Accuracy']:.4f} test_F1={m['F1_macro']:.4f}")

    table = pd.DataFrame(results)
    best_name = table.sort_values("cv_F1_macro", ascending=False).iloc[0]["model"]
    best_pipe, best_pred = fitted[best_name]

    labels = list(best_pipe.classes_)
    cm = confusion_matrix(y_te, best_pred, labels=labels)
    plot_confusion(cm, labels, f"Confusion matrix - {best_name}", FIG_DIR / "classification_confusion_matrix.png")
    plot_model_comparison(table, "test_F1_macro", "Classification - test macro F1", FIG_DIR / "classification_model_comparison.png")
    report = classification_report(y_te, best_pred, labels=labels, output_dict=True, zero_division=0)

    names = feature_names(best_pipe)
    est = best_pipe.named_steps["model"]
    imp = getattr(est, "feature_importances_", None)
    grouped = {}
    if imp is not None:
        plot_importance(names, imp, f"Feature importance - {best_name}", FIG_DIR / "classification_feature_importance.png")
        s = pd.Series(imp, index=names)
        grp = s.groupby(lambda n: n.split("__")[1].rsplit("_", 1)[0] if n.startswith("cat__") and n.split("__")[1].split("_")[0] in
                        {"UserContinent", "UserRegion", "UserCountry", "UserCity", "AttractionId", "AttractionType",
                         "AttractionDestination", "VisitSeason"} else n.split("__")[1])
        grouped = grp.sum().sort_values(ascending=False).head(15).to_dict()
    sample = test.sample(min(4000, len(test)), random_state=RANDOM_STATE)
    perm = permutation_importance(best_pipe, sample[CLF_INPUT], sample["VisitModeName"], n_repeats=3,
                                  random_state=RANDOM_STATE, scoring="f1_macro", n_jobs=1)
    perm_s = pd.Series(perm.importances_mean, index=CLF_INPUT).sort_values(ascending=False)
    perm_s = perm_s.drop(index=["UserId"], errors="ignore")

    # Ablation: value of the prior-visit history features (only 'history' columns removed)
    prior_cols = [c for c in CLF_INPUT if c.startswith("Prior")]
    has_hist = test["PriorVisits"] > 0
    acc_hist = float((best_pred[has_hist.values] == y_te[has_hist]).mean()) if has_hist.any() else None
    acc_nohist = float((best_pred[~has_hist.values] == y_te[~has_hist]).mean())

    metrics = {
        "target": "VisitMode", "classes": labels, "n_train": len(train), "n_test": len(test), "cv_folds": cv_folds,
        "train_class_distribution": dist, "imbalance_handling": "class_weight='balanced' (LR), 'balanced_subsample' (RF), balanced sample_weight (GB)",
        "selection_rule": "highest mean cross-validated macro-F1 on the training split",
        "best_model": best_name, "models": table.to_dict("records"),
        "baseline_majority_class": base_m, "baseline_stratified_random": strat_m,
        "confusion_matrix": {"labels": labels, "matrix": cm.tolist()},
        "classification_report": report,
        "feature_importance_grouped": grouped,
        "permutation_importance_f1_drop": perm_s.head(12).to_dict(),
        "accuracy_test_rows_with_prior_history": acc_hist, "accuracy_test_rows_without_prior_history": acc_nohist,
        "share_test_rows_with_prior_history": float(has_hist.mean()),
    }
    save_json(metrics, METRICS_DIR / "classification_metrics.json")
    joblib.dump(best_pipe, MODELS_DIR / "classification_pipeline.joblib", compress=3)
    return metrics


def _clone(est):
    from sklearn.base import clone
    return clone(est)
