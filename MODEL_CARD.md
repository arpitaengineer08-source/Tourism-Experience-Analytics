# Model card

All numbers come from `reports/metrics/*.json` (held-out test sets; selection by cross-validation on the training split).

## 1. Rating regressor
* **Task:** predict `Rating` (1–5) for (user geography, attraction, month/year, visit mode, optional existing user).
* **Selected:** Random Forest (60 trees, min leaf 25, max_features 0.3) in a pipeline with `HistoryFeatureAdder` → one-hot (rare categories grouped) → scaler. Compared with Ridge and Gradient Boosting.
* **Performance (test, 10,586 rows):** MAE 0.698, MSE 0.801, RMSE 0.895, R² 0.150. Baselines: global mean RMSE 0.971 / R² 0.000; attraction mean RMSE 0.928 / R² 0.086. 78% of predictions within 1★.
* **Drivers:** the attraction (permutation importance), then year/type/continent – effects are small.
* **Intended use:** coarse prioritisation of attraction/visitor combinations likely to disappoint. **Not for** decisions about individuals.
* **Known weaknesses:** low explained variance; skewed targets; predictions are shrunk towards 4; only 30 attractions.

## 2. Visit-mode classifier
* **Task:** predict Business / Couples / Family / Friends / Solo.
* **Selected:** Random Forest (100 trees, min leaf 10, max_features 0.3, `class_weight='balanced_subsample'`) – chosen by CV macro-F1. Compared with Logistic Regression and Gradient Boosting (balanced sample weights).
* **Features:** origin geography, attraction/type/destination, month/season/year, domestic flag, attraction popularity, prior visit-mode shares (earlier months). The current rating is excluded.
* **Performance (test):** accuracy 0.419, macro-F1 0.339, macro-recall 0.410, macro-precision 0.337 (majority baseline: accuracy 0.409, macro-F1 0.116). Per class F1: Couples 0.50, Family 0.50, Friends 0.30, Solo 0.25, Business 0.14 (1.2% of data).
* **With vs without earlier history:** accuracy 0.481 on the 17% of test rows with prior visits vs 0.406 without.
* **Intended use:** ranking audiences for campaigns using probabilities. **Not** a reliable single-label predictor.

## 3. Recommender
* **Approaches:** popularity, item CF, user CF, content-based, hybrid (tuned weights item_cf 0.43 / content 0.14 / popularity 0.43 / user_cf 0), cold start from stated preferences.
* **Evaluation:** leave-one-liked-item-out, 5,290 test users, 30 candidates. Hybrid HitRate@5 0.789, MAP@10 0.563, NDCG@10 0.659 vs popularity 0.774 / 0.518 / 0.624 and random 0.174 / 0.101 / 0.159.
* **Limits:** only 30 rated items; gain over popularity is modest; unrated catalogue suggestions are *not evaluated* and are labelled as such.

## 4. Data & ethics
Data contains pseudonymous user ids and origin geography only. Origin-based targeting could stereotype travellers; use predictions as soft signals and audit outcomes by market.

## 5. Reproducibility
Fixed seed 42; metadata (library versions, training time) in `models/model_metadata.json`. Retrain with `python scripts/train_models.py`.
