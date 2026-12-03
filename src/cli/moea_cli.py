#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: moea_cli.py
title: 經濟部 ([專案程式碼] / GOV-A09) 官方 CLI 工具
description: 符合 CGS v2.6 (Pipeline-Native) 與 DGS v2.0 規範之開放資料庫命令列工具。
category: cli
spec: scripts/specs/moea_cli.spec.md
manual: README.md
dependencies: rich
cgs_version: 2.6
"""

import argparse
import json
import sys
from pathlib import Path
from rich.console import Console

# 顯式宣告 CGS 規格版號
__cli_spec_version__ = "2.6"

src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from core.moea_core import (
    adapt_granularity,
    emit_pipeline_output,
    get_agency_db_path,
    resolve_pipe_inputs,
    resolve_spatial_targets,
)
from core.udfs import get_connection_with_udfs
from cli.handlers.status_handler import get_doctor_report, get_schema, get_status, render_status
from cli.handlers.a00_handlers import handle_a00_search

# CGS v2.6 規範：Rich 與 UI 提示徹底隔離至 stderr
console = Console(stderr=True)


def main() -> None:
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument("-j", "--json", action="store_true", help="以 JSON 格式輸出")
    common_parser.add_argument("--stream", action="store_true", help="啟用 NDJSON 即時串流輸出")
    common_parser.add_argument("-q", "--quiet", action="store_true", help="極簡模式輸出")
    common_parser.add_argument("-n", "--limit", type=int, default=20, help="限制回傳筆數")
    common_parser.add_argument("-d", "--db", type=str, default=None, help="指定 SQLite 資料庫路徑")
    common_parser.add_argument("--keep-pipe-ctx", action="store_true", help="保留上游 Pipe 脈絡")

    parser = argparse.ArgumentParser(
        prog="moea_cli.py",
        description="經濟部 ([專案程式碼]) Pipeline-Native 命令列工具 (CGS v2.6)",
        parents=[common_parser],
    )
    subparsers = parser.add_subparsers(dest="command", help="可用子命令")

    subparsers.add_parser("version", parents=[common_parser], help="輸出 CGS 規格與工具版本")
    subparsers.add_parser("status", parents=[common_parser], help="輸出資料庫運作與資料來源真偽狀態")
    subparsers.add_parser("doctor", parents=[common_parser], help="DGS v2.0 資料庫健康自檢")
    subparsers.add_parser("hub", parents=[common_parser], help="母大腦全域註冊與統計總覽")
    subparsers.add_parser("schema", parents=[common_parser], help="輸出資料庫 Schema 地圖")
    subparsers.add_parser("udf-list", parents=[common_parser], help="列出已註冊之 SQLite 原生 UDF")

    p_sql = subparsers.add_parser("sql", parents=[common_parser], help="執行唯讀 SQL 查詢")
    p_sql.add_argument("query", help="SQL 查詢語句")

    p_pipe = subparsers.add_parser("pipe-test", parents=[common_parser], help="測試免 jq 跨模組 Pipe 解析")
    p_pipe.add_argument("target", nargs="?", default=None, help="空間標的或從 stdin 傳入")
    p_pipe.add_argument("--level", default="TOWNSHIP", choices=["TOWNSHIP", "COUNTY"], help="目標粒度")

    p_search = subparsers.add_parser("search", parents=[common_parser], help="全域 FTS5 檢索 (支援 Pipe)")
    p_search.add_argument("keyword", nargs="?", default=None, help="檢索關鍵字 (可透過 stdin 傳入)")

    args = parser.parse_args()
    db_path, _ = get_agency_db_path(args.db)

    if args.command == "version":
        info = {"project": "[專案程式碼]", "domain_code": "GOV-A09", "cgs_version": __cli_spec_version__}
        if args.json or args.stream:
            print(json.dumps(info, ensure_ascii=False))
        else:
            console.print(f"[專案程式碼] (GOV-A09) - CGS v{__cli_spec_version__}")
    elif args.command == "status":
        render_status(get_status(args.db), console, json_mode=args.json)
    elif args.command == "doctor":
        rep = get_doctor_report(args.db)
        if args.json or args.stream:
            print(json.dumps(rep, ensure_ascii=False))
        else:
            console.print(rep)
    elif args.command == "hub":
        st = get_status(args.db)
        emit_pipeline_output(st.get("modules", []), console, args.json, args.stream, args.quiet, "module_id", "註冊模組")
    elif args.command == "schema":
        print(json.dumps(get_schema(args.db), ensure_ascii=False, indent=2))
    elif args.command == "udf-list":
        udfs = [
            "ROC_TO_ISO", "PARSE_NUM", "CLEAN_STR", "VALID_TAX_ID", "COUNT_DELIMITED", "ENTITY_MD5",
            "EN_COUNTY_TO_ZH", "EXTRACT_COUNTY", "EXTRACT_TOWN", "DERIVE_ADMIN_CODE8",
            "ROAD_HIERARCHY_LEVEL", "CLASSIFY_NLSC_MARKTYPE", "PARSE_LAT", "PARSE_LON", "HAVERSINE_KM",
            "CALC_RATIO_PCT", "CALC_YOY", "LANDSLIDE_RISK_BADGE", "CLEANUP_PROGRESS_BADGE",
            "ROAD_BOTTLENECK_BADGE", "FERTILITY_ALERT_BADGE", "SHELTER_ADEQUACY_BADGE", "GOVERNANCE_RADAR_BADGE",
        ]
        emit_pipeline_output([{"udf_name": u} for u in udfs], console, args.json, args.stream, args.quiet, "udf_name", "SQLite UDFs")
    elif args.command == "sql":
        if not db_path.exists():
            console.print("[yellow]資料庫尚未初始化[/yellow]")
            return
        conn = get_connection_with_udfs(db_path, read_only=True)
        try:
            rows = [dict(r) for r in conn.execute(args.query).fetchmany(args.limit)]
        except Exception as exc:
            err = {"status": "ERROR", "error": str(exc)}
            if args.json or args.stream:
                print(json.dumps(err, ensure_ascii=False))
            else:
                console.print(f"[red]SQL 執行失敗: {exc}[/red]")
            conn.close()
            sys.exit(1)
        conn.close()
        emit_pipeline_output(rows, console, args.json, args.stream, args.quiet, title="SQL 查詢結果")
    elif args.command == "pipe-test":
        raw = resolve_pipe_inputs(args.target)
        targets = resolve_spatial_targets(raw)
        if args.level == "COUNTY":
            targets = adapt_granularity(targets, "COUNTY")
        emit_pipeline_output(targets, console, args.json, args.stream, args.quiet, "admin_code", "Pipe 解析結果")
    elif args.command == "search":
        handle_a00_search(db_path, args.keyword, args.limit, args.quiet, args.json, args.stream, console)
    else:
        parser.print_help(sys.stderr)


if __name__ == "__main__":
    main()
