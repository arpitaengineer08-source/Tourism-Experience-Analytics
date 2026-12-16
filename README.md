# 🧭 Tourism Intelligence — Tourism Experience Analytics

**Classification, Prediction and Recommendation System** built on the supplied Tourism Dataset (52,930 visits · 33,530 users · 30 rated attractions · 1,698-row attraction catalogue).

An end-to-end portfolio project: data cleaning → feature engineering → EDA → SQLite/SQL analytics → regression (rating), classification (visit mode) and recommendation models → an 8-page Streamlit application → documentation and automated tests.

> **Honesty note.** Every number in this repository is produced by code in this repository (see `reports/metrics/*.json`, `reports/results_summary.md`). The models beat naive baselines but ratings and visit modes are only *weakly* predictable from the available columns; this README reports that plainly.

---

## 1. Business problem & objectives
Travel platforms want to (1) estimate satisfaction (regression on `Rating`), (2) anticipate the travel party (classification of `VisitMode`) and (3) suggest attractions (recommender), and to turn the data into actionable tourism insights.

## 2. Dataset
Ten Excel files in `data/raw/` (originals are never modified): `Transaction`, `User`, `City`, `Country`, `Region`, `Continent`, `Type`, `Mode`, `Item`, `Additional_Data_for_Attraction_Sites/Updated_Item`. Full column descriptions: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).

### Important dataset findings (computed in `reports/data_quality_report.md`)
| Finding | Decision |
|---|---|
| `Item.xlsx` has 30 attractions, `Updated_Item.xlsx` has 1,698. All 30 ids exist in Updated_Item with **identical** city/name/address/type (0 conflicts). | **Updated_Item is the master** (superset) – nothing is lost; originals preserved. |
| Only the 30 `Item.xlsx` attractions appear in `Transaction.xlsx`. The other 1,668 rows have generic names ("Paradise Beach – Douala"), placeholder addresses ("Main Street, …"), coarse type labels and **no ratings**. | Kept as an **unrated catalogue**; excluded from all rating/popularity statistics; only used for optional, clearly-labelled content-based suggestions. |
| The 30 real attractions are in **Indonesia** (Kuta Beach, Uluwatu Temple, Yogyakarta Palace …) but their `AttractionCityId` 1/2/3 resolve to Douala/South Region/N'Djamena (Cameroon/Chad) in `City.xlsx`. | City remapped to Bali (3013) / Malang (3156) / Yogyakarta (3296) from `City.xlsx`; original id kept in `AttractionCityIdOriginal`; flagged `LocationCorrected`. |
| 4 users without `CityId`, 1 city without a name, `-` placeholders, 2 "countries" named *Asia*/*Europe* with RegionId 0, 1 user whose region contradicts their country. | Relabelled/corrected and logged (45 cleaning-log entries). |
| 7,655 rows are repeat ratings of the same attraction by the same user. | Kept as genuine repeat visits (flag `UserAttractionOccurrence`); the CF matrix averages them. |
| 2020–2022 contain very few visits (529 / 35 / 247) and 2022 is partial. | Kept; seasonality uses 2013-2019 only. |

## 3. Data cleaning & feature engineering
`src/data_cleaning.py` validates keys, ratings (1–5), months (1–12), referential integrity, duplicates, hierarchy consistency (country→region→continent) and writes `reports/data_quality_report.md` + `reports/cleaning_log.csv`.
`src/feature_engineering.py` builds the consolidated dataset (`data/processed/analytic_dataset.csv`): visit date, season, quarter, domestic-visitor flag, user/attraction aggregates (descriptive), plus **prior visit-mode history** from strictly earlier months.
`src/preprocessing.py` contains the leakage-safe pipeline: a train-only `HistoryFeatureAdder` (out-of-fold user/attraction rating statistics, unseen users → global mean), one-hot encoding (rare categories grouped) and scaling – fitted **after** the train/test split and reused unchanged at inference.

## 4. EDA
14 charts with computed interpretation (shows / pattern / why / action) in `notebooks/EDA.ipynb`, `reports/figures/eda_*.png`, `reports/eda_notes.json`, and interactively in the app. Highlights (all computed):
* Australia, UK and US supply **50%** of users; Australia & Oceania and Asia each have 29% of users.
* **Sacred Monkey Forest Sanctuary = 25%** of visits; top-3 attractions = 48%. Bali = 85% of visits.
* 79% of ratings are 4–5★ (mean 4.16); only 6.2% are 1–2★.
* Couples 41%, Family 29%, Friends 21%, Solo 8%, Business 1.2%. Visit mode depends on origin continent (χ² p<0.001) but the effect is modest (Cramér's V = 0.11).
* 2013–2019 demand peaks in August (4,974 visits) and is lowest in February (3,510), a 1.42× ratio.
* Domestic visitors rate higher (4.27 vs 4.15) and give 1–2★ less often (3.8% vs 6.5%).

## 5. SQL implementation
`sql/schema.sql` (9 normalised tables, FKs, CHECK constraints, indexes, view `v_visits`) and `sql/business_queries.sql` (**25 queries**: top-rated, most visited, monthly/yearly trends with LAG, country/continent analysis, attraction types, visit modes, repeat visitors, underperformers, opportunity score, seasonality, segmentation, window-function rankings, integrity checks…). `python -m src.sql_analysis` executes all and writes `reports/sql_results/*.csv` and `sql/query_results.md`. Details: [`sql/SQL_DOCUMENTATION.md`](sql/SQL_DOCUMENTATION.md).

## 6. Regression — predict `Rating` (actual results)
Stratified 80/20 split (42,344 / 10,586). Model selected by **3-fold CV RMSE on the training split** (not on test).

| Model | CV RMSE | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|
| Linear (Ridge) | 0.9121 | 0.7106 | 0.9082 | 0.1247 |
| **Random Forest (selected)** | **0.8980** | **0.6977** | **0.8951** | **0.1497** |
| Gradient Boosting | 0.9009 | 0.7008 | 0.8982 | 0.1439 |
| *Baseline: global mean* | – | – | 0.9707 | 0.0000 |
| *Baseline: attraction mean* | – | – | 0.9280 | 0.0861 |

**Reading:** the best model explains ~15% of rating variance (≈ +6 R² points over the attraction-mean baseline); 78% of test predictions are within 1★. Permutation importance shows the *attraction* is by far the strongest signal; geography, mode and season add little. Plots: `reports/figures/regression_*.png`.

## 7. Classification — predict `VisitMode` (actual results)
Stratified split, class imbalance handled with balanced class/sample weights, selection by CV macro-F1. No leakage: the current visit's rating is **not** a feature; history features use strictly earlier months.

| Model | CV macro-F1 | Test accuracy | Test macro-P | Test macro-R | Test macro-F1 |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.2725 | 0.3551 | 0.3067 | 0.3728 | 0.2799 |
| **Random Forest (selected)** | **0.3222** | **0.4192** | 0.3374 | 0.4096 | **0.3388** |
| Gradient Boosting | 0.2993 | 0.3921 | 0.3264 | 0.4106 | 0.3056 |
| *Baseline: majority class* | – | 0.4085 | – | – | 0.1160 |
| *Baseline: stratified random* | – | 0.2935 | – | – | 0.1950 |

**Reading:** raw accuracy barely exceeds always predicting "Couples" (0.419 vs 0.408); the real gain is in macro-F1 (0.339 vs 0.116) because the model recovers minority classes (Business recall 0.47 but precision 0.08). Per-class F1: Couples 0.50, Family 0.50, Friends 0.30, Solo 0.25, Business 0.14. Visit mode is **weakly predictable** from location + attraction + season; use the probabilities to rank audiences rather than as a hard label.

## 8. Recommendation engine (actual results)
`src/recommendation.py`: popularity baseline, **item-based CF**, **user-based CF** (k=50), **content-based** (type/group/destination, rating-weighted user profile), **hybrid** (min-max-normalised blend, weights tuned on validation users), **cold start** from stated preferences + visit-mode/origin lift, optional unrated-catalogue suggestions (de-duplicated, never given fake ratings). Recommendations never include already-visited attractions.

**Evaluation:** leave-one-liked-item-out (rating ≥ 4) for 7,556 eligible users; 30% validation (weight tuning) / 70% test (5,290 users) – disjoint. With only 30 candidates, random already scores HitRate@5 = 0.17, so compare with baselines:

| Method | Precision@5 | HitRate@5 (=Recall@5) | MAP@10 | NDCG@10 | MRR |
|---|---:|---:|---:|---:|---:|
| Random | 0.0348 | 0.1741 | 0.1011 | 0.1589 | 0.1364 |
| Popularity | 0.1548 | 0.7739 | 0.5180 | 0.6238 | 0.5203 |
| Item-based CF | 0.1463 | 0.7314 | 0.4504 | 0.5722 | 0.4528 |
| User-based CF | 0.1534 | 0.7671 | 0.4966 | 0.6081 | 0.4987 |
| Content-based | 0.1153 | 0.5767 | 0.2840 | 0.4312 | 0.2902 |
| **Hybrid** | **0.1577** | **0.7887** | **0.5629** | **0.6586** | **0.5651** |
| Cold start (context only) | 0.1085 | 0.5425 | 0.3687 | 0.4606 | 0.3829 |

**Reading:** the hybrid is best but only modestly above the popularity baseline (MAP@10 0.563 vs 0.518); content-only is weakest. In this dataset visiting behaviour is dominated by a few popular attractions. A held-out item-kNN *rating* prediction (RMSE 0.797) did **not** beat the item-mean baseline (0.679), so rating prediction is left to the regression model.

## 9. Streamlit application (8 pages)
Executive Dashboard · Exploratory Analytics (interactive filters, choropleth) · Rating Prediction · Visit Mode Prediction · Personalized Recommendations (existing user / new user / approach selector / explanations) · SQL Business Intelligence (25 live queries, read-only custom SQL, schema browser) · Model Performance · Business Insights.

### Application screenshots
Screenshots could not be captured in the headless build environment, so none are bundled. After launching, use your OS screenshot tool and save images in `docs/screenshots/`. The real generated figures the app also shows are in `reports/figures/` (e.g. `eda_04_popular_attractions.png`, `classification_confusion_matrix.png`, `regression_actual_vs_pred.png`).

## 10. Business insights (10 findings; `reports/business_insights.json`, app page 8)
Each has *Finding → Interpretation (fact vs hypothesis) → Impact → Recommendation → Evidence*: hotspots, underperformers (Kuta Beach 3.42★ with 23% 1–2★; Seminyak Beach; Tegenungan Waterfall), seasonality, visit-mode patterns, attraction-type preferences (Water Parks 61% family; Nature & Wildlife 48% couples), retention (68% one-time users), domestic vs international, source-market concentration, destination balance, and model usability.

## 11. Architecture
See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

```
data/raw ──► data_cleaning ──► data/processed ──► feature_engineering ──► analytic_dataset.csv
                  │                                        │
                  └──► sql_analysis ──► tourism.db         ├─► regression / classification / recommendation ─► models/*.joblib + reports/metrics
                                                           └─► eda / insights ─► reports/*
app.py (st.navigation) + pages/ + utils/  ◄── loads processed data, models, metrics, SQLite (read-only)
```

## 12. Installation & execution (VS Code)
1. Install **Python 3.9+** (3.12 tested). Extract the ZIP, open the folder in VS Code (`File → Open Folder`), open the integrated terminal (`Ctrl+\``).
2. Run the commands below. Nothing needs editing; all paths are relative.

### Windows PowerShell
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
python -m pip install -r requirements.txt
python scripts/setup_and_run.py --skip-venv --skip-install --no-launch
streamlit run app.py
```
One-liner alternative (creates the venv, installs, processes, trains, launches): `python scripts/setup_and_run.py` (or double-click `run_windows.bat`).

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/setup_and_run.py --skip-venv --skip-install --no-launch
streamlit run app.py
```
One-liner alternative: `bash run_mac_linux.sh`.

### What the setup does
(1) venv → (2) install → (3) check the 10 dataset files → (4) clean + feature engineering → (5) create SQLite DB → (6) EDA figures + run 25 SQL queries → (7) train regression, classification, recommender (≈ 6–8 min on one CPU core; faster with several) → (8) business insights, results summary, executed EDA notebook → (9) validate artifacts → launch Streamlit. Flags: `--no-launch`, `--skip-venv`, `--skip-install`, `--skip-train`, `--skip-eda`, `--only-env`.

The ZIP already contains processed data, the database and trained models, so `streamlit run app.py` also works immediately; if your scikit-learn version differs from the one used to train, the app shows a warning – simply re-run the setup command to retrain.

### Tests
```bash
python -m pytest -q
```

## 13. Dependencies
`requirements.txt`: pandas, numpy, scipy, scikit-learn, openpyxl, joblib, matplotlib, seaborn, plotly, streamlit (≥1.50), tabulate, pytest, nbformat/nbclient/ipykernel (notebook build). No API keys or paid services.

## 14. Limitations
* Only 30 attractions in 3 Indonesian destinations have ratings; “top cities/regions of attractions” analysis is therefore limited and recommendations rank only 30 items. The 1,668 catalogue extras are unrated placeholders.
* Ratings are skewed to 4–5★; rating (R² ≈ 0.15) and visit mode (accuracy 0.42) are weakly predictable. No text, price, trip length or weather features exist.
* The attraction city-ID defect was repaired by evidence (addresses/names) – an inference, documented and reversible via `AttractionCityIdOriginal`.
* Random (not temporal) train/test splits; user history features use the training data; no online A/B validation of recommendations.
* Season = calendar season of the northern hemisphere (months), a coarse proxy.
* Deployed models are trained on the 80% training split (the same models that were evaluated).

## 15. Future improvements
Collect ratings for the catalogue; add review text, trip length, budget; temporal validation; calibrated probabilities; matrix factorisation/implicit ALS once more items exist; scheduled retraining; A/B testing of recommendations.

## 16. Repository layout
```
app.py  pages/ utils/  src/  scripts/  sql/  tests/  notebooks/EDA.ipynb
data/raw data/processed data/database  models/  reports/  docs/
README.md PROJECT_REPORT.md DATA_DICTIONARY.md MODEL_CARD.md requirements.txt .gitignore
run_windows.bat run_windows.ps1 run_mac_linux.sh
```
