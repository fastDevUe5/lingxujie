# 17 号图 Map 域 MOD 摆件（LXJ-470）

> 工具：`Tools/replica_map_objects.py`；卡：`Docs/tasks/LXJ-470-map-objects-17.md`。
> 研究区基线：`607c9f4`；工程基线：`9176e75`（LXJ-469 交接）；UE 5.8.4；日期：2026-12-16。
> 本文是 Map 摆件的**资料表 + 复现命令 + 覆盖/盲区**。前置卡见 `MAP-IMPORT-17.md`（几何）、`MAP-MATERIALS-17.md`（材质）、`MAP-LIGHTING-17.md`（灯光）。
> **LXJ-480 更新（2026-12-16）**：`L_ReplicaMap17` 最终 **287 actor**（含 LXJ-480 的 `MX_PLAYERSTART`）；106 STM+terrain
> 已启用 complex-as-simple 碰撞；见 [`MAP-COLLISION-17.md`](MAP-COLLISION-17.md)。本文“不做 collision/PlayerStart/PIE”是 LXJ-470 当时状态。

## 1. 结论

- 137 条 `GX_OBJECT` 分成三类：**121 条有摆放的 MOD 摆件**（10 个唯一模型，本卡）+
  **4 条 `Map_17_*`**（`translation_3` 全为 0，运行时散布，不放置）+ **12 条 CHR 特效**（10 `fire.chr` + 2 `titan_smoke.chr`，另卡 LXJ-471）。
- 10 个 MOD → 10 个 glTF（`Saved/ReplicaMapObjects/17/gltf/<stem>.gltf`，纯数据层转换沿用已验证 MOD 布局）；
  10 个 `StaticMesh` 在 `/Game/Replica/Map/17_Objects/Meshes/<stem>`，**12 个 MIC** 在
  `/Game/Replica/Map/17_Objects/Materials/MI_<texture-stem>`（贴图来自 `/Game/Replica/Textures/Map/*`，母材质复用
  `M_Map17_Base`/`M_Map17_Masked`，参数 `BaseTex`）；**121 个 `MX_OBJ_<stem>_<row>` StaticMeshActor** 在 `L_ReplicaMap17`。
- 关卡 `L_ReplicaMap17` 现为 **250 actor** = 106 地图网格 + 23 灯光/氛围（LXJ-469）+ 121 摆件；默认机位截图
  `Saved/Screenshots/ReplicaMap17_objects_plaza.png`，街道/道路机位 `…_street.png` / `…_road.png`（竹、树、灌木、草丛可见，绿色竹叶与橙红草叶/灌木均来自固定载荷贴图）。
- 数据侧：`--verify-inputs` → `OBJECT_ROWS: 137 / PLACED: 121 / SKIPPED_MAP17_SCATTER: 4 / SKIPPED_CHR_FX: 12 / MODELS: 10 / MATERIALS: 12 /
  TEXTURES_MISSING: 0 / INPUTS: PASS`；`--convert` → `GLTF_WRITTEN: 10 / GLTF_VERTICES: 48594 / GLTF_TRIANGLES: 7475 / CONVERT: PASS`；
  `--verify` → `RERUN_CHANGED: 0 / PLAN_SHA256: e2f1a7cc21002e85bef3e8a65a165a403afa98f82d405155195ae9ba77534afa / OBJECTS_PLAN_VERIFY: PASS`。
- UE 侧：GUI pilot（`basic_grass_01/02`）`PILOT_ASSETS: 5 (MESH=2 MIC=3) / PILOT: PASS`；owner 2026-12-16 批准后关闭 GUI 编辑器，
  commandlet `{"mode":"build-assets"}` 两次：`MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 /
  MIC_ASSETS: 12/12 / ASSETS_BUILD: PASS`（第二次 `0/0/0 / ASSETS_RERUN_CHANGED: 0`，`ASSETS_LEDGER_SHA256: 6a8ae906…`）；
  重开编辑器后 `{"mode":"build"}` 两次：`OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 /
  OBJECTS_BUILD: PASS`（第二次 `OBJECTS_REMOVED: 121 / OBJECTS_RERUN_CHANGED: 0`，`OBJECTS_LEDGER_SHA256: e05e0e3c…`）；
  `{"mode":"verify"}` 两次：`MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 /
  LEVEL_TOTAL_ACTORS: 250 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS`（`OBJECTS_LEDGER_SHA256: 98ecf97b…`）。
- 关卡读回：`replica_map_verify.py --level` → `LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_SCAFFOLD_ACTORS: 23 /
  LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: 0a6d37c5e4335bca598a080200be75e7bb3c4931f9c7c542faba952879cbfa13 /
  LEVEL_REOPEN: PASS`。灯光/几何/材质 verify 仍 PASS（灯光第一次因 class 总数变化 `RERUN_CHANGED: 1`，第二次 0；几何/材质 0）。
- 门禁：`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`preflight.py` → `PREFLIGHT: ready`；`log_scan.sh` → `RESULT: 0`；
  `audit_tooling.sh` → `RESULT: clean`；`harvest_skill.py --check` → up to date；retro L040（UE 按 primitive 重复计共享 accessor 顶点）。
- 编辑器停在 `L_ReplicaMap17`、真实视口相机 = 默认位 (8950,-6200,3900) yaw 0 pitch -2（`reset_view.py`）；`Status.ps1`：`actors 250`、
  `default view: yes`、`windows: none`。

## 2. 固定输入（只读；逐项 SHA-256 冻结在工具里）

| 输入 | SHA-256 |
| --- | --- |
| `extracted/Map/baboo_01..04.mod` | `4dd2d727…` / `14a4cb33…` / `eb2032fb…` / `6cc18815…` |
| `extracted/Map/basic_bush_01/02.mod` | `49847bfe…` / `9b8bf126…` |
| `extracted/Map/basic_grass_01/02.mod` | `6e5ea0d7…` / `cd00fcad…` |
| `extracted/Map/basic_tree_01/04.mod` | `0757299d…` / `949196ad…` |
| `extracted/Map/17.map` | `2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe` |
| `extracted/Map/17.hfl` | `2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8`（LXJ-474 加，APPLY_HFIELD 的 z 来源） |
| `Saved/ReplicaMap/17/map_objects.jsonl` | `ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9` |
| `Saved/ReplicaTexture/assets.jsonl` | `d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd` |

（完整 64 位哈希在 `replica_map_objects.py` 的 `INPUTS`；`--verify-inputs` 逐项复核。）

## 3. 137 条 `GX_OBJECT` 与 121 条摆放

- 分类：121 MOD 摆件 / 4 `Map_17_*`（translation 全 0，行 20、21、22、56） / 12 CHR（10 `fire.chr` 行 131–140、2 `titan_smoke.chr` 行 130、
  141）。所有 137 行的 `rotation_4` 轴都是 `(0,1,0)`；只有 2 行角非零（`Basic_Grass_02` 行 30/31，角 0.91 / 0.99 rad）。
- 变换约定（数据侧，LXJ-476 恢复旧已验收接地规则）：`UE location = (client x, -client z, z)`；
  **旧验收规则（第 195/265/270 节；owner 2026-12-16 指出“有处竹子的地方还是不对”后恢复）**：
  `z = HFL(x, client_z) − CONTACT_OFFSET_CM[stem] − category_sink`，**121 行全部套用、不看 flags**。
  `CONTACT_OFFSET_CM` = 竹 `baboo_01/02/03/04` 15/35/50/20、`basic_bush_01/02` 85、`basic_tree_01/04` 70/80（草 0）；
  `category_sink` = 竹 15、草 20。模型原点在最低叶尖，竹竿/树干在其上 15–85 cm，不减 offset 会悬空；竹/草再沉一点遮住
  平底盖/卡片底边。旧 `Tools/place_objects.py`（Nov 29 最后提交 `616dfa8`）就是这条规则，人工曾确认“竹竿根部全部插入地面”。
  本管线 LXJ-470/474 曾丢掉 offset/sink，并按客户端 flags 决定 z：**客户端** `flags & 0x4 APPLY_HFIELD` 只对 112 行用 HFL
  （`GXObject.cpp:390`），9 行用表格 y；这会让 line 23/125 两丛 flags=0 竹沉到地下 3.1 m / 25.9 m（LXJ-474 曾保留）。
  LXJ-476 有意覆盖这 9 行的 flags z：plan 仍记录 `flags/apply_hfield/table_y/client_rule_z_cm/z_delta_vs_client_cm` 作为研究字段，
  但摆件统一用旧验收 z；`verify-inputs` 打印 `Z_RULE / FLAGS_Z_OVERRIDDEN_ROWS: 9 / CONTACT_OFFSET_ROWS: 94 /
  BAMBOO_SINK_ROWS: 68 / GRASS_SINK_ROWS: 27 / TRUNK_CONTACT_CHECK: PASS`。若以后要严格按客户端，可把这 9 行切回 flags 规则。
  `scale = scale_3`；**朝向（LXJ-544/L114 行向量修正）**：客户端 actor 旋转是 **axis+angle**（`GXObject.cpp:586 SetDirection` 用
  `cos/sin(rotation_4[3])`；`(0,1,0,0)` = 恒等），**不是四元数**；固定 Executive 按**行向量 `S*R*T`** 施加标准 Rodrigues 矩阵
  （`Reports/ghidra-scene-semantics.json` `0x6500fb80`/`0x6500f630`）。本管线 **MOD 导出 X 取反**
  （`glTF=(-clientX, clientY, clientZ)`，`export_mod_gltf.convert_position`），UE `(x,y,z)→(x,z,y)` 导入后局部
  `(-clientX, clientZ, clientY)` → 解 `cos(yaw)=-cos(angle), sin(yaw)=sin(angle)` 得
  **actor yaw = `(180 − deg(angle)) % 360`**（旧 `deg(angle)+180` 只在 angle=0 时相同，非零角符号错）。
  119 个 angle=0 行仍 **180°**；两行 `Basic_Grass_02`（line 30/31，θ=0.91/0.99 rad，client 52.1392°/56.7228°）由旧
  232.1392°/236.7228° 改为 **127.8608° / 123.2772°**。旧 `rotation_convention_proof.py` 只比较两套自导出（未对客户端 R 矩阵），
  **不再作 yaw 证明**；现用 `py Tools/verify_prop_yaw_maps.py` → `PROP_YAW_MAPS: PASS ... new_max_error_cm=0.0060
  old_max_error_cm=575.910 ...`（固定 MOD 顶点：行向量↔UE actor 变换误差）。plan 保留 `research_yaw_deg`（client angle）/
  `yaw_formula: "180 - deg(angle)"`。**LXJ-479 已实际试过**把 MOD exporter 统一为 Z 取反（actor yaw=client angle）：位置/UV
  读回一致、10 个 mesh 都只有 1 个 LOD，但草的**渲染**可见改变（rightgrass 均值 +6.1 红），已回退；详见 §9。当前仍是 X 取反 +
  新公式。`verify-inputs` 打印 `ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T) /
  YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121`。
  （历史：LXJ-477 四元数 95.40/90.58 错；LXJ-478 `+180` 对零角巧合正确、非零角错；LXJ-544 数据侧修正。**L_ReplicaMap17 关卡 actor
  已在 LXJ-546 按新 plan 重摆**：`replica_map_objects` build ×2/verify ×2 幂等 PASS、121 actor 读回（grass 127.8608/123.2772）、
  `replica_map_verify --level` `LEVEL_REOPEN: PASS`；103 的 `L_CharMake`/`L_CharSelect` 已在 LXJ-545 重摆并通过场景检查/27 行读回。）
  **EFFECT(0x2)**（LXJ-475 已实现可见的投影部分）：116/121 摆件带 0x2（112×`1000006` + 4×`1000002`）→ 客户端 `EnableAsEffect`；
  `DisableSendShadow` 已实现为 `StaticMeshComponent.cast_shadow=false`（仍保留 receive shadow）；5 行 flags=0（line 23/55/105/106/125）保留投影。
  `EnableSelfIllumin` 只改 `d3dmtl.Emissive`，主渲染路径 `PLMeshObject.cpp:384` 的 `SetMaterial` 是注释掉的，没有可验证的画面效果，未改；
  `DisablePick`/`SetZOrder(9)` 未实现（见 §8）。
- 标签：`MX_OBJ_<stem>_<row_index>`（row_index 为 `map_objects.jsonl` 的 0 基行号）；摆件共 121 个，按模型分布：

| 模型 | 摆件数 | 网格顶点（UE 读回）/ 三角 | 源 material 数 |
| --- | ---: | --- | ---: |
| `baboo_01` | 5 | 1,305 / 369 | 6 |
| `baboo_02` | 26 | 2,616 / 759 | 6 |
| `baboo_03` | 27 | 865 / 267 | 4 |
| `baboo_04` | 10 | 1,044 / 318 | 6 |
| `basic_bush_01` | 11 | 7,664 / 958 | 4 |
| `basic_bush_02` | 10 | 7,664 / 958 | 4 |
| `basic_grass_01` | 5 | 576 / 96 | 3 |
| `basic_grass_02` | 22 | 576 / 96 | 3 |
| `basic_tree_01` | 3 | 12,606 / 1,760 | 5 |
| `basic_tree_04` | 2 | 13,678 / 1,894 | 5 |
| **合计** | **121** | **48,594 / 7,475** | 10 网格 |

顶点数是 UE 读回口径（`StaticMeshDescription.get_vertex_count`；glTF 里多个 primitive 共享 POSITION accessor 时，UE 每个 primitive
各复制一份，故为 per-primitive 求和；pilot 实测 576 而非唯一 accessor 的 192，见 L040）。

## 4. 材质：21 个 MIC（客户端只用 diffuse 贴图着色；`opacity` 槽 6 未被客户端材质代码采样）

| 贴图 stem | mask | 贴图资产 |
| --- | --- | --- |
| `bamboo_bark_01` / `_02` / `_03` | opaque | `/Game/Replica/Textures/Map/bamboo_bark_0{1,2,3}__dds` |
| `bamboo_branch_01` / `_02` / `_03` | masked | `…/bamboo_branch_0{1,2,3}__tif`（LXJ-474：Branch 三色叶卡） |
| `basic_tree_bark_01` | masked | `…/basic_tree_bark_01__tif` |
| `pfefab_grass_01` / `_02` / `_03` | masked | `…/pfefab_grass_0{1,2,3}__tif` |
| `pfefab_grass_04` / `_05` / `_06` | masked | `…/pfefab_grass_0{4,5,6}__tif`（LXJ-473 新增，basic_grass_02 绿色草） |
| `pfefab_tree_leaves_1` / `_2` / `_3` / `_4` | masked | `…/pfefab_tree_leaves_{1,2,3,4}__tif` |
| `pfefab_tree_leaves_6` / `_7` / `_8` / `_9` | masked | `…/pfefab_tree_leaves_{6,7,8,9}__tif`（LXJ-473 新增，绿色树/灌木） |

- 每个 material 的规则（LXJ-473/474 修正，按客户端源码）：`opacity` 字段非空 → masked，否则 opaque；**颜色来源一律 diffuse**
  （`diffuse` 非空时；否则用唯一存在的 opacity）。证据：客户端 `CMaterialManager` 只把 MOD 材质表的
  `TEXTURE_MAP_TYPE_DIFFUSE` 赋给 `TextureDiffuse` 并只分配 Diffuse/Reflect/Bump 三张图
  （`4DYUCHIGX_RENDER__MaterialManager.cpp:278-299`、`4DyuchiGXGeometry__material.cpp:36`）；`TEXTURE_MAP_TYPE_OPACITY`
  （槽 6）除 enum 定义外**在拆出的客户端代码里没有任何引用**；各 diffuse 贴图自带 alpha，且与其 opacity 贴图的 alpha
  逐像素相同（leaves/grass/bamboo 对 0/16384 或 0/65536 像素差>8）。
  LXJ-470 初版一律“opacity 作 BaseTex”：LXJ-473 修了 `pfefab_tree_leaves_*` / `pfefab_grass_*`（绿树/绿灌木/绿草；
  +7 MIC、重绑 11 槽，plan SHA `dbeb9378…`）；LXJ-474 修了 **bamboo `Branch_*`**（三张 diffuse 是亮绿/青/蓝三套颜色，
  `Bamboo_Branch_03` 本来就是蓝色叶——旧“diffuse 是蓝遮罩”是误诊；+3 MIC `MI_bamboo_branch_01/02/03`、重绑 4 个 baboo mesh 的
  12 个 Branch 槽；旧 `MI_bamboo_branch` 留作未引用资产；plan SHA `9c2270f847e69da428932182d624b769de175da18e7528b2db9da9927390b66d`，
  `MIC_ASSETS: 21/21`）。
  `M_Map17_Masked` 的 clip=200/255 来自 LXJ-467。贴图解析同 stem 候选 `dds>tif>tga`，全部在 `Saved/ReplicaTexture/assets.jsonl`
  已验证存在（`TEXTURES_MISSING: 0`）。
- MIC 资产 `/Game/Replica/Map/17_Objects/Materials/MI_<stem>`，父材质为 `M_Map17_Base` / `M_Map17_Masked`（`BaseTex` 参数）。
- 槽名 = Interchange `SanitizeName(glTF material name)`（glTF material name = 源 material 的 diffuse 名）；按槽名绑定到计划 MIC。
- `21` 个 MIC 与 10 个 mesh 资产合计 31 个规划资产（LXJ-470 建 22 个，LXJ-473 新增 7 个，LXJ-474 新增 3 个 MIC；
  旧 `MI_bamboo_branch` 不再被引用但在磁盘上）；pilot 只建 2 mesh + 3 MIC = 5（≤12），全量走官方 commandlet（owner 批准后关闭 GUI
  编辑器）；LXJ-473/474 的补充 MIC 在运行中 GUI 编辑器内官方 API 创建（各 ≤12）。

## 5. 官方 UE 机制三问

1. **官方机制**：glTF 用 `UAssetImportTask` + Interchange（`IAssetTools::ImportAssetTasks`）导入为 `StaticMesh`；材质实例用
   `UMaterialInstanceConstant` + `UMaterialEditingLibrary`（`SetMaterialInstanceParent`/`SetMaterialInstanceTextureParameterValue`）；
   槽位 `UStaticMesh::SetMaterial`；关卡 actor `EditorActorSubsystem.spawn_actor_from_class` + `LevelEditorSubsystem.save_current_level`；
   读回 `StaticMeshDescription`、`static_materials`。
2. **官方叫什么 / 源码位置**：`UAssetImportTask`（`Editor/UnrealEd/Public/AssetImportTask.h:25`）、`IAssetTools::ImportAssetTasks`
   （`Developer/AssetTools/Public/IAssetTools.h:542`）、`UStaticMesh::SetMaterial`（`Engine/Classes/Engine/StaticMesh.h:2367`）、
   `UMaterialEditingLibrary`（`MaterialEditingLibrary.h:408/430`）、`StaticMeshDescription`（`StaticMesh.h:1627`）。
3. **与现在差在哪**：关卡只有 106 地图网格 + 23 灯光/氛围，无任何 `GX_OBJECT`；UE 没有官方 MOD 导入器，数据转换沿用已验证 MOD 布局
   （`Tools/export_mod_gltf.py` 的 `parse`/`build_gltf`）；新工具把 10 模型 → 10 glTF → 10 网格 + 12 MIC + 121 actor 写进
   `Tools/replica_map_objects.py`，关卡 verify 契约扩到 250 actor。

## 6. 执行记录

1. 资料/数据侧：10 MOD 用 `replica_model_gltf`/`export_mod_gltf` 探针可解析（顶点/三角/材质名/包围盒），
   `replica_map_objects.py --verify-inputs/--convert/--verify` 全 PASS；`GLTF_VERTICES` 初次按唯一 POSITION accessor 记为 13,172，
   pilot 读回 UE 顶点 576 vs 预期 192 → 改为 per-primitive 求和（48,594），`--convert/--verify` 重跑 `RERUN_CHANGED: 0`。
2. GUI pilot：`Saved/ReplicaMapObjects/17/command.json` `{"mode":"pilot"}`，`basic_grass_01/02` → 3 MIC + 2 mesh + 槽绑定 + 几何读回
   `PILOT_ASSETS: 5 (MESH=2 MIC=3) / PILOT: PASS`；第二次 `PILOT_CREATED: 0 / PILOT_IMPORTED: 0 / PILOT_SLOTS_CHANGED: 0 / PASS`。
3. owner 2026-12-16 在会话中批准关闭 GUI 编辑器（`py Tools/editor_restart.py --action close --owner-approved --reason
   "LXJ-470 owner approved in chat 2026-12-16: close GUI editor to run official commandlet for 10 prop meshes + 12 MICs"`）。
4. commandlet `{"mode":"build-assets"}` 两次（日志 `Saved/ReplicaMapObjects/17/commandlet_assets_{1,2}.log`）：
   第 1 次 `MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 /
   ASSETS_RERUN_CHANGED: N/A (first build) / ASSETS_BUILD: PASS`；第 2 次 `MESHES_IMPORTED: 0 / MICS_CREATED: 0 / SLOTS_CHANGED: 0 /
   ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS`（`ASSETS_LEDGER_SHA256: 6a8ae906ca91358abba6ad08c2d336000aa71c05a308e4ff2571bfd0e6ae4440`）。
5. 重开编辑器（`EditorGuard -Action restart -ApplyLayout` + `SetupLayout`），GUI `{"mode":"build"}`（日志见
   `Saved/ReplicaMapObjects/17/commandlet_assets_*.log` 与编辑器日志）：第 1 次 `OBJECTS_REMOVED: 0 / OBJECTS_SPAWNED: 121 /
   PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 / OBJECTS_RERUN_CHANGED: N/A (first build) / OBJECTS_BUILD: PASS`，
   `OBJECTS_LEDGER_SHA256: e05e0e3c86dd326f387789da7fad632feecbf01ba36513b8f4f0f00d09fcc949`；第 2 次 `OBJECTS_REMOVED: 121 /
   OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS`。
6. `{"mode":"verify"}` 两次：`MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 /
   LEVEL_TOTAL_ACTORS: 250 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS`（`OBJECTS_LEDGER_SHA256: 98ecf97b…`）。
7. 关卡契约：`replica_map_verify.py` 改为 106 map mesh + 23 lighting + 121 props = 250（`LEVEL_PROPS` 新增日志）；`replica_map_lighting.py`
   的 verify 允许 `MX_OBJ_*` 摆件（按摆件计划动态加 121 个 StaticMeshActor 期望）；几何/材质/灯光 verify 复跑 PASS
   （灯光第一次 `RERUN_CHANGED: 1` 因 class 总数变为 227，第二次 0）。
8. 截图：`Saved/Screenshots/ReplicaMap17_objects_plaza.png`（默认机位）、`…_street.png`（10500,-6200,3950 yaw 0 pitch -2）、
   `…_road.png`（9100,-6900,3950 yaw 45 pitch -6）；`annotations` 六字段全填、`maxLabelDistance: 0`；结束停在 `L_ReplicaMap17` 默认机位。
9. 门禁与文档：`audit_data.py`、`preflight.py`、`log_scan.sh`、`audit_tooling.sh`、`harvest_skill.py --check`；retro L040。

## 7. 复现命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / OBJECT_ROWS: 137 / PLACED: 121 / SKIPPED_MAP17_SCATTER: 4 / SKIPPED_CHR_FX: 12
# MODELS: 10 / MATERIALS: 12 / TEXTURES_MISSING: 0 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# MODELS: 10 / GLTF_WRITTEN: 10 / GLTF_VERTICES: 48594 / GLTF_TRIANGLES: 7475 / CONVERT: PASS
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / PLAN_SHA256: e2f1a7cc21002e85bef3e8a65a165a403afa98f82d405155195ae9ba77534afa / OBJECTS_PLAN_VERIFY: PASS

'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# PILOT_ASSETS: 5 (MESH=2 MIC=3) / PILOT: PASS

# 全量（owner 批准关闭 GUI 编辑器后；commandlet）：
'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_objects.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / ASSETS_BUILD: PASS
# 再跑：MESHES_IMPORTED: 0 / MICS_CREATED: 0 / SLOTS_CHANGED: 0 / ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS

# 重开编辑器后（uepy）：
'{"mode":"build"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 / OBJECTS_BUILD: PASS
# 再跑：OBJECTS_REMOVED: 121 / OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 250
# CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 8. 覆盖范围与盲区

- **覆盖**：14 个输入哈希；137 行对象分类（121/4/12）与 121 行逐字段计划（位置/旋转/缩放/标签/模型/table_y/hfl/apply_hfield/
  contact_offset_cm/category_sink_cm/z_rule/cast_shadow/rotation_rule/research_yaw_deg）；
  10 个 MOD→glTF 的计数/哈希/重跑确定性；10 网格（顶点/三角/槽名/材质绑定）、21 MIC（父材质/BaseTex）、
  121 actor（标签/位置/旋转/缩放/网格）；关卡 106+23+121=250；bamboo 4 个模型 glTF 与旧已验收导出逐项相等（顶点/三角索引/
  primitive/法线/UV/材质名/包围盒）；112 行 APPLY_HFIELD、9 行表格 y 与 HFL 记录；z 规则 HFL−CONTACT_OFFSET−SINK 的
  trunk-contact 校验 PASS（94 行有 offset、竹 68 / 草 27 有 sink）；yaw=`(180 − deg(angle)) % 360`（119 行 180°、
  两行草 127.8608/123.2772°；LXJ-544 数据侧修正 + `Tools/verify_prop_yaw_maps.py` 行向量↔UE actor 误差证明）；
  116 行 cast_shadow=false / 5 行 true；
  重复 build/verify 与 commandlet 资产构建幂等；几何/材质/灯光 verify 回归；截图与现场恢复。
- **盲区**：
  - **朝向真相（LXJ-478 + LXJ-544/L114）**：客户端 actor 旋转是 axis+angle（不是四元数），固定 Executive 行向量 `S*R*T`；
    MOD 导出 X 取反 + UE `(x,z,y)` 导入 → 正确 `actor yaw = (180 − deg(angle)) % 360`（LXJ-544 数据侧；旧 `+180` 仅零角巧合正确）。
    **LXJ-479 实试**把 MOD exporter 统一为 Z 取反：位置/UV 读回一致、无 LOD，但草渲染可见改变（rightgrass +6.1 红），已回退；
    **不要再凭数学等价直接切 exporter**，需先定位 normals/winding/importer 属性差异并做同机位画面基线。当前仍 X 取反 + 新 yaw 公式；
    **L_ReplicaMap17 已在 LXJ-546 按新 plan 重摆**（build ×2/verify ×2 幂等 PASS、121 actor 读回、`replica_map_verify --level`
    `LEVEL_REOPEN: PASS`；`objects_verify`/读回与 plan 一致）；
    103 的 `L_CharMake`/`L_CharSelect` 已在 LXJ-545 重摆（`charmake_scene_check`/`select_scene_check` PASS + 27 行新 yaw 读回）；
    旧“客户端用四元数”/“客户端补偿镜像”结论均作废；
  - 数据转换沿用旧已验证 MOD 导出器（`parse`/`build_gltf`）的 chunk transform/镜像 X/反绕序/UV `1-v`/pivot 基数规则；未对新卡做逐顶点独立对照；
    旧管线已验收但这是**数据层**规则，不是 UE 官方 MOD 导入（引擎没有）；
  - 贴图颜色来源按客户端源码（只用 diffuse；opacity 槽 6 无引用）+ alpha 逐像素统计（0/16384 或 0/65536，差>8）+ 截图判断，
    未与原客户端逐像素比对；新贴图管线从 TIF 解出的 RGB 在**半透明边缘**比源 TIF（旧 converted_textures）暗（alpha=255 像素相同，
    alpha 200-254 边缘最大差约 39），可能产生细暗边；`pfefab_tree_leaves_5` 固定载荷缺（未使用）；
  - **EFFECT(0x2) 的剩余部分未实现**：LXJ-475 已做 `DisableSendShadow`（`CastShadow=false`；116 摆件 + 4 散布；5 个 flags=0 摆件保留投影；
    2 个 smoke CHR 带 0x2 但未改）。`EnableSelfIllumin` 的 Emissive 在主渲染路径未上传（`PLMeshObject.cpp:384` 的 `SetMaterial` 注释），
    没有可验证的画面效果，未改；`DisablePick` / `SetZOrder(9)` 未做；未与原客户端逐帧对比投影开关；
  - **有意覆盖客户端 flags 的 z（LXJ-476）**：line 23 baboo_03、line 125 baboo_02（flags=0）在客户端按表格 y 会沉
    309 / 2589 cm；本管线改用旧验收 HFL−offset−sink 把它们放回地表。line 95/96/120 basic_bush_02（+447..+507 cm）、
    line 119 basic_tree_01（−27 cm）、line 55/105/106 同样统一走 HFL 规则。plan 保留 `flags/apply_hfield/table_y/
    client_rule_z_cm/z_delta_vs_client_cm`，可随时切回客户端规则；这是 owner 2026-12-16 要求恢复旧观感的决定；
  - `CONTACT_OFFSET_CM` 是旧人工验收的硬编码口径（竹 15/35/50/20、灌木 85、树 70/80），不是按当前 glTF 的 all-bark 最低点
    重算（重算会得 baboo_02 11.8、basic_tree_01 36.6 等）；不要擅自替换；
  - 模型只有静态网格；不验证 `k` 动画/骨骼（这些 MAP MOD 带 Bone 对象但按静态导出，绑定姿势/顶点已用 UE 读回计数核对）；
  - `Map_17_*` 4 条（坐标 0）与 12 个 CHR 特效不在本卡；不做 collision/PlayerStart/可走性/PIE/玩法；其余 71 图/19 号图不在本卡；
  - `Content`（10 mesh + 21 规划 MIC，外加未引用 MI_bamboo_branch）与截图不入 git，可按本卡命令重建；重跑 `replica_map_import.py mode_level` 会清空 lighting 与摆件，
    之后需重跑 `replica_map_lighting.py {"mode":"build"}` + `replica_map_objects.py {"mode":"build"}`。

## 9. 改动文件

- 新增：`Tools/replica_map_objects.py`、`Docs/MAP-OBJECTS-17.md`、`Docs/tasks/LXJ-470-map-objects-17.md`。
- 修改：`Tools/replica_map_verify.py`（关卡 106+23+121=250，`LEVEL_PROPS`）、`Tools/replica_map_lighting.py`（verify 允许 `MX_OBJ_*`）、
  `Tools/replica_map_import.py`（`mode_level` scaffold 判定按三基础类，兼容 6 类 scaffold dict）、`Tools/audit_data.py`（SKILL token）、
  `Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/MAP-LIGHTING-17.md`、`Docs/MAP-REBUILD-17.md`、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`。
- 本地（不入 git）：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/ReplicaMap17_objects_{plaza,street,road}.png`、
  `/Game/Replica/Map/17_Objects/**`（22 个资产）、`/Game/Maps/L_ReplicaMap17.umap`（250 actor）。
- **LXJ-473 修补（2026-12-16）**：`model_materials` 颜色来源规则改为 Pfefab leaves/grass 用 diffuse（见 §4）；
  新增 `MI_pfefab_tree_leaves_{6,7,8,9}` + `MI_pfefab_grass_{4,5,6}`（7 个 MIC），重绑 `basic_tree_04`/`basic_bush_01`/
  `basic_grass_02` 的 11 个槽；验证 `MESH_ASSETS: 10/10 / MIC_ASSETS: 19/19 / OBJECTS_VERIFY: PASS`。
- **LXJ-474 修补（2026-12-16）**：`model_materials` 去掉 bamboo opacity 特例，全部颜色来源=diffuse；新增
  `MI_bamboo_branch_01/02/03`（3 个 MIC），重绑 4 个 baboo mesh 的 12 个 Branch 槽；`parse_placements` 按客户端 flags
  0x4 APPLY_HFIELD 决定 z（新增 `17.hfl` 输入，14 输入；112 行 HFL / 9 行表格 y）；plan SHA
  `9c2270f847e69da428932182d624b769de175da18e7528b2db9da9927390b66d`；验证 `MICS_CREATED: 3 / SLOTS_CHANGED: 12 /
  MIC_ASSETS: 21/21 / OBJECTS_VERIFY: PASS`（RERUN_CHANGED 0）。
- **LXJ-475 修补（2026-12-16）**：按客户端 `EFFECT(0x2)` 的 `DisableSendShadow` 给 116/121 摆件设 `cast_shadow=false`
  （5 个 flags=0 摆件保留 true；4 个 scatter 也全关，见 `MAP-SCATTER-17.md`）；`verify-inputs` 加 `SHADOW_OFF_ROWS: 116 /
  SHADOW_ON_ROWS: 5`，build/verify 读回 `SHADOW_MISMATCH: 0`；plan SHA
  `9e263ab08ae51ca3f8eae918168ec06a5c4b7de02d20393ea863e99dc38ea48b`，`OBJECTS_VERIFY: PASS`（RERUN_CHANGED 0，
  `OBJECTS_LEDGER_SHA256: c4b23971…`）；`LEVEL_MANIFEST_SHA256` 仍 `8e343a2d…`（cast_shadow 不进 level manifest）。
- **LXJ-476 修补（2026-12-16）**：owner 指出某处竹子仍不对；找到旧经验 `CONTACT_OFFSET_CM`（竹 15/35/50/20、灌木 85、树 70/80）
  + 竹 −15/草 −20 + HFL。恢复旧验收 z 规则（121 行统一 HFL−offset−sink；有意覆盖 flags 的 z 9 行）；plan SHA
  `2d69e272272fb3193094683a2cc70a7d9a5284f0d879b6c08380e0a28da5e0b1`；`verify-inputs` 加
  `Z_RULE / FLAGS_Z_OVERRIDDEN_ROWS: 9 / CONTACT_OFFSET_ROWS: 94 / BAMBOO_SINK_ROWS: 68 / GRASS_SINK_ROWS: 27 /
  TRUNK_CONTACT_CHECK: PASS`；`OBJECTS_VERIFY: PASS`（RERUN_CHANGED 0，`OBJECTS_LEDGER_SHA256: dc9af97a…`）；
  `LEVEL_MANIFEST_SHA256: da50a3db…`（位置变化）；line 125 竹回到地表（`bamboo_buried_after.png` / `cam_b125a`），
  默认机位那丛竹竿/竹叶下沉 50 cm（contact 35 + sink 15）。
- **LXJ-477 修补（2026-12-16）**：owner 说竹子“朝向不对，感觉反的”；恢复旧验收四元数 yaw（`(0,1,0,0)`→180°，119 行；
  两行草 95.40/90.58°），研究区 axis+angle 值只保留在 `research_yaw_deg`；plan SHA
  `8e6c60732e4a6a01a775ef5318bff34588661f93cb2b6c2c01e53d94e0cc4257`；`verify-inputs` 打印
  `ROTATION_RULE / YAW_180_ROWS: 119 / RESEARCH_YAW_DIFF_ROWS: 121`；`OBJECTS_VERIFY: PASS`（RERUN_CHANGED 0，
  `OBJECTS_LEDGER_SHA256: 1f4ec567…`）；`LEVEL_MANIFEST_SHA256: 00ca8c7b…`；line 125 同机位对比
  `bamboo_line125_before_yaw.png` vs `bamboo_line125_after.png`。**（LXJ-478 修正：四元数解释是误读；119 行的 180°
  数值不变但原因改为 MOD X 取反 vs STM/scatter Z 取反；两行草的 95.40/90.58° 是错的，改为 232.1392/236.7228°。）**
- **LXJ-478 修补（2026-12-16，朝向真相）**：证明客户端 actor 旋转 = axis+angle（`GXObject.cpp:586` 的 cos/sin），
  `(0,1,0,0)` = 恒等；`180°` 来自 **MOD 导出的 X 取反**（`export_mod_gltf` `glTF=(-x,y,z)`）与
  **STM/terrain/scatter 的 Z 取反**（`glTF=(x,y,-z)`）在 UE `(x,z,y)` 导入后差 180° yaw。actor yaw 改为
  `client angle + 180`：119 行保持 180°，两行草改 **232.1392/236.7228°**；`research_yaw_deg`=client angle、
  `mirror_compensation_deg=180`；`verify-inputs` 打印 `ROTATION_RULE: client axis+angle + 180 (MOD X mirror vs
  STM/scatter Z negation) / YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / MIRROR_COMPENSATION_ROWS: 121`；独立数值证明
  `Saved/scratch/rotation_convention_proof.py` → `ROTATION_CONVENTION_PROOF: PASS / max_error_cm=1.1e-13 / 48,594 vertices /
  theta=0,0.91,0.99`；plan SHA `8b07cdd79b453dc088c1c690ef0261c975ec2b690bc64209c6c7a73ae552f808`；
  `OBJECTS_VERIFY: PASS`（RERUN 0，ledger `1876277b…`）；`LEVEL_MANIFEST_SHA256: 9ad402f6…`；119 行竹林视觉不变。
- **LXJ-479 审计/试验（2026-12-16）**：审计其它层——STM/terrain/scatter 均 Z 取反；12 条 CHR/FX 的 `rotation_4`
  全恒等；17 条灯光无朝向；高于 HFL 的 greenbush 12/12、redbush 9/9 全部落在 STM 岩石 bbox 上（不是悬空）。
  试把 MOD exporter 改 Z 取反（actor yaw=client angle）：`PROP_READBACK` 位置 max error 0.000057 cm、UV 0、10 个 mesh
  均仅 1 个 LOD，但同机位草渲染可见改变（rightgrass 均值 +6.1 红，反复截图稳定；回退后 +0.2 红），已回退；最终仍
  X 取反 + actor yaw+180。加 `verify_assets` 局部 bounds 守卫（stale X/Z mesh 会报错）+ `mode reimport`
  （`import_mesh(force=True)`，同路径 replace_existing，重绑槽）；最终 plan SHA `8de32aca…`（rotation_contract 增加
  试验说明）、build ledger `a95bd8b7…`、verify ledger `09b0e81e…`、level manifest `9ad402f6…`；审计脚本
  `Saved/scratch/audit_other_layers.py` → `OTHER_LAYERS_AUDIT: PASS`。

## 10. 下一步

- `LXJ-471` 已完成 CHR 特效（10 火 + 2 烟，32 actor，见 `MAP-FX-17.md`）；`LXJ-472` 已完成 4 个 `Map_17_*` 世界烘焙植被
  （4 mesh + 4 actor，关卡 286，见 `MAP-SCATTER-17.md`）；`LXJ-473` 已修正叶卡颜色来源（绿树/绿草恢复绿色，19 MIC）；
  `LXJ-474` 已修正竹子 Branch 叶卡颜色（diffuse 三色，21 MIC）并按客户端 flags 0x4 应用 HFL；
  `LXJ-475` 已按客户端 flags 0x2 关闭 116 摆件 + 4 散布的投影（5 个 flags=0 摆件保留）；EFFECT 的 self-illum/pick/zorder 未做；
  `LXJ-476` 已恢复旧验收接地规则（HFL − CONTACT_OFFSET − 竹15/草20，全部 121 行）；flags 的 z 规则只保留作研究字段；
  `LXJ-477` 曾按旧四元数恢复 180°，`LXJ-478` 已把真相改为 client axis+angle + 180（MOD X 取反 vs STM/scatter Z 取反；
  119 行不变、两行草修正；旧四元数解释作废）；`LXJ-479` 审计其它层无同类问题，Z 取反对齐试验因草渲染改变回退，
  保留 X 取反 + mesh bounds 守卫/reimport；`LXJ-544` 数据侧按 L114 把非零角 yaw 改为 `(180 − deg(angle)) % 360`
  （旧 +180 仅零角正确；`verify-inputs` 新串 + `Tools/verify_prop_yaw_maps.py`）；`LXJ-545` 重摆 103 两关（L_CharMake/L_CharSelect）；
  `LXJ-546` 重摆 `L_ReplicaMap17` 121 摆件（build/verify ×2 幂等 PASS；grass line30/31 actor yaw 读回 127.8608/123.2772；
  `replica_map_verify --level` `LEVEL_REOPEN: PASS`、LEVEL_PROPS 121/LEVEL_ACTORS 106/LEVEL_FX 32/LEVEL_SCATTER 4/LEVEL_PLAYERSTART 1；
  见 NEXT-SESSION §588）；
- 或 STM collision blob / PlayerStart / 可走性 / PIE；其余 71 张图 / 19 号图按固定载荷管线铺开。
