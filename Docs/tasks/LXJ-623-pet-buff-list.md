# 任务卡：LXJ-623（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`728823bf`（LXJ-622 交接指针，工作提交 `20508af2`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/PetBuffList.bin`（CMHFile base `20230131`，AES-256-ECB 零密钥，源 11470 B → 解码 11455 B，严格 UTF-8，565 行 = 1 行计数头 `564` + 564 行数据 × 6 个 tab 字段，全整数，CRLF，无尾换行）解码冻结为 `Assets/Data/PetBuffList.csv` + `Assets/Data/pet_buff_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_PetBuffList`（`FLXJPetBuffListRow : FTableRowBase`，564 行，行名 = 十进制 `EntryId` / 源字段 0），并提供只读 C++ 访问 `LXJPetBuffList::All()`（按 `EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj623_probe.py` → `lxj623_probe.txt`、`lxj623_pattern.py`、`lxj623_hist.py` → `lxj623_hist.txt` 实测）：
源 sha256 `c7e76cca5e46e45ca96d1c2278d5ac4e8fa6da27b21153d74e59a0b9c305d594`，解码 sha256 `333de6be39c48ba1e55271b90c6fc323ff19c31ae2db22a67ca85b1de2f99c88`；首行 `564\t\t\t\t\t`（计数 564 + 5 空字段，等于数据行数），尾行 `564\t564\t15\t100\t34\t0`；564 行全部 6 字段、无空行；字段 0 = 1..564 连续升序互异（主键）；字段 1 与字段 0 恒等（564/564）；字段 2 共 31 个值 `1..29,32,33`（直方图见 schema），文件顺序不连续（94 个 runs）；字段 3 共 25 个值 `3..100`（`100` 出现 493 行，其余见 schema）；字段 4 共 100 个不同值 `2..140`；字段 5 恒 `0`（564/564）。
参考扫描（小整数巧合，只登记不解释）：字段 2/3 取值全部落在 `Skill.csv` 的 id 域内（564/564），字段 4 有 364/564；`Item.csv` 全 0；`Monster.csv` 字段 2/3 564/564、字段 0/1 465/564、字段 4 512/564。文本扫描 `lunaref_utf8` + client（5110 文件 / 637058755 B）中 `PetBuffList`/`PetBuff`/`petBuff`/`PetList`/`PetMergeList` 均 0 命中。**6 个字段的运行时含义、单位与任何公式都未证，只登记为 `not_interpreted`，不接任何玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 664 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`ITEM_REINFORCE_LIST_*` 常量段 862–925、`load_item_reinforce_list` 3007–3206、`render_item_reinforce_list_*` 3881–3935、`render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_reinforce_list_table` / `main`）
- `Source/LingXuJie/LXJItemReinforceListTable.h`、`LXJItemReinforces.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJItemReinforcesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-622-item-reinforce-list.md`、`Docs/tasks/LXJ-622-item-reinforce-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/PetBuffList.csv`、`Assets/Data/pet_buff_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJPetBuffListTable.h`、`Source/LingXuJie/LXJPetBuffList.h`、`Source/LingXuJie/LXJPetBuffList.cpp`
- `Source/LingXuJie/Private/Tests/LXJPetBuffListTests.cpp`
- `Docs/tasks/LXJ-623-pet-buff-list.md`、`Docs/reports/LXJ-623-pet-buff-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `PetBuffList.bin` 接进任何玩法、UI、HUD、数值、宠物/技能/经济系统；不把字段 2（1..33 组）/字段 3/字段 4 解释成"宠物 id / 概率 / 数值 / 时长"等语义，不把字段 1 == 字段 0 或字段 5 恒 0 写成业务规则；只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入十六张表的行为。
- 不重烤 Shipping；不扩到其它表（`UniqueItemMixList.bin`、`PetList.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJPetBuffListRow`；重启限流 3 次/60 分钟：最近 close 20:57:22、21:08:21、21:17:57，**先查 `py Tools/editor_restart.py --status` 再决定**）。
- 全量 DataTable 导入不在 GUI 编辑器里批量保存：本表 564 行（>12），与前表一致走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`PET_BUFF_LIST_*` 常量、`load_pet_buff_list()`（严格 UTF-8、无尾换行、565 行 = 计数头 + 564 行 × 6 字段全整数、字段 0 为 1..564 连续升序、字段 1 == 字段 0、字段 2/3/4 直方图、字段 5 恒 0）、`render_pet_buff_list_csv()`、`render_pet_buff_list_schema()`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_pet_buff_list_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJPetBuffListTable.h`（`FLXJPetBuffListRow`：`EntryId`/`EntryIdCopy`/`GroupId`/`Value1`/`Value2`/`Flag`）、`LXJPetBuffList.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `EntryId` 升序 + `FindByEntryId()`）、`Private/Tests/LXJPetBuffListTests.cpp`（`LingXuJie.PetBuffList.Table`：564 行 + 锚点行逐字段 + 行名 = EntryId + 字段 1 == 字段 0 + 字段 2/3/4 直方图 + 字段 5 恒 0；`LingXuJie.PetBuffList.Reader`：`All()` 564 条 + 排序首尾 + 两个 `FindByEntryId` 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-623 class layout: new FLXJPetBuffListRow USTRUCT for DT_PetBuffList"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_PetBuffList` 并核对前十六张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-623-pet-buff-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj623_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# PetBuffList : 564 rows, EntryId 1..564, GroupId 31 distinct, Value1 25 distinct, Value2 100 distinct, zero flag 564/564
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetBuffList rows=564
bash Tools/run_tests.sh
# completed=57 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`PetBuffList.bin` 解码逐字节可复现（源/解码 sha256 冻结）、565 行（1 计数头 + 564 数据）逐行落 CSV/schema/DataTable/C++ 读取；行名 = `EntryId`；字段 1 恒等字段 0；字段 2/3/4 直方图逐值核对；字段 5 恒 0。
- 盲区：**没有找到读取 `PetBuffList.bin` 的反编译源码/文档**——`lunaref_utf8` 与 client 可执行文件扫描 0 命中；6 个字段的含义、单位与业务关系都只是 `not_interpreted`/`hypothesis`；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj623_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj623_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交与指针提交见 `Docs/workflow/current.json` 的 `last_completed`；NEXT-SESSION 第 665 节。
- 验收：`py Tools/authoritative_tables.py --check` → `PetBuffList : 564 rows, EntryId 1..564, GroupId 31 distinct, Value1 25 distinct, Value2 100 distinct, zero flag 564/564` + `AUTHORITATIVE_TABLES: PASS … pet_buff_list_rows=564`；`bash Tools/uepy.sh Tools/authoritative_tables.py` → `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetBuffList rows=564`（十七张全部 PASS）；`bash Tools/run_tests.sh` → `completed=57 failed=0 / ALL TESTS PASSED`（`LingXuJie.PetBuffList.Table`/`.Reader` 均 Success，`tests.log` 无 `Assertion failed`）。
- 偏差：无返工（工具补丁、21:57:41 关编辑器、编译、导入、测试均一次通过；等待重启限流窗口 21:57:22）。
- 风险/盲区：无消费方源码（`lunaref_utf8` 与 client 二进制扫描 0 命中）；六列名称只是字面占位，含义/单位/分组关系未证（`not_interpreted`）；未接任何玩法/UI/经济；未重烤 Shipping、未跑 PIE（无视觉改动）。完整证据见 `Docs/reports/LXJ-623-pet-buff-list.md`。
