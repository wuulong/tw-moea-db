"""
[metadata]
script_name = etl.py
description = e20 工廠、標準與檢驗開放資料清洗與補充式入庫 ETL 腳本
category = etl
version = 3.0.0
"""

import argparse
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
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
    fac_count = 0
    gv_count = 0
    cert_count = 0
    fts_rows = []

    csv_files = sorted(src_p.glob("e20_*.csv")) if src_p.is_dir() else ([src_p] if src_p.suffix == ".csv" else [])
    for fpath in csv_files:
        for row in iter_clean_csv_dicts(fpath, skip_summary=True):
            if "工廠登記編號" in row:
                fid = (row.get("工廠登記編號") or "").strip() or _stable_id(fpath.name, row.get("工廠名稱", ""))
                name = row.get("工廠名稱", "")
                addr = row.get("工廠地址", "")
                tax_id = (row.get("統一編號") or "").strip()
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e20_factories (
                        factory_id, factory_name, factory_type, tax_id, county, town,
                        address, industry_category, main_product, approved_date, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), 'TEMP_FACTORY', ?, EXTRACT_COUNTY(?), EXTRACT_TOWN(?),
                        CLEAN_STR(?), CLEAN_STR(?), CLEAN_STR(?), ROC_TO_ISO(?), ?, ?)
                    """,
                    (fid, name, tax_id, addr, addr, addr, row.get("產業類別", ""), row.get("主要產品", ""), row.get("工廠登記核准日期", ""), fpath.name, now_ts),
                )
                fac_count += 1
                fts_rows.append(("e20", "factory", fid, name, addr, json.dumps({"id": fid, "name": name}, ensure_ascii=False)))
            elif "觀光工廠名稱" in row:
                name = row.get("觀光工廠名稱", "")
                addr = row.get("地址", "")
                fid = _stable_id("TOURISM", name, addr)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e20_factories (
                        factory_id, factory_name, factory_type, county, town,
                        address, phone, url, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), 'TOURISM_FACTORY', EXTRACT_COUNTY(?), EXTRACT_TOWN(?),
                        CLEAN_STR(?), ?, ?, ?, ?)
                    """,
                    (fid, name, row.get("縣市", "") or addr, addr, addr, row.get("觀光工廠預約電話", ""), row.get("網址", ""), fpath.name, now_ts),
                )
                fac_count += 1
                fts_rows.append(("e20", "tourism_factory", fid, name, addr, json.dumps({"id": fid, "name": name}, ensure_ascii=False)))
            elif "砂石碎解洗選場名稱" in row:
                name = row.get("砂石碎解洗選場名稱", "")
                addr = row.get("場址【聯絡地址】", "")
                fid = (row.get("工廠登記") or "").strip() or _stable_id("GRAVEL", name, addr)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e20_factories (
                        factory_id, factory_name, factory_type, tax_id, county, town,
                        address, phone, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), 'GRAVEL_PLANT', ?, EXTRACT_COUNTY(?), EXTRACT_TOWN(?),
                        CLEAN_STR(?), ?, ?, ?)
                    """,
                    (fid, name, (row.get("統一編號") or "").strip(), row.get("縣市別", "") or addr, addr, addr, row.get("聯絡電話1", ""), fpath.name, now_ts),
                )
                fac_count += 1
                fts_rows.append(("e20", "gravel_plant", fid, name, addr, json.dumps({"id": fid, "name": name}, ensure_ascii=False)))
            elif "事業名稱" in row:
                name = row.get("事業名稱", "")
                cat = "GREEN_PRODUCT" if "產品/服務名稱" in row else "GREEN_TECH"
                item = row.get("產品/服務名稱") or row.get("技術名稱") or ""
                addr = row.get("地址", "")
                rid = _stable_id(cat, name, item)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e20_green_vendors (
                        record_id, company_name, tax_id, category, item_name, county, address, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, ?, CLEAN_STR(?), EXTRACT_COUNTY(?), CLEAN_STR(?), ?, ?)
                    """,
                    (rid, name, (row.get("統一編號") or "").strip(), cat, item, addr, addr, fpath.name, now_ts),
                )
                gv_count += 1
                fts_rows.append(("e20", cat.lower(), rid, name, item, json.dumps({"id": rid, "name": name}, ensure_ascii=False)))
            elif "證件號碼" in row:
                name = row.get("公司名稱", "")
                rid = (row.get("證件號碼") or "").strip() or _stable_id("HVAC", name)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e20_green_vendors (
                        record_id, company_name, tax_id, category, item_name, county, status, valid_date, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, 'HVAC_VENDOR', CLEAN_STR(?), EXTRACT_COUNTY(?), CLEAN_STR(?), ROC_TO_ISO(?), ?, ?)
                    """,
                    (rid, name, (row.get("統一編號") or "").strip(), row.get("營業範圍", ""), row.get("縣市別", ""), row.get("目前狀態", ""), row.get("有效日期", ""), fpath.name, now_ts),
                )
                gv_count += 1
                fts_rows.append(("e20", "hvac_vendor", rid, name, row.get("營業範圍", ""), json.dumps({"id": rid, "name": name}, ensure_ascii=False)))

    xml_files = sorted(src_p.glob("e20_*.xml")) if src_p.is_dir() else ([src_p] if src_p.suffix == ".xml" else [])
    for xpath in xml_files:
        try:
            tree = ET.parse(xpath)
            root = tree.getroot()
            for idx, elem in enumerate(list(root)[:100]):
                texts = {child.tag: (child.text or "").strip() for child in elem if child.text and child.text.strip()}
                if not texts:
                    continue
                title = next(iter(texts.values()))
                cid = _stable_id(xpath.name, str(idx), title)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e20_bsmi_cns_certs (
                        cert_id, cert_source, title, source_file, updated_at
                    ) VALUES (?, ?, CLEAN_STR(?), ?, ?)
                    """,
                    (cid, xpath.stem.upper(), title, xpath.name, now_ts),
                )
                cert_count += 1
        except ET.ParseError as exc:
            import logging
            logging.warning("⚠️ [FALLBACK] XML 解析失敗已略過 %s: %s", xpath.name, exc)
            continue

    if fts_rows:
        conn.execute("DELETE FROM fts_moea_global WHERE domain_code = 'e20'")
        conn.executemany(
            "INSERT INTO fts_moea_global (domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload) VALUES (?, ?, ?, ?, ?, ?)",
            fts_rows,
        )

    conn.commit()
    conn.close()

    register_submodule_metadata(db_p, "e20", "工廠標準與檢驗", "e20_factories", "1.0.0", fac_count, "SAMPLE")
    register_submodule_metadata(db_p, "e20", "工廠標準與檢驗", "e20_green_vendors", "1.0.0", gv_count, "SAMPLE")
    register_submodule_metadata(db_p, "e20", "工廠標準與檢驗", "e20_bsmi_cns_certs", "1.0.0", cert_count, "SAMPLE")
    return {"status": "success", "module": "e20", "factories": fac_count, "green_vendors": gv_count, "certs": cert_count}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="e20 工廠、標準與檢驗 ETL")
    parser.add_argument("source_file", help="來源檔案或目錄")
    parser.add_argument("--db", dest="db_path", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.source_file, args.db_path), ensure_ascii=False, indent=2))
