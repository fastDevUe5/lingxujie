# 任务卡：LXJ-615（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`f2ad450`（当前 HEAD `cec7f00`/`f186936`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/Item_RareOptionInfo.bin`（CMHFile base `20150413`，AES-256-ECB 零密钥，
源 1,822 B → 解码 1,799 B，严格 UTF-8，18 行：1 行表头 + 3 行 `@` 分组 + 14 行 `#` 种类，每行 39 个 tab 字段）
解码冻结为 `Assets/Data/ItemRareOptionInfo.csv` + `Assets/Data/item_rare_option_info_schema.json`，导入官方
`UDataTable` 资产 `/Game/Data/DT_ItemRareOptionInfo`（`FLXJItemRareOptionInfoRow : FTableRowBase`：`Kind` / `Section` +
19 组 `STAT_Min` / `STAT_Max` 整数列），并提供只读 C++ 访问
`LXJItemRareOptionInfo::All()` / `FindKind(const FString&)` / `FindStat(const FLXJItemRareOptionInfoDef&, const FString&)`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 656 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`TITAN_RULE_*` 段、`load_titan_rule`、`render_titan_rule_*`、
  `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_titan_rule_table` / `main`）
- `Source/LingXuJie/LXJTitanRuleTable.h`、`Source/LingXuJie/LXJTitanRule.*`、`Source/LingXuJie/Private/Tests/LXJTitanRuleTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-614-titan-rule.md`
- `Saved/AgentScratch/lxj615_probe.txt`、`Saved/AgentScratch/lxj615_structure.txt`（本轮候选调研与逐行解析）

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/ItemRareOptionInfo.csv`、`Assets/Data/item_rare_option_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJItemRareOptionInfoTable.h`、`Source/LingXuJie/LXJItemRareOptionInfo.h`、`Source/LingXuJie/LXJItemRareOptionInfo.cpp`
- `Source/LingXuJie/Private/Tests/LXJItemRareOptionInfoTests.cpp`
- `Docs/tasks/LXJ-615-item-rare-option-info.md`、`Docs/reports/LXJ-615-item-rare-option-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不解释 19 个属性代号（`GENGOL`/`MINCHUB`/`CHERYUK`/`SIMMEK`/`LIFE`/`NAERYUK`/`SHIELD`/`PHYATT`/`PHYDEF`/`FIRE_AT`/
  `EARTH_AT`/`IRON_AT`/`WATER_AT`/`TREE_AT`/`FIRE_DF`/`EATRH_DF`/`IRON_DF`/`WATER_DF`/`TREE_DF`）的玩法语义，单位/是否百分比未证；
  不改拼写（`EATRH_DF` 按字面保留）；不把任何数值接进原型玩法、HUD、数值。
- 不改原型玩法数值、HUD、关卡、owner 存档与旧权威表（LevelExp/Item/Monster/MonsterInMap/Skill/PreLoad/JobSkillList/TitanRule）行为。
- 不重烤 Shipping；不扩到其它表（`SkillOptionList.bin` / `Jobskill.bin` / `skillTree.bin` / `DealCashItem_N.bin` 等下一轮再说）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`
  （本次属类布局变化：新增 USTRUCT `FLXJItemRareOptionInfoRow`；重启窗口 17:35:57 之后才到期）。
- 全量 DataTable 导入不在 GUI 编辑器里做：本表只有 14 行（≤12？14>12），按仓库规则全量导入走
  `UnrealEditor-Cmd.exe ... -run=pythonscript`，或编辑器重开后内表已存在时 ≤12 条 pilot 后再幂等重跑；不得新增 GUI 批量保存。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`ITEM_RARE_*` 常量（源/行数 14/源行数 18/表名 `DT_ItemRareOptionInfo`/CSV/schema/
   表头 39 个 token 精确元组/19 个属性代号/14 个 `#KIND`/3 个 `@` 分组/值域 0..7500、532 个值、26 个不同）、
   `load_item_rare_option_info()`（严格 UTF-8、18 行、表头逐 token 断言、`@` 分组 + `#KIND` 行 39 字段、每值整数、
   行名顺序精确匹配 14 个 kind）、`render_item_rare_option_info_csv()`、`render_item_rare_option_info_schema()`，
   接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_item_rare_option_info_table` / `main`；
   纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJItemRareOptionInfoTable.h`（`FLXJItemRareOptionInfoRow`：`FString Kind`/`FString Section` + 19×2 个
   `int32` 字段：`GENGOL_Min`/`GENGOL_Max`/…/`TREE_DF_Max`）、`LXJItemRareOptionInfo.h/.cpp`（弱缓存 + 缺表报一次 +
   `All()` 按 Kind 排序 / `FindKind()`（`#` 可省、忽略大小写）/ `FindStat()`（属性名忽略大小写）/ `GetMin()` / `GetMax()`）、
   `Private/Tests/LXJItemRareOptionInfoTests.cpp`（`LingXuJie.ItemRareOptionInfo.Table` 14 行 + 锚点行逐字段 +
   `LingXuJie.ItemRareOptionInfo.Reader` All() 14 + 排序首尾 + FindKind/FindStat/GetMin/GetMax 命中与未命中）。
3. `py Tools/editor_restart.py --action close --reason "LXJ-615 class layout: new FLXJItemRareOptionInfoRow USTRUCT for DT_ItemRareOptionInfo"` →
   `bash Tools/build_all.sh --skip-level` → `powershell -File Tools/EditorGuard.ps1 -Action restart` → `powershell -File Tools/SetupLayout.ps1`
   → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 DT_ItemRareOptionInfo）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-615-item-rare-option-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`，跑门禁，工作提交，
   `py Tools/handoff.py --spec Saved/AgentScratch/lxj615_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# ItemRareOptionInfo : 14 rows, kinds GUM..BELT, sections 3, stats 19, values 532 (distinct 26, 0..7500)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemRareOptionInfo rows=14
bash Tools/run_tests.sh
# completed=41 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`Item_RareOptionInfo.bin` 解码逐字节可复现（源/解码 sha256 冻结）、表头 39 token 与 14 个 kind 行全部落
  CSV/schema/DataTable/C++ 读取；行名 = 去掉 `#` 的 Kind；分组列 `Section` 取源行前最近的 `@` 行；532 个值逐值整数解析；
  重复导入幂等。
- 盲区：19 个属性代号只在源表头里作为字面 token 存在（`GENGOL(Max)` 只对第一个属性写了 `(Max)` 后缀，其余属性只有名字）；
  `Min`/属性 的先后配对是表头字面位置（`Min` 在奇数列、属性在偶数列），没有任何反编译源码/文档说明这些属性如何被随机
  稀有属性系统消费；`lunaref_utf8`（116 文件）与 `Docs`/`Reports` 文本搜 `RareOption`/`Item_RareOption`/`GENGOL` 0 命中；
  未接入原型玩法（物品/掉落/装备随机属性都不读它）；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj615_section.md`，handoff 自动加编号标题），
  再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj615_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：DT_ItemRareOptionInfo（14 行 × 41 列）+ LXJItemRareOptionInfo 读取器 + 2 条测试；工作提交见 `git log -1 -- Docs/reports/LXJ-615-item-rare-option-info.md`，NEXT-SESSION 第 657 节。
- 验收：`--check` PASS（`item_rare_option_info_rows=14`）、`uepy.sh` `DT_ItemRareOptionInfo rows=14`、`run_tests.sh` 41/41、`build_all.sh --skip-level` Succeeded。
- 偏差：无；只按字面落表，未接任何玩法。盲区：属性代号含义/单位无消费方证据。
