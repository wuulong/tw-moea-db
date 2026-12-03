-- ==============================================================================
-- 🏛️ [部會代碼] 專屬業務資料庫基礎 Schema (schema.sql)
-- 規範：遵循 [SPC-007] 通用五大基石介面，100% 零重複資料，一律外鍵/關聯引用母大腦。
-- ==============================================================================

-- 1. 部會核心業務主表範例
CREATE TABLE IF NOT EXISTS [code]_business_records (
    record_uid TEXT PRIMARY KEY,          -- 主碼: [CODE]_[SERIES]_[ID]
    agency_oid TEXT NOT NULL,             -- 通用基石一: 發布單位 OID (外鍵對齊 master_agencies.sqlite)
    record_title TEXT NOT NULL,           -- 業務紀錄名稱
    admin_code TEXT,                      -- 通用基石二: 6碼行政區碼 (外鍵對齊 universal_keys.sqlite)
    river_id TEXT,                        -- 通用基石三: 122條水系代碼 (外鍵對齊 universal_keys.sqlite)
    station_id TEXT,                      -- 通用基石三: 監測站代碼
    tax_id TEXT,                          -- 通用基石四: 8碼公司/法人統編
    pub_date TEXT,                        -- 通用基石五: 發布日期
    updated_at TEXT NOT NULL,             -- 通用基石五: ISO-8601 時間戳
    attributes_json TEXT                  -- 彈性 JSON 擴充金箱
);

-- 索引建置
CREATE INDEX IF NOT EXISTS idx_[code]_agency_oid ON [code]_business_records(agency_oid);
CREATE INDEX IF NOT EXISTS idx_[code]_admin_code ON [code]_business_records(admin_code);
CREATE INDEX IF NOT EXISTS idx_[code]_river_id ON [code]_business_records(river_id);
