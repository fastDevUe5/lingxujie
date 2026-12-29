# 任务卡：LXJ-654（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`c9531b34`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

把五张已解码、无消费方直接读取证据的极小权威表接入只读数据层（第 63–67 张）：`Resource/Client/EffectList.bin`（130 行 × 1 列特效文件名 UTF-8，带尾空行）、`Resource/KyungGongInfo.bin`（5 行 × 9 列 CP949）、`Resource/ItemRandomboxCeiling.bin`（18 行：5 条有效 directive + 3 空 tab 行 + 10 注释行，CP949）、`Resource/Item_DragonBlessingOptionInfo.bin`（1 表头行 + 4 数据行 × 33 列 CP949）、`Resource/Client/motionList.bin`（首行声明计数 2 + 2 条目，UTF-8 带尾换行）→ 各自 CSV + schema + `/Game/Data/DT_EffectList`、`DT_KyungGongInfo`、`DT_ItemRandomboxCeiling`、`DT_ItemDragonBlessingOptionInfo`、`DT_MotionList`，配套 C++ 只读访问层与 10 条自动化测试（5 表 × Table/Reader），不改玩法。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-653 完成）
- `Saved/AgentScratch/lxj654_probe5.py`、`lxj654_probe6.py`、`lxj654_hashes.py`、`lxj654_xref.py` + `lxj654_xref.txt`（五表字节/sha256/编码/逐行内容/引用扫描）
- `Tools/authoritative_tables.py` 的 LXJ-653 段（常量 `BRT_LIST_N_*` L2869 起、`_load_small_table_text` L9649、`_small_table_provenance` L9694、`load_brt_list_n` L9719、`render_brt_list_n_csv` L14867、manifest 签名 L16280-16307 与条目 L17350 起、`build_outputs` L17703-17708 / L17813-17815 / L17939-17941 / L17953-17956、`status_line` L17970-17995、`check_outputs` L18040-18042 / L18542-18561、`_import_small_table` L19823 起、`main` L19869-19871 / L19889-19891 / L19941-19943 / L20103-20118）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/EffectList.csv`、`KyungGongInfo.csv`、`ItemRandomboxCeiling.csv`、`Item_DragonBlessingOptionInfo.csv`、`motionList.csv`
- `Assets/Data/effect_list_schema.json`、`kyung_gong_info_schema.json`、`item_randombox_ceiling_schema.json`、`item_dragon_blessing_option_info_schema.json`、`motion_list_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJEffectListTable.h`、`LXJEffectList.h/.cpp`、`LXJKyungGongInfoTable.h`、`LXJKyungGongInfo.h/.cpp`、`LXJItemRandomboxCeilingTable.h`、`LXJItemRandomboxCeiling.h/.cpp`、`LXJItemDragonBlessingOptionInfoTable.h`、`LXJItemDragonBlessingOptionInfo.h/.cpp`、`LXJMotionListTable.h`、`LXJMotionList.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ654TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-654-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_*.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次，当前 2 次，11:37 那次 12:37 后滑出）。
- 列语义未证实前全部标 `not_interpreted`；编码按源事实（EffectList UTF-8 带尾 `\r\n\r\n`；KyungGongInfo / ItemRandomboxCeiling / Item_DragonBlessingOptionInfo 严格 CP949；motionList UTF-8 带尾 CRLF），大小写敏感查找。

## 执行步骤

1. 在 `Tools/authoritative_tables.py` 追加五表常量／loader（严格校验 size/sha/行数/行锚点；支持带尾换行的文本校验）/render CSV+schema（含 anchor_rows、provenance、consumer_evidence、cross_reference 5195 文件/2530188426 B）/manifest 条目／manifest scope／build_outputs／status_line／check_outputs／五个 import 函数／main 全部接线。
2. `py Tools/authoritative_tables.py`（生成）→ `py Tools/authoritative_tables.py --check` PASS，五表行计数 130/5/5/4/2。
3. 写五个 C++ 表结构 + 只读访问层（`All()`、`FindByEntryIndex` / `FindByEntryId` / `FindByRowName` / `FindByName` 等，大小写敏感）+ `LXJ654TablesTests.cpp`（每表 2 条：行数与锚点、查找命中/缺行）。记录 USTRUCT 类布局变化。
4. 关编辑器（等限流窗口）→ `bash Tools/build_all.sh --skip-level` → `Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 67 张 → `bash Tools/run_tests.sh` 全绿（145/145）→ `bash Tools/log_scan.sh`（RESULT: 0）。
5. 门禁与收尾：`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`、`py Tools/preflight.py`；更新 `Docs/AUTHORITATIVE-TABLES.md`（六十二→六十七张）、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... effect_list_rows=130 kyung_gong_info_rows=5 item_randombox_ceiling_rows=5 item_dragon_blessing_option_info_rows=4 motion_list_rows=2

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_EffectList rows=130 等五表 PASS；全部 67 张表 PASS

bash Tools/run_tests.sh
# completed=145 failed=0（基线 135 + 五表 10 条）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：五表字节级解码（size/sha/mode/version_base/编码/CRLF/行数/行锚点/尾换行）、CSV/schema/manifest 一致性、DataTable 导入行数与锚点行、C++ 读取层单元测试。
- 盲区：无直接读取证据（引用扫描命中 `LoadEffectList` 方法名、`KyungGongIdx` 字段、`MOTIONID` 字段，均非这五个 .bin 的加载器）；不接玩法、未跑 PIE/Shipping；`Item_DragonBlessingOptionInfo` 表头 33 个韩文列名 token（含 `@KIND `）仅存原样，不解释语义；`ItemRandomboxCeiling` 的注释/空行不入 CSV，仅统计进 schema；`motionList` 引用的 `Resource/Client/default.bin`、`shadowGhost.bin` 两张表尚未接入。

## 止损

- 同一验收命令连续两次失败：停下读日志/探针，写卡点报告（证据 + 2–3 个怀疑原因 + A/B 选项），不继续换参数硬试；不把「未跑通」写成「不好使」。
- 编辑器重启被限流：先做不依赖编辑器的步骤（工具/测试/文档草稿），到窗口后再关。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION + current.json + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（RESULT: 0）、`py Tools/preflight.py`（PREFLIGHT: ready）、`bash Tools/audit_tooling.sh`（RESULT: clean）。

## 结果（≤5 行）

- 完成：五张小型表 EffectList(130)/KyungGongInfo(5)/ItemRandomboxCeiling(5)/Item_DragonBlessingOptionInfo(4)/MotionList(2) → 五个 CSV/schema + `/Game/Data/DT_*` 官方 UDataTable；C++ 只读层五组 + 10 条测试。
- 验收：`--check` PASS（五表行计数 130/5/5/4/2）；build `Result: Succeeded`；导入 73/73 PASS；`run_tests` `completed=145 failed=0`；`log_scan` `RESULT: 0`；门禁 clean/matches/up to date/retro OK。
- 偏差：生成器修三处（韩文转义、33 token 表头、锚点逐行校验）与测试格式串 `C7595` 一次；无契约偏差。风险：五表无直接读取方源码，语义全部 `not_interpreted`，未接玩法、未重烤 Shipping、未跑 PIE。
- 完整证据见 `Docs/reports/LXJ-654-five-more-tables.md`；NEXT-SESSION 节号由交接生成。
