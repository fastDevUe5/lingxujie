# LXJ-643 报告：TitanMixList.bin → DT_TitanMixList（第三十七张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\TitanMixList.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20040308`，mode `simple`；源 **235981 B** sha256 `d496fec7e52ebcf43180915df44cd55122a3b842e4c569b2f2962399839b9a65` → 解码 **235967 B** sha256 `e50b71a6cd3368df041b641170d0dc866f810d896bb71d0781f98babee906886`。
- 字符：严格 CP949（解码成功且重编码逐字节相等；`utf-8` 解码失败）。
- 行：1404 行 × 27 个 tab token，CRLF × 1403、无尾换行，无表头/空行/注释。
- 复现探针：`Saved/AgentScratch/lxj643_probe.py`、`lxj643_ids.py`、`lxj643_anchors.py`（容器/解码/直方图/锚点/交叉引用）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 表头 23 列（第 1 列 `Name` 为行名）：
`Name,EntryId,BaseItemId,BaseItemName,BaseCount,ResultItemId,ResultItemName,ResultCount,Value6,Value7,MaterialCount,Material1Id,Material1Name,Material1Qty,Material2Id,Material2Name,Material2Qty,Material3Id,Material3Name,Material3Qty,Material4Id,Material4Name,Material4Qty`。

- 行名 = 十进制 `EntryId`（1-based 源行号 1..1404）。
- 源列 0..20 落 CSV；源列 21..26 在全部 1404 行恒空，只在 schema `source_columns` 记录（`empty_integer_normalized_to=0`、`empty_name_normalized_to=""`）。
- 直方图与 distinct：col0 774 不同 id（41000..64361，非单调）、col1 762 不同、col2 `{1:596,5:480,4:128,6:90,2:62,12:48}`、col3 881 不同、col4 881 不同、col5 恒 5、col6 `{10000:676,5000:200,10500:200,22050:200,0:128}`、col7 42 值、col8 `{3:1204,1:128,4:72}`；4 组材料槽 (id,name,qty) 非空 1404/1276/1276/72（distinct id 21/19/10/2）；6 组 id↔name 全一致、无半空槽。
- 40 个完全重复行组 / 128 行（最大 6 次），无唯一键 → `EntryId` 是源行序号，不是业务主键。
- 4 个锚点行（全字段，实测，见 schema `anchor_rows`）：EntryId `1`、`1113`、`1131`、`1404`。
- `not_interpreted` 4 条：列语义、无消费方、重复行/无业务键、cols21-26 恒空。

## 3. 交叉引用与候选（measured）

- 扫描 client + `.scratch/lunaref_utf8` 共 5139 文件 / 628370016 B（内容 ≤8 MiB），搜 `TitanMixList` / `TitanMix` / `titanmix` / `TITANMIX` 均 **0 命中**；UI 文本 `TITANMIX_DLG` 只命名泰坦制造窗口，不给字段语义。
- `ItemList.bin` distinct-id 命中：BaseItemId 135/774、ResultItemId 80/881、Material1Id 20/21（缺 64414）、Material2Id 19/19、Material3Id 8/10（缺 64415/64416）、Material4Id 0/2；未命中的 id 保留字面整数。
- 同批未接候选：`ItemMixList.bin`、`FlagNpcInfo.bin`、`TitanBreakList.bin` 等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_TitanMixList`（官方 `UDataTable`，1404 行，`Content/Data/DT_TitanMixList.uasset` 1122505 B sha256 `167b4956433fc64303211464bc84fafcae83114b2d3d4174066e4b111b6ac5c1`，不入 git）。
- 行类型：`FLXJTitanMixListRow : public FTableRowBase`（`Source/LingXuJie/LXJTitanMixListTable.h`）：22 个字段（`EntryId`、`BaseItemId`、`FString BaseItemName`、`BaseCount`、`ResultItemId`、`FString ResultItemName`、`ResultCount`、`Value6`、`Value7`、`MaterialCount`，以及 4 组 `Material<n>Id / Material<n>Name / Material<n>Qty`）；`Name` 为行名。
- 运行时：`LXJTitanMixLists`（`Source/LingXuJie/LXJTitanMixList.h/.cpp`）弱缓存懒加载 `DT_TitanMixList`，缺表报一次错误并返回空；`All()` 返回 1404 条按 `EntryId` 升序；`FindByEntryId(int32)` 线性查。**未改任何玩法**。
- 测试：`LingXuJie.TitanMixList.Table`（1404 行 + 行名 1..1404 全在且 EntryId 匹配 + 4 锚点行全字段 + distinct/直方图/材料槽一致性 + 重复签名 40 组/128 行/max 6 + 0/1405 不存在），`LingXuJie.TitanMixList.Reader`（`All()` 1404 且 EntryId 1..1404 升序、`FindByEntryId` 全命中、4 锚点字段、0/1405 为 nullptr）。
- 冻结产物：`Assets/Data/TitanMixList.csv` 299318 B sha256 `34552ba75de034ef191ad77e7b361f03b7ddcb76bdd1b9f54cc34a66639082b9`；`Assets/Data/titan_mix_list_schema.json` 13961 B sha256 `e79271bbb08a1914cb342d956a7498ae6ceeb8197b3c76a085217a559ee0af1b`；`Assets/Data/authoritative_manifest.json` 69608 B sha256 `dc5d788953b7dd9fba7895d621f768be7bb2c5b13f388363193cccc7c3111bf4`（`titan_mix_list` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# TitanMixList : 1404 rows, EntryId 1..1404, duplicate groups 40 (128 rows, max 6), ItemList hits base 135/774 result 80/881 materials 20/21 19/19 8/10 0/2
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tower_of_honor_info_rows=120 titan_mix_list_rows=1404
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanMixList rows=1404
bash Tools/run_tests.sh
# completed=97 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：`check_outputs` 材料列索引首版误写 `9 + slot*3`（取到 `MaterialCount`），已修正为 `10 + slot*3`（row tuple：0 EntryId,1-3 Base,4-6 Result,7 Value6,8 Value7,9 MaterialCount,10..21 四组材料）。
- 偏差：任务卡验收期望行写的「27 source columns, 23 CSV columns」不是工具实际打印文案；实测文案为上面的 `TitanMixList : 1404 rows, EntryId 1..1404, duplicate groups ...`（卡已同步）。
- 引擎核实：`DataTableCSV.cpp:249-254` 仅 `bPreserveExistingValues` 时跳过空 cell；`StrProperty.cpp.inl:115` ImportText 无 `PPF_Delimited` 时空串成功返回空 FString，实测空名称列 1404 行导入通过。
- 盲区：
  - 无消费方证据（5139 文件 / 628,370,016 B 扫描 0 命中）；列语义、单位、运行期机制全部 `not_interpreted`；未接玩法/UI。
  - 40 个完全重复行组 / 128 行，无业务主键；`cols21-26` 恒空只在 schema 记录。
  - 未重烤 Shipping、未跑 PIE（无视觉改动）。

## 7. 最终验证（measured）

- `py Tools/authoritative_tables.py --check` → exit 0，`TitanMixList : 1404 rows, EntryId 1..1404, duplicate groups 40 (128 rows, max 6), ItemList hits base 135/774 result 80/881 materials 20/21 19/19 8/10 0/2`，`titan_mix_list_rows=1404`（输出存 `Saved/AgentScratch/lxj643_check_final.txt`）。
- 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-643 class layout: new FLXJTitanMixListRow USTRUCT for DT_TitanMixList"`，08:02 实测，限流 0/3）→ `bash Tools/build_all.sh --skip-level` 08:03 `Result: Succeeded` exit 0 → `EditorGuard.ps1 -Action restart` 08:03:39 `MCP server listening on 127.0.0.1:8000` → `Tools\SetupLayout.ps1` 布局应用。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 写盘产物 + `AUTHORITATIVE_TABLES: PASS ... titan_mix_list_rows=1404` + 37 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`，含 `table=/Game/Data/DT_TitanMixList rows=1404`。
- `bash Tools/run_tests.sh` → `completed=97 failed=0` / `ALL TESTS PASSED`；`LingXuJie.TitanMixList.Table` 与 `LingXuJie.TitanMixList.Reader` 均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 门禁：`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → 末行 `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `lessons: 177 (enforced=57, documented=120, debt=0) RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
