# 任务卡：LXJ-625（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`3fb22808`（LXJ-624 交接指针，工作提交 `019b31d0`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/Jobskill.bin`（CMHFile base `20040308`，simple 解码，源 466 B → 解码 452 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，13 行 × 14 个 tab 字段、全十进制、CRLF × 13 且尾 `\r\n`）解码冻结为 `Assets/Data/JobSkill.csv` + `Assets/Data/job_skill_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_JobSkill`（`FLXJJobSkillRow : FTableRowBase`，13 行，行名 = 十进制 `EntryId` / 源字段 0），并提供只读 C++ 访问 `LXJJobSkill::All()`（按 `EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj625_probe.py` → `lxj625_probe.txt` 与 `lxj624_probe3.txt` 实测）：
源 sha256 `6301726d0ada62b1a0295ec8c4e60ae5f957811cd7ba192e5f354a64f3b4dfe8`，解码 sha256 `f943f2509d0be5edece8fbae40627ac4c2f0d628b7b5a9c8b6454065e0d86659`；13 数据行（无计数头、无空行、无文本注释），14 字段：col0 `EntryId` = 1..13 唯一升序；col1..13 = `Value1..Value13`（全整数 0..100，13 列全部非降序）。按行数据：

```
1:  60 0 0 0 0 0 0 0 0 0 0 0 0
2:  70 0 30 0 0 0 0 0 0 0 0 0 0
3:  80 0 60 0 0 0 0 0 0 0 0 0 0
4:  90 0 70 0 30 0 0 0 0 0 0 0 0
5:  100 0 80 0 60 0 0 0 0 0 0 0 0
6:  100 0 90 0 70 0 0 0 0 0 0 0 0
7:  100 0 100 0 80 0 0 20 0 0 0 0 0
8:  100 0 100 0 90 0 0 60 0 0 0 0 0
9:  100 0 100 0 100 0 0 70 0 0 0 0 0
10: 100 0 100 0 100 0 0 80 0 0 10 0 0
11: 100 0 100 0 100 0 0 90 0 0 70 0 0
12: 100 0 100 0 100 0 0 100 0 0 80 0 10
13: 100 0 100 0 100 0 0 100 0 0 90 0 60
```

列事实：col2/4/6/7/9/10/12 恒 0（13/13）；col1 取值 {60,70,80,90,100}（100 ×9）；col3 {0,30,60,70,80,90,100}（100 ×7）；col5 {0,30,60,70,80,90,100}（0 ×3、100 ×5）；col8 {0,20,60,70,80,90,100}（0 ×6、100 ×2）；col11 {0,10,70,80,90}（0 ×9）；col13 {0,10,60}（0 ×11）。文本扫描 `lunaref_utf8` + client：`Jobskill`/`JobSkillList`/`jobskill` 0 命中；`JobSkill` 1 命中（`_Client_LUNA_interface_cScriptManager.cpp.txt`，只是 `cJobSkillDlg`/`$JOBSKILLDLG`/`WT_JOBSKILL_DLG` 对话框名，不是 `Jobskill.bin` 的消费方）。**列含义/单位/消费方未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 666 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`GUILD_POINT_PLUS_TIME_*` 常量段、`load_guild_point_plus_time_list`、`render_guild_point_plus_time_list_*`、`render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_guild_point_plus_time_list_table` / `main`）
- `Source/LingXuJie/LXJGuildPointPlusTimeListTable.h`、`LXJGuildPointPlusTimeList.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJGuildPointPlusTimeListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-624-guild-point-plustime-list.md`、`Docs/tasks/LXJ-624-guild-point-plustime-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/JobSkill.csv`、`Assets/Data/job_skill_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJJobSkillTable.h`、`Source/LingXuJie/LXJJobSkill.h`、`Source/LingXuJie/LXJJobSkill.cpp`
- `Source/LingXuJie/Private/Tests/LXJJobSkillTests.cpp`
- `Docs/tasks/LXJ-625-job-skill.md`、`Docs/reports/LXJ-625-job-skill.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `Jobskill.bin` 接进任何玩法、UI、HUD、数值、技能/职业系统；不把 `Value1..Value13` 解释成"等级上限/经验/百分比/技能等级"等语义；只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十八张表的行为。
- 不重烤 Shipping；不扩到其它表（`SkillAreaList.bin`、`GuildLevel.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJJobSkillRow`；重启限流 3 次/60 分钟：最近 close 21:17:57、21:57:40、22:08:37，**先查 `py Tools/editor_restart.py --status` 再决定**）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：与前表一致走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`JOB_SKILL_*` 常量、`load_job_skill()`（严格 UTF-8 + 重编码相等、13 行 × 14 个十进制字段、无头无空行、col0 = 1..13、13 列全非降序、全零列集合 {2,4,6,7,9,10,12}）、`render_job_skill_csv()`、`render_job_skill_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_job_skill_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJJobSkillTable.h`（`FLXJJobSkillRow`：`EntryId`、`Value1`..`Value13`）、`LXJJobSkill.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `EntryId` 升序 + `FindByEntryId()`）、`Private/Tests/LXJJobSkillTests.cpp`（`LingXuJie.JobSkill.Table`：13 行 + 锚点行 1/2/7/12/13 逐字段 + 行名 = EntryId + 全零列/非降序约束；`LingXuJie.JobSkill.Reader`：`All()` 13 条 + 排序首尾 + 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-625 class layout: new FLXJJobSkillRow USTRUCT for DT_JobSkill"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_JobSkill` 并核对前十八张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-625-job-skill.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入十九张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj625_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# JobSkill : 13 rows, EntryId 1..13, Value1 60..100, Value3 0..100, Value5 0..100, Value8 0..100, Value11 0..90, Value13 0..60, zero columns 2/4/6/7/9/10/12
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_JobSkill rows=13
bash Tools/run_tests.sh
# completed=61 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`Jobskill.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、13 行 × 14 字段逐行落 CSV/schema/DataTable/C++ 读取；行名 = `EntryId`；`Value1..Value13` 逐字保留；全零列集合与非降序约束进断言。
- 盲区：**没有找到读取 `Jobskill.bin` 的反编译源码/文档**——client 与 `lunaref_utf8` 扫描只有 `cJobSkillDlg` 对话框名命中；列含义、单位与业务关系都只是 `not_interpreted`/`hypothesis`；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj625_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj625_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- `py Tools/authoritative_tables.py --check` → `JobSkill : 13 rows, EntryId 1..13, Value1 60..100, Value3 0..100, Value5 0..100, Value8 0..100, Value11 0..90, Value13 0..60, zero columns 2/4/6/7/9/10/12`；`AUTHORITATIVE_TABLES: PASS ... job_skill_rows=13`。
- PASS：`py Tools/authoritative_tables.py --check`（`job_skill_rows=13`）；`bash Tools/uepy.sh Tools/authoritative_tables.py`（19 张表全 PASS，`DT_JobSkill rows=13`）；`bash Tools/run_tests.sh`（`completed=61 failed=0 / ALL TESTS PASSED`）；门禁 log_scan RESULT 0、audit_tooling clean、audit_data matches FIXED_PAYLOAD_17、harvest up to date、`PREFLIGHT: ready`。
- 偏差：`job_skill_*` 参数名与 LXJ-613 冲突 → 新表改 `jobskill_*`/`JOBSKILL_*`；首轮测试零列循环错位（61/1）→ 修正 `LXJJobSkillTests.cpp` 后复测 61/0。
- 风险/盲区：`Jobskill.bin` 无消费方证据（client/lunaref 扫描 0 命中，`JobSkill` 仅对话框名）；`Value1..Value13` 语义/单位未证，只登记 `not_interpreted`，未接玩法；未 Shipping/PIE。
