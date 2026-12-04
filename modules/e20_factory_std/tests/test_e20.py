import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = MODULE_DIR.parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))

from core.udfs import get_connection_with_udfs
from modules.e20_factory_std.etl import run_etl
from modules.e20_factory_std.commands_e20 import get_e20_stats, query_e20_entities


def test_e20_etl_and_queries(tmp_path):
    db_path = tmp_path / "test_e20.db"
    samples_dir = ROOT_DIR / "data" / "samples"
    res = run_etl(samples_dir, db_path=db_path)
    assert res["status"] == "success"
    assert res["factories"] > 0
    assert res["green_vendors"] > 0

    conn = get_connection_with_udfs(db_path, read_only=True)
    stats = get_e20_stats(conn)
    assert stats["factories"] > 0
    rows = query_e20_entities(conn, limit=5)
    assert len(rows) == 5
    conn.close()
