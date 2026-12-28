# LXJ-620 报告：`SkillOptionList.bin` → `DT_SkillOptionList`

- 卡：`Docs/tasks/LXJ-620-skill-option-list.md`（data_tables，状态 done）
- 结论：固定 CN2025 客户端 `client/Resource/SkillOptionList.bin` 的 27 行 × 21 字段（严格 UTF-8，无表头）已冻结为
  CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_SkillOptionList`，并提供只读 C++ `LXJSkillOptions`
  （`All()` 按 `OptionId` 升序 / `FindByOptionId(int32)` / `FindByOptionSkillId(int32)`）。
  `OptionId` 1..27 连续；`Tier` {1:9, 2:18}；`GroupId` 8 个值（1/3/4/11..15）组成 9 个 `(Tier, GroupId)` 组，
  每组 3 行且 `Level` 为 1,2,3；`OptionSkillId` 10800..10826 连续、13/27 命中 `SkillList.bin`（`SkillList` 第 149 列反向引用 10800..10812）。
  **未改任何玩法**；`Tier`/`GroupId`/`Level`/`Attr`/`Value` 的含义与单位、消费方均未证。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\SkillOptionList.bin`
- CMHFile version base `20040308`（simple 字节变换 + 滚动校验）
- 源 1594 B，sha256 `817ced1f3e2badf6d8aa241852fd45e9d6e22bbc488d66c67c14e1ae72c61a55`
- 解码 1580 B，sha256 `0ac773f3de36a199866a8dfe728de4089049446cf6ef8be3afc07dba55c197fc`
- 编码：严格 UTF-8；27 行 × 21 个 tab 字段，CRLF、无表头、无空行；字段全为数字（整数或小数）
- 字段布局（按源列序，`measured`）：`OptionId / Tier / GroupId / Level / OptionSkillId` +
  4 组 `(Attr, Value)` 对（`Attr1..4` 为 1..10 的码或 0，`Value1..4` 为十进制字面值；尾部零对补齐为 `0, 0`）
- 探针：`Saved/AgentScratch/lxj620_probe.py`（输出 `lxj620_probe.txt`）、`lxj620_names.py`（输出 `lxj620_names.txt`）；
  均调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- `OptionId`：1..27 连续、27 个互异，也是行名（行名 = 十进制 `OptionId`）
- `Tier`：{1: 9 行, 2: 18 行}
- `GroupId`：{1: 3, 3: 6, 4: 3, 11: 3, 12: 3, 13: 3, 14: 3, 15: 3}
- `Level`：{1: 9, 2: 9, 3: 9}
- `(Tier, GroupId)` 9 组（Tier1: {1, 3, 4}；Tier2: {3, 11, 12, 13, 14, 15}），每组恰 3 行且 `Level` 依次 1,2,3；
  `(Tier, GroupId, Level)` 27 个互异
- `OptionSkillId`：10800..10826 连续、27 个互异
- 属性对：9 行有 4 对（OptionId 1,2,3,13,14,15,16,17,18），其余 18 行 3 对；第 4 对为零时 Attr=0 且 Value=0；
  非零 Attr 直方图 {1: 12, 2: 12, 3: 6, 4: 3, 5: 6, 6: 12, 7: 12, 8: 3, 9: 12, 10: 12}（合计 90 对）

### 1.2 交叉引用（`measured`）

- `OptionSkillId` ∩ `SkillList.bin` 的 `SkillId`：13/27 = 10800..10812；10813..10826 不是 `SkillList` 的 SkillId
- `SkillList.bin` 第 149 列：13 行引用 10800..10812，对应 SkillId 800..812（与上面 13 个 `OptionSkillId` 一一对应）
- 消费方扫描：`lunaref_utf8`（116 文件）+ client 可执行文件扫描 `SkillOptionList`/`SkillOption`/`OptionList` 0 命中
  （反编译源码/文档里没有读取这张表的代码）

## 2. 冻结产物

- `Assets/Data/SkillOptionList.csv`：表头 `Name,OptionId,Tier,GroupId,Level,OptionSkillId,Attr1,Value1,Attr2,Value2,Attr3,Value3,Attr4,Value4`，
  行名 = 十进制 `OptionId`，27 行，1294 B，sha256 `976a98e6f98d590c1f71c4388db3bf27b6e8f4eab786ef98ec96b77c4001c1a6`
- `Assets/Data/skill_option_list_schema.json`：`fields` 13 列证据（`measured`）、`source_fields=21`、`source_lines=27`、`rows=27`、
  `tier_histogram`、`group_histogram`、`level_histogram`、`tier_groups`、`groups=9`、`group_details`（9 组 × 3 行明细）、
  `pair_count_histogram`、`full_pair_option_ids`、`attr_codes`、`attr_histogram`、`option_skill_id_hits` 13 个、
  `skill_list_reference_column=149`、`skill_list_reference_rows` 13 行、`not_interpreted` 4 条、源/解码 sha256 provenance，7154 B，
  sha256 `f1f1e5a76132b19daa50ebab445bf458a586a5890eee952367be216102ccfb80`
- `Assets/Data/authoritative_manifest.json` 的 `skill_option_list` 段（来源 sha256、行数、范围、分组/命中口径）
- `Content/Data/DT_SkillOptionList.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_SkillOptionList`（官方 `UDataTable`，行类型 `FLXJSkillOptionRow : public FTableRowBase`）
- `Source/LingXuJie/LXJSkillOptionTable.h`：`FLXJSkillOptionRow { int32 OptionId/Tier/GroupId/Level/OptionSkillId; int32 Attr1..4; float Value1..4; }`
  （13 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SkillOption")`）
- `Source/LingXuJie/LXJSkillOptions.h/.cpp`：`FLXJSkillOptionDef` 同 13 字段；`LXJSkillOptions::All()`（27 条按 `OptionId` 升序）、
  `FindByOptionId(int32)`、`FindByOptionSkillId(int32)`；weak cache 懒加载 `/Game/Data/DT_SkillOptionList.DT_SkillOptionList`，
  缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJSkillOptionListTests.cpp`（2 条测试）：
  - `LingXuJie.SkillOptionList.Table`：`/Game/Data/DT_SkillOptionList` 27 行；7 个锚点行（OptionId 1/4/13/18/19/22/27）逐字段
    （含 `Value1..4`，容差 1e-5）；行名 = 十进制 `OptionId`；`Tier`/`GroupId`/`Level` 直方图；9 个 `(Tier,GroupId)` 组与 8 个
    `GroupId` 分组行数/Level 覆盖/不同 `OptionSkillId` 计数；尾部零填充与 Value 0；Attr 直方图；27 个不同 `OptionSkillId`；
    `OptionSkillId` 命中 `DT_Skill` 13/27
  - `LingXuJie.SkillOptionList.Reader`：`All()` 27 且按 `OptionId` 严格升序；首 1（Tier1/Group1/Level1/10800）、
    末 27（Tier2/Group15/Level3/10826）；`FindByOptionId`/`FindByOptionSkillId` 对全部 27 条匹配同一行且互异；
    锚点 13/22/10817/10800 逐字段；未命中 0/28/-1/999、10799/10827/0/-1 返回 nullptr

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# SkillOptionList : 27 rows, OptionId 1..27, Tier {1:9, 2:18}, groups 9, pairs 9/18, attr hits 12/12/6/3/6/12/12/3/12/12, OptionSkillId in SkillList 13/27
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkillOptionList rows=27   （以及前 13 张表逐表 PASS）

bash Tools/run_tests.sh
# completed=51 failed=0 / ALL TESTS PASSED
```

## 5. 偏差与返工

- 第一次 `run_tests.sh`（20:09）打印 `completed=41 failed=0 ALL TESTS PASSED`，但 `Saved/Logs/tests.log` 里 `LingXuJie.SkillOptionList.Table`
  触发 `Assertion failed: Index >= 0 [SparseArray.h:98]` 硬崩：测试用固定长度 6 的分组容器按 `GroupId` 映射下标，
  而 `GroupId` 是 8 个值（1/3/4/11..15，11..15 映射到 3..7），越界写坏内存。修正：容器长度 6 → 8，补 GroupId 14/15 断言；
  重新编译（close → `build_all.sh --skip-level` → `EditorGuard -Action restart` → `SetupLayout`）后 `completed=51 failed=0`，
  两条 `SkillOptionList` 测试均为 `Result={Success}`。
- 教训：测试跑出 `ALL TESTS PASSED` 不等于没崩——`run_tests.sh` 的计数来自已完成的测试，硬崩会少计；收尾必须核对
  `completed=51` 且 `Saved/Logs/tests.log` 无 `Assertion failed`/`appError`（见 `Docs/workflow/lessons.json`）。
- 工具输出 `pairs 9/18` 与任务卡初稿里的 `pairs 4/3` 不一致：已把卡里的期望行改成工具实际输出。

## 6. 盲区

- 没有消费方源码/文档证明 `SkillOptionList.bin` 的读取方（`lunaref_utf8` 与 client 二进制扫描 0 命中）。
- `Tier`/`GroupId`/`Level` 的业务含义、`Attr` 码 1..10 的含义、`Value` 的单位、`OptionSkillId` 与 `SkillList` 的运行时关系
  均只在 `skill_option_list_schema.json` 的 `not_interpreted` 台账登记，不进玩法。
- 该表未接入任何玩法/UI/经济系统（未改数值/HUD/关卡）。
- 同批候选 `Jobskill.bin`、`SkillAreaList.bin`、`GuildLevel.bin`、`GuildPointPlustimeList.bin`、`TitanBreakList.bin` 等仍未接入。
- 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
