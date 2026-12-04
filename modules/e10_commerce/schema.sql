-- ==============================================================================
-- 🏢 e10: 商業登記與公司治理模組 Schema
-- ==============================================================================

CREATE TABLE IF NOT EXISTS e10_companies (
    tax_id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    address TEXT DEFAULT '',
    county TEXT DEFAULT '',
    town TEXT DEFAULT '',
    capital_amount REAL,
    paid_in_capital REAL,
    operating_capital REAL,
    setup_date TEXT DEFAULT '',
    company_status TEXT DEFAULT '',
    fiscal_address TEXT DEFAULT '',
    industry_codes TEXT DEFAULT '',
    stock_code TEXT DEFAULT '',
    industry_category TEXT DEFAULT '',
    trademark_info TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e10_comp_county ON e10_companies(county);
CREATE INDEX IF NOT EXISTS idx_e10_comp_status ON e10_companies(company_status);
CREATE INDEX IF NOT EXISTS idx_e10_comp_name ON e10_companies(company_name);

CREATE TABLE IF NOT EXISTS e10_businesses (
    tax_id TEXT PRIMARY KEY,
    business_name TEXT NOT NULL,
    address TEXT DEFAULT '',
    county TEXT DEFAULT '',
    town TEXT DEFAULT '',
    paid_in_capital REAL,
    setup_date TEXT DEFAULT '',
    fiscal_address TEXT DEFAULT '',
    industry_codes TEXT DEFAULT '',
    source_file TEXT DEFAULT '',
    updated_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_e10_biz_county ON e10_businesses(county);
CREATE INDEX IF NOT EXISTS idx_e10_biz_name ON e10_businesses(business_name);

-- 商業與公司整合純 SQL View (零 UDF)
CREATE VIEW IF NOT EXISTS v_e10_entity_summary AS
SELECT
    tax_id,
    company_name AS entity_name,
    'COMPANY' AS entity_kind,
    county,
    town,
    COALESCE(paid_in_capital, capital_amount) AS capital_ntd,
    company_status AS status,
    setup_date
FROM e10_companies
UNION ALL
SELECT
    tax_id,
    business_name AS entity_name,
    'BUSINESS' AS entity_kind,
    county,
    town,
    paid_in_capital AS capital_ntd,
    '核准設立' AS status,
    setup_date
FROM e10_businesses;
