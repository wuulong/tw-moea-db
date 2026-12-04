#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: moea_scope.py
title: 經濟部 (tw-moea-db / GOV-A09) 8-Tab 終端互動瞄準鏡
description: 支援 0-6 業務分頁與 9 系統總覽分頁之鍵盤優先 TUI，含 --snapshot 非阻塞快照模式。
category: tui
version: 2.0.0
"""

import argparse
import sys
import termios
import tty
from pathlib import Path
from typing import Any, Dict, List

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

src_dir = Path(__file__).resolve().parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from core.metadata_manager import get_all_registered_modules
from core.moea_core import get_agency_db_path
from core.udfs import get_connection_with_udfs

TABS: Dict[str, Dict[str, str]] = {
    "0": {"code": "e00", "label": "0:母大腦", "table": "fts_moea_global"},
    "1": {"code": "e10", "label": "1:商業", "table": "v_e10_entity_summary"},
    "2": {"code": "e20", "label": "2:工廠", "table": "v_e20_factory_summary"},
    "3": {"code": "e30", "label": "3:能源", "table": "v_e30_energy_overview"},
    "4": {"code": "e40", "label": "4:水利", "table": "v_e40_water_summary"},
    "5": {"code": "e50", "label": "5:中小企", "table": "v_e50_sme_summary"},
    "6": {"code": "e60", "label": "6:智財貿", "table": "v_e60_ip_trade_summary"},
    "9": {"code": "sys", "label": "9:系統總覽", "table": "sys_module_metadata"},
}


class MoeaScopeApp:
    def __init__(self, db_path: Path, initial_tab: str = "9") -> None:
        self.db_path = db_path
        self.current_tab = initial_tab if initial_tab in TABS else "9"
        self.sub_view = 0
        self.cursor = 0
        self.rows: List[Dict[str, Any]] = []
        self.dirty = True
        self.console = Console()

    def load_data(self) -> None:
        self.rows = []
        if not self.db_path.exists():
            return
        if self.current_tab == "9":
            self.rows = get_all_registered_modules(self.db_path)
            return

        tbl = TABS[self.current_tab]["table"]
        conn = get_connection_with_udfs(self.db_path, read_only=True)
        try:
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE name = ? AND type IN ('table', 'view')",
                (tbl,),
            ).fetchone()
            if exists:
                self.rows = [dict(r) for r in conn.execute(f"SELECT * FROM {tbl} LIMIT 500").fetchall()]
        finally:
            conn.close()
        self.cursor = min(self.cursor, max(0, len(self.rows) - 1))

    def render_layout(self) -> Table:
        self.load_data()
        tab_info = TABS[self.current_tab]
        page_size = 20
        total = len(self.rows)
        page_idx = self.cursor // page_size
        start = page_idx * page_size
        total_pages = max(1, (total + page_size - 1) // page_size)
        table = Table(
            title=f"tw-moea-db Scope | {tab_info['label']} ({tab_info['code']}) | 第 {page_idx + 1}/{total_pages} 頁 ({self.cursor + 1 if total else 0}/{total})",
            expand=True,
        )
        if self.rows:
            cols = list(self.rows[0].keys())[:6]
            for c in cols:
                table.add_column(c, no_wrap=True, overflow="ellipsis")
            for idx, r in enumerate(self.rows[start : start + page_size], start=start):
                style = "reverse" if idx == self.cursor else ""
                vals = [str(r.get(c, "")).replace("\n", " ")[:48] for c in cols]
                table.add_row(*vals, style=style)
        else:
            table.add_column("狀態")
            table.add_row("UNINIT: 尚無資料或資料庫尚未初始化")
        return table

    def cycle_submodule(self) -> int:
        self.sub_view = (self.sub_view + 1) % 2
        self.dirty = True
        return self.sub_view

    def open_note_protocol_a(self, key: str, notes_dir: Path = Path("notes")) -> Path:
        if not key or ".." in key or any(c in key for c in (";", "&", "|", "$", "`", "/", "\\")):
            raise ValueError(f"不合法的筆記鍵值: {key}")
        notes_dir.mkdir(parents=True, exist_ok=True)
        note_path = notes_dir / f"{key}.md"
        if not note_path.exists():
            note_path.write_text(f"# {key} 觀測筆記\n\n- 來源: tw-moea-db\n", encoding="utf-8")
        import subprocess
        subprocess.run(["open", str(note_path)], check=False)
        return note_path

    def render(self) -> None:
        table = self.render_layout()

        nav = Text(" | ".join(
            f"[{v['label']}]" if k == self.current_tab else v["label"]
            for k, v in TABS.items()
        ))
        footer = Text("操作: [0-6,9]切換分頁  [j/k]上下  [w]子視圖  [q]離開")
        self.console.clear()
        self.console.print(Panel(nav, title="分頁導覽"))
        self.console.print(table)
        self.console.print(footer)

    def read_key(self) -> str:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def run(self, snapshot: bool = False) -> None:
        self.load_data()
        if snapshot:
            self.render()
            return
        while True:
            if self.dirty:
                self.render()
                self.dirty = False
            ch = self.read_key()
            if ch in ("q", "\x03"):
                break
            elif ch in TABS:
                self.current_tab = ch
                self.cursor = 0
                self.load_data()
                self.dirty = True
            elif ch == "j" and self.rows:
                self.cursor = min(len(self.rows) - 1, self.cursor + 1)
                self.dirty = True
            elif ch == "k" and self.rows:
                self.cursor = max(0, self.cursor - 1)
                self.dirty = True
            elif ch == "w":
                self.sub_view = (self.sub_view + 1) % 2
                self.dirty = True


def main() -> None:
    parser = argparse.ArgumentParser(description="tw-moea-db 8-Tab Scope TUI")
    parser.add_argument("--tab", default="9", choices=list(TABS.keys()), help="預設開啟分頁 (0-6, 9)")
    parser.add_argument("--snapshot", action="store_true", help="非阻塞快照模式")
    parser.add_argument("--db", default=None, help="指定 SQLite 資料庫路徑")
    args = parser.parse_args()
    db_p = Path(args.db) if args.db else get_agency_db_path()[0]
    app = MoeaScopeApp(db_p, initial_tab=args.tab)
    app.run(snapshot=args.snapshot)


if __name__ == "__main__":
    main()


TAB_DEFS = TABS
AgencyScopeApp = MoeaScopeApp
