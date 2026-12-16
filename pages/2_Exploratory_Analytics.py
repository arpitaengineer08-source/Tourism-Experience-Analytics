from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import MODE_ORDER, MONTH_NAMES  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
df = da.analytic()
notes = da.eda_notes()
ui.hero("Exploratory Analytics", "Interactive exploration of geography, attractions, ratings, visit modes and trends")

with st.sidebar:
    st.markdown("#### Filters")
    yr = st.slider("Visit year", int(df.VisitYear.min()), int(df.VisitYear.max()), (int(df.VisitYear.min()), int(df.VisitYear.max())),
                   help="2020-2022 contain very few records.")
    conts = st.multiselect("Origin continent", sorted(df.UserContinent.unique()), default=[])
    modes = st.multiselect("Visit mode", MODE_ORDER, default=[])
    types = st.multiselect("Attraction type", sorted(df.AttractionType.unique()), default=[])

f = df[df.VisitYear.between(*yr)]
if conts:
    f = f[f.UserContinent.isin(conts)]
if modes:
    f = f[f.VisitModeName.isin(modes)]
if types:
    f = f[f.AttractionType.isin(types)]
if f.empty:
    st.warning("No records match the selected filters. Relax a filter to see charts.")
    st.stop()

c = st.columns(4)
ui.kpi(c[0], "Visits (filtered)", f"{len(f):,}")
ui.kpi(c[1], "Users", f"{f.UserId.nunique():,}")
ui.kpi(c[2], "Avg rating", f"{f.Rating.mean():.2f}")
ui.kpi(c[3], "Attractions", f"{f.AttractionId.nunique()}")
st.write("")


def explain(key: str):
    n = notes.get(key)
    if n:
        with st.expander("What this shows - pattern - why it matters - action (full-data interpretation)"):
            st.markdown(f"**Shows:** {n['shows']}\n\n**Pattern:** {n['pattern']}\n\n**Why it matters:** {n['why']}\n\n**Action:** {n['action']}")


tabs = st.tabs(["🌍 Geography", "🏛️ Attractions", "⭐ Ratings", "🧳 Visit modes", "📅 Trends"])
with tabs[0]:
    ctry = f.groupby("UserCountry").agg(Users=("UserId", "nunique"), Visits=("Rating", "size"), AvgRating=("Rating", "mean")).reset_index()
    fig = px.choropleth(ctry, locations="UserCountry", locationmode="country names", color="Users", hover_data=["Visits", "AvgRating"],
                        color_continuous_scale="Greens", title="Users by origin country")
    fig.update_geos(showframe=False, projection_type="natural earth")
    st.plotly_chart(ui.style_fig(fig, 430), width="stretch")
    a, b = st.columns(2)
    a.plotly_chart(ui.style_fig(px.bar(f.drop_duplicates("UserId").UserContinent.value_counts().reset_index(), x="count", y="UserContinent", orientation="h",
                                       title="Users by continent"), 330), width="stretch")
    reg = f.drop_duplicates("UserId").UserRegion.value_counts().head(10).reset_index()
    b.plotly_chart(ui.style_fig(px.bar(reg[::-1], x="count", y="UserRegion", orientation="h", title="Top 10 regions"), 330), width="stretch")
    st.dataframe(ctry.sort_values("Users", ascending=False).head(15).round(2), width="stretch", hide_index=True)
    explain("users_by_continent"); explain("users_by_country_region")
with tabs[1]:
    a = f.groupby(["Attraction", "AttractionType", "AttractionDestination"]).agg(Visits=("Rating", "size"), AvgRating=("Rating", "mean")).reset_index()
    st.plotly_chart(ui.style_fig(px.bar(a.sort_values("Visits", ascending=False).head(15)[::-1], x="Visits", y="Attraction", orientation="h", color="AttractionDestination",
                                        title="Most visited attractions"), 480), width="stretch")
    t = f.groupby("AttractionType").agg(Visits=("Rating", "size"), AvgRating=("Rating", "mean")).reset_index()
    st.plotly_chart(ui.style_fig(px.scatter(t, x="Visits", y="AvgRating", size="Visits", text="AttractionType", log_x=True,
                                            title="Popularity vs satisfaction by attraction type"), 450), width="stretch")
    explain("popular_attractions"); explain("type_popularity_rating"); explain("top_attraction_cities")
with tabs[2]:
    a, b = st.columns(2)
    a.plotly_chart(ui.style_fig(px.histogram(f, x="Rating", title="Rating distribution"), 340), width="stretch")
    b.plotly_chart(ui.style_fig(px.box(f, x="VisitModeName", y="Rating", title="Rating by visit mode"), 340), width="stretch")
    reg = f.groupby("UserRegion").agg(AvgRating=("Rating", "mean"), Visits=("Rating", "size")).reset_index()
    reg = reg[reg.Visits >= 100].sort_values("AvgRating")
    st.plotly_chart(ui.style_fig(px.bar(reg, x="AvgRating", y="UserRegion", orientation="h", range_x=[3.5, 4.6], title="Average rating by origin region (100+ visits)"), 450), width="stretch")
    explain("rating_distribution"); explain("geographic_rating_patterns")
with tabs[3]:
    ct = f.groupby(["UserContinent", "VisitModeName"]).size().reset_index(name="n")
    ct["Share %"] = 100 * ct.n / ct.groupby("UserContinent").n.transform("sum")
    pv = ct.pivot(index="UserContinent", columns="VisitModeName", values="Share %").fillna(0)
    st.plotly_chart(ui.style_fig(px.imshow(pv, text_auto=".0f", color_continuous_scale="YlGn", aspect="auto", title="Visit mode share within each origin continent (%)"), 380), width="stretch")
    ta = f.groupby(["AttractionType", "VisitModeName"]).size().reset_index(name="n")
    ta["Share %"] = 100 * ta.n / ta.groupby("AttractionType").n.transform("sum")
    st.plotly_chart(ui.style_fig(px.bar(ta, x="Share %", y="AttractionType", color="VisitModeName", orientation="h", title="Visit mode mix by attraction type"), 560), width="stretch")
    explain("visit_mode"); explain("mode_vs_demographics")
with tabs[4]:
    a, b = st.columns(2)
    y = f.groupby("VisitYear").agg(Visits=("Rating", "size"), AvgRating=("Rating", "mean")).reset_index()
    a.plotly_chart(ui.style_fig(px.bar(y, x="VisitYear", y="Visits", title="Visits per year"), 340), width="stretch")
    m = f.groupby("VisitMonth").agg(Visits=("Rating", "size"), AvgRating=("Rating", "mean")).reindex(range(1, 13)).reset_index()
    m["Month"] = MONTH_NAMES
    b.plotly_chart(ui.style_fig(px.bar(m, x="Month", y="Visits", color="AvgRating", color_continuous_scale="YlGn", title="Visits per calendar month (colour = avg rating)"), 340), width="stretch")
    ym = f.groupby(["VisitYear", "VisitMonth"]).size().reset_index(name="Visits")
    ym["Date"] = ym.VisitYear.astype(str) + "-" + ym.VisitMonth.astype(str).str.zfill(2)
    st.plotly_chart(ui.style_fig(px.line(ym, x="Date", y="Visits", title="Monthly timeline"), 320), width="stretch")
    explain("monthly_trends"); explain("yearly_trends")
