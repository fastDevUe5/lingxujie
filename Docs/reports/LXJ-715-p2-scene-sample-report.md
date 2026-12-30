# LXJ-715 报告：P2-02 原版 103 外景摆件局部场景样张（staging）

## 结论

- 本卡完成了 `Docs/plans/original-client-replica-plan.md` §6 的 P2-02：取固定原始 `extracted/Map/103.map` 的 36 个 `GX_OBJECT` 摆件行与 8 个原版 MOD，经官方 headless 管线走完「确定性 glTF 转换 → 官方 Interchange 导入为 8 个 StaticMesh → 官方只读原生读回 → 隔离样张地图放 36 个 StaticMeshActor + 诊断相机/灯光」。
- 门禁：`--check` → `ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0`；`--self-test` → `SELF-TEST 24 false promotions rejected`。
- 边界：`staging_only=true`、`formal_import_admitted=false`、`runtime_claims=0`、`placeholder_refs=0`；材质/贴图未导入、103.stm 建筑与 103.hfl 地面显式排除（holdout，8 条全部保持未证）；P1 与 P2-01 全部资产 sha 不变。

## 验收命令与实测

```bash
py Tools/original_import/p2_scene.py --check
# ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0   (exit 0)

py Tools/original_import/p2_scene.py --self-test
# ORIGINAL_REPLICA_P2_SCENE: SELF-TEST 24 false promotions rejected   (exit 0)

py Tools/original_import/p2_character.py --check
# ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0   (exit 0，P2-01 未回归)

py Tools/audit_original_import.py --phase P1 --strict
# ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0   (exit 0，P1 未回归；SELF-TEST 33 false promotions rejected)

py Tools/preflight.py
# PREFLIGHT: ready   (log/workflow/retro/handoff/kb 全 0)

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)

bash Tools/audit_tooling.sh
# RESULT: clean

py Tools/audit_data.py
# outputs 115/115 hashes match；skill doc: matches FIXED_PAYLOAD_17；另有历史 1 行 PROBLEM（inputs 10/11 match，兰州地图重建固定载荷，与本卡无关，未改动任何地图输入）
```

## 官方机制与源码出处

| 环节 | 官方机制 | 源码/证据 |
| --- | --- | --- |
| 转换 | 复用既有导出器：`Tools/prepare_103_props.py` 的 `parse_mod_objects`/`material_metadata`/`needs_tif_v_flip` + `Tools/export_mod_gltf.py` 的 `build_gltf`（`bake_base=False`），经 `Tools/original_import/export_p2_scene_gltf.py` 封装 | 两次独立子进程到 `Saved/OriginalClient/p2-02/convert/run1/run2`，`convert-evidence.json` 记录两次每个文件的 sha256 相等 |
| 导入 | `unreal.AssetImportTask` + `unreal.InterchangePipelineStackOverride` + `unreal.InterchangeGenericAssetsPipeline`（`import_materials=false`、`import_textures=false`、`import_animations=false`、`import_skeletal_meshes=false`、`replace_existing=false`），`destination_name = 文件 stem`，目标 `/Game/OriginalClient/P2/scene103` | `Tools/original_import/ue_p2_scene_import.py`；`UnrealEditor-Cmd.exe -run=pythonscript` headless（`-unattended -nop4 -nosplash -nullrhi -NoSound`）；`import-output.json` 记录 `importer_class` 与各包 class |
| 原生读回 | 只读：`StaticMesh.get_static_mesh_description(0)` 逐顶点/逐角/逐三角形读取位置与 UV 及材质槽/包围盒（`get_vertex_count`/`get_triangle_count`/`get_vertex_instance_count`/`get_vertex_position`/`get_vertex_instance_uvs`/`get_bounds`/`static_materials`/`get_material_slot_from_triangle` 等） | `Tools/original_import/ue_p2_scene_readback.py`；`readback-output.json`（`read_only=true`、`import_api_called=false`、`save_api_called=false`） |
| 样张地图 | `LevelEditorSubsystem.new_level(asset_path, False)` → `EditorActorSubsystem.spawn_actor_from_class(StaticMeshActor …)` → `StaticMeshComponent.set_static_mesh` / `set_cast_shadow` → `LevelEditorSubsystem.save_current_level()`；诊断相机 `CameraActor`、`DirectionalLight`、`SkyLight` | `Tools/original_import/ue_p2_scene_map.py`；`map-output.json` 与 `ue.log` 标记（`new_level(...) -> True`、`spawned 36 StaticMeshActors`、`save_current_level -> True`）；全程 headless，未触碰运行中的 GUI 编辑器 pid 16696、未改窗口布局 |

证据覆盖：以上均来自 UE 5.8.4 本机引擎源码 + 本次实跑输出。盲区：见文末。

## 证据链与产物（`Assets/OriginalClient/manifests/p2-scene-ledger.json`）

- 计划：`Assets/OriginalClient/manifests/p2-scene-plan.json`（32594 B，sha256 `36ae57b166a464e38a814d5bfd2d715100f527a61e4320f49e7412b46c62af22`）+ `p2-scene-plan.schema.json`；账本 `p2-scene-ledger.json` + `p2-scene-ledger.schema.json`。
- 引擎：`5.8.4-58902052+++UE5+Release-5.8`；launcher `UnrealEditor-Cmd.exe`，commandlet `pythonscript`，headless。
- 输入（研究区只读，sha256 与冻结期望一致）：`extracted/Map/103.map`（5577 B，`dd71cb72…`）+ 8 个 MOD——`login_flower00`（57316 B，`c4144fa1…`）、`login_flower01`（66700 B，`68002fce…`）、`login_flower02`（32128 B，`75bdb897…`）、`login_flower03`（47700 B，`a7619621…`）、`login_tree00`（124556 B，`1eb3d602…`）、`login_light00`（132140 B，`ae8fc672…`）、`20_horse_01`（68150 B，`be413e06…`）、`20_horse_02`（67082 B，`a5729271…`）。

### 1) 确定性转换（`--convert`）

两次独立运行字节一致；8 个 glTF 产物落在 `Assets/OriginalClient/converted/p2/scene103/<stem>.gltf`（`convert-evidence.json` 记录每个模型 sha256/字节/顶点/三角形/primitive/材质名/bounds/flip_v）：

| stem | 字节 | vertices | triangles | primitives | 材质槽 | flip_v |
| --- | --- | --- | --- | --- | --- | --- |
| login_flower00 | 51711 | 778 | 984 | 14 | 1（flower00.TGA） | False |
| login_flower01 | 57461 | 828 | 1080 | 18 | 1（flower00.TGA） | False |
| login_flower02 | 33492 | 565 | 660 | 5 | 1（flower00.TGA） | False |
| login_flower03 | 62221 | 1150 | 1500 | 1 | 1（flower00.TGA） | False |
| login_tree00 | 84792 | 1162 | 648 | 36 | 2（103_tree00/01.TIF） | True |
| login_light00 | 110006 | 3424 | 1752 | 28 | 1（103_daco00.TIF） | True |
| 20_horse_01 | 39573 | 2412 | 618 | 8 | 2（20_camel_01 add.tga / b_horse01.tga） | False |
| 20_horse_02 | 38202 | 2356 | 596 | 8 | 2（20_camel_01 add.tga / b_horse02.tga） | False |
| **合计** | — | **12675** | **7838** | **118** | — | — |

### 2) 官方 headless 导入（`--import`）

- 目标目录 `/Game/OriginalClient/P2/scene103`，导入前为空（`target_dir_empty_before=true`）；产物 8 个包全为 `StaticMesh`：`login_flower00/01/02/03`、`login_tree00`、`login_light00`、`20_horse_01`、`20_horse_02`；`counts={static_mesh:8, material:0, texture:0, total_packages:8}`（≤12 包上限）；`Content/OriginalClient/P2/scene103` 磁盘上 8 个 `.uasset`，sha/字节记录在 `import.packages[].uasset`。
- `import_materials=false`、`import_textures=false`、`import_animations=false`、`import_skeletal_meshes=false`、`replace_existing=false`；未生成任何 Material/Texture 包。

### 3) 官方只读原生读回（`--readback`）

- 8/8 包通过（`readback_ok_count=8`；`packages_scanned` 8 个）；容差 `position_cm=0.01`、`uv=0.0001`、`bounds_cm=0.01`、`bounds_relative=0.001`。
- 全量 12675 顶点逐点位置误差 0 超差，最大 `0.0001336 cm`（login_tree00）；全量 7838 三角形顶点 ID 与绕序 0 超差；逐角 UV0 0 超差，最大 `5.0e-7`；包围盒 0 超差，最大 `4.21e-5 cm`；材质槽数与槽名 8/8 一致；全部绑定为默认引擎占位材质（`all_placeholder_bindings=true`）。
- 已知盲区：命令进程内 `StaticMeshEditorSubsystem` 不可用，`uv_channels` 字段为 `null`（`uv_channels_note` 已说明）；UV0 按角值仍由 mesh description 验证，但 UV 通道数元数据未独立断言。

### 4) staging 样张地图（`--map`）

- 包路径 `/Game/Maps/OriginalClient/L_OriginalClient_P2Scene`；产物 `Content/Maps/OriginalClient/L_OriginalClient_P2Scene.umap`（69161 B，sha256 `b872ebf964268f5cb9a4da6ee334414d3779a28a5999da71fba5eecb80bcc26a`）；`created_level=true`、`saved=true`。
- 36 个 `StaticMeshActor`（`placements_ok=36`，label 形如 `MX_LZ_103_PROP_<STEM>_<line>`，引用 `/Game/OriginalClient/P2/scene103/<stem>.<stem>`）；与 103.map 原行逐项对账位置误差 0.0 cm / 旋转误差 0.0° / 缩放误差 0.0（`actors[].location/rotation_pitch_yaw_roll/scale/ok`）；阴影按 flags 设置 `cast_shadow`。
- 诊断对象：`P2_SceneDiagCamera`（CameraActor，location `[21000.0, -1200.0, 2200.0]`，rotation `[-25.0, 180.0, -0.0]`，`diagnostic_only=true`）、`P2_SceneDiagSun`（DirectionalLight）、`P2_SceneDiagSky`（SkyLight）；全图共 39 个 actor（36 mesh + 1 camera + 2 lights）。
- 占位引用：`placeholder_refs=[]`。

### 5) 基线与硬边界（账本 `baselines`）

- P1 7 个包 sha 不变（`p1_immutable.all_unchanged=true`）；P2-01 7 个包 sha 不变（`p2_01_immutable.all_unchanged=true`）；P2-01 地图 `L_OriginalClient_P2Character.umap`（15539 B，sha `62e02a5d…`）不变。
- `staging_only=true`、`formal_import_admitted=false`、`runtime_claims=0`、`placeholder_refs=0`；无方块占位、无程序材质、无候选文件引用（账本 `source_manifest` 中 `extracted/monster/boss_mob01.dds` 仅列作 candidate-only 排除项）。

## 负例表（`--self-test` 24 条，全部被 `audit_ledger` 拒绝）

| # | 篡改 | 期望拒绝原因 |
| --- | --- | --- |
| 1 | 少 1 个 P2 mesh 包 | packages 数量/期望包名不符 |
| 2 | 少 1 个地图摆件 | map actors 数量/placements_ok 不符 |
| 3 | 摆件 location 漂移 500 cm | 摆件位置超出容差 |
| 4 | 摆件 yaw 改 45° | 摆件旋转超出容差 |
| 5 | 摆件 scale 改 +1.0 | 摆件缩放超出容差 |
| 6 | 读回槽数 1→2 | 材质槽数与 plan 不符 |
| 7 | 读回顶点位置误差超容差 | position 超限 |
| 8 | 读回 UV 误差超容差 | UV 超限 |
| 9 | 读回包围盒误差超容差 | bounds 超限 |
| 10 | formal_import_admitted=true | 正式导入不得成立 |
| 11 | runtime_claims=1 | 运行期声明必须为 0 |
| 12 | 摆件引用 /Engine/BasicShapes/Cube | 禁止占位资产 |
| 13 | 账本引用 candidate-only .dds | 禁止候选文件引用 |
| 14 | 地图无 actor（count=0） | 地图必须是 36 摆件 |
| 15 | umap sha 被替换为占位值 | umap 哈希对账失败 |
| 16 | verdict 改为 fail | verdict 必须 pass |
| 17 | plan sha 篡改 | plan 哈希对账失败 |
| 18 | P1 基线 sha 篡改 | P1 基线不等 |
| 19 | P2-01 地图基线 sha 篡改 | P2-01 基线不等 |
| 20 | import_materials=true | 导入材质被提升 |
| 21 | holdout 状态改 resolved | holdout 不得被证 |
| 22 | P1 包磁盘上下文变更 | P1 包 sha 对不上 |
| 23 | glTF 产物上下文变更 | 转换产物 sha 对不上 |
| 24 | 地图源文件上下文变更 | 地图源 sha 对不上 |

## 输入与盲区（未证 holdout，8 条）

1. `P2_02_material_binding_unproven`：`import_materials=false`，8 个 StaticMesh 仅保留引擎默认占位槽绑定，原版材质语义未证；
2. `P2_02_texture_binding_unproven`：`import_textures=false`，未导入任何原版贴图；
3. `P2_02_arch_stm_excluded`：103.stm 建筑组排除（`103_arch_uv_orientation` 11 组 default_unverified）；
4. `P2_02_terrain_hfl_excluded`：103.hfl 地面排除（A09 HFL holdout），画面无地形/地面；
5. `P2_02_diagnostic_camera_not_original_camera`：`P2_SceneDiagCamera` 位置/角度仅诊断用，不声称原版相机/FOV；
6. `P2_02_runtime_unproven`：仅静态摆件，不声称碰撞/导航/光照贴图/运行时性能/蒙皮/动画（`runtime_claims=0`）；
7. `P2_02_mesh_fidelity_not_pixel_verified`：读回对账的是 glTF 工程数据（位置/UV/三角形/槽/包围盒），非像素级或原客户端运行时外观对比；
8. `P2_02_staging_only_not_formal_import`：产物在 `/Game/OriginalClient/P2/scene103` 与 `/Game/Maps/OriginalClient`，`formal_import_admitted=false`，不是默认启动/交付地图。

边界声明：17.map 整图未闭合保持 holdout，本卡未用程序材质/占位/自造资产顶替；不联网、不运行原客户端/官方服、不修改研究区；不改 P1/P2-01 资产与既有账本字段；未打开或关闭 GUI 编辑器 pid 16696、未改窗口布局；未改任何地图输入文件（`audit_data.py` 的 1 条历史 `inputs 10/11 match` 与 P2-01 时相同，非本卡引入，如实登记未处理）。

## 如何复现（工作区已有磁盘状态时）

```bash
py Tools/original_import/p2_scene.py --check
py Tools/original_import/p2_scene.py --self-test
py Tools/preflight.py
bash Tools/log_scan.sh
```

完整重跑（会重写 `Saved/OriginalClient/p2-02/` 与 staging 资产，需谨慎）：

```bash
py Tools/original_import/p2_scene.py --convert
py Tools/original_import/p2_scene.py --import
py Tools/original_import/p2_scene.py --readback
py Tools/original_import/p2_scene.py --map
py Tools/original_import/p2_scene.py --assemble
py Tools/original_import/p2_scene.py --check
```
