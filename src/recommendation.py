"""Recommendation engine: popularity, item-based CF, user-based CF, content-based, hybrid + cold start.

Evaluation protocol (see ``evaluate_recommender``): for every eligible user (>= 2 distinct attractions, at least one
rated >= 4) one *liked* attraction is held out (all of the user's rows for it are removed from the training data).
All models are fitted on the remaining interactions and must rank the held-out attraction among the attractions the
user has not visited in the training data. Hybrid weights are tuned on a validation subset of users and every
reported number comes from a disjoint test subset of users.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import MODE_ORDER, RANDOM_STATE

LIKE_THRESHOLD = 4
METHODS = ["popularity", "item_cf", "user_cf", "content", "hybrid"]
METHOD_LABELS = {"popularity": "Popularity baseline", "item_cf": "Collaborative - item-based",
                 "user_cf": "Collaborative - user-based", "content": "Content-based", "hybrid": "Hybrid (CF + content + popularity)"}
DEFAULT_HYBRID_WEIGHTS = {"item_cf": 0.25, "user_cf": 0.25, "content": 0.25, "popularity": 0.25}


def _cap(t: str) -> str:
    return t[:1].upper() + t[1:]


def _minmax_rows(S: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Row-wise min-max over valid (unvisited) columns; invalid -> -inf-like (-1)."""
    S = np.where(valid, S, np.nan)
    lo = np.nanmin(np.where(valid, S, np.inf), axis=1, keepdims=True)
    hi = np.nanmax(np.where(valid, S, -np.inf), axis=1, keepdims=True)
    rng = np.where(hi - lo > 1e-12, hi - lo, 1.0)
    out = (S - lo) / rng
    out = np.where(np.isnan(out), 0.0, out)
    return np.where(valid, out, -1.0)


@dataclass
class HybridRecommender:
    k_neighbors: int = 50
    weights: dict = None

    # ------------------------------------------------------------------ fitting
    def fit(self, interactions: pd.DataFrame, attractions: pd.DataFrame):
        """interactions: UserId, AttractionId, Rating (+ VisitModeName, UserRegion, UserCountry for cold start).
        attractions: master table (all catalogue rows); only attractions with ratings enter the CF matrix."""
        self.weights = dict(self.weights or DEFAULT_HYBRID_WEIGHTS)
        inter = interactions.copy()
        self.items_ = np.array(sorted(inter.AttractionId.unique()))
        self.item_pos_ = {a: i for i, a in enumerate(self.items_)}
        users = np.array(sorted(inter.UserId.unique()))
        self.user_pos_ = {u: i for i, u in enumerate(users)}
        self.users_ = users
        ui = inter.UserId.map(self.user_pos_).to_numpy()
        ii = inter.AttractionId.map(self.item_pos_).to_numpy()
        agg = inter.groupby([ui, ii]).Rating.mean()
        R = np.zeros((len(users), len(self.items_)), dtype=np.float32)
        R[agg.index.get_level_values(0), agg.index.get_level_values(1)] = agg.values
        self.R_ = R
        self.n_users_ = len(users)
        self.catalogue_ = attractions.copy()
        info = attractions.set_index("AttractionId")
        self.item_info_ = info.loc[self.items_]

        # popularity & quality
        self.visits_ = inter.groupby("AttractionId").size().reindex(self.items_).fillna(0).to_numpy(float)
        g = inter.Rating.mean()
        s = inter.groupby("AttractionId").Rating.agg(["sum", "count"]).reindex(self.items_)
        self.bayes_avg_ = ((s["sum"] + 20 * g) / (s["count"] + 20)).to_numpy(float)   # shrinks small-sample means
        self.raw_avg_ = (s["sum"] / s["count"]).to_numpy(float)
        self.global_mean_ = float(g)

        # item-item cosine on rating vectors
        norms = np.linalg.norm(R, axis=0, keepdims=True)
        Rn = R / np.where(norms > 0, norms, 1)
        self.item_sim_ = (Rn.T @ Rn).astype(np.float32)
        np.fill_diagonal(self.item_sim_, 0.0)
        # normalised user rows for user-based CF
        un = np.linalg.norm(R, axis=1, keepdims=True)
        self.Rn_users_ = R / np.where(un > 0, un, 1)

        # content features: fine type, type group, destination
        feats = pd.concat([pd.get_dummies(self.item_info_.AttractionType, prefix="type") * 1.0,
                           pd.get_dummies(self.item_info_.AttractionTypeGroup, prefix="group") * 0.5,
                           pd.get_dummies(self.item_info_.AttractionDestination, prefix="dest") * 0.5], axis=1)
        self.feature_names_ = list(feats.columns)
        F = feats.to_numpy(np.float32)
        self.F_ = F / np.where(np.linalg.norm(F, axis=1, keepdims=True) > 0, np.linalg.norm(F, axis=1, keepdims=True), 1)

        # cold-start affinities (lift of visiting item i given visit mode / origin region / origin country)
        self.mode_lift_ = self._lift(inter, "VisitModeName")
        self.region_lift_ = self._lift(inter, "UserRegion")
        self.country_lift_ = self._lift(inter, "UserCountry", min_rows=100)
        return self

    def _lift(self, inter: pd.DataFrame, col: str, min_rows: int = 50) -> dict:
        if col not in inter:
            return {}
        overall = inter.groupby("AttractionId").size().reindex(self.items_).fillna(0).to_numpy(float)
        overall = (overall + 1) / (overall + 1).sum()
        out = {}
        for key, g in inter.groupby(col):
            if len(g) < min_rows:
                continue
            c = g.groupby("AttractionId").size().reindex(self.items_).fillna(0).to_numpy(float)
            p = (c + overall * 20) / (c.sum() + 20)            # shrink towards global distribution
            out[key] = (p / overall).astype(np.float32)
        return out

    # ------------------------------------------------------------------ component scores
    def _components(self, Rrows: np.ndarray, self_idx: np.ndarray | None = None) -> dict:
        """Raw (un-normalised) score matrices for the given user rows (n x items)."""
        n = len(Rrows)
        w = Rrows / 5.0
        comp = {"popularity": np.tile(self.visits_ / max(self.visits_.max(), 1), (n, 1)),
                "item_cf": w @ self.item_sim_.T}
        # user-based CF (chunked)
        nr = np.linalg.norm(Rrows, axis=1, keepdims=True)
        Rn = Rrows / np.where(nr > 0, nr, 1)
        uc = np.zeros((n, len(self.items_)), dtype=np.float32)
        Rw = self.R_ / 5.0
        k = min(self.k_neighbors, self.n_users_ - 2)
        for start in range(0, n, 400):
            sl = slice(start, min(start + 400, n))
            sims = Rn[sl] @ self.Rn_users_.T
            if self_idx is not None:
                rows = np.arange(sims.shape[0])
                ok = self_idx[sl] >= 0
                sims[rows[ok], self_idx[sl][ok]] = 0.0
            idx = np.argpartition(-sims, k, axis=1)[:, :k]
            top = np.take_along_axis(sims, idx, axis=1)
            uc[sl] = np.einsum("nk,nki->ni", top, Rw[idx])
        comp["user_cf"] = uc
        # content-based: rating-weighted profile of visited items vs item features
        prof = (w ** 2) @ self.F_
        pn = np.linalg.norm(prof, axis=1, keepdims=True)
        comp["content"] = (prof / np.where(pn > 0, pn, 1)) @ self.F_.T
        return comp

    def _combine(self, comp: dict, valid: np.ndarray, method: str, weights: dict | None = None) -> np.ndarray:
        tie = 1e-6 * (self.visits_ / self.visits_.max())[None, :]          # deterministic popularity tie-break
        if method != "hybrid":
            return np.where(valid, comp[method] + tie, -np.inf)
        wts = weights or self.weights
        total = np.zeros_like(comp["popularity"], dtype=np.float64)
        for m, wt in wts.items():
            if wt:
                total += wt * _minmax_rows(comp[m], valid)
        return np.where(valid, total + tie, -np.inf)

    # ------------------------------------------------------------------ user-facing API
    def user_history(self, user_id: int) -> pd.DataFrame:
        if user_id not in self.user_pos_:
            return pd.DataFrame(columns=["AttractionId", "Attraction", "Type", "Destination", "Your rating"])
        row = self.R_[self.user_pos_[user_id]]
        idx = np.where(row > 0)[0]
        info = self.item_info_.iloc[idx]
        return pd.DataFrame({"AttractionId": self.items_[idx], "Attraction": info.Attraction.values, "Type": info.AttractionType.values,
                             "Destination": info.AttractionDestination.values, "Your rating": row[idx]}
                            ).sort_values("Your rating", ascending=False).reset_index(drop=True)

    def has_user(self, user_id: int) -> bool:
        return user_id in self.user_pos_

    def recommend_for_user(self, user_id: int, method: str = "hybrid", k: int = 10,
                           include_catalogue: bool = False, catalogue_country: str | None = None) -> pd.DataFrame:
        if user_id not in self.user_pos_:
            raise KeyError(f"Unknown user {user_id}")
        pos = self.user_pos_[user_id]
        Rrow = self.R_[pos:pos + 1]
        valid = Rrow == 0
        comp = self._components(Rrow, self_idx=np.array([pos]))
        if Rrow.sum() == 0:      # no history -> cold start path
            method = "popularity"
        S = self._combine(comp, valid, method)[0]
        order = [i for i in np.argsort(-S) if np.isfinite(S[i])][:k]
        visited = np.where(Rrow[0] > 0)[0]
        rows = []
        for r, i in enumerate(order, 1):
            rows.append(self._row(r, i, S[i], self._explain_user(i, visited, Rrow[0], comp, method), method))
        out = pd.DataFrame(rows)
        if include_catalogue:
            out = pd.concat([out, self._catalogue_recs(visited, Rrow[0], catalogue_country, k, start_rank=len(out) + 1)], ignore_index=True)
        return out

    def _row(self, rank, i, score, why, method):
        info = self.item_info_.iloc[i]
        return {"Rank": rank, "AttractionId": int(self.items_[i]), "Attraction": info.Attraction, "Type": info.AttractionType,
                "Destination": info.AttractionDestination, "Address": info.AttractionAddress,
                "Avg rating": round(float(self.raw_avg_[i]), 2), "Visits in data": int(self.visits_[i]),
                "Score": round(float(score), 4), "Method": METHOD_LABELS.get(method, method), "Why recommended": why,
                "Evidence": "Rated attraction"}

    def _explain_user(self, i, visited, rrow, comp, method) -> str:
        name = self.item_info_.Attraction.iloc[i]
        parts = []
        if len(visited):
            if method in ("item_cf", "hybrid"):
                contrib = self.item_sim_[i, visited] * rrow[visited]
                j = visited[int(np.argmax(contrib))]
                if contrib.max() > 0:
                    parts.append(f"visitors of '{self.item_info_.Attraction.iloc[j]}' (which you rated {rrow[j]:.0f}) often also rate this place "
                                 f"(item similarity {self.item_sim_[i, j]:.2f})")
            if method in ("content", "hybrid"):
                sims = self.F_[visited] @ self.F_[i]
                j = visited[int(np.argmax(sims))]
                if sims.max() > 0.3:
                    shared = self.item_info_.AttractionType.iloc[i] if self.item_info_.AttractionType.iloc[j] == self.item_info_.AttractionType.iloc[i] \
                        else self.item_info_.AttractionDestination.iloc[i]
                    parts.append(f"similar to '{self.item_info_.Attraction.iloc[j]}' you visited (shared: {shared})")
            if method in ("user_cf", "hybrid"):
                parts.append("travellers with a similar visiting history rated it well")
        if method in ("popularity", "hybrid") or not parts:
            parts.append(f"popular ({int(self.visits_[i]):,} visits) with an average rating of {self.raw_avg_[i]:.2f}")
        return _cap("; ".join(parts[:3])) + "."

    # ---- cold start (new user) -------------------------------------------------
    def recommend_for_preferences(self, preferred_types: list[str] | None = None, preferred_groups: list[str] | None = None,
                                  destinations: list[str] | None = None, visit_mode: str | None = None,
                                  region: str | None = None, country: str | None = None,
                                  liked_attractions: list[int] | None = None, k: int = 10,
                                  include_catalogue: bool = False, catalogue_country: str | None = None) -> pd.DataFrame:
        """Cold-start recommendations from stated preferences only (no rating history required)."""
        m = len(self.items_)
        valid = np.ones((1, m), dtype=bool)
        liked = [self.item_pos_[a] for a in (liked_attractions or []) if a in self.item_pos_]
        comp, wts, reasons = {}, {}, {}
        info = self.item_info_
        want = np.zeros(m)
        if preferred_types:
            want += info.AttractionType.isin(preferred_types).to_numpy(float)
        if preferred_groups:
            want += 0.5 * info.AttractionTypeGroup.isin(preferred_groups).to_numpy(float)
        if destinations:
            want += 0.5 * info.AttractionDestination.isin(destinations).to_numpy(float)
        if want.any():
            comp["pref"] = want[None, :]; wts["pref"] = 0.35
        if liked:
            Rl = np.zeros((1, m), dtype=np.float32); Rl[0, liked] = 5.0
            valid[0, liked] = False
            c = self._components(Rl)
            comp["liked_cf"] = c["item_cf"]; comp["liked_content"] = c["content"]
            wts["liked_cf"] = 0.2; wts["liked_content"] = 0.2
        comp["quality"] = self.bayes_avg_[None, :]; wts["quality"] = 0.2
        comp["popularity"] = (self.visits_ / self.visits_.max())[None, :]; wts["popularity"] = 0.1
        if visit_mode in self.mode_lift_:
            comp["mode"] = self.mode_lift_[visit_mode][None, :]; wts["mode"] = 0.15
        loc = None
        if country in self.country_lift_:
            comp["origin"] = self.country_lift_[country][None, :]; wts["origin"] = 0.15; loc = f"visitors from {country}"
        elif region in self.region_lift_:
            comp["origin"] = self.region_lift_[region][None, :]; wts["origin"] = 0.15; loc = f"visitors from {region}"
        total = np.zeros((1, m))
        for key, wt in wts.items():
            total += wt * _minmax_rows(comp[key], valid)
        total = np.where(valid, total + 1e-6 * (self.visits_ / self.visits_.max())[None, :], -np.inf)[0]
        order = [i for i in np.argsort(-total) if np.isfinite(total[i])][:k]
        rows = []
        for r, i in enumerate(order, 1):
            why = []
            if want[i] > 0:
                why.append("matches your preferred " + ("/".join(sorted(set(
                    ([info.AttractionType.iloc[i]] if preferred_types and info.AttractionType.iloc[i] in preferred_types else []) +
                    ([info.AttractionDestination.iloc[i]] if destinations and info.AttractionDestination.iloc[i] in destinations else []) +
                    ([info.AttractionTypeGroup.iloc[i]] if preferred_groups and info.AttractionTypeGroup.iloc[i] in preferred_groups else [])))) or "interests"))
            if liked and comp["liked_cf"][0, i] > 0:
                why.append("visitors of the attractions you liked also visit it")
            if "mode" in comp and comp["mode"][0, i] > 1.1:
                why.append(f"over-represented among {visit_mode.lower()} travellers ({comp['mode'][0, i]:.1f}x typical)")
            if "origin" in comp and comp["origin"][0, i] > 1.1:
                why.append(f"popular with {loc} ({comp['origin'][0, i]:.1f}x typical)")
            why.append(f"{self.raw_avg_[i]:.2f} average rating over {int(self.visits_[i]):,} visits")
            rows.append(self._row(r, i, total[i], _cap("; ".join(why[:4])) + ".", "cold_start"))
        out = pd.DataFrame(rows)
        if not out.empty:
            out["Method"] = "Cold-start (preferences + context)"
        if include_catalogue:
            groups = set(preferred_groups or [])
            if preferred_types:
                groups |= {g for g in info.loc[info.AttractionType.isin(preferred_types), "AttractionTypeGroup"].unique()}
            extra = self._catalogue_recs([], np.zeros(m), catalogue_country, k, start_rank=len(out) + 1, groups=groups or None)
            out = pd.concat([out, extra], ignore_index=True)
        return out

    def _catalogue_recs(self, visited, rrow, country, k, start_rank, groups=None) -> pd.DataFrame:
        """Unrated catalogue rows (no visitor ratings exist): matched on type group and optional country. De-duplicated."""
        cat = self.catalogue_[~self.catalogue_.HasTransactions & ~self.catalogue_.IsDuplicateNameInCity]
        if groups is None:
            if len(visited):
                groups = set(self.item_info_.AttractionTypeGroup.iloc[visited].unique())
            else:
                groups = None
        if groups:
            cat = cat[cat.AttractionTypeGroup.isin(groups)]
        if country:
            cat = cat[cat.AttractionCountry == country]
        cat = cat.sort_values(["AttractionCountry", "CityName", "Attraction"]).head(max(k, 1))
        rows = []
        for n, (_, r) in enumerate(cat.iterrows(), start_rank):
            rows.append({"Rank": n, "AttractionId": int(r.AttractionId), "Attraction": r.Attraction, "Type": f"{r.AttractionTypeGroup} (group)",
                         "Destination": f"{r.CityName}, {r.AttractionCountry}", "Address": r.AttractionAddress, "Avg rating": np.nan,
                         "Visits in data": 0, "Score": np.nan, "Method": "Content match (unrated catalogue)",
                         "Why recommended": f"Same attraction group ({r.AttractionTypeGroup}) as your interests; the catalogue has no visitor ratings for it, so it is unvalidated.",
                         "Evidence": "Unrated catalogue entry"})
        return pd.DataFrame(rows)

    def rating_predict(self, Rrows: np.ndarray, target_idx: np.ndarray) -> np.ndarray:
        """Item-kNN rating prediction for (user, item) pairs: similarity-weighted mean of the user's own other ratings."""
        out = np.full(len(Rrows), self.bayes_avg_.mean())
        for n, (row, t) in enumerate(zip(Rrows, target_idx)):
            rated = np.where(row > 0)[0]
            if len(rated):
                s = np.clip(self.item_sim_[t, rated], 0, None)
                if s.sum() > 0:
                    out[n] = (s * row[rated]).sum() / s.sum() * 0.5 + 0.5 * self.bayes_avg_[t]   # blend with item prior
                else:
                    out[n] = self.bayes_avg_[t]
            else:
                out[n] = self.bayes_avg_[t]
        return out


# =====================================================================================
# Evaluation
# =====================================================================================
def ranking_metrics(ranks: np.ndarray, ks=(5, 10)) -> dict:
    """ranks: 1-based rank of the single held-out relevant item per user."""
    out = {}
    for k in ks:
        hit = (ranks <= k).astype(float)
        out[f"Precision@{k}"] = float(hit.mean() / k)
        out[f"Recall@{k}"] = float(hit.mean())                       # one relevant item per user => recall == hit-rate
        out[f"HitRate@{k}"] = float(hit.mean())
        out[f"MAP@{k}"] = float(np.where(ranks <= k, 1.0 / ranks, 0).mean())
        out[f"NDCG@{k}"] = float(np.where(ranks <= k, 1.0 / np.log2(ranks + 1), 0).mean())
    out["MRR"] = float((1.0 / ranks).mean())
    out["MeanRank"] = float(ranks.mean())
    return out


def _ranks(S: np.ndarray, valid: np.ndarray, held: np.ndarray) -> np.ndarray:
    s_h = S[np.arange(len(S)), held]
    better = ((S > s_h[:, None]) & valid).sum(axis=1)
    return better + 1


def evaluate_recommender(interactions: pd.DataFrame, attractions: pd.DataFrame, seed: int = RANDOM_STATE,
                         verbose: bool = True) -> tuple[dict, "HybridRecommender"]:
    rng = np.random.RandomState(seed)
    inter = interactions.copy()
    per = inter.groupby(["UserId", "AttractionId"]).Rating.mean().reset_index()
    cnt = per.groupby("UserId").size()
    liked = per[per.Rating >= LIKE_THRESHOLD]
    eligible = sorted(set(cnt[cnt >= 2].index) & set(liked.UserId))
    held = (liked[liked.UserId.isin(eligible)].groupby("UserId").AttractionId
            .apply(lambda s: int(rng.choice(s.values))).rename("held").reset_index())
    held = held.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    n_val = int(0.3 * len(held))
    val_users, test_users = held.iloc[:n_val], held.iloc[n_val:]

    drop = set(zip(held.UserId, held.held))
    mask = ~pd.Series(list(zip(inter.UserId, inter.AttractionId))).isin(drop).to_numpy()
    train_inter = inter[mask]
    model = HybridRecommender().fit(train_inter, attractions)

    def prep(frame):
        pos = frame.UserId.map(model.user_pos_).to_numpy()
        Rrows = model.R_[pos]
        held_idx = frame.held.map(model.item_pos_).to_numpy()
        valid = Rrows == 0
        return pos, Rrows, held_idx, valid, model._components(Rrows, self_idx=pos)

    # tune hybrid weights on validation users
    v = prep(val_users)
    best_w, best_map = None, -1
    grid = [w for w in itertools.product([0, .25, .5, .75, 1.0], repeat=4) if abs(sum(w) - 1) < 1e-9 or sum(w) == 1.0]
    grid = [w for w in itertools.product([0, 1, 2, 3], repeat=4) if sum(w) > 0]
    for w in grid:
        tot = sum(w)
        wd = dict(zip(["item_cf", "user_cf", "content", "popularity"], [x / tot for x in w]))
        S = model._combine(v[4], v[3], "hybrid", wd)
        mp = ranking_metrics(_ranks(S, v[3], v[2]), ks=(10,))["MAP@10"]
        if mp > best_map:
            best_map, best_w = mp, wd
    model.weights = best_w

    t = prep(test_users)
    results = {}
    for method in METHODS:
        S = model._combine(t[4], t[3], method)
        results[method] = ranking_metrics(_ranks(S, t[3], t[2]))
    rnd = np.random.RandomState(seed).rand(*t[3].shape)
    results["random"] = ranking_metrics(_ranks(np.where(t[3], rnd, -np.inf), t[3], t[2]))
    # cold-start protocol: no history, only visit mode (of the held-out visit) and origin region/country
    meta = interactions.drop_duplicates(["UserId"]).set_index("UserId")[["UserRegion", "UserCountry"]]
    mode_of = interactions.sort_values("TransactionId").drop_duplicates(["UserId", "AttractionId"]).set_index(["UserId", "AttractionId"]).VisitModeName
    ranks_cs = []
    for u, h in zip(test_users.UserId, test_users.held):
        recs = model.recommend_for_preferences(visit_mode=mode_of.get((u, h)), region=meta.loc[u, "UserRegion"],
                                               country=meta.loc[u, "UserCountry"], k=len(model.items_))
        ids = list(recs.AttractionId)
        ranks_cs.append(ids.index(h) + 1 if h in ids else len(ids))
    results["cold_start_context_only"] = ranking_metrics(np.array(ranks_cs))

    # rating-prediction RMSE on held-out (item-kNN vs item-mean baseline), all eligible test users
    true_r = per.set_index(["UserId", "AttractionId"]).Rating
    y = np.array([true_r[(u, h)] for u, h in zip(test_users.UserId, test_users.held)])
    pred = model.rating_predict(t[1], t[2])
    base = model.bayes_avg_[t[2]]
    rmse = {"item_knn_blend_RMSE": float(np.sqrt(np.mean((y - pred) ** 2))), "item_mean_baseline_RMSE": float(np.sqrt(np.mean((y - base) ** 2)))}

    summary = {
        "protocol": "Leave-one-liked-item-out per user (rating >= 4); rank among attractions unseen in training; hybrid weights tuned on validation users; metrics on disjoint test users.",
        "n_users_total": int(per.UserId.nunique()), "n_eligible_users": len(held), "n_validation_users": len(val_users),
        "n_test_users": len(test_users), "n_candidate_items": int(len(model.items_)),
        "hybrid_weights": best_w, "validation_MAP@10_of_best_weights": float(best_map),
        "k_neighbors": model.k_neighbors, "metrics": results, "rating_prediction": rmse,
        "random_expected_precision@5": 5 / (len(model.items_) - 1) / 5,
        "note": "Only 30 attractions have ratings, so with K=10 a random ranking already retrieves the held-out item about 1/3 of the time; compare methods against the random and popularity baselines, not against 0.",
    }
    if verbose:
        for m, r in results.items():
            print(f"[recsys] {m:26s} P@5={r['Precision@5']:.3f} HR@5={r['HitRate@5']:.3f} MAP@10={r['MAP@10']:.3f} NDCG@10={r['NDCG@10']:.3f}")
    # final deployed model: fitted on ALL interactions with the tuned hybrid weights
    final = HybridRecommender(weights=best_w).fit(interactions, attractions)
    return summary, final
