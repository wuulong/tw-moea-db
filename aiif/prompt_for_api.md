# [專案程式碼]: API / CLI 調用協同契約 Prompt (AI Agent Cheat Sheet)

> **調用主體**：Antigravity、Claude Code、Cursor、AI Agent、Shell 管道、跨部會聯防工作流服務。  
> **遵守規格**：CGS v2.4~v2.6 (Pipeline-Native, Polymorphic Stdin, Tri-Modal)。  
> **專案版本**：`v1.2.0`  
> **專案定位代號**：`GOV-A09` ([部會全銜])

---

## 1. 核心 CLI 工具進入點 (Native CLI Only)

本專案遵循公開開源資產自包含原則（**嚴禁使用母庫專屬之 `./pa` 命令**），請一律在 `[專案程式碼]` 專案根目錄下使用獨立原生命令：

```bash
# 原生 CLI 進入點 (於 [專案程式碼] 根目錄下執行)
python scripts/moea_cli.py <COMMAND> [SUBCOMMAND] [ARGS...] [OPTIONS]
```

---

## 2. 通用全域選項 (Global Flags)

| 參數選項 | 簡寫 | 說明 |
| :--- | :---: | :--- |
| `--json` | `-j` | 以純 JSON 格式輸出至標準輸出 (`stdout`)，無除錯雜訊 |
| `--stream` | | 啟用 NDJSON (Newline Delimited JSON) 逐筆串流輸出，記憶體佔用 $O(1)$ |
| `--quiet` | `-q` | 極簡模式輸出（僅輸出程式碼或核心標識符） |
| `--limit` | `-n` | 限制查詢結果回傳筆數 (預設 5~10) |
| `--db` | `-d` | 顯式指定 SQLite 資料庫路徑 (`moea.db`) |
| `--help` | `-h` | 顯示命令參數與範例 |

> [!IMPORTANT]
> **CGS v2.4 串流隔離鐵律**：
> 所有 Rich 視覺表格、進度條、彩色邊框與警告資訊，100% 導向至 `stderr`。當啟用 `-j` 或 `--stream` 時，`stdout` 僅流動純淨 JSON，可直接傳送給 `jq` 或下游命令。

---

## 3. 核心子命令全覽與關鍵參數

| 指令群 | 子指令名稱 | 常用參數範例 | Pipe 支援 | 核心動作與回傳資料 |
| :--- | :--- | :--- | :---: | :--- |
| **系統維運** | `version` | `moea version [-j]` | - | 輸出 CGS 規格版本與專案版號 |
| | `status` | `moea status [-j]` | - | 輸出資料庫連線、真值資料來源品質 (`REAL`/`SAMPLE`/`VIEW`) 與母大腦連鎖狀態 |
| | `schema` | `moea schema` | - | 輸出資料庫結構與表清單之 JSON Schema 地圖 |
| **00 母大腦** | `search` | `moea search [關鍵字] [-n 5] [-j]` | ✔ | 全域 FTS5 倒排索引檢索 |

---

## 4. 多型管道輸入語法 (Polymorphic Stdin Parser)

所有標註 `✔` 之 Pipe 支援命令，均支援自動感應管道輸入：
* **逐行輸入 (Line-by-Line)**：
  ```bash
  cat targets.txt | python scripts/moea_cli.py search -j
  ```
* **逗號分隔清單 (Comma-separated)**：
  ```bash
  echo "關鍵字A, 關鍵字B" | python scripts/moea_cli.py search -j
  ```
* **JSON Array 輸入**：
  ```bash
  echo '["關鍵字A", "關鍵字B"]' | python scripts/moea_cli.py search -j
  ```
* **顯式管道引數 (`-`)**：
  ```bash
  cat targets.txt | python scripts/moea_cli.py search - -j
  ```


## 業務模組子命令與特色篩選 (`e10`–`e60`)
- `e10`（商業登記與公司治理）：`--county`、`--min-capital`
- `e20`（工廠、標準與檢驗）：`--county`、`--type`
- `e30`（能源、油氣與節能）：`--county`、`--type`
- `e40`（水利署水文與災防）：`--county`、`--basin`
- `e50`（中小企業與創新）：`--county`、`--min-amount`
- `e60`（智慧財產權與國際貿易）：`--type`、`--min-amount`

所有 `e10`–`e60` 均支援 `resolve_pipe_inputs()` 多型 Pipe 串接（自動從上游 JSON 抽取 `tax_id` / `entity_name` / `primary_name` / `entity_id`）。
