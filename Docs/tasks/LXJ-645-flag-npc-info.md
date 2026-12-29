# 任务卡：LXJ-645（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`eed80990`（LXJ-644 收尾指针，工作提交 `682ed011`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/FlagNpcInfo.bin`（CMHFile version base `20040308`，simple 解码，源 80 B → 解码 66 B，严格 UTF-8，17 行 CRLF、无尾换行，2 个 `#` 区块各 7 个单整数行）冻结为 `Assets/Data/FlagNpcInfo.csv` + `Assets/Data/flag_npc_info_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_FlagNpcInfo`（`FLXJFlagNpcInfoRow : FTableRowBase`，2 行），并提供只读 C++ 访问 `LXJFlagNpcInfos::All()`（源顺序）与 `FindByKey(const FString&)`（`GTDAY_FLG` / `SGDAY_FLG`，大小写敏感）。

证据（`measured`，`Saved/AgentScratch/lxj645_probe.txt`、`lxj645_xref.txt`）：
- 解码原文（CRLF）：`#GTDAY_FLG\r\n3\r\n1\r\n1\r\n1\r\n2\r\n0\r\n0\r\n\r\n#SGDAY_FLG\r\n3\r\n1\r\n1\r\n2\r\n2\r\n2\r\n3`。
- 源 sha256 `a3fdb4dbeca6fcbe63668fa6af3d0bd1cc89cb456071f2f3fbae26738454ce7c`；解码 sha256 `9d0cf1ecaa73b7026fdd23c53dcac725c6ada2b8b4d6d4bac6eac6a6c74dcdc1`。
- 区块 1 `#GTDAY_FLG` → `(3, 1, 1, 1, 2, 0, 0)`；区块 2 `#SGDAY_FLG` → `(3, 1, 1, 2, 2, 2, 3)`；两区块间恰有 1 个空行；无表头、无注释、无尾换行。
- xref：client + `.scratch/lunaref_utf8` 5139 文件 / 628370016 B，对 FlagNpcInfo / FlagNpc / flagnpc / GTDAY_FLG / SGDAY_FLG / GTDAY / SGDAY / DAY_FLG 全部 0 命中（无消费方）。
- CSV 10 列：`Name,Key,Value1,Value2,Value3,Value4,Value5,Value6,Value7`；行名 = 区块名去 `#`（Key 同值）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-644，第 686 节）
- `Tools/authoritative_tables.py`（`FULL_MOON_RATE_*`、`load_full_moon_rate`、`render_full_moon_rate_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_full_moon_rate_table`、`main`）
- `Source/LingXuJie/LXJFullMoonRateTable.h`、`LXJFullMoonRate.h/.cpp`、`Private/Tests/LXJFullMoonRateTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-644-item-mix-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/FlagNpcInfo.csv`、`Assets/Data/flag_npc_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJFlagNpcInfoTable.h`、`Source/LingXuJie/LXJFlagNpcInfo.h`、`Source/LingXuJie/LXJFlagNpcInfo.cpp`
- `Source/LingXuJie/Private/Tests/LXJFlagNpcInfoTests.cpp`
- `Docs/tasks/LXJ-645-flag-npc-info.md`、`Docs/reports/LXJ-645-flag-npc-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 `FlagNpcInfo.bin` 接入玩法/NPC 刷新/日程/活动；不把 `GTDAY_FLG`/`SGDAY_FLG` 和 `Value1..Value7` 的名字当作已证语义；不改原型玩法数值、HUD、关卡与已接入的三十八张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / ModList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJFlagNpcInfoRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `FLAG_NPC_INFO_*` 常量、`load_flag_npc_info()`（`decode_record` 校验 + strict UTF-8 + CRLF/行数/区块结构/7 值校验）、`render_flag_npc_info_csv/schema`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_flag_npc_info_table` / `main`；纯 py 写盘并 `--check`。
2. C++：`LXJFlagNpcInfoTable.h`、`LXJFlagNpcInfo.h/.cpp`、`Private/Tests/LXJFlagNpcInfoTests.cpp`（`LingXuJie.FlagNpcInfo.Table` / `.Reader`）。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-645-flag-npc-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十九张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj645_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# FlagNpcInfo : 2 rows, Key GTDAY_FLG/SGDAY_FLG, value1..7 ...
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... flag_npc_info_rows=2 item_mix_list_rows=65312
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FlagNpcInfo rows=2
bash Tools/run_tests.sh
# completed=101 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：解码可复现（源/解码 sha256 冻结、strict UTF-8 重编码相等）、17 行/2 区块/每区块 7 整数结构、10 列落 CSV/schema/DataTable/C++ 读取、2 区块全字段锚点、`not_interpreted` 台账。
- 盲区：**没有找到读取 `FlagNpcInfo.bin` 的消费方**（xref 0 命中）；`GTDAY_FLG`/`SGDAY_FLG` 与 `Value1..Value7` 的运行时语义只是候选标签，未证；未接玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj645_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj645_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第三十九张权威表 `client/Resource/FlagNpcInfo.bin` → `/Game/Data/DT_FlagNpcInfo`（2 行 × 10 CSV 列，行名 `GTDAY_FLG`/`SGDAY_FLG`，Value1..7 字面整数）；完整证据见 NEXT-SESSION 第 687 节与 `Docs/reports/LXJ-645-flag-npc-info.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`flag_npc_info_rows=2`）；`uepy.sh` 39/39 导入 PASS（`DT_FlagNpcInfo rows=2`）；`run_tests.sh` 101/101 PASS；`log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：无偏差，一次通过；Key/Value 语义与消费方全部 `not_interpreted`；未接玩法/UI、未重烤 Shipping、未跑 PIE。
- 提交：工作提交见 NEXT-SESSION 第 687 节；指针提交更新 `Docs/workflow/current.json`。
