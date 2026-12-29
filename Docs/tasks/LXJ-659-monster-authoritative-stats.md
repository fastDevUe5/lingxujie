# 任务卡：LXJ-659（gameplay_integration）原型怪物接入 DT_Monster 权威数值

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`
> scope：`gameplay_integration`；基线提交：`fb7b6e95`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号。

## 唯一目标

把已接入的 `/Game/Data/DT_Monster`（LXJ-657，67 列）接到原型怪物 `ALXJMonster`：`MonsterId != 0` 且行存在时，
`BeginPlay` 用 `FLXJMonsterDef::Life` 作最大生命值（并重置当前生命），用 `AttackPhysicalMin/Max` 作每次攻击的
伤害区间（`PerformAttack` 取随机值，近战与邪修弹道同源）；6 个原型 spawn 在 `Tools/build_level.py` 里写明
`monster_id`。未绑定/未知 id/缺表继续走原型数值（240/22/16 等），行为不变。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- 消费方证据：`Saved/scratch/original_render_audit/GameResourceManager.cpp:1861-1876`
  `CGameResourceManager::GetMonsterStats`（`_SERVER_RESOURCE_FIELD_` 段）把 MonsterList 的
  `AttackRate[0]`、`AttackPhysicalMin/Max`、`PhysicalDefense`、`AttribResist` 填进 `monster_stats`
- `Source/LingXuJie/LXJMonster.h/.cpp`、`LXJSpiritBeast.cpp`、`LXJEvilCultivator.cpp`、`LXJHealthComponent.h/.cpp`
- `Source/LingXuJie/LXJMonsters.h/.cpp`、`LXJMonsterTable.h`、`Private/Tests/LXJMonsterCatalogTests.cpp`
- `Tools/build_level.py` `build_monsters()`；`Tools/rebuild_in_editor.py`

## 允许修改

- `Source/LingXuJie/LXJMonster.h/.cpp`、`Source/LingXuJie/LXJEvilCultivator.cpp`、`Source/LingXuJie/LXJSpiritBeast.cpp`（如需）
- `Source/LingXuJie/Private/Tests/LXJMonsterAuthoritativeStatsTests.cpp`（新建）
- `Tools/build_level.py`（`build_monsters()` 写 `monster_id`）
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-659-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡
- 重建后的 `Content/Maps/LingXuJie.umap` 与 `Assets/Map/level_snapshot.json`（若重建关卡产生变化）

## 禁止

- 不改 `Assets/Data/*.csv` / `DT_*` / `Tools/authoritative_tables.py` / `LXJMonsterTable.h` / `LXJMonsters.*`
- 不接 `PhysicalDefense` 减伤、`ExpPoint` 经验、`WalkMove/RunMove` 速度、`SearchRange` 索敌、`Skill1/2` 技能
  （无已验证的原始公式或消费路径，盲区写入报告）；不改子类原型默认数值（未绑定行为不变）
- 不扩大任务；不重烤 Shipping；不直接 taskkill；关编辑器前查 `py Tools/editor_restart.py --status`
  （60 分钟限流 3 次）；新增普通成员变量属类布局变化，关编辑器走 UBT（`build_all.sh --skip-level`）。

## 执行步骤

1. `ALXJMonster`：加 `ApplyAuthoritativeStats()`（读 `LXJMonsters::FindMonster(MonsterId)` → `Health->MaxHealth = max(1, Life)`
   + `Health->ResetHealth()`；攻击区间 `AttackPhysicalMin/Max`（Max<=0 时回退原型））、
   只读访问器 `HasAuthoritativeStats()` / `GetAttackDamageMin()` / `GetAttackDamageMax()` /
   `RollAttackDamage()`；`BeginPlay` 调用；`PerformAttack` 与 `LXJEvilCultivator::PerformAttack` 改用 `RollAttackDamage()`。
2. 新增测试 `LingXuJie.Monsters.AuthoritativeStats`：未绑定/未知 id 保持原型；SpiritBeast 绑 12（毒蜘蛛 Lv9 HP254 攻52-62）、
   EvilCultivator 绑 14（投石捣蛋鬼 Lv10 HP300 攻54-65）后 MaxHealth/当前生命/攻击区间/名字断言；RollAttackDamage 落在区间内。
3. `Tools/build_level.py` `build_monsters()`：SpiritBeast_0/1→12，SpiritBeast_Village_0/1→9（捣蛋鬼 Lv8 HP214 攻49-59），
   EvilCultivator_0/1→14；`safe_set(actor, "monster_id", ...)`；日志带 monster_id。
4. 关编辑器 → `bash Tools/build_all.sh --skip-level` → 重启编辑器 + SetupLayout → `bash Tools/run_tests.sh` 全绿 →
   `bash Tools/uepy.sh Tools/rebuild_in_editor.py` 重建关卡 → PIE 日志核对怪物 id/name/hp → `bash Tools/log_scan.sh` RESULT: 0。
5. 门禁：`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`、`py Tools/preflight.py`；
   更新 `Docs/AUTHORITATIVE-TABLES.md`、写报告 `Docs/reports/LXJ-659-*.md`、卡改 done、提交工作 → `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```bash
bash Tools/run_tests.sh
# LingXuJie.Monsters.AuthoritativeStats ... Success; completed=... failed=0
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：绑定的 6 个 spawn 在 PIE 日志里 `Monster ... id=N name=...` 与 hp 为权威行数值；未绑定/未知 id 走原型；
  自动化测试断言生命、攻击区间与回退；`build_level.py` 写入 `monster_id`。
- 盲区：原始客户端的最终伤害/防御/经验公式在服务器侧，未取得；`PhysicalDefense`、`ExpPoint`、
  `AttackRate1`、移动力、技能列未接入；spawn→MonsterId 是原型选型（按原型血量和定位挑低阶怪，不是原作同位置怪）；
  数值变化会改变原型手感（灵兽 22→49-62、邪修 16→54-65），属预期但未做平衡验收。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不得用删测试或降阈值掩盖。

## 交接

- 工作提交后：`py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。

## 结果（≤5 行）

- 提交：工作提交（见 `git log -1`）；验收：`build_all.sh --skip-level` Result Succeeded、`uepy.sh Tools/authoritative_tables.py` 75/75 PASS、`run_tests.sh` completed=163 failed=0 ALL TESTS PASSED（`LingXuJie.Monsters.AuthoritativeStats` Success）、`log_scan.sh` RESULT: 0、`preflight.py` ready（交接后复核）。
- 行为验证：PIE 临时编辑器 actor 6 行 `[LingXuJie] Monster ... bound=1 hp=... atk=...`（12→hp254 52..62、14→hp300 54..65、9→hp214 49..59），`L659_TMP: editor world temp actors now=0`，临时 actor 未保存。
- 偏差与风险：`Tools/build_level.py` 的 `build_monsters()` 自兰州重建后不可达（当前关卡无怪物 actor），`monster_id` 映射 12/9/14 是按等级/角色挑的原型示例非官方刷怪表；冻结台账回退后整关卡重建仍 `MANIFEST LOST=138`（MX_LIGHT 17、MX_OBJ 121，307→169 actor），`Content/Maps/LingXuJie.umap` 已 `git checkout --` 恢复 HEAD 307-actor 版（sha256 `ada4652…`）；查清前不要重建关卡。防御/经验/速度/索敌/技能未接。
- 完整证据：`Docs/NEXT-SESSION.md` 第 701 节 / `Docs/reports/LXJ-659-monster-authoritative-stats.md`
