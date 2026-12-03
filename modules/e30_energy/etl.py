"""
[metadata]
script_name = etl.py
description = [模組名稱] 開放資料清洗與補充式入庫 ETL 腳本 (v3.0.0: 內建 DGS v2.0 UDF + 4 大髒資料防禦)
category = etl
version = 3.0.0
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

# 引用母模組 core 通用函式庫
src_dir = Path(__file__).resolve().parent.parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from core.moea_core import get_agency_db_path
from core.metadata_manager import register_submodule_metadata
from core.udfs import get_connection_with_udfs
from core.utils.cleaners import iter_clean_csv_dicts, unpivot_wide_county_row


def run_etl(
    source_file: Union[str, Path],
    db_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    src_p = Path(source_file)
    db_p = Path(db_path) if db_path else get_agency_db_path()[0]
    if not src_p.exists():
        raise FileNotFoundError(f"來源資料檔不存在: {src_p}")

    conn = get_connection_with_udfs(db_p, read_only=False)
    schema_p = Path(__file__).parent / "schema.sql"
    if schema_p.exists():
        conn.executescript(schema_p.read_text(encoding="utf-8"))

    records_count = 0
    now_ts = datetime.now().isoformat()

    # 使用 iter_clean_csv_dicts 自動跳過第 2 行中文副表頭並過濾總計列
    for _row in iter_clean_csv_dicts(src_p, skip_summary=True):
        # 若為英文縣市寬表，可搭配 unpivot_wide_county_row(_row)
        # 寫入請採 INSERT OR REPLACE INTO ... VALUES (ROC_TO_ISO(?), PARSE_NUM(?), ...)
        records_count += 1

    conn.commit()
    conn.close()

    register_submodule_metadata(
        db_p,
        module_id="[模組代號]",
        module_name="[模組名稱]",
        table_name="[table_name]",
        schema_version="1.0.0",
        record_count=records_count,
    )

    return {
        "status": "SUCCESS",
        "source": str(src_p),
        "records_loaded": records_count,
        "processed_at": now_ts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="[模組名稱] 補充式 ETL 入庫腳本")
    parser.add_argument("--src", default="data/samples/[檔名].csv", help="來源樣本路徑")
    parser.add_argument("--db", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.src, args.db), ensure_ascii=False, indent=2))
