# 任务卡：LXJ-666（gameplay_integration）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`gameplay_integration`；基线提交：`0eeaa60f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

按参考 `[Server]Map/AttackManager.cpp:159-437` 的 `PhysicAttack`，把玩家↔怪物的**物理攻击结算**（命中 `ACC=85+Accuracy-Avoid`、闪避、格挡、暴击、防御减法、等级惩罚、最低 1、截断取整）写成一个确定性纯函数 `LXJCombatFormula::ResolvePhysicalHit`（新增 `Source/LingXuJie/LXJCombatFormula.h/.cpp`），并接入现有伤害路径：`LXJCombatComponent::SweepDamage` / `OverlapDamage`（玩家普攻+技能）、`LXJMonster::PerformAttack`（怪物近战）、`LXJProjectile`（怪物法术弹）。输入只取已有权威来源：`DT_Monster` 的 `Level/CriticalPercent/PhysicalDefense/AttackPhysicalMin-Max`、`DT_Item` 经 `LXJInventoryComponent::GetDefenseBonus()` 的 `PhyDef`、`ULXJProgressComponent::GetLevel()` 的等级、玩家攻击继续用现有 `ScaleDamage(base)` 值；无数据项取参考初值并在报告里列清。新增 `LingXuJie.Combat.Formula` 自动化测试覆盖参考分支。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新一节（第 707 节 LXJ-665）
- `Docs/tasks/LXJ-664-itemlist-stats.md`、`Docs/reports/LXJ-664-itemlist-stats.md`、`Docs/reports/LXJ-659-monster-authoritative-stats.md`
- 参考源码（CP949，读用 `[Text.Encoding]::GetEncoding(949)`）：`Saved/AgentScratch/lunaref_full/luna-plus-master/[Server]Map/AttackManager.cpp:159-437`（`CAttackManager::PhysicAttack`）
- 工程：`Source/LingXuJie/LXJCombatComponent.h/.cpp`、`LXJMonster.h/.cpp`、`LXJProjectile.h/.cpp`、`LXJHealthComponent.h/.cpp`、`LXJInventoryComponent.h/.cpp`、`LXJMonsterTable.h`、`LXJMonsters.h`、`LXJProgressComponent.h`、`Private/Tests/LXJMonsterAuthoritativeStatsTests.cpp`、`Tools/run_tests.sh`

## 允许修改

- `Source/LingXuJie/LXJCombatFormula.h/.cpp`（新建）
- `Source/LingXuJie/LXJCombatComponent.h/.cpp`、`LXJMonster.h/.cpp`、`LXJProjectile.h/.cpp`、`LXJCharacter.cpp`（仅接输入/如需）
- `Source/LingXuJie/Private/Tests/LXJCombatFormulaTests.cpp`（新建）及相关测试期望更新
- `Docs/tasks/LXJ-666-combat-formula.md`、`Docs/reports/LXJ-666-combat-formula.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不改 `DT_Monster` / `DT_Item` / `Assets/Data/*` / `Tools/authoritative_tables.py` / `Tools/build_level.py` / 关卡 `Content/Maps/*`（不换怪物名单、不调数值、不重建关卡）。
- 不接玩家命中/闪避/暴击率（参考依赖 BaseStatus/Dexterity，工程无数据）；不接 `Shield` / `Block` / `Vitality` 的实际取值（公式分支要写，但输入取参考初值 0，玩家 Block=0 不触发）；不接 aggro 惩罚（无 `GetAggroNum` 对应物）；不接 PvP/攻城比例与法术公式；不把 `DT_Item.CriticalPercent` 当玩家暴击率（参考无消费方）。
- 不重烤 Shipping、不跑 PIE 实战（验收是自动化测试 + 日志门禁；打包新鲜度会 STALE，另开 verification 卡）。
- 不扩大任务；同一问题两轮没有新证据就停。关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（先 `--status`，60 分钟限流 3 次，当前 1 次 close）；改 C++ 先 `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（新增类若 Live Coding 不接受，关编辑器走 `bash Tools/build_all.sh --skip-level`）；不 **Stop-Process** 编辑器。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 本卡 `in_progress` + `current.json` `next_task` 指到 LXJ-666，提交建卡。
2. 逐行读 `AttackManager.cpp:159-437`，把玩家攻/怪物攻/玩家守/怪物守四种输入、命中、伤害、等级惩罚、格挡/暴击、最低 1、`DWORD` 截断写进 `LXJCombatFormula.h`（结构 + 确定性 rolls 0..99）与 `.cpp`；报告里做「参考行号 → 工程行号」对照表。
3. `LXJCombatFormulaTests.cpp` 至少覆盖：① `ACC=85` 基础命中（roll 84 命中 / roll 85 闪避）② `Accuracy`/`Avoid` 修正 ③ `Shield>0 && Block>roll` 格挡分支 ④ 暴击分支（`CriticalRate>=100` 必暴；`roll+1<=CriticalRate`；伤害 `×1.5×(1+CriticalDamageRate/100)+CriticalDamagePlus`）⑤ `Attack<Defense` 最终 ≥1 ⑥ 等级惩罚（攻方等级低时 `×(1+(LvA-LvT)×0.015)`，先夹 ≥1）⑦ 截断取整（如 4.9→4）⑧ 常数走查（`AddType` 1/2/其他、`RateAddValue`/`PlusAddValue` 见参考行 380-392）。
4. 接线：`SweepDamage` / `OverlapDamage` 每条命中 → 取攻/守输入 → `ResolvePhysicalHit` → 未闪避才 `Health->ApplyDamage(Result.RealDamage, Owner)`，日志保留并可带 dodge/crit；`ALXJMonster::PerformAttack` 与 `ALXJProjectile` 同样走公式（攻方=怪物，守方=玩家，玩家 `Defense = Inventory->GetDefenseBonus()`，等级取 `Progress->GetLevel()`）。玩家攻击值继续 `ScaleDamage(base)`。
5. 编译 + 测试：`live_compile.ps1`（记录结果；不行按止损处理）→ `bash Tools/run_tests.sh` 期望 `completed=171 failed=0`（若实际新增用例数不同以实际为准并在报告说明）→ `bash Tools/log_scan.sh` `RESULT: 0` → `py Tools/preflight.py` ready。
6. 收尾：写报告（必须含数值后果：当前关卡 Lv8-10 怪 def 89-125、玩家无武器 Attack 24 → 参考公式终值 1；桃木 39 → 1；玄铁 167 → 如 78/61 等；等级惩罚后截断），NEXT-SESSION 新节先写正文，卡改 `done`，`Saved/AgentScratch/lxj666_handoff.json` → `py Tools/handoff.py --spec ...`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready（开工前 / 收尾）

"C:/Program Files/Git/bin/bash.exe" Tools/run_tests.sh
# 期望：ALL TESTS PASSED，failed=0（基线 170 条 + 新增 LingXuJie.Combat.Formula）

"C:/Program Files/Git/bin/bash.exe" Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)

"C:/Program Files/Git/bin/bash.exe" Tools/audit_tooling.sh
# 期望：RESULT: clean

py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：纯函数按参考分支的单元测试；接线后编译 + 自动化测试 + 日志门禁；参考行号与工程行号对照。
- 盲区：⚠️ 数值后果未调——Lv8-10 怪 def 89-125 对玩家 Attack 24/39 按参考终值为 1，需武器（玄铁 167）或下调怪物等级，这是内容/平衡决策，另开卡；玩家命中/闪避/暴击率输入恒 0（缺 BaseStatus/Dexterity 证据，基础命中 85% → 15% 闪避）；`Block`/`Shield`/`Vitality` 未接实际数据、aggro 惩罚未接；roll 用 `FMath::RandRange(0,99)` 与参考 `rand()%100` 分布不等价（未证明原始分布）；玩家攻击是单值，未做参考的 min/max 随机；未跑 PIE 实战、未重烤 Shipping（改动后 `check_package_freshness.py` → `PACKAGE STALE`）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后写 `Docs/reports/LXJ-666-combat-formula.md`、`Saved/AgentScratch/lxj666_handoff.json`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj666_handoff.json`；卡改 `done`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`class register is up to date`）。

## 结果（≤5 行）

- 新增 `LXJCombatFormula.h/.cpp`（`ResolvePhysicalHit` 转写参考 `AttackManager.cpp:159-437`）并接入 `LXJCombatComponent::SweepDamage`/`OverlapDamage`、`LXJMonster::PerformAttack`、`LXJProjectile::HandleHit`；新增测试 `LingXuJie.Combat.Formula`（分支全覆）。
- 验证：`bash Tools/run_tests.sh` → `completed=171 failed=0, ALL TESTS PASSED`；`bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`；其余门禁 clean/up to date。
- 如实披露：4 个调用点 `AddType=1`（参考调用方 `mAddType` 来源未查明，本原型 AddDamage/Strength/Weapon=0 → 倍率 1.0）；玩家 Accuracy/Avoid/CriticalRate/Block/Shield/Vitality 取 0；当前 Lv8-10 怪 def 89-125 使裸手/桃木每击 1、玄铁剑 69/53/36（平衡另开卡）。
- 未跑 PIE、未重烤 Shipping（`check_package_freshness.py` → `PACKAGE STALE` 16.0 min）。
- 完整证据见 `Docs/reports/LXJ-666-combat-formula.md`；`Docs/NEXT-SESSION.md` 第 708 节。
