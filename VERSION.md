# 版本演進紀錄 (VERSION.md)

**當前版本**: `v0.2.4`

---

## `v0.2.4` (2026-12-17) — `e40` 河川代碼資料集匯入與中文 `trigram` FTS5 升級
- **完整水系入庫 (`ID: 22228`)**：匯入經濟部水利署「河川代碼」與中央管河川基本資料，建立 `e40_rivers` 資料表（830 條主流與各級支流、含 `river_code`、`basin_name`、`wikidata_qid`）並同步至 `fts_moea_global`。
- **中文全域檢索升級**：將 `fts_moea_global` 重建為 `tokenize='trigram'`，解決連續中文關鍵字（如 `頭前溪`、`新店溪`）FTS5 `MATCH` 退回 `LIKE` 的問題。
- **站點河川代碼盤點與補齊**：新增 `scripts/e40_river_audit.py`，為 `e40_water_stations` 新增 `river_code` 欄位並對接 `tw-gov-db` (`g30`) 完成首波 210 筆補齊；同步更新 `book/06_conclusion_and_roadmap.md` 與 `scripts/manuals/moea_cli.md`。

## `v0.2.3` (2026-12-04) — 跨部會標準門面對齊
- 補齊 `.gitignore`、`docs/ARCHITECTURE.md`，並於 `README.md` 顯式宣告 PGS v3.2 / DGS v2.0 / CGS v2.6。

## `v0.2.2` (2026-12-04) — 實戰專書完稿、Mermaid 圖譜與台灣語境淨化
- **專書完稿 (`book/`)**：完成 `00_toc.md`、`03_00_structure_guide.md`、第 1–6 章、`03_00`–`03_60` 七大維度業務專章，以及附錄 A/B。
- **架構視覺化與合訂本**：全章補齊元件與跨模組 Mermaid 架構圖（11 張核心圖表），並彙整生成 `FULL_BOOK_TAIWAN_MOEA_DB.md`。
- **台灣語境淨化**：對 `book/` 全書執行 `sanitize_locale_terms.py --fix`，完成 18 處用語淨化。

---

## `v0.2.1` (2026-12-04) — 跨部會協同實戰與多段管線強化
- **跨部會協同實作**：於 `modules/00_master_hub/commands_00.py` 新增 `build_cross_ministry_payload()`，並於 `scripts/moea_cli.py` 新增 `synergy <tax_id>` 子命令，串接 `GOV-300`、`GOV-A19`、`GOV-A13`、`GOV-A21`、`GOV-A18`。
- **Pipe 與檢索修復**：修復 `e00_handlers.py` 在多段 Pipe 傳遞 JSON 物件時的鍵值抽取，並為所有 Fallback 退回路徑加上 `WARNING` 告警。
- **文件與實戰食譜**：更新 `00_ADVANCED_SPEC.md`、`aiif/` 外部接駁檔，並新增 `scripts/manuals/cross_ministry_recipes.md`（涵蓋全 5 部會個別實測與 3 個三部會協作情境）。
- **測試與驗收**：新增 `test_00_synergy.py`，全專案 `pytest` 維持 `18 passed, 1 skipped`。

---

## `v0.2.0` (2026-12-04) — Stage 4–6 核心基座、全量模組與 8-Tab Scope TUI
- **核心中樞 (`e00`)**：新增 `tests/conftest.py` 測試隔離、`sys_module_metadata` 複合主鍵、21 個 DGS v2.0 UDF（`PARSE_NUM`、`RISK_BADGE`）與 `date_parser.py` 強化。
- **六大業務模組 (`e10`–`e60`)**：完成 `schema.sql`（零 UDF 純 SQL View）、`etl.py`、`commands_eXX.py` 與單元測試，並完成外接硬碟全量正式資料入庫（`462,756` 筆實體紀錄）。
- **CLI 與 Scope TUI (`scripts/`)**：將 `moea_cli.py` 與 `moea_scope.py` 移至 `scripts/`，實作 `e10`–`e60` 特色篩選旗標、`status` 明細表、8-Tab (`0`–`6` + `9`) 與動態分頁捲動。

---

## `v0.1.0` (2026-12-03) — 三位一體規格先行與專案初始化 (`d4f351d`, `b98a6bb`)
- **專案啟動與架構定錨**：完成 `tw-moea-db` (`GOV-A09`, OID `2.16.886.101.20003.20002`) Git Submodule 建立與基礎目錄結構 (`src/core/`、`modules/`、`scripts/`、`data/samples/`、`aiif/`、`tests/`)。
- **三位一體規格書 (`e00`–`e60`)**：建立母大腦 (`00_master_hub`) 與六大業務模組（`e10_commerce`、`e20_factory_std`、`e30_energy`、`e40_water`、`e50_sme`、`e60_ip_trade`）之 `*_SPECIFICATION.md`、`*_ADVANCED_SPEC.md` 與 `*_TEST_PLAN.md`。
- **核心骨架與樣本採集**：建置 `moea_core.py`、`udfs.py`、`moea_data_sync.py` 增量同步工具與 55 份開放資料樣本 (`data/samples/`)。
