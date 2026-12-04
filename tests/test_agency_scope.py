#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L3 測試：10-Tab 終端瞄準鏡自動化驗證 ([TCV-SCOPE-001]~[TCV-SCOPE-007])
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rich.console import Console

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.moea_scope import TAB_DEFS, AgencyScopeApp


class TestAgencyScope(unittest.TestCase):
    def test_scope_001_all_10_tabs_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db_p = Path(td) / "empty.db"
            for tab_id in TAB_DEFS:
                app = AgencyScopeApp(db_path=db_p, initial_tab=tab_id)
                buf = io.StringIO()
                c = Console(file=buf, force_terminal=False, width=120)
                c.print(app.render_layout())
                out = buf.getvalue()
                self.assertIn("UNINIT", out)

    def test_scope_002_w_key_submodule_cycle(self) -> None:
        app = AgencyScopeApp(db_path=Path("/nonexistent.db"), initial_tab="1")
        first = app.cycle_submodule()
        second = app.cycle_submodule()
        self.assertNotEqual(first, second)

    def test_scope_005_command_injection_guard(self) -> None:
        app = AgencyScopeApp(db_path=Path("/nonexistent.db"))
        with self.assertRaises(ValueError):
            app.open_note_protocol_a("../etc/passwd;rm -rf")
        with tempfile.TemporaryDirectory() as td:
            with patch("subprocess.run") as mock_run:
                p = app.open_note_protocol_a("10002120", notes_dir=Path(td))
                self.assertTrue(p.exists())
                mock_run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
