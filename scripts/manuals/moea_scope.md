# `moea_scope.py` 使用者手冊 (User Manual)

## 1. 概述
`moea_scope.py` 為經濟部整合資料庫 (`tw-moea-db` / `GOV-A09`) 之 8-Tab 鍵盤優先終端互動瞄準鏡 (Scope TUI)，支援業務資料瀏覽、系統狀態總覽與非阻塞快照輸出。

## 2. 啟動方式
```bash
# 預設開啟分頁 9 (系統總覽)
python scripts/moea_scope.py

# 指定開啟分頁並輸出非阻塞快照
python scripts/moea_scope.py --tab 9 --snapshot
python scripts/moea_scope.py --tab 1 --snapshot --db /path/to/moea.db
```

## 3. 分頁配置 (8-Tab)
| 按鍵 | 代號 | 名稱 | 對應資料表 / 視圖 |
| :--- | :--- | :--- | :--- |
| `0` | `e00` | 母大腦全域索引 | `fts_moea_global` |
| `1` | `e10` | 商業登記與公司治理 | `v_e10_entity_summary` |
| `2` | `e20` | 工廠、標準與檢驗 | `v_e20_factory_summary` |
| `3` | `e30` | 能源、油氣與節能 | `v_e30_energy_overview` |
| `4` | `e40` | 水利署水文與災防 | `v_e40_water_summary` |
| `5` | `e50` | 中小企業與創新 | `v_e50_sme_summary` |
| `6` | `e60` | 智慧財產權與國際貿易 | `v_e60_ip_trade_summary` |
| `9` | `sys` | 系統總覽 (Status / Sync) | `sys_module_metadata` |

## 4. 快捷鍵操作
- `0`–`6`, `9`：切換對應分頁
- `j` / `k`：游標向下 / 向上移動
- `w`：切換子視圖
- `q` / `Ctrl+C`：離開 TUI
