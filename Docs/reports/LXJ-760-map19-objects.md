# LXJ-760 报告：19 号图 GX_OBJECT `.chr` 摆件转换 / 导入 / 摆放（replica_map19_objects）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-760.md`；原资产修改：`否`（只读研究区 `extracted/Map/{hwalo01,19_water,b_grass_01}.{chr,mod,anm}`、`bandi.chr`、`bandi-light02.{mod,anm}`、`19.map`、`19.hfl` 与 `Saved/ReplicaMap/19/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl`；写工程 `Tools/`、`Saved/ReplicaMapObjects/19/`、`Content/Replica/Map/19_Objects/`、`Content/Maps/L_ReplicaMap19.umap`）。

## 1. 做了什么

- 新增 `Tools/replica_map19_objects.py`（19 号图专用，17 工具不动；纯 Python `--verify-inputs/--convert/--verify` + 运行中编辑器 `command.json` 模式 `build-assets/build/verify/status/rollback`）。
- 数据侧：冻结 16 输入（4 chr + 4 mod + 4 anm + `19.map` + `19.hfl` + `map_objects.jsonl` + `assets.jsonl`）；`parse_chr` 解析 CHR（cp949 list 语法）→ `hwalo01.chr→hwalo01.mod/.anm`、`19_water.chr→19_water.mod/.anm`、`b_grass_01.chr→b_grass_01.mod/.anm`、`bandi.chr→bandi-light02.mod/.anm`；`parse_anm` 解码 ANM 结构（160-byte 头 + 152-byte block 头 + pos/rot/scale/UV/顶点键）只记录（`anim_research`）。
- MOD 解码用 `replica_model_gltf.parse_mod`（b_grass_01 / bandi 是 billboard 面片 `mesh_flag & 0xF0 == 0x30` 无 normals，`export_mod_gltf.parse` 读不了；parse_mod 重建 normals）；glTF 自建（`convert_position=(-x,y,z)×0.01`、法线 `(-nx,ny,nz)`、X 镜像后三角 `(a,c,b)`、TIF 面组 UV `1-v` / TGA raw（LXJ-583/584）、按 `dwMtlIndex` 对材质记录（LXJ-582）），**不套 NODE_TM、不 bake base**（顶点已是模型空间 bind 姿态：bandi ANM 帧 0 位置 == NODE_TM pivot；b_grass_01 7 片已围绕原点成丛；火盆底在 y=0）。对 hwalo01 / 19_water 与 `export_mod_gltf.build_gltf(bake_base=False)` 输出（去 generator）逐字节等价 → `EXPORTER_EQUIVALENCE: PASS`。
- 材质规则（客户端贴图身份 LXJ-482/483/486）：`.tif` 只取 `__tif` + masked（`n_grass_001.tif`、`n_grass_002.tif` → `M_Map19_Masked`）；`.tga` 走 `dds > tga` + base（`19_gate`、`19 water`→stem `19_water`、`ban` → `M_Map19_Base`）；17 摆件上 `bool(opacity)` 与 `diffuse .tif` 实测 0 差异，19 的 b_grass_01 opacity 为空但 diffuse 为 .tif → 用 TIF flag 规则。`skull_flame01.tga`（4×2 / 30 fps 火焰帧表，hwalo01.anm 16 帧 UV 键与 17 fire.anm 同序列）→ `M_Map19_Fire`（17 `M_Map17_Fire` 配方 Additive/Unlit/TwoSided、`sheet_uv` 4×2 30fps、emissive 1.6、底边 6% 淡出 + LXJ-530 的原 UV 子区重映射 `(uv−min)/span`，`uv_rect min (0.004037, 0.505456) / max (0.243977, 0.996561)` —— **实测修正**：MOD 火焰卡 UV 只覆盖图集一格，不重映射直接套 sheet_uv 采到空区几乎不可见）。
- 摆放（客户端 `GXObject.cpp:390`）：`location=(client x, −client z, z)`，`z=HFL(x,z)` 当 `flags & 0x4 (APPLY_HFIELD)`（5 行）否则表 y（15 行）；`yaw=(180−deg(angle))%360`（轴线全 (0,1,0)）；`scale=scale_3`（全 1）；`cast_shadow = not (flags & 0x2 EFFECT)`（12 关 / 8 开，`EnableAsEffect→DisableSendShadow`）；标签 `MX_OBJ_<chr stem>_<row:03d>`。
- 资产（10 个 ≤12，运行中编辑器官方 API）：4 `StaticMesh` `/Game/Replica/Map/19_Objects/Meshes/{hwalo01,19_water,b_grass_01,bandi}`（官方 `UAssetImportTask`+Interchange，`import_materials=False`、`recompute_normals=False`、Nanite/碰撞关）+ 5 MIC `/Game/Replica/Map/19_Objects/Materials/MI_{19_gate,19_water,ban,n_grass_001,n_grass_002}` + 1 `UMaterial` `.../M_Map19_Fire`；`UStaticMesh::SetMaterial` 绑槽（Interchange 按材质名去重：hwalo01 2 槽、19_water 1、b_grass_01 2、bandi 1 = 6 槽）。
- 关卡契约：`Tools/replica_map_verify.py` `MAP_CONFIGS["19"]["expected_level_prop_actors"] 0 → 20`。
- **「9 只怪」不做**：固定源无 19 图怪物刷点坐标（19.map GX_OBJECT 20 条全是 `.chr`；`MonsterInfoInMap.bin` 只有 MapId/名称/等级区间；旧 `monsters_estimated.csv` 只有估计数）——如实记录，不造点位。

## 2. 结果

### 2.1 数据侧（`--verify-inputs` → `INPUTS: PASS`）

16 个输入冻结哈希：`hwalo01.{chr,mod,anm}` `cc98094e… / 8f48eddf… / 7fecd53a…`、`19_water.{chr,mod,anm}` `cd8b6614… / b3957d4d… / 8af4640f…`、`b_grass_01.{chr,mod,anm}` `24e35ff4… / 6c60edba… / 56687e09…`、`bandi.chr` `773b231f…`、`bandi-light02.{mod,anm}` `f87062f9… / a969163a…`、`19.map` `f73ae2ba…`、`19.hfl` `ae440a0f…`、`map_objects.jsonl` `d1cb22d0…`、`assets.jsonl` `d5db9fa1…`。

```
INPUT_HASH_MISMATCH: 0
OBJECT_ROWS: 20 / PLACED: 20 / MODELS: 4
MATERIAL_RECORDS: 16 / TEXTURES: 6 (MIC=5 MATERIAL=1)
APPLY_HFIELD_ROWS: 5 / TABLE_Y_ROWS: 15
EFFECT_ROWS: 12 / SHADOW_OFF_ROWS: 12 / SHADOW_ON_ROWS: 8
ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)
YAW_180_ROWS: 11 / YAW_OTHER_ROWS: 9 / YAW_FORMULA_ROWS: 20
ANIMATED_MODELS: 4
INPUTS: PASS
```

- 4 模型：`hwalo01`（pf00 4v/2t 火焰卡 + okmunkwan_wharo01 60v/34t 火盆，6 材质记录：skull_flame01×1 + 19_gate×5）、`19_water`（36v/34t，1 记录）、`b_grass_01`（7 片×4v/2t，7 记录：n_grass_002×4 + n_grass_001×3，billboard）、`bandi`（bandi-light02：2 片×4v/2t，2 记录 ban×2，billboard）。
- 5 MIC：`MI_19_gate`/`MI_19_water`/`MI_ban`（父 `M_Map19_Base`）+ `MI_n_grass_001`/`MI_n_grass_002`（父 `M_Map19_Masked`）；1 材质 `M_Map19_Fire`（skull_flame01 → `skull_flame01__dds`）。
- ANM 记录（`anim_research`）：hwalo01 `pf00` UV 16 帧（8 唯一格 4×2，帧 8..15 重复 0..7）、火盆块无键；b_grass_01 7 块各 80 帧 UV（4 UV/帧）；19_water 1 块 100 帧 36 顶点；bandi-light02 2 块各 450 帧位置键（0..449 @30fps）。
- 表 y 异常（按客户端 flags 规则原样记录）：`b_grass_01` 表 y −498.83 vs HFL 1026.94（−1525.77 cm）；`19_water` y −301.05/200/1300 vs HFL −113/−113/415；bandi 行 1200/1300 等（详见 `objects_plan.json` `placement_research.table_y_rows_detail`）。

### 2.2 转换（`--convert` → `CONVERT: PASS`）

```
MODELS: 4 / GLTF_WRITTEN: 4 / GLTF_PRIMITIVES: 16 / GLTF_VERTICES: 376 / GLTF_TRIANGLES: 88
EXPORTER_EQUIVALENCE: PASS (19_water, hwalo01)
PLAN_SHA256: 86e7586b47bb5bdfa58dfb1ee2f360228b351ac364972565adef6fdcb8233dea
```

| 模型 | 图元 | 顶点（图元求和） | 三角 | glTF SHA-256 |
| --- | --- | --- | --- | --- |
| hwalo01 | 6 | 304 | 36 | `fe621903c3f2bfb560c0ab2f5b2f3c14724d38cffd96febdc902f486e2ccfc83` |
| 19_water | 1 | 36 | 34 | `a936773880d70ba873add8cfb2fee5526ce26626d4115a2354b0c6dc031255ba` |
| b_grass_01 | 7 | 28 | 14 | `e2811732208adff916142f6b1d9ab078721d7f9a158cafaeb0c72813f35298fd` |
| bandi | 2 | 8 | 4 | `e81b86e885d638fa3b2a7a00e6feec48ed41ebbde051e3c53f9be9918414ecae` |

`--verify` → `RERUN_CHANGED: 0 / PLAN_SHA256: 86e7586b… / GLTF_ON_DISK: 4/4 / OBJECTS_PLAN_VERIFY: PASS`（两次）。

### 2.3 资产（运行中编辑器 pid 6272；`{"mode":"build-assets"}`）

```
  FIX_FIRE_MATERIAL (uv_min_constant)
  FIRE_UV_RECT min=(0.004037, 0.505456) span=(0.239940, 0.491105)
MESHES_IMPORTED: 0 / MICS_CREATED: 0 / FIRE_MATERIAL_CREATED: 0 / SLOTS_CHANGED: 0
MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS
ASSETS_RERUN_CHANGED: 0   ASSETS_LEDGER_SHA256: 3a8b0accfc99129408dbc2c1ee2a372d884f7477e639b200c2eb3fa2206915ac
ASSETS_BUILD: PASS
```
（首跑 `MESHES_IMPORTED: 4 / MICS_CREATED: 5 / FIRE_MATERIAL_CREATED: 1 / SLOTS_CHANGED: 6 / ASSETS_BUILD: PASS`；火焰材质 UV 重映射补丁后一次 `FIX_FIRE_MATERIAL (uv_min_constant)` 重建 → 重跑 `RERUN_CHANGED: 0`。）

- 读回探针：hwalo01 2 槽（`skull_flame01_tga`→`M_Map19_Fire`、`19_gate_tga`→`MI_19_gate`）304v/36t、局部界 x ±67.99 y ±47.95 z 0..267.91；19_water 1 槽 36v/34t、±2000×±2000×(−13.43..9.32)；b_grass_01 2 槽 28v/14t、(−352.92..372.01, −211.86..253.41, −25.46..192.28)；bandi 1 槽 8v/4t、(−862.47..754.2, −360.95..47.25, 113.97..266.65)。

### 2.4 摆放与读回

- `{"mode":"build"}`：`OBJECTS_SPAWNED: 20 / PROP_ACTORS: 20 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 52 / OBJECTS_RERUN_CHANGED: 0 / OBJECTS_LEDGER_SHA256: ade483c60b59e43323c609c6d117d719c75da0daf8bbf4273f9b04cfbe39be2b / LEVEL_SAVED: True / OBJECTS_BUILD: PASS`（重跑 `OBJECTS_REMOVED: 20 / SPAWNED: 20 / RERUN_CHANGED: 0 / PASS`）。
- `{"mode":"verify"}` 第 2 次：`MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS / PROP_ACTORS: 20 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 52 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_LEDGER_SHA256: 9b0b606b6ef72021a2455a1b5a375ac5563f86c2390ee86f6e8dc7a2876d8e4e / OBJECTS_VERIFY: PASS`（plan 变更后第 1 次 `RERUN_CHANGED: 1` 属预期，第 2 次 0）。
- `replica_map19_verify.py` mode=level：`LEVEL_ACTORS: 29 / LEVEL_PROPS: 20 / LEVEL_FX: 0 / LEVEL_SCATTER: 0 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_PLAYERSTART: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: a9e668408f2b0ced75db7e9aed23dd93d554e669c013b6e8a1fe4b360b00a741 / RESTORED_LEVEL: /Game/Maps/L_Character CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS`。
- 回归：`replica_map19_verify.py` mode=verify → `MAP_IMPORT_VERIFY: PASS`（`RERUN_CHANGED: 0`、LEDGER `7b8b066b…`）；`replica_map19_materials.py` → `MATERIAL_BIND: PASS`（`MESHES: 28 / SLOTS_OK: 28/28 / ASSETS: expected=30 registry=30 / RERUN_CHANGED: 0`）。

### 2.5 截图与现场恢复

- `Saved/Screenshots/ReplicaMap19_objects.png`（CaptureViewport (34384,-22100,900) yaw 90 pitch −5：`hwalo01` 火盆 + 上方橙黄火焰，`M_Map19_Fire` 4×2@30fps 生效）。
- `Saved/Screenshots/ReplicaMap19_objects_close.png`（(35493,-24380,820) yaw 90 pitch −4：`hwalo01_000` 火盆 + 火焰，远处另一火盆有火苗）。
- `Saved/Screenshots/ReplicaMap19_objects_water.png`（(33674,-30800,800) yaw 90 pitch −12：盆地 `19_water` 水面 + 棕榈/岩石）。
- 截后恢复 `L_Character` + `Tools/reset_view.py`；`Tools/Status.ps1`：`editor running pid 6272 / level L_Character / camera 8950,-6200,3900 yaw 0 pitch -2.0 / default view: yes / windows: none`。

## 3. 覆盖矩阵与计划

- `M1.MAP19.SCENE` implementation/evidence/notes 追加 LXJ-760（20 `MX_OBJ_*` actor / 4 mesh / 5 MIC / `M_Map19_Fire`；`LEVEL_PROPS: 20`、关卡 52 actor；`MATERIAL_BIND`/`MAP_IMPORT_VERIFY` 回归；ANM 未复刻、9 只怪无刷点）。verify 命令保持 `bash Tools/uepy.sh Tools/replica_map19_verify.py` → `MAP_IMPORT_VERIFY: PASS`。`REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0`。
- 计划 §1（新增 LXJ-760 条目）、§3 M1 当前、§7 第 13 条同步；`SKILL-MAP-RECON.md` 加 19 摆件一节 + `audit_data.py` SKILL token `replica_map19_objects.py`。

## 4. 怎么验证的

```bash
py Tools/replica_map19_objects.py --verify-inputs   # INPUTS: PASS（20 行 / 4 模型 / 16 记录 / 6 贴图槽 / HFIELD 5 / EFFECT 12）
py Tools/replica_map19_objects.py --convert         # CONVERT: PASS / EXPORTER_EQUIVALENCE: PASS / PLAN_SHA256: 86e7586b…
py Tools/replica_map19_objects.py --verify          # RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
bash Tools/uepy.sh Tools/replica_map19_objects.py   # {"mode":"build-assets"}: ASSETS_BUILD: PASS（10 资产；重跑 RERUN_CHANGED 0）
bash Tools/uepy.sh Tools/replica_map19_objects.py   # {"mode":"build"}: OBJECTS_BUILD: PASS（20 actor / 52 total；重跑 RERUN_CHANGED 0）
bash Tools/uepy.sh Tools/replica_map19_objects.py   # {"mode":"verify"} 两次: OBJECTS_VERIFY: PASS（RERUN_CHANGED 0）
# Saved/ReplicaMapImport/19/command.json {"mode":"level"}
bash Tools/uepy.sh Tools/replica_map19_verify.py    # LEVEL_ACTORS 29 / LEVEL_PROPS 20 / SCAFFOLD 3 / LEVEL_REOPEN: PASS
bash Tools/uepy.sh Tools/replica_map19_verify.py    # {"mode":"verify"}: MAP_IMPORT_VERIFY: PASS
bash Tools/uepy.sh Tools/replica_map19_materials.py # MATERIAL_BIND: PASS
py Tools/replica_coverage.py --check                # REPLICA_COVERAGE: PASS units=38 … x=11
py Tools/audit_data.py                              # 末行 skill doc : matches FIXED_PAYLOAD_17
bash Tools/audit_tooling.sh                         # RESULT: clean
bash Tools/log_scan.sh                              # RESULT: 0 problem(s) worth reading
py Tools/retro.py check                             # RESULT: OK
py Tools/preflight.py                               # PREFLIGHT: ready
```

## 5. 覆盖范围与盲区

- 覆盖：16 输入哈希；CHR→MOD/ANM 引用解析；20 行摆放计划（APPLY_HFIELD/表 y、yaw 公式、scale、cast_shadow）；4 模型/16 材质记录/6 贴图槽；4 glTF 计数/哈希/确定性 + 与 17 导出器等价对照（hwalo01/19_water）；4 网格（槽/材质/顶点/三角/包围盒）+ 5 MIC（父/BaseTex）+ `M_Map19_Fire`（blend/unlit/two-sided/贴图引用/UV 常量）读回；20 actor 标签/位置/旋转/缩放/网格/阴影 + 关卡 52；build-assets/build/verify 幂等；19 几何/材质 verify 回归；截图与现场恢复。
- 盲区：**静态 bind 姿态**（ANM 动画未复刻：hwalo01 UV 翻页用 17 配方材质近似、b_grass_01 UV 摆动 80 帧 / 19_water 顶点波动 100 帧 / bandi 位置 450 帧未做）；billboard 面片（b_grass_01、bandi）在 UE 是固定朝向静态网格；EFFECT 自发光未逐类复刻（只复刻 `cast_shadow=False`）；`M_Map19_Fire` 的 sheet_uv 行序与 ANM UV 键逐帧先后略异（同 17 `M_Map17_Fire`）；NODE_TM 不套依据是模型空间 bind 姿态推理（ANM 帧 0 / bbox 复核），未客户端运行时验证；表 y 异常行（`b_grass_01` 地下 1525.77 cm、`19_water` −301/200/1300、bandi 1200/1300）按客户端 flags 规则原样摆、未运行时确认；bandi 34×29 cm 面片看不清；「9 只怪」固定源无刷点未做；无 19 灯/雾/后处理/碰撞/PlayerStart/PIE/玩法；无客户端同机位参考帧。

## 6. 下一步（候选）

1. **map19_object_anim**：4 个 CHR 的 ANM 动画复刻（hwalo01 火焰 UV 翻页按 ANM 帧序校正；b_grass_01 80 帧 UV 摆动；19_water 100 帧顶点波动；bandi 450 帧位置移动 — WPO/VAT 或骨骼路径，按官方机制先论证）。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
4. **ui_atlas_2026_reextract_apply**：决定并执行 1.tif / 6.tif / 文本是否按 2026 重取。
5. **c03_tables_2026_downstream**：22 张 2026 表接入下游目录/玩法。
