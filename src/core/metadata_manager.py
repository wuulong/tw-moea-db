# -*- coding: utf-8 -*-
"""
[metadata]
name = metadata_manager.py
description = 全域子模組元資料與資料表統計登錄管理器
category = core
version = 3.0.0
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def _ensure_metadata_table(cursor: sqlite3.Cursor) -> None:
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sys_module_metadata (
            module_id TEXT NOT NULL,
            module_name TEXT NOT NULL,
            table_name TEXT NOT NULL,
            record_count INTEGER DEFAULT 0,
            data_source_state TEXT DEFAULT 'SAMPLE',
            data_mode TEXT DEFAULT 'SAMPLE',
            schema_version TEXT DEFAULT '1.0.0',
            last_synced_at TEXT DEFAULT '',
            last_updated_at TEXT DEFAULT '',
            last_updated TEXT NOT NULL,
            PRIMARY KEY (module_id, table_name)
        )
    """)
    cols = {r[1] for r in cursor.execute("PRAGMA table_info(sys_module_metadata)").fetchall()}
    for col, ddl in (
        ("data_source_state", "TEXT DEFAULT 'SAMPLE'"),
        ("data_mode", "TEXT DEFAULT 'SAMPLE'"),
        ("schema_version", "TEXT DEFAULT '1.0.0'"),
        ("last_synced_at", "TEXT DEFAULT ''"),
        ("last_updated_at", "TEXT DEFAULT ''"),
        ("last_updated", "TEXT DEFAULT ''"),
    ):
        if col not in cols:
            cursor.execute(f"ALTER TABLE sys_module_metadata ADD COLUMN {col} {ddl}")


def register_submodule_metadata(
    db_path: Path,
    module_id: str,
    module_name: str,
    table_name: str,
    schema_version: str = "1.0.0",
    record_count: Optional[int] = None,
    data_mode: str = "SAMPLE",
) -> Dict[str, Any]:
    """將子模組的運作狀態與資料表筆數登錄至 sys_module_metadata 系統表"""
    db_p = Path(db_path)
    conn = sqlite3.connect(str(db_p))
    cursor = conn.cursor()
    _ensure_metadata_table(cursor)

    if record_count is None:
        try:
            cnt_row = cursor.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()
            record_count = cnt_row[0] if cnt_row else 0
        except Exception:
            record_count = 0

    now_ts = datetime.now().isoformat()
    cursor.execute(
        """
        INSERT OR REPLACE INTO sys_module_metadata
        (module_id, module_name, table_name, record_count, data_source_state, data_mode, schema_version, last_synced_at, last_updated_at, last_updated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (module_id, module_name, table_name, record_count, data_mode, data_mode, schema_version, now_ts, now_ts, now_ts),
    )

    conn.commit()
    conn.close()

    return {
        "module_id": module_id,
        "table_name": table_name,
        "record_count": record_count,
        "data_mode": data_mode,
        "last_updated": now_ts,
    }


def get_all_registered_modules(db_path: Path) -> List[Dict[str, Any]]:
    """取得所有已註冊子模組之健康狀態與資料統計"""
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        rows = [
            dict(r)
            for r in cursor.execute(
                """
                SELECT module_id, module_name, table_name, record_count,
                       COALESCE(data_mode, 'SAMPLE') AS data_mode,
                       COALESCE(schema_version, '1.0.0') AS schema_version,
                       COALESCE(last_synced_at, last_updated) AS last_synced_at
                FROM sys_module_metadata
                ORDER BY module_id, table_name
                """
            ).fetchall()
        ]
    except sqlite3.OperationalError:
        rows = []
    finally:
        conn.close()
    return rows
