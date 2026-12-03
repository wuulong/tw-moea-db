# -*- coding: utf-8 -*-
"""
[metadata]
name = "a00_handlers"
description = "[專案程式碼] CLI 母大腦 (全域 FTS5 檢索) 之 Pipeline-Native 處理器"
"""

import sys
import json
from pathlib import Path
from typing import Optional
from rich.console import Console

from core.moea_core import resolve_pipe_inputs


def handle_a00_search(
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
    for kw in keywords:
        # TODO: 替換為實際 modules/00_master_hub/commands_00.py 的查詢函式
        results = [{"query": kw, "note": "請串接 modules/00_master_hub/commands_00.py"}]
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
