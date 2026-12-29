# 任务卡：LXJ-655（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`ef05cf70`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

把四张已解码、无消费方直接读取证据的权威表接入只读数据层（第 68–71 张）：`Resource/Client/SFList.bin`（1338 行 × 3 个 int 列，UTF-8）、`Resource/Client/TCImgList.bin`（计数头 254 + 254 行 × 30 源 token，UTF-8，aes 20230131）、`Resource/Client/default.bin` 与 `Resource/Client/shadowGhost.bin`（CHT 动作组文件，各 6 组，UTF-8）→ 各自 CSV + schema + `/Game/Data/DT_SFList`、`DT_TCImgList`、`DT_DefaultMotion`、`DT_ShadowGhostMotion`，配套 C++ 只读访问层与 8 条自动化测试（4 表 × Table/Reader），不改玩法。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-654 完成）
- `Saved/AgentScratch/lxj655_probe*.py`、`lxj655_xref.py`、`lxj655_hashes.py`（四表字节/sha256/编码/逐行内容/引用扫描）
- `Tools/authoritative_tables.py` 的 LXJ-654 段（`_load_small_table_text`、`_small_table_provenance`、`load_motion_list`、`render_motion_list_csv`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`_import_small_table`、`main`）
- 研究区 CHT 解析器 `C:\Users\tk\Desktop\moxiang-study\Tools\legacy_small_formats.py:98-139 parse_cht`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SFList.csv`、`TCImgList.csv`、`DefaultMotion.csv`、`ShadowGhostMotion.csv`
- `Assets/Data/sf_list_schema.json`、`tc_img_list_schema.json`、`default_motion_schema.json`、`shadow_ghost_motion_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSFListTable.h`、`LXJSFList.h/.cpp`、`LXJTCImgListTable.h`、`LXJTCImgList.h/.cpp`、`LXJDefaultMotionTable.h`、`LXJDefaultMotion.h/.cpp`、`LXJShadowGhostMotionTable.h`、`LXJShadowGhostMotion.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ655TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-655-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_*.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次，当前 1 次，12:40:56 那次 13:40 后滑出）。
- 列语义未证实前全部标 `not_interpreted`；编码按源事实（SFList / TCImgList / default / shadowGhost 均严格 UTF-8），大小写敏感查找；CHT 组名重复（DIE 的 14 15 14 15、DAMAGE 的 5 5 5）原样保留，不去重。

## 执行步骤

1. 在 `Tools/authoritative_tables.py` 追加四表常量／loader（严格校验 size/sha/行数/行锚点）、render CSV+schema（含 anchor_rows、provenance、consumer_evidence、cross_reference，语义 `not_interpreted`）／manifest 条目／manifest scope／build_outputs／status_line／check_outputs／四个 import 函数／main 全部接线（已落盘，`--check` PASS）。
2. 生成四个 CSV/schema/manifest 并通过 `py Tools/authoritative_tables.py --check`。
3. C++ 表结构 + 只读访问层（`All()`、`FindByEntryIndex` / `FindByGroup`，大小写敏感）+ `LXJ655TablesTests.cpp`（每表 2 条：行数与锚点、查找命中/缺行）。记录 USTRUCT 类布局变化。
4. 关编辑器 → `bash Tools/build_all.sh --skip-level` → `Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 71 张 → `bash Tools/run_tests.sh` 全绿（153/153）→ `bash Tools/log_scan.sh`（RESULT: 0）。
5. 门禁与收尾：`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`、`py Tools/preflight.py`；更新 `Docs/AUTHORITATIVE-TABLES.md`（六十七→七十一张）、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... sf_list_rows=1338 tc_img_list_rows=254 default_motion_rows=6 shadow_ghost_motion_rows=6

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SFList rows=1338 等四表 PASS；全部 71 张表 PASS

bash Tools/run_tests.sh
# completed=153 failed=0（基线 145 + 四表 8 条）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：四表字节级解码（size/sha/mode/version_base/编码/CRLF/行数/行锚点/尾结构）、CSV/schema/manifest 一致性、DataTable 导入行数与锚点行、C++ 读取层单元测试。
- 盲区：无直接读取证据（xref 0 命中，仅 motionList 的 FileName 引用 default/shadowGhost）；不接玩法、未跑 PIE/Shipping；SFList 三列与 TCImgList 的 Value1..3 语义未证；CHT 组内重复 motion id 保留、不去重，即游戏实际如何解释未验证。

## 止损

- 同一验收命令连续两次失败：停下读日志/探针，写卡点报告（证据 + 2–3 个怀疑原因 + A/B 选项），不继续换参数硬试；不把「未跑通」写成「不好使」。
- 编辑器重启被限流：先做不依赖编辑器的步骤（工具/测试/文档草稿），到窗口后再关。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION + current.json + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（RESULT: 0）、`py Tools/preflight.py`（PREFLIGHT: ready）、`bash Tools/audit_tooling.sh`（RESULT: clean）。

## 结果（≤5 行）

- 提交：work 见本卡所在提交（基线 ef05cf70）；指针由 handoff.py 提交。
- 验收：`--check` PASS（SFList 1338 / TCImgList 254 / DefaultMotion 6 / ShadowGhostMotion 6）；build `Succeeded`；`AUTHORITATIVE_TABLE_IMPORT: PASS` 71/71；`run_tests completed=153 failed=0`；`log_scan RESULT: 0`；门禁全绿、`PREFLIGHT: ready`。
- 偏差：无（施工中仅修一处补丁锚点缩进）。
- 风险/盲区：四表 xref 0 命中、语义全部 `not_interpreted`、未接玩法；未重烤 Shipping。
- 报告：`Docs/reports/LXJ-655-four-more-tables.md`。
