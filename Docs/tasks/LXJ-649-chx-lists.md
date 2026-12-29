# 任务卡：LXJ-649（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`e3d3be62`（LXJ-648 指针提交）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 3 份未接入的已解码单列清单冻结为权威表（第 49–51 张，只读数据层）：
- `Resource/TitanBreakList.bin`（CMHFile version base `20040308`，`simple`，19 B → 5 B，严格 UTF-8/ASCII 可解码，1 个 CRLF 行 `100` 带尾 CRLF）→ `Assets/Data/TitanBreakList.csv`（3 列 `Name,EntryIndex,Value`，1 行，行名 `0`，`Value=100`）+ `titan_break_list_schema.json` + `/Game/Data/DT_TitanBreakList`。
- `Resource/Client/ItemChxList.bin`（`20040308`，`simple`，47 B → 33 B，3 个 CRLF 行、无尾换行：声明数 `2` + 2 个 `.chx` 文件名）→ `Assets/Data/ItemChxList.csv`（3 列 `Name,EntryIndex,FileName`，2 行，行名 `0..1`：`item_saleA.chx`、`item_saleB.chx`）+ `item_chx_list_schema.json` + `/Game/Data/DT_ItemChxList`。
- `Resource/Client/NpcChxList.bin`（`20040308`，`simple`，893 B → 879 B，88 个 CRLF 行、无尾换行：声明数 `87` + 87 个 `.chx` 文件名，含 `null.chx`、`n_dark.chx`、`titan_npc.chx` 三个非常规名）→ `Assets/Data/NpcChxList.csv`（3 列 `Name,EntryIndex,FileName`，87 行，行名 `0..86`：`null.chx`、`N001.chx`…`N074.chx`、`n_dark.chx`、`N076.chx`…`N079.chx`、`titan_npc.chx`、`N081.chx`…`N086.chx`）+ `npc_chx_list_schema.json` + `/Game/Data/DT_NpcChxList`。
- C++ 只读层：`LXJChxListTable.h`（`FLXJChxListRow { EntryIndex, FileName }`，Item/Npc 共用）+ `LXJChxList.h/.cpp`（`LXJChxLists::All(ELXJChxListKind)` / `FindByIndex`，`Item`/`Npc`）；`LXJTitanBreakListTable.h`（`FLXJTitanBreakListRow { EntryIndex, Value }`）+ `LXJTitanBreakList.h/.cpp`（`LXJTitanBreakLists::All()` / `FindByIndex`）。
- 4 条新测试：`LingXuJie.ChxList.Table`、`LingXuJie.ChxList.Reader`、`LingXuJie.TitanBreakList.Table`、`LingXuJie.TitanBreakList.Reader`。

证据（`measured`，探针已跑）：
- `Saved/AgentScratch/lxj649_probe.txt`：
  - TitanBreakList：`sha_src=0755260674b32dfbbdc43b0a5c1d12c0f8c25e35a6cd33a32e402992bbf1a949`，`sha_dec=90b53df56816c127246136d4403aba3b26cec599b2b950fb2ba78d6c1fb4e6bf`，`payload_repr=b'100\r\n'`，1 行 1 列。
  - ItemChxList：`sha_src=60e87f61d9a2d59da3ef03383ce26163e2c0c62145b27f93d5e4eda7421a057a`，`sha_dec=441687dad8083d6d48174a2394412f9097c7b1b24e64ce1858228c7f82bd2fc7`，`b'2\r\nitem_saleA.chx\r\nitem_saleB.chx'`；2 条，长度 14，distinct 2，全 `.chx`。
  - NpcChxList：`sha_src=b387eba6313fb660c6a8aab52e9348191d13ce633921190fa826d0b2737c2b57`，`sha_dec=ebe618e26a3e50bf01ed178939d395d93921bad34a9dea2cf60d9b4207535c45`；87 条，长度 8..13，distinct 87（大小写敏感/不敏感都 87），全 `.chx`，无空/带空白/重复；锚点 0=`null.chx`、1=`N001.chx`、74=`N074.chx`、75=`n_dark.chx`、76=`N076.chx`、79=`N079.chx`、80=`titan_npc.chx`、81=`N081.chx`、86=`N086.chx`。
- `Saved/AgentScratch/lxj649_xref.txt`：client 5031 文件 2523792160 B + `.scratch/lunaref_utf8` 116 文件 1630873 B，3 个表名字面 0 命中；`item_saleA/item_saleB` 在 `Map.pak`、`NPC.pak` 命中，`n_dark`、`titan_npc` 在 `NPC.pak` 命中。
- **消费方证据（工程内保存的反编译副本）**：`Saved/scratch/original_render_audit/GameResourceManager.cpp:3328-3359` `LoadNpcChxList` 打开 `Resource/Client/NpcChxList.bin`，`m_MaxNpcChxList = file.GetDword()`，随后逐个 `file.GetString()` 赋给 `m_NpcChxList[idx].FileName`（`CHXLIST`）；`:3361-3365` `GetNpcChxName(index)` 断言 `index > 0 && index < m_MaxNpcChxList` 后返回 `FileName`；`:3367-3397` `LoadItemChxList` 打开 `Resource/Client/ItemChxList.bin`，`m_MaxItemChxCount = file.GetDword()`，随后 `GetString()`；`:3399-3403` `GetItemChxName(index)` 断言 `index < m_MaxItemChxCount`。`Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceStruct.h:147-150` `CHXLIST { StaticString FileName; }`；同目录 `[Client]LUNA/AppearanceManager.cpp:310-319` `SetNpcAppearance` 取 `pList->ModelNum` 传给 `GetNpcChxName` 再 `Init(pNpcChxName, ...)`；同目录 `[Client]LUNA/CharSelect.cpp:142` 调用 `LoadNpcChxList()`；`[CC]Header/GameResourceManager.cpp:7193-7208` 同构加载/获取。**TitanBreakList 全搜索 0 命中、无消费方**；ItemChxList 无调用方命中（只有加载器/取用函数）。
- 引擎源码核对：`C:\Program Files\Epic Games\UE_5.8\Engine\Source\Runtime\Engine\Private\DataTableCSV.cpp:249-254` 空串走 `DataTableUtils::AssignStringToProperty` → `FProperty::ImportText_Direct`；`UDataTable::FindRow` 与 `FString::operator==` 默认忽略大小写（测试显式 `ESearchCase::CaseSensitive`，LXJ-632/647 教训）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-648）
- `Tools/authoritative_tables.py`（`CHAR_MAKE_LIST_*`、`load_char_make_list`、`render_char_make_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_char_make_list_table`、`main`）
- `Source/LingXuJie/LXJCharMakeListTable.h`、`LXJCharMakeList.h/.cpp`、`Private/Tests/LXJCharMakeListTests.cpp`（模板）
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-648-char-make-model-lists.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TitanBreakList.csv`、`ItemChxList.csv`、`NpcChxList.csv`
- `Assets/Data/titan_break_list_schema.json`、`item_chx_list_schema.json`、`npc_chx_list_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJChxListTable.h`、`LXJChxList.h`、`LXJChxList.cpp`、`LXJTitanBreakListTable.h`、`LXJTitanBreakList.h`、`LXJTitanBreakList.cpp`
- `Source/LingXuJie/Private/Tests/LXJChxListTests.cpp`
- `Docs/tasks/LXJ-649-chx-lists.md`、`Docs/reports/LXJ-649-chx-lists.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 3 张表接入玩法/角色创建/外观/预载系统；`Value`/`FileName`/`EntryIndex` 运行时语义不作为行为断言；不改原型玩法数值、HUD、关卡与已接入的 48 张表的行为。
- 不重烤 Shipping；不扩到其它表。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJChxListRow`、`FLXJTitanBreakListRow`；重启限流 3 次/60 分钟，先查 `--status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `CHX_LIST_*` / `TITAN_BREAK_LIST_*` 常量、loader / render / manifest / outputs / status / check / import / main 接线；跑 `py Tools/authoritative_tables.py --check`。
2. C++ 两个只读层 + 4 条测试。
3. close → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-649-chx-lists.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入五十一张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj649_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TitanBreakList : 1 rows, EntryIndex 0..0, Value 100
# ItemChxList : 2 rows, EntryIndex 0..1, declared count 2, 2 distinct
# NpcChxList : 87 rows, EntryIndex 0..86, declared count 87, 87 distinct
# AUTHORITATIVE_TABLES: PASS ... item_chx_list_rows=2 npc_chx_list_rows=87 titan_break_list_rows=1
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemChxList rows=2
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_NpcChxList rows=87
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanBreakList rows=1
# AUTHORITATIVE_TABLE_IMPORT: PASS imported=51
bash Tools/run_tests.sh
# completed=113 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：3 文件解码可复现（sha256 冻结在 schema）、声明数/CRLF/尾换行/扩展名/长度/重复/锚点校验、CSV/schema/DataTable/C++ 读取、锚点行全字段、Item/Npc 消费方代码位置登记、TitanBreakList 无消费方登记、`not_interpreted` 台账。
- 盲区：TitanBreakList 单值 `100` 的语义未证（是否为计数无法判断，全搜索 0 命中）；Item/Npc 的 `FileName` 运行时只经 `GetDword + GetString` 路径证明结构，`.chx` 文件本身未校验存在；未接入原型玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj649_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj649_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：第 49–51 张权威表 `TitanBreakList.bin`（1 行 × 1 列，`Value=100`）、`Client/ItemChxList.bin`（2 行 `.chx` 名）、`Client/NpcChxList.bin`（87 行 `.chx` 名）→ `/Game/Data/DT_TitanBreakList`、`DT_ItemChxList`、`DT_NpcChxList`；C++ 只读层 `LXJChxLists::All/FindByIndex(ELXJChxListKind)`、`LXJTitanBreakLists::All/FindByIndex` + 4 条测试；完整证据见 NEXT-SESSION 最新节与 `Docs/reports/LXJ-649-chx-lists.md`。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`item_chx_list_rows=2 npc_chx_list_rows=87 titan_break_list_rows=1`）；`uepy.sh` 51/51 导入 PASS（DT_ItemChxList 2、DT_NpcChxList 87、DT_TitanBreakList 1）；`build_all.sh --skip-level` Succeeded（10:24:20 一次通过）；`run_tests.sh` 113/113 PASS；`log_scan.sh` RESULT: 0；门禁 audit_tooling clean / audit_data matches FIXED_PAYLOAD_17 / harvest up to date / retro OK / preflight ready。
- 偏差/风险：`--check` 首次因 CSV-only 提示引用未定义常量 `ITEM_CHX_LIST_TABLE_PATH`/`NPC_CHX_LIST_TABLE_PATH` 抛 `NameError`，改用 spec 的 `table_path` 后通过；盲区：`TitanBreakList` 单值 100 语义未证（全搜索 0 命中无消费方），`ItemChxList`/`NpcChxList` 仅反编译加载器证据（`GameResourceManager.cpp:3328/:3367`、`AppearanceManager.cpp:310-319`），`.chx` 文件存在性未验；未接玩法/UI；未重烤 Shipping、未跑 PIE。
- 提交：工作提交见 NEXT-SESSION 最新节；指针提交更新 `Docs/workflow/current.json`。
