# 任务卡：LXJ-628（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`681a5422`（LXJ-627 收尾指针，工作提交 `a26ce2f8`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/SkillAreaList.bin`（CMHFile base `20040308`，simple 解码，源 137 B → 解码 123 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，3 行、每行 2 个**空格**分隔字段，CRLF × 2、无尾换行、无表头/空行/注释）解码冻结为 `Assets/Data/SkillAreaList.csv` + `Assets/Data/skill_area_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_SkillAreaList`（`FLXJSkillAreaListRow : FTableRowBase`，3 行，行名 = 十进制 `SkillAreaId` / 源字段 0），并提供只读 C++ 访问 `LXJSkillAreas::All()`（按 `SkillAreaId` 升序）与 `FindBySkillAreaId(int32)`。

证据（`measured`，由 `Saved/AgentScratch/lxj628_probe.py` → `lxj628_probe.txt` 实测）：
源 sha256 `32a137706bc0a9d525d6e7a88a58072fc61a08f18bd3ed7dcea0345ab2fe9b85`，解码 sha256 `0b17225ab719e15ffb213547acc9a7019bd386cdc990c78e118734467d1e94d8`；3 行：
```
1 Resource/SkillArea/11x11_wall.bsad
2 Resource/SkillArea/13x13_spikewall.bsad
3 Resource/SkillArea/17x17_lineAttack.bsad
```
col0 `SkillAreaId`：3 个互异整数 1..3 升序（1、2、3）；col1 `FilePath`：3 个互异文本值，均以 `Resource/SkillArea/` 开头、`.bsad` 结尾，字段内无空格（每行恰好 1 个空格）。路径核对（`client/Resource/SkillArea` 目录实有 11 个文件）：三行所指文件在 Windows 大小写不敏感语义下都存在（3/3），大小 279 / 373 / 610 字节；**逐字节大小写一致只有 1/3**：`11x11_wall.bsad` 一致，源 `13x13_spikewall.bsad` ↔ 实有 `13x13_Spikewall.bsad`，源 `17x17_lineAttack.bsad` ↔ 实有 `17X17_lineAttack.bsad`（只登记、不改写原文）。文本扫描 `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）：`SkillAreaList`/`SkillAreaList.bin`/`.bsad` 均 0 命中；**列含义（是否技能作用范围资源表）、单位、消费方未证，只登记 `not_interpreted`，不接玩法。**（同轮探针小表：GuildLevel.bin 4 行 100000/300000/500000/1000000；TitanBreakList.bin 1 行 100）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 669 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`UNIQUE_ITEM_OPTION_*` 常量段 1229-1327、`load_unique_item_option_list` 4043-4237、`render_unique_item_option_list_*` 5266-5390、`render_manifest` 5392-5848、`build_outputs` 5851-6030、`status_line` 6033-6052、`check_outputs` 6063-6296、`import_unique_item_option_table` 6778-6800、`main` 6803-6901）
- `Source/LingXuJie/LXJUniqueItemOptionTable.h`、`LXJUniqueItemOption.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJUniqueItemOptionTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-627-unique-item-option-list.md`、`Docs/tasks/LXJ-627-unique-item-option-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/SkillAreaList.csv`、`Assets/Data/skill_area_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJSkillAreaListTable.h`、`Source/LingXuJie/LXJSkillAreaList.h`、`Source/LingXuJie/LXJSkillAreaList.cpp`
- `Source/LingXuJie/Private/Tests/LXJSkillAreaListTests.cpp`
- `Docs/tasks/LXJ-628-skill-area-list.md`、`Docs/reports/LXJ-628-skill-area-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `SkillAreaList.bin` 或任何 `.bsad` 文件读进玩法（技能范围/碰撞/伤害判定）；不把 `FilePath` 解释成已验证的运行时语义——只在 schema 的 `not_interpreted` 台账里记字面证据（含大小写差异登记）。
- 不改源表文本的大小写（不改写为实有文件名）；`FilePath` 原样冻结。
- 不改原型玩法数值、HUD、关卡与已接入二十一张表的行为。
- 不重烤 Shipping；不扩到其它表（GuildLevel/TitanBreakList 留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJSkillAreaListRow`；重启限流 3 次/60 分钟：最近 close 23:08:50、23:20:47、23:58:50，**窗口 00:58:50，先查 `py Tools/editor_restart.py --status` 再决定**）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`SKILL_AREA_LIST_*` 常量、`load_skill_area_list()`（严格 UTF-8 + 重编码相等、CRLF 无尾换行、3 行 × 2 字段 = 1 个整数 + 1 个路径字符串、单空格分隔、无 tab、SkillAreaId 1..3 升序、路径前缀/后缀断言、大小写不敏感存在 3/3 与逐字节一致 1/3 统计）、`render_skill_area_list_csv()`、`render_skill_area_list_schema()`（fields 证据、row 明细、磁盘文件名、not_interpreted、交叉引用），接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_skill_area_list_table` / `main`；纯 py 跑 `py Tools/authoritative_tables.py` 写 CSV/schema/manifest，再 `--check`。
2. C++：新增 `LXJSkillAreaListTable.h`（`FLXJSkillAreaListRow`：`SkillAreaId`、`FilePath`）、`LXJSkillAreaList.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 按 `SkillAreaId` 升序 + `FindBySkillAreaId()`）、`Private/Tests/LXJSkillAreaListTests.cpp`（`LingXuJie.SkillAreaList.Table`：3 行 + 锚点行 1/2/3 逐字段 + 行名 = SkillAreaId + 路径前缀/后缀/互异断言；`LingXuJie.SkillAreaList.Reader`：`All()` 3 条 + 排序首尾 + 命中与未命中）。
3. 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-628 class layout: new FLXJSkillAreaListRow USTRUCT for DT_SkillAreaList"`）→ `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_SkillAreaList` 并核对前二十一张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-628-skill-area-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十二张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj628_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# SkillAreaList : 3 rows, SkillAreaId 1..3, FilePath 3 distinct, paths exist 3/3 (exact case 1/3)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkillAreaList rows=3
bash Tools/run_tests.sh
# completed=67 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`SkillAreaList.bin` 解码逐字节可复现（源/解码 sha256 冻结、UTF-8 重编码相等）、3 行 × 2 字段逐行落 CSV/schema/DataTable/C++ 读取；行名 = `SkillAreaId`；路径前缀/后缀、磁盘存在性与大小写差异登记；`not_interpreted` 台账。
- 盲区：**没有找到读取 `SkillAreaList.bin` 的反编译源码/文档**——client 与 `lunaref_utf8` 扫描 0 命中；`FilePath` 的运行时语义（是否技能范围资源、如何加载 `.bsad`）未证；`.bsad` 文件只核对存在与大小/头字节，未解析内容；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj628_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj628_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`SkillAreaList.bin`（3 行×2 字段）→ `Assets/Data/SkillAreaList.csv` + `skill_area_list_schema.json` → `/Game/Data/DT_SkillAreaList`（`FLXJSkillAreaListRow`）+ `LXJSkillAreas::All()/FindBySkillAreaId()` + 2 测试。
- 验收：`--check` → `SkillAreaList : 3 rows, SkillAreaId 1..3, FilePath 3 distinct, paths exist 3/3 (exact case 1/3)` + `PASS ... skill_area_list_rows=3`；uepy 22 张表 PASS（`DT_SkillAreaList rows=3`）；`run_tests.sh` completed=67 failed=0；`preflight.py` PREFLIGHT: ready。
- 偏差/风险：重启限流窗口按最早一条 +60 分钟解锁（00:08:55 close），已记 lessons L174；列含义/消费方未证（`not_interpreted`），未接玩法、未跑 PIE/Shipping。
- 证据与交接：`Docs/reports/LXJ-628-skill-area-list.md`；NEXT-SESSION 新节见 handoff 指针提交。
