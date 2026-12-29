# LXJ-649 报告：TitanBreakList、Client/ItemChxList、Client/NpcChxList → DT_TitanBreakList、DT_ItemChxList、DT_NpcChxList（第 49–51 张权威表）

## 1. 源与解码（measured）

- 源文件（只读，固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`）：`TitanBreakList.bin`、`Client/ItemChxList.bin`、`Client/NpcChxList.bin`。
- 三者均为 CMHFile version base `20040308`、`simple`（同 42 张 20040308 表）：
  - `TitanBreakList.bin`：19 B → 5 B，`b'100\r\n'`（1 行 1 token，带尾 CRLF），sha256 源 `0755260674b32dfbbdc43b0a5c1d12c0f8c25e35a6cd33a32e402992bbf1a949`，解码 `90b53df56816c127246136d4403aba3b26cec599b2b950fb2ba78d6c1fb4e6bf`。
  - `Client/ItemChxList.bin`：47 B → 33 B，3 个 CRLF 行、无尾换行：`2\r\nitem_saleA.chx\r\nitem_saleB.chx`；sha256 源 `60e87f61d9a2d59da3ef03383ce26163e2c0c62145b27f93d5e4eda7421a057a`，解码 `441687dad8083d6d48174a2394412f9097c7b1b24e64ce1858228c7f82bd2fc7`。
  - `Client/NpcChxList.bin`：893 B → 879 B，88 个 CRLF 行、无尾换行：首行声明数 `87` + 87 个 `.chx` 文件名；sha256 源 `b387eba6313fb660c6a8aab52e9348191d13ce633921190fa826d0b2737c2b57`，解码 `ebe618e26a3e50bf01ed178939d395d93921bad34a9dea2cf60d9b4207535c45`。
- 编码：三份均为严格 UTF-8（纯 ASCII 文件名），脚本按 `utf-8` 严格解码并可逆重编码校验。
- 复现探针：`Saved/AgentScratch/lxj649_probe.py/.txt`（容器/解码/结构/统计/xref）；`Saved/AgentScratch/lxj649_xref.txt`（交叉引用扫描）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 头（第 1 列 `Name` 为行名 = 十进制 0 基 `EntryIndex`；源数据只有 1 个 token/行）：

- `TitanBreakList`（1 行，行名 `0`）：`Name,EntryIndex,Value`；`Value = 100`。
- `ItemChxList`（2 行，行名 `0..1`）：`Name,EntryIndex,FileName`；`0 = item_saleA.chx`、`1 = item_saleB.chx`（长度 14，2 distinct，全 `.chx`）。
- `NpcChxList`（87 行，行名 `0..86`）：`Name,EntryIndex,FileName`；`0 = null.chx`、`1..74 = N001.chx..N074.chx`、`75 = n_dark.chx`、`76..79 = N076.chx..N079.chx`、`80 = titan_npc.chx`、`81..86 = N081.chx..N086.chx`；长度 8..13，87 distinct，全 `.chx`，大小写原样保留。
- 声明数首行（`2` / `87`）与尾随换行只进 schema，不落表；`Value` / `FileName` / `EntryIndex` 运行时含义未证。

## 3. 交叉引用与消费方（measured）

- xref（client 5031 文件 2523792160 B + `.scratch/lunaref_utf8` 116 文件 1630873 B = 5147 文件 / 2525423033 B）：3 个表名字面 0 命中；`item_saleA/item_saleB` 在 `Map.pak`、`NPC.pak` 命中，`n_dark`、`titan_npc` 在 `NPC.pak` 命中。
- **消费方证据（工程保存的反编译副本）**：
  - `Saved/scratch/original_render_audit/GameResourceManager.cpp:3328-3359` `LoadNpcChxList` 打开 `Resource/Client/NpcChxList.bin`，`m_MaxNpcChxList = file.GetDword()`，逐个 `file.GetString()` 赋给 `m_NpcChxList[idx].FileName`（`CHXLIST`）；`:3361-3365` `GetNpcChxName(index)` 断言 `index > 0 && index < m_MaxNpcChxList` 后返回 `FileName`。
  - 同文件 `:3367-3397` `LoadItemChxList` 打开 `Resource/Client/ItemChxList.bin`，`m_MaxItemChxCount = file.GetDword()`，随后 `GetString()`；`:3399-3403` `GetItemChxName(index)` 断言 `index < m_MaxItemChxCount`。无调用方命中。
  - `Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceStruct.h:147-150` `CHXLIST { StaticString FileName; }`；同目录 `[Client]LUNA/AppearanceManager.cpp:310-319` `SetNpcAppearance` 取 `pList->ModelNum` 传给 `GetNpcChxName` 再 `Init(pNpcChxName, ...)`；`[Client]LUNA/CharSelect.cpp:142` 调用 `LoadNpcChxList()`；`[CC]Header/GameResourceManager.cpp:7193-7208` 同构加载/获取。
  - `TitanBreakList` 全搜索 0 命中、无消费方；表名命中 0。`ModelNum` 与 NpcChxList 索引的关系、`.chx` 文件本身是否存在均未证。
- 运行时语义与消费路径 `not_interpreted`；未接入任何玩法/角色创建/外观/预载系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：`/Game/Data/DT_ItemChxList`（2 行）、`/Game/Data/DT_NpcChxList`（87 行）、`/Game/Data/DT_TitanBreakList`（1 行）。
- 行类型：`FLXJChxListRow : public FTableRowBase`（`Source/LingXuJie/LXJChxListTable.h`，Item/Npc 共用；`int32 EntryIndex` + `FString FileName`）；`FLXJTitanBreakListRow : public FTableRowBase`（`Source/LingXuJie/LXJTitanBreakListTable.h`；`int32 EntryIndex, Value`）。
- 运行时：`LXJChxLists`（`Source/LingXuJie/LXJChxList.h/.cpp`），`ELXJChxListKind { Item, Npc }`；`All(Kind)` 按 `EntryIndex` 升序、`FindByIndex(Kind, int32)` 精确查找，未知 kind 返回空/null；缺表报一次错误并返回空。`LXJTitanBreakLists`（`Source/LingXuJie/LXJTitanBreakList.h/.cpp`），`All()` / `FindByIndex(int32)`。**未改任何玩法**。
- 测试：`Source/LingXuJie/Private/Tests/LXJChxListTests.cpp`，4 条：
  - `LingXuJie.ChxList.Table`：2 表行数 2/87、逐条逐字断言（大小写敏感）、行名==十进制 EntryIndex、长度 14/14 与 8/13、distinct、`.chx` 后缀、越界行与 `abc` 缺席。
  - `LingXuJie.ChxList.Reader`：Item/Npc 目录逐条升序、`FindByIndex` 命中、越界 nullptr、未知 kind 空。
  - `LingXuJie.TitanBreakList.Table`：1 行、行名 `0`、`EntryIndex=0`、`Value=100`、越界/非数字行缺席。
  - `LingXuJie.TitanBreakList.Reader`：1 行、`EntryIndex=0`、`Value=100`、`FindByIndex` 命中、越界 nullptr。
- 冻结产物：`Assets/Data/ItemChxList.csv` 63 B sha256 `3a25269c92332455e646e77c0b9c481fc72de13dc08b77e6a2ca2d9de8d7d137`；`NpcChxList.csv` 1317 B `d72b955454b907f76fce501405bad4feb675151e9600db3677d59134907b1000`；`TitanBreakList.csv` 30 B `0afafbf6cdc11d0d51974d8abaf8984bd4816da513ad78886a8c7a934b29554c`；`item_chx_list_schema.json` 4709 B `9830ca4c2846486e06aa2e1178e7dda3f2d1189ee5a7650aec66d84a50a161d2`；`npc_chx_list_schema.json` 5803 B `dd98678737e8ac473c805b5aab12fb6e74be66b60c52b574f1e4efa7a8aa0de6`；`titan_break_list_schema.json` 3099 B `72ceb08459d54dedcbcae22f74ff2063adaee8b470595030027f994930cc45f5`；`authoritative_manifest.json` 93896 B `a417467530667438b00e3c4cf60d388ac0c48a2c45327cbb44994334b8c95d2d`。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# ItemChxList : 2 rows, EntryIndex 0..1, declared count 2, 2 distinct
# NpcChxList : 87 rows, EntryIndex 0..86, declared count 87, 87 distinct
# TitanBreakList : 1 rows, EntryIndex 0..0, Value 100
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... item_chx_list_rows=2 npc_chx_list_rows=87 titan_break_list_rows=1
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemChxList rows=2
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_NpcChxList rows=87
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanBreakList rows=1
# 51 条 AUTHORITATIVE_TABLE_IMPORT: PASS（51 个不同 DT_*；完整输出 Saved/Logs/lxj649_import.txt）
bash Tools/run_tests.sh
# completed=113 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- `py Tools/authoritative_tables.py --check` → 3 行新摘要 + `item_chx_list_rows=2 npc_chx_list_rows=87 titan_break_list_rows=1` PASS。
- `py Tools/editor_restart.py --action close --reason "LXJ-649 class layout: new FLXJChxListRow + FLXJTitanBreakListRow USTRUCTs for DT_ItemChxList, DT_NpcChxList, DT_TitanBreakList"`（10:23:5x，等 09:23:43 滚出 60 分钟窗口）→ `bash Tools/build_all.sh --skip-level` `Result: Succeeded`（10:24:20，一次通过）→ `Tools\EditorGuard.ps1 -Action restart`（MCP 10:24:43）→ `Tools\SetupLayout.ps1`（layout applied）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 一次通过，51/51 PASS（含 DT_ItemChxList 2 / DT_NpcChxList 87 / DT_TitanBreakList 1）；`Saved/Logs/lxj649_import.txt` 复核。
- `bash Tools/run_tests.sh` → `completed=113 failed=0` / `ALL TESTS PASSED`（10:26:14）；`Saved/Logs/tests.log` 中 `LingXuJie.ChxList.Table`、`.Reader`、`LingXuJie.TitanBreakList.Table`、`.Reader` 均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（10:26:15）。
- 门禁：`audit_tooling.sh` `RESULT: clean`；`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` `class register is up to date`；`retro.py check` `RESULT: OK`；`preflight.py` `PREFLIGHT: ready`。

## 6. 偏差与盲区

- 偏差：`Tools/authoritative_tables.py` 的 CSV-only 提示列表最初引用了未定义的 `ITEM_CHX_LIST_TABLE_PATH`/`NPC_CHX_LIST_TABLE_PATH`（实际常量在 spec 的 `table_path` 键里），`--check` 首次暴露 `NameError`，改为 `ITEM_CHX_LIST_SPEC["table_path"]`/`NPC_CHX_LIST_SPEC["table_path"]` 后通过。
- 盲区：
  - `TitanBreakList` 单值 `100` 的语义未证（是否为计数无法判断，全搜索 0 命中、无消费方）。
  - `ItemChxList`/`NpcChxList` 的 `FileName` 运行时只经 `GetDword + GetString` 路径证明结构，`.chx` 文件本身未校验存在；`GetItemChxName` 无调用方命中；`GetNpcChxName` 被 `AppearanceManager.cpp:310-319` 使用但 `ModelNum` 与索引关系未证。
  - 未接入原型玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。
