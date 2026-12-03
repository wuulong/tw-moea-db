# `e60_ip_trade` 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行）。

| 測試編號 | 測試項目 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E60-01** | 真值樣本 ETL | 載入 `e60_famous_trademarks_sample.csv` (59 欄) 與 `e60_trade_assoc_grants_sample.csv` (14 欄) | 成功解析 59 欄商標資料與民國年補助資料 |
| **TC-E60-02** | 指標與預警規則 | 測試 `trademark_recognition_count` 與 `trade_grant_total` 統計 | 聚合計算精確，無效統編正確標記 🔴 |
| **TC-E60-03** | 跨模組 Mock 聯動 | 模擬 `e60_famous_trademarks` 與 `e10_companies` 關聯查詢 | 成功對齊著名商標所有人與公司登記主檔 |
