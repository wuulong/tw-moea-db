"""
[metadata]
script_name = commands_e60.py
description = e60 智慧財產權與國際貿易模組 CLI 查詢與統計命令
category = cli
version = 1.0.0
"""

import sqlite3
from typing import Any, Dict, List, Optional


def query_e60_entities(
    conn: sqlite3.Connection,
    keyword: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT entity_id, entity_name, category, sub_info, ref_date, amount_ntd
        FROM v_e60_ip_trade_summary
        WHERE 1=1
    """
    params: List[Any] = []
    if keyword:
        sql += " AND (entity_name LIKE ? OR sub_info LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    sql += " ORDER BY entity_id ASC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_e60_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    ip_cnt = conn.execute("SELECT COUNT(*) FROM e60_ip_records").fetchone()[0]
    tr_cnt = conn.execute("SELECT COUNT(*) FROM e60_trade_grants").fetchone()[0]
    return {"ip_records": ip_cnt, "trade_grants": tr_cnt, "total": ip_cnt + tr_cnt}
