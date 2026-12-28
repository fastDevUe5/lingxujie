# 任务卡：LXJ-611（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`9644edb`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `Resource/SkillList.bin`（1907 行 × 151 列 GBK，base 20230131 AES 零键）解码冻结为
`Assets/Data/Skill.csv` + `Assets/Data/skill_schema.json`（151 列列台账），导入官方 `UDataTable` 资产
`/Game/Data/DT_Skill`（`FLXJSkillRow : FTableRowBase`），并提供只读 C++ 访问 `LXJSkills::All()` /
`LXJSkills::FindSkill(int32)`。只暴露有证据的列：`SkillId`、`DisplayName`、三列 `.beff` 引用
（`EffectScript1/2/3` ← 源列 24/25/28）；其余数值列只写进 `column_ledger` 与候选说明，**不进入 CSV、不接玩法**。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读）
- `Tools/authoritative_tables.py`（LXJ-610 的 IN_MAP_* 段与 manifest/status/check/import/main）
- `Source/LingXuJie/LXJMonsterInMapTable.h`、`Source/LingXuJie/LXJMonsterInMap.*`、`Source/LingXuJie/Private/Tests/LXJMonsterInMapTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-610-monster-in-map-table.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/Skill.csv`、`Assets/Data/skill_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSkillTable.h`、`Source/LingXuJie/LXJSkills.h`、`Source/LingXuJie/LXJSkills.cpp`
- `Source/LingXuJie/Private/Tests/LXJSkillTests.cpp`
- `Docs/tasks/LXJ-611-skill-table.md`、`Docs/reports/LXJ-611-skill-table.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把未证明的数值列（等级/范围/冷却/成长/伤害等）写进玩法或 CSV 字段；只作统计候选。
- 不改原型玩法数值、Canvas HUD、关卡、owner 存档与旧权威表（LevelExp/Item/Monster/MonsterInMap）行为。
- 不重烤 Shipping；不扩到 JobSkillList / SkillOptionList 等其它表（下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJSkillRow`）。
- 全量 DataTable 导入不在 GUI 编辑器里做：在编辑器关闭时用 `UnrealEditor-Cmd.exe ... -run=pythonscript`，
  或编辑器重开后内表已存在时 ≤12 条 pilot 验证后再跑一次幂等。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SKILL_*` 常量、`load_skills()`、`render_skill_csv()`、
   `render_skill_schema()`，并接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` /
   `import_skill_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest。
2. C++：新增 `LXJSkillTable.h`（`FLXJSkillRow`）、`LXJSkills.h/.cpp`（弱缓存 + 缺表报一次 + `All()`/`FindSkill`）、
   `Private/Tests/LXJSkillTests.cpp`（`LingXuJie.Skill.Table` 锚点 + `LingXuJie.Skill.Reader`）。
3. 关编辑器（类布局变化）→ `bash Tools/build_all.sh --skip-level` → `EditorGuard restart` + `SetupLayout`
   → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 DT_Skill）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-611-skill-table.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base ...)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ChxName 321 distinct, skills 572/572
# MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84
# SkillList : 1907 rows, SkillId 1..16005, effect refs 305/1655/280
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Skill rows=1907
bash Tools/run_tests.sh
# completed=33 failed=0 ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`SkillList.bin` 解码逐字节可复现（sha256 冻结）、1907 行 151 列完整台账（每列 distinct 与
  `interpreted`/`candidate_*`/`uninterpreted` 状态）、`.beff` 引用只写"字符串是文件名"这一事实、
  DataTable 里 1907 行与锚点行值（SkillId/DisplayName/EffectScript1/2/3）确实落库并被 C++ 读到。
- 盲区：数值列（c3 等级类、c8、c17、c29、c69/c82/c95/c108/c121/c134 六组类型号+12 列成长数组等）
  的语义没有任何客户端源码/文档证明，`skill_schema.json` 的 `candidate_columns` 只是统计观察，
  `skillTree` 那条韩文分组是否指向 c149 也未证明；不覆盖技能数值玩法（伤害/冷却/范围）接入。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`SkillList.bin`（1907×151，base 20230131 零键）→ `Assets/Data/Skill.csv`（88,069 B）+ `skill_schema.json`（151 列台账）+ `/Game/Data/DT_Skill`（1907 行）+ `LXJSkills` 读表；只消费 SkillId/DisplayName/三列 `.beff`（源列 0/1/24/25/28），其余 146 列只登记、不接玩法；测试 33/33（新增 2 条）。
- 验收 PASS：`AUTHORITATIVE_TABLES: PASS … skill_rows=1907`；`DT_Skill rows=1907`；`run_tests.sh` completed=33 failed=0 ALL TESTS PASSED；门禁 log_scan 0 / audit_tooling clean / audit_data matches / harvest up to date / preflight ready。
- 偏差：编辑器重启撞 60 分钟 3 次上限，等到 16:04:15 窗口过期后再关+UBT；无其它偏差。完整证据见 `Docs/reports/LXJ-611-skill-table.md` 与 `Docs/NEXT-SESSION.md` 第 651 节。

- 待填。
