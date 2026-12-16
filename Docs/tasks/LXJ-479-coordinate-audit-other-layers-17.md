# 任务卡：LXJ-479（map_rebuild · 17 号图其它层坐标/朝向/接地一致性审计；MOD exporter Z 取反对齐试验回退）

> owner：`owner 2026-12-16 说“再看其它地方是否还有类似的问题需要处理”`；执行级别：`L2 核心`。
> 状态：`done`（2026-12-16 完成）
> scope：`map_rebuild`；工程基线：`5cee81f`（LXJ-478 工作提交）/ `20b0b1a`（交接指针）。
> 结论：**其它层没有同类 X/Z/180 问题**；唯一同类差异仍是 MOD exporter 的 **X 取反**（STM/terrain/scatter 都 Z 取反），
> 已由 actor yaw = client axis+angle + 180 补偿。**试过把 exporter 对齐成 Z 取反**（LXJ-479 试验）：数学上世界等价，
> 网格位置/UV 读回一致、10 个 mesh 都只有 1 个 LOD，但草的**渲染**可见改变（默认机位 rightgrass 均值 +6.1 红，328 像素级差异），
> 已**回退**到 X 取反，保留已验收观感。新增的 mesh 局部 bounds 守卫与 `reimport` 模式保留，防止以后 stale mesh/约定漂移。

## 唯一目标

回答“其它地方是否还有类似问题”，并把审计做成机器可查的证据；不改变 17 号图当前已验收的摆件朝向口径。

- **审计范围与结论**：
  1. **STM / terrain**：`glTF=(clientX, clientHeight, -clientZ)`（Z 取反），UE 导入 `(x,z,y)`；`MAP-REBUILD-17.md` /
     `MAP-IMPORT-17.md` 已验证；无 actor yaw 问题。
  2. **scatter**：4 个 `Map_17_*` 世界烘焙植被，`glTF=(clientX, clientY, -clientZ)`（Z 取反），actor rotation 恒等；
     `replica_map_scatter.py:570`、`MAP-SCATTER-17.md`；无 180 问题。
  3. **CHR / FX**：12 条 `titan_smoke.chr`/`fire.chr` 的 `rotation_4` 全部 `[0,1,0,0]`（axis+angle 恒等）；位置使用同一
     `(clientX, -clientZ, clientHeight)`；卡面在 UE 轴里直接构建；无 180/镜像问题。
  4. **灯光**：17 条 `GX_LIGHT` 位置，照明工具用同样的 `(x,-z,hfl+420)`；没有需要 yaw 的朝向场。
  5. **scatter 悬空核查**（LXJ-472 遗留）：`base_minus_hfl_cm > 100` 的 greenbush 12/12、redbush 9/9 全部落在
     `Saved/ReplicaMap/17/objects.jsonl` 的 STM 岩石 bbox 上（岩石顶高于灌木底）；不是悬空，是站在 Rock_* 上。
     trees 的残差为负（根部埋入），无悬空。
  6. **只剩下的同类差异**：MOD exporter X 取反 vs 其它层 Z 取反（已由 actor yaw+180 补偿，见 LXJ-478）。
- **为什么不再把 exporter 对齐 Z 取反**（实测，不是猜）：
  - 试验步骤：`export_mod_gltf.convert_position/normal` 改 Z 取反；`replica_map_objects` actor yaw 改回 client angle；
    10 个 mesh `replace_existing` 重导；build 121 actor；level/lighting/fx/scatter 回归全 PASS。
  - 网格读回：`PROP_READBACK baboo_01: pos_max 0.000057 cm, uv_max 0, uv_bad 0`、`basic_grass_02: pos_max 0.000011 cm, uv_bad 0`；
    10 个 mesh `get_num_lods()` 全为 1；局部 bounds 守卫 PASS。
  - **渲染结果改变**：同机位默认视图 rightgrass 均值 **+6.1 R / +1.1 G / +1.7 B**（before LXJ-478 vs Z-neg 试验），
    Z-neg 试验反复截图（多分钟等待/多次 capture）仍稳定；回退 X-neg 后 rightgrass 与已验收图一致（+0.2 R）。
    帧差不是单次 TAA 噪声（同状态连续截图 absmean ≈0.9）。结论：X vs Z 两套约定在 UE 里的**位置/UV 等价**，
    但渲染属性（怀疑 normals/winding/importer 属性处理；未最终定位）不同；在没有完整视觉基线前不改。
  - 处理：**回退 exporter 到 X 取反**，保留 X 取反 + actor yaw+180（LXJ-478）；计划/网格/关卡恢复；
    plan SHA 因 rotation_contract 增加试验说明变为 `8de32aca…`；build ledger 回到 `a95bd8b7…`；level manifest 回到 `9ad402f6…`。
- **保留的工具加固**（不改 plan 几何/旋转）：
  - `replica_map_objects.verify_assets` 新增 mesh **局部 bounds 守卫**：读取 `mesh.get_bounds()`，与 conversion.json 的
    bounds 按 UE `gltf(x,y,z)->UE(x,z,y)` 比较（容差 2 cm）；stale X/Z mesh 会直接报 `local bounds … (stale import / wrong handedness?)`。
  - `replica_map_objects.import_mesh(stem, force=False)` + 新命令模式 `reimport`：用 `replace_existing=True` 重导 10 个
    mesh 并重新绑材质槽；同一路径替换，121 个关卡 actor 引用保留；只供约定/导出改变时使用，常规 build-assets 仍不重导。
- **不做**：不改 exporter（试验已回退）；不重导最终 X-neg mesh；不改 z/cast_shadow/灯光/FX/scatter；不做 collision/PIE；
  不关/重启编辑器；不跑 RunGame。

## 允许修改

- `Tools/export_mod_gltf.py`（仅注释；最终代码仍 X 取反）。
- `Tools/replica_map_objects.py`（bounds 守卫、`mode_reimport`、`import_mesh force`；rotation 恢复 LXJ-478 口径与
  rotation_contract 试验说明）。
- `Docs/MAP-OBJECTS-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `WORKFLOW-CORE.md`、
  `Docs/tasks/LXJ-479-coordinate-audit-other-layers-17.md`。
- 本地不入 git：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/**`、`Saved/scratch/**`、关卡 umap（恢复 X-neg/yaw180）。

## 禁止

- 不在最终状态改 `export_mod_gltf` 的 X 取反符号；不把 Z-neg 试验写成“已修复/已采用”。
- 不把“位置/UV 一致”说成“渲染等价”；不把未定位的 normals/winding 原因写成已知根因。
- 不改研究区只读文件；不重导 STM/terrain/scatter/FX；不改窗口/相机默认值；不关/重启编辑器。

## 执行步骤

1. 审计：STM/terrain/scatter 约定（源码+docs）；FX/灯光旋转；bush 支撑（`Snow/scratch/audit_other_layers.py`）。
2. 试验：Z-neg exporter + yaw=client；reimport 10 mesh；build/verify/level/lighting/fx/scatter；同机位截图对比；
   发现草渲染改变，记录测量。
3. 回退：X-neg exporter + actor yaw=client+180；`--convert`；`mode reimport`；build/verify 两次；level/lighting/fx/scatter；
   截图恢复；plan/build/level SHA 记录。
4. 工具加固：bounds 守卫 + reimport；保持 X-neg；`--verify` PASS。
5. 文档/lesson；截图默认/门楼/街道/空中/line125；reset_view；门禁；交接节 521。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# INPUTS: PASS / ROTATION_RULE: client axis+angle + 180 (MOD X mirror vs STM/scatter Z negation) / YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / MIRROR_COMPENSATION_ROWS: 121
py Tools\replica_map_objects.py --convert
# PLAN_SHA256: 8de32acafd7ba53a3f5d57ce5f50fc79c6d06f2853b33d9f892043b696349379 / CONVERT: PASS
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
# uepy build 两次：第二次 OBJECTS_BUILD: PASS（ledger a95bd8b7…）；verify 两次：OBJECTS_VERIFY: PASS
#   （ledger 09b0e81e…；含 local bounds 守卫）
# replica_map_verify.py --level：LEVEL_MANIFEST_SHA256: 9ad402f6… / LEVEL_REOPEN: PASS
# lighting/fx/scatter verify PASS
py Saved\scratch\audit_other_layers.py
# OTHER_LAYERS_AUDIT: PASS / chr_fx_identity=12 / lights=17 / greenbush_elevated=12 supported=12 / redbush_elevated=9 supported=9
py Tools\audit_data.py        # skill doc : matches FIXED_PAYLOAD_17
py Tools\harvest_skill.py --check   # up to date
py Tools\preflight.py         # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：6 项审计（STM/terrain/scatter/FX/灯光/植被接地）；MOD exporter Z-neg 试验的位置/UV 读回、无 LOD、渲染差异测量；
  回退后的 plan/build/verify/level/lighting/fx/scatter；bounds 守卫与 reimport；文档/lesson。
- 盲区：Z-neg 试验中草渲染改变的具体属性原因（normals/winding/importer/材质 attribute）未最终定位；没有原客户端同机位像素对照；
  bush 支撑检查用 STM bbox 近似，不等于逐像素视觉；角色管线/其它 71 张图不在本卡；MOD exporter 约定差异仍靠 actor yaw 补。
- 角色/其它图若也有 X/Z 约定，需各自审计；本卡只覆盖 17 号图当前 286 actor。

## 止损

同类问题连续两轮没有新证据就停，写卡点报告（做了什么/证据/怀疑 A/B/C）；不靠观感或改阈值掩盖。

## 交接

- 完成后写 NEXT-SESSION 第 521 节，`py Tools/handoff.py --spec Saved/scratch/handoff.json`；门禁 log_scan/audit_tooling/preflight/harvest。

## 结果（≤5 行）

- 审计：STM/terrain/scatter 均 Z 取反；CHR/FX 12 条 rotation 恒等、灯光 17 条无朝向；21 个高于 HFL 的灌木全部落在 STM 岩石上。
- 唯一同类差异是 MOD exporter X 取反，已由 actor yaw+180 补偿；**Z 取反对齐试验**位置/UV 一致、无 LOD，但草渲染可见改变
  （rightgrass +6.1 R），已回退；最终仍 X 取反 + yaw+180。
- 保留：mesh 局部 bounds 守卫、`reimport` 模式；最终 plan SHA `8de32aca…`、build ledger `a95bd8b7…`、verify ledger `09b0e81e…`、
  level manifest `9ad402f6…`，level/lighting/fx/scatter PASS；`audit_other_layers.py` → `OTHER_LAYERS_AUDIT: PASS`；
  `rotation_convention_proof.py` → PASS（48,594 顶点，max error 1.1e-13 cm）。
