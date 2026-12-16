"""Rating regression: 3 models + baseline, CV-based selection, test evaluation, artifacts."""
from __future__ import annotations

import time

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_validate, train_test_split

from .config import FIG_DIR, METRICS_DIR, MODELS_DIR, RANDOM_STATE, TEST_SIZE
from .evaluation import (plot_actual_vs_pred, plot_importance, plot_model_comparison, plot_residual_by_actual,
                         regression_metrics, save_json)
from .preprocessing import REG_INPUT, feature_names, make_pipeline


def candidate_models() -> dict:
    return {
        "Linear Regression (Ridge)": Ridge(alpha=5.0),
        "Random Forest": RandomForestRegressor(n_estimators=60, min_samples_leaf=25, max_features=0.3,
                                               n_jobs=-1, random_state=RANDOM_STATE),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=250, learning_rate=0.05, max_depth=3,
                                                       subsample=0.8, min_samples_leaf=20, random_state=RANDOM_STATE),
    }


def train_regression(df: pd.DataFrame, cv_folds: int = 3, verbose: bool = True) -> dict:
    """df must contain REG_INPUT columns + Rating. Split happens BEFORE any statistic is fitted."""
    train, test = train_test_split(df, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=df["Rating"])
    X_tr, y_tr, X_te, y_te = train[REG_INPUT], train["Rating"], test[REG_INPUT], test["Rating"]
    results, fitted = [], {}
    cv = KFold(cv_folds, shuffle=True, random_state=RANDOM_STATE)

    base = DummyRegressor(strategy="mean").fit(X_tr, y_tr)
    base_m = regression_metrics(y_te, base.predict(X_te))
    attr_mean = train.groupby("AttractionId")["Rating"].mean()
    attr_pred = test["AttractionId"].map(attr_mean).fillna(y_tr.mean())
    attr_m = regression_metrics(y_te, attr_pred)

    for name, est in candidate_models().items():
        t0 = time.time()
        pipe = make_pipeline("regression", est)
        cvr = cross_validate(pipe, X_tr, y_tr, cv=cv, scoring=("r2", "neg_root_mean_squared_error"))
        pipe.fit(X_tr, y_tr)
        pred = np.clip(pipe.predict(X_te), 1, 5)
        m = regression_metrics(y_te, pred)
        row = {"model": name, "cv_R2": float(cvr["test_r2"].mean()), "cv_RMSE": float(-cvr["test_neg_root_mean_squared_error"].mean()),
               **{f"test_{k}": v for k, v in m.items()}, "train_seconds": round(time.time() - t0, 1)}
        results.append(row); fitted[name] = (pipe, pred)
        if verbose:
            print(f"[regression] {name}: cv_R2={row['cv_R2']:.4f} test_R2={m['R2']:.4f} RMSE={m['RMSE']:.4f}")

    table = pd.DataFrame(results)
    best_name = table.sort_values("cv_RMSE").iloc[0]["model"]      # selection on CV (training data), not on test
    best_pipe, best_pred = fitted[best_name]

    # Diagnostics
    slug = "regression"
    plot_actual_vs_pred(y_te, best_pred, best_name, FIG_DIR / f"{slug}_actual_vs_pred.png")
    plot_residual_by_actual(y_te, best_pred, best_name, FIG_DIR / f"{slug}_residual_by_actual.png")
    plot_model_comparison(table, "test_RMSE", "Regression - test RMSE", FIG_DIR / f"{slug}_model_comparison.png", True)

    names = feature_names(best_pipe)
    est = best_pipe.named_steps["model"]
    imp = None
    if hasattr(est, "feature_importances_"):
        imp = est.feature_importances_; imp_kind = "impurity-based"
    elif hasattr(est, "coef_"):
        imp = np.abs(est.coef_); imp_kind = "absolute standardised coefficient"
    grouped = None
    if imp is not None:
        s = pd.Series(imp, index=names)
        plot_importance(names, imp, f"Feature importance ({imp_kind}) - {best_name}", FIG_DIR / f"{slug}_feature_importance.png")
        grouped = s.groupby(lambda n: n.split("__")[1].rsplit("_", 1)[0] if n.startswith("cat__") else n.split("__")[1]).sum()
        grouped = grouped.sort_values(ascending=False)
    sample = test.sample(min(4000, len(test)), random_state=RANDOM_STATE)
    perm = permutation_importance(best_pipe, sample[REG_INPUT], sample["Rating"], n_repeats=3,
                                  random_state=RANDOM_STATE, scoring="neg_root_mean_squared_error", n_jobs=1)
    perm_s = pd.Series(perm.importances_mean, index=REG_INPUT).sort_values(ascending=False)
    perm_s = perm_s.drop(index=[c for c in ["UserId"] if c in perm_s.index], errors="ignore")

    metrics = {
        "target": "Rating (1-5)", "n_train": len(train), "n_test": len(test), "cv_folds": cv_folds,
        "selection_rule": "lowest mean cross-validated RMSE on the training split",
        "best_model": best_name, "models": table.to_dict("records"),
        "baseline_global_mean": base_m, "baseline_attraction_mean": attr_m,
        "feature_importance_kind": imp_kind if imp is not None else None,
        "feature_importance_grouped": (grouped.head(15).to_dict() if grouped is not None else {}),
        "permutation_importance_rmse_increase": perm_s.head(15).to_dict(),
        "residual_mean": float(np.mean(y_te - best_pred)), "residual_std": float(np.std(y_te - best_pred)),
        "test_pred_within_1_star": float(np.mean(np.abs(y_te - best_pred) <= 1)),
    }
    save_json(metrics, METRICS_DIR / "regression_metrics.json")
    MODELS_DIR.mkdir(exist_ok=True, parents=True)
    joblib.dump(best_pipe, MODELS_DIR / "regression_pipeline.joblib", compress=3)
    return metrics
