# LXJ-664 — ItemList 属性列对齐与装备加成接 DT_Item

- 日期：2026-12-29
- 任务卡：`Docs/tasks/LXJ-664-itemlist-stats.md`
- 结论：按参考客户端 `LoadItemInfo` 的固定读取顺序给 CN2025 `ItemList.bin` 的 **9 列**命名（证据等级 `reader_order`，非 `measured`），写进权威管线 `Tools/authoritative_tables.py` → `Assets/Data/Item.csv` / `item_schema.json` / `authoritative_manifest.json` 与 UE 表 `/Game/Data/DT_Item`（`FLXJItemRow`）；`LXJItems` / `LXJInventoryComponent` 的武器、护甲加成改为读表值（攻击 = 近战上下限均值 / 24，生命上限 = `Life`，防御加成 = `PhyDef` 之和）。`run_tests.sh` → `completed=170 failed=0 / ALL TESTS PASSED`。

## 1. 参考证据

- 参考客户端读取顺序：`Saved/scratch/character_core_audit/ItemManager.cpp.utf8.txt:8233-8295`（`LoadItemInfo` 内逐个 `GetWord/GetDword/GetFloat`）；结构定义：`Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceManager.cpp:1861-1876`（`ITEM_INFO`）。
  - 顺序（0 基）：0 ItemIdx / 1 ItemName / 2 ItemTooltipIdx / 3 Image2DNum / 4 ItemKind / 5 BuyPrice / 6 SellPrice / 7 Rarity / 8 WeaponType / 9 GenGol / 10 MinChub / 11 CheRyuk / 12 SimMek / 13 Life / 14 Shield / 15 NaeRyuk / 16..20 AttrRegist 五元素(float) / 21 LimitJob / 22 LimitGender / 23 LimitLevel / 24 LimitGenGol / 25 LimitMinChub / 26 LimitCheRyuk / 27 LimitSimMek / 28 ItemGrade / 29 RangeType / 30 EquipKind / 31 Part3DType / 32 Part3DModelNum / 33 MeleeAttackMin / 34 MeleeAttackMax / 35 RangeAttackMin / 36 RangeAttackMax / 37 CriticalPercent / 38..42 AttrAttack 五元素(float) / 43 PhyDef / 44 Plus_MugongIdx …
- 参考提取器写入端（解析 luna-plus 自己的 binary 数据流，和 CN2025 tab 文本列号不一一对应）：`Saved/AgentScratch/lunaref_full/luna-plus-master/LunaGameDataExtracter/LunaGameDataExtracter/LunaGameDataExtracterDlg.cpp:1462-1466`（`info.PhysicAttack = file.GetInt(); info.PhysicDefense = file.GetInt();` 上下文）。
- 参考装备公式：`Saved/AgentScratch/lunaref_full/luna-plus-master/[Client]LUNA/CharacterCalcManager.cpp:1245-1247`（`stat.mPhysicAttack.mPlus += float(info.PhysicAttack); stat.mPhysicDefense.mPlus += float(info.PhysicDefense);`）。
- CN2025 反编译副本 `Saved/scratch/original_render_audit/GameResourceManager.cpp:1861-1876` 是 `GetMonsterStats`（不是 ItemList 属性消费方），所以**没有 CN2025 消费路径的第二条证据**；本次列语义只能标 `reader_order`。

## 2. 列对齐（9 列命名，其余 44 列 `not_interpreted`）

| 新列名 | CN2025 raw col | 参考读取字段 | 样本交叉（DT_Item 值） |
| --- | --- | --- | --- |
| `Life` | 13 | 13 Life | 8000 肉包 3000；23000 轻罗衣 72；24000 梨花袍 1656；36300 帝龙冠 114 |
| `Shield` | 14 | 14 Shield | 36300 帝龙冠 171 |
| `NaeRyuk` | 15 | 15 NaeRyuk | 36300 帝龙冠 342 |
| `MeleeAttackMin` | 33 | 33 MeleeAttackMin | 11000 桃木 14；11800 玄铁 137；12050 定秦 176；29100 丝绸护腕 7 |
| `MeleeAttackMax` | 34 | 34 MeleeAttackMax | 11000 16；11800 149；12050 190；29100 11 |
| `RangeAttackMin` | 35 | 35 RangeAttackMin | 22000 无相 130（Melee 0）；29100 7 |
| `RangeAttackMax` | 36 | 36 RangeAttackMax | 22000 158；29100 11 |
| `CriticalPercent` | 37 | 37 CriticalPercent | 全表 3162 行非零，最大 535 |
| `PhyDef` | 46 | 43 PhyDef（参考顺序值） | 23000 轻罗衣 10；24000 梨花袍 287；36300 帝龙冠 235 |

- 偏移说明：CN2025 在 col38..40 有 3 个整数列（参考读取器在同一位置是 `AttrAttack` 五元素 float），所以参考的元素攻击块对应 CN2025 col41..45、`PhyDef` 落在 col46。col38..40 三列未证，保持未解释。
- 本次命名只覆盖有交叉样本一致的 9 列。schema `aligned_columns` 统计（18075 行）：`Life` 非零 3574 / max 2500000；`Shield` 2466 / 56343；`NaeRyuk` 1677 / 5567；`MeleeAttackMin` 5035 / 3859；`MeleeAttackMax` 4814 / 5329；`RangeAttackMin` 3053 / 3563；`RangeAttackMax` 3432 / 4017；`CriticalPercent` 3162 / 535；`PhyDef` 3711 / 7614。
- `uninterpreted_columns`（44 列，不接玩法）：`2,7,8,9,10,11,12,16..29,31,38..45,47..60`。
- 旧列名（LXJ-608 冻结，不改）：`LegacyModelIndex`=col3、`TypeCode`=col4、`Part3DType`=col30、`ModelIndex`=col32。注意参考读取顺序把 3/4/31 叫 `Image2DNum`/`ItemKind`/`Part3DType`；本次不改旧名，列为未决问题留给后续证据。

## 3. 改动清单

- `Tools/authoritative_tables.py`：新增 `ITEM_ALIGNED_FIELDS`（9 项，带 `evidence: reader_order`、`column`、note）；`ITEM_CSV_COLUMNS` = 旧 9 列 + 9 个新列（不改旧列名/列序）；`ITEM_INTERPRETED_COLUMNS`/`ITEM_UNINTERPRETED_COLUMNS` 重算（17 解释 + 44 未解释 = 61）；`ITEM_READER_ALIGNMENT` 记录参考路径与偏移；`load_items()` 返回 `parts` 原始 61 token；`render_item_csv` 追加 9 列；`render_item_schema` 写 9 个字段、`aligned_columns`、`reader_alignment`、新 scope；manifest `items.note` 更新。
- 重新生成：`Assets/Data/Item.csv`（18075 行 × 18 列）、`Assets/Data/item_schema.json`、`Assets/Data/authoritative_manifest.json`。
- `Source/LingXuJie/LXJItemTable.h`：`FLXJItemRow` 新增 9 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly)` `int32`（类布局变化，关编辑器走 UBT，不用 Live Coding）。
- `Source/LingXuJie/LXJItems.h/.cpp`：`FLXJItemDef` 新增同 9 个字段；`inline constexpr float BaseWeaponAttack = 24.f;`；`BuildCatalog` 填表值并计算 `AttackPercent = avg(MeleeMin,MeleeMax)/24`（Melee 两列全 0 时退回 Range 均值，都 0 则 0）、`MaxHealth = Life`；种子里的 `AttackPercent/MaxHealth` 保留为缺表回退。
- `Source/LingXuJie/LXJInventoryComponent.h/.cpp`：新增 `float GetDefenseBonus() const`（两槽 `PhyDef` 之和；尚无减伤消费者，不向其他组件推送）；`GetAttackBonus/GetMaxHealthBonus` 继续对两槽求和（数值来源变为 `DT_Item` 派生字段）；`ApplyEquipmentStats` 不变。
- `Source/LingXuJie/Private/Tests/LXJInventoryTests.cpp`：`Catalog` 增加 0.625=15/24、143/24、14/16、Life/PhyDef 断言；`ItemTable` 扩展 9 个字段并对 9 个锚点（8000/11000/11800/12050/22000/23000/24000/29100/36300）逐字段；`Equip` 的生命上限期望 360→372（轻罗衣 Life 72）并增加防御断言；**新增** `LingXuJie.Inventory.AuthoritativeStats`（无装备基线 → 装 11000 桃木（攻击 15/24）→ 装 23000 轻罗衣（+72 生命、+10 防御）→ 换 11800 玄铁（143/24）→ 换 24000 梨花袍（+1656 生命、+287 防御）→ 逐槽卸下归零）。

## 4. 验证（实测输出）

| 命令 | 期望 / 实际 |
| --- | --- |
| `py Tools/authoritative_tables.py --check` | `AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... item_rows=18075 ...` |
| `bash Tools/uepy.sh Tools/authoritative_tables.py` | 全部 `AUTHORITATIVE_TABLE_IMPORT: PASS`，含 `table=/Game/Data/DT_Item rows=18075` |
| `bash Tools/build_all.sh --skip-level` | `Result: Succeeded`，`module: 20:21:28`，`2/2 skipped (--skip-level)` |
| `bash Tools/run_tests.sh` | `completed=170 failed=0 ... ALL TESTS PASSED`；`LingXuJie.Inventory.AuthoritativeStats`、`Inventory.Equip`、`Items.Catalog`、`Items.ItemTable` 均 `Result={Success}` |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)` |
| `py Tools/preflight.py` | `PREFLIGHT: ready`（kb status problems: 0） |
| `py Tools/audit_data.py` | `skill doc : matches FIXED_PAYLOAD_17` |
| `py Tools/harvest_skill.py --check` | `class register is up to date` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` |

- 编辑器使用：开工前编辑器未运行；用 `Tools\EditorGuard.ps1 -Action restart` 启动（MCP 8000 就绪）→ `Tools\SetupLayout.ps1` 布局 → `uepy.sh` 导入 → `py Tools/editor_restart.py --action close --reason "run_tests commandlet after DT_Item re-import (LXJ-664)"` 关闭（WM_CLOSE，pid 15392）→ 关编辑器跑 UBT/`run_tests`。收尾编辑器保持关闭（开工前状态一致），未留临时相机。
- 首轮 `run_tests.sh` 曾 `completed=170 failed=1`：`Items.ItemTable` 7 条失败全部是我给锚点行 22000/29100 猜的 `LegacyModelIndex/TypeCode/BuyPrice/SellPrice`（实际 22000: 889/2049/1181480/59074；29100: 216/2058/117140/5857）；按 CSV 实际值修正锚点后重跑 170/0。

## 5. 覆盖、盲区与风险

- 覆盖：参考读取顺序逐字段对照；9 列跨行样本交叉；权威 CSV/schema/DT_Item 重导入；C++ 装备加成、换装、卸下单元测试；编译、日志、preflight 门禁。
- 盲区：
  - `reader_order` 不是 `measured`：CN2025 客户端对 ItemList 属性的实际消费代码未找到/未验证；列名与方向依赖参考读取器顺序和样本语义。
  - 旧列名 `LegacyModelIndex/TypeCode/Part3DType` 与读取器顺序（Image2DNum/ItemKind/Part3DType@col31）存在命名不一致，本次未改（按卡只改名有证据的属性列）。
  - col38..40 三列整数（CN2025 多出的）与 44 列未解释列仍未证、不接玩法。
  - 未接战斗命中/闪避/暴击/伤害公式；`GetDefenseBonus()` 尚无减伤消费者；掉落概率、灵石掉落数量仍为原型值。
  - 未重烤 Shipping；实测 `py Tools/check_package_freshness.py` → `PACKAGE STALE: an input is 65.9 min newer than the cooked paks`（exit 1），需按 LXJ-663 流程重烤并真启动复验后才算启动器一致。
  - 未改技能/法术公式、未改 `DT_Monster`、未动 35 张 blocked 表。
