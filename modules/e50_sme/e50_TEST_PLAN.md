# `e50_sme` 測試計畫 (`TEST_PLAN.md`)

- **驗證門檻**：100% PASS（於獨立臨時 SQLite DB 執行）。

| 測試編號 | 測試項目 | 驗證內容 | 預期結果 |
| :--- | :--- | :--- | :--- |
| **TC-E50-01** | 真值樣本與容錯 ETL | 載入 `e50_sbir_grants_sample.csv`、`e50_social_innovation_sample.csv`，並測試 malformed JSON 降級容錯 | 成功寫入 `e50_grants`（`grant_hash` 無覆蓋），損壞 JSON 安全跳過不崩潰 |
| **TC-E50-02** | 補助聚合與預警 | 測試 `total_grant_amount`、`grant_frequency` 與無效統編 🔴 預警 | 聚合統計精確，無效統編正確標記為 🔴 |
| **TC-E50-03** | 跨模組 Mock 聯動 | 模擬 `e50_grants` 與 `e10_companies` 以 `tax_id` JOIN | 正確計算 `grant_to_capital_ratio` 並偵測補助後停業個案 |
