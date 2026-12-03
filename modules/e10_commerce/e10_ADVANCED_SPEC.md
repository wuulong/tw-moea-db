# `e10_commerce` 進階延伸規格書 (`ADVANCED_SPEC.md`)

本文件定義 `e10_commerce`（商工登記與公司統編）與經濟部其他垂直模組（`e20`～`e60`）之間的業務穿透聯動情境、異常偵測規則與聚合視圖設計。

---

## 1. 同部會跨模組穿透聯動 (Intra-Agency Synergy)

### 聯動一：`e10` ↔ `e20_factory_std`（商工資本 × 工廠登記 × 標章合規）
- **業務情境**：審查一家製造業企業的真實營運實力與合規性，不能只看公司資本額，必須穿透檢視其是否擁有實體工廠與國家級品質認證。
- **Join 鍵與邏輯**：`e10_companies.tax_id = e20_factories.tax_id = e20_cns_marks.tax_id`
- **異常偵測規則**：
  - **🔴 殭屍工廠預警**：`e10.reg_status IN ('解散', '停業', '廢止')`，但 `e20_factories` 仍顯示生產中，或 `e20_cns_marks.證書現況 = '有效'`。
  - **🟡 虛胖製造商**：`e10.paid_in_capital >= 100,000,000`（1 億元以上大型企業）且行業別為製造業，但 `e20` 查無任何工廠登記或僅有臨時工廠。

### 聯動二：`e10` ↔ `e30_energy`（商工體質 × 能源與油氣供應鏈）
- **業務情境**：評估 ESCO 節能服務廠商 (`22239`) 與汽柴油/LPG 批發經銷商 (`85745`, `25533`) 的財務與登記穩定度。
- **Join 鍵與邏輯**：`e10_companies.tax_id = e30_energy_vendors.tax_id`
- **衍生洞察**：比對 ESCO 廠商名單自帶的 `實收資本額(百萬元)` 與 `e10_companies.paid_in_capital` 最新登記值是否一致，並標記任何處於 `🟡/🔴` 風險燈號的能源特許業者。

### 聯動三：`e10` ↔ `e50_sme`（公司成長軌跡 × SBIR/SBTR 創新補助績效）
- **業務情境**：追蹤政府研發補助資源（SBIR `26131`、SBTR `128508`）是否精準投放於健康成長的中小企業。
- **Join 鍵與邏輯**：`e10_companies.tax_id = e50_grants.tax_id`
- **衍生指標**：
  - **補助槓桿比 (`grant_to_capital_ratio`)**：`SUM(補助金額) / paid_in_capital`。
  - **🔴 補助後異常停業偵測**：領取 SBIR 補助後 2 年內，公司狀態轉為「解散」或「停業」之名單。

### 聯動四：`e10` ↔ `e60_ip_trade`（商工實體 × 著名商標 × 國際會展補助）
- **業務情境**：結合 `e10_companies.trademark_info` 與 `e60_famous_trademarks`（著名商標名錄），以及 `e60_trade_grants`（貿易署補助），識別具備「高品牌價值 + 外銷動能」的台灣隱形冠軍企業。

---

## 2. 跨模組聚合視圖設計 (`v_e10_cross_module_radar`)
- 以 `e10_companies` 為左表，聚合以下跨模組指標：
  - `factory_count` (`e20`)
  - `valid_cns_mark_count` (`e20`)
  - `is_energy_vendor` (`e30`)
  - `total_sbir_grants_twd` (`e50`)
  - `total_trade_grants_twd` (`e60`)
  - `composite_risk_flag`（綜合跨模組異常旗標）
