# 第 3.1 章：商業登記與公司治理 (`e10`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合商業發展署的公司登記與商業登記資料，解決空白資本額誤判與民國年設立日期混亂的痛點，並提供區域高資本企業篩選與跨模組追蹤實戰。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：台灣企業分為「公司登記」與「商業（行號）登記」，欄位格式不同；且商工資料中「實收資本額」常以空白 `" "` 標記未揭露，若清洗時轉為 `0`，會嚴重扭曲區域投資與資本額統計。
- **影響**：透過 `e10` 統一為 `v_e10_entity_summary` 並嚴格保留 `NULL` 語意，分析師可在數秒內精準篩選出特定縣市的高資本額企業，並直接往下追蹤其設廠與補助紀錄。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部商業發展署。
- **規格與測試來源**：[E10_SPECIFICATION.md](../modules/e10_commerce/E10_SPECIFICATION.md)、[E10_ADVANCED_SPEC.md](../modules/e10_commerce/E10_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **本機範例資料**：
  - `145483`：(東台灣排除六都)公司登記資料-G運輸、倉儲及通信業（[e10_company_east_g_sample.csv](../data/samples/e10_company_east_g_sample.csv)）
  - `132186`：(中台灣排除六都)公司登記資料-D水電燃氣業（[e10_company_mid_d_sample.csv](../data/samples/e10_company_mid_d_sample.csv)）
  - `145491`：(中台灣排除六都)公司登記資料-E營造及工程業（[e10_company_mid_e_sample.csv](../data/samples/e10_company_mid_e_sample.csv)）
  - 商業登記範例：[e10_biz_taichung_j_sample.csv](../data/samples/e10_biz_taichung_j_sample.csv)、[e10_biz_tainan_a_sample.csv](../data/samples/e10_biz_tainan_a_sample.csv)

## 3. 跨模組對接拓樸與資料流向 (Fig 3.1)
```mermaid
flowchart LR
    RAW["公司/商業登記 CSV"] -->|"etl.py (PARSE_NUM / ROC_TO_ISO)"| E10[("e10_companies (32,571)\ne10_businesses (26,486)")]
    E10 --> V10["v_e10_entity_summary"]
    E10 -->|"fts_moea_global"| E00["e00 母大腦"]
    V10 -->|"tax_id Pipe"| E50["e50 研發補助 / GOV-A21 金管會"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E10_ARCH["🏢 E10 內部元件架構"]
        C["e10_companies"] --> V["v_e10_entity_summary"]
        B["e10_businesses"] --> V
        V --> CLI["moea_cli.py e10 (--county / --min-capital)"]
    end
```
- `e10_companies`：主鍵 `tax_id`，包含 `company_name`、`county`、`town`、`capital_amount`、`paid_in_capital`、`setup_date`、`company_status`、`stock_code`。
- `e10_businesses`：主鍵 `tax_id`，包含 `business_name`、`county`、`town`、`paid_in_capital`、`setup_date`。
- `v_e10_entity_summary`：整合公司與商業登記之 **100% 純 SQL View**，統一輸出 `entity_kind` (`COMPANY|BUSINESS`) 與 `capital_ntd`。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **`PARSE_NUM`**：將 `" "` 或 `"-"` 嚴格轉為 SQLite `NULL`，確保高資本額篩選 (`--min-capital`) 不受污染。
- **`ROC_TO_ISO`**：將 7 碼民國年設立日期（如 `1140121`）轉為 ISO-8601（`2025-01-21`）。
- **`EXTRACT_COUNTY` / `EXTRACT_TOWN`**：於入庫階段自動正規化「台/臺」並拆解縣市與鄉鎮市區。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（區域招商分析師：篩選特定縣市高資本額企業）**：想找出臺東縣資本額 500 萬元以上的公司：
  ```bash
  python scripts/moea_cli.py e10 --county 臺東縣 --min-capital 5000000 -j -n 5
  ```
- **情境 2（產業研究員：從企業名單串接研發補助）**：把篩選出的臺中市企業直接透過 Pipe 丟給 `e50` 查詢補助：
  ```bash
  python scripts/moea_cli.py e10 --county 臺中市 --min-capital 5000000 -j -n 20 | python scripts/moea_cli.py e50 -j
  ```
- **情境 3（資料檢視者：在 Scope TUI 瀏覽商業分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 1
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e10_companies` 共 `32,571` 筆、`e10_businesses` 共 `26,486` 筆。
- **自動化測試**：`modules/e10_commerce/tests/test_e10.py` 通過關鍵欄位解析與 ETL 重複執行冪等性驗證（PASS）。
