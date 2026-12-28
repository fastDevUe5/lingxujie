# LXJ-622 报告：`itemReinforceList.bin` → `DT_ItemReinforceList`

- 卡：`Docs/tasks/LXJ-622-item-reinforce-list.md`（data_tables，状态 in_progress → done）
- 结论：固定 CN2025 客户端 `client/Resource/itemReinforceList.bin` 的 40 行 × 4 字段（严格 UTF-8，无表头，CRLF，无尾换行）已冻结为
  CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_ItemReinforceList`，并提供只读 C++
  `LXJItemReinforces`（`All()` 按 `ItemId` 升序 / `FindByItemId(int32)`）。
  `ItemId` 40 个互异（50000..50069 分两段：50000..50019、50050..50069，40/40 命中 `ItemList.bin`）；
  `Code` 1..20 每值恰 2 行；`Value1`/`Value2` 为客户端十进制字面量（各 15 个不同取值，尾随源空格已去）。
  **未改任何玩法**；`Code`/`Value1`/`Value2` 的含义、单位与消费方都未证，只做 `not_interpreted` 登记。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\itemReinforceList.bin`
- CMHFile version base `20150413`（aes-256-ecb-zero-key 模式，源 926 B → 解码 905 B）
- 源 sha256 `7fb505cc174e0ae9fdb00b44493c989caa07713aabe7efe5d1e91603a862c724`
- 解码 sha256 `5f7aa39de4edc9f8ffeb1c9efca54867697c815a6b8f2a11b266baa477d366dd`
- 编码：严格 UTF-8；40 行 × 4 个 tab 字段，无表头、无尾换行，CRLF 行尾；字段 0/1 为非负整数，字段 2/3 为十进制字面量
- 字段布局（按源列序，`measured`）：`ItemId / Code / Value1 / Value2`
- 探针：`Saved/AgentScratch/lxj622_probe.py`（输出 `lxj622_probe.txt`）、`Saved/AgentScratch/lxj622_detail.py`
  （输出 `lxj622_detail.txt`）；均调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- `ItemId`：40 个互异；两段连续 50000..50019 与 50050..50069（缺 50020..50049）；40/40 命中 `ItemList.bin`
  （名称如 50000 玄玉、50010 寒冰水晶、50050 高级玄玉、50069 高级钻石）；行名 = 十进制 `ItemId`
- `Code`：1..20 每值恰 2 行（直方图全为 2）；两段 20 行的序列相同：
  `20,15,16,17,18,19,1,2,13,14,7,5,6,3,4,8,9,10,11,12`
- `Value1`：40/40 带 1 个尾随空格（已去）；15 个不同字面量：`0.30, 0.60, 1.50, 3.00, 12.0, 24.0, 30.0, 60.0,
  120.0, 240.0, 500.0, 1000.0, 1666.7, 2000.0, 3333.3`（1 位小数 28 行、2 位 12 行）
- `Value2`：39/40 带 1 个尾随空格（仅第 40 行 50069 无，已去）；15 个不同字面量：`0.0030, 0.0060, 0.015,
  0.030, 0.120, 0.240, 0.30, 0.60, 1.20, 2.40, 5.0, 10.0, 16.67, 20.0, 33.33`（1/2/3/4 位小数 4/14/12/10 行）
- 锚点行（ItemId, Code, Value1, Value2）：
  `50000 → (20, 120.0, 1.20)`；`50001 → (15, 0.30, 0.0030)`；`50010 → (7, 1666.7, 16.67)`；
  `50019 → (12, 12.0, 0.120)`；`50050 → (20, 240.0, 2.40)`；`50060 → (7, 3333.3, 33.33)`；
  `50069 → (12, 24.0, 0.240)`

### 1.2 关系证据（`measured`，未证明因果）与交叉引用

- 同 `Code` 的两行（低 50000+i 与高 50050+i，i=0..19）中：`Value1` 恰为 2 倍 19/20 对；`Value2` 恰为 2 倍 19/20 对；
  唯一例外 `50010 (1666.7, 16.67) → 50060 (3333.3, 33.33)`
- `Value2` 与 `Value1/100` 精确相等 38/40 行；例外 `50010`（16.67 vs 16.667，+0.003）与
  `50060`（33.33 vs 33.333，-0.003），两者都是把 `16.667`/`33.333` 四舍五入到 2 位小数
- 这两条只做字面证据与 `not_interpreted` 登记，不写成玩法公式
- 消费方扫描：`lunaref_utf8`（116 文件）+ client 可执行文件扫描 `itemReinforceList`/`itemReinforce` 0 命中；
  `Reinforce` 3 命中仅在 `cScriptManager.cpp` / `cWindowManager.cpp` / `cWindowManager.h`（UI 窗口名，非本表消费方）

## 2. 冻结产物

- `Assets/Data/ItemReinforceList.csv`：表头 `Name,ItemId,Code,Value1,Value2`，行名 = 十进制 `ItemId`，
  40 行，1059 B，sha256 `6954aa25f3478529dad7c407c5e5d1a5ff4904dd9bdba8bd608ef420bd09a535`
- `Assets/Data/item_reinforce_list_schema.json`：`fields` 5 列证据（`measured`）、`source_fields=4`、`source_lines=40`、
  `rows=40`、`item_id_min/max`、`code_min/max/histogram/sequence`、`block_one_item_ids`/`block_two_item_ids`、
  `value1/2_distinct_literals`、`value1/2_trailing_space_rows`、`value2_rows_without_trailing_space`、
  `pairs_where_same_code_row_plus_50_doubles_value1`（19 对）与 `..._does_not_double_value1`（1 对）、
  `rows_where_value2_equals_value1_div_100`（38）与 `value2_div_100_exception_rows`（2）、`cross_reference`（40/40）、
  `not_interpreted` 2 条、源/解码 sha256 provenance，5927 B，
  sha256 `b9f336c31f99d2f9dd105bbfe7574168331278263320c77f69cb3c2afa568143`
- `Assets/Data/authoritative_manifest.json` 的 `item_reinforce_list` 段（来源 sha256、行数、范围、列、note）
- `Content/Data/DT_ItemReinforceList.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_ItemReinforceList`（官方 `UDataTable`，行类型 `FLXJItemReinforceListRow : public FTableRowBase`）
- `Source/LingXuJie/LXJItemReinforceListTable.h`：`FLXJItemReinforceListRow { int32 ItemId; int32 Code; FString Value1; FString Value2; }`
  （4 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="ItemReinforceList")`；Value1/2 保留字面量文本，不经浮点）
- `Source/LingXuJie/LXJItemReinforces.h/.cpp`：`FLXJItemReinforceListDef` 同 4 字段；`LXJItemReinforces::All()`（40 条按 `ItemId` 升序）、
  `FindByItemId(int32)`；weak cache 懒加载 `/Game/Data/DT_ItemReinforceList.DT_ItemReinforceList`，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJItemReinforcesTests.cpp`（2 条测试）：
  - `LingXuJie.ItemReinforceList.Table`：`/Game/Data/DT_ItemReinforceList` 40 行；7 个锚点行（50000/50001/50010/50019/50050/50060/50069）逐字段
    （含字面量文本比较）；行名 = 十进制 `ItemId`；40 个不同 `ItemId`；两段各 20 行；`Code` 在 1..20 且每个值行数 = 2；
    `Value1`/`Value2` 各 15 个不同字面量；40/40 命中 `DT_Item`；同码配对同 `Code` 20 对、双倍 19/19 对、唯一例外为 50010/50060；
    `Value2 == Value1/100` 38 行，例外仅 50010/50060
  - `LingXuJie.ItemReinforceList.Reader`：`All()` 40 且按 `ItemId` 严格升序；首 50000（20/120.0/1.20）、末 50069（12/24.0/0.240）；
    `FindByItemId` 对全部 40 条返回同一行；锚点 50010（7/1666.7/16.67）、50060（7/3333.3/33.33）；
    未命中 50020/50049/0/50070 返回 nullptr

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# ItemReinforceList : 40 rows, ItemId 50000..50069, Code 1..20, Value1 15 distinct, Value2 15 distinct, item refs 40/40
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemReinforceList rows=40   （以及前十五张表逐表 PASS）

bash Tools/run_tests.sh
# completed=55 failed=0 / ALL TESTS PASSED
```

- 编译：`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（21:18:14，exit 0）
- 编辑器：`py Tools/editor_restart.py --action close --reason "LXJ-622 class layout: ..."` → 关闭 pid 18824 →
  `EditorGuard.ps1 -Action restart` → MCP 21:18:36 就绪 → `SetupLayout.ps1` (`layout applied`)
- 测试日志 `Saved/Logs/tests.log`：`LingXuJie.ItemReinforceList.Reader` 与 `.Table` 均 `Result={Success}`，无 `Assertion failed`/`Fatal error`
- 表数据与源逐字节重算一致（`--check` 的 sha256 校验覆盖 CSV/schema/manifest）

## 5. 偏差与返工

- 无返工。规划阶段发现 CSV 中 `Code` 序列在 loader 的校验里需要写进 schema（`code_sequence`），已随首版一起落地。
- `Docs/AUTHORITATIVE-TABLES.md` 由“已接入十五张”更新为“已接入十六张”，并补 ItemReinforceList 的逐行摘要、库存表行、覆盖与盲区。

## 6. 盲区

- 没有消费方源码/文档证明 `itemReinforceList.bin` 的读取方（`lunaref_utf8` 与 client 二进制扫描 0 命中；`Reinforce` 仅 UI 窗口名）。
- `Code`（1..20）与 `Value1`/`Value2`（十进制字面量）的运行时含义、单位、双倍与 ÷100 关系的原因都只是
  `not_interpreted`/`hypothesis`，不进玩法。
- 该表未接入任何玩法/UI/经济/强化系统（未改数值/HUD/关卡）。
- 同批候选 `UniqueItemMixList.bin`、`itemUpgradeList.bin`、`Jobskill.bin`、`SkillAreaList.bin`、`GuildLevel.bin` 等仍未接入。
- 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
