"""
[metadata]
script_name = etl.py
description = e10 商業登記與公司治理開放資料清洗與補充式入庫 ETL 腳本
category = etl
version = 3.0.0
"""

import argparse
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
    comp_count = 0
    biz_count = 0
    fts_rows = []

    files = sorted(src_p.glob("e10_*.csv")) if src_p.is_dir() else [src_p]
    for fpath in files:
        for row in iter_clean_csv_dicts(fpath, skip_summary=True):
            tax_id = (row.get("統一編號") or "").strip()
            if not tax_id:
                continue
            if "公司名稱" in row:
                name = row.get("公司名稱", "")
                addr = row.get("公司地址", "")
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e10_companies (
                        tax_id, company_name, address, county, town,
                        capital_amount, paid_in_capital, operating_capital,
                        setup_date, company_status, fiscal_address, industry_codes,
                        stock_code, industry_category, trademark_info, source_file, updated_at
                    ) VALUES (
                        ?, CLEAN_STR(?), CLEAN_STR(?), EXTRACT_COUNTY(?), EXTRACT_TOWN(?),
                        PARSE_NUM(?), PARSE_NUM(?), PARSE_NUM(?),
                        ROC_TO_ISO(?), CLEAN_STR(?), CLEAN_STR(?), ?,
                        ?, CLEAN_STR(?), CLEAN_STR(?), ?, ?
                    )
                    """,
                    (
                        tax_id, name, addr, addr, addr,
                        row.get("資本總額"), row.get("實收資本額"), row.get("在境內營運資金"),
                        row.get("核准設立日期"), row.get("登記狀態"),
                        row.get("營業地址（財政資訊中心匯入）"), row.get("行業代號（財政資訊中心匯入）", ""),
                        (row.get("股票代號（金融監督管理委員會匯入）") or "").strip(),
                        row.get("產業別（金融監督管理委員會匯入）"),
                        row.get("商標資料（智慧財產局匯入）"),
                        fpath.name, now_ts,
                    ),
                )
                comp_count += 1
                fts_rows.append((
                    "e10", "company", tax_id, name, f"{addr} {row.get('登記狀態', '')}".strip(),
                    json.dumps({"tax_id": tax_id, "name": name, "kind": "company"}, ensure_ascii=False),
                ))
            elif "商業名稱" in row:
                name = row.get("商業名稱", "")
                addr = row.get("商業地址", "")
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e10_businesses (
                        tax_id, business_name, address, county, town,
                        paid_in_capital, setup_date, fiscal_address, industry_codes,
                        source_file, updated_at
                    ) VALUES (
                        ?, CLEAN_STR(?), CLEAN_STR(?), EXTRACT_COUNTY(?), EXTRACT_TOWN(?),
                        PARSE_NUM(?), ROC_TO_ISO(?), CLEAN_STR(?), ?, ?, ?
                    )
                    """,
                    (
                        tax_id, name, addr, addr, addr,
                        row.get("實收資本額"), row.get("核准設立日期"),
                        row.get("營業地址（財政資訊中心匯入）"), row.get("行業代號（財政資訊中心匯入）", ""),
                        fpath.name, now_ts,
                    ),
                )
                biz_count += 1
                fts_rows.append((
                    "e10", "business", tax_id, name, addr,
                    json.dumps({"tax_id": tax_id, "name": name, "kind": "business"}, ensure_ascii=False),
                ))

    if fts_rows:
        conn.execute("DELETE FROM fts_moea_global WHERE domain_code = 'e10'")
        conn.executemany(
            """
            INSERT INTO fts_moea_global (
                domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            fts_rows,
        )

    conn.commit()
    conn.close()

    register_submodule_metadata(db_p, "e10", "商業登記與公司治理", "e10_companies", "1.0.0", comp_count, "SAMPLE")
    register_submodule_metadata(db_p, "e10", "商業登記與公司治理", "e10_businesses", "1.0.0", biz_count, "SAMPLE")
    return {"status": "success", "module": "e10", "companies": comp_count, "businesses": biz_count}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="e10 商業登記與公司治理 ETL")
    parser.add_argument("source_file", help="來源 CSV 檔案或目錄")
    parser.add_argument("--db", dest="db_path", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.source_file, args.db_path), ensure_ascii=False, indent=2))
