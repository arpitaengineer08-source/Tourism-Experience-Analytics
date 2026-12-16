"""Writes reports/results_summary.md from the saved metric JSON files (single source of truth for documentation)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import METRICS_DIR, REPORTS_DIR  # noqa: E402
from src.evaluation import load_json  # noqa: E402


def write_summary() -> Path:
    r, c, m = (load_json(METRICS_DIR / f) for f in ["regression_metrics.json", "classification_metrics.json", "recommendation_metrics.json"])
    L = ["# Results summary (auto-generated from reports/metrics/*.json)", "", "## Regression (target: Rating)", "",
         f"Best model by CV RMSE: **{r['best_model']}**; train {r['n_train']:,} / test {r['n_test']:,}.", ""]
    t = pd.DataFrame(r["models"])[["model", "cv_RMSE", "cv_R2", "test_MAE", "test_MSE", "test_RMSE", "test_R2"]].round(4)
    L += [t.to_markdown(index=False), "",
          f"Baselines (test): global mean RMSE {r['baseline_global_mean']['RMSE']:.4f}, R2 {r['baseline_global_mean']['R2']:.4f}; attraction mean RMSE {r['baseline_attraction_mean']['RMSE']:.4f}, R2 {r['baseline_attraction_mean']['R2']:.4f}.", "",
          "## Classification (target: VisitMode)", "", f"Best model by CV macro-F1: **{c['best_model']}**; train {c['n_train']:,} / test {c['n_test']:,}.", ""]
    t = pd.DataFrame(c["models"])[["model", "cv_F1_macro", "test_Accuracy", "test_Precision_macro", "test_Recall_macro", "test_F1_macro", "test_F1_weighted"]].round(4)
    L += [t.to_markdown(index=False), "",
          f"Baselines (test): majority class accuracy {c['baseline_majority_class']['Accuracy']:.4f} / macro-F1 {c['baseline_majority_class']['F1_macro']:.4f}; stratified random accuracy {c['baseline_stratified_random']['Accuracy']:.4f} / macro-F1 {c['baseline_stratified_random']['F1_macro']:.4f}.", "",
          "## Recommendation", "", m["protocol"], "", f"Test users: {m['n_test_users']:,}; candidate items: {m['n_candidate_items']}; tuned hybrid weights: {m['hybrid_weights']}.", ""]
    rows = [{"method": k, **v} for k, v in m["metrics"].items()]
    L += [pd.DataFrame(rows)[["method", "Precision@5", "Recall@5", "HitRate@5", "MAP@5", "NDCG@5", "Precision@10", "MAP@10", "NDCG@10", "MRR"]].round(4).to_markdown(index=False), "",
          f"Rating prediction on held-out items: {m['rating_prediction']}", ""]
    out = REPORTS_DIR / "results_summary.md"
    out.write_text("\n".join(L), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(write_summary())
