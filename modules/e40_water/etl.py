"""
[metadata]
script_name = etl.py
description = e40 水利署水文、水庫與災防開放資料清洗與補充式入庫 ETL 腳本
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


def _pick(row: Dict[str, Any], *keys: str) -> str:
    for k in keys:
        if k in row and str(row[k] or "").strip():
            return str(row[k]).strip()
    return ""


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
    st_count = 0
    obs_count = 0
    fts_rows = []

    files = sorted(src_p.glob("e40_*.csv")) if src_p.is_dir() else [src_p]
    for fpath in files:
        fname = fpath.name
        is_obs = any(k in fname for k in ("daily", "realtime", "status", "depth", "basin_rain"))
        for idx, row in enumerate(iter_clean_csv_dicts(fpath, skip_summary=True)):
            name = _pick(row, "測站名稱", "水庫名稱", "河川名稱", "攝影機名稱", "水門名稱", "流域名稱", "名稱", "StationName", "ReservoirName")
            if not name:
                name = next((str(v).strip() for v in row.values() if str(v or "").strip()), f"{fname}_{idx}")
            sid = _pick(row, "測站代碼", "測站編號", "水庫編號", "StationNo", "ReservoirIdentifier", "id") or _stable_id(fname, str(idx), name)
            county = _pick(row, "縣市", "縣市別", "所在縣市", "County", "City")
            basin = _pick(row, "流域名稱", "流域", "BasinName")

            if is_obs:
                obs_type = fname.replace("e40_", "").replace("_sample.csv", "").upper()
                obs_time = _pick(row, "觀測時間", "紀錄時間", "日期", "RecordTime", "ObservationTime")
                val_raw = _pick(row, "水位", "蓄水率", "雨量", "深度", "WaterLevel", "PercentageOfStorage")
                oid = _stable_id(obs_type, sid, obs_time, str(idx))
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e40_water_observations (
                        obs_id, station_id, station_name, obs_type, obs_time, value_num, payload_json, source_file, updated_at
                    ) VALUES (?, ?, CLEAN_STR(?), ?, ROC_TO_ISO(?), PARSE_NUM(?), ?, ?, ?)
                    """,
                    (oid, sid, name, obs_type, obs_time, val_raw, json.dumps(row, ensure_ascii=False), fname, now_ts),
                )
                obs_count += 1
            else:
                stype = fname.replace("e40_", "").replace("_sample.csv", "").upper()
                lat_raw = _pick(row, "緯度", "Lat", "lat", "Latitude")
                lon_raw = _pick(row, "經度", "Lon", "lon", "Longitude")
                conn.execute(
                    """
                    INSERT OR REPLACE INTO e40_water_stations (
                        station_id, station_name, station_type, basin_name, county, lat, lon, source_file, updated_at
                    ) VALUES (?, CLEAN_STR(?), ?, CLEAN_STR(?), EXTRACT_COUNTY(?), PARSE_NUM(?), PARSE_NUM(?), ?, ?)
                    """,
                    (sid, name, stype, basin, county or name, lat_raw, lon_raw, fname, now_ts),
                )
                st_count += 1
                fts_rows.append(("e40", stype.lower(), sid, name, f"{basin} {county}".strip(), json.dumps({"id": sid, "name": name}, ensure_ascii=False)))

    if fts_rows:
        conn.execute("DELETE FROM fts_moea_global WHERE domain_code = 'e40'")
        conn.executemany(
            "INSERT INTO fts_moea_global (domain_code, entity_type, entity_id, primary_name, secondary_info, detail_payload) VALUES (?, ?, ?, ?, ?, ?)",
            fts_rows,
        )

    conn.commit()
    conn.close()

    register_submodule_metadata(db_p, "e40", "水利署水文與災防", "e40_water_stations", "1.0.0", st_count, "SAMPLE")
    register_submodule_metadata(db_p, "e40", "水利署水文與災防", "e40_water_observations", "1.0.0", obs_count, "SAMPLE")
    return {"status": "success", "module": "e40", "stations": st_count, "observations": obs_count}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="e40 水利署水文與災防 ETL")
    parser.add_argument("source_file", help="來源檔案或目錄")
    parser.add_argument("--db", dest="db_path", default=None, help="目標 SQLite 資料庫路徑")
    args = parser.parse_args()
    print(json.dumps(run_etl(args.source_file, args.db_path), ensure_ascii=False, indent=2))
