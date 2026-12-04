# 第 5 章：系統工程、增量同步與紅軍驗證

> 🎯 **本章核心使命**：完整記錄 `tw-moea-db` (`v0.2.1`) 在系統工程治理、智慧增量同步 (`moea_data_sync.py`)、測試隔離 (`conftest.py`)、零靜默退回機制，以及紅軍「一碰就破」實戰驗收中的所有技術細節與實測證據。

---

## 5.1 智慧增量同步架構 (`scripts/moea_data_sync.py`)

為避免每次更新都重抓數百 MB 的開放資料，`moea_data_sync.py` 實作了三階增量比對管線，確保「只有修改的部分才需要更新」：

```mermaid
flowchart LR
    START["檢查 56 個遠端來源"] --> HDR{"ETag / Last-Modified\n是否一致?"}
    HDR -->|"一致 (304)"| SKIP1["⏭️ 略過下載與入庫"]
    HDR -->|"有異動"| DL["📥 下載暫存檔"]
    DL --> SHA{"SHA-256\n是否與本地一致?"}
    SHA -->|"一致"| SKIP2["⏭️ 略過重複 ETL"]
    SHA -->|"有異動"| ETL["🚀 觸發補充式 ETL 入庫\n更新 .sync_manifest.json"]
```

- **實測成效**：對 56 個經濟部開放資料來源執行 `--check-updates` 時，40 個無異動資料集自動略過，僅 8 個有更新的水利與水情資料集觸發增量 ETL 入庫。

---

## 5.2 測試隔離與零靜默退回 (Zero Silent Fallback)

1. **沙箱與 CI 測試隔離 (`tests/conftest.py`)**：
   透過 `autouse=True` fixture 自動將 `MOEA_DB_PATH` 指向 `tmp_path/test_moea.db`，確保任何單元測試都不會觸及外部磁碟或污染正式資料庫。
2. **零靜默退回告警**：
   所有容錯與退回路徑均強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr`，包含：
   - `src/cli/handlers/e00_handlers.py`：FTS5 `MATCH` 無結果或語法例外時退回 `LIKE` 查詢。
   - `modules/e20_factory_std/etl.py`：BSMI/CNS XML 解析失敗時略過並告警。
   - `modules/e50_sme/etl.py`：青創個案 JSON 解析失敗時略過並告警。

---

## 5.3 紅軍「一碰就破」實戰驗收與修復紀錄

在 `v0.2.0`–`v0.2.1` 開發過程中，我們發動紅軍對程式碼、測試與真實指令進行「一碰就破」檢查，共抓出並修復以下實質缺口：

| 發現問題 | 根因分析 | 修復方案與驗證 |
| :--- | :--- | :--- |
| **`moea_cli.py` 殘留佔位符且未接 `e10`–`e60`** | 早期骨架僅有通用命令，無業務查詢與特色旗標 | 移至 `scripts/moea_cli.py`，接上 `e10`–`e60` 特色旗標與 `synergy` |
| **`search` 命令為 TODO 假資料** | `handle_e00_search` 未查詢 `fts_moea_global`，且中文 `MATCH` 易回傳 `[]` | 改為真實查詢並加入 `LIKE` 安全退回與 `WARNING` 告警 |
| **多段 Pipe 傳遞 JSON 物件失敗** | `resolve_pipe_inputs()` 傳回 `dict` 直接綁定 SQL 參數報錯 | 統一抽取 `tax_id ➔ entity_name ➔ primary_name ➔ entity_id` |
| **`moea_scope.py` 分頁捲動與高度異常** | `[:20]` 寫死切片且分頁 `0` JSON 折行爆高 | 改為 `cursor // 20` 動態分頁視窗與 `no_wrap=True` 單行截斷 |

---

## 5.4 自動化測試與外接硬碟正式庫實測資料

- **全專案自動化測試**：`python -m pytest tests/ modules/ -q` 通過 **18 passed, 1 skipped**（涵蓋 `e10`–`e60` 關鍵欄位解析、ETL 重複執行冪等性與 `test_00_synergy.py`）。
- **外接硬碟正式庫**：`/Volumes/D2024/data/moea-db-in/tw-moea-db/db/moea.db`（`69.05 MB`、`462,756` 筆實體紀錄），並通過 5 條 6 段連續 `moea_cli.py` Pipe 管線實測。
