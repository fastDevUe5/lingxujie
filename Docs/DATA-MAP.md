# 数据地图：兰州复刻的「文件 → 资产 → actor」对照

> **什么时候用这份**：要找“某个数据在哪 / 哪个文件对应哪个 actor / 某张贴图被谁用 / 改一处要重跑什么”。
> 这是**映射关系**的权威入口；流程看 `SKILL-MAP-RECON.md`，历史看 `NEXT-SESSION.md`。
> **2026-12-15 更新**：研究区旧中间文件（`stm_exact/`、`maps/`、`terrain/`、`resources/`）已不存在，本文的旧 OBJ/摆件/
> 地面章节只作历史记录；17 号图的新固定载荷管线见 `MAP-REBUILD-17.md`（数据侧）与 `MAP-IMPORT-17.md`（UE 导入/读回）。
> **2026-12-16 更新（LXJ-467）**：17 号图材质/贴图绑定见 [`MAP-MATERIALS-17.md`](MAP-MATERIALS-17.md)：
> 105 个 STM 桶 + terrain → `/Game/Replica/Map/17_Materials/` 下 104 个新材质/贴图资产（4 材质 + 4 地面贴图 + 95 贴图 MIC +
> `MI_unresolved`）；贴图源是 `/Game/Replica/Textures/Map/*`（LXJ-454），不是旧 `/Game/Moxiang/*`。
> **2026-12-16 更新（LXJ-468）**：STM 源三角是 D3D CW 前面，`replica_map_convert.py` 现在导出时反写为 glTF CCW
> （`STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)`）；几何变了用 `replica_map_import.py` 的 `reimport` 模式重导
> （`REIMPORT_DONE: 106/106`），材质绑定保留（`SLOTS_OK: 105/105`），见 [`MAP-IMPORT-17.md`](MAP-IMPORT-17.md) §10。
> **2026-12-16 更新（LXJ-469）**：17 号图灯光/氛围见 [`MAP-LIGHTING-17.md`](MAP-LIGHTING-17.md)：17 盏 `GX_LIGHT` 点光
> （颜色/位置来自固定载荷，强度 25/半径 420/离地 420，D25）+ UE 原生 Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog；
> `/Game/Maps/L_ReplicaMap17` 共 129 actor（106 mesh + 23 lighting）。
> **2026-12-16 更新（LXJ-470）**：17 号图 Map 域 MOD 摆件见 [`MAP-OBJECTS-17.md`](MAP-OBJECTS-17.md)：137 条 `GX_OBJECT` =
> 121 摆件（10 模型、10 StaticMesh + 12 MIC 在 `/Game/Replica/Map/17_Objects/`）+ 4 个 `Map_17_*`（坐标 0，不摆）+
> 12 CHR 特效（LXJ-471）；`L_ReplicaMap17` 共 250 actor（106 mesh + 23 lighting + 121 props）。
> **2026-12-16 更新（LXJ-471）**：CHR 特效见 [`MAP-FX-17.md`](MAP-FX-17.md)：10 `fire.chr` × 3 交叉卡 + 2 `titan_smoke.chr` × 1
> = 32 个 `MX_FLAME_*`/`MX_SMOKE_*` actor，7 个 FX 资产在 `/Game/Replica/Map/17_Objects/FX/`（2 材质 + 3 MIC + 2 卡片）；
> `L_ReplicaMap17` 共 282 actor（106 mesh + 23 lighting + 121 props + 32 FX）。
> **2026-12-16 更新（LXJ-472）**：`Map_17_*` 4 个散布植被见 [`MAP-SCATTER-17.md`](MAP-SCATTER-17.md)：MOD 顶点已是世界坐标
> （不是运行时散布），4 个 `StaticMesh` 在 `/Game/Replica/Map/17_Objects/Scatter/Meshes/` + 4 个原点 identity
> `MX_SCATTER_*` actor，18 槽绑 9 个 MIC；`L_ReplicaMap17` 当时共 **286** actor（LXJ-480 加 PlayerStart 后 **287**）
> （106 mesh + 23 lighting + 121 props + 32 FX + 4 scatter）。
> **2026-12-16 更新（LXJ-473）**：叶卡颜色来源修正——`pfefab_tree_leaves_*` / `pfefab_grass_*` 的 diffuse 是颜色、
> opacity 只有 alpha 有效（alpha 逐像素相同 0/16384 差>8），BaseTex 改用 diffuse；新增 7 个 MIC
> （`MI_pfefab_tree_leaves_{6..9}`、`MI_pfefab_grass_{4..6}`），props 侧共 **19 MIC**、scatter 侧 **9 MIC**；
> 绿色层（greentree/greenbush、basic_tree_04/basic_bush_01/basic_grass_02）恢复绿色。
> **2026-12-16 更新（LXJ-474）**：客户端材质只采样 diffuse（`TEXTURE_MAP_TYPE_OPACITY` 槽 6 未被引用），
> bamboo `Branch_*` 也改为 diffuse 三色（`Bamboo_Branch_01/02/03`，alpha 与 `bamboo_branch` 逐像素相同 0/65536 差>8）；
> 新增 `MI_bamboo_branch_01/02/03`，重绑 4 个 baboo 的 12 个槽，props 侧共 **21 MIC**（旧 `MI_bamboo_branch` 未引用）；
> 放置 z 在 LXJ-474 曾按客户端 `flags & 0x4 (APPLY_HFIELD)`：112 行取 `17.hfl` 高度、9 行保持表格 y
> （line 23/125 两丛竹在客户端同样低于地表）；**LXJ-476 已改回旧验收规则**（见下）。
> **2026-12-16 更新（LXJ-475）**：客户端 `flags & 0x2 (EFFECT)` → `EnableAsEffect` → `DisableSendShadow`；给 116/121 摆件
> 与 4/4 散布 actor 设 `CastShadow=false`（5 个 flags=0 摆件保留 true；仍保留 receive shadow）；2 个 smoke CHR 带 0x2 未改；
> `EnableSelfIllumin` 的 Emissive 主渲染路径未上传、pick/zorder 未做。
> **2026-12-16 更新（LXJ-476）**：owner 指出竹子仍不对；旧经验 = `CONTACT_OFFSET_CM`（竹 15/35/50/20、灌木 85、树 70/80）+
> 竹 −15/草 −20 + HFL。z 统一改为 `HFL − CONTACT_OFFSET − category_sink`（全部 121 行；有意覆盖 flags 的 z 9 行，
> line 23/125 两丛竹回到地表；flags/apply_hfield/table_y 保留作研究字段）；`TRUNK_CONTACT_CHECK: PASS`。
> **2026-12-16 更新（LXJ-477）**：owner 说竹子“朝向不对，感觉反的”；恢复旧验收四元数 yaw（`rotation_4` 按 quaternion 归一化
> +basis 转换；`(0,1,0,0)`→**yaw 180°**，119 行；两行草 95.40/90.58°）。研究区固定 Executive 的 axis+angle 结论（会得 0°）
> 保留为 `research_yaw_deg`；本卡按 owner/旧验收（第 259 节）选择四元数。
> **2026-12-16 更新（LXJ-478 朝向真相）**：四元数解释作废。客户端 actor 旋转是 axis+angle（`GXObject.cpp:586`），
> `(0,1,0,0)`=恒等；180° 来自 **MOD 导出 X 取反**（`glTF=(-x,y,z)`）与 **STM/terrain/scatter Z 取反**（`glTF=(x,y,-z)`）
> 在 UE `(x,z,y)` 导入后差 180°。**2026-12-18 LXJ-544/L114 再修正**：固定 Executive 是行向量 `S*R*T` →
> 正确 actor yaw = `(180 − deg(angle)) % 360`（旧 `client angle + 180` 只在 angle=0 时相同）：119 行仍 180°、两行草
> 127.8608/123.2772°（旧 232.1392/236.7228° 错）；`py Tools/verify_prop_yaw_maps.py` 行向量↔UE actor 顶点误差 proof；
> 同公式用于 map103 36 道具（27 行非零角：如 20_horse_01 358.7628→1.2372）。数据侧已改；103 的 L_CharMake/L_CharSelect 已于
> LXJ-545 重摆；L_ReplicaMap17 已于 LXJ-546 重摆（build/verify ×2 PASS、121 actor 读回、LEVEL_REOPEN PASS）。
> **2026-12-16 更新（LXJ-479 其它层审计）**：STM/terrain/scatter 都是 Z 取反；12 条 CHR/FX、4 条 scatter 的
> `rotation_4` 全恒等；17 条灯光无朝向；高于 HFL 的 greenbush 12/12、redbush 9/9 落在 STM 岩石 bbox 上（非悬空）。
> 试把 MOD exporter 改 Z 取反（actor yaw=client angle）：网格位置/UV 读回一致、无 LOD，但草渲染可见改变
> （rightgrass +6.1 红），已回退；最终仍 X 取反 + yaw+180，并加局部 bounds 守卫 + `reimport` 模式。
> **2026-12-16 更新（LXJ-480 碰撞/PlayerStart/PIE）**：STM collision blob 是 212,708 B / 1,564 个包围体（136 B/项，
> 无三角）；固定 17 无 `.col`；walkable 用 106 STM+terrain 的 `CTF_USE_COMPLEX_AS_SIMPLE`；`MX_PLAYERSTART`
> `(8950,-6200,3875)` yaw 0；`L_ReplicaMap17` 共 **287 actor**（+1 PlayerStart）。pilot/实测玩家落到 3766.1、
> `MOVE_WALKING`、`IsFalling=False`、一次前进输入 +0.1782 cm；工具 `Tools/replica_map_collision.py`，见
> [`MAP-COLLISION-17.md`](MAP-COLLISION-17.md)。
> **2026-12-16 更新（LXJ-481 UV 朝向修复；历史，已由 LXJ-483 取代）**：owner 报 `stm_material_043` 贴图疑似有问题；定位为旧 `NO_V_FLIP` 两槽
> 35 (`n_grass_002`) / 43 (`jp_light00`) 的新 glTF UV 仍写源 V，而旧已验收 UE UV 是 `1-v`。converter 现在对这两槽
> 显式翻 V，其余 103 槽不变；converter ledger `4ebf4a63…`，reimport 2/106、material bind PASS；最终 287 actor。
> **2026-12-16 更新（LXJ-482/483 TIF 真相）**：固定 CN2025 客户端 `SS3DRendererForMuk.dll` 的 TIF 加载分支
> 对所有 `.tif/.TIF` 翻行（`0x6400ba70`）；STM `.tif` 材质必须绑 TIF（无 DDS 回退），全部 **14 个 TIF 槽**
> （13 resolved + `test4` unresolved）UV=1-raw。旧 `NO_V_FLIP` 两槽只是其中两个；旧主图另外 10 个 TIF 槽当时是
> 未翻转 TIF + raw，按客户端是反的。LXJ-481 的“只翻 35/43”已被 LXJ-483 取代（35 还曾被误绑 DDS 翻转）。
> converter ledger `1b03013c…`，reimport 12/106，材质只修 2 MIC，最终 287 actor；见
> [`MAP-TEXTURE-V-TRUTH-17.md`](MAP-TEXTURE-V-TRUTH-17.md)。

---

## 0. 权威顺序（冲突时按这个判）

```
客户端源文件/源码  >  map_objects.csv、17_arch.json、.materials.json（exporter 产物）
                  >  UE 资产（网格/材质/贴图）
                  >  截图与观感
```

- 前两级是**数据**，后两级是**实现**；实现和数据不一致时，以数据为准去改实现。
- 但**观感**（例如“1 m 粗的柱子”）可以推翻实现的默认做法 —— 必须留下 A/B 截图和理由（见 SKILL 第 11 节）。

---

## 1. 三个根目录

| 角色 | 路径 | 说明 |
| --- | --- | --- |
| 研究区（只读） | `C:\Users\tk\Desktop\moxiang-study` | 客户端解包、表、源码；**有独立 git，不碰** |
| 工程 | `C:\Users\tk\Desktop\lingxujie` | 仓库根 = 工程根 |
| 编辑器缓存 | `LingXuJie\Saved` | 转换后的 PNG、导入签名、截图、日志（不入库） |

---

## 2. 图层链条（一眼看懂谁生成谁）

| 层 | 源数据 | 中间产物 | UE 资产 | 场景 actor | 数量 |
| --- | --- | --- | --- | --- | --- |
| 地形 | `terrain/17.hfl.csv`（513²） | `Assets/.../17_terrain.obj` | `/Game/Moxiang/Terrain/SM_Terrain`（Nanite **全分辨率 263,169 顶点 / 524,288 三角**；`get_num_vertices(0)` 报的是碰撞回退 2069 顶点） | `MX_TERRAIN` | 1 |
| 地面贴图 | `.hfl` 尾部瓦片表 + `resources/dds` | `Assets/Moxiang/tiles17/*.png`（index/atlas/macro/shade） | `M_Moxiang_Ground` 采样 4 张图 | （在 MX_TERRAIN 上） | 1 材质 |
| 建筑 | `stm_exact/17_*.obj` + `17.mtl` | `Assets/.../17_arch_<texture>.obj` ×96 + `17_arch.json` | `/Game/Moxiang/Arch/A_<LABEL>` | `MX_LZ_<LABEL>` | **96** |
| 摆件 | `tables/map_objects.csv`（137 行）+ `resources/mod/*.mod` | `Assets/.../objects/<stem>.gltf` + `.materials.json` | `/Game/Moxiang/Props/<stem>` | `MX_OBJ_<stem>_<行号>` | **121**（10 种模型） |
| 贴图 | `resources/{dds,tif,tga}` | `Assets/Moxiang/textures/<stem>.png`（build_map_obj）<br>`Saved/converted_textures/<stem>.png`（place_objects） | `/Game/Moxiang/Props/Textures/<stem>` | 被材质引用 | 85 张（18 图集） |
| 材质 | `.mod` 材质表 / `17_arch.json` 的 texture | — | `/Game/Moxiang/Props/Materials/M_Obj_<stem>` | 槽位引用 | 按贴图一张 |
| 灯光 | `tables/world_lights.csv` / `GX_LIGHT` | — | — | `MX_LIGHT_0000..0016` | **17** |
| 火/烟 | `GX_OBJECT` 的 `fire.chr` / `titan_smoke.chr` → `.chr → .mod` 的材质名 | `skull_flame01.tga`（火）、`smoke.tga`（烟） | `SM_FireQuad`、`M_FireSubUV`、`M_SmokeCard`、`T_SkullFlame01`、`T_Smoke`、Niagara | `MX_FLAME_*`×30、`MX_LAMPFLAME_*`×1、`MX_SMOKE_*`×2、`MX_NFIRE_*`×10 | 12 条数据 |
| 角色 | 客户端 5 基础部件（见 `chx/man.chx`）+ 2 件默认装备（国服 2025 物品表 col32 → `ModList_M`）+ `stand_default.anm` | `Assets/.../batch/m_character_stand.gltf`（13 prims / 96 joints / 1 anim） | `/Game/Moxiang/Skeletal/Characters/m_character_stand/*`（`SK_Character_Stand` + 7 张 `T_*` + 6 个 `M_Char_*`，**15 个槽**） | `MX_CHAR_LOOK`（验货用）；游戏里的 `ALXJCharacter` 仍是占位 Cube | 1 + 1 |
| 玩法 | — | — | — | `MX_PLAYERSTART`、`MX_AMBIENT_MUSIC` | 2 |

**散布植被**：`Map_17_GreenBush/GreenTree/RedBush/RedTree` 4 个 MOD 的顶点已是世界坐标（地形表里坐标 0、对象索引
`4294967280`），LXJ-472 已按世界坐标摆放（4 mesh + 4 actor，见 [`MAP-SCATTER-17.md`](MAP-SCATTER-17.md)）；
**仍没有摆的**：`GX_ZONE` 32 个区域（无可见物）。

---

## 3. 关键表结构（改数据前先看列义）

### 3.1 `moxiang-study/tables/map_objects.csv`（137 行，map_id=17）

| 列 | 含义 |
| --- | --- |
| `model` | `Baboo_01.MOD` 等；`.chr` 是特效（10 火 + 2 烟），不摆 |
| `flag` | 客户端对象标志；`& 0x4`（APPLY_HFIELD）= y 用高度场覆盖、`& 0x2`（EFFECT）= `EnableAsEffect`（不投影/自发光/pick/zorder，见 LXJ-474/475）。新管线把 flags 记为研究字段并只用于投影；摆件 z 用旧验收接地规则（LXJ-476） |
| `scale_x/y/z` | 1.0 |
| `x, y, z` | 客户端坐标（x 右、y 上、z 前），单位 cm |
| `rot_x/y/z/w` | 客户端四元数；17 号图全是 `(0,1,0,0)`（绕 Y 180°） |
| `extra` | `1000006` 等，未使用 |

**映射**：`UE location = (x, -z, y)`；actor 标签用**行号**（含被跳过的行），所以
`MX_OBJ_basic_grass_02_017` 的 017 是 CSV 行号，不是第 17 个草丛。

### 3.2 `Assets/Moxiang/ue_import/17_arch.json`（96 组）

```json
{"label": "MX_LZ_N_GRASS_002", "texture": "n_grass_002", "png": "n_grass_002.png",
 "meshes": 10, "vertices": 120, "triangles": 60, "masked": true}
```

- `label` → actor 名；`texture` → `M_Obj_<texture 去扩展名、转小写>` 与贴图名（连字符保留）；
- `masked=true` 的桶，材质必须是 MASKED（否则图集背景露出白/黑方块）；
- `png` 在 `Assets/Moxiang/textures/`。

### 3.3 `Assets/.../objects/<stem>.materials.json`（exporter 产物）

```json
{"slots": [{"material": "Branch_03", "diffuse": "Bamboo_Branch_03.tif", "opacity": "bamboo_branch.tif"}, ...],
 "bounds": {"min": [...], "max": [...]}}
```

- `slots` 顺序 = glTF primitive 顺序；`place_objects._slot_lookup()` 按 **diffuse 名**建表，
  Unreal 的槽名是 `material_slot_name`（`bamboo_bark_01.tga` → `bamboo_bark_01_tga`）；
- 叶卡：客户端材质只采样 diffuse；`bamboo_branch.tif` 是 opacity 槽（旧结论“Branch_* 的 diffuse 是蓝遮罩”是误诊），
  LXJ-474 起 Branch 槽用 diffuse `Bamboo_Branch_01/02/03.tif` 作颜色 + alpha（三色叶卡，alpha 与 opacity 相同）；
- `bounds` 是**导出后**的米制包围盒（glTF 轴），`_model_min_z/_model_centre` 读它；
  **`bounds` 为空 = glTF 被补丁改过，位置会错**（第 258 节）。

---

## 4. 贴图链与两个 PNG 缓存

```
resources/{dds,tif,tga}/<stem>.<ext>
   ├─ build_map_obj.convert_texture  → Assets/Moxiang/textures/<stem>.png   （建筑/图集权威）
   └─ place_objects._find_texture_source
         1) Saved/converted_textures/<stem>.png   ← 优先（TIF 第 4 通道 alpha 在这里烘出来）
         2) resources 源文件（DDS 会用 dds_to_png 转成 PNG 再导入）
   → /Game/Moxiang/Props/Textures/<stem>  → M_Obj_<stem>
```

- **TIF 的 alpha 在第 4 通道**，Pillow 默认当 RGB 读；`tif_alpha_png.py` 把 tag 338 改成 1 才拿到 RGBA；
- 贴图资产按**源文件 mtime 签名**重导（`Saved/object_import.json` 的 `texture:` 键）；
- V 翻转：旧 `build_map_obj.NO_V_FLIP_REASONS`（仅 `jp_light00`、`n_grass_002`）不完整，不能作为客户端判据。
  **固定客户端规则（LXJ-482/483）**：`.tif` 分支加载 TIF 并翻行；UE 使用未翻转 TIF 时 UV=`1-v`；`.tga` 走 DDS/TGA
  路径保持 raw。规则/证据见 `MAP-TEXTURE-V-TRUTH-17.md`，数据侧 `MAP-REBUILD-17.md` / `MAP-IMPORT-17.md`。

---

## 5. 命名规则

| 前缀/形态 | 含义 |
| --- | --- |
| `MX_LZ_<LABEL>` | 建筑桶 actor（96） |
| `A_<LABEL>` | 建筑桶网格资产（`/Game/Moxiang/Arch/`） |
| `MX_OBJ_<stem>_<行号>` | 摆件 actor（121） |
| `M_Obj_<texture>` | 一张贴图一个材质（共用库） |
| `MX_LIGHT_0000..` | 数据点光（17） |
| `MX_FLAME_/MX_LAMPFLAME_/MX_SMOKE_/MX_NFIRE_` | 火/灯火/烟（面片 + Niagara） |
---

## 6. 「常见问题」查哪里

| 现象 | 先查 | 判据 |
| --- | --- | --- |
| 摆件浮空 / 被埋 | `z = surface_height()`（高度场）− `CONTACT_OFFSET_CM`（竹 15/35/50/20、灌木 85、树 70/80）− 草 20/竹 15 cm 下沉，NEXT-SESSION 195/265/270；LXJ-476 已恢复 | 模型原点在最低叶尖；地形 Nanite 是全分辨率，高度场就是可见面；**碰撞网格是粗回退，不能拿来量地面** |
| 竹子散开 / 位置怪 | `.mod` 的 NODE_TM（raw 中心 vs 平移），NEXT-SESSION 267 | 包围盒 326×428×541 |
| 某桶没贴图 / 灰格子 | `Tools/audit_scene.py` + `17_arch.json` 的 texture | WorldGrid/空槽 = 0 |
| 某桶该抠图却画成白/黑方块 | manifest `masked` + 材质 blend，NEXT-SESSION 261 | `masked:true` → MASKED |
| 叶子是实心纸板 | 贴图资产有没有 alpha（第 4 通道），NEXT-SESSION 258 | 贴图 RGBA 有透明区 |
| 某个 actor 是谁 | 读视口相机 → 按坐标在表里筛（SKILL 第 4 节） | 标签 = 表行号 |
| 地面颜色/瓦片不对 | 旧管线：`bake_ground.py` + `.hfl` 瓦片表 + `M_Moxiang_Ground` 的 4 张图（旧研究中间文件已不存在，已退役）；新管线见 `MAP-IMPORT-17.md` | 旧 `audit_data.py` ground bake 检查已退役 |
| 火盆过曝 / 火是圆团 / 颜色不对 | `Tools/build_fx.py` 的 `FIRE_EMISSIVE`、`FIRE_CARD_SIZES`、`FIRE_TEXTURE` | 贴图必须是 `fire.mod` 里写的 `skull_flame01`（橙黄）；帧 1:2，卡片高度 = 宽度 ×2；emissive 1.6 不截顶 |
| 烟看不见 / 被压扁 | `Tools/build_fx.py` 的 `SMOKE_CARD_CM`、`SMOKE_OPACITY` | 卡片 = `titan_smoke.mod` 包围盒 210×593 cm；贴图最亮 133/255，opacity 系数要 >2 |

---

## 7. 一键校验（改完跑这两条）

```powershell
py Tools/audit_data.py        # 数据侧固定载荷门禁；期望最后一行 skill doc : matches FIXED_PAYLOAD_17
```

```python
# 编辑器内：场景侧。audit_scene.py 结尾是 if __name__ == "__main__"，而 MCP 的 run_python
# 用 __name__ = "__mcp__" 执行，所以「直接 exec 源码」一行都不打印（gotcha #145）。
# 包装脚本 Saved/scratch/run_audit_scene.py 就是干这个的：
python Tools/run_python.ps1 -Path Saved/scratch/run_audit_scene.py   # 在工程根用 powershell -ExecutionPolicy Bypass -File
# 期望（L_ReplicaMap17）RESULT: PASS（actors: 287 / MX_OBJ_ 121 / props vs table expected 121 actual 121 missing 0 extra 0 /
#   0 空槽 / 0 隐藏 / 0 被埋 / masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan) /
#   unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan) /
#   NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan)；跑完恢复原关卡与相机）
# LXJ-547：audit_scene.py 的 props 期望改读 Saved/ReplicaMap/17/map_objects.jsonl（研究区 tables/map_objects.csv 已不存在），
# 地面高度改走 replica_map_objects.load_heights()/terrain_height(17.hfl)（原 place_objects→build_moxiang_map 读
# terrain/17.hfl.csv 也随研究区重建消失）；LXJ-548：17_arch 标签 0 匹配时 masked 读
# Saved/ReplicaMapMaterials/17/materials_plan.json stm.rows masked=true 的 13 桶（test4.TIF 未解析 flat 不计），
# NO_V_FLIP 读 Saved/ReplicaMapImport/17/import_plan.json 的 jp_light00/n_grass_002 桶并核对 BaseTex 为 __tif 资产
# LXJ-553：unresolved flat 读 materials_plan stm.rows master=flat（stm_material_096 / test4.TIF 缺图 → MI_unresolved；
#   根 M_Map17_Flat + BLEND_OPAQUE、无 BaseTex）；旧主图 LingXuJie 实测走过 17_arch 分支（actors 307 / MX_LZ_ 96 /
#   masked_expected=2 / checked=2 source=17_arch → PASS，wrapper Saved/scratch/lxj553_audit_legacy.py）
```

---

## 8. 工具与它们读写的文件

| 工具 | 读 | 写 |
| --- | --- | --- |
| `build_map_obj.py` | `stm_exact/`、`.hfl`、`resources/` | `Assets/.../17_arch_*.obj`、`17_arch.json`、`17_terrain.obj`、`Assets/Moxiang/textures/*.png` |
| `export_mod_gltf.py` | `resources/mod/*.mod` | `Assets/.../objects/*.gltf/.bin/.materials.json` |
| `combine_leaf_cards.py` | `.materials.json` + `resources/tif` | `Saved/converted_textures/*__*.png` |
| `place_objects.py` | `map_objects.csv`、`.gltf`、`.materials.json` | `/Game/Moxiang/Props/*`、`MX_OBJ_*`、`Saved/object_import.json` |
| `rebuild_arch.py` / `reimport_bucket.py` | `17_arch.json`、`17_arch_*.obj` | `/Game/Moxiang/Arch/*`、`MX_LZ_*` |
| `bake_ground.py` | `.hfl`、`.vch`、`resources/dds` | `Assets/Moxiang/tiles17/*`、`M_Moxiang_Ground` |
| `build_fx.py` | `map_objects.csv` 的 `.chr` 行、`fire.mod`/`titan_smoke.mod` 的材质名 | `/Game/Moxiang/FX/*`（两个材质原位重建）、30 张火焰卡 + 2 张烟卡 |
| `build_character.py` | `batch/m_character_stand.gltf`、5 个基础部件 `.mod` + 2 个装备模型 `.mod`（`23250`/`27250`）、`resources/{dds,tga,tif}` | `/Game/.../m_character_stand/{Textures,Materials}`、15 个材质槽、广场上的 `MX_CHAR_LOOK` |
| `extract_pak_entry.py` | 研究区 `tables/pak_entries_exact.csv`、`client_paks/<pak>` | 按名字取出一个 pak 条目到指定目录（校验 `.mod` 块走完 tail=0） |
| `audit_data.py` | `Saved/ReplicaMap/17/`（固定载荷账）、`Docs/SKILL-MAP-RECON.md` | 只读（旧 OBJ/V-flip/ground/props 检查已退役） |
| `replica_map_convert.py` / `replica_map_import.py` / `replica_map_verify.py` | 研究区固定载荷 `17.{stm,hfl,vch,vcl,map}`；`Saved/ReplicaMap/17/**` | `Saved/ReplicaMap/17/**`（数据账/glTF）、`/Game/Replica/Map/17/**`（106 StaticMesh）、`/Game/Maps/L_ReplicaMap17`；绕序/法线门禁在 `--verify`（§1b/LXJ-468） |
| `replica_map_lighting.py` | `Saved/ReplicaMap/17/{lights.jsonl,map_meta.json,ledger.json}`、研究区 `17.map`/`17.hfl` | `Saved/ReplicaMapLighting/17/{lighting_plan.json,ledger.json,build.json,verify.json}`、`/Game/Maps/L_ReplicaMap17` 的 17 点光 + 6 氛围 actor（共 129；Content 不入库） |
| `replica_map_objects.py` | 研究区 `extracted/Map/{10 个摆件模型}.mod`、`17.map`；`Saved/ReplicaMap/17/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl` | `Saved/ReplicaMapObjects/17/{objects_plan.json,conversion.json,ledger.json,build.json,verify.json,gltf/*.gltf}`、`/Game/Replica/Map/17_Objects/Meshes/*`（10）、`.../Materials/MI_*`（12）、`L_ReplicaMap17` 的 121 个 `MX_OBJ_*`（Content 不入库） |
| — | LXJ-474 补充后：`.../Materials/MI_*` 共 **21**（新增 leaves_6–9、grass_4–6、bamboo_branch_01/02/03）；摆件颜色/放置规则见 `MAP-OBJECTS-17.md` §3/§4 |
| `replica_map_fx.py` | 研究区 `extracted/Map/{fire,titan_smoke}.{chr,mod,anm}`、`map_17_*.mod`、`17.hfl`；`Saved/ReplicaMap/17/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl` | `Saved/ReplicaMapFx/17/{fx_plan.json,conversion.json,mesh_imports.json,build.json,verify.json,gltf/*.gltf}`、`/Game/Replica/Map/17_Objects/FX/*`（2 材质 + 3 MIC + 2 卡片）、`L_ReplicaMap17` 的 32 个 `MX_FLAME_*`/`MX_SMOKE_*`（Content 不入库） |
| `replica_map_scatter.py` | 研究区 `extracted/Map/map_17_{greenbush,greentree,redbush,redtree}.mod`、`17.hfl`、`17.map`；`Saved/ReplicaMap/17/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl` | `Saved/ReplicaMapScatter/17/{scatter_plan.json,conversion.json,ledger.json,build.json,verify.json,gltf/*.gltf}`、`/Game/Replica/Map/17_Objects/Scatter/Meshes/*`（4 mesh，复用已有 5 MIC）、`L_ReplicaMap17` 的 4 个原点 `MX_SCATTER_*`（Content 不入库） |
| `replica_map_materials.py` | `Saved/ReplicaMap/17/{materials.json,hfl.json,vch.bin}`、`Saved/ReplicaTexture/assets.jsonl`、研究区 census/tile 载荷 | `Saved/ReplicaMapMaterials/17/{materials_plan.json,ground_plan.json,ground/*.png,**ledger}`、`/Game/Replica/Map/17_Materials/**`（104 资产，Content 不入库）、105 个 STM 桶槽 0 + terrain 槽 0 的材质引用 |
| `audit_scene.py` | 当前关卡 actor/材质 + `Saved/ReplicaMap/17/map_objects.jsonl` + 固定 `17.hfl`（经 `replica_map_objects`）+ `17_arch.json`（旧主图桶 masked/NO_V_FLIP 口径）+ `Saved/ReplicaMapMaterials/17/materials_plan.json`（L_ReplicaMap17 masked 13 桶 + unresolved flat 1 桶）+ `Saved/ReplicaMapImport/17/import_plan.json`（NO_V_FLIP 2 桶）；旧主图 `LingXuJie` 实测 2 masked / 2 NO_V_FLIP（LXJ-553） | 只读 |
