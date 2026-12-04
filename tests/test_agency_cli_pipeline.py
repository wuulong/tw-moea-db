#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L3 測試：CGS v2.6 主入口 (< 300 行)、串流隔離與免 jq 跨模組 Pipe 五大互通引擎 ([TCV-PIPE-001]~[TCV-PIPE-006])
"""
import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from core.moea_core import (
    adapt_granularity,
    merge_pipe_context,
    resolve_pipe_inputs,
    resolve_spatial_targets,
)


class TestAgencyCliPipeline(unittest.TestCase):
    def test_cli_entry_under_300_lines(self) -> None:
        cli_files = list((SRC_DIR.parent / "scripts").glob("*_cli.py"))
        self.assertTrue(len(cli_files) >= 1)
        for cf in cli_files:
            lines = len(cf.read_text(encoding="utf-8").splitlines())
            self.assertLess(lines, 300, f"{cf.name} 超過 300 行 ({lines})")

    def test_pipe_001_polymorphic_inputs(self) -> None:
        self.assertEqual(resolve_pipe_inputs("南澳鄉,大同鄉"), ["南澳鄉", "大同鄉"])
        self.assertEqual(resolve_pipe_inputs(stdin_text='["南澳鄉", "大同鄉"]'), ["南澳鄉", "大同鄉"])
        ndjson = '{"admin_code": "10002120"}\n{"admin_code": "10002110"}\n'
        parsed = resolve_pipe_inputs(stdin_text=ndjson)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["admin_code"], "10002120")

    def test_pipe_003_spatial_key_auto_resolver(self) -> None:
        targets = resolve_spatial_targets(["A01", "63000010", "台北市松山區"])
        self.assertEqual(len(targets), 3)
        for t in targets:
            self.assertEqual(t["admin_code"], "63000010")
            self.assertEqual(t["county_name"], "臺北市")
            self.assertEqual(t["town_name"], "松山區")

    def test_pipe_004_granularity_adaptation(self) -> None:
        targets = resolve_spatial_targets(["10002120", "10002110"])
        counties = adapt_granularity(targets, target_level="COUNTY")
        self.assertEqual(len(counties), 1)
        self.assertEqual(counties[0]["county_name"], "宜蘭縣")

    def test_pipe_005_keep_pipe_ctx(self) -> None:
        up = {"admin_code": "10002120", "landslide_ha": 1386.15}
        down = {"bottleneck_badge": "🔴 警戒"}
        merged = merge_pipe_context(up, down, module_id="m13", keep_ctx=True)
        self.assertEqual(merged["landslide_ha"], 1386.15)
        self.assertIn("_m13_ctx", merged)


if __name__ == "__main__":
    unittest.main()
