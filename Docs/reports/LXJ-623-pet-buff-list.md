# LXJ-623 报告：`PetBuffList.bin` → `DT_PetBuffList`

- 卡：`Docs/tasks/LXJ-623-pet-buff-list.md`（data_tables，状态 in_progress → done）
- 结论：固定 CN2025 客户端 `client/Resource/PetBuffList.bin` 的 **564 行 × 6 字段**（UTF-8、行尾 CRLF、无尾换行、
  第 1 行为计数头 `564` + 5 个空字段）已冻结为 CSV/schema/manifest、导入官方 `UDataTable`
  `/Game/Data/DT_PetBuffList`，并提供只读 C++ `LXJPetBuffList`（`All()` 按 `EntryId` 升序 / `FindByEntryId(int32)`）。
  六列全为整数：`EntryId` 1..564 连续唯一且 `EntryIdCopy == EntryId` 564/564、`GroupId` 31 个取值（1..29,32,33）、
  `Value1` 25 个取值（3..100，其中 100 出现 493 次）、`Value2` 100 个取值（2..140）、`Flag` 恒 0。
  **未改任何玩法**；六列的名称只是字面占位，含义、单位与消费方都未证，只做 `not_interpreted` 登记。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\PetBuffList.bin`
- CMHFile version base `20230131`（aes-256-ecb-zero-key，源 11470 B → 解码 11455 B）
- 源 sha256 `c7e76cca5e46e45ca96d1c2278d5ac4e8fa6da27b21153d74e59a0b9c305d594`
- 解码 sha256 `333de6be39c48ba1e55271b90c6fc323ff19c31ae2db22a67ca85b1de2f99c88`
- 编码：UTF-8；565 行（1 行计数头 + 564 行数据）× 6 个 tab 字段，CRLF 564 行，无尾换行
- 字段布局（按源列序，字面 `measured`）：`EntryId / EntryIdCopy / GroupId / Value1 / Value2 / Flag`
- 探针：`Saved/AgentScratch/lxj623_probe.py`（`lxj623_probe.txt`）、`lxj623_pattern.py`、
  `lxj623_cross.py`、`lxj623_petlist_probe.py`、`lxj623_hist.py`；均调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- 第 1 行 = `564\t\t\t\t\t`（值 = 数据行数 564 + 5 个空字段）；数据行 564 行、每行 6 个整数
- `EntryId`（col0）：1..564 连续升序互异；行名 = 十进制 `EntryId`
- `EntryIdCopy`（col1）：与 `EntryId` 每行相等 564/564
- `GroupId`（col2）：31 个取值 `1..29,32,33`（缺 30/31），直方图
  `{1:30,2:23,3:27,4:9,5:3,6:29,7:3,8:3,9:3,10:28,11:28,12:25,13:25,14:24,15:21,16:15,17:17,18:17,19:17,20:21,
  21:21,22:16,23:24,24:18,25:21,26:21,27:21,28:18,29:18,32:9,33:9}`；在文件顺序里不连续（94 个 runs）
- `Value1`（col3）：25 个取值 3..100，直方图
  `{3:2,5:1,6:2,7:1,8:1,9:1,10:32,11:1,12:2,14:2,15:1,16:2,17:1,18:2,19:1,20:3,21:2,22:3,23:2,24:2,25:2,26:2,
  27:2,28:1,100:493}`
- `Value2`（col4）：100 个取值 2..140，直方图（最高频 `20:25,30:19,10:18,50:18,15:17,40:17,45:13,60:13,100:12,
  5:12,35:12,25:18,90:9,80:9`，其余 8 个值各 8 次或以下）
- `Flag`（col5）：564/564 为 0
- 锚点行（EntryId, EntryIdCopy, GroupId, Value1, Value2, Flag）：
  `1 → (1, 1, 2, 3, 3, 0)`；`13 → (13, 13, 5, 100, 100, 0)`；`100 → (100, 100, 11, 100, 20, 0)`；
  `390 → (390, 390, 1, 10, 130, 0)`；`421 → (421, 421, 2, 25, 25, 0)`；`564 → (564, 564, 15, 100, 34, 0)`

### 1.2 关系证据与交叉引用（`measured`，小整数巧合，不构成外键证据）

- `EntryIdCopy == EntryId` 564/564；`Flag` 恒 0 564/564；按 `GroupId` 分组 31 组，组大小
  `[(3,4),(9,3),(15,1),(16,1),(17,3),(18,3),(21,6),(23,1),(24,2),(25,2),(27,1),(28,2),(29,1),(30,1)]`
- 交叉扫描（值存在性，非引用证明）：`SkillList.bin` `EntryId` 147/564、`GroupId` 564/564、`Value1` 564/564、
  `Value2` 364/564；`MonsterList.bin` `EntryId` 465/564、`GroupId` 564/564、`Value1` 564/564、`Value2` 512/564；
  `ItemList.bin` 全 0/564。这些取值都是小整数，命中只说明值域重叠，不作外键。
- 消费方扫描：`lunaref_utf8`（116 文件）+ client（5110 文件、637058755 B）中 `PetBuffList`/`PetBuff`/`petBuff`/
  `PetList`/`PetMergeList` 0 命中；`pet` 71 命中在无关文件（如 `EffectManager.cpp`、`cWindowManager.cpp`、
  `Image/buf_msg.bin` 等），未发现本表读取方
- 同批探针：`client/Resource/PetList.bin`（base 20230131，解码 31530 B，GBK，138 行 × 51 列）、
  `PetMergeList.bin`（base 20230131，解码 4530 B，CP949，114 行 × 5 列）、`PetRule.bin`（base 15042016 blocked）
  未接入，只登记在候选表

## 2. 冻结产物

- `Assets/Data/PetBuffList.csv`：表头 `Name,EntryId,EntryIdCopy,GroupId,Value1,Value2,Flag`，行名 = 十进制 `EntryId`，
  564 行，13083 B，sha256 `1063e41db364aaae5114c66b8b508f5034548b5365794b95ae496449e5b48d43`
- `Assets/Data/pet_buff_list_schema.json`：`fields` 7 列证据（`measured`）、`source_fields=6`、`source_lines=565`、
  `count_header`（line 1 / value "564" / empty_fields 5）、`source_format`（line_ending CRLF / trailing_newline false /
  data_lines 564）、`rows=564`、`entry_id_min/max`、`entry_id_copy_equals_entry_id_rows`、`group_id_histogram/distinct`、
  `value1_histogram/distinct`、`value2_histogram/distinct`、`flag_zero_rows`、`cross_reference`、
  `not_interpreted` 3 条、源/解码 sha256 provenance，6073 B，
  sha256 `e62dd972ce0e5bb8f9b27d9440882ccd605ae2dc546f94eff17728a20469c267`
- `Assets/Data/authoritative_manifest.json` 的 `pet_buff_list` 段（26897 B，
  sha256 `8b1733867bf97c21c5aa7931f2c9d4d80b54acbedd89c74c36f718e3116f06c7`）
- `Content/Data/DT_PetBuffList.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_PetBuffList`（官方 `UDataTable`，行类型 `FLXJPetBuffListRow : public FTableRowBase`）
- `Source/LingXuJie/LXJPetBuffListTable.h`：6 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="PetBuffList") int32`
  字段：`EntryId / EntryIdCopy / GroupId / Value1 / Value2 / Flag`
- `Source/LingXuJie/LXJPetBuffList.h/.cpp`：`FLXJPetBuffListDef` 同 6 字段；`LXJPetBuffList::All()`（564 条按 `EntryId` 升序）、
  `FindByEntryId(int32)`；weak cache 懒加载 `/Game/Data/DT_PetBuffList.DT_PetBuffList`，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJPetBuffListTests.cpp`（2 条测试）：
  - `LingXuJie.PetBuffList.Table`：`/Game/Data/DT_PetBuffList` 564 行；6 个锚点行（1/13/100/390/421/564）逐字段；
    行名 = 十进制 `EntryId`；`EntryIdCopy == EntryId` 564/564；`Flag` 全 0；`GroupId` 31 值逐一直方图 + 30/31 缺席；
    `Value1` 25 值逐一直方图 + `Value1==100` 493 行；`Value2` 100 个不同值 2..140
  - `LingXuJie.PetBuffList.Reader`：`All()` 564 且按 `EntryId` 严格升序；首 `1`（1/1/2/3/3/0）、末 `564`（564/564/15/100/34/0）；
    `FindByEntryId` 对全部 564 条命中；锚点 13、421；未命中 0 / 565 返回 nullptr

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# PetBuffList : 564 rows, EntryId 1..564, GroupId 31 distinct, Value1 25 distinct, Value2 100 distinct, zero flag 564/564
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetBuffList rows=564   （以及前十六张表逐表 PASS）

bash Tools/run_tests.sh
# completed=57 failed=0 / ALL TESTS PASSED
```

- 编译：`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`
- 编辑器：`py Tools/editor_restart.py --action close --reason "LXJ-623 class layout: new FLXJPetBuffListRow USTRUCT for DT_PetBuffList"` →
  `EditorGuard.ps1 -Action restart` → MCP 就绪 → `SetupLayout.ps1` (`layout applied`)
- 测试日志 `Saved/Logs/tests.log`：`LingXuJie.PetBuffList.Reader` 与 `.Table` 均 `Result={Success}`，无 `Assertion failed`/`Fatal error`
- 表数据与源逐字节重算一致（`--check` 的 sha256 校验覆盖 CSV/schema/manifest）

## 5. 偏差与返工

- 无返工。规划阶段先确认首行 `564\t\t\t\t\t` 是计数头（值 = 数据行数）而非数据行，loader 把计数头与 564 行数据分开断言。
- `Docs/AUTHORITATIVE-TABLES.md` 由“已接入十六张”更新为“已接入十七张”，并补 PetBuffList 的逐行摘要、库存表行、覆盖与盲区。

## 6. 盲区

- 没有消费方源码/文档证明 `PetBuffList.bin` 的读取方（`lunaref_utf8` 与 client 扫描 `PetBuffList`/`PetBuff` 0 命中）。
- 六列名称只是字面占位（`EntryId/EntryIdCopy/GroupId/Value1/Value2/Flag`），含义、单位、分组/取值关系都只是
  `not_interpreted`，不进玩法；跨表 `Value` 命中小整数巧合，不构成外键。
- 该表未接入任何玩法/UI/经济/宠物系统（未改数值/HUD/关卡）。
- 同批候选 `PetMergeList.bin`、`PetList.bin`、`Jobskill.bin`、`SkillAreaList.bin`、`GuildLevel.bin` 等仍未接入。
- 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
