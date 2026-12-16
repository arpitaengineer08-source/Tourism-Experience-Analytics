"""Cached data/model loading for the Streamlit app."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src import inference  # noqa: E402
from src.config import METRICS_DIR, PROCESSED_DIR, REPORTS_DIR  # noqa: E402
from src.evaluation import load_json  # noqa: E402
from src.sql_analysis import parse_queries, run_query  # noqa: E402


def require_artifacts() -> None:
    missing = inference.missing_artifacts()
    if missing:
        st.error("Required project files are missing: " + ", ".join(missing))
        st.code("python scripts/setup_and_run.py --no-launch", language="bash")
        st.info("Run the setup command above once (it prepares data, builds the database and trains the models), then reload this page.")
        st.stop()
    warn = inference.version_warning()
    if warn:
        st.warning(warn)


@st.cache_data(show_spinner=False)
def analytic() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "analytic_dataset.csv", parse_dates=["VisitDate"])


@st.cache_data(show_spinner=False)
def attractions() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "attractions_master.csv")


@st.cache_resource(show_spinner="Loading models...")
def models() -> dict:
    return inference.load_models()


@st.cache_data(show_spinner=False)
def metrics() -> dict:
    return {"regression": load_json(METRICS_DIR / "regression_metrics.json"),
            "classification": load_json(METRICS_DIR / "classification_metrics.json"),
            "recommendation": load_json(METRICS_DIR / "recommendation_metrics.json")}


@st.cache_data(show_spinner=False)
def insights() -> list:
    p = REPORTS_DIR / "business_insights.json"
    return load_json(p) if p.exists() else []


@st.cache_data(show_spinner=False)
def eda_notes() -> dict:
    p = REPORTS_DIR / "eda_notes.json"
    return load_json(p) if p.exists() else {}


@st.cache_data(show_spinner=False)
def geo_table() -> pd.DataFrame:
    return analytic()[["UserContinent", "UserRegion", "UserCountry", "UserCity"]].drop_duplicates().sort_values(
        ["UserContinent", "UserRegion", "UserCountry", "UserCity"]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def sql_queries() -> list:
    return parse_queries()


@st.cache_data(show_spinner=False)
def sql_result(sql: str) -> pd.DataFrame:
    return run_query(sql)
