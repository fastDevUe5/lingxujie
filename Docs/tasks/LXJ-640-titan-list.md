# 任务卡：LXJ-640（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`60fedeeb`（LXJ-639 收尾指针，工作提交 `e794a6f4`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/TitanList.bin`（CMHFile base `20040308`，simple 解码，源 6223 B → 解码 6209 B，严格 CP949 且重编码逐字节相等，21 行 = 头行 `20` + 20 数据行 × 97 个 tab 分隔 token，CRLF × 20、无尾换行）冻结为 `Assets/Data/TitanList.csv` + `Assets/Data/titan_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_TitanList`（`FLXJTitanListRow : FTableRowBase`，20 行，行名 = 十进制 `EntryId` 1..20），并提供只读 C++ 访问 `LXJTitanLists::All()`（`EntryId` 升序）与 `FindByEntryId(int32)`。按 `AvatarEquip`（LXJ-638）「全列落表、语义不解释」先例，把 94 列全部以字面值暴露：`EntryId`（列 0）/`DisplayName`（列 1 韩文 CP949）/`ChxName`（列 2 恒 `titan_b.chx`）/`ModName`（列 3 恒 `t_bone_h01_lod2.mod`）/列 4、35、66 是字面 `#` 分隔符（不是字段）/列 5..34、36..65、67..96 三个连续 30 列块共 90 个整数字面量落为 `Value1..Value90`（块 1 = `Value1..Value30`，块 2 = `Value31..Value60`，块 3 = `Value61..Value90`）。

证据（`measured`，`Saved/AgentScratch/lxj640_probe.py` / `lxj640_gen.py` / `lxj640_titan_stats.py` / `lxj640_xref.py` 实测）：
源 sha256 `5700c840adade7e77325ac2eec98d44c89591bffe9d2be65801976ff0c65332d`、解码 sha256 `461df20ab5be798eb97adaf2214a17445a4f47a174653efd4f64eab71ba5c823`（6209 B，21 行 = 头行 `20` + 20 数据行，每行 97 个 token，CRLF × 20，无尾换行，无表头行以外的注释）。
- `c0 EntryId`：1..20 共 20 个连续、互异；行名 = 十进制 `EntryId`。
- `c1 DisplayName`：韩文（CP949）20 个互异值，长度 2..6 字（1 브론즈、2 실버、4 크리스탈、13 레드、20 가이아）。
- `c2 ChxName`：20/20 恒 `titan_b.chx`；study `extracted/Titan/titan_b.chx` 30370 B，精确大小写存在。
- `c3 ModName`：20/20 恒 `t_bone_h01_lod2.mod`；study `extracted/Titan/t_bone_h01_lod2.mod` 3148 B，精确大小写存在。
- `c4/c35/c66`：字面 `#` 分隔符 20/20；不落字段。
- `c5..c34`（`Value1..30`）、`c36..c65`（`Value31..60`）、`c67..c96`（`Value61..90`）：90 个整数裸字面量（允许负数、无 `+`）；最大值 3420000；块 1 在 `EntryId` 4、8、12、16、20 全零；`Value1..90` 语义全部 `not_interpreted`。
- 三块逐列 distinct 数：块 1 `[10,5,5,5,2,5,5,6,6,6,14,14,4,1,1,4,1,1,1,1,1,1,1,1,1,1,1,12,10,10]`；块 2 `[11,4,4,4,1,4,6,8,8,8,18,19,5,1,1,5,1,1,1,1,1,1,1,1,1,1,1,15,20,10]`；块 3 `[11,4,4,4,1,4,6,8,8,8,17,18,5,1,1,5,1,1,1,1,1,1,1,1,1,1,1,16,19,10]`。
- 块间关系：块 1 ≤ 块 2 的位置 0..27 全 20/20、位置 28 5/20、位置 29 17/20；块 2 ≤ 块 3 的位置 0..27 全 20/20、位置 28 0/20、位置 29 5/20；块 2 与块 3 相等单元 471/600，前 6 个位置 20/20（120/120）。
- 5 个锚点行（94 字段全值，实测）：见 `Assets/Data/TitanList.csv` 行名 `1,2,4,13,20` 与测试 `LXJTitanListTests.cpp`。
- 消费方：`client` + `.scratch/lunaref_utf8` 扫描 5139 文件、628370016 B，`TitanList` / `titan_b.chx` / `t_bone_h01_lod2.mod` 0 命中；无读取方证据，94 列语义均未证，全部写 `not_interpreted`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 681 节）
- `Tools/authoritative_tables.py`（`TACTIC_START_INFO_*`、`load_tactic_start_info`、`render_tactic_start_info_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_tactic_start_info_table`、`main`）
- `Source/LingXuJie/LXJTacticStartInfoTable.h`、`LXJTacticStartInfo.h/.cpp`、`Private/Tests/LXJTacticStartInfoTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-639-tactic-start-info.md`、`Docs/tasks/LXJ-639-tactic-start-info.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TitanList.csv`、`Assets/Data/titan_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTitanListTable.h`、`Source/LingXuJie/LXJTitanList.h`、`Source/LingXuJie/LXJTitanList.cpp`
- `Source/LingXuJie/Private/Tests/LXJTitanListTests.cpp`
- `Docs/tasks/LXJ-640-titan-list.md`、`Docs/reports/LXJ-640-titan-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `TitanList.bin` 接入玩法/泰坦/技能/UI 系统；不把 `Value1..Value90` 解释为已验证数值；不改原型玩法数值、HUD、关卡与已接入三十三张表的行为。
- 不重烤 Shipping；不扩到其它表（TowerOfHonorInfo / ItemMixList / TitanMixList / FlagNpcInfo 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJTitanListRow`；重启限流 3 次/60 分钟，先查 `py Tools/editor_restart.py --status`；最近 close 05:00:03 → 解锁 06:00:03，逐条滑出 L174）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`TITAN_LIST_*` 常量（SOURCE `Resource/TitanList.bin`/ROWS=20/SOURCE_LINES=21/SOURCE_COLUMNS=97/HEADER `20`/TABLE_NAME `DT_TitanList`/CSV_COLUMNS `Name,EntryId,DisplayName,ChxName,ModName,Value1..Value90`/ENCODING `cp949`/VERSION_BASE 20040308/MODE `simple`/BLOCK_WIDTH=30/BLOCK_COUNT=3/BLOCK1_ALL_ZERO_IDS=(4,8,12,16,20)/ANCHORS{1,2,4,13,20}/FIELDS/CANDIDATE_NOTES/NOT_INTERPRETED）、`load_titan_list()`（strict CP949 + 重编码相等、头行 = `20`、CRLF × 20 无尾换行、21 行 × 97 token、列 4/35/66 == `#`、列 1..3 字符串非空且无首尾空白、整数字面量逐列正则 `-?(0|[1-9][0-9]*)` 且重编码 == 原 token、三块切片 parts[5:35]/parts[36:66]/parts[67:97]、EntryId 1..20 行序一致、DisplayName 20 distinct 且 2..6 字、ChxName/ModName 常量、磁盘 exact-case + 文件大小、5 锚点行全 94 字段相等、块 1 全零行 == (4,8,12,16,20)、块 2==块 3 前 6 位 120/120 全相等；provenance/stats）、`render_titan_list_csv()`、`render_titan_list_schema()`，接入 `render_manifest`（scope + `titan_list` 段）/ `build_outputs` / `status_line`（`titan_list_rows=20`）/ `check_outputs`（`TitanList : 20 rows, EntryId 1..20, 20 names, chx titan_b.chx, mod t_bone_h01_lod2.mod, Value 3x30, max 3420000, block1 all-zero rows 4,8,12,16,20, block2==block3 lead 1/1/1/1/1/1, block2==block3 equal cells 471/600, model files 2/2 (exact case 2/2)`）/ `import_titan_list_table`（`FLXJTitanListRow`，锚点行 1/2/4/13/20）/ `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJTitanListTable.h`（`FLXJTitanListRow`：94 个 UPROPERTY：`EntryId, DisplayName, ChxName, ModName, Value1..Value90`）、`LXJTitanList.h/.cpp`（弱缓存 + 缺表报一次 + `All()` EntryId 升序 + `FindByEntryId()`）、`Private/Tests/LXJTitanListTests.cpp`（`LingXuJie.TitanList.Table`：20 行 + 行名=十进制 EntryId + 5 锚点行 × 94 字段 + DisplayName 20 值 + ChxName/ModName 常量 + 最大值 3420000 + 块 1 全零行 5 行 {4,8,12,16,20} + 块 2==块 3 相等单元 471 + 前 6 位 120 + 越界行名 0/21；`LingXuJie.TitanList.Reader`：`All()` 20 条升序 + 5 锚点 + `FindByEntryId` 命中全部 + 未命中 0/21/-1）。
3. 等限流解锁（≥06:00:03）→ `py Tools/editor_restart.py --action close --reason "LXJ-640 class layout: new FLXJTitanListRow USTRUCT for DT_TitanList"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_TitanList` 并核对前三十三张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-640-titan-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十四张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj640_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TitanList : 20 rows, EntryId 1..20, 20 names, chx titan_b.chx, mod t_bone_h01_lod2.mod, Value 3x30, max 3420000, block1 all-zero rows 4,8,12,16,20, block2==block3 lead 1/1/1/1/1/1, block2==block3 equal cells 471/600, model files 2/2 (exact case 2/2)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tactic_start_info_rows=17 titan_list_rows=20
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanList rows=20
bash Tools/run_tests.sh
# completed=91 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`TitanList.bin` 解码逐字节可复现（源/解码 sha256 冻结、simple 解码、strict CP949 重编码相等）、21 行 × 97 token 完整解析（头行 `20`；列 4/35/66 字面 `#`）、94 列逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 20 无尾换行、EntryId 1..20 连续升序、行名 = 十进制 EntryId、DisplayName 20 distinct 2..6 韩文字符、ChxName/ModName 常量且磁盘文件 2/2 精确大小写存在、块 1 全零行 {4,8,12,16,20}、最大值 3420000、块 2==块 3 相等单元 471/600 且前 6 位 120/120、5 锚点行 × 94 字段；`not_interpreted` 台账。
- 盲区：**没有找到读取 `TitanList.bin` 的反编译源码/文档**（扫描 0 命中）；94 列语义、单位全部未证；两个模型文件只验证文件名大小写与大小存在、未证明被谁加载；玩法/泰坦/技能/UI 系统未回接；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj640_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj640_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 `git log`（NEXT-SESSION 第 682 节指针）。
- 验收 PASS：`--check` `titan_list_rows=20`；`uepy` `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanList rows=20`（34/34）；`run_tests` `completed=91 failed=0`；`log_scan` `RESULT: 0`；`preflight` `PREFLIGHT: ready`。
- 偏差：`TITAN_LIST_FIELDS` 的 Value 源列号首版错位，已修正重算。风险/盲区：无消费方证据，94 列语义未证。
- 证据：`Docs/reports/LXJ-640-titan-list.md`、NEXT-SESSION 第 682 节。
