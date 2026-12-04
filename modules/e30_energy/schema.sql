-- ==============================================================================
-- ⚡ e30: 能源、油氣與節能模組 Schema
-- ==============================================================================

CREATE TABLE IF NOT EXISTS e30_energy_stats (
    stat_id TEXT PRIMARY KEY,
    period_iso TEXT NOT NULL,
    metric_type TEXT NOT NULL,            -- CRUDE_IMPORT | GAS_MONTHLY | GAS_YEARLY
    unit TEXT DEFAULT '',
    total_val REAL,
    payload_json TEXT DEFAULT '{}',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e30_stats_type ON e30_energy_stats(metric_type, period_iso);

CREATE TABLE IF NOT EXISTS e30_energy_vendors (
    vendor_id TEXT PRIMARY KEY,
    vendor_name TEXT NOT NULL,
    vendor_type TEXT NOT NULL,            -- ESCO | FUEL_WHOLESALER | LPG_BOTTLING | LPG_DEALER
    tax_id TEXT DEFAULT '',
    county TEXT DEFAULT '',
    address TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    specialty TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e30_vendors_type ON e30_energy_vendors(vendor_type);
CREATE INDEX IF NOT EXISTS idx_e30_vendors_county ON e30_energy_vendors(county);

CREATE TABLE IF NOT EXISTS e30_energy_labels (
    label_id TEXT PRIMARY KEY,
    product_model TEXT NOT NULL,
    brand TEXT DEFAULT '',
    company_name TEXT DEFAULT '',
    annual_kwh REAL,
    start_date TEXT DEFAULT '',
    end_date TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE VIEW IF NOT EXISTS v_e30_energy_overview AS
SELECT
    vendor_id AS entity_id,
    vendor_name AS entity_name,
    vendor_type AS category,
    county,
    address,
    phone AS extra_info
FROM e30_energy_vendors
UNION ALL
SELECT
    label_id AS entity_id,
    product_model AS entity_name,
    'ENERGY_LABEL' AS category,
    '' AS county,
    company_name AS address,
    CAST(annual_kwh AS TEXT) || ' kWh/yr' AS extra_info
FROM e30_energy_labels;
