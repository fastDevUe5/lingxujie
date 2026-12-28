# 任务卡：LXJ-609（data_tables）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`data_tables`；基线提交：`91d44be`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 新节与 `Docs/reports/LXJ-609-monster-table.md`。

## 唯一目标

把固定 CN2025 客户端权威怪物表 `client/Resource/MonsterList.bin`（659 行 × 79 列，GBK）接入游戏：`Tools/authoritative_tables.py` 从解码结果生成 `Assets/Data/Monster.csv`、`Assets/Data/monster_schema.json` 并追加到 `Assets/Data/authoritative_manifest.json`，经官方 `UDataTable` 导入 `/Game/Data/DT_Monster`（`FLXJMonsterRow : public FTableRowBase`）；新增 C++ 读表 `LXJMonsters`（`FindMonster(int32)`/`All()`）与 `ALXJMonster::MonsterId`（默认 0 = 原型怪物不绑定客户端行）+ `GetMonsterDisplayName()`（有权威行时返回客户端名，否则保留原型占位名）；8 个有证据的列（`MonsterId` col0、`DisplayName` col1、`ChxName` col6、`HitEffect` col27、`Die2Effect` col28、`DieEffect` col29、`Skill1` col44、`Skill2` col45）进表，其余 71 列只进 schema 证据台账，不解释、不接入玩法。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 650 节、`Docs/AUTHORITATIVE-TABLES.md`
- `Tools/authoritative_tables.py`（LXJ-607/608 管线）、`Source/LingXuJie/LXJItemTable.h`、`LXJItems.h`/`.cpp`（读表先例）
- `Source/LingXuJie/LXJMonster.h`/`.cpp`、`Source/LingXuJie/Private/Tests/LXJInventoryTests.cpp`
- 证据：`.scratch/lunaref_utf8/_Client_LUNA_MHMap.cpp.txt:141,161,163`（`GetMonsterListInfo` → `pBMonInfo->ChxName`）、`SkillList.bin` 引用完整性

## 允许修改

- `Tools/authoritative_tables.py`（新增 MonsterList；不改既有 LevelExp/ItemList 行为与期望输出）
- 新增 `Source/LingXuJie/LXJMonsterTable.h`、`Source/LingXuJie/LXJMonsters.h`/`.cpp`；改 `Source/LingXuJie/LXJMonster.h`/`.cpp`；新增 `Source/LingXuJie/Private/Tests/LXJMonsterCatalogTests.cpp`
- 新增 `Assets/Data/Monster.csv`、`Assets/Data/monster_schema.json`；更新 `Assets/Data/authoritative_manifest.json`
- 更新 `Docs/AUTHORITATIVE-TABLES.md`；新增 `Docs/reports/LXJ-609-monster-table.md`、本卡
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不猜列语义：col3（候选等级，统计强推断）、col11/col12/col15/col16/col18–23（疑似属性）等 71 列只登记证据状态，不进 CSV、不进玩法、不命名为已验证字段。
- 不改原型玩法数值（HP/攻击/经验/掉落/生成点）；不给原型怪物随意绑定客户端怪物行（`MonsterId` 默认 0）；不改 `LXJHUD` 的 Canvas 绘制；不渲染 `.chx` 模型（不在本卡）。
- 不改研究区文件；不改编辑器/内容浏览器布局；缺表/缺行不崩溃、不造数值（只记错误日志并保留占位名）。

## 执行步骤

1. `Docs/workflow/current.json` 置 `in_progress` + 本卡指针；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. `Tools/authoritative_tables.py` 新增 `MONSTER_*` 常量与 `load_monsters()`：解码 `Resource/MonsterList.bin`（base 20230131，AES 零键），严格 GBK，断言 659 行 × 79 列、id 唯一 1..836、名称非空、ChxName 全以 `.chx` 结尾（321 个不同）、col27 为 `-1`(9 行) 或 `.beff`(650)、col28/col29 全 `.beff`、col44/col45 非零各 572 行且全部命中 `SkillList.bin` 的 1907 个 id、两列同零 87 行。
3. 写 `Assets/Data/Monster.csv`（表头 `Name,MonsterId,DisplayName,ChxName,Skill1,Skill2,HitEffect,Die2Effect,DieEffect`，行名=id 十进制）；`monster_schema.json` 记录 8 字段证据 + 79 列台账（列号、distinct 数、按 col3 分组恒定与否、interpreted/uninterpreted 状态）；manifest 增加 `monsters` 段；`--check` 重算比对全部输出并打印 `MonsterList : 659 rows, MonsterId 1..836, ...`、`AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659`；编辑器内导入 `/Game/Data/DT_Monster` 打印 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659`。
4. 新增 `LXJMonsterTable.h`（`FLXJMonsterRow : public FTableRowBase`：`int32 MonsterId`、`FString DisplayName`、`FString ChxName`、`int32 Skill1`、`int32 Skill2`、`FString HitEffect`、`FString Die2Effect`、`FString DieEffect`）；新增 `LXJMonsters.h/.cpp`：`FLXJMonsterDef` + `namespace LXJMonsters { const TArray<FLXJMonsterDef>& All(); const FLXJMonsterDef* FindMonster(int32 MonsterId); }`，读 `/Game/Data/DT_Monster`，缺表时只报一次 `LogTemp Error` 并返回空集。
5. `ALXJMonster` 增加 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Monster") int32 MonsterId = 0;` 与 `FString GetMonsterDisplayName() const`（`MonsterId==0` 或表/行缺失 → 返回 `TEXT("MONSTER")` 占位名；有行 → `DisplayName`）；`BeginPlay` 记一行 `[LingXuJie] Monster %s id=%d name=%s` 日志。
6. 新增 `LXJMonsterCatalogTests.cpp`：`LingXuJie.Monsters.Table`（DT_Monster 659 行；锚点 1 小呆呆 / L001.chx / 1300,1301 / M001_hit.beff,M001_die2.beff,M001_die.beff；6 干尸 / L006.chx；21 烛龙 / L021.chx；100 剑僵 / L100.chx / 1498,1499；500 后门 / L484.chx / Skill1=0,Skill2=0；836 百毒蜘蛛 / L836.chx / M222_*.beff）、`LingXuJie.Monsters.Reader`（`FindMonster(1)`、`FindMonster(99999)==nullptr`）、`LingXuJie.Monsters.DisplayName`（实现时定名；`ALXJMonster::GetMonsterDisplayName` 对 MonsterId=0 返回占位名，MonsterId=1 返回小呆呆）。
7. 合法关闭编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-609 class layout: new FLXJMonsterRow USTRUCT for DT_Monster"`）→ `bash Tools/build_all.sh --skip-level` → 导入前 `bash Tools/run_tests.sh`（26→29 条，新增 3 条因缺表预期 Fail）→ `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` + `SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（DT_LevelExp / DT_Item / DT_Monster 三条 PASS）→ `bash Tools/run_tests.sh`（29/0）→ `py Tools/authoritative_tables.py --check`。
8. 写报告 / NEXT-SESSION 新节；`log_scan.sh`、`preflight.py`、`audit_tooling.sh`、`audit_data.py`、`harvest_skill.py --check`；工作提交；卡改 `done` 后 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json` 提交指针。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ...
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659

bash Tools/run_tests.sh
# completed=29 failed=0 / ALL TESTS PASSED

py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：MonsterList 容器解码字节级一致；659 行 × 79 列逐列解析；CSV/资产与 8 个有证据的列逐值一致；Skill1/Skill2 → SkillList 引用完整性（572/572 命中）；`LXJMonsters` 读表与 `ALXJMonster::GetMonsterDisplayName()` 来源可测。
- 盲区：71 列语义（含 col3 等级、col11/col18 等疑似 HP/属性）未证、不接入；原型怪物仍用原型数值与外观（未绑定 MonsterId、未换 `.chx` 模型、未换技能/特效）；Boss/地图等级表（MonsterInfoInMap）不在本卡；未做 Shipping 打包验证。

## 止损

同一问题两轮没有新证据就停；不猜列语义、不猜密钥；不改原型玩法数值；不删测试掩盖失败；表缺失不造数值。编译/测试若需关编辑器只走 `editor_restart.py` 并写理由（1 小时 ≤3 次）。

## 交接

- 工作提交完成后：写 `Docs/NEXT-SESSION.md` 新节 → 本卡结果（≤5 行）→ 卡状态改 `done` → `py Tools/handoff.py --spec <spec>` 写指针并提交。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（skill doc `matches`）、`py Tools/harvest_skill.py --check`（`up to date`）。

## 结果（≤5 行）

- 完成：`MonsterList.bin`（659×79，GBK）→ `Assets/Data/Monster.csv` + `monster_schema.json`（8 列证据 + 71 列台账）+ manifest `monsters` 段 → `/Game/Data/DT_Monster`（659 行，`FLXJMonsterRow`）。
- C++：`LXJMonsters`（`All()`/`FindMonster`）、`ALXJMonster::MonsterId`（默认 0）+ `GetMonsterDisplayName()`（0/缺表 → `MONSTER`）；原型数值/外观未改。
- 验证：`--check` PASS `monster_rows=659`；uepy 三条导入 PASS；`run_tests.sh` **29/0**（新增 `LingXuJie.Monsters.Table/.Reader/.DisplayName`）；`log_scan` 0；preflight ready；`audit_tooling` clean；`audit_data` matches；`harvest_skill --check` up to date。
- 完整证据：`Docs/reports/LXJ-609-monster-table.md`、`Docs/NEXT-SESSION.md` 第 651 节。
- 盲区：71 列语义未证未接入；原型怪物未绑 `MonsterId`、未换 `.chx`/技能/特效；`MonsterInfoInMap.bin` 未接入；未 Shipping。
