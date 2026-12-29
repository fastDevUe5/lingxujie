# 任务卡：LXJ-657（data_tables）MonsterList 对齐数值列进 DT_Monster

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`
> scope：`data_tables`；基线提交：`8ccb031a`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号。

## 唯一目标

把 CN2025 `client/Resource/MonsterList.bin` 中与解包参考读取器 `CGameResourceManager::LoadMonsterList`
（`Saved/scratch/original_render_audit/GameResourceManager.cpp:1372-1575`）列序对齐的源列冻结进
`Assets/Data/Monster.csv` / `/Game/Data/DT_Monster` / `FLXJMonsterRow` / `FLXJMonsterDef`：原 9 列不动，
追加 48 个对齐列（源列 0..47 与 60..77，证据级别 `reader_order`）；源列 48..59 与 78 继续
`uninterpreted`，不进 CSV；不接玩法、不改原型数值。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Tools/authoritative_tables.py` 常量 117-166、`load_monsters` 5704-5834、`render_monster_csv/schema` 14227-14269、manifest 19021-19036
- `Source/LingXuJie/LXJMonsterTable.h`、`LXJMonsters.h/.cpp`、`Private/Tests/LXJMonsterCatalogTests.cpp`
- `Saved/AgentScratch/lxj657_probe.txt`（列对齐证据）

## 允许修改

- `Tools/authoritative_tables.py`（Monster 常量/load/render/manifest note/import 校验）
- `Assets/Data/Monster.csv`、`Assets/Data/monster_schema.json`、`Assets/Data/authoritative_manifest.json`（由工具生成）
- `Source/LingXuJie/LXJMonsterTable.h`、`LXJMonsters.h/.cpp`、`Private/Tests/LXJMonsterCatalogTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-657-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡

## 禁止

- 不解释/不命名源列 48..59、78；不下玩法数值结论（证据仅 `reader_order`，CN2025 消费路径未证）
- 不改其它表、不改原型 gameplay 数值、不重烤 Shipping、不直接 taskkill；关编辑器前查
  `py Tools/editor_restart.py --status`（60 分钟限流 3 次）；新字段属类布局变化，关编辑器走 UBT。

## 执行步骤

1. 工具：加 `MONSTER_ALIGNED_FIELDS`（48 列：name/column/type/note）；`MONSTER_CSV_COLUMNS` 追加；
   `load_monsters` 追加原始 `parts` 并校验整/浮 token；`render_monster_csv` 输出新列；
   `render_monster_schema` 写 `fields`/`reader_alignment`/`candidate_columns`；manifest note 更新。
2. C++：`FLXJMonsterRow`、`FLXJMonsterDef`、`MakeMonsterDef` 增加 48 字段；测试锚点行逐字段断言。
3. 生成 CSV/schema/manifest → `--check` PASS；关编辑器 `build_all.sh --skip-level`；重启编辑器 + SetupLayout；
   `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入；`bash Tools/run_tests.sh` 全绿；`bash Tools/log_scan.sh` RESULT: 0。
4. 门禁：`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`、`py Tools/preflight.py`；
   写报告 + 文档 + NEXT-SESSION 新节，提交后 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS ... monster_rows=659 ...
bash Tools/run_tests.sh
# ... completed=... failed=0
bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：Monster.csv/DT_Monster 67 列与源列逐行一致；C++ 读层字段与测试锚点一致；门禁全绿。
- 盲区：`reader_order` 只证明与解包参考读取器字段顺序一致 + 数值形态吻合；CN2025 客户端消费路径
  未验证，玩法未接入；编辑器导入是否保留全部新字段由自动化测试覆盖。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不得用删测试或降阈值掩盖。

## 交接

- 工作提交后：`py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。

## 结果（≤5 行）

- 提交：工作提交（见 `git log -1`）；验收：`run_tests.sh` completed=162 failed=0、`log_scan.sh` RESULT: 0、`authoritative_tables.py --check` PASS、`preflight.py` ready；偏差与风险：58 列证据仅 `reader_order`（参考读取器顺序），不证明 CN2025 消费，不接玩法；源列 48..59、78 保持未解释。
- 完整证据：`Docs/NEXT-SESSION.md` 最新节 / `Docs/reports/LXJ-657-monster-aligned-columns.md`
