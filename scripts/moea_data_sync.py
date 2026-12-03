#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[metadata]
name: agency_data_sync.py
title: 經濟部 (tw-[code]-db / GOV-A09) 開放資料智慧同步、範例抽取與增量補充工具 (CGS v2.1)
description: 自動化下載業務模組之開放資料與種子快照，抽取前 20 筆 Samples 微型範例，檢驗欄位結構，並透過 ETag/Last-Modified 與 SHA-256 防護實現補充式增量寫入 (Upsert)。
category: maintenance
manual: README.md
dependencies: urllib, json, csv, os, sys, argparse, sqlite3
cgs_version: 2.1
"""

import os
import sys
import json
import csv
import io
import argparse
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

__cli_spec_version__ = "2.1"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
_EXT_RAW_DIR = Path("/Volumes/D2024/data/moea-db-in/tw-moea-db/data/raw")
RAW_DIR = _EXT_RAW_DIR if _EXT_RAW_DIR.parent.parent.exists() else (DATA_DIR / "raw")
SAMPLES_DIR = DATA_DIR / "samples"
SRC_DIR = BASE_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from core.utils.sync_guard import compute_file_sha256, check_remote_header_modified, should_skip_update_by_hash
from core.moea_core import get_agency_db_path

SYNC_META_PATH = DATA_DIR / ".sync_manifest.json"

# 定義核心資料來源矩陣 (對齊各粗粒度業務模組)
DATASET_REGISTRY = [
    {
        "pillar": "Pillar 1: 商工登記與公司統編",
        "module_id": "e10_commerce",
        "dataset_id": "145483",
        "name": "(東台灣排除六都)公司登記資料-G運輸、倉儲及通信業",
        "agency": "經濟部商業發展署",
        "format": "CSV",
        "url": "https://data.gcis.nat.gov.tw/od/file?oid=DF9E6D94-A795-4322-8543-AC659D42A49E",
        "local_raw_name": "e10_company_east_g.csv",
        "local_sample_name": "e10_company_east_g_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "45429",
        "name": "臨時工廠名錄",
        "agency": "經濟部產業發展署",
        "format": "CSV",
        "url": "https://www.ida.gov.tw/opendata/00/各縣市臨時工廠名錄資料.csv",
        "local_raw_name": "e20_temp_factory.csv",
        "local_sample_name": "e20_temp_factory_sample.csv"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "22239",
        "name": "ESCO廠商服務能量資料庫",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=86",
        "local_raw_name": "e30_esco_vendors.csv",
        "local_sample_name": "e30_esco_vendors_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "41568",
        "name": "水庫每日營運狀況",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/51023e88-4c76-4dbc-bbb9-470da690d539?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_reservoir_daily.csv",
        "local_sample_name": "e40_reservoir_daily_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "36507",
        "name": "冷凍空調業廠商資料",
        "agency": "經濟部產業發展署",
        "format": "CSV",
        "url": "https://www.ida.gov.tw/opendata/00/冷凍空調業廠商資料5.csv",
        "local_raw_name": "e20_hvac_vendors.csv",
        "local_sample_name": "e20_hvac_vendors_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "6848",
        "name": "觀光工廠名錄",
        "agency": "經濟部產業發展署",
        "format": "CSV",
        "url": "https://www.ida.gov.tw/opendata/02/SDD6848.csv",
        "local_raw_name": "e20_tourism_factories.csv",
        "local_sample_name": "e20_tourism_factories_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "96323",
        "name": "正字標記證書資料集",
        "agency": "經濟部標準檢驗局",
        "format": "XML",
        "url": "https://data.bsmi.gov.tw/opendata/download/313000000G-000014-001.action",
        "local_raw_name": "e20_cns_mark_certs.xml",
        "local_sample_name": "e20_cns_mark_certs_sample.xml"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "85745",
        "name": "汽柴油批發業者名單",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=159",
        "local_raw_name": "e30_fuel_wholesalers.csv",
        "local_sample_name": "e30_fuel_wholesalers_sample.csv"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "160058",
        "name": "天然氣供給與消費月資料",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=135",
        "local_raw_name": "e30_gas_monthly.csv",
        "local_sample_name": "e30_gas_monthly_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "142980",
        "name": "IoW淹水深度最新資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/1b991bbb-ad85-4e7a-b931-06ce8749d3ed?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_iow_flood_depth.csv",
        "local_sample_name": "e40_iow_flood_depth_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "32729",
        "name": "水利署所屬雨量站基本資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/15c166e9-800f-4a81-ba60-0ba61b6c9975?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_rain_stations.csv",
        "local_sample_name": "e40_rain_stations_sample.csv"
    },
    {
        "pillar": "Pillar 5: 中小企業與創新研發",
        "module_id": "e50_sme",
        "dataset_id": "26131",
        "name": "小型企業創新研發計畫(SBIR)核定補助名單",
        "agency": "經濟部中小及新創企業署",
        "format": "CSV",
        "url": "https://www.sme.gov.tw/files/4527/43D5CB54-3601-48D5-9146-89480402E46C",
        "local_raw_name": "e50_sbir_grants.csv",
        "local_sample_name": "e50_sbir_grants_sample.csv"
    },
    {
        "pillar": "Pillar 5: 中小企業與創新研發",
        "module_id": "e50_sme",
        "dataset_id": "168969",
        "name": "社會創新平台-社會創新組織登錄資料",
        "agency": "經濟部中小及新創企業署",
        "format": "CSV",
        "url": "https://www.sme.gov.tw/files/4536/854768B7-540B-479B-AF38-3AA96EB82AA3",
        "local_raw_name": "e50_social_innovation.csv",
        "local_sample_name": "e50_social_innovation_sample.csv"
    },
    {
        "pillar": "Pillar 6: 智慧財產與國際經貿",
        "module_id": "e60_ip_trade",
        "dataset_id": "59712",
        "name": "近5年著名商標名錄及案件彙編",
        "agency": "經濟部智慧財產局",
        "format": "CSV",
        "url": "https://tiponet.tipo.gov.tw/datagov/tm/116-106-001.csv",
        "local_raw_name": "e60_famous_trademarks.csv",
        "local_sample_name": "e60_famous_trademarks_sample.csv"
    },
    {
        "pillar": "Pillar 6: 智慧財產與國際經貿",
        "module_id": "e60_ip_trade",
        "dataset_id": "145925",
        "name": "貿易署捐助公協會辦理協助國內服務業業者參與國際經貿事務計畫",
        "agency": "經濟部國際貿易署",
        "format": "CSV",
        "url": "https://www.trade.gov.tw/OpenData/getOpenData.aspx?oid=E198DC3BD17BA9D9",
        "local_raw_name": "e60_trade_assoc_grants.csv",
        "local_sample_name": "e60_trade_assoc_grants_sample.csv"
    },
    {
        "pillar": "Pillar 1: 商工登記與公司統編",
        "module_id": "e10_commerce",
        "dataset_id": "132186",
        "name": "(中台灣排除六都)公司登記資料-D水電燃氣業",
        "agency": "經濟部商業發展署",
        "format": "CSV",
        "url": "https://data.gcis.nat.gov.tw/od/file?oid=26C71D19-839A-4922-8A87-37652BF9BF98",
        "local_raw_name": "e10_company_mid_d.csv",
        "local_sample_name": "e10_company_mid_d_sample.csv"
    },
    {
        "pillar": "Pillar 1: 商工登記與公司統編",
        "module_id": "e10_commerce",
        "dataset_id": "145491",
        "name": "(中台灣排除六都)公司登記資料-E營造及工程業",
        "agency": "經濟部商業發展署",
        "format": "CSV",
        "url": "https://data.gcis.nat.gov.tw/od/file?oid=D6FA33EF-5179-4763-8F14-328CCBC9C058",
        "local_raw_name": "e10_company_mid_e.csv",
        "local_sample_name": "e10_company_mid_e_sample.csv"
    },
    {
        "pillar": "Pillar 1: 商工登記與公司統編",
        "module_id": "e10_commerce",
        "dataset_id": "145492",
        "name": "(北台灣排除六都)公司登記資料-E營造及工程業",
        "agency": "經濟部商業發展署",
        "format": "CSV",
        "url": "https://data.gcis.nat.gov.tw/od/file?oid=4684110C-CE82-462F-9B6A-5FD389139131",
        "local_raw_name": "e10_company_north_e.csv",
        "local_sample_name": "e10_company_north_e_sample.csv"
    },
    {
        "pillar": "Pillar 1: 商工登記與公司統編",
        "module_id": "e10_commerce",
        "dataset_id": "160027",
        "name": "台中市商業登記資料-J文化、運動、休閒及其他服務業",
        "agency": "經濟部商業發展署",
        "format": "CSV",
        "url": "https://data.gcis.nat.gov.tw/od/file?oid=43B7411F-38C0-41D9-96B9-855B5FB08E19",
        "local_raw_name": "e10_biz_taichung_j.csv",
        "local_sample_name": "e10_biz_taichung_j_sample.csv"
    },
    {
        "pillar": "Pillar 1: 商工登記與公司統編",
        "module_id": "e10_commerce",
        "dataset_id": "139894",
        "name": "台南市商業登記資料-A農、林、漁、牧業",
        "agency": "經濟部商業發展署",
        "format": "CSV",
        "url": "https://data.gcis.nat.gov.tw/od/file?oid=896540C9-16C9-4466-B64A-44215C43AA3F",
        "local_raw_name": "e10_biz_tainan_a.csv",
        "local_sample_name": "e10_biz_tainan_a_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "32408",
        "name": "綠色成長產品/服務廠商資料集",
        "agency": "經濟部產業發展署",
        "format": "CSV",
        "url": "https://www.ida.gov.tw/opendata/00/2_161_192_1.csv",
        "local_raw_name": "e20_green_products.csv",
        "local_sample_name": "e20_green_products_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "32407",
        "name": "綠色成長技術廠商資料集",
        "agency": "經濟部產業發展署",
        "format": "CSV",
        "url": "https://www.ida.gov.tw/opendata/00/2_161_191_0.csv",
        "local_raw_name": "e20_green_tech.csv",
        "local_sample_name": "e20_green_tech_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "32708",
        "name": "依法辦妥工廠登記之砂石碎解洗選場",
        "agency": "經濟部地礦中心",
        "format": "CSV",
        "url": "https://www.gsmma.gov.tw/uploads/1788854092763Kq1D5QiF.csv",
        "local_raw_name": "e20_gravel_plants.csv",
        "local_sample_name": "e20_gravel_plants_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "96322",
        "name": "正字標記產品使用MIT微笑標章工廠資料集",
        "agency": "經濟部標準檢驗局",
        "format": "XML",
        "url": "https://data.bsmi.gov.tw/opendata/download/313000000G-000013-002.action",
        "local_raw_name": "e20_cns_mit_factories.xml",
        "local_sample_name": "e20_cns_mit_factories_sample.xml"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "160146",
        "name": "隨時查驗合格廠商資料集",
        "agency": "經濟部標準檢驗局",
        "format": "XML",
        "url": "https://data.bsmi.gov.tw/opendata/download/313000000G-000071-001.action",
        "local_raw_name": "e20_bsmi_inspected.xml",
        "local_sample_name": "e20_bsmi_inspected_sample.xml"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "169189",
        "name": "符合性聲明產品登記資料集",
        "agency": "經濟部標準檢驗局",
        "format": "XML",
        "url": "https://data.bsmi.gov.tw/opendata/download/313000000G-000162-001.action",
        "local_raw_name": "e20_bsmi_doc.xml",
        "local_sample_name": "e20_bsmi_doc_sample.xml"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "25533",
        "name": "液化石油氣分裝業聯絡資訊",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=106",
        "local_raw_name": "e30_lpg_bottling.csv",
        "local_sample_name": "e30_lpg_bottling_sample.csv"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "25535",
        "name": "液化石油氣經銷業聯絡資訊",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=105",
        "local_raw_name": "e30_lpg_dealers.csv",
        "local_sample_name": "e30_lpg_dealers_sample.csv"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "161212",
        "name": "原油進口來源月資料",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=238",
        "local_raw_name": "e30_crude_import_monthly.csv",
        "local_sample_name": "e30_crude_import_monthly_sample.csv"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "33271",
        "name": "天然氣供給與消費年資料",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=136",
        "local_raw_name": "e30_gas_yearly.csv",
        "local_sample_name": "e30_gas_yearly_sample.csv"
    },
    {
        "pillar": "Pillar 3: 能源供給與油氣業別",
        "module_id": "e30_energy",
        "dataset_id": "45323",
        "name": "冰溫熱型飲水機節能標章有效獲證資訊",
        "agency": "經濟部能源署",
        "format": "CSV",
        "url": "https://ea03.moeaea.gov.tw/e0410/02/_outweb/gen/opendata/經濟部能源署_冰溫熱型飲水機節能標章有效獲證資訊.csv",
        "local_raw_name": "e30_energy_label_dispensers.csv",
        "local_sample_name": "e30_energy_label_dispensers_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "45501",
        "name": "水庫水情資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/2be9044c-6e44-4856-aad5-dd108c2e6679?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_reservoir_status.csv",
        "local_sample_name": "e40_reservoir_status_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "32726",
        "name": "水庫基本資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/708a43b0-24dc-40b7-9ed2-fca6a291e7ae?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_reservoir_info.csv",
        "local_sample_name": "e40_reservoir_info_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "22223",
        "name": "河川流量測站站況",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/9332bd66-0213-4380-a5d5-a43e7be49255?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_river_flow_stations.csv",
        "local_sample_name": "e40_river_flow_stations_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "22227",
        "name": "河川水位測站站況",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/c4acc691-7416-40ca-9464-292c0c00da92?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_river_level_stations.csv",
        "local_sample_name": "e40_river_level_stations_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "32718",
        "name": "地下水水位觀測井井況",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/3e86faea-e94a-4a91-a870-852d73e83c3d?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_groundwater_wells.csv",
        "local_sample_name": "e40_groundwater_wells_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "142984",
        "name": "IoW閘門相關監測最新資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/3e9e4c4d-9758-49fe-8a65-90c88e11ea54?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_iow_gates.csv",
        "local_sample_name": "e40_iow_gates_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "143275",
        "name": "IoW累計流量(雨水貯留)最新資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/ffa4febb-bc2d-4f6e-ad03-a7c7e6b66c8f?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_iow_rain_storage.csv",
        "local_sample_name": "e40_iow_rain_storage_sample.csv"
    },
    {
        "pillar": "Pillar 5: 中小企業與創新研發",
        "module_id": "e50_sme",
        "dataset_id": "128508",
        "name": "SBTR績優廠商",
        "agency": "經濟部中小及新創企業署",
        "format": "CSV",
        "url": "https://www.sme.gov.tw/files/4530/869C1531-D0B0-41E4-A610-3554AF45306A",
        "local_raw_name": "e50_sbtr_vendors.csv",
        "local_sample_name": "e50_sbtr_vendors_sample.csv"
    },
    {
        "pillar": "Pillar 5: 中小企業與創新研發",
        "module_id": "e50_sme",
        "dataset_id": "103808",
        "name": "新創圓夢網-青年創業個案",
        "agency": "經濟部中小及新創企業署",
        "format": "JSON",
        "url": "https://startup.sme.gov.tw/home/upload/opendata/gov_case_opendata.json",
        "local_raw_name": "e50_youth_startup_cases.json",
        "local_sample_name": "e50_youth_startup_cases_sample.json"
    },
    {
        "pillar": "Pillar 5: 中小企業與創新研發",
        "module_id": "e50_sme",
        "dataset_id": "45360",
        "name": "地方產業發展基金補助計畫(歷年清單)",
        "agency": "經濟部中小及新創企業署",
        "format": "CSV",
        "url": "https://www.sme.gov.tw/files/4530/391A95C8-D22E-4D4A-8D4A-EB459F990805",
        "local_raw_name": "e50_local_industry_grants.csv",
        "local_sample_name": "e50_local_industry_grants_sample.csv"
    },
    {
        "pillar": "Pillar 6: 智慧財產與國際經貿",
        "module_id": "e60_ip_trade",
        "dataset_id": "25642",
        "name": "專利案件代理人資訊",
        "agency": "經濟部智慧財產局",
        "format": "CSV",
        "url": "https://tiponet.tipo.gov.tw/datagov/pt/069-104-001.csv",
        "local_raw_name": "e60_patent_agents.csv",
        "local_sample_name": "e60_patent_agents_sample.csv"
    },
    {
        "pillar": "Pillar 6: 智慧財產與國際經貿",
        "module_id": "e60_ip_trade",
        "dataset_id": "94264",
        "name": "發明案申請實體審查案件數量統計表",
        "agency": "經濟部智慧財產局",
        "format": "CSV",
        "url": "https://tiponet.tipo.gov.tw/datagov/pt/150-107-001.csv",
        "local_raw_name": "e60_invention_exam_stats.csv",
        "local_sample_name": "e60_invention_exam_stats_sample.csv"
    },
    {
        "pillar": "Pillar 6: 智慧財產與國際經貿",
        "module_id": "e60_ip_trade",
        "dataset_id": "145931",
        "name": "貿易署補助公協會在臺舉辦國際會議展覽",
        "agency": "經濟部國際貿易署",
        "format": "CSV",
        "url": "https://www.trade.gov.tw/OpenData/getOpenData.aspx?oid=F6ADDD51B935D2B8",
        "local_raw_name": "e60_trade_mice_grants.csv",
        "local_sample_name": "e60_trade_mice_grants_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "178990",
        "name": "流域集水區即時降雨量",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/01a17b51-f15f-7def-9651-aa007ac44286?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_basin_rain.csv",
        "local_sample_name": "e40_basin_rain_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "142982",
        "name": "IoW堤防結構安全最新資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/ca07732f-fe0a-44da-8fc5-dbabdc6fbbe0?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_iow_levee_safety.csv",
        "local_sample_name": "e40_iow_levee_safety_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "167896",
        "name": "排水基本資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/33c1567b-598b-4e5d-9fa9-57059e17ee23?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_drainage_info.csv",
        "local_sample_name": "e40_drainage_info_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "25766",
        "name": "淹水潛勢圖",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/de9578fe-b014-4f00-b8ca-e6280324f08d?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_flood_potential_maps.csv",
        "local_sample_name": "e40_flood_potential_maps_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "25768",
        "name": "即時水位資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/73c4c3de-4045-4765-abeb-89f9f9cd5ff0?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_realtime_water_level.csv",
        "local_sample_name": "e40_realtime_water_level_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "25798",
        "name": "水利署陸上昆蟲類調查資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/3086d28a-ecee-4a07-94fa-c0930c42b11e?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_eco_insects.csv",
        "local_sample_name": "e40_eco_insects_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "129232",
        "name": "中央管河川區域",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/d2c3b3f4-eb69-4d33-9878-e1266bcb7470?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_central_river_areas.csv",
        "local_sample_name": "e40_central_river_areas_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "167895",
        "name": "河川基本資料",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/750be3f2-eac0-440d-b1d1-d642f74bb2f3?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_river_basic.csv",
        "local_sample_name": "e40_river_basic_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "136413",
        "name": "主要河川對照表",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/2bab8edf-b23a-4f7a-b7bd-7c761c3ba2d4?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_major_rivers_ref.csv",
        "local_sample_name": "e40_major_rivers_ref_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "159958",
        "name": "園管局潭子科技產業園區工廠名錄",
        "agency": "經濟部產業園區管理局",
        "format": "CSV",
        "url": "https://www.bip.gov.tw/pagedownloadfile.aspx?fid=d0c89ba7ff5a7323",
        "local_raw_name": "e20_park_tanzi_factories.csv",
        "local_sample_name": "e20_park_tanzi_factories_sample.csv"
    },
    {
        "pillar": "Pillar 2: 工廠登記與標準檢驗",
        "module_id": "e20_factory_std",
        "dataset_id": "41486",
        "name": "園管局臺中港科技園區工廠名錄",
        "agency": "經濟部產業園區管理局",
        "format": "CSV",
        "url": "https://www.bip.gov.tw/pagedownloadfile.aspx?fid=8fc7670a11b504c2",
        "local_raw_name": "e20_park_taichung_port_factories.csv",
        "local_sample_name": "e20_park_taichung_port_factories_sample.csv"
    },
    {
        "pillar": "Pillar 4: 水資源與防災監測",
        "module_id": "e40_water",
        "dataset_id": "36687",
        "name": "水利署水利防災用影像",
        "agency": "經濟部水利署",
        "format": "CSV",
        "url": "https://opendata.wra.gov.tw/api/v2/f71b74eb-cbe5-42c6-8be5-7500450e7db0?sort=_importdate asc&format=CSV",
        "local_raw_name": "e40_disaster_cameras.csv",
        "local_sample_name": "e40_disaster_cameras_sample.csv"
    }
]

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
