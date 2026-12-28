# 任务卡：LXJ-629（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`49d1d1ff`（LXJ-628 收尾指针，工作提交 `108d6396`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/GuildLevel.bin`（CMHFile base `20040308`，simple 解码，源 45 B → 解码 31 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，4 行、每行一个**裸十进制整数**、无分隔符，CRLF × 3、无尾换行、无表头/空行/注释）解码冻结为 `Assets/Data/GuildLevel.csv` + `Assets/Data/guild_level_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_GuildLevel`（`FLXJGuildLevelRow : FTableRowBase`，4 行，行名 = 十进制 `EntryId` / 1-based 行号，源无 id 列），并提供只读 C++ 访问 `LXJGuildLevels::All()`（按 `EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj628_probe.py` → `lxj628_probe.txt` 实测，本卡开工前已存在）：
源 sha256 `b88fc3af86e32a96135a7efefd15920a5674c623eb262f7257f6030500fac6b3`，解码 sha256 `20b2415432aad060ee821fdedd51968fcf10482b0fed7a7ea89df73172bccac5`；解码文本 `100000\r\n300000\r\n500000\r\n1000000`（head_hex `3130303030300d0a3330303030300d0a3530303030300d0a31303030303030`）；UTF-8 / CP949 / GBK 三解均 OK（全为 ASCII），取 UTF-8。列（字面命名，含义均**未解释**）：`EntryId`（1..4，1-based 行号，非源字段）、`Value`（100000 / 300000 / 500000 / 1000000，4 个互异且严格升序）。文本扫描 `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）：`GuildLevel.bin` **0 命中**；`GuildLevel` 3 命中全在 `GuildLevelUp` UI 对话框（`cScriptManager.cpp` / `cWindowManager.cpp/.h` 的 `CGuildLevelUpDialog`、`Data/Interface/Windows/GuildLevelUp.bin`），**不是 `Resource/GuildLevel.bin` 的消费方**；**4 个整数的运行时含义（是否为公会等级门槛）与单位未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 670 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`SKILL_AREA_LIST_*` 常量段、`load_skill_area_list`、`render_skill_area_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_skill_area_list_table`、`main`）
- `Source/LingXuJie/LXJSkillAreaListTable.h`、`LXJSkillAreaList.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJSkillAreaListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-628-skill-area-list.md`、`Docs/tasks/LXJ-628-skill-area-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/GuildLevel.csv`、`Assets/Data/guild_level_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJGuildLevelTable.h`、`Source/LingXuJie/LXJGuildLevel.h`、`Source/LingXuJie/LXJGuildLevel.cpp`
- `Source/LingXuJie/Private/Tests/LXJGuildLevelTests.cpp`
- `Docs/tasks/LXJ-629-guild-level.md`、`Docs/reports/LXJ-629-guild-level.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `GuildLevel.bin` 的 4 个整数接入玩法/公会/界面；不把 `Value` 解释成已验证的等级门槛——只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入二十二张表的行为。
- 不重烤 Shipping；不扩到其它表（`TitanBreakList.bin` 1 行留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJGuildLevelRow`；重启限流 3 次/60 分钟：最近 close **23:20:47 / 23:58:50 / 00:09:00**，解锁 = **最早一条 23:20:47 + 60 分钟 = 00:20:47**（逐条滑出，不是最后一条 +60，见 L174），先查 `py Tools/editor_restart.py --status` 再决定）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`GUILD_LEVEL_*` 常量、`load_guild_level()`（严格 UTF-8 + 重编码相等、CRLF × 3 无尾换行、4 行、每行裸正整数规范十进制字面量无空白/分隔符、值等于实测 4 元组且 4 个互异严格升序）、`render_guild_level_csv()`（`Name,EntryId,Value`，行名=十进制 EntryId）、`render_guild_level_schema()`（fields 证据、row 明细、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`guild_level_rows=%d`）/ `check_outputs`（`GuildLevel : 4 rows, EntryId 1..4, Value 100000..1000000 (4 distinct, ascending True)`）/ `import_guild_level_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJGuildLevelTable.h`（`FLXJGuildLevelRow`：`EntryId`、`Value`）、`LXJGuildLevel.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `EntryId` 升序 + `FindByEntryId()`）、`Private/Tests/LXJGuildLevelTests.cpp`（`LingXuJie.GuildLevel.Table`：4 行 + 4 锚点行逐字段 + 行名=EntryId + 互异/范围/严格升序断言；`LingXuJie.GuildLevel.Reader`：`All()` 4 条 + 排序 + `FindByEntryId` 命中/未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-629 class layout: new FLXJGuildLevelRow USTRUCT for DT_GuildLevel"`，≥00:20:47）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_GuildLevel` 并核对前二十二张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-629-guild-level.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十三张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj629_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# GuildLevel : 4 rows, EntryId 1..4, Value 100000..1000000 (4 distinct, ascending True)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_GuildLevel rows=4
bash Tools/run_tests.sh
# completed=69 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`GuildLevel.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、4 行裸整数逐行落 CSV/schema/DataTable/C++ 读取；行名 = `EntryId`（1-based 行号）；4 个值 4 个互异严格升序；`not_interpreted` 台账。
- 盲区：**没有找到读取 `GuildLevel.bin` 的反编译源码/文档**——`GuildLevel.bin` 扫描 0 命中，3 个 `GuildLevel` 命中只是 `GuildLevelUp` UI 对话框；4 个整数的运行时含义（是否公会等级门槛）、单位、消费方未证；`EntryId` 是行号而非源字段；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj629_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj629_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 工作提交见 git log（`LXJ-629`），指针提交见交接；NEXT-SESSION 第 671 节由 handoff 写入。
- 源 `client/Resource/GuildLevel.bin`（45 B → 31 B，base 20040308 simple，严格 UTF-8，4 行裸十进制整数、CRLF × 3 无尾换行）→ `Assets/Data/GuildLevel.csv`（64 B，`Name,EntryId,Value`，EntryId 1..4、Value 100000/300000/500000/1000000）→ `/Game/Data/DT_GuildLevel`（`FLXJGuildLevelRow : FTableRowBase`，4 行）；只读 `LXJGuildLevels::All()`/`FindByEntryId()` + 2 条测试。
- 验收：`--check` → `GuildLevel : 4 rows, EntryId 1..4, Value 100000..1000000 (4 distinct, ascending True)` + `AUTHORITATIVE_TABLES: PASS ... guild_level_rows=4`；编辑器内 `uepy.sh` 二十三张表全 PASS（含 `DT_GuildLevel rows=4`）；`run_tests.sh` `completed=69 failed=0 / ALL TESTS PASSED`；`log_scan.sh` `RESULT: 0`；`preflight.py` `PREFLIGHT: ready`。
- 偏差：无测试失败/锚点错误；00:20:55 关编辑器（限流按最早一条 23:20:47 滑出，实测 3 条 23:20:47 / 23:58:50 / 00:09:00）→ 00:21:15 编译成功 → 00:21:35 MCP 就绪 → 00:22:20 导入 → 00:22:46 测试。
- 盲区：`GuildLevel.bin` 无消费方源码（扫描 0 命中；3 个 `GuildLevel` 命中只是 `GuildLevelUp` UI 对话框）；4 个整数含义/单位未证、`EntryId` 为 1-based 行号非源字段；未接玩法/UI、未重烤 Shipping、未跑 PIE（无视觉改动）；不承诺法律零风险。
