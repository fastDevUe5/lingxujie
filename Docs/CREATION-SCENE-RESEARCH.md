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

## 9. LXJ-508：创建界面复刻修正——客栈室内机位 + 默认服装/靴子贴图（2026-12-17 实测）

**背景**：owner「人物创建这块复刻程度很差的」。旧预览站在 A 聚落 `wall01` 墙外 `(2000,-2750,0)` 看红窗墙背面，
而且 `SK_CreationBase` 的 23250/27250 槽用的是 MOD 默认贴图 `sm_dress01`（红腰带白裤）/`M_kinrin_s`（红金靴）
——与 `Docs/reference/charmake_front.png` 的默认装（青绿腰带、蓝裤、深色布靴）不符。

**场景/机位（实测）**：

- 103 A 聚落客栈大厅（owner 原作截图 ④ 的室内元素：长桌长凳、酒坛、木柱+灯笼、红窗格墙、楼梯）在引擎坐标
  `x 1000–4344, y -2606..-1026`，地板 z=0；木地板/长桌区从 x≈3140 起。用 `Saved/scratch/lxj508_probe_views.py`
  （CaptureViewport 临时机位，未动编辑器相机）探了 `(2600,-1900,170)` 朝 +X 等 20 个机位，选到从西向东看
  （yaw≈0）的构图：左侧红格墙、中间木柱与两盏灯笼、两侧长桌长凳与桌上酒坛/碟、右侧楼梯栏杆、背景天空。
  几何 clearance 网格（radius 60cm、z 5–190）确认 `(3160,-1880,0)` 在桌前过道空地，且 `x≤2530` 与
  `(2400..2510,-1770/-1920)` 一带被柱/挂件遮挡（相机别放进去）。
- 新值：`Tools/build_creation_scene.py` `CHAR_SPOT=(3160,-1880,0)`、`CAMERA_EYE=(2624,-1853,156)`、
  `CAMERA_TARGET=(3160,-1850,96)`（编辑器视角 yaw 0.3° pitch -6.4°）、stand-in `STANDIN_YAW=-90`（编辑器里也面向镜头）；
  `charmake_scene_check.py` `SPOT` 同步。
- PIE 固定机位（`ALXJCharMakeGameMode::StartPlay`）：`OrbitYaw=0`、`OrbitPitch=-6`、`TargetHeight=88`（其余取景算法
  `ALXJCharMakePawn::ApplyCamera` 不动：FOV 50、身高 60%、LookAt 右移 30cm 让角色偏左）；新增非反射
  `ALXJCharMakePawn::SetCharacterYaw(float)`，`StartPlay` 调 `SetCharacterYaw(-90)` 让角色默认面向镜头
  （模型 yaw 0 朝 -Y，镜头朝 +X 时需 -90）。日志新增 `character-yaw`。

**默认服装/靴子贴图（实测）**：

- `Tools/build_character.py` 已有 `TEXTURE_OVERRIDES={"23250":"sm_dress02","27250":"m_foots"}`（LXJ-350 参考截图结论），
  但 `Tools/build_creation_parts.py::assign_materials` 未用 → 创建 base 仍是 `M_Char_sm_dress01_push` /
  `M_Char_M_kinrin_s_push`。已在 `assign_materials` 接入 `helpers["TEXTURE_OVERRIDES"]`。
- 既有资产重指派（`Saved/scratch/lxj508_fix_base_materials.py`，复用 `build_character` helpers，不新建资产）：
  `SK_CreationBase` 23250_mat1..4 → `M_Char_sm_dress02_push`、27250_mat0..1 → `M_Char_m_foots_push`，
  其余槽不变（changed=6 saved=True），读回一致。`charmake_scene_check.py` 增加断言（`base_slots=6`，含失败即 FAIL）。
- 女性 base（`w23250→map10.tga`、`w27250→w_kirin_s.tif`）无原作参考证据，未改。

**验证**：

```bash
bash Tools/uepy.sh Tools/build_creation_scene.py   # GUI 内（资产全复用，0 新建）
# 期望：preview stand-in at (3160, -1880, 0) …；editor camera at 2624, -1853, 156 yaw 0.3 pitch -6.4；
#       CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（… base_slots=6 preview=True …）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0（rotation: target yaw 240.0 … reset character 270.00 base -90.0）
```

**截图**：`Saved/Screenshots/LXJ508_charmake_pie.png`（浮窗 PIE：角色在客栈大厅过道、背后长桌长凳/酒坛/木柱灯笼/
红格墙/楼梯；角色青绿腰带蓝衣 + 深色布靴、面向镜头居中偏左；右下面板与上下登录条不变）。探针图在
`Saved/Screenshots/lxj508_probe/`（不入库）。

**盲区（不得声称）**：没有 owner 的原作截图 4 文件可逐像素对照，室内元素按探针截图人工选定；这套 103 arch 无屋顶
（顶视开放），镜头右上看得到远处天空/地面与蓝色 sky_plane 一小块（未改几何）；角色裤子在 sm_dress02 下裤腿仍偏白
（旧记录：白内衬/UV 岛问题，未修 UV）；默认站姿仍是 `stand_gum`（客户端 `CreateNewCharacter` 固定
`eMotion_Battle_Gum_Standard + weapon index`，但预览无手持武器网格，空手剑姿观感待补武器后确认）；女性 base 贴图
未改；HUD 字体与助手「香香」未做；C++ 只走了 Live Coding（磁盘模块仍是 12:33 构建，下次真实 UBT/打包才落盘）；
未重跑 `run_tests.sh`（改动仅为机位常数与非反射 setter）。

## 10. LXJ-509：创建预览默认剑挂右手（`CreationWeapon`，2026-12-17 实测）

**来源（固定客户端）**：`AppearanceManager.cpp::ShowWeapon` + `ClientGameDefine.h` `WEAPON_ATTACH_BONENAME_R="Bone_R"`：
武器模型按 `ItemList` col32 → `ModList_M/W` 取，剑（12050→`11210`/`w11210`）挂 `Bone_R`、无额外偏移。六种武器映射
（剑 11210、拳 13210【96 骨蒙皮件】、刀 15210、枪 17250、弓 19210【挂 `Bone_L`】、暗器 21210 `_r/_l`【挂
`Bip01 R/L Forearm`】）记在 `Docs/CHARACTER-WEAPON.md` 第 7 节。两性创建 base（`SK_CreationBase` 95 骨 /
`SK_CreationBaseW` 96 骨）都有 `Bone_R`/`Bone_L`（PIE 探针）。

**实现**（只改 `Source/LingXuJie/LXJFrontEndModes.cpp` 与 `LXJCreationWidget.cpp` 的面板检查，无类布局变化 → Live Coding）：

- `SpawnPreviewCharacter` 在每性 base actor 上 `NewObject<UStaticMeshComponent>(Base, "CreationWeapon")` →
  `SetStaticMesh(SM_PlayerSword)`（路径 `/Game/Moxiang/Skeletal/Characters/m_character_stand/Meshes/SM_PlayerSword`，
  同玩家 LXJ-487；`EditorAssetLibrary.does_asset_exist` 对该路径返回 False，`LoadObject`/`load_object` 可读到资产）→
  `SetCollisionEnabled(NoCollision)`/`SetGenerateOverlapEvents(false)`/`SetCanEverAffectNavigation(false)` →
  `AddInstanceComponent` + `RegisterComponent` + `AttachToComponent(BasePose, KeepRelativeTransform, "Bone_R")`。
- `SetPreviewWeaponVisible(World, Sex, Weapon)`：遍历两性 base 的 `CreationWeapon`，`SetVisibility(Side == Sex && Weapon == 0, true)`；
  `ApplyAppearance` 在 `SetPreviewStance` 之后调用。武器 1–5 尚无模型 → 隐藏（不显示占位几何）。组件是 base
  SkeletalMeshComponent 的子组件 → 随 base 的缩放/位移/姿态一起动（`ApplyPreviewScale` 不动它）。
- `CharMakePanelCheck` 新增 4 处断言 + `INFO weapon` 行（默认/性别右切/武器右切到 3/Cancel）。

**验证**：

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE
# 期望：CHARMAKE_PANEL: PASS failures=0 | … INFO weapon: male socket Bone_R parent SkeletalMeshComponent0
#       mesh SM_PlayerSword, cancel male=1 female=0
bash Tools/uepy.sh Saved/scratch/lxj509_probe_weapon.py    # 浮窗 PIE
# 期望：LXJ509_PIE: PASS bases=2 weapons=2 male_visible=True female_visible=False problems=0
```

**截图**：`Saved/Screenshots/LXJ509_charmake_sword.png`（+ `_crop.png`）：角色右手持剑，剑身横过身前；客栈大厅背景 +
青绿腰带蓝衣 + 深色布靴；面板/登录条不变。

**盲区（不得声称）**：武器行 1–5 模型未导入（选拳/刀/枪/弓/暗器时剑隐藏、空手；映射+挂点见 CHARACTER-WEAPON §7）；
剑在 `Bone_R` 上的朝向/缩放沿用玩家同骨架同挂点实测，未与固定客户端同机位像素对照；Python 探针读不到
`attach_parent`/`attach_socket_name`（编辑器属性未暴露；由 C++ 面板检查 `GetAttachParent/GetAttachSocketName` 断言）；
C++ 只走 Live Coding（磁盘模块仍 12:33），未跑 `run_tests.sh`。

## 11. LXJ-510：编辑器创建视角的预览 stand-in 立起来（真实创建 base + 剑姿 + 剑，2026-12-17 实测）

**现象（owner「人物角色这块还没弄好呀？」）**：编辑器视口（非 PIE）里 `MX_CREATION_PREVIEW` stand-in 还是旧的
`SK_Man`（scale 1.743）——在 LXJ-508 把站位挪进客栈大厅后，它半埋在地板里（只露胸口以上），和 PIE 里的部件库角色
完全两个样子。根因：`build_preview_standin` 一直用旧合并网格 `m_character_stand/.../SK_Man` + `MODEL_SCALE=1.743`，
且没设动画；PIE 的 `SpawnPreviewCharacter` 只读它拿坐标，隐藏它并另生成两性部件库。

**修复**：

- `Tools/build_creation_scene.py`：`PREVIEW_MESH` = 真实创建 base
  `/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBase.SK_CreationBase`、
  `MODEL_SCALE=1.0`；`build_preview_standin` 设单节点动画 `SK_CreationBasestand_gum`（`AnimationData` 存 looping/playing +
  `set_animation`/`play`）；按 `get_actor_bounds` 脚底（27.64 cm）把 actor z 落到 `-27.64`；挂默认剑：**spawn 一个
  `StaticMeshActor`（label `MX_CREATION_PREVIEW_SWORD`，tag `CreationEditorPreview`）** → 组件 `mobility=MOVABLE`
  （默认 Static 时 `attach_to_component` 返回 False，L083）→ `SM_PlayerSword` → `attach_to_component(preview_base,
  "Bone_R", KEEP_WORLD×3)` → 相对变换重置为单位（`unreal.new_object(StaticMeshComponent)` 没有 `register_component`，
  编辑器 Python 不可用）。
- `Source/LingXuJie/LXJFrontEndModes.cpp::SpawnPreviewCharacter`：从 tag actor 读位置后 `SpawnLocation.Z = 0.f`
  （创建图地面平 z=0；stand-in 为落地把 actor 下移了脚底偏移，PIE 部件仍从地面生成）；进入时隐藏带 tag
  `CreationEditorPreview` 的 actor（PIE 自带 LXJ-509 的 `CreationWeapon` 组件，不会重复）。
- `Tools/charmake_scene_check.py`：preview 断言改为 x/y=`SPOT`(±1)、脚底世界 z≈0(±1.5)、网格=`SK_CreationBase`、
  scale=1、`MX_CREATION_PREVIEW_SWORD` 存在且 mesh=`SM_PlayerSword`、attach parent=preview 组件、socket=`Bone_R`。

**验证**：

```bash
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：preview stand-in bounds feet 27.64 -> actor z -27.64；preview sword SM_PlayerSword … attached=True socket=Bone_R；
#       CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=63 … preview=True）
py Tools/capture_editor_window.py Saved/Screenshots/LXJ510_editor_window.png
# 期望：PrintWindow -> True (1494x864)；图里角色完整站在客栈大厅地面、持剑（灰度=PrintWindow 限制，只作布局证据）
```

**截图**：`Saved/Screenshots/LXJ510_editor_window.png`（编辑器窗口：角色完整站立、持剑、背景长桌长凳/木柱灯笼/红格墙/楼梯，
大纲 63 Actor 含 `MX_CREATION_PREVIEW` + `MX_CREATION_PREVIEW_SWORD`）；`LXJ510_charmake_pie.png`（浮窗 PIE 回归：
与 LXJ-509 一致，无重复剑/旧 stand-in）。

**盲区（不得声称）**：编辑器 stand-in 只显示默认男性（无发型/脸型切换）；编辑器世界不 tick 骨骼动画（视口截图为 bind pose
而非剑姿；PIE 正常）；只修编辑器预览埋地/旧模型，创建服装 UV（露肩/白裤）等参考对照另卡；C++ 仅 Live Coding（磁盘仍
12:33），未跑 `run_tests.sh`。

## 12. LXJ-511：创建预览默认服装对齐参考——23000 轻罗衣 + 27000 土布鞋（2026-12-17 实测）

**背景**：LXJ-508 把 23250 的贴图改成了 `sm_dress02` 之后，预览仍是「露肩短上衣 + 白宽裤 + 皮肤穿模」；参考图
`Docs/reference/charmake_front.png`/`back.png` 是蓝色长袖及膝长袍 + 青绿腰带 + 白色侧摆 + 蓝裤 + 浅色布鞋。

**根因（测量）**：

- 23250 是**短上衣 + 白宽裤**（`Saved/scratch/lxj511/render_all_front.png` 原始 `sm_dress02` 软件渲染），不是参考那件；
  `sm_dress02` 是场景/NPC 衣服（`m_body02`）。
- 固定客户端 `CharMake_SelectOption` 的衣服/鞋子行在脚本里被 `@` 注释隐藏，`dwData=24250/28250` 指向物品表
  24250 衡山云雾衣 / 28250 衡山云雾靴（681710/303950 金，`col32=152/210`→`23250_lod2`/`27250`）；同表**显示标签**
  `轻罗衣`/`土布鞋` 在 `ItemList`（GBK 名称）里精确同名的是 **23000 轻罗衣**（`col32=127`→`23000_lod2`，贴图
  `M_MooMyung`）与 **27000 土布鞋**（`col32=185`→`27000.mod`，贴图 `M_MooMyung_s`）。
- 23000/27000 的原始 UV 软件渲染（`Saved/scratch/lxj511_render_combo.py` → `combo_replace_front/back.png`、`combo_cloth_only_front.png`）
  与参考图逐项一致（斜襟、青绿腰带垂带、白色侧摆、蓝裤、绑腿、布鞋）；23000 6 组共 633 三角、96 骨与 m_body01 同序，
  27000 1 组 160 三角、96 骨同序。
- 客户端 `AppearanceManager::SetCharacterWearedAppearance`：`ChangePart(PartType>2?PartType:PartType-1,…)` 把
  衣服(Part3DType=2)/鞋(3) **替换** Body/Foot 部件（旧 base 把 `m_body01`/`m_shoes01` 叠在衣服下面 → 露肩、胸口皮肤
  穿模：`combo_all_front.png` vs `combo_replace_front.png`）。
- `export_mod_anim_gltf.py --u-islands` 对 23000 会搅乱 UV：6 个 primitive 共用同一个 `TEXCOORD_0` accessor，
  `mirror_u_islands` 按 primitive 循环并把共享缓冲重复镜像（导出前后 `23000_mat6` u `0.22..0.24` → `0.11..0.23`；
  `Saved/scratch/lxj511/uv23000_mod.png` vs `uv23000_gltf.png`）；跳到原始 UV 后 glTF UV 与 mod 逐值相等（max abs diff 0.0）。

**修改**：

- `Tools/creation_part_lists.py`：`read_items()`（原始 GBK 名称）＋ `resolve_option_item()`（label 与 dwData 不符时按
  标签精确同名查找，打印替换行）；`base_parts=[衣, 手, 鞋]`；新增 `centre_part`（m_body01 / w_body01）保持与既有
  发型/脸型部件相同的共享中心；manifest `Assets/UI/character_creation_parts.json` 重新生成。
- `Tools/export_creation_parts.py`：共享中心取 `centre_part`（原为 `base_parts[0]`）。
- `Tools/export_mod_anim_gltf.py`：`mirror_u_islands` 跳过 `23000_mat*`/`27000_mat*`/`w23000_mat*`/`w27000_mat*`。
- `Tools/build_character.py`：`WEARABLE_PARTS` 加 `23000/27000/w23000/w27000`（push 0.4 cm）；`TEXTURE_OVERRIDES` 未动。
- 重导出/重导两性 base（GUI 内各 1 个 glTF；女 base 用 `Saved/scratch/import_creation_base_w.py`）：男
  `23000,m_hand01,27000` → 8 槽（`23000_mat1..6`→`M_Char_m_moomyung_push`、`m_hand01_mat1`→`M_Char_m_hands`、
  `27000_mat1`→`M_Char_M_MooMyung_s_push`）、8 个动画（含旧 `SK_CreationBase_Anim` + 7 站姿）；女 `w23000,w_hand01,w27000`
  → 3 槽、7 个动画（`SK_CreationBaseWstand_*`）。
- `Tools/build_creation_scene.py`：`build_preview_standin` 加默认发型/脸型 Leader Pose followers（spawn
  `SkeletalMeshActor` label `MX_CREATION_PREVIEW_HAIR`/`MX_CREATION_PREVIEW_FACE`，网格 `SK_CreationMHair01`/`SK_CreationMFace01`，
  `set_leader_pose_component(preview_base, True, False)`，tag `CreationEditorPreview` 以便 PIE 隐藏）；脚底落地随新 base
  重算为 29.95 cm。
- `Tools/charmake_scene_check.py`：`BASE_SLOT_PLAN` 改 `23000_mat`→`M_Char_m_moomyung_push`、`27000_mat`→
  `M_Char_M_MooMyung_s_push`；断言无旧 `23250_`/`27250_` 槽；断言两个 follower actor 的网格与 leader pose。

**验证**：

```bash
py Tools/creation_part_lists.py --check
# 期望：male base=23000,m_hand01,27000 centre=m_body01；female base=w23000,w_hand01,w27000 centre=w_body01；
#       CREATION_PART_LISTS: PASS (42 .mod source(s), both libraries)
py Tools/export_creation_parts.py --library all --check
# 期望：34 part glTF(s) present；creation_base/creation_base_w clips 7 支
bash Tools/uepy.sh Tools/import_creation_base.py
# 期望：creation_base SK_CreationBase 8 slot(s)；CREATION_PARTS_BUILD: PASS (1/1)
bash Tools/uepy.sh Saved/scratch/import_creation_base_w.py
# 期望：creation_base_w SK_CreationBaseW 3 slot(s)；CREATION_PARTS_BUILD: PASS (1/1)
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：preview stand-in bounds feet 29.95 -> actor z -29.95；preview follower MX_CREATION_PREVIEW_HAIR/FACE leader pose set；
#       CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：level=/Game/Maps/L_CharMake actors=65 … base_slots=7 preview=True；CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# 期望：CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=22 failures=0
# 浮窗 PIE：
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj509_probe_weapon.py    # 期望：LXJ509_PIE: PASS bases=2 weapons=2 male_visible=True female_visible=False problems=0
```

**截图/证据**：编辑器 `CaptureViewport`（机位 2624,-1853,156）→ `Saved/Screenshots/LXJ511_editor_view.png`/
`LXJ511_editor_zoom2.png`（客栈大厅里角色穿 23000 长袍 + 青绿腰带 + 布鞋、持剑、有发/脸，站在地面）；浮窗 PIE
SlateInspector Screenshot → `LXJ511_charmake_pie.png`（男）、`LXJ511_charmake_pie_female.png`（女：绿袍 + 白袜 + 青鞋）；
离线原始 UV 渲染 `Saved/scratch/lxj511/combo_replace_front.png` 与参考图同装；离线 `stand_gum` 贴图姿态渲染
`Saved/scratch/lxj511/texpose_gum.png` 与 PIE 截图同姿态同贴图。

**盲区（不得声称）**：无女性官方参考图（女采用与男同物品逻辑 `w23000`/`w27000`）；PIE 姿态仍是剑姿（双腿展开使白色侧摆
铺在腿前、正面蓝前襟变窄，与站姿参考图观感不同）；预览整组**左右手性与参考图相反**（PIE 探针 `Bone38` 世界 y=-1896.6
在相机右向 -Y 一侧；源数据 `Bone38` 在角色左 +x；属既有部件库导出/显示手性约定，LXJ-450 的整组镜像只在合并预览路径，
本卡未改，会影响整组 17+19 部件）；材质名 `M_Char_m_moomyung_push` 为历史资产小写名；未跑 `run_tests.sh`（无 C++ 改动）。

## 13. LXJ-512：创建部件库左右手性根因修正——导出统一 X 镜像 + 原始 UV（2026-12-17 实测）

**背景**：LXJ-511 后角色服装已换成参考装（23000 + 27000），但预览整组左右与参考图相反（斜襟开口/青绿腰带垂带
在 viewer-left，参考在 viewer-right）。owner：「从底层弄明白」。

**根因（测量）**：

- `.mod` 源坐标是左手系（D3D8：x 右、y 上、z 进屏），角色朝 −z；`Bip01 L Hand` 在源 +x（角色左），`Bone38`
  （腰带垂带骨）在源 +x=+19.3。参考图正面垂带在观察者右侧 = 角色左 ✓ 正常视角。
- `export_mod_anim_gltf.py::cp()` 直接把源 x 写进 glTF x（右手系），Interchange 再把 glTF（右手）转 UE（左手），
  结果 **UE 显示为源数据的镜像**：PIE 探针 `Bone38` 世界 y=-1896.6（相机朝 +X，屏幕右=+Y，即垂带骨在屏幕左），
  源 +x 却应出现在屏幕右。旧 `--u-islands` 只镜像贴图岛内 U（修了字/贴图），几何侧（斜襟/垂带/发型/五官）一直反。
- 离线原始 UV 渲染（`Saved/scratch/lxj511/combo_replace_front.png`）与参考图同向；`stand_gum` 离线姿态渲染
  `Saved/scratch/lxj511/texpose_gum.png` 与镜像前 PIE 截图同姿态同贴图（证 UE 渲染 = 源数据镜像而非贴图/姿态错）。

**修改**：

- `Tools/export_mod_anim_gltf.py`：新增 `mirror_gltf_x(gltf, blob)` 与 CLI `--mirror-x`：在 glTF 空间对整份数据
  做 S=diag(-1,1,1) 反射——POSITION/NORMAL x 取反（min/max 同步）、TANGENT x 取反且 w 取反、索引三角交换 2/3
  顶点反向绕序、所有节点 translation x 取反 + rotation (x,y,z,w)→(x,−y,−z,w)、动画 translation/rotation 轨道同规则、
  IBM 共轭 S·IBM·S（列主序 16 浮点：行列恰有一个为 0 的项取反）；按 accessor 去重。新增 `--no-part-mirror` 停用
  hair03 专用内部镜像链（`mirror_joint_of_bone` 块与 `mirror_head_group`），该链只服务合并预览路径。
- `Tools/export_creation_parts.py`：创建部件导出命令去掉 `--u-islands`（全部部件作者原始 UV），改传
  `--mirror-x --no-part-mirror`。
- 离线验证镜像数学（`Saved/scratch/lxj512/creation_base_old.gltf` 备份对比新 glTF）：POSITION/NORMAL = S·旧（max err 0）、
  绕序全部交换、节点 translation/rotation 全部共轭（0 mismatches）、IBM 绑定姿态恒等 max err 7.7e-7、
  `stand_gum`/`stand_default` 多时刻蒙皮结果 = S·旧（max err 0.0）；身体 parts `m_hair03/w_face01/m_hair01` 绑定恒等
  1.4e-6 内，`m_hair03` 由 112 骨（15 个 `__hair03_mirror` 节点）恢复为 96 骨。
- `Tools/import_creation_male.py`（新，男性全库 commandlet 入口）+ `Tools/import_creation_libraries.sh`
  改为 female + male 全库各一次 `UnrealEditor-Cmd.exe -run=pythonscript`（34 部件）。
- 执行中两处实测回归与修法：
  1) **m_hair03 骨架合并不上**：旧资产 112 骨（含 `__hair03_mirror`）与新 96 骨 glTF
     `LogInterchangeEngine: Error ... 无法将骨骼树与现有骨架合并`，男性 commandlet exit 1。备份并删除
     `Content/.../CreationParts/m_hair03` 后单独 commandlet 重导（`Saved/scratch/lxj512_import_m_hair03.py`）→ PASS；
     再跑整库导入两性均 PASS（幂等）。
  2) **女性 base 包围盒暴涨**：`SK_CreationBaseW` 网格 bounds 149 cm，但 Interchange 生成的
     `SK_CreationBaseW_PhysicsAsset` 让 `USkeletalMeshComponent::CalcBounds`（`CalcMeshBound` 用
     `PhysicsAsset->CalcAABB`）报 **feet -16 / head 237 / h 253**，PIE 取景相机按 253 后退到墙后 → 黑屏；
     `build_creation_parts.py` 新增 `clear_physics_asset()`：导入/材质后把 mesh 的 `physics_asset` 置空并保存
     （预览部件不做物理），清除后 bounds = 网格 bounds（女性 149、相机日志 `feet 0, head 149`、男性 `feet 49, head 197, height 148`）。
- 编辑器关闭/重开窗口顺带 `bash Tools/build_all.sh --skip-level`（Result: Succeeded，module 17:27:12）：把
  LXJ-508/509/510 等只走 Live Coding 的 C++ 改动落盘（此前磁盘 module 是 12:33，重开后曾丢失 CreationWeapon/
  固定机位，只能再 `live_compile.ps1` 一次）。

**验证**：

```bash
py Tools/export_creation_parts.py --library all --check
# 期望：34 part glTF(s) present；creation_base / creation_base_w clips 7 支
bash Tools/import_creation_libraries.sh
# 期望：FEMALE_LIBRARY_IMPORT: PASS（17/17）；MALE_LIBRARY_IMPORT: PASS（17/17）；日志各 17 条 "cleared physics asset …"
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：preview stand-in bounds feet 48.85 -> actor z -48.85；followers leader pose set；
#       CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# 期望：CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=22 failures=0
# 浮窗 PIE：
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # CHARMAKE_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj509_probe_weapon.py    # LXJ509_PIE: PASS bases=2 weapons=2 male_visible=True female_visible=False problems=0
```

**截图/证据**：浮窗 PIE SlateInspector Screenshot → `Saved/Screenshots/LXJ512_charmake_pie.png`（男：斜襟/垂带回到
观察者右侧同参考，剑在右手）与 `LXJ512_charmake_pie_female.png`（侠女 w23000 绿袍 + 白袜 + 青鞋，正常取景）；
编辑器 `CaptureViewport` → `LXJ512_editor_view.png`、`LXJ512_editor_zoom.png`；PIE 探针 `Bone38` 世界 y=-1863.4
（屏幕右，镜像前 -1896.6）；PIE 日志女性 `camera target … (feet 0, head 149, height 149)`；对比图
`Saved/scratch/lxj512/ref_vs_pie512.png`。

**盲区（不得声称）**：无女性官方参考图（女按同规则镜像，只验证渲染正常与同源）；参考图为游戏内站姿，PIE 仍是客户端
剑姿 `stand_gum`（不动）；场景光/颜色差异未改；材质/贴图未改（只改 UV 方向与几何镜像）；未逐像素对照；未跑
`run_tests.sh`（无 C++ 源码改动）。

## 14. LXJ-513：创建预览武器行 1–5 模型接入（拳/刀/枪/弓/暗器，2026-12-17 实测）

**来源（固定客户端）**：`AppearanceManager.cpp::ShowWeapon`（`Part3DType=1` 取 `PartType != -1 && PartType != 3`
分支）+ `ItemList col32 → ModList_M/W`（`Tools/creation_part_lists.py` 同规则）：

| 行 | 武器 | M 模型 / W 模型 | 客户端挂点（UE 骨骼名） | 源材质块（texture / flag / shine） |
| --- | --- | --- | --- | --- |
| 1 | 拳 kwon | `13210` / `w13210`（96 骨，2 mesh：Object02 100% `Bip01 R Forearm`、Object01 100% `Bip01 L Forearm`） | 客户端 `Bone_R` + 缺失的 `_L`→`Bone_L` → UE Leader Pose follower | `k01.tga` ×2，`0x101`，shine 0 |
| 2 | 刀 do | `15210` / `w15210`（0 骨） | `Bone_R` | `do2.tga`，`0x1`，shine 0 |
| 3 | 枪 chang | `17250` / `w_17250`（0 骨） | `Bone_R` | `17250.tga`，`0x101`，shine 0 |
| 4 | 弓 gung | `19210` / `w19210`（0 骨；56% inward normals 由导出器重建） | `Bone_L` | `19210.tga`，`0x101`，shine 0 |
| 5 | 暗器 amki | `21210_r`+`21210_l` / `w21210_r`+`w21210_l`（0 骨；基模 21210/w21210 客户端不挂） | `Bip01-R-Forearm` / `Bip01-L-Forearm` | `21210.tga`，`0x101`，shine 7.0（非 0 → UE 默认 Specular） |

`dwFlag & 0x100 = MATERIAL_TYPE_2SIDE`（`build_player_weapon.py --verify-inputs` 口径）；`fShineStrength == 0` →
Specular 常量 0，非 0 → UE 默认（同剑 LXJ-487）。

**实现**：

- `Tools/export_creation_weapons.py`（新）：12 模型导出到 `Assets/Moxiang/ue_import/batch/creation_weapons/<stem>.gltf/.bin`；
  静态件 `replica_model_gltf.parse_mod/build_model` 后 `export_mod_anim_gltf.mirror_gltf_x`；骨骼件 `13210/w13210` 用
  `export_mod_anim_gltf.py <mod> stand_default.anm <out> --mirror-x`（96 骨 rig 与创建部件同节点布局，Leader Pose 按
  骨名匹配）。`--check` 与未镜像 build 逐值比对：POSITION/NORMAL = S·raw（err 0）、绕序交换、节点 translation/rotation
  共轭、IBM 共轭、动画轨道镜像；`CREATION_WEAPONS_EXPORT: PASS (12/12 models)`。
- `Tools/build_creation_weapons.py`（新）+ `Tools/import_creation_weapons.py` + `Tools/import_creation_weapons.sh`：
  `--verify-inputs` 核对 12 源 mod 的 14 个材质块（texture/flag/shine）与材质计划一致；编辑器/commandlet 里建 5 材质
  `/Game/Moxiang/Skeletal/CharMakeWeapons/Materials/`：`M_Char_k01_2s_nospec`（two_sided, Specular 0, SkeletalMesh usage）、
  `M_Char_do2_nospec`（单面, Specular 0）、`M_Char_17250_2s_nospec`、`M_Char_19210_2s_nospec`（two_sided, Specular 0）、
  `M_Char_21210_2s`（two_sided, UE 默认 Specular）；贴图复用 `/Game/Replica/Textures/Character/{k01,do2,17250,19210,21210}__dds`；
  静态件材质另设 `used_with_nanite=True`（Interchange 导入的静态网格默认启用 Nanite；首轮 PIE 对 do2/17250/21210 报
  `LogMaterial: missing usage flag Nanite! Default Material will be used in game`，用 `--materials-only` 补 flag 后存盘，
  复跑 PIE 不再出现；`Assets/Map/log_allowlist.json` 加 3 条材料条目并把 `The material will recompile every editor launch
  until resaved.` 额度 2→5，备注写明首轮 PIE 已修、再出现即回归）。
  Interchange 导入（`UInterchangePipelineStackOverride`：`bImportMaterials=False`、`scene_name_sub_folder=False`、
  `asset_type_sub_folders=False`、`bUseSourceNameForAsset=False` + `AssetName`）到
  `/Game/Moxiang/Skeletal/CharMakeWeapons/<stem>/<asset>`：`SK_CreationWeaponKwonM/W`（skeletal）、
  `SM_CreationWeapon{Do,Chang,Gung,AmkiR,AmkiL}{M,W}`（static）；写材质槽（`static_materials` / `SkeletalMaterial[]`），
  骨骼件导入后清 `physics_asset`（LXJ-512 包围盒教训）。实测：Interchange 把骨名 `Bip01 R Forearm` 净化为
  `Bip01-R-Forearm`；男性 `13210` 的第二根骨 `Bip01 Footsteps`（独立根）被 Interchange 丢弃 → 导入骨架 95 骨（同
  `SK_CreationBase` 95）；女性 `w13210` 该骨在 `Bip01` 下 → 96 骨（同 `SK_CreationBaseW` 96）；两性 `Bip01-R/L-Forearm`
  都在。首次 commandlet 因断言 96 报 FAIL(11/12)，按实测改为 95/96 后复跑 `CREATION_WEAPONS_BUILD: PASS (12/12)`（幂等：
  5 材质 `exists: ok`，12 模型重导替换）。
- `Tools/creation_weapons_check.py`（新）：编辑器模式读回 12 网格（类/槽/材质/贴图/two_sided/Specular/usage/骨数/无
  PhysicsAsset）→ `CREATION_WEAPONS: PASS meshes=12 materials=5 problems=0`；浮窗 PIE 模式逐 `(sex,row)` 发
  `LingXuJie.CharMakeWeapon <sex> <row>` 并读回组件/跟随者可见性、网格名、挂点 → `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`FPreviewWeaponComponent PREVIEW_WEAPON_COMPONENTS[]`（6 行静态件：名字 /
  行 / 骨骼 / 两性网格：`CreationWeapon`(剑,0,Bone_R)、`CreationWeaponDo`(2,Bone_R)、`CreationWeaponChang`(3,Bone_R)、
  `CreationWeaponGung`(4,Bone_L)、`CreationWeaponAmkiR`(5,Bip01-R-Forearm)、`CreationWeaponAmkiL`(5,Bip01-L-Forearm)）；
  `PREVIEW_WEAPON_KWON_MESHES[2]` + tag `CreationPreviewWeapon1`（`SpawnPart` + `SetLeaderPoseComponent(BasePose, true)`，
  随 `IsPreviewPart` 缩放/落地/随 yaw 旋转）；`SetPreviewWeaponVisible` 按 (Sex, Weapon) 切静态组件可见性与 follower
  `SetActorHiddenInGame`；新增调试控制台 `LingXuJie.CharMakeWeapon <sex> <row>`（调同一个 `ApplyAppearance`）。
  **回归修正**：每性 base 上现在挂了 6 个静态武器组件，`AActor::GetActorBounds` 会把未显示的枪（3.2 m）、弓与 15210
  的 4 m 外碎片算进去 → 相机取景/落地抬升/缩放补偿全部改用 base 骨骼网格组件自己的 `CalcBounds`
  （`PreviewBaseBounds` / `LXJCharMakePawn.cpp::PreviewBodyBounds` / 面板检查 `BaseFeetZ`）；取景数值与 LXJ-512 一致
  （PIE 日志 `camera target SkeletalMeshActor1 (feet 49, head 197, height 148)`）。
- `Source/LingXuJie/LXJCreationWidget.cpp`（`CharMakePanelCheck`）：静态组件 12 个（两性×6）网格/父组件/挂点断言、
  拳 follower 网格与 `GetBaseComponent()==BaseComp` 断言、`SetSelection` 逐性格逐行 0..5 显隐断言；`ScaledParts` 34→36、
  `RotatedParts` 17→18（含 2 个拳 follower）；`INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes`。

**验证**：

```bash
py Tools/export_creation_weapons.py --check
# 期望：CREATION_WEAPONS_EXPORT: PASS (12/12 models)（逐件 err_pos=0.00e+00 err_nrm=0.00e+00 OK）
py Tools/build_creation_weapons.py --verify-inputs
# 期望：CREATION_WEAPONS_INPUTS: PASS（12 models, 14 material blocks, 5 materials）
bash Tools/import_creation_weapons.sh
# 期望：CREATION_WEAPONS_BUILD: PASS (12/12)；CREATION_WEAPONS_IMPORT: PASS
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 编辑器非 PIE
# 期望：CREATION_WEAPONS: PASS meshes=12 materials=5 problems=0
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：CHARMAKE_SCENE_BUILD: PASS（65 actors、preview stand-in feet 48.85 -> actor z -48.85）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE
# 期望：CHARMAKE_PANEL: PASS failures=0 | INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 浮窗 PIE
# 期望：CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
```

**截图/证据**：浮窗 PIE SlateInspector Screenshot → `Saved/Screenshots/LXJ513_pie_sword.png`（默认剑，与 LXJ-512 同取景）、
`LXJ513_pie_kwon.png`（两前臂蓝护腕，Leader Pose）、`LXJ513_pie_do.png`（右手大刀）、`LXJ513_pie_chang.png`（右手红杆金枪）、
`LXJ513_pie_gung.png`（左手弓）、`LXJ513_pie_amki.png`（两前臂金色暗器）；女性 `LXJ513_pie_female_{kwon,do,amki}.png`；
裁切 `Saved/scratch/lxj513_kwon_crop.png`。PIE 日志 14 条 `CHARMAKE: weapon sex N row R <mesh> attached to <bone>` + 2 条
`leader pose follower on base`。导入日志 `Saved/Logs/creation_weapons_import.log`（`13210 skeletal SK_CreationWeaponKwonM
slots=2 bones=95 physics=None`、`w13210 … bones=96`、各静态件 `bounds_extent`）。两次 `live_compile`（第一次
`error C2039: "GetLeaderPoseComponent": 不是 "USkeletalMeshComponent" 的成员` → 改用官方 `GetBaseComponent()`）。

**盲区（不得声称）**：没有固定客户端各武器站姿截图可逐像素对照（朝向/位置只验证"挂客户端 ShowWeapon 骨骼、相对单位、无
额外偏移"+ 截图观感合理）；拳客户端 `_L` 变体文件不存在、UE 用 Leader Pose 跟随 base 双前臂（数据两 mesh 各 100% 权重到
`Bip01 R/L Forearm`）；`fShineStrength` 只复刻 0/非 0 开关（21210 shine 7.0 的 D3D 高光强度未还原）；女性剑仍用
`SM_PlayerSword`（w11210 未换）；拳/弓站姿动画本身把根骨抬高约 11 cm 且前倾使固定机位下拳姿头顶接近/超出画面上沿
（机位/站姿未改，非本卡回归）；`w15210` 女性刀模型比男性小（源数据如此）；未跑 `run_tests.sh`；C++ 只走 Live Coding
（磁盘模块仍 17:27 构建）。

## 15. LXJ-514：创建界面左侧助手「香香」+ 武器提示气泡（可解码部分，2026-12-17 实测）

**来源（固定客户端，只读）**：`Image/2D/helper.tif`（sha `a5300044…`，512×128 RGBA，6 帧 60×80 精灵）；
`Image/image_path.bin`（`a1209a94…`，index 22 → `./image/2D/helper.tif 512 128`）；`Image/InterfaceScript/Helper.bin`
（`$HELPER`，`7e2270f8…`：`#SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 116 #HELPERINFO 10 500 60 80 5000`，`$MOTION 0` 6 个
`#ADDSPRITE 22 rect 100`：rect (67,25)-(127,105) 起每帧 +64 x，y 25..105）；`Image/InterfaceScript/34.bin`
（`$HELPERSPEECHDLG`，`6d75d928…`：`#POINT 100 100 225 391`、`#SCREENBASE 4 #OFFSET 10 -50`、`#ACTIVE 0`、
`#AUTOCLOSE 0`、`#LINEHEIGHT 20`、`#TEXTRECT 10 15 202 385`、`#BALLOONIMAGEBORDER 8`、`#BALLOONIMAGETOP/MIDDLE/BOTTOM`
各 3 片 atlas 1.tif (555..575, 393..415)、`#BALLOONIMAGETAIL (0 579 393 594 409)`、`$BTN HSI_EXITBTN #POINT 295 0 13 13`
三态 (925,11)-(938,24)/(925,24)-(938,37)/(925,37)-(938,50)）；`Image/HelperSpeech_List.bin`（`245d692c…`，150 页
`#PAGEINFO n 1 0` + `#DIALOGUE n`）；`char_make_options.tsv` 武器 `dwHelperData` = 2,4,3,5,6,7；
**`Image/Helper_Msg.bin` blocked**（CMHFile base 15042016 密钥未知）→ 150 条对话文字不可解码。
客户端行为（`Saved/scratch/original_render_audit/CharMakeFull.cpp:79-80`、`CharMakeManager.cpp:413-438`）：`Init` 后
`HELPERMGR->Init(); ShowRespect(1, FALSE);`；CE_WEAPON → `SetActive(TRUE)`，仅当 `pHelpDlg->IsListEmpty()` 时
`ChangeSpeechDlg(option->dwHelperData, FALSE)`；离开状态 `Release()`。

**实现**：

- `Tools/prepare_helper_ui.py`（新，`--check`）：解码校验上表并写 `Assets/UI/char_make/helper_ui.json` +
  `T_HelperSprite.png`（512×128 RGBA，`helper.tif` 原始条带直读，sha `55f78535…`）+ `T_HelperBalloon.png`（33×33 RGBA，
  把 9 片 1px 图集切片折叠成 9-slice 贴图：8px 边 + 17px 中心 + 8px 边，中心 rgba 240,240,240,255，sha `c2de8825…`；
  1px 切片直接 UV 拉伸会被双线性滤波洗成半透明——首次 PIE 实测气球透出场景，折叠 + `DrawAs=Box, Margin 8/33` 后不透明）。
- `Tools/build_helper_ui.py`（新，`bash Tools/uepy.sh Tools/build_helper_ui.py`，幂等）：官方 `AssetImportTask` +
  `TextureFactory` 导入 `/Game/UI/CharMake/T_HelperSprite`（512×128）与 `/Game/UI/CharMake/T_HelperBalloon`（33×33），设
  `TEXTUREGROUP_UI`、`TMGS_NO_MIPMAPS`、`TC_EDITOR_ICON`、`sRGB=True` → `HELPER_UI_TEXTURE: PASS (2 texture(s))`。
  （`TextureFactory` 在 5.8.4 没有 `srgb` 属性，import 后 `set_editor_property` + save，同 T_CharMakeAtlas/T_LoginBar 路径。）
- `Source/LingXuJie/LXJCreationWidget.h/.cpp`（**新增 UPROPERTY/UFUNCTION → 类布局变化**：`editor_restart.py --action close
  --reason "class layout change: …"` → `bash Tools/build_all.sh --skip-level`（Result: Succeeded，module 18:41:06）→
  `EditorGuard -Action restart` → `SetupLayout.ps1` → `build_creation_scene.py`）：
  `HelperSprite`（`UImage`，T_HelperSprite 6 帧 UV 选区 60×80，`NativeTick` 100 ms/帧循环；根画布锚左中 anchors (0,0.5)
  position (10,116) → 设计 1024×768 下 (10,500)，与 `#HELPERINFO 10 500` 一致）；`HelperSpeech`（`UCanvasPanel`，初始
  `Collapsed`；锚左中 position (10,-50) → (10,334)，225×391；`HelperBalloon` = T_HelperBalloon Box brush margin 8/33、
  `HelperBalloonTail` = atlas (579,393)-(594,409) 放底边左侧外探 8px、`HelperSpeechText` = TEXTRECT (10,15)-(202,385)
  行高 20 **文字留空**、`HelperSpeechClose` = 13×13 三态按钮放气泡右上角，`OnHelperSpeechClose` 隐藏清空）；行为：
  `StepChoice`/`SetSelection` 改 Weapon 且 `HelperSpeechPage == 0` → `ShowHelperSpeech(Weapon)`（`WeaponHelperData[6]`），
  已开时再切武器不换页（`IsListEmpty`），关闭/`ResetSelection` 隐藏；`CharMakePanelCheck` 增断言 + `INFO helper` 行。

**验证**：

```bash
py Tools/prepare_helper_ui.py --check
# 期望：HELPER_UI_PREPARE: PASS (512x128 RGBA, 6 frames, 150 speech pages, weapon helper 2,4,3,5,6,7)
#       balloon tile: 33x33 (border 8, centre 17, margin 0.242424, centre rgba [240, 240, 240, 255])
bash Tools/uepy.sh Tools/build_helper_ui.py
# 期望：HELPER_UI_TEXTURE: PASS (2 texture(s))
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded；module: 18:41:06
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE
# 期望：CHARMAKE_PANEL: PASS failures=0 | … | INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 浮窗 PIE
# 期望：CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
```

- SlateInspector（`Observe(w9)` → Snapshot）：初始树有 `image [size=60,80]`（HelperSprite，pos 652,841）；点武器右箭头
  `b27` 后出现 `image [size=225,391]`（HelperBalloon）+ `image [size=15,16]`（尾）+ `button [size=13,13]`（关闭 b30）+
  武器文本 `拳`；点 `b30` 后三者从树中消失、`image [size=60,80]` 仍在。三次快速截图裁切 (8,500)-(80,590) 两两 diff
  像素差 >12 者 1791/1367/2145（精灵帧在推进，背景也随站姿动画变化）。
- 截图：`Saved/Screenshots/LXJ514_pie_helper.png`（默认：香香在左侧 mid 区域 (10, 0.5H+116)）、
  `LXJ514_pie_helper_speech.png`（武器 拳：白色不透明圆角气泡 225×391 + 左下尾 + 右上关闭按钮；文字区空白）、
  `LXJ514_pie_helper_closed.png`（关闭后香香仍在）。两次 `live_compile`（首次在 UBT 重启后用于 T_HelperBalloon 版本，
  第二次 UBT 18:41:06 落盘后重开编辑器复跑 panel check 仍 PASS，确认磁盘模块与验证代码一致）。

**盲区（不得声称）**：**气泡文字为空**——`Helper_Msg.bin`（CMHFile base 15042016，145 个 blocked 之一）密钥未知，研究区
未解码；不编造文本。没有原作用户截图可对照：锚点 4 = 左中锚由 Helper.bin `#OFFSET 10 116` + `#HELPERINFO 10 500` 数值
反推；气泡位置 (10, 0.5H-50)、尾图位置（脚本无坐标，放底边左侧）、关闭按钮（脚本 `#POINT 295 0` 超出 225 宽，改放右上角）、
`#HELPERINFO` 末尾 `5000` 的含义、`ShowRespect(1, FALSE)` 的 respect 语义、文字颜色（脚本无 `#FGCOLOR`）均未验证；气泡
逐页翻页/自动关闭（`#AUTOCLOSE 0`）未做；`dwHelperData` 常量表来自 `char_make_options.tsv` 未改 DataTable 结构；
未跑 `run_tests.sh`。

## 16. LXJ-515：创建预览站姿动作换回角色自己的动作表——修男性长袍塌成黑三角（2026-12-17 实测）

**背景**：owner「太离谱了，男性角色有弄好么」。此前 PIE 截图里男性创建预览是短蓝上衣 + 白色大裤腿 + 胸口黑色三角，
`Docs/reference/charmake_front.png` 的长蓝袍（前襟垂到膝、青绿腰带垂带、白侧摆）不见。

**根因（测量）**：
- 创建预览一直播放 `Titan.pak` 的 `stand_default.anm` / `stand_gum.anm` 等 `stand_*` 家族（`creation_motion_sources/`）。
  该家族属于放大版泰坦模型，对 96 骨骨架的**布条辅助骨**（`Bone01..Bone27` 等，23000 长袍权重引用 22 根、w23000 21 根）
  其恒定旋转键与 `.mod` 绑定局部旋转（`node_tm` `-axis·sin(a/2), cos(a/2)`）差 **mean 136–141° / max 180°**
  （`Saved/scratch/lxj515_diag_pose.py` 测得 `Bone01/03/05/06/...` 骨链翻折 → 前襟变三角）。
- 角色自己的动作表在 `man.chx` / `woman.chx`（466 槽；第 N 槽 = `Character.pak` 的 `m###.anm` / `w###.anm`，
  `m001`=#2813…`m009`=#2821、`w001`=#4847…`w009`=#4855，顺序与槽位一致）。槽位排法（实测）：
  第 1 槽站姿（`ChangeMotion(1)` 默认，与参考图同姿）、第 4..9 槽 = 六种持械站姿（`eMotion_Battle_Gum_Standard + 0..5`，
  武器行顺序 剑/拳/刀/枪/弓/暗器：m005 抱拳架、m009 掷姿）、第 10..15 槽 = 六种 walk、第 16..21 槽 = 六种 run
  （`m010..15` 步态交替、`m016..21` 抬腿跑循环；`m016..m021` 同为 81 tracks/0.77 s 一组）、第 282..305 槽 =
  `m_gum_01..04`/`m_kwon_01..04`/…（6 武器 × 4）。
- 这些角色动作对布条骨的偏差 **mean 7.8–15.9° / max 26.0°（男）43.8°（女）**（全键，`Tools/creation_motions_check.py`）。

**修改**：
- `Tools/extract_character_sources.py`：`CHARACTER_MOTION_ANMS` 加 14 个动作源（m001/m004..009、w001/w004..009）进
  `PACK_PATTERNS`；`py Tools/extract_character_sources.py` 写入 `Assets/Moxiang/client_sources/anm/`（不进 git；
  旧的 `stand_default.anm`/`stand_gum.anm` 保留不动，其它工具仍用）。
- `Tools/export_mod_anim_gltf.py`：新增 `--clip-names a,b,c`（按 .anm 顺序覆盖输出动画名；不传时仍取 basename）。
- `Tools/export_creation_parts.py`：`STANCE_MOTION_SOURCES` 把 base 的 7 个逻辑 clip 名映射到槽位文件
  （男 m001/m004..m009、女 w001/w004..w009），调导出器时带 `--clip-names stand_default,stand_gum,…`；
  glTF 内动画名不变 → UE 资产名 `SK_CreationBase<stand_*>` / `SK_CreationBaseW<stand_*>` 与 C++ 全不动。
  hair/face 单件任务的 `stand_default` 单片段保持原路径。
- 重导两性 base（`py Tools/export_creation_parts.py --library all --only creation_base,creation_base_w`）：与旧 glTF 对比
  `nodes/meshes/skins/materials/scenes` 全同、mesh 视图与 IBM 定义全同，**只有 animations 变化**（通道数 44–50 → 88–106）。
- GUI 重导：`bash Tools/uepy.sh Tools/import_creation_base.py`、`bash Tools/uepy.sh Saved/scratch/import_creation_base_w.py`
  → 各 `CREATION_PARTS_BUILD: PASS (1/1)`（男 8 动画/8 槽含旧 `SK_CreationBase_Anim`；女 7 动画/3 槽）。
- `Tools/creation_motions_check.py`（新，纯 stdlib）：14 源 sha256 + `man.chx`/`woman.chx` 第 1、4..9 槽指向 +
  源动作布条骨全键角差 + 导出 glTF 7 段 clip 的布条骨通道 vs 节点绑定旋转，阈值 60°。
  重导前旧 glTF 实测 FAIL 14 条（175.7–180.0°，说明门禁拦得住）；重导后 PASS。
- 场景重建 `bash Tools/uepy.sh Tools/build_creation_scene.py`：`preview stand-in bounds feet -96.87 -> actor z 96.87`
  （新站姿根骨平移不同，按新包围盒落地；旧 Titan 时是 feet 48.85 → actor z -48.85）；`CHARMAKE_SCENE: PASS failures=0`。
- 浮窗 PIE（校验：`CHARMAKE_PANEL: PASS failures=0 … INFO helper …`；`CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`）
  与截图：男性默认剑姿 `Saved/Screenshots/LXJ515_pie_male_sword.png`——长袍前襟垂到膝、青绿腰带 + 垂带、白侧摆、
  绑腿布鞋，无黑三角；六行 `LXJ515_pie_male_{kwon,do,chang,gung,amki}.png`（拳=抱拳架 + 红拳套、刀=垂臂持刀、
  枪=扛肩红枪、弓、暗器=掷姿）；女 `LXJ515_pie_female_sword.png`（绿袍完整）；编辑器 `LXJ515_editor_view.png`。
  `log_scan RESULT: 0`。

**复现与期望**：

```bash
py Tools/extract_character_sources.py
# 期望：written {'mod': 0, 'anm': 14, ...}；Assets/Moxiang/client_sources/anm/ 出现 m001/m004..m009、w001/w004..w009
py Tools/extract_character_sources.py --check
# 期望：RESULT: store complete
py Tools/creation_motions_check.py
# 期望：CREATION_MOTIONS: PASS sources=14 slots=14 cloth_bones=22/21 male_cloth_max=26.0 female_cloth_max=43.8 gltf_clips=14 gltf_cloth_max=43.8
py Tools/export_creation_parts.py --library all --only creation_base,creation_base_w
# 期望：2 of 2 exported；clips=stand_default,stand_gum,stand_kwon,stand_do,stand_chang,stand_gung,stand_amki
py Tools/export_creation_parts.py --library all --check
# 期望：34 part glTF(s) present；creation_base / creation_base_w clips 7 支
bash Tools/uepy.sh Tools/import_creation_base.py
# 期望：CREATION_PARTS_BUILD: PASS (1/1)（8 animation(s)、8 slot(s)）
bash Tools/uepy.sh Saved/scratch/import_creation_base_w.py
# 期望：CREATION_PARTS_BUILD: PASS (1/1)（7 animation(s)、3 slot(s)）
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# 期望：CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=22 failures=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE
# 期望：CHARMAKE_PANEL: PASS failures=0 | … | INFO helper: … pages=5/5
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 浮窗 PIE
# 期望：CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
```

**盲区（不得声称）**：**`eMotion_Battle_Gum_Standard` 的枚举数值未从固定客户端源码/二进制取得**——「第 4..9 槽 = 六种
持械站姿、顺序 剑/拳/刀/枪/弓/暗器」由 `man.chx` 槽位排法（10..15 walk 六种、16..21 run 六种、命名 `m_gum_01..04`/
`m_kwon_01..04` 位于 282 起）+ 姿态语义（m005 抱拳、m009 掷姿、枪 m007 扛肩）+ 布条骨一致性推出；**没有原作创建界面
截图逐帧对照**；`stand_default`（m001/w001）只用于编辑器 stand-in；同一动作在不同身高/体格缩放下的衣摆穿插未逐件目检；
世界玩家 `SK_Character_Stand` 的旧 Titan `stand_default` 未改（不在本卡范围）。重导后男 base 的包围盒在 PIE 日志为
feet -97/head 52（旧 49/197）——由 C++ 着地定时器按 `PreviewBaseBounds` 实时落地，截图站立正常；编辑器 stand-in
的 actor z 随重建改为 96.87。

## 17. LXJ-516：世界玩家角色 stand/walk/run 动画源换回 man.chx 第 1/2/3 槽（2026-12-17 实测）

**背景**：LXJ-515 修正了创建预览的 `stand_*`（Titan 家族）问题后，同一份 `Titan.pak`/研究区 Titan 动作族
仍被世界玩家角色使用：`Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`（→
`/Game/.../PlayerCharacter/SK_ManImport/.../SK_Man`）的 `stand_default`（`creation_motion_sources/stand_default.anm`）、
`walk_default`/`run_default`（研究区 `extracted/Titan/*.anm`；`lxj_sources` 解析为 None）。三条 Titan clip 的根骨平移
`(0.035,0.362,-1.406)/(0.017,0.092,-1.446)/(-0.016,0.092,-1.436)`（glTF 米）带 ±1.4 m 泰坦坐标偏移，世界玩家靠
C++ `FEET ONCE` 落地（LXJ-487：`delta -104.6`）。`m_gum_01` 已是 Character.pak 的 man.chx 第 282 槽。

**man.chx 槽位排法（本节补全，实测）**：第 1 槽 = 站姿 `m001`（2.000 s/80 tracks）；第 2 槽 = 默认行走 `m002`
（0.800 s/79 tracks，双脚交替，与武器 walk 组 m010..15 同构）；第 3 槽 = 默认奔跑 `m003`（0.767 s/83 tracks 抬腿跑）；
第 4..9 槽 = 六武器站姿（LXJ-515）；第 10..15 槽 = 六武器 walk；第 16..21 槽 = 六武器 run；第 282 槽 = `m_gum_01`。
m001/m002/m003 还带 `Bone_R`/`Bone_L` 武器挂点轨（m001 把 `Bone_R` 放在 (−17.6,153.8,14.2) = 肩后横剑位；
m004/m_gum_01 无挂点轨 → 跟手骨）。

**修改**：`Tools/extract_character_sources.py` `CHARACTER_MOTION_ANMS` 加 `m002.anm`/`m003.anm`（写入
`Assets/Moxiang/client_sources/anm/`，sha `0a3dec67…`/`2cf59d07…`）；`Tools/export_player_character.py`
`CLIP_MOTIONS = {stand_default:m001, walk_default:m002, run_default:m003, m_gum_01:m_gum_01}`，改用
`lxj_sources.sources.anm(stem)`，导出带 `--clip-names stand_default,walk_default,run_default,m_gum_01`，导出后断言 glTF
动画名与源 basename；重导 `PLAYER_CHARACTER_EXPORT: PASS`、`PLAYER_CHARACTER_BUILD: PASS`（15 槽/95 骨/Bone_R）；
新旧 glTF 仅 animations 变（nodes/meshes/skins/materials 同；通道 48/44/49/91→96/92/99/91）；编辑器读回
`SK_Manstand_default` 2.000 s / `walk` 0.800 s / `run` 0.767 s / `m_gum_01` 2.033 s。

**验证（`L_ReplicaMap17` PIE，`StartPIE {"options":{}}`）**：`Tools/player_weapon_check.py` → `PLAYER_SWORD: PASS
materials=2 socket=Bone_R mesh=SM_PlayerSword`（`ANIM_STATE: Stand`）；`FEET ONCE: soles 3684.3 capsule 3705.8 delta +21.5`
（旧 -104.6）；`AutoDrive` 日志 `CLIP -> Run` → `AUTODRIVE: swing at 2.5s` → `CLIP -> Sword (speed 495)` → `CLIP -> Stand`
（另有 `CLIP -> Walk (speed 578)`）；截图 `Saved/Screenshots/LXJ516_player_stand.png`（Stand，双臂下垂、剑按挂点轨横在
肩后）、`LXJ516_player_run.png`（Run）、`LXJ516_player_sword.png`（Sword `m_gum_01`）。`StopPIE` 后重开
`L_CharMake`、视口相机设回 `2624,-1853,156 yaw 0.3 pitch -6.4`、`CHARMAKE_SCENE: PASS failures=0`、`Status` 65 actors
/ windows none。完整细节见 `Docs/CHARACTER-PLAYER-REBUILD.md` §6。

**盲区**：第 2/3 槽 = walk/run 由步态实测 + 槽位排法推出（无源码枚举数值）；世界角色持剑用默认（非持械）clip
（C++ 状态机只 4 条 clip）；未逐帧对照客户端步频；世界外观仍未应用；m001 `Bone_R` 肩后横剑位未做客户端像素对照。


## 18. LXJ-517：静态武器网格改挂点骨局部空间 `inv(node_matrix)`——修创建预览剑斜穿身前（2026-12-17 实测）

**背景（owner「继续，还有我感觉男性的体型有点像女性，你是不是哪里搞错了」）**：底层实测创建男装配全是男部件，
无女性数据混入——`23000 / m_hand01 / 27000 + m_hair01 / m_face01`（`export_creation_parts.py` 男 profile）；男 96 骨
骨架关节位置同 `m_body01`（`L/R UpperArm [11.7,134.8,−14.0]/[−7.2,136.5,8.3]`、`Pelvis [−0.2,88.9,−2.0]`、`Head
[−1.1,148.0,−6.7]`，女 `w23000/w_body01` 为 139.7 / 93.8 / −1.0 且裙宽 88.6 vs 59.2 cm）；身高 168.8 cm ≈ 客户端
`CHACRACTER_TALL` 170；`Height/Build` 默认 0.5 → 缩放 1.0（客户端 `ApplyScale = 0.9 + rate*0.2`）；中性站姿离线
客户端公式渲染与参考图逐项一致。观感来源（测量）：默认站姿 `m004`（客户端 `CharMakeManager.cpp:502`
`ChangeMotion(eMotion_Battle_Gum_Standard + weapon)`）躯干侧转 ~50°，蓝袍正面投影肩宽/身高比从参考图/`m001` 的 0.32
掉到 0.18，加上**剑挂点错位**（剑身 1.57 m 横穿腰前：带状宽度 0.42）与 `m_hair01` 刘海遮眼 → 沙漏轮廓。

**根因（源侧实测）**：静态武器 `.mod`（0 骨）的 `node_matrix` 精确等于所挂手/前臂骨绑定矩阵——11210 / 15210 / 17250 =
`Bip01 R Hand`、19210 = `Bip01 L Hand`、21210_r/l = `Bip01 R/L Forearm`（`dR 0.000 / dt 0.00`）。客户端渲染挂接对象
`vertex_world = raw × inv(object node_matrix) × 挂点骨 result`（`Saved/scratch/research/GXObject.cpp:392,441,835`；
lunaref `geom_obj.cpp` `ResetTransform/CommitDevice`、`object.cpp` `CBaseObject::SetFrame`）。旧导出
（`replica_model_gltf.build_model`；批量 `11210` 同）忽略 `node_matrix`、以顶点均值居中 → UE 挂到骨上（相对单位）
得 `(raw − mean) × boneWorld`：11210 握点离手 30 cm、剑身朝向偏 ~90°（离线客户端公式 `sword_client_m004.png` 剑尖
朝向画面右上 vs UE 公式 `sword_ue_m004.png` 横穿身前 = 修复前 PIE 截图）。

**修改**：① `Tools/replica_model_gltf.py::build_model(..., bone_local=False)`：True 时每网格对象位置/法线乘
`inv(node_matrix)`（行向量）、`centre=[0,0,0]`（原点 = 挂点骨原点、不做顶点均值平移）。② `Tools/export_creation_weapons.py`：
静态武器 `bone_local=True`（原 `mirror_gltf_x` 不变，与镜像后的创建骨架一致）；`WEAPONS` 加男性剑
`11210 → SM_CreationWeaponSwordM`（13 件）；`--check` 新增独立 `bone_local_problems`（导出 POSITION == cp(raw ×
inv(node_matrix)) 镜像，≤1e-4 m）。③ `Tools/build_creation_weapons.py`：`MATERIAL_SPECS` 加 `gum2` 两块（shine 0.8 →
`M_Char_gum2` 默认 Specular；shine 0 → `M_Char_gum2_nospec` Specular 0；均单面）；`spec_for_texture(texture, block)`
按 shine 选材质；材质表改按材质名索引。④ `Source/LingXuJie/LXJFrontEndModes.cpp`：row 0 男剑 `CREATION_SWORD_PATH_M =
.../CharMakeWeapons/11210/SM_CreationWeaponSwordM`、女仍 `SM_PlayerSword`；`LXJCreationWidget.cpp` 面板检查期望同步；
⑤ `Tools/build_creation_scene.py` / `Tools/charmake_scene_check.py`：editor stand-in 剑换新资产。⑥ 重导 13 glTF →
关闭 GUI 编辑器官方 commandlet `bash Tools/import_creation_weapons.sh`（`CREATION_WEAPONS_BUILD: PASS (13/13)`）。
**过程坑**：只改静态常量表（数据）时 Live Coding 报 succeeded 但 PIE 仍出 `SM_PlayerSword`（Live Coding 只 patch
函数）→ `editor_restart.py --action close` → `bash Tools/build_all.sh --skip-level`（UBT 真编，模块 20:03:19）→
`EditorGuard -Action restart` + `SetupLayout`。

**验证**：`py Tools/export_creation_weapons.py --check` → `CREATION_WEAPONS_EXPORT: PASS (13/13 models)`（静态件
`bone_local` 误差 1.4e-8..1.2e-7 m、镜像 err 0）；`py Tools/build_creation_weapons.py --verify-inputs` → 13 models /
16 blocks / 7 materials `CREATION_WEAPONS_INPUTS: PASS`；`bash Tools/uepy.sh Tools/creation_weapons_check.py` →
`CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0`（`BOUNDS SM_CreationWeaponSwordM ue=(13.45,78.97,4.21)
gltf_bone_local=(13.45,78.97,4.21)`）；浮窗 PIE `charmake_panel_check` → `CHARMAKE_PANEL: PASS failures=0 | INFO weapon:
male socket Bone_R parent SkeletalMeshComponent0 mesh SM_CreationWeaponSwordM, cancel male=1 female=0`；
`creation_weapons_check.py` → `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；截图
`Saved/Screenshots/LXJ517_charmake_male_sword.png`（默认男性创建预览：右手握柄在腰侧、剑尖斜向画面右上，与离线客户端
公式 `Saved/scratch/lxj517/sword_client_m004.png` 同向；并排对照 `Saved/scratch/lxj517/after_client_vs_pie.png`）、
编辑器视角 `Saved/scratch/lxj517_view2.png`。`StopPIE` 后 `L_CharMake` × 创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4`、
`CHARMAKE_SCENE: PASS failures=0`、`Status` 65 actors / windows none；`log_scan RESULT 0`、`preflight ready`、
`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest_skill up to date`、`retro check OK (96 lessons, L096)`。

**盲区**：世界玩家 `SM_PlayerSword`（`/Game/Replica/Characters/Character/11210` 复制件，世界玩家 `SK_Man` 未镜像、
与创建骨架手性相反）仍是旧模型空间网格、未修（另案）；女性 row 0 仍 `SM_PlayerSword`（w11210 未导出）；默认站姿
`m004` 与 `m_hair01` 刘海遮眼属客户端源码动作 / 原部件数据，未改；`eMotion_Battle_Gum_Standard` 数值仍是推断（4）；
无原作创建界面截图可逐像素对照；未跑 `run_tests.sh`（无逻辑改动）。

## 19. LXJ-518：创建预览发型/脸型贴图按 mod 材质块扩展名选变体（`.tif` 翻转 / `.tga`→`.dds`，2026-12-17 实测）

**背景**：owner「武器好像正常了。眼睛好像没有，还有头发好像没对。」。实测：同一 stem 的 `.tif` 与 `.dds` 是**不同的图**，
mod 材质块写的扩展名才是权威——`.tif` 图要对 mod UV 做 **V 翻转**（`Saved/scratch/lxj518/conv_test.png`：`m_face02.tif` 翻转
出正常脸、不翻转无眼；`w_hair01.tif` 翻转发丝顺；`hair03_flip_compare.png`），`.dds` 图不翻转（`hair_tex_matrix.png` 第 3 格：
`m_hair01.dds` 渲染出细致深色短发；`m_face01.dds` 是无眼贴图集）。材质块表：脸 `.tif`；发 `m_hair01/02/04/05`、
`m_hair_11..13`（`m_hair_11`→`m_hair_12.tga`、`m_hair_12`→`m_hair_11.tga` 交叉）、`w_hair02/04/05/_11..13`、`m_hands` 为 `.tga`；
`m_hair03`、`w_hair01/03`、`w_hair_12`(=`w_hair_13.tif`) 为 `.tif`。旧管线 `build_character.texture_source(stem)` 不看扩展名
（`lxj_sources.sources.texture` 优先 tif，`Saved/converted_textures/m_hair01.png` 即 tif 来源）→ `T_m_hair01` 平涂（“头发没对”）；
`m_face01` 命中旧缓存 `Saved/converted_textures/m_face01.png`（dds 解码）→ `T_m_face01` 无眼（“眼睛没有”）；`ensure_texture`
资产存在即不再重导。

**修改**：① `Tools/tif_to_png.py`：保留原 `read_rgba`/`convert` 接口（LXJ-410 alpha 用途），TIFF 解码放宽到 8-bit RGB/RGBA；
② `Tools/build_character.py`：`texture_variant(stem, ext)`（`.tif`→tif+flip 缓存 `<stem>__tif_flip.png`；`.tga`/`.dds`→dds 缓存
`<stem>__dds.png`；源不在盘上→旧路径）、`texture_source(stem, ext=None)`、`ensure_texture(stem, ext=None)`（规则绑定的纹理按
sha1 导入戳 `Saved/converted_textures/imported_textures.json` 变化时 `replace_existing` 重导；旧的 `<stem>.png` 缓存仅旧路径用）；
③ `Tools/build_creation_parts.py::assign_materials` 传材质块扩展名，新增 `--materials-only`（不重导网格，只重贴图/材质槽）；
`Tools/build_creation_previews.py` 同步；④ 新增 `Tools/import_creation_textures.py` / `import_creation_textures.sh`（官方
commandlet，GUI 关闭，`--library all --materials-only`）与 `Tools/creation_textures_check.py`（逐件核对变体规则、缓存 sha1 导入戳、
UE 贴图资产与材质采样）。

**验证**：`py Tools/tif_to_png.py m_face01.tif … --flip` 输出 `tif_to_png: 256x256 RGBA (samples=4) flip=True`，与 PIL 解码+翻转
逐像素 max diff 0（`m_face01/m_hair03/w_hair01/face_a`）；`read_rgba` alpha 统计 non255=2428 / zero=276（同 LXJ-410）；pilot
`m_face01,m_hair01`（编辑器内）→ `T_m_face01`/`T_m_hair01` 导出 PNG 对期望图 mean abs diff 0.00 / max 0；commandlet
`bash Tools/import_creation_textures.sh` → `CREATION_PARTS_BUILD: PASS (34/34)`（29 张重导 + pilot 2 张；再跑一次 `reimport` 0 行 =
幂等）；`bash Tools/uepy.sh Tools/creation_textures_check.py` → `CREATION_TEXTURES: PASS faces=15 hair=16 skipped=1 problems=0`
（skip = `w_face07:w_face_new_01.tif` 既缺）；`charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`；
`creation_weapons_check.py` → `CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0`；浮窗 PIE `charmake_panel_check.py` →
`CHARMAKE_PANEL: PASS failures=0`、`creation_weapons_check.py` → `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；
HighResShot `Saved/Screenshots/LXJ518_charmake_male.png`（默认男性预览：眼睛可见、棕色短发发丝正确）+ 编辑器近景
`Saved/scratch/lxj518/editor_head3_face5x.png`；`StopPIE` 后创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4`、`Status` 65 actors
windows none；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、
`harvest_skill up to date`、`retro check OK (97 lessons, L097)`。

**盲区**：`w_face07` 的 `w_face_new_01.tif` 早年未提取（skip，沿用旧资产）；`m_hair_11↔m_hair_12` 材质名交叉按数据原样；
未与真实客户端创建界面截图逐像素对照（仅对齐参考裁切 `Docs/reference/charmake_front.png` 的可见特征）；`M_Char_m_face01`
仍是不透明面材质（未接 TIF alpha 的透明眼睑路径，LXJ-410 只在旧 replica 角色上做过）；女性其它发型/脸型仅过规则读回未逐项目检；
未跑 `run_tests.sh`（无 C++ 改动）。

## 20. LXJ-520：创建预览女性剑 `w11210` 骨局部镜像导入（2026-12-18 实测）

- 创建武器行 0 女件换女性源 `w11210.mod`：0 骨 190v/310tri、2 个 `gum2.tga` 块（`flag=0x1` shine 0.8/0.0 → `M_Char_gum2`/`M_Char_gum2_nospec`），
  与 `11210` 同拓扑但长度不同（导出骨局部 UE extent `(15.19,65.89,2.85)` cm vs 男 `(13.45,78.97,4.21)`）。
- `Tools/export_creation_weapons.py` 加 `w11210 → SM_CreationWeaponSwordW`（14 件），同 LXJ-517 规则 `raw × inv(node_matrix)` + mirror-x；
  `w11210` 的 `node_matrix` 不等于女性 rig（w_hair01/w_body01 等）的 `Bip01 R Hand` 绑定矩阵（max diff 24.8；只有 w_17250/w21210_r/l 精确相等），
  按客户端公式原样用存储矩阵。`LXJFrontEndModes.cpp` row 0 女路径 → `.../CharMakeWeapons/w11210/SM_CreationWeaponSwordW`；
  `LXJCreationWidget.cpp` `WeaponExpect` 同步；`creation_weapons_check.py` `meshes=14`、PIE 女 row0 `SM_CreationWeaponSwordW`。
- 验证：`py Tools/export_creation_weapons.py --check` → `CREATION_WEAPONS_EXPORT: PASS (14/14 models)`（w11210 `bone_local=2.69e-08`）；
  `py Tools/build_creation_weapons.py --verify-inputs` → 14 models / 18 blocks / 7 materials PASS；commandlet `bash Tools/import_creation_weapons.sh`
  → `CREATION_WEAPONS_BUILD: PASS (14/14)` 两遍（幂等）；UBT `build_all.sh --skip-level` `Result: Succeeded`（模块 13:44:50）+ 重开编辑器；
  `creation_weapons_check.py` 编辑器 `CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0`（`BOUNDS SM_CreationWeaponSwordW ue=(15.19,65.89,2.85) gltf_bone_local=(15.19,65.89,2.85)`），
  浮窗 PIE `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`（`STATIC sex 1 CreationWeapon row 0 mesh=SM_CreationWeaponSwordW`）；
  `charmake_panel_check.py` `CHARMAKE_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ520_charmake_female_sword.png`
  （侠女绿袍右手持 w11210）；`charmake_scene_check.py` PASS、创建机位恢复 `2624,-1853,156 yaw 0.3 pitch -6.4`、`log_scan RESULT 0`、`preflight ready`。
- 盲区：无原作女性创建界面截图可逐像素对照；w11210 `node_matrix` 与女性骨绑定不等（握持观感只做 PIE 截图人工确认）；女性 row 0 挂
  `Bone_R` 无额外偏移；其余武器既有现象未改；未跑 `run_tests.sh`（无玩法逻辑/反射改动）；未做打包/cook。证据见第 562 节。

## 21. LXJ-521：L_CharSelect 原版选角面板 UMG（`CharSelectDlg.bin`，2026-12-18 实测）

- 固定客户端 `Image/InterfaceScript/CharSelectDlg.bin` 解码（sha `a54ce8af…`、decoded sha `980c0db1…`、version 20153514 type 42
  cp949；**payload 外层 `$DLG` 缺最后 `}`**：14 `{` / 13 `}`，解析器允许顶层 EOF 闭合）+ `image_msg.bin` 文本 id 171/27/26/28/29/30。
  `Tools/prepare_char_select_ui.py` 写 `Assets/UI/char_select/CharSelectDlg.decoded.txt` 与 `char_select_layout.json`；`--check` PASS。
- `LXJSelectWidget` 从占位提示改为原版面板：197×345 右下锚 (-15,-90)、atlas `T_CharMakeAtlas` 底图 `(505,0)-(701,345)`、标题/标签
  `选择角色`、左右静态图 `(928,88)-(974,107)`/`(943,128)-(989,147)`、按钮三态 `(702,267..848,324)`：创建角色 (24,37)、删除角色
  (24,62，禁用——无持久化/服务端)、5 个槽 `$PUSHUPBTN` (24,130..230；槽 0 = 已提交 `FLXJCharacterDef.Name`，1–4 禁用)、连接 (24,270，
  黄色，有 def → `EnterWorld()`，无 def 记 `SELECT: connect ignored (no committed character)`)、注销 (24,295 → `BeginLogin()`)。保留
  Enter/Esc 键盘路径与 `SELECT_PROMPT: has_def=.. name=..` 日志。`LingXuJie.SelectPanelCheck` + `Tools/select_panel_check.py` 读回。
- 验证：`py Tools/prepare_char_select_ui.py --check` → `CHAR_SELECT_UI_PREPARE: PASS (CharSelectDlg 197x345, 5 slots, 4 buttons, texts 171/27/26/28/29/30)`；
  `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（module 13:57:51）；`bash Tools/run_tests.sh` → `completed=23 failed=0 / ALL TESTS PASSED`；
  浮窗 PIE 无 def：`select_panel_check.py` `SELECT_PANEL: PASS failures=0 | … slots 5 slot0=(empty)`、Enter → `SELECT: enter ignored
  (no committed character)`、Esc → `SELECT: escape -> login` / `FLOW: travel -> L_Login`、连接 → `SELECT: connect ignored (no committed character)`；有 def（flow commit `选角校验`）：
  `select_panel_check.py` `SELECT_PANEL: PASS failures=0 | … slot0=选角校验`；SlateInspector Snapshot/截图 `LXJ521_select_panel.png`；
  真实 Slate Click：槽 0 → `SELECT: slot 0 clicked name=选角校验`、连接 → `SELECT: connect -> world`、注销 → `SELECT: logout -> login`、
  创建角色 → `SELECT: button create -> character creation`（`FLOW: travel` 对应地图）；截图 `LXJ521_select_nodef.png`。
- 盲区：背景仍是空图 + 日光（97 号地图未建）；无 5 真实角色槽/删除/持久化/服务端（删除与槽 1–4 禁用）；静态图与标签语义未从源码
  核实；`#MOVEABLE 1` 拖动、按钮音效未做；无原作截图逐像素对照。证据见第 563 节。

## 22. LXJ-522：登录面板数据落盘（`IDDlg.bin` + `image_msg.bin`，2026-12-18 实测）

- 固定客户端只读解码：`Image/InterfaceScript/IDDlg.bin`（sha `4e6cbd94…`，decoded sha `e5531d5d…`，CMHFile version 20152059
  type 42 cp949）+ `Image/image_msg.bin`（sha `bf81d0d0…`，decoded sha `185524df…`）：文本 170 连接 / 23 账号 / 24 密码 / 25 登录 /
  224 取消；`$DLG MT_LOGINDLG` `197×150`、`#POINT 412 279 197 150`、`#SCREENBASE 5 #WINDOWBASE 5 #OFFSET 0 -30`、
  `#BASICIMAGE (0 702 0 899 150)`、3 `$STATIC`、2 `$EDITBOX`（`MT_IDEDITBOX` / `MT_PWDEDITBOX` `#SECRET 1`）、2 `$BTN`
  （`MT_OKBTN` 登录 / `MT_ENDBTN` 取消，三态 `(791,152)-(847,209)`）；图集 page 0 已在用 `/Game/UI/CharMake/T_CharMakeAtlas`。
- `Tools/prepare_login_ui.py` 写 `Assets/UI/char_login/IDDlg.decoded.txt` + `char_login_layout.json`，`--check` 逐字节复算：
  `CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)`；独立探针
  `py Saved/scratch/lxj522_verify.py` → `LOGIN_UI_VERIFY: PASS (IDDlg 197x150, texts 170/23/24/25/224, 3 statics, 2 editboxes, 2 buttons)`。
- 本卡不改 C++/UMG；登录面板 UMG（`ULXJLoginWidget`、`L_Login`、登录按钮走现有 `StartCharMake`、取消禁用）是下一张 LXJ-523。
- 盲区：`#SCREENBASE 5` 居中锚只是由 `#POINT 412 279` 与 1024×768 的算术推断，未从客户端源码证实；`#TEXTALIGN 1`/`#TEXTXY`/
  `#EDITSIZE`/`#MOVEABLE 1`/`#BTNCLICKSOUND` 未验证；无原作登录界面截图逐像素对照；未做账号认证/服务器/打包。

## 23. LXJ-523：L_Login 原版登录面板 UMG（`IDDlg.bin` 197×150，2026-12-18 实测）

- 新增 `Source/LingXuJie/LXJLoginWidget.h/.cpp`：消费 `Assets/UI/char_login/char_login_layout.json` 原值建 UMG——197×150 居中锚
  `(0.5,0.5)` position `(0,-30)`、`T_CharMakeAtlas` 底图 `(702,0)-(899,150)`、标题 `连接` `(15,3)`、标签 `账号` `(20,42,30,18)` / `密码`
  `(20,74,30,18)`、2 个透明 `UEditableTextBox`（底图 `(852,195)-(972,216)`，位置 `(58,41)/(58,73)` 120×21，密码 `SetIsPassword(true)`）、
  按钮 `登录` `(37,114,56,19)` / `取消` `(107,114,56,19)`（三态 `(791,152)-(847,209)`，取消禁用——无退出流程）。
- `ALXJLoginGameMode`：`PrimaryActorTick.bCanEverTick = true`、`HUDClass = AHUD::StaticClass()`（旧 `ALXJLoginHUD` 保留未实例化）；
  Tick 首次 `CreateWidget<ULXJLoginWidget>` + `AddToPlayerScreen(10)`；登录按钮 → `LOGIN: button login -> character creation` +
  `Flow->StartCharMake()`（无账号认证，不校验/发送输入）；`NativeConstruct` 保留 `LOGIN: HUD up (create-character entry points at the
  creation scene)`；Tick 的 Enter 边沿（`GLoginEnterHeld`）保留 `LOGIN: enter -> character creation` + `StartCharMake()`。
  `RunPanelCheck` + `LingXuJie.LoginPanelCheck` + `Tools/login_panel_check.py`。
- 验证：`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（module 14:47:15）；`bash Tools/run_tests.sh` → `completed=23
  failed=0 / ALL TESTS PASSED`；浮窗 PIE L_Login `bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0 | INFO
  dialog 197x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码; editboxes id(visible)/pwd(secret); buttons login enabled,
  cancel disabled`；SlateInspector Snapshot `w4`（1286×760）：text 连接/账号/密码、textbox `tb1/tb3` `(1245,672)/(1245,702)` 120×21、
  button 登录 enabled `b50` / 取消 disabled `b51`；真实 Click `b50` → `LOGIN: button login -> character creation` / `FLOW: travel ->
  /Game/Maps/L_CharMake (has character = no)` / `CHARMAKE: screen-space panel added`；截图 `Saved/Screenshots/LXJ523_login_panel.png`；
  第二轮 PIE `login_enter_check.py`（`LingXuJie.SelectEnterKey`）→ `LOGIN: enter -> character creation` / `FLOW: travel ->
  /Game/Maps/L_CharMake`；`StopPIE` → 加载 `L_CharMake` → 机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `CHARMAKE_SCENE: PASS failures=0`
  （actors=65）→ `Status.ps1`：editor pid 7976、level L_CharMake 65 actors、camera 2624,-1853,156、windows none；`log_scan RESULT 0`。
- 过程/偏差：① 新增 `LXJLoginWidget.cpp` 后 UBT unity 分组变化暴露 `LXJSelectWidget.cpp` 与 `LXJCreationWidget.cpp` 匿名命名空间
  辅助名冲突（`AtlasSize`/`MakeAtlasBrush`/`MakeAtlasImage`/`Place`），select 侧全部改 `Select*` 前缀并修 `Back` 遮蔽（L103 enforced
  measured），重新 `build_all.sh --skip-level` 成功；② 登录→创建 PIE 旅行首次加载 `L_CharMake` 的 7 个 `M_LZ_103_PROP_*` 动画道具 MIC
  缺 `used_with_skeletal_mesh`，引擎报 15 条 `LogSkeletalMesh/LogMaterial missing usage flag` + 7 条 `will recompile` 警告（预存在
  创建场景资产缺口，`Tools/build_creation_scene.py::prop_material_for` 未置位）；按规则查清后给 `Assets/Map/log_allowlist.json` 加 15 条
  带计数上限条目（注明清理方案），`log_scan` 回到 `RESULT 0`；真实修复留作下一张清理卡（给 7 个 MIC 置位保存 + `prop_material_for`）。
- 盲区：`#SCREENBASE 5` 居中锚与 `(0,-30)` 由 `#POINT 412 279` 算术反推未从客户端源码证实；`#TEXTALIGN 1`/`#TEXTXY`/`#EDITSIZE`/
  `#MOVEABLE 1`/`#BTNCLICKSOUND`/`#CAPTIONRECT` 拖动未实现；**无真实账号认证/服务器/密码校验/账号持久化**，登录按钮直接走现有
  `StartCharMake()` 本地流程；`取消` 禁用（无退出流程）；旧 `LXJLoginHUD` 保留未用；L_CharMake 动画道具 MIC 缺 usage flag 仍会让引擎
  在 PIE 使用默认材质（已 allowlist，待清理）；无原作登录界面截图逐像素对照；未做打包/cook。

## 24. LXJ-524：`L_CharMake` 动画道具 7 个 `M_LZ_103_PROP_*` MIC 补 SkeletalMesh usage（2026-12-18 实测）

- 根因（LXJ-523 暴露）：`Tools/build_creation_scene.py::prop_material_for` 创建/复用的 7 个 `M_LZ_103_PROP_*`（`M_LZ_103_PROP_103_DACO00`、`103_TREE00`、`103_TREE01`、`20_CAMEL_01_ADD`、`B_HORSE01`、`B_HORSE02`、`FLOWER00`）是 `MaterialInstanceConstant`，没有 SkeletalMesh usage → PIE 加载 `L_CharMake` 时 7 个动画 `SkeletalMeshActor` 的材质回退默认材质并报 15 条 `LogSkeletalMesh/LogMaterial missing usage flag` + 7 条 `material instance will recompile every editor launch until resaved.`（LXJ-523 临时 allowlist 15 条）。
- 修复（官方路径）：MIC 的 usage flag 是 `BasePropertyOverrides` 的 override，**不能** `set_editor_property("used_with_skeletal_mesh")`（`UMaterialInstanceConstant` 无此属性，首跑 commandlet 以 `Failed to find property 'used_with_skeletal_mesh'` 失败）；改用 `UMaterialEditingLibrary.SetMaterialUsageOverride(MIC, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, true, true)` + `EditorAssetLibrary.save_loaded_asset`（引擎 `MaterialEditingLibrary.cpp:848-900` 核实；读回 `HasMaterialUsage` + `HasMaterialUsageOverride`）。新增 `Tools/fix_creation_prop_material_usage.py`（只用 `prepare_103_props.build_plan()` 的 7 个 `material_assets`）与官方 commandlet 包装 `Tools/fix_creation_prop_material_usage.sh`；`Tools/build_creation_scene.py` 新增 `ensure_skeletal_usage` 并在 `prop_material_for` 的已存在与新建分支调用，重建不再丢 flag。
- 验证：14:57:45 sanctioned close（`pythonscript commandlet: repair 7 L_CharMake animated prop MIC usage flags (LXJ-524)`）→ `bash Tools/fix_creation_prop_material_usage.sh` → `CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=7 changed=7 problems=0`（commandlet 日志 `Saved/Logs/charmake_prop_material_usage.log`，15:01:15）→ `EditorGuard -Action restart` + `SetupLayout.ps1`；编辑器内 `bash Tools/uepy.sh Tools/fix_creation_prop_material_usage.py` → `PASS assets=7 missing_before=0 changed=0 problems=0`；新日志会话（15:01 启动）加载 `L_Login` 浮窗 PIE `SelectEnterKey` 旅行 `L_CharMake`（`LOGIN: enter -> character creation` / `FLOW: travel -> /Game/Maps/L_CharMake` / `CHARMAKE: screen-space panel added`）后 `grep -a -c "missing usage flag\|material instance will recompile every editor launch" Saved/Logs/LingXuJie.log` = `0`；用 `git checkout 085e476 -- Assets/Map/log_allowlist.json` 删除 LXJ-523 的 15 条 allowlist → `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`StopPIE` → 加载 `L_CharMake` → 机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `CHARMAKE_SCENE: PASS failures=0`（actors=65）→ `Status.ps1`：editor pid 6024、level L_CharMake 65 actors、camera 2624,-1853,156、windows none。
- 过程：首跑 commandlet（14:57:59）因对 MIC 用了 `set_editor_property("used_with_skeletal_mesh")` 报 `Exception: MaterialInstanceConstant: Failed to find property ...`；查引擎 `MaterialEditingLibrary.h/.cpp` 后改用 `SetMaterialUsageOverride`（L104 enforced measured）。
- 盲区：`prop_material_for` 新建 MIC 的 `ensure_skeletal_usage` 分支未通过整场景重建实跑（避免 `empty_level()` 毁 actor，只做语法/代码核对）；未做道具外观逐像素对照（只验证不再回退默认材质）；未跑 `run_tests.sh`（无 C++ 改动）；未做打包/cook；`#MOVEABLE 1` 拖动/97 场景仍待做。

## 25. LXJ-525：三面板 `#MOVEABLE 1` 标题栏拖动（创建/选角/登录，2026-12-18 实测）

- 三个固定客户端 `$DLG` 的 `#MOVEABLE 1` + `#CAPTIONRECT 0 0 W 19` 落地为 UMG 标题拖动：新增 `Source/LingXuJie/LXJDialogDrag.h`（inline：
  `DialogSlot` 按大小盒名取 `UCanvasPanelSlot`、`MouseLocal` 用 `FGeometry::AbsoluteToLocal`、`ClampPosition` 保持锚点/对齐映射夹在视口内、
  `IsUnderHandle` 确认按下位置在标题热区内）；`ULXJCreationWidget`/`ULXJSelectWidget`/`ULXJLoginWidget` 各在 `BuildTree` 底图后加透明可见
  `UImage` 热区（`CreationDialogDrag`/`SelectDialogDrag`/`LoginDialogDrag`，`(0,0,W,19)`、透明 `FSlateColorBrush`），并各覆盖
  `NativeOnMouseButtonDown/NativeOnMouseMove/NativeOnMouseButtonUp`（左键标题热区 → `CaptureMouse(TakeWidget())` → 移动时
  `CanvasPanelSlot::SetPosition(起始 slot 位置 + 本地位移)` 并 `ClampPosition` → 松开 `ReleaseMouseCapture()`；日志
  `CHARMAKE/SELECT/LOGIN: panel drag start/end pos=(x,y)`）。
- 验证：15:19:32 sanctioned close（`class layout change: LXJ-525 dialog drag on creation/select/login widgets`）→ 首次
  `build_all.sh --skip-level` 失败（`LXJDialogDrag.h(29): C2039 "GetWidgetFromName" 不是 UWidget 成员`；helper 改收 `UUserWidget*` +
  含 `Blueprint/UserWidget.h`，L105）→ `Result: Succeeded`（module 15:20:00）→ `run_tests.sh` `completed=23 failed=0 / ALL TESTS
  PASSED` → `EditorGuard -Action restart` + `SetupLayout.ps1`（pid 25288，MCP 15:20:45 ready）。
- 浮窗 PIE + 官方 `SlateInspectorToolset.Drag` 三面板实测（拖动前既有 PanelCheck 全 PASS）：
  - `L_Login`：`login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；Snapshot `i47` 底图 (1190,633 197×150)、`i48` 热区
    (1190,633 197×19)；Drag `i48→i47` 返回 true → 日志 `LOGIN: panel drag start pos=(0.0,-30.0)` / `end pos=(0.0,35.5)`；Snapshot 后
    `i47/i48` 在 (1190,695)（本地 Δ65.5 × UI scale≈0.9466 = 62 px）；截图 `Saved/Screenshots/LXJ525_login_dragged.png`。
  - `L_CharSelect`：`select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；Snapshot `i58` (1724,684 197×345)、`i59` 热区
    (1724,684 197×19)；Drag `i59→i58` 返回 true → `SELECT: panel drag start pos=(-15.0,-90.0)` / `end pos=(-15.0,0.0)`（夹在视口底边）；
    Snapshot 后 `i58/i59` 在 (1724,769)。（截图调用误用旧窗口 ref `w4` → 返回错误并留 1 条 `Could not resolve ref 'w4'` 警告；真实 ref
    是 `w5`；已按既有 w3 先例加 allowlist 1 条，未补截图。）
  - `L_CharMake`：`Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；Snapshot `i71` (1673,643 251×389)、
    `i72` 热区 (1673,643 251×19)；Drag `i72→i71` 返回 true → `CHARMAKE: panel drag start pos=(-15.0,-90.0)` / `end pos=(-15.0,0.0)`
    （夹取）；Snapshot 后 `i71/i72` 在 (1673,727)；截图 `Saved/Screenshots/LXJ525_charmake_dragged.png`。
  - 恢复：`StopPIE` → 加载 `L_CharMake` → 机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `CHARMAKE_SCENE: PASS failures=0`
    （actors=65）→ `Status.ps1`：editor pid 25288、level L_CharMake 65 actors、camera 2624,-1853,156、windows none。
- 过程/偏差：① 首编 15:19:49 因 `LXJDialogDrag.h` 用 `UWidget*` 调 `GetWidgetFromName`（该函数在 `UUserWidget`）报 C2039，改
  `UUserWidget*` 后 15:20:00 成功（L105 enforced measured）；② 选角面板截图探针误用旧 ref `w4`（真实 `w5`）→ `Assets/Map/log_allowlist.json`
  新增 1 条 `SlateInspectorToolset: Could not resolve ref 'w4'`（count 1，同 w3 先例，客户端探针失误非项目错误）。
- 盲区：拖动用 `UUserWidget` NativeOnMouse* + `CaptureMouse`（官方 UMG 事件路径，非 Slate 窗口类）；仅标题 19px 起拖 + 夹在视口内是按
  `#CAPTIONRECT`/`#MOVEABLE 1` 的实现推断（客户端是否夹取/可越界/记住位置未证实）；未做指针样式/音效/跨场景位置持久化（每次进场景回默认位）；
  无原作拖动截图对照；未做打包/cook；选角 97 场景/登录 94 场景/气泡文字字体仍待做。

## 26. LXJ-526：选角场景 97 资料表与可复算数据落盘（2026-12-18 实测）

- 固定客户端（CN2025 只读）`extracted/Map/`，17 个源文件 sha256 冻结在 `Tools/prepare_select_scene97.py`：
  - `97.map`（sha `028f38f3…`，2938 bytes，CP949 文本）：`STATIC_MODEL 97.stm`、`HEIGHT_FIELD NA`（**无 .hfl/无地形高度场**）、
    `BOX_MIN (0.0,-71.048218,0.0)`、`BOX_MAX (18574.962891,3802.316895,17298.152344)`；`GX_OBJECT` 19 条：
    `star_001.chr`×9、`fire.chr`×8、`97_titan_mang.chr`×1、`wood_lamp01.chr`×1（原始 `scale_3/translation_3/rotation_4/flags`）；
    `GX_LIGHT` 0、`GX_TRIGGER` 0、`GX_ZONE` 0。
  - `97.stm`（sha `f77b6ce8…`，440506 bytes）：version 1，18 个材质槽（`titanA_v3_h.tif`、`T_Wa_v2.tga`、`titanA_v3_l.tif`、`titanA_v3_a.tga`、
    `titanA_v3_b.tga`、`L181.tif`、`banner.tif`、`sujung.tif`、`stair_01.tga`、`stalagmite_1.tga`、`wall_2.tga`、`75_bottom_01.tga`、
    `75_bottom_02.tga`、`75_bottom_03.tga`、`wall_1.tga`、`dragon.tga`、`stalactite_1.tga`、`throne_1.tif`）；research parser 标节点流 partial。
  - `97_bg.mod`（sha `063292a7…`，459390 bytes）：32 个 mesh 对象、10611 顶点 / 11059 三角、18 个材质（与 `97.stm` 同集合）；其中
    **4 个顶点为哨兵坐标 -431602080.0**（`bounds_raw` 无效），有效顶点 10607、有效范围 `(6533.400879,-55.584656,6661.942383)-(18574.962891,3802.316895,17298.152344)`。
  - 放置模型源：`97_titan_mang.chr/.mod/.anm`、`fire.chr/.mod/.anm`、`star_001.chr/.mod/.anm`、`wood_lamp01.chr/.mod/.anm`
    （各自 sha256 见 JSON）；`97.lm` 0 bytes、`97.vcl` 42444 bytes（只记哈希，顶点色语义未知）。
- 项目已有导出（只读核对）：`Assets/Moxiang/ue_import/97_arch.json` 18 组 / 10607 顶点 / 11059 三角（与 `97_bg.mod` 有效顶点数一致，
  4 哨兵顶点不在导出内）；18 张同名贴图在 `Assets/Moxiang/textures_png/<texture>.png` 全部存在（18/18）。
- 落盘（`Tools/prepare_select_scene97.py`，`--check` 逐字节复算）：`Assets/Map/scene97/97.map.decoded.txt`（CP949→UTF-8 LF）与
  `Assets/Map/scene97/97_scene_layout.json`（17 源哈希 + map/stm/bg_mod/arch_export/placement_models 事实）。
  ```bash
  py Tools/prepare_select_scene97.py --check
  # 实测：SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)
  py Saved/scratch/lxj526_probe97.py
  # 实测：objects 19 lights 0 zones 0；stm materials 18；bg mod objects 32 meshes 32 verts 10611 tris 11059；arch groups 18 verts 10607 tris 11059；arch textures present 18 missing []
  ```
- 盲区：不验证客户端运行时布局/相机/光照/渲染（`97.map` 无灯、无 HFL；场景灯光/机位配置留给场景搭建卡）；`rotation_4` 语义、`97.vcl`
  顶点色语义、`97.stm` 节点流完整布局未证；`97_bg.mod` 32 对象与 `97_arch` 18 组的逐对象对应未验证（只记录总数与 10611→10607 的 4 哨兵
  顶点事实）；4 组放置模型（titan/fire/star/wood_lamp）的导入/动画/材质/特效未做；无原作选角背景截图逐像素对照；未做打包/cook。
- 下一步（另卡）：选角场景 97 搭建——导入/复用 `97_arch` 18 组与贴图、放置 18 个 `SM_LZ_97_ARCH*`（按 97 导出坐标）、按 97.map 放置 19 个
  对象（9 star/8 fire/1 titan/1 wood_lamp）、选灯光/天空（客户无 GX_LIGHT 数据，需按画面目标配置）、`L_CharSelect` 场景检查与截图。

## 27. LXJ-527：选角场景 97 静态建筑（18 组 `97_arch` + 灯光/机位基线，2026-12-18 实测）

- 新增 `Tools/build_select_scene97.py`（官方 commandlet 构建器，`Tools/build_select_scene97.sh` 包装）与 `Tools/select_scene97_check.py`。
  构建器按 `Assets/Moxiang/ue_import/97_arch.json` 18 组：贴图 `Assets/Moxiang/textures_png/<texture>.png` → `/Game/Moxiang/T_LZ_97_ARCH_<SLUG>`
  （强制 sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD）、网格 `SM_LZ_97_ARCH_<SLUG>`（`bm.import_obj`，OBJ 经 UE 导入 Y 翻转到 UE (x,-clientZ,height)）、
  MIC `M_LZ_97_ARCH_<SLUG>`（`bm.make_texture_instance` + `M_Moxiang_Building`，18 组 `masked` 全 False）→ 18 个 StaticMeshActor
  `MX_LZ_97_ARCH_<SLUG>`（`bm.place`）+ 4 灯（`Sun`/`SkyLight`/`SkyAtmosphere`/`HeightFog`）+ `SelectScene97Camera`
  （`auto_activate_for_player=PLAYER0`；位置 `(11500,-8400,1400)` 目标 `(9200,-12400,900)`，yaw -119.9 pitch -6.2，内景推断）。`L_CharSelect`
  仍为 `LXJSelectGameMode`；actor 总数 23。
- 15:46:52 sanctioned close（commandlet 理由，>12 资产：18 贴图 + 18 网格 + 18 MIC）→ `bash Tools/build_select_scene97.sh`：
  `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 mode=True actors=23 saved=True)`（15:47:12）；
  `EditorGuard -Action restart` + `SetupLayout.ps1`（15:47:15 起，MCP 15:47:31 ready）。首次截图场景可认（Titan 双像/王座/苔壁/地板纹），偏暗 →
  把 `SkyLight` intensity 1.25→2.5、`cast_shadows=False`（其余 daylight 同项目基线；灯光仍是推断，客户端 97.map 无 GX_LIGHT），
  `bash Tools/uepy.sh Tools/build_select_scene97.py` 编辑器内重摆（资产缓存命中、无新导入，15:48:42 `SELECT_SCENE97_BUILD: PASS`），
  编辑器视口机位同步到 `11500,-8400,1400 yaw -120 pitch -6.2`。
- 验证：`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode
  arch=18/18 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=23`（读 `component.get_material(0)` 验证
  MIC/BaseTex `T_LZ_97_ARCH_*`，L106；平面地板 bounds Z extent=0 允许）；浮窗 PIE L_CharSelect：`select_panel_check.py` →
  `SELECT_PANEL: PASS failures=0`；SlateInspector Screenshot `w7` → `Saved/Screenshots/LXJ527_select_scene97.png`（1,205,069 bytes：
  洞穴苔壁、Titan 双像、王座、圆形地板、面板在右）；`StopPIE` → `Status.ps1`：editor pid 10812、level L_CharSelect 23 actors、camera
  11500,-8400,1400 yaw -120 pitch -6.2、windows none；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches
  FIXED_PAYLOAD_17`、`retro check OK`。
- 过程/偏差：① 首跑 `select_scene97_check.py` 38 FAIL：`bm.place` 设置的是组件材质 override（`component.set_material(0, MIC)`），检查误读
  `mesh.static_materials` 资产默认槽 WorldGridMaterial；改读 `component.get_material(0)` 并允许平面地板 `box_extent` 某轴为 0（L106 enforced
  measured），复跑 PASS；② 灯光调亮一次（SkyLight 2.5 / cast_shadows=false）后用编辑器内重摆执行最终脚本（commandlet 首次运行用的是
  intensity 1.25 版本；资产与摆放逻辑相同，最终灯光值由编辑器内重摆保存）。
- 盲区：**灯光是项目 daylight + SkyLight 调亮基线推断**（97.map 无 `GX_LIGHT`、无 HFL；是否原作用内景/天光/火光未证）；**机位是内景推断**
  （无客户端相机数据/无原作选角背景截图对照）；97_arch 贴图色彩/朝向沿用旧 OBJ+PNG 约定（未逐像素对照）；`masked` 全按 97_arch.json False
  （RGBA 贴图是否需 alpha cutout 未证实）；**97.map 19 个对象（9 star/8 fire/1 titan/1 wood_lamp）未放置/未导入**（下一卡）；`97_bg.mod`
  未单独导入（与 97_arch 同几何）；未做碰撞/可行走验证/打包/cook。

## 28. LXJ-528：选角场景 97 放置对象数据落盘（4 组 MOD→静态 glTF + 摆放计划，2026-12-18 实测）

- 固定客户端（CN2025 只读）4 组模型（`.chr/.mod/.anm` + `97.map` 共 13 源哈希冻结在 `Tools/prepare_select_scene97_objects.py`；沿用
  LXJ-526 值）与项目 6 张 PNG（`Assets/Moxiang/textures_png/{dg_lamp04,lamp_wood,lamp_wood2,skull_flame01,star_001,titanA_v3_c}.png`）均存在：
  - `fire`：1 mesh `pf00`，1 primitive / 4v / 2tri，去重 1 材质 `skull_flame01`，bounds (m) `(-0.401,-0.177,0.001)-(0.396,2.094,0.001)`，
    `.anm` 0 tracks；
  - `star_001`：5 mesh `mindle01..05`，5 primitives / 20v / 10tri，去重 1 材质 `star_001`，bounds `(-8.625,2.149,-4.0)-(7.542,4.591,3.446)`，
    `.anm` 5 条 position tracks；
  - `wood_lamp01`：6 mesh，22 primitives / 697v / 62tri，22 材质记录去重 4（`dg_lamp04`、`skull_flame01`、`lamp_wood2`、`lamp_wood`），bounds
    `(-0.523,-0.069,-0.439)-(0.44,3.178,0.464)`，`.anm` 0 tracks；
  - `97_titan_mang`：1 mesh `c` + 10 bones，2 primitives / 316v / 208tri，去重 1 材质 `titana_v3_c`（`titanA_v3_c.png`），bounds
    `(-1.852,0.338,0.227)-(1.199,3.941,2.79)`，`.anm` 6 条 rotation tracks。
- 落盘（`Tools/prepare_select_scene97_objects.py`，`--check` 逐字节复算）：`Assets/Moxiang/ue_import/select_scene97/{fire,star_001,wood_lamp01,97_titan_mang}.gltf`
  （静态 bind-pose glTF，embedded base64 buffer，材质按 texture stem 去重，复用 `export_mod_gltf.build_gltf(..., bake_base=False)` +
  fallback-safe `prepare_103_props.parse_mod_objects`）与 `Assets/Map/scene97/97_objects_layout.json`（source 哈希 + models stats/材质/primitive
  材质顺序/ANM track 摘要 + textures 6 + 19 条 placement raw/建议 UE 变换）。
- 19 条 `97.map` 摆放计划（raw 全保留）：`star_001.chr`×9、`fire.chr`×8、`97_titan_mang.chr`×1、`wood_lamp01.chr`×1；建议 UE 值按 103/map17
  约定推导：`ue_location=[x,-z,y]`、`ue_scale=[sx,sz,sy]`、`ue_yaw_deg=(deg(angle)+180)%360`、`cast_shadow=!(flags&0x2)`（如 titan
  location `(10308.80,-12841.30,68.28)` scale `(2.751,4.451,2.921)` yaw `235.5769`；fire scale 含负 `sz=-1.39331` → `ue_scale` y 负；每行带
  `not-validated` note）。
- 验证：`py Tools/prepare_select_scene97_objects.py --check` → `SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: fire 4v/2tri, star_001
  20v/10tri, wood_lamp01 697v/62tri, 97_titan_mang 316v/208tri; 19 placements; 6 textures present)`；独立探针
  `py Saved/scratch/lxj528_verify_objects.py` → `SELECT_SCENE97_OBJECTS_VERIFY: PASS (4 glTF counts/bounds/sha OK; 19 placements; 6 textures present)`。
- 过程/偏差：独立探针首跑报 `missing textures ['titanA_v3_c']`——`prepare_103_props.material_metadata` 的 `texture_stem` 统一小写为
  `titana_v3_c`，而 `EXPECTED_TEXTURES` 用了真实 PNG 名 `titanA_v3_c`；改期望表为小写 key（PNG 实际文件名用 `os.listdir` 大小写不敏感映射记录到
  `texture_png`）后两脚本 PASS（L107 enforced measured）；`--check` 在修复前未发现，说明独立探针必要。
- 盲区：**不导出 `.anm` 动画**（仅元数据；glTF 全是静态 bind pose；fire/wood 0 tracks，star 5 position，titan 6 rotation）；4 组模型未导入 UE /
  未摆入 `L_CharSelect`（下一卡）；建议 UE 变换（含负 scale、yaw +180、旋转轴/角度语义）未在场景验证；材质 `masked/透明/发光/双面` 语义未证
  （`material_metadata` 对 titan `titana_v3_c` 标 masked True）；无原作截图对照；未做打包/cook。


## 29. LXJ-529：选角场景 97 放置对象导入与摆放（4 glTF + 6 纹理/6 MIC + 19 actors，2026-12-18 实测）

- 扩展 `Tools/build_select_scene97.py`（官方 commandlet，同一次重建 `L_CharSelect`；`empty_level()` 全量重造）与
  `Tools/select_scene97_check.py`：读 `Assets/Map/scene97/97_objects_layout.json` 的 4 模型 / 6 纹理 / 19 placements。
  - 网格：`Assets/Moxiang/ue_import/select_scene97/<stem>.gltf` 经官方 Interchange（`AssetImportTask` +
    `InterchangeGenericAssetsPipeline`，无材质/无 Nanite/无碰撞/固定名，同 `build_creation_scene.make_gltf_override`）导入 4 个
    `SM_LZ_97_OBJ_<STEM>`：`FIRE`、`STAR_001`、`WOOD_LAMP01`、`97_TITAN_MANG`；材质槽名实测 `['skull_flame01']`、`['star_001']`、
    `['dg_lamp04','skull_flame01','lamp_wood2','lamp_wood']`、`['titana_v3_c']`（与 layout `texture_stem` 一一对应）。
  - 纹理/MIC：6 张 PNG → `T_LZ_97_OBJ_<TEXTURE>`（`ensure_color_texture` 强制 sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD，6/6）；6 个
    `M_LZ_97_OBJ_<TEXTURE>` MIC 绑定到对应网格槽并 `save_loaded_asset` 保存在网格资产上（`wood_lamp01` 4 槽、其它 1 槽）。
  - 19 个 actor：label `MX_LZ_97_OBJ_<MODEL>_L<line>`（`97_TITAN_MANG_L13`、`FIRE_L14..L21`、`STAR_001_L22..L30`、
    `WOOD_LAMP01_L31`）；位置/朝向/缩放取 layout `proposed`（`ue_location=[x,-z,y]`、`ue_yaw_deg`、`ue_scale=[sx,sz,sy]`，按
    `bm.place` 摆放后 `set_actor_location/set_actor_rotation/set_actor_scale3d`）；`cast_shadow` 按 `proposed.cast_shadow`
    （fire L18–L21、star L30 True，其余 False）；默认槽材质来自网格资产绑定。
- 关键修正（LXJ-529 实测）：首轮 commandlet 用不透明受光 `M_Moxiang_Building` 绑定全部对象后，浮窗 PIE 截图
  `Saved/Screenshots/LXJ529_select_scene97_objects.png` 里 fire/star 卡片渲染为暗色矩形黑块（只有少量橙色火点，星点几乎是黑方块）。
  依据：`skull_flame01`/`star_001` PNG 均为 RGBA 黑底精灵（`skull_flame01` 256×256 为 4×2 八格火焰图集、`star_001` 64×64 星芒），
  MOD 材质块 flag：`skull_flame01`=0x104（`fire.mod`、`wood_lamp01.mod` 的骷髅火槽）、`star_001`=0x10000104（`star_001.mod` 5 个材质
  全同），对比灯件 `dg_lamp04/lamp_wood/lamp_wood2`=0x1、`97_titan_mang`=0x101（带 opacity 槽）；项目既有已验收的 map17 火焰
  （`Docs/MAP-FX-17.md`：`M_Map17_Fire`）为 Additive / Unlit / TwoSided。据此新增母材质 `/Game/Moxiang/M_LZ_97_OBJ_Additive`
  （`TextureSampleParameter2D(BaseTex).RGB → Emissive`、`BLEND_ADDITIVE`、`MSM_UNLIT`、`two_sided=True`，11,753 B），
  `M_LZ_97_OBJ_SKULL_FLAME01` / `M_LZ_97_OBJ_STAR_001` 改父它为 additive（其余 `DG_LAMP04`/`LAMP_WOOD`/`LAMP_WOOD2` 仍
  `M_Moxiang_Building`，`TITANA_V3_C` 仍 `M_Moxiang_Building_Masked`）；编辑器内 `bash Tools/uepy.sh Tools/build_select_scene97.py`
  重摆（网格/纹理全部缓存命中，仅新建 1 个母材质 + 重建 2 个 MIC + 3 个网格重新绑槽保存，≤12 资产在编辑器内完成），复拍截图
  fire 呈橙黄火苗（西壁 4 个 fire 在画面左中 x≈350–545 可见，东壁 4 个在身后/右侧画外）、star 为散布的白蓝星点（黑块消失）。
  原始 MOD UV 未改：fire 的原 UV 本身就覆盖图集单帧（u 0.004–0.244 / v 0.505–0.997），静态单帧；未做 4×2 序列帧动画。
- 验证：`bash Tools/build_select_scene97.sh` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19
  obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`（16:06:31；commandlet 日志
  `Saved/Logs/select_scene97.log` 无 Error/Warning 行）；`bash Tools/uepy.sh Tools/build_select_scene97.py`（16:10:02 加 additive 后
  重摆）→ 同一 PASS；`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 |
  level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog
  camera=SelectScene97Camera(PLAYER0) actors=42`（检查新增：4 网格 bounds/槽材质、6 纹理 sRGB/MIC BaseTex/父级（additive/masked/opaque）、
  19 actor label/mesh/槽材质（组件读回）/location/scale/yaw/cast_shadow 对账 layout `proposed`）；浮窗 PIE
  `select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；SlateInspector Screenshot ref `w11` →
  `Saved/Screenshots/LXJ529_select_scene97_objects.png`（1,218,215 B，1286×760：苔绿洞壁+Titan 双像（arch 静态像 + 97_titan_mang
  蓝色巨像叠加）+王座+圆形地板+选角面板；西壁火苗、地面/空中星点可见）；`StopPIE` → `Status.ps1`：editor pid 1080、level
  L_CharSelect 42 actors、camera `11500,-8400,1400 yaw -120 pitch -6.2`、windows none（`default view: NO`：场景机位，同 LXJ-527）。
  落盘文件：`Content/Moxiang/M_LZ_97_OBJ_Additive.uasset` 16:10:02、`M_LZ_97_OBJ_SKULL_FLAME01/STAR_001` 16:10:02、
  `SM_LZ_97_OBJ_FIRE/STAR_001/WOOD_LAMP01` 16:10:03、`Content/Maps/L_CharSelect.umap` 79,344 B 16:10:03。
- 官方机制三问：
  1. 官方机制：资产批处理走官方 `UnrealEditor-Cmd.exe -run=pythonscript`（>12 资产编辑器关闭，`Tools/build_select_scene97.sh`）；
     glTF 静态网格走官方 Interchange（`AssetImportTask` + `InterchangeGenericAssetsPipeline` 的 `material_pipeline.import_materials=False`、
     `mesh_pipeline.build_nanite/collision=False`、`use_source_name_for_asset=True`，同 `build_creation_scene.make_gltf_override`）；
     纹理/材质走 `bm.import_texture` / `bm.make_texture_instance`（`MaterialInstanceConstantFactoryNew` + `MEL.set_material_instance_parent`/
     `set_material_instance_texture_parameter_value`）；新母材质走 `AssetTools.create_asset(Material, MaterialFactoryNew)` +
     `MaterialEditingLibrary.create_material_expression`/`connect_material_property`（`MP_EMISSIVE_COLOR`）+ `recompile_material`（同
     `build_fx.py`/`build_moxiang_map.py` 的官方材质构建路径）；网格槽绑定走 `UStaticMesh.set_material(index, material)`；
     actor 摆放走 `EditorActorSubsystem.spawn_actor_from_class(StaticMeshActor)` + `AActor.set_actor_location/set_actor_rotation/
     set_actor_scale3d`；保存走 `LevelEditorSubsystem.save_current_level` / `EditorAssetLibrary.save_loaded_asset`；读回检查走
     `StaticMesh.get_editor_property("static_materials")`/`StaticMeshComponent.get_material(i)`/`MaterialInstanceConstant.get_editor_property("parent")`。
  2. 官方名字：`UnrealEditor-Cmd.exe -run=pythonscript`、`InterchangeGenericAssetsPipeline`、`InterchangePipelineStackOverride`、
     `unreal.AssetImportTask`、`MaterialInstanceConstantFactoryNew`、`MaterialEditingLibrary`、`MaterialProperty.MP_EMISSIVE_COLOR`、
     `unreal.BlendMode.BLEND_ADDITIVE`、`unreal.MaterialShadingModel.MSM_UNLIT`、`UStaticMesh::set_material`、`AActor::set_actor_location/
     set_actor_rotation/set_actor_scale3d`、`StaticMeshComponent.set_editor_property("cast_shadow", ...)`、`SlateInspectorToolset.
     SlateInspectorToolset`（`Windows/Snapshot/Screenshot`）。
  3. 与官方差：无绕路；**静态 bind pose**，未导出/播放 `.anm`（fire 单帧），未做 4×2 序列帧/自发光闪烁/粒子；additive 母材质是
     依据 MOD 材质 flag（0x104）+ PNG RGBA 黑底 + 项目 map17 已验收火焰做的**实测修正**（未解码 flag 语义的每一个 bit，不声称
     0x104 的完整含义，只记录该组合下黑底精灵的表现正确）；灯光/机位仍为 LXJ-527 推断基线；未见原作选角截图对照；未打包/cook。
- 过程/偏差：
  1. 关闭编辑器时 `EditorGuard close` 90s 后编辑器仍在：`Saved/scratch/list_windows.py` 按 pid 枚举出可见窗口「保存内容」
     （18 个 `SM_LZ_97_ARCH_*` 脏项，来自 LXJ-527 编辑器内重摆 `bm.place` 改 body_setup 未保存）；首次按 rect 点「不保存」无效
     —— 全屏截图显示对话框被另一个前台窗口遮挡；`SetWindowPos(HWND_TOPMOST)` 置顶 + 重新截图确认后按其 rect 点「不保存」
     退出（未保存那 18 个脏改动；随后 LXJ-529 commandlet 重建关卡并重新放置）。**注意：没有动人的其他窗口**。
  2. 首轮 `SlateInspectorToolset` 调用用了未注册短名 → `LogToolsetRegistry: Toolset 'SlateInspectorToolset' not found` x1，正确名
     为 `SlateInspectorToolset.SlateInspectorToolset`（`mcp.py --top list_toolsets`）；`Assets/Map/log_allowlist.json` 加 1 条
     （count 1，客户端探针失误，同 w3/w4 先例）。
  3. 首轮 PIE 截图发现 fire/star 黑块 → additive 修正（见上）；`select_scene97_check.py` 首轮检查 PASS（42 actor）；修正后新增
     父级/blend/shading/two_sided 校验并复跑 PASS。
- 门禁：`bash Tools/log_scan.sh` `RESULT: 0`（加 allowlist 条目后）、`py Tools/preflight.py` `PREFLIGHT: ready`、
  `bash Tools/audit_tooling.sh` `RESULT: clean`、`py Tools/audit_data.py` matches FIXED_PAYLOAD_17、`py Tools/harvest_skill.py --check`
  up to date、`py Tools/retro.py check` OK（109 lessons，L108/L109）。
- 盲区：**静态 bind pose**（无 `.anm`；fire 单帧无 4×2 序列帧动画；star 的 5 条 position tracks 未播放）；**additive 母材质无
  depth fade / SubUV / 底边淡出 / emissive 倍率参数**（map17 `M_Map17_Fire` 有 1.6 与 6% 底边淡出）；wood_lamp01（位于 `(14927,-15269)`
  画外/面板后）与东壁 4 个 fire 在现行机位画外，未在截图里逐个目视；`97_titan_mang` 与 `97_arch` 中静态 Titan 叠放的关系未证（两者都在
  数据坐标）；`rotation_4` 轴角/负 scale 语义仅按 103 约定 + 截图目视；无原作截图对照；未做碰撞/可行走验证/打包/cook。


## 30. LXJ-530：选角场景 97 fire 卡材质细化（4×2@30fps SubUV + 原 UV 子区重映射 + 底边淡出 + emissive 1.6，2026-12-18 实测）

- 背景/实测事实：LXJ-529 的 fire 模型（`fire.chr`×8）与 `wood_lamp01` 火槽共用极简静态 additive MIC `M_LZ_97_OBJ_SKULL_FLAME01`。
  `fire.gltf` 的 `skull_flame01` 1 个 primitive 的 `TEXCOORD_0` 实测只覆盖 4×2 火焰图集一格：u 0.004037..0.243977、v 0.003439..0.494544
  （glTF 顶点 y=2.094（顶）→ v=0.0034，y=-0.177（底）→ v=0.4945；即 v 小=顶、v 大=底，与 map17 卡片“底 V=0、顶 V=1”相反）；
  `wood_lamp01` 的 `skull_flame01` 锥体（20v/48 index）UV 跨整张图集 0..1，不能与 fire 卡共用 UV 重映射/SubUV 材质。
- 改动（`Tools/build_select_scene97.py` + `Tools/select_scene97_check.py`；编辑器内 `bash Tools/uepy.sh Tools/build_select_scene97.py` 重建，
  新建 2 个资产 ≤12，无需 commandlet）：
  - 新建母材质 `/Game/Moxiang/M_LZ_97_OBJ_FireCard`（未改任何已有被引用材质）：`BLEND_ADDITIVE`、`MSM_UNLIT`、`two_sided=True`、
    `disable_depth_test=True`；`ScalarParameter Phase`（默认 0）+ `TextureSampleParameter2D` 参数 `BaseTex`；
    `TextureCoordinate → (uv - raw_min) / span`（raw_min/span 由 builder 从 `fire.gltf` 的 `TEXCOORD_0` 实测计算：min
    `(0.004037, 0.003439)`、span `(0.239940, 0.491105)`）；SubUV `floor((Time+Phase)*30)` → 列 `mod 4 / 4`、行
    `floor(counter/4) mod 2 / 2`，`uv' * (1/4, 1/2) + (col, row)` → BaseTex UVs；`tex.RGB × 1.6`；底边淡出
    `saturate((1 - v') * (1/0.06))`（v'=0 顶 / 1 底）→ `MP_EMISSIVE_COLOR`。数值沿用项目已验收 map17 火焰
    （`Tools/replica_map_fx.py` 的 `VISUAL["fire"]` / `M_Map17_Fire`：4×2@30fps、emissive 1.6、底边 6%、`disable_depth_test`、`Phase`）。
  - 新建 MIC `/Game/Moxiang/M_LZ_97_OBJ_FIRE`（父 `M_LZ_97_OBJ_FireCard`，BaseTex=`T_LZ_97_OBJ_SKULL_FLAME01`），只绑 `fire` 模型槽
    `skull_flame01`（`SM_LZ_97_OBJ_FIRE` 槽重绑，changed=1 保存）；`wood_lamp01` 火槽继续 `M_LZ_97_OBJ_SKULL_FLAME01`（changed=0），
    `star_001`/`titan`/灯木 3 张/`M_LZ_97_OBJ_Additive` 与 19 actor 变换/cast_shadow/42 actors 均不变。
  - `select_scene97_check.py`：`M_LZ_97_OBJ_FireCard` blend/unlit/two_sided/`disable_depth_test`、表达式数 ≥20、含 `ScalarParameter
    Phase`、含独立从 `fire.gltf` 重新算出的 UV 常量 `(min_u,min_v)` 与 `(span_u,span_v)`（容差 1e-4）；`M_LZ_97_OBJ_FIRE` 存在、
    BaseTex、父级；`expected_slot_mic(stem,...)` 对 `fire` 模型槽预期 `M_LZ_97_OBJ_FIRE`（网格资产槽 + 组件 `get_material(i)` 读回）；
    其余预期不变，摘要行 `objects=19/19 actors=42` 不变。
- 验证：`bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18
  objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`（16:22:38；日志含 `created fire
  card master M_LZ_97_OBJ_FireCard (raw uv u 0.004037..0.243977 v 0.003439..0.494544 -> 0..1, 4x2 @ 30 fps, emissive x1.60, bottom
  fade 6%, disables depth test)`、`obj fire mesh=SM_LZ_97_OBJ_FIRE slots=['skull_flame01'] changed=1 problems=0`）；`bash Tools/uepy.sh
  Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19
  lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42`；浮窗 PIE（`StartPIE` warmup 3）Snapshot 本次
  PIE 窗 ref `w18` → 两次 `SlateInspectorToolset.Screenshot` 间隔约 1 s → `Saved/Screenshots/LXJ530_select_scene97_fire.png`
  （1,218,118 B，同 `LXJ530_fire_a.png`）与 `LXJ530_fire_b.png`（1,219,709 B）；两图 sha256 不同（`4068bc…` vs `ab26fa…`），西壁 fire 裁剪
  `Saved/scratch/lxj530_crop_a.png` / `lxj530_crop_b.png` sha256 不同（`7188f7…` vs `741df6…`），目视两帧火苗形状不同（30fps 图集换帧在动）；
  `select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；`StopPIE` → `Status.ps1`：editor pid 1080、level L_CharSelect 42 actors、
  camera `11500,-8400,1400 yaw -120 pitch -6.2`、windows none（场景机位同前）；落盘：`Content/Moxiang/M_LZ_97_OBJ_FireCard.uasset`
  （25,709 B，16:22:38）、`M_LZ_97_OBJ_FIRE.uasset`（8,316 B，16:22:38）、`SM_LZ_97_OBJ_FIRE.uasset`（31,370 B，16:22:39）、
  `L_CharSelect.umap`（79,334 B，16:22:39）；`log_scan RESULT 0`、`preflight ready`。
- 官方机制三问：
  1. 官方机制：新材质 `AssetTools.create_asset(Material, MaterialFactoryNew)`；图节点 `MaterialEditingLibrary.create_material_expression`
     / `connect_material_expressions` / `connect_material_property(MP_EMISSIVE_COLOR)` / `layout_material_expressions` / `recompile_material`
     （与 `replica_map_fx.ensure_material`、`build_fx.py`、`build_moxiang_map.make_building_master` 同路径）；材质实例
     `bm.make_texture_instance`（`MaterialInstanceConstantFactoryNew` + `set_material_instance_parent` +
     `set_material_instance_texture_parameter_value`）；网格槽 `UStaticMesh.set_material` + `save_loaded_asset`；关卡
     `LevelEditorSubsystem.save_current_level`；检查读回 `MEL.get_material_expressions` / `MaterialInstanceConstant.parent` /
     `StaticMesh.static_materials` / `StaticMeshComponent.get_material`；PIE 截图 `SlateInspectorToolset.SlateInspectorToolset`。
  2. 官方名字：`MaterialExpressionScalarParameter`、`MaterialExpressionTime`、`MaterialExpressionAdd`/`Multiply`/`Divide`/`Subtract`/`Fmod`/
     `Floor`、`MaterialExpressionConstant`、`MaterialExpressionConstant2Vector`、`MaterialExpressionAppendVector`、
     `MaterialExpressionTextureCoordinate`、`MaterialExpressionComponentMask`、`MaterialExpressionSaturate`、
     `MaterialExpressionTextureSampleParameter2D`、`BlendMode.BLEND_ADDITIVE`、`MaterialShadingModel.MSM_UNLIT`、
     `MaterialProperty.MP_EMISSIVE_COLOR`、`MaterialEditingLibrary`、`EditorAssetLibrary.save_loaded_asset`。
  3. 与官方差：无绕路；SubUV 参数（4×2@30fps、emissive 1.6、底边 6%、`disable_depth_test`、`Phase`）沿用项目 map17 已验收视觉值，
     **不是解码 `fire.anm`**（LXJ-528 实测 fire ANM 0 tracks）；`wood_lamp01` 火槽仍静态全 UV additive；未导出 star_001 5 条 position
     tracks / 97_titan_mang 6 条 rotation tracks；灯光/机位仍 LXJ-527 推断；未见原作选角截图对照；未打包/cook。
- 盲区：所有 fire actor 共享同一 MIC（`Phase=0`，8 个火苗同步跳动，未做逐 actor 相位）；`FIRE_FPS=30` / emissive 1.6 / 6% 底边淡出为
  map17 推断；两帧截图只证明在动，未逐格校验 8 格顺序/速率；fire 仍为 1 面 2 三角单卡（非 map17 3 张十字卡）；`ensure_fire_material`
  对已存在资产直接复用，若 `fire.gltf` UV 将来变化，check 会报 UV 常量不匹配，但需手工删 `M_LZ_97_OBJ_FireCard` 再建；无原作截图对照；
  未做碰撞/可行走验证/打包/cook。


## 31. LXJ-531：选角场景 97 动画数据落盘（star_001 + 97_titan_mang → skinned glTF 单段动画，2026-12-18 实测）

- 固定客户端（CN2025 只读）4 源 SHA-256 冻结（与 `97_objects_layout.json` `source.sha256` 一致）：`star_001.mod` `9a0220b0…`、
  `star_001.anm` `a1ef5d15…`、`97_titan_mang.mod` `6d02f8b0…`、`97_titan_mang.anm` `399e3a7b…`；layout 记录
  `static_layout.sha256`（`97_objects_layout.json` 文件哈希）。
- 新增 `Tools/prepare_select_scene97_anim.py`（纯 stdlib；复用 LXJ-507 已验收的 `Tools/prepare_103_prop_anim.py::build_model/
  verify_bind_geometry`，只把 `asset.generator` 标为 `LingXuJie 97 object anim exporter`）导出 2 个 skinned glTF 2.0（内嵌 base64 buffer、
  单段 animation、`canonical` JSON）到 `Assets/Moxiang/ue_import/select_scene97/`：
  - `star_001_anim.gltf`（74,260 B）：5 个 mesh 对象 `mindle01..05` 直接作 joint（Root + 5 object joints，0 骨骼），5 条 translation 通道
    ×599 keys，599 帧 / 30 fps / 19.933333 s，20v/10tri/5 prim，material `star_001.tga`，frame0_max_error 0.0018，首尾闭合
    0.0006–0.0028 m，相对首帧最大位移 3.96–9.04 m（漂浮星芒轨迹）；通道顺序 `mindle01..05`。
  - `97_titan_mang_anim.gltf`（34,791 B）：Root + 10 骨（`Bone27,Bone28,Bone23,Bone24,Bone25,Bone26,Bone18,Bone20,Bone21,Bone22`），
    1 个 physique 蒙皮 mesh `c`（158v/208tri/2 prim，material `titanA_v3_c.tif`），6 条 rotation 通道（`Bone23/Bone24/Bone25/Bone18/
    Bone20/Bone21`）×85 keys，85 帧 / 30 fps / 2.8 s，frame0_max_error 0.0117，首尾闭合 0.32–6.23°（`Bone21` 最大 6.23°），
    相对首帧最大摆幅 1.39–29.16°。
  - 绑定姿态几何：`verify_bind_geometry` 与静态导出器误差 0.0；与 LXJ-528 落盘静态 glTF（`select_scene97/star_001.gltf` /
    `97_titan_mang.gltf`）按属性组比较 POSITION/NORMAL/TEXCOORD_0 误差 0.0（星 5 组/每组 4v，泰坦 1 组/158v）。
- 落盘 `Assets/Map/scene97/97_anim_layout.json`（7,061 B）：schema、source sha256（4 项）、static_layout sha256、models（gltf/bytes/sha256/
  stats/channels（node/path/keys/t_start/t_end/closure/unit/max_from_first）/bind 误差）、`animated_placements` 10 条（titan L13 +
  star L22–L30，含 label `MX_LZ_97_OBJ_<MODEL>_L<line>` 与 anim 路径）、`static_placements` 9 条（fire 8 + wood_lamp01 1）、
  `placement_counts`。
- 验证：`py Tools/prepare_select_scene97_anim.py` → `SELECT_SCENE97_ANIM_PREPARE: WROTE (2 models: star_001 20v/10tri 5ch 599f
  19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s; 10 animated placements)`；`py Tools/prepare_select_scene97_anim.py --check` →
  `SELECT_SCENE97_ANIM_PREPARE: PASS (2 models: star_001 20v/10tri 5ch 599f 19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s;
  10 animated placements; bind geometry == static)`；独立探针 `py Saved/scratch/lxj531_verify_anim.py`（不导入导出器，直接解析 glTF/
  buffer/layout/源哈希）→ `SELECT_SCENE97_ANIM_VERIFY: PASS (2 glTF: star_001 5ch/599f/19.9333s, 97_titan_mang 6ch/85f/2.8s; bind
  geometry == static; 10 animated placements)`（探针初版把唯一属性组数当 primitives 数、把单组顶点当总顶点，修探针后 PASS；导出物与
  layout 未改）。门禁：`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、
  `harvest_skill --check up to date`、`retro check OK`（109 lessons；本块纯数据，无编辑器/重启/新教训）。
- 官方机制三问：
  1. 官方机制：沿用项目已验收 LXJ-507 动画管线 `prepare_103_prop_anim.build_model`（glTF 2.0 `skins` + `inverseBindMatrices` +
     `animations` LINEAR 采样 + 内嵌 base64 buffer；ANM 局部关键帧时间 `(ticks-160)/4800` 30 fps、四元数 `(-qx,qy,qz,qw)`、Root joint +
     骨骼/网格对象 joint、刚性件权重 1.0、physique 顶点映射）与 `verify_bind_geometry` 静态绑定姿态校验；本卡纯数据，未走 UE 导入。
  2. 官方名字：`prepare_103_prop_anim.build_model` / `verify_bind_geometry`、`export_mod_anim_gltf.parse_mod` / `parse_anm`、
     `prepare_103_props.parse_mod_objects`、glTF 2.0 `skins` / `inverseBindMatrices` / `animations` / `samplers` / `channels`。
  3. 与官方差：未解码 ANM 第四轨（morph/UV：`fire.anm` 16 mesh keys、`wood_lamp01.anm` 30 mesh keys/UV 动画未导出）；未导入 UE/未播放
     （下一卡）；未与固定客户端实际播放逐帧对照（时间/四元数约定沿用 LXJ-507 推导）；`star_001` 19.93 s、`97_titan_mang` 2.8 s 按原始
     末帧循环，titan `Bone21` 循环闭合差 6.23° 属数据原样；骨骼名沿用 GBK 解码（两侧一致）。
- 盲区：**未导入 UE、未播放**（下一卡：Interchange → SkeletalMesh + AnimSequence + SkeletalMeshActor 单节点循环）；无原作选角截图
  逐帧对照；titan 循环闭合 0.32–6.23° 可能有轻微跳变（数据原样）；star 5 条位置轨 19.93 s 内相对首帧最大位移 3.96–9.04 m（原数据，
  是否会飞进/飞出当前机位需导入播放后目视）；`fire.anm`/`wood_lamp01.anm` 的 morph/UV 轨未做；未打包/cook。

- **LXJ-532 更正**：上面 `star_001_anim.gltf` / `97_titan_mang_anim.gltf` 的 `inverseBindMatrices` 原为转置存储（glTF 需列主序），
  UE 蒙皮会变形；LXJ-532 已在 `prepare_select_scene97_anim.py` 导出后转置修正并重新生成（两文件字节数不变 74,260 / 34,791 B，
  sha256 与 `97_anim_layout.json`（7,408 B，新增 `skin_bind_max_error`/`inverse_bind_matrices`）随内容更新），详见 §32 与第 574 节。


## 32. LXJ-532：选角场景 97 动画导入与播放（10 个 SkeletalMeshActor 循环；发现并修正 IBM 转置缺陷，2026-12-18 实测）

- 改动（`Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Saved/scratch/lxj532_pie_anim_check.py`）：按 `97_anim_layout.json`
  导入 2 个动画 glTF（`AssetImportTask`，同 `build_creation_scene.import_anim_prop`）→ `/Game/Moxiang/Skeletal/SelectScene97/<stem>_anim/
  <stem>_anim/SkeletalMeshes/SK_LZ_97_OBJ_<GLTF_STEM>_ANIM` + `_Anim`/`_Skeleton`/`_PhysicsAsset` + `Materials/` 占位（2 glTF = 10 资产）：
  `SK_LZ_97_OBJ_STAR_001_ANIM`（Anim 19.9333 s）、`SK_LZ_97_OBJ_97_TITAN_MANG_ANIM`（Anim 2.8 s）；骨骼网格材质槽用 `USkeletalMesh.materials`
  （`unreal.SkeletalMaterial`）绑到 `M_LZ_97_OBJ_STAR_001`（槽 `star_001_tga`）/ `M_LZ_97_OBJ_TITANA_V3_C`（槽 `titana_v3_c_tif`）并保存网格；
  `M_LZ_97_OBJ_STAR_001`/`M_LZ_97_OBJ_TITANA_V3_C` 补 `MATUSAGE_SKELETAL_MESH` override（`MEL.has_material_usage`/
  `set_material_usage_override(mic, usage, True, True)` + 保存，L104）。10 个 animated placements（line 13 `97_titan_mang`、line 22–30 `star_001`）
  用 `SkeletalMeshActor`（同 label/变换/cast_shadow、`ANIMATION_SINGLE_NODE`、`AnimationData` anim_to_play + saved_looping/playing=True +
  saved_position=0 + saved_play_rate=1、`SetAnimation`+`Play(true)`）；9 个 static（fire 8 + wood_lamp01 1）保持 `StaticMeshActor`；旧静态
  `SM_LZ_97_OBJ_STAR_001`/`SM_LZ_97_OBJ_97_TITAN_MANG` 保留未删；`L_CharSelect` 42 actors。
- **发现并修正 IBM 转置（实测）**：首轮导入后 PIE 截图里 `97_titan_mang` 的蓝色部件被拉成覆盖画面中央的巨大翼/刃、星点错位。根因：
  LXJ-531 复用的 `prepare_103_prop_anim.build_model` 把 `inverseBindMatrices` 写成 row-vector 逆矩阵（转置）而不是 glTF 2.0 的列主序；
  标准列向量数学检查 `world_bind(node TRS) * IBM_col_major` 离单位阵很大（titan 4.53–11.2、star 16–71.5，Root 0），转置后误差
  6.7e-8–2.3e-7；**LXJ-507 落盘 `Saved/CharMakePropAnim/gltf/login_flower00.gltf` 同病**（err_std 4.56 vs 转置 0.054）。修正只在本脚本：
  `Tools/prepare_select_scene97_anim.py` 新增 `transpose_inverse_bind_matrices`（每个 4×4 转置回列主序）+ `skin_bind_max_error` 自检
  （≤1e-3；实测 star 2.3e-7、titan 9e-8），layout 增加 `skin_bind_max_error` 与 `inverse_bind_matrices` 说明；重新生成
  `star_001_anim.gltf`（74,260 B）、`97_titan_mang_anim.gltf`（34,791 B）、`97_anim_layout.json`（7,408 B，哈希随内容更新；几何/通道未变）。
  `--check` PASS；新独立探针 `Saved/scratch/lxj532_verify_anim_skin.py` 用标准列主序 LBS 全帧复算 → `SELECT_SCENE97_ANIM_SKIN_VERIFY:
  PASS (star_001 bind_err=2.3e-07 t0_bbox_err=0.001 max_move=9.04m; 97_titan_mang bind_err=9e-08 t0_bbox_err=0.01 max_move=0.86m)`
  （t=0 蒙皮 bbox 对静态 bounds；titan 0.01 m/star 0.001 m 为 ANM frame0 自身偏差；共享 `prepare_103_prop_anim.py` 未改）。
  在编辑器内清掉首轮错误导入的 10 个资产（先销毁 42 actor，`EditorAssetLibrary.delete_directory("/Game/Moxiang/Skeletal/SelectScene97")`
  → assets before=10, remaining=0）后重跑 builder 重导修正版（16:42:13–14 落盘 10 资产），`select_scene97_check.py` 首跑即 PASS。
- **验证**：`bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18
  objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`（日志 `animated=10/10 skeletal,
  static=9`、`length=2.8000s`/`19.9333s`、`enabled SkeletalMesh usage` ×2、slots bound changed=1）；`bash Tools/uepy.sh
  Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19
  lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42`（新增：2 骨骼网格/Anim 资产+时长±0.01+skeleton
  +槽材质、2 MIC skeletal usage+override、10 个 SkeletalMeshActor 的 mesh/anim/单节点/AnimationData 四项/时长/槽材质/变换/cast_shadow、9 个
  静态 actor 回归）；浮窗 PIE 两阶段 `bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py` → `SELECT_SCENE97_ANIM_PIE: PASS
  animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`（phase2 dt=1.896 s；9 个 star max_dloc=234.438 cm/drot 0；
  titan max_dloc=231.562 cm/max_drot=35.87°）；`select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；SlateInspector Snapshot（PIE ref
  `w30`）→ `Screenshot` → `Saved/Screenshots/LXJ532_select_scene97_anim.png`（1,217,849 B）与 `…_anim_b.png`（1,222,507 B，间隔约 2 s，
  sha256 `c4e710f0…` vs `17cc59c6…` 不同）：Titan 正常（蓝刃在右肩、无巨翼变形）、两帧蓝刃姿态与星点位置不同；`StopPIE` → `Status.ps1`：
  editor pid 1080、level L_CharSelect 42 actors、camera `11500,-8400,1400 yaw -120 pitch -6.2`、windows none（场景机位）；落盘
  `SK_LZ_97_OBJ_97_TITAN_MANG_ANIM` 120,697 B / `_Anim` 122,676 B / `_Skeleton` 4,477 B / `_PhysicsAsset` 14,124 B / `Materials/titanA_v3_c_tif`
  67,480 B（16:42:13）；`SK_LZ_97_OBJ_STAR_001_ANIM` 83,787 B / `_Anim` 377,559 B / `_Skeleton` 7,279 B / `_PhysicsAsset` 14,459 B /
  `Materials/star_001_tga` 67,696 B（16:42:14）；`L_CharSelect.umap` 81,897 B（16:42:14）；`bash Tools/log_scan.sh` → `RESULT: 0`
  （加 1 条 allowlist：`FGlobalImportStore:AddPackageRef: Found reference to previously missing package /Game/Moxiang/Skeletal/SelectScene97/`
  count 4——删除并同路径重导首轮资产时 LogStreaming 对 2 mesh + 2 anim 旧引用的警告，资源已重建、check PASS）；`py Tools/preflight.py`
  `PREFLIGHT: ready`；`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest_skill --check up to date`、`retro check OK`。
- 官方机制三问：
  1. 官方机制：沿用 LXJ-507 官方动画路径——glTF 2.0 `skins`（标准列主序 `inverseBindMatrices`）+ `animations` LINEAR → Interchange
     `AssetImportTask` 导入 `SkeletalMesh`/`Skeleton`/`PhysicsAsset`/`AnimSequence`；`USkeletalMesh.materials`（`FSkeletalMaterial`）绑定 MIC；
     MIC 用 `MaterialEditingLibrary.set_material_usage_override(..., MATUSAGE_SKELETAL_MESH, True, True)`（L104）；场景 `ASkeletalMeshActor` +
     `USkeletalMeshComponent::SetAnimationMode(EAnimationMode::AnimationSingleNode)` + `SetAnimation` / `Play(true)` + `FSingleAnimationPlayData`
     （`AnimationData` 保存 looping/playing/rate/position，加载时 `Initialize()` 应用）；检查读回 `SkeletalMesh.skeleton`/`materials`、
     `AnimSequence.sequence_length`、`AnimationData`、`Component.get_bone_transform`。
  2. 官方名字：`InterchangeGenericAssetsPipeline` / `AssetImportTask`、`USkeletalMesh` / `USkeleton` / `UAnimSequence` / `UPhysicsAsset`、
     `unreal.SkeletalMaterial`、`USkeletalMeshComponent.set_skeletal_mesh_asset` / `set_animation_mode` / `set_animation` / `play` /
     `is_playing` / `get_position` / `get_num_bones` / `get_bone_name` / `get_bone_transform`、`EAnimationMode::AnimationSingleNode`、
     `FSingleAnimationPlayData`、`UStaticMesh`/`USkeletalMesh` 材质槽、`MaterialEditingLibrary.has_material_usage` /
     `set_material_usage_override`、`EditorAssetLibrary.delete_directory`、`SlateInspectorToolset`。
  3. 与官方差：无绕路；但 **LXJ-507 共享导出器 `prepare_103_prop_anim.build_model` 的 IBM 转置缺陷**只在 97 脚本里事后修正（共享文件未改），
     LXJ-507 的 7 个动画道具（L_CharMake 11 个 SkeletalMeshActor）同样使用该输出，存在同风险，已列下一卡修正/验证；占位 `Materials/`
     资产未删；PIE 相位读回对 PIE 实例瞬态设 `ALWAYS_TICK_POSE_AND_REFRESH_BONES`（同 LXJ-507 L082）；`fire.anm`/`wood_lamp01.anm` morph/UV 轨未做。
- 盲区：未与固定客户端实际播放画面逐帧对照（时间/四元数约定沿用 LXJ-507）；`star_001` 19.93 s 循环内相对首帧最大位移 9.04 m（LBS 全帧
  实测）、titan 0.86 m，属数据原样；titan 循环闭合差 6.23° 可能有轻微跳变；`star_001` 的 9 个 actor 共享同一动画资产与同一相位（同步漂浮）；
  `wood_lamp01` 火槽仍静态全 UV additive 且在画外；导入占位 Materials 未删；灯光/机位仍推断；未打包/cook。

- **LXJ-533 更正**：本节 7 个 glTF 的 `inverseBindMatrices` 原为 row-vector 转置存储（标准列主序 `world*IBM≠I`：horse 2.49 /
  flower00 4.56 / flower01 20.1 / flower02 1.92 / light00 39.8 / tree00 424），UE 蒙皮变形；LXJ-533 已改为按 glTF 节点 TRS 层级
  求逆的列主序 IBM 并重生成 7 glTF（`skin_bind_max_error<=8.9e-7`、绑定姿态 LBS bbox 误差 <=1e-6 m）+ 用 commandlet 重导 `L_CharMake`
  7 模型骨骼资产，详见 §33 与第 575 节。


## 33. LXJ-533：修正 LXJ-507 103 动画道具 glTF IBM 转置并重导 `L_CharMake` 7 个动画模型（2026-12-18 实测）

- 背景（LXJ-532 发现）：`Tools/prepare_103_prop_anim.py::build_model` 输出的 7 个 skinned glTF 的 `inverseBindMatrices` 相对
  glTF 2.0 列主序是转置的（旧文件标准列主序 `world_bind*IBM` 误差：`20_horse_01/02` 2.49、`login_flower00` 4.56、
  `login_flower01` 20.1、`login_flower02` 1.92、`login_light00` 39.8、`login_tree00` 424；旧 7 glTF 备份在
  `Saved/scratch/lxj533_old_gltf/`），且花朵关节的 MOD `joint["world"]` 与分解出的 node TRS 还有 0.054–0.159 残差。
- 修正（`Tools/prepare_103_prop_anim.py`）：IBM 改为由**重建后的 glTF 节点 TRS 层级**（标准列向量 `translation/rotation/scale`
  + children）合成世界矩阵后求逆、按列主序写 16 float（新增 `node_trs_matrix` / `bind_world_matrices`）；新增
  `skin_bind_max_error(gltf)`（`world_bind*IBM==I`）在 `build_model` 内校验 ≤1e-3 并把 `skin_bind_max_error` 写进 stats（随
  plan/ledger 落 `Saved/CharMakePropAnim/`，不入库）；docstring 记录。几何/通道/时间约定不变。
- 重新生成：`py Tools/prepare_103_prop_anim.py` → 7 模型统计（flower00 15 joints/42 ch/150f 4.9667 s/778v/984tri；flower01
  19/53/150；flower02 6/15/150；tree00 32/16/300 9.9667 s/1086v/648tri；light00 25/20/120 3.9667 s/1744v/1752tri；horse01
  30/25/35/100 3.3 s/562v/618tri；horse02 30/23/32/534v/596tri）+ `PROP_ANIM: WROTE plan_sha256=316901f07de589cf0c354351f553fd6ab0db195d1c6bad1178a9a937bf099891 gltfs=7`；
  `py Tools/prepare_103_prop_anim.py --verify` → `PROP_ANIM: PASS models=7 animated=11 static=25`；独立探针
  `py Saved/scratch/lxj533_verify_prop_anim_skin.py` → `PROP_ANIM_SKIN_VERIFY: PASS (7 models: bind_err<=8.9e-07;
  bind_bbox_err<=1e-06 m; old_bind_err 1.92..424)`（明细：horse01/02 bind_err 6e-8 bbox 7e-8 old 2.49；flower00 6.3e-8/4e-8/4.56；
  flower01 1.2e-7/8e-8/20.1；flower02 3.4e-8/6e-8/1.92；light00 2.3e-7/3e-7/39.8；tree00 8.9e-7/1e-6/424）。
- 重导 `L_CharMake`（7 模型 35 资产 + `Materials/` 占位共 38 文件，>12 → 官方 commandlet，GUI 关闭）：sanctioned close
  `editor_restart.py --action close --reason "pythonscript commandlet: rebuild L_CharMake 7 animated prop skeletal assets after IBM
  fix (LXJ-533)"`（被「保存内容」模态框挡住——仍列 18 个 `SM_LZ_97_ARCH_*` dirty 项；置顶后第一次点击只激活窗口、第二次「不保存」
  生效退出；未保存那 18 个 arch 内存改动）→ 删除 `Content/Moxiang/Skeletal/CharMakeProps` 下 7 模型目录（files_before=38 →
  files_after=0；不删旧静态 `SM_LZ_103_PROP_*`/`M_LZ_103_PROP_*`）→ `bash Tools/build_charmake_scene.sh`（16:52:59）→
  `CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)`（日志
  `Saved/Logs/charmake_scene.log` 无 Error/Warning 行；7 个 animated mesh 全部 `imported animated mesh`、槽绑定 changed、
  `7 created anims`；28 个 SkeletalMeshes uasset 重建）→ `EditorGuard -Action restart` + `SetupLayout.ps1`（16:53:17 MCP ready）。
- 验证：`bash Tools/uepy.sh Tools/charmake_scene_check.py` → `level=/Game/Maps/L_CharMake actors=65 arch=20/20 props=36/36
  prop_ok=36 anim=11/11 static=25/25 mesh_ok=1/1 skel_mesh_ok=7/7 base_slots=7 preview=True mode=LXJCharMakeGameMode` /
  `CHARMAKE_SCENE: PASS failures=0`；浮窗 PIE（`StartPIE` floating warmup 3）：`Saved/scratch/lxj507_pie_anim_check.py` 两次
  （间隔 1.5 s，dt=1.870 s）→ `PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11 problems=0`
  （flower02 dloc 21.203 cm/drot 60.05°、light00 Bone16 16.118 cm/30.09°、tree00 Bone17 21.831 cm/0°）；`charmake_panel_check.py` →
  `CHARMAKE_PANEL: PASS failures=0`；`EditorToolset.EditorAppToolset.CaptureViewport`（`Saved/scratch/lxj507_exterior_args.json`，PIE
  内，`Tools/mcp_capture.py` 解 PNG）→ `Saved/Screenshots/LXJ533_exterior_a.png`（1,241,803 B）与 `LXJ533_exterior_b.png`
  （1,243,221 B；sha256 `91af81a1…` vs `27887f29…`；`lxj507_png_diff.py` → `changed=13923 (2.00%) mean_abs=1.55`，变化集中在
  树/花/灯区；首次抓的两张中第一张是 PIE 光照预热帧，差异 26.85% 不作动画证据，已用稳定帧覆盖）；目视对比旧
  `Saved/Screenshots/LXJ507_exterior_t2.png`（错误 IBM 导入）：旧图树冠/花瓣离散成大团白色云雾、灯笼离位，新图门楼两侧树/花紧凑、
  灯笼挂在檐下、右侧花树与墙边清晰，两帧花瓣/枝叶/灯笼位置不同；`StopPIE` → `Saved/scratch/lxj533_restore_select_view.py`
  载回 `L_CharSelect` 并设场景机位 `(11500,-8400,1400)` 目标 `(9200,-12400,900)` → `Status.ps1`：editor pid 11740、level
  L_CharSelect 42 actors、camera `11500,-8400,1400 yaw -120 pitch -6.2`、windows none；`bash Tools/log_scan.sh` `RESULT: 0`、
  `py Tools/preflight.py` `PREFLIGHT: ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest_skill --check
  up to date`、`retro check OK (112 lessons, L112 enforced measured)`。
- 官方机制三问：
  1. 官方机制：glTF 2.0 `skins.inverseBindMatrices` 为列主序 MAT4，绑定姿态蒙皮 `jointWorld(TRS)*IBM=I`；IBM 从导出的节点
     TRS 层级按标准列向量矩阵合成世界矩阵后求逆写入；官方 `UnrealEditor-Cmd.exe -run=pythonscript`（`Tools/build_charmake_scene.sh`）
     经 Interchange `AssetImportTask` 重导 7 个 `SkeletalMesh/Skeleton/PhysicsAsset/AnimSequence`；`build_creation_scene` 的
     `import_anim_prop`/`bind_anim_slots`/`place_animated_prop` 路径未改。
  2. 官方名字：glTF 2.0 `skins/inverseBindMatrices`、`prepare_103_prop_anim.build_model`/`skin_bind_max_error`/`bind_world_matrices`、
     `UnrealEditor-Cmd.exe -run=pythonscript`、`USkeletalMesh`/`UAnimSequence`/`ASkeletalMeshActor`、`EditorAppToolset.CaptureViewport`、
     `Tools/mcp_capture.py`。
  3. 与官方差：无绕路；外景对比只对旧同机位截图做定性目视（无原作同机位截图逐像素对照）；动画相位/速度仍为 ANM 30 fps 推导；
     占位 `Materials/` 资产仍生成未删；ANM 第四轨 morph/UV 未做。
- 盲区：外景目视仅定性（对照旧图确认形态明显更合理：花卉/树不再散成云团、灯笼归位）；新老图 PIE 光照预热帧不同，动画证据只用
  稳定后的两帧 diff（2.00%）；未与固定客户端播放逐帧对照；flower 模型 ANM 首帧与绑定姿态偏差（f0_err 0.086/0.293/0.068 rad）
  属数据原样；占位 `Materials/` 未删；未跑 `run_tests`（本卡无 C++ 改动）；未打包/cook。


## 34. LXJ-534：97 选角场景数据修正——`rotation_4` 非零角 yaw + `97.stm`/`97.vcl` 18 组带顶点色 glTF（2026-12-18 实测）

- 背景：owner 指出 `L_CharSelect`（97）画面问题大。数据侧复查发现三处缺陷：① 非零角摆放 yaw 用了旧 `+180`；② `97.vcl`
  烘焙顶点光未导出/未使用；③ 旧 `97_arch_*.obj` 经 UE OBJ 导入会静默丢三角形（实测现网 `SM_LZ_97_ARCH_*` 计数 vs
  `97_arch.json`：l181 2523/3051、wall_1 888/1052、dragon 1078/1228、stair_01 334/592、titana_v3_a 993/1190、wall_2 264/354、
  sujung 671/765 等；在编辑器临时新建资产重新导入 `97_arch_titana_v3_a.obj` 仍得 `verts 759 tris 993`，探针资产已删；
  glTF Interchange 导入的对象网格计数精确：fire 2/2、star 10/10、wood_lamp01 62/62、97_titan_mang 208/208）。
- yaw 推导（固定 Executive 源码 `Reports/ghidra-scene-semantics.json` `0x6500fb80`/`0x6500f630`）：方向 setter 把标准 Rodrigues
  矩阵按行走廊写入（axis Y：`[[c,0,s],[0,1,0],[-s,0,c]]`），transform update 按行向量 `S*R*T` 组合并把位置写进平移行；客户端
  世界 `(X, Y上, Z)` → UE `(X, -Z, Y)`；MOD glTF 为 `(-clientX, clientY, clientZ)`，Interchange glTF 导入映射 `(x,z,y)`
  （实测 wood_lamp01 UE 本地 bounds = glTF `(x,z,y)*100`）→ 解 `cos(yaw)=-cos(angle), sin(yaw)=sin(angle)` →
  **actor yaw = `(180 - degrees(angle)) % 360`**（angle=0 与旧 +180 相同）。旧 `Saved/scratch/rotation_convention_proof.py`
  只是两套导出互比，未对客户端 R 矩阵，非零角符号错。
- 改动：`Tools/prepare_select_scene97_objects.py` yaw 公式/注记；重生成 `97_objects_layout.json`（sha256 `ba48436f…`，28,124 B）：
  line 13 `97_titan_mang`（θ=0.97 rad）`235.5769 → 124.4231`、line 30 `star_001`（θ=-1.92 rad）`69.9922 → 290.0078`、其余 17 行
  θ=0 仍 180。独立探针 `py Saved/scratch/lxj534_verify_yaw.py` → `SELECT_SCENE97_YAW_VERIFY: PASS (titan_mang yaw=124.4231
  forward_cm=-210.1 median_cm=59.4; star_L30 yaw=290.0078; zero_angle_rows=17 yaw=180)`：行向量公式下披风重心在静态 arch Titan
  背后（沿 face03−head03 朝向 −210.1 cm、贴面中位 59.4 cm），旧 +180 在身前（+376.3 cm / 107.5 cm）；actor 变换与行向量公式
  逐点最大误差 0.00011 cm。
- 连锁修正：LXJ-533 修好共享 `prepare_103_prop_anim.build_model` 后，`prepare_select_scene97_anim.py` 的 LXJ-532
  `transpose_inverse_bind_matrices` 变成双重转置（重跑 `skin bind is not identity 71.48` 被自检拦下）→ 删该转置/调用，直接用
  共享列主序 IBM + 保留 `world_bind*IBM==I` 自检。重生成 `--check` PASS：`star_001_anim.gltf` 字节不变（74,260 B，
  sha `0d5f006d…`），`97_titan_mang_anim.gltf` 34,791 B、仅 38 个 IBM float 差 ≤6e-8（sha `f5c2026b…`），`97_anim_layout.json`
  7,464 B（static layout sha `ba48436f…`）。
- `97.vcl` 顶点色：42,444 B = 10611×4，与 97.stm 32 对象（flag 全 0x0，均需颜色）逐对象顶点数对齐，alpha 全 0xFF；4 字节小端按
  固定 SS3DGFunc `0xAARRGGBB` 取 R=(w>>16)/G=(w>>8)/B=w。空间相关实测：距 8 个 `fire.chr` 行 ≤300 cm 顶点均 RGB
  (230.1,129.8,121.8)、2–5 m (84.9,90.1,86.5)；距 9 个 `star_001.chr` 行 300–600 cm (134.1,145.2,137.5)、2–5 m (61.4,61.5,61.4)
  → 静态模型的烘焙场景光（火/星/灯位照度）；组合公式未从渲染器代码证明（推断，LXJ-535 目视复核）。
- 新脚本 `Tools/prepare_select_scene97_arch.py`（纯 stdlib，冻结 `97.stm` `f77b6ce8…`/`97.vcl` `cbec0890…`）：解析 97.stm 到 EOF
  （440,506 B，trailer `00000000`，32 对象/10611v/11059tri/18 材质；丢 4 个未引用哨兵顶点 → 10607v）；输出
  `Assets/Moxiang/ue_import/select_scene97_arch/<slug>.gltf` ×18（总 788,801 B；`(clientX, clientY, -clientZ)*0.01`，uv
  `(u, 1-v)`，`COLOR_0=(R/255,G/255,B/255,1)` 原始字节按线性光强，三角形 `(i0,i2,i1)` 反转为 glTF CCW，`cross·normal`
  同意 11046/11059，13 个原 STM 法线异常记录在案）+ `Assets/Map/scene97/97_arch_colors.json`（16,875 B）。验证：
  `py Tools/prepare_select_scene97_arch.py --check` → `SELECT_SCENE97_ARCH_COLORS_PREPARE: PASS (18 groups 10607v 11059tri;
  vcl 10611 records; gltfs 18; matches 97_arch.json)`；独立探针 `py Saved/scratch/lxj534_verify_arch_colors.py` →
  `SELECT_SCENE97_ARCH_COLORS_VERIFY: PASS (18 gltfs 10607v 11059tri; colors==97.vcl 10607/10607; pos+uv==old OBJ 10607/10607;
  winding anomalies 13)`。
- 官方机制三问：① 机制 = 固定 Executive 行向量 `S*R*T` + glTF 2.0 `COLOR_0`（线性 RGBA）+ UE Interchange glTF 导入
  （`GLTFMeshFactory.cpp` 对 `COLOR_0` 做 `SRGBToLinear` 抵消引擎顶点色 sRGB 存储，导出写原始 VCL/255 时 shader `VertexColor`
  收到同值）；② 名字 = `0x6500fb80`/`0x6500f630`、glTF `COLOR_0`、Interchange `FPrimitive::GetColors`、`prepare_select_scene97_arch.py`；
  ③ 差 = 无绕路；VCL 组合公式/Gain 推断。
- 盲区：VCL 组合公式/Gain 未证（线性光强 × BaseTex × Gain，LXJ-535 拟合与目视）；`star_L30` 对称星点无法从几何验证方向；
  旧 `+180` 在 map17/103 非零角行的潜在偏差未扩散修（另卡候选）；本卡未改 UE/关卡/相机/灯光。门禁：`prepare_select_scene97.py
  --check` PASS、`audit_data matches FIXED_PAYLOAD_17`、`log_scan RESULT 0`、`preflight ready`。


## 35. LXJ-535：`L_CharSelect` 重建——18 arch 带 `COLOR_0` glTF + 烘焙光母材质 + 披风新 yaw + 机位（2026-12-18 实测）

- 背景：owner 指出 `L_CharSelect`（97）画面问题大；LXJ-534 在数据侧清出三项缺陷（非零角 yaw 用错 +180、`97.vcl`
  烘焙光未接入、旧 arch OBJ 经 UE OBJ 导入丢三角形）并落盘 18 个带 `COLOR_0` 的 `select_scene97_arch/*.gltf`。
- 改动（`Tools/build_select_scene97.py`）：`build_arch` 改读 `Assets/Map/scene97/97_arch_colors.json`；18 个 arch 网格改由
  官方 Interchange glTF 管线导入（`AssetImportTask` + `InterchangeGenericAssetsPipeline`：no materials /
  `recompute_normals=False` / `build_nanite=False` / `collision=False` / `use_source_name_for_asset`；已有
  `SM_LZ_97_ARCH_*` 则复用，commandlet 前在磁盘删旧资产重建）；新母材质 `M_LZ_97_ARCH_Baked`：Opaque、`MSM_UNLIT`、
  `two_sided=True`，表达式 `TextureSampleParameter2D(BaseTex).RGB × ComponentMask(VertexColor.RGB) × ScalarParameter(Gain)` →
  `MP_EMISSIVE_COLOR`；18 个 `M_LZ_97_ARCH_<SLUG>` MIC 改父材质为该母材质（BaseTex 不变），并写入网格默认槽 + 保存；
  `SelectScene97Camera` 机位改为 `(14100,-9600,620) → (10400,-12800,800)`（`yaw -139.1`，`pitch 2.1`）；
  对象/动画摆放 yaw 来自 LXJ-534 布局（Titan 披风 line 13 = `124.4231`，star L30 = `290.0078`）。4 灯基线不变
  （Sun/SkyLight/SkyAtmosphere/HeightFog，均为推断）。
- `Gain` 标定（编辑器视口 CaptureViewport 对比，两轮内）：母材质按 `2.0` 首建 → `Saved/scratch/lxj534/lxj535_view_a.png`
  中星光地板高光过曝（前景像素 `(209,198,158)` vs 中心盘 `(128,158,99)`）；改 `Gain=1.0`（`lxj535_set_gain.py`）→
  `lxj535_view_g1.png` 前景 `(167,152,106)`、中心盘 `(82,106,61)`、墙 `(19,32,26)`，无刺眼裁切；最终 builder 常量
  `BAKED_GAIN = 1.0`（`VCL byte/255` 作线性光强乘数，255 = 贴图原亮度；推断参数）。机位对比 `view_a/g1`（旧 A：
  `(14800,-9700,700)`，右缘把 L181 金甲切一半、Titan 偏小）vs 候选 B（`(14100,-9600,620)` 朝 `(10400,-12800,800)`，
  Titan 更大居中、右缘无裁切、天窗开口更小）→ 采用 B；回写 builder 后在编辑器内 `bash Tools/uepy.sh
  Tools/build_select_scene97.py`（资产复用、仅重摆 42 actor + 更新相机）→ `SELECT_SCENE97_BUILD: PASS (arch=18/18
  textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True
  actors=42 saved=True)`，日志 `arch: 18 of 18 group(s) placed (18 textured, 18 materials, master=M_LZ_97_ARCH_Baked
  gain=1.00)`、`camera SelectScene97Camera at (14100,-9600,620) yaw -139.1 pitch 2.1 auto_activate=True`。
- 重建（>12 资产，官方 commandlet + GUI 关闭）：`py Tools/editor_restart.py --action close --reason "pythonscript
  commandlet: rebuild L_CharSelect with coloured arch glTF, baked-light master and corrected yaw (LXJ-535)"`（账本 2 条，
  本次关闭无「保存内容」模态框）→ 磁盘删除 46 文件：`SM_LZ_97_ARCH_*.uasset` 18、`M_LZ_97_ARCH_*.uasset` 18、
  `Content/Moxiang/Skeletal/SelectScene97` 2 动画模型 10 文件（因 `97_titan_mang_anim.gltf` IBM float 更新）→
  `bash Tools/build_select_scene97.sh`（17:27:47）：`SELECT_SCENE97_BUILD: PASS (… actors=42 saved=True)`，
  `Saved/Logs/select_scene97.log` 0 Error/Warning 行；18 arch 逐个读回三角形数全等（如 `l181 3051/3051`、`wall_1
  1052/1052`、`dragon 1228/1228`、`stair_01 592/592`、`titana_v3_a 1190/1190`、`75_bottom_01 16/16`），2 动画模型重导
  （`97_titan_mang` 2.8000 s、`star_001` 19.9333 s，槽绑定 changed=1）→ `EditorGuard -Action restart`（17:27:52 起，
  17:28:08 MCP ready）+ `Tools/SetupLayout.ps1`（pid 26240）。
- `Tools/select_scene97_check.py` 扩展：读 `97_arch_colors.json` 核对 18 组 slug/texture/vertices/triangles、每份源 glTF
  sha256；母材质 `M_LZ_97_ARCH_Baked` 读回（`MSM_UNLIT`、`BLEND_OPAQUE`、`two_sided`、含 `BaseTex`/`VertexColor`/`Gain=1.0`
  且 `Multiply>=2`）；每 arch mesh `get_num_triangles(0)` == manifest triangles（合计 11059）、`has_vertex_colors=True`；
  每 MIC 父材质 = `M_LZ_97_ARCH_Baked`、BaseTex 正确；相机 location/rotation 对照常量（±1 cm / ±0.5°）；其余 42 actor/
  对象/动画/灯检查保留。实测：`SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18
  objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42`。
- 验证（重启后）：浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）`lxj532_pie_anim_check.py` 两次（dt=2.359 s）→
  `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`（titan max_dloc
  319.627 cm/max_drot 34.06°，9 star 278.843 cm）；`Tools/select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；
  `SlateInspectorToolset.Snapshot` 取本次 PIE 窗 ref `w14`（1286×760）→ `Screenshot` → `Saved/Screenshots/LXJ535_select_scene97_pie.png`
  （1,542,684 B）；编辑器 `CaptureViewport`（FOV 90，相机 B）→ `Saved/Screenshots/LXJ535_select_scene97_view.png`
  （1,182,574 B）。目视：圆形雕花地板/内盘（75_bottom_01 贴图暖色但 VCL 均 (36,89,92) → 渲染为暗绿，直接证明顶点色生效；
  外圈 75_bottom_03 为浅褐）/正面 Titan（蓝披风在身后、位于腿间可见，无蓝色巨翼）/西侧神龛与蓝幡/绿符文洞壁/洞顶缺口天空
  正常；`StopPIE` → `Saved/scratch/lxj535_restore_view.py` 载回 `L_CharSelect` 并设机位 `(14100,-9600,620)` →
  `Status.ps1`：editor pid 26240、level L_CharSelect 42 actors、camera `14100,-9600,620 yaw -139 pitch 2.1`、windows none；
  `bash Tools/log_scan.sh` → `RESULT: 0`、`py Tools/preflight.py` → `PREFLIGHT: ready`。
- 官方机制三问：① 机制 = glTF 2.0 `COLOR_0`（线性 RGBA）经 Interchange glTF 导入（`GLTFMeshFactory.cpp` `SRGBToLinear`
  抵消引擎顶点色 sRGB 存储）进 StaticMesh 顶点色（`EditorStaticMeshLibrary.has_vertex_colors` 核）；材质 `BaseTex ×
  VertexColor × Gain` Unlit Emissive 复现静态烘焙光；② 名字 = `InterchangeGenericAssetsPipeline`、`MaterialExpressionVertexColor`、
  `MaterialExpressionComponentMask`、`M_LZ_97_ARCH_Baked`、`EditorStaticMeshLibrary.HasVertexColors`、`EditorToolset.EditorAppToolset.CaptureViewport`、
  `SlateInspectorToolset.Snapshot/Screenshot`；③ 差 = 无绕路；Gain/机位/4 灯/雾为推断；无原作截图逐像素对照。
- 盲区：无原作选角背景截图对照（机位/亮度只能数据+目视拟合）；VCL 组合公式（线性光强 × Gain 1.0）未从渲染器代码证明；
  UE 顶点色经 Interchange 的 8-bit 量化未逐顶点读回（以 `has_vertex_colors` + 材质连线 + 内盘暗绿/外圈浅褐对比佐证）；
  `star_L30` yaw 方向未证；8 个 fire 卡片在机位下很小/融入神龛亮区，fire 逐相位/亮度未细化（下一卡候选）；`97_titan_mang`
  循环闭合 6.23°/首帧偏差属原数据；未改 C++；未打包/cook。


## 36. LXJ-536：`L_CharSelect` 机位按固定数据修正（火焰 billboard ±Z + SE 剖面 + 舞台圆心，2026-12-18 实测）

- 背景：LXJ-535 的机位 `(14100,-9600,620)→(10400,-12800,800)` 是看视口截图挑的，没利用固定客户端里的方向性
  证据。owner 再次反馈问题很大后复查 `fire.mod`/`star_001.mod`/`97.map`/`97.stm` 发现三条硬约束：
  1. **火焰卡片法线 = ±client Z**：`fire.mod` 4 顶点在 client X-Y 平面（x span 79.69、y span 227.17、z span 0.0，
     法线 ±Z）；`97.map` 8 条 `fire.chr` 的 `rotation_4` 均为 `(0,1,0,0)`（angle 0，绕 Y 不变法线）；
     `star_001.mod` 5 张 mindle 卡片同样在 X-Y 平面。相机必须沿 ±Z 看（否则火焰侧立）：
     南→北视线与法线 |dot|=1.000；LXJ-535 对角机位只有 0.654（近水平向东更只有 0.120）。
  2. **布景是 0..270° 剖面**：绕圆台中心 `(12575.6, 11980.0)`（`bottom_1/2/3` 包围盒中心一致）统计 `97.stm`
     顶点方位：`wall_1`/`wall_2` 只覆盖 0..270°（bin 0..260），`roof` 覆盖 0..270°；SE 象限 280..350° 无墙无顶
     （舞台剖面缺口；顶还有半径 ~23.5 m 中央圆孔）。南侧相机（az≈260°）朝北看时缺口在镜头后/画外；对角机位会把
     剖面边缘/空洞带进画面。
  3. **圆台居中**：南→北构图下，`bottom_01` 龙纹圆盘/`bottom_02` 花砖环/`bottom_03` 外圈石台居中（角色站位舞台），
     左：西墙神龛 + `throne_1`/`banner`/`dragon` + 4 张 west fire；左中：静态 Titan（面向东偏南）；右：`L181`
     蓝水晶金框法坛 + 红岩座；上方：洞顶圆孔。
- 机位定稿（推断但由上述数据约束）：`CAMERA_LOCATION=(11800,-7400,900)`、`CAMERA_TARGET=(11277,-12373,900)`
  （UE；`yaw -96.0° pitch 0.0°`，FOV 仍 90）。候选抓图 `Saved/scratch/lxj534/lxj536_C1.png`、`D1.png`、`D3.png`
  对比后取 C1（神龛完整在左、蓝水晶法坛在右且不被面板遮挡、圆台居中、Titan 左中、圆孔占顶中）。
- 改动与验证：`Tools/build_select_scene97.py`/`Tools/select_scene97_check.py` 相机常量同步；编辑器内重摆
  `bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18
  materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`
  （日志 `camera SelectScene97Camera at (11800,-7400,900) yaw -96.0 pitch 0.0 auto_activate=True`）；
  `select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | … actors=42`。独立数据探针
  `py Saved/scratch/lxj536_verify_camera_evidence.py` → `SELECT_SCENE97_CAMERA_EVIDENCE: PASS (fire 8/8 angle=0
  normal=+/-Z; star cards 5/5 plane XY; walls/roof az 0..270 with SE gap 280..350 empty; south->north |dot|=1.0)`；
  编辑器读回 `bash Tools/uepy.sh Saved/scratch/lxj536_verify_fire_facing.py` → `SELECT_SCENE97_FIRE_FACING: PASS
  (8 fire cards normal=local Y, min |dot| with camera forward=0.9945)`。浮窗 PIE 两阶段
  `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`、
  `SELECT_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ536_select_scene97_view.png`（1,180,705 B）与
  `LXJ536_select_scene97_pie.png`（1,573,181 B）：可见神龛/火焰灯笼正面、圆形舞台居中、Titan 左中（披风在后）、
  蓝水晶法坛右侧、洞顶圆孔与绿符文洞壁；`StopPIE` → `lxj536_restore_view.py` 恢复机位 → `Status.ps1`：editor
  42 actors、camera `11800,-7400,900 yaw -96 pitch 0`、windows none；`log_scan RESULT 0`、`preflight ready`。
- 官方机制三问：① 机制 = 固定客户端 `.mod` 卡片平面 + `97.map` 行向量 `rotation_4` 决定 billboard 朝向；`97.stm`
  世界顶点/`bottom` 圆盘中心决定布景方向与舞台中心；UE 侧仍用官方 `CameraActor`（`auto_activate_for_player=PLAYER0`）
  + `set_level_viewport_camera_info` 摆位；② 名字 = `fire.mod`/`star_001.mod`/`97.map`/`97.stm`、
  `EditorToolset.EditorAppToolset.CaptureViewport`、`SlateInspectorToolset.Snapshot/Screenshot`；③ 差 = 无绕路；
  97.map 无相机字段、主客户端 exe 不在固定包内 → 精确机位/FOV 仍是推断（约束内的合理机位）。
- 盲区：无原作选角截图逐像素对照；精确位置/高度/FOV 未证；选角角色尚未在场景中出生（本轮只改机位）；VCL 公式/
  Gain 1.0/灯光/天空仍为推断未改；未改 C++/未打包。

## 37. LXJ-537：`L_CharSelect` 按固定客户端 D3D8 固定管线重做材质光照（伽马空间调制 + 去自造日光 + VL 环境因子，2026-12-18 实测）

- 背景：owner 反馈“感觉很乱，复刻 20 年前作品应严谨准确”。复查固定客户端渲染器与固定数据：
  - `client/SS3DRendererForMuk.dll`（sha `75d65e76…`，PE32，内部名 `4DyuchiGXRenderer.dll`，imports `d3d8.dll`）→ 固定管线
    D3D8；固定 CN 反编译 `Saved/scratch/ghidra_alphainit.utf8.txt`（`FUN_6400d3a0`）：初始化调用
    `SetAmbientColor(0xff202020)`，纹理 stage0 COLOROP=4(MODULATE) TEXTURE×DIFFUSE、stage1 COLOROP=5(MODULATE2X)，
    之后由各网格类按材质覆盖（机制见 `Saved/scratch/original_render_audit/` 副本：`VLSMeshObject.cpp:154-210`
    lighting FALSE、stage0 MODULATE、stage1 DISABLE；`VLMeshObject.cpp:199,249,266-356` lighting TRUE、`SetMaterial`
    用 MOD 材质字段、两 stage MODULATE；`MaterialManager.cpp:211-256` 写 `D3DMATERIAL8`、`SELF_ILLUNUM=0x10000000`
    才置 Emissive=白；`CoD3DDevice.cpp:1632-1649` 按 mesh_flag：ALIGN_VIEW→CBillBoardObject、RIGID→VLS、否则 VL）。
  - 旧 arch 材质是 UE 线性空间 `BaseTex_lin × VCL_raw × Gain`：相对固定管线，低 VCL 墙面/地板/披风被提亮
    `x^(1-1/2.2)`、对比被压平 → 亮绿纸片感。改为在 UE 线性着色图里重现 D3D8 8-bit 伽马调制：
    `Emissive(linear) = pow( saturate( pow(BaseTex, 1/2.2) × VertexColor.RGB × Gain 1.0 ), 2.2 )`（`M_LZ_97_ARCH_Baked`；
    若已有母材质仍是旧图则原位清空重建，`delete_all_material_expressions` 后逐个删残留）。效果：暗洞窟、火池/蓝水晶
    局部亮、绿符文 subtle、背景黑。
  - 自造日光：97.map `GX_LIGHT 0`、无天空/雾字段 → `build_daylight()` 不再生成 Sun/SkyLight/SkyAtmosphere/HeightFog
    （LXJ-527 占位），场景 `actors 42→38`（18 arch + 19 objects + 1 camera）、`lights=0`，背景为引擎默认清屏黑。
  - 动态 VL 对象：`97_titan_mang` mesh `c` mesh_flag 0x10（NOT_SOLID）、`wood_lamp01` Mesh01/Cone01/WDG* flag 0（VL 网格）；
    无灯时 D3D8 顶点色 = 材质 ambient × 全局环境光 0x202020 = `ambient_byte × 32 / 65025`。新母材质 `M_LZ_97_OBJ_Baked`
    （Opaque、Unlit、two-sided；`BaseTex^(1/2.2) × Factor → saturate → ^2.2`，参数 `BaseTex`/`Factor=1.0`）；
    4 个非加法对象 MIC 改父到它并设 Factor：
    - `titana_v3_c`：`97_titan_mang.mod` 材质两条（面组倒序映射：g_mtl=1 142 面 → material[0] ambient `0x7a7a7a`(122)；
      g_mtl=0 66 面 → material[1] ambient `0x0a0a0a`(10)）→ `((142×122+66×10)/(208×255))×(32/255)=0.04255` → **0.0425**
      （glTF 合并同贴图材质后两原始面组共用一个 UE MIC，单槽面加权近似）。
    - `dg_lamp04`/`lamp_wood`/`lamp_wood2`：ambient `0xffffff` → `32/255=0.12549` → **0.1255**。
    - 原卡初稿误读 `0x0a0a0a` 为 `0xa0a0a0` 且漏乘全局环境光（曾取 0.5257/1.0），执行中以固定数据探针结果修正。
  - billboard 例外：`fire.mod` `pf00` flag 0x30、`star_001.mod` `mindle01..05` flag 0x9e000030、`wood_lamp01` `pf00`
    flag 0xbc000030 均为 ALIGN_VIEW → `CBillBoardObject`（审计副本与固定反编译未覆盖其 render）；`star_001.mod` 材质
    flag `0x10000104` 含 `SELF_ILLUNUM` 与 raw texture additive 一致；`fire`/`skull_flame01` 保持既有
    `M_LZ_97_OBJ_FireCard`/`M_LZ_97_OBJ_Additive` 不改（scope 明示）。
- 验证（全部实测）：
  - 独立数据探针 `py Saved/scratch/lxj537_verify_fixed_pipeline.py` →
    `SELECT_SCENE97_FIXED_PIPELINE: PASS (renderer PE32 imports d3d8.dll 4DyuchiGXRenderer init ambient 0xff202020; 97.map lights=0; titana_v3_c factor=0.04255 (142x0x7a+66x0x0a); lamp factor=0.12549; fire/star/wood pf00 billboards)`。
  - 编辑器内重摆 `bash Tools/uepy.sh Tools/build_select_scene97.py` →
    `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)`
    （日志 `created baked object master M_LZ_97_OBJ_Baked … gamma-space`、`lights: none (97.map GX_LIGHT 0…)`、
    `obj titana_v3_c baked Factor -> 0.0425`、`obj dg_lamp04/lamp_wood/lamp_wood2 baked Factor -> 0.1255`；
    过程偏差：`set_material_instance_scalar_parameter_value` 本绑定成功也返回 False，改为读回校验）。
  - 读回 `bash Tools/uepy.sh Tools/select_scene97_check.py` →
    `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38`
    （新增：无灯/无灯类 actor、38 actor、arch 母材质 Power≥2（含 1/2.2 与 2.2 指数）+Saturate、对象母材质 Unlit/Opaque/
    two_sided/BaseTex/Factor=1.0/Power/Saturate/Multiply、4 MIC 父与 Factor）。
  - 浮窗 PIE：`lxj532_pie_anim_check.py` 两次 → `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`；
    `select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；截图（新 PIE 窗 w75）`Saved/Screenshots/LXJ537_select_scene97_pie.png`
    （794,335 B），编辑器视口 `CaptureViewport`（相机 C1）`Saved/Screenshots/LXJ537_select_scene97_view.png`（541,194 B）：
    暗洞窟、左神龛火池/火灯笼、右蓝水晶 L181 法坛、绿符文洞壁、圆台龙纹居中、Titan 静态像居中偏左；
    动态披风（VL ambient 因子 0.0425）几乎融入暗部。`StopPIE` → `lxj536_restore_view.py` 恢复机位 → `Status.ps1`：
    editor 38 actors、camera `11800,-7400,900 yaw -96 pitch 0.0`、windows none。
  - 门禁：`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；
    `py Tools/preflight.py` → `PREFLIGHT: ready`（期间 `LogHttp:` 超过旧上限 100：实测本编辑器会话 MCP 调用触发离线
    POST `api.openai.com/v1/chat/completions` 重试，54 min 128 条 `Retry 1`；已把允许上限 100→300 并在 allowlist
    reason 写明实测来源，非工程缺陷）。
- 官方机制三问：① 固定机制 = D3D8 固定管线（VLS 顶点色/烘焙光伽马调制；VL 材质光照用 `D3DRS_AMBIENT` 全局环境光 +
  材质 ambient）；UE 侧官方机制 = 一个 `UMaterial`（Unlit，Emissive 输出线性）+ `UMaterialInstanceConstant` 标量参数，
  仍用官方 Python 资产/关卡重建与 `SlateInspector`/`CaptureViewport` 验证。② 名字：`SS3DRendererForMuk.dll`
  (`4DyuchiGXRenderer.dll`)、`D3DRS_AMBIENT`/`SetAmbientColor(0xff202020)`、`MaterialEditingLibrary`、
  `M_LZ_97_ARCH_Baked`、`M_LZ_97_OBJ_Baked`。③ 差：旧材质用 UE 线性乘、旧场景有自造日光、旧对象材质仍受 UE 光照；
  按固定管线改正。
- 盲区：未反编译固定 CN 渲染器的 VL render 与 billboard render 函数（机制引用台服源码副本，仅作调用链解释，数值全取固定
  CN 数据）；未证明 97 场景运行期没有覆盖 ambient/emissive 或启用全局方向光（主客户端 exe 不在固定包内）；`titana_v3_c`
  两原始材质面组共用单 UE MIC，Factor 0.0425 为面加权近似；fire/star/wood pf00 billboard 亮度沿用既有 map17 fire
  设置，未按 billboard 源码逐项验证；Gain 1.0 为 1× modulate；清屏黑为默认推断；无原作选角截图逐像素对照；未改 C++/未打包。

## 38. LXJ-538：固定 CN `SS3DRendererForMuk.dll` VL/VLS/BillBoard 渲染路径复核 + 97 对象 EFFECT 自发光与 billboard 材质修正（2026-12-18 实测）

- 背景：LXJ-537 用台服源码机制副本推断渲染路径并把 titan/lamp 环境因子取 0.0425/0.1255、fire 沿用 map17 FireCard。本卡用固定 CN
  `SS3DRendererForMuk.dll`（sha `75d65e76…`）反汇编（Ghidra 项目 `Saved/scratch/ghidra_renderer2/Renderer2`，JDK
  `C:\Tools\jdk25\jdk-25.0.5.1+2`；证据 `Saved/scratch/lxj538_decomp*.txt`、`lxj538_ranges.txt`、`lxj538_scanpush.txt`、
  `lxj538_vtablecalls.txt`、`lxj538_createmesh.txt`、`lxj538_ctors.txt`、`lxj538_funcs*.txt`）核实：
  - **网格对象工厂 `0x6400ecf0`**：`(flags&0xF)==3` → alloc 0x94/ctor `0x64001ba0`（CLM）；`(flags&0xF0)==0x30` → alloc 0x68/ctor
    `0x6400a0e0`（CBillBoardObject，vtable `0x6403f80c`，写入字节 `c7 06 0c f8 03 64`）；rigid `0x100` → alloc 0xb8/ctor
    `0x64004f80`（CVLSMeshObject，vtable `0x6403f628`）；否则 alloc 0x5c/ctor `0x64003cf0`（CVLMeshObject，vtable `0x6403f5fc`）。
    三张 vtable slot6(+0x18)=Render：`0x64004450`（VL）、`0x64005300`（VLS）、`0x6400a2a0`（BillBoard）。
  - **VL Render `0x64004450`**：`D3DRS_LIGHTING TRUE`（`0x6400480c` 字节 `6a 01 68 89 00 00 00 55 ff 92 c8 00 00 00`）；
    `D3DRS_NORMALIZENORMALS TRUE`；按面组从材质结构 +0x24 拷贝 17 dword `D3DMATERIAL8`；无 `SELF_ILLUMIN` 属性(bit 0x2) 时，
    若渲染标志 `RENDER_TYPE_SELF_ILLUMIN`(0x80) 置位 → Emissive=Diffuse（`0x640048e5` `f6 40 68 02` + `0x640048eb`
    `8a 84 24 a0 01 00 00 84 c0`），否则 Emissive=renderer+0x400（ctor `FUN_6400fe00` 清零 `param_1[0x100..0x102]`=0）；
    `SetMaterial`（dev vtable +0xa8）、`BeginAlphaMeshObject(2,dwAlpha)`、stage0/1 `COLOROP=MODULATE(4)`（`0x640049f4`/`0x64004a0b`）；
    结束 `D3DRS_LIGHTING FALSE`（`0x64004c22`）。
  - **VLS Render `0x64005300`**：`ALPHABLEND FALSE`、stage0 `COLOROP=MODULATE(4)`（`0x64005368`）、stage1 `COLOROP=DISABLE(1)`
    （`0x640053ae`）；无 LIGHTING TRUE（函数体无 `6a 89`）；仅 SELF_ILLUMIN 属性才 SetMaterial；结束 LIGHTING FALSE。证实 arch
    伽马 1× 顶点色调制。
  - **BillBoard Render `0x6400a2a0`**：stage0 `COLOROP=MODULATE(4)`（`0x6400a33b`）、stage1 `COLOROP=DISABLE(1)`
    （`0x6400a348` 一带）；函数体无 LIGHTING TRUE（init `0x6400d3ad` 已 `SetRenderState(0x89,0)`）；VB 由 `FUN_6400a5b0` 调
    `FUN_640067b0(stride 0x14, usage 8, FVF 0x102, pool 1)` 创建（FVF=XYZ|TEX1，无 diffuse → `D3DTA_DIFFUSE` 默认白），
    SetMaterial 在 lighting off 下不影响颜色；输出 = 原始贴图 RGB × 贴图 α，additive 材质 flag `0x104` 走 `BeginAlphaMeshObject(1)`
    的 `SRCALPHA/ONE`；**无 UV 动画/SubUV、无 emissive 倍率、无底边淡出**；meshFlag<0 时 `ZWRITEENABLE FALSE`
    （star/wood pf00 `0x9e000030`/`0xbc000030`，fire `0x30` 否）。
- **EFFECT(0x2) 自发光改正**：固定 `97.map` 19 行 flags 实测 **14/19 行带 `0x2`**（titan `1000002`、west 4 fire `1000002`、
  star×8 `1000006`、wood `1000002`；east 4 fire flags=0、star L30 flags=0）。客户端机制 `GXObject.cpp:107,112-115,214-225`：
  `GXOBJECT_CREATE_TYPE_EFFECT → EnableAsEffect() → EnableSelfIllumin()`（渲染标志 |= `RENDER_TYPE_SELF_ILLUMIN` 0x80）；VL Render
  因此对非 SELF_ILLUMIN 材质置 Emissive=Diffuse：
  - `titana_v3_c` 两条材质（倒序 g_mtl 映射）：mat0 diffuse 0x171717(23)+ambient 0x7a7a7a × 0x20/255 → `0.150235`（142 面）；
    mat1 diffuse 0x171717 + ambient 0x0a0a0a × 0x20/255 → `0.095117`（66 面）；面加权 `0.132745` → **Factor 0.1327**
    （替换 LXJ-537 的 0.0425）。
  - `dg_lamp04`/`lamp_wood`/`lamp_wood2` diffuse=ambient=0xffffff → `1 + 32/255 = 1.1255` clamp 1.0 → **Factor 1.0**（替换 0.1255）。
- **billboard 材质修正**：`M_LZ_97_OBJ_Additive` 改为伽马空间 α 调制 `Emissive(linear)=pow(saturate(pow(BaseTex.RGB,1/2.2) ×
  BaseTex.A),2.2)`（additive unlit two-sided，不设 disable_depth_test；旧图原位清空重建）；`fire` 槽去掉 FireCard override，
  直接绑 `M_LZ_97_OBJ_SKULL_FLAME01`（`M_LZ_97_OBJ_Additive` + `T_LZ_97_OBJ_SKULL_FLAME01`）——原始静态 UV 子区单帧 × α
  additive，无 4×2@30fps SubUV/底边 6%/emissive 1.6/关深度测试；`M_LZ_97_OBJ_FireCard`/`M_LZ_97_OBJ_FIRE` 旧资产保留但不再使用。
- 验证（实测）：`py Saved/scratch/lxj537_verify_fixed_pipeline.py` →
  `SELECT_SCENE97_FIXED_PIPELINE: PASS (renderer PE32 d3d8 4DyuchiGXRenderer; classes VL=64004450 VLS=64005300
  BillBoard=6400a2a0; 97.map lights=0 effects=14/19; titana_v3_c factor=0.13275 (0x17+0x7a*0x20/255 x142,
  0x17+0x0a*0x20/255 x66); lamps factor=1.0 (clamped diffuse+ambient*0x20/255); billboard raw static texture*alpha additive)`
  （探针同时校验固定 DLL hash/PE/imports、工厂与三 vtable slot6、VL/VLS/BillBoard 关键机器码字节、VB stride/FVF、MOD 材质/面组）；
  编辑器重摆 `bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18
  materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)`
  （日志 `rebuilt additive unlit master M_LZ_97_OBJ_Additive with gamma-alpha graph …`、`obj titana_v3_c baked Factor -> 0.1327`、
  `dg_lamp04/lamp_wood/lamp_wood2 baked Factor -> 1.0000`、`obj fire mesh=SM_LZ_97_OBJ_FIRE slots=['skull_flame01'] changed=1`）；
  读回 `bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect
  mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38`；浮窗 PIE
  `lxj532_pie_anim_check.py` ×2 → `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10
  problems=0`；`select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ538_select_scene97_view.png`
  （542,718 B）与 `LXJ538_select_scene97_pie.png`（796,902 B，PIE 窗 w89）：暗洞窟、神龛火焰静态单帧、Titan 静态/动态披风
  比例正常；`StopPIE` → `lxj536_restore_view.py` 恢复机位 → `Status.ps1`：editor 38 actors、camera `11800,-7400,900 yaw -96
  pitch 0.0`、windows none。
- 官方机制三问：① 机制 = 固定 CN D3D8 固定管线渲染状态（VL lighting TRUE + D3DMATERIAL8 + EFFECT self-illum Emissive=Diffuse；
  VLS/BillBoard lighting FALSE + stage0 MODULATE + 顶点色/无 diffuse 白 + 贴图 α blend）→ UE 官方 `UMaterial` Unlit 图 +
  `UMaterialInstanceConstant` 参数近似；② 名字 = `SS3DRendererForMuk.dll`、`D3DRS_LIGHTING`/`D3DRS_AMBIENT`、`D3DMATERIAL8`、
  `FVF 0x102`、`M_LZ_97_OBJ_Additive`/`M_LZ_97_OBJ_Baked`；③ 差 = LXJ-537 漏掉 EFFECT self-illum 与 billboard α/静态 UV，
  本卡已按固定反汇编改。
- 盲区：`SS3DExecutiveForMuk.dll`/主客户端 exe 未反编译，EFFECT→EnableSelfIllumin 用机制副本 + 固定 map flags；VL 顶点色
  D3D8 浮点→8-bit 舍入未逐值模拟（用连续公式）；titan 两原始面组共用单 MIC 面加权近似；wood_lamp01 Cone01 等 VL 加性火槽
  共享 billboard additive MIC（0.1255 环境因子未拆槽）；fire 在 UE additive 无深度写入 vs 固定 fire 写 z 未拆；清屏黑/无灯
  为既定推断；无原作截图逐像素对照；未改 C++/未打包。

## 39. LXJ-539：选角角色出场——L_CharSelect 97 圆台中央生成已提交角色 + 固定 VL 环境因子材质（2026-12-18 实测）

- **背景**：`L_CharSelect` 97 场景材质/机位完成后，选角面板 5 槽只有槽 0 有已提交 `FLXJCharacterDef`，场景里还没有角色。
- **固定数据调研**（`py Saved/scratch/lxj539_verify_char_data.py` → `SELECT_CHAR_DATA: PASS (...)`）：
  - 97.map `GX_LIGHT 0`、`GX_TRIGGER 0`、19 对象，`GX_MAP` 只有 `STATIC_MODEL/HEIGHT_FIELD`，无相机/出生点字段；
  - 唯一可用的站位依据是 `97.stm/97.vcl` 的圆形地板 `75_bottom_01/02/03`：glTF bounds 同心中心 `(125.7563, 0.0029, -119.8005)` m，
    UE `(clientX, -clientZ, clientY)` = `(12575.63, -11980.05)`、地面 `z=0.29`（编辑器读回 3 个 arch actor bounds 一致）；
  - 选角相机 LXJ-536 `(11800,-7400,900)→(11277,-12373,900)`、FOV 90 在舞台南侧；角色模型 actor yaw 0 朝本地 -Y（LXJ-508 创建预览
    机位在 -X 时 yaw -90 正对相机），向相机方向 D 的面向 yaw = `atan2(D.x, -D.y)` = 189.6°；相机距舞台 46.45 m，170 cm 角色约 3.4% 屏高
    （近景机位另卡）；
  - 52 个创建部件/武器源 MOD（两性 base 部件 3+3、8+8 发型、8+8 脸型、14 武器）：mesh_flag shade=0、transform=0/0x10、rigid bit 0x100 清
    → 固定渲染器 VL 路径；材质块 diffuse=ambient=0xffffff、无 SELF_ILLUMIN(0x10000000)；全局环境光 `0xff202020` → 伽马空间
    `texture × 1.0 × 32/255 = 0.12549` → **Factor 0.1255**；C++ 表引用的 51 个资产路径磁盘存在。
- **实现**（`Source/LingXuJie/LXJFrontEndModes.cpp`，只改 cpp，无类布局变化 → Live Coding）：
  - `ALXJSelectGameMode::Tick` 首次建选角面板的同一帧调用 `SpawnSelectCharacter`；无 def 记 `SELECT: stage empty (no committed character)`
    不生成；有 def 只生成所选性别/发型/脸型/武器行：base `SK_CreationBase[W]` 播 `stand_default`（`man.chx`/`woman.chx` 第 1 槽 m001/w001；
    创建界面的持械站姿是 CCharMake 专用，LXJ-515），发型/脸型 Leader Pose follower，武器复用 `PREVIEW_WEAPON_COMPONENTS`
    （row 0/2/3/4 单静态件、row 5 两静态件挂 `Bone_R`/`Bip01-R-Forearm` 等，row 1 拳为 Leader Pose follower）；身高/体格缩放
    `(Build, Height, Build)`；0.3 s 定时器按 base 包围盒落地到 z=0.29；位置 `(12575.63,-11980.05,0.29)`，yaw 朝场景中的 `ACameraActor`
    （PIE 的 SelectScene97Camera，兜底 189.6）；演员标签 `SelectChar`/`SelectCharBase`/`SelectCharHair`/`SelectCharFace`/`SelectCharWeapon`。
  - 材质：每个槽取原 `M_Char_*` 材质的 `GetUsedTextures` 贴图，建运行时 `UMaterialInstanceDynamic`（父 `/Game/Moxiang/M_LZ_97_OBJ_Baked`，
    `BaseTex`=该贴图，`Factor`=0.1255）并 `SetMaterial`；`M_LZ_97_OBJ_Baked` 置 `used_with_skeletal_mesh=True` +
    `used_with_nanite=True`（Interchange 导入的静态武器 `SM_CreationWeapon*` Nanite 默认开，缺 Nanite flag 会日志警告并用默认材质），
    `Tools/build_select_scene97.py::ensure_master_skeletal_usage` 与 `select_scene97_check.py` 同步断言。
  - 读回：`LingXuJie.SelectCharCheck` + `Tools/select_char_check.py`（`Saved/scratch/select_char_check.txt`）校验演员数、网格、LeaderPose、
    clip、缩放、位置、脚底（±1.5 cm，待机 clip 包围盒实测摆动 -0.57..+0.32 cm）、面向点积 >0.99、静态/拳武器、每槽 MID 父/BaseTex/Factor。
  - 过程：首次 Live Coding 因 unity `Module.LingXuJie.cpp` 重编暴露 `LXJLoginWidget.cpp(335)` 局部 `UImage* Back` 遮蔽 `LXJHUD.cpp(23)`
    匿名命名空间 `Back` → C4459（`Tools/live_coding_console.ps1` 截图读到编译器原文）；改名 `BackImage` 后 `Live coding succeeded`（PID 不变）。
    第一次 PIE 后日志出现 `M_LZ_97_OBJ_Baked missing usage flag Nanite!` ×1（修复前一次）→ 补 Nanite flag 后后续 PIE 0 次；旧日志行按
    allowlist 加 1 条（count 1，修复于本块）。
- **验证**：`py Saved/scratch/lxj539_verify_char_data.py` → `SELECT_CHAR_DATA: PASS (...)`；`powershell -ExecutionPolicy Bypass -File
  Tools/live_compile.ps1` → `Live coding succeeded`；`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 |
  … actors=38`；浮窗 PIE 无 def：`SELECT_PANEL: PASS failures=0`、`SELECT_CHAR: PASS no_def actors=0`；commit def（`flow.commit_character`）：
  男 剑 `选角校验 sex=0 hair=2 face=1 weapon=0 h=0.35 b=0.70` → `SELECT_CHAR: PASS actors=3 name=选角校验 sex=0 hair=2 face=1 weapon=0
  clip=stand_default feet=-0.33 yaw=189.6 scale=(1.040,0.970,1.040) materials=12/12`（spawn 日志 `char feet z=0.29 lift=+91.66`）；
  女 拳 `选角侠女 sex=1 hair=4 face=3 weapon=1 h=0.80 b=0.20` → `SELECT_CHAR: PASS actors=4 … clip=stand_default feet=0.29 yaw=189.6
  scale=(0.940,1.060,0.940) materials=7/7`；男 暗器 `选角暗器 sex=0 hair=7 face=7 weapon=5 h=0.5 b=0.5` → `SELECT_CHAR: PASS actors=3 …
  feet=-0.36 yaw=189.6 scale=(1.000,1.000,1.000) materials=12/12`；同 PIE `select_panel_check.py` PASS（slot0 同步）；
  `lxj532_pie_anim_check.py` ×2 → `SELECT_SCENE97_ANIM_PIE: PASS animated=10 … problems=0`；截图
  `Saved/Screenshots/LXJ539_select_char_pie.png`（固定机位，圆台中央可见小人）、`LXJ539_select_char_close.png`（临时近景相机：男、长袍垂带、
  右手剑、待机站姿）、`LXJ539_select_char_female_pie.png`/`LXJ539_select_char_female_close.png`（女、拳套）；`StopPIE` →
  `lxj536_restore_view.py` → `Status.ps1`：editor 38 actors、camera `11800,-7400,900 yaw -96 pitch 0`、windows none；
  `bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
- 官方机制三问：① 机制 = 创建部件库分部件装配（`ASkeletalMeshActor` + `USkinnedMeshComponent::SetLeaderPoseComponent`、武器
  `UStaticMeshComponent::AttachToComponent` 到骨骼）+ 运行时 `UMaterialInstanceDynamic`（`GetUsedTextures`/`SetTextureParameterValue`/
  `SetScalarParameterValue`）+ 固定渲染器 VL 环境因子（L117/L118）；站位/面向来自固定 97.stm 与相机约束；② 名字 =
  `ULXJFlowSubsystem::GetCharacterDef`、`SetLeaderPoseComponent`、`UMaterialInstanceDynamic::Create`、
  `UMaterialInterface::GetUsedTextures`、`ACameraActor`、`M_LZ_97_OBJ_Baked`、`SK_CreationBase[W]`/`SK_CreationBase[W]stand_default`；
  ③ 差 = 创建预览有 8+8 部件可见性切换与持械站姿（本块选角只按 def 生成一套 + 待机站姿）。
- 盲区：固定 CN 主 exe 缺失 → 选角状态是否有运行时方向光/动态光未知，角色亮度按固定渲染器默认全局环境光 0x202020（非 EFFECT、材质
  ambient=0xffffff）→ 画面很暗（近景可见轮廓/贴图）；角色精确站位/朝向/待机动作（`stand_default` 推断）/选角场景是否显示武器未由客户端行为
  证实；只做 UI 槽 0（槽 1–4 与持久化未做）；近景机位另卡；世界外观/打包未做；无原作选角截图逐像素对照。

## 40. LXJ-540：自查「预览区场景不像要复刻的客户端场景」→ L_CharSelect 改用固定 CN2025 103 客栈室内（与 L_CharMake 同图，2026-12-18 实测）

- 起因（owner 2026-12-18）：「目前我看预览区场景不像是要复刻的客户端场景呢，怎么回事」→ 自查问题，不再反问。
- 诊断（证据顺序）：
  - 旧做法：`L_CharSelect` 的 97 泰坦洞窟场景（LXJ-527..LJ539 系列，旧工具 `build_select_scene97.*`/`select_scene97_check.py`）来自**台服源码**
    `CharSelect.cpp` 的 97 引用；owner 已明确台服源码不能作依据（NEXT-SESSION §333 记忆规则：以固定 CN2025 底层数据为准）。
  - 固定 CN2025 数据里没有「97 → 选角」的代码/配置证据（主 exe 缺失；`97.map` 是静态地图数据，GX_LIGHT 0 / GX_TRIGGER 0 / 无相机与出生点）；
    固定数据中 94、96、103 等图也均无选角链接。97.vcl 亮度实测均值 ~100（暗洞窟火光），103.vcl ~208（明亮）；97 场景是暗光洞窟，与 owner 的室内描述不符。
  - owner 2026-11-29 给的 5 张原作截图记录（NEXT-SESSION §333）：④ 创建、⑤ 选角**都是室内**——木地板、长桌长凳、酒坛、柱子、灯笼、楼梯。按固定
    数据核对，这就是固定 CN2025 map 103 的 A 聚落客栈大厅（`L_CharMake` 已按 103 全 20 组 arch + 36 道具 + 103.hfl 瓦片地面建好且
    `charmake_scene_check.py` PASS）。→ 结论：选角场景与创建场景用同一张 103 客栈图 + 同机位构图；97 场景从 `L_CharSelect` 退役（Content 资产与
    `Assets/Map/scene97/*` 数据保留作历史，不删）。
- 实现：
  - `Tools/build_creation_scene.py` 加 `--select` 模式：`LEVEL=/Game/Maps/L_CharSelect`、`GAME_MODE_PATH=/Script/LingXuJie.LXJSelectGameMode`、`MAP="103"`；
    复用 103 资产建 arch/props/terrain/日光，不建 preview stand-in；`build_select_camera()` 生成 `SelectSceneCamera`（`ACameraActor`，位置
    `CAMERA_EYE (2624,-1853,156)`、朝向 `look_at(CAMERA_EYE, CAMERA_TARGET=(3160,-1850,96))`、CameraComponent `field_of_view=50`、
    `auto_activate_for_player=PLAYER0`），保存关卡 + `set_camera()` + 打印 `SELECT_SCENE_BUILD: PASS (...)`；L_CharMake 默认路径不变。
  - 新增包装 `Tools/build_select_scene.py`（uepy 无 argv → `sys.argv=[..., "--select"]` 后 exec）；新增 `Tools/select_scene_check.py`（从
    `charmake_scene_check.py` 派生：20 arch 标签 + terrain/GroundTile/4 贴图 + 4 灯 + `SelectSceneCamera` 位置/朝向/FOV/PLAYER0 + `LXJSelectGameMode` +
    36 道具摆位/姿态/动画/MIC + 禁止旧 `MX_LZ_97_*` 与 preview stand-in 标签 + actor 数 62）；删除退役工具 `Tools/build_select_scene97.py`、
    `Tools/build_select_scene97.sh`、`Tools/select_scene97_check.py`。
  - `Source/LingXuJie/LXJFrontEndModes.cpp`（只改 cpp，无类布局变化 → Live Coding，PID 26240 不变）：`SelectStageCenter()` →
    `SelectCharSpot() = (3160,-1880,0)`（客栈 `CHAR_SPOT`，地面 z=0）；`SpawnSelectCharacter` 全装配（base/hair/face/kwon/静态武器）出生在 `Spot`、
    面向 `SelectSceneCamera`（兜底 `(2624,-1853,156)`）；删除 LXJ-539 的 97 场景 VL baked MID 覆盖（`ApplySelectBakedMaterials`、
    `SELECT_BAKED_MASTER_PATH`、`SELECT_CHAR_BAKED_FACTOR` 及不再用的 include）→ 角色保留原 `M_Char_*` 受光材质（103 有项目日光 4 件套）；
    落地定时器基准 `FloorZ = Spot.Z`；`RunSelectCharCheck` 改用 `SelectCharSpot()`，材质检查从「MID 父+BaseTex+Factor」改为「每槽非空且不是退役的
    `M_LZ_97_OBJ_Baked`」，INFO 文本 `inn spot (3160,-1880,0)`；`Tools/select_char_check.py` docstring 同步；未改 `.h`、未改选角面板/部件/武器逻辑。
- **验证**（全部实测）：
  - `py -m py_compile Tools/build_creation_scene.py Tools/build_select_scene.py Tools/select_scene_check.py Tools/select_char_check.py` → OK。
  - `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`（PID 26240 不变）。
  - `bash Tools/uepy.sh Tools/build_select_scene.py` → `cleared 38 actor(s)` → `arch: 20 of 20 103 group(s) placed (20 textured)` →
    `props: 36 of 36 placed (anim=11/11 static=25/25 ... 0 problems)` → `daylight: sun + sky atmosphere + sky light + fog` →
    `select camera SelectSceneCamera at (2624, -1853, 156) yaw 0.3 pitch -6.4 fov 50 auto_activate=True` → `saved /Game/Maps/L_CharSelect (saved=True)` →
    `SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)`。
  - `bash Tools/uepy.sh Tools/select_scene_check.py` → `SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36
    lights=4 camera=SelectSceneCamera(PLAYER0) actors=62`；`charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`（L_CharMake 65 actors 未动）。
  - 浮窗 PIE 无 def：`select_panel_check.py` → `SELECT_PANEL: PASS failures=0 ... slot0=(empty)`；`select_char_check.py` → `SELECT_CHAR: PASS no_def actors=0 |
    INFO no committed character; stage empty`。
  - commit def（`Saved/scratch/select_commit_def.py` 男剑 选角校验 sex=0 hair=2 face=1 weapon=0 h=0.35 b=0.70）：`SELECT_CHAR: PASS actors=3
    name=选角校验 sex=0 hair=2 face=1 weapon=0 clip=stand_default feet=-0.45 yaw=267.1 scale=(1.040,0.970,1.040) materials=12/12 | INFO ... inn spot
    (3160,-1880,0); ... 12/12 lit material slot(s)`；`select_panel_check.py` PASS（slot0=选角校验）；日志 `SELECT: char spawn ... at
    (3160.00,-1880.00,0.00) yaw=-92.9 camera=facing ...`（归一化 267.1）、`SELECT: char feet z=0.00 lift=+107.88`。
  - commit 女拳（`lxj539_commit_female_kwon.py` 选角侠女 sex=1 hair=4 face=3 weapon=1 h=0.80 b=0.20）：`SELECT_CHAR: PASS actors=4 name=选角侠女
    sex=1 hair=4 face=3 weapon=1 clip=stand_default feet=-0.00 yaw=267.1 scale=(0.940,1.060,0.940) materials=7/7`。
  - 截图（`SlateInspectorToolset` Screenshot PIE 窗口 w103）：`Saved/Screenshots/LXJ540_select_scene_nodef.png`（103 客栈大厅 + 选角面板空槽）、
    `LXJ540_select_scene_pie.png`（同场景 + 男剑角色 + 面板 slot0=选角校验）、`LXJ540_select_scene_female.png`（女拳角色）；背景/机位与
    `LXJ533_charmake_creation.png` 一致，角色正常受日光（不再是 97 暗洞）。
  - `StopPIE` → `Saved/scratch/lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；
    `Tools/status.ps1`：level `/Game/Maps/L_CharSelect` 62 actors、camera 2624,-1853,156、windows none（编辑器窗口截图
    `Saved/scratch/lxj540_editor_view.png` 确认视口为 103 客栈）。
  - 门禁：`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；其余门禁见本块 NEXT-SESSION 节。
- 官方机制三问：① 机制 = 同一数据驱动关卡重建（`build_creation_scene.py` 复用 103 资产）+ 官方 `ACameraActor`（`auto_activate_for_player=PLAYER0`）作固定机位；
  角色装配仍是官方 `ASkeletalMeshActor` + `SetLeaderPoseComponent` + `AttachToComponent`，材质直接沿用正常受光 `M_Char_*`（不再运行时 MID 覆盖）；② 名字 =
  `unreal.CameraActor`、`CameraComponent.field_of_view`、`AutoReceiveInput.PLAYER0`、`ASkeletalMeshActor`、`SetLeaderPoseComponent`、`SelectSceneCamera`、
  `LXJSelectGameMode`；③ 差 = 旧 `L_CharSelect` 用的是从台服源码推断的 97 场景 + 自造暗光烘焙，与固定数据/owner 原作截图不符；现在与创建同图同机位、正常受光。
- 覆盖与盲区：覆盖 = 场景架构/相机/模式/灯/道具/arch/terrain 读回；角色出生点/面向/脚底/缩放/材质 PIE 读回；无 def 空舞台；面板与 L_CharMake 回归；
  截图与视口恢复；门禁。盲区 = 固定 CN2025 主 exe 缺失，选角界面是否真的使用 103 客栈及精确角色站位/朝向/相机视角仍是从 owner 原作截图 ④⑤「室内客栈」
  + 固定 103 数据推断（与创建同图同机位构图），无逐像素对照；97 资产/数据保留未删；多角色 5 槽/持久化/删除、世界外观、打包未做。

## 41. LXJ-541：选角→创建→选角往返闭环 PIE 实测（真实 Slate 按钮/输入，2026-12-18 实测）

- 目标：不直接调 Flow API，用官方 `SlateInspectorToolset`（Snapshot / Click / Type）在浮窗 PIE 里走通 `L_CharSelect`「创建角色」→
  `L_CharMake` → 输入名字/改选项 →「创建」→ `L_CharSelect` 的往返，并记录已有 def 时再进创建的初始面板状态。
- 实测流程（`Saved/scratch/lxj541_*`，日志切片 `Saved/scratch/lxj541_log_slice.txt`；未改 C++/关卡/面板）：
  1. 起始：`L_CharSelect` PIE 无 def；`Snapshot {"ref":""}` → PIE 窗口 `w104`；窗口 Snapshot 得按钮 `创建角色 [ref=b149]`（`删除角色` 禁用、槽位全禁用、`连接`/`注销` enabled）。
     `Click b149` → 日志 `SELECT: button create -> character creation`、`FLOW: travel -> /Game/Maps/L_CharMake (has character = no)`。
  2. 新 PIE 窗口（仍 `w104`）Snapshot：创建面板默认态——`textbox [ref=tb1]` 空、`侠士`/`啡色短发1`/`鹰眼1`/`剑`、`检测` 禁用、`创建 b167`/`取消 b168`；
     截图 `LXJ541_create_fresh.png`（103 客栈 + stand-in 持剑 + 创建面板）。
  3. 真实输入：`Type tb1 "往返校验"` → 快照 `textbox "往返校验"`；`Click b160`（性别 ›）→ 日志 `INPUT: 侠女`（发型/脸型标签同步为
     `双办甜甜1`/`可爱1`）；`Click b166`（武器 ›）→ 日志 `INPUT: 拳`；截图 `LXJ541_create_filled.png`。
  4. `Click b167`（创建）→ 日志 `INPUT: confirm name=往返校验 sex=1 hair=0 face=0 weapon=1 height=0.50 build=0.50` →
     `FLOW: character committed: name=往返校验 ...` → `FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)` →
     `SELECT: char spawn name=往返校验 sex=1 hair=0 face=0 weapon=1 at (3160.00,-1880.00,0.00) yaw=-92.9 camera=facing scale=(1.000,1.000,1.000) weapons=0 follower=1`
     → `SELECT: char feet z=0.00 lift=+101.78`。`select_panel_check.py` → `SELECT_PANEL: PASS failures=0 ... slot0=往返校验`；
     `select_char_check.py` → `SELECT_CHAR: PASS actors=4 name=往返校验 sex=1 hair=0 face=0 weapon=1 clip=stand_default feet=0.00 yaw=267.1
     scale=(1.000,1.000,1.000) materials=7/7`；截图 `LXJ541_select_after_create.png`（女拳角色 + 面板槽 0=往返校验）。
  5. 已有 def 再进创建：Snapshot `L_CharSelect` 窗口 → `创建角色 [ref=b170]`、槽 0 按钮 `往返校验 [b172]`；`Click b170` → 日志
     `SELECT: button create -> character creation`、`FLOW: travel -> /Game/Maps/L_CharMake (has character = yes)`。Snapshot 创建面板：
     `textbox [ref=tb3]` 空、`侠士`/`啡色短发1`/`鹰眼1`/`剑`、slider 默认 → **已有 def 时创建面板为全新默认态、不预填旧 def**（Flow 仍持 def：
     travel 日志 `has character = yes`；固定 CN2025 主 exe 缺失，无客户端预填证据，未改用语义）；截图 `LXJ541_create_with_existing_def.png`。
  6. 第二次真实输入：`Type tb3 "二次建角"`；`Click b183`（发型 ›）→ `INPUT: 晴空长发2`；`Click b187` 两次（武器 › ›）→ `INPUT: 拳`、`INPUT: 刀`；
     快照确认 `二次建角`/`侠士`/`晴空长发2`/`鹰眼1`/`刀`；`Click b188`（创建）→ `INPUT: confirm name=二次建角 sex=0 hair=1 face=0 weapon=2
     height=0.50 build=0.50` → `FLOW: character committed: name=二次建角 ...` → `FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)`
     → `SELECT: char spawn name=二次建角 sex=0 hair=1 face=0 weapon=2 at (3160,-1880,0) yaw=-92.9 camera=facing scale=(1.000,1.000,1.000) weapons=1 follower=0`
     → `SELECT: char feet z=0.00 lift=+94.51`。`select_panel_check.py` → `SELECT_PANEL: PASS failures=0 ... slot0=二次建角`；
     `select_char_check.py` → `SELECT_CHAR: PASS actors=3 name=二次建角 sex=0 hair=1 face=0 weapon=2 clip=stand_default feet=-0.72 yaw=267.1
     scale=(1.000,1.000,1.000) materials=11/11`（actors=3 证明旧的女拳 4 演员组件未残留）；截图 `LXJ541_select_second.png`（男长发持刀 + 槽 0=二次建角）。
  7. `StopPIE` → `Saved/scratch/lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；
     `charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`；`select_scene_check.py` → `SELECT_SCENE: PASS failures=0 | level=L_CharSelect
     mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62`；`Status.ps1`：level `L_CharSelect`
     62 actors、camera `2624,-1853,156`、windows none。
- 偏差：① 复用 LXJ-540 的截图参数 `lxj540_shot_args.json`（`w103`）导致首次创建面板截图返回空图并产生 1 条
  `LogSlateInspectorToolset: SlateInspectorToolset: Could not resolve ref 'w103'` → 改用当前 PIE 窗口/激活窗口 `{"ref":""}` 后截图正常；
  按 LXJ-514/525 先例在 `Assets/Map/log_allowlist.json` 增加 1 条（count 1，探针失误非项目错误）——这是卡「不改 allowlist」的显式偏差，已记录。
  ② `SlateInspector` 的 `Screenshot` 对 `w104` 在 travel 后返回空图，`{"ref":""}`（激活窗口）正常；截图统一用激活窗口。
- 门禁：`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；其余见本块 NEXT-SESSION 节。
- 官方机制三问：① 机制 = 官方 `SlateInspectorToolset`（`Snapshot`/`Click`/`Type` 直接 Slate 事件）驱动真实 UMG 按钮/文本输入 + 既有
  `ULXJFlowSubsystem`（`UGameInstanceSubsystem`）跨 `OpenLevel` 往返（`StartCharMake` → `CommitCharacter` → `TravelTo`）+ 官方
  `ASkeletalMeshActor`/`SetLeaderPoseComponent`/`AttachToComponent` 重建选角角色；② 名字 = `SlateInspectorToolset.SlateInspectorToolset.{Snapshot,Click,Type,Screenshot}`、
  `ULXJFlowSubsystem::{StartCharMake,CommitCharacter,TravelTo}`、`ULXJCreationWidget::{OnCreateClicked,TryCommit,GetDefinition}`、
  `ULXJSelectWidget::OnCreateClicked`、`LingXuJie.SelectPanelCheck`/`SelectCharCheck`；③ 差 = 无（本轮未发现代码缺陷，未改 C++/关卡/面板）。
- 覆盖与盲区：覆盖 = 真实按钮/输入的两段往返（无 def 进入创建、已有 def 再进创建 + 第二次提交）、槽 0 与选角角色按新 def 更新（女拳 4 actors/7 材质槽 → 男刀 3 actors/11 材质槽、缩放/落地/面向/受光材质）、创建面板已有 def 时默认态记录、场景/面板回归、截图、视口恢复与门禁。
  盲区 = 固定 CN2025 主 exe 缺失，客户端「已有角色再点创建」是否预填旧角色/空面板无固定证据（仅记录现状，不改语义）；取消按钮（ResetSelection）
  是否返回选角不在本卡；客户端重名检查/精确确认反馈、多角色 5 槽/删除/持久化、世界外观/打包未做；`Screenshot` 对 PIE 窗口 ref 返回空图的原因未查明
  （用激活窗口 ref 绕过，只记录现象，不称工具坏了）。

## 42. LXJ-542：创建界面「检测」按钮/名称校验固定 CN2025 证据调研 → blocked 裁决（2026-12-18 实测）

- 目标：裁决 `Button_OverlapCheck`（「检测」，现 disabled 占位）能否依据固定 CN2025 数据实现。
- **固定证据**（`py Tools/char_make_name_evidence.py`，只读）：
  - UI 脚本 `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（来自固定 `client/Image/InterfaceScript/CharMakeNewDlg.bin`）：
    `$BTN @중복체크` 块含 `#ID CMID_OverlapCheck`、`#FUNC CM_OverlapCheckBtnFunc`、`#BTNTEXT 33`；`$EDITBOX @이름에디트`
    块含 `#ID CMID_IDEDITBOX`、`#EDITSIZE 100 16`，无 `#LIMITBYTES`/`#MAXLEN`/长度上限字段。
  - `client/Image/image_msg.bin`（CMHFile 只读解码，研究区 `Tools/mhfile_codec.py`，1422 条）：33=检测；
    13=可以使用的角色名称。14=不可使用的角色名称。15=角色创建成功。16=角色创建失败。17=角色已满，不可再创建。
  - 全部 220 个固定 `InterfaceScript/*.bin`：155 解码/65 未解码（研究区 codec partial）；只有 `CharMakeNewDlg.bin` 出现
    `CM_OverlapCheckBtnFunc`/`CMID_OverlapCheck`；`#LIMITBYTES` 只出现在聊天类输入框。
  - 研究区 `Docs/capability-report.md:405`：主客户端可执行体不在安装包内（`MHClient-Connect.exe` 无网络导入，另受 Themida 保护）。
  - 工程 `Source/LingXuJie/LXJCreationWidget.cpp:889-892`：`Button_OverlapCheck` 生成后 `Overlap->SetIsEnabled(false)`，无
    `OnOverlapCheck`/`OnClicked` handler。
- **裁决（blocked，不改工程）**：固定数据能证明原作有「检测」按钮与名称可用/不可用/创建成功/失败/角色已满 5 条提示，但没有
  `CM_OverlapCheckBtnFunc` 的实现/请求协议、名字长度/字符集/保留字/重名规则，也没有本地规则表；不编造本地检测逻辑，不启用按钮。
  若将来获得主客户端可执行体/协议证据，再实现「检测」与创建结果提示（消息 13–17）。
- **证据工具**：`Tools/char_make_name_evidence.py` → `NAME_CHECK_EVIDENCE: PASS button=CMID_OverlapCheck func=CM_OverlapCheckBtnFunc
  text33=检测 msg13=可以使用的角色名称。 msg14=不可使用的角色名称。 msg15=角色创建成功。 msg16=角色创建失败。 msg17=角色已满，不可再创建。
  edit_limit=none rules=none main_exe=absent project_button=disabled verdict=blocked`（INFO `scripts=155/220 decoded
  overlap_scripts=1 edit_size=present`）。
- 官方机制三问：① 官方机制 = 只读研究区固定数据 + 工程侧保持现状（无代码改动）；② 名字 = `CMID_OverlapCheck`、
  `CM_OverlapCheckBtnFunc`、`CMID_IDEDITBOX`、`image_msg.bin` id 13/14/15/16/17/33、`Button_OverlapCheck`；③ 差 = 缺主客户端可执行体/协议，
  无法实现真实检测；只有 UI 钩子与提示文本不足以构成规则。
- 覆盖与盲区：覆盖 = 上述脚本块/消息表/全脚本扫描/可执行体依据/工程按钮禁用只读断言与可复制工具；盲区 = 65/220 InterfaceScript
  未解码，不能排除其它脚本含规则；主 exe 缺失，`CM_OverlapCheckBtnFunc` 行为、消息 13/14 是本地还是服务端返回无法区分；不宣称原作没有重名检查。

## 43. LXJ-543：创建/登录面板按钮点击音效按固定 `#BTNCLICKSOUND` 接入（官方 `FButtonStyle::SetClickedSound`，2026-12-18 实测）

- **固定资料**（`py Tools/frontend_button_sound_evidence.py` 只读核对）：`CharMakeNewDlg.decoded.txt` 启用块中 8 个选项箭头
  `CMID_SexLeft/Right`、`CMID_HairLeft/Right`、`CMID_FaceLeft/Right`、`CMID_WeaponLeft/Right` 均 `#BTNCLICKSOUND 55`；
  `CMID_CharMake`/`CMID_CharCancel`/`CMID_OverlapCheck` 无该字段（`@` 注释掉的 cloth/boot 行不计）；`IDDlg.decoded.txt` 的 `MT_OKBTN`=53、
  `MT_ENDBTN`=54；`CharSelectDlg.decoded.txt` 无 `#BTNCLICKSOUND`。SoundList.bin（研究区 4AD 解码）55=`interface\IN_Ch_up.wav`、
  53=`interface\IN_button_OK.wav`、54=`interface\IN_button_Cancel.wav`；源 WAV 存在，LXJ-455 已导入
  `/Game/Replica/Audio/Loose/interface/{in_ch_up,in_button_ok,in_button_cancel}`（SoundWave，AssetRegistry 读回）。
  工具输出：`UI_SOUND_EVIDENCE: PASS make_arrows=8x55->interface\IN_Ch_up.wav login_ok=53->interface\IN_button_OK.wav
  login_cancel=54->interface\IN_button_Cancel.wav make_other=0 select=0 assets=3/3`（INFO login_buttons=2 make_buttons=11）。
- **实现（官方 UMG 机制）**：`FButtonStyle::SetClickedSound(FSlateSound)`（`SlateTypes.h:593-594`；`FSlateSound::SetResourceObject`，
  `SlateSound.h:49-52`），`SButton` 点击时 `FSlateApplication::PlaySound(ClickedSound)`（`SButton.cpp:650`）。
  `LXJCreationWidget.cpp::CreationSetButtonClickSound` 在 `MakeArrowButton` 中给 8 个箭头（含无图集回退路径）设置
  `/Game/Replica/Audio/Loose/interface/in_ch_up.in_ch_up` 并读回日志 `CHARMAKE: click sound <Button> = <asset>`；
  `LXJLoginWidget.cpp::LoginSetButtonClickSound` 给 `Button_Login`=`in_button_ok`、`Button_Cancel`=`in_button_cancel` 并日志
  `LOGIN: click sound ...`。创建/取消/检测与选角按钮不设音效（脚本无字段，不发明）。`RunPanelCheck` 增加读回断言（创建 8 箭头 ==
  in_ch_up、Create/Cancel/Overlap 的 ClickedSlateSound 为 null；登录 Login==in_button_ok、Cancel==in_button_cancel；期望 Sound 非空）。
  只改 `.cpp`，Live Coding succeeded（PID 26240 不变）。
- **验证**：`py Tools/frontend_button_sound_evidence.py` PASS；`live_compile.ps1` succeeded；浮窗 PIE 真实 Slate：注销 → L_Login，
  日志 `LOGIN: click sound Button_Login = in_button_ok`、`Button_Cancel = in_button_cancel`（构件时从
  `GetStyle().ClickedSlateSound.GetResourceObject()` 读回）；真实点「登录」→ `LOGIN: button login -> character creation` /
  `FLOW: travel -> /Game/Maps/L_CharMake (has character = no)` → 日志 8 条 `CHARMAKE: click sound Button_Row{0..3}_{Left,Right} = in_ch_up`；
  `charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`（含新增音效断言）；真实点发型右箭头 → `INPUT: 晴空长发2`（点击路径回归）；
  截图 `LXJ543_login_pie.png`（868,441 B）、`LXJ543_charmake_pie.png`（1,209,082 B）；StopPIE → `lxj540_restore_view.py` →
  `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；Status 62 actors/windows none；
  `charmake_scene_check`/`select_scene_check` PASS；`log_scan RESULT 0`（见偏差）；门禁见 NEXT-SESSION §585。日志切片
  `Saved/scratch/lxj543_log_slice.txt`。
- **偏差/异常**：① **Live Coding 后 `LingXuJie.LoginPanelCheck` 控制台命令派发串线**——本轮同时改 `LXJCreationWidget.cpp` 与
  `LXJLoginWidget.cpp` 经多次 Live Coding 后，执行 `LingXuJie.LoginPanelCheck` 实际记录的是 `CHARMAKE_PANEL` 的结果
  （`[LingXuJie] CHARMAKE_PANEL: FAIL failures=1 | FAIL no CharMake controller/panel in the current world`），
  `login_panel_check.txt` 不生成；在 PIE L_Login 仍如此。故本会话**未取得 `LOGIN_PANEL: PASS`**；登录按钮音效由构件时
  `ClickedSlateSound.GetResourceObject()` 读回日志 + 真实点击跳转验证；`RunPanelCheck` 的登录音效断言已加入代码、待下次编辑器启动/UBT
  模块执行（不宣称 PASS）。② 调试中误跑 `help LingXuJie.LoginPanelCheck`/`help LingXuJie.CharMakePanelCheck` 触发 LogConsoleManager
  的 500 次 FindConsoleObject 失败表（371 条 distinct 警告）→ 按「探针失误非项目错误」对 371 条精确消息各加 1 条 allowlist
  （count 1，写清原因；精确匹配，不扩大成 `LogConsoleManager:` 前缀），属卡「不改 allowlist」的显式偏差。③ 串线根因推测为 Live
  Coding patch 对 unity TU 中多个同形 file-scope lambda 的符号匹配（两份文件同一 patch 重编使 `<lambda_N>` 序号漂移）→ 记录 L123
  （observed/documented）；本轮不改命令实现。
- **官方机制三问**：① 机制 = UMG 按钮样式 `FButtonStyle::ClickedSlateSound`（`FSlateSound` 关联 `USoundBase*`），Slate `SButton`
  点击时调用 `FSlateApplication::PlaySound`；固定数据来源 SoundList.bin SNDIDX → 复用 LXJ-455 已导入 SoundWave；② 名字 =
  `FButtonStyle::SetClickedSound`、`FSlateSound::SetResourceObject`、`UButton::GetStyle/SetStyle`、`USoundBase`、`LoadObject`、
  `in_ch_up`/`in_button_ok`/`in_button_cancel`、`CMID_*Left/Right`、`MT_OKBTN`/`MT_ENDBTN`；③ 差 = 此前未接 `#BTNCLICKSOUND`；按脚本逐按钮
  接线，无字段的不接。
- **覆盖与盲区**：覆盖 = 三脚本 `#BTNCLICKSOUND` 解析 + SoundList 映射 + 源/导入资产存在；两面板样式设置与读回（构造日志 +
  CharMakePanelCheck 断言）；真实 Slate 点击回归（注销→登录→创建、发型箭头）；截图/场景检查/视口恢复/门禁。盲区 = 未做听觉/音频设备
  播放测量（源码只证明 Slate 会调 PlaySound）；按下 vs 释放时机、重复点击截断、音量/循环/空间参数（SoundList 列名来自辅助引擎源码，
  固定值语义未证实）、其它界面是否也用 53/54/55 未查；`LOGIN_PANEL` C++ check 本会话因派发串线未能执行；打包音频 cook 未验证。

## 44. LXJ-544：map17/103 MOD 摆件非零角 yaw 数据侧修正（`(180−deg(angle))%360`，2026-12-18 实测）

- 背景：LXJ-534/L114 在 97 场景证实固定 Executive 行向量 `S*R*T` + MOD X 镜像 glTF + Interchange `(x,z,y)` 下
  actor yaw 应为 `(180 − deg(angle)) % 360`；旧 `+180` 只对 angle=0 正确。map17 与 103 摆件用同一导出/导入约定，本卡数据侧修正。
- 受影响（实测）：
  - **map17**：121 摆件中 2 行 `Basic_Grass_02`（line 30 θ=0.91 rad / 52.1392°、line 31 θ=0.99 rad / 56.7228°）由旧
    `232.1392°/236.7228°` 改为 **127.8608°/123.2772°**；119 行 angle=0 仍 180°。
  - **103**：36 道具中 27 行非零角改为 `(180 − research_yaw) % 360`（例：`20_horse_01` 358.7628→1.2372、`20_horse_02`
    357.6169→2.3831、`login_flower01` line20 130.7256→229.2744、`login_flower03` θ=-1.56 90.6186→269.3814）；9 行 angle=0 仍 180°。
- 改动：`Tools/replica_map_objects.py`（公式 `(PROP_MIRROR_YAW_DEG - client_yaw) % 360`、契约字段 `yaw_formula` /
  `YAW_FORMULA_ROWS`、`rotation_contract`、verify-inputs 串）；`Tools/prepare_103_props.py`（同公式、docstring、`yaw_formula` /
  `rotation_rule`）；`Tools/export_mod_gltf.py` 仅更新过时注释；新增 `Tools/verify_prop_yaw_maps.py`（纯 Python 只读固定 MOD +
  落地 plan：逐行公式/轴检查、改变行计数、零角行、样本顶点行向量↔UE actor 误差 old/new）。重生成
  `Saved/ReplicaMapObjects/17/{objects_plan.json,ledger.json,conversion.json,gltf/*}` 与
  `Saved/CharMakeProps/{plan.json,ledger.json,gltf/*}`（Saved 不入库）。
- 验证：
  - `py Tools/verify_prop_yaw_maps.py` → `PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060
    old_max_error_cm=575.910 zero_angle_rows_180=119+9 samples=792`；INFO map17 changed lines: `30 232.1392->127.8608,
    31 236.7228->123.2772`；map103 changed examples: `20_horse_01 13 178.7628->1.2372, 20_horse_02 14 177.6169->2.3831,
    login_flower01 20 -49.2744->229.2744`。
  - `py Tools/replica_map_objects.py --verify-inputs` → `ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror,
    row-vector S*R*T)`、`YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / YAW_FORMULA_ROWS: 121`、`INPUTS: PASS`（Z/contact/shadow 串不变）。
  - `--convert` → `PLAN_SHA256: 885f3a9305c217c8de057ea5ce3360ed7652ccea6b1571f86e0df9f0ee0aad94` / `CONVERT: PASS`；
    `--verify` → `RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS`。
  - `py Tools/prepare_103_props.py` → `PROPS_PLAN: WROTE plan_sha256=fb909ac2a60d32479ca65fa8b6dd9baaaad903fbb9ff14b538a43563ee323ff1 gltfs=8`；
    `--verify` → `PROPS_PLAN: PASS models=8 materials=7 placements=36`。
  - 文档同步：MAP-OBJECTS-17 §3/§8/§10、SKILL-MAP-RECON、DATA-MAP；门禁 `log_scan RESULT 0`、`preflight ready`、
    `audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest up to date`、`retro OK`（L124）。
- 官方机制三问：① 机制 = 固定 Executive 行向量 `S*R*T` + Rodrigues（`0x6500fb80`/`0x6500f630`）+ MOD X 镜像 glTF 经官方
  Interchange 导入映射 `(x,z,y)` → 解得 `(180 − deg(angle)) % 360`；② 名字 = `replica_map_objects.py::build_plan`、
  `prepare_103_props.py::build_plan`、`verify_prop_yaw_maps.py`、`rotation_contract`/`rotation_rule`/`yaw_formula`、
  `YAW_FORMULA_ROWS`；③ 差 = 旧 `+180` 只对 angle=0 正确，非零角符号错；本卡只改数据侧，UE 关卡 actor 未重摆。
- 覆盖与盲区：覆盖 = 上述两个 plan/工具/证据/门禁；盲区 = **UE 关卡未重摆**：`L_ReplicaMap17`（2 行草）、`L_CharMake`/`L_CharSelect`
  （27 行道具含 `login_flower03` 等）当前 actor 仍旧 yaw，`replica_map_objects.py` 编辑器 `verify`/`charmake_scene_check.py`/
  `select_scene_check.py` 在重摆前会与 plan 不一致（预期，未运行、不冒充）；未做新 yaw 的 PIE/视觉对照；未读固定客户端外部“应朝向”参照
  （复用 L114 同一证明 + 固定源码矩阵/导出导入约定）；其它地图未动。

## 45. LXJ-545：重摆 103 关卡 `L_CharMake`/`L_CharSelect` 应用 LXJ-544 新 yaw plan（2026-12-18 实测）

- 目标：把 LXJ-544 的 `Saved/CharMakeProps/plan.json`（36 行中 27 行非零角新 yaw）落到 `L_CharMake`（65 actors）与 `L_CharSelect`（62 actors）。
- 过程（发现并处理的工具坑，L125）：
  - 首次按卡直跑 `bash Tools/uepy.sh Tools/build_creation_scene.py` 实际跑了 `--select`（`loaded L_CharSelect`、`cleared 62`、
    `SELECT_SCENE_BUILD`）：LXJ-540 的 `Tools/build_select_scene.py` 把编辑器进程全局 `sys.argv` 设为 `[..., "--select"]` 后未还原。
    已改 `Tools/build_select_scene.py`：保存/`try/finally` 还原 argv，并在 exec 前 `importlib.reload` `sys.modules` 中已加载的
    `prepare_103_props` / `prepare_103_prop_anim`。
  - 第二次用干净 argv 重建 `L_CharMake`（`cleared 65`），但读回 `horse=-1.2372`（旧值）且 `plan.json` sha 变回旧 `1fd423b0…`：
    编辑器 `sys.modules` 缓存的 `prepare_103_props` 仍是 LXJ-544 修改前版本（旧 +180），`build_props()` 调它重写了 plan。
    `Saved/scratch/lxj545_build_charmake.py` 先 reload 数据模块、显式 `sys.argv=[PATH]` 再 exec，重建成功。
  - 注：第一次意外重建把 `L_CharSelect` 用旧 plan 重存了一遍；之后两步正确重建覆盖。本轮每次关卡保存多 1 条 `LogNavigation` 警告
    （allowlist `count` 8→11，语义=会话重建次数，非缺陷）。
- **验证**：
  - `py Tools/prepare_103_props.py --verify` → `PROPS_PLAN: PASS models=8 materials=7 placements=36`；plan sha `fb909ac2a60d3247…`。
  - `bash Tools/uepy.sh Saved/scratch/lxj545_build_charmake.py` → `cleared 65 actor(s)`、`arch: 20 of 20`、`props: 36 of 36 placed
    (anim=11/11 static=25/25 ... 0 problems)`、`saved /Game/Maps/L_CharMake (saved=True)`、`CHARMAKE_SCENE_BUILD: PASS (arch=20/20
    props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)`。
  - `bash Tools/uepy.sh Tools/charmake_scene_check.py` → `level=/Game/Maps/L_CharMake actors=65 ... props=36/36 prop_ok=36 ...
    preview=True mode=LXJCharMakeGameMode` + `CHARMAKE_SCENE: PASS failures=0`。
  - `bash Tools/uepy.sh Saved/scratch/lxj545_readback.py`（L_CharMake）→ `LXJ545_READBACK: PASS level=/Game/Maps/L_CharMake.L_CharMake
    changed=27/27 horse=1.2372 flower37=269.3814 flower01_20=229.2744 failures=0`。
  - `bash Tools/uepy.sh Tools/build_select_scene.py`（修后包装器）→ `cleared 62 actor(s)`、`select camera SelectSceneCamera at
    (2624, -1853, 156) yaw 0.3 pitch -6.4 fov 50 auto_activate=True`、`saved /Game/Maps/L_CharSelect (saved=True)`、
    `SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)`。
  - `bash Tools/uepy.sh Tools/select_scene_check.py` → `SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode
    arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62`；读回 `LXJ545_READBACK: PASS
    level=/Game/Maps/L_CharSelect.L_CharSelect changed=27/27 horse=1.2372 flower37=269.3814 flower01_20=229.2744 failures=0`。
  - 截图（SlateInspector Screenshot `{"ref":"w1"}` 编辑器窗口）：`Saved/Screenshots/LXJ545_charmake_rebuild.png`（989,980 B，
    L_CharMake 65 actors，编辑器视口创建机位视角）、`LXJ545_charselect_rebuild.png`（976,780 B，L_CharSelect 62 actors）；
    `Status.ps1`：level `/Game/Maps/L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none；`bash Tools/log_scan.sh` →
    `RESULT: 0 problem(s) worth reading`。
- 官方机制三问：① 机制 = 既有数据驱动关卡重建脚本（`build_creation_scene.py` + `--select` 包装）用官方
  `EditorActorSubsystem`/`LevelEditorSubsystem.save_current_level` 重建 actor，数据来自 `prepare_103_props.py` plan；② 名字 =
  `build_creation_scene.py`/`build_select_scene.py`/`prepare_103_props.py::build_plan`、`charmake_scene_check.py`/`select_scene_check.py`、
  `EditorActorSubsystem`、`LevelEditorSubsystem`；③ 差 = 无新绕路；额外修 `build_select_scene.py` 的 argv 泄漏 + reload 数据模块（L125）。
- 覆盖与盲区：覆盖 = 两关重建/保存、36 道具计划对照（位置/旋转/缩放/材质/anim）、27 行非零角 actor yaw 直接读回、相机/日光/预览/模式、
  编辑器截图、log_scan/门禁；盲区 = 未做 PIE/逐像素视觉对照（仅编辑器视口截图）；map17 `L_ReplicaMap17` 摆件未重摆（另卡）；
  `Content/Maps/*.umap` 不入库；未打包/cook。

## 46. LXJ-549：创建面板「取消」语义与已有 def 再进创建预填固定 CN2025 证据调研 → blocked 裁决（2026-12-18 实测）

- 目标：裁决两个创建流程细节：① 创建面板「取消」按钮（现状工程 `ULXJCreationWidget::OnCancelClicked → ResetSelection()`
  恢复默认，不返回上级/不跳转）；② 已有已提交角色 def 时再次进入创建面板是否应预填旧角色（现状工程=新面板默认空名字/默认选项，
  不预填；LXJ-541 PIE 往返实测记录）。
- **固定证据**（`py Tools/char_cancel_prefill_evidence.py`，只读）：
  - UI 脚本 `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（来自固定 `client/Image/InterfaceScript/CharMakeNewDlg.bin`）：
    `$BTN @취소 버튼` 块含 `#ID CMID_CharCancel`、`#FUNC CM_CharCancelBtnFunc`、`#BTNTEXT 224`；
    `$BTN @만들기 버튼` 块含 `#ID CMID_CharMake`、`#FUNC CM_CharMakeBtnFunc`、`#BTNTEXT 50`；
    `$EDITBOX @이름에디트`（`CMID_IDEDITBOX`）含 `#EDITSIZE 100 16`，无默认文本字段；`CMID_SexType` 值 static 无初始 `#TEXT`；
    `CMID_ManHairType` `#ACTIVE 1` / `CMID_WomanHairType` `#ACTIVE 0`；`CMID_Height`/`CMID_Width` GUAGEBAR
    `#GUAGEMINVALUE 0`/`#GUAGEMAXVALUE 100`/`#GUAGECURVALUE 50`（初始态为固定默认值，不是已提交角色数据）。
  - `client/Image/image_msg.bin`（CMHFile 只读解码，1422 条）：224=取消、50=创建、12=确定要删除该角色吗？（选角删除确认文案）；
    无任何消息同时含「取消」与「创建/角色/名字/名称」→ 无创建取消确认文案；215=放弃、220=返回 是通用按钮/导航文字，
    未与创建面板绑定。
  - 全部 220 个固定 `InterfaceScript/*.bin`：155 解码/65 未解码（研究区 codec partial）；只有 `CharMakeNewDlg.bin` 出现
    `CM_CharCancelBtnFunc`/`CMID_CharCancel` 与 `CM_CharMakeBtnFunc`/`CMID_CharMake`。
  - 研究区 `Docs/capability-report.md:405`：主客户端可执行体不在安装包内（`MHClient-Connect.exe` 无网络导入，另受 Themida 保护）。
  - 工程 `Source/LingXuJie/LXJCreationWidget.cpp`：`:1054` `Cancel->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnCancelClicked);`；
    `:679-682` `OnCancelClicked()` 函数体仅 `ResetSelection();`；`ResetSelection()`（`:417`）重置 `SelectedRow=0`、
    `Sex = Hair = Face = Weapon = 0`、`Height = Build = 0.5f`、`Name.Empty()`；整个文件无 `GetCharacterDef`/`HasCharacterDef`
    → 无已提交 def 预填入口；`ULXJFlowSubsystem`（`.h:47,50`）只存一份已提交 `FLXJCharacterDef` 供选角/世界读取。
- **裁决（blocked，不改工程）**：固定数据只给出取消钩子名/按钮文字/面板固定初始值，没有 `CM_CharCancelBtnFunc` 的实现或协议
  → 无法证明取消是关闭创建面板/返回选角/回登录/仅重置/发服务端请求，保持现状 `ResetSelection()`；没有账号/服务器/持久化证据
  → 无法证明再次进入创建是否应预填已提交角色，保持现状默认空态（LXJ-541 实测），不据无证据宣称「客户端取消=重置」或
  「客户端不预填」。若将来获得主客户端可执行体/协议证据再定。
- **证据工具**：`Tools/char_cancel_prefill_evidence.py` → `CANCEL_PREFILL_EVIDENCE: PASS
  cancel=CMID_CharCancel/CM_CharCancelBtnFunc/text224=取消 make=CMID_CharMake/CM_CharMakeBtnFunc/text50=创建
  delete_confirm12=确定要删除该角色吗？ cancel_confirm_msgs=0 editbox_default_text=0 cancel_scripts=1/155
  defaults=height50+width50+man_hair_active1 main_exe=absent project_cancel=ResetSelection project_prefill=none verdict=blocked`
  （INFO `scripts=155/220 decoded cancel_scripts=1 make_scripts=1 edit_size=present sex_default_text=0
  woman_hair_active0=yes gauge_max=100`）。
- 官方机制三问：① 官方机制 = 只读研究区固定数据 + 工程侧保持现状（无代码/资产改动）；② 名字 = `CMID_CharCancel`、
  `CM_CharCancelBtnFunc`、`CMID_CharMake`、`CM_CharMakeBtnFunc`、`CMID_IDEDITBOX`、`CMID_Height`/`CMID_Width`、`image_msg.bin`
  id 224/50/12、`OnCancelClicked`/`ResetSelection`、`ULXJFlowSubsystem::GetCharacterDef/HasCharacterDef`；③ 差 = 缺主客户端
  可执行体/账号持久化协议，仅 UI 钩子与固定默认值不足以判定流程语义。
- 覆盖与盲区：覆盖 = 脚本取消/创建按钮块字段与文字 id、编辑框/值字段无默认文本、身高/体格 GUAGECURVALUE 50、男性发型 `#ACTIVE 1`
  固定初始态、固定消息表取消确认文案（仅删除角色确认 12）、全 InterfaceScript 取消/创建钩子唯一引用、主 exe 缺失依据、
  工程取消→ResetSelection/无预填入口只读断言与可复制工具；盲区 = 65/220 InterfaceScript 未解码，主 exe 缺失使
  `CM_CharCancelBtnFunc` 真实行为未知，无账号/持久化服务证据使再进创建是否预填不可判定；未运行 UE/PIE（无代码/资产改动）。

## 47. LXJ-550：L123 全部 14 条全局调试控制台命令改命名静态函数 + CreateStatic；UBT 复编后 PIE 复核 `LOGIN_PANEL: PASS` / `CHARMAKE_PANEL: PASS`（2026-12-19 实测）

- 背景：LXJ-543（§43）Live Coding 后 `LingXuJie.LoginPanelCheck` 串到 `CharMakePanelCheck` lambda（L123），当轮未取得
  `LOGIN_PANEL: PASS`；且磁盘 DLL（12-18 15:20）早于 LXJ-543（Live Coding 只 patch 内存），新编辑器进程需要 UBT 重编才能包含登录音效断言。
- 改动（只 `.cpp`）：Source/LingXuJie 全部 14 条 `FAutoConsoleCommand*` lambda 改命名静态函数 + `CreateStatic`
  （`LXJCreationWidget.cpp` 7：`CreationRunCharMakePanelCheck`/`CharMakeRotate`/`SelectEnterKey`/`SelectEscapeKey`/`WorldAppearanceSpike`/`WorldAppearanceReset`/`WorldAppearanceSpikeBase`；
  `LXJLoginWidget.cpp` 1：`LoginRunPanelCheck`；`LXJSelectWidget.cpp` 1：`SelectRunPanelCheck`；`LXJFrontEndModes.cpp` 4：
  `FrontEndRunCharMakeHair`/`Face`/`Weapon`/`SelectCharCheck`；`LXJUpperBodySkinningDiagnostic.cpp` 1：`UpperBodyRunDumpSkinning`）；
  命令名/帮助文本/行为/报告文件路径不变，Timer 局部 lambda 不动。官方机制 = `FConsoleCommandWithWorldDelegate::CreateStatic`
  （`IConsoleManager.h:254` `DECLARE_DELEGATE_OneParam`、`:257` TwoParams；`FAutoConsoleCommandWithWorld` 收该 delegate）。
- 编译：编辑器关闭下 `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`、exit 0、DLL 11:17:19；`EditorGuard -Action restart`
  启动（pid 8800）→ `SetupLayout` → `lxj540_restore_view.py` 载入 `L_CharSelect`（62 actors、camera 2624,-1853,156）。
- PIE 复核（浮窗 `PlayMode_InEditorFloating` warmup 3，真实 Slate）：点「注销」(b58) → `SELECT: logout -> login` / `FLOW: travel -> /Game/Maps/L_Login`、
  构建日志 `LOGIN: click sound Button_Login = in_button_ok` / `Button_Cancel = in_button_cancel`（LXJ-543 代码首次在新进程生效）；
  `login_panel_check.py` → **`LOGIN_PANEL: PASS failures=0`**；点「登录」(b59) → `FLOW: travel -> /Game/Maps/L_CharMake`；
  `charmake_panel_check.py` → **`CHARMAKE_PANEL: PASS failures=0`**；两份报告 `Saved/scratch/login_panel_check.txt` /
  `charmake_panel_check.txt` 各自落盘（不再串线）。截图 `Saved/Screenshots/LXJ550_login_pie.png`（858,758 B）、
  `LXJ550_charmake_pie.png`（1,212,015 B）。StopPIE → `lxj540_restore_view.py` → `L_CharSelect` 62 actors camera 2624,-1853,156 →
  `charmake_scene_check.py` `CHARMAKE_SCENE: PASS failures=0`、`select_scene_check.py` `SELECT_SCENE: PASS failures=0 ... actors=62`；
  `log_scan.sh` `RESULT: 0`；Status windows none。
- 覆盖/盲区：覆盖 = 源码 grep（无 `FConsoleCommand*Delegate::CreateLambda`）、UBT 编译、新进程 DLL 含 LXJ-543、两条检查各写自己的报告文件 PASS；
  盲区 = 其余 12 条命令未逐条 PIE 执行（仅源码改写 + 编译通过）；无听觉验证；不宣称 Live Coding 符号匹配问题已修（仅按 L123 消除 file-scope lambda）；
  L123 升为 `reproduced`（仍 `documented`，无机器门禁）。

## 48. LXJ-551：登录图 94 场景资料表与可复算数据落盘（固定 CN2025 map 94，2026-12-19 实测）

- 固定客户端（CN2025 只读）`extracted/Map/`，11 个源文件 sha256 冻结在 `Tools/prepare_login_scene94.py`：
  - `94.map`（sha `02b6e8e3…`，1045 B，CP949 文本）：`BOX_MIN (-1052.609253,-820.451294,0.0)`、`BOX_MAX (1061.227173,1170.055664,2509.71875)`、
    `STATIC_MODEL 94.stm`、`HEIGHT_FIELD NA`（无 HFL）；`GX_OBJECT 6` 行全为 `login_mang.chr`：行 13–17 零变换（scale 1/trans 0/rot (0,1,0) 角 0/flags 0），
    行 18 摆放：scale `(0.659533,1.05413,1.0)`、trans `(-497.184357,-222.121735,2000.515503)`、rot 轴 (0,1,0) 角 1.079999、flags 1000002 (`0xf4242`)；
    `GX_LIGHT 0`、`GX_TRIGGER 0`、`GX_ZONE 0`。
  - `94.stm`（sha `030f3c1f…`，1872 B）：version 1、2 材质槽 slot0 `login_bg.tga` / slot1 `login_ch.tif`；2 个 node 候选 `Plane02`（offset 380）/`Plane01`（932），
    各 4 pos/4 uv/4 partition_a/0 partition_b/4 normal、word_152=1（research parser 标 node stream partial）。
  - `94.lm` 0 字节；`94.vcl` 32 字节全 `0xff`（只记哈希 `af961376…`）。
  - `login_bgall.mod`（sha `f32b8194…`，4724 B，version 2，4 对象）：camera_target `0xf3000000` index 3 与 camera `0xf2000000` index 2 同名 `Camera01`，
    两者原始 NODE_TM 相同：角 1.5708 rad、轴 (-1,0,0)、平移 (-8.9345, 0, 11.7283)、scale (1,1,1)，tail 4 B；2 mesh：
    `Plane02` 4v/2tri，bounds raw x[-260.6112,269.2288] y[-78.1885,420.7386] z=817.2046，uv 0..1，法线全 (0,0,-1)，面组 dwMtlIndex 1；
    `Plane01` 4v/2tri，bounds raw x[-182.6952,191.3128] y[-8.8433,346.6741] z=658.4678，uv 0..1，法线全 (0,0,-1)，面组 dwMtlIndex 0。
    材质表 2 条：「01 - Default」diffuse `login_bg.tga` opacity 空；「03 - Default」diffuse+opacity `login_ch.tif`。按工程 MOD 导出器
    「dwMtlIndex 从表尾计数」口径（index = count−1−dwMtlIndex）解析：`Plane02→login_bg.tga`（opaque，背景平面）、`Plane01→login_ch.tif`（masked，前景角色平面）。
  - `login_mang.chr`（`*MOD_FILE_NAME login_mang.MOD` / `*MOTION_NUM 1` / `login_mang.ANM`）；`login_mang.mod`（version 2，11 对象 = 10 骨
    `Bone18,20,21,22,23,24,25,26,27,28` + mesh `c`，158 顶点/208 三角/2 面组 142+66，physique 158 顶点/171 骨，1 材质
    「11 - Default」diffuse+opacity `login_mang.tif`（masked），mesh bounds raw x[-81.8505,223.2102] y[82.7119,394.4702] z[2.7661,316.581]）；
    `login_mang.anm`（version 1，帧 1..79 @30 fps，ticks_per_frame 160，key_frame_step 1，11 块：6 骨 `Bone18/20/21/23/24/25` 各 79 旋转键、
    其余 4 骨 + `c` 0 键，总旋转键 474，无位移/缩放/动画网格键）。
  - 贴图（从固定源字节解析）：`login_bg.dds` DXT1 1024×1024 mips 9（699,176 B）；`login_ch.tif` 1024×1024 RGBA8（uncompressed，alpha 零 805,664 /
    半 127,183 / 满 115,729，193 个不同值）；`login_mang.tif` 256×256 RGBA8（alpha 只有 0/255：零 4,897 / 满 60,639）。
  - 工程既有 `Assets/Moxiang/textures_png/`：`login_bg.png` 1024×1024 RGBA（color type 6）、`login_ch.png` 1024×1024 **RGB（color type 2）**、
    `login_mang.png` 256×256 **RGB（color type 2）** —— 后两张转换时丢了固定 TIFF 的 alpha（建场景卡需用 TIFF alpha 或重导 RGBA PNG）。
- 落盘（`Tools/prepare_login_scene94.py`，`--check` 逐字节复算）：`Assets/Map/scene94/94.map.decoded.txt`（CP949→UTF-8 LF）与
  `Assets/Map/scene94/94_scene_layout.json`（11 源哈希 + map/stm/sidecars/bg_mod/placement_model/textures/project_textures + `open_questions`）。
  ```bash
  py Tools/prepare_login_scene94.py
  # 实测：LOGIN_SCENE94_PREPARE: PASS (94.map 6 objects (1 placed + 5 zero-transform), 94.stm 2 materials / 2 plane nodes, login_bgall.mod 2 meshes 8v 4tri + camera/camera_target, login_mang.mod 158v 208tri 10 bones / anm 79 frames @30fps, no height_field)
  py Tools/prepare_login_scene94.py --check
  # 实测：同上 PASS 行
  ```
- 未证事项（记在 JSON `open_questions`，不宣称）：camera/camera_target NODE_TM 是否被登录场景运行时使用（94.map 无相机字段）；5 行零变换
  `login_mang` 的运行时含义；材质反转口径在本图未实测渲染；`rotation_4`/scale 轴向换算沿用 map17/103 约定未在 94 复测；无灯/无地面数据；
  `login_bg.tga` 名对应提取物 `login_bg.dds`（固定客户端 .tga 先找 DDS，LXJ-482/483 先例）。
- 工程现状（只读查询，随后已恢复 `L_CharSelect`）：`L_Login` 关卡当前只有 `build_frontend_maps.py` 的 4 个 actor
  （DirectionalLight Sun (0,0,1200)、SkyLight SkyLight (0,0,400)、SkyAtmosphere、ExponentialHeightFog）+ `LXJLoginGameMode`，背景是裸占位；
  相机 `(-600,0,250) yaw 0 pitch -6`（`set_scene_views.py` 的 L_Login 机位）。
- 下一步（另卡）：登录场景 94 搭建——保留 TIFF alpha 导入 3 贴图（或重导 RGBA PNG）、建 2 平面（login_bg opaque / login_ch masked）与
  `login_mang`（10 骨 + 79 帧动画）、按 94.map 放摆放的 1 个 `login_mang`（5 行零变换行如何处理由建场景卡按证据决定）、机位/光照（94.map 无灯，
  相机原始值见 `bg_mod.cameras`）、`L_Login` 场景检查 + PIE 截图。

## 49. LXJ-552：登录场景 94 搭建（`L_Login` = 2 贴图平面 + `login_mang` 动画披风 + `LoginSceneCamera`，2026-12-19 实测）

- **数据/资源准备**（新增 `Tools/prepare_login_scene94_assets.py`，纯 Python，`--check` 逐字节复算 → `Saved/LoginScene94/`）：
  - `textures/login_bg.png`（固定 `login_bg.dds` DXT1 mip0 纯 Python 解码 RGBA 1024²，alpha 全 255）、`textures/login_ch.png`
    （固定 `login_ch.tif` RGBA8→PNG，1024²，**alpha 保留**：零 805664 / 半 127183 / 满 115729）、`textures/login_mang.png`
    （固定 `login_mang.tif` RGBA8→PNG，256²，**alpha 保留**：零 4897 / 满 60639）；
  - `login_bg.obj` / `login_ch.obj`（各 4v/4vt/2f，取自 `login_bgall.mod` Plane02/Plane01 原始值：OBJ `v=(x, z, y)` → UE `(x,-z,y)`；
    面索引反转；**vt 写原始 v**——见下方 V 翻转实测）；
  - `gltf/login_mang.gltf`（`login_mang.mod`+`.anm`：10 骨 + mesh `c` 158v/208tri 2 面组 + 79 帧@30fps 6 轨旋转动画，时长 2.6s
    （首键 tick 320 → 0s，末键 12800 → 2.6s），沿用 103 动画道具约定 gltf=(-clientX/100, H/100, Z/100)、UV 1-v、rotation
    `q=(-qx,qy,qz,qw)`；`skin_bind_err 7.2e-8`、`frame0_err 0.0235`、材质 `login_mang.tif`）；
  - `plan.json`（资产名/哈希/摆放/相机/开问题）。命令：`py Tools/prepare_login_scene94_assets.py [--check]` →
    `LOGIN_SCENE94_ASSETS: PASS (textures 3 (1024x1024x2 + 256x256 RGBA), planes 2 (4v/2tri each), login_mang 158v 208tri 10 bones 6 channels 2.6s, camera eye [-8.9345, -11.7283, 0.0] fov 56.62 max|ndc|=0.9950)`。
- **UE 构建**（新增 `Tools/build_login_scene94.py` + `Tools/build_login_scene94.sh`，官方 pythonscript commandlet、GUI 编辑器关闭；
  资产 3 贴图 + 3 主材质 + 3 MIC + 2 静态网格 + skeletal/skeleton/physics/anim >12 → commandlet；经
  `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: build login scene 94 assets ..."` 合法关闭后跑）：
  - 重建 `L_Login`：`empty_level()` 清掉旧 `build_frontend_maps.py` 的 4 个占位日光 actor，GameMode=`LXJLoginGameMode`；
  - 贴图 `/Game/Moxiang/T_LZ_94_{BG,CH,MANG}`（sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD）；主材质 `M_LZ_94_Unlit`（OPAQUE，unlit，
    Emissive=BaseTex，two_sided）、`M_LZ_94_Unlit_Masked`（BLEND_MASKED，OpacityMask=BaseTex.A）、`M_LZ_94_Unlit_Front`
    （BLEND_TRANSLUCENT + `disable_depth_test=True`，Opacity=BaseTex.A；依据 94.map 行 18 flags 1000002 的 `0x2 (EFFECT)` 线索
    与 `Saved/scratch/research/GXObject.cpp` 的 `EnableAsEffect` 自发光/ZOrder 9 提示，仅作行为推断记盲区）；MIC `M_LZ_94_BG`/`CH`/`MANG`；
  - `SM_LZ_94_BG`/`SM_LZ_94_CH`（`bm.import_obj`，槽 0 绑对应 MIC）；Interchange 导入 `login_mang` →
    `/Game/Moxiang/Skeletal/LoginScene94/login_mang/login_mang/SkeletalMeshes/SK_LZ_94_LOGIN_MANG`（+ Skeleton/PhysicsAsset）与
    `SK_LZ_94_LOGIN_MANG_Anim`（length 2.6000s），材质槽绑 `M_LZ_94_MANG`；
  - 4 actor：`MX_LZ_94_BG`（原点恒等）、`MX_LZ_94_CH`（原点恒等）、`MX_LZ_94_MANG`（SkeletalMeshActor：loc `(-497.1844,-2000.5155,-222.1217)`、
    yaw `118.1206`（=(180−deg(1.079999))）、scale `(0.6595,1.0,1.0541)`、cast_shadow=false、单节点循环 AnimationData；只摆 94.map
    行 18 那 1 个，5 行零变换行不摆）、`LoginSceneCamera`（CameraActor：eye `(-8.9345,-11.7283,0.0)` ← `login_bgall.mod` Camera01
    NODE_TM 平移 (client (-8.9345,0,11.7283) → UE (x,-z,y))；target = Plane02 中心 `(4.3088,-817.2046,171.275)`；yaw -89.0581 /
    pitch 12.0029；FOV 56.62 = 让背景平面 4 角落入 1286×760 16:9 针孔视框的最小水平 FOV（|ndc|max 0.995，含 0.5% 余量）；PLAYER0 自动激活）。
  - Commandlet 实测：`LOGIN_SCENE94_BUILD: PASS (planes=2/2 mang=1/1 camera=1 saved=True mode=True textures=3/3 masters=3/3 mics=3/3 problems=0)`。
- **V 翻转实测（过程中修正）**：初版平面 OBJ 沿用 103 arch 的 `vt=(u, 1-v)` 规则，PIE 截图里 `login_ch` 雕像倒挂、背景行亮度与固定贴图
  翻转相关 0.859 vs 正常 0.496（UE 的 OBJ 导入器把 vt 的 V 再翻一次；103 arch 的数据 V 本身是自上而下，而 MOD 平面 UV 是自下而上）。
  改为写原始 v（`vt=(u,v)`）后重建：雕像正立站在浮空岩上、金色浮空岛在上/云海太阳在下，与固定贴图方向一致（`glTF` 路径仍用 1-v，因为
  UE 的 glTF 导入不翻 V）。`login_scene_check.py` 无改动。
- **读回检查**（新增 `Tools/login_scene_check.py`）：`bash Tools/uepy.sh Tools/login_scene_check.py` →
  `LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode planes=2/2 mang=1/1 camera=LoginSceneCamera(PLAYER0) actors=4`；
  `INFO textures=3/3 masters=3/3 mics=3/3 projection_max_abs_ndc=0.9951 mang_anim=2.600s`（读回 actor/网格 bounds/材质槽/MIC 父级与
  BaseTex/主材质 unlit/blend/two_sided/disable_depth_test/贴图尺寸与 sRGB/动画/相机/无旧日光残留）。
- **PIE 复核**：编辑器载入 `L_Login` → 浮窗 PIE（`PlayMode_InEditorFloating` warmup 3，PIE 窗 w9）→ `bash Tools/uepy.sh
  Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；SlateInspector Snapshot：`text 连接`、`textbox` ×4、`button 登录`、`button 取消 [disabled]`；
  Screenshot `Saved/Screenshots/LXJ552_login_scene_pie.png`（586,469 B，1286×760：黑底上的固定登录画——金色浮空岛在上、云海+太阳在下、
  披甲雕像正立站在左下浮空岩上、蓝金披风在左下置顶绘制、连接面板居中叠加）；`StopPIE` → `Saved/scratch/lxj540_restore_view.py` →
  `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；`Status.ps1` editor pid 4808、`/Game/Maps/L_CharSelect`
  62 actors、camera 2624,-1853,156、windows none；`log_scan.sh` → `RESULT: 0`。
- 覆盖/盲区：覆盖 = 资产准备 `--check`、commandlet 构建、`LOGIN_SCENE` 读回（含背景入画投影）、PIE 面板 + 场景截图、视口恢复、门禁；
  盲区 = 客户端登录相机 FOV/朝向未在固定数据中（eye 取 `login_bgall.mod` 原始平移，target/FOV 为几何推断）；5 行零变换 `login_mang`
  未摆（含义未证）；`M_LZ_94_Unlit_Front` 的 `disable_depth_test` 置顶来自 flags 0x2 线索而非固定数据直接证明；无灯（94.map GX_LIGHT 0，
  3 平面/披风均未受光，旧占位日光已清）；16:9 PIE 视口里画面左右与上下有黑底边（原作 1024×768 4:3 的构图未逐像素对照）；
  未做打包/cook。

## 50. LXJ-554：owner 登录前 8 张截图对照 → L_Login 改按固定 103 室外重建（2026-12-26 实测）

- **起因（owner 2026-12-26）**：owner 贴了 8 张「登录前」原作截图（服务器列表 / 连接 / 启动器 / 二级密码 / 选角×2 / 创建×2；
  原附件的 sha256 = `14c8feeb…` / `8b2f12c2…` / `3b40f338…` / `a3b0420f…` / `fe2b8dfb…` / `14b6aea3…` / `0ec0dd72…` / `f566d44e…`）。
  已 LFS 入库 `Docs/reference/login_flow/01..08_*.png`，逐张 sha256/bytes/观察文案落 `Assets/UI/login_flow/screenshots.json`。
- **对照结论**：01/02/04 三张带登录 UI 的背景都是**固定 103 的天安楼室外**（樱花、酒旗、木车、两匹马、天安楼匾），不是 LXJ-552 用
  94 图搭的金色浮岛。LXJ-552 的 94 依据是台服源码 `MainTitle.cpp` 的 `InitMap(94)`；LXJ-540 已定「owner 截图优先、台服源码不作依据」，
  所以本卡按 103 室外重建 `L_Login`；94 的资产/数据/工具全部留档（`Assets/Map/scene94/*`、`Saved/LoginScene94/*`、
  `prepare_login_scene94*.py`、`build_login_scene94.*`）。
- **实现**：
  - `Tools/build_creation_scene.py` 加 `--login`：`LEVEL=/Game/Maps/L_Login`、`GAME_MODE_PATH=/Script/LingXuJie.LXJLoginGameMode`，
    复用 103 的 20 arch + 36 login 道具 + `M_LZ_103_GroundTile` 地形 + 4 件日光；不建 preview stand-in；`build_daylight(sun_yaw)`
    在 login 模式传 `LOGIN_SUN_YAW=-55`（pitch -42 / 强度 / 颜色不变；yaw 35 时门楼背光，LXJ-504 盲区）；
    `build_login_camera()` → `LoginSceneCamera`（CameraActor，eye `(18971,-2070,410)`、yaw -90、pitch 8.4、FOV 70、PLAYER0 自动激活）。
  - 机位来自 owner 截图的像素对位（1440×900：屋顶 ~y96、门槛/地面 ~y758、门宽 ~280 px、酒旗左 / 马右）→ 用
    `Saved/scratch/lxj554_try_cam.py` 的 `CaptureViewport(captureTransform)` 候选（a_p8 → b_p10 → d_back2070）迭代；候选用
    90° 视口截图中心裁切模拟 70° 后对比，再把数值写进 CameraActor。
  - 新增 `Tools/build_login_scene.py` 包装（同 `build_select_scene.py`：argv 恢复 + 重载 prop plan 模块）。
  - `Tools/login_scene_check.py` 改为 103 口径（从 `select_scene_check.py` 派生）：level L_Login / mode LXJLoginGameMode / 62 actor /
    20 arch / 36 道具姿态动画 / 地面材质 4 贴图 / 4 灯 / `LoginSceneCamera` eye→target 的 yaw·pitch / FOV 70 / PLAYER0 /
    禁 `MX_LZ_94_*` 与 preview 残留；`LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36
    lights=4 camera=LoginSceneCamera(PLAYER0) actors=62` + `INFO anim=11/11 static=25/25 prop_ok=36 mesh_ok=1/1 skel_mesh_ok=7/7`。
- **验证**：
  - `bash Tools/uepy.sh Tools/build_login_scene.py` → `cleared 4 actor(s)` → `arch: 20 of 20 …` → `props: 36 of 36 placed (anim=11/11
    static=25/25 …)` → `daylight: sun (yaw -55.0 pitch -42) …` → `login camera LoginSceneCamera at (18971, -2070, 410) yaw -90.0 pitch 8.4
    fov 70 auto_activate=True` → `saved /Game/Maps/L_Login (saved=True)` → `LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11
    static=25/25 terrain=True camera=1 saved=True problems=0)`。
  - 浮窗 PIE（StartPIE `PlayMode_InEditorFloating` warmup 3）→ `bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0
    | INFO dialog 197x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码; editboxes id(visible)/pwd(secret); buttons login enabled,
    cancel disabled |` → SlateInspector Snapshot PIE 窗 `w5` → Screenshot → `Saved/Screenshots/LXJ554_login_pie.png`（1,835,476 B，1286×760：
    天安楼门楼居中正对、樱花树、酒旗 / 木车左、马右、暖光正面；连接面板居中叠在门上，与 owner 01 构图一致）。
  - `StopPIE` → `Saved/scratch/lxj540_restore_view.py` → L_CharSelect 62 actors camera 2624,-1853,156；`Tools/select_scene_check.py` PASS
    （62 actor）；`Tools/charmake_scene_check.py` PASS（65 actor）；`Tools/Status.ps1` windows none；`bash Tools/log_scan.sh` RESULT 0。
- **覆盖/盲区**：覆盖 = 8 张 owner 截图哈希落盘 + 逐张观察文案；L_Login 103 室外 62 actor 读回（arch / 道具 / 动画 / 地面 / 灯 / 相机 /
  GameMode）；PIE 面板 PASS + 场景截图；两个邻场景检查回归；视口恢复；门禁。盲区 = 机位 / FOV / 日光 yaw 是截图构图测量 + 候选试拍
  （`103.map` 无相机字段），未逐像素对齐；owner 截图上的 UI 本卡未做（**登录条 / 16+ CADPA 徽标未加**；连接面板仍是 `IDDlg.bin` 的旧版：
  无「保存账号」勾选、无「游戏官网 / 账号注册」、取消禁用；**服务器列表、二级密码、启动器均未做**；`ServerListDlg.bin` /
  `NumberPad.bin` / `IDDlg_N.bin` / `CodeDlg.bin` 的固定脚本是 `unknown_aes_key_version_15042016` blocked，只能截图观察）；
  天安楼正面亮光 yaw -55 是取自截图观感的推断；94 的旧相机 / 5 行零变换讨论保留在 §48 / §49；未做打包 / cook。
- **下一步候选**：① 登录条 + 16+ 徽标（复用 T_LoginBarTop/Bottom；16+ 需找固定图源）；② 新连接面板控件（保存账号 / 官网 / 注册，
  `IDDlg_N.bin` blocked，只能截图量）；③ 服务器列表对话框（`ServerListDlg.bin` blocked；截图 01 可见 4 项 + 连接 / 退出）；
  ④ 二级密码键盘（`NumberPad.bin` blocked）；⑤ 启动器（`skin.txt` 8 控件 + htmlview，独立程序，未做）。

## 51. LXJ-555：登录前 UI 补齐——登录条 + 16+ 徽标 + 连接面板 `IDDlg_N3`（2026-12-26 实测）

- **触发**：owner 同意按建议补 登录条 + 16+ 徽标 + 连接面板新控件，并授权官方《新墨香》安装（`C:\MoyoI\新墨香`）作参照（凭据未写盘）。
- **新版官方参照（owner 授权；不是 CN2025 固定载荷）**：
  - live `Image/InterfaceScript/IDDlg_N3.bin`（sha `9f399962…`、decoded 2438 B 可解）→ `Assets/UI/login_ui/IDDlg_N3.decoded.txt` +
    `login_ui_layout.json`：196×150 `MT_LOGINDLG`（`#POINT 412 279 196 150`、SCREENBASE/WINDOWBASE 5、OFFSET 0 −30、plate 702,0–898,150、
    caption 0,0,196,20）；标签 23 账号 @ (20,32,30,18)、24 密码 @ (20,60,30,18)；editbox 58,31,120,21 / 58,59,120,21；
    登录/取消 37,114 / 107,114 56×19（原图集 rect，53/54 音效仍有效）；**上置按钮** `MT_BTN_SITE` (25,−30,70,21) / `MT_BTN_REGIST`
    (102,−30,70,21)，normal/over (700,692)-(770,713)、press (700,734)-(770,755)，text 1198 游戏官网 / 1199 账号注册（CN2025 image_msg 已有）；
    **checkbox** `MT_CB_IDSAVE` (24,86,16,16)，`#CHECKIMAGE` page 201 (751,18)-(769,36) 选中 / `#CHECKBOXIMAGE` page 201 (751,0)-(769,18) 未选 /
    `#SETCHECK 0`；文本 1698 保存账号（CN2025 image_msg 无、live 2026 有）；上置按钮文字 225,225,225；#FUNC MT_BtnCNFunc / MT_CheckBoxIDSaveFunc。
  - `image_path` 第 201 行 = `./image/2D/6.tif` → 固定 CN2025 `Image/2D/6.tif`（sha `47d0bd0f…`）decode → 裁 18×36 条（上未选 / 下选中）
    `T_LoginCheckbox.png`。
  - owner 02 截图实测（1439×921，24 px 窗口标题条）：dialog 196×150 @ (622,370)-(818,519)；checkbox (647..663, 457..473)=16×16 →
    dialog (24,86)；上置按钮 (647..716, 340..360) / (724..793, 340..360) → (25,−30) / (102,−30) 70×21。**与 IDDlg_N3 逐项一致**
    （旧 IDDlg 标签 y42/74 对不上截图）。
  - 16+ CADPA 徽标：owner 01 截图 (1319,47)-(1413,166) 裁 94×119 RGBA（圆角 r8 几何 alpha）→ `T_AgeBadge.png`；内容坐标 top 23 /
    right margin 28 → 锚右上 (−28,23)、94×119。无固定原图 / alpha，来源为 owner 截图裁剪（盲区）。
- **实现**：
  - `Tools/prepare_login_ui_n3.py`（`--check` 复算）→ 上述四文件 → `LOGIN_UI_N3_PREPARE: PASS (IDDlg_N3 196x150 … T_AgeBadge 94x119)`。
  - `Tools/build_login_ui.py`（编辑器 AssetImportTask + TextureFactory，同 `build_helper_ui.py`）：导入 `/Game/UI/Login/T_LoginCheckbox`（18×36）、
    `/Game/UI/Login/T_AgeBadge`（94×119），TEXTUREGROUP_UI / TMGS_NO_MIPMAPS / TC_EDITOR_ICON / sRGB → `LOGIN_UI_TEXTURES: PASS (2/2 …)`。
  - `Source/LingXuJie/LXJLoginWidget.{h,cpp}`（UCLASS 布局变 → `editor_restart.py --action close` + `build_all.sh --skip-level` `Result: Succeeded`
    + `EditorGuard -Action restart` + `SetupLayout`）：196×150；标签 y32/60；editbox y31/59；新增 `LoginBarTop`/`LoginBarBottom`
    （T_LoginBarTop/Bottom，同 LXJ-506 拉伸锚）；`LoginAgeBadge`（右上锚、alignment (1,0)、(−28,23)、94×119）；`Button_Site`/`Button_Register`
    （游戏官网 / 账号注册，新 atlas rect，`OnSiteClicked`/`OnRegisterClicked` 只 log，不开浏览器）；`LoginSaveAccount`（UCheckBox，style 用
    T_LoginCheckbox 未选/选中两区，16×16，默认未选）+ `LoginSaveAccountText` 保存账号（43,84）；`OnSaveAccountChanged` 只写日志（不持久化）。
    `RunPanelCheck` 改 196 几何 + 新断言（顶按钮 / 保存账号 / 复选框贴图 / 登录条锚 / 徽标锚与位置）→ 新 INFO 行。
- **验证**：`login_panel_check.py` → `LOGIN_PANEL: PASS failures=0 | INFO dialog 196x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码
  @y32/60; editboxes id(visible)/pwd(secret) @y31/59; buttons login enabled, cancel disabled; top buttons 游戏官网/账号注册; 保存账号 checkbox
  unchecked (16x16 @24,86); LoginBarTop/Bottom; LoginAgeBadge 94x119 @top-right (-28,23) |`。PIE 真实 Slate：Snapshot `checkbox [unchecked]` →
  Click → `checkbox [focused, checked]` → 日志 `LOGIN: save account checkbox = 1 (widget state only, not persisted)`；Click site →
  `LOGIN: button site clicked (official URL not resolved; no browser)`；再点回 unchecked（恢复默认）。截图 `LXJ555_login_pie.png`
  （unchecked，1,654,413 B）/ `LXJ555_login_checked.png`（checked）。`LOGIN_SCENE` PASS（L_Login 103 仍 62 actor）；`SELECT_SCENE` PASS；
  `log_scan RESULT 0`；恢复 `L_CharSelect` 62 actors camera 2624,-1853,156 / windows none。
- **盲区**：IDDlg_N3 是新版官方 live 参照（非 CN2025 固定）；1698 只在 live 2026 message；16+ 徽标来自 owner 截图裁片；新按钮 MT_BtnCNFunc
  的 URL 未解、保存账号 MT_CheckBoxIDSaveFunc 的持久化未解（只切状态 / 日志）；Cancel 仍 disabled；服务器列表 / 二级密码 / 启动器不在本卡；
  未逐像素对整屏。

## 52. LXJ-556：服务器列表对话框（owner 截图 01 测量，L_Login 的初始界面）（2026-12-26 实测）

- 起因：owner「按建议继续」→ 做**服务器列表**。`ServerListDlg.bin` 仍 blocked（CN2025 与 live 2026 同 sha `44707b1e…`、
  `unknown_aes_key_version_15042016`）。
- **数据** `Assets/UI/login_ui/server_list_layout.json` —— owner 01 截图（1441×921，窗口标题条 24）像素测量：对话框 **251×388**
  @ image (596,229)-(846,616)、中心锚 (0.5,0.5) alignment (0.5,0.5) **offset (0,−27)**；标题「服务器列表」(14,3) font 15；
  header 200×20 @ (30,30) 采样色 (14,23,33)，文字「服务器名称」；4 行 top **82/107/132/157**（25 px 间距）编号 x24 26×22、
  名字 x98 148×22，样本 `1 剑啸苍穹(新服)` 黄 / `2 群雄逐鹿` / `3 金戈铁马` / `4 卧虎藏龙`；按钮 `连接` (41,349,74,19) 文字黄
  (1,.93,.52) / `退出` (139,349,74,19) 白。服务器名是 owner 截图样本（没有服务器列表服务 / 网络）。
- **实现**：`ULXJLoginWidget` 新增 `BuildServerList(Root)`（层 `ServerListSize` 251×388 中心 (0,−27)；`T_CharMakeAtlas` 旧 196×150 对话框
  plate 分两截拉伸：title strip (702,0)-(898,20)→251×29、body (702,20)-(898,150)→251×359 —— 服务器列表原底图 blocked，这是同风格近似；
  表头深色 `UBorder`；4 行 text + 透明 `UButton` `ServerRow0..3Button` → `OnServerRow0..3Clicked` → `SelectServer(i)` 改选中行黄色 +
  日志 `LOGIN: server row N selected`；`Button_ServerConnect`(连接) → `OnServerConnectClicked` 隐藏服务器列表、显示 `LoginDialogSize` +
  日志 `LOGIN: server connect -> login dialog`；`Button_ServerExit`(退出) → 只日志；`Box->SetVisibility(Collapsed)` 初始；
  `SelectedServerIndex` 默认 0）。`RunPanelCheck` 扩成状态感知：服务器列表 251×388 / 中心锚 / 4 行文本·位置 / 行按钮绑定 /
  选中色（任一 0..3 选中黄，其余白）/ 连接·退出按钮·绑定·位置 / server-list 与 login dialog 可见性互补；INFO 前加 `state server-list|connect-dialog`。
  改完 UCLASS 布局变 → `editor_restart.py --action close` → UBT `Result: Succeeded`（12:28:32）→ `EditorGuard -Action restart`（pid 3664）→
  `SetupLayout`；`RunPanelCheck` 的状态修正（不再固定要求 row0）走 **Live Coding** `Live coding succeeded`（12:30:21，PID 不变）后复测。
- **验证**：`login_panel_check` 初始 → `LOGIN_PANEL: PASS failures=0 | INFO state server-list; … server list 251x388 centre (0,-27): title 服务器列表;
  header 服务器名称; rows 1 剑啸苍穹(新服) [yellow] / 2 群雄逐鹿 / 3 金戈铁马 / 4 卧虎藏龙; buttons 连接 41,349 74x19 / 退出 139,349 74x19 |`。
  PIE 浮窗 Snapshot（w4/w6）：text 服务器列表 / 服务器名称 / 1..4 / 4 个名字；button 连接 / 退出（还有 4 个 210×26 行按钮 b50-b53 / b63-b66）。
  `LXJ556_server_list_pie.png` 初始截图（1,628,082 B，1286×760）。真实 Slate Click 行 2 → 日志 `LOGIN: server row 2 selected` →
  `LXJ556_server_list_row2_pie.png`（第 2 行变黄）。Click 连接 → 日志 `LOGIN: server connect -> login dialog` → snapshot 出现连接面板
  （连接 / 账号 / 密码 / 登录 / 取消 / 游戏官网 / 账号注册 / 保存账号 checkbox）→ 再 `login_panel_check` → `LOGIN_PANEL: PASS failures=0 |
  INFO state connect-dialog …` → `LXJ556_after_connect_pie.png`。`StopPIE` → `lxj540_restore_view.py` → L_CharSelect 62 actors camera
  2624,-1853,156；`SELECT_SCENE: PASS failures=0`；`log_scan RESULT 0`；Status editor pid 3664 / L_CharSelect 62 / camera / windows none。
- **盲区**：`ServerListDlg.bin` blocked；几何 / 文案全部 owner 01 截图测量；服务器名 / 行数是截图样本，无网络 / 无服务器列表服务；
  底图是旧 plate 拉伸的近似、不是原服务器列表底图；表头颜色为采样近似；点连接只切 UI 状态（不连服务器 / 不登录）；退出只日志；
  未做二级密码 / 启动器；未逐像素整屏；未打包 / cook。
- **下一步候选**：二级密码（owner 04，`NumberPad.bin` blocked）→ 启动器（owner 03）或 `mp3_playback` / `audio_event_mapping`。

## 53. LXJ-557：二级密码（owner 04 测量，乱序数字键盘 + 提示 + 确认流程）（2026-12-26 实测）

- 数据：`Assets/UI/login_ui/second_password_layout.json` —— owner 04 截图测量：对话框 **195×210**（image 621,340–815,549）、
  中心锚 (0.5,0.5) alignment (0.5,0.5) offset **(1,−26)**；标题「二级密码」@ (15,2) font 16；`X` @ (170,1,22,22)；
  输入框 atlas editbox 背景 @ (37,33,124,23)；**乱序键盘** rows `4 2 3 / 5 8 1 / 9 7 6`：列 x 30/80/130、行 y 64/89/114、
  键 38×20；`0` 宽键 (30,139,88,20)；`删除` (130,139,38,20)；`确认` (100,172,68,22，黄字)；提示：黄字「请输入二级密码。」
  (-102.5,222,400,24,font 15)、绿字「二级密码仅用于游戏内，」(1266) y249、「官方不会以任何形式要求玩家在“任何网页”中输入二级密码！」
  (1267) y276。`NumberPad.bin` 仍 blocked（`2c7f0323…`，CN2025/live 2026 同 sha）；1020/1266/1267 来自固定 CN2025 image_msg；
  「请输入二级密码。」不在 message 表（只截图）。
- 实现（**只改 `Source/LingXuJie/LXJLoginWidget.cpp`：不新增 UPROPERTY/UFUNCTION/成员 → 无 UCLASS 布局变 → 只 Live Coding，
  不关编辑器**：滚动小时窗内已有 3 次合法 UBT 重启）：
  - `BuildSecondPasswordLayer(Tree, Root, Atlas)`（匿名命名空间自由函数，由 BuildTree 末调用）：`SecondPasswordSize` 195×210
    中心 (1,−26)、初始 Collapsed；标题条/正文用 `T_CharMakeAtlas` 旧 196×150 plate 两截（(702,0)-(898,20)→195×20，
    (702,20)-(898,150)→195×190）；`SecondPasswordBoxBack` 用 editbox atlas rect；`SecondPasswordDisplay` 掩码 `*`（居中）；
    `SecondPasswordKeyClose` 透明命中 + `SecondPasswordCloseText` X；数字键=`UImage`（atlas 登录按钮 56×19 拉伸，**Visible 命中**）+
    `SecondPasswordDigit<N>Text`；`SecondPasswordKey0` 88×20、`SecondPasswordKeyDelete` + `SecondPasswordDeleteText` 删除、
    `SecondPasswordKeyConfirm` + `SecondPasswordConfirmText` 确认；`SecondPasswordPromptText`/`SecondPasswordWarning1Text`/
    `SecondPasswordWarning2Text`。
  - 输入：`static FString SecondPasswordCode()`（cpp 级，单实例）+ `NativeOnMouseButtonDown` 里先判
    `IsSecondPasswordOpen(this)`，对 10 个数字/删除/确认/关闭用 `LXJDialogDrag::IsUnderHandle(this, 命中名, InMouseEvent)`
    分派（**不用 UButton.OnClicked**：UButton 会吞掉按下，而新 UFUNCTION 需要 UCLASS 布局重编 → 避免重启）。显示刷新
    `FString::ChrN(Code.Len(), '*')`；`NativeConstruct` 清码。
  - 流程：`OnLoginClicked`（连接面板 登录）→ 日志 `LOGIN: button login -> second password`；清码、隐藏 `LoginDialogSize`、
    显示 `SecondPasswordSize`。数字 append（len<16），日志 `LOGIN: second password digit appended (len=N)`（**不记码**）；
    `删除` → `second password delete (len=N)`；空 `确认` → `LOGIN: second password confirm blocked (empty)`（不切场景）；
    非空 `确认` → `LOGIN: second password confirm -> character creation (len=N)` + `ULXJFlowSubsystem::StartCharMake()`（登录
    按钮原路线）；`X` → `LOGIN: second password close -> login dialog` + 隐藏二级密码、恢复 `LoginDialogSize`、清码。
  - `RunPanelCheck`：三层（服务器列表 / 连接面板 / 二级密码）恰好一个可见（state 加 `second-password`）；二级密码 195×210 /
    中心 (1,−26) / 标题 / 三段提示文案 / 输入框背景 / 10 数字 + 0 + 删除 + 确认 + X 的文本与命中 widget（Visibility Visible）/
    键盘位置（4 2 3 / 5 8 1 / 9 7 6 按 layout）/ 掩码显示长度 == Code.Len()。
- **验证**（均实测）：`Tools/live_compile.ps1` → `Live coding succeeded`（12:37:00，PID 3664 不变）。初始 PIE：`LOGIN_PANEL: PASS failures=0 |
  INFO state server-list …`。真实 Slate：点服务器列表 连接 → 点 登录 → Snapshot 出现 `二级密码` + 4/2/3/5/8/1/9/7/6/0/删除/确认/X +
  三段提示（x55-x72）；`LOGIN_PANEL: PASS failures=0 | INFO state second-password …`；截图 `LXJ557_second_password_pie.png`
  （1,662,235 B，1286×760：195×210 二级密码框居中、乱序键盘、黄/绿提示、同一 103 背景+登录条+16+ 徽标）。空确认 → 日志
  `second password confirm blocked (empty)`（不 travel）。点 1/2/3/4（`SecondPasswordKey1/2/3/4` 的 UImage ref i103/i99/i100/i98）
  → Snapshot `text "****"` + 4 条 `digit appended (len=1..4)` → 截图 `LXJ557_second_password_typed_pie.png`（1,663,414 B）。
  点 删除 → `text "***"` + `second password delete (len=3)`；点 4 → `****`；点 确认 → `second password confirm -> character creation (len=4)`
  + `FLOW: travel -> /Game/Maps/L_CharMake (has character = no)`。第二轮 PIE：服务器列表 → 连接 → 登录 → X（i131）→
  `second password close -> login dialog` → `LOGIN_PANEL: PASS failures=0 | INFO state connect-dialog …`（回到连接面板）。
  `StopPIE` → `lxj540_restore_view.py` → L_CharSelect 62 actors camera 2624,-1853,156；`SELECT_SCENE: PASS failures=0`；
  `log_scan RESULT 0`；Status pid 3664 / L_CharSelect 62 / camera 2624,-1853,156 / windows none。
- **盲区**：`NumberPad.bin` blocked → 几何/文案全由 owner 04 截图测量；提示 1 行不在 message 表（只截图）；底图旧 plate 拉伸近似；
  二级密码无真实校验/无服务端/无错误次数/无锁定；输入 `*` 是自定表现（截图输入框空，未见原掩码字符）；键盘/按钮是 UImage 命中 +
  `NativeOnMouseButtonDown`（不是 UButton.OnClicked；为避开 UCLASS 布局变）→ 无 hover/pressed 视觉态；X/删除/确认语义合理推断；
  测试码 1234 不是 owner 真码、日志不写码；未做启动器；未逐像素整屏；未打包/cook。
- **下一步候选**：启动器（owner 03，`skin.txt` 8 控件 + htmlview，独立程序）；登录行为收尾（Cancel/退出/账号持久化/URL）；
  `mp3_playback` / `audio_event_mapping`；仍 blocked 的那些项。

## 54. LXJ-561：登录前 UI 空行为收尾——官网/账号注册 URL、保存账号持久化、服务器列表退出（2026-12-26 实测）

- **触发**：owner 2026-12-26「ok, 继续」→ 接上一节候选第 1 条。只改 `Source/LingXuJie/LXJLoginWidget.cpp`（include + 匿名空间 helper +
  既有 handler / NativeConstruct / RunPanelCheck 的函数体；**没改 .h、没加 UPROPERTY/UFUNCTION/成员 → 无 UCLASS 布局变 → 只 Live Coding**）。
- **官网/账号注册**：`OnSiteClicked` → `UKismetSystemLibrary::LaunchURL("https://mx.moyoi.cn/index.html")`；`OnRegisterClicked` →
  `UKismetSystemLibrary::LaunchURL("http://passport.moyoi.com/reg.ftl")`（引擎源码 `Runtime/Engine/Classes/Kismet/KismetSystemLibrary.h:1811`；
  日志 `LOGIN: button site clicked -> <url>` / `LOGIN: button register clicked -> <url>`）。URL 取自**官方公开启动器页 launcher1** 的
  「进入官网」「注册账号」链接（镜像 `Docs/launcher_preview/board/index.html`，2026-12-26 抓取）；客户端 `MT_BtnCNFunc` 原函数体仍未恢复。
- **保存账号**（`Saved/LXJLoginAccount.txt`，UTF-8 无 BOM；**只存账号名**，无密码/二级密码）：
  - 匿名空间 `LoginSavedAccountFilePath()` = `FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("LXJLoginAccount.txt"))`。
  - `NativeConstruct`：文件存在且非空 → `IdBox->SetText`、`SaveAccountCheck->SetIsChecked(true)`、日志 `LOGIN: saved account restored (len=N)`
    （只写长度）。
  - `OnSaveAccountChanged`：checked 且账号非空 → `FFileHelper::SaveStringToFile(..., ForceUTF8WithoutBOM)` + 日志
    `save account checkbox = 1 (persisted=1, len=N)`；checked 但空 → `(empty account, not written)`；unchecked →
    `IFileManager::Get().Delete` + `(saved account deleted=0/1)`。
  - `OnLoginClicked`：若 checked 且账号非空 → 再存一次 + 日志 `LOGIN: saved account on login = 1 (len=N)`，然后照旧 → 二级密码。
  - 文件不存在时默认仍是 unchecked / 空账号（原 `#SETCHECK 0`）。
- **退出**：`OnServerExitClicked` → 日志 `LOGIN: server list exit clicked -> QuitGame` + `UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(),
  EQuitPreference::Quit, false)`（引擎源码 `KismetSystemLibrary.h:649`）；PIE 里只停 PIE，编辑器 pid 3664 仍活。
- **RunPanelCheck 的状态化修正（过程中两次实测失败 → 修）**：原断言 `!SaveCheck->IsChecked()` 与 `Id->GetText().IsEmpty()` 只在默认态成立；
  恢复账号后确实失败（`LOGIN_PANEL: FAIL failures=1 | FAIL id edit box missing/secret/not empty`；unchecked 后仍保留 input 文本时又
  `FAIL id edit box non-empty without a matching saved account file`）。最终改为：`SaveCheck` 必须存在；若 checked 且 Saved 文件存在非空 →
  文件文本 == `LoginIdBox` 文本（否则 `save-account checked: saved account file does not match LoginIdBox`）；id 编辑框只检查「存在且非 secret」；
  INFO 的 `保存账号 checkbox unchecked` → 动态 `unchecked` / `checked (saved account restored)`。
- **验证**（L_Login，浮窗 PIE，SlateInspector + uepy）：
  - `Tools/live_compile.ps1` → `Live coding succeeded` 13:41:12（后续两次修 RunPanelCheck 也 13:43:18 / 13:44:17 succeeded；pid 3664 不变）；
    `login_scene_check` → `LOGIN_SCENE: PASS`（62 actor）。初始 `login_panel_check` → `LOGIN_PANEL: PASS failures=0 | INFO state server-list …
    保存账号 checkbox unchecked`。
  - Slate Snapshot → 连接 `b106` → Click → 登录面板：textbox `tb17`(1245,662 120×21) / 密码 tb19 / checkbox `cb5` / 游戏官网 b108 / 账号注册 b109 / 登录 b110 /
    取消 b111 disabled。`Type {"ref":"tb17","text":"lxjtester","submit":false}` → Snapshot `textbox "lxjtester" [focused]`。
    Click `cb5` → 日志 `LOGIN: save account checkbox = 1 (persisted=1, len=9)`；`Saved/LXJLoginAccount.txt` 内容 `[lxjtester]` len 9；
    Snapshot `checkbox [focused, checked]`。
  - Click `b108` → 日志 `LOGIN: button site clicked -> https://mx.moyoi.cn/index.html`（同时刻新起 msedge 进程 → 浏览器确实被调起，观察）；
    Click `b109` 第一次没日志（URL 打开后 PIE 失焦）→ `Saved/scratch/lxj561_focus_pie.py`（BringWindowToTop）→ 再 Click → 日志
    `LOGIN: button register clicked -> http://passport.moyoi.com/reg.ftl`。
  - StopPIE → StartPIE → 日志 `LOGIN: saved account restored (len=9)`（05:42:55 / 05:43:19）；Snapshot（临时窗口 ref 变 `w15`）→
    `textbox "lxjtester"`、`checkbox [checked]`（`cb6`）；`login_panel_check` → `LOGIN_PANEL: PASS failures=0 | INFO state server-list; …
    保存账号 checkbox checked (saved account restored)`。点 登录 `b132` → 日志 `LOGIN: saved account on login = 1 (len=9)` + `button login -> second
    password`；`login_panel_check` → `INFO state second-password` PASS。
  - StopPIE → StartPIE → 连接 → 再点 checkbox 取消 → 日志 `save account checkbox = 0 (saved account deleted=1)`、文件消失、`login_panel_check` PASS
    （`INFO state connect-dialog; … 保存账号 checkbox unchecked`；账号文本仍 lxjtester 属正常）。再 StopPIE → StartPIE → Snapshot 连接后 → 账号框空、
    checkbox unchecked（`tb29/cb8`）→ 默认态恢复 PASS。重新 Type+check → 截图 `Saved/Screenshots/LXJ561_login_saved_account.png`
    （1,655,071 B，1286×760：连接面板上 账号 lxjtester、保存账号已勾选）。
  - StartPIE → server list → Click `退出`（b168）→ 日志 `LOGIN: server list exit clicked -> QuitGame`（05:44:41）→ `login_panel_check` →
    `LOGIN_PANEL: FAIL no PIE world (start PIE on L_Login first)`（预期 = PIE 真的停了）→ Status `editor running (pid 3664)`、level L_Login。
  - `lxj540_restore_view.py` → L_CharSelect loaded=True actors=62 camera 2624,-1853,156；`select_scene_check` → `SELECT_SCENE: PASS failures=0`；
    `Saved/LXJLoginAccount.txt` 已删除（测试 dummy `lxjtester`，无真实凭据）；`log_scan` 0。
  - `Assets/Map/log_allowlist.json` +1：`SlateInspectorToolset: Could not resolve ref ''`（一次性探针失误：shell 里解析出的 连接 ref 为空，Click
    args 为 `{"ref":""}` 返回 false；重解析 b176 后正常。同类 w3/w4/w103·count 1·recorded 2026-12-26）。
- **盲区**：URL 来自官网公开启动器页链接，不是恢复出的 `MT_BtnCNFunc` 原代码；没有验证站点内容/跳转后的页面；持久化位置与格式是工程自选
  （原 `MT_CheckBoxIDSaveFunc` 未知）；只记账号名；没有网络登录/账号校验/二级密码校验；`取消` 仍 disabled；`QuitGame` 在 PIE 只停 PIE；
  没有做真正的账号保存 UI 提示。**未重启/未改 UE 关卡/资产**。
- **下一步候选**：把二级密码键盘从 UImage 命中升成 `UButton.OnClicked`（需一次 UCLASS 布局变 / 合法重启，等窗口空出）或继续其他登录/启动
  行为；`audio_event_mapping`（研究区 ready，尚无卡）。`mp3_playback` 的 LXJ-462 已在 2026-12-12 完成（`798959a`）——之前候选表里「未开工」是旧信息，已更正。
  仍 blocked：气泡文字/字体、名称检测/重名（LXJ-542）、创建面板取消语义（LXJ-549）、进入世界后的玩家外观、多角色 5 槽/删除/持久化、打包/cook。

## 55. LXJ-562：二级密码键盘升级 `UButton.OnClicked`（13 个 UFUNCTION + 一次合法 UBT 重启，2026-12-26 实测）

- **触发**：owner「ok, 继续」→ 接了上一节候选 1：把 LXJ-557 的「UImage 命中 + `NativeOnMouseButtonDown` 里 `LXJDialogDrag::IsUnderHandle`」升级成
  官方推荐的 UMG `UButton.OnClicked`。UI rect/文案/颜色/流程不变。
- **改 `LXJLoginWidget.h`（UCLASS 布局变）**：`public:` 段（`RunPanelCheck` 后）加 13 个 `UFUNCTION()` no-arg handler：
  `OnSecondPasswordDigit0Clicked` … `OnSecondPasswordDigit9Clicked`、`OnSecondPasswordDeleteClicked`、`OnSecondPasswordConfirmClicked`、
  `OnSecondPasswordCloseClicked`（`FOnButtonClickedEvent` 无参，一个按钮一个函数）；**未加 UPROPERTY/数据成员**。
- **改 `LXJLoginWidget.cpp`**：
  - `BuildSecondPasswordLayer(Tree, Root, Atlas, Owner)` 加 `ULXJLoginWidget* Owner`（BuildTree 传 `this`）；13 个键从 `UImage + 独立 UTextBlock`
    改 `LoginWidgetMakeButton(...)` → `ULXJPanelButton`（`UButton`；继承 `InitIsFocusable(false)`），正常/悬停/按下用 atlas `LoginWidgetButtonNormal/Over/Press`，
    同名 `SecondPasswordKey0..9/Delete/Confirm/Close`，同文本名 `SecondPasswordDigit<N>Text/DeleteText/ConfirmText/CloseText`，同 rect：
    列 x 30/80/130、行 y 64/89/114、键 38×20；0 在 30,139,88×20；删除 130,139,38×20；确认 100,172,68×22（黄字 12）；X 170,1,22×22（15，白字）。
    X 键 `FButtonStyle` 四态透明（只显 X 字形，无底板）。每键 `->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPassword…Clicked)`。
  - 新增匿名空间 `SecondPasswordAppendDigit(Owner, Digit)`（≤16 位、`SecondPasswordRefreshDisplay` 掩码、只日志长度）；10 个数字 handler 调它；
    删除/确认（空 → blocked；非空 → `Flow->StartCharMake()`）/X（→ LoginDialog）用原 LXJ-557 逻辑搬进 handler。
  - **删掉** `NativeOnMouseButtonDown` 里整段 `IsSecondPasswordOpen` + UImage/IsUnderHandle 分派；只留登录对话框拖动。
  - `RunPanelCheck`：数字键 `Cast<UImage>` → `Cast<UButton>`，断言 `GetIsEnabled() && Visible && OnClicked.IsBound()`；额外键循环加入
    `SecondPasswordKey0`，同样断言；INFO `keypad UButton.OnClicked 4 2 3 / 5 8 1 / 9 7 6 + 0(wide)/删除/确认/close X`。
- **合法重启流程**（UCLASS 布局变）：`py Tools/editor_restart.py --status` → 0/60min → `--action close --reason "LXJ-562 class layout change:
  13 new UFUNCTION handlers for the second-password UButton.OnClicked keypad"`（13:52:44，pid 3664 close；理由不含 compile）→
  `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（13:53:03；module 13:53:02）→ `EditorGuard.ps1 -Action restart`（13:53:07 起，
  MCP 13:53:38）→ `SetupLayout.ps1` → Status **pid 15380**、level 起初 `/Game/Maps/L_Character` 4 actors → `login_scene_check` 载入 L_Login
  `LOGIN_SCENE: PASS failures=0 | … actors=62`。ledger：`restarts in the last 60 minutes: 1 (limit 3)`。
- **验证**（L_Login 浮窗 PIE，SlateInspector）：`login_panel_check` 初始 `LOGIN_PANEL: PASS failures=0 | INFO state server-list …` →
  Snapshot → Click 连接 b54 → Click 登录 b58 → Snapshot（PIE 窗 w4）：**`button "X"` b60 (1352,610 22×22) / `button "4"` b61 / 2 b62 / 3 b63 /
  5 b64 / 8 b65 / 1 b66 / 9 b67 / 7 b68 / 6 b69（38×20）/ `button "0"` b70 (1220,740 88×20) / `button "删除"` b71 / `button "确认"` b72** →
  `login_panel_check` → `LOGIN_PANEL: PASS failures=0 | INFO state second-password; … keypad UButton.OnClicked 4 2 3 / 5 8 1 / 9 7 6 + 0(wide)/删除/确认/close X; masked display len=0`
  （所有 UButton 断言通过）→ Screenshot `Saved/Screenshots/LXJ562_second_password_ubutton.png`（1,664,906 B，1286×760：同一 195×210 二级密码层，
  键帽仍是原三态图外观，无位置/文案漂移）。
  - 空确认 b72 → 日志 `LOGIN: second password confirm blocked (empty)`（05:54:40）→ 点 1 b66、2 b62、3 b63、4 b61 → 4 条
    `digit appended (len=1..4)`（05:54:43–44）→ Snapshot `text "****"`（x26 1230,640 118×23）→ 删除 b71 → `second password delete (len=3)`
    （05:54:48）→ Snapshot `text "***"` → 4 b61 → Snapshot `text "****"` → 确认 b72 → `second password confirm -> character creation (len=4)` +
    `FLOW: travel -> /Game/Maps/L_CharMake (has character = no)`（05:54:50）。
  - 第二轮：StopPIE→StartPIE → Snapshot 连接 b80 → Click → 登录 b84 → Click → Snapshot `button "X"` b86 → Click → 日志
    `second password close -> login dialog`（05:55:12）→ `login_panel_check` → `LOGIN_PANEL: PASS failures=0 | INFO state connect-dialog; …`。
  - StopPIE → `lxj540_restore_view.py` → L_CharSelect loaded=True actors=62 camera 2624,-1853,156 → `select_scene_check` →
    `SELECT_SCENE: PASS failures=0` → `log_scan RESULT 0`。Status：editor pid 15380 / L_CharSelect 62 actors / camera 2624,-1853,156 / windows none。
- **盲区**：悬停/按下态现在会用 atlas `LoginWidgetButtonOver` / `LoginWidgetButtonPress`（LXJ-557 的 UImage 只有 normal）→ 鼠标悬停时可见差异，
  属官方 UButton 的自然结果，未与 owner 04 逐像素对照；其余几何/流程不变。仍需一次 UCLASS 布局变/重启（已完成，ledger 1）；重启后原编辑器
  world 回到启动图，需要 login_scene_check 重新 load L_Login、之后恢复 L_CharSelect。没有网络/二级密码校验；不新增音效。仍本地复刻。

- **下一步候选**：`audio_event_mapping`（研究区 dispatch ready，尚无卡）或继续登录/选角余项；仍 blocked：气泡文字/字体、名称检测/重名（LXJ-542）、
  创建面板取消语义（LXJ-549）、进入世界后的玩家外观、多角色 5 槽/删除/持久化、打包/cook。`mp3_playback`（LXJ-462，`798959a`）已完成不是 ready。

## 56. LXJ-566：选角 5 槽本地名册（USaveGame）+ 点选/舞台刷新 + 删除确认 + 满槽拒绝 + 登录路由（2026-12-26 实测）

- `CharSelectDlg.decoded.txt` 已有 5 个 `$PUSHUPBTN` 槽与 `CS_BtnFuncDeleteChar`/`CS_BtnFuncEnter` 等钩子；固定消息 12=`确定要删除该角色吗？`、17=`角色已满，不可再创建。`
- 实现：`ULXJSaveGame : USaveGame` 存 `TArray<FLXJCharacterDef> Characters`+`SelectedIndex`（slot `LXJCharacters` → `Saved/SaveGames/LXJCharacters.sav`）；`ULXJFlowSubsystem` 改名册 + `RosterRevision`，`CommitCharacter` 返回 bool，新增 `SelectCharacter/DeleteSelectedCharacter/ContinueAfterLogin`；`LXJSelectWidget` 5 槽绑定、删除二次确认、满 5 创建禁用（`RunPanelCheck` 数据驱动）；`ALXJSelectGameMode::Tick` 按 revision 清掉 `SelectChar` tag 角色并重生；登录确认走 `ContinueAfterLogin()`（有档→L_CharSelect，空→L_CharMake）。
- 验证：浮窗 PIE 空→1→2→5 槽，`SELECT_PANEL PASS`/`SELECT_CHAR PASS`；建 5 个角色（甲/乙/丙/丁/戊/己测试）、切槽清旧重生、删除第 1 次文案变「确定要删除该角色吗？」第 2 次才删、满 5 进 L_CharMake 点创建 Snapshot 显示「角色已满，不可再创建。」且停留；Stop/Start PIE 后 `roster loaded: count=1/5`；login 非空→L_CharSelect / 空→L_CharMake。`RunTests.ps1` 23/23、门禁全过；截图 `LXJ566_roster5.png` 等。
- 盲区：本地存档/选中黄字/二次点击确认是自选设计，非原客户端账号服务端协议证据；`CS_BtnFuncDeleteChar` 真实行为仍未知；未测多账号/损坏存档/世界外观；测试存档已删回开工前（无档）状态。完整证据见 NEXT-SESSION §608。

## 57. LXJ-567：owner「创建角色背景不像原作」→ L_CharMake 机位改到满屏格窗 + 木地板室内构图（2026-12-26 实测）

- 起因：owner 2026-12-26「服务器列表和创建角色相关背景好像复刻得不像原作，继续」。对照 `Docs/reference/login_flow/07_charmake_male.png`（满屏红格窗墙 + 吊灯 + 桌凳 + 木地板）与现状 `LXJ564_charmake_typed_name.png`（朝东看，右半露天+天空）：原 LXJ-508 机位（OrbitYaw 0，CHAR_SPOT 3160,-1880）不合。
- 只读调研：`Saved/scratch/lxj567_bbox.py`（20 arch 包围盒）→ A 聚落 wall01 (y −2545..−2606, x 1516..4344)、wall02 (x 2530 三段 + x 4295) 是两面红格窗墙，floor01（x 3332..4295,y −2606..−1641）是木地板；36 个 login prop 都在 B 外景，A 厅内是 arch 自带桌椅/灯。`lxj567_walls.py` 打印了壁面。
- 试拍（只读 CaptureViewport(captureTransform)，编辑器相机不动，90° 源中心裁到 50°）：`Saved/scratch/lxj567_try_cam.py` + `views1..7.json` + `lxj567_crop.py`（Pillow 用 DSH 的 python）→ `Saved/scratch/lxj567_cam/*_crop.png`。结论：东向旧位露天；正西/正北向墙背光近全黑；**负 yaw（−10..−30）能看到被照亮的两面格窗墙**。最佳 `near_wall3`/`final_orbit_p6` 的相机 (2900,-2150,156) yaw −10 pitch −6；由 `ALXJCharMakePawn::ApplyCamera`（FramingDistance 536，LookAt=Target+ScreenRight*30）反推 **CHAR_SPOT=(3423,-2273,0)**。
- 改动（不碰灯光/材质/几何/UI）：`Tools/build_creation_scene.py` `CHAR_SPOT` → (3423,-2273,0)、`STANDIN_YAW` → −100、新增 `CHARMAKE_CAMERA_EYE=(2900,-2150,156)`/`CHARMAKE_CAMERA_TARGET=(3879.4,-2322.7,51.5)`，`set_camera(camera_eye=None,camera_target=None)` 默认用新 CharMake 对、`--select` 分支显式传旧 2624 对（`build_select_camera` 不动）；`Tools/charmake_scene_check.py` `SPOT` → (3423,-2273,0)；`Source/LingXuJie/LXJFrontEndModes.cpp` `StartPlay`：`OrbitYaw=-10.f`、`SetCharacterYaw(-100.f)`（pitch −6/Distance 260/TargetHeight 88 不变）。`select_scene_check.py` 的 camera 2624,-1853,156 未改。
- 验证：`live_compile.ps1` → Live coding succeeded 18:23:35（pid 9284 不变，无类布局变化）；`bash Tools/uepy.sh Tools/build_creation_scene.py` → cleared 65 actor(s)、`preview stand-in at (3423.000000, -2273.000000, 0.000000)`、`CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 ... preview=True problems=0)`、editor camera (2900,-2150,156) yaw −10 pitch −6（Status camera 2900,-2150,156 yaw −10 pitch −6.0）；`charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`（65 actors）；浮窗 PIE → 日志 `CHARMAKE: fixed shot yaw -10 pitch -6 distance 260 target-z 88 character-yaw 260` → 截图 `Saved/Screenshots/LXJ567_charmake_new.png`（1,105,029 B，1286×760；满屏两面红格窗墙/桌凳/木柱灯笼/木地板）；StopPIE → `lxj540_restore_view.py` → L_CharSelect 62 actors camera 2624,-1853,156 → `select_scene_check.py` PASS、`RunTests.ps1` 23/23、log_scan 0、preflight ready、audit_tooling clean、audit_data matches FIXED_PAYLOAD_17、harvest_skill --check up to date、retro check OK。
- 盲区：机位/站位是用 owner 截图构图从 CaptureViewport 候选里挑的（103 地图无相机数据，非客户端原数值）；103 arch 本身无屋顶（LXJ-508 已知盲区）→ 画面右上仍透天空；灯光/材质/几何/UI 未改，不能逐像素一致。**L_Login 服务器列表背景（owner 同句提到的另一半）本卡未动**，仍待下一块（LOGIN 相机 18971,-2070,410 yaw −90 pitch 8.4 FOV 70；对照 owner 01 可再调）。未重打 Shipping。完整证据 NEXT-SESSION §609。

## 58. LXJ-568：根因——103 arch 丢了 103.vcl 顶点烘焙光，却用自造 daylight → 接回 VCL + Unlit baked 材质（2026-12-26 实测）

- 起因：owner 对 LXJ-567「肯定没有找到根因，请仔细研究好原作，弄明白底层原因，再进行复刻」。
- 固定数据：`103.map` `GX_LIGHT 0`；`103.vcl` 189,420 B = **47,355 × 4 条**，`parse_vcl` 正好消耗完 103.stm 361 objects / 47,355 顶点（alpha 全 0xFF）；全局均值 RGB (208.4,198.3,182.6)，按材质：wall01 (153.7,135.0,107.0)、wall02 (166.7,149.2,121.8)、light00 (191.0,177.0,155.2)、pillar02 (192.8,179.8,159.3)、floor00 (181.8,167.9,141.8)、daco01 (196.4,183.3,162.3)——**原作的明暗/暖色在顶点色里**。
- 原状（根因）：旧 20 组 `103_arch_*.obj` 来自 `stm_exact` 纯几何，无顶点色（探针 `Saved/scratch/lxj568_check_vcl_assets.py`：wall01/wall02/light00/pillar02/floor00/daco01 全 `has_vertex_colors=False`；`M_Moxiang_Building` 只有 2 节点：TextureSampleParameter2D + Constant；builder `build_daylight` 却自选 Sun 7.5 / SkyLight 1.25 / SkyAtmosphere / HeightFog 4 件，非固定数据）→ **103.vcl 从未进 UE，用自造日光代替了原作烘焙光**。
- 修复：新增 `Tools/prepare_creation_scene103_arch.py`（从 `prepare_select_scene97_arch.py` 改 103 常量/哈希；`103.stm` sha `44206aa0…`、`103.vcl` sha `3549ce54…`）：20 组单 primitive 带 `COLOR_0` glTF → `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`（20 个，3,284,072 B）+ `Assets/Map/scene103/103_arch_colors.json`；totals **47339v / 28803tri / 47355 vcl_records**（16 哨兵丢；2 个被引用的零法线 Object2248 v209/v210 只在零面积退化三角里，用同位置合法顶点 v106/v110 的 normal 单位化补齐，manifest `zero_normals_filled_from_coincident_vertex=2`；8 个 winding anomaly 原样）。8 组 VCL 全白（color_min=max=[255,255,255]）→ UE importer 把常量白顶点色优化掉，`has_vertex_colors=False` 但乘白=不变；其余 12 组 `has_vertex_colors=True`。
- `Tools/build_creation_scene.py`：新 `ARCH_BAKED_*` 常量；`import_baked_arch_mesh`（官方 Interchange glTF，同 `make_gltf_override`，无材质/无重算法线/无 Nanite）→ `SM_LZ_103C_<SLUG>` 20 个；`ensure_baked_arch_material` → `M_LZ_103C_ARCH_Baked`（Unlit、two-sided，9 节点：BaseTex^(1/2.2) → ×VertexColor.RGB(Mask) → ×Gain(1.0) → Saturate → ^2.2 → Emissive；97 LXJ-537 同款配方）；`baked_arch_material_for` → 20 MIC `M_LZ_103C_<SLUG>`（`bm.make_texture_instance`）；`build_arch` 改用新 mesh/MIC，actor label 仍 `MX_LZ_103_<SLUG>`；旧 `SM_LZ_103_*`/`M_LZ_103_*` 原样保留。`--pilot` 分支做 ≤12 资产 pilot（2 组：master+2 mesh+2 MIC = 5 资产，`has_vertex_colors=True` wall01 10tri / light00 12990tri）。
- 批处理：pilot → `editor_restart.py --action close --reason "LXJ-568 commandlet: import 20 coloured 103 arch glTFs + baked materials (batch >12 assets)"`（18:34，ledger 3/60min）→ `bash Tools/build_charmake_scene.sh`（官方 pythonscript commandlet）→ `CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)` → `EditorGuard -Action restart`（MCP 18:34:48，新 editor pid 2756）→ `SetupLayout` → `lxj540_restore_view` → `build_select_scene.py` → `SELECT_SCENE_BUILD: PASS` → `build_login_scene.py` → `LOGIN_SCENE_BUILD: PASS`。
- 三个 scene check 都加根因回归断言：arch mesh 必须 `SM_LZ_103C_*`、material parent 必须 `M_LZ_103C_ARCH_Baked`、VCL 非全白 group 必须 `has_vertex_colors=True`；改后三个均 PASS（select/login lights=4 未变——daylight 暂留）。
- 验证：`py Tools/prepare_creation_scene103_arch.py --check` → `CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records; gltfs 20; matches 103_arch.json)`；`LXJ568_COLORED_ARCH: PASS colored=12 whitedropped=8 parents=20/20 problems=0`；PIE 截图：`LXJ568_charmake_baked.png`（1,126,675 B，1286×760，暖棕烘焙室内）、`LXJ568_login_baked.png`（1,607,480 B，服务器列表：樱花/暖色回来了，酒旗由缺图绿→「酒」白旗）、`LXJ568_select_baked.png`（1,253,406 B）；`RunTests` 23/23、log_scan 0、preflight ready、audit_tooling clean、audit_data matches FIXED_PAYLOAD_17、harvest_skill --check up to date、retro OK；结束时恢复 L_CharSelect camera 2624,-1853,156 actors=62。
- 盲区：`GX_LIGHT 0` 只证明 103 没有实时灯数据；原作 **VL 动态对象（角色、36 个 login 道具）** 的 ambient 语义（固定渲染器 init `0xFF202020`，但 103 角色在截图很亮是否另设未知）没有固定证据 → 本卡保留 daylight 4 件仅照角色/道具（arch 已 Unlit 不受它影响），不宣称解决 VL 光照；未逐像素对照 owner 01/07；未重打 Shipping。97 的 gamma 图是 D3D8 固定管线机制先例，不是对 103 逐像素证明。

## 59. LXJ-569：103 的 UV 根因——「灯笼倒了」= `103_house00` 的 V 翻错，屋顶瓦件采样到橙木块（2026-12-26 实测）

- owner 对 LXJ-568：「还是不对，请继续改进。灯笼好像倒了，错得很离谱」。
- 现象定位：VCL 前 `LXJ564_launcher_click_server_list` 同处也有这排橙球 → 不是 VCL 引入。VCL 后 login 截图 `LXJ568_login_baked.png` 顶部中央一排橙色球。PIE 载 L_Login（viewport 1280×722；窗口截图 1286×760 含标题带）→ `deproject_screen_position_to_world` → ray（loc≈18970.5,−2079.6,413.6 dir≈−0.0449,−0.9359,0.3494）→ 全 28,803 STM 三角形 Möller–Trumbore（**world=(x,−z,y)**：STM 的 y=高度、z=深度；我第一次用 (x,−y,z) 全 0 命中，别重犯）→ 最近命中 `Object2204/Object2218 # 103_house00`。
- 采样：命中点 STM UV (0.771,0.858) 在固定 `extracted/Map/103_house00.dds`/工程 PNG 上是**灰瓦 (172,159,156)**；当前 glTF 的 TEXCOORD `(u,1−v)=(0.771,0.142)` 是**橙木 (132,65,16)**（103_house00 贴图上方有橙木梁面板）→ 屋顶瓦件采到橙木区，视觉像「橙球/倒灯」。工程 512 PNG 与固定 512 DDS 平均差 0.24/255 = 同一图；旧/新 mesh world bounds 逐位一致（不是轴/几何错位）。
- 试错（都实测，记录防重犯）：① 单组 `103_house00` 改 raw `(u,v)` → 灰瓦回来、橙球消失（`LXJ569_login_uvfix_house00.png`）。② 把 **全 20 组**改 raw → 灰瓦仍方，但 `flag_03@103_daco00` 的白色「酒」旗变绿：flag UV v 0.652..0.973，raw 落贴图右下绿叶块，`1−v` 才是顶部白旗；`LXJ569_login.png`。③ 试 TIF 规则（4 个 TIF 源组 flip、16 TGA/DDS 组 raw）→ 灰瓦+白旗都对，但顶部又出现橙灯串（`LXJ569_login_final2.png`）；不是 TIF/TGA 规则。④ 最终：**97 的 `(u,1−v)` 对 19 组有效，唯独 `103_house00` 要 raw**（`RAW_UV_SLUGS={"103_house00"}`）。
- 修复：`Tools/prepare_creation_scene103_arch.py` 改 `uvs.append([u,v] if slug in RAW_UV_SLUGS else [u,1-v])` + manifest uv 文案；重生成后与 LXJ568 相比**只有 `103_house00.gltf` 变了**（`103_arch_colors.json` 的 uv 文案/哈希同步）。`Tools/build_creation_scene.py` 增 `--reimport-arch <slug>` 分支（删旧 SM_LZ_103C_<SLUG> → Interchange 重导，本卡 pilot/单组用）；另写 scratch commandlet wrapper（删 20 SM → `build_creation_scene.py` 默认重建 L_CharMake）。流程插曲：改 manifest 文案时漏逗号致 `prepare` SyntaxError（exit1 没检查就继续，浪费一轮 reimport）→ 后来补逗号、compile=0、prepare PASS；另 uepy 的 `sys.argv` 会跨脚本保留（上次 `--reimport-arch sky_creation00` 让默认 builder 又去 reimport）→ 用 scratch wrapper 置干净 `sys.argv` 重建。浏览器「保存内容」20 个 SM dirty，用 CUA 读窗→Tab→「不保存」才能关（`editor_restart close` 90s 超时不要杀进程）。
- 验证：`py Tools/prepare_creation_scene103_arch.py --check` → `CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records; gltfs 20; matches 103_arch.json)`；pilot 单组重导 PASS；commandlet `LXJ569_UV_COMMANDLET: PASS`（`LXJ569_DELETE_DONE 20` → `CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)`）；重启 19:31:14 → build_select_scene PASS / build_login_scene PASS；三 scene check PASS（含 LXJ-568 的 arch 断言）；`RunTests` 23/23 19:32:50；log_scan 0；preflight ready。最终截图 `Saved/Screenshots/LXJ569_login_final3.png`（1,682,273 B，灰瓦+白「酒」旗+正常灯）；`LXJ569_charmake.png`/`LXJ569_select.png` 及大量中间态图保留在 Screenshots（`LXJ569_login.png` 全 raw 假态、`_final2` TIF 规则假态，勿当交付图）。
- 盲区：只有 house00（raw 对）和 daco00（1−v 对）做了像素级验证；其余 18 组保留 97 约定，未逐组对照原作。VT 正负 flip 与光照/VL 是不同问题（LXJ-568 的 daylight 仍留，只照角色/道具）。未逐像素、未打 Shipping。`log_allowlist.json` 本轮加了 3 条自产探针噪音理由（LogNavigation 11→13、`SM_LZ_103_103_` 3 次错名 lookup、stale ref 'w7'），见 claim 提交 8081818。
