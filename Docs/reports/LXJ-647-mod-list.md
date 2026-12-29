# LXJ-647 报告：ModList_M/W/T.bin → DT_ModListM / DT_ModListW / DT_ModListT（第 41–43 张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\Client\ModList_M.bin`、`ModList_W.bin`、`ModList_T.bin`（只读，固定 CN2025 客户端）。
- M/W：CMHFile version base `20230131`、`aes-256-ecb-zero-key`；M 源 13310 B sha256 `9fb6e67701007ae52407c580bcf4950da9549f07b7230b971060a9aee9a81434` → 解码 13290 B sha256 `9958d4e773fd5ebf1734a5890dd913f7e68dba748708553b101a4f84c28222c8`；W 源 13710 B sha256 `1426a36f283ae87ade367d3e52aa8fa41ff252192c366edd8d92b9b3d3cff05a` → 解码 13681 B sha256 `37aa045e82c1ec348d9a0afe47f96a8cc8c2393c1cb9724fb487754c2d294bdc`。
- T：base `20040308`、`simple`，源 660 B sha256 `525e189a93402d875bc650a38c52c42af8d4f3c6e3a2c59df8f2eaeb4f981634` → 解码 646 B sha256 `78b934564d9bd4785684ea5058c515c537e3b868297a539115952cb4c58e0989`。
- 字符：三份严格 CP949 重编码相等。
- 行：M/W 857 行 = 头行 `man.chx`/`woman.chx` + 声明数 `855` + 855 条目（CRLF × 856，无尾换行）；T 43 行 = 头行 `titan_a1.chx` + 声明数 `42` + 42 条目（CRLF × 42，无尾换行）。无空条目、无空格、无制表符。
- 复现探针：`Saved/AgentScratch/lxj647_probe.py/.txt`、`lxj647_anchors.py/.txt`、`lxj647_probe2.py/.txt`（容器/解码/结构/统计/xref）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 表头 3 列（第 1 列 `Name` 为行名）：

`Name,EntryIndex,ModFile`

- 行名 = 十进制 0 基 `EntryIndex`（M/W 为 `0..854`，T 为 `0..41`）；头行 chx 与声明数不落表，记入 schema `header`/`declared_count` 与 provenance。
- `ModFile` = 条目原文字符串（保留原大小写与扩展名）；M/W 长度 5..32，T 长度 11..18。
- M/W 重复组 9 个（38 行，最大 16：`local` 出现在 384..399；`260.mod`/`w260.mod` 260..266 共 7 次；`chrong_M.MOD`/`chrong_W.MOD` 367/546/547 共 3 次；余 6 组各 2 次）；T 无重复，42 distinct 全 `.MOD`。
- 扩展名统计：M `.mod` 457 / `.MOD` 333 / `.chr` 16 / `.chx` 33 / 无扩展 16（全是 `local`）；W `.mod` 444 / `.MOD` 346 / `.chr` 16 / `.chx` 33 / 无扩展 16；T `.MOD` 42。distinct exact = distinct lower = 826（M、W）。
- 锚点行（全字段，实测，见 schema `anchor_rows`）：M/W 0、1、7、260、367、384、399、622、679、847、854；T 0、1、4、7、34、41。抽样：M 0 `11000.mod`、854 `m_weapon_02_amgi.mod`；W 0 `w11000.mod`、854 `w_weapon_02_amgi.mod`；T 0 `T_Wa_v1.MOD`、41 `T_Wm_v3.MOD`。
- `not_interpreted`：`EntryIndex`/`ModFile` 的运行时含义、消费方、文件是否存在于磁盘、与 `ItemList.col32` 的语义关系一律未证；`ModFile` 扩展名（`.mod`/`.MOD`/`.chr`/`.chx`）不做语义断言。

## 3. 交叉引用与候选（measured）

- xref（client + `.scratch/lunaref_utf8` 5147 文件 / 2525423033 B）：`ModList_M`/`ModList_W`/`ModList_T` 字面 0 命中；`ModList` 仅 1 处命中 `.scratch/lunaref_utf8/_Client_LUNA_MHMap.cpp.txt`（`m_ModFileList[RaceType_Elf][GENDER_MALE]`、`ModFile[PartModelNum]`、`PartModelNum = ITEMMGR->GetItemInfo(...)->Part3DModelNum`），无 `MOD_LIST` 定义/加载代码。
- 工程资料：`Docs/DECISIONS.md` D27 记 `ItemList.col32 → ModList_性别[col32]`、ModList 按声明数读取、旧口径男女各 954 项；本表实测 855（不是 954）。已接入 `DT_Item` 的 `ModelIndex` 实测 0..854（900+ 行非空）。仅登记为候选，不改 `DT_Item`。
- 同批未接候选：`TitanBreakList.bin`（1 行）等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_ModListM`（855 行，`Content/Data/DT_ModListM.uasset` 88092 B sha256 `0e8baada3991cdb7c98ce4f13ea9c6b28a78361f58398a003769b973dded6534`）、`/Game/Data/DT_ModListW`（855 行，88481 B sha256 `62bccea57f1187e20e223e10b423c6849e4eb08d2f95fe033f96489fde23ac12`）、`/Game/Data/DT_ModListT`（42 行，6397 B sha256 `e61f0720c4051151ee5e22c5555b0d5c5134803a47caafa009ad27ac44d119c2`），均官方 `UDataTable`，不入 git。
- 行类型：`FLXJModListRow : public FTableRowBase`（`Source/LingXuJie/LXJModListTable.h`）；字段 `int32 EntryIndex` + `FString ModFile`；行名 = 十进制 `EntryIndex`。
- 运行时：`LXJModLists`（`Source/LingXuJie/LXJModList.h/.cpp`），`ELXJModListKind { Male, Female, Titan }`；弱缓存懒加载 3 张表，缺表报一次错误并返回空；`All(Kind)` 按 `EntryIndex` 升序返回（表中顺序已是 0..N-1，仍按值排序）；`FindByIndex(Kind, int32)` 精确查找；未知 kind 返回空。**未改任何玩法**。
- 测试：`LingXuJie.ModList.Table`（3 表行数、锚点全字段、行名 == 十进制 EntryIndex、EntryIndex 0..N-1 互异、`ModFile` 长度范围、exact/lower-case distinct 计数、重复组/重复行/最大重复、扩展名六类计数——**全部比较用 `Equals(..., ESearchCase::CaseSensitive)` / 线性数组，不能用默认忽略大小写的 TMap/TSet<FString>**）与 `LingXuJie.ModList.Reader`（首尾行、升序、`FindByIndex` 命中、越界返回 nullptr、未知 kind 返回空）。
- 冻结产物：`Assets/Data/ModListM.csv` 19067 B sha256 `019fb79b302fa0a7307abbb5447175e17acaee28f98751770870aef877da665f`（856 行含表头）；`Assets/Data/ModListW.csv` 19456 B sha256 `17d86dc005df6d4abc48923bda3c18f7a3cd414b0be0bf19bd0750fa14958448`（856 行）；`Assets/Data/ModListT.csv` 844 B sha256 `cdd74918b0bb840cc5238336ab33b479084faa44312b69a7ca47f057c8862959`（43 行）；`Assets/Data/mod_list_m_schema.json` 6788 B sha256 `672d31513950edaafd0b038df42a382b724635ce85f2f01cafbe445acfd9c4a4`；`Assets/Data/mod_list_w_schema.json` 6802 B sha256 `5be09ae056b368dc16b6b0d4b461c8312fed17384ed08a9ff4974935aee235ba`；`Assets/Data/mod_list_t_schema.json` 5361 B sha256 `99a6c38a4d995398a1cb53dcd3a9789b2a4d676c5d60a86fd464a0782dcf2f70`；`Assets/Data/authoritative_manifest.json` 80301 B sha256 `18e36532d2241492fc4557c7bb5fbde4e56b121ee6c69e51b10f6382e0c6f103`（`mod_list_m`/`mod_list_w`/`mod_list_t` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# ModListM : 855 rows, EntryIndex 0..854, head man.chx, 9 duplicate groups (38 rows), extensions .mod=457 .MOD=333 .chr=16 .chx=33 none=16
# ModListW : 855 rows, EntryIndex 0..854, head woman.chx, 9 duplicate groups (38 rows), extensions .mod=444 .MOD=346 .chr=16 .chx=33 none=16
# ModListT : 42 rows, EntryIndex 0..41, head titan_a1.chx, 0 duplicate groups (0 rows), extensions .MOD=42
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... mod_list_m_rows=855 mod_list_w_rows=855 mod_list_t_rows=42
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ModListM rows=855
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ModListW rows=855
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ModListT rows=42
bash Tools/run_tests.sh
# completed=105 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差/过程：新增 `FLXJModListRow` 属类布局变化，需关编辑器走磁盘编译（`build_all.sh --skip-level`）。首次测试失败根因是测试自身用默认忽略大小写的 `TMap`/`TSet<FString>` 把 `.mod`/`.MOD` 合并（790 = 457+333 / 444+346）；改用显式 `ESearchCase::CaseSensitive` 比较后修复。**教训**：Live Coding 只打内存补丁，`Tools/run_tests.sh` 启动第二只 `UnrealEditor-Cmd.exe` 读磁盘 DLL，看不到内存补丁；必须走磁盘构建（关编辑器 → `build_all.sh --skip-level` → 重启）。
- 最终状态：`py Tools/authoritative_tables.py --check` PASS（`mod_list_m_rows=855 mod_list_w_rows=855 mod_list_t_rows=42`）；`uepy` 43/43 PASS（`DT_ModListM` 855 / `DT_ModListW` 855 / `DT_ModListT` 42）；磁盘重建 `build_all.sh --skip-level` `Result: Succeeded`（09:31:01）；`run_tests.sh` `completed=105 failed=0 / ALL TESTS PASSED`（含 `LingXuJie.ModList.Table` / `.Reader` Success，09:32:30）；`log_scan.sh` `RESULT: 0`；`preflight.py` `PREFLIGHT: ready`；`audit_tooling.sh` `RESULT: clean`；`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` `class register is up to date`；`retro.py check` `RESULT: OK`。工作提交与交接见 `Docs/workflow/current.json` / `Docs/NEXT-SESSION.md`。
- 编辑器重启记录：09:23:43 close（类布局，新增 `FLXJModListRow`）→ 09:24:02 构建成功 → 09:24:24 MCP 就绪；因 Live Coding 补丁对第二进程 `run_tests.sh` 不可见，09:30:52 再 close 做磁盘重建 → 09:31:01 `Result: Succeeded` → 09:31:24 MCP 就绪 → 09:31:57 layout applied。窗口内最近 3 次 close：09:03、09:23、09:30。
- 盲区：
  - 无 `ModList_M/W/T` 字面消费方（xref 0 命中）；`EntryIndex`/`ModFile` 的运行时语义、单位、磁盘文件存在性、与 `ItemList.col32` 的映射全部 `not_interpreted`；未接玩法/UI。
  - 未重烤 Shipping、未跑 PIE（无视觉改动）。
