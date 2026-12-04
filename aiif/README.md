# [專案程式碼]: 跨專案 AI 協同接駁總覽

> **遵守規格**：PGS v3.2 (專案治理規格書) & CGS v2.4~v2.6 (CLI 治理規範，Pipeline-Native)  
> **專案定位代號**：`GOV-A09` ([部會全銜]開放資料智庫與業務資料庫，母專案註冊別名: `moea`)  
> **當前版本**：`v1.2.0` (跨部會對接驗證通過版，支援 CGS v2.4 萬用管道、NDJSON 即時串流與 FTS5 全島檢索)  
> **核心使命**：作為台灣[部會全銜]之開放資料智庫與多維度業務監理中樞。將官方開放資料集收斂為核心實體表、分析檢視與 FTS5 全域倒排檢索引擎，支援 360° 實體履歷穿透與高階長 Pipeline 自動化查詢。

---

## 1. 協同接駁契約索引 (Minimal Viable Context)

外部 AI Agent 或跨專案協同時，**嚴禁耗費大量 Token 暴力掃描全庫原始碼**，請依據需求直接精準讀取對應接駁檔案：

* 🚀 **呼叫 CLI/API 進行實體檢索、體質畫像或跨部會管道串接** ➔ 請讀取：[prompt_for_api.md](prompt_for_api.md)
* 🗄️ **掛載 (ATTACH) 或唯讀查詢核心資料庫 (`moea.db`)** ➔ 請讀取：[prompt_for_db.md](prompt_for_db.md)

---

## 2. 🏛️ 核心垂直模組與資料庫實體全覽 (Domain / Sub-DB Matrix)

本專案底層資料庫為標準 SQLite 資料庫（`moea.db`，DGS v2.0 規範），涵蓋母大腦 (`00`) 與各垂直業務模組：

| 模組代號 | 領域名稱 | 核心實體表 / View 名稱 | 規模與型態 | 核心功能與業務資料源 |
| :---: | :--- | :--- | :---: | :--- |
| **`00`** | 母大腦中樞 | `sys_module_metadata` | TABLE | 模組註冊、資料筆數與最後更新時間帳本 |
| | | `fts_moea_global` | FTS5 | 全域倒排全文檢索引擎 |
| **`[M10]`** | [子模組 1 名稱] | `[prefix]_main_table` | TABLE | [請填入核心實體表與資料源說明] |
| | | `v_[prefix]_profile` | VIEW | [請填入聚合檢視說明] |

---

## 3. 資料主權與邊界宣告

1. **零重複原則 (Zero-Duplication Pillar Rule)**：本專案嚴禁自行維護重複的全國行政區劃或機關清冊。所有機關 OID、6 碼門牌區碼與企業統編反查，一律對齊 `tw-gov-db (GOV-300)` 通用基石庫。
2. **客觀去個人特徵與公共公開資料**：本專案所有資料均萃取自政府開放資料平台（data.gov.tw）與主管機關公開資料集，不涉及個人未公開隱私資訊。
3. **只讀安全性與外部查詢隔離**：外部 Agent 僅享有對 `moea.db` 之唯讀掛載權 (`mode=ro`)，任何資料變更必須透過標準 ETL 與稽核管線進行。
4. **CGS v2.4 串流分離鐵律**：所有 CLI 產出之格式化展示與除錯日誌嚴格限制於 `stderr`，管道輸出 (`stdout`) 僅流通乾淨 JSON/NDJSON，杜絕管線中斷。


> **版本狀態 (`v0.2.0`)**：已完成 `e00`–`e60` 核心實作、CGS v2.6 多段 Pipe CLI (`scripts/moea_cli.py`) 與 8-Tab Scope TUI (`scripts/moea_scope.py`)。
