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
