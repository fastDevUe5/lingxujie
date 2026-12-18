# 任务卡：LXJ-548（map_rebuild · `audit_scene.py` masked / NO_V_FLIP 两项改为 `L_ReplicaMap17` 口径）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`203fd56`（LXJ-547 完成，NEXT-SESSION §589）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

LXJ-547 盲区：`Tools/audit_scene.py` 的 `masked-needed-but-opaque buckets` 与 `NO_V_FLIP buckets on the verified texture`
两项仍按旧主图 `17_arch.json`（96 个 `MX_LZ_*` 标签）匹配，在 `L_ReplicaMap17`（桶标签 `stm_material_###` ×105 + terrain）
上 0 匹配 → 输出 0 为空转动。本卡在 `17_arch` 标签与关卡 actor 0 匹配时改用 `L_ReplicaMap17` 的冻结计划口径：
1. masked：读 `Saved/ReplicaMapMaterials/17/materials_plan.json` 的 `stm.rows`（固定客户端 LXJ-485/486 规则：源材质 `.tif/.TIF`
   且贴图解析成功 → `masked: true`，共 **13** 桶；`test4.TIF` 贴图缺失为 `master: flat`/`MI_unresolved` 不算 masked），逐桶检查槽 0
   根材质 `blend_mode == BLEND_MASKED`，并检查这些桶 actor 都在关卡里。
2. NO_V_FLIP：读 `Saved/ReplicaMapImport/17/import_plan.json` 的 stm `material_names` 识别 `jp_light00`/`n_grass_002` 两桶
   （`stm_material_043`/`stm_material_035`），检查槽 0 的 `BaseTex` 绑定到对应 `__tif` 资产
   （`/Game/Replica/Textures/Map/jp_light00__tif`、`n_grass_002__tif`）。
旧主图路径（17_arch 标签有匹配时）保持不变。在 `L_ReplicaMap17` 跑 `lxj547_audit_map17.py` 期望
`masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan)`、
`NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan)`、`RESULT: PASS`，自动恢复 `L_CharSelect`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 589 节（LXJ-547）。
- `Tools/audit_scene.py`、`Saved/ReplicaMapMaterials/17/materials_plan.json`（`stm.rows`：masked/master/material_asset/chosen）、
  `Saved/ReplicaMapImport/17/import_plan.json`（assets kind/name/material_names）、`Tools/replica_map_materials.py`（LXJ-485/486 规则）。

## 允许修改

- `Tools/audit_scene.py`（masked / NO_V_FLIP 两项的 `L_ReplicaMap17` 口径回退 + `_base_tex` 辅助 + 常量；旧 17_arch 路径保留；
  其它检查项/阈值不动）。
- `Saved/scratch/lxj548_*`、`Saved/Screenshots/LXJ548_*.png`。
- 文档：`Docs/SKILL-MAP-RECON.md`（audit_scene 自检项同步 13/2 实际检查数）、`Docs/DATA-MAP.md`（audit_scene 输出/读取来源同步）、
  本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- 不改 `L_ReplicaMap17`/`L_CharMake`/`L_CharSelect` 内容、不改资产/材质/贴图、不改 `replica_map_materials.py`/`replica_map_objects.py`/
  `replica_map_verify.py`/`place_objects.py`；不改 C++/UMG/面板；不改窗口；不关/不重启编辑器；不跑 `RunGame.ps1`/commandlet；
  不写研究区；不改 `Assets/Map/log_allowlist.json`；不启动 PIE。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（`L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none）。
2. 改 `Tools/audit_scene.py`：加 `MATERIALS_PLAN` 常量与 `_base_tex(material)`（优先 `MaterialEditingLibrary.get_material_instance_texture_parameter_value`，
   回退 `texture_parameter_values` 链）；masked 块在 17_arch 标签 0 匹配时读 `materials_plan.json` 的 `stm.rows` masked=true 的
   `mesh_asset` 末段（13 个 `stm_material_###`）逐桶查 `BLEND_MASKED` + 缺失桶；NO_V_FLIP 块在 0 匹配时从 `import_plan.json`
   找 stm `material_names` 基名 `jp_light00`/`n_grass_002` 的桶并核对 `BaseTex` 含 `/Game/Replica/Textures/Map/<stem>__tif`。
   输出行追加 `(masked_expected=N source=...)` / `(checked=N source=...)`。
3. 运行 `bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → 期望 `masked-needed-but-opaque buckets: 0 [] (masked_expected=13
   source=materials_plan)`、`NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan)`、`RESULT: PASS`、
   `RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes`（曾试 import_plan 规则得 14 桶，`stm_material_096`=test4.TIF
   未解析 flat → FAIL；改按 materials_plan 的 13 桶为正确口径，已记录）。
4. `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3
   pitch -6.4`；截图（SlateInspector `{"ref":"w1"}`）→ `Saved/Screenshots/LXJ548_after_audit.png`；`Tools/Status.ps1` 62 actors/camera/windows none；
   `py Tools/verify_prop_yaw_maps.py` 仍 PASS。
5. 文档同步 + 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py`
   `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py
# 期望：actors: 287 / props vs table: expected 121 actual 121 missing 0 extra 0 /
#       masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan) /
#       NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan) /
#       props below ground: 0 [] / RESULT: PASS / RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
powershell -ExecutionPolicy Bypass -File Tools/Status.ps1
# 期望：level /Game/Maps/L_CharSelect | actors 62；camera 2624, -1853, 156；windows none
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`L_ReplicaMap17` 上 masked 两项不再空转——13 个解析成功的 `.tif/.TIF` masked 桶根材质确实 `BLEND_MASKED`（含缺失桶检查），
  2 个 NO_V_FLIP 桶（`stm_material_043`=`jp_light00`、`stm_material_035`=`n_grass_002`）槽 0 `BaseTex` 确为对应 `__tif` 资产路径；
  其余 audit_scene 检查项（props 121、空槽、隐藏、被埋）与旧主图 17_arch 分支保留；关卡/相机恢复、截图与门禁。
- 盲区：`test4.TIF` 桶（`stm_material_096`，源贴图缺失 → `master: flat`/`MI_unresolved`）未纳入 masked 检查（按 materials_plan 的
  `masked=false` 处理，未单独断言其 flat 材质）；`materials_plan.json`/`import_plan.json` 是 Saved 本地派生账本（非入库，缺失会报相应
  failure/0 检查）；旧主图 17_arch 路径未在旧关卡重新实测；未做 PIE/打包。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj548/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：`Tools/audit_scene.py` 在 `17_arch` 标签 0 匹配时走 `L_ReplicaMap17` 口径——masked 读 `Saved/ReplicaMapMaterials/17/materials_plan.json` 的 `stm.rows` masked=true 的 **13** 个 `stm_material_*` 桶（`test4.TIF` 贴图缺失为 flat/`MI_unresolved`，不计；import_plan 规则会误算 14 桶使 `stm_material_096` FAIL，已改按 materials_plan），逐桶查槽 0 根材质 `BLEND_MASKED` + 缺失桶；NO_V_FLIP 读 `Saved/ReplicaMapImport/17/import_plan.json` 的 `jp_light00`/`n_grass_002` 两桶（`stm_material_043`/`035`），`BaseTex` 必须含 `/Game/Replica/Textures/Map/<stem>__tif`（`_base_tex()` 优先 `MaterialEditingLibrary`、回退属性链）；旧 17_arch 分支保留。
- 回归：`bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → `actors: 287`、`MX_LZ_ 0 | MX_OBJ_ 121`、`props vs table: expected 121 actual 121 missing 0 extra 0`、`WorldGrid/empty material slots: 0 []`、`hidden actors: 0 []`、`masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan)`、`NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan)`、`props below ground: 0 []`、`RESULT: PASS`、`RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes`。
- 收尾：`lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；Status 62 actors/camera 2624,-1853,156/windows none；截图 `Saved/Screenshots/LXJ548_after_audit.png`（970,978 B）；`verify_prop_yaw_maps.py` 仍 PASS；`log_scan RESULT 0`；门禁 `preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest up to date`、`retro OK`。
- 文档：SKILL-MAP-RECON 自检清单与 DATA-MAP §7/工具表同步（13 masked / 2 NO_V_FLIP 实际检查数、读取来源）；未改关卡/资产/其它工具/allowlist。
- 盲区：`test4.TIF` 桶（`stm_material_096`，源贴图缺失 → flat/`MI_unresolved`）未纳入 masked 断言；`materials_plan.json`/`import_plan.json` 为 Saved 本地派生账本（缺失会报 failure/0 检查）；旧主图 17_arch 路径未重测；未做 PIE/打包。证据：`Docs/NEXT-SESSION.md` §590。
