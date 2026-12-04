# 第 3.2 章：工廠、標準與檢驗 (`e20`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何將產發署的臨時工廠、觀光工廠、砂石場、綠色成長廠商與標準檢驗局的 BSMI/CNS XML 認證整合為單一知識體系，並展示如何透過統一編號串接研發補助與跨部會農地聯防。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：工廠資料分散於臨時工廠、觀光工廠、砂石碎解洗選場等不同清單，且標準檢驗局的正字標記與驗證資料多為巢狀 XML，難以與公司統編或綠色產品供應鏈交叉比對。
- **影響**：透過 `e20` 統一收斂為 `e20_factories`、`e20_green_vendors` 與 `e20_bsmi_cns_certs`，產業分析師可即時按縣市與工廠類別篩選，並一鍵串接 `e50` 查出該工廠是否獲得政府研發補助。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部產業發展署、標準檢驗局、地質調查及礦業管理中心。
- **規格與測試來源**：[E20_SPECIFICATION.md](../modules/e20_factory_std/E20_SPECIFICATION.md)、[E20_ADVANCED_SPEC.md](../modules/e20_factory_std/E20_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `45429`：各縣市臨時工廠名錄（[e20_temp_factory_sample.csv](../data/samples/e20_temp_factory_sample.csv)）
  - `36507`：冷凍空調業廠商資料（[e20_hvac_vendors_sample.csv](../data/samples/e20_hvac_vendors_sample.csv)）
  - `6848`：觀光工廠名錄（[e20_tourism_factories_sample.csv](../data/samples/e20_tourism_factories_sample.csv)）
  - `96323`：正字標記證書資料集（[e20_cns_mark_certs_sample.xml](../data/samples/e20_cns_mark_certs_sample.xml)）

## 3. 跨模組對接拓樸與資料流向 (Fig 3.2)
```mermaid
flowchart LR
    CSV["工廠 / 綠色 / 空調 CSV"] & XML["BSMI / CNS XML"] -->|"etl.py (ET.parse + UDF)"| E20[("e20_factories (7,817)\ne20_green_vendors (2,421)\ne20_bsmi_cns_certs (400)")]
    E20 --> V20["v_e20_factory_summary"]
    E20 -->|"fts_moea_global"| E00["e00 母大腦"]
    V20 -->|"tax_id Pipe"| E50["e50 SBIR 補助 / GOV-A19 農地聯防"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E20_ARCH["🏭 E20 內部元件架構"]
        F["e20_factories"] --> V["v_e20_factory_summary"]
        G["e20_green_vendors"] --> V
        CERT["e20_bsmi_cns_certs"]
        V --> CLI["moea_cli.py e20 (--county / --type)"]
    end
```
- `e20_factories`：主鍵 `factory_id`，區分 `TEMP_FACTORY`、`TOURISM_FACTORY`、`GRAVEL_PLANT`。
- `e20_green_vendors`：主鍵 `record_id`，涵蓋 `GREEN_PRODUCT`、`GREEN_TECH`、`HVAC_VENDOR`。
- `e20_bsmi_cns_certs`：主鍵 `cert_id`，儲存 BSMI/CNS XML 認證紀錄。
- `v_e20_factory_summary`：整合工廠與綠色/空調廠商之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **XML 容錯與告警**：使用 `xml.etree.ElementTree` 解析 BSMI/CNS XML，若遇格式異常強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr`。
- **縣市與日期正規化**：於入庫階段呼叫 `EXTRACT_COUNTY`、`EXTRACT_TOWN` 與 `ROC_TO_ISO`。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（地方稽查人員：依縣市與類別盤點工廠）**：找出新北市的砂石碎解洗選場：
  ```bash
  python scripts/moea_cli.py e20 --county 新北市 --type GRAVEL_PLANT -j -n 5
  ```
- **情境 2（產業分析師：從工廠登記透過統編追查 SBIR 研發補助）**：
  ```bash
  python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽工廠分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 2
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e20_factories` 共 `7,817` 筆、`e20_green_vendors` 共 `2,421` 筆、`e20_bsmi_cns_certs` 共 `400` 筆。
- **自動化測試**：`modules/e20_factory_std/tests/test_e20.py` 通過驗證（PASS）。
