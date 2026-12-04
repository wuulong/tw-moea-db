# -*- coding: utf-8 -*-
"""
[metadata]
name = "status_handler"
description = "tw-moea-db CLI 狀態診斷、資料真偽檢驗與 Schema 導覽處理器"
"""

import json
import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any
from rich.console import Console

from core.moea_core import (
    __cli_spec_version__,
    get_agency_db_path,
    query_agency_base_info,
    run_dgs_doctor,
)
from core.metadata_manager import get_all_registered_modules


def get_doctor_report(custom_db: Optional[str] = None) -> Dict[str, Any]:
    """執行 DGS v2.0 資料庫健康自檢"""
    db_path, _ = get_agency_db_path(custom_db)
    return run_dgs_doctor(db_path=db_path)


def get_status(custom_db: Optional[str] = None) -> Dict[str, Any]:
    """取得資料庫運作、模組註冊、母大腦連鎖狀態與資料來源真偽審計"""
    info = query_agency_base_info("[2.16.886...]")
    db_path, db_source_desc = get_agency_db_path(custom_db)
    modules = get_all_registered_modules(db_path)

    table_counts = []
    views_list = []
    total_physical_records = 0

    if db_path.exists():
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        tables = [
            r[0]
            for r in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts%'"
            ).fetchall()
        ]
        for t in sorted(tables):
            try:
                cnt = cur.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                total_physical_records += cnt
                table_counts.append({"table": t, "count": cnt, "data_tier": "REAL"})
            except Exception:
                pass
        views_list = [
            r[0]
            for r in cur.execute("SELECT name FROM sqlite_master WHERE type='view'").fetchall()
        ]
        conn.close()

    return {
        "agency_info": info,
        "domain_code": "GOV-A09",
        "cgs_version": __cli_spec_version__,
        "db_path": str(db_path),
        "db_source": db_source_desc,
        "db_exists": db_path.exists(),
        "modules": modules,
        "tables": table_counts,
        "views": views_list,
        "total_physical_records": total_physical_records,
    }


def get_schema(custom_db: Optional[str] = None) -> Dict[str, Any]:
    """輸出資料庫 Schema 地圖"""
    db_path, _ = get_agency_db_path(custom_db)
    schema_map: Dict[str, Any] = {"db_path": str(db_path), "tables": {}, "views": []}
    if not db_path.exists():
        return schema_map
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    for (name, sql) in cur.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall():
        schema_map["tables"][name] = sql
    schema_map["views"] = [
        r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='view'").fetchall()
    ]
    conn.close()
    return schema_map


def render_status(status_data: Dict[str, Any], console: Console, json_mode: bool = False):
    """渲染狀態輸出 (Rich UI 強制隔離至 stderr)"""
    if json_mode:
        print(json.dumps(status_data, ensure_ascii=False))
        return
    console.print(f"[bold cyan]🏛️ {status_data['agency_info'].get('agency_name', '經濟部')} ({status_data['domain_code']})[/bold cyan]")
    console.print(f"   DB 路徑: {status_data['db_path']} ({status_data['db_source']})")
    console.print(f"   實體表數: {len(status_data['tables'])} | 檢視數: {len(status_data['views'])} | 總筆數: {status_data['total_physical_records']:,}")
    db_p = Path(status_data["db_path"])
    if db_p.exists():
        size_mb = db_p.stat().st_size / (1024 * 1024)
        console.print(f"   檔案大小: {size_mb:.2f} MB")

    from rich.table import Table
    tbl = Table(title="📊 各資料表筆數明細", show_lines=False)
    tbl.add_column("資料表名稱", style="cyan")
    tbl.add_column("筆數", justify="right", style="green")
    tbl.add_column("層級", style="magenta")
    for t in status_data.get("tables", []):
        name = t["table"]
        if any(name.endswith(sfx) for sfx in ("_config", "_content", "_data", "_docsize", "_idx")):
            continue
        tbl.add_row(name, f"{t['count']:,}", t.get("data_tier", "REAL"))
    console.print(tbl)

    mods = status_data.get("modules", [])
    if mods:
        mtbl = Table(title="🧩 已註冊子模組狀態 (sys_module_metadata)", show_lines=False)
        mtbl.add_column("模組", style="cyan")
        mtbl.add_column("名稱")
        mtbl.add_column("資料表")
        mtbl.add_column("入庫筆數", justify="right", style="green")
        mtbl.add_column("模式", style="yellow")
        mtbl.add_column("最近同步")
        for m in mods:
            mtbl.add_row(
                m.get("module_id", ""),
                m.get("module_name", ""),
                m.get("table_name", ""),
                f"{m.get('record_count', 0):,}",
                m.get("data_mode", ""),
                str(m.get("last_synced_at", ""))[:19],
            )
        console.print(mtbl)
