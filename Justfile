# Justfile for tw-[code]-db (經濟部開放資料智庫)

PYTHON := "/Users/wuulong/opt/anaconda3/envs/m2504/bin/python"

# 1. 核心單元測試與母大腦連鎖驗證
test:
	@echo "🧪 執行經濟部核心與母大腦連鎖單元測試..."
	PYTHONPATH=src {{PYTHON}} tests/test_moea_core.py

# 1.1 執行 F00 通用庫與 Master Hub 獨立測試
test-f00:
	@echo "🧪 執行 F00 母模組獨立測試..."
	{{PYTHON}} modules/00_master_hub/tests/test_00.py

# 1.2 執行 F00 Master Hub 聚合全域倒排索引
build-f00:
	@echo "🌐 聚合全域倒排索引 (FTS5)..."
	{{PYTHON}} modules/00_master_hub/etl.py

# 2. 週期性資料更新與增量補充入庫 (Smart Sync Guard)
agency-data-check:
	@echo "🔄 檢查經濟部資料來源遠端更新 (ETag/Last-Modified/SHA-256)..."
	{{PYTHON}} scripts/agency_data_sync.py --check-updates

# 3. CLI 快速查詢
status:
	@echo "📊 檢查資料庫運作狀態看板..."
	{{PYTHON}} src/cli/moea_cli.py status

version:
	@echo "🏷️ 查看 CLI 版本號..."
	{{PYTHON}} src/cli/moea_cli.py version
