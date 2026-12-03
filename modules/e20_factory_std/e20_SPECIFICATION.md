# `e20_factory_std` 工廠登記與標準檢驗模組 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`e20_factory_std`
- **主責機關**：經濟部產業發展署、標準檢驗局、地質調查及礦業管理中心
- **真實資料源對照 (`data/samples/`)**：
  - 工廠與產業名錄 CSV：`e20_temp_factory_sample.csv` (`45429`)、`e20_hvac_vendors_sample.csv` (`36507`)、`e20_tourism_factories_sample.csv` (`6848`)、`e20_green_products_sample.csv` (`32408`)、`e20_green_tech_sample.csv` (`32407`)、`e20_gravel_plants_sample.csv` (`32708`)
  - 標準檢驗局 XML：`e20_cns_mark_certs_sample.xml` (`96323`, 9 標籤)、`e20_cns_mit_factories_sample.xml` (`96322`)、`e20_bsmi_inspected_sample.xml` (`160146`)、`e20_bsmi_doc_sample.xml` (`169189`)

---

## 1. 真實欄位結構與清洗規則 (Ground-Truth Schema)

### 1.1 `e20_factories`（實體工廠與特許製造業主檔）
| 原始 CSV 欄位 | 資料表欄位 | 型態 / UDF 清洗 | 說明 |
| :--- | :--- | :--- | :--- |
| `工廠登記編號` | `factory_id` | `TEXT PRIMARY KEY` | 權威工廠登記證號（無證號者以 `tax_id + category` 合成） |
| `統一編號` | `tax_id` | `TEXT` (`VALID_TAX_ID`) | 關聯母公司/企業主體之 8 碼統編 |
| `工廠名稱` / `事業名稱` | `factory_name` | `TEXT NOT NULL` | 經 `CLEAN_STR` 清洗 |
| `工廠地址` / `地址` | `factory_address` | `TEXT` | 實體廠房所在地（供抽取縣市/鄉鎮） |
| `工廠登記核准日期` | `approved_date` | `TEXT` (`ROC_TO_ISO`) | 統一轉為 `YYYY-MM-DD` |
| `產業類別` | `industry_type` | `TEXT` | 製造業分類 |
| `主要產品` / `產品/服務名稱` | `main_products` | `TEXT` | 頓號或分號分隔之產品清單 |
| *(系統標籤)* | `factory_category` | `TEXT` | `TEMP_FACTORY` \| `TOURISM` \| `HVAC` \| `GREEN` \| `GRAVEL` |

### 1.2 `e20_cns_marks`（正字標記與 MIT 微笑標章認證檔，對應 XML 9 標籤）
| 原始 XML 標籤 | 資料表欄位 | 型態 / UDF 清洗 | 說明 |
| :--- | :--- | :--- | :--- |
| `證書號` | `cert_no` | `TEXT PRIMARY KEY` | 正字標記證書編號 |
| `廠商統一編號` | `tax_id` | `TEXT` | 申請廠商 8 碼統編 |
| `工廠登記證號` | `factory_id` | `TEXT` | 對應實體生產工廠 (`e20_factories.factory_id`) |
| `工廠名稱` | `factory_name` | `TEXT` | 製造工廠名稱 |
| `產品名稱` | `product_name` | `TEXT` | 獲證產品名稱 |
| `發證日` | `issued_date` | `TEXT` (`ROC_TO_ISO`) | 證書核發日期 |
| `證書現況` | `cert_status` | `TEXT` | 如「有效」、「撤銷」、「廢止」、「註銷」 |
| `撤銷廢止處份日` | `revoked_date` | `TEXT` (`ROC_TO_ISO`) | 若遭處分則記錄處分日期 |
| *(對照 `96322`)* | `has_mit_smile` | `INTEGER` | `1` = 同時具 MIT 微笑標章、`0` = 否 |

---

## 2. 四大實戰業務情境 (Business Scenarios)

### 情境一：權威實體工廠與「一廠多證 / 一企多廠」消歧義
- **業務痛點**：同一家企業（同一個 `tax_id`）可能擁有多座工廠（不同 `factory_id`），且同時散落在產發署（臨時工廠/綠色成長/觀光工廠）、地礦中心（砂石場）與標檢局（正字標記/MIT 標章）的多份異質檔案中，稽核人員無法一眼看清「這家工廠到底合不合法、有哪些認證」。
- **解決方案**：以 `factory_id` 作為實體廠房主鍵、`tax_id` 作為企業歸屬鍵，將 CSV 與 XML 統一收斂至 `e20_factories` 與 `e20_cns_marks`，並投影至 `fts_moea_global` 支援以廠名、證書號、產品關鍵字秒級反查。

### 情境二：領域核心指標計算與衍生特徵
1. **產品多角化指標 (`product_count`)**：透過 `COUNT_DELIMITED(main_products, '、')` 計算單一工廠生產的產品項目數。
2. **品質認證活躍度 (`active_cert_count` / `revoked_cert_count`)**：統計單一工廠名下有效正字標記數與曾遭撤銷/廢止之證書數。
3. **綠色轉型旗標 (`is_green_certified`)**：標記是否同時名列綠色成長廠商 (`32408`/`32407`) 且具備有效標準檢驗認證。

### 情境三：異常檢測、臨界值預警與稽核規則
透過 `v_e20_factory_compliance_profile` 動態評定工廠合規燈號：
- **🔴 警戒 (`RED`)**：
  - `revoked_date IS NOT NULL` 或 `cert_status IN ('撤銷', '廢止')`（曾因品質不符或違規遭標檢局撤銷正字標記處分）；或
  - `factory_category = 'TEMP_FACTORY'`（屬臨時工廠名錄，須追蹤是否已依法轉正或存在環保/公安風險）。
- **🟡 關注 (`YELLOW`)**：
  - `VALID_TAX_ID(tax_id) = 0`（統編缺失或檢核碼錯誤，無法歸戶至 `e10` 母公司）；或
  - 屬砂石碎解洗選場 (`GRAVEL`) 但查無標檢局查驗合格紀錄。
- **🟢 穩健 (`GREEN`)**：有效工廠且無撤銷處分紀錄，具備有效正字標記/MIT 標章或綠色成長認證。

### 情境四：複合式聚合檢視表與領域洞察 (`Analytical Views`)
1. **`v_e20_factory_compliance_profile`**：整合工廠基本資料、產品數、有效/撤銷證書數、MIT 標章旗標與 🟢/🟡/🔴 合規燈號。
2. **`v_e20_county_industry_heatmap`**：依縣市與 `factory_category` 聚合工廠家數、綠色成長廠商佔比與 🔴 警戒工廠數，供地方政府與產發署進行產業聚落與合規熱區診斷。
