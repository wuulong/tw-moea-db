# [專案程式碼]: 資料庫掛載與跨庫共享協同契約 Prompt

> **調用主體**：需調閱 `moea.db`、進行跨部會 JOIN（如 `tw-gov-db`）或聯邦分析之外部專案。  
> **遵守規格**：DGS v2.0 (資料庫治理規範) & SQLite 聯邦 ATTACH 協定。  
> **專案版本**：`v1.2.0`  
> **專案定位代號**：`GOV-A09`

---

## 1. 實體資料庫解析路徑 (Priority Chain)

外部 Agent 或腳本連線時請遵循四階解析順序：
1. **第一優先（CLI 顯式參數）**：`--db <path>`
2. **第二優先（環境變數）**：`MOEA_DB_PATH`
3. **第三優先（外接儲存裝置標準位址）**：`/Volumes/D2024/data/moea-db-in/[專案程式碼]/db/moea.db`
4. **第四優先（本地開發路徑 Fallback）**：`events-2026Q3/moea-db-in/[專案程式碼]/db/moea.db`

---

## 2. 外部聯邦掛載語法 (In-Process ATTACH)

外部 Agent 或分析腳本若需跨庫關聯查詢，請統一使用 **唯讀模式 (mode=ro)** 掛載，嚴禁以讀寫模式開啟：

```sql
ATTACH DATABASE 'file:/path/to/[專案程式碼]/db/moea.db?mode=ro' AS moea;
```

---

## 3. 核心資料表 (Core Tables) 清單與規格

| 資料表 / View 名稱 | 型態 | 核心功能與業務用途 |
| :--- | :---: | :--- |
| **`sys_module_metadata`** | TABLE | 模組註冊、資料筆數與最後更新時間帳本 |
| **`fts_moea_global`** | FTS5 | 全域 FTS5 倒排索引 |
| **`[prefix]_main_table`** | TABLE | [請填入業務核心資料表說明] |

---

## 4. 跨部會通用基石對接 (GOV-300 Alignment)

本庫全面對齊 `tw-gov-db (GOV-300)` 五大通用基石柱：
1. **機關組織 OID**：`2.16.886.101.20003.20002` ([部會全銜]權威 OID)
2. **空間門牌**：對齊 `universal_keys.sqlite / admin_codes` 6 碼行政區劃
3. **企業法人**：以 8 碼統一編號 (`tax_id`) 貫穿實體主檔
4. **時間戳記**：全面採用 ISO-8601 標準字串 (`YYYY-MM-DD` / `YYYY-MM-DDTHH:MM:SS+08:00`)
