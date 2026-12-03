# `e40_water` 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行）。

| 測試編號 | 測試項目 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E40-01** | 真值樣本 ETL | 載入 `e40_reservoir_daily_sample.csv`、`e40_river_basic_sample.csv`、`e40_major_rivers_ref_sample.csv` | 成功寫入 `e40_reservoirs_daily`、`e40_rivers`，TWD97 坐標與數值解析正確 |
| **TC-E40-02** | 蓄水率與零除錯 | 測試 `storage_pct`（含 `effective_capacity = 0` 邊界）與 `net_inflow_cms` | 零除錯不崩潰，蓄水率計算精確 |
| **TC-E40-03** | 乾旱與淹水預警 | 輸入蓄水率 `< 20%` 與 IoW 淹水深度 `> 30 cm` 測試列 | `v_e40_reservoir_health` 正確觸發 🔴 警戒燈號 |
| **TC-E40-04** | 跨模組 Mock 聯動 | 模擬 `e40` 淹水區域與 `e20_factories` 以 `admin_code8` JOIN | 正確列出高風險曝險工廠清單 |
