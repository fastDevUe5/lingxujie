# 任务卡：LXJ-643（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`d3ab8412`（LXJ-642 收尾指针，工作提交 `8bf749ac`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/TitanMixList.bin`（CMHFile version base `20040308`，mode `simple`，源 235981 B → 解码 235967 B，严格 CP949 且重编码逐字节相等，1404 行 CRLF × 27 tab 列、无尾换行）冻结为 `Assets/Data/TitanMixList.csv` + `Assets/Data/titan_mix_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_TitanMixList`（`FLXJTitanMixListRow : FTableRowBase`，1404 行），并提供只读 C++ 访问 `LXJTitanMixLists::All()`（源顺序）与 `FindByEntryId(int32)`（EntryId 1..1404）。

证据（`measured`，`Saved/AgentScratch/lxj643_probe.py/.txt`、`lxj643_ids.py/.txt`、`lxj643_anchors.py`）：
- 1404 行 × 27 tab token：col0 774 不同 id（41000..64361，非单调）、col1 名称 762 不同（(col0,col1) 774 对一致）；col2 {1:596,5:480,4:128,6:90,2:62,12:48}；col3 881 不同 id（41000..64414）、col4 名称 881 不同（881 对一致）；col5 恒 5；col6 {10000:676,5000:200,10500:200,22050:200,0:128}；col7 42 个值（0..10000）；col8 材料数 {3:1204,1:128,4:72}；4 组 (id,name,qty) 槽：槽1 全 1404 非空（21 不同 id）、槽2/槽3 1276 非空（19/10 不同 id）、槽4 72 非空（64414/64416）；6 组 id↔name 全一致、无半空槽；cols21-26 恒空。
- ItemList 命中：col0 135/774、col3 80/881、col9 20/21（缺 64414）、col12 19/19、col15 8/10（缺 64415/64416）、col18 0/2。
- 完全重复行 40 组 / 128 行（最大 6 次），(col0,col3) 同样 40 组，无唯一键；xref 5139 文件 / 628370016 B 0 命中；PreLoad 不含 240..242；UI 文本 `TITANMIX_DLG` 仅佐证泰坦制造界面。
- 行名 = 十进制 EntryId（1..1404，1-based 源行号）。CSV 23 列：`Name,EntryId,BaseItemId,BaseItemName,BaseCount,ResultItemId,ResultItemName,ResultCount,Value6,Value7,MaterialCount,Material1Id,Material1Name,Material1Qty,Material2Id,Material2Name,Material2Qty,Material3Id,Material3Name,Material3Qty,Material4Id,Material4Name,Material4Qty`；空整数归一为 0、空名称归一为 ""（不适用列不落 -1，因槽位在非 3 材料行有部分空）；col21-26 恒空只进 schema `source_columns`，不进 CSV。
- 锚点行（全字段实测）：EntryId `1`、`1113`、`1131`、`1404`（原文见 schema `anchor_rows`）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-642，第 684 节）
- `Tools/authoritative_tables.py`（`TITAN_UPGRADE_*`、`load_titan_upgrade_info`、`render_titan_upgrade_info_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_titan_upgrade_info_table`、`main`）
- `Source/LingXuJie/LXJTitanUpgradeInfoTable.h`、`LXJTitanUpgradeInfo.h/.cpp`、`Private/Tests/LXJTitanUpgradeTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-642-tower-of-honor-info.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TitanMixList.csv`、`Assets/Data/titan_mix_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTitanMixListTable.h`、`Source/LingXuJie/LXJTitanMixList.h`、`Source/LingXuJie/LXJTitanMixList.cpp`
- `Source/LingXuJie/Private/Tests/LXJTitanMixListTests.cpp`
- `Docs/tasks/LXJ-643-titan-mix-list.md`、`Docs/reports/LXJ-643-titan-mix-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 `TitanMixList.bin` 接入玩法/制造/背包/掉落/经济；不把 BaseItemName/ResultItemName/Value6/Value7/MaterialCount 等列名当作已证玩法语义；不改原型玩法数值、HUD、关卡与已接入的三十六张表的行为。
- 不重烤 Shipping；不扩到其它表（ItemMixList / FlagNpcInfo / TitanBreakList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJTitanMixListRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `TITAN_MIX_*` 常量、`load_titan_mix_list(items)`（`decode_record` 校验 + strict CP949 + CRLF/行数/列数/槽位/重复组/锚点校验）、`render_titan_mix_list_csv/schema`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_titan_mix_list_table` / `main`；纯 py 写盘并 `--check`。
2. C++：`LXJTitanMixListTable.h`、`LXJTitanMixList.h/.cpp`、`Private/Tests/LXJTitanMixListTests.cpp`（`LingXuJie.TitanMixList.Table` / `.Reader`）。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-643-titan-mix-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十七张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj643_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TitanMixList : 1404 rows, EntryId 1..1404, duplicate groups 40 (128 rows, max 6), ItemList hits base 135/774 result 80/881 materials 20/21 19/19 8/10 0/2
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tower_of_honor_info_rows=120 titan_mix_list_rows=1404
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanMixList rows=1404
bash Tools/run_tests.sh
# completed=97 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：解码可复现（源/解码 sha256 冻结、strict CP949 重编码相等）、1404 行 × 27 token、空槽归一与 cols21-26 恒空、4 槽位 (id,name,qty) 一致性、6 组 id↔name 一致性、40 重复组/128 行与无唯一键事实、ItemList 命中（135/774、80/881、20/21、19/19、8/10、0/2）、23 列落 CSV/schema/DataTable/C++ 读取、4 锚点行全字段、`not_interpreted` 台账。
- 盲区：**没有找到读取 `TitanMixList.bin` 的消费方**（xref 5139 文件 / 628370016 B，0 命中）；列语义（Base/Result/Value6/Value7/MaterialCount/材料槽）只是候选标签，未证；未接玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）；重复行说明 `EntryId` 只是源行序号不是业务主键。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj643_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj643_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：本工作提交（`DT_TitanMixList` 1404 行 × 23 列；工具 + C++ 只读层 + 2 测试）；完整证据见 `Docs/reports/LXJ-643-titan-mix-list.md` 与 NEXT-SESSION 第 685 节。
- 验收：`py Tools/authoritative_tables.py --check` → `TitanMixList : 1404 rows, EntryId 1..1404, duplicate groups 40 (128 rows, max 6), ItemList hits base 135/774 result 80/881 materials 20/21 19/19 8/10 0/2` + `titan_mix_list_rows=1404`；`uepy` → `DT_TitanMixList rows=1404`（37/37 PASS）；`run_tests` completed=97 failed=0；`log_scan` RESULT: 0；门禁全绿。
- 偏差与风险：`check_outputs` 首版材料列索引 `9+slot*3` 错取 MaterialCount，已改 `10+slot*3`；卡验收文案已同步实测输出；盲区=无消费方（5139 文件 0 命中）、列义 `not_interpreted`、40 个重复行组无业务主键、未接玩法、未重烤 Shipping/PIE。
