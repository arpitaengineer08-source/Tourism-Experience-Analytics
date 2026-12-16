"""Business insights computed from the data. Each insight separates observed fact from hypothesis."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import MONTH_NAMES, REPORTS_DIR
from .evaluation import load_json, save_json


def build_insights(df: pd.DataFrame, att: pd.DataFrame, metrics: dict | None = None) -> list[dict]:
    I = []
    overall = df.Rating.mean()
    # 1 hotspots
    vc = df.Attraction.value_counts()
    top3 = vc.head(3).sum() / len(df)
    I.append(dict(theme="Tourism hotspots", finding=f"'{vc.index[0]}' receives {vc.iloc[0] / len(df):.0%} of visits and the top 3 attractions {top3:.0%}.",
                  interpretation="Hypothesis: a few iconic sites act as anchors for itineraries, so crowding risk is concentrated there.",
                  impact="Over-reliance on anchor sites strains capacity and leaves other sites under-used.",
                  recommendation="Introduce timed tickets/off-peak incentives at the top sites and bundle them with lesser-visited, well-rated attractions.",
                  evidence=f"Visit shares from the transaction table; {len(vc)} rated attractions in total."))
    # 2 underperformers
    g = df.groupby("Attraction").agg(v=("Rating", "size"), r=("Rating", "mean"), low=("Rating", lambda s: (s <= 2).mean()))
    g = g[g.v >= 100]
    g["opp"] = g.v * (overall - g.r)
    u = g[g.r < overall].sort_values("opp", ascending=False).head(3)
    I.append(dict(theme="Underperforming attractions", finding="Highest-impact below-average attractions: " + "; ".join(f"{n} ({r.r:.2f} avg, {r.low:.0%} rated 1-2, {int(r.v):,} visits)" for n, r in u.iterrows()) + f". Overall average is {overall:.2f}.",
                  interpretation="Hypothesis: crowding, facilities or expectation gaps (e.g. weather-dependent beaches) drive lower scores; the data has no review text to confirm causes.",
                  impact="These sites combine large audiences with weaker satisfaction, so improvements reach many visitors.",
                  recommendation="Audit operations at these sites first, publish realistic expectations (best time to visit, crowd levels), and track the 1-2 star share quarterly.",
                  evidence="Opportunity score = visits x (overall mean - attraction mean), SQL query Q14."))
    # 3 seasonal
    d = df[df.VisitYear.between(2013, 2019)]
    m = d.groupby("VisitMonth").size()
    I.append(dict(theme="Seasonal demand", finding=f"Pre-pandemic demand peaks in {MONTH_NAMES[m.idxmax() - 1]} ({m.max():,} visits) and bottoms in {MONTH_NAMES[m.idxmin() - 1]} ({m.min():,}); peak is {m.max() / m.min():.2f}x the low month.",
                  interpretation="Hypothesis: school holidays and the dry season concentrate travel in Jul-Oct.",
                  impact="Uneven demand leads to idle capacity in Feb-Mar/Nov and congestion in peak months.",
                  recommendation=f"Offer shoulder-season bundles for {MONTH_NAMES[m.idxmin() - 1]}-Mar and dynamic pricing for Jul-Oct.",
                  evidence="2013-2019 monthly visits (Q03, EDA figure 9); 2020-2022 excluded because volumes collapse."))
    # 4 segments / visit mode
    mode = df.VisitModeName.value_counts(normalize=True)
    cont = pd.crosstab(df.UserContinent, df.VisitModeName, normalize="index")
    I.append(dict(theme="Visit mode patterns", finding=f"Couples ({mode['Couples']:.0%}) and Family ({mode['Family']:.0%}) dominate; Family share is {cont.Family.max():.0%} for {cont.Family.idxmax()} vs {cont.Family.min():.0%} for {cont.Family.idxmin()}; Couples reach {cont.Couples.max():.0%} for {cont.Couples.idxmax()}.",
                  interpretation="Hypothesis: origin markets differ in travel culture and trip length, shifting the party mix.",
                  impact="Different party types need different products (family rooms vs romantic experiences).",
                  recommendation=f"Run family-oriented campaigns in {cont.Family.idxmax()} and couple/honeymoon campaigns in {cont.Couples.idxmax()}.",
                  evidence="Chi-square test of continent vs visit mode (EDA figure 8), SQL Q09."))
    # 5 attraction type x mode
    t = pd.crosstab(df.AttractionType, df.VisitModeName, normalize="index")
    big = df.AttractionType.value_counts()
    big = big[big >= 500].index
    tw = t.loc[big]
    I.append(dict(theme="Attraction preferences", finding=f"{tw.Family.idxmax()} draws the highest family share ({tw.Family.max():.0%}) while {tw.Couples.idxmax()} draws the highest couples share ({tw.Couples.max():.0%}) among types with 500+ visits.",
                  interpretation="Hypothesis: activity-based sites suit groups with children, scenic/relaxed sites suit couples.",
                  impact="Marketing can match attraction type to the visitor party type.",
                  recommendation=f"Feature {tw.Family.idxmax()} in family packages and {tw.Couples.idxmax()} in couples packages.",
                  evidence="Row-normalised attraction type x visit mode table (SQL Q21)."))
    # 6 retention
    n = df.groupby("UserId").size()
    ur = df.groupby("UserId").Rating.mean()
    loyal = ((n >= 3) & (ur >= 4)).mean(); one = (n == 1).mean()
    I.append(dict(theme="Customer retention", finding=f"{one:.0%} of users appear once; {(n > 1).mean():.0%} return, and {loyal:.1%} are 'loyal advocates' (3+ visits, avg >= 4). Repeat visitors rate about the same as one-time visitors ({ur[n == 1].mean():.2f} vs {ur[n > 1].mean():.2f}).",
                  interpretation="Fact: satisfaction is similar for both groups, so low return is not explained by lower ratings. Hypothesis: the destination is a one-off trip for most travellers.",
                  impact="Retention gains must come from engagement and cross-destination offers rather than fixing satisfaction alone.",
                  recommendation="Launch post-trip offers for other destinations (Malang, Yogyakarta) and a loyalty programme for the repeat segment.",
                  evidence="Visits per user distribution (Q10) and segmentation (Q16)."))
    # 7 domestic vs international
    dm = df.groupby("IsDomesticVisitor").Rating.mean(); dl = df.groupby("IsDomesticVisitor").Rating.apply(lambda s: (s <= 2).mean())
    I.append(dict(theme="Customer segments", finding=f"Domestic (Indonesian) visitors rate {dm[1]:.2f} vs {dm[0]:.2f} for international visitors, and give 1-2 stars {dl[1]:.1%} vs {dl[0]:.1%} of the time; they are {df.IsDomesticVisitor.mean():.0%} of visits.",
                  interpretation="Hypothesis: locals have lower expectations/better local knowledge; international visitors face logistics and expectation gaps.",
                  impact="The international segment (the bulk of volume) is slightly less satisfied.",
                  recommendation="Improve pre-arrival information and transport/ticketing for international visitors.",
                  evidence="SQL Q18."))
    # 8 geographic markets
    c = df.UserCountry.value_counts(normalize=True)
    I.append(dict(theme="Marketing opportunities", finding=f"{c.index[0]} ({c.iloc[0]:.0%}), {c.index[1]} ({c.iloc[1]:.0%}) and {c.index[2]} ({c.iloc[2]:.0%}) supply {c.head(3).sum():.0%} of visits.",
                  interpretation="Fact: demand is concentrated in a few source markets. Hypothesis: flight connectivity and marketing history explain this.",
                  impact="Concentration risk; growth markets are small.",
                  recommendation=f"Defend the top markets with partnerships and build secondary markets such as {c.index[3]} and {c.index[4]}.",
                  evidence="Origin-country shares (Q05)."))
    # 9 destination
    dd = df.groupby("AttractionDestination").agg(v=("Rating", "size"), r=("Rating", "mean"))
    I.append(dict(theme="Destination balance", finding="; ".join(f"{k}: {int(r.v):,} visits, {r.r:.2f} avg" for k, r in dd.sort_values("v", ascending=False).iterrows()) + ".",
                  interpretation="Fact: Bali dominates volume while Malang scores highest but has few visits. Hypothesis: awareness, not quality, limits Malang.",
                  impact="High-satisfaction destinations are under-exploited.",
                  recommendation="Promote Malang (Bromo area) in multi-destination itineraries and investigate Yogyakarta's lower satisfaction.",
                  evidence="Q17; Malang has few ratings so its mean is less reliable."))
    # 10 predictability
    if metrics:
        r = metrics["regression"]; c_ = metrics["classification"]
        best_r = next(m for m in r["models"] if m["model"] == r["best_model"]); best_c = next(m for m in c_["models"] if m["model"] == c_["best_model"])
        I.append(dict(theme="Predictive modelling", finding=f"Best rating model ({r['best_model']}) reaches R2={best_r['test_R2']:.2f} (RMSE {best_r['test_RMSE']:.2f} vs {r['baseline_global_mean']['RMSE']:.2f} for a constant); best visit-mode model ({c_['best_model']}) reaches accuracy {best_c['test_Accuracy']:.2f} and macro-F1 {best_c['test_F1_macro']:.2f} vs majority-class accuracy {c_['baseline_majority_class']['Accuracy']:.2f}.",
                      interpretation="Fact: models beat naive baselines but leave most variance unexplained. Hypothesis: satisfaction and party type depend on individual factors not captured (trip length, budget, weather).",
                      impact="Predictions are suitable for coarse prioritisation, not individual-level guarantees.",
                      recommendation="Use rating predictions to flag at-risk attraction/visitor combinations; use visit-mode probabilities to rank campaign audiences rather than to decide a single label; collect richer features.",
                      evidence="Held-out test metrics in reports/metrics/*.json."))
    return I


def save_insights(df, att) -> list[dict]:
    from .config import METRICS_DIR
    metrics = {"regression": load_json(METRICS_DIR / "regression_metrics.json"), "classification": load_json(METRICS_DIR / "classification_metrics.json")}
    ins = build_insights(df, att, metrics)
    save_json(ins, REPORTS_DIR / "business_insights.json")
    return ins
