# 任务卡：LXJ-627（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`195a72b4`（LXJ-626 交接指针，工作提交 `452d5aab`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/UniqueItemOptionList.bin`（CMHFile base `20040308`，simple 解码，源 32605 B → 解码 32591 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，411 行 × 20 个 tab 字段，CRLF × 410、无尾换行、无表头/空行/注释、无空格）解码冻结为 `Assets/Data/UniqueItemOptionList.csv` + `Assets/Data/unique_item_option_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_UniqueItemOptionList`（`FLXJUniqueItemOptionRow : FTableRowBase`，411 行，行名 = 十进制 `OptionId` / 源字段 0），并提供只读 C++ 访问 `LXJUniqueItemOptions::All()`（按 `OptionId` 升序）与 `FindByOptionId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj627_probe.py` → `lxj627_probe.txt`、`lxj627_probe2.py` → `lxj627_probe2.txt` 与 `lxj627_stats.py` → `lxj627_stats.txt` 实测）：
源 sha256 `d30b241ef566306e1e5cb0e06f0ddde90791cf8aee73f436463ab2850da8706c`，解码 sha256 `052dec8b72c77144c21988906d3aaadb5550171ea2ed340f2463869d5b7fb6a1`；411 行 × 20 字段（无计数头、无空行），每行都恰好 20 个 tab 字段。列事实：col0 `OptionId` 411 个互异升序 37500..65168；col1 `ModelFile` 47 个文本值（`.MOD` 205 行、`.chx` 165 行、`nofile` 41 行；非 nofile 的不同值 46 个）；col2 `WorldModelFile` 47 个值（`nofile` 41 行），41 行两者同为 nofile，369 行 `col2 == "w_" + col1[2:]`，唯一例外 `m65166.chx → w65166.chx`（共 411 行）；col3 `Flag1` ∈ {0,1}（0:147，1:264）；col4 `Flag2` ∈ {0,1}（0:255，1:156）；(Flag1,Flag2) 组合 `(1,1)=156、(1,0)=108、(0,0)=147、(0,1)=0`；col5 `MixBaseId` 0 有 339 行，非零 72 行 = 18 个值各 4 行，值集合恰等于 `UniqueItemMixList.bin` 的 18 个 BaseItemId（37500,37521,37900,37921,38300,38321,38700,38721,39000,39021,39400,39421,64971,64992,65013,65034,65055,65076），且这 72 行 `Flag1==0、Flag2==0`；col6..col19 为 14 个整数 `Value1..Value14`（min..max / 零值行数）：col6 17 distinct -50..300 / 342；col7 14 distinct -50..150 / 368；col8 6 distinct 0..25 / 328；col9 14 distinct -35..50 / 342；col10 14 distinct -9..10 / 224；col11 12 distinct -6..7 / 324；col12 14 distinct -8..10 / 256；col13 19 distinct -8..10 / 316；col14 全 0（411 行）；col15 14 distinct -35..50 / 343；col16 13 distinct -12..15 / 364；col17 全 0（411 行）；col18 6 distinct 0..5 / 369；col19 12 distinct 0..200 / 385；每行在 col6..col19 的非零字段数分布 `{1:104, 2:132, 3:109, 4:54, 5:12}`（无 0 非零行）。

关键行（客户端原值）：
```
37500  m_gum_v1_general.chx  w_gum_v1_general.chx  1 1 0   200 0  0  0  0  0  0  0 0 0  0  0 0 0
37505  m_gum_v1_uni.MOD      w_gum_v1_uni.MOD      1 0 0   150 0  0  0  0  0  0  0 0 0  0  0 0 0
37513  m_gum_v1_uni.MOD      w_gum_v1_uni.MOD      0 0 37500 -50 0 0 0 0 0 0 0 0 0 0 0 0 0 0
37517  m_gum_v1_bless.chx    w_gum_v1_bless.chx    1 1 0   220 0 10  0  0  0  0  0 0 0  0  0 0 0
37521  m_gum_v2_general.chx  w_gum_v2_general.chx  1 1 0   200 50 0  0  0  0  0  0 0 0  0  0 0 0
65166  m65166.chx            w65166.chx            0 0 0     9 0 10 40  4  0  0  9 0 0  0  0 0 0
65168  m_kwon_v3_bless_L.chx w_kwon_v3_bless_L.chx 0 0 0     0 0 10  0  9  6  5  0 0 0  0 3 0 0
```

交叉引用：col0 的 411 个 `OptionId` 在 `Item.csv`（ItemList 18075 ids）命中 130/411；`UniqueItemMixList.bin` 的 7 个偶数 id 列（378 个互异 id）378/378 都在本表 `OptionId` 中（本表有 33 个 OptionId 不在 mix 表）；col1 的 46 个非 nofile 模型文件名（.chx/.MOD）在 client 树 0/92 行命中（对应文件不存在）；文本扫描 `lunaref_utf8` + client（5110 文件、637058755 B）：`UniqueItemOptionList`/`UniqueItemOption`/`uniqueitemoption` 均 0 命中。**列含义/单位/消费方未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 668 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`UNIQUE_ITEM_MIX_*` 常量段、`load_unique_item_mix_list`、`render_unique_item_mix_list_*`、`render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_unique_item_mix_table` / `main`）
- `Source/LingXuJie/LXJUniqueItemMixTable.h`、`LXJUniqueItemMix.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJUniqueItemMixTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-626-unique-item-mix.md`、`Docs/tasks/LXJ-626-unique-item-mix.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/UniqueItemOptionList.csv`、`Assets/Data/unique_item_option_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJUniqueItemOptionTable.h`、`Source/LingXuJie/LXJUniqueItemOption.h`、`Source/LingXuJie/LXJUniqueItemOption.cpp`
- `Source/LingXuJie/Private/Tests/LXJUniqueItemOptionTests.cpp`
- `Docs/tasks/LXJ-627-unique-item-option-list.md`、`Docs/reports/LXJ-627-unique-item-option-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `UniqueItemOptionList.bin` 接进任何玩法、UI、HUD、数值、物品/合成/强化系统；不把 `Flag1`/`Flag2`/`Value1..Value14`/`ModelFile` 解释成语义（如"可合成/概率/词条/等级"）——只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入二十张表的行为。
- 不重烤 Shipping；不扩到其它表。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJUniqueItemOptionRow`；重启限流 3 次/60 分钟：最近 close 22:18:41、22:57:54、23:08:50，**先查 `py Tools/editor_restart.py --status` 再决定**）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`UNIQUE_ITEM_OPTION_*` 常量、`load_unique_item_option_list()`（严格 UTF-8 + 重编码相等、CRLF 无尾换行、411 行 × 20 字段：2 个文本列 + 18 个整数列、逐列范围/零值/分布/关系断言）、`render_unique_item_option_list_csv()`、`render_unique_item_option_list_schema()`（fields 证据、row 明细、not_interpreted、交叉引用），接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_unique_item_option_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJUniqueItemOptionTable.h`（`FLXJUniqueItemOptionRow`：`OptionId`、`ModelFile`、`WorldModelFile`、`Flag1`、`Flag2`、`MixBaseId`、`Value1`..`Value14`）、`LXJUniqueItemOption.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `OptionId` 升序 + `FindByOptionId()`）、`Private/Tests/LXJUniqueItemOptionTests.cpp`（`LingXuJie.UniqueItemOption.Table`：411 行 + 锚点行 37500/37505/37513/37517/37521/65166/65168 逐字段 + 行名 = OptionId + 结构关系；`LingXuJie.UniqueItemOption.Reader`：`All()` 411 条 + 排序首尾 + 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-627 class layout: new FLXJUniqueItemOptionRow USTRUCT for DT_UniqueItemOptionList"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_UniqueItemOptionList` 并核对前二十张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-627-unique-item-option-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十一张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj627_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# UniqueItemOptionList : 411 rows, OptionId 37500..65168, ModelFile 47 distinct (nofile 41), Flag1 0/147 1/264, Flag2 0/255 1/156, MixBaseId nonzero 72/411 (18 distinct), zero columns 14/17
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_UniqueItemOptionList rows=411
bash Tools/run_tests.sh
# completed=65 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`UniqueItemOptionList.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、411 行 × 20 字段逐行落 CSV/schema/DataTable/C++ 读取；行名 = `OptionId`；列范围/零值/组合/模型名改写关系/每行非零数分布断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `UniqueItemOptionList.bin` 的反编译源码/文档**——client 与 `lunaref_utf8` 扫描 0 命中；14 个 `ValueN` 与 `Flag1`/`Flag2` 的含义、单位、业务关系只是 `not_interpreted`/`hypothesis`；col1 的 46 个模型文件名在 client 树都不存在（0/92 行命中）；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj627_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj627_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 接入第二十一张权威表 `UniqueItemOptionList.bin → /Game/Data/DT_UniqueItemOptionList`（411 行 × 20 字段，`FLXJUniqueItemOptionRow`）+ `LXJUniqueItemOptions::All()/FindByOptionId()` + 2 测试，报告 `Docs/reports/LXJ-627-unique-item-option-list.md`，NEXT-SESSION 第 668 节。
- 验收：`--check` → `UniqueItemOptionList : 411 rows, ... zero columns 14/17` + `AUTHORITATIVE_TABLES: PASS ... unique_item_option_list_rows=411`；`uepy.sh` 二十一张表全 PASS（`/Game/Data/DT_UniqueItemOptionList rows=411`）；`run_tests.sh` → `completed=65 failed=0 / ALL TESTS PASSED`；`log_scan.sh` → `RESULT: 0`；`audit_tooling.sh` → `RESULT: clean`；`audit_data.py` → `115/115 hashes match` + `skill doc: matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` → `class register is up to date`；`preflight.py` → `PREFLIGHT: ready`。
- 偏差：首轮 `run_tests.sh` 65/1（测试锚点行 65168 的 Value12/Value13 期望错位）→ 已改测试数组；等重启窗口（23:57:54）复测 65/0。无消费方证据，字段语义 `not_interpreted`；未接玩法、未重烤 Shipping、未跑 PIE。
