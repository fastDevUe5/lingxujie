# 任务卡：LXJ-630（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`95e6da85`（LXJ-629 收尾指针，工作提交 `440a2a73`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/QuestScript/QuestRegen.bin`（CMHFile base `20040308`，simple 解码，源 2075 B → 解码 2061 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，128 行、16 个 `$REGENTYPE` 区块（每块 8 行），CRLF × 127、无尾换行）解码冻结为 `Assets/Data/QuestRegen.csv` + `Assets/Data/quest_regen_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_QuestRegen`（`FLXJQuestRegenRow : FTableRowBase`，16 行，行名 = 十进制 `Regentype`），并提供只读 C++ 访问 `LXJQuestRegens::All()`（按 `Regentype` 升序）与 `FindByRegentype(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj630_verify.py` / `lxj630_analyze.py` 实测）：
源 sha256 `f5f11d46b47298c7307521e4257f7199d119ad0eff0feceeaf980b7091d59365`，解码 sha256 `fef7da8448ada8a23e379780bdeee133938022c1a841031d42d39cbf6eba8bea`，head_hex `24524547454e5459504509310d0a7b0d0a0923434f4e444954494f4e09310d0a09234d4f4e535445`。区块形状（每块 8 行）：
`$REGENTYPE\t{n}` / `{` / `\t#CONDITION\t1` / `\t#MONSTER\t1\t<MonsterId>` / `\t#RADIUS\t\t10|5` / `\t#ONEPOS\t\t<OnePosX>\t\t<OnePosY>`（`\t#ONEPOS\t\t10419.97\t2791.87` 在 2/4/7/8 号块是单 tab，即空 token 位置不恒定） / `\t#POSITION\t0\t12499.63\t5933.75\t\t10` / `}`。解析必须按 `\t` 切分并剥掉空 token（否则双 tab 处错位）。字段（字面命名，含义均**未解释**）：`Regentype` 1..16（源 `$REGENTYPE` 值，行名来源）、`Condition` 恒 1、`MonsterArg` 恒 1（`#MONSTER` 首 token）、`MonsterId`（16 值依次为 163,162,164,165,179,180,179,180,399,399,399,400,400,400,400,400；8 个不同 id {162,163,164,165,179,180,399,400}，16/16 命中 `Assets/Data/Monster.csv` 的 MonsterId 列（659 行））、`Radius`（1-8 号块 10，9-16 号块 5）、`OnePosX/OnePosY`（十进制字面量字符串，10 组不同：`2628.10/2729.10`、`10419.97/2791.87`、`4600.10/5300.10`、`5100.10/5000.10`、`5000.10/3800.10`、`4300.10/3500.10`、`3600.10/3600.10`、`3300.10/4400.10`、`3500.10/5200.10`、`4200.10/5900.10`）、`PosType` 恒 0、`PosX` 恒 `12499.63`、`PosY` 恒 `5933.75`、`PosTail` 恒 10。文本扫描 `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）：`QuestRegen` / `QuestRegen.bin` **0 命中**；lunaref_utf8 递归搜 `REGENTYPE` / `ONEPOS` 0 命中；**无消费方源码，各字段运行时含义未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 671 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`GUILD_LEVEL_*` 常量段、`load_guild_level`、`render_guild_level_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_guild_level_table`、`main`）
- `Source/LingXuJie/LXJGuildLevelTable.h`、`LXJGuildLevel.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJGuildLevelTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-629-guild-level.md`、`Docs/tasks/LXJ-629-guild-level.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/QuestRegen.csv`、`Assets/Data/quest_regen_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJQuestRegenTable.h`、`Source/LingXuJie/LXJQuestRegen.h`、`Source/LingXuJie/LXJQuestRegen.cpp`
- `Source/LingXuJie/Private/Tests/LXJQuestRegenTests.cpp`
- `Docs/tasks/LXJ-630-quest-regen.md`、`Docs/reports/LXJ-630-quest-regen.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `QuestRegen.bin` 接入玩法/刷怪/任务系统；不把 `Radius`/`OnePosX`/`OnePosY`/`PosX`/`PosY` 解释成已验证的坐标或半径——只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入二十三张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / SiegeWarMapInfo / FullMoonRate 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJQuestRegenRow`；重启限流 3 次/60 分钟：最近 close **23:58:50 / 00:09:00 / 00:20:59**，解锁 = **最早一条 23:58:50 + 60 分钟 = 00:58:50**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`QUEST_REGEN_*` 常量、`load_quest_regen(monster_ids)`（严格 UTF-8 + 重编码相等、CRLF × 127 无尾换行、128 行、16 块 × 8 行结构、块头 `$REGENTYPE\t{n}` n=1..16、`{`/`}`、5 条指令行顺序 `#CONDITION/#MONSTER/#RADIUS/#ONEPOS/#POSITION`、空 tab token 剥离后值对齐、整数字面量/两位小数字面量校验、MonsterId 16/16 命中 MonsterList）、`render_quest_regen_csv()`（12 列 `Name,Regentype,Condition,MonsterArg,MonsterId,Radius,OnePosX,OnePosY,PosType,PosX,PosY,PosTail`，行名=十进制 Regentype）、`render_quest_regen_schema()`（fields 证据、行明细、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`quest_regen_rows=%d`）/ `check_outputs`（`QuestRegen : 16 rows, Regentype 1..16, MonsterId 8 distinct, monster refs 16/16, Radius {5, 10}, OnePos pairs 10 distinct`）/ `import_quest_regen_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJQuestRegenTable.h`（`FLXJQuestRegenRow`：11 个 UPROPERTY：`Regentype`、`Condition`、`MonsterArg`、`MonsterId`、`Radius` 为 int32；`OnePosX`、`OnePosY`、`PosX`、`PosY` 为 FString；`PosType`、`PosTail` 为 int32）、`LXJQuestRegen.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `Regentype` 升序 + `FindByRegentype()`）、`Private/Tests/LXJQuestRegenTests.cpp`（`LingXuJie.QuestRegen.Table`：16 行 + 锚点行逐字段（1/2/9/16）+ 行名=Regentype + 互异/范围/#MONSTER 引用；`LingXuJie.QuestRegen.Reader`：`All()` 16 条 + 排序 + `FindByRegentype` 命中/未命中）。
3. 等限流解锁（≥00:58:50）→ `py Tools/editor_restart.py --action close --reason "LXJ-630 class layout: new FLXJQuestRegenRow USTRUCT for DT_QuestRegen"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_QuestRegen` 并核对前二十三张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-630-quest-regen.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十四张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj630_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# QuestRegen : 16 rows, Regentype 1..16, MonsterId 8 distinct, monster refs 16/16, Radius {5, 10}, OnePos pairs 10 distinct
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4 quest_regen_rows=16
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_QuestRegen rows=16
bash Tools/run_tests.sh
# completed=71 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`QuestRegen.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、16 个 `$REGENTYPE` 区块 128 行逐 token 落 CSV/schema/DataTable/C++ 读取；行名 = `Regentype`；MonsterId 16/16 命中 MonsterList；`not_interpreted` 台账。
- 盲区：**没有找到读取 `QuestRegen.bin` 的反编译源码/文档**（扫描 0 命中）；`#CONDITION`/`#MONSTER` 首 token/`#RADIUS`/`#ONEPOS`/`#POSITION` 的运行时含义、单位与消费方未证；`OnePosX/OnePosY` 以源字面十进制字符串保存（未转数值）；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj630_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj630_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 `git log`（LXJ-630），交接指针由 `py Tools/handoff.py --spec Saved/AgentScratch/lxj630_handoff.json` 生成；完整证据写 `Docs/reports/LXJ-630-quest-regen.md`。
- 验收：`py Tools/authoritative_tables.py --check` → `QuestRegen : 16 rows, Regentype 1..16, MonsterId 8 distinct, monster refs 16/16, Radius {5, 10}, OnePos pairs 10 distinct` + `AUTHORITATIVE_TABLES: PASS ... quest_regen_rows=16`；`uepy.sh` → `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_QuestRegen rows=16`（24 张全 PASS）；`run_tests.sh` → `completed=71 failed=0 / ALL TESTS PASSED`（QuestRegen.Table/.Reader Success）；`log_scan.sh` → `RESULT: 0`；`preflight.py` → `PREFLIGHT: ready`。
- 偏差与风险：无失败/返工；按 L174 等到 00:58:59 限流解锁（2 条 in window）才关编辑器；盲区：QuestRegen.bin 无消费方源码，指令/坐标/半径语义未证（not_interpreted），四位十进制字面量按 FString 冻结，未接玩法、未 Shipping、未跑 PIE。
