"""Step 2: train & evaluate regression, classification and recommendation models; save artifacts."""
from __future__ import annotations

import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402
import sklearn  # noqa: E402

from src.classification import train_classification  # noqa: E402
from src.config import METRICS_DIR, MODELS_DIR, PROCESSED_DIR  # noqa: E402
from src.evaluation import load_json, save_json  # noqa: E402
from src.feature_engineering import add_model_columns  # noqa: E402
from src.recommendation import evaluate_recommender  # noqa: E402
from src.regression import train_regression  # noqa: E402


def load_analytic() -> pd.DataFrame:
    path = PROCESSED_DIR / "analytic_dataset.csv"
    if not path.exists():
        raise FileNotFoundError("Run scripts/prepare_data.py first.")
    df = pd.read_csv(path, parse_dates=["VisitDate"])
    return add_model_columns(df)


def main(stages=("regression", "classification", "recommendation")) -> None:
    t0 = time.time()
    df = load_analytic()
    MODELS_DIR.mkdir(exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    reg = clf = None
    if "regression" in stages:
        print("== Regression ==")
        reg = train_regression(df)
    if "classification" in stages:
        print("== Classification ==")
        clf = train_classification(df)
    if "recommendation" not in stages:
        return
    print("== Recommendation ==")
    att = pd.read_csv(PROCESSED_DIR / "attractions_master.csv")
    inter = df[["TransactionId", "UserId", "AttractionId", "Rating", "VisitModeName", "UserRegion", "UserCountry"]].copy()
    inter["AttractionId"] = inter["AttractionId"].astype(int)
    summary, final = evaluate_recommender(inter, att)
    joblib.dump(final, MODELS_DIR / "recommender.joblib", compress=3)
    save_json(summary, METRICS_DIR / "recommendation_metrics.json")
    meta = {"sklearn_version": sklearn.__version__, "pandas_version": pd.__version__, "python": platform.python_version(),
            "regression_best": (reg or load_json(METRICS_DIR / "regression_metrics.json"))["best_model"],
            "classification_best": (clf or load_json(METRICS_DIR / "classification_metrics.json"))["best_model"],
            "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"), "training_seconds": round(time.time() - t0, 1)}
    save_json(meta, MODELS_DIR / "model_metadata.json")
    print(f"All models trained in {time.time() - t0:.0f}s -> models/")


if __name__ == "__main__":
    # optional: python scripts/train_models.py regression classification recommendation
    main(tuple(sys.argv[1:]) or ("regression", "classification", "recommendation"))
