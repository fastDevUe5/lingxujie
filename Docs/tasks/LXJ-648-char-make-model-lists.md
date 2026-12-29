# 任务卡：LXJ-648（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`1e16ae28`（LXJ-647 指针提交）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `Resource/Client/` 的 5 份角色创建/体型模型列表冻结为权威表（第 44–48 张，只读数据层）：
- `FaceList_M.bin` / `FaceList_W.bin`（CMHFile version base `20040308`，`simple`，131 B → 117 B，严格 CP949，10 个 CRLF 行、末尾有空行）→ `Assets/Data/FaceListM.csv` / `FaceListW.csv`（3 列 `Name,EntryIndex,ModFile`，行名 = 十进制 0 基 `EntryIndex` `0..7`）+ `face_list_m_schema.json` / `face_list_w_schema.json` + `/Game/Data/DT_FaceListM` / `DT_FaceListW`。
- `HairList_M.bin` / `HairList_W.bin`（同上，132 B → 118 B，9 个 CRLF 行、无尾换行）→ `Assets/Data/HairListM.csv` / `HairListW.csv` + `hair_list_m_schema.json` / `hair_list_w_schema.json` + `/Game/Data/DT_HairListM` / `DT_HairListW`。
- `PhysiqueHairList.bin`（`20230131`，`aes-256-ecb-zero-key`，1758 B → 1735 B，严格 CP949，193 个 CRLF 行、无尾换行、每行 2 个 tab token）→ `Assets/Data/PhysiqueHairList.csv`（4 列 `Name,EntryIndex,Gender,ItemId`，行名 `0..192`）+ `physique_hair_list_schema.json` + `/Game/Data/DT_PhysiqueHairList`。
- C++ 只读层：`LXJCharMakeListTable.h`（`FLXJCharMakeListRow { EntryIndex, ModFile }`，四表共用）+ `LXJCharMakeList.h/.cpp`（`LXJCharMakeLists::All(ELXJCharMakeListKind)` / `FindByIndex`，`FaceMale/FaceFemale/HairMale/HairFemale`）；`LXJPhysiqueHairListTable.h`（`FLXJPhysiqueHairListRow { EntryIndex, Gender, ItemId }`）+ `LXJPhysiqueHairList.h/.cpp`（`LXJPhysiqueHairLists::All()` / `FindByIndex`）。
- 4 条新测试：`LingXuJie.CharMakeList.Table`、`LingXuJie.CharMakeList.Reader`、`LingXuJie.PhysiqueHairList.Table`、`LingXuJie.PhysiqueHairList.Reader`。

证据（`measured`，探针已跑）：
- FaceList：`FaceListM` 条目 0/1/7 = `M_face01.MOD` / `M_face02.MOD` / `M_face08.MOD`；`FaceListW` = `W_face01.MOD` / `W_face02.MOD` / `W_face08.MOD`；各 8 条，长度 12，全 `.MOD`，distinct 8。
- HairList：`HairListM` 条目 0..7 = `M_hair01.MOD` `M_Hair02.MOD` `M_Hair03.MOD` `M_Hair04.MOD` `M_Hair05.MOD` `M_Hair_11.MOD` `M_Hair_12.MOD` `M_Hair_13.MOD`；`HairListW` 条目 0..7 = `w_hair01.MOD` `W_hair02.MOD` `W_hair03.MOD` `w_hair04.MOD` `W_hair05.MOD` `W_hair_11.MOD` `W_hair_12.MOD` `W_hair_13.MOD`；各 8 条，长度 12..13，大小写原样。
- PhysiqueHairList：193 行；Gender 0 块 = 行 0..97（98 行），Gender 1 块 = 行 98..192（95 行）；ItemId 5 位，104 个 distinct，51178..65334，193/193 命中 `DT_Item.ItemId`，无重复 (Gender, ItemId) 对；锚点 (0,0,51178)、(1,0,51180)、(97,0,65334)、(98,1,51180)、(99,1,59510)、(192,1,65334)。
- xref（client 5031 文件 2523792160 B + `.scratch/lunaref_utf8` 116 文件 1630873 B = 5147 文件 / 2525423033 B）：5 个字面名（PhysiqueHairList / FaceList_M/W / HairList_M/W）0 命中；裸 `FaceList` 命中 4 个客户端 DLL 与 7 个反编译渲染文本（face_group/facegroup）。**消费方证据在工程自己的反编译副本里（不在上述扫描目录）**：`Saved/scratch/original_render_audit/GameResourceManager.cpp:2987` `LoadFaceModFileList` / `:3112` `LoadHairModFileList` 打开 `Resource/Client/FaceList_M/W.bin`、`HairList_M/W.bin`，先 `GetDword()` 读数量、再逐个 `GetString()` 填 `ModFile[]`；`AppearanceManager.cpp:73-74` 加载两表、`:235-236` 按性别选表、`:285`/`:320` `ChangePart(eAppearPart_Hair, ...ModFile[hair])`、`:539`/`:801` `pFace->Init(...ModFile[face],...)`（边界回落/断言见 `:240-241`、`:537-538`、`:798-799`）；`Saved/AgentScratch/lunaref_full` 与 `original_render_audit` 搜 `PhysiqueHairList` 0 命中（`Physique` 命中都是渲染/骨骼同名无关符号）。
- 引擎源码核对：`C:\Program Files\Epic Games\UE_5.8\Engine\Source\Runtime\Engine\Private\DataTableCSV.cpp:249-254` 空串走 `DataTableUtils::AssignStringToProperty` → `FProperty::ImportText_Direct`；`UDataTable::FindRow` 与 `FString::operator==` 默认忽略大小写（测试须显式 `ESearchCase::CaseSensitive`，LXJ-632/LXJ-647 教训）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-647）
- `Tools/authoritative_tables.py`（`CHAR_MAKE_LIST_*`、`PHYSIQUE_HAIR_LIST_*`、`load_char_make_list`、`load_physique_hair_list`、`render_char_make_list_*`、`render_physique_hair_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_char_make_list_table`、`import_physique_hair_list_table`、`main`）
- `Source/LingXuJie/LXJModListTable.h`、`LXJModList.h/.cpp`、`Private/Tests/LXJModListTests.cpp`（模板）
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-647-mod-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/FaceListM.csv`、`FaceListW.csv`、`HairListM.csv`、`HairListW.csv`、`PhysiqueHairList.csv`
- `Assets/Data/face_list_m_schema.json`、`face_list_w_schema.json`、`hair_list_m_schema.json`、`hair_list_w_schema.json`、`physique_hair_list_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJCharMakeListTable.h`、`LXJCharMakeList.h`、`LXJCharMakeList.cpp`、`LXJPhysiqueHairListTable.h`、`LXJPhysiqueHairList.h`、`LXJPhysiqueHairList.cpp`
- `Source/LingXuJie/Private/Tests/LXJCharMakeListTests.cpp`
- `Docs/tasks/LXJ-648-char-make-model-lists.md`、`Docs/reports/LXJ-648-char-make-model-lists.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 5 张表接入玩法/角色创建/发型/体型系统；`EntryIndex`/`ModFile`/`Gender`/`ItemId` 的运行时语义只是候选标签，不当作已证语义；不改原型玩法数值、HUD、关卡与已接入的 43 张表的行为。
- 不重烤 Shipping；不扩到其它表。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJCharMakeListRow`、`FLXJPhysiqueHairListRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `CHAR_MAKE_LIST_*` / `PHYSIQUE_HAIR_LIST_*` 常量、loader / render / manifest / outputs / status / check / import / main 接线；跑 `py Tools/authoritative_tables.py --check`。
2. C++ 两个只读层 + 4 条测试。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-648-char-make-model-lists.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入四十八张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj648_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# FaceListM : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line yes
# FaceListW : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line yes
# HairListM : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line no
# HairListW : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line no
# PhysiqueHairList : 193 rows, EntryIndex 0..192, Gender 0=98 1=95, ItemId 104 distinct, ItemList hits 104/104
# AUTHORITATIVE_TABLES: PASS ... char_make_list_rows=4 physique_hair_list_rows=193
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FaceListM rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FaceListW rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_HairListM rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_HairListW rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PhysiqueHairList rows=193
# AUTHORITATIVE_TABLE_IMPORT: PASS imported=48
bash Tools/run_tests.sh
# completed=109 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：5 文件解码可复现（sha256 冻结在 schema）、声明数/空行/大小写/长度/扩展名校验、CRLF 与尾换行校验、CSV/schema/DataTable/C++ 读取、锚点行全字段、`PhysiqueHairList` 性别块与 104 个 distinct ItemId 全命中 `DT_Item`、无重复 (Gender, ItemId)、`not_interpreted` 台账。
- 盲区：4 张 Face/Hair 表在反编译副本中有消费方证据（见上），但 `PhysiqueHairList` 全搜索 0 命中、运行时语义未证；`Gender`/`ItemId` 列名是候选，未作为行为断言；4 张表未接入原型玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj648_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj648_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第 44–48 张权威表 `FaceList_M/W.bin`、`HairList_M/W.bin`（各 8 行）× 3 列与 `PhysiqueHairList.bin`（193 行）× 4 列 → `/Game/Data/DT_FaceListM/W`、`DT_HairListM/W`、`DT_PhysiqueHairList`；C++ 只读层 `LXJCharMakeLists::All/FindByIndex`、`LXJPhysiqueHairLists::All/FindByIndex` + 4 条测试；完整证据见 NEXT-SESSION 第 690 节与 `Docs/reports/LXJ-648-char-make-model-lists.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`char_make_list_rows=4 physique_hair_list_rows=193`）；`uepy.sh` 48/48 导入 PASS（DT_FaceListM/W、DT_HairListM/W 各 8、DT_PhysiqueHairList 193）；`build_all.sh --skip-level` Succeeded；`run_tests.sh` 109/109 PASS；`log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：首次 build 报 `LXJCharMakeListTests.cpp:222/224 Test 未声明`，改为 `TestEqual`/`TestNull` 后 Succeeded；首次 `uepy` 导入 openssl 子进程退出码 0xC000013A 失败一次、原样重跑 48/48 PASS（未复现）。盲区：`PhysiqueHairList` 无消费方、语义未证；Face/Hair 四表消费方证据在工程保存的反编译副本（`GameResourceManager.cpp:2987/:3112`、`AppearanceManager.cpp:73-74/:235-236/:285/:320/:539/:801`）；未接玩法/UI；未重烤 Shipping、未跑 PIE。
- 提交：工作提交见 NEXT-SESSION 第 690 节；指针提交更新 `Docs/workflow/current.json`。
