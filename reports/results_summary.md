# Results summary (auto-generated from reports/metrics/*.json)

## Regression (target: Rating)

Best model by CV RMSE: **Random Forest**; train 42,344 / test 10,586.

| model                     |   cv_RMSE |   cv_R2 |   test_MAE |   test_MSE |   test_RMSE |   test_R2 |
|:--------------------------|----------:|--------:|-----------:|-----------:|------------:|----------:|
| Linear Regression (Ridge) |    0.9121 |  0.1167 |     0.7106 |     0.8248 |      0.9082 |    0.1247 |
| Random Forest             |    0.898  |  0.1438 |     0.6977 |     0.8012 |      0.8951 |    0.1497 |
| Gradient Boosting         |    0.9009 |  0.1383 |     0.7008 |     0.8067 |      0.8982 |    0.1439 |

Baselines (test): global mean RMSE 0.9707, R2 -0.0000; attraction mean RMSE 0.9280, R2 0.0861.

## Classification (target: VisitMode)

Best model by CV macro-F1: **Random Forest**; train 42,344 / test 10,586.

| model               |   cv_F1_macro |   test_Accuracy |   test_Precision_macro |   test_Recall_macro |   test_F1_macro |   test_F1_weighted |
|:--------------------|--------------:|----------------:|-----------------------:|--------------------:|----------------:|-------------------:|
| Logistic Regression |        0.2725 |          0.3551 |                 0.3065 |              0.3728 |          0.2798 |             0.3831 |
| Random Forest       |        0.3233 |          0.424  |                 0.3397 |              0.4075 |          0.3403 |             0.4394 |
| Gradient Boosting   |        0.2979 |          0.3918 |                 0.3256 |              0.4088 |          0.305  |             0.4108 |

Baselines (test): majority class accuracy 0.4085 / macro-F1 0.1160; stratified random accuracy 0.2935 / macro-F1 0.1950.

## Recommendation

Leave-one-liked-item-out per user (rating >= 4); rank among attractions unseen in training; hybrid weights tuned on validation users; metrics on disjoint test users.

Test users: 5,290; candidate items: 30; tuned hybrid weights: {'item_cf': 0.42857142857142855, 'user_cf': 0.0, 'content': 0.14285714285714285, 'popularity': 0.42857142857142855}.

| method                  |   Precision@5 |   Recall@5 |   HitRate@5 |   MAP@5 |   NDCG@5 |   Precision@10 |   MAP@10 |   NDCG@10 |    MRR |
|:------------------------|--------------:|-----------:|------------:|--------:|---------:|---------------:|---------:|----------:|-------:|
| popularity              |        0.1548 |     0.7739 |      0.7739 |  0.4932 |   0.5631 |         0.0964 |   0.518  |    0.6238 | 0.5203 |
| item_cf                 |        0.1463 |     0.7314 |      0.7314 |  0.4188 |   0.4966 |         0.0963 |   0.4504 |    0.5722 | 0.4528 |
| user_cf                 |        0.1534 |     0.7669 |      0.7669 |  0.4704 |   0.5441 |         0.0966 |   0.4967 |    0.6082 | 0.4989 |
| content                 |        0.1153 |     0.5767 |      0.5767 |  0.2379 |   0.321  |         0.0914 |   0.284  |    0.4312 | 0.2902 |
| hybrid                  |        0.1577 |     0.7887 |      0.7887 |  0.5383 |   0.6006 |         0.0965 |   0.5629 |    0.6586 | 0.5651 |
| random                  |        0.0348 |     0.1741 |      0.1741 |  0.0777 |   0.1013 |         0.0354 |   0.1011 |    0.1589 | 0.1364 |
| cold_start_context_only |        0.1085 |     0.5425 |      0.5425 |  0.3399 |   0.3901 |         0.0762 |   0.3687 |    0.4606 | 0.3829 |

Rating prediction on held-out items: {'item_knn_blend_RMSE': 0.7970450763634371, 'item_mean_baseline_RMSE': 0.6794080415642559}
