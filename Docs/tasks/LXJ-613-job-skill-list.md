# 任务卡：LXJ-613（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`6b2463b`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/JobSkillList.bin`（CMHFile base 20150413，AES-256-ECB 零密钥，462 B，解码 443 B，
UTF-8，2 行）的 **2 行 `#HWAKUNG` / `#GEUKMA`**（每行 42 个技能 id，共 84 个、互不重复、1204..5059，全部命中
`SkillList.bin` 的 1907 个 id）解码冻结为 `Assets/Data/JobSkillList.csv` + `Assets/Data/job_skill_list_schema.json`，
导入官方 `UDataTable` 资产 `/Game/Data/DT_JobSkillList`（`FLXJJobSkillListRow : FTableRowBase`：
`Keyword` / `SkillCount` / `SkillIds`），并提供只读 C++ 访问 `LXJJobSkillList::All()` / `LXJJobSkillList::FindKeyword(const FString&)`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 654 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（LXJ-612 的 PRELOAD_* 段、load_preload、render_preload_*、render_manifest/build_outputs/status_line/check_outputs/import_preload_table/main）
- `Source/LingXuJie/LXJPreLoadTable.h`、`Source/LingXuJie/LXJPreLoad.*`、`Source/LingXuJie/Private/Tests/LXJPreLoadTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-612-preload-table.md`
- `Saved/AgentScratch/lxj613_probe.txt`、`Saved/AgentScratch/lxj613_xref.txt`（本轮候选调研）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/JobSkillList.csv`、`Assets/Data/job_skill_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJJobSkillListTable.h`、`Source/LingXuJie/LXJJobSkillList.h`、`Source/LingXuJie/LXJJobSkillList.cpp`
- `Source/LingXuJie/Private/Tests/LXJJobSkillListTests.cpp`
- `Docs/tasks/LXJ-613-job-skill-list.md`、`Docs/reports/LXJ-613-job-skill-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不解释 `#HWAKUNG` / `#GEUKMA` 的玩法语义（只作为客户端字面 keyword 落表）；不把列表接进原型技能栏/HUD/角色成长。
- 不改原型玩法数值、HUD、关卡、owner 存档与旧权威表（LevelExp/Item/Monster/MonsterInMap/Skill/PreLoad）行为。
- 不重烤 Shipping；不扩到其它表（SkillOptionList / Jobskill / skillTree / SkillAreaList / Titan* 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJJobSkillListRow`）。
- 全量 DataTable 导入不在 GUI 编辑器里做：在编辑器关闭时用 `UnrealEditor-Cmd.exe ... -run=pythonscript`，
  或编辑器重开后内表已存在时 ≤12 条 pilot 验证后再跑一次幂等。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`JOB_SKILL_*` 常量、`load_job_skill_list(skill_ids)`（UTF-8 严格解码、2 行断言、
   `#` 开头 keyword、count == 列出的 id 数、84 个 id 全部命中 SkillList、去重/范围断言）、`render_job_skill_list_csv()`、
   `render_job_skill_list_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` /
   `import_job_skill_list_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest。
2. C++：新增 `LXJJobSkillListTable.h`（`FLXJJobSkillListRow`）、`LXJJobSkillList.h/.cpp`（弱缓存 + 缺表报一次 +
   `All()` / `FindKeyword()`（`#` 可省，case-insensitive）、`FLXJJobSkillListDef::SkillIds` 为 `TArray<int32>`）、
   `Private/Tests/LXJJobSkillListTests.cpp`（`LingXuJie.JobSkillList.Table` 2 行 + 行名 HWAKUNG/GEUKMA + 42/42 +
   `LingXuJie.JobSkillList.Reader` All()/FindKeyword 命中/未命中）。
3. `py Tools/editor_restart.py --action close --reason "LXJ-613 class layout: new FLXJJobSkillListRow USTRUCT for DT_JobSkillList"` →
   `bash Tools/build_all.sh --skip-level` → `powershell -File Tools/EditorGuard.ps1 -Action restart` → `powershell -File Tools/SetupLayout.ps1`
   → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 DT_JobSkillList）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-613-job-skill-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj613_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ChxName 321 distinct, skills 572/572
# MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84
# SkillList : 1907 rows, SkillId 1..16005, effect refs 305/1655/280
# PreLoad : 15 rows, MapId 6..65, monster refs 179/179 (distinct 33)
# JobSkillList : 2 rows, keywords HWAKUNG/GEUKMA, skill refs 84/84 (distinct 84)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# ... (Item 18075 / Monster 659 / MonsterInMap 14 / Skill 1907 / PreLoad 15)
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_JobSkillList rows=2
bash Tools/run_tests.sh
# completed=37 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`JobSkillList.bin` 解码逐字节可复现（源/解码 sha256 冻结）、2 行全部与 `SkillList.bin` 逐 id 交叉命中（84/84）、
  DataTable 2 行与行名/关键词落库、C++ `LXJJobSkillList::All()/FindKeyword()` 读到同样的 id 列表。
- 盲区：`#HWAKUNG` / `#GEUKMA` 的语义（门派/分支/技能组？）没有消费方源码证明，只按字面 keyword 记录；
  两个列表的排序规则（出现顺序）未证明有含义；该表未接入原型玩法；`lunaref` 反编译源码里没有读取它的文件。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj613_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj613_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`client/Resource/JobSkillList.bin`（base 20150413，AES 零密钥，443 B UTF-8，2 行 `#HWAKUNG`/`#GEUKMA` 各 42 id）→ `Assets/Data/JobSkillList.csv`（2 行，491 B，sha256 `004bad97…b49b`）+ `job_skill_list_schema.json`（2681 B）+ `/Game/Data/DT_JobSkillList`（2 行，`FLXJJobSkillListRow`）+ `LXJJobSkillList::All()/FindKeyword()`；84/84 命中 SkillList；未改玩法；测试 37/37（新增 2 条）。
- 验收 PASS：`py Tools/authoritative_tables.py --check` → `JobSkillList : 2 rows, keywords HWAKUNG/GEUKMA, skill refs 84/84 (distinct 84)` 与 `AUTHORITATIVE_TABLES: PASS … job_skill_list_rows=2`；`uepy.sh` 七条 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含 `DT_JobSkillList rows=2`）；`run_tests.sh` completed=37 failed=0 ALL TESTS PASSED（`LingXuJie.JobSkillList.Table/.Reader` Success）。
- 偏差：无（重启窗口 16:51:44 到期后 close → build → restart → SetupLayout → uepy → tests 一次通过）。完整证据见 `Docs/reports/LXJ-613-job-skill-list.md` 与 `Docs/NEXT-SESSION.md` 第 655 节。
