# Project report — Tourism Experience Analytics

## 1. Summary
We analysed 52,930 visits by 33,530 users to 30 rated attractions (Bali, Malang, Yogyakarta) and built regression, classification and recommendation models plus an 8-page Streamlit app. Models beat naive baselines but leave most variation unexplained; the biggest value is in the data audit, EDA/SQL insights and a working, honest recommender.

## 2. Approach
1. **Data preparation** – 10 Excel files audited; keys, ratings (1–5), months, referential integrity, duplicates, hierarchy consistency validated (`reports/data_quality_report.md`, 45 logged checks). Key decisions: Updated_Item (1,698 rows) is the attraction master because it is a strict superset of Item (30 rows, 0 conflicts); only the 30 Item attractions have transactions, so the 1,668 other rows are an unrated catalogue; the 30 attractions' city ids pointed to Cameroon/Chad although they are Indonesian, so they were remapped (original kept).
2. **Features** – dates, season, domestic flag, user/attraction aggregates, prior visit-mode history; leakage-safe train-only statistics.
3. **EDA** – 14 charts with interpretation; **SQL** – SQLite schema + 25 queries.
4. **Modelling** – 3 regressors, 3 classifiers, 5 recommenders + baselines, CV-based selection, held-out evaluation.
5. **App** – 8 pages; **Tests** – 38 pytest tests.

## 3. Key results
| Task | Selected | Test result | Baseline |
|---|---|---|---|
| Rating | Random Forest | RMSE 0.895, MAE 0.698, R² 0.150 | mean: RMSE 0.971; attraction mean R² 0.086 |
| Visit mode | Random Forest | accuracy 0.419, macro-F1 0.339 | majority: 0.409 / 0.116 |
| Recommendation | Hybrid | HitRate@5 0.789, MAP@10 0.563 | popularity 0.774 / 0.518; random 0.174 / 0.101 |

## 4. Insights (see app page 8 / `reports/business_insights.json` for all 10)
* **Hotspot concentration:** Sacred Monkey Forest = 25% of visits; top-3 = 48%. → timed tickets and bundles with lesser-visited, well-rated sites.
* **Underperformers:** Kuta Beach (3.42★, 23% rated 1–2★, 2,765 visits), Seminyak Beach (3.80★), Tegenungan Waterfall (3.90★); Yogyakarta Palace is the lowest large type-level score (3.54★). Causes are hypotheses (crowding, weather) – no review text exists.
* **Seasonality:** August peak (4,974) vs February low (3,510) in 2013–2019 → shoulder-season offers.
* **Segments:** Couples 41% / Family 29%; Family share 39% for Australia & Oceania vs 19% for America; Europe 51% couples → market-specific creatives.
* **Retention:** 68% of users appear once; repeat visitors rate the same (4.17 vs 4.15) so low return is not a satisfaction problem (hypothesis: one-off trips) → cross-destination offers (Malang rates 4.37 but gets 1.6% of visits).
* **Domestic vs international:** 4.27 vs 4.15 and 3.8% vs 6.5% low ratings → improve pre-arrival information for international visitors.

## 5. Limitations & honesty
See README §14. Notably: tiny item universe, skewed ratings, weak predictability, inferred city correction, unrated placeholder catalogue, no screenshots bundled (headless build).

## 6. Testing performed
`python -m pytest -q` → 38 passed (data cleaning, leakage controls, SQL, models, recommenders, every Streamlit page via `AppTest`, form submissions, artifact validation). A clean-room run (fresh venv, fresh `pip install`, all steps from raw data) reproduced identical metrics. See the final chat summary for details of what was and was not executed.
