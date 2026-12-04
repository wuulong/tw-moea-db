import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = MODULE_DIR.parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))
sys.path.insert(0, str(MODULE_DIR))

from core.udfs import get_connection_with_udfs
from modules.e30_energy.etl import run_etl
from modules.e30_energy.commands_e30 import get_e30_stats, query_e30_entities


def test_e30_etl_and_queries(tmp_path):
    db_path = tmp_path / "test_e30.db"
    samples_dir = ROOT_DIR / "data" / "samples"
    res = run_etl(samples_dir, db_path=db_path)
    assert res["status"] == "success"
    assert res["stats"] > 0
    assert res["vendors"] > 0

    conn = get_connection_with_udfs(db_path, read_only=True)
    stats = get_e30_stats(conn)
    assert stats["total"] > 0
    rows = query_e30_entities(conn, limit=5)
    assert len(rows) == 5
    conn.close()
