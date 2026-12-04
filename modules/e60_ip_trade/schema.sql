-- ==============================================================================
-- 🌐 e60: 智慧財產權與國際貿易模組 Schema
-- ==============================================================================

CREATE TABLE IF NOT EXISTS e60_ip_records (
    record_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    record_type TEXT NOT NULL,            -- FAMOUS_TRADEMARK | PATENT_AGENT | INVENTION_EXAM
    owner_name TEXT DEFAULT '',
    ref_date TEXT DEFAULT '',
    payload_json TEXT DEFAULT '{}',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e60_ip_type ON e60_ip_records(record_type);

CREATE TABLE IF NOT EXISTS e60_trade_grants (
    grant_id TEXT PRIMARY KEY,
    recipient_name TEXT NOT NULL,
    tax_id TEXT DEFAULT '',
    grant_type TEXT NOT NULL,             -- TRADE_ASSOC | TRADE_MICE
    county TEXT DEFAULT '',
    approved_date TEXT DEFAULT '',
    amount_ntd REAL,
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e60_trade_tax ON e60_trade_grants(tax_id);

CREATE VIEW IF NOT EXISTS v_e60_ip_trade_summary AS
SELECT
    record_id AS entity_id,
    title AS entity_name,
    record_type AS category,
    owner_name AS sub_info,
    ref_date AS ref_date,
    NULL AS amount_ntd
FROM e60_ip_records
UNION ALL
SELECT
    grant_id AS entity_id,
    recipient_name AS entity_name,
    grant_type AS category,
    tax_id AS sub_info,
    approved_date AS ref_date,
    amount_ntd
FROM e60_trade_grants;
