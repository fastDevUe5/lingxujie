# LXJ-612 报告：PreLoadData.bin → /Game/Data/DT_PreLoad（15 行）

> 任务卡：`Docs/tasks/LXJ-612-preload-table.md`（owner lead，L1，scope `data_tables`）。
> 结论：固定 CN2025 客户端 `client/Resource/Client/PreLoadData.bin`（CMHFile base `20040308`，1,431 B，26 行 CP949 文本）里的 **15 行 `#MAPNUM`**（每地图预载的怪物种类清单，179 个引用 / 33 个不同怪物 id）已按官方 `UDataTable` 管线接入为 `/Game/Data/DT_PreLoad`（`FLXJPreLoadRow : FTableRowBase`），新增只读 C++ 读表 `LXJPreLoad::All()` / `LXJPreLoad::FindMap(int32)`。同文件的 `#MAPEFFECT`（地图 72，9 项）与 `#EFFECT`（10 行全局效果）只写进 `preload_schema.json` 台账，不进表、不进玩法。未改原型玩法数值/关卡/HUD。`run_tests.sh` **35/35** 全绿（新增 2 条）。

## 1. 来源与容器

- 源：`C:\Users\tk\Desktop\moxiang-study\client\Resource\Client\PreLoadData.bin`（只读）；1,431 字节，源 sha256 `cdabce2d9b426d886070dc03a60b6f951a975ed9f992efd5e6f7a61624c05862`。
- 容器：CMHFile，version base `20040308`（simple 字节变换 + 滚动校验），解码 1,417 字节，解码 sha256 `90eff44fbcb612d9db70dddb43b8bdc21c3a30a7c19d03c7795aeac584d6a83c`。
- 文本：严格 CP949（UTF-8 不可解），26 行（无表头）：`#MAPNUM` 15 行 / `#MAPEFFECT` 1 行 / `#EFFECT` 10 行。`#EFFECT` 每行带 `;` 韩文注释（如 `effc013.chx ; 레벨업`），`#MAPEFFECT 72 9` 后接 9 个 `.chx` 文件名。
- 客户端读取方（研究区 `lunaref_utf8/_Client_LUNA_MHMap.cpp`）：`CMHMap::LoadPreData` 的 159–163 行读 `GetPreDataInfo(MapNum)->Count / Kind[ePreLoad_Monster][i]` → `GetMonsterListInfo(id)` → `ChxName`；200–277 行读 `#MAPEFFECT`（`GetPreEffectInfo(MapNum)`）与 `#EFFECT`（`GetPreLoadEfflist`）。即 `#MAPNUM` 的语义是「客户端为该地图预载的怪物种类（.chx 模型）」，**不是**地图刷新配置（没有系数/坐标/NPC/时间/刷新点字段）。

## 2. 列证据（3 列进 CSV/资产）

| 字段（CSV / FLXJPreLoadRow） | 源字段 | 证据等级 | 依据 / 实测 |
| --- | --- | --- | --- |
| `MapId` | `#MAPNUM` 字段 1 | measured | 15 个唯一地图 id `6,7,8,12,13,15,17,18,19,20,35,40,59,60,65`（范围 6..65）；每个 id 都有 `client/Resource/Map/<id>.ttb` 与 `Map/Map<id>.bmhm`（15/15）；行名 = 十进制 MapId |
| `MonsterCount` | `#MAPNUM` 字段 2 | measured | 15 行恒等于后备 id 列表长度（6..20，总 179）；与列表长度逐行断言一致 |
| `MonsterIds` | `#MAPNUM` 字段 3..n | measured | 空格分隔的怪物 id，179 个值、33 个不同、范围 `1..40`；**179/179 全部命中 `MonsterList.bin`（`Assets/Data/Monster.csv`，659 行）**；客户端读取方同上 |

- 锚点行（客户端原值）：`6 → 10, "16 17 20 21 22 23 25 26 27 28"`；`17 → 11, "1 5 6 7 9 10 11 12 13 14 15"`（原型 17 号图在表内）；`18 → 6, "1 5 6 7 9 10"`；`59 → 20, "20 21 22 23 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40"`；`65 → 6, "1 5 6 7 9 10"`。
- 台账（不进表）：`#MAPEFFECT` 1 行（地图 72，9 项 `eff_boss01_*.chx`）；`#EFFECT` 10 行（`effc013.chx 레벨업`、`effc007.chx 캐릭터등장`、`effc008.chx 캐릭터죽음`、`effc296.chx 돈얻음`、`effc297.chx 아이템얻음`、`eff_ungi.chx 운기조식`、`effm001.chx 몬스터리젠`、`effm002.chx 몬스터죽음`、`eff_ex_chain3.chx 기본Combo공격`、`eff_jackpot.chx 잭팟이펙트`，韩文注释原样保留在 `preload_schema.json` 的 `effects.global_effects`）。10 个 `.chx` 与 9 个 `eff_boss01_*.chx` 在 `client/Resource/EffectScript` 目录找不到（该目录是 `.beff`），原因未查明；**不进表、不接玩法**。

## 3. 产出

- 工具：`Tools/authoritative_tables.py` 新增 `PRELOAD_*` 常量、`load_preload(monster_ids)`（严格 CP949、26 行断言、`#MAPNUM` 15 行、`MonsterCount` == 列表长度、id 唯一、全部命中 `MonsterList.bin`、`#MAPEFFECT` 1 行 / `#EFFECT` 10 行统计、`effects` 台账）、`render_preload_csv`、`render_preload_schema`、`import_preload_table`；`render_manifest` 增加 `preload` 段；`build_outputs` 返回元组增加 `pre`；`status_line` 末段加 `preload_rows=15`；`check_outputs` 增加 `PreLoad : 15 rows, MapId 6..65, monster refs 179/179 (distinct 33)`；`main` 接入六表。既有 5 表输出不变（manifest 只增 `preload` 段与 `scope` 文案）。
- 数据：`Assets/Data/PreLoad.csv`（表头 `Name,MapId,MonsterCount,MonsterIds`，16 行含表头，668 字节，sha256 `05d2bfda811436f92b5fd2cfd5dfe23369211cfa436c706b919e08def7de9f0d`）、`Assets/Data/preload_schema.json`（5964 字节，sha256 `d85adc97aab64e0c1c05f201c88bc8ef04c3378082913a243e2ad9e77e2da5cf`，含 15 行明细、effects 台账、provenance）、`Assets/Data/authoritative_manifest.json` 的 `preload` 段。
- 资产：`Content/Data/DT_PreLoad.uasset`（4,474 字节，16:37:22，不在 git，由 `uepy.sh` 重建）；容器内行类型 `FLXJPreLoadRow : FTableRowBase`（`Source/LingXuJie/LXJPreLoadTable.h`）。
- C++：`Source/LingXuJie/LXJPreLoadTable.h`（`FLXJPreLoadRow : public FTableRowBase`：`int32 MapId/MonsterCount` + `FString MonsterIds`）、`Source/LingXuJie/LXJPreLoad.h`（`FLXJPreLoadDef {int32 MapId; int32 MonsterCount; TArray<int32> MonsterIds;}`；`LXJPreLoad::All()` / `FindMap(int32)`）、`Source/LingXuJie/LXJPreLoad.cpp`（weak cache 懒加载 `/Game/Data/DT_PreLoad.DT_PreLoad`，缺表只记一次 `LogTemp Error` 并返回空集/`nullptr`，`MonsterIds` 按空格 `ParseIntoArray` + `Atoi` 解析，按 MapId 升序；匿名命名空间用 `GetPreLoadTable`/`MakePreLoadDef`/`BuildPreLoadCatalog`/`PreLoadCatalog`，避开 unity build 同名坑 L168）、`Source/LingXuJie/Private/Tests/LXJPreLoadTests.cpp`（`LingXuJie.PreLoad.Table`：15 行 + 5 锚点行 `MapId`/`MonsterIds`/`MonsterCount` + 全表行名=十进制 MapId + 总数 179；`LingXuJie.PreLoad.Reader`：`All().Num()==15`、`FindMap(17)` 11 个（1..15）、`FindMap(65)` 6 个、`FindMap(1)/FindMap(0)==nullptr`）。

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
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
# completed=35 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
# [16:37:49] ALL TESTS PASSED
# 新增两条均 Success：LingXuJie.PreLoad.Table / LingXuJie.PreLoad.Reader
```

- 构建路径（类布局变化，走真实链接）：60 分钟重启限额（15:35:44 LXJ-609、15:51:44 LXJ-610、16:04:20 LXJ-611）16:35:44 过期 → `py Tools/editor_restart.py --action close --reason "LXJ-612 class layout: new FLXJPreLoadRow USTRUCT for DT_PreLoad"` 成功（16:35:57 记录）→ `bash Tools/build_all.sh --skip-level` **Result: Succeeded**（16:36:16，module 16:36:16）→ `EditorGuard.ps1 -Action restart`（MCP 8000 16:36:36 就绪，pid 18588）+ `SetupLayout.ps1` → `uepy.sh` 六条 import PASS → `run_tests.sh` completed=35 failed=0。
- 收尾门禁：`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`bash Tools/audit_tooling.sh` → `RESULT: 0 workflow problem(s)` + `RESULT: clean`；`py Tools/audit_data.py` → `outputs: 115/115 hashes match`、`skill doc: matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/preflight.py` → `PREFLIGHT: ready`。

## 5. 盲区与未做

- `MonsterIds` 只是「客户端为该地图预载的怪物种类（.chx）」，**不是**地图刷新/投放配置；原型 17 号图的怪物生成/数值仍不读这张表，要接得另开卡并先立证据。
- `#MAPEFFECT` / `#EFFECT` 的解释（`GetPreEffectInfo`/`GetPreLoadEfflist` 的消费者）只到 `named` 级；10 个全局 `.chx` 与 9 个 `eff_boss01_*.chx` 在 `client/Resource/EffectScript`（只有 `.beff`）目录下找不到，原因未查明；未进表。
- `ePreLoad_Monster = 0` 的枚举值未从源码拿到（只有 `Kind[ePreLoad_Monster]` 名字）；`Kind[ePreLoad_Item]` / `GetPreLoadItemlist()` 在本文件里没有对应行，未证、未接。
- 未改原型玩法数值、关卡、HUD；未跑 PIE 截图（本卡无视觉改动）；未 Shipping 打包验证（本轮只动数据层与 C++）。
- 覆盖：容器解码（base 20040308）+ 26 行严格 CP949 分类断言 + 15 行 `#MAPNUM` 逐行字段 + `MonsterIds` 179/179 命中 `MonsterList.bin` + 15 个 MapId 与 `Map/<id>.ttb`/`Map<id>.bmhm` 15/15 交叉 + `DT_PreLoad` 资产 15 行与锚点行逐值 + `LXJPreLoad` 读表/查找。看不到：预载表在真实客户端运行时的消费行为、`#MAPEFFECT`/`#EFFECT` 的真实语义、`ePreLoad_Item` 路径。

## 6. 复现（从零）

```bash
py Tools/authoritative_tables.py                      # 写 Assets/Data/*.csv|json（含 PreLoad.csv/preload_schema.json）
py Tools/authoritative_tables.py --check              # 期望末行 AUTHORITATIVE_TABLES: PASS ... preload_rows=15
bash Tools/uepy.sh Tools/authoritative_tables.py      # 编辑器内导入六张 DT（需编辑器已开）
bash Tools/run_tests.sh                               # 期望 completed=35 failed=0
```
