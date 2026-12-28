# 任务卡：LXJ-633（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`6b55e471`（LXJ-632 收尾指针，工作提交 `aabda024`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/SiegeWarMapInfo.bin`（CMHFile base `20040308`，simple 解码，源 116 B → 解码 102 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，5 行 `#VILLAGEMAP<TAB>2<TAB><mapid><TAB>5` + 空行 + `END`，CRLF × 6、无尾换行）解码冻结为 `Assets/Data/SiegeWarMapInfo.csv` + `Assets/Data/siege_war_map_info_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_SiegeWarMapInfo`（`FLXJSiegeWarMapInfoRow : FTableRowBase`，5 行，行名 = 十进制 `MapId`），并提供只读 C++ 访问 `LXJSiegeWarMapInfos::All()`（`MapId` 升序）与 `FindByMapId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj633_probe.py` / `lxj633_xref.py` / `lxj633_maps.py` 实测）：
源 sha256 `16decccb59cac2c260e2d4f85962ff3ece5ab458c6640ed62757b60931fb316a`，解码 sha256 `14f07940f18ea3ada4b85c52d8903624988f2ad8cab15b1fcf9ee020360bd1d4`，解码文本 repr `'#VILLAGEMAP\t2\t1\t5\r\n#VILLAGEMAP\t2\t6\t5\r\n#VILLAGEMAP\t2\t7\t5\r\n#VILLAGEMAP\t2\t12\t5\r\n#VILLAGEMAP\t2\t17\t5\r\n\r\nEND'`（102 B）。
5 行：`MapId = 1 / 6 / 7 / 12 / 17`（第三 token，升序且互异），每行四 token：`#VILLAGEMAP`、`2`、`<mapid>`、`5`；行尾 `END` 且其前一行为空行；三个常量 token：`Directive=VILLAGEMAP`（去掉 `#`，存 CSV 列）、`Kind=2`、`Value=5`。
结构：7 行（5 数据行 + 1 空行 + `END` 终止行）、CRLF × 6、无尾换行、无表头；token 为 tab 切分。
交叉核对：`PreLoadData.bin` 的地图 id（15 个：6,7,8,12,13,15,17,18,19,20,35,40,59,60,65）命中 4/5（`6/7/12/17`；`1` 不在其中）；`MonsterInfoInMap.bin` 14 个 map id（2,9,10,11,14,18,21,25,35,66,67,68,69,70）0/5 命中。
文本扫描 `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）：`SiegeWarMapInfo` / `VILLAGEMAP` / `VillageMap` / `siegemap` / `Siegemap` / `siegewar` **0 命中**。**`Kind`/`MapId`/`Value` 的语义与消费方未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 674 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`FULL_MOON_RATE_*` 常量段、`load_full_moon_rate`、`render_full_moon_rate_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_full_moon_rate_table`、`main`）
- `Source/LingXuJie/LXJFullMoonRateTable.h`、`LXJFullMoonRate.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJFullMoonRateTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-632-full-moon-rate.md`、`Docs/tasks/LXJ-632-full-moon-rate.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SiegeWarMapInfo.csv`、`Assets/Data/siege_war_map_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSiegeWarMapInfoTable.h`、`Source/LingXuJie/LXJSiegeWarMapInfo.h`、`Source/LingXuJie/LXJSiegeWarMapInfo.cpp`
- `Source/LingXuJie/Private/Tests/LXJSiegeWarMapInfoTests.cpp`
- `Docs/tasks/LXJ-633-siege-war-map-info.md`、`Docs/reports/LXJ-633-siege-war-map-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `SiegeWarMapInfo.bin` 接入玩法/围城战/活动系统；不把 `Kind`/`MapId`/`Value` 解释成已验证的语义或单位——只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入二十六张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / SuryunLevelChange / SuryunMonster / FlagNpcInfo 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJSiegeWarMapInfoRow`；重启限流 3 次/60 分钟：最近 close **01:09:20 / 01:21:11 / 01:59:22**，解锁 = **最早一条 01:09:20 + 60 分钟 = 02:09:20**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SIEGE_WAR_MAP_INFO_*` 常量、`load_siege_war_map_info(preload_map_ids)`（simple 解码 + 严格 UTF-8 + 重编码相等、CRLF × 6 无尾换行、7 行、5 数据行每行 4 token tab 切分、第一 token `#VILLAGEMAP` 去 `#` 为 Directive、后三个为规范十进制整数、逐行 == 实测值、倒数第二行空、末行 `END`、MapId 升序互异、Kind/Value 各 1 个取值、PreLoad 命中 4/5 记入 stats）、`render_siege_war_map_info_csv()`（5 列 `Name,Directive,Kind,MapId,Value`，行名 = 十进制 `MapId`）、`render_siege_war_map_info_schema()`（fields 证据、行明细、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`siege_war_map_info_rows=%d`）/ `check_outputs`（`SiegeWarMapInfo : 5 rows, Directive VILLAGEMAP, MapId 1/6/7/12/17, Kind 2, Value 5`）/ `import_siege_war_map_info_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJSiegeWarMapInfoTable.h`（`FLXJSiegeWarMapInfoRow`：`Directive` FString + `Kind`/`MapId`/`Value` int32 四个 UPROPERTY）、`LXJSiegeWarMapInfo.h/.cpp`（弱缓存 + 缺表报一次 + `All()` MapId 升序 + `FindByMapId()`）、`Private/Tests/LXJSiegeWarMapInfoTests.cpp`（`LingXuJie.SiegeWarMapInfo.Table`：5 行 + 逐行锚点 + 行名=十进制 MapId + 逐行 Kind/Value/Directive；`LingXuJie.SiegeWarMapInfo.Reader`：`All()` 5 条 + 顺序 + `FindByMapId` 命中（17、1）/未命中（0、2））。
3. 等限流解锁（≥02:09:20）→ `py Tools/editor_restart.py --action close --reason "LXJ-633 class layout: new FLXJSiegeWarMapInfoRow USTRUCT for DT_SiegeWarMapInfo"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_SiegeWarMapInfo` 并核对前二十六张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-633-siege-war-map-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十七张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj633_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# SiegeWarMapInfo : 5 rows, Directive VILLAGEMAP, MapId 1/6/7/12/17, Kind 2, Value 5
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... fullmoon_rate_rows=3 siege_war_map_info_rows=5
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SiegeWarMapInfo rows=5
bash Tools/run_tests.sh
# completed=77 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`SiegeWarMapInfo.bin` 解码逐字节可复现（源/解码 sha256 冻结、simple 解码、UTF-8 重编码相等）、5 行 × 4 token 逐值落 CSV/schema/DataTable/C++ 读取；空行 + `END` 终止行、CRLF × 6 无尾换行、行名=十进制 MapId 均有机器断言；`not_interpreted` 台账；与 `PreLoadData`/`MonsterInfoInMap` 的交叉命中写入 stats。
- 盲区：**没有找到读取 `SiegeWarMapInfo.bin` 的反编译源码/文档**（扫描 0 命中）；`Directive`/`Kind`/`MapId`/`Value` 的语义、单位、消费方未证（`MapId` 是最大自然解释：4/5 命中 PreLoad 地图 id）；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj633_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj633_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 `LXJ-633`（见 `git log -1 --format=%h --grep=LXJ-633`），NEXT-SESSION 第 675 节。
- 验收：`--check` `SiegeWarMapInfo : 5 rows, Directive VILLAGEMAP, MapId 1/6/7/12/17, Kind 2, Value 5` + `siege_war_map_info_rows=5`；`AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SiegeWarMapInfo rows=5`（27/27）；`run_tests.sh` `completed=77 failed=0`；`log_scan.sh` `RESULT: 0`；`preflight.py` `PREFLIGHT: ready`。
- 偏差：无（首轮即通过，无返工）。
- 风险/盲区：无消费方源码（5141 文件扫描 0 命中），`Directive`/`Kind`/`Value` 语义与单位 `not_interpreted`；`MapId` 与 `PreLoadData` 命中 4/5（缺 `1`）；未接玩法、未重烤 Shipping、未跑 PIE。
