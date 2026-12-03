# `e30_energy` 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行）。

| 測試編號 | 測試項目 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E30-01** | 真值樣本 ETL | 載入 `e30_esco_vendors_sample.csv`、`e30_fuel_wholesalers_sample.csv`、`e30_gas_monthly_sample.csv` (41 欄) | 成功寫入 `e30_energy_vendors` 與 `e30_gas_supply_monthly`，數值經 `PARSE_NUM` 清洗正確 |
| **TC-E30-02** | 供需指標與零除錯 | 測試 `gas_import_dependency`、`power_gen_share` 與 `CALC_YOY`（含 `供給合計 = 0` 邊界） | 零除錯不崩潰，依賴度與 YoY 計算精確 |
| **TC-E30-03** | 供給異常預警 | 輸入 `YoY < -20%` 測試序列 | `v_e30_gas_balance_trend` 正確觸發 🔴 警戒燈號 |
| **TC-E30-04** | 跨模組 Mock 聯動 | 模擬 `e30_energy_vendors` 與 `e10_companies` 以 `tax_id` JOIN | 正確標記出公司已停業但仍列於能源名錄之業者 |
