# -*- coding: utf-8 -*-
"""
經濟部 與 GOV-300 母大腦連鎖單元測試
"""

import sys
from pathlib import Path

def test_gov_mother_connection():
    """測試是否能成功引用 GOV-300 母大腦通用 Library"""
    parent_src = Path(__file__).resolve().parents[1] / "src"
    sys.path.insert(0, str(parent_src))
    
    from core.moea_core import get_mother_gov_resolver
    try:
        resolver = get_mother_gov_resolver()
    except (FileNotFoundError, ModuleNotFoundError):
        import pytest
        pytest.skip("tw-gov-db mother resolver not available in standalone mode")
    assert resolver is not None
    print("✅ 成功引用 GOV-300 母大腦通用 Library，測試綠燈！")

if __name__ == "__main__":
    test_gov_mother_connection()
