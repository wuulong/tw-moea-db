# 第 4 章：跨部會協同實戰劇本 (`GOV-300` / `A13` / `A18` / `A19` / `A21`)

> 🎯 **本章核心使命**：站在政策分析師、地方稽查人員、防災承辦與研究員的實務角度，透過四個跨部會與多段 Pipe 實戰劇本，展示如何將 `tw-moea-db` (`GOV-A09`) 的產業與水利資料，與農業部、內政部、金管會、衛福部及 `GOV-300` 母大腦串接，解決真實世界的複合型問題。

```mermaid
flowchart LR
    subgraph P1["劇本一：農地工廠聯防"]
        A09_E20["GOV-A09 e20 工廠"] --> A19["GOV-A19 align-farmland"] --> A13["GOV-A13 profile/radar"]
    end
    subgraph P2["劇本二：上市櫃與補助"]
        A09_E50["GOV-A09 e50 補助"] --> G300_2["GOV-300 resolve-tax-id"] --> A21["GOV-A21 companies/align"]
    end
    subgraph P3["劇本三：生技取證追蹤"]
        A09_SYN["GOV-A09 synergy"] --> G300_3["GOV-300 resolve-tax-id"] --> A18["GOV-A18 search 藥證"]
    end
```

---

## 4.1 劇本一：農地工廠與區域人口聯防 (`GOV-A09` × `GOV-A13` × `GOV-A19`)
- **使用角色**：地方產業稽查與國土規劃承辦
- **解決痛點**：單靠經濟部工廠名錄無法判斷工廠是否坐落於農地，也無法得知周邊人口密度與防災風險。
- **三部會協作步驟**：
  ```bash
  # 1. GOV-A09: 取得特定縣市臨時工廠清單與地址
  python scripts/moea_cli.py e20 --county 南投縣 --type TEMP_FACTORY -j -n 10
  # 2. GOV-A19 (tw-agro-db): 透過 align-farmland 比對是否位於農地範圍
  # 3. GOV-A13 (tw-moi-db): 透過 profile 與 radar 查詢該鄉鎮人口密度與國土雷達風險
  ```

---

## 4.2 劇本二：上市櫃治理與研發補助全景 (`GOV-A09` × `GOV-A21` × `GOV-300`)
- **使用角色**：金融風控與產業投資分析師
- **解決痛點**：評估一家企業的研發實力與公司治理風險時，需要同時看到經濟部的補助實績與金管會的公開發行/裁罰紀錄。
- **三部會協作步驟**：
  ```bash
  # 1. GOV-A09: 導出高額研發補助企業統編 (如 12724944)
  TID=$(python scripts/moea_cli.py e50 --min-amount 500000 -j -n 1 | jq -r '.[0].tax_id')
  # 2. GOV-300: 全政府統編跨庫聯查
  python ../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id "$TID" -j
  # 3. GOV-A21 (tw-fsc-db): 透過 companies / align 檢查上市櫃財報與監理紀錄
  ```

---

## 4.3 劇本三：生技研發取證追蹤 (`GOV-A09` × `GOV-A18` × `GOV-300`)
- **使用角色**：生技產業研究員
- **解決痛點**：追蹤獲得經濟部 SBIR 生技補助的廠商，是否成功取得衛福部藥證或醫材許可證。
- **三部會協作步驟**：
  ```bash
  # 1. GOV-A09: 彙整企業工廠與 SBIR 研發補助全景
  python scripts/moea_cli.py synergy 22067948
  # 2. GOV-300 & GOV-A18: 透過 resolve-tax-id 路由至 meddb_cli.py search 追蹤取證進度
  python ../../../events-2026Q3/gov-db-in/tw-gov-db/scripts/govdb_cli.py resolve-tax-id 22067948 -j
  ```

---

## 4.4 劇本四：經濟部內部六段連續 Pipe 穿透 (`e00`–`e60`)
- **使用角色**：進階資料分析師
- **實戰指令**（全程無需中介暫存檔）：
  ```bash
  python scripts/moea_cli.py e20 益鋐 -j | python scripts/moea_cli.py e50 -j | python scripts/moea_cli.py search -j | python scripts/moea_cli.py e20 -j | python scripts/moea_cli.py e30 -j | python scripts/moea_cli.py e50 -j
  ```
- 詳細各部會實測結果請見 [cross_ministry_recipes.md](../scripts/manuals/cross_ministry_recipes.md)。
