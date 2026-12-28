# LXJ-610 报告：MonsterInfoInMap.bin → /Game/Data/DT_MonsterInMap（14 行）

> 任务卡：`Docs/tasks/LXJ-610-monster-in-map-table.md`（owner lead，L2，scope `data_tables`）。
> 结论：固定 CN2025 客户端 `client/Resource/Client/MonsterInfoInMap.bin` 已按官方 `UDataTable` 管线接入为 `/Game/Data/DT_MonsterInMap`（14 行，4 列），新增 C++ 读表 `LXJMonsterInMap`（`All()`/`FindMap(int32)`）。`MapId`/`MapName` 为解码值；`RangeMin/RangeMax` 只按 `inferred`（候选"该图怪物等级区间"）登记，**未被任何玩法消费**。未改原型玩法数值/关卡/HUD。`run_tests.sh` **31/31** 全绿（新增 2 条）。

## 1. 来源与容器

- 源：`C:\Users\tk\Desktop\moxiang-study\client\Resource\Client\MonsterInfoInMap.bin`（只读）；267 字节，源 sha256 `e6218e4783f675e95a50b91cfb24555a4949785d999bc263db4e122e1ca5769a`。
- 容器：CMHFile，version base `20040308`（simple），解码 253 字节，解码 sha256 `03ee167209b5d5a03e14b55cd7d48647ba8272e9d9ae1f58bfe38f2cd1d50b48`。
- 文本：严格 CP949（UTF-8 不可解）。GBK 也能解码但首行成乱码 `9\t阜绊奔涝备\t35 42` → 固定 CP949。
- 结构：14 行 × 3 个 `\t` 字段（字段 0 = MapId；字段 1 = 韩文地图名；字段 2 = 空格分隔的两个整数）。无表头。
- 交叉验证：14 个 MapId 全部同时存在 `client/Resource/Map/<id>.ttb` 与 `Map/Map<id>.bmhm`（14/14）。

## 2. 列证据（4 列进 CSV/资产）

| 字段（CSV/FLXJMonsterInMapRow） | 源字段 | 证据等级 | 依据 / 实测 |
| --- | --- | --- | --- |
| `MapId` | 字段 0 | measured | 14 个值唯一 2..70，全部命中客户端 `Map/<id>.ttb` + `Map/Map<id>.bmhm`（14/14） |
| `MapName` | 字段 1 | decoded | 严格 CP949 得韩文原名（`태산남쪽` 等），未翻译 |
| `RangeMin` | 字段 2 第 1 整数 | inferred | 字段 2 恒为「较小 较大」两个整数（lo ≤ hi 全 14 行成立），解释为候选等级区间**无源码/服务端证据** |
| `RangeMax` | 字段 2 第 2 整数 | inferred | 同上；全表 29..84，随 MapId 大致递增（统计现象，未证） |

- 未证明什么：`RangeMin/RangeMax` 的"怪物等级区间"含义。研究区反编译只有引擎层（`lunaref_utf8/_Client_LUNA_MHMap.cpp.txt` 的 `GetPreDataInfo`/`GetMonsterListInfo` 不读本表），主客户端未解（`main_client_absent`）。因此只入表 + schema 标 `inferred`，不接入任何玩法。

## 3. 产出

- 工具：`Tools/authoritative_tables.py` 新增 `IN_MAP_*` 常量、`load_monster_in_map()`（严格 CP949 + 14×3 断言 + 14/14 资源交叉验证 + 按 MapId 排序）、`render_monster_in_map_csv`、`render_monster_in_map_schema`、`import_monster_in_map_table`；`render_manifest` 增加 `monster_in_map` 段；`--check` 重算 9 个输出并比对；`status_line` 末段加 `monster_in_map_rows=14`；`main` 写 4 张 DT 并打印 4 条 import PASS。既有 LevelExp / ItemList / MonsterList 输出与行为不变。
- 数据：`Assets/Data/MonsterInMap.csv`（表头 `Name,MapId,MapName,RangeMin,RangeMax`，行名 = 十进制 MapId，15 行含表头，369 字节，sha256 `2a2c4785…cda1a4a5a`）、`Assets/Data/monster_in_map_schema.json`（3050 字节）、`Assets/Data/authoritative_manifest.json` 的 `monster_in_map` 段。
- C++：新增 `Source/LingXuJie/LXJMonsterInMapTable.h`（`FLXJMonsterInMapRow : public FTableRowBase`：`int32 MapId`、`FString MapName`、`int32 RangeMin/RangeMax`）、`Source/LingXuJie/LXJMonsterInMap.h/.cpp`（`FLXJMonsterInMapDef` + `LXJMonsterInMap::All()`/`FindMap(int32)`；weak cache 懒加载 `/Game/Data/DT_MonsterInMap.DT_MonsterInMap`，缺表只记一次 `LogTemp Error` 并返回空集/`nullptr`）、`Source/LingXuJie/Private/Tests/LXJMonsterInMapTests.cpp`（`LingXuJie.MonsterInMap.Table` 14 行 + 14 锚点逐字段 + 全表 lo≤hi；`LingXuJie.MonsterInMap.Reader`：`All().Num()==14`、`FindMap(18)` 돈황 80/84、`FindMap(9)` 막고굴입구 35/42、17/0/99999→`nullptr`）。

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14

bash Tools/run_tests.sh
# completed=31 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
# [15:54:33] ALL TESTS PASSED
```

- 资产：`Content/Data/DT_MonsterInMap.uasset`（4448 字节，不在 git，由 `uepy.sh` 重建）。
- 构建路径（类布局变化，走真实链接）：15:51:39 `py Tools/editor_restart.py --action close --reason "LXJ-610 class layout: new FLXJMonsterInMapRow USTRUCT for DT_MonsterInMap"`（窗口内第 3 次，状态显示 2/3）→ 第一次 `build_all.sh --skip-level` 失败：`error C2556/C2371: BuildCatalog/Catalog 重定义`（**unity build 把 LXJItems.cpp/LXJMonsters.cpp/LXJMonsterInMap.cpp 放进同一翻译单元，匿名命名空间同名函数撞**）→ 把 `LXJMonsters.cpp`（`MakeDef`→`MakeMonsterDef`、`BuildCatalog`→`BuildMonsterCatalog`、`Catalog`→`MonsterCatalog`）与 `LXJMonsterInMap.cpp`（`MakeMonsterInMapDef`、`BuildMonsterInMapCatalog`、`MonsterInMapCatalog`）改名 → 重建 `Result: Succeeded`（15:52:31）。
- 导入前 `run_tests.sh`：`completed=31 failed=2`（`LingXuJie.MonsterInMap.Reader`/`.Table` 因 DT_MonsterInMap 尚不存在，预期）→ `EditorGuard.ps1 -Action restart`（MCP 8000 就绪 15:53:21）+ `SetupLayout.ps1` → `uepy.sh` 导入四条 PASS → `run_tests.sh` 31/0。

## 5. 盲区与未做

- `RangeMin/RangeMax` 是 `inferred`，不接入 HUD/刷怪/经验/掉落/地图切换；没有地图切换系统。
- 17 号图（原型兰州）不在该表内。
- 未改原型玩法数值、关卡、HUD；未跑 PIE 截图（本卡无视觉改动）。
- 未 Shipping 打包验证（本轮只动数据层与 C++）。
- 覆盖：容器解码 + 14 行原文逐字段 + 14/14 资源存在性 + CP949 对照 + `LXJMonsterInMap` 读表/查找 + `DT_MonsterInMap` 资产逐值。看不到：`RangeMin/RangeMax` 的真实语义、客户端读取方、地图名本地化。

## 6. 复现（从零）

```bash
py Tools/authoritative_tables.py                      # 写 Assets/Data/*.csv|json
py Tools/authoritative_tables.py --check              # 期望末行 AUTHORITATIVE_TABLES: PASS ... monster_in_map_rows=14
bash Tools/uepy.sh Tools/authoritative_tables.py      # 编辑器内导入四张 DT（需编辑器已开）
bash Tools/run_tests.sh                               # 期望 completed=31 failed=0
```
