# MOEA Scope TUI (`moea_scope.py`) 架構規格與設計書

- **對應實作**：`src/cli/moea_scope.py`（或 `scripts/moea_scope.py`）
- **遵循規範**：`tui-scope-architect` (Keyboard-First, Zero-Mouse, Event-Driven + `dirty` Flag)
- **資料來源**：`moea.db`（四階路徑解析，預設 `/Volumes/D2024/data/moea-db-in/tw-moea-db/db/moea.db`）

---

## 1. 8-Tab 1:1 模組直覺對齊架構 (`0` ~ `6` + `9`)

採用數字鍵與經濟部模組十位數 **1:1 直覺對齊**（外加 `9` 作為系統維運總覽頁），並以 `w` 鍵在各分頁內切換子視圖（Sub-view）：

| 按鍵 | 模組代碼 | 分頁名稱 | 核心資料來源 (Tables / Views) | `w` 鍵子視圖輪播 |
| :---: | :---: | :--- | :--- | :--- |
| **`0`** | `e00` | **母大腦全景與異常隔離** | `sys_module_metadata`, `v_e00_enterprise_360` | `1. 模組水位總覽` ➔ `2. 360° 跨司署異常隔離箱` |
| **`1`** | `e10` | **商工登記與公司統編** | `v_e10_company_profile`, `e10_businesses`, `v_e10_cross_module_radar` | `1. 公司風險清單` ➔ `2. 商業登記` ➔ `3. 跨模組雷達` |
| **`2`** | `e20` | **工廠與標準檢驗** | `v_e20_factory_compliance_profile`, `e20_cns_marks`, `v_e20_county_industry_heatmap` | `1. 工廠合規清單` ➔ `2. CNS 標章名錄` ➔ `3. 縣市熱點` |
| **`3`** | `e30` | **能源供給與油氣業別** | `e30_energy_vendors`, `v_e30_gas_balance_trend`, `e30_crude_imports_monthly` | `1. 能源業者名錄` ➔ `2. 天然氣供需趨勢` ➔ `3. 原油進口` |
| **`4`** | `e40` | **水資源與防災監測** | `v_e40_reservoir_health`, `e40_rivers`, `v_e40_basin_risk_summary` | `1. 水庫水情燈號` ➔ `2. 河川基本資料` ➔ `3. 淹水與 IoW 預警` |
| **`5`** | `e50` | **中小企業與創新研發** | `e50_grants`, `v_e50_enterprise_grants_summary`, `e50_innovation_entities` | `1. 企業補助彙總` ➔ `2. SBIR 明細` ➔ `3. 社會創新組織` |
| **`6`** | `e60` | **智慧財產與國際經貿** | `v_e60_trademark_owners`, `v_e60_trade_grants_summary`, `e60_patent_agents` | `1. 著名商標所有人` ➔ `2. 貿易公協會補助` ➔ `3. 專利代理人` |
| **`9`** | `sys` | **系統總覽與同步驅動** | `sys_module_metadata`, `data/.sync_manifest.json`, `sys_api_cache` | `1. 全庫健康與水位總覽 (status / doctor, 唯讀快取)` ➔ `2. 資料同步與快取狀態 (sync, 非阻塞背景觸發)` |

---

## 2. 標準快速鍵與雙向跳轉協議

| 鍵位 | 動作 | 行為說明 |
| :---: | :--- | :--- |
| `0` ~ `6`, `9` | **分頁秒切** | 瞬間切換至對應 `e00`–`e60` 或 `9` 系統總覽分頁，重設游標並觸發重繪 |
| `w` | **子視圖切換** | 在當前分頁內輪播切換子視圖（如清單 / 聚合 / 異常雷達） |
| `j` / `k` (或 `↓` / `↑`) | **清單導航** | 游標上下移動，反白高亮當前選中列 |
| `H` / `L` (或 `PgUp` / `PgDn`) | **批次翻頁** | 依每頁筆數快速上下翻頁 |
| `s` | **排序輪播** | 依該分頁核心指標（風險燈號 / 資本額 / 補助金額 / 蓄水率）降冪/升冪切換 |
| `/` | **即時搜尋** | 依關鍵字（統編 / 名稱 / 證號）即時過濾當前清單 |
| `o` | **沉浸筆記 (協議 A)** | 暫停 TUI ➔ 開啟 `nvim`/系統編輯器編輯該標的 Markdown 稽核筆記 ➔ 退出還原 |
| `p` | **背景開資產 (協議 B)** | `subprocess.Popen` 非阻塞開啟對應樣本檔或原始資料目錄 |
| `r` | **資料重載** | 重新查詢 `moea.db` 並更新畫面 |
| `q` / `Ctrl+C` | **乾淨退出** | 還原終端游標與 `termios` 設定 |

---

## 3. 技術實作規範與靜態快照測試

1. **防錯位與防閃爍黃金結構**：
   - `tty.setraw(fd)` **僅包住單次 `read_key()`**，嚴禁包住整個 `while True` 迴圈。
   - 採用事件驅動 + `dirty` 旗標：僅於初始載入、按鍵改變狀態或 `r` 重載時呼叫 `console.clear()` 與 `render_view()`。
   - 底部快捷鍵列使用 `rich.text.Text("[0-6,9] 切頁  [w] 子表  [s] 排序  [/] 搜尋  [o] 筆記  [p] 資產  [q] 離開", style="dim")`，避免 `[...]` 被 Rich 當作 markup 吃掉。
2. **靜態快照模式 (`--snapshot`)**：
   - 必須支援 `python src/cli/moea_scope.py --tab <0..6|9> --snapshot`（以及 `--sub <0..2>`），輸出 Rich 靜態渲染畫面後直接退出，供 `tests/test_agency_scope.py` 納入自動化驗證。
3. **安全防注入**：
   - 協議 A (`o`) 與協議 B (`p`) 開啟檔案或目錄前，路徑必須經過安全字元檢驗與 `os.path.abspath` 邊界檢查，嚴禁命令注入。
