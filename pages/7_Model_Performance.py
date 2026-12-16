from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import FIG_DIR  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
met = da.metrics()
ui.hero("Model Performance", "Honest, held-out evaluation of every model - including naive baselines")
tabs = st.tabs(["⭐ Regression", "🧳 Classification", "🎯 Recommendation"])


def img(name, caption):
    p = FIG_DIR / name
    if p.exists():
        st.image(str(p), caption=caption)


with tabs[0]:
    r = met["regression"]
    st.markdown(f"**Best model (lowest CV RMSE): {r['best_model']}** · train {r['n_train']:,} / test {r['n_test']:,} rows · selection on {r['cv_folds']}-fold CV of the training split")
    t = pd.DataFrame(r["models"])[["model", "cv_RMSE", "cv_R2", "test_MAE", "test_MSE", "test_RMSE", "test_R2"]]
    base = pd.DataFrame([{"model": "Baseline: global mean", "test_MAE": r["baseline_global_mean"]["MAE"], "test_MSE": r["baseline_global_mean"]["MSE"], "test_RMSE": r["baseline_global_mean"]["RMSE"], "test_R2": r["baseline_global_mean"]["R2"]},
                         {"model": "Baseline: attraction mean", "test_MAE": r["baseline_attraction_mean"]["MAE"], "test_MSE": r["baseline_attraction_mean"]["MSE"], "test_RMSE": r["baseline_attraction_mean"]["RMSE"], "test_R2": r["baseline_attraction_mean"]["R2"]}])
    st.dataframe(pd.concat([t, base]).round(4), hide_index=True, width="stretch")
    st.plotly_chart(ui.style_fig(px.bar(pd.concat([t, base]), x="model", y="test_RMSE", title="Test RMSE (lower is better)"), 320), width="stretch")
    c1, c2 = st.columns(2)
    with c1:
        img("regression_actual_vs_pred.png", "Actual vs predicted and residual distribution (test set)")
    with c2:
        img("regression_residual_by_actual.png", "Residuals by actual rating")
    st.markdown("**Feature importance**")
    perm = pd.Series(r["permutation_importance_rmse_increase"]).sort_values()
    st.plotly_chart(ui.style_fig(px.bar(perm, orientation="h", title="Permutation importance: increase in RMSE when the feature is shuffled"), 420), width="stretch")
    ui.note(f"Residual mean {r['residual_mean']:.3f}, sd {r['residual_std']:.3f}. Ratings are heavily skewed towards 4-5, which limits explainable variance (see the residual plot). "
            f"{r['test_pred_within_1_star']:.0%} of predictions are within 1 star.")
with tabs[1]:
    c = met["classification"]
    st.markdown(f"**Best model (highest CV macro-F1): {c['best_model']}** · train {c['n_train']:,} / test {c['n_test']:,} · imbalance handled via {c['imbalance_handling']}")
    t = pd.DataFrame(c["models"])[["model", "cv_F1_macro", "test_Accuracy", "test_Precision_macro", "test_Recall_macro", "test_F1_macro", "test_F1_weighted"]]
    b1, b2 = c["baseline_majority_class"], c["baseline_stratified_random"]
    base = pd.DataFrame([{"model": "Baseline: majority class", "test_Accuracy": b1["Accuracy"], "test_Precision_macro": b1["Precision_macro"], "test_Recall_macro": b1["Recall_macro"], "test_F1_macro": b1["F1_macro"], "test_F1_weighted": b1["F1_weighted"]},
                         {"model": "Baseline: stratified random", "test_Accuracy": b2["Accuracy"], "test_Precision_macro": b2["Precision_macro"], "test_Recall_macro": b2["Recall_macro"], "test_F1_macro": b2["F1_macro"], "test_F1_weighted": b2["F1_weighted"]}])
    st.dataframe(pd.concat([t, base]).round(4), hide_index=True, width="stretch")
    cm = pd.DataFrame(c["confusion_matrix"]["matrix"], index=c["confusion_matrix"]["labels"], columns=c["confusion_matrix"]["labels"])
    a, b = st.columns(2)
    a.plotly_chart(ui.style_fig(px.imshow(cm, text_auto=True, color_continuous_scale="YlGn", labels=dict(x="Predicted", y="Actual"), title="Confusion matrix (counts)"), 420), width="stretch")
    cmn = cm.div(cm.sum(axis=1), axis=0).round(2)
    b.plotly_chart(ui.style_fig(px.imshow(cmn, text_auto=True, color_continuous_scale="YlGn", labels=dict(x="Predicted", y="Actual"), title="Confusion matrix (row-normalised = recall)"), 420), width="stretch")
    rep = pd.DataFrame(c["classification_report"]).T.round(3)
    st.markdown("**Classification report**")
    st.dataframe(rep, width="stretch")
    st.markdown("**Feature importance**")
    perm = pd.Series(c["permutation_importance_f1_drop"]).sort_values()
    st.plotly_chart(ui.style_fig(px.bar(perm, orientation="h", title="Permutation importance: drop in macro-F1 when the feature is shuffled"), 420), width="stretch")
    ui.note(f"Test accuracy on rows where the user has earlier visits: {c['accuracy_test_rows_with_prior_history']:.2f} ({c['share_test_rows_with_prior_history']:.0%} of rows) vs {c['accuracy_test_rows_without_prior_history']:.2f} without history. "
            "Business is a tiny class (about 1% of rows): the model catches it by trading precision for recall.")
with tabs[2]:
    m = met["recommendation"]
    st.markdown(f"**Protocol:** {m['protocol']}  \nEligible users: {m['n_eligible_users']:,} (validation {m['n_validation_users']:,}, test {m['n_test_users']:,}); candidate attractions: {m['n_candidate_items']}.")
    rows = []
    for k, v in m["metrics"].items():
        rows.append({"method": k, **v})
    t = pd.DataFrame(rows)
    cols = ["method", "Precision@5", "Recall@5", "HitRate@5", "MAP@5", "NDCG@5", "Precision@10", "Recall@10", "MAP@10", "NDCG@10", "MRR", "MeanRank"]
    st.dataframe(t[cols].round(4), hide_index=True, width="stretch")
    st.plotly_chart(ui.style_fig(px.bar(t, x="method", y=["MAP@10", "NDCG@10", "HitRate@5"], barmode="group", title="Recommendation quality on held-out users"), 380), width="stretch")
    st.markdown(f"Tuned hybrid weights: `{ {k: round(v, 2) for k, v in m['hybrid_weights'].items()} }` · rating prediction RMSE (held-out): {m['rating_prediction']}")
    ui.note(m["note"] + " The 'cold_start_context_only' row uses no history, only visit mode and origin.")
