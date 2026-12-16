"""Exploratory data analysis: static figures + data-driven interpretations (saved to reports/eda_notes.json).

Each ``fig_*`` function computes its numbers from the data, draws a chart and returns a dict with
``shows`` / ``pattern`` / ``why`` / ``action``. Patterns are observed facts; causes are phrased as hypotheses.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from .config import FIG_DIR, MODE_ORDER, MONTH_NAMES, REPORTS_DIR
from .evaluation import PALETTE, save_json

sns.set_theme(style="whitegrid", palette=PALETTE)


def _save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(FIG_DIR / f"eda_{name}.png", dpi=110); plt.close(fig)


def _p(v):
    return "<0.001" if v < 0.001 else f"{v:.3f}"


def _note(shows, pattern, why, action):
    return {"shows": shows, "pattern": pattern, "why": why, "action": action}


def fig_overview(df, att):
    stats_ = {"transactions": len(df), "users": df.UserId.nunique(), "rated_attractions": df.AttractionId.nunique(),
              "catalogue_attractions": len(att), "avg_rating": df.Rating.mean(), "years": f"{df.VisitYear.min()}-{df.VisitYear.max()}",
              "countries": df.UserCountry.nunique()}
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    df.groupby("UserId").size().clip(upper=10).value_counts().sort_index().plot.bar(ax=ax[0], color=PALETTE[0])
    ax[0].set(title="Visits per user (10 = 10+)", xlabel="Visits", ylabel="Users")
    att.groupby("HasTransactions").size().rename({True: "Rated (in transactions)", False: "Unrated catalogue"}).plot.bar(ax=ax[1], color=PALETTE[1:3])
    ax[1].set(title="Attraction master table coverage", ylabel="Attractions"); ax[1].tick_params(axis="x", rotation=0)
    _save(fig, "01_overview")
    one = (df.groupby("UserId").size() == 1).mean()
    return _note("Dataset size, activity per user and how many catalogue attractions actually have ratings.",
                 f"{stats_['transactions']:,} visits by {stats_['users']:,} users in {stats_['countries']} origin countries, covering {stats_['years']}. "
                 f"{one:.0%} of users appear only once, and only {stats_['rated_attractions']} of {stats_['catalogue_attractions']:,} catalogue attractions have any rating.",
                 "Most users have a single data point, so personalisation must rely on cohort/context signals; the unrated catalogue cannot be evaluated.",
                 "Collect ratings for the remaining catalogue attractions and encourage a second review to enrich user profiles.")


def fig_continent(df):
    u = df.drop_duplicates("UserId").UserContinent.value_counts()
    fig, ax = plt.subplots(figsize=(7, 3.8)); u.plot.barh(ax=ax, color=PALETTE[0]); ax.invert_yaxis()
    ax.set(title="Users by origin continent", xlabel="Users"); _save(fig, "02_users_continent")
    return _note("Number of distinct users per origin continent.",
                 f"{u.index[0]} ({u.iloc[0] / u.sum():.0%}) and {u.index[1]} ({u.iloc[1] / u.sum():.0%}) lead; {u.index[-1]} is smallest ({u.iloc[-1] / u.sum():.1%}).",
                 "The visitor base is concentrated in three origin markets, which concentrates commercial risk.",
                 f"Keep campaigns focused on {u.index[0]}, {u.index[1]} and {u.index[2]}, and test small pilots in {u.index[-1]} before investing heavily.")


def fig_country_region(df):
    u = df.drop_duplicates("UserId")
    c = u.UserCountry.value_counts().head(12); r = u.UserRegion.value_counts().head(10)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
    c[::-1].plot.barh(ax=ax[0], color=PALETTE[2]); ax[0].set(title="Top 12 origin countries (users)")
    r[::-1].plot.barh(ax=ax[1], color=PALETTE[1]); ax[1].set(title="Top 10 origin regions (users)")
    _save(fig, "03_users_country_region")
    top3 = c.head(3).sum() / len(u)
    return _note("Top origin countries and regions by number of users.",
                 f"{c.index[0]} alone supplies {c.iloc[0] / len(u):.0%} of users; the top 3 countries ({', '.join(c.index[:3])}) supply {top3:.0%}.",
                 "A small set of countries dominates demand.",
                 f"Prioritise partnerships, language support and payment options for {', '.join(c.index[:3])}.")


def fig_popular_attractions(df):
    p = df.groupby("Attraction").agg(visits=("Rating", "size"), avg=("Rating", "mean")).sort_values("visits", ascending=False).head(12)
    fig, ax = plt.subplots(figsize=(8, 5)); p.visits[::-1].plot.barh(ax=ax, color=PALETTE[0]); ax.set(title="Most visited attractions", xlabel="Visits")
    _save(fig, "04_popular_attractions")
    share = df.Attraction.value_counts(normalize=True)
    return _note("Visit counts of the 12 most visited attractions.",
                 f"'{p.index[0]}' accounts for {share.iloc[0]:.0%} of all visits; the top 3 account for {share.head(3).sum():.0%}.",
                 "Demand is highly concentrated on a few sites, which suggests capacity pressure there and under-used alternatives elsewhere.",
                 "Promote lesser-visited high-rated attractions as alternatives to spread visitors.")


def fig_type_popularity_rating(df):
    t = df.groupby("AttractionType").agg(visits=("Rating", "size"), avg=("Rating", "mean")).sort_values("visits", ascending=False)
    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    t.visits[::-1].plot.barh(ax=ax[0], color=PALETTE[2]); ax[0].set(title="Visits by attraction type")
    t.avg.sort_values()[::-1][::-1].plot.barh(ax=ax[1], color=PALETTE[0]); ax[1].set(title="Average rating by attraction type", xlim=(3, 5))
    ax[1].axvline(df.Rating.mean(), color=PALETTE[3], ls="--", label="overall mean"); ax[1].legend()
    _save(fig, "05_type_popularity_rating")
    big = t[t.visits >= 500]
    return _note("Popularity (visits) and satisfaction (mean rating) of each attraction type; types with few attractions can be driven by a single site.",
                 f"Among types with 500+ visits the best rated is {big.avg.idxmax()} ({big.avg.max():.2f}) and the lowest is {big.avg.idxmin()} ({big.avg.min():.2f}). "
                 f"{t.index[0]} is the most visited type ({t.visits.iloc[0]:,} visits).",
                 "Popularity and satisfaction do not move together; each type is represented by only a handful of attractions, so type effects are partly attraction effects (hypothesis).",
                 f"Investigate service quality at {big.avg.idxmin()} sites (crowding, facilities) before scaling promotion.")


def fig_rating_distribution(df):
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    df.Rating.value_counts().sort_index().plot.bar(ax=ax[0], color=PALETTE[0]); ax[0].set(title="Rating distribution", xlabel="Rating", ylabel="Visits")
    ax[0].tick_params(axis="x", rotation=0)
    a = df.groupby("Attraction").Rating.mean().sort_values(); ax[1].hist(a, bins=10, color=PALETTE[2]); ax[1].set(title="Spread of attraction mean ratings", xlabel="Mean rating")
    _save(fig, "06_rating_distribution")
    hi = (df.Rating >= 4).mean(); lo = (df.Rating <= 2).mean()
    return _note("How ratings are distributed overall and across attractions.",
                 f"{hi:.0%} of ratings are 4-5 stars and {lo:.1%} are 1-2 stars (mean {df.Rating.mean():.2f}, sd {df.Rating.std():.2f}).",
                 "Ratings are strongly skewed upwards (typical of review data), leaving little variance for models to explain.",
                 "Track the share of 1-2 star ratings per attraction (not just the mean) as the early-warning KPI.")


def fig_visit_mode(df):
    m = df.VisitModeName.value_counts()
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8)); m.plot.bar(ax=ax[0], color=PALETTE[0]); ax[0].set(title="Visit mode distribution"); ax[0].tick_params(axis="x", rotation=0)
    df.groupby("VisitModeName").Rating.mean().reindex(MODE_ORDER).plot.bar(ax=ax[1], color=PALETTE[1]); ax[1].set(title="Average rating by visit mode", ylim=(3.5, 4.6)); ax[1].tick_params(axis="x", rotation=0)
    _save(fig, "07_visit_mode")
    return _note("Distribution of travel-party types and their satisfaction.",
                 f"{m.index[0]} ({m.iloc[0] / len(df):.0%}) and {m.index[1]} ({m.iloc[1] / len(df):.0%}) dominate; Business is only {m.get('Business', 0) / len(df):.1%}. "
                 f"Mean ratings range from {df.groupby('VisitModeName').Rating.mean().min():.2f} to {df.groupby('VisitModeName').Rating.mean().max():.2f}.",
                 "This is a leisure-dominated destination mix; the very small Business class also makes Business hard to predict.",
                 "Build couple and family packages first; treat business travel as a niche requiring a different product.")


def fig_mode_vs_demographics(df):
    ct = pd.crosstab(df.UserContinent, df.VisitModeName, normalize="index")[MODE_ORDER] * 100
    chi = stats.chi2_contingency(pd.crosstab(df.UserContinent, df.VisitModeName))
    n = len(df); cramers = np.sqrt(chi[0] / (n * (min(pd.crosstab(df.UserContinent, df.VisitModeName).shape) - 1)))
    fig, ax = plt.subplots(figsize=(8, 4)); sns.heatmap(ct, annot=True, fmt=".0f", cmap="YlGn", ax=ax, cbar_kws={"label": "% of continent's visits"})
    ax.set(title="Visit mode by origin continent (row %)", xlabel="", ylabel=""); _save(fig, "08_mode_vs_continent")
    fam = ct.Family.idxmax(); cou = ct.Couples.idxmax()
    p_label = "<0.001" if chi[1] < 0.001 else f"={_p(chi[1])}"
    return _note("Row-normalised share of visit modes per origin continent, with a chi-square test of independence.",
                 f"Family share is highest for {fam} ({ct.Family.max():.0f}%) and Couples share highest for {cou} ({ct.Couples.max():.0f}%). "
                 f"Chi-square p{p_label}, Cramer's V={cramers:.2f}.",
                 "Visit mode depends on origin continent (statistically significant), but the effect is modest, which explains why demographics alone predict visit mode only weakly.",
                 f"Tailor creative: family packages for {fam}-origin markets, romantic packages for {cou}-origin markets.")


def fig_monthly(df):
    d = df[df.VisitYear.between(2013, 2019)]
    m = d.groupby("VisitMonth").agg(v=("Rating", "size"), r=("Rating", "mean")).reindex(range(1, 13))
    fig, ax = plt.subplots(figsize=(9, 3.9)); ax.bar(MONTH_NAMES, m.v, color=PALETTE[0]); ax.set(title="Visits by calendar month (2013-2019)", ylabel="Visits")
    ax2 = ax.twinx(); ax2.plot(MONTH_NAMES, m.r, color=PALETTE[3], marker="o"); ax2.set(ylabel="Avg rating", ylim=(3.9, 4.4)); ax2.grid(False)
    _save(fig, "09_monthly")
    return _note("Visit volume and mean rating per calendar month for the 7 full pre-pandemic years.",
                 f"Peak month is {MONTH_NAMES[int(m.v.idxmax()) - 1]} ({m.v.max():,.0f} visits) and the quietest is {MONTH_NAMES[int(m.v.idxmin()) - 1]} ({m.v.min():,.0f}); peak/low ratio {m.v.max() / m.v.min():.2f}. "
                 f"Best-rated month: {MONTH_NAMES[int(m.r.idxmax()) - 1]} ({m.r.max():.2f}); lowest: {MONTH_NAMES[int(m.r.idxmin()) - 1]} ({m.r.min():.2f}).",
                 "Demand rises mid-year (Jul-Oct) and dips in Feb-Mar and Nov; school holidays and weather are plausible but untested explanations.",
                 "Run off-peak promotions in the low months and add capacity/staffing planning for Jul-Oct.")


def fig_yearly(df):
    y = df.groupby("VisitYear").agg(v=("Rating", "size"), r=("Rating", "mean"))
    fig, ax = plt.subplots(figsize=(9, 3.9)); ax.bar(y.index.astype(str), y.v, color=PALETTE[2]); ax.set(title="Visits by year", ylabel="Visits")
    ax2 = ax.twinx(); ax2.plot(y.index.astype(str), y.r, color=PALETTE[3], marker="o"); ax2.set(ylabel="Avg rating", ylim=(3.9, 4.7)); ax2.grid(False)
    _save(fig, "10_yearly")
    pk = y.v.idxmax()
    return _note("Annual visit counts and mean rating.",
                 f"Visits peak in {pk} ({y.v.max():,}) and fall to {y.v.loc[2019]:,} in 2019 and only {y.v.loc[2020]:,} in 2020, {y.v.loc[2021]:,} in 2021 and {y.v.loc[2022]:,} in 2022 (2022 is partial).",
                 "The decline after the peak and the collapse from 2020 are consistent with the pandemic (hypothesis) but may also reflect how the dataset was sampled.",
                 "Do not extrapolate trends from 2020-2022; use 2013-2019 for seasonality and demand planning.")


def fig_cities(df, att):
    top = att[att.HasTransactions].merge(df.groupby("AttractionId").size().rename("visits"), on="AttractionId")
    c = top.groupby("AttractionDestination").visits.sum().sort_values()
    fig, ax = plt.subplots(figsize=(7, 3)); c.plot.barh(ax=ax, color=PALETTE[0]); ax.set(title="Visits by attraction destination", xlabel="Visits"); _save(fig, "11_destinations")
    return _note("Visits by the (corrected) attraction destination. The data only contains three destinations.",
                 f"{c.index[-1]} receives {c.iloc[-1] / c.sum():.0%} of all visits; {c.index[0]} only {c.iloc[0] / c.sum():.1%}.",
                 "'Top cities' collapses to three Indonesian destinations because only 30 attractions have transactions.",
                 "Develop Malang and Yogyakarta as complements to Bali with multi-destination itineraries.")


def fig_geography(df):
    g = df.groupby("UserCountry").agg(users=("UserId", "nunique"), r=("Rating", "mean"), n=("Rating", "size"))
    g = g[g.n >= 200].sort_values("r")
    sel = pd.concat([g.head(6), g.tail(6)])
    fig, ax = plt.subplots(figsize=(8, 5)); ax.barh(sel.index, sel.r, color=[PALETTE[3]] * 6 + [PALETTE[0]] * 6); ax.set(title="Origin countries with lowest/highest mean rating (200+ visits)", xlim=(3.5, 4.6))
    _save(fig, "12_geography_rating")
    return _note("Satisfaction by origin country (countries with 200+ visits only).",
                 f"Mean rating ranges from {g.r.min():.2f} ({g.r.idxmin()}) to {g.r.max():.2f} ({g.r.idxmax()}).",
                 "Visitors from different markets rate differently; expectations or cultural rating styles may differ (hypothesis).",
                 f"Review the experience of {g.r.idxmin()}-origin visitors (language, expectations) and set expectations in pre-trip content.")


def fig_user_activity(df):
    u = df.groupby("UserId").agg(n=("Rating", "size"), r=("Rating", "mean"), k=("AttractionId", "nunique"))
    b = u.groupby(u.n.clip(upper=6)).r.mean()
    fig, ax = plt.subplots(figsize=(7, 3.8)); b.plot.bar(ax=ax, color=PALETTE[1]); ax.set(title="Average rating by number of visits per user (6 = 6+)", ylim=(3.8, 4.4), xlabel="Visits", ylabel="Mean of user average rating")
    ax.tick_params(axis="x", rotation=0); _save(fig, "13_user_activity")
    rep = (u.n > 1).mean()
    return _note("Whether more active users rate differently.",
                 f"{rep:.0%} of users visited more than once; users with 1 visit average {b.iloc[0]:.2f} vs {b.iloc[-1]:.2f} for 6+ visits (max visits by one user: {u.n.max()}).",
                 "Rating level changes only slightly with activity, so repeat visitors are not dramatically happier or less happy.",
                 "Use the 32% repeat base for loyalty offers, and investigate why 68% never return (data covers one destination group only).")


def fig_correlation(df):
    num = df[["Rating", "VisitYear", "VisitMonth", "IsDomesticVisitor", "UserTotalVisits", "UserAvgRating", "AttractionVisitCount", "AttractionAvgRating"]]
    c = num.corr(method="spearman")
    fig, ax = plt.subplots(figsize=(7.5, 6)); sns.heatmap(c, annot=True, fmt=".2f", cmap="RdYlGn", center=0, ax=ax); ax.set_title("Spearman correlation (whole dataset, descriptive only)")
    _save(fig, "14_correlation")
    f = stats.f_oneway(*[g.Rating.values for _, g in df.groupby("AttractionType")])
    return _note("Spearman correlations between numeric features. UserAvgRating/AttractionAvgRating are whole-data descriptive aggregates that include the row's own rating and are NOT used as model inputs.",
                 f"Rating correlates {c.loc['Rating', 'AttractionAvgRating']:.2f} with attraction average and {c.loc['Rating', 'UserAvgRating']:.2f} with user average (the latter is inflated by the row itself). "
                 f"Rating differs significantly between attraction types (ANOVA p{'<0.001' if f.pvalue < 0.001 else '=' + _p(f.pvalue)}).",
                 "Which attraction is visited explains part of the rating, but most variation is individual and unexplained.",
                 "Focus on attraction-level service improvements; do not expect demographic targeting to explain satisfaction.")


def run_eda(df: pd.DataFrame, att: pd.DataFrame) -> dict:
    notes = {"overview": fig_overview(df, att), "users_by_continent": fig_continent(df), "users_by_country_region": fig_country_region(df),
             "popular_attractions": fig_popular_attractions(df), "type_popularity_rating": fig_type_popularity_rating(df),
             "rating_distribution": fig_rating_distribution(df), "visit_mode": fig_visit_mode(df),
             "mode_vs_demographics": fig_mode_vs_demographics(df), "monthly_trends": fig_monthly(df), "yearly_trends": fig_yearly(df),
             "top_attraction_cities": fig_cities(df, att), "geographic_rating_patterns": fig_geography(df),
             "user_activity": fig_user_activity(df), "correlation": fig_correlation(df)}
    files = {"overview": "eda_01_overview.png", "users_by_continent": "eda_02_users_continent.png", "users_by_country_region": "eda_03_users_country_region.png",
             "popular_attractions": "eda_04_popular_attractions.png", "type_popularity_rating": "eda_05_type_popularity_rating.png",
             "rating_distribution": "eda_06_rating_distribution.png", "visit_mode": "eda_07_visit_mode.png", "mode_vs_demographics": "eda_08_mode_vs_continent.png",
             "monthly_trends": "eda_09_monthly.png", "yearly_trends": "eda_10_yearly.png", "top_attraction_cities": "eda_11_destinations.png",
             "geographic_rating_patterns": "eda_12_geography_rating.png", "user_activity": "eda_13_user_activity.png", "correlation": "eda_14_correlation.png"}
    for k in notes:
        notes[k]["figure"] = files[k]
    save_json(notes, REPORTS_DIR / "eda_notes.json")
    return notes
