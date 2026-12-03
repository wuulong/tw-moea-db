#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: moea_scope.py
title: 經濟部 ([專案程式碼] / GOV-A09) 10-Tab 終端互動瞄準鏡
description: 遵循 tui-scope-architect 規範，支援 0~9 十大分頁直達、w 鍵子模組切換、--snapshot/--headless 與 Pipe 匯流。
category: cli
spec: scripts/specs/moea_scope.spec.md
cgs_version: 2.6
"""

import argparse
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table

src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from core.moea_core import get_agency_db_path, resolve_pipe_inputs, resolve_spatial_targets, run_dgs_doctor

TAB_DEFS = {
    "0": ("M00 總覽雷達", ["m00"]),
    "1": ("M10 領域一", ["m10", "m11", "m12", "m13", "m14"]),
    "2": ("M20 領域二", ["m20", "m21", "m22", "m23", "m24"]),
    "3": ("M30 領域三", ["m30", "m31", "m32", "m33"]),
    "4": ("M40 領域四", ["m40", "m41", "m42", "m43"]),
    "5": ("M50 領域五", ["m50", "m51", "m52"]),
    "6": ("M60 領域六", ["m60", "m61", "m62", "m63"]),
    "7": ("360° 微觀透視", ["360"]),
    "8": ("跨模組穿透", ["adv"]),
    "9": ("DGS 健康看板", ["dgs"]),
}


class AgencyScopeApp:
    """10-Tab 終端多維瞄準鏡核心類別"""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        initial_tab: str = "0",
        pipe_targets: Optional[List[str]] = None,
    ) -> None:
        self.db_path = db_path or get_agency_db_path()[0]
        self.current_tab = str(initial_tab) if str(initial_tab) in TAB_DEFS else "0"
        self.sub_idx = 0
        self.cursor_idx = 0
        self.search_kw = ""
        self.sort_desc = True
        self.pipe_targets = pipe_targets or []
        self.rows: List[Dict[str, Any]] = []
        self.load_data()

    def load_data(self) -> None:
        """從 SQLite 載入當前視圖資料，若 DB 未初始化則優雅降級為 UNINIT"""
        self.rows = []
        if not self.db_path.exists():
            return
        try:
            conn = sqlite3.connect(f"file:{self.db_path.resolve()}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            ]
            if "m00_national_land_radar" in tables:
                self.rows = [dict(r) for r in conn.execute("SELECT * FROM m00_national_land_radar LIMIT 100").fetchall()]
            elif "sys_module_metadata" in tables:
                self.rows = [dict(r) for r in conn.execute("SELECT * FROM sys_module_metadata LIMIT 100").fetchall()]
            conn.close()
        except Exception:
            self.rows = []

        if self.pipe_targets:
            t_set = set(self.pipe_targets)
            filtered = [
                r for r in self.rows
                if str(r.get("admin_code", "")) in t_set
                or str(r.get("town_name", "")) in t_set
                or str(r.get("county_name", "")) in t_set
            ]
            if filtered:
                self.rows = filtered

    def cycle_submodule(self) -> str:
        """w 鍵：循環切換當前領域下的個位數子模組"""
        subs = TAB_DEFS[self.current_tab][1]
        self.sub_idx = (self.sub_idx + 1) % len(subs)
        return subs[self.sub_idx]

    def move_cursor(self, delta: int) -> None:
        if not self.rows:
            self.cursor_idx = 0
            return
        self.cursor_idx = max(0, min(len(self.rows) - 1, self.cursor_idx + delta))

    def open_note_protocol_a(self, key: str, notes_dir: Optional[Path] = None) -> Path:
        """協議 A (o 鍵)：防命令注入檢驗後開啟沉浸筆記"""
        if not re.match(r"^[A-Za-z0-9_\-]+$", str(key)):
            raise ValueError(f"非法識別碼，已阻斷命令注入風險: {key}")
        target_dir = notes_dir or Path("notes/moea_scope")
        target_dir.mkdir(parents=True, exist_ok=True)
        note_path = target_dir / f"{key}.md"
        if not note_path.exists():
            note_path.write_text(f"# {key} 觀測筆記\n\n- 來源: [專案程式碼]\n", encoding="utf-8")
        editor = os.environ.get("EDITOR", "nvim")
        subprocess.run([editor, str(note_path)], check=False)
        return note_path

    def open_asset_protocol_b(self, target: str) -> None:
        """協議 B (p 鍵)：非阻塞背景開啟本地樣本或圖資"""
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.Popen([opener, str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def render_layout(self) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="pane1", ratio=2),
            Layout(name="middle", ratio=2),
            Layout(name="pane4", size=5),
        )
        layout["middle"].split_row(Layout(name="pane2"), Layout(name="pane3"))

        tab_bar = " ".join(
            f"[bold reverse]{k}:{v[0]}[/bold reverse]" if k == self.current_tab else f"[{k}]{v[0]}"
            for k, v in TAB_DEFS.items()
        )
        sub_mod = TAB_DEFS[self.current_tab][1][self.sub_idx % len(TAB_DEFS[self.current_tab][1])]
        layout["header"].update(Panel(tab_bar, title=f"moea-scope (子模組: {sub_mod})"))

        tbl = Table(expand=True)
        if not self.db_path.exists() or not self.rows:
            tbl.add_column("狀態")
            tbl.add_column("說明")
            tbl.add_row("UNINIT", f"資料庫尚未初始化或無資料 ({self.db_path})")
        else:
            cols = list(self.rows[0].keys())[:6]
            for c in cols:
                tbl.add_column(c)
            for idx, r in enumerate(self.rows[:15]):
                prefix = "> " if idx == self.cursor_idx else "  "
                vals = [prefix + str(r.get(cols[0], ""))] + [str(r.get(c, "")) for c in cols[1:]]
                tbl.add_row(*vals)
        layout["pane1"].update(Panel(tbl, title="Pane 1: 主游標軸 (j/k 移動, w 切換子模組)"))

        cur_row = self.rows[self.cursor_idx] if self.rows else {"status": "UNINIT"}
        layout["pane2"].update(Panel(str(cur_row), title="Pane 2: 領域微觀指標"))

        if self.current_tab == "9":
            doc = run_dgs_doctor(self.db_path)
            layout["pane3"].update(Panel(str(doc), title="Pane 3: DGS v2.0 健康自檢"))
        else:
            layout["pane3"].update(Panel(f"Pipe 鎖定標的: {self.pipe_targets or '全部'}", title="Pane 3: 跨司署聯動"))

        layout["pane4"].update(Panel("快捷鍵: [0-9]直達分頁 | [w]子模組 | [j/k]移動 | [o]筆記 | [p]開圖資 | [q]離開", title="Pane 4: 雙向跳轉"))
        return layout


def main() -> None:
    parser = argparse.ArgumentParser(description="經濟部 10-Tab 終端瞄準鏡")
    parser.add_argument("--tab", default="0", help="起始分頁 (0~9)")
    parser.add_argument("--submodule", default=None, help="指定子模組")
    parser.add_argument("--snapshot", "--headless", "--dump-tab", action="store_true", dest="snapshot", help="靜態快照輸出")
    parser.add_argument("-d", "--db", default=None, help="指定 SQLite 資料庫路徑")
    args = parser.parse_args()

    pipe_targets: List[str] = []
    if not sys.stdin.isatty():
        raw = resolve_pipe_inputs(None)
        targets = resolve_spatial_targets(raw)
        pipe_targets = [t.get("admin_code") or t.get("town_name") or t.get("county_name") for t in targets if t]

    db_p = Path(args.db) if args.db else get_agency_db_path()[0]
    app = AgencyScopeApp(db_path=db_p, initial_tab=args.tab, pipe_targets=pipe_targets)
    if args.submodule:
        subs = TAB_DEFS[app.current_tab][1]
        if args.submodule in subs:
            app.sub_idx = subs.index(args.submodule)

    console = Console()
    console.print(app.render_layout())


if __name__ == "__main__":
    main()
