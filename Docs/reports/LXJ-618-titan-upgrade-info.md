# LXJ-618 报告：`TitanUpgradeInfo.bin` → `DT_TitanUpgradeInfo`

- 卡：`Docs/tasks/LXJ-618-titan-upgrade-info.md`（data_tables，状态 done）
- 结论：固定 CN2025 客户端 `client/Resource/TitanUpgradeInfo.bin` 的 55 行 × 12 字段（UTF-8，无表头）已冻结为
  CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_TitanUpgradeInfo`，并提供只读 C++ `LXJTitanUpgrades`
  （`All()` 按 `UpgradeId` 升序 / `FindByUpgradeId(int32)` / `FindByNextItemId(int32)`）。
  55 行组成 20 条链（15 条长 3、5 条长 2），20 个根集合与 `TitanPartsKind.bin` 第 3 列（20 个不同值）相等；
  8 个材料 id（`64220..64227`）8/8 命中 `ItemList`。**未改任何玩法**；列语义与消费方未证。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\TitanUpgradeInfo.bin`
- CMHFile version base `20040308`（simple 字节变换 + 滚动校验）
- 源 2319 B，sha256 `9a03c29f6471b400130130f8be6833224c44456e10eb184134e17b59a8f661a2`
- 解码 2305 B，sha256 `a05fed0a6d29498b491af1cb12a34627848d6597313ca2d18d94d49b013e1832`
- 编码：严格 UTF-8；55 行 × 12 个 tab 字段，无表头：
  `<UpgradeId><TAB><NextItemId><TAB><UpgradeCost><TAB><MaterialCount><TAB><Mat1Id><TAB><Mat1Qty><TAB>…<TAB><Mat4Id><TAB><Mat4Qty>`
- 交叉源：`client/Resource/TitanPartsKind.bin`（base `20040308` simple，源 1392 B sha256
  `83f78427de529e5e040308790f22015d7ce6cf0d56700365a01ba779518439b6`，解码 1378 B sha256
  `522ae79940eb28cae659c75013db2583ae8120b241d13710a17442c78e648757`，UTF-8，92 行 × 3 字段）
- 事实（loader 逐行断言，全部 `measured`）：
  - `UpgradeId` 55 个互异，`55916..64413`；`NextItemId` 35 个非零且互异、全部也是 `UpgradeId` 的值（无多前驱），20 个 0
  - `UpgradeCost`：20 行 0；35 行 ∈ `{50000,100000,150000,200000,250000,300000,350000}`，每个值恰 5 行
  - `MaterialCount`：20 行 0，35 行恒 4；终止行（`NextItemId==0`）尾 8 个材料字段全空、`UpgradeCost` 为 0、`MaterialCount` 为 0
  - 非终止行 4 组 `(MaterialId, Qty)` 全非空；4 个 qty 每行相等 ∈ 1..7（每个值恰 5 行）；140 个材料引用全部命中 `ItemList`
  - 材料 8 个 id `64220..64227`；材料集合两类：`{64220,64221,64222,64223}`（7 行）、`{64224,64225,64226,64227}`（28 行）
  - 20 个根（无前驱）= `TitanPartsKind.bin` 第 3 列（0-based 列 2）的 20 个不同值，**集合相等**（交叉证据）
  - `UpgradeId` 9/55、`NextItemId` 5/35 命中 `ItemList.bin`；其余 46 个 / 30 个保留字面整数，未解释

### 20 条链（客户端原值，按 `UpgradeId` 升序）

| # | 链 | # | 链 |
| --- | --- | --- | --- |
| 1 | 55916 → 55917 → 55918 | 11 | 64387 → 64388 → 64389 |
| 2 | 64362 → 64363 → 64364 | 12 | 64390 → 64391 |
| 3 | 64365 → 64366 → 64367 | 13 | 64392 → 64393 → 64394 |
| 4 | 64368 → 64369 | 14 | 64395 → 64396 → 64397 |
| 5 | 64370 → 64371 → 64372 | 15 | 64398 → 64399 → 64400 |
| 6 | 64373 → 64374 → 64375 | 16 | 64401 → 64402 |
| 7 | 64376 → 64377 → 64378 | 17 | 64403 → 64404 → 64405 |
| 8 | 64379 → 64380 | 18 | 64406 → 64407 → 64408 |
| 9 | 64381 → 64382 → 64383 | 19 | 64409 → 64410 → 64411 |
| 10 | 64384 → 64385 → 64386 | 20 | 64412 → 64413 |

完整 55 行逐字段原值见 `Assets/Data/TitanUpgradeInfo.csv` 与 `Assets/Data/titan_upgrade_info_schema.json` 的 `rows`。

## 2. 冻结产物

- `Assets/Data/TitanUpgradeInfo.csv`：`Name,UpgradeId,NextItemId,UpgradeCost,MaterialCount,Material1Id,Material1Qty,Material2Id,Material2Qty,Material3Id,Material3Qty,Material4Id,Material4Qty`，
  行名 = 十进制 `UpgradeId`，55 行，2892 B，sha256 `1c662b874b01275a5d2c78ee50a60ec1005edb5b9ab0b981c183f1982c47bb9d`
- `Assets/Data/titan_upgrade_info_schema.json`：`fields` 12 列证据（`measured`）、`rows` 55 行明细、`chains` 20 条、
  `chain_length_histogram`、`cost_histogram`、`qty_histogram`、`material_sets`、`upgrade_roots_equal_titan_parts_kind_column_2=true`、
  `upgrade_id_item_rows=9`、`next_item_id_item_rows=5`、`material_refs_total=140`、`material_refs_resolved=140`、
  `not_interpreted` 4 条、源/解码 sha256 与交叉源 provenance，5843 B，
  sha256 `d22772f1f1b1a175c36f10b164daffc7a4563842ccbb3d329c82826070c3935e`
- `Assets/Data/authoritative_manifest.json` 的 `titan_upgrade_info` 段（来源 sha256、行数、链数、口径）
- `Content/Data/DT_TitanUpgradeInfo.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_TitanUpgradeInfo`（官方 `UDataTable`，行类型 `FLXJTitanUpgradeRow : public FTableRowBase`）
- `Source/LingXuJie/LXJTitanUpgradeTable.h`：`FLXJTitanUpgradeRow { int32 UpgradeId; int32 NextItemId; int32 UpgradeCost; int32 MaterialCount;
  int32 Material1Id; int32 Material1Qty; int32 Material2Id; int32 Material2Qty; int32 Material3Id; int32 Material3Qty;
  int32 Material4Id; int32 Material4Qty; }`（12 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="TitanUpgrade")`，默认 0）
- `Source/LingXuJie/LXJTitanUpgrades.h/.cpp`：`FLXJTitanUpgradeDef` 同 12 字段；`LXJTitanUpgrades::All()`（55 条按 `UpgradeId` 升序）、
  `FindByUpgradeId(int32)`、`FindByNextItemId(int32)`（参数 0 直接 `nullptr`）；weak cache 懒加载
  `/Game/Data/DT_TitanUpgradeInfo.DT_TitanUpgradeInfo`，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJTitanUpgradeTests.cpp`：
  - `LingXuJie.TitanUpgrade.Table`：55 行 + 10 锚点行（`55916/55917/55918/64362/64368/64369/64370/64392/64412/64413`）12 字段逐值
    + 行名 = 十进制 `UpgradeId` + 55 个 id 互异 + 35 个 next 互异 + 20 个终止行 + next 全在 ids
  - `LingXuJie.TitanUpgrade.Reader`：`All()` 55 且首 `55916` 末 `64413`、首行字段、`FindByUpgradeId(64370)` 逐字段、
    `FindByUpgradeId(55918)` 终止零字段、`FindByNextItemId(55917) == FindByUpgradeId(55916)`、
    `FindByNextItemId(64413) == FindByUpgradeId(64412)`、`FindByNextItemId(0)` 与未知 `12345` 为 `nullptr`
- 未改原型玩法数值、关卡、HUD、已接入十一张表的行为

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# TitanUpgradeInfo : 55 rows, UpgradeId 55916..64413, chains 20 (15x3 + 5x2), materials 8/8
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55
py Tools/editor_restart.py --action close --reason "LXJ-618 class layout: new FLXJTitanUpgradeRow USTRUCT for DT_TitanUpgradeInfo"
# recorded close 18:55:xx；首次 close 报 sent WM_CLOSE pid 7264 (posted=True) 90s still running
powershell -ExecutionPolicy Bypass -File Tools\CloseEditor.ps1 -TimeoutSeconds 45
# editor: closed
bash Tools/build_all.sh --skip-level
# Result: Succeeded (18:58:17)
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart
# MCP server is listening on 127.0.0.1:8000 (18:58:38)
powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1
# layout applied
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanUpgradeInfo rows=55（十二条全 PASS）
bash Tools/run_tests.sh
# completed=47 failed=0 / ALL TESTS PASSED
```

偏差记录（已修复）：
- 首次 `editor_restart.py --action close` 返回 `sent WM_CLOSE pid 7264 (posted=True) 90s still running`（进程未退出），
  随后的编译链接失败 `LINK : fatal error LNK1104: 无法打开文件 ...\UnrealEditor-LingXuJie.dll`（编辑器仍持有 DLL；
  该编辑器进程内只有主窗口与内容浏览器、无模态框）。改用 `Tools\CloseEditor.ps1 -TimeoutSeconds 45` → `editor: closed`，
  之后编译/重启/导入/测试均通过。**教训**：close 报告 `still running` 时不要立刻编译，等编辑器进程真正退出（或走 CloseEditor.ps1）再走 UBT。
- 本轮第一次 `py Tools/authoritative_tables.py --help` 被脚本当普通运行处理，重写了派生文件（幂等、exit 1），无副作用。

## 5. 覆盖与盲区

- 覆盖：`TitanUpgradeInfo.bin` 容器解码 + UTF-8 严格解码逐行可复现（源/解码 sha256 冻结）；55 行 × 12 字段逐行落
  CSV/schema/DataTable/C++ 读取；loader 断言 src 互异、next 在 ids 且无多前驱、cost/qty 直方图、count 列 4/0、
  空字段规则、材料 4 组、两类材料集合、8 个材料 8/8 命中 ItemList、20 条链（15×3 + 5×2）与根集合 == `TitanPartsKind` 第 3 列；
  两条自动化测试覆盖 Table + Reader。
- 盲区：
  - **没有找到读取 `TitanUpgradeInfo.bin` 的反编译源码/文档**（`lunaref_utf8` 与 client 二进制扫描 `TitanUpgradeInfo`/`TitanUpgrade` 0 命中）；
    `UpgradeId`/`NextItemId` 的升级方向（升级还是别的）、`UpgradeCost` 单位与货币、`MaterialCount` 是否恒为材料组数、
    `qty` 语义、材料与 "Titan" 系统关系、`k*50000` 无逐级递进规则都只是 `not_interpreted`/`inferred`；
  - 46/55 `UpgradeId`、30/35 `NextItemId` 在 `ItemList.bin` 无对应行，保留字面整数；
  - 该表未接入任何玩法/UI/经济系统（原型不读它，未改数值/HUD/关卡）；
  - 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）；
  - 同批候选 `SkillOptionList.bin`（27×21）、`Jobskill.bin`（13×14）、`SkillAreaList.bin`、`TitanPartsKind.bin`、
    `GuildLevel.bin` 等仍未接入。
