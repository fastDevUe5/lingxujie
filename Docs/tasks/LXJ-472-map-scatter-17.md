# 任务卡：LXJ-472（map_rebuild · 17 号图 Map_17_* 世界烘焙植被散布）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（固定载荷 MOD 语义 + glTF 世界坐标导出 + 官方 StaticMesh/Interchange/关卡 actor API）。
> 状态：`done`（2026-12-16 完成：语义证明 + 4 mesh + 4 actor、读回/幂等/截图 PASS；偏差见「结果」）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`d3a5185`（LXJ-471 交接）。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-471；做 4 个 `Map_17_*`（`greenbush/greentree/redbush/redtree`）的**散布语义证明 + 世界坐标烘焙摆放**（4 mesh + 4 actor）。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-SCATTER-17.md` / NEXT-SESSION。

## 唯一目标

证明 4 个 `Map_17_*` 是**已烘焙到世界坐标的整图植被**（不是运行时随机散布），并按该语义在 `L_ReplicaMap17` 里幂等摆成 4 个 mesh + 4 个 actor：

- 数据侧：冻结 8 输入（4 个 `Map_17_*.mod`、`17.hfl`、`17.map`、`Saved/ReplicaMap/17/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl`）；
  用已验证的 `export_mod_gltf.parse` 解析 4 个 MOD：chunk 19/64/20/92、顶点 36,404/57,568/38,216/76,590、三角 18,202/30,304/19,108/40,480
  （与 LXJ-471 记录一致）；**顶点已是世界坐标**：每个 chunk 的原始 bbox 中心 x/z ≈ `NODE_TM` translation（实测最大偏差
  284/170/238/150 cm，断言 ≤300 cm；把 `NODE_TM` 再乘一次会使中心位移 >2,000 cm，记录最小值），因此**不再套 NODE_TM**；
  按锚点聚类得实例 19/16/20/23 = **78 棵**（灌木 1 chunk/棵，树 4 chunk/棵：2 leaf + bark + root）；树文件实例几何最低点 − `HFL(x,z)`
  落在 [−500, +50] cm（实测 greentree −391..−10、redtree −445..+42），灌木记录实测范围但不作地面门禁（盲区）；
  4 行 `GX_OBJECT`：translation 全 0、rotation 轴 (0,1,0) 角 0、scale 1、flags 1000002/1000006 → actor 放原点 identity。
- 材质：沿用 LXJ-470 的 opacity→diffuse 规则（opacity 非空用 opacity 贴图 + masked，否则 diffuse）；槽名用 diffuse 名。
  需要的 MIC 只有 `MI_pfefab_tree_leaves_{1,2,3,4}` 与 `MI_basic_tree_bark_01`（**全部已存在，不新建 MIC/贴图**），
  槽名→MIC 映射写入 plan 并读回核对。
- glTF（4 个新资产，≤12，运行中 GUI 编辑器内官方 Interchange 导入）：世界坐标直出，按 LXJ-465/466 已验证的坐标契约
  `glTF = (clientX, clientY, −clientZ)×0.01`（不镜像 X、不减 global-min 高度、不再乘 NODE_TM），三角反序（客户端 CW→glTF CCW，
  同 LXJ-468），UV 写 `(u, 1−v)`（同 LXJ-470）。4 个 `StaticMesh`：`/Game/Replica/Map/17_Objects/Scatter/Meshes/{map_17_greenbush,map_17_greentree,map_17_redbush,map_17_redtree}`。
- 摆位：4 个 `MX_SCATTER_<stem>` `StaticMeshActor`（位置 (0,0,0)、旋转 0、scale 1、网格=各自 mesh）= **4 actor**；关卡
  106 mesh + 23 lighting + 121 props + 32 FX + 4 scatter = **286 actor**。
- 读回：8 个资产（4 mesh + 4 个已有 MIC 的存在/父材质/贴图参数）、4 actor（标签/位置/旋转/缩放/网格/槽材质）、mesh 顶点/三角/槽名、
  关卡 286 与 class counts；build/verify 幂等；截图；更新 `replica_map_verify.py`（`LEVEL_SCATTER: 4`）、`replica_map_lighting.py`、
  `replica_map_fx.py`、`replica_map_objects.py` 的关卡总数契约（286）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 513 节、`Docs/MAP-FX-17.md` §6（4 个 `Map_17_*` 实测记录）。
- 固定载荷：`extracted/Map/map_17_{greenbush,greentree,redbush,redtree}.mod`、`17.hfl`、`17.map`；
  `Saved/ReplicaMap/17/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl`。
- 参照（只作数值/行为参照，不改文件）：`Tools/export_mod_gltf.py`（`parse`/`parse_materials`/group→材质反向索引）、
  `Tools/replica_map_objects.py`（MIC/slot 绑定、Interchange `make_override`、spawn 模式）、`Docs/MAP-REBUILD-17.md`（坐标契约）。
- 官方 UE 机制：`UAssetImportTask` + Interchange（`import_materials=False`、`collision=False`、`build_nanite=False`、
  `recompute_normals=False`）、`UStaticMesh::SetMaterial`、`UStaticMeshComponent::set_static_mesh`、
  `EditorActorSubsystem.spawn_actor_from_class`、`LevelEditorSubsystem.save_current_level()`。

## 官方 UE 机制三问

1. **官方机制**：Map 域植被模型是 MOD 静态网格；散布坐标已写进 MOD 的 chunk（世界坐标/NODE_TM），不是引擎粒子或程序化散布。
   UE 官方等价做法是把整张 MOD 作为 **1 个 `UStaticMesh`**，世界坐标直接烘进顶点，actor 放原点 identity（官方
   `UStaticMesh` + `UStaticMeshComponent` + `LevelEditorSubsystem`）。不引入 Niagara / PCG / 运行时随机散布（源数据没有该机制）。
2. **官方叫什么 / 源码位置**：`UAssetImportTask`（`AssetImportTask.h:25`）、`IAssetTools::ImportAssetTasks`（`IAssetTools.h:542`）、
   `UStaticMesh::SetMaterial`（`StaticMesh.h:2367`）、`LevelEditorSubsystem`、`EditorActorSubsystem`；
   glTF→UE 单位/轴映射 `GltfUnitConversionMultiplier=100`、`(x,z,y)`（`InterchangeGltfPrivate.h:24`，已由 LXJ-466 实测）。
3. **与现在差在哪**：`L_ReplicaMap17` 有 106 地图 mesh + 121 摆件 + 32 FX，但没有 4 个 `Map_17_*`；旧的 `export_mod_gltf`
   对“顶点已在世界坐标”的 chunk 走 `needs_chunk_transform` 启发式，并有 X 镜像与全局最低点 pivot，**不适用于整图散布**
   （会把整张图镜像/整体抬高或误套 NODE_TM）；本卡新工具按世界坐标直出，复用其已验证的解析与材质索引规则。

## 允许修改

- 新增 `Tools/replica_map_scatter.py`、`Docs/MAP-SCATTER-17.md`、`Docs/tasks/LXJ-472-map-scatter-17.md`。
- `Tools/replica_map_verify.py`（`LEVEL_SCATTER: 4` + 286）、`Tools/replica_map_lighting.py`（verify 允许 `MX_SCATTER_*`）、
  `Tools/replica_map_fx.py`（verify/build 的关卡总数改 286 并计 4 个 scatter）、`Tools/replica_map_objects.py`（verify 的
  StaticMeshActor/关卡总数契约同步 263/286，不改摆件逻辑）、`Tools/audit_data.py`（SKILL token `replica_map_scatter.py`）。
- `Docs/SKILL-MAP-RECON.md`（§1b/§6 散布入口与契约）、`Docs/DATA-MAP.md`、`Docs/MAP-REBUILD-17.md`、`Docs/MAP-OBJECTS-17.md`/
  `Docs/MAP-FX-17.md`（下一步/契约同步）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/workflow/lessons.json`（如有新错误/返工）、`Docs/WORKFLOW-CORE.md`（由 retro 生成）。
- 本地（不入 git）：`Saved/ReplicaMapScatter/17/**`、`Saved/Screenshots/**`、`/Game/Replica/Map/17_Objects/Scatter/**`（4 mesh）、
  `/Game/Maps/L_ReplicaMap17.umap`。

## 禁止

- 不改固定载荷（`map_17_*`/`17.hfl`/`17.map`/`map_objects.jsonl`/纹理账/研究区）；不改 106 地图网格、121 摆件、32 FX、23 灯光/氛围；
  不改 `L_Character`、`/Game/Moxiang/**`、`/Game/Replica/Map/17_Materials/**`、已有 `/Game/Replica/Map/17_Objects/{Meshes,Materials,FX}`。
- 不新建 MIC/贴图/材质（复用已有 5 个 MIC）；不加 collision/PlayerStart/玩法；不做其余 71 图/19 号图。
- 不重建关卡；不关闭/重启 GUI 编辑器；4 个新资产 ≤12，在运行中的 GUI 编辑器内经 `uepy.sh` 官方 API 导入（不关编辑器、不走 commandlet）。
- 不跑 `Tools/RunGame.ps1`；不改阈值/删检查；不用改期望值掩盖失败。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 数据侧：`replica_map_scatter.py --verify-inputs`（8 输入哈希、4 MOD chunk/顶点/三角、世界坐标中心≈NODE_TM、聚类 78 实例、
   树地面门禁、4 行 identity、材质→已有 MIC 映射）→ `Saved/ReplicaMapScatter/17/scatter_plan.json` + `ledger.json`；
   `--convert` 写 4 个世界坐标 glTF（不镜像 X/不减高度/不套 NODE_TM、三角反序、UV 1−v）；`--verify` 重跑确定性。
3. GUI 编辑器中 `{"mode":"build"}`：确保 4 个 mesh 导入（官方 Interchange）→ 槽绑已有 MIC → 清旧 `MX_SCATTER_*` →
   摆 4 个 `MX_SCATTER_<stem>` actor 于原点 identity → 保存关卡 → 读回；`SCATTER_BUILD: PASS`；重跑 `SCATTER_RERUN_CHANGED: 0`。
4. `{"mode":"verify"}` 两次：4 mesh（顶点/三角/槽名/槽材质）、4 actor、关卡 286、class counts → `SCATTER_VERIFY: PASS`、
   第二次 `RERUN_CHANGED: 0`。
5. 契约：`replica_map_verify.py` 加 `LEVEL_SCATTER: 4` 与 286 → `LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 /
   LEVEL_SCATTER: 4 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS`；
   `replica_map_lighting.py` verify → `LIGHTING_VERIFY: PASS`；`replica_map_fx.py` verify → `FX_VERIFY: PASS`（286）；
   `replica_map_objects.py` verify 契约同步后 → `OBJECTS_VERIFY: PASS`（如工具可跑）。
6. 截图：默认广场机位（8950,-6200,3900 yaw 0 pitch -2）→ `Saved/Screenshots/ReplicaMap17_scatter_plaza.png`；
   门楼/树近景（18500,-6500,4300 yaw 210 pitch 5）→ `…_scatter_gate.png`；俯瞰散布（12000,-12000,30000 yaw 0 pitch -68）
   → `…_scatter_aerial.png`；结束停默认机位（`Tools/reset_view.py`），`Status.ps1` 默认视角 yes、windows none。
7. 写 `Docs/MAP-SCATTER-17.md`（语义证明、实例/材质表、4 actor、坐标契约、复现命令+期望、覆盖/盲区）；同步 SKILL/DATA-MAP/MAP-*；
   `audit_data.py` 加 token；retro（如有新错误）；门禁 + NEXT-SESSION + handoff。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_scatter.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / MODELS: 4 / CHUNKS: 195 / VERTICES: 208778 / TRIANGLES: 108094 / INSTANCES: 78 / WORLD_BAKED: PASS / INPUTS: PASS
py Tools\replica_map_scatter.py --convert
# GLTF_WRITTEN: 4 / GLTF_VERTICES: 807266 / GLTF_TRIANGLES: 108094 / PRIMITIVES: 18
# SCATTER_PLAN_SHA256: a3d1061f9b7c5f1d3954233ce6d6ca9bb900e6bfb92a3b061ffc4c8e27341a99 / CONVERT: PASS
py Tools\replica_map_scatter.py --verify
# RERUN_CHANGED: 0 / SCATTER_PLAN_SHA256: a3d1061f… / SCATTER_PLAN_VERIFY: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# MESHES_IMPORTED: 4 / SLOTS_BOUND: 18 / ACTORS_SPAWNED: 4 / MESHES: 4/4 / MICS: 5/5 / SLOTS: 18/18
# SCATTER_ACTORS: 4 / SCATTER_MISMATCH: 0 / PROBLEMS: 0 / LEVEL_TOTAL_ACTORS: 286 / CLASS_MISMATCH: 0 / SCATTER_BUILD: PASS
# 再跑：SCATTER_ACTORS_REMOVED: 4 / MESHES_IMPORTED: 0 / SLOTS_BOUND: 0 / SCATTER_RERUN_CHANGED: 0 / SCATTER_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# ASSETS: 4/4 / MICS: 5/5 / SLOTS: 18/18 / SCATTER_ACTORS: 4 / SCATTER_MISMATCH: 0 / PROBLEMS: 0
# LEVEL_TOTAL_ACTORS: 286 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / SCATTER_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCATTER: 4 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# ASSETS: 7/7 / FIRE_ACTORS: 30 / SMOKE_ACTORS: 2 / FX_ACTORS: 32 / FX_MISMATCH: 0 / PROBLEMS: 0 / LEVEL_TOTAL_ACTORS: 286 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / FX_VERIFY: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：8 输入哈希；4 MOD 的 chunk/顶点/三角/原始包围盒；chunk bbox 中心≈NODE_TM translation 与二次套用位移（世界坐标证据）；
  78 个实例聚类与 chunk 组成；树文件实例地面贴合门禁；4 行 identity；材质→已有 MIC 映射；4 个 glTF 的确定性、
  顶点/三角/槽名/世界坐标包围盒；4 个 mesh 资产读回（顶点/三角/槽名/槽材质）；4 个 actor 原点 identity/网格；关卡 286 与 class counts；
  build/verify 幂等；截图与现场恢复。
- 盲区：**没有运行原客户端**，`NODE_TM` 的运行时用途（旋转/缩放是否参与渲染）未由反编译证明，只由 geo(base)−HFL 与顶点世界坐标证据
  证明“按世界坐标直接摆放”；灌木实例底点 − HFL 不在 [−500,+50]（实测 −816..+1415 cm），推断其落在 STM 高台/建筑上，未逐一核实；
  绿色树用 diffuse leaves_6–9，但 LXJ-470 的 opacity→BaseTex 规则使它与红树都显示 opacity 贴图（leaf 4/2/3/1）的颜色，绿/红差异未表达；
  顶点法线/绕序/UV 的 glTF 规则沿用 LXJ-470/468 已验证约定（未对新 4 模型逐顶点对照客户端渲染）；
  NODE_TM 的 scale 与已烘入顶点的关系未反解；不做 collision/可走性/PIE/玩法；观感只由截图证明（不做像素阈值）；
  Content 与截图不入 git，可按本卡命令重建；重跑 `replica_map_import.py mode_level` 会清空 lighting/props/FX/scatter，需重跑四个 build。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改材质/删检查/改期望值或非官方绕路掩盖。
导入/读回失败先看日志（Interchange 错误、槽名），不重启编辑器（规则 2b）。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 514 节（工作提交 + 指针提交）；验收：`INPUTS: PASS`（`WORLD_BAKED: PASS`、78 实例）、
  `CONVERT: PASS`（`SCATTER_PLAN_SHA256: a3d1061f…`）、`SCATTER_BUILD: PASS`（4 mesh + 4 actor，286）、
  `SCATTER_VERIFY: PASS`（`RERUN_CHANGED: 0`）、`LEVEL_REOPEN: PASS`（106/121/32/4/23 = 286）、灯光/FX/摆件回归 PASS。
- 偏差：4 个新 mesh 在运行中 GUI 编辑器内经官方 Interchange 导入（≤12，未关编辑器）；复用 5 个已有 MIC（不新建）；
  绿树/红树 diffuse 颜色差异受 LXJ-470 opacity→BaseTex 规则限制；灌木底点与 HFL 不齐未逐一核实。
- 完整证据：`Docs/NEXT-SESSION.md` 新节 / `Docs/MAP-SCATTER-17.md`。
