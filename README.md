# 台灣經濟部開放資料與產業情報資料庫 (`tw-moea-db` / `GOV-A09`)

- **權威機關 OID**: `2.16.886.101.20003.20002`
- **當前版本**: `v0.2.4`（**Production-Ready**；核心基座、`e10`–`e60` ETL/查詢、`e40_rivers` 830 條水系、8-Tab Scope TUI、CGS v2.6 Pipe 串接與跨部會協同上線）
- **核心資料庫**: `moea.db`（總計 **462,756** 筆實體紀錄，支援四階路徑解析、SQLite FTS5 + 7 大原生 UDF）
- **統一 CLI 與 Scope 入口**: `python scripts/moea_cli.py status --json` / `python scripts/moea_scope.py`
- **遵守規格**: PGS v3.2 / DGS v2.0 / CGS v2.6

## 1. 模組架構 (`e00` ～ `e60`)
| 模組代號 | 業務領域 | 主責機關 | 狀態 |
| :--- | :--- | :--- | :--- |
| **`00_master_hub` (`e00`)** | 母大腦中樞、全域 FTS5 與共用 UDF | 經濟部本部 / 全庫通用 | 規格定錨 (`v0.1`) |
| **`e10_commerce`** | 商工登記與公司統編 | 商業發展署 | 規格定錨 (`v0.1`) |
| **`e20_factory_std`** | 工廠登記與標準檢驗 (CSV + XML) | 產業發展署、標準檢驗局、地礦中心 | 規格定錨 (`v0.1`) |
| **`e30_energy`** | 能源供給與油氣業別 | 能源署 | 規格定錨 (`v0.1`) |
| **`e40_water`** | 水資源與防災監測 (CSV + SHP) | 水利署 | 規格定錨 (`v0.1`) |
| **`e50_sme`** | 中小企業與創新研發 | 中小及新創企業署 | 規格定錨 (`v0.1`) |
| **`e60_ip_trade`** | 智慧財產與國際經貿 | 智慧財產局、國際貿易署 | 規格定錨 (`v0.1`) |

## 2. 原生命令列工具 (Pipeline-Native CLI)
```bash
# 檢視 CLI 說明與子命令
python scripts/moea_cli.py --help

# 檢視資料庫狀態與各表筆數明細
python scripts/moea_cli.py status

# 執行互動式終端瞄準鏡 (8-Tab Scope TUI)
python scripts/moea_scope.py --tab 9

# 執行開放資料智慧同步與增量入庫 (含 ETag / SHA-256 防護)
python scripts/moea_data_sync.py --check-updates

# 輸出企業跨部會協同標準 Payload (GOV-A09 -> 他部會)
python scripts/moea_cli.py synergy 22067948
```

## 3. 儲存與目錄規範
- `data/samples/`：保留前 20 筆真實地面樣本（詳見 [data/samples/README.md](data/samples/README.md)）。
- `data/raw/` 與 `db/moea.db`：排除於 Git 之外，優先存放於外部儲存路徑 `/Volumes/D2024/data/moea-db-in/tw-moea-db/`。
