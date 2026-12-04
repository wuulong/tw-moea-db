import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
HUB_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))
sys.path.insert(0, str(HUB_DIR))

from core.udfs import get_connection_with_udfs
from commands_00 import build_cross_ministry_payload
from modules.e10_commerce.etl import run_etl as run_e10
from modules.e20_factory_std.etl import run_etl as run_e20
from modules.e50_sme.etl import run_etl as run_e50
from modules.e60_ip_trade.etl import run_etl as run_e60


def test_e00_cross_ministry_payload(tmp_path):
    db_path = tmp_path / "test_synergy.db"
    samples = ROOT_DIR / "data" / "samples"
    run_e10(samples, db_path=db_path)
    run_e20(samples, db_path=db_path)
    run_e50(samples, db_path=db_path)
    run_e60(samples, db_path=db_path)

    conn = get_connection_with_udfs(db_path, read_only=True)
    payload = build_cross_ministry_payload(conn, "00009391")
    conn.close()

    assert payload["tax_id"] == "00009391"
    assert payload["source_domain"] == "GOV-A09"
    assert len(payload["e10_companies"]) == 1
    assert payload["e10_companies"][0]["company_name"] == "旅博股份有限公司"
