# 第 3.4 章：水利署水文、水庫與災防 (`e40`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合水利署的水庫營運、河川水位/流量、雨量站、地下水觀測井與 IoW 即時淹水感測資料，支撐即時防汛監測與跨部會國土災防聯動。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：水利署測站與即時觀測資料多達數十個資料集，欄位命名各異（如 `測站名稱` / `StationName` / `水庫名稱`），傳統查詢難以同時盤點流域測站與即時水情。
- **影響**：透過 `e40` 將 3.4 萬筆以上空間測站與即時觀測收斂為 `e40_water_stations` 與 `e40_water_observations`，防災人員可按縣市與流域秒級調閱測站，並對接內政部 (`GOV-A13`) 與農業部 (`GOV-A19`)。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部水利署。
- **規格與手冊**：[E40_SPECIFICATION.md](../modules/e40_water/E40_SPECIFICATION.md)、[E40_ADVANCED_SPEC.md](../modules/e40_water/E40_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `41568`：水庫每日營運狀況（[e40_reservoir_daily_sample.csv](../data/samples/e40_reservoir_daily_sample.csv)）
  - `142980`：IoW 淹水深度最新資料（[e40_iow_flood_depth_sample.csv](../data/samples/e40_iow_flood_depth_sample.csv)）
  - `32729`：水利署所屬雨量站基本資料（[e40_rain_stations_sample.csv](../data/samples/e40_rain_stations_sample.csv)）

## 3. 跨模組對接拓樸與資料流向 (Fig 3.4)
```mermaid
flowchart LR
    RAW["水庫 / 河川 / 雨量 / IoW 淹水 CSV"] -->|"etl.py"| E40[("e40_water_stations (34,120)\ne40_water_observations (2,884)")]
    E40 --> V40["v_e40_water_summary"]
    E40 -->|"fts_moea_global"| E00["e00 母大腦"]
    V40 -->|"流域/縣市對位"| GOV["GOV-A13 內政部 / GOV-A19 農業部"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E40_ARCH["💧 E40 內部元件架構"]
        ST["e40_water_stations"] --> V["v_e40_water_summary"]
        OBS["e40_water_observations"]
        V --> CLI["moea_cli.py e40 (--county / --basin)"]
    end
```
- `e40_water_stations`：主鍵 `station_id`，儲存測站名稱、類型、流域 (`basin_name`)、縣市與經緯度 (`lat`, `lon`)。
- `e40_water_observations`：主鍵 `obs_id`，儲存水庫蓄水率、即時水位、淹水深度與 `payload_json`。
- `v_e40_water_summary`：測站空間總覽 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **多欄位自動對齊**：ETL 自動識別各資料集之站名、縣市、流域與經緯度欄位，並透過 `PARSE_NUM` 與 `ROC_TO_ISO` 完成數值與觀測時間標準化。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（防災承辦：盤點特定縣市水利測站）**：查詢新北市的水利與災防測站：
  ```bash
  python scripts/moea_cli.py e40 --county 新北市 -j -n 10
  ```
- **情境 2（水資源研究員：依流域名稱篩選測站）**：
  ```bash
  python scripts/moea_cli.py e40 --basin 淡水河 -j -n 10
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽水利分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 4
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e40_water_stations` 共 `34,120` 筆、`e40_water_observations` 共 `2,884` 筆。
- **自動化測試**：`modules/e40_water/tests/test_e40.py` 通過關鍵欄位與 ETL 冪等性驗證（PASS）。
