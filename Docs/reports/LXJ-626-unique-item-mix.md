# LXJ-626 报告：`UniqueItemMixList.bin` → `DT_UniqueItemMixList`

- 卡：`Docs/tasks/LXJ-626-unique-item-mix.md`（data_tables，状态 in_progress → done）
- 结论：固定 CN2025 客户端 `client/Resource/UniqueItemMixList.bin` 的 **126 行 × 14 字段**（严格 UTF-8、行尾 CRLF × 125、无尾换行、无表头无空行无注释）已冻结为 CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_UniqueItemMixList`，并提供只读 C++ `LXJUniqueItemMixes`（`All()` 按 `ResultItemId` 升序 / `FindByResultItemId(int32)`）。
  `ResultItemId` 126 个互异 37500..65095 升序；`ResultCount`/`BaseCount` 恒 1；`BaseItemId` 18 个值各 7 行；`Item1Id == ResultItemId + 1` 126/126；7 个计数字段每行和恒 102；4 条 `Item2Id..Item5Id` 列各 72 个不同值；每行 7 个 id 列全部命中 `UniqueItemOptionList.bin` 的 411 个 id。**未改任何玩法**；列名/含义/单位与消费方都未证，只做 `not_interpreted` 登记。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\UniqueItemMixList.bin`
- CMHFile version base `20040308`（mode=simple，源 7698 B → 解码 7684 B）
- 源 sha256 `fee994111a093f640a300813fbd3a681efb9a18e73b96b8aa19fde37775df3df`
- 解码 sha256 `41e3abeeb9fc616c76216580e3b4d3d13692db57c690784db88f8125bc2d4e44`
- 编码：UTF-8（严格解码，`text.encode("utf-8") == payload` 重编码逐字节相等）；126 行 × 14 个 tab 字段，**CRLF × 125，无尾换行**（实测 `crlf=125 lf=125 cr=125 trailing_nl=False`）
- 字段布局（按源列序，字面 `measured`）：`ResultItemId / ResultCount / BaseItemId / BaseCount / Item1Id / Item1Count / Item2Id / Item2Count / Item3Id / Item3Count / Item4Id / Item4Count / Item5Id / Item5Count`
- 探针：`Saved/AgentScratch/lxj626_probe.py`（`lxj626_probe.txt`）、`Saved/AgentScratch/lxj626_probe2.py`（`lxj626_probe2.txt`）；调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- 126 行数据（无计数头、无空行、无注释），每行 14 个十进制字段：

```
37500 1 37500 1 37501 25 37505 24 37509 24 37513 23 37517 4
37501 1 37500 1 37502 20 37506 30 37510 24 37514 23 37518 3
37502 1 37500 1 37503 15 37507 32 37511 26 37515 25 37519 2
37503 1 37500 1 37504 10 37508 38 37512 30 37516 21 37520 1
...
65093 1 65076 1 65094 20 65082 30 65086 24 65090 23 65094 3
65094 1 65076 1 65095 15 65083 32 65087 26 65091 25 65095 2
65095 1 65076 1 65096 10 65084 38 65088 30 65092 21 65096 1
```

- `ResultItemId`（col0）：126 个互异值，37500..65095 升序；行名 = 十进制 `ResultItemId`
- `ResultCount`（col1）/`BaseCount`（col3）：126/126 行恒 1
- `BaseItemId`（col2）：18 个值 `37500,37521,37900,37921,38300,38321,38700,38721,39000,39021,39400,39421,64971,64992,65013,65034,65055,65076`，每值 7 行
- `Item1Id`（col4）：126 个互异值 37501..65096，`Item1Id == ResultItemId + 1` 126/126
- 计数直方图（`measured`）：`Item1Count` {10:36, 15:36, 20:36, 25:18}；`Item2Count` {24:18, 30:36, 32:36, 38:36}；`Item3Count` {24:54, 26:36, 30:36}；`Item4Count` {21:36, 23:54, 25:36}；`Item5Count` {1:36, 2:36, 3:36, 4:18}
- 7 个计数字段（1/3/5/7/9/11/13）每行和恒 102（126/126）
- 互异值：`Item1Id` 126、`Item2Id` 72、`Item3Id` 72、`Item4Id` 72、`Item5Id` 72

### 1.2 消费方与交叉引用

- 7 个 id 列在 `UniqueItemOptionList.bin`（411 行 × 20 列，base 20040308，已解码）的 411 个 id（37500..65168）中命中均 126/126
- `Item.csv`（ItemList 18075 ids）命中：`ResultItemId` 31/126、`BaseItemId` 28/126、`Item1Id` 31/126、`Item2Id` 30/126、`Item3Id`/`Item4Id`/`Item5Id` 各 35/126
- 文本扫描 `lunaref_utf8`（116 文件）与 client（5110 文件、637058755 B）：`UniqueItemMixList`/`UniqueItemMix`/`UniqueItemOptionList`/`UniqueItemOption`/`uniqueitemmix` 均 0 命中
- 因此 14 列名称/含义/单位与 `UniqueItemOptionList` 的业务关系都只是 `not_interpreted`；不接玩法

## 2. 冻结产物与资产

- `Assets/Data/UniqueItemMixList.csv`（8462 B，UTF-8；表头 `Name,ResultItemId,ResultCount,BaseItemId,BaseCount,Item1Id,Item1Count,Item2Id,Item2Count,Item3Id,Item3Count,Item4Id,Item4Count,Item5Id,Item5Count`；sha256 `af86925b3a30b5256cdcc8f22fe24250fb4c3d52d688414fb65ed7cd7a701d38`）
- `Assets/Data/unique_item_mix_list_schema.json`（50470 B，UTF-8；含 `result_item_id_min/max`、`base_item_ids`、`count_histograms`、`item_list_hits`、`option_list_hits`、`rows_detail` 126 条、`source_format`（utf-8、CRLF、trailing_newline false、utf8_reencode_identical true）、`fields`（15 列证据）、`cross_reference`、`not_interpreted`、`provenance`；sha256 `2907aa554f4b2ca21db67f76ab87499096e0c72fab5fffdd4f4727a1da951e7e`）
- `Assets/Data/authoritative_manifest.json`（32120 B；新增 `unique_item_mix_list` 段；sha256 `8cdd50f2052236aeaa7a619dfb1cce164ea8d5771b2d7e55c5a5a64401c8d719`）
- 官方资产：`/Game/Data/DT_UniqueItemMixList`（`UDataTable` 行类型 `FLXJUniqueItemMixRow : public FTableRowBase`，14 个 `int32` 字段，`Name` 为行名，见 `Source/LingXuJie/LXJUniqueItemMixTable.h`）
- 运行时：`LXJUniqueItemMixes`（`Source/LingXuJie/LXJUniqueItemMix.h/.cpp`）懒加载 `/Game/Data/DT_UniqueItemMixList.DT_UniqueItemMixList`（weak cache，缺表只报一次 `LogTemp Error` `[LingXuJie] UniqueItemMixTable: %s is missing; the unique item mix list stays empty until the table is imported` 并返回空/`nullptr`），`All()` 返回 126 条按 `ResultItemId` 升序，`FindByResultItemId(int32)` 按 id 查。**没有改任何玩法**：原型不读这张表
- 工具：`Tools/authoritative_tables.py` 新增 `UNIQUE_ITEM_MIX_*` 常量、`load_unique_item_mix_list()`、`render_unique_item_mix_list_csv()`、`render_unique_item_mix_list_schema()`、`render_manifest` 段、`build_outputs`/`status_line`/`check_outputs`、`import_unique_item_mix_table()`、`main` 接线（20 张表）

## 3. 偏差与返工

- 第一次 `py Tools/authoritative_tables.py` 报 `TableError: Resource/UniqueItemMixList.bin: expected LF line endings only`（探针记录里 `crlf=125 lf=125`，初始误记为 LF 行尾）。实测字节 `crlf 125 lf 125 cr 125 trailing_nl False` → **CRLF 行尾**。已把 loader 的换行检查改为 CRLF（`text.count("\r\n")==125`、`count("\n")==125`、`count("\r")==125`、不以 `\n` 结尾，`split("\r\n")`），并同步 provenance/schema/manifest/文档/卡的 `line_ending` 为 `CRLF`，重跑通过。

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# UniqueItemMixList : 126 rows, ResultItemId 37500..65095, BaseItemId 18 distinct, counts sum 102 on 126/126
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_UniqueItemMixList rows=126

bash Tools/run_tests.sh
# completed=63 failed=0 / ALL TESTS PASSED

py Tools/preflight.py
# PREFLIGHT: ready
```

- 构建：`py Tools/editor_restart.py --action close --reason "LXJ-626 class layout: new FLXJUniqueItemMixRow USTRUCT for DT_UniqueItemMixList"` → `editor: closed`；`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`；`powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `MCP server is listening on 127.0.0.1:8000`；`powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `layout applied`
- 测试：`LingXuJie.UniqueItemMix.Table`（126 行 + 5 锚点行 37500/37503/37521/65093/65095 逐 14 字段 + 行名=十进制 `ResultItemId` + 126 id 升序 + `Item1Id == ResultItemId+1` + 计数和 102 + 18 个 BaseItemId 各 7 行 + 直方图/互异值）与 `LingXuJie.UniqueItemMix.Reader`（`All()` 126 升序、首尾行、`FindByResultItemId` 37500/65095 命中、0/37499/65096 返回 nullptr）均 Success

## 5. 盲区

- 没有找到读取 `UniqueItemMixList.bin` 的反编译消费方源码/文档（client 与 `lunaref_utf8` 扫描 0 命中）；列含义、单位与业务关系只是 `not_interpreted`
- 未接入原型玩法（未改数值/HUD/关卡）；未重烤 Shipping、未跑 PIE（本卡无视觉改动）
- 同批候选 `UniqueItemOptionList.bin`（411 行 × 20 列）、`UniqueItemOptionList` 与 `UniqueItemMixList` 的业务关系仍未解；`ItemMixList.bin` 等表留待后续轮次
