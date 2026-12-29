# LXJ-659 报告：DT_Monster 的 Life / AttackPhysicalMin/Max 接入 ALXJMonster

## 1. 目标与依据

- 目标：把官方客户端权威表 `MonsterList.bin`（`/Game/Data/DT_Monster`，659 行）的**生命与物理攻击区间**落实到原型怪物的运行行为上，使 `ALXJMonster` 的生命与伤害以权威表为真源；未绑定（`MonsterId == 0`）、未知 id、缺表/缺行保持原型数值。
- 消费方证据（参考客户端反编译）：`Saved/scratch/original_render_audit/GameResourceManager.cpp:1859-1877` 的 `CGameResourceManager::GetMonsterStats`：
  - `stats->Attack1OccurProportion = (WORD)GetMonsterListInfo(wMonsterKind)->AttackRate[0];`（攻击 1 出现概率）
  - `stats->PhysicalAttackMin1 = ...->AttackPhysicalMin;`、`stats->PhysicalAttackMax1 = ...->AttackPhysicalMax;`（攻击 1 最小/最大物理攻击）
  - `stats->PhysicalDefense = ...->PhysicalDefense;`、`stats->AttributeResist = ...->AttribResist;`
  - 未启用攻击 2（注释掉）。
  这证明 `AttackPhysicalMin/Max` 是客户端怪物「攻击 1」的物理伤害上下界；生命值取同一行 `Life`（列语义见 `Docs/AUTHORITATIVE-TABLES.md` Monster 节）。
- 证据边界：只接入 `Life` 与 `AttackPhysicalMin/Max` 三个字段。`PhysicalDefense`、`AttribResist`、`AttackRate`、`ExpPoint`、`WalkMove/RunMove`、`SearchRange`、`Skill1/2` 均未接（`PhysicalDefense` 只证明进入 `monster_stats`，没有可抄的减伤公式；`ExpPoint` 全表 0-10000 分布与原型等级经验不是 1:1，无证据映射）。

## 2. 交付

### C++（`Source/LingXuJie/`）

- `LXJMonster.h/.cpp`：
  - `void ALXJMonster::ApplyAuthoritativeStats()`（`BeginPlay` 调用）：`MonsterId != 0` 且 `LXJMonsters::FindMonster(MonsterId)` 命中时，
    `Health->MaxHealth = FMath::Max(1.f, (float)Def->Life); Health->ResetHealth();`；
    `BoundAttackDamageMin = max(0, AttackPhysicalMin)`、`BoundAttackDamageMax = max(0, AttackPhysicalMax)`，仅当 `Max > 0` 时 `bAttackFromTable = true`；`bBoundToMonsterRow = true`。
  - `float ALXJMonster::RollAttackDamage() const`：`FMath::FRandRange(GetAttackDamageMin(), FMath::Max(Min, Max))`。
  - `bool HasAuthoritativeStats() const`、`float GetAttackDamageMin() const`、`float GetAttackDamageMax() const`。
  - `PerformAttack`：`TargetHealth->ApplyDamage(RollAttackDamage(), this);`（原 `AttackDamage`）。
  - `BeginPlay` 日志扩展为 `[LingXuJie] Monster <name> id=<id> name=<display> bound=<0|1> hp=<MaxHealth> atk=<min>..<max>`。
- `LXJEvilCultivator.cpp`：`Bolt->InitProjectile(this, Direction, RollAttackDamage());`（原 `AttackDamage`），使远程邪修也吃权威区间。
- 新私有成员：`bBoundToMonsterRow`、`bAttackFromTable`、`BoundAttackDamageMin`、`BoundAttackDamageMax`（`UPROPERTY` 类布局变化 → 关编辑器走 UBT 构建）。

### 生成器（`Tools/`，回退修复）

`build_level.py` 的 `build_monsters()` 给 6 个原型 spawn 写 `monster_id`：`SpiritBeast_0/1`→12（毒蜘蛛 Lv9，HP254，攻52-62）、`SpiritBeast_Village_0/1`→9（捣蛋鬼 Lv8，HP214，攻49-59）、`EvilCultivator_0/1`→14（投石捣蛋鬼 Lv10，HP300，攻54-65）。**注意**：该函数位于 `main()` 之后，自 2026-12 兰州重建后不可达，当前关卡无怪物 actor（`Saved/level_manifest_after.json` 类别中没有 `LXJMonster` 子类），本次没有改关卡生成流程。

同时修好 `Tools/build_fx.py`（`table_rows` 缺 `moxiang-study/tables/map_objects.csv` 时读冻结台账 `Saved/ReplicaMap/17/map_objects.jsonl`）、`Tools/build_moxiang_map.py`（`light_specs` → `_frozen_light_specs()` 读 `lights.jsonl`；`terrain_height` → 解析 `moxiang-study/extracted/Map/17.hfl`）、`Tools/place_objects.py`（缺研究区 CSV 时读 `map_objects.jsonl` 的 `translation_3`/`source_name` 回退）。研究区 2026-12-10 重建后不再有 `tables/` 与 `terrain/`（LXJ-547 已记录）。

**更正（LXJ-660，2026-12-29 18:14）**：`MANIFEST LOST=138`（MX_LIGHT 17、MX_OBJ 121）是**回退修复前的第一次重建**（日志 09:45:00 UTC：`before 307 actors, after 169 actors`，`LOST 138`；同时 `MX_SMOKE_00/01 dz=-3746`、`nothing changed`）。修好回退后 09:50:14 UTC 的第二次重建已恢复：`before 169 actors, after 307 actors`、`nothing lost`、`NEW 138 actor(s): MX_LIGHT x17, MX_OBJ x121`、`MX_SMOKE dz=+3746`、`nothing changed`；`Saved/level_manifest_before.json` 169 / `after.json` 307 正是这两次快照。LXJ-660 又跑一次 `bash Tools/uepy.sh Tools/rebuild_in_editor.py` 复验：`Done. 307 actors`、`before 307 actors, after 307 actors`、`nothing lost / nothing added / nothing changed`、`REBUILD OK`。**整关卡重建现在可用（LOST=0）**；`Content/Maps/LingXuJie.umap` 已 `git checkout --` 保持 HEAD 的 307 actor 版本（498799 B、sha256 `ada465231894…c215e8c0`）。

### 测试（`Source/LingXuJie/Private/Tests/LXJMonsterAuthoritativeStatsTests.cpp`）

`IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterAuthoritativeStatsTest, "LingXuJie.Monsters.AuthoritativeStats", ...)`（102 行，`Source/LingXuJie/Private/Tests/LXJMonsterAuthoritativeStatsTests.cpp`）：

1. 未绑定基类 `ALXJMonster`（`MonsterId = 0`）：`ApplyAuthoritativeStats()` 后 `HasAuthoritativeStats() == false`，`GetMaxHealth() == 240`、`GetAttackDamageMin/Max() == 18/18`。
2. 未绑定时原型子类值：`ALXJSpiritBeast` 是 240/22/22，`ALXJEvilCultivator` 是 190/16/16。
3. `MonsterId = 12`（毒蜘蛛，`ALXJSpiritBeast`）：`HasAuthoritativeStats() == true`，`MaxHealth == 254`、`GetHealth() == 254`（`ResetHealth()` 生效）、攻击区间 52/62、`GetMonsterDisplayName() == "毒蜘蛛"`；256 次 `RollAttackDamage()` 全部落在 [52,62] 且两侧（<57 与 >57）都出现。
4. 未知 `MonsterId = 99999`（`ALXJSpiritBeast`）：`HasAuthoritativeStats() == false`，保持原型 240/22。
5. `MonsterId = 14`（投石捣蛋鬼，`ALXJEvilCultivator`）：`MaxHealth == 300`、`GetHealth() == 300`、攻击区间 54/65、显示名 `投石捣蛋鬼`。
6. 把 `Beast->MonsterId` 改回 0 再调 `ApplyAuthoritativeStats()`：`HasAuthoritativeStats() == false`，攻击区间恢复原型 22。

## 3. 验收（实测）

| 命令 | 期望输出 | 实测 |
| --- | --- | --- |
| `bash Tools/build_all.sh --skip-level` | `Result: Succeeded` | 通过（关编辑器后 UBT 构建，17:38:08） |
| `bash Tools/uepy.sh Tools/authoritative_tables.py` | `PASS: 75/75 tables`（本次无表结构改动） | 75/75 PASS（08:37:13 UTC） |
| `bash Tools/run_tests.sh` | `completed=163 failed=0`、`ALL TESTS PASSED`、`AuthoritativeStats` `Success` | completed=163 failed=0（17:39:35） |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s)`（hard 0 / new errors 0 / new warnings 0） | RESULT: 0 |
| `py Tools/audit_data.py` | `skill doc : matches FIXED_PAYLOAD_17` | matches |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | clean |
| `py Tools/harvest_skill.py --check` | `class register is up to date` | up to date |
| `py Tools/retro.py check` | `RESULT: OK` | OK |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | ready（交接后复核） |

### PIE 行为验证（临时编辑器世界 actor，不保存关卡）

当前关卡没有怪物 actor（`build_monsters()` 不可达），所以用临时 actor 验证 `BeginPlay` 的权威数值绑定：

```
bash Tools/uepy.sh Saved/AgentScratch/lxj659_temp_spawn.py     # 在编辑器世界临时放 6 个 L659_TMP_* actor（不保存）
# MCP StartPIE → 等 ~10 s → bash Tools/uepy.sh Saved/AgentScratch/lxj659_pie_check.py
# MCP StopPIE → bash Tools/uepy.sh Saved/AgentScratch/lxj659_temp_cleanup.py
```

实测日志（PIE `BeginPlay`）6 行：

- `Monster ... id=12 name=毒蜘蛛 bound=1 hp=254 atk=52..62`（×2，`SpiritBeast` 子类）
- `Monster ... id=9 name=捣蛋鬼 bound=1 hp=214 atk=49..59`（×2，`SpiritBeast_Village` 子类）
- `Monster ... id=14 name=投石捣蛋鬼 bound=1 hp=300 atk=54..65`（×2，`EvilCultivator`）

临时 actor 清理后 `L659_TMP: editor world temp actors now=0`，`Content/Maps/LingXuJie.umap` sha256 在 PIE 前后一致（未保存任何临时 actor；当时磁盘上的 umap 是 17:50:14 第二次重建写出的 307-actor 文件 `029052685150…af7c3196d`，事后已 `git checkout --` 还原为 HEAD 的 307-actor 版本 `ada465231894…c215e8c0`）。

## 4. 偏差、盲区与后续

- `ExpPoint`、`PhysicalDefense`、`AttribResist`、移动速度、索敌、技能字段仍未接玩法；需要先找到对应的原始公式/消费路径（`ExpPoint` 分布不支持 1:1 映射）。
- 6 个原型 spawn 的 `monster_id` 是按「等级/角色」挑选的示例映射（近战用 12/9、远程用 14），不是官方关卡刷怪表；`Tools/build_level.py` 的 `build_monsters()` 不可达，**改动它不会进当前关卡**。
- `Tools/build_fx.py`/`build_moxiang_map.py`/`place_objects.py` 的冻结台账回退已让整关卡重建恢复（LXJ-660 复验：307→307、nothing lost/added/changed、`REBUILD OK`）；先前记录的 `MANIFEST LOST=138` 是回退修复前第一次重建的中间态（详见 §2「更正」）。
- `roll` 使用 `FMath::FRandRange`（原型已有的 `LootStream` 用的 `FMath::Rand` 是另一套确定性流，未统一）；客户端实际随机分布/取整公式未反编译证明，只证明区间上下界。
- 未重烤 Shipping（LXJ-658 已重烤的 Shipping 包不含本次 C++ 改动）；如需打包验证按硬约束 0d 先跑 `py Tools/check_package_freshness.py`。
- 未改 HUD/UI/数值表/关卡；`Docs/tasks/LXJ-659-monster-authoritative-stats.md` 是本次卡，NEXT-SESSION 新节见交接。
