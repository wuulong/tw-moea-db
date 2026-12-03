# `e40_water` 水資源與防災監測模組 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`e40_water`
- **主責機關**：經濟部水利署
- **真實資料源對照 (`data/samples/` & `data/raw/shp/`)**：
  - 河川主檔與代碼：`e40_river_basic_sample.csv` (`167895`)、`e40_major_rivers_ref_sample.csv` (`136413`)、`e40_central_river_areas_sample.csv` (`129232` + `RIVREGLN.shp`)
  - 水庫營運與水情：`e40_reservoir_daily_sample.csv` (`41568`)、`e40_reservoir_status_sample.csv` (`45501`)、`e40_reservoir_info_sample.csv` (`32726`)
  - 測站與 IoW 防災：`e40_rain_stations_sample.csv` (`32729`)、`e40_river_flow_stations_sample.csv` (`22223`)、`e40_river_level_stations_sample.csv` (`22227`)、`e40_groundwater_wells_sample.csv` (`32718`)、`e40_realtime_water_level_sample.csv` (`25768`)、`e40_basin_rain_sample.csv` (`178990`)、`e40_iow_flood_depth_sample.csv` (`142980`)、`e40_iow_gates_sample.csv` (`142984`)、`e40_iow_rain_storage_sample.csv` (`143275`)、`e40_iow_levee_safety_sample.csv` (`142982`)
  - 排水、潛勢與生態：`e40_drainage_info_sample.csv` (`167896`)、`e40_flood_potential_maps_sample.csv` (`25766` + 10 份 `Flood_*.shp`)、`e40_disaster_cameras_sample.csv` (`36687`)、`e40_eco_insects_sample.csv` (`25798`)

---

## 1. 真實欄位結構與資料表設計 (Ground-Truth Schema)
1. **`e40_rivers`**：以 `river_code` (`rivercode` / `136413`) 為主鍵，整合 `wikicode`、幹流長度 (`lengthofmainriver`)、TWD97 起迄坐標 (`managestartx_3826`, `manageendx_3826`)，**並於 ETL 期統一將 TWD97 (`EPSG:3826`) 轉換為 WGS84 (`lat`, `lon`) 落庫**，以對齊全庫空間坐標系。
2. **`e40_reservoirs_daily`**：收錄水庫每日營運 (`datetime`, `capacity`, `inflow`, `outflow`, `basinrainfall`, `dwl`, `nwlmax`)，並關聯 `reservoiridentifier` (`32726`)。
3. **`e40_stations`**：整合雨量站、河川流量/水位測站、地下水位觀測井之 `station_id`、`river_code`、`admin_code8`、`lat_lon`。
4. **`e40_iow_alerts`**：整合 IoW 淹水深度、閘門、堤防結構安全最新監測數據與 `admin_code8`。

---

## 2. 四大實戰業務情境 (Business Scenarios)
1. **水文實體主檔與代碼對齊**：透過 `136413` (`rivercode` ↔ `wikicode`) 與 `167895` 統一全台灣河川代碼，解決雨量站、水位站、水庫與生態調查表之間河川名稱拼寫不一致的痛點。
2. **衍生指標**：
   - **水庫有效蓄水率 (`storage_pct`)**：`capacity / effective_capacity * 100`（含零除錯保護）。
   - **出入流淨差 (`net_inflow_cms`)**：`inflow - outflow`（判斷蓄水增加或洩洪耗損）。
   - **測站空間覆蓋密度**：依 `river_code` 與 `admin_code8` 統計各流域與鄉鎮之測站/防災攝影機數量。
3. **異常預警燈號**：
   - 🔴 **警戒**：水庫蓄水率 `< 20%`（乾旱警戒）、IoW 淹水深度 `> 30 cm`、或 IoW 堤防結構安全異常。
   - 🟡 **關注**：水庫蓄水率 `20% ~ 40%` 或 `net_inflow_cms < 0` 連續惡化。
   - 🟢 **穩健**：水庫蓄水率 `>= 40%` 且無淹水/堤防異常。
4. **聚合檢視表**：`v_e40_reservoir_health`（全台水庫蓄水與出入流健康看板）、`v_e40_basin_risk_summary`（依流域彙整降雨、水位、IoW 淹水與堤防預警）。
