# LXJ-608 报告：物品权威表 ItemList → DT_Item（2026-12-28）

## 目标

把固定 CN2025 官方客户端 `client/Resource/ItemList.bin`（18075 行 × 61 列，GBK）经官方 `UDataTable` 接入游戏，并把 `LXJItems` 物品目录的显示名、装备类型、买入/卖出价与模型下标改由权威表驱动（原型的英文占位名与写死类型不再作为真源）。

## 改了什么

| 文件 | 变更 |
| --- | --- |
| `Tools/authoritative_tables.py` | 新增 ItemList 常量（`ITEM_SOURCE/ITEM_ROWS=18075/ITEM_SOURCE_COLUMNS=61/ITEM_CSV_COLUMNS/ITEM_MODEL_INDEX_MAX=854/ITEM_ID_MIN=8000/ITEM_ID_MAX=65334/ITEM_PRICE_RULE_HOLDS=15369/ITEM_PART_TYPE_HISTOGRAM/ITEM_FIELDS/ITEM_UNINTERPRETED_COLUMNS`）、`load_items()`（严格 GBK、逐列断言、跑出的直方图/价格关系必须等于实测常量）、`render_item_csv()`、`render_item_schema()`、`import_item_table()`；`render_manifest()` 增加 `items` 段；`build_outputs()/check_outputs()/status_line()/main()` 扩到五个输出（inventory、LevelExp.csv、Item.csv、item_schema.json、manifest）并在编辑器/命令let 内导入 `DT_LevelExp` + `DT_Item` |
| `Source/LingXuJie/LXJItemTable.h`（新） | `USTRUCT(BlueprintType) FLXJItemRow : public FTableRowBase`：`int32 ItemId`、`FString DisplayName`、`int32 Part3DType/ModelIndex/LegacyModelIndex/TypeCode`、`int64 BuyPrice/SellPrice` |
| `Source/LingXuJie/LXJItems.h/.cpp` | `FLXJItemDef` 增 `AuthoritativeId/BuyPrice/SellPrice/Part3DType/ModelIndex/bAuthoritative`；原型 seed 表把 4 件装备绑定权威 id（`iron_sword→11000`、`spirit_blade→11800`、`jade_armor→23000`、`cloud_robe→24000`），`spirit_stone` 无权威行保留原型名；`BuildCatalog()` 首次使用时 `LoadObject<UDataTable>("/Game/Data/DT_Item.DT_Item")`（`TWeakObjectPtr` 缓存），填显示名/类型（Part3DType 1=Weapon、2..9=Armor、其余 Material）/价格/Part3DType/ModelIndex；缺表/缺行只记 `UE_LOG(Error)` 并保留原型占位名；掉落表与加成数值未动 |
| `Source/LingXuJie/Private/Tests/LXJInventoryTests.cpp` | `LingXuJie.Items.Catalog` 增权威字段断言；新增 `LingXuJie.Items.ItemTable`：`/Game/Data/DT_Item` 18075 行 + 锚点行 8000/11000/11800/12050/23000/24000/36300 逐字段等于客户端原值 |
| `Assets/Data/Item.csv`、`Assets/Data/item_schema.json`（新） | 18075 行冻结 CSV；列语义/证据等级/直方图/价格关系/未解释列 |
| `Assets/Data/authoritative_manifest.json` | 增加 `items` 段（asset_path、csv/schema sha256、列名、行数、id 范围、provenance） |
| `Docs/AUTHORITATIVE-TABLES.md` | 增 Item 接入节、列语义与盲区、复现命令更新 |
| `Docs/tasks/LXJ-608-item-table.md`（新） | 任务卡 |

## 验证（2026-12-28 实测，全部通过）

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075

UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/authoritative_tables.py ...
# [LingXuJie] AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# [LingXuJie] AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# （首跑命令当时编辑器已关，故走官方 commandlet；下次编辑器内 `bash Tools/uepy.sh Tools/authoritative_tables.py` 等价）

bash Tools/build_all.sh --skip-level
# Result: Succeeded ; build exit code: 0 ; module 15:04:36 (after the source edit)

bash Tools/run_tests.sh
# completed=26 failed=0 ; ALL TESTS PASSED（含 Items.Catalog / Items.ItemTable Success）
```

流程合法性：类布局变化（新 USTRUCT `FLXJItemRow`）走合法关编辑器：`py Tools/editor_restart.py --action close --reason "LXJ-608 class layout: new FLXJItemRow USTRUCT for DT_Item needs a real link"` → `build_all.sh --skip-level` → 官方 `UnrealEditor-Cmd.exe -run=pythonscript` 导入表（编辑器仍关着，避免锁）→ `run_tests.sh`。截至写报告时编辑器未重开（`editor_restart.py` 1 小时 3 次限额被 LXJ-606/607 的两条 + 本次关闭占满，14:23:48 那条 15:23:48 过期后可重开）。

## 数据（客户端权威值，`measured`）

- `ItemList.bin`：version base `20230131`、AES 零密钥、解码 2,972,863 字节、严格 GBK、18075 行 × 61 列；源 sha256 `eafc0e88153510d1365bd4d95936a41d7af8fc470b855717cadede7e7d458534`，解码 sha256 `6bafa169963cbd9ed8aa272f37f69772fb310612b73b7148b9e9b7c1b1e87285`。
- 列语义（已验）：col0 id（8000..65334 唯一）、col1 名称（无空名，最长 24 字符，无逗号/引号；9212 行名称含 `|` 字面量）、col3 旧模型下标、col4 类型码、col5 买价（最大 2,000,000,000，故 int64）、col6 卖价、col30 Part3DType、col32 模型下标（0..854）。价格关系 `col6 == (col5 + 10) // 20` 成立 15369/18075；买价 0 有 4186 行、卖价 0 有 2380 行。
- Part3DType 直方图：0:5600、1:6773、2:1014、3:1014、4:580、6:580、7:580、8:498、9:580、10:841、50:1、70:1、150:3、5170:2、5199:2、7099:3、7199:2、9999:1。
- 锚点行（Part3DType/ModelIndex/LegacyModelIndex/TypeCode/BuyPrice/SellPrice）：8000 肉包 10/0/242/512/100/5；11000 桃木 1/0/0/2049/680/34；11800 玄铁 1/16/16/2049/761000/38050；12050 定秦 1/21/21/2049/1301000/65050；23000 轻罗衣 2/127/127/2055/590/30；24000 梨花袍 2/147/147/2055/404510/20226；36300 帝龙冠 0/679/2160/2056/480500/24025。
- 原型→权威映射（设计决定，非客户端语义）：`iron_sword→11000 桃木`（基础武器，680）、`spirit_blade→11800 玄铁`（高阶武器，761000）、`jade_armor→23000 轻罗衣`（基础衣，590）、`cloud_robe→24000 梨花袍`（高阶衣，404510）；`spirit_stone` 无对应行保留原型名。攻击/生命加成、掉落概率、灵石数量仍是原型值。

## 证据覆盖与盲区

- 覆盖：ItemList 容器解码 + GBK 文本 + 61 列逐行断言；CSV/schema/manifest 与源逐字节重算一致；`/Game/Data/DT_Item` 18075 行与 7 锚点行 8 字段逐值；`LXJItems` 目录的名称/类型/价格/模型下标来源（`LingXuJie.Items.Catalog`）；全量测试 26/26；全编通过。
- 盲区：① col13/14/15/33/34/46 等疑似属性/伤害列只是数值规律，未接入；② 原型加成、掉落概率与灵石数量仍是原型值；③ `Item.csv` 改 UTF-8 中文后，Canvas HUD（`GEngine->GetSmallFont()`）对中文显示名/装备槽名的字形显示未做 PIE 截图确认；④ 缺表/缺行时保留原型占位名（只记错误日志），测试不覆盖缺表分支；⑤ 未重烤 Shipping，未做启动器验证；⑥ `Content/Data/DT_Item.uasset` 5.18 MB 不入 git，由脚本重建。
