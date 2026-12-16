from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
ui.hero("Business Insights", "Findings, interpretation, business impact and recommendations - computed from the data")
ui.note("Every finding states what the data shows. 'Interpretation' separates observed fact from <b>hypotheses</b> that this dataset cannot confirm.")
ins = da.insights()
if not ins:
    st.warning("Insights have not been generated yet. Run `python scripts/setup_and_run.py --no-launch`.")
    st.stop()
themes = [i["theme"] for i in ins]
pick = st.multiselect("Filter by theme", themes, default=[])
for i in ins:
    if pick and i["theme"] not in pick:
        continue
    with st.expander(f"💡 {i['theme']}", expanded=not pick and i is ins[0]):
        st.markdown(f"**1. Finding (observed):** {i['finding']}")
        st.markdown(f"**2. Interpretation:** {i['interpretation']}")
        st.markdown(f"**3. Business impact:** {i['impact']}")
        st.markdown(f"**4. Recommendation:** {i['recommendation']}")
        st.markdown(f"**5. Supporting evidence:** {i['evidence']}")

st.subheader("Action plan summary")
a, b, c = st.columns(3)
by = {i["theme"]: i for i in ins}
for col, title, keys in [(a, "📣 Marketing opportunities", ["Marketing opportunities", "Visit mode patterns", "Attraction preferences"]),
                         (b, "🔁 Customer retention", ["Customer retention", "Customer segments", "Destination balance"]),
                         (c, "🛠️ Attraction improvement", ["Underperforming attractions", "Tourism hotspots", "Seasonal demand"])]:
    with col:
        body = "<br><br>".join(f"• {by[k]['recommendation']}" for k in keys if k in by)
        st.markdown(f'<div class="ti-card"><h4>{title}</h4>{body}</div>', unsafe_allow_html=True)
