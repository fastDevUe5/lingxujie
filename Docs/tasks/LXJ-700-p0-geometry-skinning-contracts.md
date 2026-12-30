# 任务卡：LXJ-700（P0-04 几何/蒙皮/零权重/plane 排除契约）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：`a4797a59`
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

把 A02（physique 蒙皮/零权重）、A03（plane 分支排除）、C04（raw mesh-local bbox 仅诊断、camera 运行时 blocked）落成机器可读契约：`Docs/recon/geometry-skinning-contracts.json`、`Docs/recon/geometry-skinning-contracts.schema.json`、只读审计 `Tools/audit_geometry_skinning_contracts.py`。必须包含 BLK-002 报告字段与“零权重不归一化、不 clamp、不跳过”的精确边界；A03 保持零样本排除且不伪造样本；C04 原始 mesh-local bbox 只用于诊断，不写运行时相机/身高/比例真值。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-04、A02/A03/C04 行）
- `Docs/recon/a02.json`、`Docs/recon/a03.json`、`Docs/recon/c-c04.json`（只读证据）
- `Docs/recon/material-texture-contracts.json`、`Docs/recon/consumer-contracts.json`（已冻结边界与 schema 风格）
- `Docs/tasks/LXJ-699-p0-material-texture-contracts.md`、`Docs/reports/LXJ-699-p0-material-texture-contracts.md`（前一卡）

## 允许修改

- `Docs/recon/geometry-skinning-contracts.json`（新建）
- `Docs/recon/geometry-skinning-contracts.schema.json`（新建）
- `Tools/audit_geometry_skinning_contracts.py`（新建）
- `Docs/tasks/LXJ-700-p0-geometry-skinning-contracts.md`
- `Docs/reports/LXJ-700-p0-geometry-skinning-contracts.md`（新建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等工程验证资产。
- 不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不改研究区固定源/原始字节，不改 `a02.json`/`a03.json`/`c-c04.json` 或已完成的 C01/C02/C04 合同。
- 不把 A02 写成已观察运行时输出或 UE 导入结果，不增加/假装归一化、clamp、容差、零权重跳过，不替换 BLK-002 的原始 `0.0/0.0` 权重与 raw sums。
- 不伪造 plane 语料样本；不把 `(flag&0xF)==3` 的字段语义或 flag 低 4 位含义升为已证；不把 A03 plane 分支纳入切片或游戏交付。
- 不把 C04 raw mesh-local bbox 当成 actor/skeletal/world 高度、运行时相机或 FOV/投影/比例真值；不把 8 个 client-wide camera 候选/对象归给被选模型；C04 保持 `partial` 与 `runtime blocked`。
- 不扩大任务；同一问题两轮无新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 逐份读 `a02.json`、`a03.json`、`c-c04.json`，只提取带原文出处的静态结论；A02 保留 strip/record/权重的原始路径、零权重产物与 BLK-002 身份/几何/权重/结果字段；A03 保留 plane 触发条件、分支结构、零语料样本及“不伪造样本”；C04 保留两份模型的 identity/sha256/bbox/extents/网格数与 camera 候选隔离。
2. 写 `geometry-skinning-contracts.schema.json` 与 `geometry-skinning-contracts.json`：每项含 `gap`、`claim_level: static_only`（C04 为 `diagnostic_only`）、`runtime_binding_executed: false`、证据路径与 sha256、原始规则/派生字段/边界/holdout；A02 显式写 `normalization_applied:false`、`clamp_applied:false`、`zero_weight_vertices_skipped:false`、`sum_tolerance_applied:false`；A03 显式写 `corpus_plane_samples:0`、`sample_policy:excluded_no_fabrication` 与结构性描述；C04 显式写 `raw_mesh_local_only:true`、`camera_runtime_proven:false`。JSON 用封闭字段。
3. 写只读审计 `Tools/audit_geometry_skinning_contracts.py`：校验 schema 形状、证据存在且 sha256 一致、关键规则与 holdout 状态、BLK-002 字段、A03 零样本排除、C04 与原始数值及 camera 隔离；对副本执行至少 6 个负例（A02 提升运行输出/UE 导入、A02 改成归一化或跳过零权重、A03 伪造 plane 样本或把 flags 语义提为已证、C04 把 raw bbox 提升为运行时相机/身高、删除/篡改 BLK-002 字段、未闭合 holdout 改写成 verified），要求全部拒绝。
4. 跑下面验收与门禁，写报告（含证据等级、覆盖与盲区），交接后立即继续 P0-05（LXJ-701）；只有阶段验收通过或真正 blocked 才停。

## 验收命令与期望

```bash
py Tools/audit_geometry_skinning_contracts.py --gap A02
# GEOMETRY_SKINNING_CONTRACT: PASS A02 (static_only; zero_weights_not_normalized_clamped_or_skipped recorded; BLK-002 fields kept)
py Tools/audit_geometry_skinning_contracts.py --gap A03
# GEOMETRY_SKINNING_CONTRACT: PASS A03 (static_only; zero_plane_samples_excluded; plane_structure_recorded_no_sample)
py Tools/audit_geometry_skinning_contracts.py --gap C04
# GEOMETRY_SKINNING_CONTRACT: PASS C04 (diagnostic_only; raw_local_bbox_recorded; runtime_camera_height_scale_blocked)
py Tools/audit_geometry_skinning_contracts.py --all
# GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/audit_material_texture_contracts.py --all
# MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
```

## 覆盖范围与盲区

- 覆盖：合同与只读证据 JSON 的机器一致性、A02 零权重处置边界、BLK-002 字段、A03 零样本排除、C04 raw bbox 数值与 camera 隔离、禁止提升负例；属于本次工具实测。
- 盲区：不证明原客户端运行输出、UE 导入/蒙皮行为、文件格式之外未见分支；不闭合 plane flag 字段语义、任何 plane 样本结果；C04 不提供 actor/世界空间、身高、相机/FOV/投影/比例。未闭合项只能由后续 P0-08 或带新证据的独立任务关闭。
- 证据等级：`a02/a03/c-c04` 静态证据 + 本次只读校验；运行输出、UE 行为与 camera 运行时保持 holdout/blocked，不升为已证。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、`py Tools/audit_material_texture_contracts.py --all`（期望 PASS）、`py Tools/audit_original_client_plan.py`（期望 PASS）；本卡不改工具链，可另跑 `bash Tools/log_scan.sh` 期望 `RESULT: 0`。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已冻结 A02/A03/C04 封闭契约与 schema，只读审计 `--gap` 三份全 PASS，`--all` 拒绝 14 个错误提升/篡改负例。
- 已验证：`audit_recon_evidence` RESULT: OK；`audit_material_texture_contracts --all` PASS（8 负例拒绝）；`audit_original_client_plan` PASS；`preflight` ready；`git diff --check` 干净。
- 偏差/风险：仅 JSON Schema 子集；A03 零样本排除、C04 运行时相机/身高/比例保持 blocked，未执行原客户端。
- 完整证据：`Docs/reports/LXJ-700-p0-geometry-skinning-contracts.md`
