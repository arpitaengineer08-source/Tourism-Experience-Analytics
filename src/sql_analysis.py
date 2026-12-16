"""SQLite database creation and SQL business analytics."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

from .config import DB_DIR, DB_PATH, PROCESSED_DIR, SQL_DIR, SQL_RESULTS_DIR


def build_database(cleaned: dict | None = None, db_path: Path = DB_PATH) -> Path:
    """(Re)create the SQLite database from cleaned tables (or the processed CSVs)."""
    if cleaned is None:
        rd = lambda n: pd.read_csv(PROCESSED_DIR / f"{n}.csv")
        cleaned = {"continent": rd("continents_clean"), "region": rd("regions_clean"), "country": rd("countries_clean"),
                   "city": rd("cities_clean"), "type": rd("attraction_types_clean"), "mode": rd("visit_modes_clean"),
                   "users": rd("users_clean"), "attractions": rd("attractions_master"),
                   "transactions": rd("transactions_clean")}
    DB_DIR.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    try:
        con.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        con.execute("PRAGMA foreign_keys = ON")
        c = cleaned
        c["continent"].rename(columns={"ContinentId": "continent_id", "Continent": "continent"}).to_sql("continents", con, if_exists="append", index=False)
        c["region"].rename(columns={"RegionId": "region_id", "Region": "region", "ContinentId": "continent_id"})[
            ["region_id", "region", "continent_id"]].to_sql("regions", con, if_exists="append", index=False)
        c["country"].rename(columns={"CountryId": "country_id", "Country": "country", "RegionId": "region_id"}).to_sql("countries", con, if_exists="append", index=False)
        c["city"].rename(columns={"CityId": "city_id", "CityName": "city_name", "CountryId": "country_id"}).to_sql("cities", con, if_exists="append", index=False)
        c["type"].rename(columns={"AttractionTypeId": "attraction_type_id", "AttractionType": "attraction_type"}).to_sql("attraction_types", con, if_exists="append", index=False)
        c["mode"].rename(columns={"VisitModeId": "visit_mode_id", "VisitMode": "visit_mode"}).to_sql("visit_modes", con, if_exists="append", index=False)
        c["users"].rename(columns={"UserId": "user_id", "ContinentId": "continent_id", "RegionId": "region_id",
                                   "CountryId": "country_id", "CityId": "city_id"})[
            ["user_id", "continent_id", "region_id", "country_id", "city_id"]].to_sql("users", con, if_exists="append", index=False)
        a = c["attractions"]
        pd.DataFrame({
            "attraction_id": a.AttractionId, "attraction": a.Attraction, "address": a.AttractionAddress,
            "attraction_type_id": a.AttractionTypeId.astype("Int64"), "type_label": a.AttractionType,
            "type_group": a.AttractionTypeGroup, "city_id": a.AttractionCityId, "original_city_id": a.AttractionCityIdOriginal,
            "location_corrected": a.LocationCorrected.astype(int), "destination": a.AttractionDestination,
            "has_transactions": a.HasTransactions.astype(int), "source": a.Source,
            "is_duplicate_name": a.IsDuplicateNameInCity.astype(int)}).to_sql("attractions", con, if_exists="append", index=False)
        t = c["transactions"]
        pd.DataFrame({
            "transaction_id": t.TransactionId, "user_id": t.UserId, "attraction_id": t.AttractionId,
            "visit_year": t.VisitYear, "visit_month": t.VisitMonth,
            "visit_date": pd.to_datetime(t.VisitDate).dt.strftime("%Y-%m-%d"), "visit_mode_id": t.VisitMode,
            "rating": t.Rating, "season": t.VisitMonth.map(_season()), "occurrence": t.UserAttractionOccurrence}
        ).to_sql("transactions", con, if_exists="append", index=False)
        con.commit()
        bad = con.execute("PRAGMA foreign_key_check").fetchall()
        if bad:
            raise RuntimeError(f"Foreign key violations in database: {bad[:5]}")
    finally:
        con.close()
    print(f"SQLite database created: {db_path}")
    return db_path


def _season():
    from .config import SEASON_BY_MONTH
    return SEASON_BY_MONTH


def parse_queries(path: Path = SQL_DIR / "business_queries.sql") -> list[dict]:
    text = path.read_text(encoding="utf-8")
    blocks = re.split(r"(?m)^-- @name:\s*", text)[1:]
    queries = []
    for b in blocks:
        lines = b.splitlines()
        name = lines[0].strip()
        title = next((l.split("@title:")[1].strip() for l in lines if "@title:" in l), name)
        desc = next((l.split("@description:")[1].strip() for l in lines if "@description:" in l), "")
        sql = "\n".join(l for l in lines[1:] if not l.strip().startswith("--")).strip()
        queries.append({"name": name, "title": title, "description": desc, "sql": sql})
    return queries


def connect_readonly(db_path: Path = DB_PATH) -> sqlite3.Connection:
    if not Path(db_path).exists():
        raise FileNotFoundError(f"Database not found at {db_path}. Run: python scripts/setup_and_run.py --no-launch")
    return sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)


def run_query(sql: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    con = connect_readonly(db_path)
    try:
        return pd.read_sql_query(sql, con)
    finally:
        con.close()


_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|vacuum|reindex)\b", re.I)


def validate_select(sql: str) -> str:
    """Allow a single read-only SELECT/WITH statement (the connection is also opened read-only)."""
    s = sql.strip().rstrip(";").strip()
    if not s:
        raise ValueError("Query is empty.")
    if ";" in s:
        raise ValueError("Only a single statement is allowed.")
    if not re.match(r"(?is)^(select|with)\b", s):
        raise ValueError("Only SELECT queries are allowed.")
    if _FORBIDDEN.search(s):
        raise ValueError("Only read-only SELECT queries are allowed.")
    return s


def execute_all(db_path: Path = DB_PATH, save: bool = True) -> dict[str, pd.DataFrame]:
    """Run every business query; save each result as CSV plus a combined Markdown report."""
    results = {}
    SQL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    md = ["# SQL Query Results", "", "_Generated by `python -m src.sql_analysis`; every table is the real output of the query in `sql/business_queries.sql`._", ""]
    for q in parse_queries():
        df = run_query(q["sql"], db_path)
        results[q["name"]] = df
        if save:
            df.to_csv(SQL_RESULTS_DIR / f"{q['name']}.csv", index=False)
        md += [f"## {q['name']} - {q['title']}", "", q["description"], "", "```sql", q["sql"], "```", "",
               df.head(20).to_markdown(index=False), ""]
    if save:
        (SQL_DIR / "query_results.md").write_text("\n".join(md), encoding="utf-8")
    return results


if __name__ == "__main__":
    res = execute_all()
    print(f"Executed {len(res)} queries; results in reports/sql_results/ and sql/query_results.md")
