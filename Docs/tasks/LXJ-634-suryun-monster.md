# 任务卡：LXJ-634（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`085378b6`（LXJ-633 收尾指针，工作提交 `da7ecf25`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/SuryunMonster.bin`（CMHFile base `20040308`，simple 解码，源 4235 B → 解码 4221 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，100 行 × 16 个 tab 整数，CRLF × 99、无尾换行）解码冻结为 `Assets/Data/SuryunMonster.csv` + `Assets/Data/suryun_monster_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_SuryunMonster`（`FLXJSuryunMonsterRow : FTableRowBase`，100 行，行名 = 十进制 `EntryId`），并提供只读 C++ 访问 `LXJSuryunMonsters::All()`（`EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj634_probe.py` / `lxj634_analyze.py` / `lxj634_stats.py` / `lxj634_stats2.py` 实测）：
源 sha256 `995f7abaa2104048861430ad550d6284087570fc6cb6b49f1055cd44200e7071`，解码 sha256 `981f2c69947138cdcf26d3bdb77e0d5ab3f9a64a6afc4d8a372d17e6d52bab86`（4221 B）。`client/Resource/SuryunMonster.bin` 纯 ASCII，utf-8/cp949/gbk 均可解码；本项目采用严格 UTF-8 并做重编码相等断言。
结构：100 行，每行 16 个 tab 分隔的规范十进制整数（无表头、无计数行）；列 0 = `EntryId` 1..100 连续升序；列 1..15 = 5 组三连 `(MonsterId, AuxA, AuxB)`，即 slot s（1..5）的列为 `1+3*(s-1)`, `2+3*(s-1)`, `3+3*(s-1)`。
实测统计：5 个 `MonsterId` 列各 100/100 命中 `Monster.csv`（659 个怪物 id，1..836），值域 1..154，去重 75/76/76/76/76，五列并集 77 个 id；5 个 `AuxA` 列非零计数 28/28/28/28/29（合计 141），值域 0..128，去重 27/27/27/27/28，非零值 141/141 全部命中 `Monster.csv`；5 个 `AuxB` 列取值集合 `{0, 31, 101}`，每列非零 2/100，`(AuxA,AuxB)` 仅出现 `(14,31)` 与 `(49,101)`（各在 5 个 slot 里滑过）；`AuxB` 非零行 = 10..14（31）与 32..36（101），非零值 10/10 命中 `Monster.csv`。
行模式（实测）：行 L 的前 4 个 slot 基本等于行 L-1 的后 4 个 slot（滑窗）；全表 396 次比较中 393 次成立，**3 处例外**：行 26 slot5 `(24,30,0)` ≠ 行 27 slot4 `(24,0,0)`；行 30 slot2 `(30,0,0)` ≠ 行 31 slot1 `(24,0,0)`；行 38 slot2 `(54,0,0)` ≠ 行 39 slot1 `(93,0,0)`；这些例外只登记为实测事实，不解释。行 1 与行 87..100 共 15 行的 5 个 slot 全相等（行 1 = 5×(1,0,0)；行 87..100 = 5×(132,0,0)）。锚点行：1 = `1,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0`；5 = `5,1,0,0,2,0,0,3,0,0,4,0,0,5,0,0`；10 = `10,6,11,0,7,15,0,9,16,0,8,12,0,13,14,31`；32 = `32,36,46,0,47,100,0,27,92,0,48,67,0,37,49,101`；80 = `80,121,0,0,122,0,0,119,0,0,118,128,0,129,0,0`；100 = `100,132,0,0,132,0,0,132,0,0,132,0,0,132,0,0`。
交叉与消费方：`client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）文本扫描 `SuryunMonster` / `SuryunLevelChange` / `Suryun` / `suryun` / `SURYUN` **0 命中**。**`AuxA`/`AuxB` 的语义与消费方未证，只登记 `not_interpreted`，不接玩法；`MonsterId` 只是「整数值命中了 Monster.csv 的 MonsterId」（500/500），不解释为刷怪规则。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 675 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`SIEGE_WAR_MAP_INFO_*` 常量段、`load_siege_war_map_info`、`render_siege_war_map_info_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_siege_war_map_info_table`、`main`）
- `Source/LingXuJie/LXJSiegeWarMapInfoTable.h`、`LXJSiegeWarMapInfo.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJSiegeWarMapInfoTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-633-siege-war-map-info.md`、`Docs/tasks/LXJ-633-siege-war-map-info.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SuryunMonster.csv`、`Assets/Data/suryun_monster_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSuryunMonsterTable.h`、`Source/LingXuJie/LXJSuryunMonster.h`、`Source/LingXuJie/LXJSuryunMonster.cpp`
- `Source/LingXuJie/Private/Tests/LXJSuryunMonsterTests.cpp`
- `Docs/tasks/LXJ-634-suryun-monster.md`、`Docs/reports/LXJ-634-suryun-monster.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `SuryunMonster.bin` 接入玩法/刷怪/等级/活动系统；不把 `AuxA`/`AuxB` 解释成已验证的语义（如「AI/技能/掉落」）；`MonsterId` 只按「值命中 MonsterList」登记，不解释为生成规则。
- 不改原型玩法数值、HUD、关卡与已接入二十七张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / SuryunLevelChange / FlagNpcInfo / PetMergeList / PetList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJSuryunMonsterRow`；重启限流 3 次/60 分钟：最近 close **01:21:11 / 01:59:22 / 02:09:41**，解锁 = **最早一条 01:21:11 + 60 分钟 = 02:21:11**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SURYUN_MONSTER_*` 常量（SOURCE/ROWS=100/SOURCE_LINES=100/SOURCE_COLUMNS=16/SLOTS=5/CSV_COLUMNS 17 列 与 anchors）、`load_suryun_monster(monster_ids)`（simple 解码 + 严格 UTF-8 + 重编码相等、CRLF × 99 无尾换行、100 行 × 16 token 规范十进制整数、EntryId 1..100 连续、6 行锚点逐值相等、MonsterId 500/500 命中、AuxA 非零 141/141 命中、AuxB 非零 10/10 命中且取值 {0,31,101}、窗口位移 393/396 与 3 处例外逐条记录、行 1 与 87..100 全 slot 相等、交叉统计写入 stats）、`render_suryun_monster_csv()`（17 列：`Name,EntryId` + `Slot1MonsterId,Slot1AuxA,Slot1AuxB` … `Slot5AuxB`，行名 = 十进制 `EntryId`）、`render_suryun_monster_schema()`（fields 证据、100 行 rows_detail、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`suryun_monster_rows=100`）/ `check_outputs`（`SuryunMonster : 100 rows, EntryId 1..100, MonsterId 500/500 hit MonsterList (77 distinct), AuxA nonzero 141/141 hit, AuxB nonzero 10 (0/31/101), window shift 393/396`）/ `import_suryun_monster_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJSuryunMonsterTable.h`（`FLXJSuryunMonsterRow`：`EntryId` + 5 组 `SlotNMonsterId/SlotNAuxA/SlotNAuxB` 共 16 个 int32 UPROPERTY）、`LXJSuryunMonster.h/.cpp`（弱缓存 + 缺表报一次 + `All()` EntryId 升序 + `FindByEntryId()`）、`Private/Tests/LXJSuryunMonsterTests.cpp`（`LingXuJie.SuryunMonster.Table`：100 行 + 行名=十进制 EntryId + 锚点行 1/5/10/32/80/100 逐字段；`LingXuJie.SuryunMonster.Reader`：`All()` 100 条 + 顺序 + `FindByEntryId` 命中（1、32、100）/未命中（0、101、-1））。
3. 等限流解锁（≥02:21:11）→ `py Tools/editor_restart.py --action close --reason "LXJ-634 class layout: new FLXJSuryunMonsterRow USTRUCT for DT_SuryunMonster"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_SuryunMonster` 并核对前二十七张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-634-suryun-monster.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十八张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj634_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# SuryunMonster : 100 rows, EntryId 1..100, MonsterId 500/500 hit MonsterList (77 distinct), AuxA nonzero 141/141 hit, AuxB nonzero 10 (0/31/101), window shift 393/396
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... siege_war_map_info_rows=5 suryun_monster_rows=100
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SuryunMonster rows=100
bash Tools/run_tests.sh
# completed=79 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`SuryunMonster.bin` 解码逐字节可复现（源/解码 sha256 冻结、simple 解码、UTF-8 重编码相等）、100 行 × 16 整数逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 99 无尾换行、EntryId 1..100 连续、行名 = 十进制 EntryId、6 行锚点、MonsterId/AuxA/AuxB 与 `Monster.csv` 的命中统计、窗口位移 393/396 与 3 处例外均有机器断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `SuryunMonster.bin` 的反编译源码/文档**（扫描 0 命中）；`AuxA`/`AuxB` 语义、`MonsterId` 的生成规则/权重、窗口位移规则（含 3 处例外）未证；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj634_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj634_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 验收：`--check` PASS（`SuryunMonster : 100 rows, EntryId 1..100, MonsterId 500/500 hit MonsterList (77 distinct), AuxA nonzero 141/141 hit, AuxB nonzero 10 (0/31/101), window shift 393/396`、`suryun_monster_rows=100`）；`uepy.sh` 28 张表 PASS 含 `DT_SuryunMonster rows=100`；`run_tests.sh` **79/79**（`LingXuJie.SuryunMonster.Table/.Reader` Success，0 Assertion failed）；`log_scan.sh` RESULT: 0。
- 偏差：`AuxB` 取值集合按实测写 `(0/31/101)`（含 0）；无实现偏差。风险：无消费方证据、`AuxA`/`AuxB` 语义与窗口 3 处断点未证，仅 `not_interpreted`，未接玩法；未重烤 Shipping / 未跑 PIE。
- 详情见 `Docs/NEXT-SESSION.md` 最新节与 `Docs/reports/LXJ-634-suryun-monster.md`。
