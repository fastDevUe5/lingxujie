# LXJ-700（P0-04）报告：几何/蒙皮/零权重/plane 排除契约

- 日期：2026-12-30
- 范围：`original_client_consumer_contracts`（只读静态契约）
- 结论：A02 / A03 / C04 已冻结为封闭机器契约；只读审计正例通过，14 个错误提升/篡改负例全部被拒绝。

## 交付

| 产物 | 内容 |
| --- | --- |
| `Docs/recon/geometry-skinning-contracts.json` | A02/A03/C04 契约；顶层 `schema_version=1`、`scope=original_client_consumer_contracts`、`phase=P0-04` |
| `Docs/recon/geometry-skinning-contracts.schema.json` | 封闭 schema 子集；枚举/常量/必填项/额外字段拒绝 |
| `Tools/audit_geometry_skinning_contracts.py` | 只读审计：schema、证据 sha256、BLK-002、零权重、A03 零样本、C04 数值与 camera 隔离、holdout、负例 |
| `Docs/tasks/LXJ-701-p0-animation-time-contracts.md` | 下一卡 P0-05 |

## 冻结的语义

### A02：physique 蒙皮/零权重

- `claim_level=static_only`、`source_status=verified`；权重是 `record+4` 原始 IEEE-754 float；strip entry 为 5 字节 `{u8 count; int32 recordPtr}`；record stride `0x2c`。
- 变换公式：`outPos = sum_k weight_k * (M[bone_k] * localPos_k)`；**不归一化、不 clamp、不做兄弟和校验、不跳过零权重、不设 sum 容差、无错误返回**。
- BLK-002（`costume_wing_15.mod` / `Character.pak#1074`，mesh `Costume_Wing_15`）：顶点 `[1313, 2582]`、`strip_count=2`、`bone_count=2`、bones `[22,15]`、weights `[0.0, 0.0]`、raw sum `0.0`、mesh flag `16/0x10`、不走 plane 分支；零权重循环仍执行，输出为模型空间 `(0.0,0.0,0.0)`，即静默塌缩到 model-space 原点。
- 0.001 仅是一个**与客户端无关且未改动**的容差记录，不是客户端规则。
- holdout：`A02-H1..H4`（未观察运行时/UE 读回、pivot 最终放置仅假设、GFunc/IAT/反序列化版本未闭合、范围仅限这两个顶点）。

### A03：plane 分支排除

- 触发：`(lowbyte(mesh+0x18c) & 0xF) == 3`；仅触发条件与存储偏移为静态已证，单独 flag 位/字段物理语义仍是 `hypothesis_only`。
- control struct 24 字节（`0x18`），构造 `FUN_63005cb0`，6 个 dword 清零，存于 `mesh+0x1bc`。
- payload：12 字节 header + `count * 100 (0x64)` 字节 records；serializer `FUN_630040d0` 同布局；无 count 上限/溢出/magic/version 校验。
- 加载后 `rec+0x5c` 清零是 deferred pointer，不是文件字段；header `+4/+8/+0x10` 与 record 字段物理语义均为 `hypothesis_only`。
- 语料 **0/5107** 个 MOD 命中 plane 分支；`corpus_plane_samples=0`、`sample_policy=excluded_no_fabrication`、`excluded_from_slice=true`；禁止伪造样张，不纳入当前切片。
- holdout：`A03-H1..H4`（真实样本/回环解析、字段语义、`record+0x5c` 子数组填充者、是否到达渲染）。

### C04：raw mesh-local bbox 仅诊断

- `claim_level=diagnostic_only`、`source_status=partial`；`raw_mesh_local_only=true`；`runtime_camera_proven/runtime_height_proven/runtime_scale_unit_proven=false`，`runtime_camera_height_scale_blocked=true`。
- `m_donew.mod`（`pak:Character.pak#675:m_donew.mod`）：bbox_min `[-18.829391479492188,-10.786542892456055,-28.845897674560547]`，bbox_max `[42.4109992980957,117.59681701660156,32.41679382324219]`，extents `[61.24039077758789,128.38335990905762,61.262691497802734]`，7 个含位置网格。
- `boss_01.mod`（`pak:monster.pak#3143:boss_01.mod`）：bbox_min `[-597.2667846679688,-116.36724090576172,-306.3645324707031]`，bbox_max `[320.6325988769531,1092.0377197265625,133.71958923339844]`，extents `[917.8993835449219,1208.4049606323242,440.08412170410156]`，16 个含位置网格。
- bbox 未应用 `NODE_TM`/蒙皮/骨骼动画，不是 actor/skeletal/world AABB、不是身高、不是已验证角色比例。
- camera 候选仅 `reference_structure_only`（client-wide 8 个相机对象/8 个目标对象，选中的两个模型各自 0 个）；不绑定活动相机、FOV、投影或 view offset。
- holdout：`C04-H1..H3` 全部 `blocked`（运行时相机/FOV/投影、运行时身高/比例/actor AABB、被选模型相机绑定）。

## 验收实测（2026-12-30）

```text
py Tools/audit_geometry_skinning_contracts.py --gap A02
GEOMETRY_SKINNING_CONTRACT: PASS A02 (static_only; zero_weights_not_normalized_clamped_or_skipped recorded; BLK-002 fields kept)
exit=0

py Tools/audit_geometry_skinning_contracts.py --gap A03
GEOMETRY_SKINNING_CONTRACT: PASS A03 (static_only; zero_plane_samples_excluded; plane_structure_recorded_no_sample)
exit=0

py Tools/audit_geometry_skinning_contracts.py --gap C04
GEOMETRY_SKINNING_CONTRACT: PASS C04 (diagnostic_only; raw_local_bbox_recorded; runtime_camera_height_scale_blocked)
exit=0

py Tools/audit_geometry_skinning_contracts.py --all
GEOMETRY_SKINNING_CONTRACT: SELF-TEST 14 false promotions rejected
GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
exit=0

py Tools/audit_material_texture_contracts.py --all
MATERIAL_TEXTURE_CONTRACT: SELF-TEST 8 false promotions rejected
MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
exit=0

py Tools/preflight.py
PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
exit=0
```

14 个负例（全部被 schema 或语义审计拒绝，退出码 `--all` 仅在全部拒绝时为 0）：
1. A02 提升 `runtime_output_observed`
2. A02 提升 `ue_import_behavior_proven`
3. A02 开启 `normalisation_applied`
4. A02 开启 `zero_weight_vertices_skipped`
5. A02 改写 BLK-002 权重为 `[0.5,0.5]`
6. A03 伪造 `corpus_plane_samples=1`
7. A03 提升 `flags_semantics_proven`
8. A03 伪造 `corpus.plane_branch_matches=1`
9. C04 提升 `runtime_camera_proven`
10. C04 提升 `runtime_height_proven`
11. C04 把 client-wide 相机归属到 `m_donew.mod`
12. C04 篡改 `m_donew.mod` raw bbox
13. 删除 BLK-002 的 `weights` 字段
14. 把 holdout 状态改写为 `verified`

## 覆盖范围与盲区

- 覆盖：契约 JSON 与 schema 的封闭形状、16 份 A/C 只读证据的其中 3 份冻结 sha256、A02 规则/BLK-002 字段、A03 零样本及排除、C04 两个模型的原始 bbox/extents/身份与 camera 候选隔离、禁止提升负例。
- 盲区：不执行原客户端、不观察运行时输出、不验证 UE 导入/蒙皮行为、不闭合 GFunc/IAT/反序列化版本；不发现 plane 样本或字段语义；不提供 C04 的 world/skeletal bbox、身高、比例、运行时相机/FOV/投影。对应 holdout 只能由后续独立卡带新证据关闭。
- 证据等级：`measured`（本次实跑审计、负例与门禁）；证据输入为既有静态分析 JSON（`verified`/`partial`，非运行观察）；不把静态证据提升为运行时事实。

## 偏差与风险

- 审计 schema 实现为 JSON Schema 子集（`$ref/type/const/enum/required/additionalProperties/items/min/max/minLength/pattern/minimum`），不是通用 JSON Schema 引擎；当前契约只使用该子集，未使用 `uniqueItems`/`oneOf`/`format`。
- 本卡没有修改研究区、固定源、UE Content/C++ 或方块工程验证资产；没有联网、运行原客户端或绕过反作弊。
- 下一卡 P0-05（LXJ-701）按计划继续：A04/A05 动画采样/`first`/上界契约与测试向量，随后移交 P0-06。
