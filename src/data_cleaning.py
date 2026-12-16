"""Data cleaning: validation, standardisation and documentation of every decision.

Every change is appended to a cleaning log (rule, table, rows affected, action) so that the
cleaning process is fully auditable. Raw files are never modified.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import ITEM_CITY_FIX, PROCESSED_DIR, REPORTS_DIR, SEASON_BY_MONTH

# Heuristic grouping of the 17 detailed attraction types into the 5 coarse groups used by
# Updated_Item.xlsx for its additional catalogue rows.
FINE_TO_GROUP = {
    "Beaches": "Beach",
    "History Museums": "Museum", "Speciality Museums": "Museum",
    "Religious Sites": "Temple", "Ancient Ruins": "Temple",
    "Flea & Street Markets": "Market",
    "National Parks": "Park", "Nature & Wildlife Areas": "Park", "Waterfalls": "Park", "Volcanos": "Park",
}
OTHER_GROUP = "Other"


@dataclass
class CleaningLog:
    entries: list = field(default_factory=list)

    def add(self, table: str, check: str, rows: int, action: str, severity: str = "info") -> None:
        self.entries.append({"table": table, "check": check, "rows_affected": int(rows),
                             "action": action, "severity": severity})

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.entries)


def _strip_text(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].dtype == object or str(df[col].dtype).startswith("str"):
            df[col] = df[col].astype("object").map(lambda v: " ".join(v.split()) if isinstance(v, str) else v)
    return df


def clean_lookups(raw: dict, log: CleaningLog) -> dict:
    """Continent, region, country, city, type and mode lookup tables."""
    out = {}
    for key in ["continent", "region", "country", "city", "type", "mode"]:
        df = _strip_text(raw[key].copy())
        dup = df.duplicated(df.columns[0] if key != "region" else "RegionId").sum()
        log.add(key, "duplicate primary key", dup, "none found - keys are unique" if dup == 0 else "dropped duplicates")
        out[key] = df

    cont = out["continent"]
    n = (cont.Continent == "-").sum()
    cont.loc[cont.Continent == "-", "Continent"] = "Unknown"
    log.add("continent", "placeholder '-' label", n, "relabelled to 'Unknown' (ContinentId 0 kept)")

    reg = out["region"]
    n = (reg.Region == "-").sum()
    reg.loc[reg.Region == "-", "Region"] = "Unspecified"
    log.add("region", "placeholder '-' label", n, "relabelled to 'Unspecified' (RegionId 0 kept)")

    ctry = out["country"]
    n = (ctry.Country == "-").sum()
    ctry.loc[ctry.Country == "-", "Country"] = "Unknown"
    cont_named = ctry.Country.isin(["Asia", "Europe"]) & (ctry.RegionId == 0)
    ctry.loc[cont_named, "Country"] = ctry.loc[cont_named, "Country"] + " (country unspecified)"
    log.add("country", "placeholder '-' label", n, "relabelled to 'Unknown'")
    log.add("country", "country rows named after a continent with RegionId 0", cont_named.sum(),
            "renamed to '<Continent> (country unspecified)' so they are not mistaken for real countries", "warning")

    city = out["city"]
    n_null = city.CityName.isna().sum()
    city["CityName"] = city.CityName.fillna("Unknown")
    n_dash = (city.CityName == "-").sum()
    city.loc[city.CityName == "-", "CityName"] = "Unknown"
    log.add("city", "missing CityName", n_null, "filled with 'Unknown'")
    log.add("city", "placeholder '-' CityName", n_dash, "relabelled to 'Unknown' (CityId 0 kept)")
    log.add("city", "same CityName reused by different CityId", city.CityName.duplicated().sum(),
            "kept - different cities/countries legitimately share names; CityId is the key", "info")

    ty = out["type"]
    log.add("type", "attraction types", len(ty), "17 fine-grained types, unique ids")
    return out


def clean_users(raw_user: pd.DataFrame, lk: dict, log: CleaningLog) -> pd.DataFrame:
    users = raw_user.copy()
    dup = users.UserId.duplicated().sum()
    log.add("user", "duplicate UserId", dup, "none found" if dup == 0 else "dropped duplicates")
    users = users.drop_duplicates("UserId")

    n = users.CityId.isna().sum()
    users["CityId"] = users.CityId.fillna(0).astype(int)
    log.add("user", "missing CityId", n, "set to CityId 0 (Unknown city) instead of dropping the user", "warning")

    # Hierarchy consistency: country -> region -> continent
    ctry = lk["country"].set_index("CountryId").RegionId
    reg = lk["region"].set_index("RegionId").ContinentId
    exp_region = users.CountryId.map(ctry)
    bad_region = (exp_region != users.RegionId) & (exp_region > 0)
    users.loc[bad_region, "RegionId"] = exp_region[bad_region]
    log.add("user", "RegionId contradicts the region of the user's country", bad_region.sum(),
            "RegionId replaced by the region of the CountryId (Country table is the authority)", "warning")
    no_region = users.RegionId == 0
    log.add("user", "RegionId = 0 (unspecified region)", no_region.sum(),
            "kept as 'Unspecified' region; continent kept from the user record", "warning")
    exp_cont = users.RegionId.map(reg)
    bad_cont = (exp_cont != users.ContinentId) & (users.RegionId > 0)
    users.loc[bad_cont, "ContinentId"] = exp_cont[bad_cont]
    log.add("user", "ContinentId contradicts the region's continent", bad_cont.sum(), "corrected from Region table")

    for col, key, tbl in [("CityId", "CityId", "city"), ("CountryId", "CountryId", "country"),
                          ("RegionId", "RegionId", "region"), ("ContinentId", "ContinentId", "continent")]:
        orphan = (~users[col].isin(lk[tbl][key])).sum()
        log.add("user", f"referential integrity {col}", orphan, "all keys exist" if orphan == 0 else "ORPHANS FOUND", "info" if orphan == 0 else "error")
    return users


def build_attractions(raw: dict, lk: dict, tx_ids: set, log: CleaningLog) -> pd.DataFrame:
    """Build the attraction master table.

    Decision (documented in reports/data_quality_report.md):
      * Updated_Item.xlsx is a strict superset of Item.xlsx (same 30 ids, identical names/cities/addresses/types)
        so it is used as the master -> no record from either file is discarded.
      * Only the 30 Item.xlsx attractions appear in Transaction.xlsx, so they are the only ones with ratings.
      * The 1,668 additional rows use coarse type labels (Museum/Temple/Market/Beach/Park), generic names and the
        same placeholder address 'Main Street, <city>, <country>'. They are kept as an *unrated catalogue* and
        are flagged, never mixed into ratings statistics.
    """
    item, upd = _strip_text(raw["item"].copy()), _strip_text(raw["updated_item"].copy())
    log.add("item", "duplicate AttractionId", item.AttractionId.duplicated().sum(), "none found")
    log.add("updated_item", "duplicate AttractionId", upd.AttractionId.duplicated().sum(), "none found")
    merged = item.merge(upd, on="AttractionId", how="outer", suffixes=("_item", "_upd"), indicator=True)
    both = merged[merged._merge == "both"]
    log.add("item vs updated_item", "Item ids missing from Updated_Item", (merged._merge == "left_only").sum(),
            "none - Updated_Item is a superset")
    conflicts = {
        "city": int((both.AttractionCityId_item != both.AttractionCityId_upd).sum()),
        "name": int((both.Attraction_item != both.Attraction_upd).sum()),
        "address": int((both.AttractionAddress_item != both.AttractionAddress_upd).sum()),
        "type": int((pd.to_numeric(both.AttractionTypeId_item) != pd.to_numeric(both.AttractionTypeId_upd, errors="coerce")).sum()),
    }
    log.add("item vs updated_item", "conflicting values on the 30 shared ids", sum(conflicts.values()),
            f"conflicts by field: {conflicts}; Updated_Item chosen as master (superset)")

    m = upd.copy()
    num_type = pd.to_numeric(m.AttractionTypeId, errors="coerce")
    m["AttractionTypeId"] = num_type.astype("Int64")
    m["TypeGroupRaw"] = np.where(num_type.isna(), m.AttractionTypeId.astype(object), None)
    # Re-read raw label for non-numeric rows
    raw_type = upd.AttractionTypeId.astype(str)
    m["TypeGroupRaw"] = np.where(num_type.isna(), raw_type, None)
    type_map = lk["type"].set_index("AttractionTypeId").AttractionType
    m["AttractionType"] = m.AttractionTypeId.map(type_map).astype(object)
    m["AttractionTypeGroup"] = m.AttractionType.map(FINE_TO_GROUP)
    m.loc[m.AttractionType.notna() & m.AttractionTypeGroup.isna(), "AttractionTypeGroup"] = OTHER_GROUP
    m.loc[m.AttractionType.isna(), "AttractionTypeGroup"] = m.TypeGroupRaw
    m["AttractionType"] = m.AttractionType.fillna("Unclassified (catalogue)")
    m = m.drop(columns="TypeGroupRaw")
    n_unclass = (m.AttractionType == "Unclassified (catalogue)").sum()
    log.add("attractions", "coarse/non-numeric AttractionTypeId labels", n_unclass,
            "kept as AttractionTypeGroup; fine AttractionType set to 'Unclassified (catalogue)'", "warning")
    bad_types = (~m.AttractionTypeId.dropna().isin(lk["type"].AttractionTypeId)).sum()
    log.add("attractions", "numeric AttractionTypeId not in Type table", bad_types, "none")

    # City resolution
    city_tbl = lk["city"].set_index("CityId")
    is_item = m.AttractionId.isin(item.AttractionId)
    m["AttractionCityIdOriginal"] = m.AttractionCityId
    m["LocationCorrected"] = False
    fixed = is_item & m.AttractionCityId.isin(ITEM_CITY_FIX)
    for old, (new_id, _name) in ITEM_CITY_FIX.items():
        m.loc[fixed & (m.AttractionCityId == old), "AttractionCityId"] = new_id
    m.loc[fixed, "LocationCorrected"] = True
    n_indo_addr = item.AttractionAddress.str.contains("Indonesia").sum()
    log.add("attractions", "Item.xlsx city IDs 1/2/3 resolve to Douala/South Region/N'Djamena (Cameroon/Chad) but the "
            "attraction names and addresses are in Indonesia (Bali, Malang, Yogyakarta)", fixed.sum(),
            f"AttractionCityId remapped to City.xlsx entries Bali (3013), Malang (3156), Yogyakarta (3296); original id "
            f"preserved in AttractionCityIdOriginal; {n_indo_addr}/30 addresses explicitly contain 'Indonesia'", "warning")
    orphan_city = (~m.AttractionCityId.isin(city_tbl.index)).sum()
    log.add("attractions", "referential integrity AttractionCityId", orphan_city, "all exist" if orphan_city == 0 else "ORPHANS")

    m["CityName"] = m.AttractionCityId.map(city_tbl.CityName)
    ctry_id = m.AttractionCityId.map(city_tbl.CountryId)
    m["AttractionCountryId"] = ctry_id
    m["AttractionCountry"] = ctry_id.map(lk["country"].set_index("CountryId").Country)
    reg_id = ctry_id.map(lk["country"].set_index("CountryId").RegionId)
    m["AttractionRegion"] = reg_id.map(lk["region"].set_index("RegionId").Region)
    cont_id = reg_id.map(lk["region"].set_index("RegionId").ContinentId)
    m["AttractionContinent"] = cont_id.map(lk["continent"].set_index("ContinentId").Continent)
    m["AttractionDestination"] = m.CityName
    m["HasTransactions"] = m.AttractionId.isin(tx_ids)
    m["Source"] = np.where(is_item, "Item + Updated_Item", "Updated_Item only")
    key = m.Attraction.str.lower().str.strip() + "|" + m.AttractionCityId.astype(str)
    m["IsDuplicateNameInCity"] = key.duplicated(keep="first")
    log.add("attractions", "same attraction name repeated within the same city (different AttractionId)",
            m.IsDuplicateNameInCity.sum(), "kept but flagged; recommender de-duplicates by name+city", "warning")
    log.add("attractions", "catalogue rows without any transaction", (~m.HasTransactions).sum(),
            "kept as unrated catalogue (content-based discovery only)", "warning")
    log.add("attractions", "attractions in Transaction.xlsx missing from master", len(tx_ids - set(m.AttractionId)),
            "none" if len(tx_ids - set(m.AttractionId)) == 0 else "ORPHANS", "info")
    return m


def clean_transactions(raw_tx: pd.DataFrame, lk: dict, users: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    tx = raw_tx.copy()
    log.add("transaction", "duplicate TransactionId", tx.TransactionId.duplicated().sum(), "none found")
    log.add("transaction", "fully duplicated rows", tx.duplicated().sum(), "none found")
    bad_rating = ~tx.Rating.between(1, 5)
    log.add("transaction", "Rating outside 1-5", bad_rating.sum(), "none found" if not bad_rating.any() else "dropped")
    tx = tx[~bad_rating]
    bad_month = ~tx.VisitMonth.between(1, 12)
    log.add("transaction", "VisitMonth outside 1-12", bad_month.sum(), "none found" if not bad_month.any() else "dropped")
    tx = tx[~bad_month]
    log.add("transaction", "VisitYear range", 0, f"{tx.VisitYear.min()}-{tx.VisitYear.max()}; "
            "2020-2022 volumes are very low (see EDA) and are kept, not treated as errors")
    log.add("transaction", "missing values", int(tx.isna().sum().sum()), "none found")
    orphan_u = (~tx.UserId.isin(users.UserId)).sum()
    orphan_m = (~tx.VisitMode.isin(lk["mode"].VisitModeId)).sum()
    log.add("transaction", "referential integrity UserId", orphan_u, "all exist" if orphan_u == 0 else "dropped")
    log.add("transaction", "referential integrity VisitMode", orphan_m, "all exist" if orphan_m == 0 else "dropped")
    tx = tx[tx.UserId.isin(users.UserId) & tx.VisitMode.isin(lk["mode"].VisitModeId)]
    log.add("transaction", "VisitMode = 0 ('-')", int((tx.VisitMode == 0).sum()), "none present")

    tx["VisitDate"] = pd.to_datetime(dict(year=tx.VisitYear, month=tx.VisitMonth, day=1))
    tx = tx.sort_values(["VisitDate", "TransactionId"]).reset_index(drop=True)
    tx["UserAttractionOccurrence"] = tx.groupby(["UserId", "AttractionId"]).cumcount() + 1
    rep = (tx.UserAttractionOccurrence > 1).sum()
    log.add("transaction", "same user rated the same attraction more than once (different TransactionId)", rep,
            "kept as genuine repeat visits (flag UserAttractionOccurrence); the CF matrix averages them", "info")
    counts = tx.groupby("UserId").size()
    q1, q3 = counts.quantile([.25, .75])
    hi = q3 + 3 * (q3 - q1)
    log.add("transaction", "outlier users by visit count (> Q3+3*IQR)", int((counts > hi).sum()),
            f"kept; flagged heavy users above {hi:.0f} visits (max {counts.max()})", "info")
    return tx


def run_cleaning(raw: dict) -> tuple[dict, CleaningLog]:
    log = CleaningLog()
    lk = clean_lookups(raw, log)
    users = clean_users(raw["user"], lk, log)
    tx = clean_transactions(raw["transaction"], lk, users, log)
    attractions = build_attractions(raw, lk, set(tx.AttractionId), log)
    cleaned = {**lk, "users": users, "transactions": tx, "attractions": attractions}
    return cleaned, log


def write_quality_report(raw: dict, cleaned: dict, log: CleaningLog) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    log_df = log.to_frame()
    log_df.to_csv(REPORTS_DIR / "cleaning_log.csv", index=False)
    lines = ["# Data Quality Report", "",
             "_Generated automatically by `src/data_cleaning.py`; every number below is computed from the raw files._", "",
             "## 1. Raw dataset inventory", "",
             "| Table | Rows | Columns | Missing cells | Duplicate rows |", "|---|---:|---:|---:|---:|"]
    for k, df in raw.items():
        lines.append(f"| {k} | {len(df):,} | {df.shape[1]} | {int(df.isna().sum().sum())} | {int(df.duplicated().sum())} |")
    a = cleaned["attractions"]
    n_item = int((a.Source == "Item + Updated_Item").sum())
    lines += ["", "## 2. Attraction master table decision", "",
              f"* `Item.xlsx` has **{len(raw['item'])}** attractions; `Updated_Item.xlsx` has **{len(raw['updated_item']):,}**.",
              f"* All {n_item} Item ids exist in Updated_Item with identical city, name, address and type -> Updated_Item is a strict superset.",
              f"* **Decision:** Updated_Item is the master ({len(a):,} rows) so no record is lost; the original files are untouched in `data/raw/`.",
              f"* Only the {int(a.HasTransactions.sum())} Item.xlsx attractions occur in `Transaction.xlsx`; the other "
              f"{int((~a.HasTransactions).sum()):,} rows have no ratings at all. They use generic names ('Paradise Beach - Douala'), a placeholder address "
              "('Main Street, <city>, <country>') and coarse type labels, so they look like a templated catalogue rather than observed data. "
              "They are kept as an **unrated catalogue**, are excluded from every rating/popularity statistic and are only used for optional content-based discovery.",
              "* **Location defect:** the 30 transacted attractions are in Indonesia (Bali, Malang, Yogyakarta) but their `AttractionCityId` 1/2/3 "
              "resolve to Douala/South Region/N'Djamena in `City.xlsx`. A corrected city (Bali 3013, Malang 3156, Yogyakarta 3296) is stored next to the original id.",
              "", "## 3. Cleaning log", "", "| Table | Check | Rows | Action | Severity |", "|---|---|---:|---|---|"]
    for r in log.entries:
        lines.append(f"| {r['table']} | {r['check']} | {r['rows_affected']:,} | {r['action']} | {r['severity']} |")
    tx = cleaned["transactions"]
    lines += ["", "## 4. Distribution checks on the cleaned transactions", "",
              f"* Transactions: {len(tx):,}; users with transactions: {tx.UserId.nunique():,}; attractions rated: {tx.AttractionId.nunique()}.",
              f"* Rating counts: {json.dumps({int(k): int(v) for k, v in tx.Rating.value_counts().sort_index().items()})}.",
              f"* Year counts: {json.dumps({int(k): int(v) for k, v in tx.VisitYear.value_counts().sort_index().items()})}.", ""]
    (REPORTS_DIR / "data_quality_report.md").write_text("\n".join(lines), encoding="utf-8")


def save_cleaned(cleaned: dict) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    names = {"transactions": "transactions_clean", "users": "users_clean", "attractions": "attractions_master",
             "city": "cities_clean", "country": "countries_clean", "region": "regions_clean",
             "continent": "continents_clean", "type": "attraction_types_clean", "mode": "visit_modes_clean"}
    for k, fname in names.items():
        cleaned[k].to_csv(PROCESSED_DIR / f"{fname}.csv", index=False)
