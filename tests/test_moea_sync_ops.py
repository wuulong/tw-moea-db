#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for moea_sync_ops.py"""

import json
import sys
import urllib.parse
from pathlib import Path
from unittest.mock import MagicMock

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import moea_sync_ops


def _setup_globals(tmp_path, monkeypatch, registry):
    data_dir = tmp_path / "data"
    raw_dir = data_dir / "raw"
    samples_dir = data_dir / "samples"
    meta_path = data_dir / ".sync_manifest.json"
    monkeypatch.setattr(moea_sync_ops, "DATA_DIR", data_dir, raising=False)
    monkeypatch.setattr(moea_sync_ops, "RAW_DIR", raw_dir, raising=False)
    monkeypatch.setattr(moea_sync_ops, "SAMPLES_DIR", samples_dir, raising=False)
    monkeypatch.setattr(moea_sync_ops, "SYNC_META_PATH", meta_path, raising=False)
    monkeypatch.setattr(moea_sync_ops, "DATASET_REGISTRY", registry, raising=False)
    monkeypatch.setattr(moea_sync_ops.urllib, "parse", urllib.parse, raising=False)
    return data_dir, raw_dir, samples_dir, meta_path


def test_load_and_save_sync_manifest(tmp_path, monkeypatch):
    _, _, _, meta_path = _setup_globals(tmp_path, monkeypatch, [])
    assert moea_sync_ops.load_sync_manifest() == {}

    manifest = {"DS-1": {"sha256": "abc123"}}
    moea_sync_ops.save_sync_manifest(manifest)
    assert meta_path.exists()
    assert moea_sync_ops.load_sync_manifest() == manifest

    meta_path.write_text("{corrupt", encoding="utf-8")
    assert moea_sync_ops.load_sync_manifest() == {}


def test_check_and_update_datasets_skip_304(tmp_path, monkeypatch):
    registry = [
        {
            "dataset_id": "D1",
            "name": "測試資料集",
            "url": "https://example.gov.tw/d1.csv",
            "local_raw_name": "d1.csv",
            "local_sample_name": "d1_sample.csv",
        }
    ]
    _, raw_dir, _, _ = _setup_globals(tmp_path, monkeypatch, registry)
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "d1.csv").write_text("h\n1\n", encoding="utf-8")

    monkeypatch.setattr(
        moea_sync_ops,
        "check_remote_header_modified",
        lambda url, etag, lm: (False, {}),
        raising=False,
    )
    moea_sync_ops.check_and_update_datasets(dry_run=False, skip_etl=True)
    assert moea_sync_ops.load_sync_manifest() == {}


def test_check_and_update_datasets_dry_run(tmp_path, monkeypatch, capsys):
    registry = [
        {
            "dataset_id": "D1",
            "name": "測試資料集",
            "url": "https://example.gov.tw/d1.csv",
            "local_raw_name": "d1.csv",
            "local_sample_name": "d1_sample.csv",
        }
    ]
    _setup_globals(tmp_path, monkeypatch, registry)
    monkeypatch.setattr(
        moea_sync_ops,
        "check_remote_header_modified",
        lambda url, etag, lm: (True, {"etag": "e1", "last_modified": "lm1"}),
        raising=False,
    )
    moea_sync_ops.check_and_update_datasets(dry_run=True, skip_etl=True)
    out = capsys.readouterr().out
    assert "DRY_RUN" in out
    assert moea_sync_ops.load_sync_manifest() == {}


def test_check_and_update_datasets_download_and_sample(tmp_path, monkeypatch):
    registry = [
        {
            "dataset_id": "D1",
            "name": "測試資料集",
            "url": "https://example.gov.tw/d1.csv",
            "local_raw_name": "d1.csv",
            "local_sample_name": "d1_sample.csv",
        }
    ]
    _, raw_dir, samples_dir, _ = _setup_globals(tmp_path, monkeypatch, registry)
    monkeypatch.setattr(
        moea_sync_ops,
        "check_remote_header_modified",
        lambda url, etag, lm: (True, {"etag": "e-head", "last_modified": "lm-head"}),
        raising=False,
    )
    monkeypatch.setattr(
        moea_sync_ops,
        "compute_file_sha256",
        lambda p: "hash-new",
        raising=False,
    )

    content = "col\n" + "\n".join(str(i) for i in range(30)) + "\n"
    mock_resp = MagicMock()
    mock_resp.read.return_value = content.encode("utf-8")
    mock_resp.headers = {"ETag": "e-resp", "Last-Modified": "lm-resp"}
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = False
    monkeypatch.setattr(moea_sync_ops.urllib.request, "urlopen", lambda req, timeout=30: mock_resp)

    moea_sync_ops.check_and_update_datasets(dry_run=False, skip_etl=False)
    assert (raw_dir / "d1.csv").exists()
    sample_lines = (samples_dir / "d1_sample.csv").read_text(encoding="utf-8").splitlines()
    assert len(sample_lines) == 21
    manifest = moea_sync_ops.load_sync_manifest()
    assert manifest["D1"]["etag"] == "e-resp"
    assert manifest["D1"]["sha256"] == "hash-new"


def test_check_and_update_datasets_sha256_match(tmp_path, monkeypatch):
    registry = [
        {
            "dataset_id": "D1",
            "name": "測試資料集",
            "url": "https://example.gov.tw/d1.csv",
            "local_raw_name": "d1.csv",
            "local_sample_name": "d1_sample.csv",
        }
    ]
    _, _, _, _ = _setup_globals(tmp_path, monkeypatch, registry)
    moea_sync_ops.save_sync_manifest({"D1": {"sha256": "same-hash", "etag": "old"}})
    monkeypatch.setattr(
        moea_sync_ops,
        "check_remote_header_modified",
        lambda url, etag, lm: (True, {}),
        raising=False,
    )
    monkeypatch.setattr(moea_sync_ops, "compute_file_sha256", lambda p: "same-hash", raising=False)

    mock_resp = MagicMock()
    mock_resp.read.return_value = b"col\n1\n"
    mock_resp.headers = {}
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = False
    monkeypatch.setattr(moea_sync_ops.urllib.request, "urlopen", lambda req, timeout=30: mock_resp)

    moea_sync_ops.check_and_update_datasets(dry_run=False, skip_etl=True)
    assert moea_sync_ops.load_sync_manifest()["D1"]["etag"] == "old"
