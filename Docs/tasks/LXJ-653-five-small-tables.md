# 任务卡：LXJ-653（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`f0a592a5`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

把五张已解码、无消费方证据的极小权威表接入只读数据层（第 58–62 张）：`Resource/Client/BRTList_N.bin`（5 行 × 1 列 GBK 文本）、`Resource/Client/WeatherEffect.bin`（2 行 × 1 列 UTF-8 文件名）、`Resource/Client/IllusionMaterial.bin`（2 行 × 6 列）、`Resource/PyogukListInfo.bin`（5 行 × 1 列双整数）、`Resource/hideitemlock.bin`（22 行 × 1 列物品 id）→ 各自 CSV + schema + `/Game/Data/DT_BRTList_N`、`DT_WeatherEffect`、`DT_IllusionMaterial`、`DT_PyogukListInfo`、`DT_HideItemLock`，配套 C++ 只读访问层与 10 条自动化测试（5 表 × Table/Reader），不改玩法。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 694 节（LXJ-652 完成）
- `Saved/AgentScratch/lxj653_probe.py` + `lxj653_probe.txt`（五表 sha256/大小/编码/逐行内容）
- `Tools/authoritative_tables.py` 的 USER_COMMAND_LIST 段（常量 L2800-2863、loader L9281、renderer L14263/14275、manifest L15455/16465、build_outputs L16767/16865/16981、status_line L17000、check_outputs L17062/17574、import L18801、main L18839/18858/18873/18906/19063）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/BRTList_N.csv`、`Assets/Data/WeatherEffect.csv`、`Assets/Data/IllusionMaterial.csv`、`Assets/Data/PyogukListInfo.csv`、`Assets/Data/HideItemLock.csv`
- `Assets/Data/brt_list_n_schema.json`、`weather_effect_schema.json`、`illusion_material_schema.json`、`pyoguk_list_info_schema.json`、`hide_item_lock_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJBRTListNTable.h`、`LXJBRTListN.h/.cpp`、`LXJWeatherEffectTable.h`、`LXJWeatherEffect.h/.cpp`、`LXJIllusionMaterialTable.h`、`LXJIllusionMaterial.h/.cpp`、`LXJPyogukListInfoTable.h`、`LXJPyogukListInfo.h/.cpp`、`LXJHideItemLockTable.h`、`LXJHideItemLock.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ653TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-653-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_*.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次，当前已满，最早一次 10:51:20 滑出窗口后方可关闭）。
- 不把未证实的列语义写成已证实：五表消费方 0 命中，全部列语义 `not_interpreted`；编码必须按源事实（BRTList_N 仅严格 GBK，UTF-8/CP949 严格解码失败；其余 UTF-8）。

## 执行步骤

1. 在 `Tools/authoritative_tables.py` 追加五表常量／loader（严格校验 size/sha/行数/行锚点）/render CSV+schema（含 anchor_rows、provenance、consumer_evidence=0 命中、cross_reference 扫描数）/manifest 条目／manifest scope／build_outputs／status_line／check_outputs／五个 import 函数／main 全部接线。
2. `py Tools/authoritative_tables.py --check`（先写生成）→ `--check` PASS，五表行计数 5/2/2/5/22。
3. 写五个 C++ 表结构 + 只读访问层（`All()`、按 `EntryIndex` / `EntryId` / `ItemId` / `Value1` 查找，大小写敏感）+ `LXJ653TablesTests.cpp`（每表 2 条：行数与锚点、查找命中/缺行）。记录 USTRUCT 类布局变化。
4. 关编辑器（等限流窗口）→ `bash Tools/build_all.sh --skip-level` → `Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 62 张 → `bash Tools/run_tests.sh` 全绿（135/135）→ `bash Tools/log_scan.sh`（RESULT: 0）。
5. 门禁与收尾：`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`、`py Tools/preflight.py`；更新 `Docs/AUTHORITATIVE-TABLES.md`（五十七→六十二张）、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... brt_list_n_rows=5 weather_effect_rows=2 illusion_material_rows=2 pyoguk_list_info_rows=5 hide_item_lock_rows=22

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_BRTList_N rows=5 等五表 PASS；全部 62 张表 PASS

bash Tools/run_tests.sh
# completed=135 failed=0（基线 125 + 五表 10 条）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：五表字节级解码（size/sha/mode/version_base/编码/CRLF/行数/行锚点）、CSV/schema/manifest 一致性、DataTable 导入行数与锚点行、C++ 读取层单元测试。
- 盲区：消费方与运行时语义未证（研究区反编译源码五表关键词 0 命中）；不接玩法、未跑 PIE/Shipping；`WeatherEffect` 引用的 `Snow.chx`/`flower.chx` 在 client 目录不存在；`hideitemlock` 22 个 id 中仅 `35001`/`35002` 命中 ItemList（小呆呆/雷族后裔），其余 20 个未命中；`IllusionMaterial` 的 `arrow_red.tga`/`arrow_blue.tga` 在 client 目录不存在。

## 止损

- 同一验收命令连续两次失败：停下读日志/探针，写卡点报告（证据 + 2–3 个怀疑原因 + A/B 选项），不继续换参数硬试；不把「未跑通」写成「不好使」。
- 编辑器重启被限流：先做不依赖编辑器的步骤（工具/测试/文档草稿），到窗口后再关。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION + current.json + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（RESULT: 0）、`py Tools/preflight.py`（PREFLIGHT: ready）、`bash Tools/audit_tooling.sh`（RESULT: clean）。

## 结果（≤5 行）

- 完成：五张极小表 BRTList_N(5)/WeatherEffect(2)/IllusionMaterial(2)/PyogukListInfo(5)/hideitemlock(22) → 五个 CSV/schema + `/Game/Data/DT_*` 官方 UDataTable；C++ 只读层五组 + 10 条测试。
- 验收：`--check` PASS（五表行计数 5/2/2/5/22）；build `Result: Succeeded`；导入 62/62 PASS；`run_tests` `completed=135 failed=0`；`log_scan` `RESULT: 0`；门禁 clean/matches/up to date/retro OK。
- 偏差：生成器占位符一次报错已改 token 替换后通过；无其他偏差。风险：五表消费方 0 命中，语义全部 `not_interpreted`，未接玩法、未重烤 Shipping、未跑 PIE。
- 完整证据见 `Docs/reports/LXJ-653-five-small-tables.md`；NEXT-SESSION 第 695 节。
