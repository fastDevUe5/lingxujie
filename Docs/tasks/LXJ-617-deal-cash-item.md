# 任务卡：LXJ-617（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`5b2a376`（LXJ-616 交接指针，工作提交 `572cab4`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/DealCashItem_N.bin`（CMHFile base `20230131`，`aes-256-ecb-zero-key`，
源 25342 B → 解码 25320 B，GBK，402 行：1 行注释表头 + 11 个 `#TAB`/`#CASHITEM`/`#TAB_END` 区块）解码冻结为
`Assets/Data/DealCashItem.csv` + `Assets/Data/deal_cash_item_schema.json`，导入官方 `UDataTable` 资产
`/Game/Data/DT_DealCashItem`（`FLXJDealCashItemRow : FTableRowBase`，368 行，行名 = 十进制 `CashID`），
并提供只读 C++ 访问 `LXJDealCashItems::All()`（按 TabIndex, Pos 升序）/ `FindByCashId(int32)`。

证据：文件自带注释表头 `//TAB(0~11)\tCashID\tpos(0~149)\tItemIdx\tCount\tName(Line1)\tName(Line2)\tCashPrice\tCouponPrice\tOriginalPrice\tBuyRight\tLimitKind\tLimitCount`
逐列自述（`measured` 字面）；11 个 tab（0..10）共 368 条 `#CASHITEM`、每条 13 字段、每 tab 内 `pos` 唯一、`pos` 0..84；
`ItemIdx` 368/368 命中 `ItemList.bin`（315 个不同）；`CashID` 368 个唯一，首位 `1` ↔ `CashPrice>0`（290 行），
首位 `2` ↔ `CouponPrice>0`（78 行），二者恰好一个非零；`OriginalPrice`/`BuyRight` 全 0；`LimitKind==0` ⇔ `LimitCount==0`
（350 对 0 / 18 对非零；文本自证 `1`=每日、`3`=每月、`9`=每个账号）；`NameLine1` 与 ItemList 名相等 65 行、
`NameLine1+NameLine2` 与 ItemList 名相等 292 行、其余 11 行为 `Name(Line2)` 追加数量/限购文案；
`Name(Line2)` 取值 `NONE` 39 行。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 658 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`SKILL_TREE_*` 段、`load_skill_tree`、`render_skill_tree_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_skill_tree_table` / `main`）
- `Source/LingXuJie/LXJSkillTreeTable.h`、`Source/LingXuJie/LXJSkillTree.*`、`Source/LingXuJie/Private/Tests/LXJSkillTreeTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-616-skill-tree.md`
- `Saved/AgentScratch/lxj617_probe.txt`、`lxj617_deep.txt`、`lxj617_deep2.txt`、`lxj617_anchors.txt`（本轮候选调研与结构断言）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/DealCashItem.csv`、`Assets/Data/deal_cash_item_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJDealCashItemTable.h`、`Source/LingXuJie/LXJDealCashItems.h`、`Source/LingXuJie/LXJDealCashItems.cpp`
- `Source/LingXuJie/Private/Tests/LXJDealCashItemTests.cpp`
- `Docs/tasks/LXJ-617-deal-cash-item.md`、`Docs/reports/LXJ-617-deal-cash-item.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `DealCashItem_N.bin` 接进任何玩法、商城 UI、HUD、数值或经济系统；不解释 `pos`/`BuyRight`/`LimitKind` 的运行时语义
  （只在 schema 的 `inferred`/`not_interpreted` 台账里记文字证据）；不把 `TabName` 的 `*...*`/`|` 当作格式指令。
- 不改原型玩法数值、HUD、关卡、owner 存档与已接入十张表的行为。
- 不重烤 Shipping；不扩到其它表（`SkillOptionList.bin` / `Jobskill.bin` / `TitanPartsKind.bin` / `TitanUpgradeInfo.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJDealCashItemRow`；重启窗口 19:36:19 之后才到期）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 368 行（>12），与前十张一致走 `Tools/uepy.sh Tools/authoritative_tables.py`
  在编辑器内导入函数（幂等）执行，且 `_fill_table` 保存单个表资产。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`DEAL_CASH_*` 常量、`load_deal_cash_item(item_names)`（严格 GBK、402 行结构校验、
   表头逐 token 比对、11 区块结构、368 条 × 13 字段、`CashID` 唯一、`pos` ≤ 149 且每 tab 内唯一、`Count`/价格/限购直方图、
   `ItemIdx` 全部命中 ItemList、`CashID` 首位与价格列关系、`NameLine1`/`NameLine1+NameLine2` 命中统计）、
   `render_deal_cash_item_csv()`、`render_deal_cash_item_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` /
   `check_outputs` / `import_deal_cash_item_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJDealCashItemTable.h`（`FLXJDealCashItemRow`：`CashId`/`TabIndex`/`TabName`/`Pos`/`ItemIdx`/`Count`/`NameLine1`/
   `NameLine2`/`CashPrice`/`CouponPrice`/`OriginalPrice`/`BuyRight`/`LimitKind`/`LimitCount`）、
   `LXJDealCashItems.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 TabIndex,Pos 升序 + `FindByCashId()`）、
   `Private/Tests/LXJDealCashItemTests.cpp`（`LingXuJie.DealCashItem.Table` 368 行 + 锚点行逐字段 + 行名=CashId + 11 tab 结构；
   `LingXuJie.DealCashItem.Reader` All() 368 + 排序首尾 + `FindByCashId` 命中/未命中 + ItemIdx 全部命中 DT_Item）。
3. 等 19:36:19 窗口后 `py Tools/editor_restart.py --action close --reason "LXJ-617 class layout: new FLXJDealCashItemRow USTRUCT for DT_DealCashItem"`
   → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
   → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`
   （导入 DT_DealCashItem 并核对前十张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-617-deal-cash-item.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj617_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# DealCashItem : 368 rows, CashID 150461010..261139001, tabs 11, ItemIdx refs 368/368 (distinct 315)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_DealCashItem rows=368
bash Tools/run_tests.sh
# completed=45 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`DealCashItem_N.bin` 解码逐字节可复现（源/解码 sha256 冻结）、368 行逐行落 CSV/schema/DataTable/C++ 读取；
  行名 = `CashID`；注释表头 13 个 token 与数据列逐 token 断言；11 个 tab 区块结构、`#TAB_END` 数量、tab 索引 0..10 与名称、
  每 tab 行数与 `pos` 范围；`ItemIdx` 全量命中 `ItemList.bin`；价格/限购/数量直方图与 `CashID` 首位关系进 schema 台账。
- 盲区：**没有找到读取 `DealCashItem_N.bin` 的反编译源码/文档**——`lunaref_utf8` 与 `client` 二进制扫描
  `DealCashItem`/`CASHITEM`/`CashID` 无命中（只有 `TopListItemIdx` 这类无关词）。注释表头给出列名，但 `pos`（0..84，
  与表头 `pos(0~149)` 上限不一致，存在空位）的布局语义、`BuyRight`（全 0）、`LimitKind`/`LimitCount` 的运行时行为、
  `*最高优惠*`/`*限时特卖*` 星号含义、`Name(Line1)`/`Name(Line2)` 如何拼接显示都只是 `inferred`/`not_interpreted`；
  未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj617_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj617_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：DT_DealCashItem（368 行 × 14 列，行名 = CashId）+ LXJDealCashItems::All/FindByCashId/FindByTabAndPos + 2 条测试；工作提交与指针提交见 NEXT-SESSION 第 659 节。
- 验收：`--check` PASS（`deal_cash_item_rows=368`）；`uepy` 十一张表全 PASS（`DT_DealCashItem rows=368`）；`run_tests.sh` completed=45 failed=0；`build_all.sh --skip-level` Succeeded。
- 偏差：`#TAB_END` 在区块间带 12 个空尾字段（13 字段），最后一行为裸标签，loader 两种形态都接受后通过。
- 风险：无消费方源码，`pos`/`BuyRight`/`LimitKind`/`LimitCount`/星号语义未证、未接玩法；未重烤 Shipping、未跑 PIE。
- 证据：`Docs/reports/LXJ-617-deal-cash-item.md`；交接见 `Docs/NEXT-SESSION.md` 第 659 节。
