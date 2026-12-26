import sys
from pathlib import Path

# 1) Add SCRIPTS_DIR to sys.path and import the module
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / 'scripts'
sys.path.insert(0, str(SCRIPTS_DIR))

import e40_river_audit

import pytest
import sqlite3
import json
from unittest.mock import MagicMock, patch, ANY


@pytest.fixture
def temp_db(tmp_path):
    """Provides a temporary SQLite database path."""
    db_file = tmp_path / "test_moea.db"
    return db_file


@pytest.fixture
def mock_g30_cli(tmp_path):
    """Provides a dummy g30_cli.py path."""
    cli_path = tmp_path / "g30_cli.py"
    cli_path.touch()
    return cli_path


def test_load_g30_rivers_success(mock_g30_cli, monkeypatch):
    """Test load_g30_rivers with successful subprocess execution."""
    mock_data = [
        {"river_code": "12345", "river_name": "Test River", "basin_name": "Test Basin"},
        {"river_code": "67890", "river_name": "Other River", "basin_name": "Other Basin"}
    ]
    
    mock_run = MagicMock()
    mock_run.stdout = json.dumps(mock_data)
    monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: mock_run)
    
    result = e40_river_audit.load_g30_rivers(mock_g30_cli)
    assert result == mock_data
    assert len(result) == 2


def test_load_g30_rivers_not_found(tmp_path, monkeypatch):
    """Test load_g30_rivers when the CLI file does not exist."""
    fake_path = tmp_path / "non_existent.py"
    with pytest.raises(FileNotFoundError):
        e40_river_audit.load_g30_rivers(fake_path)


def test_ensure_river_code_column(temp_db):
    """Test adding the river_code column to the table."""
    with sqlite3.connect(temp_db) as conn:
        conn.execute("CREATE TABLE e40_water_stations (station_id TEXT, station_name TEXT, basin_name TEXT)")
        conn.commit()

    # Case 1: Column doesn't exist, apply=False
    res = e40_river_audit.ensure_river_code_column(conn, apply=False)
    assert res is False
    
    # Case 2: Column doesn't exist, apply=True
    # Note: ensure_river_code_column takes a connection. 
    # We need to re-open or use the same one.
    with sqlite3.connect(temp_db) as conn:
        res = e40_river_code_column_wrapper(conn, apply=True)
        assert res is True
        
        # Verify column exists
        cols = {row[1] for row in conn.execute("PRAGMA table_info(e40_water_stations)")}
        assert "river_code" in cols

    # Case 3: Column already exists
    with sqlite3.connect(temp_db) as conn:
        res = e40_river_code_column_wrapper(conn, apply=True)
        assert res is True


def e40_river_code_column_wrapper(conn, apply):
    """Helper to avoid connection management issues in test."""
    return e40_river_audit.ensure_river_code_column(conn, apply)


def test_audit_stations(temp_db):
    """Test the audit functionality."""
    with sqlite3.connect(temp_db) as conn:
        conn.execute("CREATE TABLE e40_water_stations (station_type TEXT, station_id TEXT, station_name TEXT, river_code TEXT, basin_name TEXT)")
        conn.execute("INSERT INTO e40_water_stations VALUES ('TYPE_A', 'S1', 'N1', '', 'B1')") # missing rc
        conn.execute("INSERT INTO e40_water_stations VALUES ('TYPE_A', 'S2', 'N2', 'RC1', '')") # missing bn
        conn.execute("INSERT INTO e40_water_stations VALUES ('TYPE_A', 'S3', 'N3', 'RC2', 'B2')") # complete
        conn.execute("INSERT INTO e40_water_stations VALUES ('TYPE_B', 'S4', 'N4', '', '')")    # missing both
        conn.commit()

    rows = e40_river_audit.audit_stations(temp_db)
    # Expected: 
    # TYPE_A: total 3, miss_rc 1, miss_bn 1
    # TYPE_B: total 1, miss_rc 1, miss_bn 1
    
    # Convert to dict for easier assertion
    results = {row[0]: row for row in rows}
    assert results['TYPE_A'] == ('TYPE_A', 3, 1, 1)
    assert results['TYPE_B'] == ('TYPE_B', 1, 1, 1)


def test_build_matchers():
    """Test the matcher building logic."""
    rivers = [
        {"river_code": "12345", "river_name": "Long River Name", "basin_name": "Basin A"},
        {"river_code": "1234", "river_name": "Short", "basin_name": "Basin B"},
        {"river_code": "9999", "river_name": "No Basin", "basin_name": ""}, # Should be ignored
        {"river_code": "", "river_name": "No Code", "basin_name": "Basin C"}, # Should be ignored
    ]
    
    prefix_map, name_list = e40_river_audit.build_matchers(rivers)
    
    # Prefix map check (4 digits)
    assert "1234" in prefix_map
    assert prefix_map["1234"] == ("12345", "Basin A")
    
    # Name list check (sorted by length descending)
    assert name_list[0][0] == "Long River Name"
    assert name_list[1][0] == "Short"
    assert len(name_list) == 2


def test_backfill_stations(temp_db, mock_g30_cli, monkeypatch):
    """Test the backfill logic including prefix and name matching."""
    # 1. Setup Mock Rivers
    mock_rivers = [
        {"river_code": "111122", "river_name": "Big River", "basin_name": "Big Basin"},
        {"river_code": "333344", "river_name": "Small River", "basin_name": "Small Basin"},
    ]
    
    def mock_load(path):
        return mock_rivers
    monkeypatch.setattr(e40_river_audit, "load_g30_rivers", mock_load)

    # 2. Setup DB
    with sqlite3.connect(temp_db) as conn:
        conn.execute("CREATE TABLE e40_water_stations (station_id TEXT, station_name TEXT, river_code TEXT, basin_name TEXT)")
        # Match by prefix (1111)
        conn.execute("INSERT INTO e40_water_stations VALUES ('1111001', 'Station A', '', '')")
        # Match by name (Small River)
        conn.execute("INSERT INTO e40_water_stations VALUES ('9999999', 'The Small River Station', '', '')")
        # Already has data (should be skipped)
        conn.execute("INSERT INTO e40_water_stations VALUES ('3333002', 'Station B', '333344', 'Small Basin')")
        # No match
        conn.execute("INSERT INTO e40_water_stations VALUES ('0000000', 'Unknown', '', '')")
        conn.commit()

    # 3. Run Backfill (Dry Run)
    summary = e40_river_audit.backfill_stations(temp_db, mock_g30_cli, apply=False)
    assert summary["matched"] == 2
    assert summary["by_prefix"] == 1
    assert summary["by_name"] == 1
    assert summary["applied"] == 0

    # Verify no changes were made in dry run
    with sqlite3.connect(temp_db) as conn:
        row = conn.execute("SELECT river_code FROM e40_water_stations WHERE station_id='1111001'").fetchone()
        assert row[0] == ""

    # 4. Run Backfill (Apply)
    summary = e40_river_audit.backfill_stations(temp_db, mock_g30_cli, apply=True)
    assert summary["applied"] == 1
    
    # Verify changes
    with sqlite3.connect(temp_db) as conn:
        # Check prefix match
        row1 = conn.execute("SELECT river_code, basin_name FROM e40_water_stations WHERE station_id='1111001'").fetchone()
        assert row1 == ("111122", "Big Basin")
        # Check name match
        row2 = conn.execute("SELECT river_code, basin_name FROM e40_water_stations WHERE station_id='9999999'").fetchone()
        assert row2 == ("333344", "Small Basin")


@patch("e40_river_audit.audit_stations")
@patch("e40_river_audit.backfill_stations")
def test_main_cli(mock_backfill, mock_audit, tmp_path):
    """Test the CLI entry point."""
    # Mocking audit return
    mock_audit.return_value = [("TYPE_A", 10, 1, 1)]
    # Mocking backfill return
    mock_backfill.return_value = {"status": "ok"}

    # Test audit command
    with patch("sys.argv", ["scripts/e40_river_audit.py", "audit"]):
        e40_river_audit.main()
        mock_audit.assert_called_once()

    # Test backfill command
    with patch("sys.argv", ["scripts/e40_river_audit.py", "backfill", "--apply"]):
        e40_river_audit.main()
        mock_backfill.assert_called_once_with(ANY, ANY, apply=True)
