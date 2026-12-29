# LXJ-648 报告：FaceList_M/W、HairList_M/W、PhysiqueHairList → DT_FaceListM/W、DT_HairListM/W、DT_PhysiqueHairList（第 44–48 张权威表）

## 1. 源与解码（measured）

- 源文件（只读，固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\Client\`）：`FaceList_M.bin`、`FaceList_W.bin`、`HairList_M.bin`、`HairList_W.bin`、`PhysiqueHairList.bin`。
- FaceList_M / FaceList_W：CMHFile version base `20040308`、`simple`，源 131 B → 解码 117 B，严格 CP949 重编码相等；10 个 CRLF 行（含末尾空行 Δ 尾随空行）：第 1 行声明数 `8`，随后 8 个单 token 条目。
- HairList_M / HairList_W：同上 `20040308`、`simple`，源 132 B → 解码 118 B，严格 CP949；9 个 CRLF 行（无尾换行）：声明数 `8` + 8 个条目。
- PhysiqueHairList：`20230131`、`aes-256-ecb-zero-key`，源 1758 B → 解码 1735 B，严格 CP949；193 个 CRLF 行（无尾换行），每行 2 个 tab token。
- 复现探针：`Saved/AgentScratch/lxj648_probe.py/.txt`（容器/解码/结构/统计/xref）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 头（第 1 列 `Name` 为行名）：

- FaceListM / FaceListW / HairListM / HairListW：`Name,EntryIndex,ModFile`
- PhysiqueHairList：`Name,EntryIndex,Gender,ItemId`

Face/Hair（各 8 行，行名 = 十进制 0 基 `EntryIndex` `0..7`；声明数与尾随空行只进 schema，不落表）：

- FaceListM 条目 0..7：`M_face01.MOD` `M_face02.MOD` `M_face03.MOD` `M_face04.MOD` `M_face05.MOD` `M_face06.MOD` `M_face07.MOD` `M_face08.MOD`（长度 12，8 distinct，全 `.MOD`）。
- FaceListW 条目 0..7：`W_face01.MOD` … `W_face08.MOD`（长度 12，8 distinct，全 `.MOD`）。
- HairListM 条目 0..7：`M_hair01.MOD` `M_Hair02.MOD` `M_Hair03.MOD` `M_Hair04.MOD` `M_Hair05.MOD` `M_Hair_11.MOD` `M_Hair_12.MOD` `M_Hair_13.MOD`（长度 12..13，8 distinct，全 `.MOD`）。
- HairListW 条目 0..7：`w_hair01.MOD` `W_hair02.MOD` `W_hair03.MOD` `w_hair04.MOD` `W_hair05.MOD` `W_hair_11.MOD` `W_hair_12.MOD` `W_hair_13.MOD`（长度 12..13，8 distinct，全 `.MOD`；来源大小写混合，原样保留）。
- `ModFile` 大小写/扩展名原样保留；`EntryIndex`/`ModFile` 的运行时含义未证。

PhysiqueHairList（193 行，行名 = 十进制 0 基 `EntryIndex` `0..192`）：

- `Gender` 源 token 0：只有 `0` 与 `1`，且按行连续分块 —— 行 `0..97` = `0`（98 行）、行 `98..192` = `1`（95 行）。
- `ItemId` 源 token 1：5 位，104 个 distinct，51178..65334，193/193 命中 `DT_Item.ItemId`，0 个重复 `(Gender, ItemId)` 对。
- 锚点行（全字段，实测）：`0 = (0, 51178)`、`1 = (0, 51180)`、`97 = (0, 65334)`、`98 = (1, 51180)`、`99 = (1, 59510)`、`192 = (1, 65334)`；schema `anchor_rows` 含 0/1/97/98/99/192。
- `Gender`/`ItemId` 是候选列名；运行时含义与消费路径 `not_interpreted`。

## 3. 交叉引用与候选（measured）

- xref（client 5031 文件 2523792160 B + `.scratch/lunaref_utf8` 116 文件 1630873 B = 5147 文件 / 2525423033 B）：字面 `PhysiqueHairList` / `FaceList_M` / `FaceList_W` / `HairList_M` / `HairList_W` 全部 0 命中；裸 `FaceList` 命中 4 个客户端 DLL（`SS3DGFunc.dll`、`SS3DGFuncN.dll`、`SS3DGFuncSSE.dll`、`SS3DRendererForMuk.dll`）与 7 个反编译渲染文本（`face_group`/`facegroup`）。
- **消费方证据（measured，工程保存的反编译副本，不在上述扫描目录）**：`Saved/scratch/original_render_audit/GameResourceManager.cpp:2987` `CGameResourceManager::LoadFaceModFileList` 打开 `Resource/Client/FaceList_M.bin` / `FaceList_W.bin`（`:2999`、`:3026`），`:3008`/`:3035` 先 `file.GetDword()` 读 `MaxModFile`，`:3011-3017`/`:3039-3045` 循环 `file.GetString()` 恰好 `MaxModFile` 次填 `ModFile[idx]`；`:3112` `LoadHairModFileList` 对 `HairList_M.bin` / `HairList_W.bin`（`:3123`、`:3149`）同样读取（`:3131`/`:3158` + `:3134-3140`/`:3162-3168`）。`AppearanceManager.cpp:73-74` 启动时调用两个 loader；`:235-236` 按 `DataInfo.gender` 取 `m_HairModList` / `m_FaceModList`；`:285`/`:320` `ChangePart(eAppearPart_Hair, DataInfo.pHairList->ModFile[DataInfo.hair])`；`:539`/`:801` `pFace->Init(pFaceList->ModFile[face], NULL, ...)`；越界回落：hair `:240-241`、face `:537-538` / `:798-799`；`GameResourceManager.cpp:2896-2900` 预载 `m_HairModList[gender].ModFile[n]`。与解码结构（第 1 行 `GetDword()` 数量 = 8，随后 8 个 `GetString()`）一致。
- `PhysiqueHairList` 的 193 个 `ItemId` 全命中已接入 `DT_Item.ItemId`（104/104 distinct）；`FaceList`/`HairList` 的 `ModFile` 为 `.MOD` 文件名字符串，未验证磁盘文件存在性。
- 运行时语义与消费方均未证；未接入任何玩法/角色创建/发型/体型/UI 系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，不入 git）：`/Game/Data/DT_FaceListM`（8 行）、`/Game/Data/DT_FaceListW`（8 行）、`/Game/Data/DT_HairListM`（8 行）、`/Game/Data/DT_HairListW`（8 行）、`/Game/Data/DT_PhysiqueHairList`（193 行）。
- 行类型：`FLXJCharMakeListRow : public FTableRowBase`（`Source/LingXuJie/LXJCharMakeListTable.h`，四表共用；`int32 EntryIndex` + `FString ModFile`）；`FLXJPhysiqueHairListRow : public FTableRowBase`（`Source/LingXuJie/LXJPhysiqueHairListTable.h`；`int32 EntryIndex, Gender, ItemId`）。
- 运行时：`LXJCharMakeLists`（`Source/LingXuJie/LXJCharMakeList.h/.cpp`），`ELXJCharMakeListKind { FaceMale, FaceFemale, HairMale, HairFemale }`；弱缓存懒加载四张表，缺表报一次错误并返回空；`All(Kind)` 按 `EntryIndex` 升序，`FindByIndex(Kind, int32)` 精确查找，未知 kind 返回空。`LXJPhysiqueHairLists`（`Source/LingXuJie/LXJPhysiqueHairList.h/.cpp`），`All()` / `FindByIndex(int32)`。**未改任何玩法**。
- 测试：`Source/LingXuJie/Private/Tests/LXJCharMakeListTests.cpp`，4 条 —— `LingXuJie.CharMakeList.Table`（4 表行数 8、8 条逐条逐字断言含大小写、行名==十进制 EntryIndex、长度 12/13、distinct 8、`.MOD` 后缀、越界行与 `abc` 缺席）、`LingXuJie.CharMakeList.Reader`（四类目录 8 行升序、`FindByIndex` 命中、越界 nullptr、未知 kind 空）、`LingXuJie.PhysiqueHairList.Table`（193 行、6 锚点、行名/EntryIndex 0..192、Gender 0 块 0..97/1 块 98..192 与计数 98/95、5 位 id、104 distinct、51178..65334、193/193 命中 `DT_Item`、无重复 `(Gender, ItemId)`）、`LingXuJie.PhysiqueHairList.Reader`（193 行升序、FindByIndex、首尾锚点、越界 nullptr）。
- 冻结产物：`Assets/Data/FaceListM.csv` 160 B sha256 `0bea35fe9f12cec15c237a4af8ded0210b0d7054b6a8c5e41706be247c4d4888`；`FaceListW.csv` 160 B `02481e263b7356235de196a217d4a73464514245134b253277354e7779ce14ec`；`HairListM.csv` 163 B `a94ea4d1aef7a4f0ce93d7bd58b9a614298c63401a137066a7578f18be9bc2c9`；`HairListW.csv` 163 B `883645fad52172b05f76ae59bd3141ee20ed8f70dca996499761f8d8f8b4ab1a`；`PhysiqueHairList.csv` 2898 B `25238ad4c990a5040bdfe6caea388d3bb868311cdf88bafe659d944bf9be4fde`；`face_list_m_schema.json` 5848 B `ea890ea89815f673ce0202c86efe98d9a681a1214c3bf33a1b6e255add2e766b`；`face_list_w_schema.json` 5850 B `f00673753cbefa4b560809071a89b66e38f21ab05d3f8dab836a9e2177c80031`；`hair_list_m_schema.json` 6303 B `c2986df67930f0719b17a0f55bf659589af70c90541e974233fcd8c11595ebe4`；`hair_list_w_schema.json` 6305 B `e31e08ee34f0bdabed1ccdde5cd6a3cc0b3eccc19320134926be71fdc9710f58`；`physique_hair_list_schema.json` 4637 B `9486c303e29d62f1044bf6a4e1226553d4d1561ef858f2fb73a7ed32b7d882a0`；`authoritative_manifest.json` 89006 B `ec4e39328d10157f214190c3fd45832ddbc3a4cc93fa472d2ee08cadd271b881`。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# FaceListM : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line yes
# FaceListW : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line yes
# HairListM : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line no
# HairListW : 8 rows, EntryIndex 0..7, declared count 8, 8 distinct, trailing blank line no
# PhysiqueHairList : 193 rows, EntryIndex 0..192, Gender 0=98 1=95, ItemId 104 distinct, ItemList hits 104/104
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... char_make_list_rows=4 physique_hair_list_rows=193
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FaceListM rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FaceListW rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_HairListM rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_HairListW rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PhysiqueHairList rows=193
# 48 条 AUTHORITATIVE_TABLE_IMPORT: PASS（48 个不同 DT_*；完整输出 Saved/Logs/lxj648_import.txt）
bash Tools/run_tests.sh
# completed=109 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- `py Tools/authoritative_tables.py --check` → 5 行摘要与 `char_make_list_rows=4 physique_hair_list_rows=193` PASS。
- `py Tools/editor_restart.py --action close --reason "LXJ-648 class layout: new FLXJCharMakeListRow + FLXJPhysiqueHairListRow USTRUCTs for DT_FaceListM/W, DT_HairListM/W, DT_PhysiqueHairList"`（10:03:28，等待 09:30:52 记录滚出 60 分钟窗口）→ `bash Tools/build_all.sh --skip-level` 首次 `Result: Failed`（`LXJCharMakeListTests.cpp:222/224` `Test` 未声明——reader 的 RunTest 里误写 `Test.TestEqual`/`Test.TestNull`，改为 `TestEqual`/`TestNull`）→ 重建 `Result: Succeeded`（10:04:23）→ `Tools\EditorGuard.ps1 -Action restart`（MCP 10:04:46）→ `Tools\SetupLayout.ps1`（layout applied）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` 首次失败一次：`decode_record → _aes256_ecb_decrypt_block → openssl` 子进程退出码 `3221225786`（0xC000013A）；原样重跑通过（48/48 PASS，含 DT_FaceListM 8 / DT_FaceListW 8 / DT_HairListM 8 / DT_HairListW 8 / DT_PhysiqueHairList 193）。`Saved/Logs/lxj648_import.txt` 复核：48 条 PASS、48 个不同表、无 Traceback。
- `bash Tools/run_tests.sh` → `completed=109 failed=0` / `ALL TESTS PASSED`（10:06:39）；`Saved/Logs/tests.log` 中 `LingXuJie.CharMakeList.Table`、`.Reader`、`LingXuJie.PhysiqueHairList.Table`、`.Reader` 均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（10:06:49）。
- 门禁：`audit_tooling.sh` `RESULT: clean`；`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` `class register is up to date`；`retro.py check` `RESULT: OK`；`preflight.py` `PREFLIGHT: ready`。

## 6. 偏差与盲区

- 最终状态：（待验证后填写）
- 盲区：
  - Face/Hair 四表在工程保存的反编译副本中有消费方证据（`GameResourceManager.cpp:2987/:3112` 读数量+字符串填 `ModFile[]`；`AppearanceManager.cpp:285/:320/:539/:801` 用 `ModFile[hair]`/`ModFile[face]`），但扫描的 client + lunaref 目录内字面 0 命中，且 4 表未接入原型玩法/UI；`PhysiqueHairList` 全搜索 0 命中（`Physique` 同名命中均为渲染/骨骼无关符号），其 `Gender`/`ItemId` 列义与消费路径未证。
  - `ModFile` 所指 `.MOD` 文件是否存在于磁盘未验证；未重烤 Shipping、未跑 PIE（无视觉改动）。
