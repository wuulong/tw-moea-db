# `e10_commerce` 商工登記與公司統編模組 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`e10_commerce`
- **主責機關**：經濟部商業發展署
- **真實資料源對照 (`data/samples/`)**：
  - 公司登記 16 欄 CSV：`e10_company_east_g_sample.csv` (`145483`)、`e10_company_mid_d_sample.csv` (`132186`)、`e10_company_mid_e_sample.csv` (`145491`)、`e10_company_north_e_sample.csv` (`145492`)，以及**六都（雙北/桃園/台中/台南/高雄）公司登記批次匯入管線**（避免跨模組 Join 大量 Miss）。
  - 商業登記 8 欄 CSV：`e10_biz_taichung_j_sample.csv` (`160027`)、`e10_biz_tainan_a_sample.csv` (`139894`)
  - 商工登記公示資料查詢 API：透過 `src/core/api_cache.py` 實作 Read-Through Cache（本機 SQLite 命中則 0 流量，未命中才打官方 API 並回寫快取）。

---

## 1. 真實欄位結構與清洗規則 (Ground-Truth Schema)

### 1.1 `e10_companies`（公司登記主檔，對應 16 欄 CSV）
| 原始 CSV 欄位 | 資料表欄位 | 型態 / UDF 清洗 | 說明 |
| :--- | :--- | :--- | :--- |
| `統一編號` | `tax_id` | `TEXT PRIMARY KEY` | 經 `CLEAN_STR` 清洗，並以 `VALID_TAX_ID` 校驗 |
| `公司名稱` | `company_name` | `TEXT NOT NULL` | 權威公司登記全稱 |
| `公司地址` | `company_address` | `TEXT` | 登記所在地地址（供抽取縣市/鄉鎮） |
| `資本總額` | `authorized_capital` | `REAL` (`PARSE_NUM`) | 登記資本總額（元） |
| `實收資本額` | `paid_in_capital` | `REAL` (`PARSE_NUM`) | 實際到位資本額（元） |
| `在境內營運資金` | `working_capital_tw` | `REAL` (`PARSE_NUM`) | 外資/分公司境內營運資金 |
| `核准設立日期` | `established_date` | `TEXT` (`ROC_TO_ISO`) | 統一轉為 `YYYY-MM-DD` |
| `登記狀態` | `reg_status` | `TEXT` | 如「核准設立」、「停業」、「解散」、「廢止」 |
| `營業地址（財政資訊中心匯入）` | `tax_address` | `TEXT` | 財政部稅籍實際營業地址 |
| `行業代號（財政資訊中心匯入）` | `industry_code` | `TEXT` | 稅籍標準行業分類代碼 |
| `股票代號（金融監督管理委員會匯入）` | `stock_code` | `TEXT` | 上市櫃/興櫃股票代號（非公開發行為空） |
| `產業別（金融監督管理委員會匯入）` | `fsc_industry` | `TEXT` | 金管會產業分類 |
| `商標資料（智慧財產局匯入）` | `trademark_info` | `TEXT` | 智財局匯入之商標關聯摘要 |

### 1.2 `e10_businesses`（商業登記主檔，對應 8 欄 CSV）
- 收錄獨資/合夥商號：`tax_id` (`統一編號`)、`biz_name` (`商業名稱`)、`biz_address` (`商業地址`)、`paid_in_capital` (`實收資本額`)、`established_date` (`核准設立日期`)、`tax_address`、`industry_code`。

---

## 2. 四大實戰業務情境 (Business Scenarios)

### 情境一：權威實體主檔案與「雙軌地址/別名」消歧義
- **業務痛點**：實務上企業常發生「經濟部登記地址 (`company_address`)」與「財政部實際營業地址 (`tax_address`)」不一致（遷址未辦變更登記、或設籍課稅），且公開發行公司常以股票代號或簡稱被檢索。
- **解決方案**：建立 `e10_companies` 單一權威檢視，同時保留 `stock_code` 與雙軌地址欄位，並透過 `fts_moea_global` 索引 `company_name + stock_code + tax_id`，支援以統編、公司全稱或股票代號秒級定位。

### 情境二：領域核心指標計算與衍生特徵
1. **實收資本到位率 (`paid_in_ratio`)**：`CASE WHEN authorized_capital > 0 THEN ROUND(paid_in_capital / authorized_capital, 4) ELSE NULL END`（防呆零除錯）。
2. **企業規模分級 (`capital_tier`)**：
   - `MICRO`（微型：< 500 萬元）
   - `SME`（中小企業：500 萬元 ～ < 1 億元）
   - `LARGE`（中堅/大型：>= 1 億元）
3. **雙軌地址一致旗標 (`address_match_flag`)**：比對 `company_address` 與 `tax_address` 前 6 字（縣市鄉鎮區），標記是否跨區營運或遷址未報。

### 情境三：異常檢測、臨界值預警與稽核規則
透過 SQL View 動態評定企業風險燈號：
- **🔴 警戒 (`RED`)**：
  - `reg_status` 包含「停業」、「解散」、「撤銷」、「廢止」；或
  - `VALID_TAX_ID(tax_id) = 0`（統編檢核碼錯誤）。
- **🟡 關注 (`YELLOW`)**：
  - `paid_in_ratio < 0.25`（登記資本額高但實收資本到位率極低，具空殼/虛增資本特徵）；或
  - `tax_address IS NULL OR tax_address = ''`（有公司登記但無財政部稅籍營業紀錄，疑為未實際營業）；或
  - `address_match_flag = 0`（登記地與稅籍營業地跨縣市不一致）。
- **🟢 穩健 (`GREEN`)**：`reg_status = '核准設立'` 且無上述異常。

### 情境四：複合式聚合檢視表與領域洞察 (`Analytical Views`)
1. **`v_e10_company_profile`**：整合公司基本資料、實收資本到位率、規模分級、地址一致旗標與 🟢/🟡/🔴 風險燈號。
2. **`v_e10_industry_summary`**：依 `industry_code`（行業代號）聚合總家數、總實收資本額、公開發行家數 (`stock_code IS NOT NULL`) 及 🔴 警戒家數佔比，供產業聚落與景氣健診使用。
