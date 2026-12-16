from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src import inference  # noqa: E402
from src.config import MODE_ORDER, MONTH_NAMES  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
df, att, mdl, met = da.analytic(), da.attractions(), da.models(), da.metrics()["classification"]
ui.hero("Visit Mode Prediction", "Predict whether a traveller is likely to travel as Business, Couples, Family, Friends or Solo")
best = next(m for m in met["models"] if m["model"] == met["best_model"])
ui.note(f"Model: <b>{met['best_model']}</b> - test accuracy {best['test_Accuracy']:.2f}, macro-F1 {best['test_F1_macro']:.2f} "
        f"(majority-class baseline accuracy {met['baseline_majority_class']['Accuracy']:.2f}, macro-F1 {met['baseline_majority_class']['F1_macro']:.2f}). "
        "Visit mode is only weakly predictable from location and attraction, so use the probabilities to rank audiences rather than as a firm label.")
rated = att[att.HasTransactions].sort_values("Attraction")

with st.form("mode_form"):
    geo = ui.geo_selector(da.geo_table(), "vm", {"UserContinent": "Australia & Oceania"})
    uid = st.number_input("Existing User ID (optional, 0 = new user)", min_value=0, value=0, step=1,
                          help="For existing users, the share of their earlier visit modes is used as extra evidence.")
    a, b, c = st.columns(3)
    name = a.selectbox("Attraction of interest", rated.Attraction.tolist(), index=rated.Attraction.tolist().index("Waterbom Bali") if "Waterbom Bali" in rated.Attraction.tolist() else 0)
    year = b.number_input("Year", 2013, 2030, 2019)
    month = c.selectbox("Month", list(range(1, 13)), index=6, format_func=lambda m: MONTH_NAMES[m - 1])
    go = st.form_submit_button("Predict visit mode", type="primary")

if go:
    row = rated[rated.Attraction == name].iloc[0]
    user = int(uid) if uid > 0 and uid in set(df.UserId) else None
    if uid > 0 and user is None:
        st.warning(f"User {int(uid)} not found - predicting as a new user.")
    res = inference.predict_visit_mode(mdl["classification"], geo, att, int(row.AttractionId), int(year), int(month), df, user)
    top = res.iloc[0]
    a, b = st.columns([1, 2])
    with a:
        st.markdown(f'<div class="ti-card"><div class="l">Most likely visit mode</div><div class="ti-big" style="font-size:2.2rem">{top.VisitMode}</div>'
                    f'<div>probability {top.Probability:.0%}; runner-up {res.iloc[1].VisitMode} {res.iloc[1].Probability:.0%}</div></div>', unsafe_allow_html=True)
        if top.Probability < 0.5:
            st.caption("Low confidence: no mode exceeds 50% - treat as a soft segment assignment.")
    with b:
        fig = px.bar(res.sort_values("Probability"), x="Probability", y="VisitMode", orientation="h", text=res.sort_values("Probability").Probability.map("{:.0%}".format), title="Class probabilities")
        fig.update_xaxes(tickformat=".0%")
        st.plotly_chart(ui.style_fig(fig, 300), width="stretch")
    st.markdown("##### Explanation (data context behind the prediction)")
    mix_a = df[df.AttractionId == row.AttractionId].VisitModeName.value_counts(normalize=True).reindex(MODE_ORDER).fillna(0)
    mix_c = df[df.UserContinent == geo["UserContinent"]].VisitModeName.value_counts(normalize=True).reindex(MODE_ORDER).fillna(0)
    overall = df.VisitModeName.value_counts(normalize=True).reindex(MODE_ORDER).fillna(0)
    ctx = pd.DataFrame({"Overall": overall, f"At {name}": mix_a, f"Travellers from {geo['UserContinent']}": mix_c}).mul(100).round(1)
    st.dataframe(ctx.rename_axis("Visit mode"), width="stretch")
    st.markdown(f"- Historically **{mix_a.idxmax()}** is the most common mode at **{name}** ({mix_a.max():.0%}); among travellers from **{geo['UserContinent']}** it is **{mix_c.idxmax()}** ({mix_c.max():.0%}).\n"
                f"- The model combines attraction, origin geography, season and (if a user ID is given) earlier visit modes. Most influential input groups overall: "
                + ", ".join(list(met["permutation_importance_f1_drop"].keys())[:4]) + ".")
else:
    st.info("Fill in the form and press **Predict visit mode**.")
