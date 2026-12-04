# 第 3.0 章：母大腦中樞 (`e00`) — 全域索引與跨部會協同樞紐

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，說明 `e00` (`00_master_hub`) 如何作為經濟部智庫的指揮中樞，協助使用者在 1 秒內盤點全庫水位、跨署局搜尋線索，並一鍵彙整單一企業的跨模組與跨部會全景。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：商業登記、工廠名錄、研發補助與商標專利分散在不同署局，使用者常面臨「見樹不見林」、「不知道資料是否最新」與「只記得部分關鍵字卻不知從何查起」的困境。
- **影響**：透過 `e00` 母大腦，原本需要開啟多個網頁、手動比對數十分鐘的企業調查工作，現在只需一行指令即可在 1 秒內完成穿透。

## 2. 官方開放資料源與權責署局 (Data Sources)
- **權責單位**：經濟部本部整合中樞（彙流 `e10`–`e60` 共 56 個開放資料集，本身為聚合索引層，無獨立原始 `dataset_id`）。
- **規格與測試來源**：[00_SPECIFICATION.md](../modules/00_master_hub/00_SPECIFICATION.md)、[00_ADVANCED_SPEC.md](../modules/00_master_hub/00_ADVANCED_SPEC.md)。

## 3. 跨模組對接拓樸與資料流向 (Fig 3.0)
```mermaid
flowchart LR
    E10["e10 公司商業"] & E20["e20 工廠檢驗"] & E30["e30 能源"] & E40["e40 水利"] & E50["e50 補助"] & E60["e60 智財貿易"] -->|"ETL 寫入索引"| FTS["fts_moea_global (114,627 筆)"]
    FTS -->|"search / Pipe"| CLI["scripts/moea_cli.py"]
    E10 & E20 & E50 & E60 -->|"tax_id 彙整"| SYN["synergy Payload"]
    SYN <-->|"resolve-tax-id"| GOV["GOV-300 / A13 / A18 / A19 / A21"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E00_ARCH["🧠 E00 內部元件架構"]
        META["sys_module_metadata"]
        ALIAS["e00_entity_aliases"]
        FTS["fts_moea_global (FTS5)"]
        V360["v_e00_enterprise_360"]
        CMD["commands_00.py / e00_handlers.py"]
    end
    META & ALIAS & FTS & V360 --> CMD
```
- `sys_module_metadata`：複合主鍵 `(module_id, table_name)`，記錄各表筆數、`data_source_state` 與 `last_synced_at`。
- `e00_entity_aliases`：`UNIQUE (normalized_name, tax_id)`，維護企業正規化名稱對照。
- `fts_moea_global`：6 欄式 FTS5 全文倒排索引虛擬表。
- `v_e00_enterprise_360`：純 SQL 零 UDF 企業 360° 檢視。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **FTS5 安全退回機制**：`handle_e00_search()` 先執行 FTS5 `MATCH`；若因 SQLite `unicode61` 對無空白中文詞無命中，則強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr` 並安全退回 `LIKE` 查詢。
- **跨部會彙整 (`build_cross_ministry_payload`)**：以 `tax_id` 一次穿透 `e10`、`e20`、`e50`、`e60`，輸出標準 JSON Payload。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)

- **情境 1（維運人員：開工盤點全庫健康與水位）**：想知道目前資料庫檔案大小、各表有幾筆資料、最近何時同步，執行後即可看到 17 張實體表與 14 筆模組狀態明細：
  ```bash
  python scripts/moea_cli.py status
  ```
- **情境 2（分析師：模糊關鍵字全庫撈線索並接進下游）**：只記得「旅博」兩字，想先全庫搜尋再直接查出完整公司登記：
  ```bash
  python scripts/moea_cli.py search 旅博 -j | python scripts/moea_cli.py e10 -j
  ```
- **情境 3（研究員：統編一鍵看穿企業跨署局足跡）**：手上有統一編號 `22067948`，想一次查出它在經濟部的工廠登記與 SBIR 補助紀錄：
  ```bash
  python scripts/moea_cli.py synergy 22067948
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`fts_moea_global` 共 `114,627` 筆、`sys_module_metadata` 共 `14` 筆。
- **自動化測試**：`modules/00_master_hub/tests/test_00_synergy.py` 通過驗證（全專案 `18 passed, 1 skipped`）。
