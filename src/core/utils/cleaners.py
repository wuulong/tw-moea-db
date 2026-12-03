# -*- coding: utf-8 -*-
"""
[metadata]
name = cleaners.py
description = 通用字串、千分位數值、英文縣市轉譯與 4 大開放資料髒資料防禦工具函式庫
category = utils
version = 3.0.0
"""

import csv
import re
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple, Union

_EN_COUNTY_MAP = {
    "nationwide": "全國",
    "grandtotal": "全國",
    "total": "全國",
    "taipei": "臺北市",
    "newtaipei": "新北市",
    "taoyuan": "桃園市",
    "taichung": "臺中市",
    "tainan": "臺南市",
    "kaohsiung": "高雄市",
    "keelung": "基隆市",
    "hsinchucity": "新竹市",
    "hsinchucounty": "新竹縣",
    "hsinchu": "新竹縣",
    "miaoli": "苗栗縣",
    "changhua": "彰化縣",
    "nantou": "南投縣",
    "yunlin": "雲林縣",
    "chiayicity": "嘉義市",
    "chiayicounty": "嘉義縣",
    "chiayi": "嘉義縣",
    "pingtung": "屏東縣",
    "yilan": "宜蘭縣",
    "ilan": "宜蘭縣",
    "hualien": "花蓮縣",
    "taitung": "臺東縣",
    "penghu": "澎湖縣",
    "kinmen": "金門縣",
    "lienchiang": "連江縣",
}

_SUMMARY_KEYWORDS = {"總計", "合計", "臺灣地區", "台灣地區", "全國", "grandtotal", "total"}
_ZH_SUBHEADER_KEYWORDS = ("縣市", "類型", "年度", "機關別", "介接類型", "清理類型", "統計")


def safe_float(val: Any, default: float = 0.0) -> float:
    """安全轉換浮點數，自動剔除千分位逗號、空白、百分比符號與破折號"""
    if val is None:
        return default
    s = str(val).strip().replace(",", "").replace("%", "").replace(" ", "")
    if s in ("", "-", "--", "N/A", "null", "None"):
        return default
    try:
        return float(s)
    except Exception:
        return default


def safe_int(val: Any, default: int = 0) -> int:
    """安全轉換整數"""
    if val is None:
        return default
    s = str(val).strip().replace(",", "").replace(" ", "")
    if s in ("", "-", "--", "N/A", "null", "None"):
        return default
    try:
        return int(float(s))
    except Exception:
        return default


def clean_text(val: Any, normalize_tai: bool = True) -> str:
    """清洗字串：移除首尾空白、全形空白轉半形、正規化異體字「台」為「臺」"""
    if val is None:
        return ""
    s = str(val).strip().replace("\u3000", " ")
    s = re.sub(r"\s+", " ", s).strip()
    if normalize_tai:
        s = s.replace("台", "臺")
    return s


def en_county_to_zh(en_str: Any) -> str:
    """將英文縣市寬表欄位名稱轉譯為標準中文縣市名"""
    if not en_str:
        return ""
    s = str(en_str).strip()
    # 移除常見寬表後綴
    for suffix in (
        "_AnnualGrowthRate",
        "_NumberofRecord",
        "_NumberOfRecord",
        "AnnualGrowthRate",
        "NumberofRecord",
    ):
        if s.endswith(suffix):
            s = s[: -len(suffix)]
    norm = re.sub(r"[\s_\-]+", "", s).lower()
    if norm in _EN_COUNTY_MAP:
        return _EN_COUNTY_MAP[norm]
    # 試著去掉 city / county
    if norm.endswith("city") and norm[:-4] in _EN_COUNTY_MAP:
        return _EN_COUNTY_MAP[norm[:-4]]
    if norm.endswith("county") and norm[:-6] in _EN_COUNTY_MAP:
        return _EN_COUNTY_MAP[norm[:-6]]
    return ""


def extract_county(addr_str: Any) -> str:
    """從完整地址或合併欄位擷取正規化縣市名"""
    s = clean_text(addr_str, normalize_tai=True)
    if not s:
        return ""
    m = re.search(r"([\u4e00-\u9fff]{2}[縣市])", s)
    return m.group(1) if m else ""


def extract_town(addr_str: Any) -> str:
    """從完整地址或合併欄位擷取鄉鎮市區名"""
    s = clean_text(addr_str, normalize_tai=True)
    if not s:
        return ""
    m = re.search(r"[\u4e00-\u9fff]{2}[縣市]([\u4e00-\u9fff]{1,4}[鄉鎮市區])", s)
    if m:
        return m.group(1)
    m2 = re.search(r"([\u4e00-\u9fff]{1,4}[鄉鎮市區])", s)
    return m2.group(1) if m2 else ""


def is_summary_row(row_dict_or_vals: Any) -> bool:
    """判定是否為「總計/合計/臺灣地區」彙總列"""
    if isinstance(row_dict_or_vals, dict):
        vals = list(row_dict_or_vals.values())[:3]
    elif isinstance(row_dict_or_vals, (list, tuple)):
        vals = list(row_dict_or_vals)[:3]
    else:
        return False
    for v in vals:
        s = clean_text(v, normalize_tai=False).lower()
        if s in _SUMMARY_KEYWORDS:
            return True
    return False


def is_secondary_zh_header(headers: List[str], row_vals: List[str]) -> bool:
    """偵測第 2 行是否為中文說明副表頭"""
    if not headers or not row_vals:
        return False
    has_ascii_hdr = any(h.isascii() and len(h.strip()) > 2 for h in headers)
    if not has_ascii_hdr:
        return False
    joined = "".join(str(x) for x in row_vals)
    return any(k in joined for k in _ZH_SUBHEADER_KEYWORDS)


def iter_clean_csv_dicts(csv_path: Union[str, Path], skip_summary: bool = True) -> Iterator[Dict[str, str]]:
    """
    讀取 CSV 並自動防禦 4 大開放資料髒資料陷阱：
    1. 自動處理 UTF-8 BOM (utf-8-sig)
    2. 自動偵測並跳過第 2 行中文副表頭
    3. 自動過濾「總計/合計/臺灣地區」彙總列
    """
    p = Path(csv_path)
    with p.open("r", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.reader(f)
        try:
            headers = [h.strip() for h in next(reader)]
        except StopIteration:
            return

        for idx, row in enumerate(reader):
            if not any(cell.strip() for cell in row):
                continue
            if idx == 0 and is_secondary_zh_header(headers, row):
                continue
            row_dict = {headers[i]: (row[i].strip() if i < len(row) else "") for i in range(len(headers))}
            if skip_summary and is_summary_row(row_dict):
                continue
            yield row_dict


def unpivot_wide_county_row(
    row: Dict[str, Any],
    exclude_keys: Optional[List[str]] = None,
    include_nationwide: bool = False,
) -> List[Tuple[str, float]]:
    """將英文縣市橫向展開寬表的一列轉為 [(county_zh, float_val), ...] 直表清單"""
    excl = set(exclude_keys or [])
    results: List[Tuple[str, float]] = []
    for k, v in row.items():
        if k in excl:
            continue
        zh = en_county_to_zh(k)
        if not zh:
            continue
        if zh == "全國" and not include_nationwide:
            continue
        results.append((zh, safe_float(v, 0.0)))
    return results
