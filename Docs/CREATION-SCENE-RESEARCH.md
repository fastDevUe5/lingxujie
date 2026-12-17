# 创建角色界面：原作怎么做的 + 我们这张图里那间屋子在哪

> 状态（2026-11-29 23:05）：**研究结论**。上一轮我靠"猜机位"去撞房间，已全部清掉（见第 5 节），
> 这里先把证据摆齐，再按坐标一次摆对。
>
> **2026-12-16 LXJ-492 实测更新**：A 聚落 8 组 + 103 平地形已装入 `L_CharMake`（`CHARMAKE_SCENE: PASS`）。
> 角色/stand-in 最终取 engine **(2000, -2750, 0)**（wall01 红窗墙前）；第 3 节原建议的几何中心
> `(2650, -1800)` 在 PIE 里只看到天空/暗墙。相机保持 owner 2026-12-01 的固定机位决定（未恢复竖直旋转/滚轮）。
> 参考裁切 `Docs/reference/charmake_front.png` 里的浅色墙/招牌未核对；本次落地的是 A 聚落红窗墙。
>
> **2026-12-17 LXJ-504 实测更新**：`L_CharMake` 已放 103 全部 20 组 arch（A 8 + B 外景 12）与 36 个 login 道具
> （`MX_LZ_103_PROP_*`，位置/朝向/缩放来自固定客户端 `103.map` 的 `GX_OBJECT`；`CHARMAKE_SCENE: PASS failures=0`，
> 62 actor）；外景截图 `Saved/Screenshots/LXJ504_exterior.png`。细节与约定见第 6 节。

## 1. 原作是一个独立的游戏状态，不是弹窗

`client_src/tw/[Client]MH/CharMake.cpp`：

```cpp
class CCharMake : public CGameState          // 独立状态
BOOL CCharMake::Init(void* pInitParam) {
    m_imageLoginBarTop.LoadSprite("image/2D/login_bar00.TIF");    // 上下装饰条
    if (MAP->IsInited() == FALSE) MAP->InitMap(103);              // ← 载哪张图
    CreateCharMakeDlg();                                         // ← 右下角面板
    CHARMAKEMGR->Init();
    CHARMAKEMGR->CreateNewCharacter(&g_v3CreatePos);             // ← 角色站在哪
    m_pCharMakeDlg->ChangeComboStatus(0);                        // 默认"侠士"
    HELPERMGR->Init(); HELPERMGR->ShowRespect(1, FALSE);         // ← 左侧助手"香香"
    ...
    VECTOR3 v3Eye = { 16307.261719f, 30.643303f, 12567.238281f }; // ← 相机
    VECTOR3 v3Rotate = { -6.136824f, -6.966158f, 0.0f };
    m_pCharMakeCamera->InitCamera(g_pExecutive, &v3Eye, &v3Rotate, 0);
}
```

交互（`CCharMake::Process` / `cCharMakeManager`）：

| 行为 | 实现 |
| --- | --- |
| 右键拖（竖直） | 转相机 `m_pCharMakeCamera->RotateCamera` |
| 右键拖（水平） | 转角色 `m_fAngle -= dx * 0.01f * 30`（0.3°/像素） |
| 滚轮 | `ZoomInCamera` / `ZoomOutCamera` |
| 身高 / 体格 | 两条 0–100 滑条，每帧 `ApplyScale()`：`H = 0.9 + rate*0.2`，`W` 同理，`SetScale(W,H,W)` |
| 换性别 | 发型/脸/衣/鞋 全部归零，**销毁并重建角色对象** |
| 换武器 | 改的是**持械站姿动作**（`eMotion_Battle_Gum_Standard + i`），不是换模型 |
| 面板 | `$CHARMAKEDLG` 251×389，锚右下 `#OFFSET -15 90`；行序 名字/性别/头发/脸/(衣)/(鞋)/武器/身高/体格 |

**每个界面载哪张图**（`grep InitMap`，可复现：`py Saved/scratch/find_initmap.py`）：

| 界面 | 文件 | 地图 |
| --- | --- | --- |
| 标题/登录 | `MainTitle.cpp` | **94** |
| 创建角色 | `CharMake.cpp` | **103**（`//97` 注释） |
| 选角色 | `CharSelect.cpp` | **97**（`//103` 注释） |

`103 = 103_tiananlou`（`Docs/technical-spec.md:701`）。**结论：创建角色在 103 这张图里**，
而那间"客栈大堂"是 103 内部的一处房间（不是我上一轮以为的 97——97 是洞窟/泰坦王座，已实测）。

## 2. 那间屋子在 103 里的确切位置（离线量的，不靠试机位）

`Saved/scratch/obj_bboxes.py` 直接读 `Assets/Moxiang/ue_import/103_arch_*.obj` 的顶点，逐组算包围盒。
103 的几何分成**两个聚落**：

| 聚落 | 范围（OBJ 坐标） | 组成 |
| --- | --- | --- |
| **A：客栈/店铺区** | x **1000–4300**，y **1000–2600**，z 0–500 | `floor00`（1009–2531 × 1026–2545）、`floor01`（3332–4295 × 1641–2606）、`wall01/wall02`、`pillar02`（x 1712–3972）、`daco01`、**`wall_inn_04`**（1752–2187 × 2033–2320）、**`light00`（24042 顶点，x 1705–4297）** ← 灯与室内装饰 |
| B：天安楼（外景） | x 16400–21500，y 3600–6900，z 0–1900 | `house00`、`bukkung_01`、`wall00`、`pillar00/01`、`door00/01`、`store_02`、`54_nanju_water00` |

**导入到引擎后的坐标换算**（实测：OBJ `floor00` 中心 (1770, 1785, 240) → 引擎 actor 中心 (1770, **-1785**, 240)）：

```
engine = (obj.x, -obj.y, obj.z)
```

所以**客栈大堂在引擎坐标为 x 1000–4300、y −2600..−1000、z 0–500**，房间中心约 **(2650, −1800)**。
上一轮我在 (1770, −1785) 拍到的确实是这间屋子的一角（木构、柱子、柱上一盏灯笼），只是镜头顶在柱子上——
**不是找错了地方，是没按房间几何摆机位。**

## 3. 由此得到的摆法（下次开工直接照做，不再试）

1. 关卡只放 **A 聚落**（floor00/floor01/wall01/wall02/pillar02/daco01/wall_inn_04/light00 共 8 组），
   天安楼外景暂不放——创建界面用不到，也省一次导入；
2. 角色站 **(2000, −2750, 地面)**（2026-12-16 实测定稿；原建议的几何中心 (2650,−1800) 只看到天空/暗墙），
   站在 wall01 红窗墙前；朝向按固定机位与 CharacterYaw 0 保持面向镜头；
3. 相机在角色**前方 400–450 cm、高 180–220 cm**，`look_at` 角色头部；参考截图的构图是
   **人物居中偏左、右侧 1/4 留白给面板**；
4. 先截一张只带场景的图，与截图 4 对比；对上之后再叠 `$CHARMAKEDLG` 面板（第 1 节的坐标）。

## 4. 素材是否齐（避免再出现"白模"）

| 需要 | 现状 |
| --- | --- |
| A 聚落 8 组的贴图 | **齐**（`Saved/scratch/find_textures.py`：20/20 都有原图；`.tif` 直接导，`.dds` 用 `Tools/dds_to_png.py` 转） |
| 角色网格 | `SK_Man`（单网格，含 hair01/face01）；可换部件库已建好 17 个（`/Game/Moxiang/Skeletal/Creation`） |
| 面板底图/按钮 | 原作 UI 图集在 `ui/2D/1–12.png`（1024×1024 ×12），图集页归属未定位 ⚠️ |
| 顶部/底部装饰条 | `ui/2D/login_bar_bm_1024.png` / `login_bar_tm_1024.png` ✅ |

## 5. 上一轮为什么清掉

误删过一次：清理脚本用 `M_LZ_*` / `SM_LZ_*` 前缀，把**兰州图自己的建筑资产**也删了（232 个），
已用官方路径恢复：`bash Tools/uepy.sh Tools/rebuild_in_editor.py` → `REBUILD OK`，
`Tools/Status.ps1` = 307 actors + 默认视角，`Saved/level_manifest_lost.json` 不存在（无 LOST）。
**教训：清理按"本轮新建的确切资产名"删，不要按前缀。**

## 6. LXJ-504：103 外景 B 聚落 + 36 个 login 道具（2026-12-17 实测）

**来源（只读固定客户端）**：`moxiang-study/extracted/Map/103.map`（sha256 `dd71cb72…`，36 条 `GX_OBJECT`，
无 `GX_ZONE`/`GX_TRIGGER` 段）与 8 个 `.mod`（`login_flower00/01/02/03`、`login_tree00`、`login_light00`、
`20_horse_01/02`；哈希冻结在 `Tools/prepare_103_props.py`）。

**工具链**：

- `py Tools/prepare_103_props.py`（纯 Python；`--verify`）：解析 36 行 → 8 个静态 glTF
  （`Saved/CharMakeProps/gltf/*.gltf`，材质按贴图去重，共 7 个材质）与 `Saved/CharMakeProps/plan.json`。
  7 个模型用 `export_mod_gltf.parse`；`20_horse_01/02` 尾部越界改用 `export_mod_anim_gltf.parse_mod` 适配；
  `build_gltf(..., bake_base=False)`（树/灯原点在几何中心，烘焙底点会移位 8–9 m）。
- `bash Tools/build_charmake_scene.sh`（官方 commandlet，GUI 关闭）：`build_creation_scene.py` 载入 103 全部
  20 组 arch（A 8 + B 12）+ 36 个 `MX_LZ_103_PROP_*` StaticMeshActor；道具 meshes
  `SM_LZ_103_PROP_<STEM>`（8）、MIC `M_LZ_103_PROP_<TEX>`（7，parent `M_Moxiang_Building[_Masked]`，
  贴图 `/Game/Replica/Textures/Map/<stem>__<ext>`）。GUI 编辑器里重跑 `uepy.sh Tools/build_creation_scene.py`
  是 placement-only（0 新建资产）。
- `bash Tools/uepy.sh Tools/charmake_scene_check.py`：读回 20 组 arch 标签、36 个 prop 标签/网格/位置
  （0.01 cm）/旋转（0.01°）/缩放（0.0001）/cast_shadow、8 个 mesh 槽绑定、terrain、preview、GameMode →
  `CHARMAKE_SCENE: PASS failures=0`。

**变换约定（沿用 LXJ-478 实测 + 轴映射）**：`GX_OBJECT` 行 = `source_name id scale_3 translation_3 rotation_4 flags`；
`rotation_4` 是 axis+angle（rad，轴 `(0,1,0)`）。`location = (x, -z, y)`、`yaw = degrees(angle) + 180`
（MOD 导出 X 镜像补偿）、`scale = (sx, sz, sy)`（UE 本地 y=client z、z=client y；103 有非均匀缩放，地图 17 全为
均匀缩放所以没暴露顺序）。`flags` 十六进制：`0x2` EFFECT → `cast_shadow=false`；`0x4` APPLY_HFIELD →
z 取 HFL（103.hfl 高度全 0，与表 y 一致）；只有行 36 的 `login_flower03.MOD` flags=0 保留投影。

**旧资产的坑（实测）**：

- `SM_LZ_STORE_02` / `SM_LZ_54_NANJU_WATER00` 是旧版本留下的网格（包围盒与 103 OBJ 不符，far away 浮空）；
  保留旧资产，`build_creation_scene.py` 对这两个 slug 改用新网格 `SM_LZ_103_STORE_02` / `SM_LZ_103_54_NANJU_WATER00`。
- `/Game/Moxiang/103_daco00`、`103_daco01`、`sky_creation00` 是从已删除旧研究区 `resources/tif/*.TIF` 导入的
  旧贴图（`sky_creation00` 显示成绿色块）；改为从项目 `Assets/Moxiang/textures_png/*.png` 新导入
  `T_LZ_103_*` 并把 MIC `BaseTex` 指过去（旧资产不动）。`sky_creation00` 的蓝底天空被 UE 自动判成 normal map
  （`TC_NORMALMAP/srgb=False`），`ensure_color_texture()` 强制 `sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD`。
  `54_nanju_water00` 没有新 PNG，继续用旧贴图（盲区）。

**复现与期望**：

```bash
py Tools/prepare_103_props.py
# 期望：8 models / 7 material_assets / placements 36（login_flower03=25、flower01=4、flower00=2、其余各 1）
py Tools/prepare_103_props.py --verify
# 期望：PROPS_PLAN: PASS models=8 materials=7 placements=36
bash Tools/charmake_scene_check.py   # 编辑器内 bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=62 arch=20/20 props=36/36 mesh_ok=8/8）
```

**盲区（不得声称）**：道具不含 `.anm` 动画（客户端 `login_flower00/tree00/light00/horse` 有动画）；地面仍是
103 平地形+单色材质（tile 地面另卡）；登录条 UI 未做；`54_nanju_water00` 仍用旧贴图；仅测一个外景机位；
A 聚落/相机/面板未改。

## 7. LXJ-505：103 地面 tile 材质（2026-12-17 实测）

**来源（只读固定客户端 `extracted/Map`）**：`103.hfl`（sha256 `60333632…`；header 256×256 格、tile_size 200、
extent 51200；texture table 4 项：prefix 0 `Tile_58_00.TGA`、1 `Tile_103_floor01.TGA`、2 `Tile_103_floor02.TGA`、
3 `Tile_103_floor03.TGA`；cells 65536：slot0 64135 / slot1 1369 / slot2 16 / slot3 16，direction 全 0；slot1 区域
client x 15400–22200 z 0–9000 = 天安楼外景院落，A 聚落走 slot0）、`103.vch`（16×16 对象块 ×33×33 = 1,115,136 字节）、
4 个 64×64 DXT1 tile DDS（`tile_58_00.dds`、`tile_103_floor01/02/03.dds`；`tile_103_floor00.dds` 未被表引用）。
哈希冻结在 `Tools/prepare_103_ground.py`。

**工具链**：

- `py Tools/prepare_103_ground.py`（纯 Python；`--verify`）：`parse_hfl` 校验 → `dds_to_png.decode` 4 个 tile →
  烘 `Assets/Moxiang/tiles103/ground_103_{index,atlas,macro,shade}.png`（index 256×256 R=slot G=direction；
  atlas 512×512 8×8×64；macro 256×256 每格平均色；shade 513×513 来自 103.vch）+ `Saved/CharMakeGround/ledger.json`。
- `bash Tools/uepy.sh Tools/build_charmake_ground.py`（编辑器内；5 个新资产 ≤12 可直接 GUI 建）：导入
  `/Game/Moxiang/T_LZ_103_Ground{Index,Atlas,Macro,Shade}`（选项沿用 `replica_map_materials.GROUND_TEXTURE_OPTIONS`：
  index/shade sRGB off + nearest/TC_HDR/no-mip，atlas/macro sRGB on + TC_DEFAULT/simple mip）→ 建
  `/Game/Moxiang/M_LZ_103_GroundTile`（`replica_map_materials.make_ground_material` 世界位置 UV 配方：
  `uv=(WorldPos.x,-WorldPos.y)/51200`、256 格、8×8 atlas、direction 位、macro 淡入、vch shade；只把该模块的
  `MATERIAL_ROOT/GROUND_TEX_DIR/MASTER_GROUND` 指到 `/Game/Moxiang`，不碰地图 17 的 `/Game/Replica/...`）→
  `set_material(0)` 给 `MX_LZ_103_TERRAIN` 并保存关卡。`GROUND_BUILD: PASS`。
- `Tools/build_creation_scene.py` 的 `build_terrain()` 优先加载 `M_LZ_103_GroundTile`（没有才退回单色 `M_LZ_103_Ground`）。
- `Tools/charmake_scene_check.py` 增加地形材质 + 4 纹理引用 + 纹理选项读回，且当前已是目标关卡时不再 `load_level`。

**复现与期望**：

```bash
py Tools/prepare_103_ground.py
# 期望：4 tile slot/cells 行 + directions {'0': 65536} + 4 PNG sha256；GROUND_BAKE: PASS tiles=4 cells=65536 extent=51200
py Tools/prepare_103_ground.py --verify
# 期望：GROUND_BAKE: PASS tiles=4 cells=65536 extent=51200
bash Tools/uepy.sh Tools/build_charmake_ground.py
# 期望：GROUND_BUILD: PASS（CREATED_TEXTURE ×4 + CREATED_GROUND_MATERIAL M_LZ_103_GroundTile）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
```

**截图**：`Saved/Screenshots/LXJ505_charmake_ground.png`（PIE 创建视角：A 聚落院落地面的 `Tile_58_00` 原石板
tile，角色/墙/面板不变，`CHARMAKE_PANEL: PASS failures=0`）；`LXJ505_exterior.png` / `_close.png`（B 区院落
`Tile_103_floor01` 浅色铺地；GUI 重建后该视角门楼正面处在项目日光 yaw 35 的背光面，偏暗；创建视角不受影响）。

**盲区（不得声称）**：direction 全 0，四方向旋转分支在本图未触发；未逐格对比客户端地面像素；macro 淡入阈值沿用
地图 17（6000–20000 深度）；`54_nanju_water00` 与道具动画/登录条不在本卡。流程事故见 L081（连续 `load_level`
同关卡后 `CaptureViewport` 使编辑器主线程死锁，已恢复）。

## 8. LXJ-507：103 道具 ANM 循环动画（SkeletalMesh + AnimSequence，2026-12-17 实测）

**来源（只读固定客户端 `extracted/Map`）**：5 个 `.anm` + 7 个 `.mod`（哈希冻结在 `Tools/prepare_103_prop_anim.py`）：

| 模型 | 放置 | `.anm` | 时长 | 结构 |
| --- | --- | --- | --- | --- |
| `login_flower00` | 2 | `login_flower00.anm`（共用） | 150 帧 / 4.9667 s | 14 个无骨骼网格对象，ANM 逐对象驱动（pos+rot），节点绑定 scale≈0.6 |
| `login_flower01` | 4 | 同上 | 4.9667 s | 18 个网格对象 |
| `login_flower02` | 1 | 同上 | 4.9667 s | 5 个网格对象 |
| `login_tree00` | 1 | `login_tree00.anm` | 300 帧 / 9.9667 s | 31 骨 + 35 网格（22 挂在骨骼下），16 根骨骼有 rot 轨 |
| `login_light00` | 1 | `login_light00.anm` | 120 帧 / 3.9667 s | 24 骨 + 18 网格（全挂骨骼下），20 根骨骼有 rot 轨 |
| `20_horse_01` | 1 | `20_horse_01.anm` | 100 帧 / 3.3000 s（key step 3） | 29 骨；身体网格有 physique 蒙皮，add 网格挂骨 4；25 轨 |
| `20_horse_02` | 1 | `20_horse_02.anm` | 100 帧 / 3.3000 s | 同 horse_01，23 轨 |

`login_flower03`（25 个 placement）无 `.chr`/`.anm`，保持 `StaticMeshActor`。合计 animated=11 / static=25。

**数据约定（实测）**：

- ANM 关键帧是**局部**变换：位置轨 = `.mod` `node_tm` 局部平移（horse Tail2 p0 == tm.pos 0.00），旋转轨 = 绑定局部旋转的**逆**
  （客户端行向量乘矩阵使空间旋转为 q⁻¹）；时间 `(ticks-160)/4800`（ticksPerFrame=160、30 fps、frame0=tick160），
  时长 `lastFrame/frameSpeed`。ANM 外包头 `(1,160,0,lastFrame,30,objectNum,keyFrameStep)`。
- 绑定世界矩阵 = `.mod` `node_matrix`（`local(node_tm)*parentWorld` 逐节点验证误差 ≤0.13 cm/0.00 旋转）；
  glTF 坐标沿用静态道具：`gltf=(-clientX*0.01, clientY*0.01, clientZ*0.01)`（MOD 数据 Y 向上）；
  平移 key `(-x,y,z)*0.01`、四元数 `(-qx,qy,qz,qw)`（与 `node_matrix` 分解出的绑定旋转首帧差 ≤0.29，花瓣漂移）、
  缩放不变。树/灯/马首尾帧闭合（≤1.6°）；花瓣是漂移/翻飞循环（最差首尾 169°/1.5 m，原作数据自身不闭合，盲区）。
- 网格刚性件每顶点权重 1.0 挂父骨骼（或自身对象 joint）；`horse-01` 身体用 physique `bone_records`；
  无骨骼花瓣模型每个网格对象是一个 joint（与 ANM block 同名绑定）；所有 joint 收在一个恒等 `Root` joint 下。
- 几何/法线/UV(`1-v`)/绕序/材质去重/chunk `needs_chunk_transform` 变换与静态导出器**逐顶点一致**（脚本内自检）。
- 局部绑定 scale≠1 且 ANM 无 scale 轨的 joint（花瓣）补常量 scale 通道，保证首帧=绑定姿态。

**工具链**：

- `py Tools/prepare_103_prop_anim.py`（纯 Python；`--verify`）→ `Saved/CharMakePropAnim/gltf/<stem>.gltf` ×7
  （内嵌 base64 buffer；skinned mesh + 1 animation）、`plan.json`、`ledger.json`；输出 `PROP_ANIM: PASS models=7 animated=11 static=25`。
- `Tools/build_creation_scene.py` `build_props()`：7 个动画模型由 Interchange 导入
  `/Game/Moxiang/Skeletal/CharMakeProps/<stem>/<stem>/SkeletalMeshes/SK_LZ_103_PROP_<STEM>{,_Skeleton,_PhysicsAsset,_Anim}`
  （单 animation → `<name>_Anim`）；槽绑定到既有 `M_LZ_103_PROP_*` MIC；11 个 placement 生成 `SkeletalMeshActor`
  （同标签/位置/旋转/缩放/cast_shadow，`AnimationMode=AnimationSingleNode`，`AnimationData` 存
  `AnimToPlay=<Anim>` / `saved_looping=True` / `saved_playing=True` / `saved_position=0` / `saved_play_rate=1`，
  并 `SetAnimation`+`Play(true)` 让当次会话立即播放）；25 个 `flower03` 仍 `StaticMeshActor`；静态 7 个模型的
  `SM_LZ_103_PROP_*` 不再导入（旧资产不删）。
- `Tools/charmake_scene_check.py`：11 个动画 actor（类/标签/变换/投影/动画资产/单节点模式/`AnimationData`
  playing+looping+play_rate/时长）+ 25 个静态 actor + 静态/骨骼网格材质槽读回 → `CHARMAKE_SCENE: PASS failures=0`。

**复现与期望**：

```bash
py Tools/prepare_103_prop_anim.py
# 期望：7 模型行（joints/anim/ch/frames/duration/verts/tris/f0_err）+ PROP_ANIM: WROTE ... gltfs=7
py Tools/prepare_103_prop_anim.py --verify
# 期望：PROP_ANIM: PASS models=7 animated=11 static=25
bash Tools/build_charmake_scene.sh    # GUI 关闭；第二遍 0 新建资产
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（anim=11/11 static=25/25 mesh_ok=1/1 skel_mesh_ok=7/7）
# 浮窗 PIE：bash Tools/uepy.sh Saved/scratch/lxj507_pie_anim_check.py 跑两次（隔约 1 s）
# 期望：PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11 problems=0
```

**截图**：`Saved/Screenshots/LXJ507_exterior_t2.png` / `_t3.png`（PIE 外景隔约 1 s，纯标准库 PNG diff
`py Saved/scratch/lxj507_png_diff.py ...` → 2.89% 像素变化集中在树冠/花/灯区域；t0/t1 是 PIE 刚启动的光照预热帧，
不作动画证据）、`LXJ507_charmake_pie.png`（浮窗 PIE 创建界面：角色/面板/登录条不变）。

**盲区（不得声称）**：未与固定客户端实际运行画面逐帧对照（循环相位/速度按 ANM 30 fps 推导）；无 scale 轨对象
保持绑定 scale 是按"首帧=绑定姿态"的推断（补常量 scale 通道）；`needs_chunk_transform` 沿用静态导出器启发式；
花瓣循环首尾不闭合（数据本身）；ANM 第四轨（morph/UV）未做；骨骼名被 `read_name` 按 GBK 解码成乱码（如
`采蕾02--窍捞弃02`，mod/anm 两侧同样所以能匹配；Interchange 把空格/大小写规范化成 `Bip01-R-UpperArm` 等，
FName 比较不区分大小写，轨道正常绑定）；PIE 读骨骼前需把组件瞬态设为 `AlwaysTickPoseAndRefreshBones`
（默认 `OnlyTickPoseWhenRendered`，不可见 prop 只推进时间不刷新 Pose，见 L082）；导入产生的模型私有
`Materials/<slot>` 占位 MIC（每模型 1 个）未删。
