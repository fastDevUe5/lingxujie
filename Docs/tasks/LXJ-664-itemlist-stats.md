# 任务卡：LXJ-664（gameplay_integration）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`gameplay_integration`；基线提交：`d5efd237`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

用参考客户端源码证据对齐 `DT_Item`（ItemList）里尚未解释的属性列（疑似列为 13/14/15/33/34/46，对应 `PhysicAttack`/`PhysicDefense` 等），把其中**有证据**的列命名进权威管线的 ItemList schema/CSV 与 `LXJItemTable`；并按参考 `CharacterCalcManager` 的装备公式，把原型武器/护甲槽的攻击/防御加成改为读取 `DT_Item` 的权威值（而非原型常量），新增 C++ 测试覆盖「装备/卸下 → 攻击/防御加成随表变化」。

## 先读

- `Docs/workflow/current.json`（status=ready）
- `Docs/NEXT-SESSION.md` 最新一节（第 705 节 LXJ-663）
- `Docs/reports/LXJ-663-shipping-refresh.md`
- 研究区 `C:\Users\tk\Desktop\moxiang-study\AGENTS.md`
- 参考源码（CP949，读用 `[Text.Encoding]::GetEncoding(949)`）：
  - `Saved/AgentScratch/lunaref_full/luna-plus-master/LunaGameDataExtracter/LunaGameDataExtracter/LunaGameDataExtracterDlg.cpp:1462-1466`（`info.PhysicAttack = file.GetInt(); info.PhysicDefense = file.GetInt();` 的上下文）
  - `Saved/AgentScratch/lunaref_full/luna-plus-master/[Client]LUNA/CharacterCalcManager.cpp:1245-1247`（`stat.mPhysicAttack.mPlus += float(info.PhysicAttack); stat.mPhysicDefense.mPlus += float(info.PhysicDefense);`）
  - `Saved/AgentScratch/lunaref_full/luna-plus-master/[Server]Map/CharacterCalcManager.cpp:398-489`（玩家攻击/防御合成）
  - `Saved/AgentScratch/lunaref_full/luna-plus-master/[Server]Map/AttackManager.cpp:323-416`（命中/闪避/伤害公式，供后续卡参考）
  - `Saved/scratch/original_render_audit/GameResourceManager.cpp:1861-1876`（CN2025 `GetMonsterStats`）
- 工程：`Source/LingXuJie/LXJItemTable.h`、`LXJItems.h`、`LXJInventoryComponent.h/.cpp`、`LXJHealthComponent.h/.cpp`、`LXJCombatComponent.h/.cpp`、`Private/Tests/LXJItemTableTests.cpp`（如有）、`LXJInventoryTests.cpp`；`Tools/authoritative_tables.py` 的 ItemList 段（常量、`load_item_list`、`render_item_list_csv/schema`）。

## 允许修改

- `Tools/authoritative_tables.py`（仅 ItemList 的列名/注释/文档字段，如需）
- `Assets/Data/Item.csv`、`Assets/Data/item_schema.json`（及 manifest 由 `--check`/重建生成）
- `Source/LingXuJie/LXJItemTable.h`、`LXJItems.h/.cpp`、`LXJInventoryComponent.h/.cpp`、`LXJCharacter.cpp`（如需）、`Source/LingXuJie/Private/Tests/` 下相关测试
- `Docs/tasks/LXJ-664-itemlist-stats.md`、`Docs/reports/LXJ-664-itemlist-stats.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不改 `DT_Monster` 数值与怪物公式（留后续卡）；不接技能/法术公式。
- 不猜列语义：证据不足的列继续写 `not_interpreted` 并在报告里列出未验列。
- 不把 35 张 `15042016` blocked 表改成猜测密钥。
- 不改打包产物流程以外的工具；不扩大任务；同一问题两轮没有新证据就停。
- 关编辑器只能走 `py Tools/editor_restart.py --action close --reason "..."`，先 `py Tools/editor_restart.py --status`（60 分钟限流 3 次）。改 C++ 先 `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（类布局变化时关编辑器走 `bash Tools/build_all.sh --skip-level`）。不 **Stop-Process** 编辑器。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 读 `Tools/authoritative_tables.py` 的 ItemList 列名与 `LXJItemTable.h`。
2. 证据对齐：读参考 `LunaGameDataExtracterDlg.cpp` / `[CC]Header/GameResourceManager.cpp` 的 ItemList 读取顺序与结构体，逐列核对 CN2025 `ItemList.bin` 61 列，确定哪些列对应 `PhysicAttack`/`PhysicDefense` 等，写进报告（列号 + 参考文件:行 + 样本值对照）。
3. 如有改名：改 `Tools/authoritative_tables.py` → `py Tools/authoritative_tables.py --check` / 重建产物 → 编辑器中 `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 → `bash Tools/run_tests.sh`。
4. 行为接入：在 `LXJInventoryComponent` 的装备加成（`GetAttackBonus/GetMaxHealthBonus` 等）按参考公式改为读 `DT_Item` 的权威字段；保留无权威字段时的回退并注释来源。更新/新增测试（装备、卸下、换装三条以上断言）。
5. 编译：改 C++ 先用 `live_compile.ps1`，若需重启或导入 DT 才关编辑器（记录 `editor_restart --status`）；跑 `bash Tools/run_tests.sh`、`bash Tools/log_scan.sh`、`py Tools/preflight.py`。
6. 收尾：写报告 + `Docs/NEXT-SESSION.md` 新节（先写正文再 handoff）、卡改 `done`、`Saved/AgentScratch/lxj664_handoff.json` → `py Tools/handoff.py --spec ...`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready（开工前）/收尾时也 ready

py Tools/authoritative_tables.py --check
# 期望：ItemList 段 PASS，且最后一行是 PASS/ok（若未改表则跳过此步并在报告说明）

"C:/Program Files/Git/bin/bash.exe" Tools/run_tests.sh
# 期望：ALL TESTS PASSED，failed=0（当前基线 169 条，新增测试后 completed 相应增加）

"C:/Program Files/Git/bin/bash.exe" Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
```

## 覆盖范围与盲区

- 覆盖：ItemList 列名与参考客户端读取顺序的证据对照；装备加成读 DT_Item 的单元测试；编译与日志门禁。
- 盲区：⚠️ 参考客户端（luna-plus）与 CN2025 的 ItemList 字段序可能不同，必须用样本值交叉核对；未验证的列标 `not_interpreted`；不覆盖战斗命中/伤害公式（后续卡）；不覆盖打包版（改动后需按 `check_package_freshness.py` 决定是否重烤）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后写 `Docs/reports/LXJ-664-itemlist-stats.md`、`Saved/AgentScratch/lxj664_handoff.json`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj664_handoff.json`；卡改 `done`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 完成：9 列按参考 `LoadItemInfo` 顺序命名为 `Life/Shield/NaeRyuk/MeleeAttackMin/MeleeAttackMax/RangeAttackMin/RangeAttackMax/CriticalPercent/PhyDef`（证据 `reader_order`，44 列仍 `not_interpreted`），写入 `authoritative_tables.py` → Item.csv/item_schema.json/DT_Item 与 `LXJItemRow`；`LXJItems`/`LXJInventoryComponent` 的攻击（近战均值/24）、生命（Life）、防御加成（PhyDef）改读表值。
- 验收：`authoritative_tables.py --check` PASS（item_rows=18075）；`uepy.sh authoritative_tables.py` 导入 PASS（DT_Item rows=18075）；`build_all.sh --skip-level` Succeeded；`run_tests.sh` `completed=170 failed=0 / ALL TESTS PASSED`（新增 `LingXuJie.Inventory.AuthoritativeStats`）；`log_scan.sh` RESULT: 0；`preflight.py` ready；`audit_data.py` matches FIXED_PAYLOAD_17；`audit_tooling.sh` RESULT: clean。
- 偏差/风险：证据等级是 `reader_order` 不是 `measured`（CN2025 消费路径未验证）；旧列名 col3/col4/col30 不改；未接战斗命中/伤害公式；Shipping 未重烤，`check_package_freshness.py` → `PACKAGE STALE`（input 65.9 min newer）。
- 完整证据：`Docs/reports/LXJ-664-itemlist-stats.md`、`Docs/NEXT-SESSION.md` 第 706 节（handoff 写入）。
