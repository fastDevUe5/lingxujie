# 任务卡：LXJ-608（data_tables）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`data_tables`；基线提交：`b12977d`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 新节与 `Docs/reports/LXJ-608-item-table.md`。

## 唯一目标

把固定 CN2025 客户端权威物品表 `client/Resource/ItemList.bin`（18075 行 × 61 列，GBK）接入游戏：`Tools/authoritative_tables.py` 从解码结果生成 `Assets/Data/Item.csv`、`Assets/Data/item_schema.json` 并追加到 `Assets/Data/authoritative_manifest.json`，经官方 `UDataTable` 导入 `/Game/Data/DT_Item`（`FLXJItemRow : public FTableRowBase`）；`LXJItems` 物品目录的显示名、装备类型、买入/卖出价、模型下标与 Part3DType 改由该权威表驱动，原型硬编码的英文名与类型不再作为真源（缺表时只记错误并保留原型占位名，不造数值）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 649 节、`Docs/AUTHORITATIVE-TABLES.md`
- `Tools/authoritative_tables.py`（LXJ-607 既有管线）、`Source/LingXuJie/LXJLevelExpTable.h`、`LXJProgressComponent.cpp`（UDataTable 先例）
- `Source/LingXuJie/LXJItems.h` / `.cpp`、`Source/LingXuJie/Private/Tests/LXJInventoryTests.cpp`
- `Tools/build_charmake_table.py`（CSV → UDataTable 先例）

## 允许修改

- `Tools/authoritative_tables.py`（扩展 ItemList；不改既有 LevelExp 行为与期望输出）
- 新增 `Source/LingXuJie/LXJItemTable.h`；`Source/LingXuJie/LXJItems.h` / `.cpp`；`Source/LingXuJie/Private/Tests/LXJInventoryTests.cpp`
- 新增 `Assets/Data/Item.csv`、`Assets/Data/item_schema.json`；更新 `Assets/Data/authoritative_manifest.json`
- 更新 `Docs/AUTHORITATIVE-TABLES.md`；新增 `Docs/reports/LXJ-608-item-table.md`、本卡
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不篡改权威表数值（名称/类型/价格/模型下标一律客户端原值）；不把推断的列（col33/col34 等）当已验证语义接入玩法。
- 不删掉原型 `spirit_stone`（客户端 ItemList 无对应行，资料表如实登记为原型项）；不为它编造权威 id。
- 不改研究区文件；不改 `LevelCap`、不改攻击/生命加成与掉落概率等原型玩法数值；不改编辑器/内容浏览器布局。
- 缺表/缺行时不崩溃、不造数值：只记错误日志并保留原型占位显示名。

## 执行步骤

1. `Docs/workflow/current.json` 置 `in_progress` + 本卡指针；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. `Tools/authoritative_tables.py` 新增常量与 `load_items()`：解码 `Resource/ItemList.bin`（base 20230131，AES 零键），严格 GBK 解码，断言 18075 行 × 61 列、id 唯一、名称非空、模型下标 0..854；抽取列 `ItemId=col0, DisplayName=col1, LegacyModelIndex=col3, TypeCode=col4, BuyPrice=col5, SellPrice=col6, Part3DType=col30, ModelIndex=col32`。
3. 写 `Assets/Data/Item.csv`（表头 `Name,ItemId,DisplayName,Part3DType,ModelIndex,LegacyModelIndex,TypeCode,BuyPrice,SellPrice`，行名=id 十进制）；`Assets/Data/item_schema.json` 记录列映射、证据等级与价格关系统计；manifest 增加 `items` 段；`--check` 重算比对五个输出；编辑器内模式导入 `/Game/Data/DT_Item` 并打印 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075`。
4. 新增 `LXJItemTable.h`（`FLXJItemRow : public FTableRowBase`：`int32 ItemId`、`FString DisplayName`、`int32 Part3DType`、`int32 ModelIndex`、`int32 LegacyModelIndex`、`int32 TypeCode`、`int64 BuyPrice`、`int64 SellPrice`）；`LXJItems` 目录读表填充：`iron_sword→11000 桃木`、`spirit_blade→11800 玄铁`、`jade_armor→23000 轻罗衣`、`cloud_robe→24000 梨花袍`，显示名/类型（Part3DType 1=Weapon，2..9=Armor，其余 Material）/价格/Part3DType/ModelIndex 来自 `DT_Item`；`spirit_stone` 无权威行保留原型名。
5. 更新 `LXJInventoryTests.cpp`：新增 `LingXuJie.Items.ItemTable` 断言 `/Game/Data/DT_Item` 共 18075 行，锚点行（11000/11800/23000/24000/12050/36300/8000）字段逐值等于客户端；`LingXuJie.Items.Catalog` 断言原型目录的显示名/类型/价格来自该表。
6. 合法关闭编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-608 class layout: new FLXJItemRow USTRUCT for DT_Item"`）→ `bash Tools/build_all.sh --skip-level` → `bash Tools/run_tests.sh` → `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` + `SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 两次导入 → `py Tools/authoritative_tables.py --check`。
7. 写报告/NEXT-SESSION 新节；`log_scan.sh`、`preflight.py`、`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`；工作提交；卡改 `done` 后 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json` 提交指针。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075

bash Tools/run_tests.sh
# completed=26 failed=0 / ALL TESTS PASSED

py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：ItemList 容器解码字节级一致；18075 行逐列解析；CSV/资产与该表 8 个已证列逐值一致；`LXJItems` 目录名/类型/价格来源可测；缺表时回退只保留原型占位名（测试不要求缺表行为）。
- 盲区：col13/14/15/33/34/46 等疑似属性/伤害列只是数据规律（未证语义，不接入玩法）；原型攻击/生命加成、掉落概率与 `spirit_stone` 仍是原型值；未做 Shipping 打包验证；未验证 Canvas HUD 中文显示（显示名已改为客户端中文名，若字形缺失属已知风险，需 PIE 截图确认）。

## 止损

同一问题两轮没有新证据就停；不猜列语义、不猜密钥；不改原型玩法数值；不删测试掩盖失败；表缺失不造数值。编译/测试若需关编辑器只走 `editor_restart.py` 并写理由（1 小时 ≤3 次）。

## 交接

- 工作提交完成后：写 `Docs/NEXT-SESSION.md` 新节 → 本卡结果（≤5 行）→ 卡状态改 `done` → `py Tools/handoff.py --spec <spec>` 写指针并提交。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（skill doc `matches`）、`py Tools/harvest_skill.py --check`（`up to date`）。

## 结果（≤5 行）

- 接入 `ItemList.bin`（18075×61，GBK）→ `Assets/Data/Item.csv`、`item_schema.json`、manifest `items` 段；`/Game/Data/DT_Item` 18075 行导入 PASS（`--check` → `item_rows=18075`）。
- `FLXJItemRow` + `LXJItems` 读表：iron_sword→11000 桃木、spirit_blade→11800 玄铁、jade_armor→23000 轻罗衣、cloud_robe→24000 梨花袍；spirit_stone 保留原型名；缺表报错保留占位名。
- 验证：`build_all.sh --skip-level` Succeeded；`run_tests.sh` completed=26 failed=0（Items.ItemTable / Items.Catalog Success）；`authoritative_tables.py --check` PASS。
- 完整证据与盲区见 `Docs/reports/LXJ-608-item-table.md`、NEXT-SESSION 第 650 节。
