# LXJ-761 报告：19 号图 CHR 动画 part 1/2（火焰帧序校正 + 19_water WPO 顶点波动 + bandi WPO 位置移动 + 3 模型 UV1）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-761.md`；原资产修改：`否`（只读研究区 `extracted/Map/{hwalo01,19_water,b_grass_01}.{chr,mod,anm}`、`bandi.chr`、`bandi-light02.{mod,anm}`；写工程 `Tools/replica_map19_objects.py`、`Saved/ReplicaMapObjects/19/`、`Content/Replica/Map/19_Objects/`、`Content/Maps/L_ReplicaMap19.umap` 未变）。
归因：ANM 键数据是唯一真源（帧序/顶点 y/位置键），实现走官方材质路径（`UMaterial` 图形 + `MaterialEditingLibrary`：`MaterialExpressionTime/Floor/Fmod/TextureCoordinate(CoordinateIndex=1)/ComponentMask/AppendVector/Transform(TRANSFORMSOURCE_LOCAL→TRANSFORM_WORLD)/Round/TextureSample` → `MP_WORLD_POSITION_OFFSET`；`UAssetImportTask` 导入 `Texture2D`（TC_HDR/no-mips/nearest/sRGB 关）；Interchange glTF `TEXCOORD_1`）。火焰帧序属导入器/材质图规则错（`sheet_uv` 行序与 ANM 相反），不是资产错。

## 1. 做了什么

- `Tools/replica_map19_objects.py`（LXJ-760 的 19 专用工具，原地扩展）：
  - `parse_anm_full`：保留 ANM 全量键（mesh keys 顶点+UV、pos keys）。
  - `bake_anim()`（`prepare()` 末尾调用，写 `Saved/ReplicaMapObjects/19/anim_plan.json` + `anim/*.png`）：
    - `T_Map19_WaterWave` 36×100（X=顶点 0..35，行=帧 0..99；`R=(dz+32)/64×255`，`dz = ANM.y − MOD.y` cm）；断言 x/z==MOD、帧序 0..99、f99==f0、fps 30。
    - `T_Map19_BandiPathA` 2×450（R,G=dx 16-bit hi/lo；B,A=dz hi/lo）+ `T_Map19_BandiPathB` 2×450（R,G=dy hi/lo），`v16=(delta+1024)/2048×65535`，`delta = pos key − 帧 0`；断言 2 块×450 键顺序、块名==MOD 对象名、fps 30。
    - `flame_uv_order()`：按材质公式 `col=f%4, row=2−1−((f//4)%2)` 对 ANM `pf00` 16 帧 UV 键逐帧核对（`FLAME_UV_ORDER 16/16`，帧 8..15 重复 0..7）。
- glTF：`uv1_sets_for()` 给 3 个模型加 `TEXCOORD_1`——`19_water`（u=顶点索引 0..35，v=0）、`bandi`（u=quad 0/1，v=0）、`b_grass_01`（每片 `u=quad*64+{0 左,63 右}`、`v=1 顶/0 底`，为 LXJ-762 草 UV 摆动预置）；`hwalo01` 无。`build_gltf(..., uv1_sets)`；`model_stats` 记 `uv1` / `uv1_expected` / `uv1_primitives`；`EXPORTER_EQUIVALENCE` 仍对无 UV1 构建比较（hwalo01/19_water）。
- 计划：`MI_19_water` master→`M_Map19_WaterWave`、`MI_ban` master→`M_Map19_BandiPath`（`ANIM_TEXTURE_MASTER` 按材质 stem）；plan 增 `anim` 合同（`anim_contract()`）；`PLAN_SHA256` 86e7586b… → **01310f0a…**。
- UE 侧（运行中编辑器 pid 6272；`build-assets`：3 贴图 + 2 母材质 + 2 MIC 改父 + 1 火焰材质重建 + 4 网格重导 = **11 资产 ≤12**，未关编辑器、无 commandlet）：
  - `ensure_anim_texture`（`TextureFactory` + `srgb=False / TF_NEAREST / TC_HDR / TMGS_NO_MIPMAPS`，`texture_ok` 读回）。
  - `_create_anim_master` / `anim_master_ok` / `ensure_anim_master`：Base 部分同 `M_Map19_Base`（`BaseTex` 参数→BaseColor、Roughness 0.8、two-sided、OPAQUE）+ WPO 图：
    - water：`frame=fmod(floor(Time*30),100)`，`u=(TexCoord1.x+0.5)/36`，`v=(frame+0.5)/100` → `T_Map19_WaterWave.R*64−32` → `WPO=(0,0,dz)`。
    - bandi：`frame=fmod(floor(Time*30),450)`，`u=(TexCoord1.x+0.5)/2` → PathA(R,G→dx; B,A→dz)、PathB(R,G→dy) 16-bit 解码（`round(R*255)*256+round(G*255)` → `/65535×2048−1024`）→ 局部 `(−dx, dz, dy)` → `MaterialExpressionTransform` Local→World → WPO。
  - `sheet_uv` 行序：`row=(rows−1−row_fmod)/rows`（`rows_minus_one=Constant(rows−1)` → `Subtract` → `Divide(…, Constant(rows))` → `AppendVector.B`）；`fire_material_ok` 增 `fire_row_order_ok`（`MaterialEditingLibrary.get_inputs_for_material_expression` 图遍历）→ 旧材质报 `row_order` → `FIX_FIRE_MATERIAL` 重建。
  - `import_mesh` 改 sha 台账（`mesh_imports.json`：glTF sha 变了才 `replace_existing=True` 重导，同 `replica_map_fx.ensure_meshes`）。
  - `verify_assets` 扩展：3 贴图属性、2 母材质图（BaseTex/Roughness/two_sided/WPO 输入节点/Transform 方向/贴图引用/常量 30、100/450、64/2048、32/1024/TexCoord1）、网格 UV 通道数（草/水/bandi 2、hwalo01 1）与 UV1 逐角点读回（`StaticMeshDescription.get_vertex_instance_uv(inst,1)`）、`ASSET_ROOT` 注册表无多无缺（expected 15）。
- 草 UV 摆动留在下一卡 LXJ-762（UV1 已预置，本卡材质不读它）。

## 2. 结果

### 2.1 数据侧

`--verify-inputs`：与 LXJ-760 相同（`INPUT_HASH_MISMATCH: 0 / OBJECT_ROWS: 20 / MODELS: 4 / TEXTURES: 6 (MIC=5 MATERIAL=1) / ANIMATED_MODELS: 4 / INPUTS: PASS`）。

`--convert`：

```
MODELS: 4 / GLTF_WRITTEN: 4 / GLTF_PRIMITIVES: 16 / GLTF_VERTICES: 376 / GLTF_TRIANGLES: 88
UV1: 3 (19_water, b_grass_01, bandi)
EXPORTER_EQUIVALENCE: PASS (19_water, hwalo01)
ANIM_TEXTURES: 3 (T_Map19_WaterWave 36x100, T_Map19_BandiPathA 2x450, T_Map19_BandiPathB 2x450)
ANIM_MATCH: PASS (flame_uv_order 16/16, water_vertices 36x100, bandi_keys 2x450)
PLAN_SHA256: 01310f0a3c41c3f7661f43f22fcc79b3ca81edc2fb1712c22e37781445f597b2
CONVERT: PASS
```

`--verify` ×2：`RERUN_CHANGED: 0 / PLAN_SHA256: 01310f0a… / GLTF_ON_DISK: 4/4 / ANIM_ON_DISK: 3/3 / OBJECTS_PLAN_VERIFY: PASS`。

| 模型 | glTF SHA-256（LXJ-761） | UV1 |
| --- | --- | --- |
| hwalo01 | `6cefdc8c2474f44b85cac2212bf6bc36ec47fb3fcb3ef12df8dcaeb578ff0c35` | 无（1 通道） |
| 19_water | `36f18d8625ce894959517677fd3a0cc98f7d9e60d0de7055f6b8653be20b79b3` | `[(i,0)] i=0..35` |
| b_grass_01 | `0ffc3d349c0163c606f085a44d7c5a618c4d64a8afcfdf860ed102d660819fb1` | 7 片×4：`(q*64+{0,63}, {0,1})` = 28 对 |
| bandi | `f20f5eb7d8c9de3dea599a7ad522e457b7547200845743bd5c36f79d6b8852d7` | 2 片：`(0,0)×4, (1,0)×4` |

动画数据（`anim_plan.json`）：

| 项 | 数据 | 结果 |
| --- | --- | --- |
| 火焰帧序 | ANM `pf00` UV 16 帧（30 fps）：帧 0..3 v 0.5055..0.9966（高半）u 四列；4..7 v 0.0056..0.4967（低半）；8..15 重复 0..7 | 公式 `row=(2−1−((f//4)%2))/2` 逐帧 16/16 对；`repeat_from=8` |
| 19_water | 100 帧×36 顶点；x/z 与 MOD 全等（`x_z_mismatch=0`）；dz=ANM.y−MOD.y ∈ [−22.3067, +19.2096] cm；f99==f0（`loop_mismatch=0`）；8-bit 量化最大误差 0.1255 cm | `T_Map19_WaterWave` `81cd6bc4d3cbfc194861f10ba57bbf52c847d045a539d9a86da7f876f6f18ce6`（36×100） |
| bandi `bandi01` | 450 键；delta x −233.58..661.00 / y −49.48..163.06 / z −0.01..744.62 cm；loop 0.0794 cm；16-bit 量化误差 0.0156 cm | `T_Map19_BandiPathA` `6abbdfaab0857b15dfce3d3e6854f0f88bc024daa80d507256406de16adef654`、`T_Map19_BandiPathB` `534fdd84f7a568e663ce51f741623fcffb5ff2deaa0e6b8d55c040ab4995371f`（2×450） |
| bandi `bandi` | 450 键；delta x −461.15..0.10 / y −115.67..38.54 / z −17.63..531.22 cm；loop 0.1042 cm；误差 0.0156 cm | 同上两张 |

三张数据贴图均 TC_HDR / no-mips / nearest / sRGB 关（`{"hdr":true,"nearest":true,"no_mips":true,"srgb":false}`）。

### 2.2 资产（运行中编辑器 pid 6272）

第 1 次 `build-assets`：

```
  CREATED_ANIM_TEXTURE T_Map19_WaterWave
  CREATED_ANIM_TEXTURE T_Map19_BandiPathA
  CREATED_ANIM_TEXTURE T_Map19_BandiPathB
  FIX_MIC MI_19_water (parent)
  FIX_MIC MI_ban (parent)
  FIX_FIRE_MATERIAL (row_order)
  FIRE_UV_RECT min=(0.004037, 0.505456) span=(0.239940, 0.491105)
MESHES_IMPORTED: 4 / MESHES_REIMPORTED: 4 / MICS_CREATED: 0 / FIRE_MATERIAL_CREATED: 0 / ANIM_TEXTURES_CREATED: 3 / ANIM_MASTERS_CREATED: 0 / SLOTS_CHANGED: 0
MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS / ANIM_TEXTURES: 3/3 / ANIM_MASTERS: 0/2
UV1: PASS (b_grass_01 28 pairs / 19_water 36 verts / bandi 2 quads / hwalo01 channels=1)
REGISTRY: expected=15 registry=15 missing=0 extra=0
  ASSETS_PROBLEM: anim master still wrong after create: …M_Map19_WaterWave (textures:['/Engine/EngineResources/DefaultTexture', '/Game/…/Anim/T_Map19_WaterWave'])
  ASSETS_PROBLEM: anim master still wrong after create: …M_Map19_BandiPath (textures:['/Engine/EngineResources/DefaultTexture', '/Game/…/Anim/T_Map19_BandiPathA', '/Game/…/Anim/T_Map19_BandiPathB'])
ASSETS_RERUN_CHANGED: 1   ASSETS_LEDGER_SHA256: 92a91e3380f34dcd9359bd179844d56edf9c4b62d89a37bbb096ab75c5de7ee6
ASSETS_BUILD: FAIL
```

- 归因（实测）：`material_texture_references` 把 `BaseTex` 的 `TextureSampleParameter2D` 节点 `texture` 属性读成引擎默认 `/Engine/EngineResources/DefaultTexture`（参数默认值，不是图引用；MIC 才给真贴图）→ `anim_master_ok` 引用集合误报。修正：`_texture_refs_without_base_param()` 扣掉 BaseTex 参数节点的默认贴图后再比对该节点的数据贴图（`TextureSample`）集合。两个母材质本身创建成功（注册表 15/15）。`SLOTS_CHANGED: 0`：Interchange 原地重导保留原槽绑定，`bind_slots` 复验通过。

第 2 次 `build-assets`（修正检查后，干净重跑）：

```
MESHES_IMPORTED: 0 / MESHES_REIMPORTED: 0 / MICS_CREATED: 0 / FIRE_MATERIAL_CREATED: 0 / ANIM_TEXTURES_CREATED: 0 / ANIM_MASTERS_CREATED: 0 / SLOTS_CHANGED: 0
MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS / ANIM_TEXTURES: 3/3 / ANIM_MASTERS: 2/2
UV1: PASS (b_grass_01 28 pairs / 19_water 36 verts / bandi 2 quads / hwalo01 channels=1)
REGISTRY: expected=15 registry=15 missing=0 extra=0
ASSETS_RERUN_CHANGED: 0   ASSETS_LEDGER_SHA256: 92a91e3380f34dcd9359bd179844d56edf9c4b62d89a37bbb096ab75c5de7ee6
ASSETS_BUILD: PASS
```

`verify` ×2（第 1 次 `RERUN_CHANGED: 1` 因 verify 账从 LXJ-760 变到 5b068c55…，第 2 次 0）：

```
MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS / ANIM_TEXTURES: 3/3 / ANIM_MASTERS: 2/2
UV1: PASS (b_grass_01 28 pairs / 19_water 36 verts / bandi 2 quads / hwalo01 channels=1)
REGISTRY: expected=15 registry=15 missing=0 extra=0
PROP_ACTORS: 20 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 52 / CLASS_MISMATCH: 0
RERUN_CHANGED: 0   OBJECTS_LEDGER_SHA256: 5b068c55fa7b19a78c61029ce1f8c6eabfff4a5a1da835f5d893d74aa5e5db3d
RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes
OBJECTS_VERIFY: PASS
```

新增/变更资产（`/Game/Replica/Map/19_Objects/`）：`Anim/T_Map19_WaterWave`、`Anim/T_Map19_BandiPathA`、`Anim/T_Map19_BandiPathB`（Texture2D）；`Materials/M_Map19_WaterWave`、`Materials/M_Map19_BandiPath`（UMaterial）；`Materials/MI_19_water`→父 `M_Map19_WaterWave`、`Materials/MI_ban`→父 `M_Map19_BandiPath`（BaseTex 不变）；`Materials/M_Map19_Fire` 重建（行序反转）；`Meshes/{19_water,b_grass_01,bandi,hwalo01}` 原地重导（UV1；hwalo01 无 UV1、glTF 字节不变也随台账首建重导一次）。共 15 资产（10 旧 + 5 新）。

### 2.3 回归

- `Tools/replica_map19_verify.py` mode=level：`LEVEL_ACTORS: 29 / LEVEL_PROPS: 20 / LEVEL_FX: 0 / LEVEL_SCATTER: 0 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_PLAYERSTART: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: a9e668408f2b0ced75db7e9aed23dd93d554e669c013b6e8a1fe4b360b00a741 / RESTORED_LEVEL: /Game/Maps/L_Character CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS`（manifest 与 LXJ-760 相同：20 个 actor 位置未动）。
- mode=verify：`ASSETS: STATICMESH=29 / MISSING: 0 EXTRA: 0 / 全 MISMATCH 0 / RERUN_CHANGED: 0 / LEDGER 7b8b066b… / MAP_IMPORT_VERIFY: PASS`。
- `Tools/replica_map19_materials.py`：`MESHES: 28 / SLOTS_OK: 28/28 / WORLDGRID: 0 / ASSETS: expected=30 registry=30 missing=0 extra=0 / RERUN_CHANGED: 0 / LEDGER 18544b52… / MATERIAL_BIND: PASS`。

### 2.4 截图（证明在动；运行时观察，非客户端对照帧）

同机位连拍两张（MCP `CaptureViewport` + `mcp_capture.py`，编辑器实时视口 Time 驱动）：

| 主题 | 机位（UE cm / yaw / pitch） | 文件 | 两帧差异（RGB 和 >12 的像素占比） |
| --- | --- | --- | --- |
| 水面（19_water WPO） | (33674,−30800,800) yaw 90 pitch −12 | `Saved/Screenshots/ReplicaMap19_anim_water_a.png` / `_b.png` | 6.14%（另隔数秒的第 3 张 25.25%） |
| 火焰（M_Map19_Fire 行序） | (34384,−22100,900) yaw 90 pitch −5 | `ReplicaMap19_anim_flame_a.png` / `_b.png` | 25.90%（火焰帧形状不同） |
| bandi 近景（WPO 位置移动） | (34605,−28600,600) yaw 90 pitch −3 | `ReplicaMap19_anim_bandi_a.png` / `_b.png` | 3.62%；a 图中 teal 小方块在像素 (508..513, 288..294)（如 (510,290)=`d4eee0`），b 图同像素为沙色 `c69e5d` → 方块已移走 |
| bandi 远景 | (34400,−29500,800) yaw 83 pitch −8 | `ReplicaMap19_anim_bandi_view.png` | — |

- bandi 面片仅 34×29 cm（MOD 顶点 `bandi01` x −754.2..−720.2 / y 114.0..143.1；`bandi` x 828.5..862.5 / y 237.5..266.6；z 常数），远景是天上小方块。a 图里方块位于相机轴线上方约 6.1°（bind 位应在轴线下约 3.6°）→ 当时 WPO 偏移约 +0.8 m 竖直（像素角估算），落在 `bandi01` delta y（→UE 局部 z）−49..+163 cm 范围内，方向与 ANM 一致（旁证 WPO 生效，非精确度量）。
- 截后恢复 `L_Character`；`Status.ps1`：editor running pid 6272 / level `/Game/Maps/L_Character` / camera 8950,−6200,3900 yaw 0 pitch −2 / default view yes / windows none；`bash Tools/log_scan.sh` → `RESULT: 0`。

## 3. 覆盖与盲区

- 覆盖（measured）：ANM 全量键 vs 烘焙 PNG 的逐帧编码/往返误差/顺序断言；火焰公式 vs ANM `pf00` 16/16；glTF UV1 期望值；UE 读回 15 资产（注册表）、3 贴图属性、2 母材质图结构（WPO 输入节点/Transform Local→World/贴图引用/常量/TexCoord1/BaseTex/Roughness/Blend/TwoSided）、5 MIC 父材质与 BaseTex、`M_Map19_Fire` 图结构含行序、4 网格 UV 通道数与 UV1 逐角点、20 actor 放置；两帧截图像素差。
- 盲区：
  - 火焰仍是 4×2@30fps 8 帧循环（ANM 16 帧的视觉周期为 8 帧，已证重复），未做 16 帧索引表；材质采整格（含 4 px 边），ANM 采内缩 96% 子区（同 LXJ-760）。
  - WPO 时间驱动是 `floor(Time*30)%N`（全场景同相位），与客户端实际起始时刻/帧率耦合未验（无客户端运行时帧对照）。
  - bandi 16-bit delta 经 RGBA16F 存储/解码的实测误差未量（编码侧往返误差 0.0156 cm；half-float 量化理论误差 <0.1 cm）；bandi 的 `Transform Local→World` 在带 yaw 的 actor 上（67°/93°/276° 等 4 行）只经材质读回校验方向枚举，未做逐帧位置对照。
  - `b_grass_01` 表 y −498.83 埋地不可见，UV1 仅读回校验；草的 UV 摆动（用 UV1）留给 LXJ-762。
  - 网格重导后 lightmap 坐标索引可能被 Interchange 设为 1（2 UV 通道时）——19 图无烘焙光、未影响；未单独读回。
  - 无客户端同机位参考帧；未做 PIE/打包验证；water/bandi 效果仅在编辑器实时视口目视 + 像素差，非数值逐顶点对照。

## 4. 产物

- `Tools/replica_map19_objects.py`（修改）；`Saved/ReplicaMapObjects/19/{anim_plan.json, mesh_imports.json, anim/*.png, objects_plan.json, conversion.json, assets_build.json, verify.json}`（本地，不入库）。
- `Content/Replica/Map/19_Objects/{Anim/*, Materials/M_Map19_{WaterWave,BandiPath}, Materials/MI_19_water, Materials/MI_ban, Materials/M_Map19_Fire, Meshes/*}`（UE 资产，不入库）。
- `Saved/Screenshots/ReplicaMap19_anim_{water,flame,bandi}_{a,b}.png`、`ReplicaMap19_anim_bandi_view.png`。
- 文档：`Docs/tasks/LXJ-761.md`、本报告、`Docs/SKILL-MAP-RECON.md`（19 摆件动画段）、`Docs/plans/replica-coverage.json`（+`Docs/REPLICA-COVERAGE.md`）、`Docs/plans/replica-global-plan.md`。
