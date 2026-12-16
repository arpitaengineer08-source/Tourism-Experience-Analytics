from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import MODE_ORDER  # noqa: E402
from src.recommendation import METHOD_LABELS  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
df, att, mdl, rec_met = da.analytic(), da.attractions(), da.models(), da.metrics()["recommendation"]
rec = mdl["recommender"]
ui.hero("Personalized Recommendations", "Ranked attraction suggestions from collaborative, content-based and hybrid models")
hy, pop = rec_met["metrics"]["hybrid"], rec_met["metrics"]["popularity"]
ui.note(f"Held-out evaluation on {rec_met['n_test_users']:,} users: hybrid HitRate@5 {hy['HitRate@5']:.2f}, MAP@10 {hy['MAP@10']:.2f} vs popularity {pop['HitRate@5']:.2f} / {pop['MAP@10']:.2f} "
        f"and random {rec_met['metrics']['random']['HitRate@5']:.2f} / {rec_met['metrics']['random']['MAP@10']:.2f}. Only 30 attractions have ratings, so the candidate pool is small.")

mode_tab, new_tab = st.tabs(["👤 Existing user", "🆕 New user (cold start)"])
countries = sorted(att.AttractionCountry.dropna().unique())


def show(recs):
    if recs.empty:
        st.info("No recommendations available for these settings.")
        return
    rated_recs = recs[recs.Evidence == "Rated attraction"]
    cat = recs[recs.Evidence != "Rated attraction"]
    if not rated_recs.empty:
        st.markdown("#### Ranked recommendations (rated attractions)")
        for _, r in rated_recs.iterrows():
            with st.container():
                st.markdown(f'<div class="ti-card"><h4>#{int(r.Rank)} {r.Attraction}</h4>{r.Type} · {r.Destination} · ⭐ {r["Avg rating"]} ({r["Visits in data"]:,} visits)<br>'
                            f'<small>{r.Address}</small><br><b>Why:</b> {r["Why recommended"]}</div>', unsafe_allow_html=True)
        st.dataframe(rated_recs[["Rank", "Attraction", "Type", "Destination", "Address", "Avg rating", "Score", "Method"]], hide_index=True, width="stretch")
    if not cat.empty:
        st.markdown("#### Unrated catalogue suggestions")
        ui.note("These catalogue entries have <b>no visitor ratings</b> and use generic placeholder addresses in the supplied data, so they are matched on attraction group only and are not validated.")
        st.dataframe(cat[["Rank", "Attraction", "Type", "Destination", "Address", "Why recommended"]], hide_index=True, width="stretch")


with mode_tab:
    users = df.groupby("UserId").size()
    c1, c2, c3 = st.columns([2, 2, 1])
    default = int(users[users >= 3].index[0])
    if "rec_uid" not in st.session_state:
        st.session_state.rec_uid = default
    if c1.button("🎲 Pick a random user with 3+ visits"):
        st.session_state.rec_uid = int(np.random.choice(users[users >= 3].index))
    uid = c1.number_input("User ID", min_value=int(users.index.min()), max_value=int(users.index.max()), key="rec_uid", step=1)
    method = c2.selectbox("Recommendation approach", list(METHOD_LABELS), index=4, format_func=METHOD_LABELS.get,
                          help="Hybrid combines item-based CF, user-based CF, content and popularity using weights tuned on a validation set.")
    k = c3.slider("Top K", 3, 15, 5)
    cat_on = st.checkbox("Also show unrated catalogue attractions of the same group", value=False)
    cat_country = st.selectbox("Catalogue country filter", ["(any)"] + countries, index=0, disabled=not cat_on)
    if not rec.has_user(int(uid)):
        st.warning(f"User {int(uid)} was not found in the data. Use the New user tab for cold-start recommendations.")
    else:
        hist = rec.user_history(int(uid))
        st.markdown("#### Previous preferences")
        st.dataframe(hist, hide_index=True, width="stretch")
        if len(hist) == 1:
            st.caption("This user has a single visit; collaborative signals are thin and results lean on popularity.")
        recs = rec.recommend_for_user(int(uid), method, k, include_catalogue=cat_on, catalogue_country=None if cat_country == "(any)" else cat_country)
        show(recs)

with new_tab:
    st.write("Tell us what you like - no history is needed.")
    c1, c2 = st.columns(2)
    types = c1.multiselect("Preferred attraction types", sorted(att[att.HasTransactions].AttractionType.unique()))
    dests = c2.multiselect("Preferred destinations", sorted(att[att.HasTransactions].AttractionDestination.unique()))
    c3, c4, c5 = st.columns(3)
    vmode = c3.selectbox("Planned visit mode", ["(not sure)"] + MODE_ORDER)
    geo = da.geo_table()
    region = c4.selectbox("Origin region", ["(not specified)"] + sorted(geo.UserRegion.unique()))
    country = c5.selectbox("Origin country", ["(not specified)"] + sorted(geo.UserCountry.unique()))
    names = att[att.HasTransactions].set_index("AttractionId").Attraction
    liked = st.multiselect("Attractions you already like (optional)", names.index.tolist(), format_func=names.get)
    k2 = st.slider("Top K", 3, 15, 5, key="k_new")
    cat_on2 = st.checkbox("Also show unrated catalogue attractions matching my interests", value=False, key="cat_new")
    cat_country2 = st.selectbox("Catalogue country filter", ["(any)"] + countries, key="cc_new", disabled=not cat_on2)
    recs = rec.recommend_for_preferences(preferred_types=types or None, destinations=dests or None,
                                         visit_mode=None if vmode.startswith("(") else vmode, region=None if region.startswith("(") else region,
                                         country=None if country.startswith("(") else country, liked_attractions=liked or None, k=k2,
                                         include_catalogue=cat_on2, catalogue_country=None if cat_country2 == "(any)" else cat_country2)
    show(recs)
