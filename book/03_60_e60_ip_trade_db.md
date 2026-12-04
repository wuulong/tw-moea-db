# 第 3.6 章：智慧財產權與國際貿易 (`e60`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合智慧財產局的著名商標、專利師與發明審查統計，以及國際貿易署的公協會與國際展覽補助，完整呈現台灣企業的智財佈局與外銷拓銷足跡。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：企業的智慧財產權（商標、專利師）與國際貿易署的拓銷補助分屬不同署局，難以追蹤「獲得研發補助的企業，是否同步佈局著名商標或參與國際展覽」。
- **影響**：透過 `e60` 將智財紀錄與貿易補助統一納入 `v_e60_ip_trade_summary`，智財顧問與貿易分析師可按類別與金額快速檢索，並與 `e10`、`e50` 形成完整企業創新鏈。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部智慧財產局、國際貿易署。
- **規格與手冊**：[E60_SPECIFICATION.md](../modules/e60_ip_trade/E60_SPECIFICATION.md)、[E60_ADVANCED_SPEC.md](../modules/e60_ip_trade/E60_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `59712`：近 5 年著名商標名錄及案件彙編（[e60_famous_trademarks_sample.csv](../data/samples/e60_famous_trademarks_sample.csv)）
  - `145925`：貿易署捐助公協會辦理協助國內服務業業者參與國際經貿事務計畫（[e60_trade_assoc_grants_sample.csv](../data/samples/e60_trade_assoc_grants_sample.csv)）
  - 專利師與展覽補助：[e60_patent_agents_sample.csv](../data/samples/e60_patent_agents_sample.csv)、[e60_trade_mice_grants_sample.csv](../data/samples/e60_trade_mice_grants_sample.csv)

## 3. 跨模組對接拓樸與資料流向 (Fig 3.6)
```mermaid
flowchart LR
    RAW["著名商標 / 專利師 / 貿易補助 CSV"] -->|"etl.py"| E60[("e60_ip_records (5,327)\ne60_trade_grants (1,862)")]
    E60 --> V60["v_e60_ip_trade_summary"]
    E60 -->|"fts_moea_global"| E00["e00 母大腦"]
    V60 -->|"synergy tax_id"| E50["e50 研發補助 / e10 公司治理"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E60_ARCH["🌐 E60 內部元件架構"]
        IP["e60_ip_records"] --> V["v_e60_ip_trade_summary"]
        TR["e60_trade_grants"] --> V
        V --> CLI["moea_cli.py e60 (--type / --min-amount)"]
    end
```
- `e60_ip_records`：主鍵 `record_id`，區分 `FAMOUS_TRADEMARK`、`PATENT_AGENT`、`INVENTION_EXAM`。
- `e60_trade_grants`：主鍵 `grant_id`，區分 `TRADE_ASSOC`、`TRADE_MICE` 與 `amount_ntd`。
- `v_e60_ip_trade_summary`：整合智財與貿易補助之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **輔助金額與日期標準化**：`PARSE_NUM` 清洗貿易補助金額，`ROC_TO_ISO` 統一註冊與核准日期。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（品牌與智財顧問：檢索著名商標名錄）**：
  ```bash
  python scripts/moea_cli.py e60 --type FAMOUS_TRADEMARK -j -n 5
  ```
- **情境 2（外銷輔導人員：篩選高額貿易展覽補助）**：
  ```bash
  python scripts/moea_cli.py e60 --type TRADE_MICE --min-amount 100000 -j -n 5
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽智財貿分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 6
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e60_ip_records` 共 `5,327` 筆、`e60_trade_grants` 共 `1,862` 筆。
- **自動化測試**：`modules/e60_ip_trade/tests/test_e60.py` 通過驗證（PASS）。
