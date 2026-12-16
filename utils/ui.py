"""Shared UI system for Tourism Intelligence."""
from __future__ import annotations

import streamlit as st

PRIMARY = "#087F70"
ACCENT = "#D6A85F"
INK = "#172B3A"
MUTED = "#718096"
COLORWAY = [
    "#087F70", "#D6A85F", "#4979A8", "#9A6BB0",
    "#D47B68", "#5A9B91", "#8295B0", "#C18B56"
]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --navy: #142B3A;
    --navy-light: #1C394A;
    --teal: #087F70;
    --teal-light: #E5F3EF;
    --gold: #D6A85F;
    --ink: #172B3A;
    --muted: #718096;
    --canvas: #F5F7F8;
    --border: #E5EAED;
    --white: #FFFFFF;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: var(--ink);
}

.stApp {
    background: var(--canvas);
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #142B3A 0%, #1B3949 100%);
    border-right: 1px solid rgba(255,255,255,.06);
}

section[data-testid="stSidebar"] > div {
    padding-top: 1.5rem;
}

section[data-testid="stSidebar"] * {
    color: #EAF1F3;
}

section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #A9BEC7 !important;
    font-size: .78rem;
}

section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
    color: #FFFFFF;
    font-family: 'Manrope', sans-serif;
    font-size: 1.05rem;
    font-weight: 800;
    letter-spacing: .04em;
}

section[data-testid="stSidebar"] [data-testid="stNavSection"] {
    padding-top: .7rem;
}

section[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    border-radius: 10px;
    padding: .65rem .8rem;
    margin: .15rem 0;
    transition: all .2s ease;
    color: #D7E3E8 !important;
}

section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background: rgba(255,255,255,.09);
    color: #FFFFFF !important;
}

section[data-testid="stSidebar"] [aria-current="page"] {
    background: rgba(8,127,112,.28) !important;
    border-left: 3px solid #54C5AE;
}

/* Page header */
.ti-hero {
    position: relative;
    overflow: hidden;
    background: linear-gradient(115deg, #142B3A 0%, #1B4853 65%, #087F70 100%);
    color: #FFFFFF;
    padding: 2rem 2.2rem;
    border-radius: 20px;
    margin-bottom: 1.7rem;
    box-shadow: 0 12px 30px rgba(20,43,58,.12);
}

.ti-hero:after {
    content: "";
    position: absolute;
    width: 260px;
    height: 260px;
    right: -65px;
    top: -125px;
    border: 1px solid rgba(255,255,255,.13);
    border-radius: 50%;
    box-shadow: 0 0 0 30px rgba(255,255,255,.035),
                0 0 0 65px rgba(255,255,255,.025);
}

.ti-hero h1 {
    font-family: 'Manrope', sans-serif;
    font-size: clamp(1.7rem, 3vw, 2.35rem);
    font-weight: 800;
    letter-spacing: -.045em;
    margin: 0;
    color: #FFFFFF;
}

.ti-hero p {
    margin: .55rem 0 0;
    color: #D7E8E9;
    font-size: .96rem;
    max-width: 760px;
    line-height: 1.6;
}

/* KPI cards */
.ti-kpi {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-top: 3px solid var(--teal);
    border-radius: 15px;
    padding: 1.15rem 1.25rem;
    min-height: 116px;
    box-shadow: 0 4px 14px rgba(20,43,58,.045);
    transition: transform .2s ease, box-shadow .2s ease;
}

.ti-kpi:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 24px rgba(20,43,58,.09);
}

.ti-kpi .l {
    color: var(--muted);
    font-size: .72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: .085em;
    margin-bottom: .55rem;
}

.ti-kpi .v {
    color: var(--ink);
    font-family: 'Manrope', sans-serif;
    font-size: 1.85rem;
    font-weight: 800;
    line-height: 1.15;
    letter-spacing: -.04em;
}

.ti-kpi .s {
    color: #8795A2;
    font-size: .76rem;
    margin-top: .45rem;
}

/* Content cards and notes */
.ti-card {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 1.2rem 1.35rem;
    margin-bottom: 1rem;
    box-shadow: 0 4px 14px rgba(20,43,58,.035);
    color: var(--ink);
}

.ti-card h4 {
    color: var(--teal);
    font-family: 'Manrope', sans-serif;
    font-weight: 800;
    margin: 0 0 .55rem;
}

.ti-note {
    background: #EAF4F1;
    border: 1px solid #D6EAE4;
    border-left: 4px solid var(--teal);
    padding: .85rem 1.05rem;
    border-radius: 10px;
    font-size: .88rem;
    line-height: 1.55;
    color: #294D4A;
    margin: .65rem 0 1.1rem;
}

.ti-big {
    font-family: 'Manrope', sans-serif;
    font-size: 3.2rem;
    font-weight: 800;
    color: var(--teal);
    line-height: 1;
}

/* Headings */
h1, h2, h3 {
    font-family: 'Manrope', sans-serif !important;
    color: var(--ink);
    letter-spacing: -.035em;
}

h2 {
    font-weight: 800 !important;
    margin-top: 1.2rem !important;
}

/* Inputs */
.stTextInput input, .stNumberInput input, .stSelectbox [data-baseweb="select"],
.stMultiSelect [data-baseweb="select"], .stDateInput input {
    border-radius: 10px !important;
}

div[data-baseweb="select"] > div {
    border-color: #DCE4E8;
    border-radius: 10px;
}

.stTextInput input:focus, .stNumberInput input:focus {
    border-color: var(--teal) !important;
    box-shadow: 0 0 0 1px var(--teal) !important;
}

.stButton > button, .stDownloadButton > button {
    border-radius: 10px;
    border: 1px solid var(--teal);
    background: var(--teal);
    color: white;
    font-weight: 700;
    padding: .55rem 1.1rem;
    transition: all .2s ease;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background: #06685D;
    border-color: #06685D;
    color: white;
    transform: translateY(-1px);
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: .45rem;
    border-bottom: 1px solid var(--border);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 9px 9px 0 0;
    padding: .65rem 1rem;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    color: var(--teal) !important;
    border-bottom-color: var(--teal) !important;
}

/* Dataframes and charts */
div[data-testid="stDataFrame"], div[data-testid="stTable"] {
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
}

div[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: .45rem;
    box-shadow: 0 3px 12px rgba(20,43,58,.035);
}

/* Expanders */
.streamlit-expanderHeader {
    font-weight: 700;
    border-radius: 10px;
}

details {
    border-color: var(--border) !important;
    border-radius: 12px !important;
}

/* Dividers and status */
hr {
    border-color: #E4EAED;
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Responsive */
@media (max-width: 768px) {
    .block-container {
        padding: 1rem 1rem 2rem;
    }
    .ti-hero {
        padding: 1.45rem;
        border-radius: 15px;
    }
    .ti-kpi .v {
        font-size: 1.5rem;
    }
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="ti-hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True
    )


def kpi(col, label: str, value: str, sub: str = "") -> None:
    col.markdown(
        f'<div class="ti-kpi"><div class="l">{label}</div>'
        f'<div class="v">{value}</div><div class="s">{sub}</div></div>',
        unsafe_allow_html=True
    )


def note(text: str) -> None:
    st.markdown(
        f'<div class="ti-note">{text}</div>',
        unsafe_allow_html=True
    )


def style_fig(fig, height: int = 380):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=50, b=10),
        colorway=COLORWAY,
        template="plotly_white",
        font=dict(family="DM Sans, sans-serif", color=INK),
        title_font=dict(size=16, color=INK),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(
            bgcolor="#142B3A",
            font=dict(color="#FFFFFF", family="DM Sans")
        )
    )
    fig.update_xaxes(showgrid=False, linecolor="#E5EAED")
    fig.update_yaxes(gridcolor="#EDF1F3", zerolinecolor="#E5EAED")
    return fig


def geo_selector(geo, key: str, defaults: dict | None = None) -> dict:
    """Cascading continent -> region -> country -> city selector backed by the data."""
    d = defaults or {}
    conts = sorted(geo.UserContinent.unique())
    c1, c2 = st.columns(2)
    cont = c1.selectbox(
        "Continent", conts,
        index=conts.index(d["UserContinent"]) if d.get("UserContinent") in conts else 0,
        key=f"{key}_cont",
        help="Continent where the traveller lives."
    )
    regs = sorted(geo[geo.UserContinent == cont].UserRegion.unique())
    reg = c2.selectbox(
        "Region", regs,
        index=regs.index(d["UserRegion"]) if d.get("UserRegion") in regs else 0,
        key=f"{key}_reg"
    )
    c3, c4 = st.columns(2)
    ctrs = sorted(
        geo[(geo.UserContinent == cont) & (geo.UserRegion == reg)].UserCountry.unique()
    )
    ctry = c3.selectbox(
        "Country", ctrs,
        index=ctrs.index(d["UserCountry"]) if d.get("UserCountry") in ctrs else 0,
        key=f"{key}_ctry"
    )
    cities = sorted(
        geo[
            (geo.UserContinent == cont)
            & (geo.UserRegion == reg)
            & (geo.UserCountry == ctry)
        ].UserCity.unique()
    )
    city = c4.selectbox(
        "City", cities,
        index=cities.index(d["UserCity"]) if d.get("UserCity") in cities else 0,
        key=f"{key}_city"
    )
    return {
        "UserContinent": cont,
        "UserRegion": reg,
        "UserCountry": ctry,
        "UserCity": city
    }
