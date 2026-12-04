# 《台灣經濟產業與水利統合智庫 (`tw-moea-db`) 實戰手冊》總目錄 (ToC)

- **專案代號**: `GOV-A09` (經濟部 / OID `2.16.886.101.20003.20002`)
- **對應版本**: `v0.2.1`

---

## 章節目錄與寫作目的

### 第 1 章：願景、使命與經濟部資料治理定位 (`01_vision_and_mission.md`)
- **🎯 寫作目的**：闡明 `tw-moea-db` (`GOV-A09`) 解決異質開放資料痛點之核心價值，定錨「ETL-Only UDF」、「查詢零 UDF」與「零靜默退回」三大工程原則。

### 第 2 章：三位一體架構、DGS v2.0 與 CGS v2.6 Pipe 管線設計 (`02_architecture_and_models.md`)
- **🎯 寫作目的**：以系統架構 Mermaid 圖與資料模型詳解三層解耦設計、21 個決定性 UDF、純 SQL View 規範，以及多型 Pipe 鍵值萃取契約。

### 第 3 章：核心中樞與六大業務模組實戰 (`03_00`–`03_60`)
- **3.0 母大腦中樞、全域 FTS5 與跨部會協同** (`03_00_e00_master_hub.md`)
  - **🎯 寫作目的**：說明 `sys_module_metadata`、`fts_moea_global` 全域倒排索引，以及 `synergy` 跨部會標準 Payload 彙整機制。
- **3.1 商業登記與公司治理** (`03_10_e10_commerce_db.md`)
  - **🎯 寫作目的**：解析公司與商業登記資料結構、`PARSE_NUM` 空白資本額清洗，以及 `--county` / `--min-capital` 特色篩選。
- **3.2 工廠、標準與檢驗** (`03_20_e20_factory_std_db.md`)
  - **🎯 寫作目的**：說明特定/觀光/砂石工廠、綠色成長廠商與 BSMI/CNS XML 認證之異質格式整合入庫。
- **3.3 能源、油氣與節能** (`03_30_e30_energy_db.md`)
  - **🎯 寫作目的**：說明原油與天然氣月年報、ESCO 節能業者、LPG 通路與節能標章產品之資料模型與查詢。
- **3.4 水利署水文、水庫與災防** (`03_40_e40_water_db.md`)
  - **🎯 寫作目的**：說明全臺水庫、河川/雨量測站與即時淹水感測觀測資料之結構化治理與流域查詢。
- **3.5 中小企業、創新與獎補助** (`03_50_e50_sme_db.md`)
  - **🎯 寫作目的**：說明 SBIR 研發補助、地方產業輔導計畫、SBTR 廠商與社會創新組織之獎補助追蹤。
- **3.6 智慧財產權與國際貿易** (`03_60_e60_ip_trade_db.md`)
  - **🎯 寫作目的**：說明著名商標、專利師、發明審查統計與貿易署國際展覽補助之整合查詢。

### 第 4 章：跨部會協同實戰劇本 (`04_stakeholder_playbooks.md`)
- **🎯 寫作目的**：結合 `GOV-300`、`GOV-A19`、`GOV-A13`、`GOV-A21`、`GOV-A18` 真實註冊能力，設計三部會協作實戰劇本。

### 第 5 章：系統工程、增量同步與紅軍驗證 (`05_system_engineering_and_governance.md`)
- **🎯 寫作目的**：記錄 `moea_data_sync.py` 增量同步、`tests/conftest.py` 測試隔離與紅軍「一碰就破」實測驗證成果。

### 第 6 章：總結與未來演進藍圖 (`06_conclusion_and_roadmap.md`)
- **🎯 寫作目的**：總結 `v0.2.1` 交付成果，並規劃二級子命令（`e11`–`e61`）與空間 GIS 分析之演進方向。

### 附錄 A：CLI 與 8-Tab Scope TUI 速查表 (`07_01_appendix_cli_reference.md`)
- **🎯 寫作目的**：提供開發者與維運人員一頁式 `moea_cli.py` 指令、`moea_scope.py` 快捷鍵與 Pipe 管線速查。

### 附錄 B：全書 Mermaid 架構圖表清單 (`07_02_appendix_mermaid_diagrams.md`)
- **🎯 寫作目的**：彙整全書各章節之 Mermaid 系統架構圖、資料流向圖與跨部會協同拓樸圖索引，便於架構審查與快速導覽。


---

# 第 1 章：願景、使命與經濟部資料治理定位

> 🎯 **本章核心使命**：從台灣實體經濟、能源命脈與水資源防災的國家治理視角出發，深入剖析經濟部八大署局開放資料長期面臨的結構性痛點，闡明 `tw-moea-db` (`GOV-A09`, OID `2.16.886.101.20003.20002`) 如何透過 DGS v2.0 與 CGS v2.6 建立統一知識底座，並定錨其在全政府開放資料聯防網中的戰略定位。

---

## 1.1 台灣實體經濟與水資源的資料樞紐

經濟部是台灣唯一同時掌管「**產業經濟命脈**」與「**關鍵基礎設施水文防災**」的部會，轄下橫跨商業發展署、產業發展署、標準檢驗局、能源署、水利署、中小及新創企業署、智慧財產局與國際貿易署。這些署局每日產出龐大且極具價值的公共資料——從全臺公司商業登記、特定與觀光工廠名錄、原油與天然氣供需、水庫水情與淹水感測，到 SBIR 研發補助與著名商標。

然而，若無法將這些分散於各署局的異質資料轉化為可程式化、可跨庫關聯的結構化知識底座，政策分析師、研究人員與 AI 代理程式就只能停留在「人工下載 CSV、手動拼貼 Excel」的原始階段。

---

## 1.2 台灣經濟部開放資料的五大現實痛點

1. **異質檔案格式與髒資料並存**：
   商業與工廠登記為 CSV、標準檢驗局與正字標記為多層巢狀 XML（如 `e20_cns_mark_certs.xml`）、青創案例為 JSON，且部分政府 CSV 夾雜中文副表頭與「總計」彙總列，傳統單一腳本極易在解析階段崩潰。
2. **時間格式與全形字元混雜**：
   同一專案內的時間欄位橫跨 7 碼民國年（`1140121`）、6 碼西元年月（`200701`）、3 碼純數字民國年（`105`）與文字年份（`106年以前`）；地址與公司名稱則常出現全形數字、「台/臺」異體字與多餘空白，導致 `JOIN` 與 `GROUP BY` 嚴重失真。
3. **空白數值與 `NULL` 語意失真**：
   商工登記中的「實收資本額」或「在境內營運資金」常以空白 `" "` 或 `"-"` 表示未揭露。若清洗時草率轉為 `0.0`，將嚴重扭曲平均資本額統計與風險評估模型。
4. **跨署局資料孤島**：
   同一家企業（如統一編號 `22067948`）可能同時擁有 `e10` 公司登記、`e20` 工廠登記（`T0800040`）、`e50` SBIR 研發補助（`500,000` 元）與 `e60` 著名商標或貿易補助，但各資料集分散於不同平台，無法即時穿透關聯。
5. **跨部會聯防斷裂**：
   農地違章工廠需比對農業部農地資料 (`GOV-A19`)、產業聚落與淹水防災需對接內政部國土空間 (`GOV-A13`)、上市櫃治理需串接金管會 (`GOV-A21`)、生技補助需追蹤衛福部藥證 (`GOV-A18`)。

---

## 1.3 `tw-moea-db` (`GOV-A09`) 的使命與三大工程原則

為徹底解決上述痛點，`tw-moea-db` 確立了以下三大不可妥協的工程原則：

1. **ETL-Only UDF，查詢零 UDF**：
   所有決定性清洗邏輯（`ROC_TO_ISO`、`PARSE_NUM`、`CLEAN_STR`、`EXTRACT_COUNTY`、`RISK_BADGE`）皆僅於 ETL 入庫階段執行並實體化至資料表欄位。所有對外查詢檢視（`v_e10_*` 至 `v_e60_*`）皆為 **100% 純 SQL View**，確保 SQLite B-Tree 索引完整命中。
2. **增量同步與零靜默退回 (Zero Silent Fallback)**：
   透過 `scripts/moea_data_sync.py` 檢查遠端 `ETag / Last-Modified / SHA-256`，僅針對有異動之資料集執行補充式入庫。系統內任何 Fallback 退回路徑（如中文 FTS5 `MATCH` 無結果退回 `LIKE`、XML/JSON 解析略過）皆強制輸出 `WARNING` 告警至 `stderr`。
3. **原生獨立與跨部會聯防**：
   作為開源公開子專案，所有執行指令 100% 使用原生 `scripts/moea_cli.py` 與 `scripts/moea_scope.py`，並透過 `tw-gov-db/domain_map_config.json` 註冊全部 15 個子命令，與 `GOV-300` 及五大部會形成全政府開放資料聯防網：

```mermaid
flowchart LR
    GOV300["🏛️ GOV-300 (tw-gov-db)<br/>統一編號與地址樞紐"] <-->|"resolve-tax-id"| MOEA["🏭 GOV-A09 (tw-moea-db)<br/>經濟部產業與水利智庫"]
    MOEA <-->|"e20 工廠 / e40 水情"| AGRO["🌾 GOV-A19 (tw-agro-db)<br/>農業部農地與作物"]
    MOEA <-->|"e10 聚落 / e40 災防"| MOI["🗺️ GOV-A13 (tw-moi-db)<br/>內政部國土與人口"]
    MOEA <-->|"e10 統編 / e50 補助"| FSC["💰 GOV-A21 (tw-fsc-db)<br/>金管會金融監理"]
    MOEA <-->|"e50 生技研發"| MED["🏥 GOV-A18 (tw-med-db)<br/>衛福部藥證與醫材"]
```


---

# 第 2 章：E00 母大腦全景架構與經濟部知識體系解構

> 🎯 **本章核心使命**：以全景視覺化架構圖（Mermaid 圖解）為核心，深入淺出地解開 `tw-moea-db` (`GOV-A09`) 是如何將散落於商業發展署、產發署、標檢局、能源署、水利署、中小及新創企業署、智慧財產局與貿易署的異質資料，透過「E00 母大腦中樞」融合成一張活生生的產業與水利知識網路。同時提供 `scripts/moea_cli.py` 與 `scripts/moea_scope.py` 的 3 分鐘上手實戰指南。

---

## 2.1 跨子模組大一統架構全景圖 (Fig 2.1)

在傳統思維下，整合多個署局的資料庫往往會陷入兩種極端：將數十張表強行合併為一張脆弱的「巨型大寬表」，或是建立多個互不往來的獨立資料庫。

`tw-moea-db` 採取**「實體資料庫集中單一 (`moea.db`)、業務命名空間隔離 (`e10_*`–`e60_*`)、母大腦居中倒排穿透 (`E00`)」**的軟體工程架構。外接硬碟正式庫目前容量為 `69.05 MB`、總計 `462,756` 筆實體紀錄，由頂層 **E00 母大腦 (Master Hub)** 居中協調六大業務支柱：

```mermaid
graph TD
    subgraph E00["🧠 E00 母大腦中樞 (Master Hub)"]
        META["📋 模組元資料 (sys_module_metadata)<br/>複合主鍵 (module_id, table_name)<br/>14 張子模組表註冊"]
        ALIAS["🏷️ 實體別名表 (e00_entity_aliases)<br/>UNIQUE (normalized_name, tax_id)"]
        FTS["⚡ 全域倒排索引 (fts_moea_global)<br/>114,627 筆秒級全文穿透"]
        V360["👁️ 企業 360° 視圖 (v_e00_enterprise_360)"]
        SYN["🔗 跨部會協同 (synergy)<br/>build_cross_ministry_payload()"]
    end

    subgraph Pillars["🏛️ 六大粗粒度業務聚合支柱"]
        E10["🏢 E10 商業登記與公司治理<br/>• 32,571 家公司 / 26,486 家商業<br/>• 資本額與登記狀態"]
        E20["🏭 E20 工廠、標準與檢驗<br/>• 7,817 家工廠 / 2,421 家綠色業者<br/>• 400 筆 BSMI/CNS XML 認證"]
        E30["⚡ E30 能源、油氣與節能<br/>• 476 筆能源統計 / 341 家業者<br/>• 77 筆節能標章與 ESCO"]
        E40["💧 E40 水利署水文與災防<br/>• 34,120 筆水利測站<br/>• 2,884 筆即時水文觀測"]
        E50["🚀 E50 中小企業與創新<br/>• 718 筆 SBIR/地方補助<br/>• 1,099 家 SBTR/社創業者"]
        E60["🌐 E60 智慧財產與國際貿易<br/>• 5,327 筆著名商標/專利師<br/>• 1,862 筆貿易展覽補助"]
    end

    E10 -->|公司商業索引| FTS
    E20 -->|工廠與認證索引| FTS
    E30 -->|能源業者索引| FTS
    E40 -->|測站空間索引| FTS
    E50 -->|獎補助索引| FTS
    E60 -->|智財貿易索引| FTS
    E10 --> V360
    E10 & E20 & E50 & E60 -->|tax_id 關聯彙整| SYN
```

---

## 2.2 E00 母大腦中樞核心資料模型

`modules/00_master_hub/schema.sql` 定義了全庫共用的四個核心物件：
1. **`sys_module_metadata`**：以 `(module_id, table_name)` 為複合主鍵，記錄各子模組資料表之 `record_count`、`data_source_state` (`REAL|SAMPLE|VIEW`)、`schema_version` 與 `last_synced_at`，供 `moea_cli.py status` 與 `moea_scope.py` 分頁 `9` 讀取。
2. **`e00_entity_aliases`**：儲存正規化企業名稱與統一編號對照（`UNIQUE(normalized_name, tax_id)`），支援跨模組別名對齊。
3. **`fts_moea_global`**：6 欄式 FTS5 虛擬表（`domain_code`, `entity_type`, `entity_id`, `primary_name`, `secondary_info`, `detail_payload`），各模組 ETL 寫入前會先清除該 `domain_code` 舊索引，確保冪等性。
4. **`v_e00_enterprise_360`**：純 SQL 檢視，提供企業統一編號、名稱、資本額與行政區之快速入口。

---

## 2.3 DGS v2.0 決定性清洗工廠與零 UDF 檢視規範

`src/core/udfs.py` 註冊了 21 個決定性 SQLite UDF，並搭配 WAL 模式與 `busy_timeout=5000`：
- **數值清洗 (`PARSE_NUM`)**：去除千分位逗號與空白；若遇 `"-"`、`"--"`、`"N/A"` 或空白字串，嚴格回傳 `None`（SQLite `NULL`），避免誤計為 `0.0`。
- **時序解析 (`ROC_TO_ISO`)**：支援 7 碼民國年（`1140121` ➔ `2025-01-21`）、6 碼西元年月（`200701` ➔ `2007-01`，避免誤判為民國 `YYMMDD`）與 3 碼民國年（`105` ➔ `2016`）。
- **風險燈號 (`RISK_BADGE`)**：依設定門檻輸出 `🟢 穩健`、`🟡 關注`、`🔴 警戒` 或 `⚪ 未知`。

---

## 2.4 CGS v2.6 Pipeline-Native 管線契約與鍵值萃取

`scripts/moea_cli.py` 實作 CGS v2.6 規範，支援 `-j/--json`、`--stream` (NDJSON)、`-q/--quiet`、`-n/--limit`：
- **多型 Pipe 鍵值萃取**：`e00` (`search`) 與 `e10`–`e60` 均透過 `resolve_pipe_inputs()` 接收 `stdin`（純文字、JSON 陣列或 NDJSON），並依序自動抽取 `tax_id ➔ entity_name ➔ primary_name ➔ entity_id` 作為下游查詢鍵值，支援 6 段以上連續 `moea_cli.py` 管線串接。

---

## 2.5 `moea_cli.py` 與 `moea_scope.py` 3 分鐘上手實戰指南

```bash
# 1. 檢視全庫狀態、檔案大小與 17 張實體表筆數明細
python scripts/moea_cli.py status

# 2. 跨模組一行組合查詢：工廠登記 -> SBIR 研發補助
python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j

# 3. 輸出企業跨部會協同標準 Payload (供 GOV-300 / A13 / A18 / A19 / A21 串接)
python scripts/moea_cli.py synergy 22067948

# 4. 開啟 8-Tab 終端互動瞄準鏡 (支援 0-6 業務分頁與 9 系統總覽)
python scripts/moea_scope.py --tab 9 --snapshot
```


---

# 第 3.0 章：母大腦中樞 (`e00`) — 全域索引與跨部會協同樞紐

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，說明 `e00` (`00_master_hub`) 如何作為經濟部智庫的指揮中樞，協助使用者在 1 秒內盤點全庫水位、跨署局搜尋線索，並一鍵彙整單一企業的跨模組與跨部會全景。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：商業登記、工廠名錄、研發補助與商標專利分散在不同署局，使用者常面臨「見樹不見林」、「不知道資料是否最新」與「只記得部分關鍵字卻不知從何查起」的困境。
- **影響**：透過 `e00` 母大腦，原本需要開啟多個網頁、手動比對數十分鐘的企業調查工作，現在只需一行指令即可在 1 秒內完成穿透。

## 2. 官方開放資料源與權責署局 (Data Sources)
- **權責單位**：經濟部本部整合中樞（彙流 `e10`–`e60` 共 56 個開放資料集，本身為聚合索引層，無獨立原始 `dataset_id`）。
- **規格與測試來源**：[00_SPECIFICATION.md](../modules/00_master_hub/00_SPECIFICATION.md)、[00_ADVANCED_SPEC.md](../modules/00_master_hub/00_ADVANCED_SPEC.md)。

## 3. 跨模組對接拓樸與資料流向 (Fig 3.0)
```mermaid
flowchart LR
    E10["e10 公司商業"] & E20["e20 工廠檢驗"] & E30["e30 能源"] & E40["e40 水利"] & E50["e50 補助"] & E60["e60 智財貿易"] -->|"ETL 寫入索引"| FTS["fts_moea_global (114,627 筆)"]
    FTS -->|"search / Pipe"| CLI["scripts/moea_cli.py"]
    E10 & E20 & E50 & E60 -->|"tax_id 彙整"| SYN["synergy Payload"]
    SYN <-->|"resolve-tax-id"| GOV["GOV-300 / A13 / A18 / A19 / A21"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E00_ARCH["🧠 E00 內部元件架構"]
        META["sys_module_metadata"]
        ALIAS["e00_entity_aliases"]
        FTS["fts_moea_global (FTS5)"]
        V360["v_e00_enterprise_360"]
        CMD["commands_00.py / e00_handlers.py"]
    end
    META & ALIAS & FTS & V360 --> CMD
```
- `sys_module_metadata`：複合主鍵 `(module_id, table_name)`，記錄各表筆數、`data_source_state` 與 `last_synced_at`。
- `e00_entity_aliases`：`UNIQUE (normalized_name, tax_id)`，維護企業正規化名稱對照。
- `fts_moea_global`：6 欄式 FTS5 全文倒排索引虛擬表。
- `v_e00_enterprise_360`：純 SQL 零 UDF 企業 360° 檢視。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **FTS5 安全退回機制**：`handle_e00_search()` 先執行 FTS5 `MATCH`；若因 SQLite `unicode61` 對無空白中文詞無命中，則強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr` 並安全退回 `LIKE` 查詢。
- **跨部會彙整 (`build_cross_ministry_payload`)**：以 `tax_id` 一次穿透 `e10`、`e20`、`e50`、`e60`，輸出標準 JSON Payload。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)

- **情境 1（維運人員：開工盤點全庫健康與水位）**：想知道目前資料庫檔案大小、各表有幾筆資料、最近何時同步，執行後即可看到 17 張實體表與 14 筆模組狀態明細：
  ```bash
  python scripts/moea_cli.py status
  ```
- **情境 2（分析師：模糊關鍵字全庫撈線索並接進下游）**：只記得「旅博」兩字，想先全庫搜尋再直接查出完整公司登記：
  ```bash
  python scripts/moea_cli.py search 旅博 -j | python scripts/moea_cli.py e10 -j
  ```
- **情境 3（研究員：統編一鍵看穿企業跨署局足跡）**：手上有統一編號 `22067948`，想一次查出它在經濟部的工廠登記與 SBIR 補助紀錄：
  ```bash
  python scripts/moea_cli.py synergy 22067948
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`fts_moea_global` 共 `114,627` 筆、`sys_module_metadata` 共 `14` 筆。
- **自動化測試**：`modules/00_master_hub/tests/test_00_synergy.py` 通過驗證（全專案 `18 passed, 1 skipped`）。


---

# 📘 第 3 章子模組撰寫規範與通用 7 大維度架構說明 (`03_00_structure_guide.md`)

- **專案名稱**：`tw-moea-db`（台灣經濟產業與水利統合智庫）
- **行政院部會代號**：`GOV-A09`
- **受控版本**：`v0.2.1`

---

## 🎯 1. 第 3 章資料資產百科圖鑑整體定位

第 3 章（`3.0` 為 `e00` 母大腦，`3.1`–`3.6` 分別對應 `e10`–`e60`）為全書最核心的業務實戰圖鑑。每一業務子模組（`03_10_e10_commerce_db.md` 至 `03_60_e60_ip_trade_db.md`）均嚴格遵循以下 **「通用 7 大維度標準架構」**，以使用者情境、痛點、影響與實戰指令為主軸：

```mermaid
flowchart TD
    subgraph Dimension["🏛️ 全章子模組通用 7 大維度標準寫作架構"]
        D1["1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)"]
        D2["2. 官方開放資料源與權責署局 (Data Sources & Samples)"]
        D3["3. 跨模組對接拓樸與資料流向 (Fig 3.x Mermaid 串接圖)"]
        D4["4. 核心資料表與純 SQL View 模型 (Tables & Views)"]
        D5["5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)"]
        D6["6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)"]
        D7["7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)"]
    end
    D1 --> D2 --> D3 --> D4 --> D5 --> D6 --> D7
```

---

## 📐 2. 通用 7 大維度寫作規範
1. **業務情境與解決的痛點**：說明該模組為產業分析師、政策人員或開發者解決了什麼實務盲點與影響。
2. **官方開放資料源與權責署局**：必須明確列出所使用的開放資料集 ID (`dataset_id`)、權責署局與 `data/samples/` 範例檔案連結。
3. **跨模組對接拓樸**：以 Mermaid 圖呈現與 `e00` 及其他模組/部會的串接關係。
4. **核心資料表與純 SQL View**：列出實體表與零 UDF 檢視。
5. **領域清洗與指標邏輯**：說明入庫階段的 `ROC_TO_ISO` / `PARSE_NUM` 等清洗規則。
6. **使用者實戰情境與 CLI 操作範例**：針對該模組列舉 2–3 個具體使用者情境（誰、想解決什麼問題、實際下什麼指令與 Pipe 串接、看到什麼結果）。
7. **正式庫實測筆數與驗證證明**：附上外接硬碟正式庫實際筆數與 `pytest` 通過證明。


---

# 第 3.1 章：商業登記與公司治理 (`e10`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合商業發展署的公司登記與商業登記資料，解決空白資本額誤判與民國年設立日期混亂的痛點，並提供區域高資本企業篩選與跨模組追蹤實戰。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：台灣企業分為「公司登記」與「商業（行號）登記」，欄位格式不同；且商工資料中「實收資本額」常以空白 `" "` 標記未揭露，若清洗時轉為 `0`，會嚴重扭曲區域投資與資本額統計。
- **影響**：透過 `e10` 統一為 `v_e10_entity_summary` 並嚴格保留 `NULL` 語意，分析師可在數秒內精準篩選出特定縣市的高資本額企業，並直接往下追蹤其設廠與補助紀錄。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部商業發展署。
- **規格與測試來源**：[E10_SPECIFICATION.md](../modules/e10_commerce/E10_SPECIFICATION.md)、[E10_ADVANCED_SPEC.md](../modules/e10_commerce/E10_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **本機範例資料**：
  - `145483`：(東台灣排除六都)公司登記資料-G運輸、倉儲及通信業（[e10_company_east_g_sample.csv](../data/samples/e10_company_east_g_sample.csv)）
  - `132186`：(中台灣排除六都)公司登記資料-D水電燃氣業（[e10_company_mid_d_sample.csv](../data/samples/e10_company_mid_d_sample.csv)）
  - `145491`：(中台灣排除六都)公司登記資料-E營造及工程業（[e10_company_mid_e_sample.csv](../data/samples/e10_company_mid_e_sample.csv)）
  - 商業登記範例：[e10_biz_taichung_j_sample.csv](../data/samples/e10_biz_taichung_j_sample.csv)、[e10_biz_tainan_a_sample.csv](../data/samples/e10_biz_tainan_a_sample.csv)

## 3. 跨模組對接拓樸與資料流向 (Fig 3.1)
```mermaid
flowchart LR
    RAW["公司/商業登記 CSV"] -->|"etl.py (PARSE_NUM / ROC_TO_ISO)"| E10[("e10_companies (32,571)\ne10_businesses (26,486)")]
    E10 --> V10["v_e10_entity_summary"]
    E10 -->|"fts_moea_global"| E00["e00 母大腦"]
    V10 -->|"tax_id Pipe"| E50["e50 研發補助 / GOV-A21 金管會"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E10_ARCH["🏢 E10 內部元件架構"]
        C["e10_companies"] --> V["v_e10_entity_summary"]
        B["e10_businesses"] --> V
        V --> CLI["moea_cli.py e10 (--county / --min-capital)"]
    end
```
- `e10_companies`：主鍵 `tax_id`，包含 `company_name`、`county`、`town`、`capital_amount`、`paid_in_capital`、`setup_date`、`company_status`、`stock_code`。
- `e10_businesses`：主鍵 `tax_id`，包含 `business_name`、`county`、`town`、`paid_in_capital`、`setup_date`。
- `v_e10_entity_summary`：整合公司與商業登記之 **100% 純 SQL View**，統一輸出 `entity_kind` (`COMPANY|BUSINESS`) 與 `capital_ntd`。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **`PARSE_NUM`**：將 `" "` 或 `"-"` 嚴格轉為 SQLite `NULL`，確保高資本額篩選 (`--min-capital`) 不受污染。
- **`ROC_TO_ISO`**：將 7 碼民國年設立日期（如 `1140121`）轉為 ISO-8601（`2025-01-21`）。
- **`EXTRACT_COUNTY` / `EXTRACT_TOWN`**：於入庫階段自動正規化「台/臺」並拆解縣市與鄉鎮市區。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（區域招商分析師：篩選特定縣市高資本額企業）**：想找出臺東縣資本額 500 萬元以上的公司：
  ```bash
  python scripts/moea_cli.py e10 --county 臺東縣 --min-capital 5000000 -j -n 5
  ```
- **情境 2（產業研究員：從企業名單串接研發補助）**：把篩選出的臺中市企業直接透過 Pipe 丟給 `e50` 查詢補助：
  ```bash
  python scripts/moea_cli.py e10 --county 臺中市 --min-capital 5000000 -j -n 20 | python scripts/moea_cli.py e50 -j
  ```
- **情境 3（資料檢視者：在 Scope TUI 瀏覽商業分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 1
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e10_companies` 共 `32,571` 筆、`e10_businesses` 共 `26,486` 筆。
- **自動化測試**：`modules/e10_commerce/tests/test_e10.py` 通過關鍵欄位解析與 ETL 重複執行冪等性驗證（PASS）。


---

# 第 3.2 章：工廠、標準與檢驗 (`e20`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何將產發署的臨時工廠、觀光工廠、砂石場、綠色成長廠商與標準檢驗局的 BSMI/CNS XML 認證整合為單一知識體系，並展示如何透過統一編號串接研發補助與跨部會農地聯防。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：工廠資料分散於臨時工廠、觀光工廠、砂石碎解洗選場等不同清單，且標準檢驗局的正字標記與驗證資料多為巢狀 XML，難以與公司統編或綠色產品供應鏈交叉比對。
- **影響**：透過 `e20` 統一收斂為 `e20_factories`、`e20_green_vendors` 與 `e20_bsmi_cns_certs`，產業分析師可即時按縣市與工廠類別篩選，並一鍵串接 `e50` 查出該工廠是否獲得政府研發補助。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部產業發展署、標準檢驗局、地質調查及礦業管理中心。
- **規格與測試來源**：[E20_SPECIFICATION.md](../modules/e20_factory_std/E20_SPECIFICATION.md)、[E20_ADVANCED_SPEC.md](../modules/e20_factory_std/E20_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `45429`：各縣市臨時工廠名錄（[e20_temp_factory_sample.csv](../data/samples/e20_temp_factory_sample.csv)）
  - `36507`：冷凍空調業廠商資料（[e20_hvac_vendors_sample.csv](../data/samples/e20_hvac_vendors_sample.csv)）
  - `6848`：觀光工廠名錄（[e20_tourism_factories_sample.csv](../data/samples/e20_tourism_factories_sample.csv)）
  - `96323`：正字標記證書資料集（[e20_cns_mark_certs_sample.xml](../data/samples/e20_cns_mark_certs_sample.xml)）

## 3. 跨模組對接拓樸與資料流向 (Fig 3.2)
```mermaid
flowchart LR
    CSV["工廠 / 綠色 / 空調 CSV"] & XML["BSMI / CNS XML"] -->|"etl.py (ET.parse + UDF)"| E20[("e20_factories (7,817)\ne20_green_vendors (2,421)\ne20_bsmi_cns_certs (400)")]
    E20 --> V20["v_e20_factory_summary"]
    E20 -->|"fts_moea_global"| E00["e00 母大腦"]
    V20 -->|"tax_id Pipe"| E50["e50 SBIR 補助 / GOV-A19 農地聯防"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E20_ARCH["🏭 E20 內部元件架構"]
        F["e20_factories"] --> V["v_e20_factory_summary"]
        G["e20_green_vendors"] --> V
        CERT["e20_bsmi_cns_certs"]
        V --> CLI["moea_cli.py e20 (--county / --type)"]
    end
```
- `e20_factories`：主鍵 `factory_id`，區分 `TEMP_FACTORY`、`TOURISM_FACTORY`、`GRAVEL_PLANT`。
- `e20_green_vendors`：主鍵 `record_id`，涵蓋 `GREEN_PRODUCT`、`GREEN_TECH`、`HVAC_VENDOR`。
- `e20_bsmi_cns_certs`：主鍵 `cert_id`，儲存 BSMI/CNS XML 認證紀錄。
- `v_e20_factory_summary`：整合工廠與綠色/空調廠商之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **XML 容錯與告警**：使用 `xml.etree.ElementTree` 解析 BSMI/CNS XML，若遇格式異常強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr`。
- **縣市與日期正規化**：於入庫階段呼叫 `EXTRACT_COUNTY`、`EXTRACT_TOWN` 與 `ROC_TO_ISO`。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（地方稽查人員：依縣市與類別盤點工廠）**：找出新北市的砂石碎解洗選場：
  ```bash
  python scripts/moea_cli.py e20 --county 新北市 --type GRAVEL_PLANT -j -n 5
  ```
- **情境 2（產業分析師：從工廠登記透過統編追查 SBIR 研發補助）**：
  ```bash
  python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽工廠分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 2
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e20_factories` 共 `7,817` 筆、`e20_green_vendors` 共 `2,421` 筆、`e20_bsmi_cns_certs` 共 `400` 筆。
- **自動化測試**：`modules/e20_factory_std/tests/test_e20.py` 通過驗證（PASS）。


---

# 第 3.3 章：能源、油氣與節能 (`e30`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合能源署的原油與天然氣月年報、ESCO 節能服務業者、燃料批發與 LPG 通路、以及節能標章產品，為能源轉型與綠色供應鏈提供可程式化查詢底座。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：能源統計（如 6 碼西元年月 `200701`）常被誤判為民國年；ESCO 節能廠商、LPG 分裝/經銷商與節能標章產品分散於不同清單，難以按縣市或能源領域統一盤點。
- **影響**：透過 `e30` 將統計時序、能源業者與節能標章收斂為單一模型，企業 ESG 顧問可快速媒合在地 ESCO 廠商，能源分析師亦可即時檢索長期油氣供需。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部能源署。
- **規格與手冊**：[E30_SPECIFICATION.md](../modules/e30_energy/E30_SPECIFICATION.md)、[E30_ADVANCED_SPEC.md](../modules/e30_energy/E30_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `22239`：ESCO 廠商服務能量資料庫（[e30_esco_vendors_sample.csv](../data/samples/e30_esco_vendors_sample.csv)）
  - `85745`：汽柴油批發業者名單（[e30_fuel_wholesalers_sample.csv](../data/samples/e30_fuel_wholesalers_sample.csv)）
  - `160058`：天然氣供給與消費月資料（[e30_gas_monthly_sample.csv](../data/samples/e30_gas_monthly_sample.csv)）

## 3. 跨模組對接拓樸與資料流向 (Fig 3.3)
```mermaid
flowchart LR
    RAW["能源統計 / ESCO / LPG / 節能標章 CSV"] -->|"etl.py (ROC_TO_ISO / PARSE_NUM)"| E30[("e30_energy_stats (476)\ne30_energy_vendors (341)\ne30_energy_labels (77)")]
    E30 --> V30["v_e30_energy_overview"]
    E30 -->|"fts_moea_global"| E00["e00 母大腦"]
    V30 -->|"ESG 減碳媒合"| GOV["GOV-A21 金管會永續金融"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E30_ARCH["⚡ E30 內部元件架構"]
        S["e30_energy_stats"]
        VEN["e30_energy_vendors"] --> V["v_e30_energy_overview"]
        LBL["e30_energy_labels"] --> V
        V --> CLI["moea_cli.py e30 (--county / --type)"]
    end
```
- `e30_energy_stats`：儲存 `CRUDE_IMPORT`、`GAS_MONTHLY`、`GAS_YEARLY` 能源統計與 `payload_json`。
- `e30_energy_vendors`：涵蓋 `ESCO`、`FUEL_WHOLESALER`、`LPG_BOTTLING`、`LPG_DEALER`。
- `e30_energy_labels`：儲存節能標章產品型號、品牌與 `annual_kwh`。
- `v_e30_energy_overview`：整合業者與節能標章之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **6 碼西元年月精準解析 (`ROC_TO_ISO`)**：優先辨識 `200701` 為 `2007-01`，避免誤判為民國 `1931-07-01`。
- **數值與縣市正規化**：`PARSE_NUM` 清洗年耗電量，`EXTRACT_COUNTY` 統一業者縣市。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（企業 ESG 顧問：媒合在地 ESCO 節能廠商）**：找出臺中市的 ESCO 節能服務業者：
  ```bash
  python scripts/moea_cli.py e30 --county 臺中市 --type ESCO -j -n 5
  ```
- **情境 2（產品採購人員：查詢高效率節能標章產品）**：
  ```bash
  python scripts/moea_cli.py e30 --type ENERGY_LABEL -j -n 5
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽能源分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 3
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e30_energy_stats` 共 `476` 筆、`e30_energy_vendors` 共 `341` 筆、`e30_energy_labels` 共 `77` 筆。
- **自動化測試**：`modules/e30_energy/tests/test_e30.py` 通過驗證（PASS）。


---

# 第 3.4 章：水利署水文、水庫與災防 (`e40`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合水利署的水庫營運、河川水位/流量、雨量站、地下水觀測井與 IoW 即時淹水感測資料，支撐即時防汛監測與跨部會國土災防聯動。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：水利署測站與即時觀測資料多達數十個資料集，欄位命名各異（如 `測站名稱` / `StationName` / `水庫名稱`），傳統查詢難以同時盤點流域測站與即時水情。
- **影響**：透過 `e40` 將 3.4 萬筆以上空間測站與即時觀測收斂為 `e40_water_stations` 與 `e40_water_observations`，防災人員可按縣市與流域秒級調閱測站，並對接內政部 (`GOV-A13`) 與農業部 (`GOV-A19`)。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部水利署。
- **規格與手冊**：[E40_SPECIFICATION.md](../modules/e40_water/E40_SPECIFICATION.md)、[E40_ADVANCED_SPEC.md](../modules/e40_water/E40_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `41568`：水庫每日營運狀況（[e40_reservoir_daily_sample.csv](../data/samples/e40_reservoir_daily_sample.csv)）
  - `142980`：IoW 淹水深度最新資料（[e40_iow_flood_depth_sample.csv](../data/samples/e40_iow_flood_depth_sample.csv)）
  - `32729`：水利署所屬雨量站基本資料（[e40_rain_stations_sample.csv](../data/samples/e40_rain_stations_sample.csv)）

## 3. 跨模組對接拓樸與資料流向 (Fig 3.4)
```mermaid
flowchart LR
    RAW["水庫 / 河川 / 雨量 / IoW 淹水 CSV"] -->|"etl.py"| E40[("e40_water_stations (34,120)\ne40_water_observations (2,884)")]
    E40 --> V40["v_e40_water_summary"]
    E40 -->|"fts_moea_global"| E00["e00 母大腦"]
    V40 -->|"流域/縣市對位"| GOV["GOV-A13 內政部 / GOV-A19 農業部"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E40_ARCH["💧 E40 內部元件架構"]
        ST["e40_water_stations"] --> V["v_e40_water_summary"]
        OBS["e40_water_observations"]
        V --> CLI["moea_cli.py e40 (--county / --basin)"]
    end
```
- `e40_water_stations`：主鍵 `station_id`，儲存測站名稱、類型、流域 (`basin_name`)、縣市與經緯度 (`lat`, `lon`)。
- `e40_water_observations`：主鍵 `obs_id`，儲存水庫蓄水率、即時水位、淹水深度與 `payload_json`。
- `v_e40_water_summary`：測站空間總覽 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **多欄位自動對齊**：ETL 自動識別各資料集之站名、縣市、流域與經緯度欄位，並透過 `PARSE_NUM` 與 `ROC_TO_ISO` 完成數值與觀測時間標準化。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（防災承辦：盤點特定縣市水利測站）**：查詢新北市的水利與災防測站：
  ```bash
  python scripts/moea_cli.py e40 --county 新北市 -j -n 10
  ```
- **情境 2（水資源研究員：依流域名稱篩選測站）**：
  ```bash
  python scripts/moea_cli.py e40 --basin 淡水河 -j -n 10
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽水利分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 4
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e40_water_stations` 共 `34,120` 筆、`e40_water_observations` 共 `2,884` 筆。
- **自動化測試**：`modules/e40_water/tests/test_e40.py` 通過關鍵欄位與 ETL 冪等性驗證（PASS）。


---

# 第 3.5 章：中小企業、創新與獎補助 (`e50`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合中小及新創企業署的 SBIR 研發補助、地方產業輔導計畫、SBTR 績優廠商與社會創新組織，打造企業創新能量與補助追蹤底座。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：SBIR 補助名單、地方產業計畫、SBTR 廠商與社會創新組織分散於不同 CSV 與 JSON 檔案，難以按補助金額門檻篩選，也無法直接與工廠登記或衛福部藥證串接。
- **影響**：透過 `e50` 統一彙整為 `e50_sme_grants` 與 `e50_sme_vendors`，政策分析師可一鍵篩選出高額研發補助企業，並透過 Pipe 串接 `GOV-300` 與 `GOV-A18`/`GOV-A21`。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部中小及新創企業署。
- **規格與手冊**：[E50_SPECIFICATION.md](../modules/e50_sme/E50_SPECIFICATION.md)、[E50_ADVANCED_SPEC.md](../modules/e50_sme/E50_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `26131`：小型企業創新研發計畫 (SBIR) 核定補助名單（[e50_sbir_grants_sample.csv](../data/samples/e50_sbir_grants_sample.csv)）
  - `168969`：社會創新平台-社會創新組織登錄資料（[e50_social_innovation_sample.csv](../data/samples/e50_social_innovation_sample.csv)）
  - 地方產業與 SBTR：[e50_local_industry_grants_sample.csv](../data/samples/e50_local_industry_grants_sample.csv)、[e50_sbtr_vendors_sample.csv](../data/samples/e50_sbtr_vendors_sample.csv)

## 3. 跨模組對接拓樸與資料流向 (Fig 3.5)
```mermaid
flowchart LR
    RAW["SBIR / 地方產業 / SBTR / 社創 CSV & JSON"] -->|"etl.py"| E50[("e50_sme_grants (718)\ne50_sme_vendors (1,099)")]
    E50 --> V50["v_e50_sme_summary"]
    E50 -->|"fts_moea_global"| E00["e00 母大腦"]
    V50 -->|"tax_id Pipe"| GOV["GOV-A18 衛福部 / GOV-A21 金管會"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E50_ARCH["🚀 E50 內部元件架構"]
        GR["e50_sme_grants"] --> V["v_e50_sme_summary"]
        VN["e50_sme_vendors"] --> V
        V --> CLI["moea_cli.py e50 (--county / --min-amount)"]
    end
```
- `e50_sme_grants`：主鍵 `grant_id`，儲存計畫名稱、受補助對象、`tax_id`、縣市、核准日期與 `amount_ntd`。
- `e50_sme_vendors`：主鍵 `vendor_id`，涵蓋 `SBTR`、`SOCIAL_INNOVATION`、`YOUTH_STARTUP`。
- `v_e50_sme_summary`：整合獎補助與創新業者之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **JSON 容錯與告警**：解析青創個案 JSON 時，若遇格式異常強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr`。
- **金額與日期標準化**：`PARSE_NUM` 清洗補助金額，`ROC_TO_ISO` 統一核准日期。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（政策分析師：篩選高額 SBIR 研發補助案）**：找出補助金額 50 萬元以上的案件：
  ```bash
  python scripts/moea_cli.py e50 --min-amount 500000 -j -n 5
  ```
- **情境 2（跨部會研究員：將高額補助統編導出給 GOV-300 聯查）**：
  ```bash
  TID=$(python scripts/moea_cli.py e50 --min-amount 500000 -j -n 1 | jq -r '.[0].tax_id')
  python ../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id "$TID" -j
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽中小企分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 5
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e50_sme_grants` 共 `718` 筆、`e50_sme_vendors` 共 `1,099` 筆。
- **自動化測試**：`modules/e50_sme/tests/test_e50.py` 通過驗證（PASS）。


---

# 第 3.6 章：智慧財產權與國際貿易 (`e60`)

> 🎯 **本章核心使命**：依循「通用 7 大維度標準寫作架構」，解析 `tw-moea-db` 如何整合智慧財產局的著名商標、專利師與發明審查統計，以及國際貿易署的公協會與國際展覽補助，完整呈現台灣企業的智財佈局與外銷拓銷足跡。

---

## 1. 業務情境與解決的痛點 (Domain Purpose & Pain Points)
- **痛點**：企業的智慧財產權（商標、專利師）與國際貿易署的拓銷補助分屬不同署局，難以追蹤「獲得研發補助的企業，是否同步佈局著名商標或參與國際展覽」。
- **影響**：透過 `e60` 將智財紀錄與貿易補助統一納入 `v_e60_ip_trade_summary`，智財顧問與貿易分析師可按類別與金額快速檢索，並與 `e10`、`e50` 形成完整企業創新鏈。

## 2. 官方開放資料源與權責署局 (Data Sources & Samples)
- **權責署局**：經濟部智慧財產局、國際貿易署。
- **規格與手冊**：[E60_SPECIFICATION.md](../modules/e60_ip_trade/E60_SPECIFICATION.md)、[E60_ADVANCED_SPEC.md](../modules/e60_ip_trade/E60_ADVANCED_SPEC.md)、[moea_cli.md](../scripts/manuals/moea_cli.md)
- **開放資料集 ID (`dataset_id`)**：
  - `59712`：近 5 年著名商標名錄及案件彙編（[e60_famous_trademarks_sample.csv](../data/samples/e60_famous_trademarks_sample.csv)）
  - `145925`：貿易署捐助公協會辦理協助國內服務業業者參與國際經貿事務計畫（[e60_trade_assoc_grants_sample.csv](../data/samples/e60_trade_assoc_grants_sample.csv)）
  - 專利師與展覽補助：[e60_patent_agents_sample.csv](../data/samples/e60_patent_agents_sample.csv)、[e60_trade_mice_grants_sample.csv](../data/samples/e60_trade_mice_grants_sample.csv)

## 3. 跨模組對接拓樸與資料流向 (Fig 3.6)
```mermaid
flowchart LR
    RAW["著名商標 / 專利師 / 貿易補助 CSV"] -->|"etl.py"| E60[("e60_ip_records (5,327)\ne60_trade_grants (1,862)")]
    E60 --> V60["v_e60_ip_trade_summary"]
    E60 -->|"fts_moea_global"| E00["e00 母大腦"]
    V60 -->|"synergy tax_id"| E50["e50 研發補助 / e10 公司治理"]
```

## 4. 核心資料表與純 SQL View 模型 (Tables & Views)

```mermaid
flowchart TD
    subgraph E60_ARCH["🌐 E60 內部元件架構"]
        IP["e60_ip_records"] --> V["v_e60_ip_trade_summary"]
        TR["e60_trade_grants"] --> V
        V --> CLI["moea_cli.py e60 (--type / --min-amount)"]
    end
```
- `e60_ip_records`：主鍵 `record_id`，區分 `FAMOUS_TRADEMARK`、`PATENT_AGENT`、`INVENTION_EXAM`。
- `e60_trade_grants`：主鍵 `grant_id`，區分 `TRADE_ASSOC`、`TRADE_MICE` 與 `amount_ntd`。
- `v_e60_ip_trade_summary`：整合智財與貿易補助之 **100% 純 SQL View**。

## 5. 領域清洗與指標邏輯 (ETL-Only UDF & Rules)
- **輔助金額與日期標準化**：`PARSE_NUM` 清洗貿易補助金額，`ROC_TO_ISO` 統一註冊與核准日期。

## 6. 使用者實戰情境與 CLI 操作範例 (User Scenarios & Examples)
- **情境 1（品牌與智財顧問：檢索著名商標名錄）**：
  ```bash
  python scripts/moea_cli.py e60 --type FAMOUS_TRADEMARK -j -n 5
  ```
- **情境 2（外銷輔導人員：篩選高額貿易展覽補助）**：
  ```bash
  python scripts/moea_cli.py e60 --type TRADE_MICE --min-amount 100000 -j -n 5
  ```
- **情境 3（維運人員：在 Scope TUI 瀏覽智財貿分頁）**：
  ```bash
  python scripts/moea_scope.py --tab 6
  ```

## 7. 正式庫實測筆數與驗證證明 (Empirical Proof & PASS)
- **外接硬碟正式庫實測**：`e60_ip_records` 共 `5,327` 筆、`e60_trade_grants` 共 `1,862` 筆。
- **自動化測試**：`modules/e60_ip_trade/tests/test_e60.py` 通過驗證（PASS）。


---

# 第 4 章：跨部會協同實戰劇本 (`GOV-300` / `A13` / `A18` / `A19` / `A21`)

> 🎯 **本章核心使命**：站在政策分析師、地方稽查人員、防災承辦與研究員的實務角度，透過四個跨部會與多段 Pipe 實戰劇本，展示如何將 `tw-moea-db` (`GOV-A09`) 的產業與水利資料，與農業部、內政部、金管會、衛福部及 `GOV-300` 母大腦串接，解決真實世界的複合型問題。

```mermaid
flowchart LR
    subgraph P1["劇本一：農地工廠聯防"]
        A09_E20["GOV-A09 e20 工廠"] --> A19["GOV-A19 align-farmland"] --> A13["GOV-A13 profile/radar"]
    end
    subgraph P2["劇本二：上市櫃與補助"]
        A09_E50["GOV-A09 e50 補助"] --> G300_2["GOV-300 resolve-tax-id"] --> A21["GOV-A21 companies/align"]
    end
    subgraph P3["劇本三：生技取證追蹤"]
        A09_SYN["GOV-A09 synergy"] --> G300_3["GOV-300 resolve-tax-id"] --> A18["GOV-A18 search 藥證"]
    end
```

---

## 4.1 劇本一：農地工廠與區域人口聯防 (`GOV-A09` × `GOV-A13` × `GOV-A19`)
- **使用角色**：地方產業稽查與國土規劃承辦
- **解決痛點**：單靠經濟部工廠名錄無法判斷工廠是否坐落於農地，也無法得知周邊人口密度與防災風險。
- **三部會協作步驟**：
  ```bash
  # 1. GOV-A09: 取得特定縣市臨時工廠清單與地址
  python scripts/moea_cli.py e20 --county 南投縣 --type TEMP_FACTORY -j -n 10
  # 2. GOV-A19 (tw-agro-db): 透過 align-farmland 比對是否位於農地範圍
  # 3. GOV-A13 (tw-moi-db): 透過 profile 與 radar 查詢該鄉鎮人口密度與國土雷達風險
  ```

---

## 4.2 劇本二：上市櫃治理與研發補助全景 (`GOV-A09` × `GOV-A21` × `GOV-300`)
- **使用角色**：金融風控與產業投資分析師
- **解決痛點**：評估一家企業的研發實力與公司治理風險時，需要同時看到經濟部的補助實績與金管會的公開發行/裁罰紀錄。
- **三部會協作步驟**：
  ```bash
  # 1. GOV-A09: 導出高額研發補助企業統編 (如 12724944)
  TID=$(python scripts/moea_cli.py e50 --min-amount 500000 -j -n 1 | jq -r '.[0].tax_id')
  # 2. GOV-300: 全政府統編跨庫聯查
  python ../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id "$TID" -j
  # 3. GOV-A21 (tw-fsc-db): 透過 companies / align 檢查上市櫃財報與監理紀錄
  ```

---

## 4.3 劇本三：生技研發取證追蹤 (`GOV-A09` × `GOV-A18` × `GOV-300`)
- **使用角色**：生技產業研究員
- **解決痛點**：追蹤獲得經濟部 SBIR 生技補助的廠商，是否成功取得衛福部藥證或醫材許可證。
- **三部會協作步驟**：
  ```bash
  # 1. GOV-A09: 彙整企業工廠與 SBIR 研發補助全景
  python scripts/moea_cli.py synergy 22067948
  # 2. GOV-300 & GOV-A18: 透過 resolve-tax-id 路由至 meddb_cli.py search 追蹤取證進度
  python ../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id 22067948 -j
  ```

---

## 4.4 劇本四：經濟部內部六段連續 Pipe 穿透 (`e00`–`e60`)
- **使用角色**：進階資料分析師
- **實戰指令**（全程無需中介暫存檔）：
  ```bash
  python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j | python scripts/moea_cli.py search -j | python scripts/moea_cli.py e20 -j | python scripts/moea_cli.py e30 -j | python scripts/moea_cli.py e50 -j
  ```
- 詳細各部會實測結果請見 [cross_ministry_recipes.md](../scripts/manuals/cross_ministry_recipes.md)。


---

# 第 5 章：系統工程、增量同步與紅軍驗證

> 🎯 **本章核心使命**：完整記錄 `tw-moea-db` (`v0.2.1`) 在系統工程治理、智慧增量同步 (`moea_data_sync.py`)、測試隔離 (`conftest.py`)、零靜默退回機制，以及紅軍「一碰就破」實戰驗收中的所有技術細節與實測證據。

---

## 5.1 智慧增量同步架構 (`scripts/moea_data_sync.py`)

為避免每次更新都重抓數百 MB 的開放資料，`moea_data_sync.py` 實作了三階增量比對管線，確保「只有修改的部分才需要更新」：

```mermaid
flowchart LR
    START["檢查 56 個遠端來源"] --> HDR{"ETag / Last-Modified\n是否一致?"}
    HDR -->|"一致 (304)"| SKIP1["⏭️ 略過下載與入庫"]
    HDR -->|"有異動"| DL["📥 下載暫存檔"]
    DL --> SHA{"SHA-256\n是否與本地一致?"}
    SHA -->|"一致"| SKIP2["⏭️ 略過重複 ETL"]
    SHA -->|"有異動"| ETL["🚀 觸發補充式 ETL 入庫\n更新 .sync_manifest.json"]
```

- **實測成效**：對 56 個經濟部開放資料來源執行 `--check-updates` 時，40 個無異動資料集自動略過，僅 8 個有更新的水利與水情資料集觸發增量 ETL 入庫。

---

## 5.2 測試隔離與零靜默退回 (Zero Silent Fallback)

1. **沙箱與 CI 測試隔離 (`tests/conftest.py`)**：
   透過 `autouse=True` fixture 自動將 `MOEA_DB_PATH` 指向 `tmp_path/test_moea.db`，確保任何單元測試都不會觸及外部磁碟或污染正式資料庫。
2. **零靜默退回告警**：
   所有容錯與退回路徑均強制輸出 `WARNING:root:⚠️ [FALLBACK]` 至 `stderr`，包含：
   - `src/cli/handlers/e00_handlers.py`：FTS5 `MATCH` 無結果或語法例外時退回 `LIKE` 查詢。
   - `modules/e20_factory_std/etl.py`：BSMI/CNS XML 解析失敗時略過並告警。
   - `modules/e50_sme/etl.py`：青創個案 JSON 解析失敗時略過並告警。

---

## 5.3 紅軍「一碰就破」實戰驗收與修復紀錄

在 `v0.2.0`–`v0.2.1` 開發過程中，我們發動紅軍對程式碼、測試與真實指令進行「一碰就破」檢查，共抓出並修復以下實質缺口：

| 發現問題 | 根因分析 | 修復方案與驗證 |
| :--- | :--- | :--- |
| **`moea_cli.py` 殘留佔位符且未接 `e10`–`e60`** | 早期骨架僅有通用命令，無業務查詢與特色旗標 | 移至 `scripts/moea_cli.py`，接上 `e10`–`e60` 特色旗標與 `synergy` |
| **`search` 命令為 TODO 假資料** | `handle_e00_search` 未查詢 `fts_moea_global`，且中文 `MATCH` 易回傳 `[]` | 改為真實查詢並加入 `LIKE` 安全退回與 `WARNING` 告警 |
| **多段 Pipe 傳遞 JSON 物件失敗** | `resolve_pipe_inputs()` 傳回 `dict` 直接綁定 SQL 參數報錯 | 統一抽取 `tax_id ➔ entity_name ➔ primary_name ➔ entity_id` |
| **`moea_scope.py` 分頁捲動與高度異常** | `[:20]` 寫死切片且分頁 `0` JSON 折行爆高 | 改為 `cursor // 20` 動態分頁視窗與 `no_wrap=True` 單行截斷 |

---

## 5.4 自動化測試與外接硬碟正式庫實測資料

- **全專案自動化測試**：`python -m pytest tests/ modules/ -q` 通過 **18 passed, 1 skipped**（涵蓋 `e10`–`e60` 關鍵欄位解析、ETL 重複執行冪等性與 `test_00_synergy.py`）。
- **外接硬碟正式庫**：`/Volumes/D2024/data/moea-db-in/tw-moea-db/db/moea.db`（`69.05 MB`、`462,756` 筆實體紀錄），並通過 5 條 6 段連續 `moea_cli.py` Pipe 管線實測。


---

# 第 6 章：總結與未來演進藍圖

> 🎯 **本章核心使命**：總結 `tw-moea-db` (`GOV-A09` / `v0.2.1`) 從規格先行到全量實作實踐的里程碑，並擘劃 `v0.3` 至 `v1.0` 的技術演進與跨部會深化方向。

---

## 6.1 `v0.2.1` 里程碑總結
- **單一知識底座實踐**：完成 `e00` 母大腦與 `e10`–`e60` 六大業務模組（`462,756` 筆實體紀錄、`69.05 MB`），實現「ETL-Only UDF，查詢零 UDF」與「零靜默退回」。
- **管線與互動介面齊備**：`scripts/moea_cli.py`（CGS v2.6）支援特色篩選旗標、6 段以上連續 Pipe 串接與 `synergy` 跨部會 Payload；`scripts/moea_scope.py` 提供 8-Tab (`0`–`6` + `9`) 鍵盤優先互動介面。
- **全政府聯防就緒**：已於 `tw-gov-db/domain_map_config.json` 完整登錄全部 15 個子命令，與 `GOV-300`、`GOV-A19`、`GOV-A13`、`GOV-A21`、`GOV-A18` 串接貫通協同查詢。

---

## 6.2 未來演進藍圖 (`v0.3` ➔ `v1.0`)

```mermaid
flowchart LR
    V02["v0.2.1 (已上線)\ne00-e60 全量入庫 + 跨部會對接"] --> V03["v0.3.0\n二級子命令 (e11-e61)\n與 --keep-pipe-ctx"]
    V03 --> V10["v1.0.0\nGIS 空間圖層分析\n與全自動排程同步"]
```

1. **二級細粒度子命令 (`e11`–`e61`)**：依業務需求拆分獨立子表查詢命令（如 `e11` 公司登記、`e12` 商業登記），並支援 `--keep-pipe-ctx` 長鏈上下文保留。
2. **空間 GIS 與視覺化深化**：結合 `fiona` / `pyproj` 強化 `e40` 淹水潛勢圖與 `e20` 工廠座標空間交集分析。
3. **跨部會自動化聯防**：深化與 `GOV-A19` 農地、`GOV-A13` 國土雷達與 `GOV-A21` 上市櫃監理的常態化聯合稽核管線。


---

# 附錄 A：CLI 與 8-Tab Scope TUI 速查表

- **CLI 入口**：`python scripts/moea_cli.py {status|doctor|search|synergy|e10..e60}`
- **Scope TUI**：`python scripts/moea_scope.py --tab <0..6|9> [--snapshot]`
- **完整手冊**：詳見 `scripts/manuals/moea_cli.md`、`scripts/manuals/moea_scope.md` 與 `scripts/manuals/cross_ministry_recipes.md`。


---

# 附錄 B：全書 Mermaid 架構圖表清單

| 圖表編號 | 所屬章節 | 圖表主題 | 類型 |
| :--- | :--- | :--- | :--- |
| **Fig 1.1** | 第 1 章 (`01_vision_and_mission.md`) | `tw-moea-db` (`GOV-A09`) 全政府聯防拓樸圖 | `flowchart LR` |
| **Fig 2.1** | 第 2 章 (`02_architecture_and_models.md`) | `E00` 母大腦與六大業務支柱大一統架構全景圖 | `graph TD` |
| **Fig 3.0** | 第 3.0 章 (`03_00_e00_master_hub.md`) | `e00` 母大腦與各子模組 (`e10`–`e60`) 協作架構圖 | `flowchart LR` |
| **Fig 3.1** | 第 3.1 章 (`03_10_e10_commerce_db.md`) | `e10` 商業登記與公司治理資料流向與對接圖 | `flowchart LR` |
| **Fig 3.2** | 第 3.2 章 (`03_20_e20_factory_std_db.md`) | `e20` 工廠、標準與檢驗資料流向與對接圖 | `flowchart LR` |
| **Fig 3.3** | 第 3.3 章 (`03_30_e30_energy_db.md`) | `e30` 能源、油氣與節能資料流向與對接圖 | `flowchart LR` |
| **Fig 3.4** | 第 3.4 章 (`03_40_e40_water_db.md`) | `e40` 水利署水文與災防資料流向與對接圖 | `flowchart LR` |
| **Fig 3.5** | 第 3.5 章 (`03_50_e50_sme_db.md`) | `e50` 中小企業與創新補助資料流向與對接圖 | `flowchart LR` |
| **Fig 3.6** | 第 3.6 章 (`03_60_e60_ip_trade_db.md`) | `e60` 智慧財產權與國際貿易資料流向與對接圖 | `flowchart LR` |
| **Fig 4.1** | 第 4 章 (`04_stakeholder_playbooks.md`) | 跨部會三部會協作實戰劇本架構圖 | `flowchart LR` |
| **Fig 5.1** | 第 5 章 (`05_system_engineering_and_governance.md`) | `moea_data_sync.py` 三階智慧增量同步流程圖 | `flowchart LR` |
