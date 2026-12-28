# 任务卡：LXJ-620（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`54807ab`（LXJ-619 交接指针，工作提交 `972c7a9`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/SkillOptionList.bin`（CMHFile base `20040308`，simple，源 1594 B → 解码 1580 B，严格 UTF-8，27 行 × 21 个 tab 字段，CRLF，无尾换行）解码冻结为
`Assets/Data/SkillOptionList.csv` + `Assets/Data/skill_option_list_schema.json`，导入官方 `UDataTable` 资产
`/Game/Data/DT_SkillOptionList`（`FLXJSkillOptionRow : FTableRowBase`，27 行，行名 = 十进制 `OptionId` / 源第 1 列），
并提供只读 C++ 访问 `LXJSkillOptions::All()`（按 `OptionId` 升序）/ `FindByOptionId(int32)` / `FindByOptionSkillId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj620_probe.py`、`lxj620_names.py` 实测）：
源 sha256 `817ced1f3e2badf6d8aa241852fd45e9d6e22bbc488d66c67c14e1ae72c61a55`，解码 sha256 `0ac773f3de36a199866a8dfe728de4089049446cf6ef8be3afc07dba55c197fc`；
27 行全部 21 字段、无空行、全部字段为数字；列 0（option id）1..27 连续互异；列 1 `Tier` 取值 {1:9, 2:18}；列 2 `GroupId` 取值 {1:3, 3:6, 4:3, 11:3, 12:3, 13:3, 14:3, 15:3}；
列 3 `Level` {1:9, 2:9, 3:9}；(Tier, GroupId) 9 组（1:{1,3,4}、2:{3,11,12,13,14,15}）每组恰 3 行且 Level 依次 1,2,3；(Tier,GroupId,Level) 27 互异；
列 4 `OptionSkillId` 10800..10826 连续互异；列 5..20 为 4 对 `(Attr, Value)`，行 0-2/12-17 各 4 对，其余 3 对，零对严格在尾部；Attr 码直方图 {1:12, 2:12, 3:6, 4:3, 5:6, 6:12, 7:12, 8:3, 9:12, 10:12}；
值有整数也有小数（如 0.03, -0.02, 0.1, -150, 1000）。
交叉引用：`OptionSkillId` 13/27（10800..10812）也是 `SkillList.bin` 的 SkillId 行；`SkillList.bin` 第 149 列恰有 13 行引用 10800..10812（SkillId 800..812，风刀霜剑…真寒冰真气）；
10813..10826 不被 `SkillList.bin` 引用；`lunaref_utf8` 与 client 二进制扫描 `SkillOptionList`/`SkillOption`/`OptionList` 0 命中（无消费方源码）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 661 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`TITAN_PARTS_KIND_*` 常量段、`load_titan_parts_kind`、`render_titan_parts_kind_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_titan_parts_kind_table` / `main`）
- `Source/LingXuJie/LXJDealCashItemTable.h`、`LXJDealCashItems.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJDealCashItemTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-619-titan-parts-kind.md`
- `Saved/AgentScratch/lxj620_probe.txt`、`lxj620_names.txt`、`lxj620_probe.py`、`lxj620_names.py`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SkillOptionList.csv`、`Assets/Data/skill_option_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSkillOptionTable.h`、`Source/LingXuJie/LXJSkillOptions.h`、`Source/LingXuJie/LXJSkillOptions.cpp`
- `Source/LingXuJie/Private/Tests/LXJSkillOptionListTests.cpp`
- `Docs/tasks/LXJ-620-skill-option-list.md`、`Docs/reports/LXJ-620-skill-option-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `SkillOptionList.bin` 接进任何玩法、UI、HUD、数值或经济系统；不解释 `Tier`/`GroupId`/`Level`/`Attr`/`Value` 的运行时含义与单位；
  只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十三张表的行为。
- 不重烤 Shipping；不扩到其它表（`Jobskill.bin` / `SkillAreaList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJSkillOptionRow`；重启限流 3 次/60 分钟：最近一次 close 19:57:13，窗口 20:57:13 后开）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 27 行（>12），与前面各表一致走 `Tools/uepy.sh Tools/authoritative_tables.py`
  在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SKILL_OPTION_*` 常量、`load_skill_option_list(skill_ids)`（严格 UTF-8、27 行 × 21 字段、
   OptionId 1..27、Tier/GroupId/Level 直方图与 (Tier,GroupId,Level) 27 互异、每组 Level 1,2,3、OptionSkillId 10800..10826 连续、
   4 对属性对尾部零填充、Attr 直方图、小数可解析、OptionSkillId 13/27 命中 SkillList 且 SkillList 第 149 列引用 13 行 = SkillId 800..812）、
   `render_skill_option_list_csv()`、`render_skill_option_list_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` /
   `check_outputs` / `import_skill_option_list_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJSkillOptionTable.h`（`FLXJSkillOptionRow`：`OptionId`/`Tier`/`GroupId`/`Level`/`OptionSkillId` +
   `Attr1..4`/`Value1..4`（int32/float））、`LXJSkillOptions.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `OptionId` 升序 +
   `FindByOptionId()` + `FindByOptionSkillId()`）、`Private/Tests/LXJSkillOptionListTests.cpp`（`LingXuJie.SkillOptionList.Table` 27 行 +
   锚点行逐字段 + 行名=OptionId + 分组/直方图/尾部零填充 + OptionSkillId 在 DT_Skill 命中 13/27；`LingXuJie.SkillOptionList.Reader`
   All() 27 + 排序首尾 + 两个查找函数命中/未命中）。
3. 等 20:57:13 窗口后 `py Tools/editor_restart.py --action close --reason "LXJ-620 class layout: new FLXJSkillOptionRow USTRUCT for DT_SkillOptionList"`
   → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
   → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`
   （导入 DT_SkillOptionList 并核对前十三张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-620-skill-option-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj620_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# SkillOptionList : 27 rows, OptionId 1..27, Tier {1:9, 2:18}, groups 9, pairs 9/18, attr hits 12/12/6/3/6/12/12/3/12/12, OptionSkillId in SkillList 13/27
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkillOptionList rows=27
bash Tools/run_tests.sh
# completed=51 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`SkillOptionList.bin` 解码逐字节可复现（源/解码 sha256 冻结）、27 行 × 21 字段逐行落 CSV/schema/DataTable/C++ 读取；
  行名 = `OptionId`；OptionId/OptionSkillId 连续、Tier/GroupId/Level 直方图与 9 组 × Level 1..3、4 对属性的尾部零填充与 Attr 直方图、
  OptionSkillId 13/27 命中 SkillList 且 SkillList 第 149 列引用 13 行（800..812）进 schema 台账。
- 盲区：**没有找到读取 `SkillOptionList.bin` 的反编译源码/文档**——`lunaref_utf8` 与 client 可执行文件扫描 `SkillOptionList`/`SkillOption`/`OptionList` 无命中；
  `Tier`/`GroupId`/`Level` 的业务含义、`Attr` 码与 `Value` 的单位、OptionSkillId 与 SkillId 的关系、是否有业务消费只是 `not_interpreted`；
  未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj620_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj620_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：DT_SkillOptionList（27 行 × 21 列，OptionId 1..27，Tier {1:9,2:18}，9 组 × Level 1..3，4 组 (Attr,Value) 对尾零填充）+ LXJSkillOptions::All/FindByOptionId/FindByOptionSkillId + 2 条测试；工作提交与指针提交见 NEXT-SESSION 第 662 节，报告 Docs/reports/LXJ-620-skill-option-list.md。
- 验收：`--check` `SkillOptionList : 27 rows, OptionId 1..27, Tier {1:9, 2:18}, groups 9, pairs 9/18, attr hits 12/12/6/3/6/12/12/3/12/12, OptionSkillId in SkillList 13/27` 且 `AUTHORITATIVE_TABLES: PASS … skill_option_list_rows=27`；`uepy.sh` 14 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含 `DT_SkillOptionList rows=27`）；`run_tests.sh` `completed=51 failed=0 / ALL TESTS PASSED`；`PREFLIGHT: ready`。
- 偏差：首次 `run_tests.sh` 报 `completed=41 failed=0` 且打印 ALL TESTS PASSED，但 `tests.log` 有 SparseArray 越界断言（测试分组桶数组长度 6 → 改 8，见教训 L171）；修复后 51/51。未接入玩法/未重烤 Shipping/未跑 PIE（无视觉改动）。
