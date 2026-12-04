"""
[metadata]
script_name = commands_e50.py
description = e50 中小企業、創新與獎補助模組 CLI 查詢與統計命令
category = cli
version = 1.0.0
"""

import sqlite3
from typing import Any, Dict, List, Optional


def query_e50_entities(
    conn: sqlite3.Connection,
    keyword: Optional[str] = None,
    county: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT entity_id, entity_name, category, tax_id, county, metric_val
        FROM v_e50_sme_summary
        WHERE 1=1
    """
    params: List[Any] = []
    if keyword:
        sql += " AND (entity_name LIKE ? OR tax_id LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    if county:
        sql += " AND county = ?"
        params.append(county)
    sql += " ORDER BY entity_id ASC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_e50_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    g_cnt = conn.execute("SELECT COUNT(*) FROM e50_sme_grants").fetchone()[0]
    v_cnt = conn.execute("SELECT COUNT(*) FROM e50_sme_vendors").fetchone()[0]
    return {"grants": g_cnt, "vendors": v_cnt, "total": g_cnt + v_cnt}
