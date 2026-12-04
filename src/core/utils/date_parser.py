# -*- coding: utf-8 -*-
"""
[metadata]
name = date_parser.py
description = 民國年與西元年萬用雙向解析轉換器
category = utils
version = 3.0.0
"""

import re
from typing import Optional


def parse_taiwan_date_universal(raw_val: Optional[str]) -> str:
    """
    全能民國年/西元年萬用日期解析器
    支援格式:
      - '115.08.19' -> '2026-08-19' (點號分隔)
      - '090/11/28' -> '2001-11-28' (斜線分隔)
      - '114/05/01' -> '2025-05-01' (斜線分隔)
      - '0771012'   -> '1988-10-12' (7碼無槓純數字)
      - '1110422'   -> '2022-04-22' (7碼無槓純數字)
      - '910312'    -> '2002-03-12' (6碼純數字)
      - '20250820'  -> '2025-08-20' (西元8碼純數字)
      - '2026-08-19' -> '2026-08-19' (已為 ISO 格式)
      - '2026/08/19' -> '2026-08-19' (西元斜線)
      - '106年以前'  -> '2017'       (文字年份)
    """
    if not raw_val:
        return ""

    s = str(raw_val).strip()
    if not s:
        return ""

    # 格式 0: 文字年份如 '106年以前', '106年前', '106年'
    m_txt = re.match(r"^(\d{2,3})\s*年", s)
    if m_txt:
        roc_y = int(m_txt.group(1))
        return f"{roc_y + 1911:04d}"

    # 格式 1: 已為西元年 YYYY-MM-DD
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return s

    # 格式 1.5: 西元 8 碼純數字 YYYYMMDD (前四碼為 19xx 或 20xx)
    if len(s) == 8 and s.isdigit() and s[:2] in ("19", "20"):
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"

    # 格式 2: 西元斜線 YYYY/MM/DD 或點號 YYYY.MM.DD
    m_ad = re.match(r"^(\d{4})[./](\d{1,2})[./](\d{1,2})$", s)
    if m_ad:
        y, m, d = m_ad.groups()
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"

    # 格式 3: 民國點號或斜線分隔 (如 090/11/28 或 115.08.19 或 90/11/28)
    m_sep = re.match(r"^(\d{2,3})[./-](\d{1,2})[./-](\d{1,2})$", s)
    if m_sep:
        roc_y, m, d = m_sep.groups()
        y = int(roc_y) + 1911
        return f"{y:04d}-{int(m):02d}-{int(d):02d}"

    # 格式 4: 緊密 7 碼純數字 (如 0901128 或 1110422)
    if len(s) == 7 and s.isdigit():
        y = int(s[:3]) + 1911
        m = s[3:5]
        d = s[5:7]
        return f"{y:04d}-{m}-{d}"

    # 格式 5: 緊密 6 碼純數字 (優先判斷西元 YYYYMM 如 200701 -> 2007-01，其次為民國 YYMMDD 如 910312)
    if len(s) == 6 and s.isdigit():
        if s[:2] in ("19", "20") and 1 <= int(s[4:6]) <= 12:
            return f"{s[:4]}-{s[4:6]}"
        y = int(s[:2]) + 1911
        m = s[2:4]
        d = s[4:6]
        return f"{y:04d}-{m}-{d}"

    # 格式 5.5: 純 3 碼民國年 (如 105 -> 2016)
    if len(s) == 3 and s.isdigit():
        return f"{int(s) + 1911:04d}"

    # 格式 6: 僅有年月 (如 112/05 或 112-05)
    m_ym = re.match(r"^(\d{2,3})[./-](\d{1,2})$", s)
    if m_ym:
        roc_y, m = m_ym.groups()
        y = int(roc_y) + 1911
        return f"{y:04d}-{int(m):02d}"

    # 格式 7: 緊密 5 碼純數字年月 (如 11507 -> 2026-07)
    if len(s) == 5 and s.isdigit():
        y = int(s[:3]) + 1911
        m = int(s[3:5])
        return f"{y:04d}-{m:02d}"

    return s
