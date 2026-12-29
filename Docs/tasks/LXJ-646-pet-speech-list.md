# 任务卡：LXJ-646（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`8f2a2041`（LXJ-645 收尾指针，工作提交 `8e3b6aaf`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `Resource/Client/PetSpeechList.bin`（CMHFile version base `20150413`，`aes-256-ecb-zero-key`，源 14846 B → 解码 14826 B，严格 GBK，689 行 CRLF、无尾换行，每行 2 个 tab token：规范十进制 `SpeechId` 1..762 与双引号包裹的台词文本）冻结为 `Assets/Data/PetSpeechList.csv` + `Assets/Data/pet_speech_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_PetSpeechList`（`FLXJPetSpeechListRow : FTableRowBase`，689 行），并提供只读 C++ 访问 `LXJPetSpeechLists::All()`（按 SpeechId 升序）与 `FindBySpeechId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj646_probe.txt`、`lxj646_probe2.txt`、`lxj646_probe3.txt`）：
- 源 sha256 `a7d488ea590d99c00aeb4b9d2bbaa7070b1a3d38ce6bcfe64dfcbdf9ea0bf1b8`；解码 sha256 `0857bf1e2d4d9c4d1a9b4430fc55ffb8c568394d9e3b7ebc6de3ff5f6009075e`。
- 689 个数据行；`SpeechId` 1..762 共 689 个不同值、严格升序，缺 73 个 id（7 段缺口：506-520、526-540、546-550、556-560、571-585、588-590、596-610）。
- 台词：660 个不同文本，长度 2..20，15 行含英文逗号，17 个文本重复出现（最多 5 次）；无文本内双引号（`quoted_text_rows=689`, `inner_quote_rows=0`）。
- xref：client + `.scratch/lunaref_utf8` 5139 文件 / 628370016 B，对 PetSpeechList / PetSpeech / petspeech / Pet_Speech 全部 0 命中（无消费方）。
- CSV 3 列：`Name,SpeechId,SpeechText`；行名 = `SpeechId` 的十进制字符串；`SpeechText` 存 token 1 双引号内的原文。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-645）
- `Tools/authoritative_tables.py`（`FLAG_NPC_INFO_*`、`load_flag_npc_info`、`render_flag_npc_info_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_flag_npc_info_table`、`main`）
- `Source/LingXuJie/LXJFlagNpcInfoTable.h`、`LXJFlagNpcInfo.h/.cpp`、`Private/Tests/LXJFlagNpcInfoTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-645-flag-npc-info.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/PetSpeechList.csv`、`Assets/Data/pet_speech_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJPetSpeechListTable.h`、`Source/LingXuJie/LXJPetSpeechList.h`、`Source/LingXuJie/LXJPetSpeechList.cpp`
- `Source/LingXuJie/Private/Tests/LXJPetSpeechListTests.cpp`
- `Docs/tasks/LXJ-646-pet-speech-list.md`、`Docs/reports/LXJ-646-pet-speech-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 `PetSpeechList.bin` 接入玩法/宠物系统/对话；`SpeechId`/`SpeechText` 的运行时语义只是候选标签，不当作已证语义；不改原型玩法数值、HUD、关卡与已接入的三十九张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / ModList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJPetSpeechListRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `PET_SPEECH_LIST_*` 常量、`load_pet_speech_list()`（`decode_record` 校验 + strict GBK 重编码 + CRLF/行数/2 token/双引号/规范十进制 id 校验 + 统计），`render_pet_speech_list_csv/schema`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_pet_speech_list_table` / `main`；纯 py 写盘并 `--check`。
2. C++：`LXJPetSpeechListTable.h`、`LXJPetSpeechList.h/.cpp`、`Private/Tests/LXJPetSpeechListTests.cpp`（`LingXuJie.PetSpeechList.Table` / `.Reader`）。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-646-pet-speech-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入四十张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj646_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# PetSpeechList : 689 rows, SpeechId 1..762 distinct 689 missing 73, texts 660 distinct, length 2..20, 15 with comma, 17 duplicated texts (max 5)
# AUTHORITATIVE_TABLES: PASS ... pet_speech_list_rows=689
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetSpeechList rows=689
bash Tools/run_tests.sh
# completed=103 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：解码可复现（源/解码 sha256 冻结、strict GBK 重编码相等）、689 行/2 token/带引号文本结构、3 列落 CSV/schema/DataTable/C++ 读取、8 行锚点全字段、全量 id 缺口/文本统计、`not_interpreted` 台账。
- 盲区：**没有找到读取 `PetSpeechList.bin` 的消费方**（xref 0 命中）；`SpeechId`/`SpeechText` 的运行时语义未证；未接玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj646_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj646_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第四十张权威表 `client/Resource/Client/PetSpeechList.bin` → `/Game/Data/DT_PetSpeechList`（689 行 × 3 CSV 列，行名=十进制 SpeechId 1..762，缺 73 个分成 7 段，SpeechText 660 个互异）；完整证据见 NEXT-SESSION 第 688 节与 `Docs/reports/LXJ-646-pet-speech-list.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`pet_speech_list_rows=689`）；`uepy.sh` 40/40 导入 PASS（`DT_PetSpeechList rows=689`）；`run_tests.sh` 103/103 PASS；`log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：无偏差，一次通过；SpeechId/SpeechText 语义与消费方全部 `not_interpreted`；未接玩法/UI、未重烤 Shipping、未跑 PIE。
- 提交：工作提交见 NEXT-SESSION 第 688 节；指针提交更新 `Docs/workflow/current.json`。
