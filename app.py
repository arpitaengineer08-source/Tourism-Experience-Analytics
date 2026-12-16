"""TOURISM INTELLIGENCE - Streamlit entry point (navigation router).

Run with:  streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

from utils import ui  # noqa: E402

st.set_page_config(page_title="Tourism Intelligence", page_icon="🧭", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()

pages = [
    st.Page("pages/1_Executive_Dashboard.py", title="Executive Dashboard", icon="📊", default=True),
    st.Page("pages/2_Exploratory_Analytics.py", title="Exploratory Analytics", icon="🔎"),
    st.Page("pages/3_Rating_Prediction.py", title="Rating Prediction", icon="⭐"),
    st.Page("pages/4_Visit_Mode_Prediction.py", title="Visit Mode Prediction", icon="🧳"),
    st.Page("pages/5_Personalized_Recommendations.py", title="Personalized Recommendations", icon="🎯"),
    st.Page("pages/6_SQL_Business_Intelligence.py", title="SQL Business Intelligence", icon="🗄️"),
    st.Page("pages/7_Model_Performance.py", title="Model Performance", icon="📈"),
    st.Page("pages/8_Business_Insights.py", title="Business Insights", icon="💡"),
]
st.sidebar.markdown("### 🧭 TOURISM INTELLIGENCE")
st.sidebar.caption("Tourism Experience Analytics Platform")
st.navigation(pages).run()
