# 任务卡：LXJ-618（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`0b1907c`（LXJ-617 交接指针，工作提交 `1727c61`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/TitanUpgradeInfo.bin`（CMHFile base `20040308`，simple，源 2319 B → 解码 2305 B，严格 UTF-8，55 行 × 12 个 tab 字段）解码冻结为
`Assets/Data/TitanUpgradeInfo.csv` + `Assets/Data/titan_upgrade_info_schema.json`，导入官方 `UDataTable` 资产
`/Game/Data/DT_TitanUpgradeInfo`（`FLXJTitanUpgradeRow : FTableRowBase`，55 行，行名 = 十进制 `UpgradeId` / 源物品 id），
并提供只读 C++ 访问 `LXJTitanUpgrades::All()`（按 `UpgradeId` 升序）/ `FindByUpgradeId(int32)` / `FindByNextItemId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj618_titan_upgrade_probe.py`、`lxj618_probe4.py` 实测）：
源 sha256 `9a03c29f6471b400130130f8be6833224c44456e10eb184134e17b59a8f661a2`，解码 sha256 `a05fed0a6d29498b491af1cb12a34627848d6597313ca2d18d94d49b013e1832`；
55 行全部 12 字段；列 0（src id）55 个互异，`55916..64413`；列 1（next id）35 个非零（全部也是列 0 的值、无多前驱）/ 20 个 0；
列 2（cost）35 个非零 ∈ `{50000,100000,…,350000}`（每个值恰 5 行）、20 个 0；列 3（material count）35 行恒 4、20 行 0；
列 4..11 为 4 组 `(materialId, qty)`：非终止行 4 个材料全非空、终止行 8 个字段全空；qty 每行 4 个相等 ∈ 1..7（每个值 5 行）；
材料 8 个 id（`64220..64227`）8/8 命中 `ItemList.bin`；材料集合两类：`{64220,64221,64222,64223}`（7 行）与 `{64224,64225,64226,64227}`（28 行）；
链：20 个根（无前驱）= `55916,64362,64365,64368,64370,64373,64376,64379,64381,64384,64387,64390,64392,64395,64398,64401,64403,64406,64409,64412`，链长 3 的 15 条 + 链长 2 的 5 条，覆盖全部 55 个节点；
**20 个根集合 == `TitanPartsKind.bin` 第 3 列（20 个不同值）集合**（`measured`，交叉证据）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 659 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`DEAL_CASH_*` 常量段、`load_deal_cash_item`、`render_deal_cash_item_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_deal_cash_item_table` / `main`）
- `Source/LingXuJie/LXJTitanRuleTable.h`、`Source/LingXuJie/LXJTitanRule.*`、`Source/LingXuJie/Private/Tests/LXJTitanRuleTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-617-deal-cash-item.md`
- `Saved/AgentScratch/lxj618_probe.txt`、`lxj618_probe2.txt`、`lxj618_titan_upgrade_probe.txt`、`lxj618_probe4.txt`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TitanUpgradeInfo.csv`、`Assets/Data/titan_upgrade_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTitanUpgradeTable.h`、`Source/LingXuJie/LXJTitanUpgrades.h`、`Source/LingXuJie/LXJTitanUpgrades.cpp`
- `Source/LingXuJie/Private/Tests/LXJTitanUpgradeTests.cpp`
- `Docs/tasks/LXJ-618-titan-upgrade-info.md`、`Docs/reports/LXJ-618-titan-upgrade-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `TitanUpgradeInfo.bin` 接进任何玩法、UI、HUD、数值或经济系统；不解释 cost 单位、材料含义、`NextItemId` 的运行时方向
  （升级还是别的）；只在 schema 的 `inferred`/`not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十一张表的行为。
- 不重烤 Shipping；不扩到其它表（`TitanPartsKind.bin` / `SkillOptionList.bin` / `Jobskill.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJTitanUpgradeRow`；重启限流 3 次/60 分钟：上次 close 18:46:43，窗口 19:46:43 后开）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 55 行（>12），与前面各表一致走 `Tools/uepy.sh Tools/authoritative_tables.py`
  在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`TITAN_UPGRADE_*` 常量、`load_titan_upgrade_info(item_names)`（严格 UTF-8、55 行 × 12 字段、
   src 互异与范围、next 必在 src 且无多前驱、cost/qty 值域与直方图、count 列 4/0、空字段规则、材料集合两类、8 个材料 8/8 命中 ItemList、
   链（20 根、长度 15×3+5×2、全覆盖）、根集合 == TitanPartsKind 第 3 列集合）、`render_titan_upgrade_info_csv()`、`render_titan_upgrade_info_schema()`，
   接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_titan_upgrade_info_table` / `main`；
   纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJTitanUpgradeTable.h`（`FLXJTitanUpgradeRow`：`UpgradeId`/`NextItemId`/`UpgradeCost`/`MaterialCount`/`Material1Id`/`Material1Qty`/`Material2Id`/`Material2Qty`/`Material3Id`/`Material3Qty`/`Material4Id`/`Material4Qty`）、
   `LXJTitanUpgrades.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `UpgradeId` 升序 + `FindByUpgradeId()` + `FindByNextItemId()`）、
   `Private/Tests/LXJTitanUpgradeTests.cpp`（`LingXuJie.TitanUpgrade.Table` 55 行 + 锚点行逐字段 + 行名=UpgradeId + 链/材料/费用/数量结构计数；
   `LingXuJie.TitanUpgrade.Reader` All() 55 + 排序首尾 + 两个查找函数命中/未命中 + 材料全在 DT_Item）。
3. 等 19:46:43 窗口后 `py Tools/editor_restart.py --action close --reason "LXJ-618 class layout: new FLXJTitanUpgradeRow USTRUCT for DT_TitanUpgradeInfo"`
   → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
   → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`
   （导入 DT_TitanUpgradeInfo 并核对前十一张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-618-titan-upgrade-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj618_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TitanUpgradeInfo : 55 rows, UpgradeId 55916..64413, chains 20 (15x3 + 5x2), materials 8/8
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanUpgradeInfo rows=55
bash Tools/run_tests.sh
# completed=47 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`TitanUpgradeInfo.bin` 解码逐字节可复现（源/解码 sha256 冻结）、55 行 × 12 字段逐行落 CSV/schema/DataTable/C++ 读取；
  行名 = `UpgradeId`；src 互异、next 在 src 且无多前驱、cost/qty 直方图、count 列 4/0、空字段规则、材料 4 组、材料集合两类、
  8 个材料 8/8 命中 ItemList、20 条链（长度 15×3+5×2）与根集合 == TitanPartsKind 第 3 列集合进 schema 台账。
- 盲区：**没有找到读取 `TitanUpgradeInfo.bin` 的反编译源码/文档**——`lunaref_utf8` 与 client 二进制扫描 `TitanUpgradeInfo`/`TitanUpgrade` 无命中；
  `UpgradeId`/`NextItemId` 的升级方向、`UpgradeCost` 单位、`MaterialCount` 是否恒为材料组数、`qty` 语义、材料与 "Titan" 系统关系都只是
  `inferred`/`not_interpreted`；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj618_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj618_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：DT_TitanUpgradeInfo（55 行 × 12 列，行名 = UpgradeId，20 条链 / 15×3 + 5×2，根集合 == TitanPartsKind 第 3 列）+ LXJTitanUpgrades::All/FindByUpgradeId/FindByNextItemId + 2 条测试；工作提交与指针提交见 NEXT-SESSION 第 660 节，报告 `Docs/reports/LXJ-618-titan-upgrade-info.md`。
- 验收：`--check` `TitanUpgradeInfo : 55 rows, UpgradeId 55916..64413, chains 20 (15x3 + 5x2), materials 8/8` 且 `AUTHORITATIVE_TABLES: PASS … titan_upgrade_rows=55`；`uepy.sh` 12 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含 `DT_TitanUpgradeInfo rows=55`）；`run_tests.sh` `completed=47 failed=0 / ALL TESTS PASSED`；`PREFLIGHT: ready`。
- 偏差：首次 `editor_restart.py --action close` 报 `still running`（进程 90 s 未退出）后紧接 `build_all.sh` 撞 `LNK1104`；用 `Tools\CloseEditor.ps1 -TimeoutSeconds 45` → `editor: closed` 后编译/重启/导入/测试全通过（详见报告第 4 节）。
- 风险/盲区：`TitanUpgradeInfo.bin` 无消费方源码，升级方向/成本单位/材料语义只是 `inferred`/`not_interpreted`，未接玩法；未重烤 Shipping、未跑 PIE。
