# 任务卡：LXJ-616（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`de2979b`（LXJ-615 交接指针，工作提交 `4a307d0`；LXJ-616 工作提交 `572cab4`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/skillTree.bin`（CMHFile base `20040308`，simple 变换，源 792 B →
解码 778 B，CP949，30 行 × 6 个 tab 字段：`<韩文招式树名><TAB><技能 id><TAB><真·技能 id><TAB>0<TAB>0<TAB>0`，
CP949 严格可解，GBK 为乱码）解码冻结为 `Assets/Data/SkillTree.csv` + `Assets/Data/skill_tree_schema.json`，
导入官方 `UDataTable` 资产 `/Game/Data/DT_SkillTree`（`FLXJSkillTreeRow : FTableRowBase`：`TreeName` / `SkillId` /
`TrueSkillId` 整数列，行名 = 基础技能 id），并提供只读 C++ 访问
`LXJSkillTree::All()` / `FindBySkillId(int32)` / `FindByTrueSkillId(int32)`。

证据：对全部 30 行，第三列技能在 `SkillList.bin` 的 `DisplayName` 恰好等于 `U+771F`（"真"）+ 第二列技能的
`DisplayName`（30/30；例 100 苍松迎客 → 105 真苍松迎客、300 旋风斩 → 303 真旋风斩、310 无处藏身 → 308 真无处藏身、
510 万箭齐发 → 508 真万箭齐发、604 银鞍照白马 → 609 真银鞍照白马）；60 个 id 在两个 id 列各 30 个互不重复且互不相交，
全部在 `SkillList.bin` 命中（60/60）；韩文树名 30 个互不相同；尾三列恒为 `0`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 657 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`ITEM_RARE_*` 段、`load_item_rare_option_info`、`render_item_rare_option_info_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_rare_option_info_table` / `main`）
- `Source/LingXuJie/LXJJobSkillListTable.h`、`Source/LingXuJie/LXJJobSkillList.*`、`Source/LingXuJie/Private/Tests/LXJJobSkillListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-615-item-rare-option-info.md`
- `Saved/AgentScratch/lxj616_skilltree.txt`、`Saved/AgentScratch/lxj616_skilltree2.txt`（本轮候选调研与配对规则核对）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SkillTree.csv`、`Assets/Data/skill_tree_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSkillTreeTable.h`、`Source/LingXuJie/LXJSkillTree.h`、`Source/LingXuJie/LXJSkillTree.cpp`
- `Source/LingXuJie/Private/Tests/LXJSkillTreeTests.cpp`
- `Docs/tasks/LXJ-616-skill-tree.md`、`Docs/reports/LXJ-616-skill-tree.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不解释韩文树名（`난파풍연검` 等）的玩法语义，不改写/翻译/音译它；不把 `SkillId`/`TrueSkillId` 接进任何玩法、技能树 UI、HUD、
  角色成长或数值；不把 `真` 前缀规则扩展成「技能升级链」（`SkillList` 是否另有升级字段未证）。
- 不改原型玩法数值、HUD、关卡、owner 存档与旧权威表（LevelExp/Item/Monster/MonsterInMap/Skill/PreLoad/JobSkillList/
  TitanRule/ItemRareOptionInfo）行为。
- 不重烤 Shipping；不扩到其它表（`SkillOptionList.bin` / `Jobskill.bin` / `TitanPartsKind.bin` / `TitanUpgradeInfo.bin` /
  `DealCashItem_N.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJSkillTreeRow`；重启窗口 18:36:09 之后才到期）。
- 全量 DataTable 导入不在 GUI 编辑器里做：本表 30 行（>12），按仓库规则走
  `UnrealEditor-Cmd.exe ... -run=pythonscript`，或编辑器重开、导入函数幂等（表已存在时不再新建）后执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SKILL_TREE_*` 常量（源/行数 30/源行数 30/源字段 6/表名 `DT_SkillTree`/CSV/schema/
   `SKILL_TREE_SKILL_IDS` 30 元组/`SKILL_TREE_TRUE_IDS` 30 元组/值域 100..604 与 105..609/尾 3 个零字段）、
   `load_skill_tree(skill_names)`（严格 CP949、30 行、每行 6 字段、韩文名 30 个不同且全为 Hangul 音节、尾 3 字段为 "0"、
   两个 id 列为精确元组、60 个 id 全在 SkillList、每对都满足 `DisplayName(TrueSkillId) == U+771F + DisplayName(SkillId)`）、
   `render_skill_tree_csv()`、`render_skill_tree_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` /
   `check_outputs` / `import_skill_tree_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，
   再 `--check`。
2. C++：新增 `LXJSkillTreeTable.h`（`FLXJSkillTreeRow`：`FString TreeName` / `int32 SkillId` / `int32 TrueSkillId`）、
   `LXJSkillTree.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 SkillId 升序 / `FindBySkillId()` / `FindByTrueSkillId()`）、
   `Private/Tests/LXJSkillTreeTests.cpp`（`LingXuJie.SkillTree.Table` 30 行 + 锚点行逐字段 + 行名=SkillId +
   `LingXuJie.SkillTree.Reader` All() 30 + 排序首尾 + 两个查找函数命中与未命中 + 60 个 id 都能在 DT_Skill 里找到）。
3. `py Tools/editor_restart.py --action close --reason "LXJ-616 class layout: new FLXJSkillTreeRow USTRUCT for DT_SkillTree"` →
   `bash Tools/build_all.sh --skip-level` → `powershell -File Tools\EditorGuard.ps1 -Action restart` → `powershell -File Tools\SetupLayout.ps1`
   → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 DT_SkillTree 并核对前十张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-616-skill-tree.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj616_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# SkillTree : 30 rows, SkillId 100..604, TrueSkillId 105..609, skill refs 60/60
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkillTree rows=30
bash Tools/run_tests.sh
# completed=43 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`skillTree.bin` 解码逐字节可复现（源/解码 sha256 冻结）、30 行逐行落 CSV/schema/DataTable/C++ 读取；行名 = 基础
  技能 id；tail 3 列常数 0 记入 schema 台账不进 CSV；`U+771F` 配对规则由 loader 逐行断言（改动会 FAIL）；
  重复导入幂等。
- 盲区：**没有找到任何读取 `skillTree.bin` 的反编译源码/文档**——`lunaref_utf8` 里的 `SkillTree` 命中只在 UI 对话框
  （`cScriptManager` / `cWindowDef` / `cWindowManager` 的窗口类）与菜单注册；`lunaref_utf8` 与 `client` 二进制扫描
  `"skillTree.bin"`/`"SkillAreaList.bin"` 0 命中。因此「韩文名是招式树名、第二列是基础技能、第三列是 '真' 版本」只是
  字面+配对规则的结论，玩法语义（UI 如何展示、是否进阶、与 SkillList 其它列的关系）未证；未接入原型玩法；
  未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj616_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj616_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：DT_SkillTree（30 行 × 3 列：TreeName/SkillId/TrueSkillId，行名 = SkillId）+ LXJSkillTree::All/FindBySkillId/FindByTrueSkillId + 2 条测试；工作提交 `572cab4`，NEXT-SESSION 第 658 节。
- 验收：`--check` PASS（`skill_tree_rows=30`）、`uepy.sh` `DT_SkillTree rows=30`、`run_tests.sh` 43/43、`build_all.sh --skip-level` Succeeded。
- 偏差：首轮导入锚点行误用 `TrueSkillId`（105），改为基础 id 后十条全 PASS（详见报告）。
- 盲区：`lunaref_utf8`/client 二进制无 `skillTree.bin` 读取方，韩文树名含义与玩法语义未证，未接玩法。
