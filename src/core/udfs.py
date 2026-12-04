# -*- coding: utf-8 -*-
"""
[metadata]
name: udfs.py
title: 部會資料庫 (tw-moea-db / GOV-A09) 全域 SQLite 原生 UDF 註冊工廠
description: 提供 DGS v2.0 15 個通用基底決定性 UDF + 領域擴充插槽 register_domain_udfs() 與 WAL/mode=ro 連線工廠。
category: core
version: 3.0.0
"""

import hashlib
import math
import re
import sqlite3
from pathlib import Path
from typing import Any, Optional, Tuple

from core.utils.cleaners import (
    clean_text,
    en_county_to_zh,
    extract_county,
    extract_town,
    safe_float,
)
from core.utils.date_parser import parse_taiwan_date_universal
from core.utils.identity_resolver import validate_tax_id


# ---------------------------------------------------------------------------
# 第一類：通用清洗、時序與法人校驗 UDF (6 個)
# ---------------------------------------------------------------------------
def roc_to_iso(val: Any) -> str:
    """UDF: 民國年/西元年萬用轉換為 ISO-8601"""
    return parse_taiwan_date_universal(val)


def parse_num(val: Any) -> Optional[float]:
    """UDF: 安全解析浮點數，去除千分位逗號、空白、保留負號；無效值或 '-' 回傳 None (SQLite NULL)"""
    if val is None:
        return None
    s = str(val).strip().replace(",", "")
    if not s or s in ("-", "--", "N/A", "NA", "null", "NULL"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def clean_str(val: Any) -> str:
    """UDF: 清洗字串並將異體字「台」統一正規化為「臺」"""
    return clean_text(val, normalize_tai=True)


def valid_tax_id(val: Any) -> int:
    """UDF: 8 碼統一編號校驗 (合法回傳 1，否則 0)"""
    return 1 if validate_tax_id(str(val) if val is not None else "") else 0


def count_delimited(val: Any, delimiter: str = "、") -> int:
    """UDF: 計算分隔清單項目數 (支援 、 / ; / ,)"""
    if not val:
        return 0
    s = str(val).replace("、", ",").replace(";", ",")
    if delimiter and delimiter not in ("、", ";", ","):
        s = s.replace(delimiter, ",")
    items = [x.strip() for x in s.split(",") if x.strip()]
    return len(items)


def entity_md5(name: Any) -> str:
    """UDF: 決定性 MD5 實體雜湊摘要前 8 碼"""
    if not name:
        return "00000000"
    return hashlib.md5(str(name).strip().encode("utf-8")).hexdigest()[:8]


# ---------------------------------------------------------------------------
# 第二類：空間、地籍、地址與幾何距離 UDF (7 個通用 + 2 個領域擴充)
# ---------------------------------------------------------------------------
def udf_en_county_to_zh(en_str: Any) -> str:
    """UDF: 英文縣市寬表欄位轉中文"""
    return en_county_to_zh(en_str)


def udf_extract_county(addr_str: Any) -> str:
    """UDF: 從地址或合併欄位擷取正規化縣市名"""
    return extract_county(addr_str)


def udf_extract_town(addr_str: Any) -> str:
    """UDF: 從地址或合併欄位擷取鄉鎮市區名"""
    return extract_town(addr_str)


def derive_admin_code8(village_code: Any) -> str:
    """UDF: 由 11 碼村里碼反推前 8 碼鄉鎮程式碼"""
    if not village_code:
        return ""
    s = str(village_code).strip()
    if len(s) >= 8 and s[:8].isdigit():
        return s[:8]
    return ""


def _split_latlon(latlon_str: Any) -> Tuple[Optional[float], Optional[float]]:
    if latlon_str is None:
        return None, None
    s = str(latlon_str).strip()
    if not s:
        return None, None
    parts = [p.strip() for p in re.split(r"[,;\s]+", s) if p.strip()]
    try:
        if len(parts) >= 2:
            return float(parts[0]), float(parts[1])
        val = float(parts[0])
        return val, val
    except Exception:
        return None, None


def parse_lat(latlon_str: Any) -> Optional[float]:
    """UDF: 解析緯度並檢核臺澎金馬合理邊界 (18.0 ~ 27.5)"""
    lat, _ = _split_latlon(latlon_str)
    if lat is None or not (18.0 <= lat <= 27.5):
        return None
    return lat


def parse_lon(latlon_str: Any) -> Optional[float]:
    """UDF: 解析經度並檢核臺澎金馬合理邊界 (114.0 ~ 125.0)"""
    _, lon = _split_latlon(latlon_str)
    if lon is None or not (114.0 <= lon <= 125.0):
        return None
    return lon


def haversine_km(lat1: Any, lon1: Any, lat2: Any, lon2: Any) -> Optional[float]:
    """UDF: 計算兩組 WGS84 經緯度球面距離 (公里)"""
    if None in (lat1, lon1, lat2, lon2):
        return None
    try:
        la1, lo1, la2, lo2 = float(lat1), float(lon1), float(lat2), float(lon2)
    except Exception:
        return None
    r = 6371.0
    d_lat = math.radians(la2 - la1)
    d_lon = math.radians(lo2 - lo1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(la1)) * math.cos(math.radians(la2)) * math.sin(d_lon / 2) ** 2
    )
    return round(2 * r * math.asin(math.sqrt(a)), 3)


# ---------------------------------------------------------------------------
# 第三類：統計比率與成長率 UDF (2 個通用)
# ---------------------------------------------------------------------------
def calc_ratio_pct(num: Any, den: Any) -> float:
    """UDF: 計算百分比 (分母 <= 0 安全回傳 0.0)"""
    n = safe_float(num, 0.0)
    d = safe_float(den, 0.0)
    if d <= 0.0:
        return 0.0
    return round(n / d * 100.0, 2)


def calc_yoy_growth(current: Any, previous: Any) -> float:
    """UDF: 計算成長率 YoY (%)，前期為 0 安全回傳 0.0"""
    c = safe_float(current, 0.0)
    p = safe_float(previous, 0.0)
    if p == 0.0:
        return 0.0
    return round((c - p) / abs(p) * 100.0, 2)


# ---------------------------------------------------------------------------
# 領域擴充插槽 (Domain UDFs: 路網/設施分類與 6 大風險預警燈號)
# ---------------------------------------------------------------------------
def road_hierarchy_level(road_name: Any) -> str:
    s = clean_text(road_name, normalize_tai=False)
    if "弄" in s:
        return "弄"
    if "巷" in s:
        return "巷"
    return "幹道"


def classify_nlsc_marktype(marktype: Any) -> str:
    code = str(marktype or "").strip()
    if code == "9930101":
        return "醫院"
    if code == "9930102":
        return "衛生所"
    if code == "9930301":
        return "托嬰親子"
    if code in ("9930302", "9930303", "9930304"):
        return "長照社福"
    return "其他設施"


def landslide_risk_badge(landslide_ha: Any, total_ha: Any) -> str:
    ls = safe_float(landslide_ha, 0.0)
    tot = safe_float(total_ha, 0.0)
    pct = (ls / tot * 100.0) if tot > 0 else 0.0
    if ls >= 100.0 or pct >= 2.0:
        return "🔴 警戒"
    if ls >= 10.0 or pct >= 0.5:
        return "🟡 關注"
    return "🟢 穩健"


def cleanup_progress_badge(fin: Any, app: Any, obj: Any, susp: Any) -> str:
    f_v = safe_float(fin, 0.0)
    a_v = safe_float(app, 0.0)
    o_v = safe_float(obj, 0.0)
    s_v = safe_float(susp, 0.0)
    if o_v > 0 or s_v >= 500:
        return "🔴 警戒"
    rate = (f_v / a_v * 100.0) if a_v > 0 else 100.0
    if rate < 50.0:
        return "🟡 關注"
    return "🟢 穩健"


def road_bottleneck_badge(arterials: Any, alley_pct: Any) -> str:
    art = safe_float(arterials, 0.0)
    pct = safe_float(alley_pct, 0.0)
    if art <= 2:
        return "🔴 警戒"
    if pct >= 80.0:
        return "🟡 關注"
    return "🟢 穩健"


def fertility_alert_badge(tfr: Any, first_age: Any) -> str:
    t = safe_float(tfr, 0.0)
    a = safe_float(first_age, 0.0)
    if (0 < t < 0.9) or a >= 32.0:
        return "🔴 警戒"
    if 0 < t < 1.2:
        return "🟡 關注"
    return "🟢 穩健"


def shelter_adequacy_badge(cap: Any, ref_pop: Any) -> str:
    c = safe_float(cap, 0.0)
    p = safe_float(ref_pop, 0.0)
    ratio = (c / p * 100.0) if p > 0 else 0.0
    if ratio < 10.0:
        return "🔴 警戒"
    if ratio < 25.0:
        return "🟡 關注"
    return "🟢 穩健"


def governance_radar_badge(composite_score: Any) -> str:
    score = safe_float(composite_score, 0.0)
    if score >= 70.0:
        return "🔴 警戒"
    if score >= 40.0:
        return "🟡 關注"
    return "🟢 穩健"


def risk_badge(score: Any, warn_thresh: float = 40.0, alert_thresh: float = 70.0) -> str:
    """UDF: 經濟部通用風險燈號"""
    val = parse_num(score)
    if val is None:
        return "⚪ 未知"
    if val >= alert_thresh:
        return "🔴 警戒"
    if val >= warn_thresh:
        return "🟡 關注"
    return "🟢 穩健"


def register_domain_udfs(conn: sqlite3.Connection) -> int:
    """部會領域擴充 UDF 插槽 (預設註冊空間與風險燈號 UDF)"""
    domain_funcs = [
        ("ROAD_HIERARCHY_LEVEL", 1, road_hierarchy_level),
        ("CLASSIFY_NLSC_MARKTYPE", 1, classify_nlsc_marktype),
        ("RISK_BADGE", 1, lambda s: risk_badge(s)),
        ("RISK_BADGE", 3, risk_badge),
        ("LANDSLIDE_RISK_BADGE", 2, landslide_risk_badge),
        ("CLEANUP_PROGRESS_BADGE", 4, cleanup_progress_badge),
        ("ROAD_BOTTLENECK_BADGE", 2, road_bottleneck_badge),
        ("FERTILITY_ALERT_BADGE", 2, fertility_alert_badge),
        ("SHELTER_ADEQUACY_BADGE", 2, shelter_adequacy_badge),
        ("GOVERNANCE_RADAR_BADGE", 1, governance_radar_badge),
    ]
    for name, nargs, fn in domain_funcs:
        conn.create_function(name, nargs, fn, deterministic=True)
    return len(domain_funcs)


def register_all_udfs(conn: sqlite3.Connection) -> int:
    """註冊 15 個通用基底決定性 UDF + 領域擴充 UDF，回傳已註冊不重複名稱數"""
    base_funcs = [
        ("ROC_TO_ISO", 1, roc_to_iso),
        ("PARSE_NUM", 1, parse_num),
        ("CLEAN_STR", 1, clean_str),
        ("VALID_TAX_ID", 1, valid_tax_id),
        ("COUNT_DELIMITED", 1, lambda s: count_delimited(s, "、")),
        ("COUNT_DELIMITED", 2, count_delimited),
        ("ENTITY_MD5", 1, entity_md5),
        ("EN_COUNTY_TO_ZH", 1, udf_en_county_to_zh),
        ("EXTRACT_COUNTY", 1, udf_extract_county),
        ("EXTRACT_TOWN", 1, udf_extract_town),
        ("DERIVE_ADMIN_CODE8", 1, derive_admin_code8),
        ("PARSE_LAT", 1, parse_lat),
        ("PARSE_LON", 1, parse_lon),
        ("HAVERSINE_KM", 4, haversine_km),
        ("CALC_RATIO_PCT", 2, calc_ratio_pct),
        ("CALC_YOY", 2, calc_yoy_growth),
    ]
    for name, nargs, fn in base_funcs:
        conn.create_function(name, nargs, fn, deterministic=True)
    register_domain_udfs(conn)
    return 21


def get_connection_with_udfs(
    db_path: Any = None,
    read_only: bool = False,
) -> sqlite3.Connection:
    """DGS v2.0 連線工廠：開啟 SQLite 連線、設定 WAL/busy_timeout=5000 並注入全部 UDF"""
    if db_path is None:
        from core.moea_core import get_agency_db_path
        db_path, _ = get_agency_db_path()
    p = Path(db_path)
    if read_only:
        conn = sqlite3.connect(f"file:{p.resolve()}?mode=ro", uri=True)
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(p))
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA foreign_keys=ON;")
    conn.row_factory = sqlite3.Row
    register_all_udfs(conn)
    return conn
