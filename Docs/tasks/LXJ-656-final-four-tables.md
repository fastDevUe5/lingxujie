# 任务卡：LXJ-656（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`a8d97d99`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

把最后四张已解码、无消费方直接读取证据的权威表接入只读数据层（第 72–75 张）：`Resource/Client/Tooltipinfo.bin`（4155 个 `#Msg <id>` / `{` / 正文 / `}` 块，GBK，aes 20230131）、`Resource/FilterWord.bin`（`#GM` 头 + 9872 个词，GB18030，aes 20230131）、`Resource/QuestScript/NewbieGuide.bin`（72 行 `#<id> &CMD args`，CP949，base 20040308 simple）、`Resource/QuestScript/QuestScript.bin`（165 个 `$QUEST`、1133 个 `$SUBQUEST` 块、2970 条指令，CP949，aes 20230131）→ 各自 CSV + schema + `/Game/Data/DT_TooltipInfo`、`DT_FilterWord`、`DT_NewbieGuide`、`DT_QuestScript`，配套 C++ 只读访问层与 8 条自动化测试（4 表 × Table/Reader），不改玩法。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-655 完成）
- `Saved/AgentScratch/lxj656_probe*.py`、`lxj656_facts.py`、`lxj656_parsers.py`、`lxj656_anchors.json`、`lxj656_facts_ascii.json`、`lxj656_xref.py`（四表字节/sha256/编码/逐行内容/引用扫描/锚点）
- `Tools/authoritative_tables.py` 的 LXJ-655 段（`_load_small_table_text`、`_small_table_provenance`、`load_shadow_ghost_motion`、`render_shadow_ghost_motion_csv`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`_import_small_table`、`main`）
- 引擎 CSV 行为：`Engine/Source/Runtime/Core/Private/Serialization/Csv/CsvParser.cpp`（引号内逗号/换行/引号）、`Engine/Source/Runtime/Engine/Private/DataTableCSV.cpp:140/:254`、`Engine/Source/Runtime/Engine/Private/DataTableUtils.cpp:31`、`Engine/Source/Runtime/CoreUObject/Private/UObject/StrProperty.cpp.inl:115`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TooltipInfo.csv`、`FilterWord.csv`、`NewbieGuide.csv`、`QuestScript.csv`
- `Assets/Data/tooltip_info_schema.json`、`filter_word_schema.json`、`newbie_guide_schema.json`、`quest_script_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTooltipInfoTable.h`、`LXJTooltipInfo.h/.cpp`、`LXJFilterWordTable.h`、`LXJFilterWord.h/.cpp`、`LXJNewbieGuideTable.h`、`LXJNewbieGuide.h/.cpp`、`LXJQuestScriptTable.h`、`LXJQuestScript.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ656TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-656-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_*.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次）。
- 列语义未证实前全部标 `not_interpreted`；编码按源事实（TooltipInfo gbk、FilterWord gb18030、NewbieGuide/QuestScript cp949），大小写敏感查找；多行正文/指令、引号、逗号、反斜杠原样保留（CSV 引号规则），不去重、不解释。

## 执行步骤

1. 在 `Tools/authoritative_tables.py` 追加四表常量／loader（严格校验 size/sha/行数/行锚点）、render CSV+schema（含 anchor_rows、provenance、consumer_evidence、cross_reference，语义 `not_interpreted`）／manifest 条目／manifest scope／build_outputs／status_line／check_outputs／四个 import 函数／main 全部接线。
2. 生成四个 CSV/schema/manifest 并通过 `py Tools/authoritative_tables.py --check`。
3. C++ 表结构 + 只读访问层（`All()`、`FindByEntryIndex` / `FindByEntryId` / `FindByMsgId` 等，大小写敏感）+ `LXJ656TablesTests.cpp`（每表 2 条：行数与锚点、查找命中/缺行）。记录 USTRUCT 类布局变化。
4. 关编辑器 → `bash Tools/build_all.sh --skip-level` → `Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 75 张 → `bash Tools/run_tests.sh` 全绿（基线 153 + 新 8 条）→ `bash Tools/log_scan.sh`（RESULT: 0）。
5. 门禁与收尾：`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`、`py Tools/preflight.py`；更新 `Docs/AUTHORITATIVE-TABLES.md`（七十一→七十五张）、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tooltip_info_rows=4155 filter_word_rows=9872 newbie_guide_rows=72 quest_script_rows=1133

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TooltipInfo rows=4155 等四表 PASS；全部 75 张表 PASS

bash Tools/run_tests.sh
# completed=161 failed=0（基线 153 + 四表 8 条）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：四表字节级解码（size/sha/mode/version_base/编码/CRLF/行数/行锚点）、CSV/schema/manifest 一致性、DataTable 导入行数与锚点行、C++ 读取层单元测试。
- 盲区：xref 只扫到间接同名文本（ToolTip 8 文件、QuestScript 2、#TRIGGER 1、#LIMIT 1，共 11 文件；FilterWord/NewbieGuide 0 命中），没有直接读取这些文件的证据；列语义全部 `not_interpreted`；TooltipInfo EntryIndex 1399（MsgId 6158）无闭合 `}` 原样保留，不补；不接玩法、未跑 PIE/Shipping。

## 止损

- 同一验收命令连续两次失败：停下读日志/探针，写卡点报告（证据 + 2–3 个怀疑原因 + A/B 选项），不继续换参数硬试；不把「未跑通」写成「不好使」。
- 编辑器重启被限流：先做不依赖编辑器的步骤（工具/测试/文档草稿），到窗口后再关。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION + current.json + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（RESULT: 0）、`py Tools/preflight.py`（PREFLIGHT: ready）、`bash Tools/audit_tooling.sh`（RESULT: clean）。

## 结果（≤5 行）

- 提交：见工作提交（69 个表资产 + C++ + 工具 + 文档）与 handoff 指针提交。
- 验收：`--check` PASS files=110 decoded=75 blocked=35（4155/9872/72/1133）；`build_all.sh --skip-level` Result: Succeeded；`uepy` 75/75 PASS；`run_tests` completed=161 failed=0；`log_scan` RESULT: 0；`preflight` ready。
- 偏差：编译首跑 exit 6——四个新 .cpp 的 `Def.X == int32 Param` 非法，改为 `Def.X == Param` 后编译通过；无其他偏差。
- 风险/盲区：xref 仅间接同名命中（工具未证明有直接读取方）；列语义/指令语义 `not_interpreted`；未接玩法、未跑 PIE/Shipping。
- 报告：`Docs/reports/LXJ-656-final-four-tables.md`；NEXT-SESSION 第 698 节。
