# 任务卡：LXJ-624（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`a6838962`（LXJ-623 交接指针，工作提交 `83cc7214`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/GuildPointPlustimeList.bin`（CMHFile base `20150413`，AES-256-ECB 零密钥，源 174 B → 解码 151 B，严格 GBK，6 行 × 6 个 tab 字段，CRLF，无尾换行：第 1 行计数头 `4` + 5 个空字段、第 2 行 6 个空字段、第 3–6 行 4 行数据）解码冻结为 `Assets/Data/GuildPointPlusTimeList.csv` + `Assets/Data/guild_point_plus_time_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_GuildPointPlusTimeList`（`FLXJGuildPointPlusTimeListRow : FTableRowBase`，4 行，行名 = 十进制 `EntryId` / 源字段 0），并提供只读 C++ 访问 `LXJGuildPointPlusTimeList::All()`（按 `EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj624_probe4.py`/`lxj624_probe5.py` → `lxj624_probe5.txt` 实测）：
源 sha256 `a7751c9be2142dbfc57d4234ac62e11354dc47886be06ea521e2d19269272385`，解码 sha256 `14cb37742ad1d0b19a3c3cfd1b6ef5788def07408cbad51069973ec29ef1968c`；GBK 严格解码且 `text.encode("gbk") == payload`；CRLF × 5、无尾换行；第 1 行 `4\t\t\t\t\t`，第 2 行 `\t\t\t\t\t`；数据行：`1\t0\t[门派]技能点20%\t60\t7000\t20`、`2\t1\t[门派]武功经验20%\t60\t7000\t20`、`3\t2\t[门派]角色经验20%\t60\t8500\t20`、`4\t3\t[门派]攻击伤害上升10%\t60\t9500\t10`。列事实：col0 = 1..4 唯一升序；col1 = 0..3；col2 = 4 个 GBK 中文名（字节长 15/17/17/21），名字里的数字串等于 col5（4/4）；col3 恒 60（4/4）；col4 ∈ {7000, 8500, 9500}（7000 两次）；col5 ∈ {20, 20, 20, 10}（20 三次）。文本扫描 client（5031 文件 / 2.52 GB）与 `lunaref_utf8`（116 文件）中 `GuildPointPlustimeList`/`GuildPointPlus`/`PlustimeList`/`GuildPoint` 均 0 命中。**列含义/单位未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 665 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`PET_BUFF_LIST_*` 常量段 927–998、`load_pet_buff_list` 3282–3385、`render_pet_buff_list_*` 4117–4183、`render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_pet_buff_list_table` 5275–5296 / `main` 5299–5374；GBK 先例 `load_deal_cash_item` 2092 起）
- `Source/LingXuJie/LXJPetBuffListTable.h`、`LXJPetBuffList.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJPetBuffListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-623-pet-buff-list.md`、`Docs/tasks/LXJ-623-pet-buff-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/GuildPointPlusTimeList.csv`、`Assets/Data/guild_point_plus_time_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJGuildPointPlusTimeListTable.h`、`Source/LingXuJie/LXJGuildPointPlusTimeList.h`、`Source/LingXuJie/LXJGuildPointPlusTimeList.cpp`
- `Source/LingXuJie/Private/Tests/LXJGuildPointPlusTimeListTests.cpp`
- `Docs/tasks/LXJ-624-guild-point-plustime-list.md`、`Docs/reports/LXJ-624-guild-point-plustime-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `GuildPointPlustimeList.bin` 接进任何玩法、UI、HUD、数值、门派/技能/经济系统；不把 col3(60)/col4(7000..9500)/col5(20/10) 解释成"时长/价格/百分比"等语义（即使 col5 与名字里的百分数相同，也只是可测一致性，不是已证规则）；只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十七张表的行为。
- 不重烤 Shipping；不扩到其它表（`Jobskill.bin`、`SkillAreaList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJGuildPointPlusTimeListRow`；重启限流 3 次/60 分钟：最近 close 21:08:21、21:17:57、21:57:40，**先查 `py Tools/editor_restart.py --status` 再决定**）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：与前表一致走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`GUILD_POINT_PLUS_TIME_*` 常量、`load_guild_point_plus_time_list()`（严格 GBK、无尾换行、6 行 = 计数头 `4`+5 空字段 与 6 空字段行 + 4 行 × 6 字段；col0 = 1..4、col1 = 0..3、col3 恒 60、col4 集合 {7000,8500,9500}、col5 集合 {20,10}、名字数字串 == col5 4/4）、`render_guild_point_plus_time_list_csv()`、`render_guild_point_plus_time_list_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_guild_point_plus_time_list_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJGuildPointPlusTimeListTable.h`（`FLXJGuildPointPlusTimeListRow`：`EntryId`/`Kind`/`DisplayName`/`Value1`/`Value2`/`Value3`）、`LXJGuildPointPlusTimeList.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `EntryId` 升序 + `FindByEntryId()`）、`Private/Tests/LXJGuildPointPlusTimeListTests.cpp`（`LingXuJie.GuildPointPlusTimeList.Table`：4 行 + 锚点行逐字段 + 行名 = EntryId + col 约束；`LingXuJie.GuildPointPlusTimeList.Reader`：`All()` 4 条 + 排序首尾 + 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-624 class layout: new FLXJGuildPointPlusTimeListRow USTRUCT for DT_GuildPointPlusTimeList"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_GuildPointPlusTimeList` 并核对前十七张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-624-guild-point-plustime-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj624_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# GuildPointPlusTimeList : 4 rows, EntryId 1..4, Kind 0..3, Value1 {60}, Value2 {7000, 8500, 9500}, Value3 {20, 10}, name percent matches 4/4
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_GuildPointPlusTimeList rows=4
bash Tools/run_tests.sh
# completed=59 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`GuildPointPlustimeList.bin` 解码逐字节可复现（源/解码 sha256 冻结、GBK 重编码相等）、6 行结构（计数头 + 空行 + 4 数据行）逐行落 CSV/schema/DataTable/C++ 读取；行名 = `EntryId`；DisplayName 中文逐字保留；col5 与名字百分数数字 4/4 一致。
- 盲区：**没有找到读取 `GuildPointPlustimeList.bin` 的反编译源码/文档**——client 与 `lunaref_utf8` 扫描 0 命中；列含义、单位与业务关系都只是 `not_interpreted`/`hypothesis`；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj624_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj624_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- `py Tools/authoritative_tables.py --check` → `GuildPointPlusTimeList : 4 rows, EntryId 1..4, Kind 0..3, Value1 {60}, Value2 {7000, 8500, 9500}, Value3 {20, 10}, name percent matches 4/4`；`AUTHORITATIVE_TABLES: PASS ... guild_point_plus_time_list_rows=4`。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 18 张表 PASS，`DT_GuildPointPlusTimeList rows=4`；`bash Tools/run_tests.sh` → `completed=59 failed=0 / ALL TESTS PASSED`（`LingXuJie.GuildPointPlusTimeList.Table/.Reader` 均 Success）。
- 新增 `FLXJGuildPointPlusTimeListRow`/`LXJGuildPointPlusTimeList::All()/FindByEntryId`；写报告 `Docs/reports/LXJ-624-guild-point-plustime-list.md`，更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入十八张）；**未接任何玩法**，列含义/单位/消费方未证（`not_interpreted`）。
- 偏差：工具 `--check` 输出的 list 拼接格式 bug 已修（`Value1 {60}` 正常）；关编辑器走 `editor_restart.py --action close`；证据与盲区见 `Docs/NEXT-SESSION.md` 第 666 节。
