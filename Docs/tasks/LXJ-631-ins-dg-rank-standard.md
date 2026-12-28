# 任务卡：LXJ-631（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`1906a45d`（LXJ-630 收尾指针，工作提交 `3e185dd0`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/InsDungeonScript/InsDGRankStandard.bin`（CMHFile base `20040308`，simple 解码，源 437 B → 解码 423 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，9 行 × 9 个 tab 分隔整数字段，CRLF × 8、无尾换行、无表头无空行）解码冻结为 `Assets/Data/InsDGRankStandard.csv` + `Assets/Data/ins_dg_rank_standard_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_InsDGRankStandard`（`FLXJInsDGRankStandardRow : FTableRowBase`，9 行，行名 = 十进制 `EntryId`），并提供只读 C++ 访问 `LXJInsDGRankStandards::All()`（按 `EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj631_analyze.py` / `lxj631_xref.py` 实测）：
源 sha256 `a4d856da07c88e14064d318267b5984f362f84a0d07d72e4f83d1a1da3ef1de7`，解码 sha256 `4d5ec6e866ff049d841e82bf716b1666a75a6bbb92f52a875c4d5f374804318d`，首行十六进制 `3109723030303009…`（`1\t720000\t780000\t900000\t1000000\t100\t90\t80\t60`）。
9 行（`EntryId` 与 `Value1..Value8`）：`1: 720000,780000,900000,1000000,100,90,80,60`、`2: 780000,900000,1140000,1300000,120,105,90,65`、`3: 1860000,1890000,1980000,2100000,270,245,220,190`、`4: 2100000,2220000,2520000,2700000,230,210,185,150`、`5: 2400000,2800000,3200000,3500000,900,650,600,500`、`6`–`9` 与第 1 行 `Value1..Value8` 完全相同（仅 `EntryId` 不同）。
结构自洽：`EntryId` 1..9 连续；每行 `Value1 < Value2 < Value3 < Value4` 且 `Value5 > Value6 > Value7 > Value8`；每列 5 个不同值（`Value1` 720000..2400000、`Value2` 780000..2800000、`Value3` 900000..3200000、`Value4` 1000000..3500000、`Value5` 100..900、`Value6` 90..650、`Value7` 80..600、`Value8` 60..500）；值行去重后 5 种（第 1/6/7/8/9 行同值）。
文本扫描 `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）：`InsDGRankStandard` / `InsDGRank` / `RankStandard` / `RankStd` / `RankInfo` **0 命中**；`RankDlg` 2 命中是 `cWindowManager.cpp/.h` 的 `GuildRankDialog` 条目（非本表消费方）；同目录 5 张 companion 表（`InsDGClearRequital` / `InsDGMission` / `InsDGMissionString` / `InsDG_EntranceCondition` / `InsDungeonInfo`）在 version base 15042016 下 blocked，未解析未使用。**列语义（阈值/排名/奖励/百分比/时限均属 `hypothesis`）与消费方未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 672 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`QUEST_REGEN_*` 常量段、`load_quest_regen`、`render_quest_regen_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_quest_regen_table`、`main`）
- `Source/LingXuJie/LXJQuestRegenTable.h`、`LXJQuestRegen.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJQuestRegenTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-630-quest-regen.md`、`Docs/tasks/LXJ-630-quest-regen.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/InsDGRankStandard.csv`、`Assets/Data/ins_dg_rank_standard_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJInsDGRankStandardTable.h`、`Source/LingXuJie/LXJInsDGRankStandard.h`、`Source/LingXuJie/LXJInsDGRankStandard.cpp`
- `Source/LingXuJie/Private/Tests/LXJInsDGRankStandardTests.cpp`
- `Docs/tasks/LXJ-631-ins-dg-rank-standard.md`、`Docs/reports/LXJ-631-ins-dg-rank-standard.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `InsDGRankStandard.bin` 接入玩法/副本/排名/奖励系统；不把 `Value1..Value8` 解释成已验证的分数阈值、名次、奖励或百分比——只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入二十四张表的行为。
- 不重烤 Shipping；不扩到其它表（companion 5 表 blocked、TitanBreakList / SiegeWarMapInfo / FullMoonRate 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJInsDGRankStandardRow`；重启限流 3 次/60 分钟：最近 close **00:09:00 / 00:20:59 / 00:59:06**，解锁 = **最早一条 00:09:00 + 60 分钟 = 01:09:00**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`INS_DG_RANK_*` 常量、`load_ins_dg_rank()`（严格 UTF-8 + 重编码相等、CRLF × 8 无尾换行、9 行 × 9 tab 字段、canonical 整数字面量、逐行 == 实测值、EntryId 1..9、每行 V1<V2<V3<V4 与 V5>V6>V7>V8、每列互异数/与第 1 行同值行统计）、`render_ins_dg_rank_csv()`（10 列 `Name,EntryId,Value1..Value8`，行名 = 十进制 EntryId）、`render_ins_dg_rank_schema()`（fields 证据、行明细、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`ins_dg_rank_rows=%d`）/ `check_outputs`（`InsDGRankStandard : 9 rows, EntryId 1..9, Value 60..3500000, distinct rows 5, rows equal to row1 1/6/7/8/9`）/ `import_ins_dg_rank_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJInsDGRankStandardTable.h`（`FLXJInsDGRankStandardRow`：9 个 int32 UPROPERTY：`EntryId`、`Value1`..`Value8`）、`LXJInsDGRankStandard.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `EntryId` 升序 + `FindByEntryId()`）、`Private/Tests/LXJInsDGRankStandardTests.cpp`（`LingXuJie.InsDGRankStandard.Table`：9 行 + 全部 9 行锚点逐字段 + 行名=EntryId + 每行升降序 + 5 种值行 + 第 1/6/7/8/9 行等同 + 边界行不存在；`LingXuJie.InsDGRankStandard.Reader`：`All()` 9 条 + 排序 + `FindByEntryId` 命中/未命中）。
3. 等限流解锁（≥01:09:00）→ `py Tools/editor_restart.py --action close --reason "LXJ-631 class layout: new FLXJInsDGRankStandardRow USTRUCT for DT_InsDGRankStandard"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_InsDGRankStandard` 并核对前二十四张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-631-ins-dg-rank-standard.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十五张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj631_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# InsDGRankStandard : 9 rows, EntryId 1..9, Value 60..3500000, distinct rows 5, rows equal to row1 1/6/7/8/9
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4 quest_regen_rows=16 ins_dg_rank_rows=9
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_InsDGRankStandard rows=9
bash Tools/run_tests.sh
# completed=73 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`InsDGRankStandard.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、9 行 × 9 列逐值落 CSV/schema/DataTable/C++ 读取；行名 = `EntryId`；每行升降序与第 6-9 行等同第 1 行、每列 5 个互异值均有机器断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `InsDGRankStandard.bin` 的反编译源码/文档**（扫描 0 命中）；`Value1..Value8` 的运行时含义、单位与消费方未证；第 6-9 行为何与第 1 行同值未证；同目录 5 张 companion 表 blocked 未解析；`1000000` 与 GuildLevel 第 4 行数值巧合不构成关联证据；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj631_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj631_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 `git log`（LXJ-631），交接指针由 `py Tools/handoff.py --spec Saved/AgentScratch/lxj631_handoff.json` 生成；完整证据写 `Docs/reports/LXJ-631-ins-dg-rank-standard.md`。
- 验收：`py Tools/authoritative_tables.py --check` → `InsDGRankStandard : 9 rows, EntryId 1..9, Value 60..3500000, distinct rows 5, rows equal to row1 1/6/7/8/9` + `AUTHORITATIVE_TABLES: PASS ... ins_dg_rank_rows=9`；`uepy.sh` → `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_InsDGRankStandard rows=9`（25 张全 PASS）；`run_tests.sh` → `completed=73 failed=0 / ALL TESTS PASSED`（InsDGRankStandard.Table/.Reader Success）；`log_scan.sh` → `RESULT: 0`；`preflight.py` → `PREFLIGHT: ready`。
- 偏差与风险：首轮测试返工 1 次（CSV 漏写 `EntryId` 字段列导致 DataTable 整行左移，首轮 73/2；改成 `[EntryId, EntryId, Value1..Value8]` 重导后 73/0），已沉淀教训 L175；按 L174 等到 01:09:13 限流解锁（2 条 in window）后关编辑器；盲区：InsDGRankStandard.bin 无消费方源码，Value1..Value8 语义未证（not_interpreted），第 6-9 行等同第 1 行含义未证，companion 5 表 blocked，未接玩法、未 Shipping、未跑 PIE。
