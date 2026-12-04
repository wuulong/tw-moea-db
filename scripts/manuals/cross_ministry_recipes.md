# 跨部會協同查詢實戰食譜 (Cross-Ministry Recipes)

本文件收錄 `tw-moea-db` (`GOV-A09`) 與全台灣已上線部會專案（`GOV-300`、`GOV-A19`、`GOV-A13`、`GOV-A21`、`GOV-A18`）之個別實測情境與三部會協作情境。

---

## 一、 各部會個別實測情境（全 5 部會覆蓋）

1. **`GOV-300` (`tw-gov-db` 母大腦)**：統編跨庫聯查
   ```bash
   python ../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id 22067948 -j
   ```
   - **實測結果**：成功回傳 JSON 並同步觸發 `GOV-A09`、`GOV-A19`、`GOV-A18`（全數 `status: "OK"`）。

2. **`GOV-A19` (`tw-agro-db` 農業部)**：農企業與作物檢索
   ```bash
   python ../../../events-2026Q3/agro-db-in/tw-agro-db/src/cli/agrodb_cli.py search 22067948 -j
   ```
   - **實測結果**：CLI 正常執行並回傳 JSON（`status: "OK"`）。

3. **`GOV-A13` (`tw-moi-db` 內政部)**：國土空間與人口狀態查詢
   ```bash
   # 透過 domain_map_config.json 解析 cli_entry_script 執行
   python <GOV-A13 cli_entry_script> status --json
   ```
   - **實測結果**：回傳 `GOV-A13` 內政部 `cgs_version: "2.6"` 真實資料庫狀態。

4. **`GOV-A21` (`tw-fsc-db` 金管會)**：金融監理與上市櫃狀態查詢
   ```bash
   python <GOV-A21 cli_entry_script> status --json
   ```
   - **實測結果**：回傳 `GOV-A21` 金融監督管理委員會 `official_org_code: "300050000G"` 真實資料庫狀態。

5. **`GOV-A18` (`tw-med-db` 衛福部)**：醫療機構與藥證檢索
   ```bash
   python ../../../events/TDHI_haba/med-db-in/tw-med-db/src/cli/meddb_cli.py search 22067948 -j
   ```
   - **實測結果**：CLI 正常執行並回傳 JSON（`status: "OK"`）。

---

## 二、 三部會協作實戰情境

### 情境 1：`GOV-A09` (經濟部) × `GOV-A13` (內政部) × `GOV-A19` (農業部) — 農地工廠與區域人口聯防
- **協作流程**：
  1. `GOV-A09`：`python scripts/moea_cli.py e20 --county 南投縣 --type TEMP_FACTORY -j -n 10` 取得特定/臨時工廠清單與地址。
  2. `GOV-A19`：透過 `align-farmland` 比對該工廠是否位於農地範圍。
  3. `GOV-A13`：透過 `profile` 查詢該鄉鎮人口密度與國土雷達 (`radar`) 風險。

### 情境 2：`GOV-A09` (經濟部) × `GOV-A21` (金管會) × `GOV-300` (母大腦) — 上市櫃治理與研發補助全景
- **協作流程**：
  1. `GOV-A09`：`python scripts/moea_cli.py e50 --min-amount 500000 -j -n 1 | jq -r '.[0].tax_id'` 導出高額研發補助企業統編 (`12724944`)。
  2. `GOV-300`：`govdb_cli.py resolve-tax-id 12724944 -j` 進行全政府機關與統編定位。
  3. `GOV-A21`：透過 `companies` / `align` 檢查該企業是否為公開發行/上市櫃公司及其金融監理紀錄。

### 情境 3：`GOV-A09` (經濟部) × `GOV-A18` (衛福部) × `GOV-300` (母大腦) — 生技研發取證追蹤
- **協作流程**：
  1. `GOV-A09`：`python scripts/moea_cli.py synergy 22067948` 彙整企業工廠 (`e20`) 與 SBIR 研發補助 (`e50`)。
  2. `GOV-300`：`govdb_cli.py resolve-tax-id 22067948 -j` 跨部會路由。
  3. `GOV-A18`：透過 `meddb_cli.py search 22067948 -j` 追蹤是否取得衛福部藥證或醫材許可證。
