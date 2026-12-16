"""Central configuration: all paths are relative to the project root."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DB_DIR = ROOT / "data" / "database"
DB_PATH = DB_DIR / "tourism.db"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"
METRICS_DIR = REPORTS_DIR / "metrics"
SQL_DIR = ROOT / "sql"
SQL_RESULTS_DIR = REPORTS_DIR / "sql_results"

RAW_FILES = {
    "transaction": "Transaction.xlsx",
    "user": "User.xlsx",
    "city": "City.xlsx",
    "type": "Type.xlsx",
    "mode": "Mode.xlsx",
    "continent": "Continent.xlsx",
    "country": "Country.xlsx",
    "region": "Region.xlsx",
    "item": "Item.xlsx",
    "updated_item": "Additional_Data_for_Attraction_Sites/Updated_Item.xlsx",
}

RANDOM_STATE = 42
TEST_SIZE = 0.2

# Required artifacts checked by scripts/validate_artifacts.py and the app.
REQUIRED_ARTIFACTS = [
    PROCESSED_DIR / "analytic_dataset.csv",
    PROCESSED_DIR / "attractions_master.csv",
    DB_PATH,
    MODELS_DIR / "regression_pipeline.joblib",
    MODELS_DIR / "classification_pipeline.joblib",
    MODELS_DIR / "recommender.joblib",
    MODELS_DIR / "model_metadata.json",
    METRICS_DIR / "regression_metrics.json",
    METRICS_DIR / "classification_metrics.json",
    METRICS_DIR / "recommendation_metrics.json",
]

# Locations of the 30 transacted attractions. City IDs in Item.xlsx (1,2,3) point to
# Cameroon/Chad in City.xlsx, while the attraction names/addresses are in Indonesia
# (Bali / Malang / Yogyakarta). City.xlsx contains Indonesian cities for these places.
ITEM_CITY_FIX = {1: (3013, "Bali"), 2: (3156, "Malang"), 3: (3296, "Yogyakarta")}

SEASON_BY_MONTH = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
                   6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MODE_ORDER = ["Business", "Couples", "Family", "Friends", "Solo"]
