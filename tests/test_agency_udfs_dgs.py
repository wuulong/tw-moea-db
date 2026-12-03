#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L1 測試：DGS v2.0 與 21 個 SQLite 原生 UDF 邊界驗證 ([TCV-UDF-001]~[TCV-UDF-016], [TCV-DGS-001]~[TCV-DGS-005])
"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from core.moea_core import resolve_db_path, run_dgs_doctor
from core.udfs import get_connection_with_udfs


class TestAgencyUdfsAndDgs(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_moea.db"
        self.conn = get_connection_with_udfs(self.db_path, read_only=False)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp_dir.cleanup()

    def test_udf_001_to_006_cleaners_and_dates(self) -> None:
        row = self.conn.execute(
            """
            SELECT
                ROC_TO_ISO('910312'),
                ROC_TO_ISO('1110422'),
                ROC_TO_ISO('114/05/01'),
                ROC_TO_ISO('20250820'),
                ROC_TO_ISO('106年以前'),
                ROC_TO_ISO(''),
                PARSE_NUM('502,237,620'),
                PARSE_NUM('-0.22'),
                PARSE_NUM('-'),
                CLEAN_STR(' 台北市  信義區 '),
                VALID_TAX_ID('13046090'),
                VALID_TAX_ID('12345678'),
                COUNT_DELIMITED('95182;96183;96191'),
                ENTITY_MD5('臺北市松山區')
            """
        ).fetchone()
        self.assertEqual(row[0], "2002-03-12")
        self.assertEqual(row[1], "2022-04-22")
        self.assertEqual(row[2], "2025-05-01")
        self.assertEqual(row[3], "2025-08-20")
        self.assertEqual(row[4], "2017")
        self.assertEqual(row[5], "")
        self.assertEqual(row[6], 502237620.0)
        self.assertEqual(row[7], -0.22)
        self.assertEqual(row[8], 0.0)
        self.assertEqual(row[9], "臺北市 信義區")
        self.assertEqual(row[10], 1)
        self.assertEqual(row[11], 0)
        self.assertEqual(row[12], 3)
        self.assertEqual(len(row[13]), 8)

    def test_udf_007_to_016_spatial_and_badges(self) -> None:
        row = self.conn.execute(
            """
            SELECT
                EN_COUNTY_TO_ZH('New_Taipei_AnnualGrowthRate'),
                EN_COUNTY_TO_ZH('Lienchiang County'),
                EXTRACT_COUNTY('臺中市南屯區惠中路三段36號'),
                EXTRACT_TOWN('臺中市南屯區惠中路三段36號'),
                DERIVE_ADMIN_CODE8('63000010002'),
                ROAD_HIERARCHY_LEVEL('八德路二段346巷3弄'),
                CLASSIFY_NLSC_MARKTYPE('9930101'),
                PARSE_LAT('23.87546, 120.70600'),
                PARSE_LON('23.87546, 120.70600'),
                PARSE_LAT('999.0, 999.0'),
                HAVERSINE_KM(25.0330, 121.5654, 24.1477, 120.6736),
                CALC_RATIO_PCT(50, 0),
                CALC_YOY(120, 100),
                LANDSLIDE_RISK_BADGE(150, 1000),
                GOVERNANCE_RADAR_BADGE(75)
            """
        ).fetchone()
        self.assertEqual(row[0], "新北市")
        self.assertEqual(row[1], "連江縣")
        self.assertEqual(row[2], "臺中市")
        self.assertEqual(row[3], "南屯區")
        self.assertEqual(row[4], "63000010")
        self.assertEqual(row[5], "弄")
        self.assertEqual(row[6], "醫院")
        self.assertAlmostEqual(row[7], 23.87546, places=4)
        self.assertAlmostEqual(row[8], 120.706, places=3)
        self.assertIsNone(row[9])
        self.assertTrue(130.0 < row[10] < 136.0)
        self.assertEqual(row[11], 0.0)
        self.assertEqual(row[12], 20.0)
        self.assertEqual(row[13], "🔴 警戒")
        self.assertEqual(row[14], "🔴 警戒")

    def test_dgs_001_to_005_governance(self) -> None:
        # [TCV-DGS-001] 四階路徑解析
        p_cli, _ = resolve_db_path("/tmp/custom.db", agency_code="moi")
        self.assertEqual(str(p_cli), "/tmp/custom.db")
        os.environ["MOI_DB_PATH"] = "/tmp/env_moi.db"
        try:
            p_env, _ = resolve_db_path(None, agency_code="moi")
            self.assertEqual(str(p_env), "/tmp/env_moi.db")
        finally:
            os.environ.pop("MOI_DB_PATH", None)

        # [TCV-DGS-002] WAL 與 busy_timeout=5000
        jm = self.conn.execute("PRAGMA journal_mode;").fetchone()[0]
        bt = self.conn.execute("PRAGMA busy_timeout;").fetchone()[0]
        self.assertEqual(str(jm).lower(), "wal")
        self.assertEqual(int(bt), 5000)

        # [TCV-DGS-004] 唯讀 mode=ro 防寫保護
        ro_conn = get_connection_with_udfs(self.db_path, read_only=True)
        with self.assertRaises(sqlite3.OperationalError):
            ro_conn.execute("CREATE TABLE should_fail (id INT)")
        ro_conn.close()

        # [TCV-DGS-005] doctor 自檢
        meta_p = Path(self.tmp_dir.name) / "test.meta.json"
        meta_p.write_text(json.dumps({"dgs_version": "2.0"}), encoding="utf-8")
        doc = run_dgs_doctor(self.db_path, meta_path=meta_p)
        self.assertEqual(doc["quick_check"], "ok")
        self.assertTrue(doc["wal_enabled"])
        self.assertTrue(doc["meta_valid"])
        self.assertEqual(doc["udfs_loaded"], 21)


if __name__ == "__main__":
    unittest.main()
