# 任务卡：LXJ-647（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`4896d8d5`（LXJ-646 工作提交）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `Resource/Client/ModList_M.bin`、`ModList_W.bin`（CMHFile version base `20230131`，`aes-256-ecb-zero-key`，源 13310 B → 解码 13290 B / 13710 B → 13681 B，严格 CP949）与 `ModList_T.bin`（`20040308`，`simple`，660 B → 646 B）三份"模型文件顺序表"冻结为：
- `Assets/Data/ModListM.csv`、`ModListW.csv`、`ModListT.csv`（3 列 `Name,EntryIndex,ModFile`，行名 = 十进制 0 基 `EntryIndex`：M/W 为 `0..854`，T 为 `0..41`）；
- `Assets/Data/mod_list_m_schema.json`、`mod_list_w_schema.json`、`mod_list_t_schema.json`（含头行 chx / 声明数 / 源格式 / 统计 / 锚点 / `not_interpreted`）；
- 官方 `UDataTable` 资产 `/Game/Data/DT_ModListM`、`DT_ModListW`、`DT_ModListT`（共享 `FLXJModListRow : FTableRowBase`：`EntryIndex` int32、`ModFile` FString；855 / 855 / 42 行）；
- 只读 C++ 访问 `LXJModLists::All(ELXJModListKind)`（按 `EntryIndex` 升序）与 `LXJModLists::FindByIndex(ELXJModListKind, int32)`，`ELXJModListKind { Male, Female, Titan }`。

证据（`measured`，`Saved/AgentScratch/lxj647_probe.txt`、`lxj647_anchors.txt`）：
- `ModList_M.bin`：源 sha256 `9fb6e67701007ae52407c580bcf4950da9549f07b7230b971060a9aee9a81434`，解码 `9958d4e773fd5ebf1734a5890dd913f7e68dba748708553b101a4f84c28222c8`；857 行 = 头行 `man.chx` + 声明数 `855` + 855 条目（CRLF×856，无尾换行）；条目 0 `11000.mod`，条目 854 `m_weapon_02_amgi.mod`。
- `ModList_W.bin`：源 sha256 `1426a36f283ae87ade367d3e52aa8fa41ff252192c366edd8d92b9b3d3cff05a`，解码 `37aa045e82c1ec348d9a0afe47f96a8cc8c2393c1cb9724fb487754c2d294bdc`；头行 `woman.chx` + `855` + 855 条目；条目 0 `w11000.mod`，条目 854 `w_weapon_02_amgi.mod`。
- `ModList_T.bin`：源 sha256 `525e189a93402d875bc650a38c52c42af8d4f3c6e3a2c59df8f2eaeb4f981634`，解码 `78b934564d9bd4785684ea5058c515c537e3b868297a539115952cb4c58e0989`；头行 `titan_a1.chx` + `42` + 42 条目；条目 0 `T_Wa_v1.MOD`，条目 41 `T_Wm_v3.MOD`。
- M/W：无空条目/无空格/无制表符；长度 5..32；扩展名统计 `.mod` 457（M）/444（W）、`.MOD` 333/346、`.chr` 16、`.chx` 33、无扩展 16（全是 `local`）；distinct exact = distinct lower = 826；重复组 9（38 行，最大 16：`local` 出现在 384..399；`260.mod`/`w260.mod` 260..266 共 7 次；`chrong_M.MOD`/`chrong_W.MOD` 367/546/547 共 3 次；余 6 组各 2 次）。T：无重复，42 distinct，全 `.MOD`，长度 11..18。
- xref（client + `.scratch/lunaref_utf8` 5147 文件 / 2525423033 B）：`ModList_M`/`_W`/`_T` 字面 0 命中；`ModList` 仅 1 处命中 `.scratch/lunaref_utf8/_Client_LUNA_MHMap.cpp.txt`（`m_ModFileList[RaceType_Elf][GENDER_MALE]`、`ModFile[PartModelNum]`、`PartModelNum = ITEMMGR->GetItemInfo(...)->Part3DModelNum`）；无 `MOD_LIST` 定义/加载代码。
- 工程资料：`Docs/DECISIONS.md` D27 记 `ItemList.col32 → ModList_性别[col32]`、ModList 按声明数读取、旧口径男女各 954 项（本表实测 855，不是 954）；已接入 `DT_Item` 的 `ModelIndex` 实测 0..854（900+ 行非空）。运行时语义仍是候选，不写进玩法。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-646）
- `Tools/authoritative_tables.py`（`PET_SPEECH_LIST_*`、`load_pet_speech_list`、`render_pet_speech_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_pet_speech_list_table`、`main`）
- `Source/LingXuJie/LXJPetSpeechListTable.h`、`LXJPetSpeechList.h/.cpp`、`Private/Tests/LXJPetSpeechListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-646-pet-speech-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/ModListM.csv`、`Assets/Data/ModListW.csv`、`Assets/Data/ModListT.csv`
- `Assets/Data/mod_list_m_schema.json`、`Assets/Data/mod_list_w_schema.json`、`Assets/Data/mod_list_t_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJModListTable.h`、`Source/LingXuJie/LXJModList.h`、`Source/LingXuJie/LXJModList.cpp`
- `Source/LingXuJie/Private/Tests/LXJModListTests.cpp`
- `Docs/tasks/LXJ-647-mod-list.md`、`Docs/reports/LXJ-647-mod-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 `ModList_M/W/T` 接入玩法/角色装配/武器模型加载；`EntryIndex`/`ModFile` 的运行时语义只是候选，不当作已证语义；不改原型玩法数值、HUD、关卡与已接入的四十张表的行为。
- 不改 `ItemList.col32`（`DT_Item.ModelIndex`）的既有含义；旧口径 954 不回退。
- 不重烤 Shipping；不扩到其它表（TitanBreakList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJModListRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `MOD_LIST_*` 常量（spec 三份：M/W/T）、`load_mod_list(spec)`（`decode_record` 校验 + mode/version_base 校验 + strict CP949 重编码 + CRLF/无尾换行/头行/声明数/条目 token 校验 + 统计）、`render_mod_list_csv(spec, entries)` / `render_mod_list_schema(spec, entries, provenance, csv_text, stats)`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_mod_list_table(spec)` / `main`；纯 py 写盘并 `--check`。
2. C++：`LXJModListTable.h`、`LXJModList.h/.cpp`、`Private/Tests/LXJModListTests.cpp`（`LingXuJie.ModList.Table` / `.Reader`）。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-647-mod-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入四十三张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj647_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# ModListM : 855 rows, EntryIndex 0..854, head man.chx, 9 duplicate groups (38 rows), extensions .mod=457 .MOD=333 .chr=16 .chx=33 none=16
# ModListW : 855 rows, EntryIndex 0..854, head woman.chx, 9 duplicate groups (38 rows), extensions .mod=444 .MOD=346 .chr=16 .chx=33 none=16
# ModListT : 42 rows, EntryIndex 0..41, head titan_a1.chx, 0 duplicate groups (0 rows), extensions .MOD=42
# AUTHORITATIVE_TABLES: PASS ... mod_list_m_rows=855 mod_list_w_rows=855 mod_list_t_rows=42
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ModListM rows=855
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ModListW rows=855
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ModListT rows=42
bash Tools/run_tests.sh
# completed=105 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：三文件解码可复现（源/解码 sha256 冻结）、头行/声明数/条目结构校验（声明数 = 条目数，M/W 855、T 42）、CRLF 与无尾换行校验、3 列落 CSV/schema/DataTable/C++ 读取、锚点行全字段（M/W/T 各 0、1、854 或 41）、重复保留与大小写原样、全量扩展名统计、`not_interpreted` 台账。
- 盲区：**没有找到 `ModList_M/W/T` 字面的消费方**（xref 0 命中）；仅 lunaref 有 `ModFile[PartModelNum]` 使用点，未找到 `MOD_LIST` 定义/加载代码；`EntryIndex`/`ModFile` 的运行时语义与条目是否存在磁盘文件未作为行为断言；未接玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj647_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj647_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第 41–43 张权威表 `client/Resource/Client/ModList_M/W/T.bin` → `/Game/Data/DT_ModListM/W/T`（855 / 855 / 42 行 × 3 CSV 列，行名=十进制 0 基 EntryIndex）；完整证据见 NEXT-SESSION 第 689 节与 `Docs/reports/LXJ-647-mod-list.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`mod_list_m_rows=855 mod_list_w_rows=855 mod_list_t_rows=42`）；`uepy.sh` 43/43 导入 PASS（DT_ModListM/W/T）；`run_tests.sh` 105/105 PASS；`log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：首次测试失败：测试用默认忽略大小写的 TMap/TSet<FString> 把 `.mod`/`.MOD` 合并（790=457+333），改显式 `ESearchCase::CaseSensitive` 比较后修复；Live Coding 内存补丁对第二进程 `run_tests.sh` 不可见，须磁盘重建（关编辑器 → `build_all.sh --skip-level` → 重启）后 105/105 通过。
- 提交：工作提交见 NEXT-SESSION 第 689 节；指针提交更新 `Docs/workflow/current.json`。
