# 任务卡：LXJ-614（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`0ef9e28`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/TitanRule.bin`（CMHFile base 20040308，simple，501 B，解码 487 B，UTF-8，14 行，每行
`#NAME<TAB>value`，14 个互不重复的 ASCII 规则名 `#UPPER_SNAKE`，整数值 5..600000，11 个不同值）解码冻结为
`Assets/Data/TitanRule.csv` + `Assets/Data/titan_rule_schema.json`，导入官方 `UDataTable` 资产
`/Game/Data/DT_TitanRule`（`FLXJTitanRuleRow : FTableRowBase`：`RuleName` / `Value`），并提供只读 C++
访问 `LXJTitanRule::All()` / `LXJTitanRule::FindRule(const FString&)` / `LXJTitanRule::GetValue(const FString&, int32)`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 655 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（JOB_SKILL_* 段、load_job_skill_list、render_job_skill_list_*、render_manifest/build_outputs/status_line/check_outputs/import_job_skill_list_table/main）
- `Source/LingXuJie/LXJJobSkillListTable.h`、`Source/LingXuJie/LXJJobSkillList.*`、`Source/LingXuJie/Private/Tests/LXJJobSkillListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-613-job-skill-list.md`
- `Saved/AgentScratch/lxj614_probe.txt`、`Saved/AgentScratch/lxj614_survey.txt`（本轮候选调研）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TitanRule.csv`、`Assets/Data/titan_rule_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTitanRuleTable.h`、`Source/LingXuJie/LXJTitanRule.h`、`Source/LingXuJie/LXJTitanRule.cpp`
- `Source/LingXuJie/Private/Tests/LXJTitanRuleTests.cpp`
- `Docs/tasks/LXJ-614-titan-rule.md`、`Docs/reports/LXJ-614-titan-rule.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不解释规则名的玩法语义（只按字面 `#NAME` 记录；单位/是否毫秒/百分比未证），不把任何规则值接进原型玩法、HUD、数值。
- 不改原型玩法数值、HUD、关卡、owner 存档与旧权威表（LevelExp/Item/Monster/MonsterInMap/Skill/PreLoad/JobSkillList）行为。
- 不重烤 Shipping；不扩到其它表（SkillOptionList / Jobskill / skillTree / SkillAreaList / TitanPartsKind / TitanUpgradeInfo / Item_RareOptionInfo 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJTitanRuleRow`；重启窗口 17:04:20 之后才到期）。
- 全量 DataTable 导入不在 GUI 编辑器里做：在编辑器关闭时用 `UnrealEditor-Cmd.exe ... -run=pythonscript`，
  或编辑器重开后内表已存在时 ≤12 条 pilot 验证后再跑一次幂等。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`TITAN_RULE_*` 常量、`load_titan_rule()`（UTF-8 严格解码、14 行断言、
   `#NAME` + 整数、14 个规则名精确等于期望元组、名字互不重复、行数 14、值 5..600000）、`render_titan_rule_csv()`、
   `render_titan_rule_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` /
   `import_titan_rule_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest。
2. C++：新增 `LXJTitanRuleTable.h`（`FLXJTitanRuleRow`：`RuleName` / `Value`）、`LXJTitanRule.h/.cpp`（弱缓存 +
   缺表报一次 + `All()` 按规则名排序 / `FindRule()`（`#` 可省、忽略大小写）/ `GetValue(name, default)`）、
   `Private/Tests/LXJTitanRuleTests.cpp`（`LingXuJie.TitanRule.Table` 14 行 + 锚点 `TITAN_MAINTAIN_TIME=45000`、
   `TITAN_RECALL_VALID_TIME_GENERAL=600000`、`PROB_DECREASE_ARMOR_ENDURANCE_DEF=60`、`TITAN_DAMAGE_SHARERATE=90`、
   `TITAN_VAMP_VALID_TIME=30000` + 14 个不同规则名；`LingXuJie.TitanRule.Reader` All() 14 + 排序首尾 + FindRule/GetValue 命中与未命中）。
3. `py Tools/editor_restart.py --action close --reason "LXJ-614 class layout: new FLXJTitanRuleRow USTRUCT for DT_TitanRule"` →
   `bash Tools/build_all.sh --skip-level` → `powershell -File Tools/EditorGuard.ps1 -Action restart` → `powershell -File Tools/SetupLayout.ps1`
   → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 DT_TitanRule）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-614-titan-rule.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj614_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TitanRule : 14 rows, RuleName FUEL_CONVERTRATE_FROM_TITANVAMP..TITAN_VAMP_VALID_TIME, Value 5..600000
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanRule rows=14
bash Tools/run_tests.sh
# completed=39 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`TitanRule.bin` 解码逐字节可复现（源/解码 sha256 冻结）、14 个规则名与值全部落 CSV/schema/DataTable/C++ 读取；
  规则名集合精确匹配、值域与整数解析断言；重复导入幂等。
- 盲区：规则名只是字面 `#UPPER_SNAKE` 自描述（`TITAN_RECALL_VALID_TIME_*`、`TITAN_VAMP_VALID_TIME`、`TITAN_FUELRATE_FOR_VAMP`、
  `MASTER_LIFERATE_FROM_TITANVAMP`、`FUEL_CONVERTRATE_FROM_TITANVAMP`、`MASTER_LIFERATE_ALLOWFOR_TITANVAMP`、
  `MASTER_LIFERATE_FOR_TITANCALL`、`TITAN_DAMAGE_SHARERATE`、`PROB_DECREASE_ENDURANCE`、
  `PROB_DECREASE_ARMOR_ENDURANCE_ATK/DEF`、`TITAN_MAINTAIN_TIME`、`#TITAN_RECALL_VALID_TIME_ZEROFUEL/SEAL/GENERAL`），
  没有消费方源码证明（`lunaref_utf8` 与 client 目录二进制扫描 0 命中）、单位与是否百分比未证、未接入原型玩法。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj614_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj614_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 `LXJ-614: import TitanRule.bin as DT_TitanRule`（提交号见 `Docs/NEXT-SESSION.md` 第 655 节）；验收：`AUTHORITATIVE_TABLES: PASS … titan_rule_rows=14`、`AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanRule rows=14`、`completed=39 failed=0`、`PREFLIGHT: ready`。
- 偏差与风险：规则名仅字面自述、单位/含义未证（无消费方），不接任何玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 655 节 / `Docs/reports/LXJ-614-titan-rule.md`
