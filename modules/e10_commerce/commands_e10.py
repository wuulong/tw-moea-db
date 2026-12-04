"""
[metadata]
script_name = commands_e10.py
description = e10 商業登記與公司治理模組 CLI 查詢與統計命令
category = cli
version = 1.0.0
"""

import sqlite3
from typing import Any, Dict, List, Optional


def query_e10_entities(
    conn: sqlite3.Connection,
    keyword: Optional[str] = None,
    county: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT tax_id, entity_name, entity_kind, county, town, capital_ntd, status, setup_date
        FROM v_e10_entity_summary
        WHERE 1=1
    """
    params: List[Any] = []
    if keyword:
        sql += " AND (entity_name LIKE ? OR tax_id LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    if county:
        sql += " AND county = ?"
        params.append(county)
    sql += " ORDER BY capital_ntd DESC NULLS LAST, tax_id ASC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_e10_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    comp_cnt = conn.execute("SELECT COUNT(*) FROM e10_companies").fetchone()[0]
    biz_cnt = conn.execute("SELECT COUNT(*) FROM e10_businesses").fetchone()[0]
    return {"companies": comp_cnt, "businesses": biz_cnt, "total": comp_cnt + biz_cnt}
