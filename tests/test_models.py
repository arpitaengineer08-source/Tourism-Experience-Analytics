import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression, Ridge

from src import inference
from src.preprocessing import CLF_INPUT, REG_INPUT, make_pipeline
from src.recommendation import ranking_metrics
from scripts.train_models import load_analytic


@pytest.fixture(scope="module")
def ctx():
    assert inference.missing_artifacts() == [], "run scripts/setup_and_run.py first"
    df = load_analytic()
    att = pd.read_csv(inference.PROCESSED_DIR / "attractions_master.csv")
    return df, att, inference.load_models()


GEO = {"UserContinent": "Europe", "UserRegion": "Western Europe", "UserCountry": "France", "UserCity": "Paris"}


def test_pipelines_fit_on_sample_and_predict():
    df = load_analytic().sample(4000, random_state=0)
    reg = make_pipeline("regression", Ridge()).fit(df[REG_INPUT], df.Rating)
    assert reg.predict(df[REG_INPUT].head(5)).shape == (5,)
    clf = make_pipeline("classification", LogisticRegression(max_iter=200)).fit(df[CLF_INPUT], df.VisitModeName)
    assert np.allclose(clf.predict_proba(df[CLF_INPUT].head(5)).sum(axis=1), 1)


def test_predict_rating_range_and_unseen_geo(ctx):
    df, att, m = ctx
    aid = int(df.AttractionId.iloc[0])
    for geo in (GEO, {"UserContinent": "Mars", "UserRegion": "X", "UserCountry": "Nowhere", "UserCity": "None"}):   # unseen categories
        p = inference.predict_rating(m["regression"], geo, att, aid, 2019, 7, "Couples")
        assert 1 <= p <= 5


def test_predict_visit_mode_probabilities(ctx):
    df, att, m = ctx
    res = inference.predict_visit_mode(m["classification"], GEO, att, int(df.AttractionId.iloc[0]), 2019, 7, df)
    assert abs(res.Probability.sum() - 1) < 1e-6 and set(res.VisitMode) == {"Business", "Couples", "Family", "Friends", "Solo"}
    uid = int(df.groupby("UserId").size().idxmax())
    res2 = inference.predict_visit_mode(m["classification"], GEO, att, int(df.AttractionId.iloc[0]), 2019, 7, df, uid)
    assert abs(res2.Probability.sum() - 1) < 1e-6


def test_recommend_existing_users_unseen_and_unique(ctx):
    df, att, m = ctx
    rec = m["recommender"]
    for uid in df.groupby("UserId").size().sort_values().index[[0, 5000, -1]]:
        seen = set(df[df.UserId == uid].AttractionId)
        for method in ["popularity", "item_cf", "user_cf", "content", "hybrid"]:
            r = rec.recommend_for_user(int(uid), method, 8)
            ids = list(r.AttractionId)
            assert len(ids) == len(set(ids)) == 8 and not (set(ids) & seen), (uid, method)
            assert list(r.Rank) == list(range(1, 9))


def test_catalogue_suggestions_deduplicated(ctx):
    _, att, m = ctx
    r = m["recommender"].recommend_for_preferences(preferred_groups=["Beach"], k=3, include_catalogue=True)
    cat = r[r.Evidence == "Unrated catalogue entry"]
    assert len(cat) > 0 and not cat.duplicated(["Attraction", "Destination"]).any()
    assert (cat["Avg rating"].isna()).all()      # never fabricates ratings for unrated entries


def test_cold_start_and_unknown_user(ctx):
    _, _, m = ctx
    rec = m["recommender"]
    r = rec.recommend_for_preferences(preferred_types=["Beaches"], visit_mode="Family", region="Western Europe", k=5)
    assert len(r) == 5 and r.Attraction.is_unique
    r0 = rec.recommend_for_preferences(k=5)         # no preferences at all must still work
    assert len(r0) == 5
    with pytest.raises(KeyError):
        rec.recommend_for_user(-5)


def test_ranking_metrics_math():
    mm = ranking_metrics(np.array([1, 2, 6, 20]), ks=(5,))
    assert mm["HitRate@5"] == 0.5 and abs(mm["Precision@5"] - 0.1) < 1e-9
    assert abs(mm["MAP@5"] - (1 + 0.5) / 4) < 1e-9


def test_saved_metrics_are_consistent():
    from src.evaluation import load_json
    from src.config import METRICS_DIR
    r = load_json(METRICS_DIR / "regression_metrics.json")
    best = next(x for x in r["models"] if x["model"] == r["best_model"])
    assert best["cv_RMSE"] == min(x["cv_RMSE"] for x in r["models"])       # selected on CV, not on test
    assert abs(best["test_RMSE"] ** 2 - best["test_MSE"]) < 1e-6
