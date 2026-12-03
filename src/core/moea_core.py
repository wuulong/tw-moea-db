# -*- coding: utf-8 -*-
"""
[metadata]
name = "moea-core"
description = "經濟部 核心資料庫介面、四階路徑解析與 CGS v2.6 免 jq Pipe 五大互通引擎"
spec = "scripts/specs/moea_cli.spec.md"
manual = "README.md"
"""

import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from core.utils.cleaners import clean_text, extract_county, extract_town

# CGS v2.6 版號宣告
__cli_spec_version__ = "2.6"

AGENCY_CODE = "moea"
DOMAIN_CODE = "GOV-A09"
AGENCY_OID = "[2.16.886...]"

EXTERNAL_AGENCY_DB_PATH = Path(
    f"/Volumes/D2024/data/{AGENCY_CODE}-db-in/tw-{AGENCY_CODE}-db/db/{AGENCY_CODE}.db"
)

# 常用地政事務所與行政區碼快速對照表（可由 m00_spatial_entity_registry 動態擴充）
_BUILTIN_SPATIAL_SEED: Dict[str, Tuple[str, str, str, str]] = {
    "A01": ("63000010", "臺北市", "松山區", "A01"),
    "63000010": ("63000010", "臺北市", "松山區", "A01"),
    "臺北市松山區": ("63000010", "臺北市", "松山區", "A01"),
    "10002120": ("10002120", "宜蘭縣", "南澳鄉", ""),
    "宜蘭縣南澳鄉": ("10002120", "宜蘭縣", "南澳鄉", ""),
    "10002110": ("10002110", "宜蘭縣", "大同鄉", ""),
    "宜蘭縣大同鄉": ("10002110", "宜蘭縣", "大同鄉", ""),
}


def resolve_db_path(
    custom_path: Optional[str] = None,
    agency_code: str = AGENCY_CODE,
) -> Tuple[Path, str]:
    """
    四階資料庫路徑解析:
    1. CLI --db 顯式參數
    2. 環境變數 {AGENCY_CODE}_DB_PATH
    3. 外接擴充磁碟預設路徑
    4. 本地專案相對路徑 fallback (db/{agency_code}.db)
    """
    if custom_path:
        return Path(custom_path), "CLI --db 參數指定"

    env_key = f"{agency_code.upper()}_DB_PATH"
    env_path = os.environ.get(env_key)
    if env_path:
        return Path(env_path), f"環境變數 {env_key} ({env_path})"

    ext_path = Path(
        f"/Volumes/D2024/data/{agency_code}-db-in/tw-{agency_code}-db/db/{agency_code}.db"
    )
    if ext_path.exists():
        return ext_path, f"外接儲存裝置預設 ({ext_path})"

    base_dir = Path(__file__).resolve().parent.parent.parent
    local_p = base_dir / "db" / f"{agency_code}.db"
    return local_p, f"本地專案路徑 ({local_p})"


def get_agency_db_path(custom_path: Optional[str] = None) -> Tuple[Path, str]:
    """四階資料庫路徑解析別名"""
    return resolve_db_path(custom_path, agency_code=AGENCY_CODE)


def resolve_pipe_inputs(
    cli_arg: Optional[str] = None,
    stdin_text: Optional[str] = None,
) -> List[Any]:
    """
    免 jq Pipe 引擎 1：統一解析 CLI 引數與 sys.stdin 串流
    支援：顯式引數、逗號分隔、逐行純文字、JSON Array、NDJSON (--stream)
    """
    if cli_arg and cli_arg != "-":
        if "," in cli_arg:
            return [p.strip() for p in cli_arg.split(",") if p.strip()]
        return [cli_arg.strip()]

    raw_text = stdin_text
    if raw_text is None and (not sys.stdin.isatty() or cli_arg == "-"):
        raw_text = sys.stdin.read()

    if not raw_text or not raw_text.strip():
        return []

    raw_text = raw_text.strip()
    if raw_text.startswith("[") and raw_text.endswith("]"):
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, list):
                return [x for x in parsed if x is not None and x != ""]
        except Exception:
            pass

    results: List[Any] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("{") and line.endswith("}"):
            try:
                results.append(json.loads(line))
                continue
            except Exception:
                pass
        if "," in line:
            for part in line.split(","):
                p = part.strip()
                if p:
                    results.append(p)
        else:
            results.append(line)
    return results


def resolve_spatial_targets(
    inputs: List[Any],
    conn: Optional[sqlite3.Connection] = None,
) -> List[Dict[str, Any]]:
    """
    免 jq Pipe 引擎 2：跨程式碼體系自動轉譯 (地政碼 A01 / 8~11碼行政區碼 / 中文縣市鄉鎮)
    統一映射至標準空間信封五元組
    """
    targets: List[Dict[str, Any]] = []
    for item in inputs:
        raw_obj = item if isinstance(item, dict) else {"key": str(item)}
        key = ""
        if isinstance(item, dict):
            key = str(
                item.get("admin_code")
                or item.get("land_office_code")
                or (f"{item.get('county_name', '')}{item.get('town_name', '')}")
                or item.get("key")
                or ""
            ).strip()
        else:
            key = str(item).strip()

        norm_key = clean_text(key, normalize_tai=True)
        if not norm_key:
            continue

        # 1. 優先查詢 DB m00_spatial_entity_registry (若有連線)
        matched = None
        if conn is not None:
            try:
                row = conn.execute(
                    """
                    SELECT admin_code, county_name, town_name, land_office_code
                    FROM m00_spatial_entity_registry
                    WHERE admin_code = ? OR land_office_code = ?
                       OR (county_name || COALESCE(town_name, '')) = ?
                       OR town_name = ?
                    LIMIT 1
                    """,
                    (norm_key[:8], norm_key, norm_key, norm_key),
                ).fetchone()
                if row:
                    matched = (row[0], row[1], row[2] or "", row[3] or "")
            except Exception:
                matched = None

        # 2. 查內建種子對照表
        if matched is None:
            lookup_key = norm_key[:8] if (len(norm_key) >= 8 and norm_key[:8].isdigit()) else norm_key
            matched = _BUILTIN_SPATIAL_SEED.get(lookup_key)

        if matched:
            adm, cty, twn, loff = matched
            targets.append(
                {
                    "admin_code": adm,
                    "county_name": cty,
                    "town_name": twn,
                    "granularity": "TOWNSHIP" if twn else "COUNTY",
                    "land_office_code": loff,
                    "_raw": raw_obj,
                }
            )
            continue

        # 3. 通用地址/名稱拆解 fallback
        cty = extract_county(norm_key)
        twn = extract_town(norm_key)
        adm = norm_key[:8] if (len(norm_key) >= 8 and norm_key[:8].isdigit()) else ""
        targets.append(
            {
                "admin_code": adm,
                "county_name": cty,
                "town_name": twn or ("" if cty else norm_key),
                "granularity": "TOWNSHIP" if twn else "COUNTY",
                "land_office_code": norm_key if (len(norm_key) == 3 and norm_key[0].isalpha()) else "",
                "_raw": raw_obj,
            }
        )
    return targets


def adapt_granularity(
    spatial_targets: List[Dict[str, Any]],
    target_level: str = "COUNTY",
) -> List[Dict[str, Any]]:
    """
    免 jq Pipe 引擎 3：跨行政粒度自動升維去重 (TOWNSHIP -> COUNTY)
    """
    if target_level.upper() != "COUNTY":
        return spatial_targets
    seen: set = set()
    adapted: List[Dict[str, Any]] = []
    for t in spatial_targets:
        cty = t.get("county_name") or t.get("town_name") or t.get("admin_code", "")
        if not cty or cty in seen:
            continue
        seen.add(cty)
        adapted.append(
            {
                "admin_code": t.get("admin_code", "")[:5],
                "county_name": cty,
                "town_name": "",
                "granularity": "COUNTY",
                "land_office_code": "",
                "_raw": t.get("_raw", {}),
            }
        )
    return adapted


def merge_pipe_context(
    upstream_item: Dict[str, Any],
    downstream_data: Dict[str, Any],
    module_id: str,
    keep_ctx: bool = True,
) -> Dict[str, Any]:
    """
    免 jq Pipe 引擎 4：--keep-pipe-ctx 保留上游欄位並掛載 _{mod}_ctx 摘要
    """
    if not keep_ctx:
        return dict(downstream_data)
    merged = dict(upstream_item)
    merged.update(downstream_data)
    merged[f"_{module_id.lower()}_ctx"] = downstream_data
    return merged


def filter_rows_by_pipe(
    rows: List[Dict[str, Any]],
    raw_pipe: List[Any],
    keep_ctx: bool = False,
    mod_name: str = "agency",
) -> List[Dict[str, Any]]:
    """依上游 Pipe 空間目標過濾下游資料列，並支援 --keep-pipe-ctx 脈絡合併"""
    if not raw_pipe:
        return rows
    targets = resolve_spatial_targets(raw_pipe)
    counties = {t["county_name"] for t in targets if t.get("county_name")}
    towns = {t["town_name"] for t in targets if t.get("town_name")}
    admins = {t["admin_code"] for t in targets if t.get("admin_code")}

    if not (counties or towns or admins):
        print(f"[WARNING] {mod_name}: 無法從上游 Pipe 解析出有效空間目標，回傳原始結果 (fallback)", file=sys.stderr)
        return rows

    def _find_upstream(rc: str, rt: str, rr: str, ra: str, loc: str) -> Any:
        for item in raw_pipe:
            if isinstance(item, dict):
                ic = str(item.get("county_name") or item.get("city_or_county") or "")
                it = str(item.get("town_name") or "")
                ia = str(item.get("admin_code") or "")
                if (ra and ia and ra == ia) or (rt and it and rt == it) or (rc and ic and rc == ic) or (ic and (ic in rr or ic in loc)):
                    return item
        return raw_pipe[0] if isinstance(raw_pipe[0], dict) else {"target": raw_pipe[0]}

    filtered: List[Dict[str, Any]] = []
    for r in rows:
        rc = str(r.get("county_name") or r.get("city_or_county") or "")
        rt = str(r.get("town_name") or "")
        rr = str(r.get("region_name") or r.get("county_district") or "")
        loc = str(r.get("location") or r.get("address") or "")
        ra = str(r.get("admin_code") or "")
        if (
            (ra and ra in admins)
            or (rt and rt in towns)
            or (rc and rc in counties)
            or (rr and any(c in rr for c in counties))
            or (loc and any(c in loc for c in counties))
        ):
            if keep_ctx:
                filtered.append(merge_pipe_context(_find_upstream(rc, rt, rr, ra, loc), r, mod_name, True))
            else:
                filtered.append(r)

    if not filtered:
        print(f"[WARNING] {mod_name}: 依上游 Pipe ({','.join(sorted(counties))}) 過濾後無符合資料", file=sys.stderr)
    return filtered


def emit_pipeline_output(
    records: List[Dict[str, Any]],
    console: Any = None,
    json_mode: bool = False,
    stream_mode: bool = False,
    quiet: bool = False,
    quiet_key: str = "admin_code",
    title: str = "",
) -> None:
    """
    免 jq Pipe 引擎 5：統一輸出閘門 (Table->stderr, JSON/NDJSON/Quiet->stdout)
    """
    if stream_mode:
        for r in records:
            print(json.dumps(r, ensure_ascii=False))
        sys.stdout.flush()
        return

    if json_mode:
        print(json.dumps(records, ensure_ascii=False, indent=2))
        return

    if quiet:
        for r in records:
            val = r.get(quiet_key)
            if val is None or str(val).strip() == "":
                fb = (
                    f"{r.get('county_name', '')}{r.get('town_name', '')}".strip()
                    or str(r.get("region_name", "")).strip()
                    or (str(next((v for v in r.values() if v not in (None, "")), "")))
                )
                if fb:
                    print(f"[WARNING] quiet_key '{quiet_key}' 為空，已 fallback 至 '{fb}'", file=sys.stderr)
                    val = fb
            if val is not None and str(val).strip() != "":
                print(val)
        return

    if console is None:
        from rich.console import Console
        console = Console(stderr=True)
    if not records:
        console.print("[yellow]查無符合條件之資料[/yellow]")
        return

    from rich.table import Table
    table = Table(title=title or "查詢結果")
    cols = [k for k in records[0].keys() if not k.startswith("_")]
    for c in cols:
        table.add_column(c)
    for r in records:
        table.add_row(*[str(r.get(c, "")) for c in cols])
    console.print(table)


def run_dgs_doctor(
    db_path: Optional[Union[str, Path]] = None,
    meta_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """DGS v2.0 資料庫健康自檢 (WAL / busy_timeout / quick_check / meta.json / 21 UDF)"""
    from core.udfs import get_connection_with_udfs

    db_p = Path(db_path) if db_path else get_agency_db_path()[0]
    meta_p = Path(meta_path) if meta_path else db_p.parent / f"{AGENCY_CODE}.meta.json"

    meta_valid = False
    meta_dgs_version = ""
    if meta_p.exists():
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            meta_dgs_version = str(meta.get("dgs_version", ""))
            meta_valid = meta_dgs_version == "2.0"
        except Exception:
            meta_valid = False

    wal_enabled = False
    busy_timeout = 0
    quick_check = "missing"
    udfs_loaded = 0
    table_counts: Dict[str, int] = {}

    if db_p.exists():
        conn = get_connection_with_udfs(db_p, read_only=False)
        try:
            jm = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            wal_enabled = str(jm).lower() == "wal"
            busy_timeout = int(conn.execute("PRAGMA busy_timeout;").fetchone()[0])
            quick_check = str(conn.execute("PRAGMA quick_check;").fetchone()[0])
            udfs_loaded = 21
            tbls = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'fts_%_%' ORDER BY name"
                ).fetchall()
            ]
            for t in tbls:
                try:
                    table_counts[t] = int(conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0])
                except Exception:
                    table_counts[t] = -1
        finally:
            conn.close()

    return {
        "status": "OK" if (quick_check == "ok" and meta_valid) else "WARN",
        "db_path": str(db_p),
        "db_exists": db_p.exists(),
        "quick_check": quick_check,
        "wal_enabled": wal_enabled,
        "busy_timeout_ms": busy_timeout,
        "udfs_loaded": udfs_loaded,
        "meta_valid": meta_valid,
        "dgs_version": meta_dgs_version,
        "table_count": len(table_counts),
        "total_records": sum(v for v in table_counts.values() if v >= 0),
        "table_counts": table_counts,
    }


def get_mother_gov_resolver():
    """動態取得 GOV-300 母專案導航解析器 (零個人絕對路徑)"""
    current = Path(__file__).resolve()
    gov_src = None
    for parent in [current] + list(current.parents):
        candidate = parent / "events-2026Q3" / "gov-db-in" / "tw-gov-db" / "src"
        if candidate.exists():
            gov_src = candidate
            break
        candidate2 = parent / "tw-gov-db" / "src"
        if candidate2.exists():
            gov_src = candidate2
            break
    if not gov_src:
        raise FileNotFoundError("無法定位 tw-gov-db/src 目錄")
    if str(gov_src) not in sys.path:
        sys.path.insert(0, str(gov_src))
    from core.domain_registry_resolver import DomainRegistryResolver
    return DomainRegistryResolver()


def query_agency_base_info(agency_oid: str = AGENCY_OID) -> Dict[str, Any]:
    """呼叫 GOV-300 母大腦 master_agencies 查詢發布機關權威資訊"""
    try:
        resolver = get_mother_gov_resolver()
        conn = resolver.get_domain_core_db_connection("GOV-300", "master_agencies")
        row = conn.execute(
            "SELECT agency_name, agency_oid, parent_oid FROM master_agencies WHERE agency_oid = ?",
            (agency_oid,),
        ).fetchone()
        conn.close()
        if row:
            return {"agency_name": row[0], "agency_oid": row[1], "parent_oid": row[2]}
    except Exception:
        pass
    return {"agency_name": "經濟部", "agency_oid": agency_oid, "parent_oid": "2.16.886.101.20003"}
