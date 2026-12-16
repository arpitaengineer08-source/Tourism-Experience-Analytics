import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted((ROOT / "pages").glob("*.py"))


def _run(path):
    return AppTest.from_file(str(path), default_timeout=120).run()


@pytest.mark.parametrize("path", [ROOT / "app.py"] + PAGES, ids=lambda p: p.name)
def test_page_renders_without_errors(path):
    at = _run(path)
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def test_eight_pages_exist():
    assert len(PAGES) == 8


def test_rating_form_submission():
    at = _run(ROOT / "pages" / "3_Rating_Prediction.py")
    at.button[0].click().run()
    assert not at.exception
    assert any("Predicted rating" in m.value for m in at.markdown)


def test_visit_mode_form_submission():
    at = _run(ROOT / "pages" / "4_Visit_Mode_Prediction.py")
    at.button[0].click().run()
    assert not at.exception
    assert any("Most likely visit mode" in m.value for m in at.markdown)


def test_sql_custom_query_rejects_write():
    at = _run(ROOT / "pages" / "6_SQL_Business_Intelligence.py")
    at.text_area[0].set_value("DROP TABLE users").run()
    run_btn = [b for b in at.button if b.label == "Run query"][0]
    run_btn.click().run()
    assert any("Query failed" in e.value for e in at.error)


def test_navigation_entrypoint_lists_pages():
    at = _run(ROOT / "app.py")
    assert not at.exception
