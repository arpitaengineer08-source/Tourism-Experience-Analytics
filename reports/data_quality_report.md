# Data Quality Report

_Generated automatically by `src/data_cleaning.py`; every number below is computed from the raw files._

## 1. Raw dataset inventory

| Table | Rows | Columns | Missing cells | Duplicate rows |
|---|---:|---:|---:|---:|
| transaction | 52,930 | 7 | 0 | 0 |
| user | 33,530 | 5 | 4 | 0 |
| city | 9,143 | 3 | 1 | 0 |
| type | 17 | 2 | 0 | 0 |
| mode | 6 | 2 | 0 | 0 |
| continent | 6 | 2 | 0 | 0 |
| country | 165 | 3 | 0 | 0 |
| region | 22 | 3 | 0 | 0 |
| item | 30 | 5 | 0 | 0 |
| updated_item | 1,698 | 5 | 0 | 0 |

## 2. Attraction master table decision

* `Item.xlsx` has **30** attractions; `Updated_Item.xlsx` has **1,698**.
* All 30 Item ids exist in Updated_Item with identical city, name, address and type -> Updated_Item is a strict superset.
* **Decision:** Updated_Item is the master (1,698 rows) so no record is lost; the original files are untouched in `data/raw/`.
* Only the 30 Item.xlsx attractions occur in `Transaction.xlsx`; the other 1,668 rows have no ratings at all. They use generic names ('Paradise Beach - Douala'), a placeholder address ('Main Street, <city>, <country>') and coarse type labels, so they look like a templated catalogue rather than observed data. They are kept as an **unrated catalogue**, are excluded from every rating/popularity statistic and are only used for optional content-based discovery.
* **Location defect:** the 30 transacted attractions are in Indonesia (Bali, Malang, Yogyakarta) but their `AttractionCityId` 1/2/3 resolve to Douala/South Region/N'Djamena in `City.xlsx`. A corrected city (Bali 3013, Malang 3156, Yogyakarta 3296) is stored next to the original id.

## 3. Cleaning log

| Table | Check | Rows | Action | Severity |
|---|---|---:|---|---|
| continent | duplicate primary key | 0 | none found - keys are unique | info |
| region | duplicate primary key | 0 | none found - keys are unique | info |
| country | duplicate primary key | 0 | none found - keys are unique | info |
| city | duplicate primary key | 0 | none found - keys are unique | info |
| type | duplicate primary key | 0 | none found - keys are unique | info |
| mode | duplicate primary key | 0 | none found - keys are unique | info |
| continent | placeholder '-' label | 1 | relabelled to 'Unknown' (ContinentId 0 kept) | info |
| region | placeholder '-' label | 1 | relabelled to 'Unspecified' (RegionId 0 kept) | info |
| country | placeholder '-' label | 1 | relabelled to 'Unknown' | info |
| country | country rows named after a continent with RegionId 0 | 2 | renamed to '<Continent> (country unspecified)' so they are not mistaken for real countries | warning |
| city | missing CityName | 1 | filled with 'Unknown' | info |
| city | placeholder '-' CityName | 8 | relabelled to 'Unknown' (CityId 0 kept) | info |
| city | same CityName reused by different CityId | 376 | kept - different cities/countries legitimately share names; CityId is the key | info |
| type | attraction types | 17 | 17 fine-grained types, unique ids | info |
| user | duplicate UserId | 0 | none found | info |
| user | missing CityId | 4 | set to CityId 0 (Unknown city) instead of dropping the user | warning |
| user | RegionId contradicts the region of the user's country | 1 | RegionId replaced by the region of the CountryId (Country table is the authority) | warning |
| user | RegionId = 0 (unspecified region) | 19 | kept as 'Unspecified' region; continent kept from the user record | warning |
| user | ContinentId contradicts the region's continent | 1 | corrected from Region table | info |
| user | referential integrity CityId | 0 | all keys exist | info |
| user | referential integrity CountryId | 0 | all keys exist | info |
| user | referential integrity RegionId | 0 | all keys exist | info |
| user | referential integrity ContinentId | 0 | all keys exist | info |
| transaction | duplicate TransactionId | 0 | none found | info |
| transaction | fully duplicated rows | 0 | none found | info |
| transaction | Rating outside 1-5 | 0 | none found | info |
| transaction | VisitMonth outside 1-12 | 0 | none found | info |
| transaction | VisitYear range | 0 | 2013-2022; 2020-2022 volumes are very low (see EDA) and are kept, not treated as errors | info |
| transaction | missing values | 0 | none found | info |
| transaction | referential integrity UserId | 0 | all exist | info |
| transaction | referential integrity VisitMode | 0 | all exist | info |
| transaction | VisitMode = 0 ('-') | 0 | none present | info |
| transaction | same user rated the same attraction more than once (different TransactionId) | 7,655 | kept as genuine repeat visits (flag UserAttractionOccurrence); the CF matrix averages them | info |
| transaction | outlier users by visit count (> Q3+3*IQR) | 551 | kept; flagged heavy users above 5 visits (max 59) | info |
| item | duplicate AttractionId | 0 | none found | info |
| updated_item | duplicate AttractionId | 0 | none found | info |
| item vs updated_item | Item ids missing from Updated_Item | 0 | none - Updated_Item is a superset | info |
| item vs updated_item | conflicting values on the 30 shared ids | 0 | conflicts by field: {'city': 0, 'name': 0, 'address': 0, 'type': 0}; Updated_Item chosen as master (superset) | info |
| attractions | coarse/non-numeric AttractionTypeId labels | 1,668 | kept as AttractionTypeGroup; fine AttractionType set to 'Unclassified (catalogue)' | warning |
| attractions | numeric AttractionTypeId not in Type table | 0 | none | info |
| attractions | Item.xlsx city IDs 1/2/3 resolve to Douala/South Region/N'Djamena (Cameroon/Chad) but the attraction names and addresses are in Indonesia (Bali, Malang, Yogyakarta) | 30 | AttractionCityId remapped to City.xlsx entries Bali (3013), Malang (3156), Yogyakarta (3296); original id preserved in AttractionCityIdOriginal; 16/30 addresses explicitly contain 'Indonesia' | warning |
| attractions | referential integrity AttractionCityId | 0 | all exist | info |
| attractions | same attraction name repeated within the same city (different AttractionId) | 133 | kept but flagged; recommender de-duplicates by name+city | warning |
| attractions | catalogue rows without any transaction | 1,668 | kept as unrated catalogue (content-based discovery only) | warning |
| attractions | attractions in Transaction.xlsx missing from master | 0 | none | info |

## 4. Distribution checks on the cleaned transactions

* Transactions: 52,930; users with transactions: 33,530; attractions rated: 30.
* Rating counts: {"1": 1263, "2": 2035, "3": 7730, "4": 17966, "5": 23936}.
* Year counts: {"2013": 2983, "2014": 4808, "2015": 8687, "2016": 12823, "2017": 9444, "2018": 7461, "2019": 5913, "2020": 529, "2021": 35, "2022": 247}.
