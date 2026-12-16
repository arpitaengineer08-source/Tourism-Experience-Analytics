from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src.sql_analysis import validate_select  # noqa: E402
from utils import data_access as da  # noqa: E402
from utils import ui  # noqa: E402

da.require_artifacts()
ui.hero("SQL Business Intelligence", "25 business queries running live against the SQLite analytical database")
queries = da.sql_queries()
names = {q["name"]: q for q in queries}

tab1, tab2, tab3 = st.tabs(["📋 Query library", "⌨️ Custom SQL (read-only)", "🧱 Schema"])
with tab1:
    choice = st.selectbox("Choose a business query", list(names), format_func=lambda n: f"{n.split('_')[0]} - {names[n]['title']}")
    q = names[choice]
    st.caption(q["description"])
    with st.expander("View SQL"):
        st.code(q["sql"], language="sql")
    res = da.sql_result(q["sql"])
    st.dataframe(res, hide_index=True, width="stretch")
    num = res.select_dtypes("number").columns.tolist()
    cat = [c for c in res.columns if c not in num]
    if cat and num and 1 < len(res) <= 60:
        y = st.selectbox("Chart metric", num, index=min(1, len(num) - 1) if len(num) > 1 else 0)
        fig = px.bar(res, x=cat[0], y=y, color=cat[1] if len(cat) > 1 else None, title=f"{y} by {cat[0]}")
        st.plotly_chart(ui.style_fig(fig, 380), width="stretch")
    st.download_button("Download result (CSV)", res.to_csv(index=False), file_name=f"{choice}.csv", mime="text/csv")
with tab2:
    st.write("Write a single `SELECT` (or `WITH ... SELECT`). The database is opened read-only. Useful view: `v_visits`.")
    sql = st.text_area("SQL", "SELECT destination, visit_mode, COUNT(*) AS visits, ROUND(AVG(rating),2) AS avg_rating\nFROM v_visits\nGROUP BY destination, visit_mode\nORDER BY visits DESC;", height=150)
    if st.button("Run query", type="primary"):
        try:
            out = da.sql_result(validate_select(sql))
            st.success(f"{len(out):,} rows returned")
            st.dataframe(out.head(1000), hide_index=True, width="stretch")
        except Exception as exc:  # user-facing error
            st.error(f"Query failed: {exc}")
with tab3:
    sch = da.sql_result("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name")
    t = st.selectbox("Table / view", sch.name.tolist())
    st.dataframe(da.sql_result(f"SELECT * FROM {t} LIMIT 20"), hide_index=True, width="stretch")
    st.caption("Counts: " + ", ".join(f"{n}={int(da.sql_result(f'SELECT COUNT(*) AS c FROM {n}').c[0]):,}" for n in sch[sch.type == 'table'].name))
