# -*- coding: utf-8 -*-
"""
[metadata]
name = "a00_handlers"
description = "tw-moea-db CLI 母大腦 (全域 FTS5 檢索) 之 Pipeline-Native 處理器"
"""

import sys
import json
from pathlib import Path
from typing import Optional
from rich.console import Console

from core.moea_core import resolve_pipe_inputs


def handle_e00_search(
    db_path: Path,
    raw_kw: Optional[str],
    limit: int,
    quiet: bool,
    json_mode: bool,
    stream_mode: bool,
    console: Console,
):
    """全域 FTS5 檢索 (支援 Pipeline-Native 多型輸入與 NDJSON 串流)"""
    keywords = resolve_pipe_inputs(raw_kw)
    if not keywords:
        console.print("[yellow]⚠️ 請提供檢索關鍵字或透過管道傳入 (如 echo '關鍵字' | python src/cli/moea_cli.py search -j)[/yellow]")
        return

    all_results = []
    for item in keywords:
        kw = (item.get("tax_id") or item.get("entity_name") or item.get("primary_name") or item.get("entity_id") or "") if isinstance(item, dict) else str(item)
        if not kw:
            continue
        from core.udfs import get_connection_with_udfs
        conn = get_connection_with_udfs(db_path, read_only=True)
        try:
            try:
                rows = conn.execute(
                    "SELECT domain_code, entity_type, entity_id, primary_name, secondary_info FROM fts_moea_global WHERE fts_moea_global MATCH ? LIMIT ?",
                    (kw, limit),
                ).fetchall()
            except Exception:
                rows = []
            if not rows:
                import logging
                logging.warning("⚠️ [FALLBACK] FTS5 MATCH 無結果或失敗，退回 LIKE 查詢: %s", kw)
                rows = conn.execute(
                    "SELECT domain_code, entity_type, entity_id, primary_name, secondary_info FROM fts_moea_global WHERE primary_name LIKE ? OR secondary_info LIKE ? LIMIT ?",
                    (f"%{kw}%", f"%{kw}%", limit),
                ).fetchall()
            results = [dict(r) for r in rows]
        finally:
            conn.close()
        if stream_mode:
            print(json.dumps({"query": kw, "results": results}, ensure_ascii=False))
            sys.stdout.flush()
        elif quiet:
            for r in results:
                print(r.get("query", ""))
        elif json_mode:
            all_results.extend(results)
        else:
            console.print(f"[bold green]🔍 檢索關鍵字 '{kw}' (命中 {len(results)} 筆)[/bold green]")

    if json_mode and not stream_mode:
        print(json.dumps(all_results, ensure_ascii=False))
