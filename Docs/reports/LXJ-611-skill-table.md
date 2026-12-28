# LXJ-611 报告：SkillList.bin → /Game/Data/DT_Skill（1907 行）

> 任务卡：`Docs/tasks/LXJ-611-skill-table.md`（owner lead，L1，scope `data_tables`）。
> 结论：固定 CN2025 客户端 `client/Resource/SkillList.bin`（1907 行 × 151 列 GBK）已按官方 `UDataTable` 管线接入为 `/Game/Data/DT_Skill`（只暴露 5 个有证据的列 + 行名），新增 C++ 读表 `LXJSkills`（`All()`/`FindSkill(int32)`）。其余 146 列写入 `skill_schema.json` 的 151 列台账（候选统计，不消费）。未改原型玩法数值/关卡/HUD。`run_tests.sh` **33/33** 全绿（新增 2 条）。

## 1. 来源与容器

- 源：`C:\Users\tk\Desktop\moxiang-study\client\Resource\SkillList.bin`（只读）；779,774 字节，源 sha256 `706c6e79b4435c96df18ca3ad54dfae27b250408e5317634ae68b3b5ef1c9c0c`。
- 容器：CMHFile，version base `20230131`（AES-256-ECB 零密钥），解码 779,755 字节，解码 sha256 `a7b123a50c8444a32dfe24bc007ff1958c1557f828a7f7a70d6de214a5d40b04`。
- 文本：严格 GBK（UTF-8 不可解），`splitlines()` 得 1907 行，每行 151 个 `\t` 字段（无表头，末尾无换行）。
- 主键：列 0 唯一 1907 个，范围 `1..16005`；**源文件行顺序不是严格升序**，`load_skills()` 按 SkillId 升序输出（CSV 行名 = 十进制 SkillId）。
- 名称：列 1 共 1433 个不同值；304 个名字以字面 `?` 开头（源数据如此，如 10800 `?????`、16005 `???`，不是编码错误）；886 行名字以 `.MOD` 结尾（动作文件名，如 `L001_1.MOD`）；无逗号/引号/换行。
- 研究区证据：`lunaref_utf8` 反编译源码（116 个引擎层文件）无任何 SkillList/技能表读取代码；`tree_root.json`/`tree_client.json` 无 `GetSkillInfo` 等符号；研究区 Docs 无技能表 schema 文档。主客户端未解（`main_client_absent`），因此列语义只能靠直接证据（主键/文本/文件名/外键引用）。

## 2. 列证据（只有 5 列进 CSV/资产）

| 字段（CSV / FLXJSkillRow） | 源列 | 证据等级 | 依据 / 实测 |
| --- | --- | --- | --- |
| `SkillId` | 0 | measured | 1907 行唯一，`1..16005`；`MonsterList` 的非零 col44/col45 共 572 个引用**全部**命中本表；`JobSkillList` 的 84 个 id **全部**命中；`skillTree` 非零 id 60/60 命中 |
| `DisplayName` | 1 | measured | GBK 原文；1433 不同；304 行以字面 `?` 开头（原样保留）；886 行是 `.MOD` 动作名 |
| `EffectScript1` | 24 | named | 非零值 305 行、63 个不同，全部以 `.beff` 结尾；值为自描述效果脚本文件名（如 `m_mu00_010.beff`、`t_mu00_008.beff`），**字段角色未证** |
| `EffectScript2` | 25 | named | 非零值 1655 行、1001 个不同，全部 `.beff`（如 `m_combo_gum01.beff`、`m_mu10_003.beff`、`M001_attack1.beff`） |
| `EffectScript3` | 28 | named | 非零值 280 行、18 个不同，全部 `.beff`（如 `maintain_slow_s.beff`） |

- 三个 `.beff` 列合计 1081 个不同文件名，在 `client/Resource/EffectScript`（3267 个文件）里大小写不敏感命中 970、缺 111（如 `M144_attack1.beff`、`M168_attack1.beff`）。缺的只是客户端资源不在该目录，不是解码问题。
- 源文件里"无效果"写 `0`（不是 `-1`）：col24 有 1602 个 `0`、col25 有 252 个、col28 有 1627 个；空串 0 个、`-1` 0 个。
- **未证明的列（进 `column_ledger` / `candidate_columns`，不进 CSV、不接玩法）**：
  - col3：100 个不同值 `1..100`、1907 行全非零（候选等级/阶位，统计观察）；
  - col8（82 个不同值，250/180/400/950…）、col17（37 个不同值，1000/1500/2000/4500/120000…）、col23（5 个不同值，100/200/300/2500）、col29（103 个不同值，633/799/966/1466/300000…）、col55（6 个不同值 1/2/4/6）；
  - 六组「类型号 + 12 列成长数组」：列 69（后接 70–81，1/1.1/1.21/1.33…）、82（83–94）、95（96–107）、108（109–120）、121（122–133）、134（135–146）；
  - col148（2 个不同值 1/2）、col149（385 个不同 5 位以上整数，10001/11001/11204/15000…，候选技能家族引用；`SkillOptionList` 的 10800..10826 在 SkillList col0 / col149 各有 13 行出现，未证关系）。
  - 台账状态计数：interpreted 5、candidate_growth_value 72、candidate_growth_block 6、candidate_range 4、candidate_group 2、candidate_level 1、candidate_flag 1、uninterpreted 60。

## 3. 产出

- 工具：`Tools/authoritative_tables.py` 新增 `SKILL_*` 常量、`load_skills()`（严格 GBK + 1907×151 断言 + id 唯一 + 名称/`.beff` 计数断言 + 列台账 + 按 SkillId 排序）、`render_skill_csv`、`render_skill_schema`、`import_skill_table`；`render_manifest` 增加 `skills` 段；`build_outputs`/`status_line`/`check_outputs`/`main` 全部接入；`--check` 重算 11 个输出并逐字节比对。既有 LevelExp/ItemList/MonsterList/MonsterInMap 输出不变。
- 数据：`Assets/Data/Skill.csv`（表头 `Name,SkillId,DisplayName,EffectScript1,EffectScript2,EffectScript3`，1908 行含表头，88,069 字节，sha256 `b1ef3049…0eeaaabc`）、`Assets/Data/skill_schema.json`（19,382 字节，sha256 `8f3e0d49…b9d0f0c5`）、`Assets/Data/authoritative_manifest.json` 的 `skills` 段、`Assets/Data/authoritative_inventory.json` 重写后不变。
- 资产：`Content/Data/DT_Skill.uasset`（401,579 字节，16:05:47，不在 git，由 `uepy.sh` 重建）；容器内资产行类型 `FLXJSkillRow : FTableRowBase`（见 `Source/LingXuJie/LXJSkillTable.h`）。
- C++：新增 `Source/LingXuJie/LXJSkillTable.h`（`FLXJSkillRow : public FTableRowBase`：`int32 SkillId` + `FString DisplayName/EffectScript1/EffectScript2/EffectScript3`）、`Source/LingXuJie/LXJSkills.h/.cpp`（`FLXJSkillDef` + `LXJSkills::All()`/`FindSkill(int32)`；weak cache 懒加载 `/Game/Data/DT_Skill.DT_Skill`，缺表只记一次 `LogTemp Error` 并返回空集/`nullptr`）、`Source/LingXuJie/Private/Tests/LXJSkillTests.cpp`（`LingXuJie.Skill.Table`：1907 行 + 8 个锚点行逐字段 + 全表行名 = SkillId；`LingXuJie.Skill.Reader`：`All().Num()==1907`、`FindSkill(1001)` 风雷破 / `FindSkill(1)` / `FindSkill(10800)`、`FindSkill(0/999999)==nullptr`）。

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ChxName 321 distinct, skills 572/572
# MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84
# SkillList : 1907 rows, SkillId 1..16005, effect refs 305/1655/280
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Skill rows=1907

bash Tools/run_tests.sh
# completed=33 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
# [16:06:14] ALL TESTS PASSED
# 新增两条均 Success：LingXuJie.Skill.Table / LingXuJie.Skill.Reader
```

- 构建路径（类布局变化，走真实链接）：16:01 `py Tools/editor_restart.py --action close` 被频率门拒绝（60 分钟已 3 次：15:04:09 LXJ-608、15:35:44 LXJ-609、15:51:44 LXJ-610）→ 等到 16:04:15 窗口过期后关闭编辑器（记录 close: LXJ-611 class layout）→ `bash Tools/build_all.sh --skip-level` **Result: Succeeded**（16:04:40，module 16:04:39）→ `EditorGuard.ps1 -Action restart`（MCP 8000 16:05:01 就绪）+ `SetupLayout.ps1` → `uepy.sh` 五条 import PASS。
- 收尾门禁：`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → `outputs: 115/115 hashes match`、`skill doc: matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/preflight.py` → `PREFLIGHT: ready`。

## 5. 盲区与未做

- 数值列（等级/范围/冷却/成长/伤害等）语义无客户端源码/文档证明，只作 `candidate_*` 统计；未接任何玩法（原型 `ULXJCombatComponent` 的技能数值仍是原型值）。
- `skillTree.bin`（30 行韩文技能线名 + 两个 skill id）与 SkillList col149 的关系、`SkillOptionList.bin` 与 10800..10826 的关系均未证；未接入。
- 未改原型玩法数值、关卡、HUD；未跑 PIE 截图（本卡无视觉改动）。
- 未 Shipping 打包验证（本轮只动数据层与 C++）。
- 覆盖：容器解码 + 1907 行 ×151 列严格 GBK 与逐列台账 + 三列 `.beff` 计数 + 名称/ID 断言 + 与 MonsterList/JobSkillList/skillTree 的外键交叉 + `DT_Skill` 资产 1907 行与锚点行逐值 + `LXJSkills` 读表/查找。看不到：数值列真实语义、客户端读取方、效果脚本缺 111 个文件的原因、技能数值玩法。

## 6. 复现（从零）

```bash
py Tools/authoritative_tables.py                      # 写 Assets/Data/*.csv|json
py Tools/authoritative_tables.py --check              # 期望末行 AUTHORITATIVE_TABLES: PASS ... skill_rows=1907
bash Tools/uepy.sh Tools/authoritative_tables.py      # 编辑器内导入五张 DT（需编辑器已开）
bash Tools/run_tests.sh                               # 期望 completed=33 failed=0
```
