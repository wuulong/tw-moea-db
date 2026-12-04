import pytest


@pytest.fixture(autouse=True)
def isolate_moea_db(tmp_path, monkeypatch):
    """將測試用的 MOEA_DB_PATH 隔離至暫存目錄，避免觸及外部磁碟或污染正式資料庫。"""
    db_path = tmp_path / "test_moea.db"
    monkeypatch.setenv("MOEA_DB_PATH", str(db_path))
    return db_path
