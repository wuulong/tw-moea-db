#!/usr/bin/env python3
"""
e40_river_audit.py - tw-moea-db e40 水利設施河川代碼檢查與補齊工具

功能：
1. audit: 盤點 e40_water_stations 各類型站點的 river_code 與 basin_name 缺漏狀況。
2. backfill: 透過 tw-gov-db (g30_cli.py) 取得 WRA-Civ 河川代碼與流域名稱，
   依 station_id 前綴與 station_name 關鍵字進行比對與補齊（預設 dry-run，加 --apply 寫入）。
"""

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

DEFAULT_DB = Path(__file__).resolve().parent.parent / "db" / "moea.db"
DEFAULT_G30_CLI = (
    Path(__file__).resolve().parents[4]
    / "events-2026Q3"
    / "gov-db-in"
    / "tw-gov-db"
    / "src"
    / "modules"
    / "g30_hydrology_indexer"
    / "g30_cli.py"
)


def load_g30_rivers(g30_cli_path: Path) -> List[Dict[str, str]]:
    """透過 g30_cli.py 取得 WRA-Civ 河川代碼與流域名稱清單。"""
    if not g30_cli_path.exists():
        raise FileNotFoundError(f"找不到 g30_cli.py: {g30_cli_path}")
    res = subprocess.run(
        [sys.executable, str(g30_cli_path), "search", "", "-j"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)


def ensure_river_code_column(conn: sqlite3.Connection, apply: bool) -> bool:
    """檢查 e40_water_stations 是否具備 river_code 欄位，若無且 apply=True 則新增。"""
    cols = {row[1] for row in conn.execute("PRAGMA table_info(e40_water_stations)")}
    if "river_code" in cols:
        return True
    if apply:
        conn.execute("ALTER TABLE e40_water_stations ADD COLUMN river_code TEXT DEFAULT ''")
        conn.commit()
        return True
    return False


def audit_stations(db_path: Path) -> List[Tuple[str, int, int, int]]:
    """盤點 e40_water_stations 各類型站點的 river_code 與 basin_name 缺漏數。"""
    with sqlite3.connect(db_path) as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(e40_water_stations)")}
        has_rc = "river_code" in cols
        rc_expr = (
            "SUM(CASE WHEN river_code IS NULL OR TRIM(river_code) = '' THEN 1 ELSE 0 END)"
            if has_rc
            else "COUNT(*)"
        )
        sql = f"""
            SELECT station_type,
                   COUNT(*) AS total,
                   {rc_expr} AS missing_river_code,
                   SUM(CASE WHEN basin_name IS NULL OR TRIM(basin_name) = '' THEN 1 ELSE 0 END) AS missing_basin
            FROM e40_water_stations
            GROUP BY station_type
            ORDER BY total DESC
        """
        return conn.execute(sql).fetchall()


def build_matchers(rivers: List[Dict[str, str]]) -> Tuple[Dict[str, Tuple[str, str]], List[Tuple[str, str, str]]]:
    """建立 (4碼前綴對照表, 依名稱長度降冪排列的河川名稱清單)。"""
    prefix_map: Dict[str, Tuple[str, str]] = {}
    name_list: List[Tuple[str, str, str]] = []
    for r in rivers:
        rc = (r.get("river_code") or "").strip()
        rn = (r.get("river_name") or "").strip()
        bn = (r.get("basin_name") or "").strip()
        if not rc or not bn:
            continue
        if len(rc) >= 4 and rc[:4] not in prefix_map:
            prefix_map[rc[:4]] = (rc, bn)
        if rn and len(rn) >= 2:
            name_list.append((rn, rc, bn))
    name_list.sort(key=lambda x: len(x[0]), reverse=True)
    return prefix_map, name_list


def backfill_stations(db_path: Path, g30_cli_path: Path, apply: bool = False) -> Dict[str, int]:
    """比對並補齊 e40_water_stations 的 river_code 與 basin_name。"""
    rivers = load_g30_rivers(g30_cli_path)
    prefix_map, name_list = build_matchers(rivers)

    with sqlite3.connect(db_path) as conn:
        has_rc = ensure_river_code_column(conn, apply=apply)
        select_rc = "river_code" if has_rc else "'' AS river_code"
        rows = conn.execute(
            f"SELECT station_id, station_name, {select_rc}, basin_name FROM e40_water_stations"
        ).fetchall()

        updates: List[Tuple[str, str, str]] = []
        by_prefix = 0
        by_name = 0

        for sid, sname, cur_rc, cur_bn in rows:
            if (cur_rc or "").strip() and (cur_bn or "").strip():
                continue
            matched_rc, matched_bn = "", ""

            # 1. station_id 前 4 碼比對
            if len(sid) >= 4 and sid[:4] in prefix_map:
                matched_rc, matched_bn = prefix_map[sid[:4]]
                by_prefix += 1
            else:
                # 2. station_name 關鍵字比對
                for rn, rc, bn in name_list:
                    if rn in sname:
                        matched_rc, matched_bn = rc, bn
                        by_name += 1
                        break

            if matched_rc or matched_bn:
                new_rc = (cur_rc or "").strip() or matched_rc
                new_bn = (cur_bn or "").strip() or matched_bn
                updates.append((new_rc, new_bn, sid))

        if apply and updates:
            conn.executemany(
                "UPDATE e40_water_stations SET river_code = ?, basin_name = ? WHERE station_id = ?",
                updates,
            )
            conn.commit()

    return {
        "total_rows": len(rows),
        "matched": len(updates),
        "by_prefix": by_prefix,
        "by_name": by_name,
        "applied": int(apply),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="e40 水利設施河川代碼檢查與補齊工具")
    parser.add_argument("action", choices=["audit", "backfill"], nargs="?", default="audit")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="moea.db 路徑")
    parser.add_argument("--g30-cli", type=Path, default=DEFAULT_G30_CLI, help="g30_cli.py 路徑")
    parser.add_argument("--apply", action="store_true", help="實際寫入資料庫（預設為 dry-run）")
    args = parser.parse_args()

    if args.action == "audit":
        rows = audit_stations(args.db)
        print(f"{'station_type':<28} {'total':>7} {'miss_rc':>8} {'miss_basin':>10}")
        print("-" * 57)
        for st, tot, m_rc, m_bn in rows:
            print(f"{st:<28} {tot:>7} {m_rc:>8} {m_bn:>10}")
    elif args.action == "backfill":
        summary = backfill_stations(args.db, args.g30_cli, apply=args.apply)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
