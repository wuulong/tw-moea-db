# 🔭 規格書：`moea-scope` 經濟部終端互動瞄準鏡 (`moea_scope.spec.md`)

```yaml
[metadata]
name: moea_scope.spec.md
title: 經濟部 ([專案程式碼] / GOV-A09) 終端 Neovim 互動瞄準鏡規格書
version: 0.1.0
status: Draft
category: specification
target_cli: src/cli/moea_scope.py
target_db: db/moea.db
target_frameworks:
  - Rich (Layout, Table, Panel, Text)
  - Python Standard Library (termios, tty, select, subprocess)
governance_spec: TUI Scope Architect / CGS v2.6 / DGS v2.0
```

---

## 1. 十大直達分頁 (`0`➔`00`, `1`➔`10`..`6`➔`60` 1:1 對齊)
* **`[0]`** 母大腦全域雷達 (`00_master_hub`)
* **`[1]`～`[6]`** 六大業務領域（按 `w` 鍵切換該領域下之個位數子模組）
* **`[7]`** 單一標的 360° 微觀全透視
* **`[8]`** 跨模組神經符號穿透與決策建議
* **`[9]`** DGS 資料庫健康與 UDF 自檢 Doctor 看板

---

## 2. CI 靜態快照與 Pipe 匯流契約
```bash
python src/cli/moea_scope.py --tab 0 --snapshot
python src/cli/moea_cli.py status -q | python src/cli/moea_scope.py --tab 9
```
