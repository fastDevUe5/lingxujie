# 任务卡：LXJ-619（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`f803270`（LXJ-618 交接指针，工作提交 `ba14ea8`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/TitanPartsKind.bin`（CMHFile base `20040308`，simple，源 1392 B → 解码 1378 B，严格 UTF-8，92 行 × 3 个 tab 字段）解码冻结为
`Assets/Data/TitanPartsKind.csv` + `Assets/Data/titan_parts_kind_schema.json`，导入官方 `UDataTable` 资产
`/Game/Data/DT_TitanPartsKind`（`FLXJTitanPartsKindRow : FTableRowBase`，92 行，行名 = 十进制 `ItemId` / 源第 1 列物品 id），
并提供只读 C++ 访问 `LXJTitanPartsKind::All()`（按 `ItemId` 升序）/ `FindByItemId(int32)` / `FindByUpgradeRootId(int32)`（返回该根下按 `ItemId` 升序的全部条目）。

证据（`measured`，由 `Saved/AgentScratch/lxj619_probe.py`、`lxj619_groups.py`、`lxj619_xref.py` 实测）：
源 sha256 `83f78427de529e5e040308790f22015d7ce6cf0d56700365a01ba779518439b6`，解码 sha256 `522ae79940eb28cae659c75013db2583ae8120b241d13710a17442c78e648757`；
92 行全部 3 字段、无空行、无尾换行；列 0（part item id）92 个互异、`60001..64079`、按升序出现、92/92 命中 `ItemList.bin`（前 12 个 60001..60012，后 80 个 64000..64079 连续）；
列 1（kind）取值 `0..3`，每个值恰 23 行；列 2（upgrade root id）20 个不同值 `55916..64412`，**集合 == `TitanUpgradeInfo.bin` 的 20 个链根**（`measured`，交叉证据），92/92 是 `TitanUpgradeInfo` 的 `UpgradeId`，列 2 命中 `ItemList.bin` 24/92 行（4 个不同 id）；
按列 2 分组 20 组：17 组各 4 行、3 组各 8 行（`55916`、`64362`、`64365`），每组内列 1 依次为 `0,1,2,3`（8 行组重复两遍）；
列 0 ∩ 列 2 = ∅；`lunaref_utf8` 与 client 可执行文件扫描 `TitanPartsKind`/`TitanParts`/`TitanUpgrade` 0 命中（无消费方源码）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 660 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`TITAN_UPGRADE_*` 常量段、`load_titan_upgrade_info`、`render_titan_upgrade_info_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_titan_upgrade_info_table` / `main`）
- `Source/LingXuJie/LXJTitanUpgradeTable.h`、`Source/LingXuJie/LXJTitanUpgrades.*`、`Source/LingXuJie/Private/Tests/LXJTitanUpgradeTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-618-titan-upgrade-info.md`
- `Saved/AgentScratch/lxj619_probe.txt`、`lxj619_groups.txt`、`lxj619_xref.txt`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TitanPartsKind.csv`、`Assets/Data/titan_parts_kind_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTitanPartsKindTable.h`、`Source/LingXuJie/LXJTitanPartsKind.h`、`Source/LingXuJie/LXJTitanPartsKind.cpp`
- `Source/LingXuJie/Private/Tests/LXJTitanPartsKindTests.cpp`
- `Docs/tasks/LXJ-619-titan-parts-kind.md`、`Docs/reports/LXJ-619-titan-parts-kind.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `TitanPartsKind.bin` 接进任何玩法、UI、HUD、数值或经济系统；不解释 `Kind`（0..3）的运行时含义、不解释 part item 与 upgrade root 的业务关系；
  只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十二张表的行为。
- 不重烤 Shipping；不扩到其它表（`SkillOptionList.bin` / `Jobskill.bin` / `SkillAreaList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJTitanPartsKindRow`；重启限流 3 次/60 分钟：最近三次 close 18:36:19 / 18:46:43 / 18:56:53，窗口 19:56:53 后开）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 92 行（>12），与前面各表一致走 `Tools/uepy.sh Tools/authoritative_tables.py`
  在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`TITAN_PARTS_KIND_*` 常量、`load_titan_parts_kind(item_names)`（严格 UTF-8、92 行 × 3 字段、
   ItemId 互异/升序/范围 60001..64079、kind 直方图 {0:23,1:23,2:23,3:23}、根集合 == TITAN_UPGRADE_ROOTS、分组 17×4 + 3×8
   （8 行组 = 55916/64362/64365）、组内 kind 模式 0,1,2,3、92/92 ItemId 命中 ItemList、92/92 根命中 TitanUpgradeInfo UpgradeId）、
   `render_titan_parts_kind_csv()`、`render_titan_parts_kind_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` /
   `check_outputs` / `import_titan_parts_kind_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJTitanPartsKindTable.h`（`FLXJTitanPartsKindRow`：`ItemId`/`Kind`/`UpgradeRootId`）、
   `LXJTitanPartsKind.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `ItemId` 升序 + `FindByItemId()` + `FindByUpgradeRootId()`）、
   `Private/Tests/LXJTitanPartsKindTests.cpp`（`LingXuJie.TitanPartsKind.Table` 92 行 + 锚点行逐字段 + 行名=ItemId + 4 个 kind 各 23 行 +
   20 个根 + 17×4/3×8 + 每个 UpgradeRootId 都在 DT_TitanUpgradeInfo + 每个 ItemId 都在 DT_Item；`LingXuJie.TitanPartsKind.Reader`
   All() 92 + 排序首尾 + 两个查找函数命中/未命中）。
3. 等 19:56:53 窗口后 `py Tools/editor_restart.py --action close --reason "LXJ-619 class layout: new FLXJTitanPartsKindRow USTRUCT for DT_TitanPartsKind"`
   → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
   → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`
   （导入 DT_TitanPartsKind 并核对前十二张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-619-titan-parts-kind.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj619_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TitanPartsKind : 92 rows, ItemId 60001..64079, kinds 0..3 (23/23/23/23 each), roots 20 (3x8 + 17x4), item hits 92/92
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanPartsKind rows=92
bash Tools/run_tests.sh
# completed=49 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`TitanPartsKind.bin` 解码逐字节可复现（源/解码 sha256 冻结）、92 行 × 3 字段逐行落 CSV/schema/DataTable/C++ 读取；
  行名 = `ItemId`；ItemId 互异/升序/范围、kind 直方图、根集合 == TitanUpgradeInfo 20 链根、17×4 + 3×8 分组、组内 kind 0,1,2,3、
  92/92 ItemId 命中 ItemList、92/92 根命中 TitanUpgradeInfo 进 schema 台账。
- 盲区：**没有找到读取 `TitanPartsKind.bin` 的反编译源码/文档**——`lunaref_utf8` 与 client 可执行文件扫描 `TitanPartsKind`/`TitanParts`/`TitanUpgrade` 无命中；
  `Kind`（0..3）的运行时含义（是否 4 种部位/武器类型）、part item 与 upgrade root 的关系、是否有业务被 Titan 系统消费只是 `not_interpreted`；
  未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj619_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj619_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：DT_TitanPartsKind（92 行 × 3 列，行名 = ItemId，Kind 0..3 各 23 行，20 根 == TitanUpgradeInfo 链根，17×4 + 3×8）+ LXJTitanPartsKind::All/FindByItemId/FindByUpgradeRootId + 2 条测试；工作提交与指针提交见 NEXT-SESSION 第 661 节，报告 `Docs/reports/LXJ-619-titan-parts-kind.md`。
- 验收：`--check` `TitanPartsKind : 92 rows, ItemId 60001..64079, kinds 0..3 (23/23/23/23 each), roots 20 (3x8 + 17x4), item hits 92/92` 且 `AUTHORITATIVE_TABLES: PASS … titan_parts_kind_rows=92`；`uepy.sh` 13 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含 `DT_TitanPartsKind rows=92`）；`run_tests.sh` `completed=49 failed=0 / ALL TESTS PASSED`；`PREFLIGHT: ready`。
- 偏差：首次 `EditorGuard -Action restart` 拉到 19:57:40 编辑器在 `UnrealEditor-Core.dll` 启动崩溃（APPCRASH 0xc0000005，偏移 0x654ce7，无新崩溃目录），第二次 restart 成功（MCP 19:58:30）；其余步骤一次通过。未接入玩法/未重烤 Shipping/未跑 PIE。
