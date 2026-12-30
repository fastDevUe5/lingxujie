# LXJ-713（P1-06）报告：boss01 回归 / 批处理协议 / P1 阶段总门

- 日期：2026-12-30
- 任务卡：`Docs/tasks/LXJ-713-p1-stage-gate.md`
- 阶段：P1（原作客户端分阶段复刻计划 §5）
- 状态：通过（文件账本与只读读回证据齐全，staging_only / formal_import_admitted=false 保留）

## 1. 结论（实测输出）

```
py Tools/audit_original_import.py --phase P1 --strict
ORIGINAL_IMPORT_P1: SELF-TEST 33 false promotions rejected
ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0
exit=0
```

```
py Tools/audit_original_import.py --manifest-only
ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0
ORIGINAL_IMPORT_P1: SELF-TEST 15 false promotions rejected
exit=0

py Tools/lxj696_convert.py
LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.000s deterministic=True png=512x512
exit=0

py Tools/original_import/import_ue.py --verify-existing
P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0
exit=0

py Tools/original_import/readback_native.py --verify-existing
P1_NATIVE_READBACK: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0
exit=0

py Tools/original_import/gates_p1.py --check
P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0
exit=0

py Tools/original_import/audit_p1_gates.py --all
P1_GATES_AUDIT: SELF-TEST 12 false promotions rejected
P1_GATES_AUDIT: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0
exit=0
```

## 2. 官方机制与源码出处

| 用途 | 官方机制 / API | 源码出处 |
| --- | --- | --- |
| 隐藏 headless 资产导入 | `UnrealEditor-Cmd.exe -run=pythonscript -unattended -nop4 -nosplash -nullrhi -NoSound` | `Classes/Engine/Commandlets/...`；实际调用见 `Tools/original_import/import_ue.py` 拼装；`Assets/OriginalClient/manifests/ue-import-ledger.json` 记录 `launcher=UnrealEditor-Cmd.exe`、`commandlet=pythonscript`、`headless=true`、`visible_window=false` |
| 编程式导入任务 | `unreal.AssetImportTask`（`Filename`、`DestinationPath`、`bReplaceExisting`、`bAutomated`、`bSave`、`Options`） | `Engine/Source/Editor/UnrealEd/Public/AssetImportTask.h:25`（class），`:36` Filename，`:40` DestinationPath，`:48` bReplaceExisting，`:56` bAutomated，`:60` bSave |
| 导入管线覆盖 | `unreal.InterchangePipelineStackOverride`（`OverridePipelines`）经 `AssetImportTask.Options` 传入 | `Engine/Source/Developer/AssetTools/Private/AssetTools.cpp:3954-3958`（`Cast<UInterchangePipelineStackOverride>(Params.AssetImportTask->Options)`，把 `OverridePipelines` 加入 `ImportAssetParameters.OverridePipelines`） |
| 通用导入管线 | `UInterchangeGenericAssetsPipeline`（`MeshPipeline`/`AnimationPipeline`/`MaterialPipeline`） | `Engine/Plugins/Interchange/Runtime/Source/Pipelines/Public/InterchangeGenericAssetsPipeline.h:42`（class），`:97/:101/:105` 三个子管线成员 |
| 材质/贴图不导入 | `UInterchangeGenericMaterialPipeline::bImportMaterials` 默认 true，P1 显式 false；`bImportTextures` 同 | `.../InterchangeGenericMaterialPipeline.h:62`（class），`:85` `bool bImportMaterials = true;` |
| 只读读回骨骼名 | `unreal.Skeleton.get_reference_pose` → `unreal.AnimPoseExtensions.get_bone_names` | `AnimPose.h:181`（`GetBoneNames` ScriptMethod）；`Skeleton.h` 的 `GetReferencePose` ScriptMethod |
| 只读读回父子/根骨 | `USkeletalMeshEditorSubsystem.get_bone_parent` / `get_bone_children`（仅对参考姿态真实骨名调用） | `Engine/Source/Editor/SkeletalMeshEditor/Public/SkeletalMeshEditorSubsystem.h:234/:242` |
| 只读读回资产身份 | `unreal.SkeletalMesh` / `Skeleton` / `AnimSequence` / `PhysicsAsset` 属性只读访问；材质槽 `Materials`、`SkeletalMeshSocket` 绑定 | `SkeletalMesh.h:3634/:3642/:3645`；`Skeleton.h:295`；`AnimSequence.h:1426/:171`；见 `ue-native-readback.json` 的 `engine`、`tools` 字段 |
| 动画轨名计数 | `unreal.AnimationBlueprintLibrary` 注册为 `AnimationLibrary`：`get_animation_track_names` | `AnimationBlueprintLibrary.h:80` |

官方路径依据：AGENTS.md 硬约束 0（引擎源码 → 官方文档 → 实测）与批量资产规则（>12 条资产或整域导入先在编辑器内 ≤12 pilot，全量走官方 `UnrealEditor-Cmd.exe -run=pythonscript`，关闭 GUI 编辑器）。本阶段 0 个资产由 GUI 编辑器保存、0 个原客户端进程启动、0 次网络访问。

## 3. 逐门断言与计数（文件账本交叉校验）

总门实现：`Tools/original_import/stage_gate_p1.py`（`audit_p1`，只读；`--phase P1 [--strict]` 入口在 `Tools/audit_original_import.py`）。固定输入：
`source-manifest.json`（21 源 / 2 根 / 1 candidate-only / 0 unresolved）、`conversion-ledger.json`（2 job × 2 run）、`ue-import-ledger.json`（2 job / 7 包）、`ue-native-readback.json`（7 身份 / 2 provenance）、`p1-gate-ledger.json`（6 门）、`p1-stage-gate.json`（本卡记录）、`Saved/LXJ696/conversion.json`（boss01 回归）。

| 断言组 | 关键断言 | 实测 |
| --- | --- | --- |
| 1 固定源 | 21 verified sources、2 roots、candidate-only 1（`boss_mob01.dds`）、unresolved 0；`--manifest-only` 15 负例 | PASS |
| 2 确定性转换 | 2 job 各 2 run；4 输出（gltf/bin × 2）逐字节一致；`isolated_run_dirs` 为 2 个不同目录；`same_output_basename` 等于 job.output_basename；staging_only=true、formal_import_admitted=false；`m_donew_base` 保留 `anim_zero_tracks_unproven` 标志与 holdout；candidate dds 不在输入 | PASS（deterministic=2/2） |
| 3 官方 headless 导入 | 2 job、7 包 ≤ 12；engine.headless=true、visible_window=false、commandlet=pythonscript、launcher=UnrealEditor-Cmd.exe；policy 禁止覆盖/禁止 candidate-only/禁止自产或占位正式化；每 job provenance_ok=true、readback clean、staging_only=true、formal_import_admitted=false | PASS（imported=7） |
| 4 原生只读读回 | 7 个包身份 7/7；2 job provenance_checked 9 项全 true（conversion gltf/bin sha、fixed_sources、candidate_only_excluded、4 个 ledger sha 等）；slot/skeleton/animation mapping；runtime_claims=0；staging holdout 保留；材质槽记录 `importer_default_placeholder_not_original_material` 且 original_material_binding_proven=false | PASS（identity=7/7、provenance=2/2、slot=2/2、skeleton=2/2、animation=1/1） |
| 5 holdout/staging/owner 门 | 6 门全 PASS；计数 formal_semantics=9、staging_only=4、holdout_ac=3、holdout_not_formal=13、owner_required=10、runtime_claims=0、placeholder_or_self_made_formal=0；A09/A11/C04 均为 blocked_with_explicit_holdout；B01–B10 owner_decision_pending=10 且 runtime_permitted=false；candidate-only 在 conversion/import/readback 输入均为 0；`m_donew_base=anim_zero_tracks_unproven` | PASS |
| 6 boss01 回归 | `Saved/LXJ696/conversion.json` status=PASS、deterministic=true、repeat_export_hashes_match=true；gltf/bin sha 与 byte size 与 P1-02 转换输出一致；`p1-stage-gate.json` 的 boss01_regression 与 LXJ696 账本逐字段一致（joints=66、mesh_blocks=16、primitives=41、verts=4205、tris=1710、materials=41、animation=boss01_stand、channels=52、targets=45、duration_s=2.0） | PASS |
| 7 跨账本链 | conversion/import/readback 的 job 集合一致；gltf sha/path、bin sha/path、fixed_sources（path/role/sha/size）三者一致；ue_target_path=`/Game/OriginalClient/P1/<job>`、content_dir=`Content/OriginalClient/P1/<job>`；每个包 uasset 路径位于隔离目录；读回 before/after 包 sha 与导入账本一致 | PASS |
| 8 正式语义记账 | formal_import_admitted 计数（账本顶层 + 每 job）计入 unproven_formal_assets=0；placeholder_refs=0（原创材质绑定未被声称）；candidate-only 未正式准入 | PASS |
| 9 阶段记录账本 | `p1-stage-gate.json`：stage=P1/task=LXJ-713；policy 6 项；batch_protocol；boss01_regression；stage_gate 数值与重算一致；holdouts；owner；negative_selftest_cases=33 | PASS |

### 阶段总门自检负例（33 条假通过全部被拒）

- manifest（2）：candidate admitted；source count tampered。
- conversion（6）：candidate dds added to inputs；determinism broken；staging_only cleared；job formal admitted；top formal admitted；zero-track holdout dropped。
- import（7）：package count tampered；pilot over 12 packages；headless disabled；visible window；overwrite allowed；job formal admitted；provenance broken。
- readback（4）：identity failed；runtime claims raised；placeholder counted original；save allowed。
- gate ledger（3）：verdict flipped；holdout A09 promoted；owner pending cleared。
- regression / cross（4）：LXJ696 deterministic false；LXJ696 sha mismatch；cross-ledger gltf sha drift；cross-ledger fixed sources drift。
- stage gate record（7）：batch threshold lowered；batch full run claimed without trigger；batch GUI batch save claimed；boss01 deterministic false；policy formal admitted；self-made asset admitted；pilot packages inflated。

每条负例由 `run_negative_selftest` 深拷贝账本、施加单一变异后调用 `audit_p1` 断言必须出现对应错误串；任何未拒绝或错误规则不触发即失败退出 1。

## 4. boss01 回归证据

命令 `py Tools/lxj696_convert.py` 每次重新生成 `Assets/Moxiang/ue_import/LXJ696/boss01_stand.gltf/.bin` 并写 `Saved/LXJ696/conversion.json`：

- status=PASS；deterministic=True；repeat_export_hashes_match=True
- gltf sha256=`1351095f1aec30448de1999ea7685c70acd684194ffa6b3737d8f551abb85f38`，bytes=105662
- bin sha256=`918b52644e9b352bd94ffeff2c12c7e55be363f23139c2636ddbcd1a491236de`，bytes=165784
- bones(joints)=66，mesh_blocks=16，primitives=41，verts=4205，tris=1710，materials=41，animation=boss01_stand，channels=52，targets=45，duration=2.0s
- 与 P1-02 转换账本中 `boss01_stand` 的 gltf/bin sha 与 byte size 完全一致（总门第 6、7 组断言）。

## 5. 批处理协议记录

- 规则来源：`AGENTS.md` 批量资产规则（LXJ-464 实测）+ `Docs/plans/original-client-replica-plan.md` §5.4。
- 本次实测：P1 共 2 job、7 个生成资产包（≤12），**未触发**全量批处理；`editor_gui_batch_save=false`、`headless_cmd=true`、`full_run_triggered=false`。
- 导入与读回均通过 `UnrealEditor-Cmd.exe -run=pythonscript -unattended -nop4 -nosplash -nullrhi -NoSound`（隐藏窗口）；若未来 >12 条或整域导入，按规则对全量生成物走官方 headless commandlet，绝不用 GUI 编辑器批量保存。
- 记录位置：`Assets/OriginalClient/manifests/p1-stage-gate.json` 的 `batch_protocol` 字段；总门第 9 组逐字段断言（阈值 12、pilot_jobs=2、pilot_packages=7、pilot_packages 与导入账本包数一致等）。
- 读回中 `boss01_stand_Anim` 的 track_count=52 来自 `unreal.AnimationLibrary.get_animation_track_names`（只读）；`m_donew_base` 无 AnimSequence（`ue_anim_sequence_count=0`），保留 `anim_zero_tracks_unproven` 不作运行时结论。

## 6. 输入清单与盲区

- 只读输入：`Assets/OriginalClient/manifests/*.json`（含本次新增 `p1-stage-gate.json` 与 schema）、`Saved/LXJ696/conversion.json`、`Assets/Moxiang/ue_import/LXJ696/*`、`Content/OriginalClient/P1/**`（仅 sha/只读检查，不改写）。
- 盲区（与 `p1-stage-gate.json` 的 `blind_spots` 一致）：
  - 不验证运行时玩法语义（`runtime_claims=0`）；
  - 不验证 UE 之外的客户端行为；
  - 不验证 21 源中未转换的其余 19 源；
  - 不覆盖 B01–B10 owner 决策（needs_owner 非阻塞）；
  - 不验证 staging 资产的玩法可用性；
  - `m_donew_base` 0 tracks 保留 `anim_zero_tracks_unproven`；
  - `boss01_stand` 动画运行时未证；
  - 材质槽为 importer 默认占位，`original_material_binding_proven=false`；
  - candidate-only `boss_mob01.dds` 未进入转换/导入/读回输入。

## 7. 硬约束核对

- 未联网；未运行原客户端/官方服；未绕过反作弊。
- 固定源 21 源/2 根未改；candidate-only 未导入。
- 未删除/迁移/覆盖方块工程验证资产；未改动 `Content/` 下既有资产；P1 仅既有 7 个 staging 包（只读校验），未新增导入、未重写、未生成替代资产。
- 未归一化零权重，未删除 `BLK-002`。
- staging_only / formal_import_admitted=false / holdout 全部保留；B01–B10 保持 `needs_owner` 非阻塞。
- 未打开可见 GUI 编辑器，未做 GUI 批量保存。

## 8. 变更文件

- `Tools/original_import/stage_gate_p1.py`（新增阶段总门审计，含 33 条负例自检）
- `Tools/audit_original_import.py`（`--phase P1 [--strict]` 接入总门；保留 `--manifest-only` 15 负例）
- `Assets/OriginalClient/manifests/p1-stage-gate.json` + `p1-stage-gate.schema.json`（新增本卡记录账本）
- 本报告 `Docs/reports/LXJ-713-p1-stage-report.md`
