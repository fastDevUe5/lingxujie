# LXJ-657 报告：MonsterList 对齐列（58 列）→ DT_Monster / FLXJMonsterRow 扩展

## 1. 目标与依据（evidence = reader_order）

- 目标：把 `client/Resource/MonsterList.bin`（659 行 × 79 列，version_base 20230131，AES 零密钥，严格 GBK）中**与反编译参考读取器 `CGameResourceManager::LoadMonsterList`（`Saved/scratch/original_render_audit/GameResourceManager.cpp:1372-1575`）读取顺序对齐**的列暴露到 `DT_Monster`，让官方客户端资产里的怪物数值/引用可读。
- 探针：`Saved/AgentScratch/lxj657_probe*.py`（列对齐扫描、读取器字段与源列对照）；结论：源列 **0..47 与 60..77** 的读取顺序与读取器字段一致，其中 LXJ-609 已命名的 8 列（0 MonsterId、1 DisplayName、6 ChxName、27 HitEffect、28 Die2Effect、29 DieEffect、44 Skill1、45 Skill2）保持不变；新增 **58 列**；源列 **48..59 与 78**（共 13 列）没有读取器字段，保持未解释。
- 证据边界：对齐只证明「顺序/类型与反编译读取器一致」（`reader_order`），**不证明 CN2025 客户端实际消费这些字段**；不接任何玩法/数值/生成。

## 2. 交付（CSV / schema / manifest）

- `Assets/Data/Monster.csv`：659 行 × **67 列**（LXJ-609 的 9 列 + 58 个对齐列，按源列序追加），行名 = 十进制 id，sha256 `b4d75ef8dc835d43…`（175920 B）。
- `Assets/Data/monster_schema.json`：`fields` = 66（原 8 个 + 58 个，evidence `reader_order`），新增 `reader_alignment`（reference/evidence/rule/note）；`not_interpreted` = 源列 48..59、78；sha256 `cbcfce6ae99ed8a0…`（21819 B）。
- `Assets/Data/authoritative_manifest.json`：`monsters` 段 note 更新为 67 列 / 58 对齐列；sha256 `63c3cb9a8e1c5a76…`（132774 B）。
- 工具：`Tools/authoritative_tables.py` 新增 `MONSTER_ALIGNED_FIELDS`（58 项：字段名/源列/类型/备注）、`MONSTER_ALIGNED_SOURCE_COLUMNS`、`MONSTER_ALIGNED_INT_COLUMNS`、`MONSTER_ALIGNED_FLOAT_COLUMNS`、`MONSTER_CSV_COLUMNS`、`MONSTER_INTERPRETED_COLUMNS`，`MONSTER_CANDIDATE_NOTES` 只留 48..59 与 78；`load_monsters` 追加 parts 并校验 int/float 字面量；`render_monster_csv` / `render_monster_schema` / manifest 同步。

### 新增 58 列（源列 → 字段 / 类型）

| 源列 | 字段 | 类型 | 源列 | 字段 | 类型 |
| --- | --- | --- | --- | --- | --- |
| 2 | EngName | FString | 38 | SearchPeriodicTime | int32 |
| 3 | Level | int32 | 39 | TargetSelect | int32 |
| 4 | MoveDramaNum | int32 | 40 | SearchRange | int32 |
| 5 | MotionId | int32 | 41 | SearchAngle | int32 |
| 7 | Scale | float | 42 | TargetChange | int32 |
| 8 | Gravity | int32 | 43 | AttackNum | int32 |
| 9 | Weight | float | 46 | AttackRate1 | int32 |
| 10 | MonsterRadius | int32 | 47 | AttackRate2 | int32 |
| 11 | Life | int32 | 60 | MaxDropItemNum | int32 |
| 12 | Shield | int32 | 61 | RunawayLifeRate | float |
| 13 | ExpPoint | int32 | 62 | RunawayRate | int32 |
| 14 | Tall | int32 | 63 | RunawayHelpRate | int32 |
| 15 | AttackPhysicalMin | int32 | 64 | RunawayDistance | int32 |
| 16 | AttackPhysicalMax | int32 | 65 | Talk1 | int32 |
| 17 | CriticalPercent | int32 | 66 | Talk2 | int32 |
| 18 | PhysicalDefense | int32 | 67 | Talk3 | int32 |
| 19 | AttribResistFire | float | 68 | HelpRequestCondition | int32 |
| 20 | AttribResistWater | float | 69 | HelpRequestDistance | int32 |
| 21 | AttribResistTree | float | 70 | HelpRequestTargetNum | int32 |
| 22 | AttribResistIron | float | 71 | RecallCondition | int32 |
| 23 | AttribResistEarth | float | 72 | RecallObjectID | int32 |
| 24 | WalkMove | int32 | 73 | RecallObjectNum | int32 |
| 25 | RunMove | int32 | 74 | InitHelpType | int32 |
| 26 | RunawayMove | int32 | 75 | Hearing | int32 |
| 30 | StandTime | int32 | 76 | HearingDistance | int32 |
| 31 | StandRate | int32 | 77 | ObjectKind | int32 |
| 32 | WalkRate | int32 | 33 | RunRate | int32 |
| 34 | DomainRange | int32 | 35 | PursuitForgiveTime | int32 |
| 36 | PursuitForgiveDistance | int32 | 37 | ForeAttack | int32 |

## 3. 官方资产与 C++

- `/Game/Data/DT_Monster`（官方 `UDataTable`，659 行，67 列），由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入，日志 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659`。
- `Source/LingXuJie/LXJMonsterTable.h`：`FLXJMonsterRow` 追加 58 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly)` 字段（int32 / float，注释写源列号 + reader_order），原 8 字段不动。
- `Source/LingXuJie/LXJMonsters.h/.cpp`：`FLXJMonsterDef` 追加同名 58 字段，`MakeMonsterDef` 逐字段拷贝（无行为改动）。
- 测试：`Source/LingXuJie/Private/Tests/LXJMonsterCatalogTests.cpp` 新增 `FLXJMonsterAlignedColumnsTest`（`LingXuJie.Monsters.AlignedColumns`）：`GetColumnTitles().Num()==67`、锚点行 1/500/836 的 58 个字段与 CSV/schema 逐格相等。

## 4. 验收（可复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# 期望：AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... monster_rows=659 ...
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded / build exit code: 0
py Tools/editor_restart.py --action close --reason "LXJ-657 build: FLXJMonsterRow/FLXJMonsterDef class layout changed (58 new fields)"
powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart
powershell -ExecutionPolicy Bypass -File Tools/SetupLayout.ps1
bash Tools/uepy.sh Tools/authoritative_tables.py
# 期望：日志 75 条 AUTHORITATIVE_TABLE_IMPORT: PASS（含 DT_Monster rows=659），0 PROBLEM
bash Tools/run_tests.sh
# 期望：completed=162 failed=0 / ALL TESTS PASSED（含 LingXuJie.Monsters.AlignedColumns）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

实测结果（2026-12-29）：`--check` PASS；build Succeeded 16:25:02；import 75 PASS（含 `DT_Monster rows=659`）；`run_tests.sh` completed=162 failed=0（16:38:25）；`log_scan.sh` RESULT: 0；audit_tooling clean、audit_data 115/115、harvest_skill up to date、retro OK、preflight ready。

## 5. 盲区

- 58 列语义只到 `reader_order` 级：读取器字段名/顺序来自反编译参考，**未验证 CN2025 客户端运行时实际读取**；float/int 类型按读取器 `GetFloat/GetDword/GetWord/GetBool` 映射。
- 源列 48..59、78 仍无字段名；`column_ledger` 保留全部 79 列台账。
- 没有任何玩法/数值/生成逻辑消费这些新字段；`ALXJMonster` 仍用原型 HP/攻击/经验/掉落。
