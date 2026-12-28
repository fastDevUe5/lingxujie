# LXJ-619 报告：`TitanPartsKind.bin` → `DT_TitanPartsKind`

- 卡：`Docs/tasks/LXJ-619-titan-parts-kind.md`（data_tables，状态 done）
- 结论：固定 CN2025 客户端 `client/Resource/TitanPartsKind.bin` 的 92 行 × 3 字段（UTF-8，无表头）已冻结为
  CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_TitanPartsKind`，并提供只读 C++ `LXJTitanPartsKind`
  （`All()` 按 `ItemId` 升序 / `FindByItemId(int32)` / `FindByUpgradeRootId(int32)`）。
  `ItemId` 92 个互异升序 `60001..64079` 且 92/92 命中 `ItemList`；`Kind` 0..3 各 23 行；`UpgradeRootId` 20 个不同值
  **== `TitanUpgradeInfo.bin` 的 20 条链根**（92/92 是其 `UpgradeId`），按根分组 20 组 = 17×4 + 3×8（8 行组 55916/64362/64365），
  每组内 `Kind` 依次为 0,1,2,3。**未改任何玩法**；列语义与消费方未证。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\TitanPartsKind.bin`
- CMHFile version base `20040308`（simple 字节变换 + 滚动校验）
- 源 1392 B，sha256 `83f78427de529e5e040308790f22015d7ce6cf0d56700365a01ba779518439b6`
- 解码 1378 B，sha256 `522ae79940eb28cae659c75013db2583ae8120b241d13710a17442c78e648757`
- 编码：严格 UTF-8；92 行 × 3 个 tab 字段，无表头、无空行、无尾换行：
  `<ItemId><TAB><Kind><TAB><UpgradeRootId>`
- 探针：`Saved/AgentScratch/lxj619_probe.py`（输出 `lxj619_probe.txt`）、`lxj619_groups.py`（输出 `lxj619_groups.txt`）、
  `lxj619_xref.py`（输出 `lxj619_xref.txt`）；均调用 `Tools/mhfile_codec.py` 的 `decode_record`/`classify_text`
- 事实（loader 逐行断言，全部 `measured`）：
  - 列 0 `ItemId` 92 个互异、`60001..64079`、源内升序；60001..60012 与 64000..64079 各自连续；92/92 命中 `ItemList.bin`
    （前 12 个是 60001..60012，后 80 个是 64000..64079）
  - 列 1 `Kind` ∈ `0..3`，每个值恰 23 行
  - 列 2 `UpgradeRootId` 20 个不同值 `55916..64412`，**集合 == `TitanUpgradeInfo.bin` 的 20 个链根**（交叉证据），
    92/92 是 `TitanUpgradeInfo` 的 `UpgradeId`；列 2 值命中 `ItemList.bin` 24/92 行，4 个不同 id：64362/64365/64368/64370
  - `ItemId ∩ UpgradeRootId = ∅`；distinct 三元组 92
  - 按列 2 分组 20 组：17 组各 4 行、3 组各 8 行（`55916`、`64362`、`64365`）；每组内列 1 依次为 `0,1,2,3`
    （8 行组重复两遍 `0,1,2,3,0,1,2,3`）
  - 消费方扫描：`lunaref_utf8`（116 文件）+ `client` 可执行文件共 125 文件 / 6,319,563 字节，扫
    `TitanPartsKind`/`TitanParts`/`TitanUpgradeInfo`/`TitanUpgrade`/`TITAN_PART`/`TITANPART`/`PartsKind` 全部 0 命中

### 20 个分组（客户端原值，按 `UpgradeRootId` 升序）

| # | UpgradeRootId | 行数 | ItemId |
| --- | --- | --- | --- |
| 1 | 55916 | 8 | 60001..60004 + 64000..64003 |
| 2 | 64362 | 8 | 60005..60008 + 64004..64007 |
| 3 | 64365 | 8 | 60009..60012 + 64008..64011 |
| 4 | 64368 | 4 | 64012..64015 |
| 5 | 64370 | 4 | 64016..64019 |
| 6 | 64373 | 4 | 64020..64023 |
| 7 | 64376 | 4 | 64024..64027 |
| 8 | 64379 | 4 | 64028..64031 |
| 9 | 64381 | 4 | 64032..64035 |
| 10 | 64384 | 4 | 64036..64039 |
| 11 | 64387 | 4 | 64040..64043 |
| 12 | 64390 | 4 | 64044..64047 |
| 13 | 64392 | 4 | 64048..64051 |
| 14 | 64395 | 4 | 64052..64055 |
| 15 | 64398 | 4 | 64056..64059 |
| 16 | 64401 | 4 | 64060..64063 |
| 17 | 64403 | 4 | 64064..64067 |
| 18 | 64406 | 4 | 64068..64071 |
| 19 | 64409 | 4 | 64072..64075 |
| 20 | 64412 | 4 | 64076..64079 |

完整 92 行逐字段原值见 `Assets/Data/TitanPartsKind.csv` 与 `Assets/Data/titan_parts_kind_schema.json` 的 `groups`。

## 2. 冻结产物

- `Assets/Data/TitanPartsKind.csv`：`Name,ItemId,Kind,UpgradeRootId`，行名 = 十进制 `ItemId`，92 行，1871 B，
  sha256 `1df57e397803504eaeb219d1ec6bb1a5910fe24c13c8c9fc87666a443c66c83c`
- `Assets/Data/titan_parts_kind_schema.json`：`fields` 3 列证据（`measured`）、`source_fields=3`、`source_lines=92`、`rows=92`、
  `kind_values`、`kind_histogram`、`groups=20`、`group_size_histogram`、`eight_row_roots`、`upgrade_root_ids`、
  `upgrade_roots_equal_titan_upgrade_info_roots=true`、`item_hits=92`、`root_item_ids`、`root_item_rows=24`、`group_details`、
  `not_interpreted` 4 条、源/解码 sha256 与交叉引用 provenance，4981 B，
  sha256 `d9aec5b0da5bf086efcfbeed1e62690bf64e0ed310cbfb0ebd5418bd43d95618`
- `Assets/Data/authoritative_manifest.json` 的 `titan_parts_kind` 段（来源 sha256、行数、范围、组数口径）
- `Content/Data/DT_TitanPartsKind.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_TitanPartsKind`（官方 `UDataTable`，行类型 `FLXJTitanPartsKindRow : public FTableRowBase`）
- `Source/LingXuJie/LXJTitanPartsKindTable.h`：`FLXJTitanPartsKindRow { int32 ItemId; int32 Kind; int32 UpgradeRootId; }`
  （3 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="TitanPartsKind")`，默认 0）
- `Source/LingXuJie/LXJTitanPartsKind.h/.cpp`：`FLXJTitanPartsKindDef` 同 3 字段；`LXJTitanPartsKind::All()`（92 条按 `ItemId` 升序）、
  `FindByItemId(int32)`、`FindByUpgradeRootId(int32)`（返回该根下按 `ItemId` 升序的 `TArray`，未知根为空）；weak cache 懒加载
  `/Game/Data/DT_TitanPartsKind.DT_TitanPartsKind`，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJTitanPartsKindTests.cpp`：
  - `LingXuJie.TitanPartsKind.Table`：92 行 + 12 锚点行（`60001/60005/60008/60012/64000/64004/64011/64012/64015/64016/64062/64079`）
    逐字段 + 行名 = 十进制 `ItemId` + 92 个 id 互异 + 范围 60001..64079 + 68 行通用 id 64012..64079 + 4 个 kind 各 23 行 +
    20 个根 + 17×4/3×8 + 8 行根 55916/64362/64365 + 组内 kind 0,1,2,3 + 92/92 ItemId 在 DT_Item + 92/92 根在 DT_TitanUpgradeInfo +
    24 行根也在 DT_Item + 每个根都是 `LXJTitanUpgrades` 目录里的 UpgradeId
  - `LingXuJie.TitanPartsKind.Reader`：`All()` 92 且严格升序、首 60001/0/55916、末 64079/3/64412、`FindByItemId` 60001/64062/64079
    命中、未知 12345/0 为 `nullptr`、`FindByUpgradeRootId` 55916/64362/64365 各 8 条、64368 4 条（64012..64015）、
    未知 12345 与 60001 为空
- 未改原型玩法数值、关卡、HUD、已接入十二张表的行为

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# TitanPartsKind : 92 rows, ItemId 60001..64079, kinds 0..3 (23/23/23/23 each), roots 20 (3x8 + 17x4), item hits 92/92
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92
```

```text
editor close  : recorded 19:57:14 (LXJ-619 class layout: new FLXJTitanPartsKindRow USTRUCT for DT_TitanPartsKind)
build         : bash Tools/build_all.sh --skip-level -> [19:57:31] Result: Succeeded / build exit code: 0
editor        : 首次重启进程在 19:57:40 启动崩溃（Application Error APPCRASH UnrealEditor.exe UnrealEditor-Core.dll 0xc0000005 偏移 0x654ce7；
                无新 Saved/Crashes 目录）；第二次 EditorGuard -Action restart -> MCP server is listening on 127.0.0.1:8000（19:58:30）
layout        : Tools/SetupLayout.ps1 -> layout applied；EditorGuard -Action check -> CHECK: healthy
import        : bash Tools/uepy.sh Tools/authoritative_tables.py
                AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanPartsKind rows=92
                （DT_LevelExp/DT_Item/DT_Monster/DT_MonsterInMap/DT_Skill/DT_PreLoad/DT_JobSkillList/DT_TitanRule/
                  DT_ItemRareOptionInfo/DT_SkillTree/DT_DealCashItem/DT_TitanUpgradeInfo 12 条亦 PASS，幂等）
tests         : bash Tools/run_tests.sh -> LingXuJie.TitanPartsKind.Table Success / LingXuJie.TitanPartsKind.Reader Success
                completed=49 failed=0 / ALL TESTS PASSED
```
