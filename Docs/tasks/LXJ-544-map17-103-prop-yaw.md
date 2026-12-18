# 任务卡：LXJ-544（map_rebuild · map17/103 MOD 摆件非零角 yaw 数据侧修正为 `180−deg(angle)`）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`d09bd48`（LXJ-543 完成，NEXT-SESSION §585）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 map17 与 map103 的 MOD 摆件摆放 yaw 由旧 `(deg(angle)+180)%360` 改为 L114 已证实的 `(180−deg(angle))%360`
（同一固定 Executive 行向量 `S*R*T` + MOD X 镜像 glTF + Interchange `(x,z,y)` 导入约定；L114 已在 97 上独立几何验证）。
改 `Tools/replica_map_objects.py` 与 `Tools/prepare_103_props.py` 的公式/契约字段并重新生成数据 plan
（`Saved/ReplicaMapObjects/17/objects_plan.json`、`Saved/CharMakeProps/plan.json`）；新增纯 Python 证据工具
`Tools/verify_prop_yaw_maps.py` 读固定 MOD 与落地 plan 复核：非零角行数、新 yaw 的客户端行向量 ↔ UE actor 变换误差、旧 yaw 误差对照。
**本卡是数据侧**：不改 UE 关卡/资产/actor（`L_ReplicaMap17`、`L_CharMake`、`L_CharSelect` 里旧 actor 仍是旧 yaw，重摆另卡）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 585 节（LXJ-543）。
- `Docs/CREATION-SCENE-RESEARCH.md` §34（LXJ-534 yaw 推导与 L114）、`Docs/MAP-OBJECTS-17.md` §3/§8、`Docs/SKILL-MAP-RECON.md` yaw 段与自检清单、
  `Docs/DATA-MAP.md:46`。
- `Tools/replica_map_objects.py`（`PROP_MIRROR_YAW_DEG`/`build_plan`/`mode_verify_inputs`/`rotation_contract`）、`Tools/prepare_103_props.py`
  （`MIRROR_COMPENSATION_DEG`/`build_plan`）、`Tools/export_mod_gltf.py::convert_position`（X 镜像 `(-x,y,z)`）、
  `Tools/build_creation_scene.py`（读 `row["rotation"]` 摆放 36 props）、`Tools/charmake_scene_check.py`/`select_scene_check.py`（对照 plan）。

## 允许修改

- `Tools/replica_map_objects.py`（yaw 公式与契约/统计字符串；z/contact/sink/shadow/scale/位置不动）。
- `Tools/prepare_103_props.py`（yaw 公式与 docstring/plan `rotation_rule` 字段；其它不动）。
- 新增 `Tools/verify_prop_yaw_maps.py`（纯 Python 只读证据工具）。
- 重新生成的非入库数据：`Saved/ReplicaMapObjects/17/{objects_plan.json,ledger.json,conversion.json,gltf/*}`、`Saved/CharMakeProps/{plan.json,ledger.json,gltf/*}`；
  `Saved/scratch/lxj544_*`。
- 文档：`Docs/MAP-OBJECTS-17.md`（§3/§8）、`Docs/SKILL-MAP-RECON.md`（同步 yaw 规则/验收串）、`Docs/DATA-MAP.md`（旧 yaw 说明）、
  `Docs/CREATION-SCENE-RESEARCH.md`（§44）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- **不改 UE 关卡/资产/actor**：不跑 `build_creation_scene.py`/`replica_map_objects.py`（编辑器中）/`StartPIE`，不重摆 `L_CharMake`/`L_CharSelect`/`L_ReplicaMap17`；
  不跑 `charmake_scene_check.py`/`select_scene_check.py` 冒充回归（新 plan 与旧 actor 必然不一致，重摆后另卡验）；
- 不改 exporter 方向约定（LXJ-479 的 Z 取反试过已回退）；不改 z/contact_offset/sink/flags/shadow/scale/位置/模型/材质/灯光；
  不改 94/96/97 数据；不写研究区；不关/不重启编辑器；不改 `Assets/Map/log_allowlist.json`；不跑 commandlet/RunGame。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（不改动编辑器）。
2. 改 `Tools/replica_map_objects.py`：`actor_yaw = (PROP_MIRROR_YAW_DEG - client_yaw) % 360.0`（注：L114 行向量公式）；`rotation_rule` 改为
   `actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)`；`mirror_compensation_deg/rows` 改为 `yaw_formula`/`yaw_formula_rows`；
   `mode_verify_inputs` 打印 `ROTATION_RULE: ...` 与 `YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121`。
3. 改 `Tools/prepare_103_props.py`：同一公式 `actor_yaw = (PROP_YAW_BASE_DEG - client_yaw) % 360.0`；docstring/plan `rotation_rule`/`yaw_formula` 同步。
4. 写并运行 `Tools/verify_prop_yaw_maps.py`：读固定研究区 MOD（map17 `basic_grass_02.mod` line 30/31；103 `20_horse_01.mod`、`login_flower03.mod`
   非零行）+ 落地 plan，核对新公式/受影响行数（map17 2/121、103 27/36）/零角行（119/9 仍 180）/新 yaw 客户端行向量 ↔ UE actor 变换最大误差
   （≤0.05 cm，plan 4 位小数取整误差内）与旧 yaw 误差对照（>1 cm）。
5. 重新生成：`py Tools/replica_map_objects.py --verify-inputs` → `--convert` → `--verify`；`py Tools/prepare_103_props.py` → `--verify`。
   记录新 plan sha 与新 yaw 抽样（map17 grass line30/31：232.1392/236.7228 → 127.8608/123.2772；103 horse_01：358.7628 → 1.2372；
   flower03 θ=-1.56：90.6186 → 269.3814）。
6. 更新文档与 skill doc；`py Tools/audit_data.py` 末行 `skill doc : matches FIXED_PAYLOAD_17`；门禁（log_scan `RESULT: 0`、preflight ready、
   audit_tooling clean、harvest up to date、retro OK）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/verify_prop_yaw_maps.py
# 期望：PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060 old_max_error_cm=575.910 zero_angle_rows_180=119+9 samples=792
py Tools/replica_map_objects.py --verify-inputs
# 期望：ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)
# 期望：YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121
# 期望：INPUTS: PASS
py Tools/replica_map_objects.py --convert
# 期望：PLAN_SHA256: 885f3a9305c217c8de057ea5ce3360ed7652ccea6b1571f86e0df9f0ee0aad94 / CONVERT: PASS
py Tools/replica_map_objects.py --verify
# 期望：RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
py Tools/prepare_103_props.py
# 期望：PROPS_PLAN: WROTE plan_sha256=fb909ac2a60d32479ca65fa8b6dd9baaaad903fbb9ff14b538a43563ee323ff1 gltfs=8
py Tools/prepare_103_props.py --verify
# 期望：PROPS_PLAN: PASS models=8 materials=7 placements=36
py Tools/audit_data.py
# 期望：skill doc       : matches FIXED_PAYLOAD_17
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：两工具 yaw 公式/契约字段更新与重新生成的 plan；固定 MOD + plan 的行向量 ↔ UE actor 顶点变换误差（新公式 ≤0.05 cm、旧公式 >1 cm）；
  受影响行数（map17 2/121、103 27/36）与零角行不变（180）；`--verify-inputs`/`--convert`/`--verify`、`prepare_103_props --verify`；skill/doc 同步与门禁。
- 盲区：**未改 UE**——`L_ReplicaMap17`（2 行草）、`L_CharMake`/`L_CharSelect`（27 行道具）当前关卡 actor 仍是旧 yaw，需后续重摆卡按新 plan 重建后
  `replica_map_objects verify` / `charmake_scene_check` / `select_scene_check` 才能回归（本卡不声称 UE 已一致）；未看新 yaw 的 PIE 画面/视觉对照；
  未读固定客户端 17/103 具体对象的“应朝向”外部参照（用 L114 同一证明 + 固定源码矩阵 + 导出/导入约定）；其余地图/导出器未动。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj544/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 数据侧完成（未改 UE 关卡/资产/actor）：`Tools/replica_map_objects.py`（map17 121 行中 2 行 `Basic_Grass_02` line30/31 232.1392/236.7228→127.8608/123.2772，119 行 angle=0 仍 180）、`Tools/prepare_103_props.py`（103 36 行中 27 行非零角变化，如 20_horse_01 358.7628→1.2372、login_flower03 θ=-1.56 90.6186→269.3814，9 行零角仍 180）；`Tools/export_mod_gltf.py` 仅更新过时注释。
- 新增 `Tools/verify_prop_yaw_maps.py` → `PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060 old_max_error_cm=575.910 zero_angle_rows_180=119+9 samples=792`；`--verify-inputs` → `ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)`、`YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121`、`INPUTS: PASS`；`--convert` `PLAN_SHA256: 885f3a93…` / `CONVERT: PASS`；`--verify` `RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS`；`prepare_103_props.py --verify` `PROPS_PLAN: PASS models=8 materials=7 placements=36`。
- 文档同步 MAP-OBJECTS-17 §3/§8/§10、SKILL-MAP-RECON、DATA-MAP、CREATION-SCENE-RESEARCH §44、CREATION-PLAN；门禁 `log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest up to date`、`retro OK`（L124）。
- 偏差：① 改动包含 `Tools/export_mod_gltf.py` 的过时注释同步（非卡列文件、无代码/行为变化）；② 未运行 UE `replica_map_objects verify`/`charmake_scene_check`/`select_scene_check`——新 plan 与旧关卡 actor 不一致是预期，重摆另卡。
- 盲区：`L_ReplicaMap17`（2 行草）、`L_CharMake`/`L_CharSelect`（27 行道具）actor 仍旧 yaw 未重摆；未做新 yaw PIE/视觉对照；固定客户端外部朝向参照未另找（复用 L114 证明）。证据：`Docs/NEXT-SESSION.md` §586。
