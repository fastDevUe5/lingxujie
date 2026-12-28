# 任务卡：LXJ-622（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`77caf740`（LXJ-621 交接指针，工作提交 `c043d426`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/itemReinforceList.bin`（CMHFile base `20150413`，AES-256-ECB 零密钥，源 926 B → 解码 905 B，严格 UTF-8，40 行 × 4 个 tab 字段，无表头，无尾换行，换行 CRLF）解码冻结为 `Assets/Data/ItemReinforceList.csv` + `Assets/Data/item_reinforce_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_ItemReinforceList`（`FLXJItemReinforceListRow : FTableRowBase`，40 行，行名 = 十进制 `ItemId` / 源字段 0），并提供只读 C++ 访问 `LXJItemReinforces::All()`（按 `ItemId` 升序）与 `FindByItemId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj622_probe.py` → `lxj622_probe.txt`、`lxj622_detail.py` → `lxj622_detail.txt` 实测）：
源 sha256 `7fb505cc174e0ae9fdb00b44493c989caa07713aabe7efe5d1e91603a862c724`，解码 sha256 `5f7aa39de4edc9f8ffeb1c9efca54867697c815a6b8f2a11b266baa477d366dd`；40 行全部 4 字段、无空行；字段 0 互异 40 个、50000..50069 但分两段（50000..50019、50050..50069；缺 50020..50049），40/40 命中 `ItemList.bin`（名如 50000 玄玉、50010 寒冰水晶、50050 高级玄玉、50069 高级钻石）；字段 1 为整数 1..20，每值恰 2 行，两段 20 行的序列相同（20,15,16,17,18,19,1,2,13,14,7,5,6,3,4,8,9,10,11,12），含义未证；字段 2 为十进制字面量、40/40 带 1 个尾空格，15 个不同值（0.30 … 1666.7 … 3333.3，1 位小数 28 行、2 位 12 行）；字段 3 为十进制字面量、39/40 带 1 个尾空格（仅末行 50069 无），15 个不同值（0.0030 … 16.67 … 33.33，1 位 4 行、2 位 14、3 位 12、4 位 10）。
关系证据（`measured`，未证明因果）：字段 1 相同的两行（低 id 50000+i 与高 id 50050+i，i=0..19）中，字段 2 恰为 2 倍的有 19/20 对、字段 3 恰为 2 倍的有 19/20 对，唯一例外 `50010 (1666.7, 16.67) → 50060 (3333.3, 33.33)`；字段 3 与字段 2/100 精确相等有 38/40 行，例外 `50010` (+0.003) 与 `50060` (-0.003)，两者都是把 16.667 / 33.333 四舍五入到 2 位小数。`lunaref_utf8` 与 client 二进制扫描 `itemReinforceList`/`itemReinforce` 0 命中；`Reinforce` 3 命中仅在 `cScriptManager.cpp` / `cWindowManager.cpp` / `cWindowManager.h`（UI 窗口名，非本表消费方）。**字段 1/2/3 的运行时含义、单位与任何公式都未证，只登记为 `not_interpreted`，不接任何玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 663 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`ITEM_BREAK_*` 常量段、`load_item_break`、`render_item_break_*`、`render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_break_table` / `main`）
- `Source/LingXuJie/LXJSkillOptionTable.h`、`LXJSkillOptions.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJSkillOptionListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-621-item-break.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/ItemReinforceList.csv`、`Assets/Data/item_reinforce_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJItemReinforceListTable.h`、`Source/LingXuJie/LXJItemReinforces.h`、`Source/LingXuJie/LXJItemReinforces.cpp`
- `Source/LingXuJie/Private/Tests/LXJItemReinforcesTests.cpp`
- `Docs/tasks/LXJ-622-item-reinforce-list.md`、`Docs/reports/LXJ-622-item-reinforce-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `itemReinforceList.bin` 接进任何玩法、UI、HUD、数值、经济或强化系统；不把字段 1（1..20）/字段 2/字段 3 解释成"强化等级/成功率/消耗"等语义，不把 2 倍与 ÷100 的关系写成公式；只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十五张表的行为。
- 不重烤 Shipping；不扩到其它表（`UniqueItemMixList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJItemReinforceListRow`；重启限流 3 次/60 分钟：最近 close 20:57:22、21:08:06，窗口未满，可直接关）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 40 行（>12），与前面各表一致走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`ITEM_REINFORCE_LIST_*` 常量、`load_item_reinforce_list(item_ids)`（严格 UTF-8、无尾换行、40 行 × 4 字段、字段 0 两段 id 序列、字段 1 序列与直方图、字段 2/3 字面量正则与尾空格计数、两段双倍关系 19/20 及例外、字段 3 与字段 2/100 关系 38/40 及例外、40/40 命中 ItemList）、`render_item_reinforce_list_csv()`、`render_item_reinforce_list_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_reinforce_list_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJItemReinforceListTable.h`（`FLXJItemReinforceListRow`：`ItemId`/`Code`/`Value1`/`Value2`）、`LXJItemReinforces.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `ItemId` 升序 + `FindByItemId()`）、`Private/Tests/LXJItemReinforcesTests.cpp`（`LingXuJie.ItemReinforceList.Table`：40 行 + 锚点行逐字段 + 行名=ItemId + 字段 1 直方图 + 字段 2/3 集合 + 全部 40 id 命中 `DT_Item`；`LingXuJie.ItemReinforceList.Reader`：`All()` 40 条 + 排序首尾 + 两个 `FindByItemId` 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-622 class layout: new FLXJItemReinforceListRow USTRUCT for DT_ItemReinforceList"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_ItemReinforceList` 并核对前十五张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-622-item-reinforce-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj622_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# ItemReinforceList : 40 rows, ItemId 50000..50069, Code 1..20, Value1 15 distinct, Value2 15 distinct, item refs 40/40
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemReinforceList rows=40
bash Tools/run_tests.sh
# completed=55 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`itemReinforceList.bin` 解码逐字节可复现（源/解码 sha256 冻结）、40 行 × 4 字段逐行落 CSV/schema/DataTable/C++ 读取；行名 = `ItemId`；字段 1 1..20 每值 2 次与两段序列一致；字段 2/3 字面量与尾空格计数；双倍关系 19/20 及例外、÷100 关系 38/40 及例外；40/40 id 命中 `DT_Item`。
- 盲区：**没有找到读取 `itemReinforceList.bin` 的反编译源码/文档**——`lunaref_utf8` 与 client 可执行文件扫描 `itemReinforceList`/`itemReinforce` 无命中（`Reinforce` 命中只是 UI 窗口名）；字段 1/2/3 的含义、单位与"强化"业务关系都只是 `not_interpreted`/`hypothesis`；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj622_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj622_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交与指针提交见 `Docs/workflow/current.json` 的 `last_completed`；NEXT-SESSION 第 664 节。
- 验收：`py Tools/authoritative_tables.py --check` → `ItemReinforceList : 40 rows, ItemId 50000..50069, Code 1..20, Value1 15 distinct, Value2 15 distinct, item refs 40/40` + `AUTHORITATIVE_TABLES: PASS … item_reinforce_list_rows=40`；`bash Tools/uepy.sh Tools/authoritative_tables.py` → `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemReinforceList rows=40`（十六张全部 PASS）；`bash Tools/run_tests.sh` → `completed=55 failed=0 / ALL TESTS PASSED`（`LingXuJie.ItemReinforceList.Table`/`.Reader` 均 Success，`tests.log` 无 `Assertion failed`）。
- 偏差：无返工（工具补丁、导入、测试均一次通过）。
- 风险/盲区：无消费方源码（`lunaref_utf8` 与 client 二进制 0 命中）；`Code`（1..20）与 `Value1`/`Value2` 的运行时含义、单位、双倍/÷100 关系未证（`not_interpreted`/`hypothesis`）；未接任何玩法/UI/经济；未重烤 Shipping、未跑 PIE（无视觉改动）。
