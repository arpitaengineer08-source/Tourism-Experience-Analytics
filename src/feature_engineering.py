"""Feature engineering: consolidated analytic dataset + leakage-safe history features."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import MODE_ORDER, SEASON_BY_MONTH


def build_analytic_dataset(cleaned: dict) -> pd.DataFrame:
    """Join transactions with user geography, attraction and visit-mode information."""
    tx = cleaned["transactions"].copy()
    users = cleaned["users"]
    city = cleaned["city"].rename(columns={"CityName": "UserCity", "CountryId": "CityCountryId"})
    ctry = cleaned["country"].rename(columns={"Country": "UserCountry", "RegionId": "CountryRegionId"})
    reg = cleaned["region"].rename(columns={"Region": "UserRegion"})[["RegionId", "UserRegion"]]
    cont = cleaned["continent"].rename(columns={"Continent": "UserContinent"})
    modes = cleaned["mode"].rename(columns={"VisitModeId": "VisitMode", "VisitMode": "VisitModeName"})
    att = cleaned["attractions"][[
        "AttractionId", "Attraction", "AttractionAddress", "AttractionTypeId", "AttractionType", "AttractionTypeGroup",
        "AttractionCityId", "CityName", "AttractionDestination", "AttractionCountry", "AttractionContinent"]].rename(
        columns={"CityName": "AttractionCity"})

    df = (tx.merge(users, on="UserId", how="left")
          .merge(cont, on="ContinentId", how="left")
          .merge(reg, on="RegionId", how="left")
          .merge(ctry[["CountryId", "UserCountry"]], on="CountryId", how="left")
          .merge(city[["CityId", "UserCity"]], on="CityId", how="left")
          .merge(modes, on="VisitMode", how="left")
          .merge(att, on="AttractionId", how="left"))
    df["VisitSeason"] = df.VisitMonth.map(SEASON_BY_MONTH)
    df["VisitQuarter"] = ((df.VisitMonth - 1) // 3 + 1).astype(int)
    df["IsDomesticVisitor"] = (df.UserCountry == df.AttractionCountry).astype(int)
    df["UserCountryRegion"] = df.UserRegion + " / " + df.UserCountry
    # Descriptive (whole-data) aggregates for EDA/SQL/app; the models re-compute these on the training split only.
    g = df.groupby("UserId")
    df["UserTotalVisits"] = g.Rating.transform("size")
    df["UserAvgRating"] = g.Rating.transform("mean")
    df["UserDistinctAttractions"] = g.AttractionId.transform("nunique")
    span = g.VisitDate.transform("max") - g.VisitDate.transform("min")
    df["UserActiveMonths"] = (span.dt.days // 30 + 1).astype(int)
    df["UserTravelFrequency"] = df.UserTotalVisits / df.UserActiveMonths
    ga = df.groupby("AttractionId")
    df["AttractionVisitCount"] = ga.Rating.transform("size")
    df["AttractionAvgRating"] = ga.Rating.transform("mean")
    df["AttractionPopularityRank"] = df.AttractionVisitCount.rank(method="dense", ascending=False).astype(int)
    return df


def add_prior_mode_history(df: pd.DataFrame) -> pd.DataFrame:
    """Per-row history of the *same user's earlier* visits (strictly earlier month).

    Produces PriorVisits and PriorShare_<mode> columns. Uses only information that would be
    known before the visit (no current-row target), hence it is leakage-safe.
    """
    cols = [f"c_{m}" for m in MODE_ORDER]
    base = df[["TransactionId", "UserId", "VisitDate", "VisitModeName"]].copy()
    for m in MODE_ORDER:
        base[f"c_{m}"] = (base.VisitModeName == m).astype(int)
    monthly = base.groupby(["UserId", "VisitDate"])[cols].sum().sort_index()
    prior = monthly.groupby(level=0).cumsum() - monthly          # counts from strictly earlier months
    prior["PriorVisits"] = prior[cols].sum(axis=1)
    res = base[["TransactionId", "UserId", "VisitDate"]].merge(prior.reset_index(), on=["UserId", "VisitDate"], how="left")
    for m in MODE_ORDER:
        res[f"PriorShare_{m}"] = np.where(res.PriorVisits > 0, res[f"c_{m}"] / res.PriorVisits.replace(0, np.nan), 0.0)
    return res[["TransactionId", "PriorVisits"] + [f"PriorShare_{m}" for m in MODE_ORDER]]


def user_history_for_inference(analytic: pd.DataFrame, user_id: int) -> dict:
    """Mode shares over *all* known visits of one existing user (for app inference)."""
    h = analytic[analytic.UserId == user_id]
    out = {"PriorVisits": float(len(h))}
    for m in MODE_ORDER:
        out[f"PriorShare_{m}"] = float((h.VisitModeName == m).mean()) if len(h) else 0.0
    return out


def add_model_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Row-level (stateless) model features. Applied identically at training and inference time."""
    df = df.copy()
    df["AttractionId"] = df["AttractionId"].astype(int).astype(str)
    month = df["VisitMonth"].astype(float)
    df["MonthSin"] = np.sin(2 * np.pi * month / 12)
    df["MonthCos"] = np.cos(2 * np.pi * month / 12)
    df["VisitSeason"] = df["VisitMonth"].astype(int).map(SEASON_BY_MONTH)
    return df
