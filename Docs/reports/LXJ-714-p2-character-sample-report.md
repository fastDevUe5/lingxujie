# LXJ-714 报告：P2-01 原版角色 boss01 + 4 动作样张（staging）

日期：2026-12-30　任务卡：`Docs/tasks/LXJ-714-p2-character-sample.md`　状态：完成（staging，非正式导入）

## 结论

用固定源 `extracted/monster/boss_01.mod` 与 4 个原版 ANM（`boss01_stand` / `boss01_move` / `boss01_attack01` / `boss01_die`）完成了确定性 glTF 转换（两次独立运行字节一致）、官方 **headless** `UnrealEditor-Cmd.exe -run=pythonscript` 导入（7 个 UE 原生包）、官方只读原生读回（骨架 66、41 槽、4/4 动画）、以及独立 staging 样张地图 `L_OriginalClient_P2Character`。账本 `verdict=pass`，`staging_only=true`、`formal_import_admitted=false`、`runtime_claims=0`、`placeholder_refs=0`；P1 的 7 个包哈希未变；未导入任何贴图/材质，未引用 candidate-only DDS。

一句话：**P2-01 的样张证据闭合，但材质/贴图绑定、动作运行时语义、蒙皮运行时行为、网格保真度、正式导入资格仍全部是显式 holdout**（详见"盲区与未证"）。

## 验收命令与实测

```
py Tools/original_import/p2_character.py --check
# ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0   (exit 0)

py Tools/original_import/p2_character.py --self-test
# ORIGINAL_REPLICA_P2_CHARACTER: SELF-TEST 20 false promotions rejected   (exit 0)

py Tools/audit_original_import.py --phase P1 --strict
# ORIGINAL_IMPORT_P1: SELF-TEST 33 false promotions rejected
# ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0   (exit 0，P1 未回归)

py Tools/preflight.py
# PREFLIGHT: ready   (log/workflow/retro/handoff/kb 全 0)

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)

bash Tools/audit_tooling.sh
# RESULT: clean
```

`py Tools/audit_data.py`：`outputs 115/115 hashes match`、`skill doc: matches FIXED_PAYLOAD_17`；另有 1 行 `PROBLEM: 1 input file hashes differ from the ledger`（`inputs 10/11 match`）——属于兰州地图重建固定载荷（与 P2-01 无关），本次没有改动任何输入文件（`git status` 仅显示 P2 新增文件），未处理，如实记录。

`py Tools/harvest_skill.py --check` → `class register is up to date`。

## 官方机制与源码出处

| 环节 | 官方机制 | 源码/证据 |
| --- | --- | --- |
| 导入 | `unreal.AssetImportTask` + `InterchangePipelineStackOverride` + `InterchangeGenericAssetsPipeline`（`import_materials=false`、`import_textures=false`、`import_skeletal_meshes=true`、`import_animations=true`、`replace_existing=false`） | `Tools/original_import/ue_p2_import.py`；`UnrealEditor-Cmd.exe -run=pythonscript` headless（`-unattended -nop4 -nosplash -nullrhi -NoSound`） |
| 动画资产命名 | 单动画 + `use_source_name_for_asset` 才重命名为 `<filebase>_Anim`；多动画时命名为 `<source base filename><动画名>`（`DisplayLabelName + AnimSequenceFactoryNode->GetDisplayLabel()`） | `Engine/Plugins/Interchange/Runtime/Source/Parsers/GLTF/Private/InterchangeGenericAssetsPipeline.cpp:1949-1958`；`Engine/Plugins/Interchange/Runtime/Source/Pipelines/Private/InterchangeGenericAnimationPipeline.cpp:291-302`；实测产物 `boss01_sampleboss01_stand` 等 |
| 动画轨道契约 | Interchange 按动画骨生成骨级轨道，并为非动画关节生成 static one-key 轨道 | `Engine/Plugins/Interchange/Runtime/Source/Import/Private/InterchangeAnimSequenceFactory.cpp:555-713`（static 分支 :663-713）；`ue_p2_readback.py` 读回 `get_animation_track_names` |
| 动画姿态读回 | `AnimPoseExtensions.get_anim_pose_at_time(anim, time, AnimPoseEvaluationOptions(evaluation_type=AnimDataEvalType.SOURCE))` + `get_bone_pose(pose, bone, AnimPoseSpaces.LOCAL)`（`AnimationBlueprintLibrary` 的 raw track API 在 5.8 已废弃且返回空） | 引擎源码 `AnimPose.h`；读回脚本 `Tools/original_import/ue_p2_readback.py`；`readback.pose_api_source` 字段随账本入库 |
| 骨架/槽名读回 | `Skeleton.get_reference_pose()`→`AnimPose.get_bone_names()`；`SkeletalMesh.get_editor_property('materials')` 槽名 | `Skeleton.h`；`ue_p2_readback.py` |
| 样张地图 | `LevelEditorSubsystem.new_level(asset_path, False)` → `EditorActorSubsystem.spawn_actor_from_class(SkeletalMeshActor/CameraActor/DirectionalLight/SkyLight)` → `SkeletalMeshComponent.set_skeletal_mesh_asset` + `set_animation_mode(ANIMATION_SINGLE_NODE)` + `AnimInstance.set_animation_asset/set_looping/set_playing` → `LevelEditorSubsystem.save_current_level()` | `LevelEditorSubsystem.h:147/:174`；`SkeletalMeshComponent.h`；`SkeletalMeshActor`；`ue_p2_map.py` 输出 `Saved/OriginalClient/p2-01/map/map-output.json`（全部由 headless Python 完成，未动 GUI 编辑器/未改其关卡） |

证据覆盖：以上均来自 UE 5.8.4 本机引擎源码 + 本次实跑输出。盲区：见文末。

## 证据链与产物（`Assets/OriginalClient/manifests/p2-character-ledger.json`）

账本 `schema_version=1`、`verdict=pass`、22 个顶层字段；由 `py Tools/original_import/p2_character.py --assemble` 从 `Saved/OriginalClient/p2-01/` 四段运行证据生成；`--check` 重新校验。`evidence_paths`：
`Saved/OriginalClient/p2-01/{convert/convert-evidence.json, import/import-evidence.json, readback/readback-evidence.json, map/map-evidence.json}`。

### 1) 确定性转换（`--convert`）

- 计划：`Assets/OriginalClient/manifests/p2-character-plan.json`（sha256 `5655b907...`，模板 + schema `p2-character-plan.schema.json`）。
- 导出器 `Tools/export_mod_anim_gltf.py`（sha256 `2c8a6f18...`，与 `source-manifest.json` 的 pin 均校验通过）；固定源 `extracted/monster/boss_01.mod` sha256 `6de13b15...`（199275 B）。
- 两次独立运行（`Saved/OriginalClient/p2-01/convert/run1|run2`）exit 0，gltf/bin 字节一致：
  - `Assets/OriginalClient/converted/p2/monster/boss01/boss01_sample.gltf` sha256 `f0611bf58c56e7ac314c93563d0a3417093e5b1b7745d48c9fa5ced209c934bc`（209658 B）
  - `boss01_sample.bin` sha256 `423fb52b175b058d5f4be41ba21b1cb4094c832e2742c583ece1bb0fc4f5e57e`（788464 B）
- glTF 统计与计划期望一致：nodes 67 / meshes 1 / primitives 41 / vertices 4205 / triangles 1710 / materials 41 / skins 1 / joints 66 / animations 4 / animation_channels 218。蒙皮：influence_sets 1、max_influences 2、vertex_count 4205、weighted_vertex_count 4205、unweighted_vertex_count 0、weighted_bone_count 50。
- 每动画契约（源码 ANM → glTF）：

| clip | 源轨道/关键 | 源时长(s) | gltf channels (T/R/S) | gltf keys | 首 key 时间(s) |
| --- | --- | --- | --- | --- | --- |
| boss01_stand | 47 / 3360 | 2.0 | 52 (7/45/0) | 60 | 0.033333335 |
| boss01_move | 46 / 1620 | 1.0 | 51 (7/44/0) | 30 | 0.033333335 |
| boss01_attack01 | 49 / 15390 | 9.0 | 54 (7/47/0) | 270 | 0.033333335 |
| boss01_die | 55 / 16640 | 8.666667 | 61 (8/53/0) | 260 | 0.033333335 |

插值全 LINEAR；每动画首/末关键帧摘要记入账本（`gltf_first_key_digest` / `gltf_last_key_digest`）。

### 2) 官方 headless 导入（`--import`）

- 运行 1（失败，已修复）：`ue_p2_import.py` 的 ALLOWED_ROOT 带尾斜杠导致 `/Game/OriginalClient/P2/boss01_sample` 被误判 unsafe，exit 4294967295；改为规范化比较后重跑。
- 正式运行：`UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/original_import/ue_p2_import.py -unattended -nop4 -nosplash -nullrhi -NoSound -abslog=...` exit 0（~16 s），引擎 `5.8.4-58902052+++UE5+Release-5.8`；`import_materials=false`、`import_textures=false`、`import_animations=true`、`replace_existing=false`、`candidate_only_imported=false`。
- 产物 7 个包（`/Game/OriginalClient/P2/boss01_sample/`，`non_uasset_files=[]`，≤12 预算）：

| 资产 | 类 | uasset sha256（前 12） | 字节 |
| --- | --- | --- | --- |
| boss01_sample | SkeletalMesh | 72e6a754a618 | 425661 |
| boss01_sample_PhysicsAsset | PhysicsAsset | 4eb9597eac4d | 82593 |
| boss01_sample_Skeleton | Skeleton | 39b86e7ef553 | 15284 |
| boss01_sampleboss01_attack01 | AnimSequence | a345587e8970 | 1443960 |
| boss01_sampleboss01_die | AnimSequence | d88974c05b74 | 1461933 |
| boss01_sampleboss01_move | AnimSequence | 62278966deb2 | 275337 |
| boss01_sampleboss01_stand | AnimSequence | 74c85fc6c579 | 389936 |

计数：skeletal_mesh 1、skeleton 1、anim_sequence 4、physics_asset 1、total 7。命名差异说明：计划原先假设 `*_Anim` 后缀，实跑按官方多动画命名规则产出 `<gltf 文件 stem><动画名>`，因此已同步修正 plan 的 `expected_packages` / `expected_asset_classes` 与读回/地图引用；这是按官方源码证据校准，不是绕过。

### 3) 官方只读原生读回（`--readback`）

- 运行：headless `UnrealEditor-Cmd.exe -run=pythonscript -script=Tools/original_import/ue_p2_readback.py ...` exit 0；`read_only=true`、`import_api_called=false`、`save_api_called=false`；输出 `Saved/OriginalClient/p2-01/readback/readback-output.json`（673559 B）。
- **骨架**：bone_count=66（`Skeleton.bone_tree` 长度），与 glTF joint_count 66 同名集合、数量一致，根骨 `["Bip01"]`；骨名来自官方 `get_reference_pose().get_bone_names()`。
- **SkeletalMesh**：`slot_count=41`，槽名与顺序与 glTF/计划 `boss_01_mat41..boss_01_mat1` 逐一匹配；`bound_slot_count=41`，全部绑定 `/Engine/EngineMaterials/WorldGridMaterial`（引擎默认占位），`original_material_binding_proven=false`；`skeleton_ref_matches=true`；`skinning`（源侧 glTF 统计）unweighted_vertex_count=0。`skinning_api_note` 记录：该 UE Python API 不暴露 UE 侧顶点/权重访问器，蒙皮统计仅为源侧 glTF 证据——不是 UE 侧测量。
- **AnimSequence**（官方 `get_animation_track_names` / `get_num_frames` / `get_num_keys` / `get_rate_scale` + AnimPose 采样）：

| clip | 轨道数(期望/实际) | 时长 UE(s) | 源时长(s) | frames/keys | rate | 首 key 时间(s) | 采样点 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| boss01_stand | 52/52 | 2.0 | 2.0 | 60/61 | 1.0 | 0.033333335 | 0 / 0.03333 / 1.0 / 2.0 |
| boss01_move | 51/51 | 1.0 | 1.0 | 30/31 | 1.0 | 0.033333335 | 0 / 0.03333 / 0.5 / 1.0 |
| boss01_attack01 | 54/54 | 9.0 | 9.0 | 270/271 | 1.0 | 0.033333335 | 0 / 0.03333 / 4.5 / 9.0 |
| boss01_die | 59/59 | 8.666667 | 8.666667 | 260/261 | 1.0 | 0.033333335 | 0 / 0.03333 / 4.33333 / 8.66667 |

  说明：`boss01_die` 的 glTF channels 为 61（8 translation + 53 rotation 分布在 53 根动画骨上；8 个 translation 中有 5 根骨只有位移无旋转）；UE 读回为 **59 条骨级轨道**（53 根源动画骨 + 6 条 static one-key 轨道，static 骨由官方 Interchange assembly 依据非动画关节的绑定姿态生成；读回实测列出）。`track_names_match=true`，每个期望 token（动画骨 + 固定 static 骨）都在读回轨道中，无缺失、无重复、无未知。
- **姿态对比**（源 glTF 线性/球面插值 → UE local 空间的换算：pos [100x,100z,100y] cm，quat [-qx,-qz,-qy,qw]；容差 pos 0.01 cm / angle 0.1°）：16 个采样（4 动画 × 4 点）全部通过，每点 66 根骨：

| clip | 最大位置误差(cm) | 最大角度误差(°) | worst_bone | 首末点 `first_last_exact` |
| --- | --- | --- | --- | --- |
| boss01_stand | 7.049e-05 | 0.0013396 | Bip01 L Finger01 | true |
| boss01_move | 7.049e-05 | 0.0003498 | Bip01 L Finger01 | true |
| boss01_attack01 | 7.049e-05 | 0.0013214 | Bip01 L Finger01 | true |
| boss01_die | 7.049e-05 | 0.0003498 | Bip01 L Finger01 | true |

  （`max_pos_err_cm` 为各动画 4 采样点中的最大值；`samples_total=16`；`animation_readback=4/4`。）

### 4) staging 样张地图（`--map`）

- 首次运行失败并已改用官方属性：`anim_instance.set_animation_asset(anim)` 在 5.8 不写回 `animation_data.anim_to_play`，改为在 `SkeletalMeshComponent` 上调用官方 `OverrideAnimationData(anim, true, true)`；同时删掉本卡几步前刚生成的旧 umap 后重跑（只删自产产物）。
- 正式运行：headless `-run=pythonscript -script=Tools/original_import/ue_p2_map.py` exit 0（9.9 s）；方法 `LevelEditorSubsystem.new_level + EditorActorSubsystem.spawn_actor_from_class + save_current_level`（无 GUI、无可见窗口）。
- 产物：`Content/Maps/OriginalClient/L_OriginalClient_P2Character.umap`（15539 B，sha256 `62e02a5d8d28ae8ecc08e2106d0c6ae378a75871411929e26ce5be8d42dfdeb0`）。
- 关卡内容（4 actor，`actor_count=4`、`skeletal_mesh_actor_count=1`）：

| label | 类 | 位置 | 说明 |
| --- | --- | --- | --- |
| P2_Boss01_Sample | SkeletalMeshActor | 0,0,0 | mesh `/Game/OriginalClient/P2/boss01_sample/boss01_sample.boss01_sample`；`anim_to_play` 与 `anim_instance_asset` 均指向 `boss01_sampleboss01_stand`；`animation_mode=ANIMATION_SINGLE_NODE`；`matches_plan=true` |
| P2_DiagCamera | CameraActor | 420,-120,160 | `diagnostic_only=true`、`original_camera_or_fov_claim=false` |
| P2_DiagSun | DirectionalLight | 0,0,900 | 诊断光 |
| P2_DiagSky | SkyLight | 0,0,400 | 诊断光 |

- `placeholder_refs=0`（扫描占位资产根 `/Engine/BasicShapes/`、`/Game/LingXuJie/Placeholder`）；`diagnostic_only=true`、`runtime_claims=0`。
- 未载入运行中的 GUI 编辑器，也未截图：`ResetView` 规则与"不改人正在看的内容"优先；地图存在性与内容完全由 headless 输出与 umap 哈希证明。**可见外观（PBR/材质/动画播放画面）未验证**，见盲区。

## 负例表（`--self-test` 20 条，全部被 `audit_ledger` 拒绝）

| # | 变异 | 期望拒绝原因 |
| --- | --- | --- |
| 1 | 删掉 1 条动画（读回少 1 条） | schema/计数与计划不符 |
| 2 | 某动画时长 +1.0 s | 超 0.001 s 容差 |
| 3 | 首/末关键帧误差置 0.5 cm | 首末点不精确/姿态超 0.01 cm |
| 4 | slot_count 改为 40 | 槽数 != 41 |
| 5 | 槽名末项改为 `boss_01_mat0` | 槽名集合/顺序与 glTF/计划不符 |
| 6 | `formal_import_admitted=true` | 必须保持 false |
| 7 | `runtime_claims=1`（顶层与读回段） | 必须为 0 |
| 8 | `import.holdout_ids` 加入 `extracted/monster/boss_mob01.dds` | 账本引用 candidate-only 路径 |
| 9 | 地图 actor mesh 改为 `/Engine/BasicShapes/Cube.Cube` | 占位根/与计划 mesh 不符 |
| 10 | 地图 actors 清空、计数 0 | 必须含 1 个 P2 SkeletalMeshActor |
| 11 | 骨架 bone_count 改为 65 | 必须 66 |
| 12 | `track_names_match=false` | 必须 true |
| 13 | 读回轨道删 1 条动画骨 token | 缺动画骨轨道 |
| 14 | 追加 `bogus-track` 并 track_count+1 | 未知骨/计数不符 |
| 15 | 删 1 条 pinned static 轨道 | 缺 static 轨道 |
| 16 | 某动画 `verdict=fail` | 动画必须 pass |
| 17 | `p1_baseline` 条目少 1 个 | P1 基线必须是 7 个且与计划一致 |
| 18 | P1 基线某 sha 改 `0*64` | 与磁盘/计划 sha 不符 |
| 19 | 上下文变异：P1 包磁盘 sha 变化而账本仍旧 | 磁盘校验失败 |
| 20 | 上下文变异：转换 glTF 磁盘 sha 变化 | 磁盘校验失败 |

均为账本级变异（不改真实文件）；第 19/20 条通过注入上下文对象模拟磁盘变化，不触碰真实 P1/glTF 文件。

## 硬边界核对

- 源文件只读；未联网；未运行原客户端；未改 `C:\Users\tk\Desktop\moxiang-study`。
- 未导入 `boss_mob01.dds` 或任何 candidate-only 文件；`import_materials=false`、`import_textures=false`；无 P2 贴图/材质资产。
- P1 的 7 个包逐文件 sha256/字节数与计划一致（`p1_baseline.unchanged=true`）；`audit_original_import.py --phase P1 --strict` PASS。
- 未导入自产美术/占位；地图占位引用 0；`formal_import_admitted=false`、`staging_only=true`、`runtime_claims=0`。
- 未改 GUI 编辑器窗口/关卡/相机；全部 UE 步骤为 headless `UnrealEditor-Cmd.exe`，无可见窗口；未关闭人正开着的编辑器（pid 16696）。
- 证据覆盖与盲区按 gotcha #156 如实列出（见下）。

## 输入与盲区（未证 holdout，7 条）

输入：固定源 `boss_01.mod` + 4 ANM（sha 见账本 `conversion.animations[].source_sha256`）；`source-manifest.json` sha `8da28742...`；计划 sha `5655b907...`；导出器 sha `2c8a6f18...`；引擎版本 `5.8.4-58902052+++UE5+Release-5.8`。

未证/盲区（对应账本 `holdouts` 全部 `status=holdout`、`imported=false`）：
1. `P2_01_material_binding_unproven`：41 槽全部为引擎默认占位 `WorldGridMaterial`，原始材质绑定未证；未导入材质。
2. `P2_01_texture_binding_unproven_candidate_excluded`：candidate-only `boss_mob01.dds` 被排除，未导入任何贴图。
3. `P2_01_animation_runtime_unproven`：读回只证明资产数据与源 glTF 在 16 个采样点（容差内）一致，不证明运行时动画状态机/玩法语义。
4. `P2_01_skin_weights_runtime_unproven`：蒙皮统计来自源 glTF；UE Python API 不暴露 UE 侧权重读回（`skinning_api_note`），且不验证运行时变形外观。
5. `P2_01_diagnostic_camera_not_original_camera`：诊断相机仅为观察用，不代表原版相机/FOV/身高。
6. `P2_01_mesh_fidelity_not_pixel_verified`：不验证动画压缩/帧数量化后的像素级外观。
7. `P2_01_staging_only_not_formal_import`：本卡仅是隔离 staging 样张，不是正式导入资格。

其他覆盖面限制：未做可见截图/可见画面验证（无 GUI 交互，地图外观未目视确认）；`Content/Maps/OriginalClient/*.umap` 与 `Content/OriginalClient/P2/*.uasset` 按 `.gitignore` 不入库（可从 `Tools/original_import/p2_character.py --convert/--import/--readback/--map` 复现，但当前工作区外的克隆需重跑全流程才能得到同样磁盘状态；账本哈希在文件缺失时 `--check` 会拒绝通过）；`--readback` 的样本时间点为 0/首 key/中点/末点，不是逐帧全量比对；`audit_data.py` 的 1 行输入哈希差异属于兰州地图重建载荷、与 P2 无关（本次未改动）。

## 如何复现（工作区已有磁盘状态时）

```
py Tools/original_import/p2_character.py --check        # 账本与磁盘全量交叉校验
py Tools/original_import/p2_character.py --self-test    # 20 条负例
py Tools/audit_original_import.py --phase P1 --strict   # P1 回归
```

从零重建（会覆盖本卡 staging 输出，不触碰 P1）：

```
py Tools/original_import/p2_character.py --convert
py Tools/original_import/p2_character.py --import
py Tools/original_import/p2_character.py --readback
py Tools/original_import/p2_character.py --map
py Tools/original_import/p2_character.py --assemble
```

注意：`--import` 要求目标目录为空、`--map` 拒绝覆盖已存在 umap；需先清理本卡自产 staging 包/umap（`Content/OriginalClient/P2/boss01_sample/`、`Content/Maps/OriginalClient/L_OriginalClient_P2Character.umap`）且不得触碰 P1。
