import numpy as np
import pandas as pd
import pytest

from src.data_cleaning import run_cleaning
from src.data_loader import check_raw_files, load_raw
from src.feature_engineering import add_model_columns, add_prior_mode_history, build_analytic_dataset
from src.preprocessing import HistoryFeatureAdder


@pytest.fixture(scope="module")
def cleaned():
    raw = load_raw()
    c, log = run_cleaning(raw)
    return raw, c, log


def test_raw_files_present():
    assert check_raw_files() == []


def test_cleaning_integrity(cleaned):
    raw, c, log = cleaned
    tx, users, att = c["transactions"], c["users"], c["attractions"]
    assert tx.Rating.between(1, 5).all() and tx.VisitMonth.between(1, 12).all()
    assert tx.TransactionId.is_unique and users.UserId.is_unique and att.AttractionId.is_unique
    assert tx.UserId.isin(users.UserId).all() and tx.AttractionId.isin(att.AttractionId).all()
    assert users.CityId.notna().all()
    assert len(tx) == len(raw["transaction"])            # nothing silently discarded
    assert len(att) == len(raw["updated_item"]) == 1698   # superset master retained in full
    assert set(raw["item"].AttractionId) <= set(att.AttractionId)


def test_location_correction_documented(cleaned):
    _, c, log = cleaned
    att = c["attractions"]
    fixed = att[att.LocationCorrected]
    assert len(fixed) == 30 and set(fixed.AttractionCountry) == {"Indonesia"}
    assert set(fixed.AttractionDestination) == {"Bali", "Malang", "Yogyakarta"}
    assert (fixed.AttractionCityIdOriginal.isin([1, 2, 3])).all()          # original ids preserved
    assert any("Cameroon" in e["check"] for e in log.entries)


def test_analytic_dataset_no_missing_keys(cleaned):
    _, c, _ = cleaned
    df = build_analytic_dataset(c)
    for col in ["UserContinent", "UserCountry", "AttractionType", "VisitModeName", "VisitSeason", "AttractionDestination"]:
        assert df[col].notna().all(), col
    assert len(df) == len(c["transactions"])


def test_prior_history_is_strictly_past(cleaned):
    _, c, _ = cleaned
    df = build_analytic_dataset(c)
    h = add_prior_mode_history(df).merge(df[["TransactionId", "UserId", "VisitDate"]], on="TransactionId")
    assert (h.PriorVisits >= 0).all()
    first = h.groupby("UserId").VisitDate.transform("min")
    assert (h.loc[h.VisitDate == first, "PriorVisits"] == 0).all()           # first month of a user => no history
    shares = h[[c for c in h.columns if c.startswith("PriorShare_")]].sum(axis=1)
    assert np.allclose(shares[h.PriorVisits > 0], 1.0)


def test_history_adder_is_leakage_safe_and_cold_start_safe():
    X = pd.DataFrame({"UserId": [1, 1, 2, 3] * 50, "AttractionId": ["10", "11", "10", "11"] * 50})
    y = pd.Series(np.tile([5, 1, 4, 2], 50), dtype=float)
    ad = HistoryFeatureAdder()
    tr = ad.fit_transform(X, y)
    # out-of-fold statistics must not equal an in-sample mean that includes the row's own rating for every row
    assert tr.UserAvgRatingHist.nunique() > 1
    te = ad.transform(pd.DataFrame({"UserId": [999], "AttractionId": ["10"]}))
    assert te.UserVisitsHist.iloc[0] == 0
    assert abs(te.UserAvgRatingHist.iloc[0] - ad.global_mean_) < 1e-9            # unseen user => global mean
