# Architecture

## Layers
| Layer | Modules | Responsibility |
|---|---|---|
| Ingestion | `src/data_loader.py` | Load the 10 Excel files, fail early with a clear message if one is missing |
| Cleaning | `src/data_cleaning.py` | Validation, standardisation, attraction master decision, cleaning log + quality report |
| Features | `src/feature_engineering.py`, `src/preprocessing.py` | Consolidated analytic dataset; leakage-safe sklearn pipelines (`HistoryFeatureAdder` + OHE + scaler) |
| Storage | `src/sql_analysis.py`, `sql/*.sql` | SQLite schema, loading, query execution, read-only query validation |
| Models | `src/regression.py`, `src/classification.py`, `src/recommendation.py`, `src/evaluation.py` | Training, CV selection, metrics, plots, artifacts |
| Insight | `src/eda.py`, `src/insights.py` | Figures and data-driven interpretations |
| Serving | `src/inference.py`, `utils/`, `app.py`, `pages/` | Same pipelines at inference time; Streamlit UI (st.navigation) |
| Orchestration | `scripts/*.py`, `run_*` | `setup_and_run.py` (venv → install → data → DB → EDA/SQL → train → insights → validate → launch) |

## Data flow
`data/raw/*.xlsx` → `data/processed/*.csv` (+ `analytic_dataset.csv`) → `data/database/tourism.db`; models in `models/*.joblib`, metrics in `reports/metrics/*.json`, figures in `reports/figures`, insights/notes in `reports/*.json`.

## Leakage controls
1. Split first; every statistic (user/attraction mean rating, visit counts) is fitted on the training fold only inside the sklearn `Pipeline`.
2. Training rows get **out-of-fold** statistics (5-fold), not in-sample or leave-one-out (LOO lets trees decode the target).
3. Unseen users/categories at inference fall back to the global mean / ignored one-hot (cold start).
4. Classification never uses the current visit's rating; prior visit-mode history uses strictly earlier months.
5. Recommender hold-out removes *all* of a user's rows for the held-out attraction before fitting.

## Inference consistency
The app calls `src/inference.py`, which builds a one-row frame with the same columns and `add_model_columns()` used in training, then calls the pickled `Pipeline` – no re-implemented transformations.

## Failure handling
`utils/data_access.require_artifacts()` shows the exact setup command if files are missing; a scikit-learn version mismatch shows a warning; custom SQL is limited to one read-only SELECT on a read-only connection.
