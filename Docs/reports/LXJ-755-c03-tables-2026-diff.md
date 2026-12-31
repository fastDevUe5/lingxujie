# LXJ-755 报告：22 张不同 C03 表的 2026 重新解码与 shape 对照

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-755.md`；原资产修改：`否`（只读两侧 `Resource/**/*.bin` 与 `c-c03.json` / LXJ-752 台账；只读 import 研究区 `mhfile_codec.py`）。

## 1. 做了什么

- 新增 `Tools/c03_tables_2026_diff.py`（`--write / --check`）：取 `Docs/recon/c-c03.json` 的 110 表 ∩ LXJ-752 loose `shared_diff`（22 张），对每张表读 **2025**（`moxiang-study\client`）与 **2026**（`C:\MoyoI\新墨香`）两侧字节，用研究区 `mhfile_codec.decode_record`（只读）解码，比较：
  - 文件 size/sha256、解码字节 sha256、version_base、type、编码启发式；
  - 行数、列数直方图、uniform_columns、是否 uniform；
  - **行 multiset 交集**：`rows_common` / `rows_only_2025` / `rows_only_2026`；
  - 校验 2025 侧行数 == `c-c03.json` 原值（全 22 张一致）。
- 台账 `Assets/OriginalClient/manifests/c03-tables-2026-diff.json`（含每表两侧哈希与 above 数据）；`--check` 重算比对并打印 PASS 行。

## 2. 结果（`C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515`）

| 表 | 行数 2025→2026 | 共同行 | only25 | only26 | 列数 25→26 | version_base 25→26 | 字节 25→26 |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| `AutoHuntingInfo.bin` | 23 → 104 | 20 | 3 | 84 | None → 5 | 20230131 → 同 | 862 → 3,502 |
| `AvatarEquip.bin` | 1,745 → 2,187 | 1,736 | 9 | 451 | 26 → 26 | 同 | 99,934 → 125,262 |
| `Client/ModList_M.bin` | 857 → 956 | 856 | 1 | 100 | 1 → 1 | 同 | 13,310 → 15,646 |
| `Client/ModList_W.bin` | 857 → 956 | 856 | 1 | 100 | 1 → 1 | 同 | 13,710 → 16,030 |
| `Client/MonsterSpeechList.bin` | 3,390 → 3,390 | 3,389 | 1 | 1 | 2 → 2 | **15042016 → 20230131** | 97,230 → 97,230 |
| `Client/PhysiqueHairList.bin` | 193 → 335 | 193 | 0 | 142 | 2 → 2 | 同 | 1,758 → 3,038 |
| `Client/TCImgList.bin` | 255 → 362 | **0** | 255 | 362 | None → None | 同 | 22,526 → 45,406 |
| `Client/Tooltipinfo.bin` | 26,120 → 28,859 | 26,045 | 75 | 2,814 | 1 → 1 | 同 | 492,654 → 548,958 |
| `Client/WearedHatListIncludeHair.bin` | 92 → 120 | 92 | 0 | 28 | 2 → 2 | **15042016 → 20230131** | 1,230 → 1,598 |
| `DealCashItem_N.bin` | 402 → 402 | 399 | 3 | 3 | None → None | 同 | 25,342 → 25,342 |
| `Dealitem.bin` | 1,092 → 1,093 | 1,071 | 21 | 22 | None → None | **15042016 → 20230131** | 152,606 → 152,958 |
| `FilterWord.bin` | 9,873 → 9,875 | 9,873 | 0 | 2 | 1 → 1 | 同 | 82,302 → 82,318 |
| `ItemList.bin` | 18,075 → 18,951 | **0** | 18,075 | 18,951 | **61 → 63** | 同 | 2,972,878 → 3,282,638 |
| `ItemMixList.bin` | 65,312 → 65,584 | 59,786 | 5,526 | 5,798 | 28 → 28 | 同 | 6,143,086 → 6,161,246 |
| `ItemRandomboxCeiling.bin` | 18 → 236 | 1 | 17 | 235 | None → None | 同 | 638 → 9,934 |
| `MonsterList.bin` | 659 → 663 | 659 | 0 | 4 | 79 → 79 | 同 | 199,086 → 200,142 |
| `PetList.bin` | 138 → 148 | 138 | 0 | 10 | 51 → 51 | 同 | 31,550 → 33,854 |
| `PetMergeList.bin` | 114 → 120 | 114 | 0 | 6 | 5 → 5 | 同 | 4,558 → 4,894 |
| `QuestScript/QuestString.bin` | 9,342 → 9,341 | 1 | 9,341 | 9,340 | None → None | **15042016 → 20230131** | 144,798 → 135,438 |
| `SkillList.bin` | 1,907 → 1,911 | 1,903 | 4 | 8 | 151 → 151 | 同 | 779,774 → 781,262 |
| `SpecialFeatureItem.bin` | 20 → 22 | 19 | 1 | 3 | None → None | **15042016 → 20230131** | 766 → 814 |
| `StaticNpc.bin` | 394 → 382 | 364 | 30 | 18 | 7 → 7 | **15042016 → 20230131** | 14,110 → 13,646 |

**汇总**：
- 行数合计 **140,878 → 145,997**（+5,119）；共同行 **107,515**；only25 33,363 / only26 38,482。
- 行数：增 18 张、减 2 张（`QuestString` 9,342→9,341、`StaticNpc` 394→382）、持平 2 张（`MonsterSpeechList` 3,390、`DealCashItem_N` 402）。
- `version_base` 15042016 → 20230131：**6 张**（`MonsterSpeechList`、`WearedHatListIncludeHair`、`Dealitem`、`QuestString`、`SpecialFeatureItem`、`StaticNpc`）。
- 列数变 2 张：`ItemList` 61→63、`AutoHuntingInfo` None→5（2025 该表各行列数不齐 5/7，2026 统一 5 列）。
- **行内容几乎全换**：`TCImgList`（common 0 / 255→362）、`ItemList`（common 0 / 18,075→18,951，列数同时 61→63）；`QuestString` common 1、`ItemRandomboxCeiling` common 1。
- `type` 字段有 11 张变化（`ModList_M/W`、`PhysiqueHairList`、`WearedHatListIncludeHair`、`Dealitem`、`FilterWord`、`ItemRandomboxCeiling`、`PetMergeList`、`QuestString`、`SpecialFeatureItem`、`StaticNpc`）——取值属解码容器元数据，**未解释**。

## 3. 覆盖矩阵更新

- `baseline.tables_diff` 路径 + `Tools/replica_coverage.py` 渲染行。
- 新增单元 **`X.DIFF.TABLES`**（`readback_verified`，verify `py Tools/c03_tables_2026_diff.py --check`，expect `C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515`）。
- `M2.CATALOG.TABLES` notes 补 LXJ-755 摘要。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=37 m0=8 m1=10 m2=2 m3=7 x=10 unverified_claims=0` / `STATUS: not_started=5 extracted=3 implemented=8 readback_verified=19 original_verified=0 blocked=2`。
- 计划 §1 / §7 同步。

## 4. 怎么验证的

```bash
py Tools/c03_tables_2026_diff.py --write
# -> C03_TABLES_2026: WROTE Assets/OriginalClient/manifests/c03-tables-2026-diff.json
#    C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515
py Tools/c03_tables_2026_diff.py --check
# -> C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=37 m0=8 m1=10 m2=2 m3=7 x=10 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=8 readback_verified=19 original_verified=0 blocked=2
py Tools/unit_baseline_reconcile.py --check   # UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0
py Tools/triage_diff_2026.py --check          # DIFF_TRIAGE_2026: PASS entries=861 ... uncategorized=0
py Tools/audit_original_client_plan.py        # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                         # PREFLIGHT: ready
bash Tools/audit_tooling.sh                   # RESULT: clean
bash Tools/log_scan.sh                        # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                        # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/retro.py check                       # RESULT: OK
py Tools/harvest_skill.py --check             # class register is up to date
```

## 5. 覆盖范围与盲区

- 覆盖：22 张不同 C03 表的两侧解码 shape 对照（行数/列数/行 multiset 交集/sha/version_base/type），`--check` 可复算；2025 侧 rows 与 `c-c03.json` 22/22 一致；解码 22/22（blocked 0）。
- 盲区：
  - 只做 **shape 级**对照，**不命名列、不解释字段语义/玩法含义**；
  - 行差异只报计数（`rows_only_*`）；**行数相等/接近但内容不同的语义差异未查明**（`MonsterSpeechList` 3,390→3,390 common 3,389；`DealCashItem_N` 402→402 common 399；`SkillList` only25 4 / only26 8；`MonsterList` only26 4 等）；
  - `ItemList` common=0 且列数 61→63、`TCImgList` common=0 的原因未查明（可能是列结构/顺序变化）；
  - `type` 字段变化 11 张未解释（容器元数据）；
  - 下游单元（目录/掉落/技能等）按 2026 重接是后续卡；未运行客户端。

## 6. 下一步（候选）

1. **ui_text_atlas_2026_reextract**：前端面板/UI 用到的 `image_msg.bin` / `image_path.bin` / `2D/6.tif` 等 2026 版本重取或核对（`M0.FRONT.PANELS` differs 直接相关）。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **map19_rebuild**：M1.MAP19.SCENE not_started；LXJ-748 探针 19.* 共享一致 → 用 17 图流程开始 19 图（玉门关）。
4. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
5. **c03_tables_2026_downstream**：把 22 张 2026 表接入下游目录/玩法（按 2026 重接，待 B/观察）。
