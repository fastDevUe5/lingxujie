# LXJ-762 报告：19 号图 CHR 动画 part 2/2 —— b_grass_01 7 片×80 帧 UV 摆动

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-762.md`；原资产修改：`否`（只读研究区 `extracted/Map/b_grass_01.{chr,mod,anm}`；写工程 `Tools/replica_map19_objects.py`、`Saved/ReplicaMapObjects/19/`、`Content/Replica/Map/19_Objects/`）。
归因：ANM UV 键是唯一真源（逐片顶两顶点的 u 位移），实现走官方材质路径（`UMaterial` 图形 + `MaterialEditingLibrary`；`TextureFactory` 导入 `Texture2D`；`UStaticMesh` UV1 为 LXJ-761 已导入的 `TEXCOORD_1`）。不用 WPO/顶点动画（草只有 UV 键，无顶点键）。

## 1. 数据（实测）

- ANM `b_grass_01.anm`：7 块 == MOD 7 片 `Plane21 / Plane16 / Plane15 / Plane14 / Plane08 / Plane07 / Plane05`（块名==对象名，顺序一致）；每块 80 个 mesh key（帧 0..79 顺序，30 fps，无顶点键 vn=0，4 个 UV/帧）。
- `MOD UV == ANM 帧 0` 精确（7 片 `bind_diff = 0.0`）→ UV 偏移 `du = ANM.u − 帧 0` 直接加到 UV0。
- 只有顶两顶点（uv 键索引 2=顶左、3=顶右）的 **u** 变：底两顶点 du 全 0（`fixed_bottom_moved 0`），全部顶点 dv 全 0（`dv_moved 0`）；`f79 == f0` 精确（`loop_closure 0.0`）。
- du 范围 [0, 0.05906]（>0，故编码低 0、span 0.0625 = 1/16 不越界）：

| 片 | block | du_left max | du_right max |
| --- | --- | --- | --- |
| 0 | Plane21 | 0.04641 | 0.04641 |
| 1 | Plane16 | 0.05484 | 0.03375 |
| 2 | Plane15 | 0.03164 | 0.02616 |
| 3 | Plane14 | 0.05358 | 0.04809 |
| 4 | Plane08 | 0.03987 | 0.03987 |
| 5 | Plane07 | 0.04008 | 0.04641 |
| 6 | Plane05 | 0.05906 | 0.02893 |

- 烘焙 `T_Map19_GrassSway` 448×80（X = quad*64 + k，k=0..63：`value = lerp(du_left, du_right, k/63)`；Y = 帧 0..79；`R = du/0.0625×255`，G=B=0，A=255）：sha256 `e782091bfe892d5ac44378d10f5c03cbe2b01576a13977c62af7e6b7fee86ab7`；8-bit 往返最大误差 0.000123 UV（0.0625/255/2 = 0.0001225）。选项：`{"hdr": true, "nearest": false, "no_mips": true, "srgb": false}`（TC_HDR / 双线性 / 无 mip / sRGB 关——列值线性内插，双线性采样在 UV1.x 上得到精确线性的 `du(x)`）。

## 2. 材质与资产

- 母材质 `M_Map19_GrassSway`（`/Game/Replica/Map/19_Objects/Materials/`）：`M_Map19_Masked` 的 masked 克隆（`BaseTex` `TextureSampleParameter2D` → BaseColor（RGB）+ OpacityMask（A），Blend Masked，`opacity_mask_clip_value` 200/255 = 0.784314，Roughness 0.8，two_sided，无 WPO）+ UV 偏移图：
  - `frame = Fmod(Floor(Time × 30), 80)`；`u = (TexCoord1.x + 0.5) / 448`；`v = (frame + 0.5) / 80`；`sway = TextureSample(T_Map19_GrassSway, uv=(u,v))`；
  - `du = sway.R × 0.0625 × TexCoord1.y`；`UVs(BaseTex) = TexCoord0 + (du, 0)`（`AppendVector(du, 0)` 加到 `TexCoord(0)` 的 Add）。
- `MI_n_grass_001`、`MI_n_grass_002` 父改为 `M_Map19_GrassSway`（BaseTex 不变：`n_grass_001__tif` / `n_grass_002__tif`）；计划 `ANIM_TEXTURE_MASTER` 加 `n_grass_001/002 → M_Map19_GrassSway`，`ANIM_MASKED_STEMS` 允许 masked 动画材质（LXJ-761 的 opaque 断言改为按 `ANIM_MASKED_STEMS` 核对）；`ANIM_MASTERS` 加 `("grass", MASTER_GRASS_SWAY)`。
- 资产（4 个 ≤12，运行中编辑器 pid 6272，未关编辑器）：新建 `Anim/T_Map19_GrassSway`（Texture2D）+ `Materials/M_Map19_GrassSway`（UMaterial），改 `MI_n_grass_001` / `MI_n_grass_002`（父材质）。网格不动（glTF 未变 → `mesh_imports.json` 跳过）。
- `PLAN_SHA256`：01310f0a… → `f5d7fb0dd1ac023a179c1c0036aa6b4ddfca429ad59e5f02cd32edf5280a9e95`。

## 3. 结果

### 3.1 数据侧

```
MODELS: 4 / GLTF_WRITTEN: 4 / GLTF_PRIMITIVES: 16 / GLTF_VERTICES: 376 / GLTF_TRIANGLES: 88
UV1: 3 (19_water, b_grass_01, bandi)
EXPORTER_EQUIVALENCE: PASS (19_water, hwalo01)
ANIM_TEXTURES: 4 (T_Map19_WaterWave 36x100, T_Map19_BandiPathA 2x450, T_Map19_BandiPathB 2x450, T_Map19_GrassSway 448x80)
ANIM_MATCH: PASS (flame_uv_order 16/16, water_vertices 36x100, bandi_keys 2x450, grass_keys 7x80)
PLAN_SHA256: f5d7fb0dd1ac023a179c1c0036aa6b4ddfca429ad59e5f02cd32edf5280a9e95
CONVERT: PASS
```

`--verify` ×2：`RERUN_CHANGED: 0 / PLAN_SHA256: f5d7fb0d… / GLTF_ON_DISK: 4/4 / ANIM_ON_DISK: 4/4 / OBJECTS_PLAN_VERIFY: PASS`。

### 3.2 资产（运行中编辑器 pid 6272）

第 1 次 `build-assets`：

```
  CREATED_ANIM_TEXTURE T_Map19_GrassSway
  CREATED_ANIM_MASTER M_Map19_GrassSway kind=grass
  FIX_MIC MI_n_grass_001 (parent)
  FIX_MIC MI_n_grass_002 (parent)
MESHES_IMPORTED: 0 / MESHES_REIMPORTED: 0 / MICS_CREATED: 0 / FIRE_MATERIAL_CREATED: 0 / ANIM_TEXTURES_CREATED: 1 / ANIM_MASTERS_CREATED: 1 / SLOTS_CHANGED: 0
MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS / ANIM_TEXTURES: 4/4 / ANIM_MASTERS: 3/3
UV1: PASS (b_grass_01 28 pairs / 19_water 36 verts / bandi 2 quads / hwalo01 channels=1)
REGISTRY: expected=17 registry=17 missing=0 extra=0
ASSETS_RERUN_CHANGED: 1   ASSETS_LEDGER_SHA256: 9af6fd99a149363d4d8ace7719f3a23001fc776859ef64d2c68fb2fa11707ee0
ASSETS_BUILD: FAIL
```

（仅 `ASSETS_RERUN_CHANGED: 1` 使 FAIL：资产账从 LXJ-761 的 `92a91e33…` 变为含新资产的 `9af6fd99…`，属预期。）

第 2 次 `build-assets`：各 created 0、`ANIM_TEXTURES: 4/4 / ANIM_MASTERS: 3/3 / REGISTRY: 17/17/0/0 / ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS`。

`verify` ×2（第 1 次 `RERUN_CHANGED: 1`，第 2 次）：

```
MESH_ASSETS: 4/4 / MIC_ASSETS: 5/5 / FIRE_MATERIAL: PASS / ANIM_TEXTURES: 4/4 / ANIM_MASTERS: 3/3
UV1: PASS (b_grass_01 28 pairs / 19_water 36 verts / bandi 2 quads / hwalo01 channels=1)
REGISTRY: expected=17 registry=17 missing=0 extra=0
PROP_ACTORS: 20 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 52 / CLASS_MISMATCH: 0
RERUN_CHANGED: 0   OBJECTS_LEDGER_SHA256: 37ac968a8097d6b7c89659708841729a25bf97e6696c7038f74702d80f8b0922
RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes
OBJECTS_VERIFY: PASS
```

`grass_master_ok` 读回：Blend MASKED、clip 0.784314、two_sided、BaseColor 与 OpacityMask 同一 `BaseTex` 参数节点、Roughness 0.8、无 WPO、贴图引用（扣 BaseTex 默认 `DefaultTexture`）== `{T_Map19_GrassSway}`、常量 30/80/448/0.5/0.0625、TexCoord 索引 0 与 1、BaseTex 的 UVs 输入（`get_inputs_for_material_expression` 的 inputs[0]）= `MaterialExpressionAdd`；3 个动画母材质 + 4 数据贴图 + 5 MIC + 4 网格 + 1 火焰材质 = 注册表 17。

### 3.3 回归

- `replica_map19_verify.py` mode=level：`LEVEL_ACTORS: 29 / LEVEL_PROPS: 20 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_PLAYERSTART: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: a9e66840… / RESTORED_LEVEL: /Game/Maps/L_Character CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS`。
- mode=verify：`MAP_IMPORT_VERIFY: PASS`（`RERUN_CHANGED: 0`、LEDGER `7b8b066b…`、VERIFY_SECONDS 14.1）。
- `replica_map19_materials.py`：`MESHES: 28 / SLOTS_OK: 28/28 / ASSETS: expected=30 registry=30 / RERUN_CHANGED: 0 / LEDGER 18544b52… / MATERIAL_BIND: PASS`。

### 3.4 截图（地下机位；弱证据）

草按客户端规则埋地（表 y −498.83 vs HFL 1026.94，地下 15.3 m）。加载 `L_ReplicaMap19` 试地下机位（地形单面，从下往上看可见草片）：`(35812,−31945,−260)` yaw −90 pitch −8 / `(35812,−31945,−420)` yaw −90 pitch +4（草剪影）/ `(35812,−33800,−420)` yaw 90 pitch +4 / `(35812,−33350,−330)` yaw 90 pitch −2：草丛可见但处于地形阴影中、仅天光照亮，很暗。

- 存 `Saved/Screenshots/ReplicaMap19_anim_grass_a.png` / `_b.png`（机位 (35812,−33350,−330) yaw 90 pitch −2）。
- 两帧在草叶像素（行 340..560、三通道和 >60）1165 px 中 60.9% 有 >12 的差、暗背景 221,695 px 中 1.42% 有差；但亮区（行 0..300 的山/天空）两帧也有 10.3% 差（TSR 时域抗锯齿噪声），且草叶亮度剖面互相关最佳位移在阈值 21 时 0…+1 px（阈值 90 稀疏 43 px 时 −7 px，不可靠）→ **只能算弱旁证（草叶像素在变，但无法与 AA 噪声可靠区分），不作动画证据**。动画证据 = 数据烘焙（ANM 键逐帧核对/编码）+ 材质图读回 + UV1 读回。
- 截后恢复 `L_Character`；`Status.ps1`：editor running pid 6272 / level `/Game/Maps/L_Character` / camera 8950,−6200,3900 yaw 0 pitch −2 / default view yes / windows none；`bash Tools/log_scan.sh` → `RESULT: 0`。

## 4. 覆盖与盲区

- 覆盖：草 ANM 80 帧 UV 键 vs 烘焙 PNG（du 编码/列线性内插/底顶点与 dv 不动/MOD==f0/f79==f0/7 块名顺序）；`grass_master_ok` 图读回；2 MIC 父材质 + BaseTex；3 动画母材质 / 4 数据贴图 / 17 资产注册表；20 actor 未变（`OBJECT_MISMATCH: 0`、manifest `a9e66840…`）。
- 盲区：
  - **逐像素公式是双线性（`du(TexCoord1.x) × TexCoord1.y`），客户端是逐顶点逐三角线性**：在含顶左角的三角形内偏差 = (du_right−du_left)·x·y ≤ |du_right−du_left|/4；按 7 片帧内最大 |差| 计 ≤ 0.0075 UV（Plane05，0.03013/4；Plane16 0.00527），约为该片 UV 宽（~0.47）的 1.6%。
  - 中间列（k=1..62）按两顶值线性内插：ANM 只有 2 个顶点的 du（底两点恒 0），面内部由 GPU 在四角间插值，本实现以"顶两角值 × 高度权重"复现同一四角插值（差异见上一条）。
  - 草在 UE 是固定朝向静态网格（客户端 billboard，同 LXJ-760）；表 y −498.83 埋地（客户端规则原样）→ 画面不可见，地下机位很暗，两帧像素差被 TSR 噪声污染 → 仅弱旁证。
  - WPO 类时间驱动 `floor(Time*30)%80` 全场景同相位，与客户端起始时刻/帧率耦合未验；8-bit 量化 0.000245 UV；无客户端同机位参考帧；无 PIE/打包。

## 5. 产物

- `Tools/replica_map19_objects.py`（修改）；`Saved/ReplicaMapObjects/19/{anim/T_Map19_GrassSway.png, anim_plan.json, objects_plan.json, conversion.json, assets_build.json, verify.json}`（本地，不入库）。
- `Content/Replica/Map/19_Objects/{Anim/T_Map19_GrassSway.uasset, Materials/M_Map19_GrassSway.uasset, Materials/MI_n_grass_001.uasset, Materials/MI_n_grass_002.uasset}`（不入库）。
- `Saved/Screenshots/ReplicaMap19_anim_grass_a.png` / `_b.png`。
- 文档：`Docs/tasks/LXJ-762.md`、本报告、`Docs/SKILL-MAP-RECON.md`、`Docs/plans/replica-coverage.json`（+`Docs/REPLICA-COVERAGE.md`）、`Docs/plans/replica-global-plan.md`。
