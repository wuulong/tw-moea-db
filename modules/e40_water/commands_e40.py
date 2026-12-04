"""
[metadata]
script_name = commands_e40.py
description = e40 水利署水文與災防模組 CLI 查詢與統計命令
category = cli
version = 1.0.0
"""

import sqlite3
from typing import Any, Dict, List, Optional


def query_e40_stations(
    conn: sqlite3.Connection,
    keyword: Optional[str] = None,
    county: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT entity_id, entity_name, category, basin_name, county, lat, lon
        FROM v_e40_water_summary
        WHERE 1=1
    """
    params: List[Any] = []
    if keyword:
        sql += " AND (entity_name LIKE ? OR basin_name LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    if county:
        sql += " AND county = ?"
        params.append(county)
    sql += " ORDER BY entity_id ASC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_e40_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    st_cnt = conn.execute("SELECT COUNT(*) FROM e40_water_stations").fetchone()[0]
    obs_cnt = conn.execute("SELECT COUNT(*) FROM e40_water_observations").fetchone()[0]
    return {"stations": st_cnt, "observations": obs_cnt, "total": st_cnt + obs_cnt}
