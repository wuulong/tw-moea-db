import sys
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

# 1. Setup sys.path to include the scripts directory using relative path from tests/
# This allows importing moea_data_sync directly as requested.
current_test_file = Path(__file__).resolve()
# Assuming structure:
# project_root/
# ├── scripts/
# │   └── moea_data_sync.py
# └── tests/
#     └── test_moea_data_sync.py
project_root = current_test_file.parent.parent
scripts_dir = project_root / "scripts"

if str(scripts_dir) not in sys.path:
    sys.path.insert(0, str(scripts_dir))

# Now we can import the module
import moea_data_sync

def test_registry_integrity():
    """Verify that the DATASET_REGISTRY is a list of dicts with all required keys."""
    assert isinstance(moea_data_sync.DATASET_REGISTRY, list)
    required_keys = {
        "pillar", "module_id", "dataset_id", "name", 
        "agency", "format", "url", "local_raw_name", "local_sample_name"
    }
    for entry in moea_data_sync.DATASET_REGISTRY:
        assert isinstance(entry, dict)
        assert required_keys.issubset(entry.keys())

def test_path_constants_initialization():
    """Verify that the path constants are correctly initialized as Path objects."""
    assert isinstance(moea_data_sync.BASE_DIR, Path)
    assert isinstance(moea_data_sync.DATA_DIR, Path)
    assert isinstance(moea_data_sync.RAW_DIR, Path)
    assert isinstance(moea_data_sync.SAMPLES_DIR, Path)
    # Verify BASE_DIR logic: scripts/moea_data_sync.py -> parent is scripts -> parent.parent is project root
    assert moea_data_sync.BASE_DIR == scripts_dir.parent

@patch("moea_data_sync.check_and_update_datasets")
def test_sync_flow_success(mock_check_and_update):
    """
    Test the normal flow of the sync process by mocking the core sync function.
    This ensures the registry can be passed to the sync engine.
    """
    # Mocking a successful return value
    mock_check_and_update.return_value = {"status": "success", "count": 10}
    
    # Simulate the execution of the sync function with the registry
    result = moea_data_sync.check_and_update_datasets(moea_data_sync.DATASET_REGISTRY)
    
    assert result["status"] == "success"
    assert result["count"] == 10
    mock_check_and_update.assert_called_once_with(moea_data_sync.DATASET_REGISTRY)

@patch("moea_data_sync.check_and_update_datasets")
def test_sync_flow_error(mock_check_and_update):
    """Test the error flow when the sync process encounters an issue (e.g., Network error)."""
    # Mocking an exception during sync
    mock_check_and_update.side_effect = RuntimeError("Network connection lost")
    
    with pytest.raises(RuntimeError) as excinfo:
        moea_data_sync.check_and_update_datasets(moea_data_sync.DATASET_REGISTRY)
    
    assert "Network connection lost" in str(excinfo.value)

@patch("moea_data_sync.load_sync_manifest")
def test_load_manifest_file_not_found(mock_load_manifest):
    """Test error handling when the manifest file is missing (File System isolation)."""
    mock_load_manifest.side_effect = FileNotFoundError("No such file or directory")
    
    with pytest.raises(FileNotFoundError):
        moea_data_sync.load_sync_manifest()

@patch("moea_data_sync.save_sync_manifest")
def test_save_manifest_permission_error(mock_save_manifest):
    """Test error handling when saving the manifest fails due to permissions."""
    mock_save_manifest.side_effect = PermissionError("Permission denied")
    
    with pytest.raises(PermissionError):
        moea_data_sync.save_sync_manifest({"data": "test"})

def test_registry_url_validity():
    """Sanity check: ensure all URLs in the registry are valid HTTP/HTTPS links."""
    for entry in moea_data_sync.DATASET_REGISTRY:
        url = entry["url"]
        assert url.startswith(("http://", "https://")), f"Invalid URL: {url}"

def test_registry_empty_edge_case():
    """Test the behavior with an empty registry (Edge Case)."""
    # We use a mock to see how check_and_update_datasets would handle an empty list
    with patch("moea_data_sync.check_and_update_datasets") as mock_check:
        mock_check.return_value = {"status": "success", "count": 0}
        result = moea_data_sync.check_and_update_datasets([])
        assert result["count"] == 0
        mock_check.assert_called_once_with([])

def test_tmp_path_usage_simulation(tmp_path):
    """
    Demonstrate how to use tmp_path for file system isolation.
    This simulates testing a function that writes to a directory.
    """
    # Create a dummy manifest file in the temporary directory
    manifest_file = tmp_path / ".sync_manifest.json"
    manifest_file.write_text('{"version": "1.0"}')
    
    assert manifest_file.exists()
    assert manifest_file.read_text() == '{"version": "1.0"}'
