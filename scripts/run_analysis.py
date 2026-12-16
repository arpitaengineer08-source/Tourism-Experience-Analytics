"""EDA figures, SQL query execution and business insights (stage 'pre' before training, 'post' after)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import PROCESSED_DIR  # noqa: E402


def main(stage: str) -> None:
    df = pd.read_csv(PROCESSED_DIR / "analytic_dataset.csv", parse_dates=["VisitDate"])
    att = pd.read_csv(PROCESSED_DIR / "attractions_master.csv")
    if stage == "pre":
        from src.eda import run_eda
        from src.sql_analysis import execute_all
        notes = run_eda(df, att)
        res = execute_all()
        print(f"EDA: {len(notes)} figures + notes; SQL: {len(res)} queries executed")
    else:
        from src.insights import save_insights
        from scripts.write_results_summary import write_summary
        ins = save_insights(df, att)
        write_summary()
        print(f"Business insights generated: {len(ins)}; reports/results_summary.md written")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pre")
