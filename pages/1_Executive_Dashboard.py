from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import MONTH_NAMES  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
df, att = da.analytic(), da.attractions()
ui.hero("TOURISM INTELLIGENCE", "Executive dashboard - what travellers do, where they come from and how they rate their experience")

c = st.columns(5)
ui.kpi(c[0], "Total users", f"{df.UserId.nunique():,}", f"{df.UserCountry.nunique()} origin countries")
ui.kpi(c[1], "Total transactions", f"{len(df):,}", f"{df.VisitYear.min()}-{df.VisitYear.max()}")
ui.kpi(c[2], "Rated attractions", f"{df.AttractionId.nunique()}", f"of {len(att):,} in catalogue")
ui.kpi(c[3], "Average rating", f"{df.Rating.mean():.2f} / 5", f"{(df.Rating >= 4).mean():.0%} are 4-5 stars")
ui.kpi(c[4], "Repeat users", f"{(df.groupby('UserId').size() > 1).mean():.0%}", "visited more than once")
st.write("")

l, r = st.columns([3, 2])
top = df.groupby(["Attraction", "AttractionDestination"]).agg(Visits=("Rating", "size"), AvgRating=("Rating", "mean")).reset_index().sort_values("Visits", ascending=False).head(10)
fig = px.bar(top[::-1], x="Visits", y="Attraction", orientation="h", color="AvgRating", color_continuous_scale="YlGn", range_color=(3.5, 4.7),
             hover_data=["AttractionDestination"], title="Most popular destinations (colour = average rating)")
l.plotly_chart(ui.style_fig(fig, 420), width="stretch")
m = df.VisitModeName.value_counts().reset_index()
m.columns = ["Visit mode", "Visits"]
r.plotly_chart(ui.style_fig(px.pie(m, names="Visit mode", values="Visits", hole=0.55, title="Visit mode distribution"), 420), width="stretch")

l, r = st.columns(2)
y = df.groupby("VisitYear").size().reset_index(name="Visits")
l.plotly_chart(ui.style_fig(px.bar(y, x="VisitYear", y="Visits", title="Tourism trend by year"), 340), width="stretch")
mo = df[df.VisitYear.between(2013, 2019)].groupby("VisitMonth").size().reindex(range(1, 13)).reset_index(name="Visits")
mo["Month"] = MONTH_NAMES
r.plotly_chart(ui.style_fig(px.line(mo, x="Month", y="Visits", markers=True, title="Seasonality (2013-2019 pooled)"), 340), width="stretch")
ui.note("2020-2022 volumes are very small in the source data (see yearly chart), so seasonality uses 2013-2019. "
        "Only 30 of the catalogue attractions have visits/ratings; the remaining catalogue rows are unrated.")

st.subheader("Key business insights")
ins = da.insights()
cols = st.columns(2)
for i, item in enumerate(ins[:4]):
    with cols[i % 2]:
        st.markdown(f'<div class="ti-card"><h4>{item["theme"]}</h4><b>Finding:</b> {item["finding"]}<br><br><b>Action:</b> {item["recommendation"]}</div>', unsafe_allow_html=True)
st.caption("See the Business Insights page for interpretation, impact and supporting evidence of every finding.")
