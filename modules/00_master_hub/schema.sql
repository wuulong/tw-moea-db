-- ==============================================================================
-- 🏛️ moea00: 母大腦全域元資料與全域倒排索引 Schema
-- ==============================================================================

-- 1. 全域子模組系統元資料表
CREATE TABLE IF NOT EXISTS sys_module_metadata (
    module_id TEXT NOT NULL,              -- 模組代號
    module_name TEXT NOT NULL,            -- 模組中文名稱
    table_name TEXT NOT NULL,             -- 實體資料表名稱
    record_count INTEGER DEFAULT 0,       -- 目前資料筆數
    data_source_state TEXT DEFAULT 'SAMPLE', -- 資料狀態 (REAL|SAMPLE|VIEW)
    data_mode TEXT DEFAULT 'SAMPLE',      -- 相容欄位 (REAL|SAMPLE|VIEW)
    schema_version TEXT DEFAULT '1.0.0',  -- 規格版號
    last_synced_at TEXT DEFAULT '',       -- 最近同步時間
    last_updated_at TEXT DEFAULT '',      -- 最近更新時間
    last_updated TEXT NOT NULL,           -- ISO-8601 時間戳
    PRIMARY KEY (module_id, table_name)
);

-- 2. 全域實體別名對照表 (e00)
CREATE TABLE IF NOT EXISTS e00_entity_aliases (
    alias_id INTEGER PRIMARY KEY AUTOINCREMENT,
    normalized_name TEXT NOT NULL,
    raw_name TEXT NOT NULL,
    tax_id TEXT DEFAULT '',
    source_module TEXT DEFAULT 'e00',
    created_at TEXT DEFAULT (datetime('now')),
    UNIQUE (normalized_name, tax_id)
);

-- 3. 全域 FTS5 全文倒排索引虛擬表
CREATE VIRTUAL TABLE IF NOT EXISTS fts_moea_global USING fts5(
    domain_code UNINDEXED,                -- 業務代號
    entity_type UNINDEXED,                -- 實體類型
    entity_id UNINDEXED,                  -- 實體主鍵
    primary_name,                         -- 實體主要名稱
    secondary_info,                       -- 次要描述
    detail_payload UNINDEXED,             -- 緊湊 JSON 資料快照
    tokenize='unicode61'
);

-- 4. 跨模組企業 360° 視圖 (純 SQL 零 UDF)
CREATE VIEW IF NOT EXISTS v_e00_enterprise_360 AS
SELECT
    c.tax_id,
    c.company_name,
    c.company_status,
    c.capital_amount,
    c.county,
    c.town,
    c.setup_date
FROM e10_companies c;
