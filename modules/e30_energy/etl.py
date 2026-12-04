"""
[metadata]
script_name = etl.py
description = e30 能源、油氣與節能開放資料清洗與補充式入庫 ETL 腳本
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
    stat_count = 0
    vendor_count = 0
    label_count = 0
    fts_rows = []

    files = sorted(src_p.glob("e30_*.csv")) if src_p.is_dir() else [src_p]
    for fpath in files:
        fname = fpath.name
        for row in iter_clean_csv_dicts(fpath, skip_summary=True):
            if "日期(年/月)" in row or "年" in row or "年月" in row:
                period = (row.get("日期(年/月)") or row.get("年月") or row.get("年") or "").strip()
                if not period:
                    continue
                mtype = "CRUDE_IMPORT" if "crude" in fname else ("GAS_MONTHLY" if "monthly" in fname else "GAS_YEARLY")
                total_key = next((k for k in row if "合計" in k or "總計" in k), None)
                total_val = row.get(total_key) if total_key else None
                sid = _stable_id(mtype, period)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e30_energy_stats (
                        stat_id, period_iso, metric_type, unit, total_val, payload_json, source_file, updated_at
                    ) VALUES (?, ROC_TO_ISO(?), ?, ?, PARSE_NUM(?), ?, ?, ?)
                    """,
                    (sid, period, mtype, row.get("單位", ""), total_val, json.dumps(row, ensure_ascii=False), fname, now_ts),
                )
                stat_count += 1
            elif "產品型號" in row:
                model = row.get("產品型號", "")
                comp = row.get("標示使用公司", "")
                lid = (row.get("合約編號") or "").strip() or _stable_id("LABEL", model, comp)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e30_energy_labels (
                        label_id, product_model, brand, company_name, annual_kwh, start_date, end_date, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), CLEAN_STR(?), CLEAN_STR(?), PARSE_NUM(?), ROC_TO_ISO(?), ROC_TO_ISO(?), ?, ?)
                    """,
                    (lid, model, row.get("商標名稱", ""), comp, row.get("年耗電量(度/年)"), row.get("起約日期", ""), row.get("迄約日期", ""), fname, now_ts),
                )
                label_count += 1
                fts_rows.append(("e30", "energy_label", lid, model, comp, json.dumps({"id": lid, "model": model}, ensure_ascii=False)))
            else:
                name = row.get("公司名稱中文") or row.get("公司名稱") or row.get("事業名稱") or row.get("名稱") or ""
                if not name:
                    continue
                addr = row.get("公司地址") or row.get("公司所在地") or row.get("地址") or ""
                vtype = "ESCO" if "esco" in fname else ("FUEL_WHOLESALER" if "fuel" in fname else ("LPG_BOTTLING" if "bottling" in fname else "LPG_DEALER"))
                vid = _stable_id(vtype, name, addr)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e30_energy_vendors (
                        vendor_id, vendor_name, vendor_type, tax_id, county, address, phone, specialty, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, ?, EXTRACT_COUNTY(?), CLEAN_STR(?), ?, CLEAN_STR(?), ?, ?)
                    """,
                    (vid, name, vtype, (row.get("統一編號") or "").strip(), addr, addr, row.get("電話") or row.get("聯絡電話") or "", row.get("能源系統技術專長領域") or row.get("石油種類") or "", fname, now_ts),
                )
                vendor_count += 1
                fts_rows.append(("e30", vtype.lower(), vid, name, addr, json.dumps({"id": vid, "name": name}, ensure_ascii=False)))

    if fts_rows:
        conn.execute("DELETE FROM fts_moea_global WHERE domain_code = 'e30'")
        conn.executemany(
            "INSERT INTO fts_moea_global (domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload) VALUES (?, ?, ?, ?, ?, ?)",
            fts_rows,
        )

    conn.commit()
    conn.close()

    register_submodule_metadata(db_p, "e30", "能源油氣與節能", "e30_energy_stats", "1.0.0", stat_count, "SAMPLE")
    register_submodule_metadata(db_p, "e30", "能源油氣與節能", "e30_energy_vendors", "1.0.0", vendor_count, "SAMPLE")
    register_submodule_metadata(db_p, "e30", "能源油氣與節能", "e30_energy_labels", "1.0.0", label_count, "SAMPLE")
    return {"status": "success", "module": "e30", "stats": stat_count, "vendors": vendor_count, "labels": label_count}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="e30 能源、油氣與節能 ETL")
    parser.add_argument("source_file", help="來源檔案或目錄")
    parser.add_argument("--db", dest="db_path", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.source_file, args.db_path), ensure_ascii=False, indent=2))
