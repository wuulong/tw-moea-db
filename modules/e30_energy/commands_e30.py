"""
[metadata]
script_name = commands_e30.py
description = e30 能源、油氣與節能模組 CLI 查詢與統計命令
category = cli
version = 1.0.0
"""

import sqlite3
from typing import Any, Dict, List, Optional


def query_e30_entities(
    conn: sqlite3.Connection,
    keyword: Optional[str] = None,
    county: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT entity_id, entity_name, category, county, address, extra_info
        FROM v_e30_energy_overview
        WHERE 1=1
    """
    params: List[Any] = []
    if keyword:
        sql += " AND (entity_name LIKE ? OR address LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    if county:
        sql += " AND county = ?"
        params.append(county)
    sql += " ORDER BY entity_id ASC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_e30_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    s_cnt = conn.execute("SELECT COUNT(*) FROM e30_energy_stats").fetchone()[0]
    v_cnt = conn.execute("SELECT COUNT(*) FROM e30_energy_vendors").fetchone()[0]
    l_cnt = conn.execute("SELECT COUNT(*) FROM e30_energy_labels").fetchone()[0]
    return {"stats": s_cnt, "vendors": v_cnt, "labels": l_cnt, "total": s_cnt + v_cnt + l_cnt}
