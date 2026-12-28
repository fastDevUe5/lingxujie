# 任务卡：LXJ-621（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`6b6e492`（LXJ-620 交接指针，工作提交 `5e47e16`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/itembreak.bin`（CMHFile base `20230131`，AES-256-ECB 零密钥，源 3950 B → 解码 3924 B，严格 UTF-8，204 行 × 5 个 tab 字段，无表头，无尾换行）解码冻结为
`Assets/Data/ItemBreak.csv` + `Assets/Data/item_break_schema.json`，导入官方 `UDataTable` 资产
`/Game/Data/DT_ItemBreak`（`FLXJItemBreakRow : FTableRowBase`，204 行，行名 = 十进制 `ItemId` / 源字段 0），
并提供只读 C++ 访问 `LXJItemBreaks::All()`（按 `ItemId` 升序）/ `FindByItemId(int32)` / `FindByTargetItemId(int32)`（返回所有匹配行）。

证据（`measured`，由 `Saved/AgentScratch/lxj621_probe.py`、`lxj621_candidates.py`、`lxj621_deep.py`、`lxj621_itembreak_detail.py`、`lxj621_itembreak_stats.py` 实测）：
源 sha256 `b248e78c1901d4c78ad7d1ef4332f54b5a8aafdbdbdf0412f9f8769a6dbaaf3f`，解码 sha256 `fb5bfa794a719c4335c4d608acf3dc33d7b161be15f260205667ab34d6867386`；
204 行全部 5 字段、无空行、全部字段为非负整数；字段 0 互异 204 个，40003..61865，204/204 命中 `ItemList.bin`；字段 1 恒为 1；字段 2 取值 18 种（2:17, 3:22, 4:121, 6:22, 8:2, 10:8, 其余各 1，min 2 max 500），字段 4 恒等于字段 2（204/204）；字段 3 互异 38 个，40001..51510，全部命中 `ItemList.bin`，且 38 个目标 id 中 30 个也作为字段 0 的行存在、8 个不是（40001,40002,50100,50200,50224,50464,50500,51510）；字段 0 ≠ 字段 3（204/204）；字段 0 与字段 3 交集 30；
语义形状（`hypothesis`，未证）：高阶物品分解为低阶物品 × 数量（例 50101 银线 → 50100 线绒×2；50510 1 亿金块 → 50503 1000 万钱袋×10；50472 武神徽章进阶石 → 50464 星空石×500；51518 高阶原石+8 → 51510 高阶原石×256；61865 龙灵珠进化石 → 50224 龙心石×10）。
`lunaref_utf8` 与 client 二进制扫描 `itembreak`/`ItemBreak` 0 命中（无消费方源码）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 662 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`SKILL_OPTION_*` 常量段、`load_skill_option_list`、`render_skill_option_list_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_skill_option_list_table` / `main`）
- `Source/LingXuJie/LXJSkillOptionTable.h`、`LXJSkillOptions.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJSkillOptionListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-620-skill-option-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/ItemBreak.csv`、`Assets/Data/item_break_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJItemBreakTable.h`、`Source/LingXuJie/LXJItemBreaks.h`、`Source/LingXuJie/LXJItemBreaks.cpp`
- `Source/LingXuJie/Private/Tests/LXJItemBreaksTests.cpp`
- `Docs/tasks/LXJ-621-item-break.md`、`Docs/reports/LXJ-621-item-break.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `itembreak.bin` 接进任何玩法、UI、HUD、数值或经济系统；不解释 `Kind` 字段与"分解/兑换"语义及方向；只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十四张表的行为。
- 不重烤 Shipping；不扩到其它表（`itemReinforceList.bin` / `UniqueItemMixList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJItemBreakRow`；重启限流 3 次/60 分钟：最近一次 close 20:10:22，窗口 21:10:22 后开——19:57:13 那次先出窗，窗口实际以 19:57:13 起算 20:57:13）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 204 行（>12），与前面各表一致走 `Tools/uepy.sh Tools/authoritative_tables.py`
  在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`ITEM_BREAK_*` 常量、`load_item_break(item_ids)`（严格 UTF-8、无尾换行、204 行 × 5 字段、
   全非负整数、ItemId 204 互异、Kind 恒 1、Amount 直方图与 2..500、TargetAmount == Amount、TargetItemId 38 互异、
   ItemId 与 TargetItemId 全部命中 ItemList、交集 30、8 个非行目标 id）、`render_item_break_csv()`、`render_item_break_schema()`，
   接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_break_table` / `main`；
   纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJItemBreakTable.h`（`FLXJItemBreakRow`：`ItemId`/`Kind`/`Amount`/`TargetItemId`/`TargetAmount`）、
   `LXJItemBreaks.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `ItemId` 升序 + `FindByItemId()` + `FindByTargetItemId()` 返回 `TArray<FLXJItemBreakDef>`）、
   `Private/Tests/LXJItemBreaksTests.cpp`（`LingXuJie.ItemBreak.Table` 204 行 + 锚点行逐字段 + 行名=ItemId + Kind 恒 1 + Amount/TargetAmount 一致 + TargetItemId 命中 DT_Item；
   `LingXuJie.ItemBreak.Reader` All() 204 + 排序首尾 + 两个查找函数命中/未命中/一对多）。
3. 等 20:57:13 窗口后 `py Tools/editor_restart.py --action close --reason "LXJ-621 class layout: new FLXJItemBreakRow USTRUCT for DT_ItemBreak"`
   → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
   → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`
   （导入 DT_ItemBreak 并核对前十四张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-621-item-break.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj621_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# ItemBreak : 204 rows, ItemId 40003..61865, Amount 2..500, targets 38 (40001..51510), item refs 408/408 (30 ids also rows)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemBreak rows=204
bash Tools/run_tests.sh
# completed=53 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`itembreak.bin` 解码逐字节可复现（源/解码 sha256 冻结）、204 行 × 5 字段逐行落 CSV/schema/DataTable/C++ 读取；
  行名 = `ItemId`；Kind 恒 1、Amount/TargetAmount 一致、双端 item id 全部命中 `DT_Item`（408 次引用 = 204 行 × 2 列）、
  TargetItemId 38 个不同且 30 个也是行 id 进 schema 台账。
- 盲区：**没有找到读取 `itembreak.bin` 的反编译源码/文档**——`lunaref_utf8` 与 client 可执行文件扫描 `itembreak`/`ItemBreak` 无命中；
  `Kind` 字段含义、"分解/兑换"的业务关系与方向、数量是否是消耗或产出只是 `not_interpreted`/`hypothesis`；
  未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj621_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj621_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交与指针提交见 `Docs/workflow/current.json` 的 `last_completed`；NEXT-SESSION 第 663 节。
- 验收：`py Tools/authoritative_tables.py --check` → `AUTHORITATIVE_TABLES: PASS … item_break_rows=204`；`bash Tools/uepy.sh Tools/authoritative_tables.py` → `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemBreak rows=204`（十五张全部 PASS）；`bash Tools/run_tests.sh` → `completed=53 failed=0 / ALL TESTS PASSED`（`LingXuJie.ItemBreak.Table`/`.Reader` 均 Success，`tests.log` 无 `Assertion failed`）。
- 偏差：首轮测试误以为 `TargetItemId 40002` 无来源行（实际 25 条），断言改用 `40003`（本表 ItemId 行、却不在 38 个 TargetItemId 中）后通过；已记入报告与教训。
- 风险/盲区：无消费方源码（`lunaref_utf8` 与 client 二进制 0 命中）；`Kind` 恒 1 含义、分解方向与 Amount 单位未证；未接入任何玩法/UI/经济；未重烤 Shipping、未跑 PIE（无视觉改动）。
