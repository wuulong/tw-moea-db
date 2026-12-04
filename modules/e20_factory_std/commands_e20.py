"""
[metadata]
script_name = commands_e20.py
description = e20 工廠、標準與檢驗模組 CLI 查詢與統計命令
category = cli
version = 1.0.0
"""

import sqlite3
from typing import Any, Dict, List, Optional


def query_e20_entities(
    conn: sqlite3.Connection,
    keyword: Optional[str] = None,
    county: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT entity_id, entity_name, category, tax_id, county, town, address, ref_date
        FROM v_e20_factory_summary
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


def get_e20_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    fac_cnt = conn.execute("SELECT COUNT(*) FROM e20_factories").fetchone()[0]
    gv_cnt = conn.execute("SELECT COUNT(*) FROM e20_green_vendors").fetchone()[0]
    cert_cnt = conn.execute("SELECT COUNT(*) FROM e20_bsmi_cns_certs").fetchone()[0]
    return {"factories": fac_cnt, "green_vendors": gv_cnt, "certs": cert_cnt, "total": fac_cnt + gv_cnt + cert_cnt}
