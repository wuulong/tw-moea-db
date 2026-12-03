# 📋 [模組代號]: [模組中文名稱] 基礎規格書 ([模組代號]_SPECIFICATION.md)

* **模組代號**：`[模組代號]`
* **所屬部會**：經濟部 (GOV-A09) [業務局處司]
* **版本號**：`v0.1.0` (初始發想與架構定義期，正式釋出時進位為 v1.0.0)
* **上位系統工程規格追溯**：
  * `[SPC-001]` 權威法人統編主鍵自動繫結規格
  * `[SPC-002]` [領域業務核心規格名稱]

---

## 1. 模組定位與業務本位原則 (Module Scope & Business-First Principles)

> 💡 **核心原則**：「功能不足，效能有什麼用！」
> 本模組拒絕僅作為 CSV 轉儲存庫或單純依賴 FTS 關鍵字檢索。本規格書必須深度發想並完整涵蓋所屬領域的 **4 大實戰業務情境**。

---

## 2. 四大實戰業務情境規格發想 (Four Real-World Business Scenarios)

### 2.1 權威實體主檔案與別名消歧義 (Entity Master Profile)
* **業務情境**：定義領域主體之權威單一檔案，解決組織樹層級、隸屬分支與歷史別名衝突。
* **資料模型規格**：定義主表主鍵、統編、機構程式碼與上下級關聯。

### 2.2 領域核心指標計算與衍生特徵 (Domain Metrics & Feature Derivation)
* **業務情境**：原始開放資料僅提供原始數字，本模組必須計算專業衍生指標。
* **指標計算規格**：定義比率、成長率、涵蓋率或集中度演算法，如安全區間定義。

### 2.3 異常檢測、臨界值預警與稽核規則 (Anomaly Alerts & Rules)
* **業務情境**：實體世界監理或業務邊界的自動化檢驗與風險通報。
* **稽核規格**：定義風險燈號（如 🟢 穩健 / 🟡 關注 / 🔴 警戒）、法規上限門檻、以及極端負值/零除錯防禦。

### 2.4 複合式聚合檢視表與領域洞察檢視 (Analytical Views)
* **業務情境**：提供主管機關與決策者可直接採納的跨表洞察檢視。
* **檢視表規格**：定義 `v_[模組代號]_[主題]_profile` SQL View 與 CLI 命令。

---

## 3. 基礎資料庫模型與 DDL 規格 (`schema.sql`)

```sql
-- 定義本模組實體主表與衍生欄位
CREATE TABLE IF NOT EXISTS [模組代號]_[實體表名] (
    entity_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    raw_metric REAL,
    derived_ratio REAL,
    risk_level TEXT DEFAULT 'NORMAL',
    updated_at TEXT NOT NULL,
    attributes_json TEXT DEFAULT '{"_v":"1.0.0"}'
);
```

---

## 4. 基礎 CLI 與 Python API 介面規格

* **核心 API 函式**：`run_[模組代號]_etl(...)`, `query_[業務洞察](...)`
* **CLI 指令**：`just [部會]-[模組代號] ...`
