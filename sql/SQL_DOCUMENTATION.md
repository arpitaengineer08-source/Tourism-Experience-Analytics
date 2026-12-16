# SQL documentation

* **Engine:** SQLite (`data/database/tourism.db`), created by `src/sql_analysis.build_database()` from the cleaned tables using `sql/schema.sql`.
* **Tables:** `continents`, `regions`, `countries`, `cities`, `attraction_types`, `visit_modes`, `users`, `attractions` (1,698 rows, includes `has_transactions`, corrected `city_id`, `original_city_id`), `transactions` (52,930 rows). All foreign keys are enforced and checked (`PRAGMA foreign_key_check` is empty).
* **View:** `v_visits` – transactions joined to mode, attraction, user geography; adds `is_domestic`.
* **Queries:** `sql/business_queries.sql` – 25 documented queries (`-- @name / @title / @description`). Run them all with `python -m src.sql_analysis`; outputs: `reports/sql_results/<name>.csv` and `sql/query_results.md`. They also run live on app page 6.
* **Notes:** minimum-sample thresholds (100 visits) are used when ranking average ratings; Q22 compares 2015 vs 2019 (full pre-pandemic years); catalogue-only attractions have no transactions and therefore never appear in rating queries (Q24 shows the coverage gap).
