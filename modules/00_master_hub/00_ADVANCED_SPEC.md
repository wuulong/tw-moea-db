# `00_master_hub` (`e00`) 進階延伸規格書 (`ADVANCED_SPEC.md`)

本文件定義 `tw-moea-db` (`GOV-A09`) 作為經濟部資料中樞，如何透過 `tw-gov-db` (`GOV-300`) 及跨部會資料庫進行宏觀聯動與聯合稽核。凡尚未建置之外部部會資料庫，皆標註為 `[FUTURE]` 並預先定義介面契約。

---

## 1. 跨部會實體對齊與聯合稽核情境

### 情境 A：經濟部 (`tw-moea-db`) ↔ 總母專案 (`tw-gov-db` / `GOV-300`)
- **對接目標**：權威行政機關 OID（`2.16.886.101.20003.20002`）、全國 8 碼統編法人主檔消歧義、以及 `DomainRegistryResolver` 跨部會聯合調度。
- **技術契約**：
  - `tw-moea-db` 透過 `aiif/prompt_for_db.md` 暴露唯讀掛載語法：`ATTACH DATABASE 'file:.../moea.db?mode=ro' AS moea;`。
  - 提供標準統編查詢 API `resolve_moea_entity(tax_id)`，回傳該統編在 `e10`～`e60` 之存在旗標與風險燈號。

### 情境 B：製造業環保合規聯防 (`e10/e20` ↔ 環境部 `118447` 環保許可列管) `[FUTURE]`
- **業務痛點**：部分企業已於經濟部辦理「解散/停業」，但環境部環保許可管理系統 (`emsno`) 仍持續列管，或高污染製造業工廠未依法取得環保許可。
- **跨庫 Join 契約**：
  - 以 `tax_id` (`e10_companies.tax_id` = `env_permits.uniformno`) 進行 `LEFT JOIN`。
  - **預警規則**：若 `e10.reg_status IN ('解散', '停業', '廢止')` 且環境部仍為「列管中」，標記為 **🔴 幽靈列管異常**。

### 情境 C：食品製造業雙軌品管稽核 (`e20` ↔ 衛福部食藥署 `48579`) `[FUTURE]`
- **業務痛點**：食品工廠的「工廠登記證號 (`factory_id`)」與衛福部「食品業者登錄字號」分屬不同部會管理，稽核時難以交叉比對。
- **跨庫 Join 契約**：
  - 以 `factory_id` (`e20_factories.factory_id` = `fda_food_vendors.factory_id`) 串聯，驗證食品工廠是否具備有效之二級品管驗證與 `e20` 正字標記/MIT 標章。

### 情境 D：極端降雨下的產業鏈防災韌性 (`e40/e20` ↔ 內政部 `tw-moi-db`) `[FUTURE]`
- **業務痛點**：颱風豪雨時，主管機關需即時評估「淹水潛勢區」內有多少座製造業工廠、油氣設施或重要產業聚落。
- **跨庫 Join 契約**：
  - 透過 `admin_code8`（行政區代碼）與 `lat_lon`（空間坐標），將 `e40_water` 的定量降雨淹水潛勢圖 (`Flood_*_6HR/12HR/24HR.shp`) 與 `e20_factories`、`e30_energy_vendors` 疊加，計算各工業區/鄉鎮的 **高風險曝險工廠家數**。

### 情境 E：重大經濟/環保違法案件全生命週期追蹤 (`e10/e20` ↔ 司法裁判 `law_meta_in`) `[FUTURE]`
- **業務痛點**：追蹤企業從「標準檢驗局撤銷正字標記 (`e20`)」➔「行政裁罰」➔「法院民事/刑事裁判」的完整合規歷史。
- **跨庫 Join 契約**：以 `company_name` 別名與 `tax_id` 進行模糊對齊與司法判決文號關聯。


---

## 五、 跨模組 Pipe 整合契約與實戰組合食譜 (CGS v2.6 Pipeline)

### 1. 多型 Pipe 鍵值萃取契約
`e00` (`search`) 與 `e10`–`e60` 子命令均透過 `resolve_pipe_inputs()` 接收 `stdin` 上游輸出（支援純文字逐行、JSON 陣列、NDJSON `--stream`），並依優先順序自動萃取查詢鍵值：
`tax_id` ➔ `entity_name` ➔ `primary_name` ➔ `entity_id`

### 2. 標準跨模組組合食譜 (Recipes)
```bash
# 1. e00 母大腦全域搜尋驅動 e10 公司商業與 e20 工廠檢驗
python scripts/moea_cli.py search 臺東 -j -n 5 | python scripts/moea_cli.py e10 -j

# 2. 企業 360° 補助與智財追蹤 (e10 -> e50 / e60)
python scripts/moea_cli.py e10 臺中 -j -n 10 | python scripts/moea_cli.py e50 -j
python scripts/moea_cli.py e10 臺中 -j -n 10 | python scripts/moea_cli.py e60 -j

# 3. 工廠與節能/能源業者交叉比對 (e20 -> e30)
python scripts/moea_cli.py e20 新北 -j -n 10 | python scripts/moea_cli.py e30 -j
```
