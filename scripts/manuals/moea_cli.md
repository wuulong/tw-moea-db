# `moea_cli.py` 使用者手冊 (User Manual)

## 1. 概述
`moea_cli.py` 為經濟部整合資料庫 (`tw-moea-db` / `GOV-A09`) 之 CGS v2.6 Pipeline-Native 命令列工具，支援全量狀態診斷、全域 FTS5 檢索與 `e10`–`e60` 跨模組 Pipe 串接。

## 2. 系統診斷與全域查詢 (`e00`)
```bash
# 查看資料庫路徑、檔案大小、各表筆數與模組註冊狀態
MOEA_DB_PATH=/Volumes/D2024/data/moea-db-in/tw-moea-db/db/moea.db python scripts/moea_cli.py status

# 資料庫健康自檢 (WAL / UDF / quick_check)
python scripts/moea_cli.py doctor --json

# 全域 FTS5 檢索
python scripts/moea_cli.py search 旅博 -j -n 5
```

## 3. 業務模組特色篩選旗標 (`e10`–`e60`)
- **`e10`**：`--county <縣市>`、`--min-capital <最低資本額>`
- **`e20`**：`--county <縣市>`、`--type <TEMP_FACTORY|TOURISM_FACTORY|GRAVEL_PLANT|GREEN_PRODUCT|HVAC_VENDOR>`
- **`e30`**：`--county <縣市>`、`--type <ESCO|FUEL_WHOLESALER|LPG_BOTTLING|LPG_DEALER|ENERGY_LABEL>`
- **`e40`**：`--county <縣市>`、`--basin <流域名稱>`
- **`e50`**：`--county <縣市>`、`--min-amount <最低補助金額>`
- **`e60`**：`--type <FAMOUS_TRADEMARK|PATENT_AGENT|TRADE_ASSOC|TRADE_MICE>`、`--min-amount <最低補助金額>`

## 4. 一行組合查詢範例 (Pipe)
```bash
# 工廠登記透過統一編號自動串接 SBIR 補助紀錄
python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j

# 篩選特定縣市高資本額企業
python scripts/moea_cli.py e10 --county 臺東縣 --min-capital 5000000 -j -n 10
```

## 5. 多段跨模組串接範例 (6 段 `moea_cli.py` 連續 Pipe)
```bash
# 1. 空間解析 -> 全域索引 -> 企業 -> 工廠 -> 補助 -> 智財
python scripts/moea_cli.py pipe-test 臺中市 --level COUNTY -j | python scripts/moea_cli.py search -j -n 10 | python scripts/moea_cli.py e10 -j -n 10 | python scripts/moea_cli.py e20 -j -n 10 | python scripts/moea_cli.py e50 -j -n 10 | python scripts/moea_cli.py e60 -j -n 5

# 2. 工廠登記 -> SBIR 補助 -> 全域關聯 -> 工廠回查 -> 能源業者 -> 補助複核
python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j | python scripts/moea_cli.py search -j | python scripts/moea_cli.py e20 -j | python scripts/moea_cli.py e30 -j | python scripts/moea_cli.py e50 -j

# 3. 高資本企業 -> 工廠 -> 能源 -> 水利 -> 中小企 -> 智財貿易
python scripts/moea_cli.py e10 --county 臺中市 --min-capital 5000000 -j -n 20 | python scripts/moea_cli.py e20 -j -n 20 | python scripts/moea_cli.py e30 -j -n 10 | python scripts/moea_cli.py e40 -j -n 10 | python scripts/moea_cli.py e50 -j -n 10 | python scripts/moea_cli.py e60 -j -n 5

# 4. 地方補助 -> 企業登記 -> 工廠檢驗 -> 能源標章 -> 全域索引 -> 智財
python scripts/moea_cli.py e50 --min-amount 500000 -j -n 20 | python scripts/moea_cli.py e10 -j -n 20 | python scripts/moea_cli.py e20 -j -n 20 | python scripts/moea_cli.py e30 -j -n 10 | python scripts/moea_cli.py search -j -n 10 | python scripts/moea_cli.py e60 -j -n 5

# 5. 水域空間 -> 地方工廠 -> 企業登記 -> 補助 -> 智財 -> 全域索引
python scripts/moea_cli.py e40 --county 新北市 -j -n 10 | python scripts/moea_cli.py e20 -j -n 10 | python scripts/moea_cli.py e10 -j -n 10 | python scripts/moea_cli.py e50 -j -n 10 | python scripts/moea_cli.py e60 -j -n 5 | python scripts/moea_cli.py search -j -n 5

# 6. 全域 FTS5 (trigram) 中文河川檢索（含 e40_rivers 830 條水系，整合資料集 22228 河川代碼與中央管河川）
python scripts/moea_cli.py search 頭前溪 -j
```
