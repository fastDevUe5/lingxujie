# 17 号图 `Map_17_*` 世界烘焙植被散布（LXJ-472）

> 本文是 4 个 `Map_17_*` 的**语义证明 + 资料表 + 复现命令 + 覆盖/盲区**。前置卡：LXJ-465/466
> （[`MAP-REBUILD-17.md`](MAP-REBUILD-17.md)）、LXJ-469（[`MAP-LIGHTING-17.md`](MAP-LIGHTING-17.md)）、
> LXJ-470（[`MAP-OBJECTS-17.md`](MAP-OBJECTS-17.md)）、LXJ-471（[`MAP-FX-17.md`](MAP-FX-17.md)）。
> 本卡接 LXJ-471；4 个 `Map_17_*` 从“只调研记录”变为**4 个世界坐标静态网格 + 4 个原点 actor**。
> **LXJ-480 更新（2026-12-16）**：`L_ReplicaMap17` 在 4 个 scatter actor 之后再加 `MX_PLAYERSTART`，最终 **287 actor**；
> 106 STM+terrain 已启用 complex-as-simple 碰撞；见 [`MAP-COLLISION-17.md`](MAP-COLLISION-17.md)。
> 本文“286 actor / 不建 collision/PlayerStart”是 LXJ-472 当时状态；最后一步须跑 `replica_map_collision.py`。

## 1. 结论（先看这里）

- 4 个 `Map_17_*` 是**整图植被层**：MOD 里 19/64/20/92 个 chunk 的**顶点已经写在客户端世界坐标（cm）里**，每块 chunk 的
  原始 bbox 中心 x/z 就落在自己的 `NODE_TM` translation 上（全部 195 块最大偏差 **284.0 cm**，断言 ≤300）；把 `NODE_TM`
  再乘一次（平移/旋转/缩放）会让任一块中心至少移动 **9,124 cm**（断言 ≥2000）；树实例的地面最低点 − `HFL(x,z)` 为
  −445..+42 cm（根埋在土里约 0.4–4.5 m），即**按世界坐标直接摆放**才和地形对齐；旧“巨大树盖过门楼”正是二次套用
  `NODE_TM` 的后果。
- 没有运行时散布规则：研究区没有 scatter 字段/触发；4 行 `GX_OBJECT` 的 translation 全 0、rotation 轴 (0,1,0) 角 0、
  scale 全 1（flags 1000002/1000006 仍未解码）。因此官方 UE 等价做法是**每张 MOD 一个 `UStaticMesh`**（世界坐标烘进顶点），
  4 个 actor 在原点 identity。**不是** Niagara / PCG / 运行时随机。
- 按锚点聚类实例 **19/16/20/23 = 78 棵**：灌木 `greenbush`/`redbush` 每实例 1 chunk；树 `greentree`/`redtree` 每实例 4 chunk
  （2 leaf + bark + root）。实例最小间距 1,518 cm，聚类无歧义。
- 资产 **4 个新 `StaticMesh`**（≤12，运行中 GUI 编辑器内官方 Interchange 导入，未关编辑器）；18 个槽绑 **9 个 MIC**：
  LXJ-472 复用 LXJ-470 已有的 5 个（`MI_pfefab_tree_leaves_{1..4}`、`MI_basic_tree_bark_01`）；**LXJ-473 修正叶卡颜色来源**后
  新增 4 个绿色叶 MIC（`MI_pfefab_tree_leaves_{6..9}`，BaseTex = diffuse 贴图），把 `greenbush`/`greentree` 的 8 个槽改绑到
  diffuse 颜色（红树/树皮仍用旧 5 个）；**不新建贴图**。
- 关卡 `L_ReplicaMap17` 现为 **286 actor** = 106 地图网格 + 23 灯光/氛围 + 121 摆件 + 32 FX + **4 scatter**
  （`MX_SCATTER_map_17_{greenbush,greentree,redbush,redtree}`）。

## 2. 固定输入（8 个 SHA-256 冻结）

| 输入 | SHA-256 |
| --- | --- |
| `extracted/Map/map_17_greenbush.mod` | `7cc12f3f644d5622bf18d3e670042a5f8451c847302acb0a265f4d6214929aca` |
| `extracted/Map/map_17_greentree.mod` | `4a9b9c61f6675ac967c26af5e6715cb16aae3611d57f665977c74b3a14d3f63f` |
| `extracted/Map/map_17_redbush.mod` | `9d88eb116dba150e640dff2d050f39a7299fdcc1ea0fb7d1bb4944458a57dae0` |
| `extracted/Map/map_17_redtree.mod` | `cadf0296317382e0eb4be05d9cabf9ac06c0842b6e5912506b584d1056419583` |
| `extracted/Map/17.hfl` | `2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8` |
| `extracted/Map/17.map` | `2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe` |
| `Saved/ReplicaMap/17/map_objects.jsonl` | `ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9` |
| `Saved/ReplicaTexture/assets.jsonl` | `d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd` |

## 3. 语义证明（world_baked）

每块 chunk（`export_mod_gltf.parse`，已验证的 MOD 布局）：

| MOD | chunk | 顶点 | 三角 | 原始包围盒 min (client cm) | max (client cm) | bbox 中心−NODE_TM 最大 (cm) | 二次套 NODE_TM 最小位移 (cm) |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: |
| `map_17_greenbush` | 19 | 36,404 | 18,202 | 3424.91, 2619.51, 6340.19 | 46447.83, 7368.69, 46165.61 | 259.2 | 9,124.2 |
| `map_17_greentree` | 64 | 57,568 | 30,304 | 2972.53, 1122.75, 1954.56 | 30357.43, 7664.70, 46485.69 | 149.9 | 10,525.6 |
| `map_17_redbush` | 20 | 38,216 | 19,108 | 3295.10, 1899.33, 8796.17 | 44982.66, 6775.15, 46520.32 | 238.2 | 18,483.9 |
| `map_17_redtree` | 92 | 76,590 | 40,480 | 2864.94, 1080.59, 1473.27 | 44234.29, 8825.11, 47318.14 | 284.0 | 9,497.2 |

- 中心−NODE_TM 的完整口径：逐块比较 `|bbox_center.x − NODE_TM[1]|` 与 `|bbox_center.z − NODE_TM[3]|`（195 块全部 ≤ 284.0 cm）。
- 二次套用口径：`export_mod_gltf.transform_points(positions, node_tm, use_scale=True)` 后的 bbox 中心到原始中心的距离（195 块最小 9,124.2 cm）。
- 实例地面贴合：`实例几何最低 y − HFL(实例锚点 x,z)`，树：greentree −391..−10 cm、redtree −445..+42 cm（gated −500..+50）；
  灌木：greenbush −676..+1415 cm、redbush −816..+970 cm（只记录，不作地形门禁——见盲区）。

实例统计：

| MOD | 类型 | 实例数 | chunk/实例 | 实例锚点最小间距 (cm) | 地面残差 (cm) |
| --- | --- | ---: | ---: | ---: | --- |
| `map_17_greenbush` | bush | 19 | 1 | 1,518.2 | −676..+1415（记录） |
| `map_17_greentree` | tree | 16 | 4（2 leaf + bark + root） | 2,290.9 | −391..−10（gated） |
| `map_17_redbush` | bush | 20 | 1 | 2,259.3 | −816..+970（记录） |
| `map_17_redtree` | tree | 23 | 4（2 leaf + bark + root） | 2,054.7 | −445..+42（gated） |

实例锚点（`NODE_TM` 的 x/z，client cm）逐一列在 `Saved/ReplicaMapScatter/17/scatter_plan.json` 的
`models[].instances[]`（78 行，含 chunk 名、实例 bbox、base/top y、HFL 高度、残差）。

`GX_OBJECT` 行（来自 `map_objects.jsonl`）：

| 行 | source_name | flags | translation | rotation (axis+角) | scale |
| ---: | --- | ---: | --- | --- | --- |
| 20 | `Map_17_GreenBush.MOD` | 1000006 | 0,0,0 | (0,1,0) + 0 | 1,1,1 |
| 21 | `Map_17_GreenTree.MOD` | 1000002 | 0,0,0 | (0,1,0) + 0 | 1,1,1 |
| 22 | `Map_17_RedBush.MOD` | 1000002 | 0,0,0 | (0,1,0) + 0 | 1,1,1 |
| 56 | `Map_17_RedTree.MOD` | 1000002 | 0,0,0 | (0,1,0) + 0 | 1,1,1 |

## 4. glTF 坐标/绕序/UV 契约（LXJ-472）

- 顶点：**不套 NODE_TM、不镜像 X、不减 global-min 高度**；直接按 LXJ-465/466 契约
  `glTF = (clientX, clientY, −clientZ) × 0.01`（米）。Interchange 乘 100 并映射 (x,z,y) → UE `(clientX, −clientZ, clientY)` cm。
- 绕序：源三角（Direct3D 顺时针前面）写 `a,b,c → a,c,b`（与 LXJ-470 同一反序；glTF 2.0 正面 CCW）。
- 法线：`(nx, ny, −nz)`；UV：`(u, 1−v)`（同 LXJ-470 的 MOD 摆件规则，未对新 4 模型逐顶点对照客户端渲染）。
- glTF 材质名 = diffuse 名（Interchange 清洗成槽名）；每模型按材质合并 primitive（4/5 个），顶点在 primitive 间复制，
  因此 UE 读回顶点 = 各 primitive 顶点数之和（`807,266`，源 208,778 顶点在多个材质组间复用后重复计入）。

| MOD | glTF | 字节 | glTF SHA-256（前 12） | glTF 顶点 | 三角 | primitive | 槽 |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| `map_17_greenbush` | `gltf/map_17_greenbush.gltf` | 6,362,528 | `b0fc5b670cb2` | 145,616 | 18,202 | 4 | 4 |
| `map_17_greentree` | `gltf/map_17_greentree.gltf` | 9,584,832 | `5154db6aed31` | 218,848 | 30,304 | 5 | 5 |
| `map_17_redbush` | `gltf/map_17_redbush.gltf` | 6,679,044 | `b2ba65390440` | 152,864 | 19,108 | 4 | 4 |
| `map_17_redtree` | `gltf/map_17_redtree.gltf` | 12,983,852 | `c12a6a3bc0e7` | 289,938 | 40,480 | 5 | 5 |

## 5. 材质：18 槽 → 9 个 MIC（LXJ-473 起绿色叶用 diffuse 作 BaseTex）

槽名来自 diffuse 名（`slot_name = Interchange 清洗后的 diffuse 名`）。规则（LXJ-473 修正）：`opacity` 非空 → masked；
`pfefab_tree_leaves_*` 的 diffuse 与 opacity 不同时，**diffuse 是颜色**（绿 6–9 / 红 1–4）、opacity 只有 alpha 有效
（二者 alpha 逐像素相同：0/16384 像素差>8）。LXJ-472 初版沿用 LXJ-470 的“opacity 作 BaseTex”，把绿色层全染成红色；
owner 指出“摆件有些地方感觉没对”后查实并修正（LXJ-473）。

| MOD | 材质槽（slot_name） | diffuse（颜色） → opacity（alpha） | MIC（`/Game/Replica/Map/17_Objects/Materials/`） | 贴图资产 |
| --- | --- | --- | --- | --- |
| greenbush/greentree | `Pfefab_tree_leaves_9_tif` | leaves_9 → leaves_4 | `MI_pfefab_tree_leaves_9`（LXJ-473 新增） | `/Game/Replica/Textures/Map/pfefab_tree_leaves_9__tif` |
| greenbush/greentree | `Pfefab_tree_leaves_7_tif` | leaves_7 → leaves_2 | `MI_pfefab_tree_leaves_7`（新） | `…/pfefab_tree_leaves_7__tif` |
| greenbush/greentree | `Pfefab_tree_leaves_8_tif` | leaves_8 → leaves_3 | `MI_pfefab_tree_leaves_8`（新） | `…/pfefab_tree_leaves_8__tif` |
| greenbush/greentree | `Pfefab_tree_leaves_6_tif` | leaves_6 → leaves_1 | `MI_pfefab_tree_leaves_6`（新） | `…/pfefab_tree_leaves_6__tif` |
| greentree/redtree | `Basic_Tree_Bark_01_tif` 或 `basic_tree_bark_01_tif` | bark_01 → bark_01 | `MI_basic_tree_bark_01`（LXJ-470 已有） | `…/basic_tree_bark_01__tif` |
| redbush/redtree | `Pfefab_tree_leaves_4/2/3/1_tif` | leaves_4/2/3/1 → 同 | `MI_pfefab_tree_leaves_4/2/3/1`（已有） | `…/pfefab_tree_leaves_*__tif` |

- 9 个 MIC 都读回 parent `M_Map17_Masked`、`BaseTex` 正确；greenbush/greentree 的 8 个槽已改绑到 4 个绿色 MIC（LXJ-473），
  红树/红灌木与树皮槽不变。**不新建贴图**（leaves_6–9 的 `__tif` 已在 `/Game/Replica/Textures/Map`）。
- 同一修正也覆盖 LXJ-470 摆件：`basic_tree_04`/`basic_bush_01`（绿树/绿灌木）8 槽 → leaves_9/7/8/6；
  `basic_grass_02`（绿草，diffuse grass_4–6、opacity grass_1–3）3 槽 → `MI_pfefab_grass_{5,4,6}`；共 7 个新 MIC、11 个 props 槽。
  bamboo 的 `Branch_*` 在 LXJ-474 也改为 diffuse（见 `MAP-OBJECTS-17.md` §4）：客户端材质只用 diffuse 贴图、opacity 槽 6 未被引用；
  因此本卡“bamboo 统一绿色”的例外已作废。
- **法线/镜像核查（LXJ-473）**：把每个 scatter chunk 的导出（glTF 轴，`a,c,b` 反绕序）与源 vertex normal 比对 → 顶点法线·几何
  法线同向 **100%**（36,404/57,568/38,216/76,590 顶点，0 反向；与 LXJ-468 同口径）；把 4 个 scatter MOD 与 LXJ-470 同模树
  （basic_tree_01/04、basic_bush_01/02）按顶点序做 Kabsch：**proper（det=+1）rms=0.00**（Bark/Leaf 精确对；灌木/非均匀 scale
  对 rms 0.02–76），顶点/旋转/缩放与 NODE_TM 烘焙一致，**没有漏镜像**。导出三角/法线/UV 规则不变。
- 组材质索引沿用已验证的反向映射（`material_index = len(materials) − 1 − group_mtl`），本卡新增了名称校验：
  `Bark*`/`Root*` chunk 必须映射到 bark 材质，`Leaf*`/`Basic_Bush_*` 必须映射到 leaf 材质，4 个 MOD 全部通过。

## 6. 4 个 actor（`L_ReplicaMap17`）

| label | mesh asset | 位置/旋转/缩放 | UE bounds origin（cm） | UE bounds extent（cm） |
| --- | --- | --- | --- | --- |
| `MX_SCATTER_map_17_greenbush` | `…/Scatter/Meshes/map_17_greenbush` | (0,0,0) / 0 / 1 | 24936.37, −26252.90, 4994.10 | 21511.46, 19912.71, 2374.59 |
| `MX_SCATTER_map_17_greentree` | `…/Scatter/Meshes/map_17_greentree` | (0,0,0) / 0 / 1 | 16664.98, −24220.12, 4393.73 | 13692.45, 22265.57, 3270.97 |
| `MX_SCATTER_map_17_redbush` | `…/Scatter/Meshes/map_17_redbush` | (0,0,0) / 0 / 1 | 24138.88, −27658.24, 4337.24 | 20843.78, 18862.08, 2437.91 |
| `MX_SCATTER_map_17_redtree` | `…/Scatter/Meshes/map_17_redtree` | (0,0,0) / 0 / 1 | 23549.62, −24395.70, 4952.85 | 20684.67, 22922.44, 3872.26 |

- 期望 bounds = 原始包围盒按 `UE = (client x, −client z, client y)` 直接换算（origin/extent 见 plan）；UE 读回
  `actor.get_actor_bounds(False)` 与期望偏差 ≤1 cm（4/4），证明**网格确实按世界坐标落位、没有二次平移/旋转/镜像**。
- 网格导入：官方 `UAssetImportTask` + Interchange（`import_materials=False`、`recompute_normals=False`、`build_nanite=False`、
  `collision=False`，4 个新 `StaticMesh` 在 `/Game/Replica/Map/17_Objects/Scatter/Meshes/`）；18 槽用
  `UStaticMesh::SetMaterial` 绑到 MIC 并保存资产；actor 用 `EditorActorSubsystem.spawn_actor_from_class` +
  `UStaticMeshComponent::set_static_mesh`，`LevelEditorSubsystem.save_current_level()` 保存。

## 7. 复现命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_scatter.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / MODELS: 4 / CHUNKS: 195 / VERTICES: 208778 / TRIANGLES: 108094 / INSTANCES: 78
# WORLD_CENTER_OFFSET_MAX_CM: 284.0 / DOUBLE_TRANSFORM_MIN_CM: 9124.2 / TREE_GROUND_RESIDUAL_CM: -445..42
# BUSH_GROUND_RESIDUAL_CM: -816..1415 / SLOTS: 18 / MICS: 9 / TEXTURES_MISSING: 0 / WORLD_BAKED: PASS / INPUTS: PASS
py Tools\replica_map_scatter.py --convert
# GLTF_WRITTEN: 4 / GLTF_VERTICES: 807266 / GLTF_TRIANGLES: 108094 / PRIMITIVES: 18
# SCATTER_PLAN_SHA256: 1980c25b3a40688afba63b0238d71aa89c00c8af77aa024da018dfeac424fc38 / CONVERT: PASS
# （LXJ-473 只改颜色来源，4 个 glTF 哈希不变：b0fc5b67… / 5154db6a… / b2ba6539… / c12a6a3b…）
py Tools\replica_map_scatter.py --verify
# RERUN_CHANGED: 0 / SCATTER_PLAN_SHA256: 1980c25b… / SCATTER_PLAN_VERIFY: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# MESHES_IMPORTED: 4 / SLOTS_BOUND: 18 / ACTORS_SPAWNED: 4 / MESHES: 4/4 / MICS: 9/9 / SLOTS: 18/18
# SCATTER_ACTORS: 4 / SCATTER_MISMATCH: 0 / PROBLEMS: 0 / LEVEL_TOTAL_ACTORS: 286 / CLASS_MISMATCH: 0 / SCATTER_BUILD: PASS
# 再跑：SCATTER_ACTORS_REMOVED: 4 / MESHES_IMPORTED: 0 / SCATTER_RERUN_CHANGED: 0 / SCATTER_BUILD: PASS
# LXJ-473 后首次重新 build：SCATTER_ACTORS_REMOVED: 4 / MESHES_IMPORTED: 0 / SLOTS_BOUND: 8 / SCATTER_RERUN_CHANGED: 1；
# 再跑：SLOTS_BOUND: 0 / SCATTER_RERUN_CHANGED: 0 / SCATTER_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# ASSETS: 4/4 / MICS: 9/9 / SLOTS: 18/18 / SCATTER_ACTORS: 4 / SCATTER_MISMATCH: 0 / PROBLEMS: 0
# LEVEL_TOTAL_ACTORS: 286 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / SCATTER_VERIFY: PASS
# （SCATTER_LEDGER_SHA256: 4d341c750a4b48a4def5e2158993be4395c6b1cbdf52bc4c74aa2cdffc7da6bd）

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCATTER: 4 / LEVEL_SCAFFOLD_ACTORS: 23
# LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
# （LEVEL_MANIFEST_SHA256: 812a328a38b599e219191e952c7f698b9bb0eb53e9aac9bef2780a88a7c7850d）
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# ASSETS: 7/7 / FIRE_ACTORS: 30 / SMOKE_ACTORS: 2 / FX_ACTORS: 32 / FX_MISMATCH: 0 / PROBLEMS: 0
# LEVEL_TOTAL_ACTORS: 286 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / FX_VERIFY: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools\log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

LXJ-473 的摆件侧（LXJ-470 工具）命令与期望：

```powershell
py Tools\replica_map_objects.py --verify-inputs   # INPUT_HASH_MISMATCH: 0 / MODELS: 10 / MATERIALS: 19 / INPUTS: PASS
py Tools\replica_map_objects.py --verify          # RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# LXJ-473 后首次：MESHES_IMPORTED: 0 / MICS_CREATED: 7 / SLOTS_CHANGED: 11 / MESH_ASSETS: 10/10 / MIC_ASSETS: 19/19
# ASSETS_RERUN_CHANGED: 1；再跑：MICS_CREATED: 0 / SLOTS_CHANGED: 0 / ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # MESH_ASSETS: 10/10 / MIC_ASSETS: 21/21 / OBJECTS_VERIFY: PASS（LXJ-474 后）
```

截图（MCP `CaptureViewport`；`annotations` 六字段全填、`maxLabelDistance: 0`；Camera 只是单帧，未改编辑器相机）：

```powershell
# 默认广场机位：8950,-6200,3900 yaw 0 pitch -2 → Saved/Screenshots/ReplicaMap17_scatter_plaza.png
# 门楼/树近景：18500,-6500,4300 yaw 210 pitch 5 → Saved/Screenshots/ReplicaMap17_scatter_gate.png
# 俯瞰散布：12000,-12000,30000 yaw 0 pitch -68 → Saved/Screenshots/ReplicaMap17_scatter_aerial.png
# 旧图（LXJ-473 前，全红）保留了 _before 后缀：ReplicaMap17_scatter_{plaza,gate,aerial}_before.png
```

## 8. 覆盖范围与盲区

- **覆盖（measured）**：8 个输入哈希；4 个 MOD 的 chunk/顶点/三角/原始包围盒（与 LXJ-471 记录逐值相等）；
  195 块 chunk 的 bbox 中心≈`NODE_TM` translation（≤284.0 cm）与二次套用位移（≥9,124.2 cm）；
  78 个实例聚类（19/16/20/23）与 chunk 组成（1/4/1/4）；树实例地面贴合门禁（−445..+42 cm）；4 行 `GX_OBJECT` identity；
  组材质反向映射 + chunk 名（Bark/Root vs Leaf/Bush）校验；18 槽→9 个 MIC（母材质/BaseTex 读回；LXJ-473 后 greenbush/greentree
  绑定 leaves_9/7/8/6）；法线·绕序同向 100%；与 LXJ-470 同模树 Kabsch proper det=+1 rms=0.00；diffuse/opacity alpha 逐像素相同；
  4 个 glTF 的字节/哈希/顶点/三角/primitive/槽名/确定性；4 个 mesh 资产读回（顶点 807,266 / 三角 108,094 / 槽名 / 槽材质）；
  4 个 actor（标签/位置/旋转/缩放/网格/get_actor_bounds origin+extent ≤1 cm/cast_shadow=false）；关卡 286 与 class counts；
  build/verify 幂等（`SCATTER_RERUN_CHANGED: 0` / `RERUN_CHANGED: 0`）；灯光/FX/摆件/关卡 verify 回归 PASS；截图。
- **盲区（未证明 / 未做）**：
  - **未运行原客户端**；`NODE_TM` 的运行时用途（旋转/缩放是否参与渲染）没有反编译证据，本卡只证明“顶点已是世界坐标、
    直接摆放与 HFL 对齐”；把 `NODE_TM` 再乘一次的渲染结果未被拍照对比。
  - 灌木实例底点 − `HFL` 不在树的门禁区间（−816..+1415 cm）；推断它们落在 STM 建筑/高台附近（邻近 STM 顶点最高约 4.5–7 m），
     **未逐一核实**，也无法排除个别灌木悬空；`flags` 的 0x4 (APPLY_HFIELD) 与 0x2 (EFFECT) 语义已由 LXJ-474/475 解码
     （客户端 `GXObject.cpp:390` / `:340-348`）。
  - glTF 绕序/UV `(u,1−v)`/法线 `(nx,ny,−nz)` 沿用 LXJ-468/470 已验证规则，**没有对这 4 个模型逐顶点对照客户端渲染**；
    `NODE_TM` 的 scale 与顶点已烘焙的关系没有反解。
  - 材质颜色已按“diffuse 携色、opacity 取 alpha”修正（LXJ-473）：alpha 逐像素相同（0/16384，差>8）与 RGB 均值是离线统计，
    **没有与原客户端逐像素比对**；bamboo 的 3 种 diffuse 叶色由客户端材质代码（只用 diffuse、opacity 槽 6 未引用）确定；
    4 个散布 actor 的 `EFFECT(0x2)` 已由 LXJ-475 实现为 `cast_shadow=false`（**只关投影**；`EnableSelfIllumin`/pick/zorder 未做，见
    `MAP-OBJECTS-17.md` §8）；`pfefab_tree_leaves_5` 固定载荷缺（未用）。
  - 不建 collision（导入时 `collision=False`）/不建 PlayerStart；不做可走性/PIE/玩法；不跑 `RunGame.ps1`。
  - 观感只由 3 张截图证明，无像素阈值；Content（4 mesh）与截图不入 git，可按本卡命令重建；
    重跑 `replica_map_import.py mode_level` 会清空 lighting/props/FX/scatter，需依次重跑
    `replica_map_lighting.py` → `replica_map_objects.py` → `replica_map_fx.py` → `replica_map_scatter.py` 的 `{"mode":"build"}`。
  - 其余 71 张图 / 19 号图不在本卡。

## 9. 改动文件

- 新增：`Tools/replica_map_scatter.py`、`Docs/MAP-SCATTER-17.md`、`Docs/tasks/LXJ-472-map-scatter-17.md`。
- 修改：`Tools/replica_map_verify.py`（加 `LEVEL_SCATTER: 4` 与 286 契约）、`Tools/replica_map_lighting.py`（verify 允许
  `MX_SCATTER_*`）、`Tools/replica_map_fx.py`（build/verify 关卡总数 286 + 4 scatter）、`Tools/replica_map_objects.py`
  （verify 的 StaticMeshActor 263 / 关卡总数 286 契约同步）、`Tools/audit_data.py`（SKILL token `replica_map_scatter.py`）、
  `Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`、`Docs/MAP-LIGHTING-17.md`、`Docs/MAP-OBJECTS-17.md`、
  `Docs/MAP-FX-17.md`、`Docs/MAP-REBUILD-17.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`（retro，如有）。
- 本地（不入 git）：`Saved/ReplicaMapScatter/17/**`（plan/conversion/gltf/build/verify）、
  `Saved/Screenshots/ReplicaMap17_scatter_{plaza,gate,aerial}.png`、
  `/Game/Replica/Map/17_Objects/Scatter/Meshes/*`（4 mesh）、`/Game/Maps/L_ReplicaMap17.umap`（286 actor）。
- **LXJ-473 修补（2026-12-16）**：`replica_map_scatter.model_materials` 改为 diffuse 着色；新增 `MI_pfefab_tree_leaves_{6,7,8,9}`
  （4 个 MIC），重绑 greenbush/greentree 的 8 个槽；同时修 `replica_map_objects`（+ `MI_pfefab_grass_{4,5,6}`，共 7 个新 MIC、
  11 个 props 槽），plan SHA 变为 `1980c25b…`；验证 `MICS: 9/9 / SCATTER_VERIFY: PASS / RERUN_CHANGED: 0`。
- **LXJ-475 修补（2026-12-16）**：按客户端 `EFFECT(0x2)`（4/4 行都带）给 4 个 scatter actor 设 `cast_shadow=false`；
  plan SHA 变为 `1ad0e3852bcfe355a1e746dd9653a119e3c3e562e8c259aa97b2e2aa9eaebb4f`；验证 `SCATTER_SHADOW_OFF: 4 /
  SHADOW_MISMATCH: 0 / SCATTER_VERIFY: PASS`（`RERUN_CHANGED: 0`，`SCATTER_LEDGER_SHA256: 9333ae12…`）；关卡仍 286。

## 10. 下一步

- 建议：STM collision blob / PlayerStart / 可走性 / 最小 PIE 验证（本卡已把 17 号图 GX_OBJECT 137 条全部落地：
  121 摆件 + 12 FX + 4 scatter）；
- 可视需要回头处理植被材质颜色差异（绿/红树 diffuse）与灌木悬空核查；其余 71 张图 / 19 号图按固定载荷管线铺开。
