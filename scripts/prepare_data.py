"""Step 1: clean raw data, build the analytic dataset, create the SQLite database."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import PROCESSED_DIR  # noqa: E402
from src.data_cleaning import run_cleaning, save_cleaned, write_quality_report  # noqa: E402
from src.data_loader import load_raw  # noqa: E402
from src.feature_engineering import add_model_columns, add_prior_mode_history, build_analytic_dataset  # noqa: E402


def main() -> None:
    raw = load_raw()
    cleaned, log = run_cleaning(raw)
    write_quality_report(raw, cleaned, log)
    save_cleaned(cleaned)
    df = build_analytic_dataset(cleaned)
    df = df.merge(add_prior_mode_history(df), on="TransactionId", how="left")
    df = add_model_columns(df)
    df.to_csv(PROCESSED_DIR / "analytic_dataset.csv", index=False)
    print(f"Analytic dataset: {df.shape[0]:,} rows x {df.shape[1]} columns -> data/processed/analytic_dataset.csv")
    try:
        from src.sql_analysis import build_database
        build_database(cleaned)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
