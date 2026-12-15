# 任务卡：LXJ-467（map_rebuild · 17 号图材质/贴图绑定）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（官方 UMaterial/MaterialInstanceConstant + MaterialEditingLibrary + StaticMesh::SetMaterial，批量走 commandlet）。
> 状态：`done`（2026-12-16 完成：数据侧/地面烘焙 PASS，编辑器 pilot 12/12，owner 批准后 commandlet 全量+幂等 PASS，重开 verify 两次 PASS，截图并恢复现场；偏差见「结果」）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`769e6cc`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-466；做 17 号图 **105 个 STM 材质槽 + terrain 地面材质** 的贴图绑定。不含 17 灯、摆件/特效、碰撞、PlayerStart/可走性/玩法、19 号图/其余 71 图。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION / `Docs/MAP-MATERIALS-17.md`。

## 唯一目标

把 `/Game/Replica/Map/17` 的 106 个 `UStaticMesh` 的材质槽绑定到固定载荷可复核的材质/贴图，并使重复运行不新增、不改写：

- 105 个 STM 桶按 `Saved/ReplicaMap/17/materials.json` 的材质名（去扩展名、大小写不敏感；优先同 stem 的 `.dds`，其次 `.tif`，再次 `.tga`；只在 `Map.pak` 桶解析）对应到 `Saved/ReplicaTexture/assets.jsonl` 的 `/Game/Replica/Textures/Map/*` 已导入贴图；95 个唯一贴图 + 1 个未解析（`test4.TIF`，槽 96）走明确的未解析回退材质。
- terrain 用 `Saved/ReplicaMap/17/hfl.json` 的 70 条纹理表 + 256×256 cell 表（低 14 位槽、高 2 位方向）+ `vch.bin` 顶点色，由固定载荷重新烘焙 index/atlas/macro/shade 4 张地面图；地面材质用官方 `UMaterial` 节点图（UV 由 `WorldPosition` 推出，不改网格/数据账）。
- 新资产统一放 `/Game/Replica/Map/17_Materials/`（**不**放 `/Game/Replica/Map/17`，否则 LXJ-466 的 `MATERIAL_ASSETS_CREATED: 0` 门禁会失败）：2 个母材质（opaque / masked，masked clip=200/255）、1 个 flat 母材质（未解析回退）、1 个地面材质、95 个贴图 `MaterialInstanceConstant` + 1 个未解析 MIC、4 张地面贴图。
- 用 `UStaticMesh::SetMaterial(0, ...)` 把 105 个桶各 1 槽绑定到计划材质，terrain 槽 0 绑定地面材质；用官方读回 API 核对每个槽/父材质/贴图参数/地面材质引用的贴图；截图一张（默认机位），并恢复 `L_Character` 与原相机。

## 先读

- `Docs/workflow/current.json`、本卡。
- `Docs/MAP-IMPORT-17.md`、`Docs/MAP-REBUILD-17.md`、`Docs/SKILL-MAP-RECON.md` §1b、`Docs/DATA-MAP.md`、`Docs/tasks/LXJ-466-map-ue-import.md`。
- 研究区（只读）：`Reports/scene-semantics.json`（STM 168-byte 材质记录/名字字段、HFL 130-byte 纹理表、cell 低 14 位/高 2 位）、
  `Reports/texture-fallback-candidates.jsonl`（同 normalized stem 的 DDS 候选规则）、`Reports/image-census-records.jsonl`（tile 载荷/DDS 布局）、
  `extracted/Map/17.hfl`、`extracted/Map/*.dds`。
- 工程只读输入：`Saved/ReplicaMap/17/{materials.json,hfl.json,vch.bin}`、`Saved/ReplicaTexture/{assets.jsonl,conversion.jsonl}`。
- 引擎源码（只读）：`Editor/MaterialEditor/Public/MaterialEditingLibrary.h`（`CreateMaterialExpression:167`、`ConnectMaterialExpressions:241`、
  `ConnectMaterialProperty:231`、`RecompileMaterial:266`、`GetMaterialUsedTextures:357`、`SetMaterialInstanceParent:408`、
  `SetMaterialInstanceTextureParameterValue:430`、`GetMaterialInstanceTextureParameterValue:426`）；
  `Runtime/Engine/Classes/Engine/StaticMesh.h:2367` `SetMaterial`；`Editor/UnrealEd/Classes/Factories/TextureFactory.h:48`
  （`CompressionSettings:65`/`MipGenSettings:109`/`SRGB:23`）；`Runtime/Engine/Classes/Engine/Texture.h`（TextureFilter/TextureCompressionSettings 语义）。
- 只读参照（不改）：`Tools/build_moxiang_map.py` 的 `make_client_ground_material`（旧地面节点图）、`Tools/place_objects.py` 的 `_is_masked`/`opacity_mask_clip_value`（200/255 来源）、
  `Tools/build_map_obj.py` 的 `convert_texture`（旧 masked 判据 `alpha_min < 128` 与贴图优先级）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制是什么**：材质资产用 `UAssetTools::CreateAsset` 建 `UMaterial` / `UMaterialInstanceConstant`；节点图用官方 `UMaterialEditingLibrary`
   （`create_material_expression` / `connect_material_expressions` / `connect_material_property` / `recompile_material`）；
   实例用 `set_material_instance_parent` + `set_material_instance_texture_parameter_value`；网格材质槽用 `UStaticMesh::SetMaterial`（BlueprintCallable）；
   贴图用 `UAssetImportTask` + `UTextureFactory`（LXJ-454 已验证），随后设置 `srgb/filter/compression_settings/mip_gen_settings` 并保存。
2. **官方叫什么 / 源码位置**：`UMaterial`、`UMaterialInstanceConstant`、`UMaterialExpressionTextureSampleParameter2D`、`UMaterialProperty.MP_BASE_COLOR`/`MP_ROUGHNESS`/`MP_OPACITY_MASK`、
   `UBlendMode::BLEND_MASKED`；位置见「先读」源码行。读回：`static_materials[0].material_interface`、`parent`、
   `get_material_instance_texture_parameter_value`、`get_material_used_textures`。
3. **与现在差在哪**：当前 106 个网格的槽是 Interchange 默认的 `WorldGridMaterial`（LXJ-466 明确 `import_materials=False`、0 材质资产）；
   旧 `/Game/Moxiang` 的材质/贴图来自已消失的旧研究中间文件，不能重跑也不作为本卡来源。本卡从固定载荷（STM 材质名 + HFL 表 + VCH）与 LXJ-454 的
   `/Game/Replica/Textures` 资产重新建材质并写回槽位；地面 UV 由 `WorldPosition` 计算，因为 LXJ-466 的 terrain UV0 为零且本卡不改网格/数据账。

## 允许修改

- 新增 `Tools/replica_map_materials.py`（纯 Python `--verify-inputs/--bake/--verify` + UE `command.json` 选模式 `pilot/build/verify/status`)。
- 新增 `Docs/MAP-MATERIALS-17.md`（资料表：105 STM 槽解析、70 HFL 槽解析、缺失清单、masked 判据、地面图规则、复现命令/期望、覆盖与盲区）。
- `Docs/SKILL-MAP-RECON.md`（§1b/§2/§6 加材质绑定入口）、`Docs/DATA-MAP.md`（新资产/工具行）、`Docs/MAP-IMPORT-17.md` 与 `Docs/MAP-REBUILD-17.md`（下一步/材质注记）、
  `Tools/audit_data.py`（仅在加材质门禁或 SKILL 漂移 token 时；保持最后一行 `skill doc : matches ...`）、`Assets/Map/log_allowlist.json`（只加查清的新警告并记上限）。
- `Docs/tasks/LXJ-467-map-materials-17.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 本地（不入 git）：`Saved/ReplicaMapMaterials/17/**`、`Saved/Screenshots/**`、`/Game/Replica/Map/17_Materials/**`（Content 不入库）。

## 禁止

- 不改 `Tools/replica_map_convert.py`、`Tools/replica_map_import.py`、`Tools/replica_map_verify.py`（LXJ-465/466 的固定载荷与几何读回合同保持不变）；
  不改 `Tools/build_moxiang_map.py`、`build_map_obj.py`、`place_objects.py`、`bake_ground.py`、`build_level.py`；不改 `Source/`、`Config/`、
  `Content/Maps/LingXuJie.umap`、`L_Character.umap`、`/Game/Moxiang/**` 与任何既有资产/关卡/材质/贴图。
- 不重新导入网格、不改 `Saved/ReplicaMap/17/**` 只读输入、不改 `Saved/ReplicaTexture/**`；不建 17 灯/摆件/特效/碰撞/PlayerStart/玩法；不做 19 号图/其余 71 图。
- 不改研究区；不把同 stem 候选说成已证明的运行时身份（写明“候选解析”）；`test4.TIF` 缺失不猜图（用明确回退材质并把槽 96 记入盲区）；
  alpha/masked 判据是视觉近似（写成盲区，不声称客户端语义已证明）；不把“没报错”当验证。
- **批量资产规则**：GUI 编辑器内只做 pilot（≤12 条已保存资产）；全量材质创建/赋值必须走官方 `UnrealEditor-Cmd.exe -run=pythonscript`，
  且**先得到 owner 批准**再关 GUI 编辑器（`py Tools/editor_restart.py --action close --owner-approved --reason ...`）；不擅自关编辑器。
- 不跑 `Tools/RunGame.ps1`；同一问题两轮没有新证据就停并写卡点报告；不改阈值/删检查/非官方绕路掩盖。
- 不改编辑器/内容浏览器窗口尺寸位置；不动 `Content/` 里非本卡资产；不打开重型资产编辑器界面。

## 执行步骤

1. 门禁：`py Tools/preflight.py` 非 blocked。
2. 数据侧（纯 Python，`Tools/replica_map_materials.py`）：
   - `--verify-inputs`：冻结并复核 `Saved/ReplicaMap/17/{materials.json,hfl.json,vch.bin}`、`Saved/ReplicaTexture/assets.jsonl`、
     研究区 `Reports/image-census-records.jsonl` 以及每张用到的 tile 载荷哈希；写 `Saved/ReplicaMapMaterials/17/materials_plan.json`
     （105 槽：材质名、stem、候选、选中贴图资产/identity、扩展、尺寸、alpha 统计、masked 判定；70 HFL 槽：名字、贴图、缺失/回退；冻结哈希）。
   - `--bake`：按 HFL 的 256×256 cell 表（低 14 位槽、高 2 位方向）生成 4 张 PNG：index 256×256（R=atlas slot，G=direction）、
     atlas 8×8×64=512×512（只含用到的 tile，64×64 原尺寸）、macro 256×256（每格平均色）、shade 513×513（`vch.bin` 按
     `obj_x*obj_z` 个 33×33 对象块展开，取 RGB）；缺失 tile（名为 `1` 的槽与 `tile_17_mou_*` 等）按旧管线回退到最常用 tile（槽 0）
     并逐槽记账；重复运行字节相同。
   - `--verify`：计划/PNG 计数与哈希对账、重跑确定性（`RERUN_CHANGED: 0`）。
3. UE pilot（运行中编辑器，`Saved/ReplicaMapMaterials/17/command.json` `{"mode":"pilot"}`，≤12 条已保存资产）：
   建 `M_Map17_Base`、`M_Map17_Masked`（clip=200/255）、导入 4 张地面贴图（index/shade：linear+nearest/无 mip+`TC_HDR`；atlas/macro：mips；
   照旧地面材质注释的 `TC_HDR` 理由）、建 `M_Map17_Ground`（旧地面节点图，UV 改由 `WorldPosition` 推出）、
   建 2 个 MIC（槽 0 opaque `jp_roof02`、槽 35 masked `n_grass_002`）、绑定这 2 个桶 + terrain 的槽并保存；
   读回验证逐项 PASS，输出 `PILOT: ... PASS`。
4. **问 owner 一句**后关 GUI 编辑器（`editor_restart.py --action close --owner-approved --reason ...`）；commandlet 先冒烟一个临时
   material/MIC（创建→读→删，确认 commandlet 的 `MaterialEditingLibrary` 可用；失败就停并写卡点报告），再跑 `{"mode":"build"}`：
   建 flat 母材质、其余 MIC（含 `MI_unresolved`）、绑定其余 103 个桶，保存；`MATERIAL_BIND_BUILD: PASS`；再跑一次 `CREATED: 0` 幂等。
5. 重开编辑器（`EditorGuard -Action restart` + `SetupLayout`），`{"mode":"verify"}` 读回（105 桶槽 0 材质 = 计划 MIC、父材质/贴图参数对、
   `MESH_WORLDGRID: 0`；terrain 槽 0 = `M_Map17_Ground` 且引用 4 张地面贴图；重复 verify `RERUN_CHANGED: 0`；`MATERIAL_BIND: PASS`）。
6. 截图：加载 `/Game/Maps/L_ReplicaMap17` → 默认机位 `(8950,-6200,3900) yaw 0 pitch -2` → MCP `CaptureViewport` →
   `Saved/Screenshots/ReplicaMap17_materials_plaza.png` → 恢复 `L_Character` 与原相机，`Tools/Status.ps1` 复验 level/camera/windows。
7. 文档：写 `Docs/MAP-MATERIALS-17.md`；同步 `SKILL-MAP-RECON.md`、`DATA-MAP.md`、`MAP-IMPORT-17.md`/`MAP-REBUILD-17.md` 的下一步；
   `py Tools/audit_data.py` 的 SKILL 漂移 token 若新增同步。
8. 收尾门禁与交接：`py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`、`py Tools/harvest_skill.py --check`；
   写 NEXT-SESSION 新节 + `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_materials.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / MATERIALS: 105 / RESOLVED: 104 / MISSING: 1 / INPUTS: PASS
py Tools\replica_map_materials.py --plan
# STM_SLOTS: 105 / UNIQUE_STEMS: 96 / RESOLVED_UNIQUE: 95 / MISSING_UNIQUE: 1 / MASKED: 10
# HFL_SLOTS: 70 / HFL_USED: 55 / HFL_MISSING: 22 / HFL_MISSING_CELLS: 2069 / MIC_COUNT: 95 / PLAN: PASS
py Tools\replica_map_materials.py --bake
# GROUND_INDEX: 256x256 sha256 51f033751d37ec6a04c2cf1b85802ff97377357bb1aa0c39957beaec9aed18c1
# GROUND_ATLAS: 512x512 sha256 f2bcbaed13bd27b2089ffaaa9472b7f92de19404477d15a33c0d2cb3d07df110
# GROUND_MACRO: 256x256 sha256 50dc61e0982b1249bf722576c75dc772ad5f03cefbd4ff7898879e3b5690a889
# GROUND_SHADE: 513x513 sha256 9c765f5c3f5596b4a217a3622cf1de78141368b83402c288fc92065c23618a20
# GROUND_ATLAS_TILES: 55/64 / GROUND_FALLBACK_CELLS: 2069 / GROUND_MISSING_SLOTS: 22 / BAKE: PASS
py Tools\replica_map_materials.py --verify
# RERUN_CHANGED: 0 / PLAN_SHA256: e9df450c09134c5d5e2390fb2f2c2ac435a4d1d4e120f2fd670b3fe18dea33ed / MATERIAL_PLAN_VERIFY: PASS

'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_materials.py
# PILOT: 12/12 saved, 0 failed / PILOT: PASS

# （owner 批准关闭 GUI 编辑器后）
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_materials.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# MATERIALS_CREATED: 94 / MATERIALS_EXPECTED: 104 / MATERIALS_REGISTRY: 104 / MESHES_SLOT_SET: 103
# MESHES_OK: 105/105 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS
# 再跑一次：MATERIALS_CREATED: 0 / MESHES_SLOT_SET: 0 / MATERIAL_BIND_BUILD: PASS

'{"mode":"verify"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_materials.py
# MESHES: 105 / SLOTS_OK: 105/105 / WORLDGRID: 0 / MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0
# MASTER_PROBLEMS: 0 / GROUND_PROBLEMS: 0 / TERRAIN_MATERIAL: PASS
# ASSETS: expected=104 registry=104 missing=0 extra=0
# 第一次 RERUN_CHANGED: N/A (first verify)，第二次 0；LEDGER_SHA256: cb98a80a83ab4b721d92bc2d69a106ac29132e2757c4274ec4864a74b4264f18 / MATERIAL_BIND: PASS

py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：固定载荷输入哈希；105 STM 槽/70 HFL 槽的贴图资产解析与缺失清单；4 张地面 PNG 的逐像素/计数/确定性；
  104 个新材质资产的创建与槽位绑定读回（材质 = 计划 MIC、MIC 父材质与 BaseTex 参数、Mesh 槽、无 WorldGrid、terrain 材质引用的 4 张贴图、
  重复 build/verify 幂等）；截图与现场恢复。
- 盲区：`STM material flag`/`transparency` 字段语义研究与客户端运行时未证明，`masked` 判据是 alpha 统计的视觉近似；
  `test4.TIF`（槽 96）在固定载荷中无文件，绑定为回退材质，不是复刻原貌；HFL 缺失 tile（名为 `1` 的 13 槽与 `tile_17_mou_*` 等）按回退 tile 处理，
  不是原图；地面 UV 用 `WorldPosition` 推出而非网格 UV，UV 朝向/方向/亚米级接缝只由截图证明；材质是 base color+roughness 近似，
  不声称客户端光照/透明混合/法线/高光/双面语义；不做碰撞/可走性/PIE/玩法；17 灯/摆件/特效/其余地图不在本卡；`Content` 新资产不入库，可按卡重建。
  默认机位正面偏暗（只有 LXJ-466 的 3 个脚手架光照；旧 `M_LZ` 材质换到新 mesh 同样暗；翻法线探针能让部分表面亮起来），
  **STM 顶点法线朝向与脚手架太阳方向的关系未查明**，留给灯光/法线卡验证，不写成结论。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查、改期望值、把候选/回退说成原图或非官方绕路掩盖。
pilot 失败就不全量；全量失败按工具回退（删除本次新增 `/Game/Replica/Map/17_Materials` 与 `Saved/ReplicaMapMaterials/17` 的台账，恢复 pilot 前的本地记录），
不留半套；commandlet 冒烟失败就停在卡点报告，不擅自换 GUI 编辑器批量保存。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 509 节（工作提交 + 指针提交）；验收：`INPUTS: PASS`、`PLAN: PASS`、`BAKE: PASS`、`MATERIAL_PLAN_VERIFY: PASS`、
  `PILOT: 12/12 PASS`、`MATERIAL_BIND_BUILD: PASS`（`MATERIALS_CREATED: 94 / MESHES_OK: 105/105 / TERRAIN_OK: 1`，重跑 `CREATED: 0`）、
  `MATERIAL_BIND: PASS`（`SLOTS_OK: 105/105 / WORLDGRID: 0 / ASSETS: expected=104 registry=104 extra=0`，`RERUN_CHANGED: 0`）。
- 偏差：① `UTextureFactory` 没有 `srgb` 属性（第一次 pilot 失败，已删调用）；② commandlet 里 `get_material_used_textures` 返回空，
  材质贴图读回改用官方 `get_material_expressions`（L036）；③ 同进程删仍加载资产会触发 ForceDeleteObjects ensure（探针与 commandlet 冒烟实测，L037）；
  masked 判据是 alpha 统计视觉近似（10 个 masked / 3 个渐变 alpha 保持 opaque）；HFL 22 个用到槽回退、槽 96 `test4.TIF` 用 `MI_unresolved`；
  默认机位正面偏暗（3 个脚手架光照，旧材质在新 mesh 上也同样暗；翻法线探针能让部分表面亮起来——法线/灯光待灯光卡查明）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 509 节 / `Docs/MAP-MATERIALS-17.md`（截图 `Saved/Screenshots/ReplicaMap17_materials_plaza.png`、
  `ReplicaMap17_materials_overview.png`）
