# LXJ-710（P1-03）官方 UE headless 隔离导入 pilot 与 provenance — 报告

日期：2026-12-30
阶段：P1 确定性导入管线
证据等级：headless 导入、包清单与读回为 `measured`（来自真实 `UnrealEditor-Cmd.exe` 日志与读回 JSON）；转换/账本哈希为 `reproduced`。仅 staging，`formal_import_admitted=false`。

## 结论

用 UE 5.8.4 官方 `AssetImportTask` + `InterchangeGenericAssetsPipeline`（`InterchangePipelineStackOverride`）在隐藏的 `UnrealEditor-Cmd.exe -run=pythonscript` 中导入 P1-02 的 2 个 staging job。官方进程 `exit=0`，在隔离路径 `/Game/OriginalClient/P1/` 生成 **7 个原生资产包**（pilot 上限 12）：`boss01_stand` 生成 4 个（Skeleton / SkeletalMesh / PhysicsAsset / AnimSequence），`m_donew_base` 生成 3 个（Skeleton / SkeletalMesh / PhysicsAsset）。两个 job 的只读读回成功 2/2，来源哈希、转换链、工具与日志证据一致；未导入贴图或材质资产，未写入任何自产/占位物。`m_donew` 的 0 条轨道仍标为未证语义。

## 官方机制、源码位置与现状差距

- 官方导入任务：`UAssetImportTask`（`Engine/Source/Editor/UnrealEd/Public/AssetImportTask.h:25`；`bReplaceExistingSettings` 在 `:52`，`Options` 在 `:72`，`ImportedObjectPaths` 在 `:93`）。由 `AssetTools.import_asset_tasks([task])` 在 headless editor 中执行；任务的 `destination_path` / `destination_name` 限定在 `/Game/OriginalClient/P1/<job>`。
- 官方 Interchange 管线：`UInterchangeGenericAssetsPipeline : public UInterchangePipelineBase`（`Engine/Plugins/Interchange/Runtime/Source/Pipelines/Public/InterchangeGenericAssetsPipeline.h:42`）；以 `unreal.InterchangePipelineStackOverride.add_pipeline(pipeline)` 将其放入任务的 `options`。公开属性名按本机 5.8.4 的 Python API 实际校验后设置；不存在的旧属性名（如 `b_import_skeletal_meshes`、`texture_pipeline`）已被实测拒绝并修正。
- 与现状的差距：P1-02 只产出 staging glTF/bin，没有任何 UE 原生资产；本卡补上官方导入、隐藏 commandlet、原生包读回和 provenance 账本。仍没有运行时加载/动画播放，也不把转换器的 glTF 统计当作 UE 读回事实。

## 输入与 provenance

- 转换账本：`Assets/OriginalClient/manifests/conversion-ledger.json`，SHA-256 `660de14b7c7a54b5e3e13b549d13e4988237384b6c090f2c8cfc7311bc78c613`
- 转换计划：`Assets/OriginalClient/manifests/conversion-plan.json`，`a652654fd343da831449b3a12271945109430530334f756b6f400cc974d82eb8`
- 固定源 manifest：`Assets/OriginalClient/manifests/source-manifest.json`，`8da28742a69bb716b318321e2f59de9887863d1eb8df6910b9c40719b88770a2`
- 导入计划：`Assets/OriginalClient/manifests/ue-import-plan.json`，`53513fa97efc896028cb404e29e47f74eae241a3a47710a9489258ac880bf5c6`
- 包装器：`Tools/original_import/import_ue.py`，`29dda7ba2e753a722d11f7290eab9682e4e1ffb9036625c8f1f044629120070a`
- 官方 Python 导入脚本：`Tools/original_import/ue_pilot_import.py`，`e4317a693e382174c1e09ab00706755f6189ef591501372c78ac5542d46097de`
- 引擎：`5.8.4-58902052+++UE5+Release-5.8`；命令：`UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/original_import/ue_pilot_import.py -unattended -nop4 -nosplash -nullrhi -NoSound`
- 证据：`Saved/OriginalClient/p1-03/run-spec.json`、`import-output.json`、`ue/stdout.txt`、`ue/stderr.txt`、`ue/ue_pilot.log`；均登记在 `Assets/OriginalClient/manifests/ue-import-ledger.json`。

## 实际验收输出

```bash
py Tools/original_import/import_ue.py --verify-existing
# P1_UE_IMPORT: VERIFY existing official headless output (no re-import)
# P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0
# P1_UE_IMPORT: ledger=Assets/OriginalClient/manifests/ue-import-ledger.json assets=7

py Tools/original_import/audit_ue_import.py --all
# P1_UE_IMPORT_AUDIT: SELF-TEST 12 false claims rejected
# P1_UE_IMPORT_AUDIT: PASS jobs=2 imported_assets=7<=12 readback=2/2 provenance_ok=2/2 staging_only=2/2 formal_import_admitted=0
# P1_UE_IMPORT_AUDIT: schema=closed evidence=hash-verified package_files=7

py Tools/original_import/audit_conversion.py --all
# P1_CONVERSION_AUDIT: SELF-TEST 12 false claims rejected
# P1_CONVERSION_AUDIT: PASS jobs=2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0

py Tools/lxj696_convert.py
# LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.000s deterministic=True png=512x512

py Tools/preflight.py
# PREFLIGHT: ready
```

> 验收命令校正：`--pilot` 会重新执行官方 headless 导入（当前资产已存在时不作为幂等复查入口）；首次真实导入已由 `py Tools/original_import/import_ue.py --pilot` 完成，日志命中 `P1_UE_PILOT: P1_UE_IMPORT_RUN: OK jobs=2 assets=7`、`exit=0`。之后用只读的 `--verify-existing` 复算 provenance 并重写账本，输出上面的 PASS；未覆盖/重导已有资产。任务卡验收命令已同步改为 `--verify-existing` 并保留首次导入记录。

## 官方导入日志（实测）

- `Saved/OriginalClient/p1-03/ue/ue_pilot.log:1934`：`[LingXuJie] P1_UE_PILOT: importing .../boss01_stand.gltf -> /Game/OriginalClient/P1/boss01_stand`
- `:1936` / `:1945`：`LogInterchangeEngine: Display: Interchange start importing source ...` / `Interchange import completed ...`
- `:1964`：`[LingXuJie] P1_UE_PILOT: job boss01_stand imported_assets=4 imported_object_paths=4`
- `:1965`：`[LingXuJie] P1_UE_PILOT: importing .../m_donew.gltf -> /Game/OriginalClient/P1/m_donew_base`
- `:1967` / `:1971`：Interchange 开始/完成 `m_donew.gltf`
- `:1984`：`[LingXuJie] P1_UE_PILOT: job m_donew_base imported_assets=3 imported_object_paths=3`
- `:1985`：`[LingXuJie] P1_UE_PILOT: P1_UE_IMPORT_RUN: OK jobs=2 assets=7`
- `:1991`：`Execution of commandlet took: 2.14 seconds`；完整日志没有导入 Error/Warning Summary 失败项。

## 实际生成的原生资产包与读回事实（7 个）

| job | 包路径（`/Game/OriginalClient/P1/...`） | 原生类 | 读回事实 |
|---|---|---|---|
| `boss01_stand` | `boss01_stand/boss01_stand_Skeleton` | `Skeleton` | `bone_count=66` |
| `boss01_stand` | `boss01_stand/boss01_stand` | `SkeletalMesh` | `skeleton_path` 指向该 job 的 Skeleton；`material_slots=41`、`bound_material_slots=41`；41 个绑定均为引擎自带 `/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial` |
| `boss01_stand` | `boss01_stand/boss01_stand_PhysicsAsset` | `PhysicsAsset` | 由官方导入器生成并保存的包 |
| `boss01_stand` | `boss01_stand/boss01_stand_Anim` | `AnimSequence` | `sequence_length=2.0` |
| `m_donew_base` | `m_donew_base/m_donew_Skeleton` | `Skeleton` | `bone_count=2` |
| `m_donew_base` | `m_donew_base/m_donew` | `SkeletalMesh` | `skeleton_path` 指向该 job 的 Skeleton；`material_slots=4`、`bound_material_slots=4`；4 个绑定均为 `WorldGridMaterial.WorldGridMaterial` |
| `m_donew_base` | `m_donew_base/m_donew_PhysicsAsset` | `PhysicsAsset` | 由官方导入器生成并保存的包 |

- `import_materials=false`、`import_textures=false`：没有材质或贴图资产包；`WorldGridMaterial` 是 UE 自带默认材质绑定，不是自产/占位材质资产，也不是 `/Game/` 导入物。没有 AnimSequence 属于 `m_donew_base`，其 `anim_zero_tracks_unproven` 语义保持不变。
- 两个 job 的 `formal_import_admitted=false`、`staging_only=true`；`candidate_only` 未进入输入；目标根只含上述 `P1/` 资产。

## 审计覆盖

`audit_ue_import.py --all` 拒绝 12 个假通过负例，覆盖：导入计划/转换链/工具哈希篡改、输入路径与目标越界、candidate/自产物注入、包数超过 12、读回缺失、失败 job 伪造 PASS、staging/formal 篡改、旧资产覆盖、日志/证据缺项等；对成功账本独立复算证据文件哈希、plan/ledger 闭集 schema、package 清单与源链。结果：`SELF-TEST 12 false claims rejected`、`schema=closed evidence=hash-verified package_files=7`。

## 偏差、过程证据与限制

1. **官方 5.8.4 属性名差异**：前两次 `--pilot` 分别因旧属性名 `b_import_skeletal_meshes`、`texture_pipeline` 被官方 API 拒绝（无资产写入）；直接读引擎头文件与本机 Python API 后改为有效属性，第三次成功。失败证据归档在 `Saved/AgentScratch/p1-03_failed_property_0/` 等目录，未删改。
2. **默认材质误判**：首次成功后旧包装器把 `WorldGridMaterial` 默认绑定误列为“生成/默认材质违规”；按 `import_materials=false` 的真实官方行为修正为：每槽必须有绑定，且只允许引擎自带 `WorldGridMaterial`，任何 `/Game/` 或自产物绑定才失败。修正后 `--verify-existing` 通过，未重新导入资产。
3. **日志警告**：`Saved/Logs/LingXuJie_2.log` 曾有两条 `Object SoftObjectPath` 找不到警告，已定位为 `Saved/AgentScratch/p1-03_probe2.py` 对官方 override 的 `SoftObjectPath` 数组做 `str()` 的临时探针触发，不是生产导入；在生产 `ue_pilot.log` 中无此警告。`py Tools/log_scan.py` 现为 0 问题（解释性 allowlist 条目），`preflight` 为 ready。

## 盲区（不宣称）

- 只验证 2 个 staging job、7 个包；不覆盖其余固定源、贴图/MOD 全量、CHX、UI、场景、音频或 P1 阶段总门。
- 不证明骨骼/槽位/动画映射在运行时的最终语义；不证明蒙皮权重 BLK-002、动画播放、材质外观或与原客户端的逐像素一致性。
- `m_donew_base` 无 AnimSequence，`m_donew` ANM 0 轨道仍为未证；不把无轨道写成动画已证。
- 不提高任何 P0 合同状态，不改变 holdout、A09/A11/C02/C03/C04/A12 或 B 类 `needs_owner`。

## 下一步

P1-04（LXJ-711）：在 P1-03 稳定 provenance 基础上，对已选 clean 源执行剩余通用化只读读回与映射验证；保持 pilot 规模、staging/holdout、只读读回与 fail-closed，不把未证语义提升。随后按计划继续 P1-05、P1-06，直到阶段门通过或真实 blocked。
