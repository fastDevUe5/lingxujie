# LXJ-644 报告：ItemMixList.bin → DT_ItemMixList（第三十八张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\ItemMixList.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20230131`，aes-256-ecb-zero-key；源 **6143086 B** sha256 `2e3e21a57c4dbb2ceae464d55c8d2543cb22537f0cf41594e91f2e854a5c1ae4` → 解码 **6143069 B** sha256 `7e035f3db86bfeb5a1140830e1b37d88939cacc3b31ad1ac19273581b5628857`。
- 字符：严格 CP949（解码成功且重编码逐字节相等）。
- 行：65312 行 × 28 个 tab token，CRLF × 65311、无尾换行，无表头/空行/注释。
- 复现探针：`Saved/AgentScratch/lxj644_probe.py`、`lxj644_analyze.py`、`lxj644_analyze2.py`、`lxj644_hist.py`（容器/解码/直方图/锚点/交叉引用）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 表头 30 列（第 1 列 `Name` 为行名）：
`Name,EntryId,BaseItemId,Flag1,BaseItemName,BaseCount,ResultItemId,ResultItemName,ResultCount,Value7,Value8,MaterialCount,Material1Id,Material1Name,Material1Qty,Material2Id,Material2Name,Material2Qty,Material3Id,Material3Name,Material3Qty,Material4Id,Material4Name,Material4Qty,Material5Id,Material5Name,Material5Qty,Material6Id,Material6Name,Material6Qty`。

- 行名 = 十进制 `EntryId`（1-based 源行号 1..65312）。
- 空整数归一为 `0`、空名称归一为 `""`（源列 0..27 全部落 CSV；col9 `MaterialCount` 与 6 组材料槽非空计数 65312/65312 一致，无半空槽）。
- 直方图与 distinct：col0 13752 不同 id（8000..64358，非单调，下降 679 次）、col1 Flag1 `{0:1127,1:64185}`、col2 名 13744 不同、col3 BaseCount `{1:1080,2:954,3:2640,4:12544,5:14440,6:24120,7:7504,8:224,9:45,10:1310,11:11,12:84,13:338,18:18}`、col4 13455 不同 id、col5 名 13451 不同、col6 ResultCount `{1:53406,2:11906}`、col7 624 值 0..450000000（0:991）、col8 Value8 `{5000:23856,6000:50,7000:340,8000:260,9000:20,10000:40786}`、col9 MaterialCount `{0:904,1:51860,2:12227,3:268,4:36,6:17}`（无 5）。
- 6 组材料槽 (id,name,qty) 非空 64408/12548/321/53/17/17（distinct id 11693/80/31/17/8/5，distinct name 11692/80/31/17/8/5，distinct qty 38/31/29/15/9/9）；8 组 id↔name 0 mismatch；整行 0 重复。
- 8 个 id 列 distinct 100% 命中 ItemList：BaseItemId 13752/13752、ResultItemId 13455/13455、材料槽 11693/11693、80/80、31/31、17/17、8/8、5/5；源名韩文与 Item.csv 中文 DisplayName 仅 2 行相同（名称为候选标签，不作语义）。
- 5 个锚点行（全字段，实测，见 schema `anchor_rows`）：EntryId `1`、`11884`、`63430`、`63466`、`65312`。
- `not_interpreted`：列语义、无消费方、EntryId 只是源行序号、未接玩法。

## 3. 交叉引用与候选（measured）

- 扫描 client + `.scratch/lunaref_utf8` 共 5139 文件 / 628370016 B，搜 `ItemMixList` / `ItemMix` / `itemmix` / `ITEMMIX` 均 **0 命中**（无消费方）。
- 同批未接候选：`FlagNpcInfo.bin`、`TitanBreakList.bin`、`ModList_M.bin` / `ModList_W.bin` 等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_ItemMixList`（官方 `UDataTable`，65312 行，`Content/Data/DT_ItemMixList.uasset` 59957173 B sha256 `a1991ab68492f66acbb39e2a9f4cd7602f93b53ce3e60d34b6af528f6b58041a`，不入 git）。
- 行类型：`FLXJItemMixListRow : public FTableRowBase`（`Source/LingXuJie/LXJItemMixListTable.h`）；CSV 的 `Name` 是行名，其余 29 列为字段（`EntryId`、`BaseItemId`、`Flag1`、`FString BaseItemName`、`BaseCount`、`ResultItemId`、`FString ResultItemName`、`ResultCount`、`Value7`、`Value8`、`MaterialCount`，以及 6 组 `Material<n>Id / Material<n>Name / Material<n>Qty`）。
- 运行时：`LXJItemMixLists`（`Source/LingXuJie/LXJItemMixList.h/.cpp`）弱缓存懒加载 `DT_ItemMixList`，缺表报一次错误并返回空；`All()` 返回 65312 条按 `EntryId` 升序；`FindByEntryId(int32)` 线性查。**未改任何玩法**。
- 测试：`LingXuJie.ItemMixList.Table`（65312 行 + 行名 1..65312 全在且 EntryId 匹配 + 5 锚点行全字段 + distinct/直方图/材料槽/名称一致/无半空槽/无重复行 + 0/65313 不存在），`LingXuJie.ItemMixList.Reader`（`All()` 65312 且 EntryId 1..65312 升序、`FindByEntryId` 全命中、5 锚点字段、0/65313 为 nullptr）。
- 冻结产物：`Assets/Data/ItemMixList.csv` 8338731 B sha256 `8ad62d1646c6fc4e04f8b144657324c1e2ded25c290cc8642b67b90049a01d7a`；`Assets/Data/item_mix_list_schema.json` 16921 B sha256 `07d5f32cc5536f18fc8453fb9f25e2bf65cadcdaccdeb971aecd37d2a4c92658`；`Assets/Data/authoritative_manifest.json` 71899 B sha256 `069695101793c680cc3b74e4df3eb007b5f64aab9cea15af0b319982b803712c`（`item_mix_list` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# ItemMixList : 65312 rows, EntryId 1..65312, material slots 64408/12548/321/53/17/17, ItemList hits base 13752/13752 result 13455/13455 slots 11693/11693 80/80 31/31 17/17 8/8 5/5
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... titan_mix_list_rows=1404 item_mix_list_rows=65312
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemMixList rows=65312
bash Tools/run_tests.sh
# completed=99 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：工具常量 `ITEM_MIX_ANCHORS` 首版把前两个锚点写成 32 元素（应 29 = EntryId + 28 token），`load_item_mix_list` 锚点校验直接报差异，已修正为 6 组完整槽位。
- 偏差：C++ 生成器首版 `FString X = ;` 造成编译错误（C2760/C2059），已改为无初始化器；测试里 `FString::Printf` 无格式占位符触发 UE C7595 即时格式检查，已改为纯字面量。
- 引擎核实：空 FString 列 65312 行全部导入成功（`DataTableCSV.cpp:249-254` + `StrProperty.cpp.inl` ImportText 语义）。
- 盲区：
  - 无消费方证据（5139 文件 / 628,370,016 B 扫描 0 命中）；列语义、单位、运行期机制全部 `not_interpreted`；未接玩法/UI。
  - EntryId 只是源行序号（col0 非单调），不是业务主键。
  - 未重烤 Shipping、未跑 PIE（无视觉改动）。

## 7. 最终验证（measured）

- `py Tools/authoritative_tables.py --check` → exit 0，`ItemMixList : 65312 rows, EntryId 1..65312, material slots 64408/12548/321/53/17/17, ItemList hits base 13752/13752 result 13455/13455 slots 11693/11693 80/80 31/31 17/17 8/8 5/5`，`item_mix_list_rows=65312`。
- 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-644 class layout: new FLXJItemMixListRow USTRUCT for DT_ItemMixList"`）→ `bash Tools/build_all.sh --skip-level` 08:19:09 `Result: Succeeded` → `EditorGuard.ps1 -Action restart` 08:19:34 `MCP server listening on 127.0.0.1:8000` → `Tools\SetupLayout.ps1` 布局应用。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 写盘产物 + `AUTHORITATIVE_TABLES: PASS ... titan_mix_list_rows=1404 item_mix_list_rows=65312` + 38 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`，含 `table=/Game/Data/DT_ItemMixList rows=65312`。
- `bash Tools/run_tests.sh` → `completed=99 failed=0` / `ALL TESTS PASSED`；`LingXuJie.ItemMixList.Table` 与 `LingXuJie.ItemMixList.Reader` 均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 门禁：`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → 末行 `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
