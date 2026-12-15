# 任务卡：LXJ-466（map_rebuild · 17 号图 UE 导入与几何验证关卡）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（Interchange 官方导入 + UE 读回）。
> 状态：`done`（2026-12-15 完成：pilot 12/12、commandlet 106/106、verify/幂等/关卡读回 PASS；结果见末节）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`0c23d3e`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-465（数据侧）；做 17 号图 **UE 导入 / 读回 / 几何验证关卡**。不含材质/贴图绑定、17 灯复刻、摆件、碰撞、玩法。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION / `Docs/MAP-IMPORT-17.md`。

## 唯一目标

用官方 Interchange 把 17 号图的 105 个 STM 材质桶 glTF + `terrain.gltf`（`Saved/ReplicaMap/17/`，单位先按 glTF 规范修为米）
导入为 `/Game/Replica/Map/17/` 下 106 个 `UStaticMesh`（不创建任何材质资产）；用官方 `StaticMeshDescription` 读回逐条证明
与 glTF 源一致（UE 位置=(x,z,y)×100 cm、顶点/三角、UV 源值不变、三角角序=源索引顺序、材质槽名、顶色 API 口径），
先 12 条 pilot（11 桶 + terrain）再全量 106 条，重复导入不新增/不改写；新建并保存几何验证关卡
`/Game/Maps/L_ReplicaMap17`（106 个 StaticMeshActor identity + Sun/SkyLight/SkyAtmosphere 三个验证光照）；
同时把已失效的旧 `audit_data.py` 迁移为固定载荷数据门禁。

## 先读

- `Docs/workflow/current.json`、本卡。
- `Docs/MAP-REBUILD-17.md`（数据侧输入/产物/坐标契约/盲区）、`Docs/MAP-RECONSTRUCTION-SOP.md`、`Docs/SKILL-MAP-RECON.md` §1b。
- `Docs/tasks/LXJ-464-character-model-import.md`（已验证的官方 Interchange 路线、override pipeline、commandlet 批量规则）。
- 引擎源码（只读）：
  - `Engine/Plugins/Interchange/Runtime/Source/Import/Private/Gltf/InterchangeGltfPrivate.h:24` `GltfUnitConversionMultiplier = 100.f`；
    `InterchangeGltfMesh.cpp:142/318` `MeshFactory.SetUniformScale(...)`（glTF 米 → UE 厘米）。
  - `InterchangeGltfTranslator.cpp:554-557` 轴矩阵 (x,z,y)；`Parsers/GLTFCore/Private/GLTFMeshFactory.cpp:417-437` 每个 POSITION 建顶点、
    `:524/:676-685` 镜像矩阵下三角角序反向（**实测：静态网格导入未触发该分支，角序=源索引顺序；见下**）、`:715` UV 原值、
    `:720-723` 顶点色 sRGB→linear、`:545-591` 缺法线生成平面法线、
    `:658-664` 缺 UV 补零。
  - `Parsers/GLTFCore/Private/GLTF/GLTFAsset.cpp:32` 与 `Runtime/Interchange/Core/Private/InterchangeHelper.cpp:58-99` 名称 sanitize。
  - `Pipelines/Public/InterchangeGenericMeshPipeline.h:134` `bBuildNanite` 默认 true、`:102` `bCollision` 默认 true；
    `Pipelines/Private/InterchangeGenericAssetsPipeline.cpp:1911-1960` `use_source_name_for_asset`。
  - 读回 API：`Runtime/Engine/Classes/Engine/StaticMesh.h:1627` `GetMeshDescription`；`Runtime/StaticMeshDescription/Public/StaticMeshDescription.h:45-46` `GetVertexInstanceUV`。
  - 关卡：`Engine/Source/Editor/LevelEditor/Public/LevelEditorSubsystem.h:146/157/166/173/197`（NewLevel/LoadLevel/SaveCurrentLevel/GetCurrentLevel）。

## 输入与分母

- LXJ-465 产物（只读，先复核）：`Saved/ReplicaMap/17/` 里 `ledger.json` + 115 个输出（共 116 文件）。
- 106 个 glTF = 105 个 `stm/stm_material_###.gltf`（每桶 1 个材质槽；合计 124,397 个 POSITION / 64,743 三角）
  + `terrain.gltf`（263,169 顶点 / 524,288 三角；无法线/UV/材质）。全部桶有 NORMAL/TEXCOORD_0/COLOR_0。
- 计量约定：glTF 2.0 单位是米，`GltfUnitConversionMultiplier=100`（源码见上）；**本卡先修 LXJ-465 的 glTF 单位**：
  POSITION = client cm × 0.01（坐标系不变：(clientX, clientHeight, -clientZ)×0.01；**LXJ-465 的 STM 分支漏了 Z 取反，
  与 terrain/旧管线差一个镜像轴，本卡一并修**），STM 法线随 Z 取反，UV/索引/颜色不变；
  重跑 `replica_map_convert.py --verify` 并更新 `Docs/MAP-REBUILD-17.md` 的契约与 `LEDGER_SHA256`。
  UE 导入后应落成 UE=(clientX, -clientZ, clientHeight) cm（与旧管线/研究账一致）。
- 目标资产：`/Game/Replica/Map/17/stm_material_000` … `stm_material_104` + `/Game/Replica/Map/17/terrain`（`use_source_name_for_asset=True`
  取文件名 stem）；目标关卡 `/Game/Maps/L_ReplicaMap17`。二者现在都不存在（开工先查，存在就停）。
- pilot 12 个 glTF：槽 0/2/4/24/40/52/74/96/100/101/104（覆盖最小 4 三角、最大 19,603 三角、槽 0/104、.tga/.TGA/.tif/.TIF）+ terrain。
  全量 106 = 剩余 94 个桶（pilot 已含 terrain）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制**：`UAssetImportTask` + `IAssetTools::ImportAssetTasks`（`Factory` 留空 → Interchange）；`UInterchangePipelineStackOverride` 覆盖
   `UInterchangeGenericAssetsPipeline`（同 LXJ-464 已实测）。读回用 `UStaticMesh::GetStaticMeshDescription(LOD)` + `UStaticMeshDescription`/`FMeshDescription`
   读取（Python 暴露 `get_vertex_count/get_triangle_vertex_instances/get_vertex_instance_uv/get_vertex_position`）。关卡用
   `ULevelEditorSubsystem::new_level/load_level/save_current_level` 与 `UEditorActorSubsystem::spawn_actor_from_class`。
2. **官方叫什么 / 位置**：见「先读」源码行。override 关键属性：`use_source_name_for_asset=True`、`scene_name_sub_folder=False`、
   `asset_type_sub_folders=False`、`material_pipeline.import_materials=False`、`common_meshes_properties.recompute_normals=False`（保留源法线）、
   `mesh_pipeline.build_nanite=False`、`mesh_pipeline.collision=False`（本卡不做碰撞，STM collision 未导出，避免自动凸包）；
   `recompute_tangents` 留默认 true（glTF 无切线，由官方生成）。
   **已实测的契约**（读回 LXJ-464 已导入资产 `/Game/Replica/Characters/Character/11000`，非本卡新导入）：
   UE 顶点位置 = (gltf.x, gltf.z, gltf.y) × 100；顶点 ID 顺序 = POSITION 顺序（384/384，最大差 3.3e-6）；
   三角角序 = 源索引顺序（66/66 匹配源序，不反转）；UE UV = 源 UV（198/198，无 V 翻转）。pilot 必须在新 17 号图资产上复测。
3. **与现在差在哪**：旧地图导入走已失效的 `stm_exact/` OBJ（`build_map_obj.py`）；新数据侧只有 glTF、未在 UE 实测过；
   旧管线把 glTF 的厘米当米是错的（Interchange 会再 ×100）；本卡按官方 Interchange 导入并用官方读回接口逐条对账，
   不靠“导入成功”或截图当证明。

## 允许修改

- 新增 `Tools/replica_map_import.py`、`Tools/replica_map_verify.py`（纯 Python 期望计算 + 编辑器/commandlet 读回）。
- `Tools/replica_map_convert.py` **仅限单位修正**（glTF POSITION ×0.01 + ledger 契约字符串/相关文案；不改解码/计数/UV/颜色/索引）。
- `Tools/audit_data.py`（旧 OBJ/V-flip/ground/props 检查退役；改接固定载荷输入/输出哈希 + SKILL 漂移检查）。
- 新增 `Docs/MAP-IMPORT-17.md`；更新 `Docs/MAP-REBUILD-17.md`（单位修正后的契约/哈希）、`Docs/SKILL-MAP-RECON.md` §1b/§2、
  `Docs/DATA-MAP.md`（audit_data 退役注记）、`AGENTS.md` §14 的 audit_data 行（`matches FIXED_PAYLOAD_17`）。
- `Docs/tasks/LXJ-466-map-ue-import.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Assets/Map/log_allowlist.json`（只加查清的新警告并记上限）。
- `Saved/ReplicaMapImport/17/**`（command/pilot/import/verify/level 台账；`replica_map_convert --convert/--verify` 会整目录重写
  `Saved/ReplicaMap/17/`，台账不能放那里）、`Saved/ReplicaMap/17/**`（只读数据侧输出）、`Saved/Screenshots/**`、
  `/Game/Replica/Map/17/**`、`/Game/Maps/L_ReplicaMap17.umap`（Content 不入库）。
- 需要时改 `Saved/Config/**` 只用于恢复编辑器启动图/视图；不改仓库 `Config/`。

## 禁止

- 不改 `Tools/build_map_obj.py`、`build_moxiang_map.py`、`place_objects.py`、`bake_ground.py`、`build_level.py`；
  不改 `Source/`、`Content/Maps/LingXuJie.umap`、`L_Character.umap` 及其他已有资产/关卡/材质/贴图；不动 `Config/`；不做 19 号图/其余 71 张图。
- 不创建材质/贴图资产、不绑定贴图/材质、不复刻 17 灯/雾/云/后处理/PlayerStart、不做碰撞/可走性/PIE/玩法；
  不导入 Map 域 MOD/CHR 摆件；不声称 UV 与贴图的视觉正确。
- **不擅自关闭编辑器**：pilot 在运行中的编辑器里（≤12 条）；全量 import/level 必须走官方 commandlet 且**先得到 owner 批准**再关 GUI 编辑器
  （模板批量规则 + AGENTS 硬规则 1/2b）；任何重启/关闭记录走 `py Tools/editor_restart.py`。
- 不修改/反推研究区未解码字段；不把手改研究区；不把候选当身份；不跳过路径核对。
- 同一问题两轮没有新证据就停，写卡点报告；不改阈值/删检查/非官方绕路掩盖。

## 执行步骤

1. 门禁：`py Tools/preflight.py` 非 blocked。
2. 单位/轴向修正：`replica_map_convert.py` 的 glTF POSITION = (clientX, clientHeight, -clientZ)×0.01（105 桶 + terrain；
   STM 的 Z 取反 + 法线 Z 取反）、ledger 契约字符串更新；重跑
   `--verify-inputs/--convert/--verify`，把新 `LEDGER_SHA256` 写进 `Docs/MAP-REBUILD-17.md`；输入/计数/索引/颜色结果须与 LXJ-465 一致。
3. 写工具：`replica_map_import.py`（`--verify-inputs` 冻结 ledger + 115 输出哈希并生成 106 条计划；编辑器/commandlet 模式
   pilot/import/level/rollback；override pipeline 按上；导入台账 imports.jsonl/import_failures.jsonl 幂等）与
   `replica_map_verify.py`（纯 Python 读 glTF 算期望；编辑器/commandlet 读回并比对；`verify` 与 `level` 两模式）。
4. pilot（运行中的编辑器，command.json `{"mode":"pilot"}`）：12 条导入 + 读回；预期 `PILOT: 12/12 passed, 0 failed / PILOT: PASS`；
   记录实测：UE 位置=(x,z,y)×100、UV=源值、角序=源顺序、槽名=SanitizeName(源材质名)、terrain 槽 `-1`/零 UV/平面法线、
   顶色 API（VCL 全 0xFFFFFFFF → `HasVertexColors` 返回 false，见盲区）。
5. **问 owner 一句**后关闭 GUI 编辑器（记录 `editor_restart.py --action close --owner-approved --reason ...`）；
   `UnrealEditor-Cmd.exe ... -run=pythonscript -script=Tools/replica_map_import.py ...` 配 `{"mode":"import","limit":60}`
   重复到 `IMPORTED: 106/106 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS`；再跑一次 `RUN_IMPORTED: 0 / IMPORT: PASS`。
6. 同 commandlet 配 `{"mode":"level"}` 建并保存 `/Game/Maps/L_ReplicaMap17`（106 个 StaticMeshActor identity，label=资产名；
   Sun/SkyLight/SkyAtmosphere 沿用 `build_level.py` 的 daylight 参数；无其他 actor）；预期 `LEVEL_MESH_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 3 /
   LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_MESH_ACTORS: 0 / LEVEL: PASS`；再跑一次 `LEVEL_RERUN_CHANGED: 0`。
7. 重开编辑器（`EditorGuard -Action restart` + `SetupLayout`），`{"mode":"verify"}` 跑 `bash Tools/uepy.sh Tools/replica_map_verify.py` 两次
   （第一次 `RERUN_CHANGED: N/A (first verify)`，第二次 `0`），期望见验收；`{"mode":"level"}` 重开读回关卡并恢复原关卡/相机，
   期望 `LEVEL_REOPEN: PASS`；抓一张新图（兰州默认机位 8950,-6200,3900 yaw0 pitch-2）存 `Saved/Screenshots/ReplicaMap17_plaza.png`，
   然后恢复 `L_Character` 与原相机，确认 `Tools/Status.ps1` level L_Character / camera 原值 / windows none。
8. `audit_data.py` 退役/迁移 + `AGENTS.md` §14 行 + `SKILL-MAP-RECON.md`/`DATA-MAP.md` 同步；写 `Docs/MAP-IMPORT-17.md`；
   收尾门禁与交接。

## 验收命令与期望（已执行，2026-12-15）

```powershell
py Tools\replica_map_convert.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
py Tools\replica_map_convert.py --verify
# STM_FACES_INDEX_OOB: 0 / VCL_ALPHA_NOT_FF: 0 / STM_VERTEX_COLOR_MISMATCH: 0
# OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 2ab206411273abc228d84d25659a090a76723c10edb37e8e7bfcf4498985a532
# MAP_CONVERT_VERIFY: PASS
py Tools\replica_map_import.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / OUTPUT_HASH_MISMATCH: 0 / PLAN_ASSETS: 106 (STM_BUCKETS=105 TERRAIN=1) / INPUTS: PASS

'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_import.py
# PILOT_STM: 11/11 passed (...) / PILOT_TERRAIN: PASS / PILOT: 12/12 passed, 0 failed / PILOT: PASS

# 全量（owner 批准关闭 GUI 编辑器后；command.json 按模式改写）
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_import.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# {"mode":"import","limit":60} 重复到：IMPORTED: 106/106 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS
# 再跑一次：RUN_IMPORTED: 0 / IMPORT: PASS
# {"mode":"level"}：LEVEL_MESH_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_MESH_ACTORS: 0 / LEVEL: PASS

'{"mode":"verify"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_verify.py
# ASSETS: STATICMESH=106 / MISSING: 0 / EXTRA: 0 / MATERIAL_ASSETS_CREATED: 0
# CLASS_MISMATCH: 0 / TRIANGLE_MISMATCH: 0 / VERTEX_MISMATCH: 0 / BOUNDS_MISMATCH: 0
# UV_MISMATCH: 0 / WINDING_MISMATCH: 0 / SLOT_MISMATCH: 0 / COLOR_PRESENT_MISMATCH: 0 / TERRAIN_UV_MISMATCH: 0
# RERUN_CHANGED: 0 / LEDGER_SHA256: <首轮值> / MAP_IMPORT_VERIFY: PASS
# （实测：第一次 RERUN_CHANGED: N/A (first verify)，第二次 0；LEDGER_SHA256: 8cd3accd459cec81e80f96910a564b8a6e429ffd4b8da9dbe85b485fa8623a11；API_PROBLEM: 0）

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_REOPEN: PASS
# （实测附带 RESTORED_LEVEL: /Game/Maps/L_Character / CAMERA_RESTORED: yes）

py Tools\audit_data.py
# inputs          : 11/11 match
# outputs         : 115/115 hashes match
# skill doc       : matches FIXED_PAYLOAD_17

py Tools\preflight.py        # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0 problem(s) worth reading
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：数据侧输入/输出哈希；106 个资产的存在/类/无材质资产；读回与 glTF 源逐三角角序（源顺序不变）、UV 源值、顶点/三角计数、
  使用顶点包围盒、材质槽名、顶色 API 口径（全白源→false）、terrain 零 UV/默认槽；重复导入与重复 verify 的幂等；关卡读回（106 mesh actors + 3 scaffold）。
- 盲区：不做材质/贴图绑定与视觉正确性（UE UV=源 UV，旧 NO_V_FLIP 白名单不再适用，贴图朝向留待绑定卡对图）；
  17 号图 VCL 全部 0xFFFFFFFF；`UStaticMeshEditorSubsystem::HasVertexColors`（`StaticMeshEditorSubsystem.cpp:1907-1942`）
  只对非白色顶点实例返回 true，所以本卡不能证明 COLOR_0 通道存在，只验证该 API 与全白源一致（sRGB→linear 也未逐值对账）；
  法线未逐值读回（`recompute_normals=False` 保留源法线，terrain 由
  Interchange 生成平面法线）；不做碰撞/可走性/PIE/玩法；灯光只是 3 个脚手架，不是 17 灯复刻；Map 域摆件/特效/4 个 Map_17_* 散布/19 号图不在本卡；
  `mesh.get_num_triangles(0)`（渲染数据）可能因官方剔除退化三角小于 glTF 三角数——只记账不判失败。

## 本卡不做什么（以及为什么）

- 材质/贴图/灯光 17 盏：LXJ-465 未绑定身份；先证明几何导入正确，绑定单开卡。
- 137 个 GX_OBJECT 的摆件/特效/4 个 `Map_17_*`：需要 Map 域 MOD/CHR 导入，另卡。
- 碰撞：STM collision blob 未写成中间资产；避免自动凸包（否则 589k 三角地形生成垃圾碰撞）。
- 旧 `build_map_obj.py` 的旧 OBJ 检查：旧研究中间文件已不存在，`audit_data.py` 只迁移门禁，不恢复旧管线。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得用改阈值、删检查、把候选绑定当身份、或非官方绕路掩盖。
pilot 失败就不全量；全量失败按工具 rollback + 删除本次新增的 `/Game/Replica/Map/17` 与 `/Game/Maps/L_ReplicaMap17`，不留半套。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`6c0bc8a` + 本块最终工作提交（SHA 见 NEXT-SESSION 508）；验收：`INPUTS: PASS`、`MAP_CONVERT_VERIFY: PASS`、
  `PILOT: 12/12 PASS`、`IMPORTED: 106/106 / IMPORT: PASS`、`MAP_IMPORT_VERIFY: PASS`（`RERUN_CHANGED: 0`）、
  `LEVEL: PASS / LEVEL_REOPEN: PASS`、`audit_data` → `matches FIXED_PAYLOAD_17`。
- 偏差与风险：LXJ-465 glTF 单位（厘米当米）与 STM Z 轴漏取反由本卡修正并重算数据侧（新 ledger SHA `2ab20641…`）；
  顶点色 VCL 全白、`HasVertexColors` 不能证明 COLOR_0 通道；未做材质/贴图/碰撞/17 灯/摆件/玩法。
- 完整证据：`Docs/NEXT-SESSION.md` 第 508 节 / `Docs/MAP-IMPORT-17.md`（截图 `Saved/Screenshots/ReplicaMap17_plaza.png`）
