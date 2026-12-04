-- ==============================================================================
-- 💧 e40: 水利署水文、水庫與災防模組 Schema
-- ==============================================================================

CREATE TABLE IF NOT EXISTS e40_water_stations (
    station_id TEXT PRIMARY KEY,
    station_name TEXT NOT NULL,
    station_type TEXT NOT NULL,           -- RESERVOIR | RIVER_LEVEL | RAIN | GROUNDWATER | CAMERA | GATE | OTHER
    basin_name TEXT DEFAULT '',
    county TEXT DEFAULT '',
    lat REAL,
    lon REAL,
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e40_st_type ON e40_water_stations(station_type);
CREATE INDEX IF NOT EXISTS idx_e40_st_county ON e40_water_stations(county);

CREATE TABLE IF NOT EXISTS e40_water_observations (
    obs_id TEXT PRIMARY KEY,
    station_id TEXT DEFAULT '',
    station_name TEXT NOT NULL,
    obs_type TEXT NOT NULL,               -- RESERVOIR_DAILY | REALTIME_LEVEL | BASIN_RAIN | FLOOD_DEPTH | OTHER
    obs_time TEXT DEFAULT '',
    value_num REAL,
    unit TEXT DEFAULT '',
    payload_json TEXT DEFAULT '{}',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e40_obs_type ON e40_water_observations(obs_type);

CREATE VIEW IF NOT EXISTS v_e40_water_summary AS
SELECT
    station_id AS entity_id,
    station_name AS entity_name,
    station_type AS category,
    basin_name,
    county,
    lat,
    lon
FROM e40_water_stations;
