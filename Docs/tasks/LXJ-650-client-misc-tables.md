# 任务卡：LXJ-650（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`518d10d4`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。

## 唯一目标

把三张尚未接入的客户端权威表接入只读数据层（第 52–54 张）：
`Resource/Client/PlusItemEffect.bin` → `DT_PlusItemEffect`（6 行 × `ItemType` + `ChxName1..20`）、
`Resource/Client/AvatarItemException.bin` → `DT_AvatarItemException`（客户端有效的 19 行：首条优先，丢弃 53226 的重复 Kind=1 行）、
`Resource/SMonsterList.bin` → `DT_SMonsterList`（2 行 × `EntryIndex`/`LeadingValue`/`FileName`），
配套 C++ 只读访问层与自动化测试，不改玩法。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读，不通读历史）
- `Saved/scratch/original_render_audit/GameResourceManager.cpp:1137-1175,1177-1370,3947-4006`
- `Saved/scratch/original_render_audit/AppearanceManager.cpp:136-180,652-763,1323,2381-2418`
- `Tools/authoritative_tables.py` 中 CHX_LIST / TITAN_BREAK_LIST 段落（常量 L2180-2390）
- `Saved/AgentScratch/lxj650_probe.txt`、`lxj650_probe2.txt`、`lxj650_xref.txt`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/PlusItemEffect.csv`、`Assets/Data/plus_item_effect_schema.json`
- `Assets/Data/AvatarItemException.csv`、`Assets/Data/avatar_item_exception_schema.json`
- `Assets/Data/SMonsterList.csv`、`Assets/Data/smonster_list_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJPlusItemEffectTable.h`、`LXJPlusItemEffect.h/.cpp`
- `Source/LingXuJie/LXJAvatarItemExceptionTable.h`、`LXJAvatarItemException.h/.cpp`
- `Source/LingXuJie/LXJSMonsterListTable.h`、`LXJSMonsterList.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ650TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-650-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_PlusItemEffect.uasset`、`DT_AvatarItemException.uasset`、`DT_SMonsterList.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 `Suryundata.bin` 等 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次）。
- 批量资产不得在 GUI 编辑器里做；本表仅 3 个 ≤1404 行资产，按既有 `uepy.sh Tools/authoritative_tables.py` 方式导入。

## 执行步骤

1. 探针复核（已有 `Saved/AgentScratch/lxj650_probe*.txt`）：三表 decode/行/列/重复/引用事实；consumer 证据来自反编译副本。
2. 在 `Tools/authoritative_tables.py` 增加三表常量／loader／render CSV 与 schema／`render_manifest` 条目／`build_outputs`／`status_line`／`check_outputs`／`import_*_table`／`main` 接线；`py Tools/authoritative_tables.py` 写出 CSV/schema/manifest，`--check` PASS。
3. 写 C++ 只读层（`FLXJ*Row : FTableRowBase` + 只读 namespace，查找用 `Equals(..., ESearchCase::CaseSensitive)`）与自动化测试（Table/Reader 各断言行数、锚点行、越界/缺失返回）。
4. 关编辑器 → `bash Tools/build_all.sh --skip-level` → 重启编辑器（`EditorGuard -Action restart`）→ `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 54 张 → `bash Tools/run_tests.sh` 全绿。
5. 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`python Tools/harvest_skill.py --check`；更新 `Docs/AUTHORITATIVE-TABLES.md`、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=... decoded=... blocked=... plus_item_effect_rows=6 avatar_item_exception_rows=19 smonster_list_rows=2

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PlusItemEffect rows=6
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_AvatarItemException rows=19
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SMonsterList rows=2
# 全部 54 张表 PASS

bash Tools/run_tests.sh
# completed=119 failed=0（基线 113 + 新增 PlusItemEffect/AvatarItemException/SMonsterList 的 6 条 Table/Reader 测试 Success）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：三表字节级 decode（sha256、编码、行、CRLF、列数、锚点）与 DataTable 导入行数；C++ 只读访问层断言行数、行名、锚点行与越界语义。
- 盲区：列语义/运行时含义未证（`not_interpreted` 已记）；`SMonsterList` 引用的 `Resource/sBoss001.bin`、`sBoss002.bin` 在客户端不存在；未接入玩法；未重烤 Shipping；未跑 PIE 截图。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用阈值放宽、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第 52–54 张权威表 `Client/PlusItemEffect.bin`（6 行 × `ItemType` + `ChxName1..20`）、`Client/AvatarItemException.bin`（有效 19 行，首条优先丢弃 53226 Kind=1）、`SMonsterList.bin`（2 行 `EntryIndex/LeadingValue/FileName`）→ `/Game/Data/DT_PlusItemEffect`、`DT_AvatarItemException`、`DT_SMonsterList`；C++ 只读层 `LXJPlusItemEffects`、`LXJAvatarItemExceptions`、`LXJSMonsterLists` + 6 条测试；证据见 NEXT-SESSION 692 与 `Docs/reports/LXJ-650-client-misc-tables.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`plus_item_effect_rows=6 avatar_item_exception_rows=19 smonster_list_rows=2`）；`bash Tools/build_all.sh --skip-level` Succeeded（10:51:40 一次通过）；`bash Tools/uepy.sh Tools/authoritative_tables.py` 54/54 PASS（含 3 新表 6/19/2 行；第 1 次 openssl 0xC000013A 瞬时失败后重试成功）；`bash Tools/run_tests.sh` 119/119 PASS；`bash Tools/log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：卡原期望 `completed=117`，实测基线 113 + 新增 6 = 119，验收块已按实测更新；三表列语义 `not_interpreted`；`SMonsterList` 引用的 `sBoss001/2.bin` 在客户端不存在；未接入玩法、未重烤 Shipping、未跑 PIE。
