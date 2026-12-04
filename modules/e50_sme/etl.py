"""
[metadata]
script_name = etl.py
description = e50 中小企業、創新與獎補助開放資料清洗與補充式入庫 ETL 腳本
category = etl
version = 3.0.0
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

src_dir = Path(__file__).resolve().parent.parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from core.moea_core import get_agency_db_path
from core.metadata_manager import register_submodule_metadata
from core.udfs import get_connection_with_udfs
from core.utils.cleaners import iter_clean_csv_dicts


def _stable_id(*parts: str) -> str:
    raw = "|".join(str(p or "").strip() for p in parts)
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]


def run_etl(
    source_file: Union[str, Path],
    db_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    src_p = Path(source_file)
    db_p = Path(db_path) if db_path else get_agency_db_path()[0]
    if not src_p.exists():
        raise FileNotFoundError(f"來源資料檔不存在: {src_p}")

    conn = get_connection_with_udfs(db_p, read_only=False)
    hub_schema = Path(__file__).resolve().parent.parent / "00_master_hub" / "schema.sql"
    if hub_schema.exists():
        conn.executescript(hub_schema.read_text(encoding="utf-8"))
    schema_p = Path(__file__).parent / "schema.sql"
    if schema_p.exists():
        conn.executescript(schema_p.read_text(encoding="utf-8"))

    now_ts = datetime.now().isoformat()
    grant_count = 0
    vendor_count = 0
    fts_rows = []

    csv_files = sorted(src_p.glob("e50_*.csv")) if src_p.is_dir() else ([src_p] if src_p.suffix == ".csv" else [])
    for fpath in csv_files:
        fname = fpath.name
        for idx, row in enumerate(iter_clean_csv_dicts(fpath, skip_summary=True)):
            if "獎補助事項" in row:
                proj = row.get("獎補助事項", "")
                rec = row.get("獎補助對象", "")
                tax_id = (row.get("統一編號") or "").strip()
                gid = _stable_id("SBIR", proj, tax_id, str(idx))
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e50_sme_grants (
                        grant_id, project_name, recipient_name, tax_id, grant_type, county, approved_date, amount_ntd, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), CLEAN_STR(?), ?, 'SBIR', EXTRACT_COUNTY(?), ROC_TO_ISO(?), PARSE_NUM(?), ?, ?)
                    """,
                    (gid, proj, rec, tax_id, row.get("獎補助對象所在直轄市或縣市名稱", ""), row.get("核准日期", ""), row.get("補助金額(元)"), fname, now_ts),
                )
                grant_count += 1
                fts_rows.append(("e50", "sbir_grant", gid, proj, rec, json.dumps({"id": gid, "name": proj}, ensure_ascii=False)))
            elif "標題名稱" in row:
                proj = row.get("標題名稱", "")
                gid = _stable_id("LOCAL", row.get("編號", ""), proj)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e50_sme_grants (
                        grant_id, project_name, grant_type, county, approved_date, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), 'LOCAL_INDUSTRY', EXTRACT_COUNTY(?), ROC_TO_ISO(?), ?, ?)
                    """,
                    (gid, proj, row.get("計畫縣市", ""), row.get("計畫年度", ""), fname, now_ts),
                )
                grant_count += 1
                fts_rows.append(("e50", "local_grant", gid, proj, row.get("計畫縣市", ""), json.dumps({"id": gid, "name": proj}, ensure_ascii=False)))
            elif "廠商名稱" in row or "組織名稱" in row:
                name = row.get("廠商名稱") or row.get("組織名稱") or ""
                vtype = "SBTR" if "廠商名稱" in row else "SOCIAL_INNOVATION"
                tax_id = (row.get("統一編號") or "").strip()
                addr = row.get("地址", "")
                vid = _stable_id(vtype, name, tax_id)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e50_sme_vendors (
                        vendor_id, org_name, vendor_type, tax_id, county, address, url, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, ?, EXTRACT_COUNTY(?), CLEAN_STR(?), ?, ?, ?)
                    """,
                    (vid, name, vtype, tax_id, row.get("縣市", "") or addr, addr, row.get("官方網站", ""), fname, now_ts),
                )
                vendor_count += 1
                fts_rows.append(("e50", vtype.lower(), vid, name, addr, json.dumps({"id": vid, "name": name}, ensure_ascii=False)))

    json_files = sorted(src_p.glob("e50_*.json")) if src_p.is_dir() else ([src_p] if src_p.suffix == ".json" else [])
    for jpath in json_files:
        try:
            data = json.loads(jpath.read_text(encoding="utf-8"))
            items = data if isinstance(data, list) else data.get("records", data.get("data", []))
            for idx, item in enumerate(items[:200]):
                if not isinstance(item, dict):
                    continue
                name = str(item.get("計畫名稱") or item.get("名稱") or item.get("title") or item.get("name") or f"Startup_{idx}")
                vid = _stable_id("YOUTH", str(idx), name)
                conn.execute(
                    "INSERT OR REPLACE INTO e50_sme_vendors (vendor_id, org_name, vendor_type, source_file, updated_at) VALUES (?, CLEAN_STR(?), 'YOUTH_STARTUP', ?, ?)",
                    (vid, name, jpath.name, now_ts),
                )
                vendor_count += 1
        except Exception as exc:
            import logging
            logging.warning("⚠️ [FALLBACK] JSON 解析失敗已略過 %s: %s", jpath.name, exc)
            continue

    if fts_rows:
        conn.execute("DELETE FROM fts_moea_global WHERE domain_code = 'e50'")
        conn.executemany(
            "INSERT INTO fts_moea_global (domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload) VALUES (?, ?, ?, ?, ?, ?)",
            fts_rows,
        )

    conn.commit()
    conn.close()

    register_submodule_metadata(db_p, "e50", "中小企業與創新", "e50_sme_grants", "1.0.0", grant_count, "SAMPLE")
    register_submodule_metadata(db_p, "e50", "中小企業與創新", "e50_sme_vendors", "1.0.0", vendor_count, "SAMPLE")
    return {"status": "success", "module": "e50", "grants": grant_count, "vendors": vendor_count}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="e50 中小企業、創新與獎補助 ETL")
    parser.add_argument("source_file", help="來源檔案或目錄")
    parser.add_argument("--db", dest="db_path", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.source_file, args.db_path), ensure_ascii=False, indent=2))
