# Data dictionary

## Raw files (`data/raw/`, unmodified)
| File | Rows | Columns |
|---|---:|---|
| Transaction.xlsx | 52,930 | TransactionId, UserId, VisitYear, VisitMonth, VisitMode (id), AttractionId, Rating |
| User.xlsx | 33,530 | UserId, ContinentId, RegionId, CountryId, CityId (4 missing) |
| City.xlsx | 9,143 | CityId, CityName (1 missing), CountryId |
| Country.xlsx | 165 | CountryId, Country, RegionId |
| Region.xlsx | 22 | Region, RegionId, ContinentId |
| Continent.xlsx | 6 | ContinentId, Continent |
| Type.xlsx | 17 | AttractionTypeId, AttractionType |
| Mode.xlsx | 6 | VisitModeId, VisitMode (`-`, Business, Couples, Family, Friends, Solo) |
| Item.xlsx | 30 | AttractionId, AttractionCityId, AttractionTypeId, Attraction, AttractionAddress |
| Additional_Data_for_Attraction_Sites/Updated_Item.xlsx | 1,698 | same columns; AttractionTypeId is numeric for 30 rows and a coarse label (Museum/Temple/Market/Beach/Park) for 1,668 |

## Cleaned attraction master (`data/processed/attractions_master.csv`)
| Column | Meaning |
|---|---|
| AttractionId, Attraction, AttractionAddress | from Updated_Item |
| AttractionTypeId | numeric type id (null for catalogue-only rows) |
| AttractionType | fine type from Type.xlsx, or `Unclassified (catalogue)` |
| AttractionTypeGroup | coarse group: Beach, Museum, Temple, Market, Park, Other (heuristic mapping for the 30 rated rows) |
| AttractionCityId | **corrected** city id (30 rated attractions remapped to Bali/Malang/Yogyakarta) |
| AttractionCityIdOriginal, LocationCorrected | original id and whether it was corrected |
| CityName, AttractionCountry, AttractionRegion, AttractionContinent, AttractionDestination | resolved via City→Country→Region→Continent |
| HasTransactions | attraction occurs in Transaction.xlsx (30 True) |
| Source | `Item + Updated_Item` or `Updated_Item only` |
| IsDuplicateNameInCity | same name + city as an earlier row |

## Analytic dataset (`data/processed/analytic_dataset.csv`, one row per transaction)
| Group | Columns |
|---|---|
| Transaction | TransactionId, UserId, VisitYear, VisitMonth, VisitDate (1st of month), VisitMode (id), VisitModeName, Rating, UserAttractionOccurrence |
| User geography | ContinentId, RegionId, CountryId, CityId, UserContinent, UserRegion, UserCountry, UserCity |
| Attraction | AttractionId, Attraction, AttractionAddress, AttractionTypeId, AttractionType, AttractionTypeGroup, AttractionCityId, AttractionCity, AttractionDestination, AttractionCountry, AttractionContinent |
| Derived | VisitSeason (calendar season by month), VisitQuarter, IsDomesticVisitor (user country = attraction country), UserCountryRegion |
| Descriptive aggregates (whole data; **not model inputs**) | UserTotalVisits, UserAvgRating, UserDistinctAttractions, UserActiveMonths, UserTravelFrequency, AttractionVisitCount, AttractionAvgRating, AttractionPopularityRank |
| Prior history (strictly earlier months) | PriorVisits, PriorShare_Business/Couples/Family/Friends/Solo |
| Model helper | MonthSin, MonthCos |

## Model-time features
`HistoryFeatureAdder` creates (training fold only; out-of-fold for training rows): `UserAvgRatingHist`, `UserVisitsHist`, `AttrAvgRatingHist`, `AttrVisitsHist` (regression) and `AttrVisitsHist` (classification).

## SQLite tables
See `sql/schema.sql` (snake_case names: users.user_id, attractions.type_group, transactions.rating, …).
