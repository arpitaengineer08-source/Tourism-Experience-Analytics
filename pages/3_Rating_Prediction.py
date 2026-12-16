from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src import inference  # noqa: E402
from src.config import MODE_ORDER, MONTH_NAMES  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
df, att, mdl, met = da.analytic(), da.attractions(), da.models(), da.metrics()["regression"]
ui.hero("Rating Prediction", "Estimate the rating a traveller is likely to give to an attraction")
rated = att[att.HasTransactions].sort_values("Attraction")
best = next(m for m in met["models"] if m["model"] == met["best_model"])
ui.note(f"Model: <b>{met['best_model']}</b> - test R² {best['test_R2']:.2f}, RMSE {best['test_RMSE']:.2f} (constant baseline RMSE {met['baseline_global_mean']['RMSE']:.2f}). "
        f"About {met['test_pred_within_1_star']:.0%} of test predictions fall within 1 star of the actual rating. Treat the output as a calibrated estimate, not a certainty.")

with st.form("rating_form"):
    st.markdown("##### Traveller")
    geo = ui.geo_selector(da.geo_table(), "rp", {"UserContinent": "Europe"})
    uid = st.number_input("Existing User ID (optional, 0 = new user)", min_value=0, value=0, step=1,
                          help="If the user exists, their historical average rating is used by the model.")
    st.markdown("##### Visit")
    a, b, c, d = st.columns(4)
    name = a.selectbox("Attraction", rated.Attraction.tolist(), index=rated.Attraction.tolist().index("Sacred Monkey Forest Sanctuary") if "Sacred Monkey Forest Sanctuary" in rated.Attraction.tolist() else 0)
    mode = b.selectbox("Visit mode", MODE_ORDER, index=1)
    year = c.number_input("Year", 2013, 2030, 2019)
    month = d.selectbox("Month", list(range(1, 13)), index=7, format_func=lambda m: MONTH_NAMES[m - 1])
    go = st.form_submit_button("Predict rating", type="primary")

if go:
    row = rated[rated.Attraction == name].iloc[0]
    user = int(uid) if uid > 0 and uid in set(df.UserId) else None
    if uid > 0 and user is None:
        st.warning(f"User {int(uid)} was not found - predicting as a new user.")
    pred = inference.predict_rating(mdl["regression"], geo, att, int(row.AttractionId), int(year), int(month), mode, user)
    a, b = st.columns([1, 2])
    with a:
        st.markdown(f'<div class="ti-card"><div class="l">Predicted rating</div><div class="ti-big">{pred:.2f}</div>'
                    f'<div>{"⭐" * int(round(pred))}</div><small>typical error ±{best["test_RMSE"]:.2f}</small></div>', unsafe_allow_html=True)
    sub = df[df.AttractionId == row.AttractionId]
    with b:
        st.markdown("##### Explanation")
        bullets = [f"**{name}** averages **{sub.Rating.mean():.2f}** over {len(sub):,} visits (overall dataset average {df.Rating.mean():.2f}). This attraction is the strongest single signal for the model.",
                   f"Visitors with mode **{mode}** rate it {sub[sub.VisitModeName == mode].Rating.mean():.2f} on average ({(sub.VisitModeName == mode).sum():,} visits)." if (sub.VisitModeName == mode).any() else "No historical visits with this mode.",
                   f"Visitors from **{geo['UserCountry']}** rate it {sub[sub.UserCountry == geo['UserCountry']].Rating.mean():.2f} ({(sub.UserCountry == geo['UserCountry']).sum()} visits)." if (sub.UserCountry == geo["UserCountry"]).sum() >= 20 else f"Fewer than 20 historical visits from {geo['UserCountry']} for this attraction, so country has little influence.",
                   (f"User {user} has a historical average of {df[df.UserId == user].Rating.mean():.2f} over {(df.UserId == user).sum()} visits, which shifts the prediction." if user else "New user: no personal history, so the prediction relies on attraction and context.")]
        st.markdown("\n".join(f"- {x}" for x in bullets))
    grid = inference.predict_rating_batch(mdl["regression"], geo, att, int(row.AttractionId), int(year), list(range(1, 13)), MODE_ORDER, user)
    grid["Month"] = grid.VisitMonth.map(lambda m: MONTH_NAMES[m - 1])
    fig = px.line(grid, x="Month", y="Predicted", color="VisitModeName", markers=True, title="What-if: predicted rating by month and visit mode")
    st.plotly_chart(ui.style_fig(fig, 340), width="stretch")
else:
    st.info("Fill in the form and press **Predict rating**.")
