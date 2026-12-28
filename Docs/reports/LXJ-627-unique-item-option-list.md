# LXJ-627 — `UniqueItemOptionList.bin` → `DT_UniqueItemOptionList`（411 行，唯一物品选项）

状态：已编译/已导入/测试 65/65 通过（测试锚点修复后复测）；工作提交 26ce2f8，指针提交 ef2c9be6，NEXT-SESSION 第 669 节。关联任务卡
`Docs/tasks/LXJ-627-unique-item-option-list.md`；数据表总表 `Docs/AUTHORITATIVE-TABLES.md`。

## 1. 源与解码

- 源：`moxiang-study/client/Resource/UniqueItemOptionList.bin`，CMHFile 版本基 `20040308`，`mode=simple`
  （无加密），源 32605 B → 解码 32591 B；解码 sha256
  `052dec8b72c77144c21988906d3aaadb5550171ea2ed340f2463869d5b7fb6a1`；源 sha256
  `d30b241ef566306e1e5cb0e06f0ddde90791cf8aee73f436463ab2850da8706c`。
- 解码后严格 UTF-8（`text.encode("utf-8") == payload`），行结束 CRLF、无尾换行；411 行，每行 20 个
  tab 字段（所有 411 行宽度 = 20）；无空行。
- 列（字面命名，含义均**未解释**）：
  - line field 0：`OptionId`（十进制整数，411 个互异，升序 37500..65168）；
  - line field 1：`ModelFile`（文本，47 个互异值：`nofile` 41 行、`.MOD` 205 行、`.chx` 165 行）；
  - line field 2：`WorldModelFile`（文本，47 个互异值：`nofile` 41 行；其余 369 行 = `w_` + `ModelFile[2:]`；
    唯一例外 `m65166.chx` → `w65166.chx`，即前缀直接接 `65166.chx`）；
  - line field 3：`Flag1`（0/1；0:147 行、1:264 行）；
  - line field 4：`Flag2`（0/1；0:255 行、1:156 行）；`(Flag1, Flag2)` 组合计数：`(1,1)`=156、`(1,0)`=108、
    `(0,0)`=147、`(0,1)`=0；
  - line field 5：`MixBaseId`（0 或 37500..65076 的基座 id）；非零 72 行、18 个互异值，正是
    `UniqueItemMixList.bin` 的 18 个 `BaseItemId`（37500, 37521, 37900, 37921, 38300, 38321, 38700,
    38721, 39000, 39021, 39400, 39421, 64971, 64992, 65013, 65034, 65055, 65076），每个各 4 行，
    且这 72 行的 `Flag1 = Flag2 = 0`；
  - line field 6..19：`Value1`..`Value14`（十进制整数，范围/零值行数/互异数）：
    - `Value1` −50..300（零 342、互异 17）、`Value2` −50..150（零 368、14）、`Value3` 0..25（零 328、6）、
      `Value4` −35..50（零 342、14）、`Value5` −9..10（零 224、14）、`Value6` −6..7（零 324、12）、
      `Value7` −8..10（零 256、14）、`Value8` −8..10（零 316、19）、`Value9` 0..0（零 411、互异 1，全零列）、
      `Value10` −35..50（零 343、14）、`Value11` −12..15（零 364、13）、`Value12` 0..0（零 411、互异 1，全零列）、
      `Value13` 0..5（零 369、6）、`Value14` 0..200（零 385、12）。
  - 每行非零 `Value` 个数直方图：{1: 104, 2: 132, 3: 109, 4: 54, 5: 12}。
- 锚点行（`OptionId, Flag1, Flag2, MixBaseId, Value1..Value14`）：
  - 37500：`1,1,0, 200,0,0,0,0,0,0,0,0,0,0`，Model `m_gum_v1_general.chx` / `w_gum_v1_general.chx`
  - 37513：`0,0,37500, -50,0,0,0,0,0,0,0,0,0,0`，Model `m_gum_v1_uni.MOD` / `w_gum_v1_uni.MOD`
  - 37521：`1,1,0, 200,50,0,0,0,0,0,0,0,0,0`，Model `m_gum_v2_general.chx` / `w_gum_v2_general.chx`
  - 65166：`0,0,0, 9,0,10,40,4,0,0,9,0,0,0,0`（14 个 Value 中 Value1=9、Value3=10、Value4=40、Value5=4、
    Value8=9），Model `m65166.chx` / `w65166.chx`
  - 65168：`0,0,0, 0,0,10,0,9,6,5,0,0,0,0,0,3,0`（Value3=10、Value5=9、Value6=6、Value7=5、Value14=3），
    Model `m_kwon_v3_bless_L.chx` / `w_kwon_v3_bless_L.chx`

### 1.2 交叉引用

- `UniqueItemMixList.bin` 的 7 个 id 列（ResultItemId、BaseItemId、Item1Id..Item5Id）中的全部 378 个互异**偶数**
  id 全部命中本表 411 个 OptionId（378/378），反之本表 378/411 个 OptionId 出现在混合表；本表 `MixBaseId`
  非零的 18 个值 = 该表 18 个 BaseItemId、各 4 行、Flag1=Flag2=0。**这是结构观察，不是“已证消费关系”。**
- `ItemList.bin` 的 18075 个 ItemId 命中本表 OptionId 130/411。
- 消费方文本扫描（`lunaref_utf8` 116 文件 + `client` 5110 文件 / 637,058,755 B）：`UniqueItemOptionList`/
  `UniqueItemOption`/`uniqueitemoption` **0 命中**。
- 模型文件实际存在：`m65166.chx`/`w65166.chx` 等名字在表中为文本，是否能在客户端资源里打开未在本卡范围验证；
  `nofile` 41 行无模型。

## 2. 冻结产物（`--check` 逐字节重算）

- `Assets/Data/UniqueItemOptionList.csv`（34812 B，sha256
  `57cfcb4946023af495d2c295ca767601efa284ac0634da1aaddfa528696fa065`），列
  `Name,OptionId,ModelFile,WorldModelFile,Flag1,Flag2,MixBaseId,Value1..Value14`，行名 = 十进制 `OptionId`。
- `Assets/Data/unique_item_option_list_schema.json`（180093 B，sha256
  `5e75b7be3adde1ec5cb36156c32532b7f333e9d2cdfd237f846f4490248bff2d`）：21 列证据、411 行明细、
  模型名改写关系、标志组合、全零列、每列范围/零值行数/互异数、`not_interpreted`。
- `Assets/Data/authoritative_manifest.json`（34249 B，sha256
  `308469c6f19f903fa0d833bd99ede02017105f477ce0d1d648db44b3b7d5ad2b`）新增 `unique_item_option_list` 段。
- 复现：`py Tools/authoritative_tables.py --check` → `UniqueItemOptionList : 411 rows, OptionId
  37500..65168, ModelFile 47 distinct (nofile 41), Flag1 0/147 1/264, Flag2 0/255 1/156, MixBaseId
  nonzero 72/411 (18 distinct), zero columns 14/17` 与 `AUTHORITATIVE_TABLES: PASS ... unique_item_option_list_rows=411`。

## 3. 资产与 C++

- 官方 `UDataTable` + `FTableRowBase`：`/Game/Data/DT_UniqueItemOptionList`，行结构
  `FLXJUniqueItemOptionRow`（`Source/LingXuJie/LXJUniqueItemOptionTable.h`：`OptionId`、`ModelFile`、
  `WorldModelFile`、`Flag1`、`Flag2`、`MixBaseId`、`Value1..Value14`）。
- 只读查询 `Source/LingXuJie/LXJUniqueItemOption.h/.cpp`：`LXJUniqueItemOptions::All()`（411 条按 OptionId
  升序）、`FindByOptionId(int32)`；缺表 `UE_LOG(LogTemp, Error, ...)` 一次、空目录/null、不崩溃。
- 测试 `Source/LingXuJie/Private/Tests/LXJUniqueItemOptionTests.cpp`：
  `LingXuJie.UniqueItemOption.Table`（DataTable 411 行、7 锚点行逐字段、行名=十进制 OptionId、聚合断言）
  与 `LingXuJie.UniqueItemOption.Reader`（All() 411、首末行、升序、FindByOptionId 命中/未命中）。
- 未接入任何玩法/UI/经济/合成数值；未改 HUD、关卡、配置。

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check          # 期望：UniqueItemOptionList : 411 rows, ... 与 AUTHORITATIVE_TABLES: PASS ... unique_item_option_list_rows=411
bash Tools/uepy.sh Tools/authoritative_tables.py  # 期望：AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_UniqueItemOptionList rows=411（21 张表全 PASS）
bash Tools/run_tests.sh                           # 期望：completed=65 failed=0 / ALL TESTS PASSED（含 2 个 UniqueItemOption 测试）
```

实测记录（2026-12-28）：
- 23:20:47 close → 23:21:01 `build_all.sh --skip-level` Result: Succeeded → 23:21:22 编辑器重启 MCP listening →
  SetupLayout `layout applied` → uepy 21 张表全 PASS（DT_UniqueItemOptionList rows=411）→ `run_tests.sh`
  `completed=65 failed=1`（测试锚点 65168 的 Value12/Value13 期望写错，其它全 Success）→ 已修测试 →
  等重启窗口（23:57:54）复测。
- 修复后复测（2026-12-28 23:58:50 起）：close → `build_all.sh --skip-level` exit 0（DLL 23:58:54）→
  EditorGuard restart（23:59:15 MCP listening）→ SetupLayout `layout applied` → `run_tests.sh`
  `completed=65 failed=0` / `ALL TESTS PASSED`（`Saved/Logs/tests.log` 中 `UniqueItemOption.Table` 与
  `UniqueItemOption.Reader` 均 `Result={Success}`，`Assertion failed|Fatal error` 0 行）；`log_scan.sh`
  `RESULT: 0 problem(s) worth reading`；`audit_tooling.sh` `RESULT: clean`；`audit_data.py`
  `115/115 hashes match` + `skill doc: matches FIXED_PAYLOAD_17`；`harvest_skill.py --check`
  `class register is up to date`；`preflight.py` `PREFLIGHT: ready`。

## 5. 偏差与返工

1. **测试锚点错误（自查发现）**：`run_tests.sh` 首轮 `completed=65 failed=1`，
   `tests.log` 报 `Expected 'row 65168 Value12' to be 3, but it was 0` 与 `Expected 'row 65168 Value13' to be 0,
   but it was 3`（`LXJUniqueItemOptionTests.cpp(78)/(79)`）——源码锚点行 `65168,...,10,0,9,6,5,0,0,0,0,0,3,0`
   的 Value12 实为 0、Value13 实为 3，测试数组少了一个 0 导致后续错位。已把锚点数组改为
   `{ 65168, 0, 0, 0, 0, 0, 10, 0, 9, 6, 5, 0, 0, 0, 0, 0, 3, 0 }`（18 项 = OptionId + Flag1 + Flag2 +
   MixBaseId + Value1..Value14）。
2. 过程说明：工具的 `zero columns 14/17` 是 20 列中 `Value` 前缀下标（列 14、17 全零），不是“14/17 个数”；
   与 `Value9`/`Value12` 对应。每次关编辑器前确认 `py Tools/editor_restart.py --status` 的 60 分钟窗口
   （本轮两次 close：23:20:47 与修复后一次）。

## 6. 盲区

- 无消费方源码/文档（`lunaref_utf8` 与 client 文本扫描 0 命中），列名 `Flag1/Flag2/MixBaseId/Value1..Value14`
  与 `ModelFile`/`WorldModelFile` 的运行时含义、单位、业务关系均属 `not_interpreted`。
- 仅做结构观察的交叉：378/378 偶数 id 命中、130/411 命中 ItemList，均不足以证明引用语义。
- 未接任何玩法、未跑 PIE 截图、未做 Shipping 打包验证（本卡无视觉改动）。
