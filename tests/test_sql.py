import sqlite3

import pytest

from src import sql_analysis as sa


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "t.db"
    sa.build_database(db_path=path)
    return path


def test_schema_tables_and_fk(db):
    con = sqlite3.connect(db)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"transactions", "users", "attractions", "cities", "countries", "regions", "continents", "attraction_types", "visit_modes"} <= tables
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []
    assert con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 52930
    assert con.execute("SELECT COUNT(*) FROM attractions").fetchone()[0] == 1698


def test_at_least_20_queries_run(db):
    qs = sa.parse_queries()
    assert len(qs) >= 20
    for q in qs:
        df = sa.run_query(q["sql"], db)
        assert len(df) > 0, q["name"]


def test_integrity_query_all_zero(db):
    q = next(q for q in sa.parse_queries() if q["name"].startswith("Q25"))
    assert (sa.run_query(q["sql"], db).orphans == 0).all()


@pytest.mark.parametrize("bad", ["DROP TABLE users", "SELECT 1; DELETE FROM users", "UPDATE users SET city_id=1", "", "PRAGMA table_info(users)"])
def test_validate_select_rejects_unsafe(bad):
    with pytest.raises(ValueError):
        sa.validate_select(bad)


def test_readonly_connection_blocks_writes(db):
    con = sa.connect_readonly(db)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("DELETE FROM users")
    con.close()
