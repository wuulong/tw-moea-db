import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = MODULE_DIR.parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))

from core.udfs import get_connection_with_udfs
from modules.e50_sme.etl import run_etl
from modules.e50_sme.commands_e50 import get_e50_stats, query_e50_entities


def test_e50_etl_and_queries(tmp_path):
    db_path = tmp_path / "test_e50.db"
    samples_dir = ROOT_DIR / "data" / "samples"
    res = run_etl(samples_dir, db_path=db_path)
    assert res["status"] == "success"
    assert res["grants"] > 0
    assert res["vendors"] > 0

    conn = get_connection_with_udfs(db_path, read_only=True)
    stats = get_e50_stats(conn)
    assert stats["total"] > 0
    rows = query_e50_entities(conn, limit=5)
    assert len(rows) == 5
    conn.close()
