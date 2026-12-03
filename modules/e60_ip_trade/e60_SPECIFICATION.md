# `e60_ip_trade` 智慧財產與國際經貿模組 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`e60_ip_trade`
- **主責機關**：經濟部智慧財產局、國際貿易署
- **真實資料源對照 (`data/samples/`)**：
  - 智慧財產局：`e60_famous_trademarks_sample.csv` (`59712`, 59 欄)、`e60_patent_agents_sample.csv` (`25642`)、`e60_invention_exam_stats_sample.csv` (`94264`)
  - 國際貿易署：`e60_trade_assoc_grants_sample.csv` (`145925`, 14 欄)、`e60_trade_mice_grants_sample.csv` (`145931`)

---

## 1. 真實欄位結構與資料表設計
1. **`e60_famous_trademarks`**（對應 59 欄 CSV）：收錄 `著名商標(商標名稱)`、`著名商標所有人`、`日期` (`ROC_TO_ISO`)、`文號`、`認定機關`、`案件性質`、`法條`、`認定理由`。
2. **`e60_patent_agents`**：收錄專利代理人姓名、執業縣市與郵遞區號 (`25642`)。
3. **`e60_trade_grants`**（對應 14 欄 CSV）：收錄 `計畫年度(民國年)` (`ROC_TO_ISO`)、`統一編號` (`tax_id`)、`獎補助對象`、`補助計畫名稱`、`核准日期`、`補助金額`。

---

## 2. 四大實戰業務情境
1. **著名商標與外銷公協會實體對齊**：透過 `著名商標所有人` 與 `tax_id` 關聯企業與公協會，建立品牌保護與國際拓銷檔案。
2. **衍生指標**：
   - `trademark_recognition_count`：企業/品牌累計獲認定著名商標次數。
   - `trade_grant_total`：公協會/機構歷年獲貿易署國際經貿與會展補助總額。
3. **異常預警燈號**：
   - 🔴 **警戒**：`VALID_TAX_ID(tax_id) = 0` 或同一著名商標短期內涉多起異議/評定爭議案件。
   - 🟡 **關注**：受貿易署補助之公協會連續年度無新計畫或統編未對齊。
   - 🟢 **穩健**：著名商標權屬穩定或公協會拓銷補助紀錄正常。
4. **聚合檢視表**：`v_e60_trademark_owners`（著名商標所有人與法條統計）、`v_e60_trade_grants_summary`（歷年國際經貿與會展補助彙總）。
