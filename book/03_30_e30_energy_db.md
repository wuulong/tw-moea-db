# 第 3.3 章：能源、油氣與節能 (`e30`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合能源署的原油與天然氣月年報、ESCO 節能服務業者、燃料批發與 LPG 通路、以及節能標章產品，為能源轉型與綠色供應鏈提供可程式化查詢底座。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：能源統計（如 6 碼西元年月 `200701`）常被誤判為民國年；ESCO 節能廠商、LPG 分裝/經銷商與節能標章產品分散於不同清單，難以按縣市或能源領域統一盤點。
- **影響**：透過 `e30` 將統計時序、能源業者與節能標章收斂為單一模型，企業 ESG 顧問可快速媒合在地 ESCO 廠商，能源分析師亦可即時檢索長期油氣供需。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部能源署。
- **規格與手冊**：[E30_SPECIFICATION.md](../modules/e30_energy/E30_SPECIFICATION.md)、[E30_ADVANCED_SPEC.md](../modules/e30_energy/E30_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `22239`：ESCO 廠商服務能量資料庫（[e30_esco_vendors_sample.csv](../data/samples/e30_esco_vendors_sample.csv)）
  - `85745`：汽柴油批發業者名單（[e30_fuel_wholesalers_sample.csv](../data/samples/e30_fuel_wholesalers_sample.csv)）
  - `160058`：天然氣供給與消費月資料（[e30_gas_monthly_sample.csv](../data/samples/e30_gas_monthly_sample.csv)）

## 3. 跨模組對接拓樸與資料流向 (Fig 3.3)
```mermaid
flowchart LR
    RAW["能源統計 / ESCO / LPG / 節能標章 CSV"] -->|"etl.py (ROC_TO_ISO / PARSE_NUM)"| E30[("e30_energy_stats (476)\ne30_energy_vendors (341)\ne30_energy_labels (77)")]
    E30 --> V30["v_e30_energy_overview"]
    E30 -->|"fts_moea_global"| E00["e00 母大腦"]
    V30 -->|"ESG 減碳媒合"| GOV["GOV-A21 金管會永續金融"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E30_ARCH["⚡ E30 內部元件架構"]
        S["e30_energy_stats"]
        VEN["e30_energy_vendors"] --> V["v_e30_energy_overview"]
        LBL["e30_energy_labels"] --> V
        V --> CLI["moea_cli.py e30 (--county / --type)"]
    end
```
- `e30_energy_stats`：儲存 `CRUDE_IMPORT`、`GAS_MONTHLY`、`GAS_YEARLY` 能源統計與 `payload_json`。
- `e30_energy_vendors`：涵蓋 `ESCO`、`FUEL_WHOLESALER`、`LPG_BOTTLING`、`LPG_DEALER`。
- `e30_energy_labels`：儲存節能標章產品型號、品牌與 `annual_kwh`。
- `v_e30_energy_overview`：整合業者與節能標章之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **6 碼西元年月精準解析 (`ROC_TO_ISO`)**：優先辨識 `200701` 為 `2007-01`，避免誤判為民國 `1931-07-01`。
- **數值與縣市正規化**：`PARSE_NUM` 清洗年耗電量，`EXTRACT_COUNTY` 統一業者縣市。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（企業 ESG 顧問：媒合在地 ESCO 節能廠商）**：找出臺中市的 ESCO 節能服務業者：
  ```bash
  python scripts/moea_cli.py e30 --county 臺中市 --type ESCO -j -n 5
  ```
- **情境 2（產品採購人員：查詢高效率節能標章產品）**：
  ```bash
  python scripts/moea_cli.py e30 --type ENERGY_LABEL -j -n 5
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽能源分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 3
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e30_energy_stats` 共 `476` 筆、`e30_energy_vendors` 共 `341` 筆、`e30_energy_labels` 共 `77` 筆。
- **自動化測試**：`modules/e30_energy/tests/test_e30.py` 通過驗證（PASS）。
