# LXJ-711 报告：P1-04 UE 原生资产只读读回与映射验证

- 日期：2026-12-30
- 阶段：P1（确定性导入管线），卡 `Docs/tasks/LXJ-711-p1-native-readback.md`
- 基线：P1-03 / LXJ-710 提交 `a9c2962a`
- 结论：**PASS（staging_only / runtime_claims=0）**。7 包在官方 headless `UnrealEditor-Cmd.exe` 中只重新打开、只读读回，身份/类/对象路径、账本 provenance、Skeleton/slot/AnimSequence 事实均与 P1-02 glTF 合同及 P1-03 导入账本对账一致；未导入、未保存、未修改任何包。

## 1. 交付物

| 文件 | 作用 | SHA-256（本次） |
| --- | --- | --- |
| `Tools/original_import/readback_native.py` | 读回包装器：`--pilot` / `--verify-existing`；组装 run-spec、调用官方 headless 进程、对照导入账本与磁盘、写读回账本 | `2ea9dadce203f04a71f17c43136529706087fc5783874a9b0fe9e6a8e494b63b` |
| `Tools/original_import/ue_native_readback.py` | 在 `UnrealEditor-Cmd.exe -run=pythonscript` 内运行的只读 UE 脚本（AssetRegistry 枚举 → `load_asset` → API 读回；不调用导入/保存 API） | `38a82232d24e7c7d9b25309431531f4736ba58f96e9d6be76ef591412efb4e1c` |
| `Tools/original_import/audit_native_readback.py` | 独立审计：闭合 schema 校验、文件/账本哈希、raw 读回重算、12 个假通过负例 | `afd74c57c5647e7f2a25802dbffc41bba3fb7e420057546391c78e83e02c640b` |
| `Assets/OriginalClient/manifests/ue-native-readback.json` | 闭合读回账本（2 job / 7 包） | `e9cd2e4f261a37e4caa059a93f6eb724ed0f6e97022fbe132ad1ecb5000ae867` |
| `Assets/OriginalClient/manifests/ue-native-readback.schema.json` | 闭合 schema（`$defs`: ref / file_ref / package_row / identity / gltf_contract / job） | `e78d1d2f5353ae0dc57c83972454f5078ee3062c1582b1f9085082a15a6f5f34` |

清理：删除本次早期尝试残留的未跟踪目录 `Assets/OriginalClient/schema/`（仅含旧版 `ue-native-readback.schema.json`），schema 只保留 `Assets/OriginalClient/manifests/ue-native-readback.schema.json`。

## 2. 官方路径与合规

- 引擎源码核对（5.8.4）：`unreal.AnimationLibrary.get_animation_track_names`（`AnimationBlueprintLibrary.h:80`，`UCLASS meta ScriptName=AnimationLibrary`）；`unreal.AnimPoseExtensions.get_bone_names`（`AnimPose.h:181`）；`Skeleton.get_reference_pose`（`Skeleton.h` ScriptMethod → AnimPose）；`USkeletalMeshEditorSubsystem.get_bone_parent/get_bone_children`（`SkeletalMeshEditorSubsystem.h:234/:242`）；`Skeleton.bone_tree`（`Skeleton.h:304`）。
- Headless 命令（写入 `ue-native-readback.json` 的 `run.command`，实际执行，`visible_window=false`）：`UnrealEditor-Cmd.exe C:/Users/tk/Desktop/lingxujie/LingXuJie.uproject -run=pythonscript -script=C:/Users/tk/Desktop/lingxujie/Tools/original_import/ue_native_readback.py -unattended -nop4 -nosplash -nullrhi -NoSound -abslog=.../Saved/OriginalClient/p1-04/ue/ue_native_readback.log`。
- 只读约束：UE 脚本只做 `get_asset_registry()` 枚举 + `load_asset()` + 读属性/调纯查询 API；账本记录 `read_only=true`、`import_api_called=false`、`save_api_called=false`；不调用导入/保存 API。包装器在运行前后对 7 个 `.uasset` 做 SHA-256 对比（`packages_unchanged=true`）。

## 3. 运行证据（复跑结果）

验收命令与实际输出（2026-12-30，从仓库根执行）：

```powershell
py Tools/original_import/readback_native.py --pilot
# P1_NATIVE_READBACK: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0
# P1_NATIVE_READBACK: ledger=Assets/OriginalClient/manifests/ue-native-readback.json read_only=true packages_unchanged=true anim_track_counts=boss01_stand:52,m_donew_base:n/a

py Tools/original_import/audit_native_readback.py --all
# SELF-TEST 12 false claims rejected
# P1_NATIVE_READBACK_AUDIT: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0

py Tools/original_import/import_ue.py --verify-existing
# P1_UE_IMPORT: VERIFY existing official headless output (no re-import)
# P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0
# P1_UE_IMPORT: ledger=Assets/OriginalClient/manifests/ue-import-ledger.json assets=7

py Tools/original_import/audit_ue_import.py --all
# P1_UE_IMPORT_AUDIT: SELF-TEST 12 false claims rejected
# P1_UE_IMPORT_AUDIT: PASS jobs=2 imported_assets=7<=12 readback=2/2 provenance_ok=2/2 staging_only=2/2 formal_import_admitted=0
# P1_UE_IMPORT_AUDIT: schema=closed evidence=hash-verified package_files=7

py Tools/preflight.py
# PREFLIGHT: ready
```

证据文件（`Saved/OriginalClient/p1-04/`，随账本 `run.evidence` 记录 SHA-256；两次运行哈希一致 → 读回可复现）：

| 文件 | 字节 | SHA-256 |
| --- | --- | --- |
| `Saved/OriginalClient/p1-04/run-spec.json` | 6962 | `38b2a12385b3ee6a20c4a42bf549a4fd5b98e1d78dcf017a9359c6f52eb45be6` |
| `Saved/OriginalClient/p1-04/ue/readback-output.json` | 23112 | `fb5b16949ece8caa0b86c8d5e8859bf9b22c8c090783e53ce848f0c3965fec81` |
| `Saved/OriginalClient/p1-04/ue/stdout.txt` | 27518 | `d41c4b216df06272d4cc0506d60bf84900c7ad1bfb6148335d9983c22f6c7f93` |
| `Saved/OriginalClient/p1-04/ue/stderr.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`（空） |
| `Saved/OriginalClient/p1-04/ue/ue_native_readback.log` | 275532 | `16fdd5813ffe10c0f9bf27aed1645d61846d0905bc8437f21aee1568a8dd8de6` |

`run`：`exit_code=0`，`duration_seconds=9.8`，`headless=true`，`visible_window=false`，日志标记 `P1_NATIVE_READBACK: DONE jobs=2 packages=7`，引擎 `5.8.4-58902052+++UE5+Release-5.8`。

账本 `counts`：`jobs=2, packages=7, identity_ok=7, provenance_ok_jobs=2, slot_mapping_jobs=2, skeleton_mapping_jobs=2, animation_mapping_jobs=1, animation_jobs=1, runtime_claims=0, staging_only_jobs=2, formal_import_admitted_jobs=0`。

## 4. 读回结果（measured）

### 4.1 身份（7/7 ok）

| job | package | class | object_path |
| --- | --- | --- | --- |
| boss01_stand | `/Game/OriginalClient/P1/boss01_stand/boss01_stand` | SkeletalMesh | `.../boss01_stand.boss01_stand` |
| boss01_stand | `.../boss01_stand_Anim` | AnimSequence | `.../boss01_stand_Anim.boss01_stand_Anim` |
| boss01_stand | `.../boss01_stand_PhysicsAsset` | PhysicsAsset | `.../boss01_stand_PhysicsAsset.boss01_stand_PhysicsAsset` |
| boss01_stand | `.../boss01_stand_Skeleton` | Skeleton | `.../boss01_stand_Skeleton.boss01_stand_Skeleton` |
| m_donew_base | `/Game/OriginalClient/P1/m_donew_base/m_donew` | SkeletalMesh | `.../m_donew.m_donew` |
| m_donew_base | `.../m_donew_PhysicsAsset` | PhysicsAsset | `.../m_donew_PhysicsAsset.m_donew_PhysicsAsset` |
| m_donew_base | `.../m_donew_Skeleton` | Skeleton | `.../m_donew_Skeleton.m_donew_Skeleton` |

每包：`loaded=true`，`asset_class == measured_class`，`object_path == measured_object_path`，`ok=true`；导入账本/磁盘哈希一致。

### 4.2 Skeleton 映射（2/2 pass）

- `boss01_stand`：Skeleton `bone_tree` 数 = glTF `joint_count` = 66；参考姿态 `get_bone_names()` 66 个 = glTF `joint_names`（UE FName 用 `-` 分隔，比较时把 `-` 归一为 ` `）；mesh 骨骼名 66 个、`root_bones=['Bip01']` 与 glTF `root_joint_names` 一致；`mesh_skeleton_ref` 指向 `boss01_stand_Skeleton`；reachable_bone_count=66，`reachable_bone_set_matches_pose=true`。
- `m_donew_base`：Skeleton `bone_tree` 数 = glTF `joint_count` = 2；FName `['Bone01','Bone02']` = glTF `['Bone01','Bone 02']` 归一后一致；`root_bones=['Bone01']` 一致；mesh skeleton 引用指向 `m_donew_Skeleton`。
- 来源（记入账本 `*_source`）：`unreal.Skeleton.get_reference_pose -> unreal.AnimPoseExtensions.get_bone_names (AnimPose.h:181; Skeleton.h ScriptMethod get_reference_pose -> AnimPose)`；`USkeletalMeshEditorSubsystem.get_bone_parent/get_bone_children (SkeletalMeshEditorSubsystem.h:234/:242) called only on reference-bone names`；`Skeleton.bone_tree length (Skeleton.h:304)`。

### 4.3 Material slot 与绑定（2/2 pass）

- `boss01_stand`：41 slots，`ue_slot_names` = `boss_01_mat41` … `boss_01_mat1`（降序），与 glTF `material_names` 集合和顺序均一致（`count_matches/names_match/order_matches` 均 true）；41 个 slot 绑定全部为引擎默认占位 `/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial`；`bound_slot_count=41`；`all_bindings_engine_default_placeholder=true`；`material_binding_status=importer_default_placeholder_not_original_material`；`original_material_binding_proven=false`。
- `m_donew_base`：4 slots（`ue_slot_names` = `m_donew_mat3` … `m_donew_mat0`），与 glTF `material_names` 名称/数量/顺序一致（三项 flag 均 true）；绑定同样全部 WorldGridMaterial 占位（`bound_slot_count=4`）。
- **不把 WorldGridMaterial 说成原版材质**：P1-03 未导入贴图/材质，slot 绑定是导入器默认占位；原版材质绑定未证（见 holdout）。

### 4.4 AnimSequence 映射（1/1 pass）

- `boss01_stand`：1 个 AnimSequence（`boss01_stand_Anim`），`sequence_length=2.0` 与 glTF `animation_duration_max=2.0` 一致；`skeleton_path` 指向 `boss01_stand_Skeleton`（绑定一致）；`track_count=52` 与 glTF `animation_channels=52` 一致；`num_frames=60`，`num_keys=61`。`track_count_source`：`unreal.AnimationLibrary.get_animation_track_names (AnimationBlueprintLibrary.h:80) -> Array[Name] length`。
- `m_donew_base`：glTF `animation_count=0`，无 AnimSequence 包；`zero_animation_match=true`；0 track 的来源/语义**未证**（`anim_zero_tracks_unproven`），不得推广为运行时行为。
- `ue_track_count` 只是编辑器侧 `get_animation_track_names` 列表长度，不是播放或蒙皮验证（`anim_track_count_editor_metadata_only`）。

### 4.5 provenance 对账（2/2 pass，9 项逐项核对）

每个 job 的 `provenance_checked`（均 true）：`conversion_gltf_sha_match`、`conversion_bin_sha_match`、`fixed_sources_match_conversion_inputs`、`fixed_source_files_match_disk`、`candidate_only_excluded`、`conversion_ledger_sha_match`、`source_manifest_sha_match`、`import_plan_sha_match`、`import_ledger_sha_match`。`candidate_only`（`boss_mob01.dds`）除确认未被输入外，读回包清单中也不存在 candidate/占位包名。

## 5. 未证 / holdout（fail-closed）

- 全局 `runtime_claims=0`；所有 job `verdict="pass"` 仅表示 **staging-only 读回对账通过**，`formal_import_admitted=false`、`staging_only=true`。
- boss01_stand `not_proven`（6）：`worldgrid_placeholder_material_binding_unproven`、`runtime_skin_deformation_unproven`、`runtime_animation_playback_unproven`、`geometry_visual_fidelity_unproven`、`anim_track_count_editor_metadata_only`、`runtime_claims_not_made`。
- m_donew_base `not_proven`（7）：上述去掉 `runtime_animation_playback_unproven`、增加 `anim_zero_tracks_unproven`。
- holdout：boss01_stand 7 项（`P1_03_staging_only_not_formal_import`、`P1_03_ue_mesh_fidelity_not_pixel_verified`、`P1_02_material_binding_unproven`、`P1_02_animation_runtime_unproven`、`P1_02_skin_weights_unproven`、`P1_02_candidate_dds_excluded`、`P1_04_worldgrid_placeholder_binding_not_original_material`）；m_donew_base 6 项（同上但 `P1_02_anim_zero_tracks_unproven` 代替 animation_runtime，另含 `P1_04_worldgrid_placeholder_binding_not_original_material`）。
- 盲区：不证明运行时蒙皮/动画播放/碰撞/材质观感；`WorldGridMaterial` 是默认占位而非原版材质；m_donew 0 track 来源未证；不验证 A09 HFL、A11 UI、C02/C03 staging、A12 事件、C04 相机、B 类运行时语义；不证明原客户端消费公式。A09/A11/C02/C03/A12/C04/B01-B10 仍 fail-closed（P1-05 覆盖）。

## 6. 审计与假通过负例（12/12 拒绝）

`audit_native_readback.py --all` 在真实账本上先校验通过，再对 12 个 mutated deep-copy 假账本逐一断言必须报出对应错误：

1. `staging promoted to formal` → 期望含 `formal_import_admitted`
2. `runtime claim injected` → `runtime_claims`
3. `visible GUI window claimed` → `visible_window`
4. `package cap exceeded`（13）→ `max_generated_asset_packages`
5. `candidate-only package injected`（包名换 `boss_mob01`）→ `forbidden`
6. `gltf hash tampered` → `gltf sha256 mismatch`
7. `wrapper tool hash tampered` → `wrapper tool hash mismatch`
8. `package changed between before and after` → `before/after`
9. `UE root bone falsified` → `ue_root_bones`
10. `animation track count faked to zero` → `track_count`
11. `zero-track holdout removed` → `holdout`
12. `placeholder slot binding relabelled as self-made material` → `placeholder`

审计还校验：闭合 schema（`additionalProperties=false` + `$defs`）、所有引用文件/账本 SHA-256 与磁盘一致、包装器与 UE 脚本工具哈希、run/evidence 路径与日志标记、`headless` 命令 token（含 `-unattended -nop4 -nosplash -nullrhi -NoSound`）、原始 UE `readback-output.json` 与 glTF 合同重算比对（骨骼名/根骨/slot 名/绑定/track 数/长度）、staging/formal/candidate/package 上限（12）。

## 7. 限制与合规声明

- 无联网、无运行原客户端、无反作弊绕过、无可见编辑器窗口；仅官方 `UnrealEditor-Cmd.exe` headless。
- 未重新导入、未覆盖/保存/修改 7 包；未生成替代资产；未导入贴图/材质；未删/迁移方块验证资产。
- 本卡未触及 `Content` 之外的任何方块工程验证资产；`Saved/` 下只留证据草稿（不入库）。
- 版权：来源清单登记不等于法律意见；不得对外承诺“法律零风险”。
