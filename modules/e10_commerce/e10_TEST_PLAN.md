# `e10_commerce` 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行，涵蓋 `e10_SPECIFICATION.md` 與 `e10_ADVANCED_SPEC.md` 所有要求）。

## 測試案例矩陣

| 測試編號 | 測試類別 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E10-01** | 地面真值樣本 ETL | 載入 `e10_company_east_g_sample.csv` (16 欄) 與 `e10_biz_taichung_j_sample.csv` (8 欄) | 成功寫入 `e10_companies` 與 `e10_businesses`，無漏列、無編碼錯誤，並自動登記至 `sys_module_metadata` (`SAMPLE`) |
| **TC-E10-02** | 衍生指標與邊界保護 | 測試 `paid_in_ratio`（含 `資本總額 = 0` 零除錯）、`capital_tier` (`MICRO`/`SME`/`LARGE`)、`address_match_flag` | 零除錯不崩潰（回傳 `NULL`），規模分級與雙軌地址比對正確 |
| **TC-E10-03** | 異常預警燈號規則 | 輸入「核准設立」、「停業/解散」、無效統編、`paid_in_ratio < 0.25`、無稅籍地址與跨縣市遷址測試資料 | `v_e10_company_profile` 正確輸出 🟢 / 🟡 / 🔴 燈號 |
| **TC-E10-04** | 聚合檢視與 Pipe CLI | 查詢 `v_e10_industry_summary` 並測試 `-j` / `--stream` / `-q` 管線輸出 | `stdout` 為純淨 JSON/NDJSON，`stderr` 無污染 |
| **TC-E10-05** | API Read-Through Cache | 模擬呼叫商工 API（第一次 Miss 寫入快取，第二次 Hit 0 流量回傳） | 快取命中時不發起網路請求 |
| **TC-E10-06** | 跨模組聯動 (`e10↔e20/e30/e50/e60`) | 建立 Mock `e20_factories`、`e30_energy_vendors`、`e50_grants`、`e60_trade_grants` 查詢 `v_e10_cross_module_radar` | 正確偵測「殭屍工廠」、「虛胖製造商」與「SBIR 補助後異常停業」 |
