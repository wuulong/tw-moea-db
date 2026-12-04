-- ==============================================================================
-- 🏭 e20: 工廠、標準與檢驗模組 Schema
-- ==============================================================================

CREATE TABLE IF NOT EXISTS e20_factories (
    factory_id TEXT PRIMARY KEY,
    factory_name TEXT NOT NULL,
    factory_type TEXT NOT NULL,           -- TEMP_FACTORY | TOURISM_FACTORY | GRAVEL_PLANT
    tax_id TEXT DEFAULT '',
    county TEXT DEFAULT '',
    town TEXT DEFAULT '',
    address TEXT DEFAULT '',
    industry_category TEXT DEFAULT '',
    main_product TEXT DEFAULT '',
    approved_date TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    url TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e20_fac_county ON e20_factories(county);
CREATE INDEX IF NOT EXISTS idx_e20_fac_tax ON e20_factories(tax_id);
CREATE INDEX IF NOT EXISTS idx_e20_fac_type ON e20_factories(factory_type);

CREATE TABLE IF NOT EXISTS e20_green_vendors (
    record_id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    tax_id TEXT DEFAULT '',
    category TEXT NOT NULL,               -- GREEN_PRODUCT | GREEN_TECH | HVAC_VENDOR
    item_name TEXT DEFAULT '',
    county TEXT DEFAULT '',
    address TEXT DEFAULT '',
    status TEXT DEFAULT '',
    valid_date TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e20_gv_tax ON e20_green_vendors(tax_id);
CREATE INDEX IF NOT EXISTS idx_e20_gv_cat ON e20_green_vendors(category);

CREATE TABLE IF NOT EXISTS e20_bsmi_cns_certs (
    cert_id TEXT PRIMARY KEY,
    cert_source TEXT NOT NULL,            -- BSMI_DOC | BSMI_INSPECTED | CNS_MARK | CNS_MIT
    title TEXT NOT NULL,
    company_name TEXT DEFAULT '',
    tax_id TEXT DEFAULT '',
    status TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE VIEW IF NOT EXISTS v_e20_factory_summary AS
SELECT
    factory_id AS entity_id,
    factory_name AS entity_name,
    factory_type AS category,
    tax_id,
    county,
    town,
    address,
    approved_date AS ref_date
FROM e20_factories
UNION ALL
SELECT
    record_id AS entity_id,
    company_name AS entity_name,
    category,
    tax_id,
    county,
    '' AS town,
    address,
    valid_date AS ref_date
FROM e20_green_vendors;
