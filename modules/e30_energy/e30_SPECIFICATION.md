# `e30_energy` 能源供給與油氣業別模組 — 系統規格書 (`SPECIFICATION.md`)

- **模組代號**：`e30_energy`
- **主責機關**：經濟部能源署
- **真實資料源對照 (`data/samples/`)**：
  - 能源業者名錄：`e30_esco_vendors_sample.csv` (`22239`)、`e30_fuel_wholesalers_sample.csv` (`85745`)、`e30_lpg_bottling_sample.csv` (`25533`)、`e30_lpg_dealers_sample.csv` (`25535`)
  - 能源供需時間序列與標章：`e30_gas_monthly_sample.csv` (`160058`，41 欄)、`e30_gas_yearly_sample.csv` (`33271`)、`e30_crude_import_monthly_sample.csv` (`161212`)、`e30_energy_label_dispensers_sample.csv` (`45323`)

---

## 1. 真實欄位結構與資料表設計
1. **`e30_energy_vendors`**：以 `tax_id` (`統一編號`) 關聯，整合 ESCO 廠商（含 `實收資本額(百萬元)`）、汽柴油批發（含 `石油種類`）與 LPG 分裝/經銷業者。
2. **`e30_gas_supply_monthly`**：以 `period_ym` (`日期(年/月)`) 為主鍵，收錄天然氣自產量、進口量、煉油廠與發電/汽電轉變投入、工業/住宅消費量等 41 欄核心指標。
3. **`e30_crude_imports_monthly`**：收錄原油進口來源國別與月進口量。

---

## 2. 四大實戰業務情境
1. **能源特許與服務業者實體對齊**：統一 ESCO、汽柴油批發、LPG 分裝/經銷業者的 `tax_id` 與縣市分布。
2. **衍生指標**：
   - **天然氣進口依賴度 (`gas_import_dependency`)**：`進口量 / 供給合計`（含零除錯保護）。
   - **發電部門耗氣佔比 (`power_gen_share`)**：`發電及汽電投入 / 供給合計`。
   - **月增率 / 年增率 (`CALC_YOY`)**：計算天然氣與原油進口之季節性波動。
3. **異常預警燈號**：
   - 🔴 **警戒**：單月天然氣供給或原油進口出現劇烈負成長（`YoY < -20%`）或單一來源國集中度過高（`> 40%`）。
   - 🟡 **關注**：ESCO 廠商實收資本額低於門檻或無有效聯絡資訊。
   - 🟢 **穩健**：供需穩定且分散度健康。
4. **聚合檢視表**：`v_e30_gas_balance_trend`（天然氣供需結構趨勢）、`v_e30_vendor_distribution`（各縣市油氣與 ESCO 業者分布）。
