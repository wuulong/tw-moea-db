#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""moea_sync_ops.py - MOEA 同步狀態清單讀寫與增量更新檢查核心"""

import json
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

def load_sync_manifest() -> Dict[str, Any]:
    if SYNC_META_PATH.exists():
        try:
            return json.loads(SYNC_META_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def save_sync_manifest(manifest: Dict[str, Any]):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SYNC_META_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

def check_and_update_datasets(target_db_path: Optional[str] = None, dry_run: bool = False, skip_etl: bool = False):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    
    manifest = load_sync_manifest()
    updated_datasets = []
    
    print(f"📡 [SYNC_GUARD] 開始檢測 {len(DATASET_REGISTRY)} 個資料來源是否有更新...")
    for entry in DATASET_REGISTRY:
        d_id = entry["dataset_id"]
        url = urllib.parse.quote(entry["url"], safe=":/?=&%+")
        raw_path = RAW_DIR / entry["local_raw_name"]
        sample_path = SAMPLES_DIR / entry["local_sample_name"]
        
        cached_meta = manifest.get(d_id, {})
        cached_etag = cached_meta.get("etag")
        cached_lm = cached_meta.get("last_modified")
        cached_sha256 = cached_meta.get("sha256")
        
        # 1. HTTP HEAD 標頭探針
        is_mod, head_info = check_remote_header_modified(url, cached_etag, cached_lm)
        if not is_mod and raw_path.exists():
            print(f"  ⏭️  [304/Headers Match] 略過 {entry['name']} (無遠端異動)")
            continue
            
        if dry_run:
            print(f"  🔍 [DRY_RUN] 偵測到可能更新: {entry['name']}")
            updated_datasets.append(entry)
            continue
            
        # 2. 下載新資料
        print(f"  📥 正在下載: {entry['name']} ➔ {raw_path.name}...")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                content_bytes = resp.read()
                raw_path.write_bytes(content_bytes)
                
            new_etag = resp.headers.get("ETag") or head_info.get("etag")
            new_lm = resp.headers.get("Last-Modified") or head_info.get("last_modified")
        except Exception as e:
            print(f"  ⚠️ 下載失敗: {e}")
            continue
            
        # 3. 檢查 SHA-256 雜湊
        new_sha256 = compute_file_sha256(raw_path)
        if cached_sha256 and new_sha256 == cached_sha256:
            print(f"  ⏭️  [SHA-256 Match] 內容完全一致，略過入庫: {entry['name']}")
            continue
            
        # 4. 抽取 Samples 微型真值 (20 筆)
        try:
            lines = raw_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if lines:
                sample_path.write_text("\n".join(lines[:21]) + "\n", encoding="utf-8")
        except Exception as e:
            print(f"  ⚠️ Sample 抽取異常: {e}")
            
        manifest[d_id] = {
            "name": entry["name"],
            "url": url,
            "etag": new_etag,
            "last_modified": new_lm,
            "sha256": new_sha256,
            "last_synced_at": datetime.now().isoformat()
        }
        updated_datasets.append(entry)
        print(f"  ✅ [UPDATED] {entry['name']} 已更新並保存樣本")
        
    save_sync_manifest(manifest)
    
    if updated_datasets and not skip_etl:
        print(f"\n🚀 觸發補充式增量 ETL 入庫 (共 {len(updated_datasets)} 個資料集)...")
        # TODO: 調用各模組 ETL (以 INSERT OR REPLACE 補充式更新)
        print("💡 請執行 just build-f00 重新聚合全域倒排索引。")
    elif not updated_datasets:
        print("\n🎉 所有資料集皆為最新，無須增量更新。")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="經濟部 智慧同步與增量防護工具")
    parser.add_argument("--check-updates", action="store_true", help="檢查遠端資料是否有更新並增量入庫")
    parser.add_argument("--dry-run", action="store_true", help="僅預檢遠端標頭不實際下載")
    parser.add_argument("--no-etl", action="store_true", help="僅下載不執行 ETL")
    parser.add_argument("--db", default=None, help="指定目標資料庫路徑")
    args = parser.parse_args()
    
    if args.check_updates or args.dry_run:
        check_and_update_datasets(target_db_path=args.db, dry_run=args.dry_run, skip_etl=args.no_etl)
    else:
        parser.print_help()
