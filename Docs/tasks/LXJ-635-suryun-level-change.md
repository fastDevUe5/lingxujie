# 任务卡：LXJ-635（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`6ec26cb4`（LXJ-634 收尾指针，工作提交 `2fad3d5d`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/SuryunLevelChange.bin`（CMHFile base `20040308`，simple 解码，源 1446 B → 解码 1432 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，96 行 × 4 个 tab 分隔的整数字面量，CRLF × 95、无尾换行）解码冻结为 `Assets/Data/SuryunLevelChange.csv` + `Assets/Data/suryun_level_change_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_SuryunLevelChange`（`FLXJSuryunLevelChangeRow : FTableRowBase`，96 行，行名 = 十进制 `EntryId`），并提供只读 C++ 访问 `LXJSuryunLevelChanges::All()`（`EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj635_probe.py` / `lxj635_analyze.py` 实测）：
源 sha256 `c3e32c3a0de57a2ff6a471d7301a47e64cf4afc06258b9ba3faa1cb6f1c58c63`，解码 sha256 `232d8f1ea216dd1a2de0a256692be0201ced61d347caf2a32ee22e4f15e1679e`（1432 B）。源为纯 ASCII（utf-8/cp949/gbk 均可解码且可往返）；本项目采用严格 UTF-8 并做重编码相等断言。
结构：96 行，每行 4 个 tab 分隔的整数（无表头、无计数行）；列 0 = `EntryId` 5..100 连续升序（裸无符号十进制，无 `+`、无前导零）；列 1..3 = 带符号十进制字面量：正数显式 `+` 前缀、零写 `0`、负数 `-` 前缀（全部 96×3=288 个 token 满足 `^(0|[+-][1-9][0-9]*)$` 且 `token == canonical(value)`）。
实测统计：列 1 值域 -51..0、去重 52（负 94、零 2、`+` 0）；列 2 值域 -46..10、去重 57（`+` 14、`-` 79、零 3）；列 3 值域 -65..11、去重 77（`+` 23、`-` 69、零 4）。三列均非单调不增（起始段从 -3→-2→-1→0、+7→+8→+9→+10→+9… 先升后降）；列 1 ≤ 列 2 在 96/96 行成立；列 1 == 列 3 于行 69/70/71/72（4 行）；列 2 == 列 3 于行 53/54（2 行）；列 3−列 2 直方图、列 2−列 1 直方图仅作实测登记，不解释。
锚点行（实测，逐值写进工具/测试/报告）：5 = `(5, -3, 7, 8)`；6 = `(6, -2, 8, 9)`；8 = `(8, 0, 10, 11)`；32 = `(32, -14, -6, -1)`；53 = `(53, -26, -18, -18)`；69 = `(69, -34, -28, -34)`；100 = `(100, -51, -46, -65)`。
交叉与消费方：`client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）文本扫描 `SuryunLevelChange` / `SuryunMonster` / `LevelChange` **0 命中**；同目录兄弟表 `SuryunMonster.bin`（4235 B，已接入，LXJ-634）与 `Suryundata.bin`（10094 B，未接入）。**`EntryId` 与三个带符号值的运行时语义、变化规则、单位与消费方均未证，只登记 `not_interpreted`，不接玩法；不解释为等级/经验/属性/掉落规则。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`SURYUN_MONSTER_*` 常量段、`load_suryun_monster`、`render_suryun_monster_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_suryun_monster_table`、`main`）
- `Source/LingXuJie/LXJSuryunMonsterTable.h`、`LXJSuryunMonster.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJSuryunMonsterTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-634-suryun-monster.md`、`Docs/tasks/LXJ-634-suryun-monster.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SuryunLevelChange.csv`、`Assets/Data/suryun_level_change_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSuryunLevelChangeTable.h`、`Source/LingXuJie/LXJSuryunLevelChange.h`、`Source/LingXuJie/LXJSuryunLevelChange.cpp`
- `Source/LingXuJie/Private/Tests/LXJSuryunLevelChangeTests.cpp`
- `Docs/tasks/LXJ-635-suryun-level-change.md`、`Docs/reports/LXJ-635-suryun-level-change.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `SuryunLevelChange.bin` 接入玩法/等级/经验/属性/活动系统；不把列 1..3 解释成已验证的语义（如「变化率/加成/减益」）；不改原型玩法数值、HUD、关卡与已接入二十八张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / Suryundata / FlagNpcInfo / PetMergeList / PetList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJSuryunLevelChangeRow`；重启限流 3 次/60 分钟：最近 close **01:59:22 / 02:09:41 / 02:21:25**，解锁 = **最早一条 01:59:22 + 60 分钟 = 02:59:22**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SURYUN_LEVEL_CHANGE_*` 常量（SOURCE/ROWS=96/SOURCE_LINES=96/SOURCE_COLUMNS=4/ENTRY_MIN=5/ENTRY_MAX=100/CSV_COLUMNS `Name,EntryId,Value1,Value2,Value3`/锚点/列值域与去重/符号计数）、`load_suryun_level_change()`（simple 解码 + 严格 UTF-8 + 重编码相等、CRLF × 95 无尾换行、96 行 × 4 token、列 0 裸无符号规范十进制且 EntryId = 行号 + 4 连续 5..100、列 1..3 带符号规范字面量（正 `+`、零 `0`、负 `-`）、7 行锚点逐值相等、列值域/去重/符号计数/非单调实测、列 1 ≤ 列 2 96/96、等值行 69/70/71/72 与 53/54、统计写入 stats）、`render_suryun_level_change_csv()`（5 列，行名 = 十进制 `EntryId`）、`render_suryun_level_change_schema()`（fields 证据、96 行 rows_detail、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`suryun_level_change_rows=96`）/ `check_outputs`（`SuryunLevelChange : 96 rows, EntryId 5..100, Value1 -51..0, Value2 -46..10, Value3 -65..11`）/ `import_suryun_level_change_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJSuryunLevelChangeTable.h`（`FLXJSuryunLevelChangeRow`：`EntryId` + `Value1/Value2/Value3` 共 4 个 int32 UPROPERTY）、`LXJSuryunLevelChange.h/.cpp`（弱缓存 + 缺表报一次 + `All()` EntryId 升序 + `FindByEntryId()`）、`Private/Tests/LXJSuryunLevelChangeTests.cpp`（`LingXuJie.SuryunLevelChange.Table`：96 行 + 行名=十进制 EntryId + 锚点行 5/6/8/32/53/69/100 逐字段 + 行名精确大小写；`LingXuJie.SuryunLevelChange.Reader`：`All()` 96 条 + 顺序 + `FindByEntryId` 命中（5、32、100）/未命中（0、4、101、-1））。
3. 等限流解锁（≥02:59:22）→ `py Tools/editor_restart.py --action close --reason "LXJ-635 class layout: new FLXJSuryunLevelChangeRow USTRUCT for DT_SuryunLevelChange"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_SuryunLevelChange` 并核对前二十八张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-635-suryun-level-change.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十九张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj635_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# SuryunLevelChange : 96 rows, EntryId 5..100, Value1 -51..0, Value2 -46..10, Value3 -65..11
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... suryun_monster_rows=100 suryun_level_change_rows=96
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SuryunLevelChange rows=96
bash Tools/run_tests.sh
# completed=81 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`SuryunLevelChange.bin` 解码逐字节可复现（源/解码 sha256 冻结、simple 解码、UTF-8 重编码相等）、96 行 × 4 整数逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 95 无尾换行、EntryId 5..100 连续、行名 = 十进制 EntryId、7 行锚点、带符号字面量规范格式、列值域/去重/符号计数、列 1 ≤ 列 2 与等值行均有机器断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `SuryunLevelChange.bin` 的反编译源码/文档**（扫描 0 命中）；`EntryId` 与三列带符号值的语义/单位/变化规则/消费方未证；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj635_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj635_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 验收：`--check` PASS（`SuryunLevelChange : 96 rows, EntryId 5..100, Value1 -51..0, Value2 -46..10, Value3 -65..11`、`suryun_level_change_rows=96`）；`uepy.sh` 29 张表 PASS 含 `DT_SuryunLevelChange rows=96`；`run_tests.sh` **81/81**（`LingXuJie.SuryunLevelChange.Table/.Reader` Success，0 Assertion failed）；`log_scan.sh` RESULT: 0。
- 偏差：无实现偏差（首版 apply_patch 末尾 hunk 未命中被拒、文件未改，修正后一次成功）。风险：无消费方证据、`EntryId`/`Value1..Value3` 语义与三列非单调未证，仅 `not_interpreted`，未接玩法；未重烤 Shipping / 未跑 PIE。
- 详情见 `Docs/NEXT-SESSION.md` 最新节与 `Docs/reports/LXJ-635-suryun-level-change.md`。
