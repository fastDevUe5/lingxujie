# 任务卡：LXJ-610（data_tables）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`data_tables`；基线提交：`dac1d2c`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 新节与 `Docs/reports/LXJ-610-monster-in-map-table.md`。

## 唯一目标

把固定 CN2025 客户端权威表 `client/Resource/Client/MonsterInfoInMap.bin`（14 行 × 3 个 tab 字段，CP949，CMHFile base 20040308 simple）接入游戏：`Tools/authoritative_tables.py` 从解码结果生成 `Assets/Data/MonsterInMap.csv`、`Assets/Data/monster_in_map_schema.json` 并追加到 `Assets/Data/authoritative_manifest.json`，经官方 `UDataTable` 导入 `/Game/Data/DT_MonsterInMap`（`FLXJMonsterInMapRow : public FTableRowBase`）；新增 C++ 读表 `LXJMonsterInMap`（`All()`/`FindMap(int32)`）。4 列进表：`MapId`（字段 0，14 个 id 全部命中客户端 `Map/<id>.ttb` + `Map/Map<id>.bmhm` 资源，14/14）、`MapName`（字段 1，严格 CP949 的韩文地图名）、`RangeMin`/`RangeMax`（字段 2 内空格分隔的两个整数，全表 lo ≤ hi；**推断级**：候选"该图怪物等级区间"，只入表并标证据等级，不接入任何玩法数值）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 651 节、`Docs/AUTHORITATIVE-TABLES.md`
- `Tools/authoritative_tables.py`（LXJ-607/608/609 管线）、`Source/LingXuJie/LXJMonsterTable.h`、`LXJMonsters.h`/`.cpp`（读表先例）
- `Source/LingXuJie/Private/Tests/LXJMonsterCatalogTests.cpp`（测试先例）
- 证据：`Saved/AgentScratch/mim_verify.txt`（14 行原文、14/14 ttb+bmhm 存在）、`.scratch/lunaref_utf8/_Client_LUNA_MHMap.cpp.txt:146-279`（`GetPreDataInfo`/`GetMonsterListInfo`，不读本表）、`Docs/replica-manifest.json` 的 `main_client_absent`

## 允许修改

- `Tools/authoritative_tables.py`（新增 MonsterInfoInMap；不改既有 LevelExp/ItemList/MonsterList 行为与期望输出）
- 新增 `Source/LingXuJie/LXJMonsterInMapTable.h`、`Source/LingXuJie/LXJMonsterInMap.h`/`.cpp`、`Source/LingXuJie/Private/Tests/LXJMonsterInMapTests.cpp`
- 新增 `Assets/Data/MonsterInMap.csv`、`Assets/Data/monster_in_map_schema.json`；更新 `Assets/Data/authoritative_manifest.json`
- 更新 `Docs/AUTHORITATIVE-TABLES.md`；新增 `Docs/reports/LXJ-610-monster-in-map-table.md`、本卡
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不猜列语义：`RangeMin`/`RangeMax` 只能以 `inferred` 等级入表与 schema，**不**当作已证等级、**不**接入 HUD/刷怪/经验/掉落等任何行为；不得把它们写成"已验证"。
- 不改原型玩法数值、关卡、HUD；不引入地图切换系统；不改研究区文件；不改编辑器/内容浏览器布局；表缺失不崩溃、不造数值（只记一次错误日志并返回空集）。
- 批量导入只在编辑器内跑（14 行 ≤ pilot 规模：1 张表 14 行），不需要 commandlet 全量批处理。

## 执行步骤

1. `Docs/workflow/current.json` 置 `in_progress` + 本卡指针；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. `Tools/authoritative_tables.py` 新增 `IN_MAP_*` 常量与 `load_monster_in_map()`：解码 `Client/MonsterInfoInMap.bin`（base 20040308，simple），严格 CP949（GBK 也能解码但产出乱码，所以固定用 CP949），断言 14 行、每行 3 个 tab 字段、MapId 唯一 2..70、MapName 非空、字段 2 恰好 2 个空格分隔整数且 lo ≤ hi、14 个 MapId 全部命中 `Map/<id>.ttb` 与 `Map/Map<id>.bmhm`；按 MapId 升序输出。
3. 写 `Assets/Data/MonsterInMap.csv`（表头 `Name,MapId,MapName,RangeMin,RangeMax`，行名=MapId 十进制）；`monster_in_map_schema.json` 记录 4 字段证据等级与来源 + 14 行锚点值；manifest 增加 `monster_in_map` 段；`--check` 重算比对全部输出并打印 `MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84`、`AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14`；编辑器内导入打印 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14`。
4. 新增 `LXJMonsterInMapTable.h`（`FLXJMonsterInMapRow : public FTableRowBase`：`int32 MapId`、`FString MapName`、`int32 RangeMin`、`int32 RangeMax`，注释注明 Range* 是推断级候选）；新增 `LXJMonsterInMap.h/.cpp`：`FLXJMonsterInMapDef` + `namespace LXJMonsterInMap { const TArray<FLXJMonsterInMapDef>& All(); const FLXJMonsterInMapDef* FindMap(int32 MapId); }`，读 `/Game/Data/DT_MonsterInMap`，缺表只报一次 `LogTemp Error` 并返回空集。
5. 新增 `LXJMonsterInMapTests.cpp`：`LingXuJie.MonsterInMap.Table`（DT_MonsterInMap 14 行；锚点 2 태산남쪽 46,51；9 막고굴입구 35,42；18 돈황 80,84；21 막고굴1층 45,47；25 동정호 42,50；35 황하 29,36；66 황하주변 45,51；70 소림사 61,69，并断言全 14 行 RangeMin ≤ RangeMax）、`LingXuJie.MonsterInMap.Reader`（`All().Num()==14`、`FindMap(18)`、`FindMap(17)==nullptr`、`FindMap(0)==nullptr`）。
6. 合法关闭编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-610 class layout: new FLXJMonsterInMapRow USTRUCT for DT_MonsterInMap"`）→ `bash Tools/build_all.sh --skip-level` → 导入前 `bash Tools/run_tests.sh`（29→31 条，新增 2 条因缺表预期 Fail）→ `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` + `SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（四条表 PASS）→ `bash Tools/run_tests.sh`（31/0）→ `py Tools/authoritative_tables.py --check`。
7. 写报告 / NEXT-SESSION 新节；`log_scan.sh`、`preflight.py`、`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`；工作提交；卡改 `done` 后 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json` 提交指针。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ...
# MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14

bash Tools/run_tests.sh
# completed=31 failed=0 / ALL TESTS PASSED

py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：MonsterInfoInMap 容器解码与 14 行原文逐字段一致；14 个 MapId ↔ 客户端 `Map/<id>.ttb` + `Map/Map<id>.bmhm` 资源存在性；CP949 编码选择有对照（GBK 产出乱码）；`LXJMonsterInMap` 读表与查找可测；RangeMin ≤ RangeMax 全 14 行。
- 盲区：`RangeMin`/`RangeMax` 的"等级区间"语义无客户端源码证据（主客户端加壳未解、lunaref 无读者），只是 `inferred`；地图 17（原型兰州）不在该表内；未接入任何玩法/地图系统；未做 Shipping 打包验证。

## 止损

同一问题两轮没有新证据就停；不猜列语义、不猜密钥；不改原型玩法数值；不删测试掩盖失败；表缺失不造数值。编译/测试若需关编辑器只走 `editor_restart.py` 并写理由（1 小时 ≤3 次）。

## 交接

- 工作提交完成后：写 `Docs/NEXT-SESSION.md` 新节 → 本卡结果（≤5 行）→ 卡状态改 `done` → `py Tools/handoff.py --spec <spec>` 写指针并提交。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（skill doc `matches`）、`py Tools/harvest_skill.py --check`（`up to date`）。

## 结果（≤5 行）

- 接入：`Client/MonsterInfoInMap.bin`（base 20040308 simple，CP949，14 行×3 字段）→ `Assets/Data/MonsterInMap.csv` + `monster_in_map_schema.json` + manifest `monster_in_map` + `/Game/Data/DT_MonsterInMap`（4448 字节）；`RangeMin/RangeMax` 只标 `inferred`、未接任何玩法。
- C++：新增 `LXJMonsterInMapTable.h`（`FLXJMonsterInMapRow`）、`LXJMonsterInMap.h/.cpp`（`All()`/`FindMap(int32)`）、`Private/Tests/LXJMonsterInMapTests.cpp`；修 unity build 匿名同名函数冲突（L168，`LXJMonsters.cpp` 同步改名）。
- 验证：`--check` PASS `MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84` 与 `monster_in_map_rows=14`；uepy 四条 import PASS；`run_tests.sh` **31/0**（导入前 31/2 属预期）；`log_scan` 0；preflight ready；`audit_tooling` clean；`audit_data` matches；`harvest_skill --check` up to date。
- 完整证据：`Docs/reports/LXJ-610-monster-in-map-table.md`、`Docs/NEXT-SESSION.md` 第 652 节。
- 盲区：`RangeMin/RangeMax` 语义无源码证据（inferred）；17 号图不在表内；未接玩法/地图切换；未 Shipping、未 PIE 截图。
