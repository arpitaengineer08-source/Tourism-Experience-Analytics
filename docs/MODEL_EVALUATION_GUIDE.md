# Model Evaluation Guide

This guide explains how to interpret the model results reported in the project README. It is documentation only: it does not retrain models or modify datasets, model artifacts, SQL outputs, or application code.

## Rating prediction (regression)

The project compares Ridge, Random Forest, and Gradient Boosting using cross-validation on the training split, then reports test-set MAE, RMSE, and R².

- **MAE** describes the average absolute rating error in rating points.
- **RMSE** penalizes larger errors more strongly than MAE.
- **R²** describes variance explained relative to a mean-prediction baseline; it should not be interpreted as an accuracy percentage.

The reported Random Forest test RMSE is 0.8951 and test R² is 0.1497. This is a modest predictive result, not a highly accurate rating predictor. The README also reports that 78% of test predictions are within one star. Compare the selected model with both the global-mean and attraction-mean baselines.

## Visit-mode prediction (classification)

The project reports accuracy, macro-precision, macro-recall, and macro-F1. Because class frequencies are imbalanced, macro-F1 and per-class results are important alongside accuracy.

The reported Random Forest test accuracy is 0.4192 and macro-F1 is 0.3388. The majority-class baseline accuracy is 0.4085, so accuracy alone suggests only a small gain. The README notes that minority-class performance is more informative; review the per-class precision and recall before using predictions.

The current visit's rating is excluded as a feature, and history features are restricted to earlier months, as described in the project README.

## Recommendation evaluation

The recommendation workflow uses a leave-one-liked-item-out evaluation and reports Precision@5, HitRate@5, MAP@10, NDCG@10, and MRR.

- **Precision@5:** fraction of the top five recommendations that are relevant.
- **HitRate@5:** whether at least one relevant item appears in the top five.
- **MAP@10:** ranking quality averaged over relevant-item positions.
- **NDCG@10:** ranking quality with stronger credit for relevant items near the top.
- **MRR:** reciprocal rank of the first relevant recommendation.

The README reports that the hybrid method has the strongest listed results (Precision@5 0.1577, HitRate@5 0.7887, MAP@10 0.5629, NDCG@10 0.6586, MRR 0.5651). Its MAP@10 improvement over popularity (0.5180) is modest; therefore, describe it as a measured improvement over the tested baselines, not proof of broad real-world superiority.

## Reporting checklist

1. State the dataset split and evaluation protocol.
2. Compare every selected model with an appropriate baseline.
3. Report metrics suited to the task and class balance.
4. Include per-class metrics for imbalanced classification.
5. Avoid describing R² as accuracy or recommendation hit rate as precision.
6. Explain limitations and avoid claims beyond the held-out evaluation.

## Source of reported values

Metric values and methodological details in this guide are transcribed from the project README and should be updated if the underlying evaluation is intentionally rerun.

---
*Documentation-only contribution. No source code, datasets, trained models, or application behaviour are changed.*
