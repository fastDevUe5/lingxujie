# LXJ-765 报告：C03 表 2026 下游重接（22 张 2026 表 → 目录按 2026 重接 + 下游影响台账）

日期：2027-01-01；任务卡：`Docs/tasks/LXJ-765.md`；原资产修改：`否`（只读 2026 已装客户端 `C:\MoyoI\新墨香\Resource\**\*.bin`、2025 固定源 `moxiang-study\client\Resource\**\*.bin`、研究区只读 `Tools/mhfile_codec.py` 与 `Docs/recon/c-c03.json`/`b-needs-owner.json`；写工程 `Tools/`、`Assets/OriginalClient/{staging,manifests}/`、`Docs/`；WBP 读回临时换入 staging 后原样还原，不改任何 `.uasset`）。
起点：`current.json.next_candidates[0]` = `c03_tables_2026_downstream`；前置 LXJ-755（22 表 2026 shape 对照）、LXJ-719/749（P3-02 shape-only 目录）。

## 1. 做了什么

- 新增 `Tools/c03_tables_2026_downstream.py`（`--write / --check`，默认 `--check`）：
  - **只读重解 110 张 C03 表的 2026 文件**（`C:\MoyoI\新墨香\Resource\**\*.bin`，研究区只读 `mhfile_codec.decode_record` / `text_kind`）得 2026 shape（7 显示字段 + `profiled` 规则 `uniform_columns is not None`）；冻结输入 sha（`c-c03.json` / LXJ-752 loose / LXJ-755 diff / LXJ-719 staging / `authoritative_manifest.json` / `authoritative_inventory.json`）。
  - **88 张**（不在 LXJ-752 `shared_diff`）：2025/2026 两侧实算 sha256 相等，且 2026 shape == `c-c03.json` recon（7+1 字段逐项）。
  - **22 张**（`shared_diff ∩ c-c03` == LXJ-755 台账 22 表）：2026 shape == LXJ-755 `*_2026`（逐字段 + sha/size/decoded_bytes），2025 重解 shape == `c-c03.json` 且 == LXJ-755 `*_2025`；loose 台账两侧 sha/size 与实算一致。
  - 产出 3 个文件（见 §5）：派生源 `Assets/OriginalClient/manifests/c03-shape-source-2026.json`（110 表 × 8 字段 + 2026 `checks` + `derived_from`）；2026 staging `Assets/OriginalClient/staging/c03-shape-catalog-2026.json`（与 LXJ-719 staging 同形，`catalog_id: p3-c03-shape-catalog-2026-v1`，110 × 7 字段，`source_path/source_sha256` 指派生源；工具内跑与 C++ `LXJCatalog::LoadStagingFile` 同规则的契约谓词）；下游台账 `Assets/OriginalClient/manifests/c03-catalog-2026-apply.json`（决定 / 22 表前后 shape + `rows_common` / 88 unchanged / `catalog_refs_2026` 110 × `shape_sha256` / `downstream`）。
  - `--check`：重解重算 == 磁盘三文件；任何不一致打印 PROBLEM 并 FAIL。
- 引擎读回（临时脚本 `Saved/scratch/lxj765_readback_swap.py`，运行中编辑器 pid 6272）：**临时**把 2026 staging 字节写入 `Assets/OriginalClient/staging/c03-shape-catalog.json` → 官方 `ULXJOriginalPanelLibrary::ReadPanelStaticTree(WBP_P3Catalog_C)` 读回静态树 → `finally` 还原 2025 staging 原字节并 sha256 复核 → `Saved/scratch/lxj765_verify_readback.py` 用 LXJ-719 `compare_static_tree` 口径比对 2026 staging 与 2025 staging。证据 `Saved/OriginalClient/c03-2026/engine-readback.json`。
- 覆盖矩阵/文档：新单元 `X.APPLY.CATALOG_2026`（readback_verified / static_extract / n/a）；`M2.CATALOG.TABLES` notes 追加（保持 `differs`）；`X.DIFF.TABLES` notes 追加；计划 §1/§3/§7/§9/§10；`Docs/AUTHORITATIVE-TABLES.md` 新增「2026 已装版下游状态」节。

## 2. 结果（`C03_DOWNSTREAM_2026: PASS tables=110 unchanged=88 changed=22 rows_2025=160374 rows_2026=165493 uniform=87 varying=23 decoded_bytes_2026=12558476 catalog_sha=2ebbe17163d3 dt_affected=16 dt_retaken=0`）

**22 张 2025→2026 shape 变化（原版事实，2026 实解；不命名列）**

| 表（`Resource/` 下） | 变字段 | rows | uniform_columns | version_base | type（仅变的） | rows_common | 下游 DT（manifest 行数） |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `AutoHuntingInfo.bin` | rows,uniform_columns | 23→104 | None→5 | 同 | 同 | 20 | DT_AutoHuntingInfo 18 |
| `AvatarEquip.bin` | rows | 1745→2187 | 26→26 | 同 | 同 | 1736 | DT_AvatarEquip 1745 |
| `Client/ModList_M.bin` | type,rows | 857→956 | 1→1 | 同 | 6335→2850 | 856 | DT_ModListM 855 |
| `Client/ModList_W.bin` | type,rows | 857→956 | 1→1 | 同 | 4787→2459 | 856 | DT_ModListW 855 |
| `Client/MonsterSpeechList.bin` | version_base | 3390→3390 | 2→2 | 15042016→20230131 | 同 | 3389 | 无 DT（2025 blocked → 2026 可解） |
| `Client/PhysiqueHairList.bin` | type,rows | 193→335 | 2→2 | 同 | 1118→390 | 193 | DT_PhysiqueHairList 193 |
| `Client/TCImgList.bin` | rows | 255→362 | None→None | 同 | 同 | 0 | DT_TCImgList 254 |
| `Client/Tooltipinfo.bin` | rows | 26120→28859 | 1→1 | 同 | 同 | 26045 | DT_TooltipInfo 4155 |
| `Client/WearedHatListIncludeHair.bin` | type,version_base,rows | 92→120 | 2→2 | 15042016→20230131 | 393→1209 | 92 | 无 DT（2025 blocked → 2026 可解） |
| `DealCashItem_N.bin` | （无） | 402→402 | None→None | 同 | 同 | 399 | DT_DealCashItem 368 |
| `Dealitem.bin` | type,version_base,rows | 1092→1093 | None→None | 15042016→20230131 | 42→18468 | 1071 | 无 DT（2025 blocked → 2026 可解） |
| `FilterWord.bin` | type,rows | 9873→9875 | 1→1 | 同 | 18468→6335 | 9873 | DT_FilterWord 9872 |
| `ItemList.bin` | rows,uniform_columns | 18075→18951 | 61→63 | 同 | 同 | 0 | DT_Item 18075 |
| `ItemMixList.bin` | rows | 65312→65584 | 28→28 | 同 | 同 | 59786 | DT_ItemMixList 65312 |
| `ItemRandomboxCeiling.bin` | type,rows | 18→236 | None→None | 同 | 198→8560 | 1 | DT_ItemRandomboxCeiling 5 |
| `MonsterList.bin` | rows | 659→663 | 79→79 | 同 | 同 | 659 | DT_Monster 659 |
| `PetList.bin` | rows | 138→148 | 51→51 | 同 | 同 | 138 | DT_PetList 138 |
| `PetMergeList.bin` | type,rows | 114→120 | 5→5 | 同 | 1805→3870 | 114 | DT_PetMergeList 114 |
| `QuestScript/QuestString.bin` | type,version_base,rows | 9342→9341 | None→None | 15042016→20230131 | 42→18468 | 1 | 无 DT（2025 blocked → 2026 可解） |
| `SkillList.bin` | rows | 1907→1911 | 151→151 | 同 | 同 | 1903 | DT_Skill 1907 |
| `SpecialFeatureItem.bin` | type,version_base,rows | 20→22 | None→None | 15042016→20230131 | 42→344 | 19 | 无 DT（2025 blocked → 2026 可解） |
| `StaticNpc.bin` | type,version_base,rows | 394→382 | 7→7 | 15042016→20230131 | 4380→4846 | 364 | 无 DT（2025 blocked → 2026 可解） |

**汇总（台账 `totals`）**
- 110 表：88 张 2025/2026 字节相同（沿 2025 recon shape）；22 张字节不同 → 2026 shape；其中 `shape_changed=21`，`Resource/DealCashItem_N.bin` 7 个显示字段全同但字节不同（`rows_common=399`）。
- `changed_field_counts`：`rows` 20 张、`type` 11 张、`version_base` 6 张、`uniform_columns` 2 张（`AutoHuntingInfo` None→5、`ItemList` 61→63）；`status`/`encoding_heuristic` 0 张。
- 合计：rows 160,374→165,493（+5,119）；`profiled_rows` 137,413→142,228；`profiled_columns` 1,073→1,080；`uniform_width` 86→87 / `varying_width` 24→23；`decoded_bytes` 12,112,047→12,558,476；`version_bases` 2026 `{15042016:29, 20040308:42, 20150413:12, 20230131:27}`；编码直方图不变 `{binary:20, cp949:31, utf-8:59}`。
- 2026 派生源 `c03-shape-source-2026.json`（30,609 B，sha256 `7ead3fc29e45…`）；2026 staging `c03-shape-catalog-2026.json`（26,574 B，sha256 `2ebbe17163d3e801d619f8195ed9cf5722e13b8bb61c47f0447e896962214444`）；台账 `c03-catalog-2026-apply.json`（59,023 B，sha256 `87f26f179664…`）。

## 3. 引擎读回（WBP_P3Catalog 能否消费 2026 staging）

- 运行中编辑器 pid 6272（L_Character 默认视角）：`Saved/scratch/lxj765_readback_swap.py`（uepy）→ `C03_READBACK_2026: OK widgets=889 entries_probe=889 restored_ok=True`。
  - 临时换入 2026 staging（sha `2ebbe17163d3…`）后，官方 `ULXJOriginalPanelLibrary::ReadPanelStaticTree(/Game/OriginalClient/P3/ui/WBP_P3Catalog.WBP_P3Catalog_C)` 读回树：`entries=110 / source_match=110 / shown_fields=7 / column_semantics=0 / widget_count=889`（`CanvasPanel 1, ScrollBox 1, VerticalBox 1, HorizontalBox 110, TextBlock 776`），`mismatch_count=0`（`compare_static_tree` 对 2026 staging）——即 `LXJCatalog::LoadStagingFile` 接受 2026 staging（7 字段恰好、holdout 顺序、display_fields 顺序、110 表唯一路径）并用 UMG 官方 API 建出与 2026 值逐格一致的树。
  - 同一棵树对 2025 staging：`source_match=89`（88 unchanged + `DealCashItem_N`）、`mismatch_count=39` —— 恰等于 39 个变化字段（rows 20 + type 11 + version_base 6 + uniform_columns 2），例如 `P3E002_F3 text 'rows=104' != 'rows=23'`、`P3E003_F3 'rows=2187' != 'rows=1745'`、`P3E017_F1 'type=2850' != 'type=6335'`。
  - `finally` 还原 2025 staging 原字节，sha256 `d08edfed8e7e…` 复核一致；`git status` 中 staging 未变。证据 `Saved/OriginalClient/c03-2026/engine-readback.json`（`static_tree_sha256 133f62402461…`，engine `5.8.4-58902052+++UE5+Release-5.8`）。
- 回归：`py Tools/original_import/p3_catalog.py --check` → `ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0`；`--self-test` → `SELF-TEST 20 false promotions rejected`。

## 4. 下游（`downstream` 段）

- **目录（catalog）**：`wired=false`。2026 重接数据（staging + 源）已产出并验证可被 WBP 消费；但 `WBP_P3Catalog` 默认仍读冻结的 LXJ-719 staging（`Assets/OriginalClient/staging/c03-shape-catalog.json`，`LXJCatalog::StagingRelPath`），因为切换会改写 LXJ-719 证据链（staging/plan/ledger/readback 的 `staging_sha256`、`source_match`）并需改 C++ 自动化测试常量（`UniformWidthCount 86→87`、`NullShown 24→23`）与 C++ 测试 `StagingShapeOnly`/`GroupingAndNullColumns`。切换步骤（后续卡，需 owner 批关编辑器）：改源码取 2026 源 → `p3_catalog.py --assemble` → headless UE `--build`/`--readback` → `--check`/`--self-test` → `run_tests.sh` 重跑。
- **玩法（authoritative_tables）**：`state=not_retaken`，`dt_affected=16`，`dt_retaken=0`。`Assets/Data/authoritative_manifest.json`（2025 源，77 个有 provenance 的条目）里 16 个条目对应 22 张变化表中的 16 张（`items→DT_Item`、`skills→DT_Skill`、`monsters→DT_Monster`、`pet_list`/`pet_merge_list`、`avatar_equip`、`mod_list_m`/`mod_list_w`、`physique_hair_list`、`tc_img_list`、`tooltip_info`、`deal_cash_item`、`filter_word`、`item_mix_list`、`item_randombox_ceiling`、`auto_hunting_info`；每条 manifest `provenance.source_sha256` == 2025 文件实算 sha），全部标 `not_retaken_needs_owner`；另 **6 张**（`MonsterSpeechList` / `WearedHatListIncludeHair` / `Dealitem` / `QuestString` / `SpecialFeatureItem` / `StaticNpc`）在 2025 inventory 为 `blocked`（`unknown_aes_key_version_15042016`，inventory sha == 2025 文件实算 sha），**无 DT**；2026 这 6 张 `version_base` 变为 `20230131`（零密钥）可解（LXJ-755/本卡实解）。`Tools/authoritative_tables.py` 内置解码器仍把 `15042016` 当 blocked，`Assets/Data/*` 未改。
- **玩法单元（gameplay_units）**：`M1.MAP17.{COMBAT,MONSTERS,LOOT_INVENTORY,PROGRESSION}` 保持 `pending_diff`；门 `B02/B03/B04/B05` 全部 `needs_owner`、`runtime_admitted=false`（读自 `Docs/recon/b-needs-owner.json` 并断言）；`M1.MAP17.HUD` 的 `pending_diff` 是 InterfaceScript/Image 非 C03。

## 5. 门禁（本卡运行）

```
py Tools/c03_tables_2026_downstream.py --write
# C03_DOWNSTREAM_2026: WROTE Assets/OriginalClient/manifests/c03-shape-source-2026.json
# C03_DOWNSTREAM_2026: WROTE Assets/OriginalClient/staging/c03-shape-catalog-2026.json
# C03_DOWNSTREAM_2026: WROTE Assets/OriginalClient/manifests/c03-catalog-2026-apply.json
# C03_DOWNSTREAM_2026: PASS tables=110 unchanged=88 changed=22 rows_2025=160374 rows_2026=165493 uniform=87 varying=23 decoded_bytes_2026=12558476 catalog_sha=2ebbe17163d3 dt_affected=16 dt_retaken=0
py Tools/c03_tables_2026_downstream.py --check
# C03_DOWNSTREAM_2026: PASS tables=110 unchanged=88 changed=22 rows_2025=160374 rows_2026=165493 uniform=87 varying=23 decoded_bytes_2026=12558476 catalog_sha=2ebbe17163d3 dt_affected=16 dt_retaken=0
bash Tools/uepy.sh Saved/scratch/lxj765_readback_swap.py
# C03_READBACK_2026: OK widgets=889 entries_probe=889 restored_ok=True
py Saved/scratch/lxj765_verify_readback.py
# C03_READBACK_2026: PASS widgets=889 source_match_2026=110 source_match_2025=89 restored_ok=True tree_sha=133f62402461
py Tools/original_import/p3_catalog.py --check
# ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/c03_tables_2026_diff.py --check
# C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515
py Tools/triage_diff_2026.py --check
# DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0
py Tools/replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0
```

（其余收尾门禁：`audit_data.py` 末行 `skill doc : matches FIXED_PAYLOAD_17`（inputs 10/11 既有 BLK-001）；`audit_original_client_plan.py` / `audit_research_unblock_plan.py` / `audit_tooling.sh` / `log_scan.sh` / `retro.py check` / `harvest_skill.py --check` / `preflight.py` 全绿；`check_package_freshness.py` → `PACKAGE STALE` 预期，未重烤 Shipping。）

## 6. 覆盖与盲区

- **覆盖**：110 张 C03 表 2026 字节实解（88 张 2025/2026 sha 实算相等且 2026 shape == `c-c03.json`；22 张 2026 shape == LXJ-755 且 2025 shape == `c-c03.json`，sha/size/decoded_bytes 三方一致）× 7 显示字段；2026 派生源/staging/台账的确定性 `--check`（文件字节级）；`LXJCatalog::LoadStagingFile` 同规则契约谓词（Python 镜像 + 引擎读回双证）；WBP_P3Catalog 临时换入 2026 staging 的官方 `ReadPanelStaticTree` 读回树 110/110（889 widgets，0 mismatch；对 2025 staging 差 39 格）、2025 staging sha 还原复核；`p3_catalog.py --check/-self-test`、`c03_tables_2026_diff.py --check`、`triage_diff_2026.py --check` 回归 PASS；下游映射每一条均以 manifest/inventory 的 sha 与 2025 文件实算对照。
- **盲区**：
  - `WBP_P3Catalog` 默认路径仍读 2025 staging（`wired=false`；LXJ-719 证据链冻结）；切换接线需关编辑器重跑 headless `p3_catalog.py --assemble/--build/--readback` + 改 C++ 测试常量（86/24→87/23）→ 后续卡（owner 批）。
  - **玩法 DataTable 未重接**：`Assets/Data/*`（manifest/CSV/schema）与 `/Game/Data/DT_*` 仍是 CN2025 源；`Tools/authoritative_tables.py` 内置解码器仍把 `15042016` 当 blocked（研究区 `mhfile_codec` 已可解；2026 这 6 张为 `20230131` 零密钥）；`M1.MAP17.*` 原型单元保持 `pending_diff`。重接需 owner 决策（B02/B03/B04/B05）与单独卡（`authoritative_tables.py` 有大量 2025 实测不变量与 78 个 DT_* 资产）。
  - `type` 字段 11 张变化属容器元数据，未解释；`rows_common=0`（ItemList/TCImgList）等行内容语义差异未查明（只报计数）；不含列名/列语义/玩法数值（shape-only 契约）。
  - 2026 独有的 6 张 Resource 新表（`Npc_Script*.bin`、`PotionBoxItemList.bin`、`SelectBoxItem.bin`、`Client/BigMapCategoryList.bin`，LXJ-753 loose-only）不在 C03 110 表内，未纳入本台账。
  - 引擎读回是「临时换入 staging → 读回 → 还原」的验证法，不是把 2026 staging 设为 WBP 默认数据源；读回证据在 `Saved/`（不入库，重跑用 scratch 脚本）。

## 7. 产物

- 新建：`Tools/c03_tables_2026_downstream.py`、`Assets/OriginalClient/manifests/c03-shape-source-2026.json`、`Assets/OriginalClient/staging/c03-shape-catalog-2026.json`、`Assets/OriginalClient/manifests/c03-catalog-2026-apply.json`、`Docs/tasks/LXJ-765.md`、本报告。
- 修改：`Docs/plans/replica-coverage.json` → `Docs/REPLICA-COVERAGE.md`（新单元 `X.APPLY.CATALOG_2026`；`M2.CATALOG.TABLES`/`X.DIFF.TABLES` notes；`baseline.catalog_2026*`）、`Docs/plans/replica-global-plan.md`（§1/§3/§7/§9/§10）、`Docs/AUTHORITATIVE-TABLES.md`（2026 下游状态节）、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（第 821 节）。
- 临时（`Saved/`）：`Saved/scratch/lxj765_readback_swap.py`、`Saved/scratch/lxj765_verify_readback.py`、`Saved/OriginalClient/c03-2026/engine-readback-output.json`、`Saved/OriginalClient/c03-2026/engine-readback.json`。
- 未改：`Assets/OriginalClient/staging/c03-shape-catalog.json`（LXJ-719 staging 原字节）、`p3-catalog-*.json`、`Saved/OriginalClient/p3-02/*`、`Assets/Data/*`、C++、任何原版资产；未关编辑器、未运行原客户端、未联网。
