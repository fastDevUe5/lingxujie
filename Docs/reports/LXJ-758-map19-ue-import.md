# LXJ-758 报告：19 号图（玉门关）UE 几何导入 / 读回 / 验证关卡

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-758.md`；原资产修改：`否`（只读 `Saved/ReplicaMap/19/` 与 `Content/Replica/Map/19/` 读回；写工程 `Tools/`、`Saved/ReplicaMapImport/19/`、`Content/Replica/Map/19/`、`Content/Maps/L_ReplicaMap19.umap`）。

## 1. 做了什么

- 参数化 `Tools/replica_map_verify.py`（`MAP_CONFIGS["17"]` = 原 17 常量原样；新增 `MAP_CONFIGS["19"]` + `select_map(map_id)`；`--map <id>` / 环境变量 `LXJ_REPLICA_MAP` 选择；默认 17）：
  - 19 契约：`ledger_sha256 3b7e04d4…`、`stm_buckets 28`、`terrain 1`、`assets 29`、`bucket_vertices 76278`、`bucket_triangles 58567`、`terrain_vertices 263169`、`terrain_triangles 524288`、`inputs 11`、`outputs 38`、`pilot_slots (0,1,2,8,9,12,14,17,25,26,27)`、`asset_root /Game/Replica/Map/19`、`level_path /Game/Maps/L_ReplicaMap19`、`expected_counts` = 19 解码计数、光照契约 = 3 脚手架（`DirectionalLight/SkyLight/SkyAtmosphere` 各 1；prop/fx/scatter/playerstart 全 0）。
  - `check_data_side()` 的 `expected_counts` 改为按图配置（`EXPECTED_COUNTS`）。
- 参数化 `Tools/replica_map_import.py`：模块级 `IMPORTS/IMPORT_FAILURES/PILOT/OVERRIDE` 改为 `_local(name)` 动态取 `V.LOCAL_ROOT`；`main()` 先 `V.select_map(_requested_map())`；`cli()` 跳过 `--map`；默认 17 行为不变。
- 新增 `Tools/replica_map19_verify.py`（编辑器包装；实施中补登进卡）：`bash Tools/uepy.sh Tools/replica_map19_verify.py` 按 `Saved/ReplicaMapImport/19/command.json` 的 `mode`（`verify` 默认 / `level`）调用 `replica_map_verify.select_map("19")` 对应模式，结束恢复 17。
- 流程（参照 LXJ-466）：纯 Python `--verify-inputs` → 运行中编辑器 pilot 12 条 → **停下问 owner 批准** → `py Tools/editor_restart.py --action close --owner-approved`（记录 "LXJ-758 map19 full import commandlet needs the GUI editor closed (owner approved 2026-12-31)"）→ 官方 `UnrealEditor-Cmd.exe -run=pythonscript`（`LXJ_REPLICA_MAP=19`）全量 import → 重跑幂等 → level → 重启编辑器 `EditorGuard -Action restart`（新 pid 19556）+ `SetupLayout.ps1` → 编辑器 verify 两次 + level reopen → 截图 → 恢复 `L_Character` 默认视角。

## 2. 结果

### 2.1 数据侧冻结（纯 Python）

```
py Tools/replica_map_verify.py --verify-inputs --map 19
INPUT_HASH_MISMATCH: 0 / OUTPUT_HASH_MISMATCH: 0
LEDGER_SHA256: 3b7e04d49d756866f3afb2f5cc4b947bd499398b478b39c3a41121e1f2ba8ce3
PLAN_ASSETS: 29 (STM_BUCKETS=28 TERRAIN=1)
PLAN_VERTICES: 339447 / PLAN_TRIANGLES: 582855
INPUTS: PASS
```
`py Tools/replica_map_import.py --verify-inputs --map 19` 输出相同；生成 `Saved/ReplicaMapImport/19/import_plan.json`（29 资产 = 28 桶 + terrain；槽名如 `n_tree_002_tif` / `default_tree02_TIF` / `gea_pill_002_TGA`）。

### 2.2 pilot（运行中编辑器，12 条 = 11 桶 + terrain；`Saved/scratch/lxj758_pilot19.py`）

```
PILOT_ASSETS: 12 (STM=11 TERRAIN=1)
PILOT OK: stm_material_000/001/002/008/009/012/014/017/025/026/027 + terrain
PILOT_STM: 11/11 passed (position/vertex/triangle/uv/winding/bounds/slots/color)
PILOT_TERRAIN: PASS
PILOT_CONTRACT: position=(x,z,y)*100; vertex_order=source; triangle_order=source; uv=source; slots=SanitizeName(material_name)
PILOT: 12/12 passed, 0 failed
PILOT: PASS
```
- 选中槽覆盖：0 与 27 两端、槽 1 最大（21,341 顶点 / 15,607 三角）、槽 12/14 最小（18 三角）、槽 17 最小顶点（34）、`.tif/.TIF/.tga/.TGA` 材质名、gate/stone/quest 类材质。
- 19 VCL 非全白（139 个不同 32-bit 值，17 为全 0xFFFFFFFF）→ `has_vertex_colors=True` 期望在 pilot/verify 中通过（COLOR_PRESENT_MISMATCH 0）。

### 2.3 全量 commandlet（owner 批准关编辑器后）

| 步骤 | 结果 |
| --- | --- |
| import 第 1 次 | `RUN_IMPORTED: 17 / SKIPPED_EXISTING: 12 / IMPORTED: 29/29 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS / IMPORT_SECONDS: 3.9` |
| import 第 2 次（幂等） | `RUN_IMPORTED: 0 / SKIPPED_EXISTING: 29 / IMPORTED: 29/29 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS` |
| level 第 1 次 | `LEVEL_NEW: True / LEVEL_MESH_ACTORS: 29 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_MESH_ACTORS: 0 / LEVEL_RERUN_CHANGED: N/A (first build) / LEVEL_MANIFEST_SHA256: 017aa317e55ce71e6474d3d93583b77c6a1dca1869cc7f2d844f8d7ae9ff3525 / LEVEL: PASS` |
| level 第 2 次（幂等） | `LEVEL_CLEARED_ACTORS: 32 / LEVEL_MESH_ACTORS: 29 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_MESH_ACTORS: 0 / LEVEL_RERUN_CHANGED: 0 / LEVEL_MANIFEST_SHA256: 017aa317… / LEVEL: PASS` |

- 产物：`Content/Replica/Map/19/` 29 个 `.uasset`（`stm_material_000..027` + `terrain`；无材质/贴图资产）；`Content/Maps/L_ReplicaMap19.umap`（56,954 B）；`Saved/ReplicaMapImport/19/` 台账（`import_plan.json / imports.jsonl 29 行 / import_failures.jsonl 空 / pilot.json / override.json / verify.json / level.json / command.json`）。

### 2.4 编辑器读回（重启后 pid 19556；`bash Tools/uepy.sh Tools/replica_map19_verify.py`，`command.json` mode=verify）

第 1 次：
```
ASSETS: STATICMESH=29
MISSING: 0   EXTRA: 0   MATERIAL_ASSETS_CREATED: 0
CLASS_MISMATCH: 0   TRIANGLE_MISMATCH: 0   VERTEX_MISMATCH: 0
BOUNDS_MISMATCH: 0   UV_MISMATCH: 0   WINDING_MISMATCH: 0   SLOT_MISMATCH: 0
COLOR_PRESENT_MISMATCH: 0   TERRAIN_UV_MISMATCH: 0   API_PROBLEM: 0
RERUN_CHANGED: N/A (first verify)   LEDGER_SHA256: 7b8b066be680b7ccdd9d75e1d8456fb9f46425a3f461d06564463d4e4eaa85a3
VERIFY_SECONDS: 15.9
MAP_IMPORT_VERIFY: PASS
```
第 2 次：同一组 0 计数 + `RERUN_CHANGED: 0`（同一 `LEDGER_SHA256 7b8b066b…`，15.1 s）+ `MAP_IMPORT_VERIFY: PASS`。`verify.json`：29 assets，counters 全 0，missing/extra 空，static_mesh_assets 29。

### 2.5 关卡读回（`command.json` mode=level）

```
LEVEL_ACTORS: 29   LEVEL_PROPS: 0   LEVEL_FX: 0   LEVEL_SCATTER: 0   LEVEL_SCAFFOLD_ACTORS: 3   LEVEL_MESH_MISMATCH: 0
LEVEL_PLAYERSTART: 0
LEVEL_EXTRA_ACTORS: 0   LEVEL_MANIFEST_SHA256: 017aa317e55ce71e6474d3d93583b77c6a1dca1869cc7f2d844f8d7ae9ff3525
RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes
LEVEL_REOPEN: PASS
```
`level.json`：29 mesh actors（label = 资产名，identity）+ `DirectionalLight 1 / SkyLight 1 / SkyAtmosphere 1`，sha 与 commandlet 构建一致。

### 2.6 截图与编辑器恢复

- `Saved/Screenshots/ReplicaMap19_geometry.png`（MCP `CaptureViewport`，captureTransform (26000,-62000,13000) pitch −14 yaw 82；画面为未绑定材质的灰色几何：地形 + 岩石/建筑/植被桶，验证关卡仅作几何读回证据）。
- 截后恢复 `/Game/Maps/L_Character` + `Tools/reset_view.py`；`Tools/Status.ps1`：`editor running pid 19556 / mcp listening / guard healthy / level /Game/Maps/L_Character / camera 8950,-6200,3900 yaw 0 pitch -2.0 / default view: yes / windows: none`。

### 2.7 17 回归（默认 `--map 17` 未变）

- `py Tools/replica_map_verify.py --verify-inputs`（默认 17）输出与改动前逐行一致：`INPUT_HASH_MISMATCH: 1 / OUTPUT_HASH_MISMATCH: 0`、`LEDGER_SHA256: 1b03013c…`、`PROBLEM: 1 input file hashes differ from the ledger`、`PLAN_ASSETS: 106 (STM_BUCKETS=105 TERRAIN=1)`、`INPUTS: FAIL`（既有 BLK-001 manifest 漂移）；`replica_map_import.py --verify-inputs` 同。
- `py Tools/audit_data.py`：`inputs 10/11 match / outputs 115/115 hashes match / ledger 1b03013c… / skill doc : matches FIXED_PAYLOAD_17`（既有 BLK-001，17 产物/关卡未动）。

## 3. 覆盖矩阵与计划

- `M1.MAP19.SCENE`：`extracted → readback_verified`（static_extract；verify `bash Tools/uepy.sh Tools/replica_map19_verify.py` → expect `MAP_IMPORT_VERIFY: PASS`）；notes 记：几何验证关卡 29 mesh + 3 脚手架、未做材质/贴图绑定、19.map 无灯/无区、GX_OBJECT 20 个 `.chr` 与 9 只怪未导入、无碰撞/PlayerStart/PIE、19 VCL 非全白。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0` / `STATUS: not_started=4 extracted=3 implemented=8 readback_verified=21 original_verified=0 blocked=2`。
- 计划 §1（新增 LXJ-758 条目）、§3 M1 当前、§7 第 11 条同步。

## 4. 怎么验证的

```bash
py Tools/replica_map_verify.py --verify-inputs --map 19
# -> INPUT_HASH_MISMATCH: 0 / OUTPUT_HASH_MISMATCH: 0
#    LEDGER_SHA256: 3b7e04d49d756866f3afb2f5cc4b947bd499398b478b39c3a41121e1f2ba8ce3
#    PLAN_ASSETS: 29 (STM_BUCKETS=28 TERRAIN=1) / PLAN_VERTICES: 339447 / PLAN_TRIANGLES: 582855 / INPUTS: PASS
py Tools/replica_map_import.py --verify-inputs --map 19   # 同上，末行 INPUTS: PASS
py Tools/replica_map_verify.py --verify-inputs            # 17 回归：与改前一致（INPUT_HASH_MISMATCH: 1 / INPUTS: FAIL，既有 BLK-001）
bash Tools/uepy.sh Saved/scratch/lxj758_pilot19.py        # PILOT: 12/12 passed, 0 failed / PILOT: PASS（运行中编辑器）
LXJ_REPLICA_MAP=19 UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/replica_map_import.py -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# command.json {"mode":"import","limit":60}: IMPORTED: 29/29 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS；重跑 RUN_IMPORTED: 0 / IMPORT: PASS
# command.json {"mode":"level"}: LEVEL_MESH_ACTORS: 29 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_MESH_ACTORS: 0 / LEVEL: PASS；重跑 LEVEL_RERUN_CHANGED: 0
bash Tools/uepy.sh Tools/replica_map19_verify.py          # mode=verify 两次：全部 MISMATCH 0、API_PROBLEM 0、RERUN_CHANGED 0（第 2 次）、MAP_IMPORT_VERIFY: PASS
# mode=level：LEVEL_ACTORS: 29 … RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS
py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0
#    STATUS: not_started=4 extracted=3 implemented=8 readback_verified=21 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py     # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                      # PREFLIGHT: ready
bash Tools/audit_tooling.sh                # RESULT: clean
bash Tools/log_scan.sh                     # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                     # 末行 skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在）
py Tools/retro.py check                    # RESULT: OK
```

## 5. 覆盖范围与盲区

- 覆盖：19 数据侧 11 输入 / 38 输出 / ledger 哈希冻结与 29 资产计划；pilot 12 条与全量 29 条经官方 Interchange 导入为 `StaticMesh`、无材质资产；UE 读回逐顶点位置、三角角序、UV、槽名（`SanitizeName`）、包围盒、顶点色 API（19 非全白 → `has_vertex_colors=True`）、地形零 UV/默认槽；重复导入幂等（`RUN_IMPORTED: 0`）；重复 verify 幂等（`RERUN_CHANGED: 0`）；`L_ReplicaMap19` 29 mesh + 3 脚手架 actor 与重开读回（manifest sha 一致）；17 默认契约不变（17 回归与改前逐行一致）。
- 盲区：不做材质/贴图绑定与视觉正确性（UV 只与 glTF 源比对；截图是未绑定材质的灰色几何）；不做 19 灯光/雾/云/后处理/PlayerStart/碰撞/可走性/PIE/玩法（19.map `GX_LIGHT 0`、无 `GX_ZONE` 段）；不导入 19 `GX_OBJECT` 20 个 `.chr`（`hwalo01.chr`/`19_water.chr`/`b_grass_01.chr`/`bandi.chr`）与 9 只怪；法线不逐值读回（`recompute_normals=False` 保留源法线）；顶点色只验通道是否存在不逐值对账（sRGB→linear 由官方工厂）；`Saved/ReplicaMapImport/19/command.json` 当前 `{"mode":"verify"}`。
- 过程事件：应 owner 批准关闭 GUI 编辑器一次（`py Tools/editor_restart.py --action close --owner-approved --reason "LXJ-758 map19 full import commandlet needs the GUI editor closed (owner approved 2026-12-31)"`），随后重启编辑器 pid 19556 并 `SetupLayout.ps1`；截图后已恢复 `L_Character` 默认视角。

## 6. 下一步（候选）

1. **map19_materials**：参照 LXJ-467/481/482/483 给 19 的 28 个材质桶（11 个 `.tif/.TIF` 槽）绑定 2026 基准贴图/材质（19 VCL 非全白、HFL 39 纹理槽为地形混合候选，需按原版证据）。
2. **map19_objects**：19 `GX_OBJECT` 20 个 `.chr`（`hwalo01.chr`×4、`19_water.chr`×3、`b_grass_01.chr`×1、`bandi.chr`×12）与「9 只怪」的转换/导入/摆放（参照 LXJ-470/471/472 与 Map 域 MOD/CHR 管线）。
3. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
4. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
5. **ui_atlas_2026_reextract_apply**：决定并执行 1.tif / 6.tif / 文本是否按 2026 重取。
6. **c03_tables_2026_downstream**：22 张 2026 表接入下游目录/玩法。
