"""
[metadata]
script_name = etl.py
description = e60 智慧財產權與國際貿易開放資料清洗與補充式入庫 ETL 腳本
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
    ip_count = 0
    trade_count = 0
    fts_rows = []

    files = sorted(src_p.glob("e60_*.csv")) if src_p.is_dir() else [src_p]
    for fpath in files:
        fname = fpath.name
        for idx, row in enumerate(iter_clean_csv_dicts(fpath, skip_summary=True)):
            if "trade_" in fname or "獎補助對象" in row or "補助金額" in row:
                rec = row.get("獎補助對象") or row.get("受補助單位") or row.get("公協會名稱") or next((str(v).strip() for v in row.values() if str(v or "").strip()), f"Trade_{idx}")
                gtype = "TRADE_MICE" if "mice" in fname else "TRADE_ASSOC"
                tax_id = (row.get("統一編號") or "").strip()
                gid = _stable_id(gtype, rec, tax_id, str(idx))
                amt = row.get("補助金額(元)") or row.get("補助金額") or row.get("核定金額")
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e60_trade_grants (
                        grant_id, recipient_name, tax_id, grant_type, county, approved_date, amount_ntd, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, ?, EXTRACT_COUNTY(?), ROC_TO_ISO(?), PARSE_NUM(?), ?, ?)
                    """,
                    (gid, rec, tax_id, gtype, row.get("縣市", "") or row.get("獎補助對象所在直轄市或縣市名稱", ""), row.get("核准日期", ""), amt, fname, now_ts),
                )
                trade_count += 1
                fts_rows.append(("e60", gtype.lower(), gid, rec, tax_id, json.dumps({"id": gid, "name": rec}, ensure_ascii=False)))
            else:
                rtype = "FAMOUS_TRADEMARK" if "trademark" in fname else ("PATENT_AGENT" if "agent" in fname else "INVENTION_EXAM")
                title = row.get("商標名稱") or row.get("姓名") or row.get("專利師姓名") or next((str(v).strip() for v in row.values() if str(v or "").strip()), f"IP_{idx}")
                owner = row.get("商標權人") or row.get("事務所名稱") or ""
                rid = _stable_id(rtype, title, str(idx))
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e60_ip_records (
                        record_id, title, record_type, owner_name, ref_date, payload_json, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, CLEAN_STR(?), ROC_TO_ISO(?), ?, ?, ?)
                    """,
                    (rid, title, rtype, owner, row.get("註冊日期") or row.get("登錄日期") or "", json.dumps(row, ensure_ascii=False), fname, now_ts),
                )
                ip_count += 1
                fts_rows.append(("e60", rtype.lower(), rid, title, owner, json.dumps({"id": rid, "title": title}, ensure_ascii=False)))

    if fts_rows:
        conn.execute("DELETE FROM fts_moea_global WHERE domain_code = 'e60'")
        conn.executemany(
            "INSERT INTO fts_moea_global (domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload) VALUES (?, ?, ?, ?, ?, ?)",
            fts_rows,
        )

    conn.commit()
    conn.close()

    register_submodule_metadata(db_p, "e60", "智慧財產權與國際貿易", "e60_ip_records", "1.0.0", ip_count, "SAMPLE")
    register_submodule_metadata(db_p, "e60", "智慧財產權與國際貿易", "e60_trade_grants", "1.0.0", trade_count, "SAMPLE")
    return {"status": "success", "module": "e60", "ip_records": ip_count, "trade_grants": trade_count}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="e60 智慧財產權與國際貿易 ETL")
    parser.add_argument("source_file", help="來源檔案或目錄")
    parser.add_argument("--db", dest="db_path", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.source_file, args.db_path), ensure_ascii=False, indent=2))
