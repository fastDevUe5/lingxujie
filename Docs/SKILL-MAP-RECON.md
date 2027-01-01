# SKILL：墨香地图复刻（兰州 17 号图）

> **什么时候用这份**：任何"改地图/改建筑/改摆件/改地面"的任务。
> 这份是**可执行流程**，不是背景资料；背景见 `Docs/PLAN.md`、`Docs/NEXT-SESSION.md`。

---

## 0. 三条铁律（违反过，代价很大）

1. **一次只改一样**，改完重建 → 审计 → 截图 → 人确认，再动下一处。
2. **不要用推断批量改配置**。凡是"看起来像"的结论，先做对照图让人判定。
3. **改之前先查 git**：`git log --grep=<关键词>` + `git show`，按记录复现，不要重新试错。

---

## 1. 分类：按"数据来源"分四类，各走各的管线

| 类 | 数据 | 管线 | 关键约定 |
| --- | --- | --- | --- |
| **A 建筑** | `17.stm`（1563 个对象） | `Tools/build_map_obj.py` → 按贴图合桶 → UE 导入 | 世界坐标；UV 翻转按"受控白名单" |
| **B 摆件** | `GX_OBJECT` 的 125 条 `.mod` | `Tools/export_mod_gltf.py` + `Tools/place_objects.py` | 表格坐标；`APPLY_HFIELD(0x4)` 决定是否用高度场覆盖 y |
| **C 地面** | `.hfl` / `.vch` / `.am2` | `Tools/bake_ground.py` | 逐格索引 → 图集；顶点色相乘；**原作无格间混合** |
| **D 特效** | `GX_OBJECT` 的 12 条 `.chr` | 待做 | 只有坐标（10 火 + 2 烟） |

**数据在哪、哪个文件对应哪个 actor、表结构、命名规则：见 [`DATA-MAP.md`](DATA-MAP.md)。**
改动前先在那里确认“读哪个文件、写哪个资产、重跑哪个工具”，不要凭记忆。

> **2026-12-15 起 17 号图走 §1b 固定载荷管线（LXJ-465 数据侧 + LXJ-466 UE 导入/读回）**。上表 A/C 类读的
> `stm_exact/`、`maps/`、`terrain/` 在 2026-12-15 研究区重建后已不存在（NEXT-SESSION 486）；旧 `build_map_obj.py` /
> `bake_ground.py` 无法重跑，旧管线记录只供历史查阅。

### 1b. 固定载荷管线（LXJ-465 数据侧 + LXJ-466 UE 导入/读回；2026-12-15 起）

研究区重建后 `stm_exact/`、`maps/`、`terrain/`、`tables/`、`resources/` 已不存在，旧
`Tools/build_map_obj.py` / `audit_data.py` 因此跑不动（NEXT-SESSION 486）。新的数据侧入口直接读
`moxiang-study/extracted/Map/17.{stm,hfl,vch,vcl,map}`：

```powershell
py Tools\replica_map_convert.py --verify-inputs   # INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
py Tools\replica_map_convert.py --convert         # CONVERT: PASS；产物在 Saved/ReplicaMap/17/
py Tools\replica_map_convert.py --verify          # MAP_CONVERT_VERIFY: PASS / RERUN_CHANGED: 0
```

产物与逐项计数、盲区：见 [`MAP-REBUILD-17.md`](MAP-REBUILD-17.md)。要点：
STM 顶点已是世界坐标（不给对象套 GX_OBJECT 变换）· 材质槽 0..104 合桶为 glTF · HFL 高度场
513×513 → 524,288 三角 · VCL/VCH 只按对象/顶点顺序记录 · **不绑定材质/贴图身份**。
**坐标/单位（LXJ-466 修正）**：glTF 位置是米：`(clientX, clientHeight, -clientZ) × 0.01`；Interchange 乘 100 并映射 (x,z,y)，
UE 落成 `(clientX, -clientZ, clientHeight)` cm（与旧 OBJ 管线一致）。LXJ-465 曾把厘米当米、且 STM 漏了 Z 取反，已修。
`Saved/ReplicaMapImport/17/` 是导入台账目录（数据侧 `--convert/--verify` 会整目录重写，台账不能混放）。

UE 导入/读回（LXJ-466；官方 Interchange + 官方 `StaticMeshDescription`）：

```powershell
py Tools\replica_map_import.py --verify-inputs    # INPUTS: PASS / PLAN_ASSETS: 106
'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_import.py   # PILOT: 12/12 passed / PILOT: PASS
# 全量（owner 批准后关闭 GUI 编辑器，commandlet；{"mode":"import","limit":60} 直到 IMPORT: PASS；{"mode":"level"} 建关卡）
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools\replica_map_verify.py    # MAP_IMPORT_VERIFY: PASS
```

- 资产根 `/Game/Replica/Map/17/`：105 个 `stm_material_###` + `terrain`（共 106 个 `UStaticMesh`，`import_materials=False` 不生成材质资产）。
- 几何验证关卡 `/Game/Maps/L_ReplicaMap17`：106 个 StaticMeshActor（identity，顶点已是世界坐标）+ LXJ-469 的 23 个灯光/氛围 actor
  （Sun/RimLight/SkyLight/SkyAtmosphere/HeightFog/PostProcess + 17 个 `MX_LIGHT_*` 点光，共 129）；LXJ-470/471/472 加摆件/FX/scatter，
  LXJ-480 再加 `MX_PLAYERSTART` 与 complex 碰撞，**最终 287 actor**；仍无玩法/交互。
- 读回口径（pilot 实测）：UE 位置 `(x,z,y)×100`；顶点顺序 = 源 POSITION 顺序；三角角序 = glTF 索引顺序（UE 不反转）；
  UV = 源 UV（无 V 翻转）；材质槽名 = Interchange `SanitizeName(材质名)`；terrain 允许 `[]` 或 `["-1"]` 槽、UV0 为零。
- 数据门禁：`py Tools/audit_data.py` 最后一行 `skill doc : matches FIXED_PAYLOAD_17`（旧 OBJ/V-flip/ground/props 检查已退役）。

**绕序修正（LXJ-468，2026-12-16）**：STM 源三角是客户端 D3D 左手法则**顺时针**前面，旧 OBJ 管线反写面、新 glTF 管线没反写
（数据实测 105 桶 194,062/194,229 顶点法线·几何法线 <0，99.91% 相反）。`replica_map_convert.py` 现在导出时每三角反序
`a,b,c→c,b,a`，`--verify` 必须有 `STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)`（≥95%）且 `MAP_CONVERT_VERIFY: PASS`。
几何变了就重导：`Saved/ReplicaMapImport/17/command.json` 写 `{"mode":"reimport","limit":12}`（GUI 编辑器未运行时用
`UnrealEditor-Cmd.exe -run=pythonscript`；pilot 后再 `limit:200`），期望 `REIMPORT_DONE: 106/106 / REIMPORT_VERIFY: PASS`，
再跑 `replica_map_materials.py` 的 `{"mode":"build"}`/`verify`；`replica_map_verify.py` 必须 `WINDING_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS`。

**材质/贴图绑定（LXJ-467，2026-12-16）**：`Tools/replica_map_materials.py`。材质资产统一放
`/Game/Replica/Map/17_Materials/`（**不要**放 `/Game/Replica/Map/17`，LXJ-466 的 `MATERIAL_ASSETS_CREATED: 0` 会失败）：
4 个 `UMaterial`（`M_Map17_Base/Masked/Flat/Ground`）+ 4 张地面贴图（`Ground/T_Map17_Ground*`）+ 95 个贴图 MIC + `MI_unresolved`（槽 96
`test4.TIF` 缺图回退）。规则：STM 材质名去扩展名、大小写不敏感、Map 桶内 dds>tif>tga；**masked 判据用固定客户端
TIF flag（LXJ-486）：解析成功的 STM 源名 `.tif/.TIF` → `M_Map17_Masked`，`.tga` → `M_Map17_Base`**（旧的
alpha_min<128 且半透明≤30% 直方图规则已退役，只作 LXJ-467..485 历史）；HFL 55 个用到槽里 22 个缺失（13 个 `1` + `tile_17_mou_a_01..09`）回退到槽 0；地面 4 张图由 `hfl.json` cell 表 +
`vch.bin` 重烘，地面材质 UV 由 `WorldPosition` 推出（terrain UV0 为零）。

```powershell
py Tools\replica_map_materials.py --verify-inputs    # INPUTS: PASS
py Tools\replica_map_materials.py --bake             # BAKE: PASS（4 张地面 PNG）
'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_materials.py   # PILOT: 12/12 / PASS
# 全量建资产/绑定槽：owner 批准关闭 GUI 编辑器后 commandlet（{"mode":"build"}）→ MATERIAL_BIND_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_materials.py   # MATERIAL_BIND: PASS（SLOTS_OK 105/105）
```

**灯光/氛围（LXJ-469，2026-12-16）**：`Tools/replica_map_lighting.py`。owner 明确：灯光小细节/天空不刻意复刻客户端，
优先 UE 自带。17 盏 `GX_LIGHT` 点光颜色/位置来自固定载荷 `17.map`（`Saved/ReplicaMap/17/lights.jsonl`），
`world = (x, -z, hfl_height(x,z) + 420)`、强度 25 / 半径 420 / 不投影（D25 观感值）；另有 6 个 UE 原生氛围 actor
（Sun 7.5 / -42°/35°、SkyLight 1.25、SkyAtmosphere、RimLight 0.9、PostProcess grade、HeightFog 0.004），照
`build_level.py` 已验证配方，并隐藏 26 个编辑器灯光图标。关卡契约：106 mesh + 23 lighting = 129 actor（LXJ-470 后 + 121 摆件 = 250；LXJ-471 后 + 32 FX = 282；LXJ-472 后 + 4 scatter = 286；LXJ-480 后 + 1 PlayerStart = 287）。

```powershell
py Tools\replica_map_lighting.py --verify-inputs    # INPUTS: PASS / LIGHTS: 17（7×FF96FF96 + 10×FFC8FFC8）
py Tools\replica_map_lighting.py --plan             # LIGHTING_PLAN: PASS
'{"mode":"build"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py   # LIGHTING_BUILD: PASS（重跑 RERUN_CHANGED: 0）
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py   # LIGHTING_VERIFY: PASS（17 灯 + 6 氛围）
```

**Map 域 MOD 摆件（LXJ-470，2026-12-16）**：`Tools/replica_map_objects.py`。137 条 `GX_OBJECT` = 121 摆件（10 模型）+
4 个 `Map_17_*`（translation 0 0 0，不摆）+ 12 CHR 特效（10 fire + 2 smoke，LXJ-471）。固定输入 14 个（10 MOD + `17.map` +
`17.hfl` + `map_objects.jsonl` + `Saved/ReplicaTexture/assets.jsonl`）；121 行 scale=`scale_3`；
**yaw（LXJ-544/L114 行向量公式；旧 LXJ-478 `+180` 仅零角正确）**：客户端 actor 旋转是 axis+angle（`GXObject.cpp:586` cos/sin；
`(0,1,0,0)`=恒等），固定 Executive 按**行向量 `S*R*T`** 施加 Rodrigues 矩阵；本管线 MOD 导出 **X 取反**（`glTF=(-x,y,z)`），
UE `(x,z,y)` 导入后局部 `(-clientX, clientZ, clientY)` → 解 `cos(yaw)=-cos(angle), sin(yaw)=sin(angle)` →
**actor yaw = `(180 − deg(angle)) % 360`**：119 行 angle=0 仍 180°，两行草 127.8608/123.2772°（旧 +180 的 232.1392/236.7228° 错）；
`research_yaw_deg`=client angle、`yaw_formula: "180 - deg(angle)"`；独立证据 `py Tools/verify_prop_yaw_maps.py` →
`PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060 old_max_error_cm=575.910 ...`
（固定 MOD 顶点行向量 ↔ UE actor 变换；旧 `rotation_convention_proof.py` 不再作 yaw 证明）。旧四元数解释作废。
**LXJ-479 实试**把 MOD exporter 改 Z 取反（actor yaw=client angle）：网格位置/UV 读回一致、10 mesh 都只有 1 LOD，
但草渲染可见改变（rightgrass +6.1 红），已回退；当前仍 X 取反 + 新 yaw 公式，不要再凭数学等价直接切 exporter。
**map103 道具（`Tools/prepare_103_props.py`）同一公式**：36 行中 27 行非零角由 `deg+180` 改为 `(180−deg)%360`（如
20_horse_01 358.7628→1.2372，login_flower03 θ=-1.56 90.6186→269.3814），9 行零角仍 180；数据侧已改，
**103 的 L_CharMake/L_CharSelect 已在 LXJ-545 重摆（场景检查 PASS + 27/27 读回）；L_ReplicaMap17 已在 LXJ-546 重摆（build/verify ×2 幂等 PASS、121 actor 读回 grass 127.8608/123.2772、`replica_map_verify --level` LEVEL_REOPEN PASS）**。
**LXJ-586（Shipping 入口/世界图/前端 UI 缩放）**：`Config/DefaultGame.ini` `MapsToCook` 追加 `/Game/Maps/L_ReplicaMap17`；
`ULXJFlowSubsystem::WorldMap()` 从 `/Game/Maps/LingXuJie` 改为 `/Game/Maps/L_ReplicaMap17`（Shipping 的 `appGetStartupMap` 在 `UE_BUILD_SHIPPING` 清空命令行，`UnrealEngine.cpp:14042-14045`，命令行换图无效；17 图无 GameMode override → 项目默认 `LXJGameMode`，`MX_PLAYERSTART` (8950,-6200,3875)）；`Tools/audit_scene_isolation.py` 的 `WORLD` 同步为 `L_ReplicaMap17`；cook 1776→2147 包、ReferencedSet 含 `/game/maps/l_replicamap17` 与 42 条 `/game/replica/map/17_objects`，启动器链路真启动到 17 图（`Saved/Screenshots/LXJ586_shipping_17_world.png`）。前端 UMG 缩放 `UIScaleRule=ScaleToFit` + `DesignScreenSize=(1440,900)`（1440×900 客户区 scale=1.0）；`(1024,768)` 会把 251×388 服务器列表放大成 292×452（参考 01=249×388）；CharMake 251×389、CharSelect 197×345 同受影响。
**z（LXJ-476 恢复旧验收规则）**= `HFL(x, client_z) − CONTACT_OFFSET_CM[stem] − category_sink`（全部 121 行）；
竹 `baboo_01/02/03/04` offset 15/35/50/20、灌木 85、树 70/80，竹再 −15、草再 −20；模型原点是最低叶尖，竹竿/树干在其上，
不减 offset 会悬空（第 195/265/270 节；旧 `place_objects.py`）。`flags & 0x4 (APPLY_HFIELD)`（112/9 行）只保留作研究字段：
客户端按它会用表格 y 埋掉 line 23/125 两丛竹，本管线**有意覆盖**（owner 2026-12-16 要求恢复旧观感；切回客户端规则可改字段）；
**投影**＝`flags & 0x2 (EFFECT)` 时 `CastShadow=false`、否则 true（客户端 `GXObject.cpp:340-348` 的 `DisableSendShadow`；LXJ-475：116 关 / 5 开；
`EnableSelfIllumin` 的 Emissive 主渲染路径未上传、pick/zorder 未做）；
10 MOD→10 glTF（旧已验证 MOD 布局）+ 10 `StaticMesh` + 12 MIC（`/Game/Replica/Map/17_Objects/{Meshes,Materials}`，贴图 `/Game/Replica/Textures/Map`）。
**叶卡颜色规则（LXJ-473/474 修正）**：`opacity` 非空 → masked；**颜色一律取 diffuse**（客户端只采样 Diffuse 贴图，
`TEXTURE_MAP_TYPE_OPACITY` 槽 6 在客户端材质代码里未被引用；diffuse 自带 alpha 与 opacity alpha 逐像素相同 0/16384 差>8），
含 bamboo `Branch_*`（三张 diffuse = `Bamboo_Branch_01/02/03`，亮绿/青/蓝）。LXJ-473 新增 `MI_pfefab_tree_leaves_{6,7,8,9}` +
`MI_pfefab_grass_{4,5,6}`（7 MIC、11 槽）；LXJ-474 新增 `MI_bamboo_branch_01/02/03`（3 MIC、4 个 baboo 的 12 个 Branch 槽），
`MATERIALS: 21 / MIC_ASSETS: 21/21`（旧 `MI_bamboo_branch` 未引用）。22 个新资产 >12：先 GUI pilot（`basic_grass_01/02`，5 资产），
owner 批准后关 GUI 编辑器跑 commandlet `{"mode":"build-assets"}`（重跑幂等），重开编辑器后 `{"mode":"build"}` 摆 121 个 `MX_OBJ_*`。

**UV V 朝向（LXJ-482/483，取代 LXJ-481 的“只翻 35/43”结论）**：固定 CN2025 客户端
`SS3DRendererForMuk.dll` 的 `CTextureManager::AddTexture` TIF 分支对**所有 `.tif/.TIF`** 在加载时翻行
（`0x6400ba70`，见 `MAP-TEXTURE-V-TRUTH-17.md`），且 TIF 分支无 DDS 回退。规则：
- STM 材质名 `.tif` → **必须绑 TIF** 资产（否则 `MI_unresolved`），UV 写 `V=1-raw`；
- STM 材质名 `.tga` → 客户端 TGA 分支先 DDS 后 TGA，UV 保持 raw；
- 当前固定图 14 个 TIF 槽（13 resolved：25/28/35/40/43/44/46/69/89/92/101/103/104；96 `test4` unresolved）。
  35 `n_grass_002` 与 69 `store_11` 的候选 DDS 是 TIF 的 V 翻转版；LXJ-481 只翻 35/43 且把 35 的 DDS 翻反，
  LXJ-483 把 35/69 材质改回 TIF 并统一 1-raw。用户报告的 `stm_material_043` 是槽 43。
- converter ledger `1b03013c…`；reimport 12 桶；材质只修 2 个 MIC；最终 287 actor。

**MOD 摆件混合材质的 V（LXJ-583/584）**：固定 `.mod` 的 UV 在客户端是左上原点原始数据；客户端 TIF 分支在加载时翻行，
`.tga` 分支先走 DDS 不翻。本项目 17 objects 的 `ReplicaTexture` 贴图未翻 TIF，所以 **MOD 里 TIF 材质 primitive 用
`1−v`，DDS/TGA 用 raw**。`baboo_01..04` 同一模型混用 TIF 叶卡 + TGA 树皮，不能给整个模型一个 `flip_v`：
`export_mod_gltf.build_gltf(..., flip_v=None)` 按面组材质选择 TEXCOORD，`replica_map_objects.py` 使用它。
机器门禁 `py Tools/audit_mod_uv_orientation.py` 按 primitive 的实际索引顶点→材质→贴图格式审计 103(15)+17 objects(10)+
17 scatter(4)+97 old(6)+94 login_mang(1) = **36 glTFs / 354 prims PASS（raw=156 flip=198）**；
17 实拍相机 `(8956.5,-37000,4500) yaw -90 pitch -5 FOV 90`，同前图 `Saved/scratch/lxj584/bamboo_after.png`。
**不要把扩展名规则外推到 STM/103 arch**：103 arch 20/20 视觉登记里 `103_door00` 等 TGA 是 raw；
`103_light00` 在 LXJ-590 已由固定客户端参考 05_char_select/07_charmake_male 证明为 raw（橙木大柱 + 深木桌凳；
LXJ-580 的 flip_v 对账是拿 PIE 同一份 flip_v 资产自证，循环）。
`103_pillar02` 在 LXJ-595 改为 raw：创建角色 1440×900 前景粗木栏杆 `Fence27` 的 flip_v 渲染是暗棕、竖向木纹
断开，raw 后成为连续亮金色木纹；L_CharSelect 的楼梯栏杆/木架也同步正确（原参考 05/07 即为暖金色）。
**LXJ-787 参考图直接匹配整类复核（`Docs/reports/LXJ-787-charmake-select-scene-light.md`）**：固定源 `103.stm` 射线 +
解相机 + 固定贴图/vcl（tex×vcl）在 4 种 UV 方向（raw/flip_u/flip_v/flip_u+v）下对 2026 基准参考 01/05/07/08 逐像素比较
（`Saved/scratch/lxj787/predict_arch.py`）。6 组旧 flip_v 实为 **raw**：`103_floor00`（ref05 raw 中位 1.0 vs flip_v 26.2；
选角木地板 flip_v 采到暗影半边 [33,16,0]、raw 采到亮木纹 [81,45,0]=ref [81,45,2]）、`103_floor01`（ref07 1.7 vs 23.1）、
`103_wall01`（1.7 vs 15.2）、`103_wall02`（2.3 vs 9.6）、`wall_inn_04`（5.8 vs 21.5）、`store_02`（ref01 低盒像素 raw
(58,56,36)≈ref (52,48,33)，flip_v 偏绿）。保留 flip_v 并有参考证据：`103_daco00`（ref05 flip_v 1.3 vs raw 22.0）、
`103_daco01`（5.0 vs 15.4）、`sky_creation00`（ref01 上部 flip_v 更近 3587 vs 2964 + LXJ-574/575）；`54_nanju_water00` 三参考
0 命中不可观测 → `default_unverified`。改后参考 arch = tex×vcl（ref05 中位 2.3 px、ref07 2.8 px，agree ratio 0.99–1.00）。
当前 `103_arch_uv_orientation.json`：raw=16、verified=19、default_unverified=1（54_nanju_water00）；门禁
`py Tools/audit_arch_uv.py` 期望 `PASS (20/20 recorded; raw=16; verified=19; default_unverified=1)`。
**建角相机与场景光照（LXJ-787）**：参考 07/08 用 SIFT+PnP 重解建角固定机位 = eye (3426.65,−1475.14,150.73)、yaw −66.117、
pitch −5.912、HFOV **44.953** 且必须钉 `MaintainXFOV`（`ALXJCharMakePawn` 构造函数 `bOverrideAspectRatioAxisConstraint=true`；
不钉时 MaintainYFOV + 相机 16:9 AspectRatio 会把 FieldOfView 折成有效 40.33° = 房间放大 ~10%，旧值还偏在
(3432.67,−1376.95,188.33)/−69.04/−8.724）；角色预览站位 `CHAR_SPOT (3628.7,−1934.1,0)`（角色 SIFT 仿射+地面反投影）、
CharacterYaw 仍 −156.35；`CHARMAKE_CAMERA_EYE/TARGET (3426.65,−1475.14,150.73)→(3829.4,−2384.7,47.7)`。
`build_daylight`（只照角色；arch/地面/道具全 Unlit）：`HeightFog` density 0（原 0.004 给 arch 加 +3～+5 蓝，参考 bias 0）；
Sun 朝两台场景相机方向 yaw −67.2 pitch −10.5、**cast_shadows False**（旧 Sun 35/−42 的阴影被 Unlit arch 挡在室外，角色只吃
蓝 SkyLight 捕获 → 亮度 0.35× 且冷）、`atmosphere_sun_light False`（天光捕获黑、无蓝环境光）、`SUN_INTENSITY 6.0` /
`SKY_INTENSITY 1.25`（按参考角色像素校准：PIE 角色均值 (140.2,103.1,72.7) vs ref (136.7,101.4,78.5)，整幅掩码相关
0.7093、meanabs 11.9；Shipping 建角男/女 0.7309/0.7328、SIFT 1630 内点 0.68 px；选角 0.6793、SIFT 1581 内点 0.33 px）。
剩余：选角 5 席全 KINRIN vs 参考 4 套装备（`select_roster_outfit_preview`）；角色高光封顶 16% vs ref 3.8%（VL 动态对象
受光机制未明）；参考 07 助手气泡文字未实现（Helper_Msg.bin blocked）。
**L_CharSelect 名册驱动就座（LXJ-597；LXJ-602/603 修正坐姿 clip 与中央地席）**：`LXJFrontEndModes.cpp` 的
`SELECT_SEAT_SPECS[5]` 按真实 `ULXJFlowSubsystem` 名册逐槽生成 base+hair+face：空名册空场、N 个角色 N 组 actor。
座位 0/1/2 为蓝布凳 Box66685/66680/66677（坐面 z 木板 50.48 / 布 50.85，ActorZ = (女 95.9 / 男 94.1)×HeightScale，LXJ-785 统一鞋底根；旧 50.85+8+34.2×H 使坐姿脚陷地 1.0–3.7 cm 已废）；
座位 3 是右前大柱前的**站姿**位（约 2322,-1554，面向相机，ActorZ = 男 94.1 / 女 95.9 × HeightScale），座位 4 是中央过道地席（LXJ-784 重拟合 2240,-1960，面向相机，ActorZ = 男 101.3 / 女 111.5 × HeightScale：m257 网格底界 1.013/1.115 m）。
**LXJ-604（owner 2026-12-28 12:31 给出原作 5 角色截图：「左1左2明显不对，最右边的更不对，都没凳子他是怎么能坐的」）**：名册 compact 顺序对应原作的 5 行站位，逐席分配变为：
- seat0（左桌远侧凳，行 1）：`m290/w290`，**LXJ-786 直接残差约束拟合**：站位 (1969.4,-1877.2)（原凳心 (1956,-1859) 处直接残差 27.68 px、人物整体偏左偏下 ~20 px、右手悬在桌角外；现在坐垫接触斑块仍压在凳面凸包内，右手落回桌面/桌角）、offset 男 97.5（yaw 186.74）/ 女 95.8（yaw 185.03），LookAt (2180,-1880)（面向正东略北，纯右侧面如原作黄衣女侧身伸臂搭桌；直接关键点残差 RMS 27.68→12.22 px，全帧零深穿透）；
- seat1（左桌近侧凳，行 2）：`m294/w294`，**LXJ-785 接触约束拟合**：站位 (2079.5,-1696.3)（沿相机方向前移 10.7 cm；凳心 (2079,-1707) 处 m294 右手在桌裙里 8.5 cm、w297 下坐衣摆扫进桌下横档 8.6 cm）、offset 男 -10.5 / 女 -10.0，`bFaceCamera=true`（面向镜头后再向画面右转约 20°，如原作金甲男、双肘外张垂手；直接关键点残差 RMS 16.49→15.11 px，凳面余量 11.3 cm，全帧零深穿透）；
- seat2（右桌近侧凳，行 3）：`m298/w298`，**LXJ-786 直接残差约束拟合**：站位 (2270,-1700.4)（原 (2274,-1699) 直接残差 21.73 px、背对镜头的人偏右 ~10 px；y −1700.4 给 m301 Back 扫掠峰余 1 cm）、offset 男 171.1（yaw 196.3）/ 女 168.8（yaw 194.0），LookAt (2323,-1813)（直接关键点残差 RMS 21.73→20.17 px，全帧零深穿透；LXJ-784 的 yaw 194.0° 是二维相似残差口径）；
- seat3（大柱前站姿，行 4）：`m302/w302`，**LXJ-785 接触约束拟合 + LXJ-786 朝向更正**：站位 (2306.5,-1548.6)（原 (2322,-1554) 处 m302 膝穿大柱西面 6.1 cm、w302 旧女 offset 35.6=绝对 yaw −107.5 入柱 14.2 cm）、**offset 男 305.8 / 女 305.8（yaw 162.0，facing 161.4°）**——背正对大柱西面（外法线 160.1°；LXJ-785 的 yaw 141.3 只朝镜头左转 14°，看着像侧靠；orig5 脚趾投影方向也指向更左：yaw 141→162 脚趾向量误差 1664→1402 单调降）、`bFaceCamera=true`、`bStanding=true`，**没有凳子**（抱胸低头；直接关键点残差 RMS 30.41→31.70 px，全帧零深穿透）；参考 05/06 第四行为空时该位不出现）；
- seat4（中央地席，行 5）：**LXJ-784 定为固定源唯一完整连续的 4 段家族** Before `m257/w257`（盘腿直立、双手搭膝循环）→ After `m258/w258`（坐→站）→ AfterStop `m001/w001`（默认站立待机循环）→ Back `m256/w256`（站→坐），offset -3.4，`bFaceCamera=true`，位置 (2240,-1960)：连续性 w257→w258 0.00°、w258→w001 0.02°/0.00cm、w001→w256 0.02°、w256→w257 0.00°（男 0.02/0.29/0.29/0.02°，0.12cm）；姿态拟合（真相机）RMS 9.4 px，参考 05/orig5 双手搭膝（63 cm）直立盘腿；旧选 m037/w037（37/38/39 低头合手家族）、m041/w041（40/41/42 单膝抬起家族）与 m042/m002/m040（LUNA 编号 37/42/2/40，墨香数据里不连续：m258→m002 27.5°、w258→w002 41.7°）都已撤销。
**LXJ-606 数值拟合（报告 `Docs/reports/LXJ-606-select-stance-fit.md`，脚本只在 `Saved/AgentScratch/lxj606_fit/`）**：研究区 `CharSelect.cpp`/`Motion.h`/pak 清单确认**没有**官方“选角五席→clip/站位/offset”表或 camera.cfg 站位配置。单张参考截图只能约束静态姿态/朝向：2D 手工关节标注 + 客户端 glTF 逐帧骨骼 + 2D 相似投影拟合后，LOO/bootstrap 相位区间覆盖大部分循环（每席 149–151 帧中仅 28–56 帧距最优 <0.5 px），所以**不硬编码相位**；朝向只按残差改善改变 seat0/1/2（RMS 改善 2.0–10.2 px），seat3/4 保留原 offset。改 `SELECT_SEAT_SPECS` 这类 static const 数据后 Live Coding 不可靠：必须关闭编辑器走 `bash Tools/build_all.sh --skip-level`，重启一次再验（LXJ-606 实测 Live Coding 加载了 patch DLL 但旧 offset 仍生效）。
**LXJ-603 教训保留**：每个站位用**不同**动作，且旧的顺序（seat2=地席、seat4=背右凳）是错的——第五个并不坐凳子。
CN2025 数字动作库里可用的坐凳稳态循环只有 `m290/w290`（直立、一手前伸搭桌一手放腿）、
`m294/w294`（前倾、双肘外张、双手下垂）、`m298/w298`（一手搭桌一手放腿，5.03 s 循环，低头相位像趴在桌上）；
`m302/w302` 是**站姿**（抱胸低头，脚底在 root 下 94.1/95.9 cm）、`m288/w288` 的 pelvis 在 root 上方 1.2 m、
`m292/w292` 约 0.5 m（套坐凳 Z 公式会悬空，m288 实测飘在书架前），都**不能**当凳位坐姿。
`FSelectSeatSpec` 按 compact 名册序：坐标/LookAt/SeatTopZ/bFaceCamera/bStanding/SelN 四动作编号（Before/After/AfterStop/Back，男女子共用编号、路径由 `SelectSeatClipPath` 生成）/男 offset/女 offset。
**LXJ-598**：坐姿 clip 的 posed forward 不等于站姿 forward（`FacingYawToward` 按站姿 local -Y 计算）。
在 PIE 活体骨架上取 `Bip01-L-Clavicle - Bip01-R-Clavicle` 的肩线实测；离线 glTF 可按 posed 脚尖水平向量 f 标定
δ≈(atan2(fx,fy)−180°) mod 360（与 PIE 实测 +90/+30/+180/0 在 ±18° 内一致）。每席 `MaleYawOffset/FemaleYawOffset` 由
`FSelectSeatSpec` 提供，spawn 与 `RunSelectCharCheck` 都使用 `BaseYaw + offset`。
**改 static const 表/结构布局后不要靠 Live Coding 热补，也不要在 PIE 运行中热编译；关闭编辑器走磁盘
`build_all.sh --skip-level`，重启一次再验。**
**LXJ-770 选中/取消状态机（逆向证据）**：同引擎参考源码 luna-plus `CharSelect.cpp`：
收到角色列表时每位 `ChangeBaseMotion/ChangeMotion(SelBefore, 0)` 循环；`PlaySelectedMotion` = `SelAfter`（一次性）→ 基态 `SelAfterStop`；
`PlayDeselectedMotion` = `SelBack`（一次性）→ 基态 `SelBefore`；双击已选中的（当前 motion 已是 SelAfterStop）才请求进游戏。
墨香 `man.chx`/`woman.chx` 槽位 290–305 + 257/258/1/256 就是 5 个 standpoint 的 SelN 家族（男 `m290→291→292/293`、
`m294→295→296/297`、`m298→299→300/301`、`m302→303→304/305`、`m257→258→001/256`；女同号 w 前缀；slot 121 是 null.anm）。
（LXJ-784 更正：seat4 = 257/258/001/256，见上；LXJ-783 的 41 与更早的 37 都已撤销。槽 256/257/258 = LUNA 枚举 Society_Sit_Start/Sit_Ing/Stand，001 = Peace_Standard。）
原生 ANM 解码实测：Before=150 帧 30fps（5.03s）循环（seat4 = 男 65 帧 2.17s / 女 60 帧 2.0s）、After 1.0–2.17s、AfterStop 1.7s（seat4 = m001/w001 站立待机 2.0s）、
Back 0.83–2.17s；每段末帧=下一段首帧（姿态连续；LXJ-784 实测 seat4 家族 w 0.00–0.02°、男 0.02–0.29°）；AfterStop 全是站姿（选中站起；原作截图 06 选中第 5 行后中央盘腿者站起 = AfterStop m001）。
`FSelectSeatSpec` 存 `BeforeMotion/AfterMotion/AfterStopMotion/BackMotion` 四个编号，`SelectSeatClipPath(Sex, Motion)`
生成 `Seated{Male,Female}{m,w}<N>` 路径；`ALXJSelectGameMode` 维护 `SeatRuntimes`/`ShownRosterSignature`/`ShownSelectedIndex`。
**LXJ-781 到达态/点击语义（逆向证据）**：参考 `UserConn_CharacterList_Ack` 进选角时 `m_CurSelectedPlayer = UINT_MAX` 且每席
`ChangeBaseMotion(SelBefore); ChangeMotion(SelBefore,0)`，`PlaySelectedMotion/PlayDeselectedMotion` 只在行点击
`SelectPlayer(num)` 里调用（num==当前选中直接 return）——所以**到达画面五席全部 Before，没有席直接站起**（参考 05 行1 高亮仍坐、
owner 原版五角色图行5 高亮仍全 Before、参考 06 点击后才站起）。本工程：`SpawnSelectCharacter` 全员 `Before`、
`ShownSelectedIndex=INDEX_NONE`；roster 内容签名变化（建/删/提交/载入）才重建 actor；**行点击**由
`ULXJSelectWidget::SelectSlot` 调 `ALXJSelectGameMode::NotifySelectRowClicked(Index)` 驱动（Flow 的持久 `SelectedCharacterIndex`
只作 UI 高亮/「连接」目标，不再驱动动作）：旧 motion 选中 Back 一次性→Before、新选中 After 一次性→AfterStop（过渡剩余秒数 =
`AnimSequence::GetPlayLength()`），点已 motion 选中的行 no-op。日志 `SELECT: row click seat N (motion-selected old -> new)` /
`SELECT: seat N selected -> After ...` / `deselected -> Back ...` / `-> base loop AfterStop|Before`；
`RunSelectCharCheck` 按 `GetMotionSelectedIndex()` 取期望 clip（到达 INDEX_NONE → 全席期望 Before）。
**LXJ-782 已实现稀疏站位槽**：`FLXJCharacterDef::Standpoint`（0..4）随存档（schema v2；v0/v1 迁移按序 0..n-1）；`CommitCharacter` 取第一个空站位、删除不动他人站位；`ULXJFlowSubsystem::GetCharacterAtStandpoint/FindRosterIndexAtStandpoint`；UI 行=站位（空站位行空且禁用）、`SelectSlot(站位)` 映射紧凑 roster 索引给 `SelectCharacter`；`SpawnSelectCharacter` 生成 `SeatRuntimes[0..4]` 按站位（空席位 Base=null），`RunSelectCharCheck` 按站位遍历（`Expected`=占用数，names 按席位序）。
**LXJ-782 场景骨骼拾取 + 双击进入**（参考 `CCharSelect::Process` + `GetSelectedObjectBoneCheck`/`PICK_TYPE_PER_BONE_OBJECT`）：`ALXJSelectGameMode::Tick` 左键 → `HandleSelectStageClick` → `PickSelectSeat`（各席全部骨骼投影屏幕，最近距离 ≤34px）；单击=`SelectStandpointFromScene`→`SelectSlot`→`SelectCharacter`+`NotifySelectRowClicked`。双击判定用引擎官方双击事件（`PlayerInput->GetKeyState(LeftMouseButton)->EventCounts[IE_DoubleClick]`——`SceneViewport::OnMouseButtonDoubleClick` 由 OS `WM_LBUTTONDBLCLK` 转入，与原版 `MOUSE->LButtonDoubleClick()` 同源；`UInputSettings::DoubleClickTime` 内二次按下亦合成）：仅命中当前 motion 选中席 → 锁存 `PendingEnterSeat`（原版 `m_pDoublcClickedPlayer` + `SetDisablePick(TRUE)`：锁存期间忽略拾取与面板按钮），Tick 在该席到达 `AfterStop` 时 `Flow->EnterWorld()`（原版 `Motion_SelAfterstop` → `SendMsgGetChannelInfo`）；双击其他席忽略。日志 `SELECT: bone pick single click seat N` / `double click seat N -> pending enter (state=…)` / `double-clicked seat N reached AfterStop -> enter world`。
**LXJ-782/LXJ-784 朝向**：LXJ-784 按 orig5 对 103 几何 PnP 反解真相机（eye 1857.5,-935.3,359.9 / yaw -68.33 / pitch -15.00 / 垂直 FOV 28.92° = HFOV 44.84°@16:10，MaintainXFOV；`Tools/build_creation_scene.py` `SELECT_CAMERA_*`、`Tools/select_scene_check.py`），再在真相机下重拟五席 yaw：seat0 186.7（offset 102.1）、seat1 186.2/-173.8（-9.8）、seat2 194.0（170.7）、seat3 138.5（281.6/35.6）、seat4 195.3（-3.4，clip m257），seat4 站位 (2240,-1960)。PIE/Shipping 对 orig5 SIFT 残差中位 0.35 px、scale 0.9932（=1434×894→1440×900 的比例）。
**LXJ-785/786 站位接触审计门禁 + 约束拟合（`Tools/stage_contacts.py` / `audit_stage_contacts.py` / `fit_select_seats.py`）**：LXJ-786 把五席全部按直接残差重核（seat0 27.68→12.22、seat2 21.73→20.17、seat1 15.11、seat3 31.70=背对柱面朝向、seat4 9.66 px）并按坐垫斑块锚定；R4 改斑块后见上。
**LXJ-788 精度复核（报告 `Docs/reports/LXJ-788-select-seat-precision-audit.md`）**：LXJ-786 的残差口径把关节绕原点统一缩放、ActorZ 固定——等于允许角色悬浮/入地凑关键点（旧 s：seat0 0.88 浮 11.5 cm、seat3 0.93 浮 6.6 cm、seat4 0.91 浮 9.1 cm）。按游戏真实语义（`HeightScale()=0.9+Height*0.2`：只纵向拉伸 z 且 `SelectSeatActorZ×HeightScale`）改正 `fit_select_seats.py`
`landmark_rms` 后，现 C++ 五席残差 seat0 **10.17** / seat1 **15.07** / seat2 **13.51** / seat3 **29.40** / seat4 **11.84** px（HeightScale 1.05/1.01/1.10/1.07/1.10）；自由平移 ±12 cm 只换 ≤1.5 px（seat0 −9 cm→9.99、seat1 −3→15.04、seat4 +6,−9→10.37），seat2 约束拟合 (2268.2,−1701.4) 12.87（−0.64 px），seat3 关键点想去的方向是大柱（不可行；yaw 142 vs 162 差 1.6 px，取柱面法线 162）。
结论：五席位置/朝向已在约束最优（无实质误差），剩余 10–29 px 来自参考名册角色身高/体型（拟合 HeightScale 1.01–1.10）与重甲/抱胸人物上手工 2D 关键点标注噪声（如 seat3 L Hand 65 px、Toe0 37–50 px），不改 C++ 值；接触审计 `--frames 3` PASS（rigid=0 floor_sunk=0 floating=0 rest_edges=694）。
- 审计：默认体型（HeightScale/BuildScale 1.0）蒙皮网格（`Saved/scratch/seat_anim/seated_{male,female}.gltf`）× 固定源 103 几何三角形
  严格相交（XY 40 cm 网格加速），几何自分类：地面 = `103_floor00` 大水平四边形 z=0.0464；软坐垫 = 103_daco01/103_light00 蓝布凳
  （板 50.48/布 50.85，10 张凳坐面凸包）；其余全为刚性面（桌面 87.0、桌裙 79.2–87、大柱西面 x≈2334–2346 等）。103 网格是双面壳，法线朝向不参与判定。
- 规则：**R1** 刚性穿透深度 停留态（Before/AfterStop）> `REST_TOL` 3.5 cm、过渡 After/Back > `REST_TOL_TRANS` 10.0 cm = VIOLATION
  （水平面取面下方端点竖直深度；其余面取 `min(|到面距离|, 三角顶 z − 端点 z)`）。实测搭桌手掌沉 1.1–2.5 cm、过渡衣摆扫桌下横档 8.9 cm
  属固定源自带的休息/扫掠接触（记 `rest_edges`）；**R2** 地面：停留态最低顶点 ≥ 地面−1.0 cm（After/Back 过渡穿地 ≤5.2 cm 为固定源动画数据，只 NOTE）；
  **R3** 支撑：停留态最低顶点在地面+1.5 cm 内或凳布顶 50.85±2.0 cm 内（`KNOWN_FLOAT`=seat4 女 w001/w256 +9.3 cm 固定源根部差）；
  **R4** 凳锚定（LXJ-786 起）：**坐垫接触斑块**——Before 循环里坐垫层（凳布顶 −14/+8 cm）至少 20 个网格顶点落在 103 凳坐面凸包上（`margin > -2`）且其质心在凸包内 ≥1 cm；根位本身允许偏离凳心（坐姿把骨盆偏出根 ~7–14 cm）。
- 门禁：`py Tools/audit_stage_contacts.py --frames 3` 期望 `STAGE_CONTACTS: PASS seats=5 clips=40 frames=120 rigid=0 floor_sunk=0 floating=0 …`；
  已接 `Tools/preflight.py` 第 6 道门（`contacts`，静默行含 `contacts 0`）；`--all` 全帧证据（2910 帧）；`--info` 逐席逐态。
- 根高：`SelectSeatActorZ` 凳席与站姿共用鞋底根 `(女 95.9 / 男 94.1)×HeightScale`（坐姿鞋底在根下 0.939–0.967 m → 脚落地面；
  站凳 AfterStop m292/m300 0.425–0.459 m → 落凳布顶 50.85±0.9 cm），地席仍 101.3/111.5；旧 `50.85+8+34.2H` 已废。
- 约束拟合：`Tools/fit_select_seats.py --seats <n> [--warm x,y,yawm,yawf]`：目标 = **直接** orig5 关键点残差（体型 scale 0.85–1.15 自由 +
  最优循环帧；**不要用二维相似残差**——自由平移/缩放会把位置移动抵消掉，LXJ-785 实测会让 seat3 沿相机射线漂 30 cm）+ 8×深穿透边数 +
  0.8×超出深度和 + 6×凳凸包外 cm + 0.004×(位移+转角)；约束帧 Before 7 相位/After 5/AfterStop 2/Back 7，有界 Powell + 坐标精修 +
  **切割平面**（`scan_all` 全帧扫描，漏掉的窄峰帧加回约束集再精修）；改完必须 `audit_stage_contacts.py --all` 归零。
动画用 `py Tools/prepare_seated_anims.py`（CN2025 创建骨架 `m_body01`/`w_hair01`）导出 53 clip（男 27 / 女 26，含 LXJ-784 的 seat4 家族 m257/m258/m001/m256（女 w 同号）+ 保留的候选 m041/m037/w041/w037），
关闭 GUI 编辑器后用 `bash Tools/build_seated_anims.sh`（官方 `UnrealEditor-Cmd -run=pythonscript`）导入
`/Game/Moxiang/Skeletal/Seated/AnimCN`（`AlwaysCook`），期望 `SEATED_IMPORT: PASS expected=53 missing=[] wrong_skeleton=[]`
（≤12 条 pilot 可用 `bash Tools/uepy.sh Saved/scratch/lxj770_pilot_import.py` 在运行中编辑器先验）。legacy
`23000,m_hand01,27000` 导出的同名坐姿绑定到 `SK_CreationBase` 会扭曲；`m041/w041`（以及保留的 m037/w037）同样必须用新 tracked 导出。
验收 `bash Tools/uepy.sh Tools/select_char_check.py`：空名册 `PASS seats=0 roster=0 actors=0`，5 名册
`SELECT_CHAR: PASS seats=5 roster=5 actors=15 names=女甲,男乙,男丙,男丁,女戊 materials=40/40`（每席 INFO 行 `clip=` 实际播放 / `expected=` 该状态基态循环）；
PIE 证据（LXJ-781 口径：到达全 Before）`Saved/Screenshots/LXJ781_pie_select_arrival.png`（到达：w290/m294/m298/m302）、`LXJ781_pie_select_row1.png`（点行1→w291→w292）、
`LXJ781_pie_select_row2.png`（点行2→w293→w290 / m295→m296）、`Saved/scratch/lxj781/check_*.txt`；脚本 `py Saved/scratch/lxj781_pie_state.py`。
（历史：`LXJ770_pie_initial.png` 等为 LXJ-770 旧语义图，选中席初始即 AfterStop——已被 LXJ-781 取代。）

**选角/登录/建角底条（LXJ-784）**：底条 = 纯底纹 `T_LoginBarBottom`（login_bar_bm_1024.tif，无徽标）整宽平铺（tile 原点 -816，anchor 0.5..1 (x)、偏移 -1536/-2560）+ 徽标 `T_LoginBarBottomLogo` 1:1 居中贴图（非平铺，anchor (0.5,1)、alignment (0.5,1)、pos (0,0)、1024×128）；顶条单贴图 `T_LoginBarTop` 平铺。依据 orig5/参考 01/07：白色 logo 列 423..523/793..1034 = 贴图 214..315/585..826 + 208，左缘 0..208 匹配纯底纹尾巴 816..1024；旧把徽标贴图整宽平铺会让贴图右缘（eyasoft 尾）卷到屏幕 x0..10 出现白字（LXJ-777 回归，三屏都有）。

**TIF alpha / TGA-DDS（LXJ-484..486）**：固定 renderer 的 TIF alpha flag `0x10000000` 经
`FUN_6400ac40`（BeginAlphaMeshObject）走 **alpha test + alpha blend**（`ALPHATESTENABLE=1`）；
阈值 `ALPHAREF=200`/`ALPHAFUNC=5`（GREATER）在 renderer 构造 `0x64010108` + setter `FUN_6400c530`
（vtable `+0x140`）+ init/reset `FUN_6400d3a0`（LXJ-485 定位）。新 `M_Map17_Masked` 的 Masked + clip `200/255`
与 test 方向一致，但客户端额外的 alpha blend 未复刻；客户端对所有 TIF diffuse 材质都加此 flag。**LXJ-486 已把
masked 判据改为 STM 源名 `.tif/.TIF`：13 个 resolved TIF 槽全部 masked（46/103/104 已从 base 改 masked，MIC parent 读回）；
TGA 槽保持 base。blend 仍未复刻。**
91 个 `.tga` 槽走 TGA 分支的 DDS loader `FUN_64010fc0`（直读 DDS 行、无 V 翻转），当前 plan 全 DDS + raw；
`FUN_64010990` 的 vtable `+0x50` 是 d3d8 的 `IDirect3DDevice8::CreateTexture`（不是内部创建，无第二处翻行）。
旧参考源码“该 flag 关 alpha test”与固定 DLL 不一致，以固定 DLL 为准。详见 `MAP-TEXTURE-V-TRUTH-17.md` §6/§7/§8。

```powershell
py Tools\replica_map_objects.py --verify-inputs    # INPUTS: PASS / PLACED: 121 / MODELS: 10 / MATERIALS: 21 / APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9 / Z_RULE: HFL - CONTACT_OFFSET - SINK / FLAGS_Z_OVERRIDDEN_ROWS: 9 / CONTACT_OFFSET_ROWS: 94 / BAMBOO_SINK_ROWS: 68 / GRASS_SINK_ROWS: 27 / TRUNK_CONTACT_CHECK: PASS / ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T) / YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121 / SHADOW_OFF_ROWS: 116 / SHADOW_ON_ROWS: 5
py Tools\replica_map_objects.py --convert          # CONVERT: PASS（10 glTF）
py Tools\replica_map_objects.py --verify           # RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
# 约定/几何改变时：'{"mode":"reimport"}' 同路径 replace_existing 重导 10 mesh 并重绑槽；
# verify_assets 现在有局部 bounds 守卫，stale X/Z mesh 会报 "local bounds ... (stale import / wrong handedness?)"
'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
# 全量：关 GUI 编辑器后 UnrealEditor-Cmd.exe -run=pythonscript -script=Tools\replica_map_objects.py
#   → MESH_ASSETS: 10/10 / MIC_ASSETS: 21/21 / ASSETS_BUILD: PASS（重跑 ASSETS_RERUN_CHANGED: 0）
'{"mode":"build"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # PROP_ACTORS: 121 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286（collision 前；最终 287）/ OBJECTS_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # SHADOW_MISMATCH: 0 / OBJECTS_VERIFY: PASS
```

**Map 域 CHR 特效（LXJ-471，2026-12-16）**：`Tools/replica_map_fx.py`。10 `fire.chr` × 3 交叉卡 + 2 `titan_smoke.chr` × 1
= 32 actor；7 个新资产在 `/Game/Replica/Map/17_Objects/FX`（`M_Map17_Fire` + 3 个 `MI_Map17_Fire_Card{0,1,2}` 的 Phase 0/0.37/0.71、
`M_Map17_Smoke`、2 个卡片 `SM_Map17_{Fire,Smoke}Card`），贴图用 `/Game/Replica/Textures/Map/{skull_flame01,smoke}__dds`；
7 ≤12 → 运行中 GUI 编辑器官方 API 直接建（不关编辑器）。4 个 `Map_17_*` 只做调研记录（不摆，语义未证明）。
注意卡片 glTF 的 UV：底边 V=0、顶边 V=1（glTF 导入不翻 V；旧 OBJ 卡片经 OBJ 导入翻过 V）。

```powershell
py Tools\replica_map_fx.py --verify-inputs    # INPUTS: PASS / FIRE_ROWS: 10 / SMOKE_ROWS: 2 / FX_ACTORS: 32 / MAP17_SCATTER_NOT_PLACED: 4
py Tools\replica_map_fx.py --convert          # GLTF_WRITTEN: 2 / CONVERT: PASS
py Tools\replica_map_fx.py --verify           # RERUN_CHANGED: 0 / FX_PLAN_VERIFY: PASS
'{"mode":"build"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py   # FX_BUILD: PASS / 32 actor / 282 total
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py   # FX_VERIFY: PASS（RERUN_CHANGED: 0）
```

**Map 域世界烘焙植被散布（LXJ-472，2026-12-16）**：`Tools/replica_map_scatter.py`。4 个 `Map_17_*` 不是运行时散布：
MOD chunk 顶点已是客户端世界坐标（195 块 bbox 中心−`NODE_TM` translation ≤284 cm；再套一次 `NODE_TM` 至少移动 9,124 cm），
实例 19/16/20/23 = 78 棵（灌木 1 chunk/棵、树 4 chunk/棵），4 行 `GX_OBJECT` translation 0/rotation identity/scale 1 →
**4 个世界坐标 `StaticMesh` + 4 个原点 identity actor**。glTF 不套 `NODE_TM`、不镜像 X、不减 global-min 高度：
`(clientX, clientY, −clientZ)×0.01`、三角 `a,c,b`、UV `(u,1−v)`；18 槽绑 9 个 MIC（LXJ-472 复用已有 5 个；LXJ-473 起
greenbush/greentree 8 槽改绑新增的 `MI_pfefab_tree_leaves_{6..9}`，diffuse 着色；不新建贴图）。法线/绕序自洽性 100%、
与 LXJ-470 同模树 Kabsch proper det=+1 rms=0.00（LXJ-473 核查，未漏镜像）。
4 个新 mesh 在 `/Game/Replica/Map/17_Objects/Scatter/Meshes/{map_17_greenbush,map_17_greentree,map_17_redbush,map_17_redtree}`，
actor 标签 `MX_SCATTER_<stem>`；关卡 106+23+121+32+4 = 286，LXJ-480 加 1 个 PlayerStart = **287 actor**。资料/证明/盲区见 [`MAP-SCATTER-17.md`](MAP-SCATTER-17.md)。
4/4 行带 `EFFECT(0x2)` → LXJ-475 起 4 个 actor 的 `CastShadow=false`（客户端 `DisableSendShadow`）。

```powershell
py Tools\replica_map_scatter.py --verify-inputs    # INPUTS: PASS / MODELS: 4 / CHUNKS: 195 / INSTANCES: 78 / WORLD_BAKED: PASS / SHADOW_OFF: 4 / SHADOW_ON: 0
py Tools\replica_map_scatter.py --convert          # GLTF_WRITTEN: 4 / CONVERT: PASS
py Tools\replica_map_scatter.py --verify           # RERUN_CHANGED: 0 / SCATTER_PLAN_VERIFY: PASS
'{"mode":"build"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py   # SCATTER_BUILD: PASS / 4 mesh + 4 actor（最终 287 = scatter 前 286 + PlayerStart）
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py   # SCATTER_SHADOW_OFF: 4 / SHADOW_MISMATCH: 0 / SCATTER_VERIFY: PASS（RERUN_CHANGED: 0）
```

**19 号图 GX_OBJECT `.chr` 摆件（LXJ-760，2026-12-31）**：`Tools/replica_map19_objects.py`（`--map 19` 专用，17 工具不动）。
19.map 的 20 条 `GX_OBJECT` 全是 `.chr`：`hwalo01.chr`×4（`hwalo01.mod` 火盆 `okmunkwan_wharo01` + 火焰卡 `pf00` / `skull_flame01`）、
`19_water.chr`×3（40 m 水面）、`b_grass_01.chr`×1（7 草片）、`bandi.chr`×12（`bandi-light02.mod` 2 荧光片）。固定输入 16 个
（4 chr + 4 mod + 4 anm + `19.map` + `19.hfl` + `map_objects.jsonl` + `assets.jsonl`）。MOD 解码用 `replica_model_gltf.parse_mod`
（b_grass_01/bandi 是 billboard 面片 `mesh_flag&0xF0=0x30` 无 normals，`export_mod_gltf.parse` 读不了）；glTF 自建但约定同 17
（`glTF=(-clientX,y,z)×0.01`、X 镜像三角 `a,c,b`、TIF `1-v` / TGA raw、按 `dwMtlIndex` 对材质），**不套 NODE_TM、不 bake base**
（顶点已是模型空间 bind 姿态；`export_mod_gltf.needs_chunk_transform` 对 b_grass Plane16 会误判重套，本工具不调用）；
与 `export_mod_gltf.build_gltf(bake_base=False)` 对 hwalo01/19_water 输出逐字节等价（`EXPORTER_EQUIVALENCE: PASS`）。
**摆放用客户端规则**（`GXObject.cpp:390`）：`flags & 0x4 (APPLY_HFIELD)`（5 行）→ z=HFL，否则表 y（15 行）；yaw=`(180−deg(angle))%360`；
`cast_shadow = not (flags & 0x2 EFFECT)`（12 关 / 8 开）；标签 `MX_OBJ_<chr stem>_<row:03d>`。贴图身份同客户端 TIF 规则
（`.tif`→`__tif`+masked：`n_grass_001/002`；`.tga`→dds+base）；`skull_flame01` 绑 `M_Map19_Fire`（17 `M_Map17_Fire` 配方 +
LXJ-530 的 `(uv−min)/span` 原 UV 子区重映射，因 MOD 卡的 UV 只覆盖 4×2 图集一格）。10 资产（4 mesh + 5 MIC + 1 材质）≤12 在运行中编辑器建；
`M1.MAP19.SCENE` 关卡 29 mesh + 3 scaffold + 20 props = **52 actor**（`replica_map_verify.py` `MAP_CONFIGS["19"]["expected_level_prop_actors"]=20`）。
**ANM 动画（LXJ-761 part 1/2 + LXJ-762 part 2/2）**：`bake_anim()`（`prepare()` 调）写 `Saved/ReplicaMapObjects/19/anim_plan.json` + `anim/*.png`：
`T_Map19_WaterWave` 36×100（`R=(dz+32)/64×255`，dz=ANM.y−MOD.y cm）、`T_Map19_BandiPathA/B` 2×450（16-bit：A R,G=dx hi/lo、B,A=dz hi/lo；B R,G=dy hi/lo；delta=pos key−帧 0）、
`T_Map19_GrassSway` 448×80（X=quad*64+k 列 `lerp(du_left,du_right,k/63)`、Y=帧 0..79；`R=du/0.0625×255`，du=ANM.u−f0 ∈ [0, 0.05906]，底顶点/dv 不动，f79==f0；TC_HDR/no-mips/sRGB 关/双线性）；
`--convert` 打印 `ANIM_TEXTURES: 4` 与 `ANIM_MATCH: PASS (flame_uv_order 16/16, water_vertices 36x100, bandi_keys 2x450, grass_keys 7x80)`。glTF 加 `TEXCOORD_1`（19_water 顶点索引 / bandi quad 0/1 / b_grass_01 `quad*64+{0 左,63 右}`、v=1 顶 0 底），
`mesh_imports.json` 记 glTF sha，变了才原地重导（`replace_existing=True`）。材质：`sheet_uv` 行序 `row=(rows−1−row_fmod)/rows`
（ANM `pf00` 帧 0..3 = v 高半、4..7 低半、8..15 重复；`fire_row_order_ok` 图遍历检查）；`M_Map19_WaterWave`（Base 同款 + WPO z=`R*64−32`）、
`M_Map19_BandiPath`（+ 16-bit 解码 → 局部 `(−dx, dz, dy)` → `MaterialExpressionTransform` Local→World → WPO）、
`M_Map19_GrassSway`（masked 克隆 `M_Map19_Masked`：BaseTex→BaseColor+OpacityMask，clip 200/255，Roughness 0.8，two_sided；BaseTex 的 UVs = `TexCoord0 + (R×0.0625×TexCoord1.y, 0)`，
采样 `((TexCoord1.x+0.5)/448,(frame+0.5)/80)`，`frame=fmod(floor(Time*30),80)`；`grass_master_ok` 读回）；`MI_19_water`/`MI_ban`/`MI_n_grass_001`/`MI_n_grass_002` 父改它们，`MI_19_gate` 不变；
`verify` 增 `ANIM_TEXTURES 4/4 / ANIM_MASTERS 3/3 / UV1 PASS (b_grass_01 28 pairs / 19_water 36 verts / bandi 2 quads / hwalo01 channels=1) / REGISTRY expected=17`。
盲区：草逐像素双线性（`du(TexCoord1.x)×TexCoord1.y`）vs 客户端逐三角线性，偏差 ≤ 0.0075 UV（Plane05，~1.6% 片宽）；草埋地只能读回（地下机位很暗）。

```powershell
py Tools\replica_map19_objects.py --verify-inputs   # INPUTS: PASS / OBJECT_ROWS: 20 / MODELS: 4 / TEXTURES: 6 (MIC=5 MATERIAL=1) / APPLY_HFIELD_ROWS: 5
py Tools\replica_map19_objects.py --convert         # CONVERT: PASS / EXPORTER_EQUIVALENCE: PASS / UV1: 3 / ANIM_TEXTURES: 4 / ANIM_MATCH: PASS (… grass_keys 7x80)
py Tools\replica_map19_objects.py --verify          # OBJECTS_PLAN_VERIFY: PASS（RERUN_CHANGED: 0 / ANIM_ON_DISK: 4/4）
'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_objects.py   # ASSETS_BUILD: PASS（17 资产；LXJ-761 3 贴图 + 2 母材质 + 火焰重建 + 4 网格重导；LXJ-762 草贴图 + 草母材质 + 2 MIC 改父）
'{"mode":"build"}' | Set-Content Saved\ReplicaMapObjects\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_objects.py   # OBJECTS_BUILD: PASS / LEVEL_TOTAL_ACTORS: 52
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_objects.py   # OBJECTS_VERIFY: PASS（ANIM_TEXTURES 4/4 / ANIM_MASTERS 3/3 / UV1 PASS / REGISTRY 17/17）
```

**重跑 `replica_map_import.py` 的 `mode_level` 会清空关卡 actor**（只剩 106 mesh + 3 scaffold），之后必须再跑
`replica_map_lighting.py` + `replica_map_objects.py` + `replica_map_fx.py` + `replica_map_scatter.py` 的 `{"mode":"build"}`，
**最后必须再跑 `replica_map_collision.py` 的 `{"mode":"build"}`**（补 PlayerStart + complex collision）；
`replica_map_verify.py --level` 期望 `LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCATTER: 4 /
LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_PLAYERSTART: 1`（287 total）。

**17 号图碰撞 / PlayerStart（LXJ-480，2026-12-16）**：`Tools/replica_map_collision.py`。STM collision blob 是
1,564 个包围体（212,708 B；box/sphere/cylinder，无三角），固定 17 没有 `.col`；不能拿包围盒做玩家碰撞。
walkable 用旧 main-map 的 `CTF_USE_COMPLEX_AS_SIMPLE`（106 STM 桶 + terrain，组件 `QUERY_AND_PHYSICS/BlockAll`）。
`MX_PLAYERSTART` 在 `(8950,-6200,3875)` yaw 0；pilot/实测玩家落到 3766.1、`MOVE_WALKING`、`IsFalling=False`，
一次前进输入 +0.1782 cm。数据模式 `--verify-inputs/--convert/--verify`；UE 模式 `{"mode":"build"/"verify"}`；
PIE 模式 `{"mode":"pie-check"/"pie-walk"}`（StartPIE 后）。详见 [`MAP-COLLISION-17.md`](MAP-COLLISION-17.md)。

---

## 2. 标准动作（复制即用）

> ①–④ 是旧 OBJ / 旧研究中间文件管线（`stm_exact/` 等已不存在，2026-12-15 起不可重跑），只作历史参照；
> 当前 17 号图的新数据侧与 UE 导入见 §1b（LXJ-465/466）。

**① 改建筑桶**

```powershell
python Tools/build_map_obj.py --map 17        # 重建全部桶（约 3 分钟）
```

然后在编辑器里（MCP `run_python`）：

```python
import sys
sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
src = open(r"C:/Users/tk/Desktop/lingxujie/Tools/reimport_bucket.py", encoding="utf-8").read()
ns = {"__name__": "reimport_bucket_tool"}
exec(compile(src, "reimport_bucket.py", "exec"), ns)
ns["run_inside_editor"]("jp_light00")     # 桶名即可
```

**② 改摆件**（先清空再重放，否则会翻倍成 242 个）

```python
# 编辑器内
import sys, importlib, unreal
sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import place_objects as po; importlib.reload(po)
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in list(sub.get_all_level_actors()):
    if a.get_actor_label().startswith("MX_OBJ_"):
        sub.destroy_actor(a)
po.imports_left = 400
po.place_all()
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
```

期望：`objects: 121 of 137 placed`、544 个槽、坏槽 0。
摆件贴图/材质与建筑共用 `/Game/Moxiang/Props`，**不要整目录删**（94 个建筑槽指向它）。

`place_all()` 的 z = `surface_height()`（高度场，= 客户端 APPLY_HFIELD = Nanite 渲染面），
草再沉 20 cm、竹子再沉 15 cm（遮住卡片水平底边、竹竿平底盖；第 270 节）。
**不要用射线量地面**（打中的是碰撞回退网格）。改完**必须**用下面的场景体检确认没有“埋没”的摆件。

**②b 一键场景体检（新，2026-11-29）**

```python
# 编辑器内
src = open(r"C:/Users/tk/Desktop/lingxujie/Tools/audit_scene.py", encoding="utf-8").read()
exec(compile(src, "audit_scene.py", "exec"), {"__name__": "audit_scene"})
```

期望最后一行：`RESULT: PASS`（actors 288、桶 96、摆件 121/121、空槽 0、隐藏 0、埋没 0）。
它检查的正是这一轮踩过的四类坑：缺/多摆件、WorldGrid 槽、masked 该抠没抠、整棵道具被埋。

改了 `combine_leaf_cards.py` 的输出后，贴图资产靠 mtime 签名自动重导（`Saved/object_import.json`
的 `texture:` 键）；若仍看到旧图，删掉对应贴图资产再跑一次。

**②c 改火焰 / 烟（2026-11-29 起有脚本，别再手改材质）**

```powershell
powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Saved\scratch\fx_smoke.py
```

`Saved\scratch\fx_smoke.py` 只有一句：`import build_fx; build_fx.run(...)`。
`Tools/build_fx.py` 是火/烟的唯一来源：它读 `map_objects.csv` 的 `.chr` 行，
**原位重建** `M_FireSubUV` / `M_SmokeCard` 的节点图，再按标签重摆 30 张火焰卡 + 2 张烟卡。
期望日志：`M_FireSubUV rebuilt ... emissive x1.60`、`brazier fires: 30 cards on 10 points`、
`smoke: 2 cards`、`level saved`。

| 要改什么 | 改 `build_fx.py` 里哪个常数 |
| --- | --- |
| 火太亮/太暗 | `FIRE_EMISSIVE`（>2 就截顶变白） |
| 火太大/太小 | `FIRE_CARD_SIZES`（宽, 高），**高必须是宽的 2 倍** |
| 火苗高低 | `FIRE_CARD_LIFT_CM`（卡底边离表格 y 多高；0 = 从盆口里长出来） |
| 烟浓度 / 大小 | `SMOKE_OPACITY`、`SMOKE_CARD_CM`、`SMOKE_EMISSIVE` |

**选贴图的唯一依据**：`.chr → .mod` 里的材质名（`fire.mod` → `skull_flame01.tga`，
`titan_smoke.mod` → `smoke.tga`）。同名文件（如 `102_flame.mod`）是别的特效，不要拿来顶。

体检（读材质图里的常数，不是读脚本）：

```powershell
powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Tools\audit_fx.py
# 期望 RESULT: PASS，constants=[8.0, 4.0, 2.0, 1.6]（火）/ [6.0, 8.0, 4.0, 6.0, 0.5]（烟）
```

**③ 改完必跑审计**

```powershell
python Tools/audit_data.py
```

期望输出（四项都正常）：

```
textures        : 85 total, 18 atlas-like, 67 tiling-like
NO_V_FLIP       : ['jp_light00', 'n_grass_002']
V-flip exemption: all keep the data V
ground bake     : index/atlas/macro/shade all present
props in data   : 125 .mod, 12 .chr (effects)
```

**④ 截图 + 还原视口**（每次都要，否则人会看到奇怪视角）

```powershell
powershell -ExecutionPolicy Bypass -File Tools\RebuildInEditor.ps1 `
    -Script Tools\reset_view.py -TimeoutSeconds 60 -WaitPattern 'VIEW: camera now'
# 期望：VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2
```

---

## 3. UV 翻转：受控白名单（唯一允许的"例外"）

> 这一节是旧 OBJ 管线的历史判据；旧研究中间文件已不存在。**不要照搬 `NO_V_FLIP` 两槽列表**：LXJ-482/483 已用固定
> CN2025 客户端 TIF loader 证明 `.tif` 槽统一需要 TIF + `1-raw`，见 §1b 与 `MAP-TEXTURE-V-TRUTH-17.md`。

```python
# Tools/build_map_obj.py
NO_V_FLIP_REASONS = {
    "jp_light00":  "灯笼窗在翻 V 下变灰；A/B 渲染，commit fd5f964",
    "n_grass_002": "草簇在翻 V 下采到树皮；图集裁图验证，NEXT-SESSION 232",
}
```

- 默认**翻 V**（绝大多数贴图正确）；
- 新增条目必须：**人确认 + 写明理由 + 附证据**；
- **一次只加一张**，加完重导并截图。

**判断某张该不该豁免**（唯一可靠办法）：

```powershell
python Tools/check_atlas_v.py     # 产出 Saved/Screenshots/atlas_v_check.png
```

左列 = 默认翻 V 的样子，右列 = 豁免后的样子；**看哪列是"该有的东西"**（灯窗暖色 / 匾额字正 / 绿叶草）。

---

## 4. 定位"某处怪东西是谁"

不用让人找坐标，**直接读他的视口相机**，再按 ±500~700 cm 在源对象表里筛：

```python
loc, rot = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_level_viewport_camera_info()
```

然后在 `moxiang-study/stm_exact/17_*.obj` 里找该范围内的对象（名字就是 `# 17.stm object NNN <name>`）。

---

## 5. 已知结论（别再重新论证）

<!-- CLASS-REGISTER:BEGIN -->
| 类 | 结论（自动汇总） | 来源 |
| --- | --- | --- |
| 角色 | 结论**：角色能在广场里站直（160 cm）、8 个槽接对 4 张贴图、待机动画在播；缺的是脸 | NEXT-SESSION.md 第 277 节 |
| 角色外观 | 结论**：玩家默认外观 = `man.chx` 的 5 个基础部件 **+ 装备模型**；装备模型由 | NEXT-SESSION.md 第 279 节 |
| 角色换装 | 结论**：`ALXJCharacter` 现在用客户端原作的骨骼网格（袍 + 鞋 + 脸齐全），**PIE 里能正常出生、站住**。 | NEXT-SESSION.md 第 280 节 |
| frontend_camera | 结论：**“保证整款 3D 游戏一定完成”我给不了；对工程实现与原型垂直切片的可控里程碑有较高把握**。提高成功率的条件：先冻结原型垂直切片 MVP → 功能/性能验收 → 资产替换与来源清单 → 真人试玩迭代 → 再进入设计扩展；控制范围和里程碑，不把“像不像”或“全部内容一次做完”作为门槛。 | NEXT-SESSION.md 第 631 节 |
| 图集类贴图（n_grass_002） | 判据见 241 节的对照表（左列=默认翻 V，右列=豁免翻 V，看哪列是"该有的东西"）。 | NEXT-SESSION-217-253.md 第 232 节 |
<!-- CLASS-REGISTER:END -->

> **这个表是自动生成的**：在 `Docs/NEXT-SESSION.md`（或 `Docs/sessions/*.md`）里，
> 给某一类对象的小节标题加上 `[CLASS:类名]`，然后跑
> `python Tools/harvest_skill.py` —— 该类的结论就会被收进上面这张表。
> 只写**经过多轮验证、人确认过**的类；未验证的别加标记。

| 结论 | 依据 |
| --- | --- |
| 摆件 x/y = `map_objects.csv` 坐标（模型原点，不做水平居中）；**z = 高度场 `surface_height()` + 草 20 / 竹 15 cm 下沉** | 地形 Nanite 是全分辨率，高度场就是可见面；121/121 原点差 0.00 cm（第 259/270 节） |
| `APPLY_HFIELD` 位决定是否用高度场覆盖 y | `CoGXObject::SetPosition` 源码 |
| `baboo_04` 不乘 NODE_TM 缩放（否则 30 cm 竹竿变 97 cm 柱） | 第 147/259 节 A/B |
| `baboo_04` 的 6 个 chunk 顶点**已在模型空间摆好**（raw 中心≈NODE_TM 平移），不能再平移一次 | 包围盒 1028→326 cm（第 267 节） |
| `SM_Terrain` 的 Nanite 数据是 263,169 顶点；`get_num_vertices(0)` 报的是**碰撞回退** 2,069 | 第 270 节；射线量地面会差 30–90 cm |
| 贴图资产按源文件 mtime 重导；材质 blend 判定只做一次（否则每次 delete+create，旧槽变空） | 第 258 节；`basic_tree_04` 第 5 槽 |
| 桶材质体检：WorldGrid/空槽 = 0；manifest `masked: true` 的桶必须 MASKED | 第 260/261 节；`store_11` 白黑方板 |
| 地面是"高度场 + 逐格索引图集 + 顶点色"，**无格间混合** | `.am2` 为 0；`bake_ground.py` |
| 材质层 WPO **不能**做局部贴合（会拉伸同桶其它构件） | NEXT-SESSION 228 |
| 悬空/接缝在**原作里同样存在** | 人核对原作确认 |
| Nanite 网格上 WPO 可能完全不生效 | Gotchas #135 |

---

## 6. 交付前自检清单

- [ ] `py Tools/audit_data.py` 最后一行 `skill doc : matches FIXED_PAYLOAD_17`（旧四项检查已退役）
- [ ] 动了 17 号图固定载荷管线时：`py Tools\replica_map_convert.py --verify`（`STM_WINDING_NORMAL_AGREE >= 95%`）与 `MAP_IMPORT_VERIFY: PASS`；几何变更后重导 + 材质回绑 + 读回（见 §1b）
- [ ] 动了 17 号图材质/贴图：`bash Tools/uepy.sh Tools/replica_map_materials.py` → `MATERIAL_BIND: PASS`（`WORLDGRID: 0`、`SLOTS_OK: 105/105`、`ASSETS: expected=104 registry=104 extra=0`）
- [ ] 动了 17 号图灯光：`replica_map_lighting.py` `build`/`verify` → `LIGHTING_BUILD: PASS` / `LIGHTING_VERIFY: PASS`（17 灯、6 氛围、`LIGHTING_RERUN_CHANGED: 0`）；`replica_map_verify.py --level` → `LEVEL_SCAFFOLD_ACTORS: 23`
- [ ] 动了 17 号图摆件：`replica_map_objects.py` `verify` → `PROP_ACTORS: 121 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 287 / OBJECTS_VERIFY: PASS`（10 mesh、21 MIC、重跑 `OBJECTS_RERUN_CHANGED: 0`）；`replica_map_verify.py --level` → `LEVEL_PROPS: 121 / LEVEL_PLAYERSTART: 1`（最终 287）
- [ ] 动了摆件 z/朝向：`replica_map_objects.py --verify-inputs` → `Z_RULE: HFL - CONTACT_OFFSET - SINK / TRUNK_CONTACT_CHECK: PASS / ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T) / YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121`；`py Tools/verify_prop_yaw_maps.py` → `PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 ...`；改动 `CONTACT_OFFSET_CM` 或 yaw 规则要更新 `MAP-OBJECTS-17.md` §3/§8（103 道具见 `prepare_103_props.py --verify`）
- [ ] 动了坐标约定/导出器：先跑 `py Saved\scratch\audit_other_layers.py`（期望 `OTHER_LAYERS_AUDIT: PASS`）与 `Tools/verify_prop_yaw_maps.py`（`rotation_convention_proof.py` 仅历史，不作 yaw 证明）；STM/terrain/scatter 已是 Z 取反，MOD 是 X 取反；**不要只凭数学等价切 exporter**（LXJ-479 改了 Z 取反，草渲染改变已回退）
- [ ] 动了 17 号图 FX：`replica_map_fx.py` `build`/`verify` → `FX_ACTORS: 32 / LEVEL_TOTAL_ACTORS: 287 / FX_VERIFY: PASS`（2 材质、3 MIC、2 卡片、重跑 `FX_RERUN_CHANGED: 0`）；`replica_map_verify.py --level` → `LEVEL_FX: 32 / LEVEL_PLAYERSTART: 1`（最终 287）
- [ ] 动了 17 号图 `Map_17_*` 散布：`replica_map_scatter.py` `build`/`verify` → `SCATTER_ACTORS: 4 / SCATTER_SHADOW_OFF: 4 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 287 / SCATTER_VERIFY: PASS`（4 mesh、9 MIC；重跑 `SCATTER_RERUN_CHANGED: 0`）；`replica_map_verify.py --level` → `LEVEL_SCATTER: 4 / LEVEL_PLAYERSTART: 1`（最终 287）
- [ ] 动了 17 号图碰撞/PlayerStart：`replica_map_collision.py --verify-inputs/--verify` → `COLLISION_OBJECTS: 1563 / COLLISION_BLOB: bounding_volumes_only / INPUTS: PASS / COLLISION_VERIFY: PASS`；UE `{"mode":"build"/"verify"}` → `COLLISION_ASSETS: 107 / COLLISION_TRACE_BAD: 0 / PLAYERSTART_COUNT: 1 / COLLISION_VERIFY: PASS`；StartPIE 后 `{"mode":"pie-check"}` → `PIE_CHECK: PASS`（IsFalling False / MOVE_WALKING / capsule 90）；`{"mode":"pie-walk"}` 后位移 >0.05 cm；`replica_map_verify.py --level` → `LEVEL_PLAYERSTART: 1 / LEVEL_EXTRA_ACTORS: 0`（287）
- [ ] 动了叶卡颜色/slot MIC：`replica_map_objects.py` `verify` → `MIC_ASSETS: 21/21`；`replica_map_scatter.py` `verify` → `MICS: 9/9`；绿色层（greenbush/greentree/basic_tree_04/basic_bush_01/basic_grass_02）绑 `MI_pfefab_tree_leaves_{6..9}`/`MI_pfefab_grass_{4..6}`；bamboo `Bamboo_Branch_01/02/03` 槽绑 `MI_bamboo_branch_01/02/03`（全部 diffuse 作 BaseTex，`MI_pfefab_tree_leaves_9` 是 token）
- [ ] 编辑器内跑 `Tools/audit_scene.py`（先加载 `L_ReplicaMap17`，跑完恢复原关卡/相机；包装器 `Saved/scratch/lxj547_audit_map17.py`）→ `RESULT: PASS`（`actors: 287` / `MX_OBJ_ 121` / `props vs table: expected 121 actual 121 missing 0 extra 0` / 空槽 0 / 隐藏 0 / 被埋 0）；props 期望读 `Saved/ReplicaMap/17/map_objects.jsonl`、地面高度用 `replica_map_objects` 的固定 `17.hfl`（LXJ-547）；`masked`/`NO_V_FLIP` 在 17_arch 标签 0 匹配时走 `L_ReplicaMap17` 口径（LXJ-548）：`masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan)`（固定 `.tif/.TIF` 且已解析的 13 桶根材质 `BLEND_MASKED`；`test4.TIF` 未解析 flat 不计）与 `NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan)`（`jp_light00`/`n_grass_002` 桶 `BaseTex` 为 `__tif`）；`unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan)`（LXJ-553：`materials_plan` 的 `stm.rows master=flat` → `stm_material_096` 存在、槽 0 = `MI_unresolved`、根材质 `M_Map17_Flat` + `BLEND_OPAQUE`、无 `BaseTex`）；旧主图 `LingXuJie` 的 `17_arch` 分支实测 `actors: 307` / `MX_LZ_ 96` / `masked_expected=2 source=17_arch` / `checked=2 source=17_arch` → PASS（wrapper `Saved/scratch/lxj553_audit_legacy.py`）
- [ ] 96 个建筑桶 + 121 个摆件：**WorldGrid / 空材质槽 = 0**（纯色兜底桶单独列出来问人）
- [ ] 素材里 `masked: true` 的桶，材质必须是 MASKED（否则图集背景会渲染成白/黑方块）
- [ ] 视口已还原默认机位
- [ ] 关卡已保存（`LevelEditorSubsystem.save_current_level()`）
- [ ] `Docs/NEXT-SESSION.md` 新增一节：做了什么 / 怎么验证 / 下一步
- [ ] `git commit`，提交信息写清"改了什么 + 怎么验的"

---

## 7. 类目自动沉淀（不用手写这张表）

**当一类对象经过多轮改进、人确认合格后**，这样把它记进本技能文档：

```powershell
# 1. 在 NEXT-SESSION 里给那一节加标记（标题里带 [CLASS:类名]）
## 245. [CLASS:门窗类] 门窗的 UV 与合桶规则（2026-12-01）
...
结论：门窗一律默认翻 V，只有匾额类例外（已进白名单）。
...
# 2. 自动收进上表
python Tools/harvest_skill.py
# 3. 校验是否最新（可放进收尾清单）
python Tools/harvest_skill.py --check   # 期望: class register is up to date
```

规则：

- **只标记已验证、人确认过的类**；未验证的别加 `[CLASS:...]`；
- 每个类那段**必须有一行以「结论」「判据」或「规则」开头**——自动汇总只抓这种行；
- `harvest_skill.py --check` 已适合放进每块收尾（审计之后跑一次）。

---

## 8. 设相机：只用关键字，不许用位置参数

```python
# 对
unreal.Rotator(pitch=-2.0, yaw=0.0, roll=0.0)
# 错（会朝天空）：unreal.Rotator(-2.0, 0.0, 0.0) 实际是 roll=-2, pitch=0, yaw=0
```

临时机位截完图，**必须**跑 `Tools/reset_view.py` 还原（见 AGENTS.md 3b）。
`reset_view.py` 用的是关键字，所以它是安全的样板。

---

## 9. 崩溃后的恢复顺序（2026-11-29 事故总结，务必按此顺序）

```
第 1 步：看 actor 的 mesh / material 是否为空
         for a in MX_LZ_* / MX_OBJ_*: 检查 StaticMesh 与 get_num_materials()
         · 网格为空 → build_map_obj.py 重导 + 赋回 actor
         · 材质槽是 WorldGridMaterial → 见第 2 步
第 2 步：摆件材质
         用 place_objects._material_table()（.mod → 贴图）
         → _ensure_texture_material(贴图) 生成材质
         → 然后【重跑 place_all()】让管线统一赋材质（比手工补槽位稳）
第 3 步：植被镂空不对
         先确认贴图资产里真的有点 alpha：源 TIF 的第 4 通道 → Saved/converted_textures/<stem>.png 是 RGBA
         → 删掉贴图资产 + 删掉材质 → _ensure_texture_asset + _ensure_texture_material 重建（MASKED，阈值 200/255）
         → 不要用亮度当遮罩（会过度抠图）；也不要沿用旧的 RGB 导入资产（alpha 丢了，叶卡变实心矩形）
第 4 步：只有在以上都排除后才考虑清 DerivedDataCache
```

## 10. 不要在编辑器里用 Python 打开重型资产编辑器

```python
# ❌ 会让编辑器崩溃（本次事故根源）
unreal.AssetEditorSubsystem().open_editor_for_assets([niagara_system])
unreal.AssetEditorSubsystem().open_editor_for_assets([blueprint])
```

需要打开 Niagara / 蓝图 / 材质实例编辑器时：**用 UI 双击，或让人来点**。
脚本只做资产读写（load/save/import/赋材质），不打开编辑器界面。

---

## 11. 这一轮（2026-11-29）真正学到的（下次直接用）

### 先量后改

每个"看着不对"都先换成可复现的数字（gap / 包围盒 / 槽数 / 埋没高度），改完用**同一段脚本**复测。
这一轮靠它定位了：草浮 4–88 cm、竹子偏 2.8 m、baboo_04 包围盒 1028 cm、
`store_11` 39% 透明却被建成 OPAQUE、`basic_tree_04` 第 5 槽永远空。

### 摆件三条

1. **x/y = 表格坐标**（模型原点），不做水平居中；
2. **z = `surface_height()` 高度场**（客户端 APPLY_HFIELD，也是 Nanite 渲染面）；
3. **草**再沉 20 cm、**竹子**再沉 15 cm —— 遮住卡片水平的底边和竹竿封闭的平底盖。

> ⚠️ 不要用 `line_trace` 去量地面：打中的是**碰撞回退网格**（2069 顶点），和渲染面差 30–90 cm。
> 这一条是 263–266 节踩过的坑，第 270 节已更正。

### 导出器两条

1. `baboo_04` **不乘 NODE_TM 缩放**（30 cm 竹竿会变 97 cm 柱）；
2. **顶点已经摆好时不要再平移**：raw 中心 ≈ NODE_TM 平移（差 <10 cm）→ 跳过平移，
   否则偏移翻倍（baboo_04 的竹竿跑到 ±3 m，还孤立一根）。

### 贴图 / 材质

- 贴图资产按**源文件 mtime 签名**重导（`Saved/object_import.json` 的 `texture:` 键）；
- 材质 blend 判定**只做一次**，否则"创建 MASKED / 检查 OPAQUE"永远不一致 → 每次 delete+create →
  指向旧材质的槽变空；
- **删材质资产 = 留空槽**，删之前先想好怎么重建；
- 素材 manifest 里 `masked: true` 的桶必须 MASKED（`store_11` 就是 OPAQUE 漏了，露出一排白/黑方板）。

### 桶材质

先体检 `WorldGrid / 空槽 / 纯色兜底`，再用 `place_objects._ensure_texture_material(texture, "building")`
重建、组件 override 和网格默认槽**都写一遍**。不要整目录删 `/Game/Moxiang/Props`
（94 个建筑槽指向它）。

### 地形

`SM_Terrain` 的 **Nanite 数据是全分辨率**（263,169 顶点 / 524,288 三角），
`get_num_vertices(0)` / `get_num_triangles(0)` 报的是**碰撞回退**（2,069 / 4,080）。
所以：**贴地用高度场 `surface_height()`**，不要用射线 —— 射线打的是回退网格，差 30–90 cm。
量地形先同时看 `get_num_nanite_vertices()` 与 `get_num_vertices(0)`。

### 特效（火 / 烟）

1. **先确认贴图**：`.chr → .mod` 的材质名。名字相近的文件（`102_flame.mod`）是别的特效，
   拿错会得到完全不同的颜色（火盆曾经整片白绿，就是用了 `102_flame.dds`）。
2. **精灵表的格子是按格切的**，不是按整张切：`64×128` 的帧塞进 `60×60` 的方片，
   横向会被拉宽 1.8 倍 —— 火舌变圆团。**卡片高 = 宽 × (cell_h / cell_w)**。
3. **加色混合下 emissive > 2 一定截顶**：贴图核心本来就是近白色，乘大了只会得到白团。
4. **量尺寸用 `.mod` 自己的包围盒**（`export_mod_gltf.py` 写出的 `bounds`），
   不要凭观感定卡片大小（烟的 210×593 cm 就是这么来的）。
5. 编辑器视口的 **Niagara 不渲染**（PIE 内正常），判断特效必须看**面片**或进 PIE。

### 跑编辑器 Python 的入口

`powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path <file.py>` —— 
走 MCP `run_python`，进程内执行，不会被对话框/焦点吞掉。
注意：编辑器会缓存 import 过的模块，改完 `build_fx.py` 要先 `sys.modules.pop` + `importlib.reload`。
