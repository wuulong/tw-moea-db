#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: combine_book_template.py
description: 專書全本一鍵合訂本打包器範本 (自動過濾重複 Frontmatter 並執行台灣語境淨化)
"""

import re
import subprocess
import sys
from pathlib import Path

BOOK_FILES = [
    "00_toc.md",
    "01_vision_and_mission.md",
    "02_architecture_and_models.md",
    "03_00_structure_guide.md",
    "04_stakeholder_playbooks.md",
    "05_system_engineering_and_governance.md",
    "06_conclusion_and_roadmap.md",
    "07_01_appendix_schema_glossary.md",
    "07_02_appendix_datasets_registry.md",
    "07_03_appendix_cli_reference.md",
    "07_04_appendix_mermaid_diagrams.md",
]


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2].lstrip("\n")
    return text


def combine_book(book_dir: Path, output_name: str = "FULL_BOOK_TAIWAN_MOEA_DB.md"):
    chunks = []
    for fname in BOOK_FILES:
        fpath = book_dir / fname
        if not fpath.exists():
            continue
        content = strip_frontmatter(fpath.read_text(encoding="utf-8"))
        chunks.append(content.strip())
        print(f"📖 [已收錄章節] {fname}")

    out_path = book_dir / output_name
    out_path.write_text("\n\n---\n\n".join(chunks) + "\n", encoding="utf-8")
    print(f"🎉 成功打包 {len(chunks)} 個章節至全本手冊: {out_path}")

    # 自動執行台灣在地語境淨化 (若母專案淨化腳本存在)
    sanitizer = Path(__file__).resolve().parents[4] / "scripts" / "utils" / "sanitize_locale_terms.py"
    if sanitizer.exists():
        subprocess.run([sys.executable, str(sanitizer), "--path", str(out_path), "--fix"], check=False)


if __name__ == "__main__":
    target_dir = Path(__file__).resolve().parents[2] / "book"
    combine_book(target_dir)
