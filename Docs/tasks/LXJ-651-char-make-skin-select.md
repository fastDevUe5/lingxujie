# 任务卡：LXJ-651（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`885d31ed`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。卡正文控制在约 1 页，引用细节用「先读」指向。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

把两张尚未接入的客户端权威表接入只读数据层（第 55–56 张）：
`Resource/Client/CharMake_SelectOption.bin` → `DT_CharMakeSelectOption`（8 行 × `OptionCount/OptionKey` + `Option1..8Name/Value1/Value2`，共 27 CSV 列）、`Resource/SkinSelectItemList.bin` → `DT_SkinSelectItemList`（24 行 × `Index/SkinName/LimitLevel/EquipItem1..3`，共 7 CSV 列），配套 C++ 只读访问层与自动化测试，不改玩法。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读，不通读历史）
- `Saved/AgentScratch/lxj651_probe.txt`、`lxj651_probe2.txt`、`lxj651_xref.txt`
- `Saved/scratch/original_render_audit/CharMakeManager.cpp:148-229`、`GameResourceManager.cpp:2629-2723`、`AppearanceManager.cpp:649,814,1154`
- `Tools/authoritative_tables.py` 的 SMONSTER_LIST 段（常量 L2519-2590、loader L8602、renderer L13377/13388）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/CharMake_SelectOption.csv`、`Assets/Data/char_make_select_option_schema.json`
- `Assets/Data/SkinSelectItemList.csv`、`Assets/Data/skin_select_item_list_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJCharMakeSelectOptionTable.h`、`LXJCharMakeSelectOption.h/.cpp`
- `Source/LingXuJie/LXJSkinSelectItemListTable.h`、`LXJSkinSelectItemList.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ651TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-651-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_CharMakeSelectOption.uasset`、`Content/Data/DT_SkinSelectItemList.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 `Suryundata.bin` 等 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次）。
- 批量资产不得在 GUI 编辑器里做；本卡仅 2 个 ≤24 行资产，按既有 `uepy.sh Tools/authoritative_tables.py` 方式导入。

## 执行步骤

1. 探针复核（已有 `Saved/AgentScratch/lxj651_probe*.txt`）：两表 decode/行/列/引用事实；consumer 证据来自反编译副本。
2. 在 `Tools/authoritative_tables.py` 增加两表常量／loader／render CSV 与 schema／`render_manifest` 条目／`build_outputs`／`status_line`／`check_outputs`／`import_*_table`／`main` 接线；`py Tools/authoritative_tables.py` 写出 CSV/schema/manifest，`--check` PASS。
3. 写 C++ 只读层（`FLXJ*Row : FTableRowBase` + 只读 namespace，查找用 `Equals(..., ESearchCase::CaseSensitive)`）与自动化测试（Table/Reader 各断言行数、锚点行、越界/缺失返回）。
4. 关编辑器 → `bash Tools/build_all.sh --skip-level` → 重启编辑器（`EditorGuard -Action restart`）→ `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 56 张 → `bash Tools/run_tests.sh` 全绿。
5. 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`python Tools/harvest_skill.py --check`；更新 `Docs/AUTHORITATIVE-TABLES.md`、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=... decoded=... blocked=... char_make_select_option_rows=8 skin_select_item_list_rows=24

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_CharMakeSelectOption rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkinSelectItemList rows=24
# 全部 56 张表 PASS

bash Tools/run_tests.sh
# completed=123 failed=0（基线 119 + 新增 CharMake_SelectOption/SkinSelectItemList 的 4 条 Table/Reader 测试 Success）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：两表字节级 decode（sha256、编码、行、CRLF、列数、锚点）与 DataTable 导入行数；C++ 只读访问层断言行数、行名、锚点行与越界语义。
- 盲区：列语义/运行时含义未证（`not_interpreted` 已记）；`CharMake_SelectOption` 的 `PATH_UOPTION` 宏定义未在反编译副本中找到（路径链接为候选）；未接入玩法；未重烤 Shipping；未跑 PIE 截图。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用阈值放宽、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第 55–56 张权威表 `Client/CharMake_SelectOption.bin`（8 行 × 27 列 CSV，`OptionKey` 行名，`Option1..8(名称,Value1,Value2)`，未用槽 `""`/0/0）与 `SkinSelectItemList.bin`（24 行 × 7 列 CSV，Index 十进制行名，`SkinName/LimitLevel/EquipItem1..3`）→ `/Game/Data/DT_CharMakeSelectOption`、`DT_SkinSelectItemList`；C++ 只读层 `LXJCharMakeSelectOptions`、`LXJSkinSelectItemLists` + 4 条测试；证据见 `Docs/reports/LXJ-651-char-make-skin-select.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`char_make_select_option_rows=8 skin_select_item_list_rows=24`）；`bash Tools/build_all.sh --skip-level` Succeeded（11:23:25 一次通过）；`bash Tools/uepy.sh Tools/authoritative_tables.py` 56/56 PASS（两新表 8/24 行）；`bash Tools/run_tests.sh` 123/123 PASS；`bash Tools/log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches / harvest up to date / preflight ready。
- 偏差/风险：两表列语义 `not_interpreted`；`CharMake_SelectOption` 的 `PATH_UOPTION` 宏未找到（路径链接为候选）；`SkinSelectItemList` 的 72 个装备 id 中 27 个不在 `ItemList.bin`；未接入玩法、未重烤 Shipping、未跑 PIE。
