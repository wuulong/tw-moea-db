# `e50_sme` 中小企業與創新研發模組 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`e50_sme`
- **主責機關**：經濟部中小及新創企業署
- **真實資料源對照 (`data/samples/`)**：
  - 研發與績優補助：`e50_sbir_grants_sample.csv` (`26131`, 12 欄)、`e50_sbtr_vendors_sample.csv` (`128508`)、`e50_local_industry_grants_sample.csv` (`45360`)
  - 社會創新與青創：`e50_social_innovation_sample.csv` (`168969`)、`e50_youth_startup_cases_sample.json` (`103808`)

---

## 1. 真實欄位結構與資料表設計
1. **`e50_grants`**：以 **`grant_hash` (`SHA256` 內容雜湊 Surrogate PK)** 為主鍵（杜絕同企業同日多筆核定靜默覆蓋），收錄 `tax_id` (`統一編號`)、`獎補助對象`、`獎補助事項`、`核准日期` (`ROC_TO_ISO`)、`補助金額(元)` (`PARSE_NUM`)、`補助計畫法源依據`、`獎補助對象所在直轄市或縣市名稱`。
2. **`e50_innovation_entities`**：收錄 SBTR 績優廠商、社會創新組織與青年創業個案，以 `tax_id` 歸戶。

---

## 2. 四大實戰業務情境
1. **創新研發實體歸戶**：以 `tax_id` 整合同一企業歷年獲得之 SBIR、SBTR、地方產業發展基金與社會創新登錄紀錄，避免重複補助盲區。
2. **衍生指標**：
   - `total_grant_amount`：單一統編累計獲補助總金額（元）。
   - `grant_frequency`：獲補助次數（識別連續獲獎之高研發動能企業）。
3. **異常預警燈號**：
   - 🔴 **警戒**：`VALID_TAX_ID(tax_id) = 0`（受補助對象統編異常）或單一企業年度重複領取同性質補助。
   - 🟡 **關注**：受補助金額超過門檻但無 `e10` 公司登記對齊紀錄。
   - 🟢 **穩健**：統編有效且具備連續創新紀錄。
4. **聚合檢視表**：`v_e50_enterprise_grants_summary`（單一企業補助總覽）、`v_e50_county_innovation_stats`（各縣市 SBIR 與社會創新能量統計）。
