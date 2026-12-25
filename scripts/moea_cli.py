from pathlib import Path
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: moea_cli.py
title: 經濟部 (tw-moea-db / GOV-A09) 官方 CLI 工具
description: 符合 CGS v2.6 (Pipeline-Native) 與 DGS v2.0 規範之開放資料庫命令列工具。
category: cli
spec: scripts/specs/moea_cli.spec.md
manual: README.md
dependencies: rich
cgs_version: 2.6
"""


# --- HACP Layered Schema Hook (Dynamic Reflection) ---
def _hacp_layered_schema_hook() -> None:
    import argparse as _ap
    import json as _json
    import sys as _sys
    if len(_sys.argv) < 2 or _sys.argv[1] != "schema":
        return
    if "--json" not in _sys.argv and "-j" not in _sys.argv:
        return

    _cli = Path(__file__).stem
    _ver = "1.0.0"
    _args = [a for a in _sys.argv[2:] if not a.startswith("-")]
    _want_all = "--all" in _sys.argv

    def _extract(parser: _ap.ArgumentParser, prefix: str = "") -> dict:
        cmds = {}
        for action in getattr(parser, "_actions", []):
            if isinstance(action, _ap._SubParsersAction):
                for name, subp in action.choices.items():
                    full_name = f"{prefix}.{name}" if prefix else name
                    summary = subp.description or ""
                    for ca in getattr(action, "_choices_actions", []):
                        if ca.dest == name and ca.help:
                            summary = ca.help
                            break
                    props, req = {}, []
                    for a in getattr(subp, "_actions", []):
                        if isinstance(a, (_ap._HelpAction, _ap._SubParsersAction)):
                            continue
                        pname = a.dest
                        ptype = "string"
                        if a.type is int:
                            ptype = "integer"
                        elif a.type is float:
                            ptype = "number"
                        elif isinstance(a, (_ap._StoreTrueAction, _ap._StoreFalseAction)):
                            ptype = "boolean"
                        props[pname] = {"type": ptype, "description": a.help or ""}
                        if getattr(a, "required", False):
                            req.append(pname)
                    cmds[full_name] = (summary, props, req)
                    if any(isinstance(a, _ap._SubParsersAction) for a in getattr(subp, "_actions", [])):
                        cmds.update(_extract(subp, full_name))
        return cmds

    def _dynamic_parse(self, args=None, namespace=None):
        _cmds = _extract(self)
        if _args:
            _sub = _args[0]
            if _sub not in _cmds:
                print(_json.dumps({"error": f"找不到子命令: {_sub}", "cli": _cli}, ensure_ascii=False, indent=2))
                _sys.exit(1)
            _desc, _props, _req = _cmds[_sub]
            _ex = {"subcommand": _sub}
            for _rk in _req:
                _ex[_rk] = f"<{_rk}>"
            print(_json.dumps({"cli": _cli, "subcommand": _sub, "description": _desc, "input_schema": {"type": "object", "properties": _props, "required": _req}, "example": _ex}, ensure_ascii=False, indent=2))
            _sys.exit(0)
        if _want_all:
            _all = {k: {"cli": _cli, "subcommand": k, "description": v[0], "input_schema": {"type": "object", "properties": v[1], "required": v[2]}} for k, v in _cmds.items()}
            print(_json.dumps({"cli": _cli, "version": _ver, "subcommands": _all}, ensure_ascii=False, indent=2))
            _sys.exit(0)
        print(_json.dumps({"cli": _cli, "version": _ver, "subcommands": [{"name": k, "summary": v[0]} for k, v in _cmds.items()]}, ensure_ascii=False, indent=2))
        _sys.exit(0)

    _ap.ArgumentParser.parse_args = _dynamic_parse
# --- End HACP Layered Schema Hook ---

_hacp_layered_schema_hook()
import argparse
import json
import sys
from pathlib import Path
from rich.console import Console

# 顯式宣告 CGS 規格版號
__cli_spec_version__ = "2.6"

src_dir = Path(__file__).resolve().parent.parent / "src"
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
from cli.handlers.e00_handlers import handle_e00_search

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
        description="經濟部 (tw-moea-db) Pipeline-Native 命令列工具 (CGS v2.6)",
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

    p_syn = subparsers.add_parser("synergy", parents=[common_parser], help="產生跨部會協同查詢標準 Payload (GOV-A09 -> 他部會)")
    p_syn.add_argument("tax_id", help="統一編號 (8碼)")

    mod_views = {
        "e10": ("v_e10_entity_summary", "entity_name", "商業登記與公司治理查詢"),
        "e20": ("v_e20_factory_summary", "entity_name", "工廠、標準與檢驗查詢"),
        "e30": ("v_e30_energy_overview", "entity_name", "能源、油氣與節能查詢"),
        "e40": ("v_e40_water_summary", "entity_name", "水利署水文與災防查詢"),
        "e50": ("v_e50_sme_summary", "entity_name", "中小企業與創新查詢"),
        "e60": ("v_e60_ip_trade_summary", "entity_name", "智慧財產權與國際貿易查詢"),
    }
    for m_cmd, (_, _, m_help) in mod_views.items():
        pm = subparsers.add_parser(m_cmd, parents=[common_parser], help=m_help)
        pm.add_argument("keyword", nargs="?", default=None, help="篩選關鍵字")
        if m_cmd in ("e10", "e20", "e30", "e40", "e50"):
            pm.add_argument("--county", default=None, help="依縣市篩選")
        if m_cmd in ("e20", "e30", "e60"):
            pm.add_argument("--type", dest="category", default=None, help="依類別篩選")
        if m_cmd == "e10":
            pm.add_argument("--min-capital", type=float, default=None, help="最低資本額 (元)")
        if m_cmd == "e40":
            pm.add_argument("--basin", default=None, help="依流域名稱篩選")
        if m_cmd in ("e50", "e60"):
            pm.add_argument("--min-amount", type=float, default=None, help="最低補助金額 (元)")

    args = parser.parse_args()
    if "-j" in sys.argv or "--json" in sys.argv:
        args.json = True
    if not getattr(args, "db", None):
        for flag in ("-d", "--db"):
            if flag in sys.argv:
                idx = sys.argv.index(flag)
                if idx + 1 < len(sys.argv):
                    args.db = sys.argv[idx + 1]
                    break
    db_path, _ = get_agency_db_path(args.db)

    if args.command == "version":
        info = {"project": "tw-moea-db", "domain_code": "GOV-A09", "cgs_version": __cli_spec_version__}
        if args.json or args.stream:
            print(json.dumps(info, ensure_ascii=False))
        else:
            console.print(f"tw-moea-db (GOV-A09) - CGS v{__cli_spec_version__}")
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
        handle_e00_search(db_path, args.keyword, args.limit, args.quiet, args.json, args.stream, console)
    elif args.command == "synergy":
        if not db_path.exists():
            console.print("[yellow]資料庫尚未初始化[/yellow]")
            return
        hub_dir = Path(__file__).resolve().parent.parent / "modules" / "00_master_hub"
        if str(hub_dir) not in sys.path:
            sys.path.insert(0, str(hub_dir))
        from commands_00 import build_cross_ministry_payload
        conn = get_connection_with_udfs(db_path, read_only=True)
        try:
            payload = build_cross_ministry_payload(conn, args.tax_id)
        finally:
            conn.close()
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif args.command in mod_views:
        view_name, name_col, title = mod_views[args.command]
        if not db_path.exists():
            console.print("[yellow]資料庫尚未初始化[/yellow]")
            return
        conn = get_connection_with_udfs(db_path, read_only=True)
        try:
            keywords = resolve_pipe_inputs(getattr(args, "keyword", None))
            cols = {r[1] for r in conn.execute(f"PRAGMA table_info({view_name})").fetchall()}
            has_tax = "tax_id" in cols
            extra_conds, extra_params = [], []
            if getattr(args, "county", None) and "county" in cols:
                extra_conds.append("county = ?")
                extra_params.append(args.county)
            if getattr(args, "category", None) and "category" in cols:
                extra_conds.append("category = ?")
                extra_params.append(args.category)
            if getattr(args, "min_capital", None) is not None and "capital_ntd" in cols:
                extra_conds.append("capital_ntd >= ?")
                extra_params.append(args.min_capital)
            if getattr(args, "basin", None) and "basin_name" in cols:
                extra_conds.append("basin_name LIKE ?")
                extra_params.append(f"%{args.basin}%")
            if getattr(args, "min_amount", None) is not None:
                amt_col = "metric_val" if "metric_val" in cols else ("amount_ntd" if "amount_ntd" in cols else "")
                if amt_col:
                    extra_conds.append(f"{amt_col} >= ?")
                    extra_params.append(args.min_amount)

            rows = []
            if keywords:
                for item in keywords:
                    kw = (item.get("tax_id") or item.get("entity_name") or item.get("primary_name") or item.get("entity_id") or "") if isinstance(item, dict) else str(item)
                    if not kw:
                        continue
                    kw_cond = f"({name_col} LIKE ? OR tax_id = ?)" if has_tax else f"{name_col} LIKE ?"
                    kw_params = [f"%{kw}%", kw] if has_tax else [f"%{kw}%"]
                    where_sql = " AND ".join([kw_cond] + extra_conds)
                    rows.extend(dict(r) for r in conn.execute(f"SELECT * FROM {view_name} WHERE {where_sql} LIMIT ?", kw_params + extra_params + [args.limit]).fetchall())
            else:
                where_sql = ("WHERE " + " AND ".join(extra_conds)) if extra_conds else ""
                rows = [dict(r) for r in conn.execute(f"SELECT * FROM {view_name} {where_sql} LIMIT ?", extra_params + [args.limit]).fetchall()]
        finally:
            conn.close()
        emit_pipeline_output(rows, console, args.json, args.stream, args.quiet, name_col, title)
    else:
        parser.print_help(sys.stderr)


if __name__ == "__main__":
    main()
