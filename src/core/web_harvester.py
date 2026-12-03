#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
官網統計報表採集與解析管線 (Web-Report Harvester)
針對無 OpenData API、但官網定期發布 ODS/XLS 統計月報的資料源，
透過 Playwright (本機 Chrome) 自動穿透 SPA/iframe 下載最新報表並解析。
"""

from pathlib import Path
from typing import Optional
import pandas as pd
from playwright.sync_api import sync_playwright

RIS_PORTAL_URL = "https://www.ris.gov.tw/app/portal/346"


def harvest_ris_dialog_report(
    report_button_text: str,
    out_dir: Path,
    prefer_format: str = "ODS",
    timeout_ms: int = 30000,
) -> Path:
    """開啟戶政司統計專區指定報表 Dialog，下載最新一期報表檔案。"""
    out_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        page.goto(RIS_PORTAL_URL, wait_until="networkidle", timeout=timeout_ms)
        page.wait_for_timeout(1500)

        fr = page.frame_locator("iframe").first
        btn = fr.get_by_text(report_button_text, exact=True).first
        btn.click()
        page.wait_for_timeout(1500)

        dialog = fr.locator("#model-view")
        # 1. 選擇文件類型 (ODS / XLS)
        dialog.get_by_text(prefer_format, exact=True).first.click()
        page.wait_for_timeout(300)

        # 2. 選擇最新年份 (select 最後一個 option，如 115 年)
        select_el = dialog.locator("select").first
        options = select_el.locator("option").all()
        if options:
            latest_val = options[-1].get_attribute("value")
            if latest_val:
                select_el.select_option(latest_val)
                page.wait_for_timeout(300)

        # 3. 點擊「下載」按鈕
        with page.expect_download(timeout=timeout_ms) as dl_info:
            dialog.get_by_role("button", name="下載").click()

        dl = dl_info.value
        dest = out_dir / f"ris_{dl.suggested_filename}"
        dl.save_as(dest)
        browser.close()
        return dest


def parse_ods_dataframe(ods_path: Path, sheet_name: Optional[str] = None) -> pd.DataFrame:
    """以 pandas (odfpy) 解析 ODS 統計報表。"""
    if sheet_name is not None:
        return pd.read_excel(ods_path, engine="odf", sheet_name=sheet_name)
    return pd.read_excel(ods_path, engine="odf")
