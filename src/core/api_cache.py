#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
內政部免申請 Key 公開 API Read-Through Cache 模組
提供 Local-First 查詢：本地快取命中直接回傳；缺漏或過期時才穿透呼叫外部 API 並自動寫回快取。
"""

import json
import sqlite3
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


def _ensure_cache_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sys_api_cache (
            cache_key TEXT PRIMARY KEY,
            provider TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            ttl_seconds INTEGER NOT NULL DEFAULT 86400
        )
    """)
    conn.commit()


def fetch_with_cache(
    db_path: Path,
    cache_key: str,
    provider: str,
    url: str,
    ttl_seconds: int = 86400,
    force_refresh: bool = False,
    timeout: int = 15,
) -> Dict[str, Any]:
    """Read-Through Cache 核心：先查本地 SQLite，缺漏或過期才打公開 API 並寫回快取。"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        _ensure_cache_table(conn)
        now_dt = datetime.now(timezone.utc)

        if not force_refresh:
            row = conn.execute(
                "SELECT payload_json, fetched_at, ttl_seconds FROM sys_api_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if row:
                fetched_dt = datetime.fromisoformat(row["fetched_at"])
                age = (now_dt - fetched_dt).total_seconds()
                if age < row["ttl_seconds"]:
                    return {
                        "from_cache": True,
                        "cache_key": cache_key,
                        "provider": provider,
                        "fetched_at": row["fetched_at"],
                        "data": json.loads(row["payload_json"]),
                    }

        req = urllib.request.Request(
            url,
            headers={"User-Agent": "tw-moea-db/0.2 (CGS-v2.6 Read-Through-Cache)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace").strip()

        # 支援 JSON 或 XML (如 NLSC TownVillagePointQuery 回傳 XML)
        if raw_text.startswith("{") or raw_text.startswith("["):
            parsed: Any = json.loads(raw_text)
        elif raw_text.startswith("<"):
            root = ET.fromstring(raw_text)
            parsed = {child.tag: (child.text or "").strip() for child in root}
        else:
            parsed = {"raw": raw_text}

        now_iso = now_dt.isoformat()
        conn.execute(
            """
            INSERT OR REPLACE INTO sys_api_cache (
                cache_key, provider, endpoint, payload_json, fetched_at, ttl_seconds
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (cache_key, provider, url, json.dumps(parsed, ensure_ascii=False), now_iso, ttl_seconds),
        )
        conn.commit()
        return {
            "from_cache": False,
            "cache_key": cache_key,
            "provider": provider,
            "fetched_at": now_iso,
            "data": parsed,
        }
    finally:
        conn.close()


def fetch_nlsc_village_by_point(
    db_path: Path,
    lon: float,
    lat: float,
    ttl_seconds: int = 2592000,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """透過國土測繪中心免 Key API (TownVillagePointQuery) 以經緯度反查縣市鄉鎮村里代碼。"""
    url = f"https://api.nlsc.gov.tw/other/TownVillagePointQuery/{lon}/{lat}/4326"
    cache_key = f"nlsc:point:{round(lon, 5)}:{round(lat, 5)}"
    return fetch_with_cache(
        db_path=db_path,
        cache_key=cache_key,
        provider="nlsc",
        url=url,
        ttl_seconds=ttl_seconds,
        force_refresh=force_refresh,
    )


def fetch_ris_opendata(
    db_path: Path,
    dataset_id: str = "ODRP005",
    yyyymm: str = "11312",
    page: int = 1,
    ttl_seconds: int = 604800,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """透過內政部戶政司免 Key OpenData API 查詢指定年月統計資料。"""
    url = f"https://www.ris.gov.tw/rs-opendata/api/v1/datastore/{dataset_id}/{yyyymm}?page={page}"
    cache_key = f"ris:{dataset_id}:{yyyymm}:p{page}"
    return fetch_with_cache(
        db_path=db_path,
        cache_key=cache_key,
        provider="ris",
        url=url,
        ttl_seconds=ttl_seconds,
        force_refresh=force_refresh,
    )
