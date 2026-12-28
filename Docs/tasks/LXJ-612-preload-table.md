# 任务卡：LXJ-612（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`0519cd0`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/PreLoadData.bin`（CMHFile base 20040308，1417 B，26 行 CP949 文本）里
**15 行 `#MAPNUM`**（每地图预载怪物种类清单）解码冻结为 `Assets/Data/PreLoad.csv` +
`Assets/Data/preload_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_PreLoad`
（`FLXJPreLoadRow : FTableRowBase`：`MapId` / `MonsterCount` / `MonsterIds`），并提供只读 C++
访问 `LXJPreLoad::All()` / `LXJPreLoad::FindMap(int32 MapId)`（`MonsterIds` 解析为 `TArray<int32>`）。
同一文件里的 `#MAPEFFECT`（1 行，地图 72，9 个 `.chx`）与 `#EFFECT`（10 行全局效果 + 韩文注释）只写进
`preload_schema.json` 的 `effects` 台账，**不进表、不进玩法**。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 653 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（LXJ-611 的 SKILL_* 段、render_*/build_outputs/status_line/check_outputs/import_*/main）
- `Source/LingXuJie/LXJSkillTable.h`、`Source/LingXuJie/LXJSkills.*`、`Source/LingXuJie/Private/Tests/LXJSkillTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-611-skill-table.md`、`Saved/AgentScratch/preload_full.txt`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/PreLoad.csv`、`Assets/Data/preload_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJPreLoadTable.h`、`Source/LingXuJie/LXJPreLoad.h`、`Source/LingXuJie/LXJPreLoad.cpp`
- `Source/LingXuJie/Private/Tests/LXJPreLoadTests.cpp`
- `Docs/tasks/LXJ-612-preload-table.md`、`Docs/reports/LXJ-612-preload-table.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `#MAPEFFECT` / `#EFFECT` 写进表或玩法；不启用 `Kind[ePreLoad_Item]` / `GetPreLoadItemlist()` 的候选解释
  （源文件里没有对应行，未证）。
- 不改原型玩法数值、`ALXJMonster` 生成/刷新、AI 数值、Canvas HUD、关卡、owner 存档与旧权威表
  （LevelExp/Item/Monster/MonsterInMap/Skill）行为。
- 不重烤 Shipping；不扩到其它表（SkillOptionList / JobSkillList / Jobskill / skillTree 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJPreLoadRow`；**60 分钟重启额度已满，最早 16:35:44 才解冻**，
  在此之前先把纯 py 与 C++ 文本写完，到点再关）。
- 全量 DataTable 导入不在 GUI 编辑器里做：在编辑器关闭时用 `UnrealEditor-Cmd.exe ... -run=pythonscript`，
  或编辑器重开后内表已存在时 ≤12 条 pilot 验证后再跑一次幂等。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`PRELOAD_*` 常量、`load_preload(monster_ids)`（CP949 严格解码、26 行断言、
   `#MAPNUM` 15 行、表内 id 全部命中 MonsterList、`#MAPEFFECT` 1 行 / `#EFFECT` 10 行进 `stats`）、
   `render_preload_csv()`、`render_preload_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` /
   `check_outputs` / `import_preload_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest。
2. C++：新增 `LXJPreLoadTable.h`（`FLXJPreLoadRow`）、`LXJPreLoad.h/.cpp`（弱缓存 + 缺表报一次 + `All()`/`FindMap`、
   `FLXJPreLoadDef::MonsterIds` 为 `TArray<int32>`）、`Private/Tests/LXJPreLoadTests.cpp`
   （`LingXuJie.PreLoad.Table` 15 行 + 锚点行 + 行名 = 十进制 MapId；`LingXuJie.PreLoad.Reader` 全表/锚点/未知名）。
3. 等 16:35:44 后：`py Tools/editor_restart.py --action close --reason "LXJ-612 class layout: new FLXJPreLoadRow USTRUCT for DT_PreLoad"` →
   `bash Tools/build_all.sh --skip-level` → `powershell -File Tools/EditorGuard.ps1 -Action restart` → `powershell -File Tools/SetupLayout.ps1`
   → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 DT_PreLoad）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-612-preload-table.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj612_handoff.json`。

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
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Skill rows=1907
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PreLoad rows=15
bash Tools/run_tests.sh
# completed=35 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`PreLoadData.bin` 解码逐字节可复现（sha256 冻结）、26 行全部归类（15 `#MAPNUM` / 1 `#MAPEFFECT` / 10 `#EFFECT`）、
  每张地图的 `map id + 怪物种类 id 列表` 与 `MonsterList` 逐 id 交叉命中（179/179）、DataTable 15 行与锚点行落库、
  C++ `LXJPreLoad::All()/FindMap()` 读到同样的 id 列表。
- 盲区：`MonsterIds` 的语义是"客户端为这张图预载的怪物种类（`CHX` 模型）"，**不是**地图刷新配置（系数/坐标/NPC/
  时间/刷新点都没有数据）；`#MAPEFFECT`/`#EFFECT` 的解释（`GetPreEffectInfo`/`GetPreLoadEfflist` 消费者）只到
  `named` 级，10 个 `.chx` 在 `client/Resource/EffectScript` 目录找不到（该目录是 `.beff`，原因未查明），未进表；
  `ePreLoad_Monster = 0` 的枚举值未从源码拿到（只有 `Kind[ePreLoad_Monster]` 名字）；`Kind[ePreLoad_Item]` 在文件里
  没有对应行，未证；原型地图 17 的怪物投放/数值仍不读这张表。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj612_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj612_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`Client/PreLoadData.bin`（base 20040308，CP949，26 行）→ `Assets/Data/PreLoad.csv`（15 行，668 B）+ `preload_schema.json`（3 列证据 + `effects` 台账）+ `/Game/Data/DT_PreLoad`（15 行）+ `LXJPreLoad::All()/FindMap()`；`#MAPEFFECT`/`#EFFECT` 只入台账、不进表；未改玩法；测试 35/35（新增 2 条）。
- 验收 PASS：`AUTHORITATIVE_TABLES: PASS … preload_rows=15`；`DT_PreLoad rows=15`；`run_tests.sh` completed=35 failed=0 ALL TESTS PASSED；门禁 log_scan 0 / audit_tooling clean / audit_data matches / harvest up to date / preflight ready。
- 偏差：编辑器重启撞 60 分钟 3 次上限，等到 16:35:44 窗口过期后才 close+UBT+restart+SetupLayout+uepy；无其它偏差。完整证据见 `Docs/reports/LXJ-612-preload-table.md` 与 `Docs/NEXT-SESSION.md` 第 654 节。
