# `00_master_hub` (`e00`) 經濟部母大腦中樞 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`00_master_hub` (`e00`)
- **權威機關**：中華民國經濟部 (`GOV-A09` / OID: `2.16.886.101.20003.20002`)
- **核心資料庫**：`db/moea.db`（四階路徑解析：CLI `--db` ➔ `MOEA_DB_PATH` ➔ `/Volumes/D2024/data/moea-db-in/tw-moea-db/db/moea.db` ➔ `db/moea.db`）

---

## 1. 模組定位：全庫共用 Library 與跨司署串接中樞

經濟部下轄商業發展署、產業發展署、標準檢驗局、能源署、水利署、中小及新創企業署、智慧財產局、國際貿易署等 8 大機關，資料格式橫跨 CSV、XML、JSON 與空間 SHP。`e00` (`00_master_hub`) 作為全庫唯一共用 Library 與中樞，解決三大核心工程與業務痛點：
1. **異質資料格式與髒字串統一清洗**：透過 SQLite 原生 UDF 工廠（`src/core/udfs.py`），將民國年混雜、千分位金額、全形空白、8 碼統編校驗等邏輯下沉至 SQLite C 引擎執行，杜絕 Python 端重複造輪子。
2. **「以統編為主、以空間為輔」的雙軸實體織連**：以 `tax_id`（8 碼統一編號）串聯 `e10`/`e20`/`e30`/`e50`/`e60` 企業活動；以 `river_code`、`admin_code8`、`lat_lon` 串聯 `e40` 水文防災與 `e20` 工廠聚落。
3. **三態資料真偽審計**：明確區分 `REAL`（真實地面全量資料）、`SAMPLE`（`data/samples/` 20 筆驗證樣本）與 `VIEW`（衍生聚合檢視表），確保決策分析不誤用測試資料。

---

## 2. 核心資料表與全域契約 (Core Tables & Contracts)

### 2.1 `sys_module_metadata`（全庫模組註冊與健康看板）
所有子模組 (`e10`～`e60`) ETL 完畢後，必須呼叫 `metadata_manager.register_module()` 寫入此表：
- `module_id` (TEXT PK)：如 `e10_commerce`, `e20_factory_std`
- `table_name` (TEXT)：核心實體表名稱
- `record_count` (INTEGER)：真實入庫筆數
- `data_source_state` (TEXT)：`REAL` | `SAMPLE` | `VIEW`
- `last_updated_at` (TEXT)：ISO-8601 時間戳記

### 2.2 `fts_moea_global`（全域 FTS5 倒排索引）
採用 SQLite FTS5 (`unicode61` 分詞) 實現跨司署毫秒級全文檢索：
- `entity_id`：統一編號 (`tax_id`)、工廠登記編號 (`factory_id`) 或測站/河川代碼 (`station_id`/`river_code`)
- `module_id`：來源模組（`e10`～`e60`）
- `entity_type`：`COMPANY` | `BUSINESS` | `FACTORY` | `MARK` | `ENERGY_VENDOR` | `RESERVOIR` | `RIVER` | `GRANT` | `TRADEMARK`
- `title`：主體名稱（公司名稱、工廠名稱、水庫名稱、著名商標等）
- `keywords`：地址、主要產品、行業代號、補助計畫名稱等聚合關鍵字

### 2.3 共用 SQLite UDF 工廠與「ETL 期清洗、查詢期零 UDF」原則
所有連線必須透過 `get_connection_with_udfs(db_path)` 取得，但**硬性規定所有 UDF 僅於 ETL `INSERT/UPSERT` 寫入期執行清洗並落庫（如預先算好 `is_valid_tax_id`、`paid_in_ratio` 並建立 B-Tree 索引）；SQL View 與查詢期禁止呼叫 Python UDF**，以確保 SQLite 查詢走索引、杜絕全表掃描。

### 2.4 `e00_entity_aliases`（企業名稱正規化與別名對照表）
解決部分資料集（如 `e60` 著名商標名錄）僅有自由文字名稱而無 `tax_id` 之 Join 斷裂問題：
- `normalized_name` (TEXT INDEX)：去除「股份有限公司」、「有限公司」、全半形括號與空白後之正規化名稱。
- `tax_id` (TEXT)：對應之 8 碼權威統編。
- `match_confidence` (REAL)：精確匹配 `1.0`、模糊匹配 `< 1.0`（需人工覆核）。
1. `ROC_TO_ISO(text)`：民國年月日（如 `1120501`、`112/05/01`）轉 `YYYY-MM-DD`。
2. `PARSE_NUM(text)`：安全清洗千分位逗號與單位文字，回傳 `REAL`（失敗回傳 `NULL`）。
3. `CLEAN_STR(text)`：去除全形/半形前後空白與不可見控制字元。
4. `VALID_TAX_ID(text)`：中華民國 8 碼營利事業統一編號邏輯校驗（回傳 `1` 或 `0`）。
5. `COUNT_DELIMITED(text, sep)`：計算頓號/分號分隔項目數（如多項主要產品、多項行業別）。
6. `CALC_YOY(curr, prev)`：年增率計算（含零除錯保護）。
7. `RISK_BADGE(status, score)`：動態輸出 `🟢 穩健` / `🟡 關注` / `🔴 警戒` 燈號。

---

## 3. 四大實戰業務情境 (Master Hub Scenarios)

1. **單一統編 360° 企業全透視 (`v_e00_enterprise_360`)**：
   - 輸入一組 8 碼統編，即時彙整該企業在 `e10`（資本額與登記狀態）、`e20`（旗下工廠數與正字標記/MIT 認證數）、`e30`（是否為 ESCO 或油氣業者）、`e50`（歷年 SBIR 補助總額）與 `e60`（貿易署補助與商標紀錄）之全貌。
2. **全庫跨司署異常隔離箱 (`moea_scope` Tab `[0]`)**：
   - 自動掃描各模組異常紀錄（如 `e10` 已解散/停業但 `e20` 仍有有效工廠或 `e50` 仍在領補助、統編格式錯誤 `VALID_TAX_ID = 0`），集中呈現供稽核人員排查。
3. **水文空間與產業聚落對位**：
   - 透過 `admin_code8`（縣市鄉鎮代碼）與 `lat_lon`，將 `e40` 水利署淹水潛勢圖/即時水位與 `e20` 工廠聚落進行空間風險對照。
4. **DGS v2.0 資料庫健康自檢 (`doctor`)**：
   - 檢驗 `moea.db` 的 WAL 模式、外鍵完整性、7 大 UDF 註冊狀態及 54 份樣本與真實入庫之覆蓋率。
