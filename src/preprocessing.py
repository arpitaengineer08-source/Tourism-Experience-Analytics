"""Leakage-safe preprocessing pipelines shared by training and inference.

``HistoryFeatureAdder`` computes user/attraction aggregates *only from the training fold* (fit) and, for the
training rows themselves, uses leave-one-out statistics so a row's own rating never leaks into its features.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import MODE_ORDER

GEO_CAT = ["UserContinent", "UserRegion", "UserCountry", "UserCity"]
ATTR_CAT = ["AttractionId", "AttractionType", "AttractionDestination"]

REG_CAT = GEO_CAT + ATTR_CAT + ["VisitModeName", "VisitSeason"]
REG_NUM = ["VisitYear", "VisitMonth", "MonthSin", "MonthCos", "IsDomesticVisitor",
           "UserAvgRatingHist", "UserVisitsHist", "AttrAvgRatingHist", "AttrVisitsHist"]
REG_INPUT = ["UserId"] + REG_CAT + ["VisitYear", "VisitMonth", "MonthSin", "MonthCos", "IsDomesticVisitor"]

PRIOR_COLS = ["PriorVisits"] + [f"PriorShare_{m}" for m in MODE_ORDER]
CLF_CAT = GEO_CAT + ATTR_CAT + ["VisitSeason"]
CLF_NUM = ["VisitYear", "VisitMonth", "MonthSin", "MonthCos", "IsDomesticVisitor", "AttrVisitsHist"] + PRIOR_COLS
CLF_INPUT = CLF_CAT + ["VisitYear", "VisitMonth", "MonthSin", "MonthCos", "IsDomesticVisitor"] + PRIOR_COLS + ["UserId"]


class HistoryFeatureAdder(BaseEstimator, TransformerMixin):
    """Adds UserAvgRatingHist, UserVisitsHist, AttrAvgRatingHist, AttrVisitsHist (+ AttrVisitsHist only if no target).

    * ``fit`` learns user/attraction rating sums and visit counts from the TRAINING data only.
    * ``fit_transform`` (training rows) uses K-fold out-of-fold statistics, so a row's own rating never leaks into
      its own features (plain leave-one-out would let tree models decode the target).
    * ``transform`` (validation/test/inference rows) uses the statistics of the full training set; unseen users get
      the smoothed global mean and a visit count of 0 (cold start).
    use_target=False only adds the attraction popularity count - used for classification, where the current
    visit's rating is not available at prediction time.
    """

    def __init__(self, use_target: bool = True, user_smoothing: float = 2.0, attr_smoothing: float = 5.0,
                 n_folds: int = 5, random_state: int = 42):
        self.use_target = use_target
        self.user_smoothing = user_smoothing
        self.attr_smoothing = attr_smoothing
        self.n_folds = n_folds
        self.random_state = random_state

    @staticmethod
    def _agg(keys: pd.Series, y: np.ndarray):
        d = pd.DataFrame({"k": keys.to_numpy(), "y": y})
        g = d.groupby("k")["y"].agg(["sum", "count"])
        return g["sum"], g["count"]

    def fit(self, X, y=None):
        X = X.reset_index(drop=True)
        yy = np.asarray(y, dtype=float) if (self.use_target and y is not None) else np.zeros(len(X))
        self.global_mean_ = float(yy.mean()) if self.use_target else 0.0
        self.attr_sum_, self.attr_cnt_ = self._agg(X["AttractionId"].astype(str), yy)
        if "UserId" in X:
            self.user_sum_, self.user_cnt_ = self._agg(X["UserId"], yy)
        else:
            self.user_sum_ = self.user_cnt_ = pd.Series(dtype=float)
        self._yy = yy
        return self

    def _assemble(self, X, a_sum, a_cnt, u_sum, u_cnt):
        out = X.copy()
        out["AttrVisitsHist"] = a_cnt
        if self.use_target:
            g = self.global_mean_
            out["AttrAvgRatingHist"] = (a_sum + self.attr_smoothing * g) / (a_cnt + self.attr_smoothing)
            out["UserAvgRatingHist"] = (u_sum + self.user_smoothing * g) / (u_cnt + self.user_smoothing)
            out["UserVisitsHist"] = u_cnt
        return out

    def transform(self, X):
        X = X.reset_index(drop=True)
        a = X["AttractionId"].astype(str)
        a_cnt = a.map(self.attr_cnt_).fillna(0).to_numpy(float)
        a_sum = a.map(self.attr_sum_).fillna(0).to_numpy(float)
        if "UserId" in X:
            u_cnt = X["UserId"].map(self.user_cnt_).fillna(0).to_numpy(float)
            u_sum = X["UserId"].map(self.user_sum_).fillna(0).to_numpy(float)
        else:
            u_cnt = u_sum = np.zeros(len(X))
        return self._assemble(X, a_sum, a_cnt, u_sum, u_cnt)

    def fit_transform(self, X, y=None, **fit_params):
        self.fit(X, y)
        X = X.reset_index(drop=True)
        if not self.use_target:
            return self.transform(X)
        n, k = len(X), self.n_folds
        rng = np.random.RandomState(self.random_state)
        fold = rng.permutation(n) % k
        a = X["AttractionId"].astype(str).to_numpy()
        u = X["UserId"].to_numpy() if "UserId" in X else np.zeros(n)
        yy = self._yy
        a_sum, a_cnt, u_sum, u_cnt = (np.zeros(n) for _ in range(4))
        scale = k / (k - 1)
        for f in range(k):
            m = fold == f
            for keys, s_out, c_out in ((a, a_sum, a_cnt), (u, u_sum, u_cnt)):
                s_f, c_f = self._agg(pd.Series(keys[~m]), yy[~m])
                kk = pd.Series(keys[m])
                s_out[m] = kk.map(s_f).fillna(0).to_numpy(float) * scale
                c_out[m] = kk.map(c_f).fillna(0).to_numpy(float) * scale
        return self._assemble(X, a_sum, a_cnt, u_sum, u_cnt)


def _column_transformer(cat_cols, num_cols, min_freq=30):
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=min_freq, sparse_output=True), cat_cols),
        ("num", StandardScaler(), num_cols),
    ], sparse_threshold=0.3)


def make_pipeline(task: str, estimator) -> Pipeline:
    """task: 'regression' or 'classification'."""
    if task == "regression":
        steps = [("history", HistoryFeatureAdder(use_target=True)),
                 ("prep", _column_transformer(REG_CAT, REG_NUM)), ("model", estimator)]
    else:
        steps = [("history", HistoryFeatureAdder(use_target=False)),
                 ("prep", _column_transformer(CLF_CAT, CLF_NUM)), ("model", estimator)]
    return Pipeline(steps)


def feature_names(pipe: Pipeline) -> list[str]:
    return list(pipe.named_steps["prep"].get_feature_names_out())
