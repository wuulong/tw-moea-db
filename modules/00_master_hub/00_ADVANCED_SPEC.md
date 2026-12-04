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


---

## 六、 跨部會協同作戰藍圖 (`GOV-A09` × `GOV-300` × `GOV-A19` × `GOV-A18`)

`e00` (`00_master_hub`) 作為經濟部對外協同樞紐，透過統一編號 (`tax_id`)、空間行政區碼 (`county` / `town`) 與水利流域鍵值，與目前已上線之部會專案形成以下四條核心跨部會協作管線：

### 1. 與 `GOV-300` (`tw-gov-db` 母大腦) — 統一編號與中文 FTS5 樞紐
- **協同機制**：由 `tw-gov-db` 的 `govdb_cli.py resolve-tax-id <tax_id>` 作為單一入口，同步觸發 `GOV-A09` (`scripts/moea_cli.py search`) 與其他部會。
- **語意對齊**：共用 `DGS v2.0` 的 `tokenize_cjk_bigrams` 與 `safe_fts5_search` 安全回退規範，確保跨庫中文檢索一致性。

### 2. 與 `GOV-A19` (`tw-agro-db` 農業部) — 「農企業 × 工廠 × 灌溉水文」聯防
- **食安與農企業追蹤**：透過 `tax_id` 將 `e10`（公司/商業登記）、`e20`（特定/臨時工廠登記）與 `tw-agro-db` 的農企業/產銷履歷串接，辨識「農地違章工廠」或具農業補助資格之加工廠。
- **水資源與灌溉聯動**：將 `e40`（水利署水庫水情、即時水位、淹水感測）與 `tw-agro-db` 的農田水利灌區/水質監測對齊，建立乾旱停灌預警與水情調度視圖。

### 3. 與 `GOV-A18` (`tw-med-db` 衛福部) — 「生技醫材研發 × 藥證 × 貿易補助」
- **生技產業全景**：透過 `tax_id` 將 `e50`（SBIR 生技研發補助）、`e60`（發明專利/著名商標/國際展覽補助）與 `tw-med-db` 的醫療器材/藥品許可證及醫療機構清冊串接，追蹤「獲經濟部研發補助 ➔ 取得衛福部藥證/醫材證 ➔ 拓展國際貿易」的完整生命週期。

### 4. 跨部會標準串接指令範例 (Co-work Pipeline)
```bash
# 由 GOV-300 母大腦一鍵發動跨部會統編聯查 (GOV-A09 + GOV-A19 + GOV-A18)
python ../../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id 22067948 -j

# 由經濟部 e50 高額補助企業名單，透過 Pipe 導出統編供他部會聯查
python scripts/moea_cli.py e50 --min-amount 500000 -j -n 10
```

### 5. 與內政部 (`GOV-A13` / `tw-moi-db`) — 「國土空間 × 商業聚落 × 複合災防」聯防
- **產業聚落與人口空間分析**：透過行政區碼 (`county` / `town`) 與空間座標，將 `e10`（公司/商業登記）、`e20`（特定/觀光工廠）與內政部地籍、村里人口結構及都市計畫區對齊，評估產業聚落密度與區域發展熱區。
- **水文與坡地複合災防**：將 `e40`（水利署淹水感測、水庫水情、堤防結構安全）與內政部土石流潛勢區、避難收容所容納量對接，建立跨部會複合型災害預警與收容調度。

### 6. 與金管會 (`GOV-A21` / `tw-fsc-db`) — 「公司治理 × 金融監理 × 綠色轉型」聯防
- **上市櫃企業全景與風險預警**：透過 `tax_id` 與 `stock_code` 將 `e10`（公司登記資本額、登記狀態）與金管會公開發行/上市櫃財報、重大訊息及裁罰紀錄串接，強化企業信用與法遵風險評分 (`RISK_BADGE`)。
- **ESG 綠色金融對接**：將 `e20`（綠色成長產品/技術廠商）、`e30`（ESCO 節能服務業者與節能標章）與金管會永續金融/綠色授信名單對照，追蹤企業減碳投資與綠能轉型實績。


---

## 七、 跨部會真實能力對接與 Pipe 藍圖 (依據 `domain_map_config.json`)

以下設計嚴格依據各部會於 `tw-gov-db/domain_map_config.json` 實際註冊暴露之 `cli_commands`：

| 目標部會 | 對方真實暴露命令 (`cli_commands`) | `GOV-A09` (`tw-moea-db`) 對接模組 | 跨部會協同場景 |
| :--- | :--- | :--- | :--- |
| **`GOV-300` (`tw-gov-db`)** | `align-address`, `lookup-cadastral`, `stations`, `hydrate`, `resolve-tax-id` | `e00` (`search`), `e10`, `e40` | 地址正規化 (`align-address`)、水文站點聚合 (`stations`/`hydrate`)、統編跨庫聯查 (`resolve-tax-id`) |
| **`GOV-A19` (`tw-agro-db`)** | `query-crop`, `align-farmland`, `export`, `search` | `e20` (特定/臨時工廠), `e40` (水文) | `e20` 工廠地址/地籍串接 `align-farmland` 偵測農地違章工廠；`e40` 水情對接 `query-crop` 乾旱停灌評估 |
| **`GOV-A13` (`tw-moi-db`)** | `profile`, `radar`, `m10`–`m63`, `search` | `e10`, `e20`, `e40` | `e10`/`e20` 產業聚落串接 `tw-moi-db profile` 區域人口與避難收容；`e40` 淹水預警對接 `radar` 國土雷達 |
| **`GOV-A21` (`tw-fsc-db`)** | `companies`, `banks`, `insurers`, `securities`, `align`, `search` | `e10`, `e20`, `e30`, `e50` | `e10` 公司統編串接 `tw-fsc-db companies` / `align` 進行上市櫃治理與授信風險交叉比對 |
| **`GOV-A18` (`tw-med-db`)** | `list`, `search`, `status` | `e50` (SBIR), `e60` (專利/展覽) | `e50` 生技研發補助廠商串接 `tw-med-db search` 追蹤衛福部藥證/醫材許可證取證進度 |
