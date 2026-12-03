# -*- coding: utf-8 -*-
"""
[metadata]
spec = "MASTER_HUB_SPECIFICATION.md"
manual = "README.md"
module = "00_master_hub"
"""

import sys
import json
import sqlite3
from pathlib import Path
from typing import Dict, Any, List

def search_global_entities(db_path: Path, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
    """透過全域 FTS5 倒排索引檢索跨模組實體 (支援 unicode61 前綴搜尋與 LIKE 降級相容)"""
    if not db_path.exists() or not keyword:
        return []
        
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    clean_kw = keyword.replace('"', '').replace("'", "").strip()
    fts_query = f'"{clean_kw}"*'
    
    # 動態取得資料表名
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'fts_%_global' LIMIT 1")
    row = cursor.fetchone()
    table_name = row[0] if row else "fts_moea_global"
    
    query_sql = f"""
        SELECT domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload,
               rank
        FROM {table_name}
        WHERE {table_name} MATCH ?
        ORDER BY rank
        LIMIT ?
    """
    try:
        cursor.execute(query_sql, (fts_query, limit))
        rows = [dict(r) for r in cursor.fetchall()]
        if not rows:
            like_sql = f"""
                SELECT domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload, 0 as rank
                FROM {table_name}
                WHERE primary_name LIKE ? OR secondary_info LIKE ?
                LIMIT ?
            """
            cursor.execute(like_sql, (f"%{clean_kw}%", f"%{clean_kw}%", limit))
            rows = [dict(r) for r in cursor.fetchall()]
    except sqlite3.OperationalError:
        rows = []
    finally:
        conn.close()
        
    return rows
