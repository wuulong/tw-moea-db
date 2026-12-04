import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = MODULE_DIR.parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))

from core.udfs import get_connection_with_udfs
from modules.e40_water.etl import run_etl
from modules.e40_water.commands_e40 import get_e40_stats, query_e40_stations


def test_e40_etl_and_queries(tmp_path):
    db_path = tmp_path / "test_e40.db"
    samples_dir = ROOT_DIR / "data" / "samples"
    res = run_etl(samples_dir, db_path=db_path)
    assert res["status"] == "success"
    assert res["stations"] > 0
    assert res["observations"] > 0

    conn = get_connection_with_udfs(db_path, read_only=True)
    stats = get_e40_stats(conn)
    assert stats["total"] > 0
    rows = query_e40_stations(conn, limit=5)
    assert len(rows) == 5
    assert all(r["entity_id"] and r["entity_name"] for r in rows)
    fts_cnt = conn.execute("SELECT COUNT(*) FROM fts_moea_global WHERE domain_code = 'e40'").fetchone()[0]
    assert fts_cnt > 0
    conn.close()

    # 冪等性驗證
    run_etl(samples_dir, db_path=db_path)
    conn2 = get_connection_with_udfs(db_path, read_only=True)
    assert get_e40_stats(conn2) == stats
    assert conn2.execute("SELECT COUNT(*) FROM fts_moea_global WHERE domain_code = 'e40'").fetchone()[0] == fts_cnt
    conn2.close()
