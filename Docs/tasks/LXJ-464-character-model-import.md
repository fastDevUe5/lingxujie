# 任务卡：LXJ-464（character_model_animation · 模型半边）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L1 稳定执行`。
> 状态：`ready`（研究区 4AD 已把 `character_model_animation` 移入 `dispatch.ready`；**工程未开工，本卡未执行**）。
> 研究侧基线：`607c9f4`；工程基线：`27adc87`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡验收输出为**设计预期**，未实跑，标 ⚠️ 未验证；实际执行以真实输出为准，失败保留 FAIL。
> **范围**：`character_model_animation` 的 **MOD 模型半边**（4,329 条）。**ANM 动画半边不在本卡**，理由见末节「本卡不做什么」。

## 唯一目标

把研究区 4AD 解码的五个角色域（character / monster / npc / pet / titan）**4,329 条 MOD** 逐条转成 glTF，
用 UE 官方 Interchange 导入为 `/Game/Replica/Characters/<PakStem>/` 下的资产：
**1,938 条有骨骼+网格 → `USkeletalMesh`（随附 `USkeleton`、`UPhysicsAsset`）；
2,390 条无骨骼+网格 → `UStaticMesh`；1 条空 MOD 跳过并记账。**
用研究 ledger 逐条核对顶点数、三角形数、骨骼（joint）数量/名称、材质槽数量/槽名、包围盒；
重复运行不新增、不改写资产。**不建/不绑材质与贴图，不导入 ANM/AnimSequence，不声明运行时渲染。**

## 先读

- `Docs/workflow/current.json`、本卡。
- `Docs/CHARACTER-PIPELINE.md`（现有角色管线先例：五层验收、导入器材质残留、glTF 四元数归一化、
  POSITION min/max）、`Docs/MOD-TO-UE-PIPELINE.md`、`Docs/CHARACTER-IMPORT-STATUS.md`。
- 研究区 `Docs/REPLICATION-PACKAGE.md`「派工门禁」、`Docs/replica-manifest.json` 的 `dispatch.ready`
  中 `character_model_animation`；`Reports/model-animation-semantics.json`、
  `Tools/model_animation_semantics.py`（4AD 固定布局的来源）。
- 现有工具：`Tools/export_mod_anim_gltf.py`（MOD/glTF 已验证转换逻辑 + 角色专用开关）、
  `Tools/build_character_replica.py`（现有导入先例）、`Tools/character_check.py`（读回骨骼/槽位）、
  `Tools/replica_texture_import.py`（pack-qualified 命名 + 台账 + 幂等的先例）。

## 输入（只读；开工前逐项复核 SHA-256）

| 研究区文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `Docs/source-manifest.json` | `bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348` | 固定安装包/PAK 总索引 |
| `Docs/extraction-verification.json` | `78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406` | 逐字节抽取复核 |
| `Reports/model-animation-semantics.json` | `2b30ea9a3f985135b91cc6185e63650196f90b4ce091936aba8e2fad6ade9a41` | 4AD MOD/ANM 语义汇总 |
| `Reports/model-semantics-records.jsonl` | `379729bc14f1702d6b091fae660da639f0a090979734eaef9ff74e518397f36a` | 5,107 条 MOD 逐文件 ledger（本卡取五域 4,329 条，主账） |
| `Reports/model-animation-semantics-validation.json` | `a1c2f1fc41d3a3ae89098b2cbc26d957a4f94972490dac85787ffb4ca6f7892a` | 4AD 独立校验 |
| `Docs/replica-manifest.json` | `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a` | 派工门禁 `character_model_animation` |

- **载荷路径**（研究区 `Tools/payloads.py:16-31` 的契约）：`<research>/extracted/<PakStem>/<logical_path>`，
  `PakStem` = `Character` / `monster` / `NPC` / `Pet` / `Titan`。
- **分母**（写卡时从 ledger 实测；4,329 条固定载荷逐条复核存在+size+sha256 → 0 缺失 0 不符）：

  | PakStem | MOD 记录 | 有骨骼+网格 | 无骨骼+网格 | 空 |
  | --- | ---: | ---: | ---: | ---: |
  | Character | 3,632 | 1,331 | 2,300 | 1 |
  | monster | 446 | 422 | 24 | 0 |
  | NPC | 71 | 49 | 22 | 0 |
  | Pet | 61 | 61 | 0 | 0 |
  | Titan | 119 | 75 | 44 | 0 |
  | **合计** | **4,329** | **1,938** | **2,390** | **1** |

  五域 MOD 合计 **1,768,197 顶点 / 2,069,564 三角形**；1 条空记录 =
  `pak:Character.pak#2776:jansang.mod`（0 对象、0 顶点、0 面、0 材质）。
- 逐条字段（ledger）：`identity`/`kind`/`source`/`logical_path`/`size`/`sha256`/`version`/`status`、
  `object_num`/`object_types`（bone/mesh/light/camera/camera_target）、`object_names`、
  `material_num`/`material_names`/`texture_names`、`vertices`/`faces`/`physique_vertices`/`physique_bones`/`binding_refs`。
- 坐标/单位约定（沿用现有已验证转换，见 `Docs/CHARACTER-PIPELINE.md` §8 与 `Tools/export_mod_anim_gltf.py`）：
  客户端源 Z-up/厘米，glTF Y-up/米（`position (x,z,-y)*0.01`），UE 导入后 1 m = 100 cm。
- 名称：五域 MOD 的 `logical_path` **无目录、无非 ASCII**、最长 stem 29 字符；
  含 `+`/空格的 36 条把 `[^A-Za-z0-9_-]` 换 `_` 后同包内 **0 碰撞**（大小写不敏感）；
  跨包完全同名 3 条由 `<PakStem>` 目录区分；与导入器自动生成的 `_Skeleton`/`_PhysicsAsset` 名 **0 碰撞**（写卡时实测）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制是什么？引擎源码位置：**
   - 导入任务：`UAssetImportTask`（`Editor/UnrealEd/Public/AssetImportTask.h:25`；
     `Filename:36`、`DestinationPath:40`、`DestinationName:44`、`bReplaceExisting:48`、
     `bAutomated:56`、`bSave:60`、`Factory:68`、`Options:72`）
     + `IAssetTools::ImportAssetTasks`（`Developer/AssetTools/Public/IAssetTools.h:542`）。
     `Factory` 留空 → 走 Interchange（glTF 由 `Plugins/Interchange` 的 GLTF 解析器导入）。
   - Interchange 管线：`UInterchangeGenericAssetsPipeline`
     （`Plugins/Interchange/Runtime/Source/Pipelines/Public/InterchangeGenericAssetsPipeline.h:42`）、
     `UInterchangeGenericMaterialPipeline::bImportMaterials`
     （同目录 `InterchangeGenericMaterialPipeline.h:85`）。官方通过
     `UInterchangePipelineStackOverride`（`Runtime/Interchange/Engine/Public/InterchangeManager.h:388`，
     `OverridePipelines:394`）作为 `UAssetImportTask.Options` 覆盖管线：
     `Developer/AssetTools/Private/AssetTools.cpp:3954-3958` 读 `Options` 并写入
     `FImportAssetParameters.OverridePipelines`（`InterchangeManager.h:407/429`）。
   - 资产类型：`USkeletalMesh`（`Runtime/Engine/Classes/Engine/SkeletalMesh.h:439`）、
     `USkeleton`（`Runtime/Engine/Classes/Animation/Skeleton.h:294`；`GetReferenceSkeleton:366`）、
     `UPhysicsAsset`（`Runtime/Engine/Classes/PhysicsEngine/PhysicsAsset.h:171`）、
     `UStaticMesh`（`Runtime/Engine/Classes/Engine/StaticMesh.h:602`）。
   - 资产读回：`USkeletalMeshEditorSubsystem::GetNumVerts`
     （`Editor/SkeletalMeshEditor/Public/SkeletalMeshEditorSubsystem.h:66`）、
     `UEditorStaticMeshLibrary::GetNumberVerts`
     （`Plugins/Editor/EditorScriptingUtilities/Source/EditorScriptingUtilities/Public/EditorStaticMeshLibrary.h:396`）、
     `USkeleton` 的 `bone_tree`（既有 `Tools/character_check.py:29-31` 已在用）。
2. **官方叫什么：** `UAssetImportTask`、`IAssetTools::ImportAssetTasks`、Interchange
   （`UInterchangeManager` / `UInterchangeGenericAssetsPipeline`）、`UInterchangePipelineStackOverride`、
   `UInterchangeGenericMaterialPipeline::bImportMaterials`、`USkeletalMesh`、`USkeleton`、`UPhysicsAsset`、
   `UStaticMesh`、`USkeletalMeshEditorSubsystem::GetNumVerts`、`UEditorStaticMeshLibrary::GetNumberVerts`。
3. **我们与官方的差：**
   - 工程现在没有五域 4,329 条 MOD 的批量导入；只有 `Tools/export_mod_anim_gltf.py`
     （单次 **MOD+ANM 成对**、带 `--u-islands`/`--centre`/`--rig`/`--bones`/`--single-bone` 等角色专用开关）
     和 `Tools/build_character_replica.py`（把 5 个部件装配成一个 `/Game/Characters/Replica` 角色，并
     删掉导入器生成的 `MaterialInstanceConstant`）。没有 pack-qualified 命名、台账、幂等、全量核验。
   - `Tools/lxj_sources.py` 从旧研究区 / `Saved/CharacterExtraction` / `Assets/Moxiang/client_sources`
     找源；本卡按研究 ledger 的 `identity → extracted/<PakStem>/<logical>` 直接读**固定载荷**。
   - Interchange 默认会导入材质；本卡用官方 `UAssetImportTask.Options = UInterchangePipelineStackOverride`
     把 `InterchangeGenericAssetsPipeline.MaterialPipeline.bImportMaterials = False`，既不生成材质资产又保留槽名。
     若 Python 侧该 override 在 pilot 里落不下去，就退回默认导入 + 按 `build_character_replica.py:397`
     的先例删除导入器生成的材质资产；两条路都必须达到 `MATERIAL_ASSETS_CREATED: 0`，**选择必须写进结果**。

## 允许修改

- 新增 `Tools/replica_model_gltf.py`（纯 stdlib；MOD→glTF，复用已有已验证语义）、
  `Tools/replica_model_import.py`、`Tools/replica_model_verify.py`。
- `Saved/ReplicaModels/**`（glTF、输入冻结、命名/映射台账、核验输出，本地中间物）。
- `/Game/Replica/Characters/**`（**本卡唯一允许写的 Content 子树**，资产不入库）。
- `Docs/tasks/LXJ-464-character-model-import.md` 结果段、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不修改 `Content/` 已有资产（`/Game/Characters/**`、`/Game/Moxiang/**` 等）、`Source/` C++、关卡、
  材质/贴图、设备配置、阈值；不跑 `build_level`/`BuildLevel`。
- 不改 `Tools/export_mod_anim_gltf.py`、`Tools/build_character_replica.py`、`Tools/lxj_sources.py`、
  `Tools/dds_to_png.py` 等既有工具；不装 Pillow/numpy（引擎自带 py 没有）。
- 不创建材质/贴图资产、不做贴图/材质绑定（材质槽只用槽名记录来源）；不声称为运行时/渲染正确。
- **不导入 ANM/AnimSequence**（绑定证据未齐，见末节）；不建占位/空动画。
- 不把 `EMPTY`/无权重顶点/导入器丢顶点等缺口用补骨头、补权重、容差或跳过记录掩盖；
  一条不合格就整批回退（见止损）。
- 不关闭编辑器；只用 `bash Tools/uepy.sh`；不操作 PIE/MCP。

## 执行步骤

0. **门禁**：`py Tools/preflight.py` 不得是 `PREFLIGHT: blocked`；否则停在卡点报告。
1. **冻结输入**：逐项复核上表 6 个哈希；从 `Reports/model-semantics-records.jsonl` 取
   `source ∈ {Character.pak, monster.pak, NPC.pak, Pet.pak, Titan.pak}` 的 4,329 行；逐条复核
   `kind=pak`、载荷文件存在、`size`/`sha256` 一致；按 `object_types.bone`/`mesh` 分类得到
   `SKINNED_RECORDS: 1938` / `STATIC_RECORDS: 2390` / `EMPTY_RECORDS: 1`；写
   `Saved/ReplicaModels/inputs.json`（研究区路径、全部哈希、分类）。期望 `INPUT_HASH_MISMATCH: 0`。
2. **资产命名（pack-qualified，禁 basename）**：`/Game/Replica/Characters/<PakStem>/<Name>`
   - `<PakStem>` = `Character` / `monster` / `NPC` / `Pet` / `Titan`；
   - `<Name>` = MOD 的 `logical_path` 去 `.mod`，`[^A-Za-z0-9_-]` 逐字符换 `_`（保留原大小写）；
   - 已实测同包大小写不敏感 **0 碰撞**；仍保留碰撞守卫：目标已存在且 identity/哈希不同 → 失败中止，不覆盖。
     映射表（identity → 目标路径 → 源哈希）写 `Saved/ReplicaModels/assets.jsonl`。
3. **MOD → glTF（转换门）**：只写一个模型（不写动画），复用 `Tools/export_mod_anim_gltf.py` 已验证的
   MOD 语义与写出规则（base object/NODE_TM、F4 mesh、F5 bone、parentIndex 层级、Physique、
   JOINTS_0/WEIGHTS_0、IBM、四元数归一化、POSITION min/max、Z-up→Y-up）；**关闭所有角色专用行为**
   （`--u-islands`、`--centre`、`--rig`、`--bones`、`--single-bone`、part 名触发的镜像）。
   - 材质：每个 MOD 材质记录写成一个 glTF material，名字 `"<Name>_mat<记录索引>"`；primitive 的
     `material` 指向 face group 的材质记录索引；**不写贴图/PBR 贴图引用**；槽→材质记录名的映射写台账。
   - 权重：按源；源顶点没有影响力时保持 **0 权重**（不补骨头）；记录每文件的 `UNWEIGHTED_VERTICES`
     计数（五域总量写入结果；属源异常，不是修复）。
   - 静态（无骨骼+网格）MOD：不写 skin/joints，其余同上。
   - 转换门：重新解析每个 glTF 对账 ledger：POSITION 总数 == `vertices`、索引三角形数 == `faces`、
     joints == `object_types.bone` 且名字逐条相符、材质数 == `material_num` 且槽名逐条相符、
     所有 joint 索引在范围内、权重和 ∈ {0,1}；两次生成 SHA 相同；每条写
     `conversion.jsonl`（identity、源哈希、gltf 相对路径+sha、计数）。期望 `GLTF_ROUNDTRIP_MISMATCH: 0`。
4. **试点 12 条**：覆盖 5 个 PakStem、多 mesh（>1 个 F4）、0 骨骼静态、骨骼多、材质槽 1/2/10、
   名字带 `+`/空格；走完步骤 3 + 官方导入 + 读回核验，12/12 通过才批量。
5. **批量导入**：按 PakStem 分批（每批 250–300）；`UAssetImportTask` `factory=None`（Interchange）、
   `automated=True`、`save=True`、`replace_existing=False`；按步骤 2 命名；skinned 导入应产出
   SkeletalMesh + Skeleton + PhysicsAsset，static 产出 StaticMesh；每批保存并追加台账
   （identity、导入对象路径、类）。中途失败允许重跑，已存在且 identity/哈希一致则跳过。
6. **全量核验**：`replica_model_verify.py` 按台账枚举 `/Game/Replica/Characters`：
   - 资产存在/类正确；skinned 的 Skeleton/PhysicsAsset 存在；static 无 skeleton；
   - 骨骼：SkeletalMesh.skeleton 的 `bone_tree` 长度/名字与 glTF joints 逐条一致；
   - 槽：材质槽数量/槽名与 glTF materials / ledger `material_num` 一致；
   - 顶点：`USkeletalMeshEditorSubsystem.GetNumVerts` / `UEditorStaticMeshLibrary.GetNumberVerts`
     == glTF POSITION 数；三角形数在转换门对账（UE 侧不重读，盲区写明）；
   - 包围盒：`get_bounds()` 与 glTF POSITION 的世界包围盒误差 ≤ 0.01 cm（固定规则，不调容差）；
   - 扫命名空间计缺失/多余/误建材质资产；`EMPTY_RECORDS: 1` 不导入；`UNWEIGHTED_VERTICES` 照实记。
7. **幂等**：清空核验中间物后重跑步骤 5+6；`RERUN_CHANGED: 0`、`LEDGER_SHA256` 与首轮一致。
8. **收尾**：只写本卡结果、`Docs/NEXT-SESSION.md`、`current.json`，`git commit`；关卡/截图不动。

## 验收命令与期望（⚠️ 全部未执行，输出为设计预期）

```
py Tools/preflight.py                        # 前置：不得 PREFLIGHT: blocked
bash Tools/uepy.sh Tools/replica_model_import.py   # mode=verify-inputs
# MODEL_RECORDS: 4329
# SKINNED_RECORDS: 1938   STATIC_RECORDS: 2390   EMPTY_RECORDS: 1
# INPUT_HASH_MISMATCH: 0   INPUTS: PASS

bash Tools/uepy.sh Tools/replica_model_import.py   # mode=convert（可 limit 分段）
# GLTF_CONVERTED: 4328/4328   GLTF_ROUNDTRIP_MISMATCH: 0   CONVERSION: PASS

bash Tools/uepy.sh Tools/replica_model_import.py   # mode=import（可 limit 分段）
# IMPORTED_SKINNED: 1938/1938   IMPORTED_STATIC: 2390/2390
# IMPORT_FAILED: 0   MATERIAL_ASSETS_CREATED: 0   IMPORT: PASS

bash Tools/uepy.sh Tools/replica_model_verify.py   # mode=verify
# ASSETS: SKELETALMESH=1938 SKELETON=1938 PHYSICSASSET=1938 STATICMESH=2390
# MISSING: 0   EXTRA: 0   MATERIAL_ASSETS_CREATED: 0
# SKELETON_BONE_MISMATCH: 0   MATERIAL_SLOT_MISMATCH: 0
# VERTEX_COUNT_MISMATCH: 0   BOUNDS_MISMATCH: 0
# RERUN_CHANGED: 0   LEDGER_SHA256: <首轮值>
# MODEL_IMPORT: PASS
```

失败时保留真实 FAIL 与计数；不得删行、不得改期望值。

## 覆盖范围与盲区

- 覆盖：4,329 条固定载荷的哈希；MOD→glTF→官方 Interchange 的资产存在/类/骨骼/槽/顶点数/包围盒；
  空记录与源无权重顶点照实记账；导入幂等、未创建材质资产。
- 盲区（未验证，不得声称）：三角形数在 UE 侧未重读（只在 glTF 转换门逐条核对）；UV、法线、权重数值
  在 UE 侧未逐值回读（NODE_TM/法线修复等沿用既有已验证转换；法线可能被源缺陷触发的修复改写并记账）；
  不验证渲染观感、材质/贴图绑定、物理资产内容、运行时加载/播放；不做与原作截图的对照。
- Character.pak 里 2,300 条无骨骼静态 MOD 按 `UStaticMesh` 导入；它们的运行时用途未证明。

## 本卡不做什么（以及为什么）：ANM 动画半边

- **不导入任何 ANM/AnimSequence**，不选骨架、不建占位动画。
- 写卡时从研究 ledger 实测（可复算：`Reports/animation-semantics-records.jsonl` 的 `object_names`
  集合比较 + 同包 `Reports/model-semantics-records.jsonl` 的 `object_names`）：
  五域 ANM **3,379** 条；同包**单个** MOD 的 `object_names` 完全覆盖 ANM block 名的只有 **410/3,379**
  （其中唯一候选 **190** 条），**2,969** 条没有任何同包 MOD 能全覆盖；
  research ledger 的 `matching_mod_names` 非空（ANM 与同 stem MOD 名字交集）只有 **881/4,053**（全 7 个 PAK）。
  例：`pak:monster.pak#1000:l182_05.anm` 的 72 块中 12 个名字不在 `monster.pak#1005:l182.mod`
  （8 个 `*Nub` 骨骼 + `Plane02/04/06/07`）。
- 研究前置条件要求「不得用相似名称绑定」，所以本卡不猜骨架。ANM 半边另开卡，所需研究证据：
  ANM→模型/骨架的绑定来源（CHX/CHR 声明或 native consumer 证据）+ 缺失轨道（Nub/Plane/Dummy）策略。

## 止损

同一问题两轮没有新证据即停：写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C），
**整批回退**：删除 `/Game/Replica/Characters` 整棵子树与 `Saved/ReplicaModels/**`（`Content/` 不入库，
用资产注册表确认该子树为空），在 `Docs/NEXT-SESSION.md` 记「已回退+原因」。
**禁止留下半批资产**。不得用改期望值、删记录、补权重/补骨头或非官方绕路掩盖失败。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json` 再 `git commit`；未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（待填）
