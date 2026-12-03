# `e20_factory_std` 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行）。

| 測試編號 | 測試項目 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E20-01** | CSV + XML 雙軌 ETL | 載入 `e20_temp_factory_sample.csv`、`e20_green_products_sample.csv` 與 `e20_cns_mark_certs_sample.xml` | 成功解析 CSV 與 XML 標籤並寫入 `e20_factories`、`e20_cns_marks` |
| **TC-E20-02** | 衍生指標與 UDF | 測試 `COUNT_DELIMITED` 計算產品數、`ROC_TO_ISO` 轉換核准日期 | 產品計數與日期轉換 100% 正確 |
| **TC-E20-03** | 標章撤銷預警 | 輸入 `撤銷廢止處份日` 非空之 XML 測試列 | `v_e20_factory_compliance_profile` 正確標記 🔴 警戒 |
| **TC-E20-04** | 跨模組 Mock 聯動 | 模擬 `e20_factories` 與 `e10_companies`、`e40_flood` 關聯查詢 | 正確識別殭屍工廠與淹水潛勢曝險廠區 |
