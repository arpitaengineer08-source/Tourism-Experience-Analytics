-- Tourism Intelligence - SQLite schema (normalised, with foreign keys and indexes)
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_visits;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS attractions;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS visit_modes;
DROP TABLE IF EXISTS attraction_types;
DROP TABLE IF EXISTS cities;
DROP TABLE IF EXISTS countries;
DROP TABLE IF EXISTS regions;
DROP TABLE IF EXISTS continents;

CREATE TABLE continents (
    continent_id INTEGER PRIMARY KEY,
    continent    TEXT NOT NULL
);
CREATE TABLE regions (
    region_id    INTEGER PRIMARY KEY,
    region       TEXT NOT NULL,
    continent_id INTEGER NOT NULL REFERENCES continents(continent_id)
);
CREATE TABLE countries (
    country_id INTEGER PRIMARY KEY,
    country    TEXT NOT NULL,
    region_id  INTEGER NOT NULL REFERENCES regions(region_id)
);
CREATE TABLE cities (
    city_id    INTEGER PRIMARY KEY,
    city_name  TEXT NOT NULL,
    country_id INTEGER NOT NULL REFERENCES countries(country_id)
);
CREATE TABLE attraction_types (
    attraction_type_id INTEGER PRIMARY KEY,
    attraction_type    TEXT NOT NULL
);
CREATE TABLE visit_modes (
    visit_mode_id INTEGER PRIMARY KEY,
    visit_mode    TEXT NOT NULL
);
CREATE TABLE users (
    user_id      INTEGER PRIMARY KEY,
    continent_id INTEGER NOT NULL REFERENCES continents(continent_id),
    region_id    INTEGER NOT NULL REFERENCES regions(region_id),
    country_id   INTEGER NOT NULL REFERENCES countries(country_id),
    city_id      INTEGER NOT NULL REFERENCES cities(city_id)
);
CREATE TABLE attractions (
    attraction_id       INTEGER PRIMARY KEY,
    attraction          TEXT NOT NULL,
    address             TEXT,
    attraction_type_id  INTEGER REFERENCES attraction_types(attraction_type_id),
    type_label          TEXT NOT NULL,          -- fine type or 'Unclassified (catalogue)'
    type_group          TEXT NOT NULL,          -- Beach / Museum / Temple / Market / Park / Other
    city_id             INTEGER NOT NULL REFERENCES cities(city_id),   -- corrected city
    original_city_id    INTEGER NOT NULL,                              -- id as supplied in the raw file
    location_corrected  INTEGER NOT NULL CHECK (location_corrected IN (0,1)),
    destination         TEXT NOT NULL,
    has_transactions    INTEGER NOT NULL CHECK (has_transactions IN (0,1)),
    source              TEXT NOT NULL,
    is_duplicate_name   INTEGER NOT NULL CHECK (is_duplicate_name IN (0,1))
);
CREATE TABLE transactions (
    transaction_id INTEGER PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    attraction_id  INTEGER NOT NULL REFERENCES attractions(attraction_id),
    visit_year     INTEGER NOT NULL,
    visit_month    INTEGER NOT NULL CHECK (visit_month BETWEEN 1 AND 12),
    visit_date     TEXT NOT NULL,
    visit_mode_id  INTEGER NOT NULL REFERENCES visit_modes(visit_mode_id),
    rating         INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    season         TEXT NOT NULL,
    occurrence     INTEGER NOT NULL            -- n-th time this user rated this attraction
);

CREATE INDEX idx_tx_user       ON transactions(user_id);
CREATE INDEX idx_tx_attraction ON transactions(attraction_id);
CREATE INDEX idx_tx_date       ON transactions(visit_year, visit_month);
CREATE INDEX idx_tx_mode       ON transactions(visit_mode_id);
CREATE INDEX idx_users_country ON users(country_id);
CREATE INDEX idx_attr_city     ON attractions(city_id);

-- Convenience view joining everything needed by most analytics queries
CREATE VIEW v_visits AS
SELECT t.transaction_id, t.user_id, t.visit_year, t.visit_month, t.visit_date, t.season, t.rating, t.occurrence,
       vm.visit_mode,
       a.attraction_id, a.attraction, a.type_label, a.type_group, a.destination,
       uc.country AS user_country, ur.region AS user_region, ucn.continent AS user_continent,
       ac.country AS attraction_country,
       CASE WHEN uc.country = ac.country THEN 1 ELSE 0 END AS is_domestic
FROM transactions t
JOIN visit_modes vm   ON vm.visit_mode_id = t.visit_mode_id
JOIN attractions a    ON a.attraction_id = t.attraction_id
JOIN cities acity     ON acity.city_id = a.city_id
JOIN countries ac     ON ac.country_id = acity.country_id
JOIN users u          ON u.user_id = t.user_id
JOIN countries uc     ON uc.country_id = u.country_id
JOIN regions ur       ON ur.region_id = u.region_id
JOIN continents ucn   ON ucn.continent_id = u.continent_id;
