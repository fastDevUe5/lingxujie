# 17 号图 UE 导入 / 读回 / 几何验证关卡（LXJ-466）

> 工具：`Tools/replica_map_import.py`、`Tools/replica_map_verify.py`（数据侧 `Tools/replica_map_convert.py` 本卡做了单位/轴向修正）。
> 卡：`Docs/tasks/LXJ-466-map-ue-import.md`。数据侧报告：`Docs/MAP-REBUILD-17.md`。
> 研究区基线：`607c9f4`；UE 5.8.4；日期：2026-12-15。
> **LXJ-480 更新（2026-12-16）**：`L_ReplicaMap17` 最终 **287 actor** = 106 mesh + 23 lighting + 121 props + 32 FX +
> 4 scatter + 1 `MX_PLAYERSTART`；106 STM + terrain 已用 `CTF_USE_COMPLEX_AS_SIMPLE` 做 walkable 碰撞；
> 见 [`MAP-COLLISION-17.md`](MAP-COLLISION-17.md)。本文 §“未做碰撞/PlayerStart”是 LXJ-466/468 当时状态。
> **LXJ-481 历史更新（2026-12-16，已由 LXJ-483 取代）**：槽 35 `n_grass_002` / 43 `jp_light00` 的 UV V 翻回旧已验收 `1-v`；
> converter ledger `4ebf4a63…`；reimport 只重导这 2 个桶（`REIMPORT_PENDING_BEFORE: 2`，`REIMPORT_VERIFY: PASS`），
> 材质绑定 `MATERIAL_BIND: PASS`；import verify ledger `10e9290a…`；最终 level manifest 仍 `f9267756…`、287 actor。
> **LXJ-483 更新（2026-12-16，取代 LXJ-481 的 2 槽结论）**：固定客户端 TIF loader 对所有 `.tif` 翻行；STM 全部
> 14 个 TIF 槽（13 resolved；`test4` 96 unresolved）+ 材质 35/69 改绑 TIF；converter ledger `1b03013c…`；
> reimport 12 个变化桶（`REIMPORT_RUN: 12 / PASS`）；材质只修 2 个 MIC（grass/store BaseTex），
> `MATERIAL_BIND: PASS`；第二次 import verify `UV_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS`，
> import verify ledger `d50548bd…`；level manifest 仍 `f9267756…` / 287 actor；详见
> [`MAP-TEXTURE-V-TRUTH-17.md`](MAP-TEXTURE-V-TRUTH-17.md)。

## 1. 结论（measured）

- 数据侧修正后冻结（LXJ-468 反写 STM 三角绕序后）：`ledger.json` SHA-256 `0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081`；
  11/11 输入哈希、115/115 输出哈希匹配；计数与 LXJ-465 完全相同（STM 1,563 对象 / 89,013 顶点 / 64,743 面 /
  105 材质槽；HFL 513×513；terrain 524,288 三角）。
- **UE 导入**：`/Game/Replica/Map/17/` 共 **106 个 `UStaticMesh`** = 105 个 `stm_material_###` + `terrain`；
  `import_materials=False`，**0 个材质/材质实例资产**；`IMPORTED: 106/106 / IMPORT_FAILED: 0 / IMPORT: PASS`；
  再跑一次 `RUN_IMPORTED: 0 / IMPORT: PASS`（幂等）。
- **UE 读回对账**（`StaticMeshDescription`，全量逐顶点/逐三角/逐 UV，不是抽样）：
  `ASSETS: STATICMESH=106 / MISSING: 0 / EXTRA: 0 / MATERIAL_ASSETS_CREATED: 0`；
  `CLASS/TRIANGLE/VERTEX/BOUNDS/UV/WINDING/SLOT/COLOR_PRESENT/TERRAIN_UV` 全 0；两次 verify 第二次
  `RERUN_CHANGED: 0`，verify 台账 `LEDGER_SHA256: 82220d6e59e4d78ba3289ca19f24c1c42b53160edf5dfd6ba8b40b53b114b9e8`（LXJ-468 反写绕序重导后的值；
  LXJ-466 当时的 `8cd3accd…` 已随几何更新被取代）。
- **LXJ-468（2026-12-16）绕序根因修正**：STM 源三角是 D3D 顺时针前面，旧 OBJ 管线反写、新 glTF 管线没反写；数据实测 105 桶
  194,229 个顶点法线采样中 194,062 个与绕序法线相反（99.91%，均值 -0.944）。`replica_map_convert.py` 改为每三角反序
  （`a,b,c→c,b,a`），新 `LEDGER_SHA256: 0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081`，`--verify` 增
  `STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)` 门禁（≥95%）；`replica_map_import.py` 新增 `reimport` 模式重导 105 桶
  （`REIMPORT_DONE: 106/106`、重跑 `REIMPORT_RUN: 0`）；重导后材质槽保留（`MESHES_SLOT_SET: 0`、`SLOTS_OK: 105/105`）；
  重开 verify `WINDING_MISMATCH: 0` / `MAP_IMPORT_VERIFY: PASS`（第二次 `RERUN_CHANGED: 0`）；默认机位截图
  `Saved/Screenshots/ReplicaMap17_winding_fix_plaza.png` 对照旧图 `ReplicaMap17_materials_plaza.png`（朱红屋面/白墙窗格恢复受光）。
  详见 §10。
- **几何验证关卡** `/Game/Maps/L_ReplicaMap17`：106 个 StaticMeshActor（identity，顶点已是世界坐标）+ 3 个验证光照
  （Sun / SkyLight / SkyAtmosphere；LXJ-466 时），`LEVEL_MESH_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL: PASS`；
  `LEVEL_MANIFEST_SHA256: 432b2bd419af6f31766c50a34889f7b79ec146758f1b840f7f28e2cc464561b0`，重建一次 `LEVEL_RERUN_CHANGED: 0`。
  重开编辑器读回 `LEVEL_REOPEN: PASS`（106 + 3，含恢复 `L_Character` 与原相机）。
  **LXJ-469 后**同一关卡为 106 mesh + 23 灯光/氛围 actor（见 `MAP-LIGHTING-17.md`）；**LXJ-470 后**再 + 121 摆件（见
  `MAP-OBJECTS-17.md`）= 250 actor（106 mesh + 23 lighting + 121 `MX_OBJ_*` props）；**LXJ-471 后**再 + 32 FX（见
  `MAP-FX-17.md`）= 282 actor（106 mesh + 23 lighting + 121 props + 32 `MX_FLAME_*`/`MX_SMOKE_*`）；**LXJ-472 后**再 + 4 个
  `MX_SCATTER_*`（见 `MAP-SCATTER-17.md`）= 286 actor；**LXJ-480 后** + 1 个 `MX_PLAYERSTART` = **287 actor**。
- 截图（兰州默认机位，新关卡）：`Saved/Screenshots/ReplicaMap17_plaza.png`（灰模，见盲区：未绑材质/贴图）。

## 2. 数据侧修正（LXJ-466 发现并修复，LXJ-465 输出因此重算）

1. **单位**：glTF 2.0 位置单位是米，Interchange 的 `GltfUnitConversionMultiplier = 100.f`
   （`Engine/Plugins/Interchange/Runtime/Source/Import/Private/Gltf/InterchangeGltfPrivate.h:24`，
   `InterchangeGltfMesh.cpp:142/318` `MeshFactory.SetUniformScale`）。LXJ-465 把客户端厘米直接写进 glTF，
   导入会变成 100 倍大。修正：glTF POSITION = client cm × 0.01。
2. **STM 漏了 Z 取反**：terrain 写的是 `(world_x, height, -client_z)`，STM 写的是文件原值 `(x, y, z)`，
   与旧 OBJ 管线/terrain 差一个镜像轴（旧 OBJ 桶 = `(clientX, clientZ, height)`，UE 导入再翻 Y；
   新通道 `(x,z,y)` 再把 glTF 米×100）。修正：STM POSITION 也 `(clientX, clientHeight, -clientZ) × 0.01`，
   STM 法线随 Z 取反。修后与旧 OBJ 桶逐轴一致，例槽 0：旧 OBJ `x 3552.173..12706.81, y 3589.435..14461.455,
   z 3676.046..4530.689` → UE `(x,-y,z)` = 新数据侧 plan 的 `used_bounds_ue`（`min [3552.172, -14461.455, 3676.046]`，
   `max [12706.809, -3589.435, 4530.689]`）。
3. 计数、UV、颜色、HFL/map 账均未改；输入 11 个 SHA-256 仍全对，`--verify` 的计数行与 LXJ-465 相同。
   LXJ-466 当时保持源索引顺序；LXJ-468（2026-12-16）把 105 桶的三角绕序反写为 CCW（源 `a,b,c→c,b,a`），
   `LEDGER_SHA256` 因此由 `2ab20641…` 变为 `0c179932…`（详见 §10）。

## 3. 官方机制与 override

- 导入：`UAssetImportTask` + `IAssetTools::ImportAssetTasks`（`Factory` 留空 → Interchange）；
  `UInterchangePipelineStackOverride` 覆盖 `UInterchangeGenericAssetsPipeline`（复用 LXJ-464 已验证路线）。
- override（`Saved/ReplicaMapImport/17/override.json`）：
  `use_source_name_for_asset=True`、`asset_name=""`、`scene_name_sub_folder=False`、`asset_type_sub_folders=False`、
  `material_pipeline.import_materials=False`、`common_meshes_properties.recompute_normals=False`、
  `mesh_pipeline.build_nanite=False`、`mesh_pipeline.collision=False`。`recompute_tangents` 留默认 true。
  关 Nanite/自动碰撞的理由：本卡不做碰撞（STM collision blob 未导出）、避免 589k 三角地形生成垃圾凸包；
  Nanite 默认 true/碰撞默认 true 的源码位置：`InterchangeGenericMeshPipeline.h:134` / `:102`。
- 目标名：`use_source_name_for_asset` 取 glTF 文件名 stem → `stm_material_###`、`terrain`
  （`InterchangeGenericAssetsPipeline.cpp:1911-1960`）。
- 读回：`UStaticMesh::GetStaticMeshDescription(0)`（`StaticMesh.h:1627`）+ `UStaticMeshDescription`/`FMeshDescription`
  Python 接口 `get_vertex_count/get_triangle_count/get_vertex_instance_count/get_vertex_position/
  get_triangle_vertex_instances/get_vertex_instance_vertex/get_vertex_instance_uv`。
- 关卡：`ULevelEditorSubsystem::new_level/load_level/save_current_level`（`LevelEditorSubsystem.h:146/166/173`）+
  `UEditorActorSubsystem.spawn_actor_from_class`；`ULevelEditorSubsystem` 同样是官方脚本入口。

## 4. 实测的 UE 契约（pilot 12/12 + 全量 106）

| 项 | UE 实测 | 规则来源 |
| --- | --- | --- |
| 位置 | `UE = (gltf.x, gltf.z, gltf.y) × 100` cm；读回逐顶点与源一致（`position_bad: 0`） | Interchange 轴矩阵 `InterchangeGltfTranslator.cpp:554-557`；单位 `:24` |
| 顶点顺序 | UE vertex i == glTF POSITION i（12 条 pilot 全对；全量 106 同） | `GLTFMeshFactory.cpp:417-437` |
| 三角角序 | UE 保持 glTF 索引顺序**不反转**（12 条 + 全量 106 逐三角比对 `winding_bad: 0`）；LXJ-468 起 glTF 自身已把源 CW 面反写为 CCW（`a,b,c→c,b,a`） | 实测；镜像分支 `:524/:676-685` 在本导入未触发 |
| UV | UE UV == glTF UV（无 V 翻转，源值） | `GLTFMeshFactory.cpp:715`；实测 |
| 材质槽 | 1 槽/桶，槽名 = `SanitizeName(glTF material name)`，例 `jp_roof02.TGA` → `jp_roof02_TGA`、`test4.TIF` → `test4_TIF`；terrain = `['-1']` | `GLTFAsset.cpp:32` + `InterchangeHelper.cpp:58-99`；材质引用是引擎 `WorldGridMaterial`，不是新建资产 |
| terrain | 263,169 顶点 / 524,288 三角；无法线/UV → 官方补平面法线、UV0 全零；槽 `-1` | `GLTFMeshFactory.cpp:545-591` / `:658-664` |
| 包围盒 | StaticMesh `get_bounds()` 取被索引引用顶点；与源 `used_bounds` 差 < 0.01~0.04 cm（float32 量化） | LXJ-464 已实测的口径 + 本卡复测 |
| 顶点色 | 17 号图 VCL 全 `0xFFFFFFFF`；`HasVertexColors` 返回 false（见盲区） | `StaticMeshEditorSubsystem.cpp:1907-1942` |
| 渲染三角数 | `get_num_triangles(0)` 与网格描述三角数相同（106 条全部；源无退化索引三角） | 本卡实测 |

pilot 12 条（11 桶 + terrain）：槽 0/2/4/24/40/52/74/96/100/101/104 + terrain → `PILOT: 12/12 passed, 0 failed / PILOT: PASS`。
第一次 pilot 唯一失败项是“顶点色存在”检查：`HasVertexColors` 对全白返回 false（源码见上），不是导入失败；
已把判据改为“全白源 → API false”并记入盲区，其余 11 项全过。

## 5. 执行记录

1. 写卡、`py Tools/preflight.py` → ready。
2. 数据侧修正 → `replica_map_convert.py --verify-inputs/--convert/--verify` 全 PASS（新 ledger SHA 见 §1）。
3. 写 `replica_map_import.py` / `replica_map_verify.py` 与单测（纯 Python plan + 数据哈希）。
4. pilot（GUI 编辑器内，12 条）：`PILOT: 12/12 passed`。
5. **owner 2026-12-15 批准关闭 GUI 编辑器**（`py Tools/editor_restart.py --action close --owner-approved
   --reason "LXJ-466 owner approved in chat: ..."`，记录在 `Saved/editor_restarts.json`）。
6. commandlet 全量（`UnrealEditor-Cmd.exe ... -run=pythonscript -script=Tools/replica_map_import.py ...`，
   `command.json` `{"mode":"import","limit":60}`）：
   - 第 1 次 `RUN_IMPORTED: 60 / IMPORTED: 72/106 / IMPORT: PENDING (34 remaining)`；
   - 第 2 次 `RUN_IMPORTED: 34 / IMPORTED: 106/106 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS`；
   - 第 3 次 `RUN_IMPORTED: 0 / IMPORT: PASS`（幂等）。
   日志：`Saved/ReplicaMapImport/17/commandlet_import_{1,2,3}.log`。
7. commandlet 关卡：`{"mode":"level"}` → 新建 `/Game/Maps/L_ReplicaMap17`，首次 `LEVEL: PASS`；
   再跑一次 `LEVEL_CLEARED_ACTORS: 109 / LEVEL_RERUN_CHANGED: 0 / LEVEL: PASS`
   （`commandlet_level_{1,2}.log`）。
8. 重开编辑器（`EditorGuard -Action restart` + `SetupLayout`），`{"mode":"verify"}` 跑两次：
   `MAP_IMPORT_VERIFY: PASS`，第二次 `RERUN_CHANGED: 0`；`{"mode":"level"}` 重开读回并恢复
   `L_Character` / 相机 `(-29,-265,116) yaw 90 pitch -6`（`LEVEL_REOPEN: PASS`）。
9. 截图：加载 `L_ReplicaMap17` → 设兰州默认机位 `(8950,-6200,3900) yaw 0 pitch -2` → MCP `CaptureViewport`
   → `Saved/Screenshots/ReplicaMap17_plaza.png` → 恢复 `L_Character` 与原相机（`Status.ps1` 复验）。
10. `Tools/audit_data.py` 迁移：旧 OBJ/V-flip/ground/props 检查**退役**（研究区 `stm_exact/`、`maps/`、`terrain/` 已不存在，
    NEXT-SESSION 486），改为固定载荷数据门禁（11 输入 + 115 输出 + SKILL 漂移），最后一行
    `skill doc : matches FIXED_PAYLOAD_17`；`AGENTS.md §14`、`SKILL-MAP-RECON.md`、`DATA-MAP.md` 同步。
11. 日志白名单：terrain 无材质警告（`GLTFMeshFactory.cpp:485-488`）已查明并登记（`count: 1`），`log_scan` → `RESULT: 0`。

## 6. 复现命令与期望输出

```powershell
# 数据侧（2026-12-15 修正后）
py Tools\replica_map_convert.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
py Tools\replica_map_convert.py --verify
# STM_FACES_INDEX_OOB: 0 / VCL_ALPHA_NOT_FF: 0 / STM_VERTEX_COLOR_MISMATCH: 0
# STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)
# OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081
# MAP_CONVERT_VERIFY: PASS
py Tools\replica_map_import.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / OUTPUT_HASH_MISMATCH: 0 / PLAN_ASSETS: 106 (STM_BUCKETS=105 TERRAIN=1)
# PLAN_VERTICES: 387566 / PLAN_TRIANGLES: 589031 / INPUTS: PASS

# pilot（编辑器内；≤12 条）
'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_import.py
# PILOT: 12/12 passed, 0 failed / PILOT: PASS

# 全量（先得到 owner 批准并关闭 GUI 编辑器；command.json 用 {"mode":"import","limit":60}）
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_import.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# 直到：IMPORTED: 106/106 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS
# 再跑一次：RUN_IMPORTED: 0 / IMPORT: PASS
# {"mode":"level"}：LEVEL_MESH_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL: PASS
# 再跑一次：LEVEL_RERUN_CHANGED: 0 / LEVEL: PASS

# 重开编辑器后（uepy）
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_verify.py
# ASSETS: STATICMESH=106 / MISSING: 0 / EXTRA: 0 / MATERIAL_ASSETS_CREATED: 0
# CLASS_MISMATCH: 0 / TRIANGLE_MISMATCH: 0 / VERTEX_MISMATCH: 0 / BOUNDS_MISMATCH: 0
# UV_MISMATCH: 0 / WINDING_MISMATCH: 0 / SLOT_MISMATCH: 0
# COLOR_PRESENT_MISMATCH: 0 / TERRAIN_UV_MISMATCH: 0 / API_PROBLEM: 0
# 第二次：RERUN_CHANGED: 0   LEDGER_SHA256: 82220d6e59e4d78ba3289ca19f24c1c42b53160edf5dfd6ba8b40b53b114b9e8
# MAP_IMPORT_VERIFY: PASS
'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 23（LXJ-466 时为 3）/ LEVEL_MESH_MISMATCH: 0
# RESTORED_LEVEL: /Game/Maps/L_Character / CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS

py Tools\audit_data.py
# inputs          : 11/11 match
# outputs         : 115/115 hashes match
# old OBJ/V-flip/ground/props checks: RETIRED (...)
# skill doc       : matches FIXED_PAYLOAD_17
py Tools\preflight.py                  # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0 problem(s) worth reading
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check      # class register is up to date
```

## 7. 覆盖范围与盲区

- **覆盖**：数据侧 11 输入 + 115 输出哈希与计数；106 个资产的路径/类/无材质资产；UE 读回逐顶点位置、逐三角角序、
  逐角 UV、顶点/三角计数、被引用顶点包围盒、材质槽名、terrain 零 UV/默认槽；重复 import/level/verify 的幂等；
  关卡 106+3 actor 与重开读回；截图与现场恢复。
- **盲区**：
  - **没有材质/贴图绑定**：导入时 `import_materials=False`，材质槽引用引擎 `WorldGridMaterial`；画面是灰模。
     截图只证明几何位置/组合正确，不证明贴图/UV 朝向的最终视觉正确（新管线 UE UV=源 UV；**LXJ-483 后：客户端
     `.tif` 必须绑 TIF 且 UV=1-raw**；旧 NO_V_FLIP 两槽白名单不完整，见 `MAP-TEXTURE-V-TRUTH-17.md`）。
  - **顶点色只验证 API 口径**：VCL 全 `0xFFFFFFFF`，`HasVertexColors` 对全白返回 false，不能证明 `COLOR_0` 通道存在；
    sRGB→linear（`GLTFMeshFactory.cpp:720-723`）未逐值对账。
  - **法线未逐值读回**：`recompute_normals=False` 保留源法线（STM 法线随 Z 取反），terrain 由官方生成平面法线；
    未做逐顶点法线比较；LXJ-468 用数据侧「顶点法线·绕序几何法线」门禁 + UE 读回「三角角序 = glTF 顺序」证明绕序修正，
    不重算法线。
  - **碰撞/可走性/PIE/玩法未做**：`mesh_pipeline.collision=False`，STM collision blob（212,708 B）未转成 UE 碰撞资产；
    没有 PlayerStart/玩法 actor。
  - **灯光**：LXJ-466 当时只有 Sun/SkyLight/SkyAtmosphere 三个验证脚手架；LXJ-469（2026-12-16）已加 17 盏 `GX_LIGHT` 点光 +
  UE 原生 Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog（见 `MAP-LIGHTING-17.md`），关卡共 129 actor；仍无摆件/碰撞/玩法。
  - **摆件/特效/散布**：LXJ-470 已摆 121 个 MOD 摆件（10 模型 / 10 StaticMesh + 12 MIC，见 `MAP-OBJECTS-17.md`）；
    LXJ-471 已做 12 条 CHR 特效（10 fire × 3 卡 + 2 smoke，32 actor / 7 资产，见 `MAP-FX-17.md`）；剩余 4 个 `Map_17_*`（坐标 0 运行时散布，
    本卡只记录不摆）；19 号图/其余 71 张图不在本卡。
  - 关卡 `L_ReplicaMap17.umap` 与 106 个 `.uasset` 在 Content（不入 git，按硬约束 5）；可由 `Tools/replica_map_import.py`
    （commandlet 的 import/level 模式）重建，但需要先重跑数据侧转换。
  - 首次 pilot 因 `HasVertexColors` 判据误报失败一次，已按官方源码修正判据并在 §4/盲区记录；不是导入失败。

## 8. 改动文件

- 新增：`Tools/replica_map_import.py`、`Tools/replica_map_verify.py`、`Docs/MAP-IMPORT-17.md`、`Docs/tasks/LXJ-466-map-ue-import.md`。
- 修改：`Tools/replica_map_convert.py`（glTF 米单位 + STM Z/法线取反 + ledger 契约）、`Tools/audit_data.py`（固定载荷门禁）、
  `Docs/MAP-REBUILD-17.md`、`Docs/SKILL-MAP-RECON.md`（§1b/§2/§3/§6）、`Docs/DATA-MAP.md`、`AGENTS.md` §14、
  `Assets/Map/log_allowlist.json`（terrain 无材质警告，count 1）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 本地（不入 git）：`Saved/ReplicaMap/17/**`（数据侧，重算）、`Saved/ReplicaMapImport/17/**`（plan/import/pilot/verify/level 台账）、
  `Saved/Screenshots/ReplicaMap17_plaza.png`、`/Game/Replica/Map/17/**`、`/Game/Maps/L_ReplicaMap17.umap`。

## 9. 下一步

- 材质/贴图绑定 → **已由 LXJ-467（2026-12-16）完成**：见 [`MAP-MATERIALS-17.md`](MAP-MATERIALS-17.md)（105 个 STM 槽 + terrain 地面材质，
  104 个资产在 `/Game/Replica/Map/17_Materials/`，`MATERIAL_BIND: PASS`）；terrain 仍保留零 UV，地面材质用 `WorldPosition` 推 UV。
- Map 域 4 个 `Map_17_*` 运行时散布（语义未证明）、碰撞（STM collision blob）、PlayerStart/可走性；CHR 特效已由 LXJ-471 完成（32 actor）；
  默认机位正面偏暗的根因已由 LXJ-468 修复（STM 绕序反写重导，见 §10），灯光/氛围已由 LXJ-469 完成（见 `MAP-LIGHTING-17.md`），
  MOD 摆件已由 LXJ-470 完成（121 摆件，见 `MAP-OBJECTS-17.md`）；
- 其余 71 张图/19 号图按同一固定载荷管线铺开；旧 `build_map_obj.py`/`bake_ground.py` 只作历史参照。

## 10. LXJ-468 绕序修正（2026-12-16）

- **根因（measured）**：STM 的三角是客户端 D3D 左手法则顺时针前面（旧 OBJ 管线 `build_map_obj.py:281-283`、
  `build_arch_all_models.py:111-112`、`export_mod_gltf.py:463` 都反写）；LXJ-465/466 的 glTF 导出没有反写。
  `Saved/scratch/probe_normals17.py` 全量 105 桶：194,229 个顶点法线采样中 194,062 个与绕序法线点积 <0（99.91%，
  均值 -0.944），terrain 524,288 面全朝上。材质 two_sided，所以几何可见但外表面被当背面翻法线 → 默认机位正面偏暗。
- **修法**：`Tools/replica_map_convert.py` 写 STM 索引时每三角反序 `a,b,c→c,b,a`（与旧管线 `reversed(face)` 同规则）；
  `validate_outputs` 增加法线·绕序一致性检查，`--verify` 输出 `STM_WINDING_NORMAL_AGREE` 并要求 ≥0.95。
  位置/法线/UV/颜色/材质名/计数均不变；terrain 不重写。
- **数据侧**：`--verify-inputs` PASS；`--convert` PASS；`--verify` → `STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)`、
  `RERUN_CHANGED: 0`、`LEDGER_SHA256: 0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081`、`MAP_CONVERT_VERIFY: PASS`。
- **重导**：`Tools/replica_map_import.py` 新增 `reimport` 模式（只处理 `gltf_sha256` 变化的桶，`replace_existing=True`，
  逐资产用 `verify_asset` 读回；commandlet 里 `StaticMeshEditorSubsystem` 不可用，读回跳过顶点色/UV 通道两项，由 GUI verify 覆盖）。
  commandlet（GUI 编辑器未运行）：pilot `{"mode":"reimport","limit":12}` → `REIMPORT_RUN: 12 / REIMPORT_OK: 12 / REIMPORT_DONE: 13/106 /
  REIMPORT_PENDING: 93 / REIMPORT_VERIFY: PASS`；全量 `{"mode":"reimport","limit":200}` → `REIMPORT_RUN: 93 / REIMPORT_DONE: 106/106 /
  REIMPORT_PENDING: 0 / REIMPORT_VERIFY: PASS`；重跑 `REIMPORT_RUN: 0 / REIMPORT_DONE: 106/106 / REIMPORT_VERIFY: PASS`。
  日志 `Saved/ReplicaMapImport/17/commandlet_reimport_{1..5}.log`（1/2 为失败诊断：commandlet 无 `StaticMeshEditorSubsystem`，
  修 `verify_asset(editor_api=False)` 后 3=12 条 pilot、4=93 条全量、5=幂等）。
- **回绑**：commandlet `{"mode":"build"}` 跑 `Tools\replica_map_materials.py`：重导保留材质槽（`MATERIALS_CREATED: 0 /
  MESHES_SLOT_SET: 0 / MESHES_OK: 105/105 / TERRAIN_OK: 1 / MATERIAL_BIND_BUILD: PASS`，两次相同）。
- **GUI 读回**：`replica_map_verify.py` → `ASSETS: STATICMESH=106 / MISSING: 0 / EXTRA: 0 / MATERIAL_ASSETS_CREATED: 0`、
  全部 `*_MISMATCH: 0`（含 `WINDING_MISMATCH: 0`）、第二次 `RERUN_CHANGED: 0 / LEDGER_SHA256: 82220d6e… / MAP_IMPORT_VERIFY: PASS`；
  `replica_map_materials.py` → `SLOTS_OK: 105/105 / WORLDGRID: 0 / ASSETS: expected=104 registry=104 / RERUN_CHANGED: 0 / MATERIAL_BIND: PASS`；
  `replica_map_verify.py --level` → `LEVEL_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_REOPEN: PASS`
  （关卡 actor 集不变；LXJ-469 后该字段为 23）。
- **截图**：`Saved/Screenshots/ReplicaMap17_winding_fix_plaza.png`（同一默认机位）与 `ReplicaMap17_winding_fix_overview.png`；
  旧图 `ReplicaMap17_materials_plaza.png` 对照：旧图屋瓦/墙体近黑，新图朱红屋面、白墙窗格、墙裙恢复受光。
  结束后编辑器停在 `L_ReplicaMap17`、真实视口相机 = 默认位 (8950,-6200,3900) yaw 0 pitch -2（`reset_view.py`），`Status.ps1` `windows: none`。
- 后续：LXJ-469（2026-12-16）在 `L_ReplicaMap17` 上加了 17 盏 `GX_LIGHT` 点光 + 6 个 UE 原生氛围 actor（见 `MAP-LIGHTING-17.md`，
  关卡 129 actor）；LXJ-470 又摆了 121 个 MOD 摆件（`MAP-OBJECTS-17.md`，关卡 250 actor）。重跑 `replica_map_import.py mode_level`
  会清空灯光与摆件 actor，需再跑 `replica_map_lighting.py {"mode":"build"}` 与 `replica_map_objects.py {"mode":"build"}`。
