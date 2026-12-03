# `00_master_hub` (`e00`) 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行，涵蓋 `00_SPECIFICATION.md` 與 `00_ADVANCED_SPEC.md` 所有要求）。

## 測試案例矩陣

| 測試編號 | 測試類別 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E00-01** | Schema 與 7 大 UDF | 執行 `00_master_hub/schema.sql` 並透過 `get_connection_with_udfs()` 測試 `ROC_TO_ISO`、`PARSE_NUM`、`CLEAN_STR`、`VALID_TAX_ID`、`COUNT_DELIMITED`、`CALC_YOY`、`RISK_BADGE` | 表結構建立成功；7 大 UDF 對正常值、千分位、民國年、零除錯、無效統編皆回傳正確結果 |
| **TC-E00-02** | 三態真偽註冊 | 呼叫 `metadata_manager.register_module()` 分別寫入 `REAL`、`SAMPLE`、`VIEW` 狀態 | `sys_module_metadata` 正確記錄筆數、狀態與時間戳，`status` 指令正確區分 |
| **TC-E00-03** | 全域 FTS5 檢索 | 寫入跨模組測試資料至 `fts_moea_global` 並執行 `search` | 毫秒級回傳精確匹配結果與 `module_id`、`entity_type` 標籤 |
| **TC-E00-04** | 四階路徑解析 | 依序測試 `--db`、`MOEA_DB_PATH`、`/Volumes/D2024/data/...` 與本地 fallback | 嚴格依優先順序解析，無寫死個人絕對路徑 |
| **TC-E00-05** | 360° 企業透視與隔離箱 | 模擬 `e10` 已解散但 `e20` 仍有有效工廠的資料，查詢 `v_e00_enterprise_360` 與異常隔離箱 | 正確彙整跨模組指標並標記為 🔴 異常隔離 |
| **TC-E00-06** | 跨部會 Mock 聯動 | 建立 Mock `env_permits` (`118447`) 與 `fda_food_vendors` (`48579`) 臨時表並以 `ATTACH` 唯讀掛載查詢 | 成功偵測幽靈環保列管與食品工廠雙軌對齊 |
