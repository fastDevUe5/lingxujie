# 任务卡：LXJ-644（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`01470565`（LXJ-643 收尾指针，工作提交 `b43896a7`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/ItemMixList.bin`（CMHFile version base `20230131`，aes-256-ecb-zero-key，源 6143086 B → 解码 6143069 B，严格 CP949 且重编码逐字节相等，65312 行 CRLF × 28 tab 列、无尾换行）冻结为 `Assets/Data/ItemMixList.csv` + `Assets/Data/item_mix_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_ItemMixList`（`FLXJItemMixListRow : FTableRowBase`，65312 行），并提供只读 C++ 访问 `LXJItemMixLists::All()`（源顺序）与 `FindByEntryId(int32)`（EntryId 1..65312）。

证据（`measured`，`Saved/AgentScratch/lxj644_analyze.py/.txt`、`lxj644_analyze2.py/.txt`、`lxj644_hist.py/.txt`）：
- 65312 行 × 28 tab token：col0 id 13752 不同（8000..64358）、col1 {0:1127, 1:64185}、col2 名 13744 不同；col3 14 值 1..18（{1:1080,2:954,3:2640,4:12544,5:14440,6:24120,7:7504,8:224,9:45,10:1310,11:11,12:84,13:338,18:18}）；col4 id 13455 不同（8001..64359）、col5 名 13451 不同；col6 {1:53406, 2:11906}；col7 624 值 0..450000000（0:991）；col8 {5000:23856, 6000:50, 7000:340, 8000:260, 9000:20, 10000:40786}；col9 {0:904, 1:51860, 2:12227, 3:268, 4:36, 6:17}（无 5）。
- 6 组 (id,name,qty) 材料槽源列 (10,11,12)..(25,26,27)：非空 64408/12548/321/53/17/17，id distinct 11693/80/31/17/8/5，name distinct 11692/80/31/17/8/5，qty distinct 38/31/29/15/9/9；col9 等于非空槽数（mismatch=0）；无半空槽；每 id→单一名称（8 组 multi_name_ids=0）；整行无重复；EntryId=源行号 1..65312（col0 非单调，下降 679 次）。
- 全部 id 列 distinct 100% 命中 ItemList：BaseItemId 13752/13752、ResultItemId 13455/13455、材料槽 11693/11693、80/80、31/31、17/17、8/8、5/5；源名韩文与 Item.csv 中文 DisplayName 仅 2 行相同（名称为候选标签，不作语义）。
- xref：client + .scratch/lunaref_utf8 5139 文件 / 628370016 B 对 ItemMixList / ItemMix / itemmix / ITEMMIX 命中 0（无消费方）。
- 源 sha256 `2e3e21a57c4dbb2ceae464d55c8d2543cb22537f0cf41594e91f2e854a5c1ae4`；解码 sha256 `7e035f3db86bfeb5a1140830e1b37d88939cacc3b31ad1ac19273581b5628857`。
- 行名 = 十进制 EntryId（1..65312，1-based 源行号）。CSV 30 列：`Name,EntryId,BaseItemId,Flag1,BaseItemName,BaseCount,ResultItemId,ResultItemName,ResultCount,Value7,Value8,MaterialCount,Material1Id,Material1Name,Material1Qty,Material2Id,Material2Name,Material2Qty,Material3Id,Material3Name,Material3Qty,Material4Id,Material4Name,Material4Qty,Material5Id,Material5Name,Material5Qty,Material6Id,Material6Name,Material6Qty`；空整数归一为 0、空名称归一为 ""。
- 锚点行 EntryId `1`、`11884`、`63430`、`63466`、`65312`（原文见 schema `anchor_rows`）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-643，第 685 节）
- `Tools/authoritative_tables.py`（`TITAN_MIX_*`、`load_titan_mix_list`、`render_titan_mix_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_titan_mix_list_table`、`main`）
- `Source/LingXuJie/LXJTitanMixListTable.h`、`LXJTitanMixList.h/.cpp`、`Private/Tests/LXJTitanMixListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-643-titan-mix-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/ItemMixList.csv`、`Assets/Data/item_mix_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJItemMixListTable.h`、`Source/LingXuJie/LXJItemMixList.h`、`Source/LingXuJie/LXJItemMixList.cpp`
- `Source/LingXuJie/Private/Tests/LXJItemMixListTests.cpp`
- `Docs/tasks/LXJ-644-item-mix-list.md`、`Docs/reports/LXJ-644-item-mix-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 `ItemMixList.bin` 接入玩法/制造/背包/掉落/经济；不把 BaseItemName/ResultItemName/Flag1/Value7/Value8/MaterialCount 等列名当作已证玩法语义；不改原型玩法数值、HUD、关卡与已接入的三十七张表的行为。
- 不重烤 Shipping；不扩到其它表（FlagNpcInfo / TitanBreakList / ModList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJItemMixListRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `ITEM_MIX_*` 常量、`load_item_mix_list(items)`（`decode_record` 校验 + strict CP949 + CRLF/行数/列数/槽位/直方图/锚点校验）、`render_item_mix_list_csv/schema`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_mix_list_table` / `main`；纯 py 写盘并 `--check`。
2. C++：`LXJItemMixListTable.h`、`LXJItemMixList.h/.cpp`、`Private/Tests/LXJItemMixListTests.cpp`（`LingXuJie.ItemMixList.Table` / `.Reader`）。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-644-item-mix-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十八张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj644_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# ItemMixList : 65312 rows, EntryId 1..65312, material slots 64408/12548/321/53/17/17, ItemList hits base 13752/13752 result 13455/13455 slots 11693/11693 80/80 31/31 17/17 8/8 5/5
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... titan_mix_list_rows=1404 item_mix_list_rows=65312
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemMixList rows=65312
bash Tools/run_tests.sh
# completed=99 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：解码可复现（源/解码 sha256 冻结、strict CP949 重编码相等）、65312 行 × 28 token、空值归一、6 槽位 (id,name,qty) 一致性、8 组 id↔name 一致性、col9 与槽数一致、8 个 id 列 ItemList 命中、30 列落 CSV/schema/DataTable/C++ 读取、5 锚点行全字段、`not_interpreted` 台账。
- 盲区：**没有找到读取 `ItemMixList.bin` 的消费方**（xref 5139 文件 / 628370016 B，0 命中）；列语义（Base/Result/Flag1/Value7/Value8/MaterialCount/材料槽）只是候选标签，未证；未接玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）；EntryId 只是源行序号不是业务主键。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj644_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj644_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第三十八张权威表 `client/Resource/ItemMixList.bin` → `/Game/Data/DT_ItemMixList`（65312 行 × 30 CSV 列，行名 EntryId 1..65312，6 组材料槽 + 8 组 id↔name 一致 + 8 个 id 列 100% 命中 ItemList）；完整证据见 NEXT-SESSION 第 686 节与 `Docs/reports/LXJ-644-item-mix-list.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`item_mix_list_rows=65312`）；`uepy.sh` 38/38 导入 PASS（`DT_ItemMixList rows=65312`）；`run_tests.sh` 99/99 PASS；`log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：锚点 tuple 首版多写空槽（32 元素）已修回 29；FString 初始化与 `FString::Printf` 无占位符两处编译错误已修；列语义与消费方全部 `not_interpreted`，EntryId 只是源行序号；未接玩法/UI、未重烤 Shipping、未跑 PIE。
- 工作提交见 NEXT-SESSION 第 686 节；指针提交更新 `Docs/workflow/current.json`。
