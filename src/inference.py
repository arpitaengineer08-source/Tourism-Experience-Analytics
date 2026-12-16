"""Inference helpers shared by the Streamlit app and tests: same pipelines as training."""
from __future__ import annotations

import json

import joblib
import numpy as np
import pandas as pd

from .config import MODELS_DIR, MODE_ORDER, PROCESSED_DIR, REQUIRED_ARTIFACTS
from .evaluation import load_json
from .feature_engineering import add_model_columns, user_history_for_inference
from .preprocessing import CLF_INPUT, REG_INPUT


def missing_artifacts() -> list[str]:
    return [str(p.relative_to(PROCESSED_DIR.parents[1])) for p in REQUIRED_ARTIFACTS if not p.exists()]


def load_models() -> dict:
    return {"regression": joblib.load(MODELS_DIR / "regression_pipeline.joblib"),
            "classification": joblib.load(MODELS_DIR / "classification_pipeline.joblib"),
            "recommender": joblib.load(MODELS_DIR / "recommender.joblib"),
            "metadata": json.loads((MODELS_DIR / "model_metadata.json").read_text())}


def version_warning() -> str | None:
    import sklearn
    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text())
    if meta.get("sklearn_version") != sklearn.__version__:
        return (f"Models were trained with scikit-learn {meta.get('sklearn_version')} but {sklearn.__version__} is installed. "
                "Re-run `python scripts/setup_and_run.py --no-launch` to retrain.")
    return None


def attraction_lookup(attractions: pd.DataFrame, attraction_id: int) -> pd.Series:
    return attractions.set_index("AttractionId").loc[int(attraction_id)]


def _base_row(geo: dict, attraction: pd.Series, attraction_id: int, year: int, month: int, user_id: int | None) -> dict:
    return {"UserId": int(user_id) if user_id is not None else -1,
            "UserContinent": geo["UserContinent"], "UserRegion": geo["UserRegion"], "UserCountry": geo["UserCountry"], "UserCity": geo["UserCity"],
            "AttractionId": int(attraction_id), "AttractionType": attraction["AttractionType"],
            "AttractionDestination": attraction["AttractionDestination"], "VisitYear": int(year), "VisitMonth": int(month),
            "IsDomesticVisitor": int(geo["UserCountry"] == attraction["AttractionCountry"])}


def predict_rating(pipe, geo: dict, attractions: pd.DataFrame, attraction_id: int, year: int, month: int,
                   visit_mode: str, user_id: int | None = None) -> float:
    row = _base_row(geo, attraction_lookup(attractions, attraction_id), attraction_id, year, month, user_id)
    row["VisitModeName"] = visit_mode
    X = add_model_columns(pd.DataFrame([row]))[REG_INPUT]
    return float(np.clip(pipe.predict(X)[0], 1, 5))


def predict_rating_batch(pipe, geo, attractions, attraction_id, year, months, modes, user_id=None) -> pd.DataFrame:
    """Predictions over a grid of (month, mode) - used for 'what-if' explanations."""
    rows = []
    for mo in months:
        for md in modes:
            r = _base_row(geo, attraction_lookup(attractions, attraction_id), attraction_id, year, mo, user_id)
            r["VisitModeName"] = md
            rows.append(r)
    X = add_model_columns(pd.DataFrame(rows))[REG_INPUT]
    out = pd.DataFrame(rows)[["VisitMonth", "VisitModeName"]]
    out["Predicted"] = np.clip(pipe.predict(X), 1, 5)
    return out


def predict_visit_mode(pipe, geo: dict, attractions: pd.DataFrame, attraction_id: int, year: int, month: int,
                       analytic: pd.DataFrame | None = None, user_id: int | None = None) -> pd.DataFrame:
    row = _base_row(geo, attraction_lookup(attractions, attraction_id), attraction_id, year, month, user_id)
    hist = user_history_for_inference(analytic, user_id) if (analytic is not None and user_id is not None) else \
        {"PriorVisits": 0.0, **{f"PriorShare_{m}": 0.0 for m in MODE_ORDER}}
    row.update(hist)
    X = add_model_columns(pd.DataFrame([row]))[CLF_INPUT]
    proba = pipe.predict_proba(X)[0]
    return pd.DataFrame({"VisitMode": pipe.classes_, "Probability": proba}).sort_values("Probability", ascending=False).reset_index(drop=True)
