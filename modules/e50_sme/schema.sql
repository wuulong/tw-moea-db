-- ==============================================================================
-- 🚀 e50: 中小企業、創新與獎補助模組 Schema
-- ==============================================================================

CREATE TABLE IF NOT EXISTS e50_sme_grants (
    grant_id TEXT PRIMARY KEY,
    project_name TEXT NOT NULL,
    recipient_name TEXT DEFAULT '',
    tax_id TEXT DEFAULT '',
    grant_type TEXT NOT NULL,             -- SBIR | LOCAL_INDUSTRY
    county TEXT DEFAULT '',
    approved_date TEXT DEFAULT '',
    amount_ntd REAL,
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e50_grants_tax ON e50_sme_grants(tax_id);
CREATE INDEX IF NOT EXISTS idx_e50_grants_county ON e50_sme_grants(county);

CREATE TABLE IF NOT EXISTS e50_sme_vendors (
    vendor_id TEXT PRIMARY KEY,
    org_name TEXT NOT NULL,
    vendor_type TEXT NOT NULL,            -- SBTR | SOCIAL_INNOVATION | YOUTH_STARTUP
    tax_id TEXT DEFAULT '',
    county TEXT DEFAULT '',
    address TEXT DEFAULT '',
    url TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e50_vendors_tax ON e50_sme_vendors(tax_id);

CREATE VIEW IF NOT EXISTS v_e50_sme_summary AS
SELECT
    grant_id AS entity_id,
    project_name AS entity_name,
    grant_type AS category,
    tax_id,
    county,
    amount_ntd AS metric_val
FROM e50_sme_grants
UNION ALL
SELECT
    vendor_id AS entity_id,
    org_name AS entity_name,
    vendor_type AS category,
    tax_id,
    county,
    NULL AS metric_val
FROM e50_sme_vendors;
