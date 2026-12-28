# 任务卡：LXJ-626（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`64338ca8`（LXJ-625 交接指针，工作提交 `766e0c8b`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/UniqueItemMixList.bin`（CMHFile base `20040308`，simple 解码，源 7698 B → 解码 7684 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，126 行 × 14 个 tab 字段、全十进制、CRLF × 125、无尾换行、无表头/空行/注释）解码冻结为 `Assets/Data/UniqueItemMixList.csv` + `Assets/Data/unique_item_mix_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_UniqueItemMixList`（`FLXJUniqueItemMixRow : FTableRowBase`，126 行，行名 = 十进制 `ResultItemId` / 源字段 0），并提供只读 C++ 访问 `LXJUniqueItemMixes::All()`（按 `ResultItemId` 升序）与 `FindByResultItemId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj626_probe.py` → `lxj626_probe.txt` 与 `lxj626_probe2.py` → `lxj626_probe2.txt` 实测）：
源 sha256 `fee994111a093f640a300813fbd3a681efb9a18e73b96b8aa19fde37775df3df`，解码 sha256 `41e3abeeb9fc616c76216580e3b4d3d13692db57c690784db88f8125bc2d4e44`；126 数据行（无计数头、无空行），14 字段。行名 = 十进制 col0。列事实：col0 126 个互异值 37500..65095 升序（`ResultItemId`）；col1 恒 1（`ResultCount`）；col2 18 个值（37500,37521,37900,37921,38300,38321,38700,38721,39000,39021,39400,39421,64971,64992,65013,65034,65055,65076）每值 7 行（`BaseItemId`）；col3 恒 1（`BaseCount`）；col4 126 个互异值 37501..65096 升序且 **col4 == col0 + 1（126/126）**（`Item1Id`）；col5 {10,15,20,25}（36/36/36/18，`Item1Count`）；col6 72 个值 37505..65084 每个 1 或 2 次（`Item2Id`）；col7 {24,30,32,38}（18/36/36/36，`Item2Count`）；col8 72 个值（`Item3Id`）；col9 {24,26,30}（54/36/36，`Item3Count`）；col10 72 个值（`Item4Id`）；col11 {21,23,25}（36/54/36，`Item4Count`）；col12 72 个值（`Item5Id`）；col13 {1,2,3,4}（36/36/36/18，`Item5Count`）。每行 7 个奇数位（1/3/5/7/9/11/13）之和恒 102（126/126）；每行 7 个 id 互异 54/126；col0∩col2=18、col0∩col4=90、col0∩col6/8/10=0、col0∩col12=54。

关键行（客户端原值）：
```
37500 1 37500 1 37501 25 37505 24 37509 24 37513 23 37517 4
37503 1 37500 1 37504 10 37508 38 37512 30 37516 21 37520 1
37521 1 37521 1 37522 25 37526 24 37530 24 37534 23 37538 4
65093 1 65076 1 65094 20 65082 30 65086 24 65090 23 65094 3
65095 1 65076 1 65096 10 65084 38 65088 30 65092 21 65096 1
```

交叉引用：7 个 id 列（0/2/4/6/8/10/12）在 `UniqueItemOptionList.bin`（411 行 × 20 列，base 20040308，已解码）的 411 个 id（37500..65168）中命中均 126/126；col0 全部 126 个都在 option ids 中（缺失 0），option 比 col0 多 285 个。`Item.csv`（ItemList 18075 ids）命中：col0 31/126、col2 28/126、col4 31/126、col6 30/126、col8/10/12 各 35/126（不全在 ItemList，属 Unique 表）。文本扫描 `lunaref_utf8` + client（5110 文件、637058755 B）：`UniqueItemMixList`/`UniqueItemMix`/`UniqueItemOptionList`/`UniqueItemOption`/`uniqueitemmix` 均 0 命中。**列含义/单位/消费方未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 667 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`JOBSKILL_*` 常量段、`load_job_skill`、`render_job_skill_*`、`render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_job_skill_table` / `main`）
- `Source/LingXuJie/LXJJobSkillTable.h`、`LXJJobSkill.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJJobSkillTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-625-job-skill.md`、`Docs/tasks/LXJ-625-job-skill.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/UniqueItemMixList.csv`、`Assets/Data/unique_item_mix_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJUniqueItemMixTable.h`、`Source/LingXuJie/LXJUniqueItemMix.h`、`Source/LingXuJie/LXJUniqueItemMix.cpp`
- `Source/LingXuJie/Private/Tests/LXJUniqueItemMixTests.cpp`
- `Docs/tasks/LXJ-626-unique-item-mix.md`、`Docs/reports/LXJ-626-unique-item-mix.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `UniqueItemMixList.bin` 接进任何玩法、UI、HUD、数值、物品/合成/强化系统；不把列解释成"合成配方/成功率/材料数量/词条"等语义；只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十九张表的行为。
- 不重烤 Shipping；不扩到其它表（`UniqueItemOptionList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJUniqueItemMixRow`；重启限流 3 次/60 分钟：最近 close 22:08:37、22:18:41、22:57:54，**先查 `py Tools/editor_restart.py --status` 再决定**）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`UNIQUE_ITEM_MIX_*` 常量、`load_unique_item_mix_list()`（严格 UTF-8 + 重编码相等、CRLF 无尾换行、126 行 × 14 个十进制字段、逐列范围/直方图/升序/关系断言）、`render_unique_item_mix_list_csv()`、`render_unique_item_mix_list_schema()`（含 fields 证据、row 明细、not_interpreted、交叉引用），接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_unique_item_mix_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJUniqueItemMixTable.h`（`FLXJUniqueItemMixRow`：`ResultItemId`、`ResultCount`、`BaseItemId`、`BaseCount`、`Item1Id`/`Item1Count` … `Item5Id`/`Item5Count`）、`LXJUniqueItemMix.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `ResultItemId` 升序 + `FindByResultItemId()`）、`Private/Tests/LXJUniqueItemMixTests.cpp`（`LingXuJie.UniqueItemMix.Table`：126 行 + 锚点行 37500/37503/37521/65093/65095 逐字段 + 行名 = ResultItemId + 结构关系；`LingXuJie.UniqueItemMix.Reader`：`All()` 126 条 + 排序首尾 + 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-626 class layout: new FLXJUniqueItemMixRow USTRUCT for DT_UniqueItemMixList"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_UniqueItemMixList` 并核对前十九张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-626-unique-item-mix.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj626_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# UniqueItemMixList : 126 rows, ResultItemId 37500..65095, BaseItemId 18 distinct, counts sum 102 on 126/126
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_UniqueItemMixList rows=126
bash Tools/run_tests.sh
# completed=63 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`UniqueItemMixList.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、126 行 × 14 字段逐行落 CSV/schema/DataTable/C++ 读取；行名 = `ResultItemId`；结构与跨表命中断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `UniqueItemMixList.bin` 的反编译源码/文档**——client 与 `lunaref_utf8` 扫描 0 命中；列含义、单位与业务关系只是 `not_interpreted`/`hypothesis`；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj626_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj626_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- `py Tools/authoritative_tables.py --check` → `UniqueItemMixList : 126 rows, ResultItemId 37500..65095, BaseItemId 18 distinct, counts sum 102 on 126/126`；`AUTHORITATIVE_TABLES: PASS ... job_skill_rows=13 unique_item_mix_list_rows=126`。
- PASS：`--check`（`unique_item_mix_list_rows=126`）；`bash Tools/uepy.sh Tools/authoritative_tables.py`（20 张表全 PASS，`DT_UniqueItemMixList rows=126`）；`bash Tools/run_tests.sh`（`completed=63 failed=0 / ALL TESTS PASSED`）；门禁 log_scan RESULT 0、audit_tooling clean、audit_data matches FIXED_PAYLOAD_17、harvest up to date、`PREFLIGHT: ready`。
- 偏差：首次运行 `--check` 报 `expected LF line endings only`（探针的 `crlf=125 lf=125` 被误记为 LF 行尾，实测为 CRLF × 125、无尾换行）→ loader/schema/manifest/文档/卡改为 CRLF 后重跑全 PASS。
- 风险/盲区：`UniqueItemMixList.bin` 无消费方证据（client/lunaref 扫描 0 命中）；14 列语义/单位与 `UniqueItemOptionList.bin` 的业务关系未证，只登记 `not_interpreted`，未接玩法；未 Shipping/PIE。
- 报告：`Docs/reports/LXJ-626-unique-item-mix.md`；交接见 NEXT-SESSION 第 668 节。
