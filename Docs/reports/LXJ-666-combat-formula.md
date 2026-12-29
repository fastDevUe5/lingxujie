# LXJ-666 报告：物理战斗公式（按参考 PhysicAttack）落地并接线

任务：`Docs/tasks/LXJ-666-combat-formula.md`。完成提交见本节收尾提交（work commit）。

## 做了什么

- 新增纯函数模块 `Source/LingXuJie/LXJCombatFormula.h/.cpp`：`LXJCombatFormula::ResolvePhysicalHit` 按参考
  `Saved/AgentScratch/lunaref_full/luna-plus-master/[Server]Map/AttackManager.cpp:159-437` 的
  `CAttackManager::PhysicAttack` 转写；另提供 `MakeAttacker` / `MakeTarget` / `RollDice` 适配现有 actor。
- 接线 4 条现有伤害路径（之前全是裸 `ApplyDamage(固定值)`）：
  - `Source/LingXuJie/LXJCombatComponent.cpp:157-165`（`SweepDamage`，玩家普攻与技能横扫）、`:200-208`（`OverlapDamage`，范围爆发）
  - `Source/LingXuJie/LXJMonster.cpp:360-375`（`ALXJMonster::PerformAttack`，怪物近战）
  - `Source/LingXuJie/LXJProjectile.cpp:103-121`（`ALXJProjectile::HandleHit`，邪修法术弹）
  - 全部在未闪避时才 `ApplyDamage(Result.RealDamage, ...)`；闪避时该目标记入 `AlreadyHit`/`Damaged`，不重复掷骰。
- 新增自动化测试 `Source/LingXuJie/Private/Tests/LXJCombatFormulaTests.cpp`（`LingXuJie.Combat.Formula`，1 条测试函数、约 60 条断言，覆盖命中/闪避阈值、Accuracy/Avoid、aggro 避闪与防御惩罚、AddType 1/2/其他、RateAddValue/PlusAddValue、等级惩罚、格挡与暴击互斥及公式、最低 1、向零截断、RollDice 范围）。

## 参考行 → 工程行对照

| 分支 | 参考（AttackManager.cpp，CP949） | 工程（LXJCombatFormula.cpp） |
| --- | --- | --- |
| aggro 避闪惩罚（AggroNum>=3） | :356-362 | :29-34 |
| 命中 `ACC=85+Accuracy-Avoid` 对 `roll+1` | :364-371 | :36-43 |
| aggro 防御惩罚（AggroNum>=6） | :373-378 | :45-50 |
| 伤害 `AddType 1/2`（`(Attack-Defense)*(1000+AddDamage+Str/Weapon)/1000`，否则 1） | :380-390 | :52-61 |
| `* (1+RateAddValue/100) + PlusAddValue` | :392 | :63 |
| 等级惩罚 `×(1+(LvA-LvT)×0.015)`，乘前先夹 ≥1 | :394-401 | :67-71 |
| 格挡 `Shield>0 && Block>roll`：`×(0.6-Vitality/4000)-Shield`，`else` 才暴击 | :403-408 | :74-78 |
| 暴击 `×1.5×(1+CriticalDamageRate/100)+CriticalDamagePlus` | :409-416 | :79-83 |
| 最终夹 ≥1 并 `(DWORD)` 截断 | :432-437 | :88-93 |
| 输入来源：怪物表/玩家装备防御/等级 | :187-243 / :292-332 | `MakeAttacker` :96-125 / `MakeTarget` :127-160 |

有意省略：PvP / 攻城比例（:418-430，原型没有）；Vehicle/Pet 分支（:317-322/:333-350，原型没有对应对象）。

## 输入取值（已接 / 未接）

| 输入 | 取值 | 状态 |
| --- | --- | --- |
| 怪物 `Defense` / `Level` | `DT_Monster` 行 `PhysicalDefense` / `Level` | 已接 |
| 怪物 `CriticalRate` | `DT_Monster` 行 `CriticalPercent` | 已接 |
| 怪物 `Attack` | `RollAttackDamage()`（`AttackPhysicalMin..Max`，LXJ-659 已接） | 已接 |
| 玩家 `Attack` | 原 `ScaleDamage(base)`（24/120/70 × (1+AttackPercent)） | 已接 |
| 玩家 `Defense` | `ULXJInventoryComponent::GetDefenseBonus()`（两装备槽 `PhyDef` 之和，LXJ-664 已接） | 已接 |
| 玩家 `Level` | `ULXJProgressComponent::GetLevel()` | 已接 |
| 玩家 `Accuracy/Avoid/CriticalRate/CriticalDamage*` | 参考初值 0（`GetAccuracy`/`GetAvoid`/`GetCritical*` 依赖 BASE_STATUS 与 Dexterity 公式，原型数据没有来源） | 未接（卡内声明） |
| 格挡 `Shield/Block`、`Vitality` | 0（无数据源；玩家装备 `Shield`/`Block` 列尚未接） | 未接（卡内声明） |
| `AggroNum` | 0（原型无仇恨计数，aggro 惩罚分支不触发） | 未接 |
| `AddDamage` / `Strength` / `Weapon` | 0 / 0 / 0 | 占位 |

**AddType 说明（重要）**：参考里 `AddDamage/AddType` 由技能单元传入
（`[CC]Skill/Server/Unit/AttackSkillUnit.cpp:28-79`，按 `mUnitType` 选 `PhysicAttack` 后以 `(ATTACKMGR->*attackFunction)(attacker, target, &damage, mAccuracy, mAddDamage, mAddType)` 调用）；
在 `[CC]Skill` 目录 grep `mAddType` 无任何成员定义/赋值命中，**实际取值来源未查明**。
参考 `PhysicAttack` 在 `AddType` 既非 1 也非 2 时伤害恒为 `1.f`，所以 4 个调用点统一传 `AddType=1`（本原型 `AddDamage/Strength/Weapon` 均为 0，倍率 = 1.0；传 2 结果相同）。

## 当前数值后果（按当前关卡与数据，如实披露）

- 当前关卡生成的怪（`Tools/build_level.py:415-423`）：毒蜘蛛 Lv9 HP254 def106、投石捣蛋鬼 Lv10 HP300 def125、捣蛋鬼 Lv8 HP214 def89；`DT_Monster` 中这些怪 `CriticalPercent=0`。
- 玩家无初始装备（只有 `LXJPickup.cpp:162 TryAutoEquip` 拾取自动装备），攻击 24（桃木 avg 15 → 39）。
- 参考 `AddType=1` 下 `damage = Attack - Defense`：24-106 / 24-89 / 24-125 全为负 → 终值 1；39-89 等仍为负 → 终值 1。**裸手/桃木打当前 Lv8-10 怪每击 1 点**（这正是参考公式的直接结果，不是 bug）。
- 拾取 `iron_sword`（玄铁）后 `AttackPercent` 143/24，`Attack = 167`：对 def 89/106/125 原始 78/61/42；玩家 Lv1 打 Lv8/9/10 等级系数 `1+(1-Lv)×0.015 = 0.895/0.88/0.865`，截断后 **69 / 53 / 36**。
- 命中：玩家侧 Accuracy/Avoid=0 → 基础命中 85%，怪有 15% 闪避；怪 `CriticalRate=0`，不会暴击。玩家对怪 `Avoid=0` → ACC=85，怪 85% 命中（玩家 `Avoid` 未接，暂不闪避）。
- 结论：是否调整怪物等级/基础攻击/怪物防御属于内容与平衡决策，另开卡处理（卡内「盲区」已写明）。

## 验证（证据覆盖范围 + 盲区）

命令与结果（2026-12-29，实跑）：

- `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1` → `Live coding succeeded`（内存补丁；随后 UBT 链接被编辑器占用 DLL 挡住 `LNK1104`）。
- `py Tools/editor_restart.py --action close --reason "LXJ-666 automation test run: ..."`（记录 1 次）→ `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`，module 20:44:25 → `bash Tools/run_tests.sh` → **completed=171 failed=0, ALL TESTS PASSED**（基线 170 + 新增 `LingXuJie.Combat.Formula`）。
- 首轮测试失败 1 条：`Expected 'ACC 90 dodges on roll 90' to be true` —— 测试里误设 `Accuracy=10`（ACC=95）却按 ACC=90 断言；改 `Accuracy=5`（ACC=90）后通过。公式代码未改。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- `py Tools/audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`bash Tools/audit_tooling.sh` → `RESULT: clean`。
- 编辑器已用 `Tools\EditorGuard.ps1 -Action restart` 重新打开（pid 13316，MCP True）→ `Tools\SetupLayout.ps1` 已应用 → `Tools/reset_view.py` 输出 `VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`。
- `py Tools/check_package_freshness.py` → **PACKAGE STALE**（`Source/.../LXJCombatFormulaTests.cpp` 比 cooked paks 新 16.0 分钟）。本卡未重烤，启动器仍是旧二进制；要在启动器里验证新战斗公式必须先重烤 Shipping。

覆盖范围：纯函数全分支的单元测试（每条分支至少一条断言）；4 个接线点编译通过；模块在 UBT 真实链接成功（测试进程加载的是磁盘 DLL）；项目日志门禁。
盲区：① 未跑 PIE 实测（未验证接线点在真实世界中命中/闪避的日志与击杀流程）；② 未重烤 Shipping、未真启动打包客户端；③ `MakeAttacker`/`MakeTarget` 的怪物表路径依赖运行时 `DT_Monster` 加载，单测只覆盖纯函数，未单独测表查找；④ AddType 调用方取值未查明（见上）；⑤ 参考的 `rand()%100` 与 `FMath::RandRange(0,99)` 分布是否完全一致未证明（均为 0..99 均匀取值，但 RNG 实现不同）；参考是惰性抽取、我们是预抽三次，闪避成功时我们多抽两次，仅影响随机序列顺序。

## 文件清单

- 新增：`Source/LingXuJie/LXJCombatFormula.h`、`Source/LingXuJie/LXJCombatFormula.cpp`、`Source/LingXuJie/Private/Tests/LXJCombatFormulaTests.cpp`、本报告。
- 修改：`Source/LingXuJie/LXJCombatComponent.cpp`、`Source/LingXuJie/LXJMonster.cpp`、`Source/LingXuJie/LXJProjectile.cpp`、`Docs/tasks/LXJ-666-combat-formula.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 未改：`Tools/build_level.py`、`Content/**`、`Assets/**`、`DT_Monster` / `DT_Item`。
