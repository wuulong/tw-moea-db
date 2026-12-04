import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = MODULE_DIR.parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))
sys.path.insert(0, str(MODULE_DIR))

from core.udfs import get_connection_with_udfs
from etl import run_etl
from commands_e10 import get_e10_stats, query_e10_entities


def test_e10_etl_and_queries(tmp_path):
    db_path = tmp_path / "test_e10.db"
    samples_dir = ROOT_DIR / "data" / "samples"
    res = run_etl(samples_dir, db_path=db_path)
    assert res["status"] == "success"
    assert res["companies"] > 0
    assert res["businesses"] > 0

    conn = get_connection_with_udfs(db_path, read_only=True)
    stats = get_e10_stats(conn)
    assert 0 < stats["companies"] <= res["companies"]
    assert 0 < stats["businesses"] <= res["businesses"]

    rows = query_e10_entities(conn, limit=5)
    assert len(rows) == 5
    assert all(r["tax_id"] and r["entity_name"] for r in rows)
    assert any(r["county"] for r in rows)
    assert any(r["setup_date"] and "-" in r["setup_date"] for r in rows)

    fts_cnt = conn.execute(
        "SELECT COUNT(*) FROM fts_moea_global WHERE domain_code = 'e10'"
    ).fetchone()[0]
    assert fts_cnt >= stats["total"]
    conn.close()

    # 冪等性驗證：重複執行 run_etl 筆數應維持一致
    run_etl(samples_dir, db_path=db_path)
    conn2 = get_connection_with_udfs(db_path, read_only=True)
    assert get_e10_stats(conn2) == stats
    assert conn2.execute("SELECT COUNT(*) FROM fts_moea_global WHERE domain_code = 'e10'").fetchone()[0] == fts_cnt
    conn2.close()
