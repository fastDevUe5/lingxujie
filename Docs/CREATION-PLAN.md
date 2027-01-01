# 创建角色（CharMake）：按原作补齐功能的实施计划

> 2026-12-01 更新。实现一律采用 UE5 官方机制；原作客户端、表格和截图只提供行为、数值与素材依据。
> 本计划取代此前“推倒混合实现、先做 P0 清理”的旧路线。

## 一、已确定的方案

**保留现有官方骨架，按原作补齐功能，不再重搭架构。**

现有 `UDataTable`、`UUserWidget`、Enhanced Input、`UGameInstanceSubsystem` 和分部件 Leader Pose 路线继续使用。
原作没有对应 UE 类名的逻辑由本工程实现，但不得退回 Canvas 手绘 HUD、逐帧按键轮询或脚本生成 C++ 选项头。

总顺序固定为：

1. **CREATE-001：42 项数据与建角状态**——已完成。
2. **CREATE-002：可操作的 UMG 原作面板**——已完成（LXJ-488）。
3. **CREATE-003：103 号场景与预览交互**——场景第一块已完成（LXJ-492：A 聚落 8 组 + 平地形 + 固定机位）；LXJ-504 补齐 103 全 20 组 arch + 36 个 login 道具；LXJ-505 换上 103.hfl 瓦片地面 `M_LZ_103_GroundTile`；LXJ-506 补上顶/底登录条 UI；道具动画待做。
4. **CREATE-004：男女外观与武器动作**——站姿/缩放/女性库/运行时性别切换已完成（LXJ-489/490/491），武器网格待做。
5. **CREATE-005：完整创建闭环**——创建→选角→世界图的数值闭环第一块已完成（LXJ-494）；选角占位 UMG 提示 + Esc 返回登录已完成（LXJ-497，选角→登录→建角 loop 通过）；世界图已定为 `L_ReplicaMap17`（LXJ-586，`WorldMap()` 与 Shipping `MapsToCook` 已改，启动器链路真启动到 17 图）；世界外观已接（LXJ-587：世界玩家按建角 def 显示 creation base + hair/face follower + 6 行武器 + 高矮胖瘦，世界切片在两个 sex 的 creation base 骨架上）；原作选角/登录 UI、世界→登录/返回路径、重名服务待决。

一次只收一块；每块先做资料核对，再做单一改动、验证、记录和提交。

## 二、官方机制与工程对应

| 用途 | UE5 官方机制 | 引擎出处 | 工程入口 |
| --- | --- | --- | --- |
| 面板 | `UUserWidget` / UMG | `UMG/Public/UserWidget.h` | `ULXJCreationWidget` |
| 场景内面板 | `UWidgetComponent` | `UMG/Public/Components/WidgetComponent.h:338/:344` | 建角关卡中的面板组件 |
| 操作输入 | Enhanced Input | `EnhancedInput/Public/EnhancedInputComponent.h` | `ALXJCharMakeController` |
| 选项数据 | `UDataTable` + `FTableRowBase` | `Engine/Classes/Engine/DataTable.h` | `DT_CharMakeOptions` / `FCharMakeOptionRow` |
| 跨场景结果 | `UGameInstanceSubsystem` | `Engine/Classes/Engine/GameInstance.h:440` | `ULXJFlowSubsystem` 传递 `FLXJCharacterDef` |
| 分部件姿态 | `SetLeaderPoseComponent` | `Engine/Classes/Components/SkinnedMeshComponent.h:1884` | 身体为 leader，发型／脸为 follower |
| 场景流程 | 一图一 GameMode | `Engine/Classes/Engine/WorldSettings.h:634` | `ALXJCharMakeGameMode` |
| 预览相机 | CameraComponent／独立关卡；嵌界面才用 SceneCapture | `SceneCaptureComponent2D.h:80/:288` | `ALXJCharMakePawn` |

## 三、CREATE-001 数据与状态契约

原作建角表共 **42 项、8 组**，现已全部进入 JSON／CSV 和 `DT_CharMakeOptions`：

| 组 | 数量 |
| --- | ---: |
| `sex` | 2 |
| `man_hair` / `woman_hair` | 各 8 |
| `man_face` / `woman_face` | 各 8 |
| `cloth` / `boot` | 各 1 |
| `weapon` | 6 |

- 男女发型、脸型由 `FLXJCharacterDef::HairGroup()`／`FaceGroup()` 统一选组，面板和预览不得各自拼组名。
- 性别真正变化时，发型和脸型回到第 1 项；武器、身高、体格保留。重复选择当前性别不重置。
- 姓名提交前去掉首尾空白；空姓名或纯空白姓名不可提交。重名检查属于后续创建服务，不在本块冒充实现。
- 身高、体格保存为 0..1；换算为原作比例 `0.9 + value * 0.2`，默认值为 0.5，即比例 1.0。
- 只有已经导入的男性发型／脸型填写 `AssetPath`。女性选项目前有真实表行和名称，但网格尚未导入，资源路径保持为空。

## 四、后续分块与验收

### CREATE-002：可操作的 UMG 原作面板

- 只改面板及其必要状态接口，不改 103 号场景，不导入女性外观。
- 接入真实姓名输入、选项左右按钮、身高／体格滑块、创建／取消按钮；键盘 Enhanced Input 与鼠标操作使用同一份状态。
- 按原作布局与文案复刻，继续使用 UMG 控件，不恢复 Canvas 绘制。
- 验收：PIE 实际输入姓名、切换性别和选项、拖动两项滑块、取消返回；空白姓名不能创建。保存操作日志与截图。

**结果（LXJ-488，2026-12-16 实测）**：`ULXJCreationWidget` 已按 `$CHARMAKEDLG` 251×389 的坐标重建为可操作 UMG：名字 `UEditableTextBox`、性别/头发/脸/武器四行 `‹ ›` `UButton`、身高/体格 `USlider`、创建/取消 `UButton`；`ALXJCharMakeController` 以 `FInputModeGameAndUI` 显示鼠标，按钮/滑块/文本框 delegate 与 Enhanced Input 调同一份状态，选项变化即时驱动预览。PIE 实测：真实 Slate 点击/拖拽/输入、键盘 `InputKey`→Enhanced Input、空白名被拦、点 `创建` 后 `FLOW: travel -> L_CharSelect`。证据见 `Docs/NEXT-SESSION.md` 第 529 节。**锚定更正（LXJ-588）**：原实现误把 `#SCREENBASE 3` 当右下、用 `(-15,-90)`；按 `#POINT` y=0、`#OFFSET -15 90` 与参考 07 实拍改为右上 `(1,0)` / `(-15,+90)`，C++ check 断言 `CHARMAKE_PANEL: PASS ... anchor (1,0) pos (-15,90)`。同一轮 Shipping 还发现 `ACameraActor` 默认 `constrain_aspect_ratio=true` 会把 1440×900 装成 16:9（上下各 45px 黑边），把顶锚 UMG 下推 45px；`SelectSceneCamera` / `LoginSceneCamera` 已明确设为 false，scene check 断言已加。**仍为盲区**：重名检查服务（按钮禁用占位）、取消返回登录（CREATE-005）、身高/体格与武器应用到预览（CREATE-004）、UI 图集/毛笔字体（仍是代码样式）、创建/选角背景的露天/无屋顶（另卡）。

### CREATE-003：103 号场景与预览交互

- 先核对原作 103 号场景的地图、相机、灯光、角色站位与面板比例，再改场景构建器。
- 预览旋转、缩放等操作走现有 Enhanced Input／CameraComponent 路线。
- 验收：原作参照截图与当前截图并列；旋转、缩放和界面输入不互相抢键；操作后恢复人的编辑器视口。

**部分结果（LXJ-492，2026-12-16 实测）**：`Tools/build_creation_scene.py` 已改成 `L_CharMake` 的 103 A 聚落建造器：
只放 8 组（`103_daco01, 103_floor00, 103_floor01, 103_light00, 103_pillar02, 103_wall01, 103_wall02,
wall_inn_04`）+ 103 平地形 + 项目天光；复用已有 `/Game/Moxiang/103_*` 贴图和 `M_Moxiang_Building*`
主材质（不重建），只新建缺失的 `SM_LZ_103_*`/`M_LZ_103_*`/`M_LZ_103_Ground`；`CreationPreview` stand-in
最终放在 `(2000,-2750,0)`（wall01 红窗墙前；原计划的 A 聚落几何中心 `(2650,-1800)` 在 PIE 只看到天空/暗墙）；
GameMode 仍为 `ALXJCharMakeGameMode`。官方 commandlet 导入 + 建造 `CHARMAKE_SCENE_BUILD: PASS
(arch=8/8 terrain=True preview=True)`；读回 `CHARMAKE_SCENE: PASS failures=0`；PIE 面板检查回归
`CHARMAKE_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ492_scene.png`（红窗墙/地面 + 角色 + 面板）。
地形是 103 的平地形 + 单色材质（未做 tile 地面），墙是 A 聚落红窗墙，参考裁切里的浅色墙/招牌未核对；
相机仍是 owner 2026-12-01 决定的固定机位（未恢复竖直旋转/滚轮）；B 聚落外景与 36 个 login 道具未做。
证据见 `Docs/NEXT-SESSION.md` 第 533 节。

**补充结果（LXJ-504，2026-12-17 实测）**：`Tools/prepare_103_props.py` 解码固定客户端 `103.map` 的 36 条
`GX_OBJECT`（8 个模型 `login_flower00/01/02/03`、`login_tree00`、`login_light00`、`20_horse_01/02`）→ 8 个
静态 glTF + `Saved/CharMakeProps/plan.json`；`build_creation_scene.py` 现在放 103 全部 20 组 arch（A 8 + B 12）
+ 36 个 `MX_LZ_103_PROP_*` StaticMeshActor（7 个 `M_LZ_103_PROP_*` MIC，贴图用 `/Game/Replica/Textures/Map/*`），
旧 `SM_LZ_STORE_02`/`SM_LZ_54_NANJU_WATER00` 是旧几何（留原资产，改用新 `SM_LZ_103_*`），旧研究区 TIF 导入的
`103_daco00/01`、`sky_creation00` 贴图换成从项目 PNG 新导入的 `T_LZ_103_*`（sky 曾被自动当 normal map 显示成绿色，
已强制 sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD）。commandlet `CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36
terrain=True preview=True problems=0)`（第二次 0 新建资产）；`bash Tools/uepy.sh Tools/charmake_scene_check.py`
→ `CHARMAKE_SCENE: PASS failures=0`（62 actor）；PIE 面板回归 `CHARMAKE_PANEL: PASS failures=0`；截图
`Saved/Screenshots/LXJ504_exterior.png` / `LXJ504_exterior_close.png`（B 外景 + 花/树/灯/马 + 蓝天背景）、
`LXJ504_charmake_scene.png`（创建视角不变）。盲区：道具不含 `.anm` 动画；地面仍是平地形单色；登录条 UI 未做。
证据见 `Docs/NEXT-SESSION.md` 第 545 节。

**补充结果（LXJ-505，2026-12-17 实测）**：`Tools/prepare_103_ground.py` 解码固定客户端 `103.hfl`（256×256 格 /
200 cm / 4 贴图 `Tile_58_00`、`Tile_103_floor01/02/03`，direction 全 0）与 `103.vch`（16×16 对象块 33×33）+
4 个 64×64 DXT1 tile DDS，烘 `Assets/Moxiang/tiles103/ground_103_{index,atlas,macro,shade}.png`（`GROUND_BAKE: PASS`，
`--verify` 哈希一致）；`Tools/build_charmake_ground.py` 在编辑器内导入 4 个 `/Game/Moxiang/T_LZ_103_Ground*` 纹理 +
建 `/Game/Moxiang/M_LZ_103_GroundTile`（世界位置 UV 配方复用 `replica_map_materials.make_ground_material`，
`used_with_nanite=True`）并挂到 `MX_LZ_103_TERRAIN`（`GROUND_BUILD: PASS`）；`build_creation_scene.py` 的
`build_terrain()` 优先用 `M_LZ_103_GroundTile`。`charmake_scene_check.py` 增加地形材质/4 纹理/选项读回 →
`CHARMAKE_SCENE: PASS failures=0`；PIE 创建视角截图 `Saved/Screenshots/LXJ505_charmake_ground.png`（地面已是
103 原瓦片石板）+ `CHARMAKE_PANEL: PASS failures=0`；外景 `LXJ505_exterior*.png`。**流程事故（L081）**：连续
`load_level` 同一关卡后调 `CaptureViewport` 编辑器主线程死锁（HungAppWindow），WM_CLOSE 无效，结束进程重启后恢复；
`charmake_scene_check.py` 已改为当前已是目标关卡就不 load。证据见 `Docs/NEXT-SESSION.md` 第 546 节。

**补充结果（LXJ-506，2026-12-17 实测）**：`Tools/prepare_login_bars.py` 解码固定客户端 `login_bar_tm_1024.tif`（顶，
opaque rows 0..75）/ `login_bar_bm_1024.tif`（底，52..127）→ `T_LoginBarTop/Bottom.png` → 官方 `TextureTools.import_file`
导入 `/Game/UI/CharMake/T_LoginBarTop/Bottom`（UI 纹理组/无 mip/TC_EDITOR_ICON/sRGB）；`LXJCreationWidget.cpp` 加
`MakeFullTextureImage` 与 Root 上的 `LoginBarTop`/`LoginBarBottom` 两个 `UImage`（顶 anchors 0,0–1,0、底 0,1–1,1，拉满
视口宽、在对话框之下；panel check Required 加入两个名字），Live Coding succeeded；浮窗 PIE SlateInspector 报两条
1362×128 image，截图 `Saved/Screenshots/LXJ506_login_bars.png`（顶/底 76 px 暗色水波纹条），`CHARMAKE_PANEL: PASS
failures=0`。厂牌版底条 `login_bar_bm_logo_1024.tif` 未用；`login_bar00/02` 与 `_1024` 文件名的对应未逐字节核实。
证据见 `Docs/NEXT-SESSION.md` 第 547 节。

**补充结果（LXJ-507，2026-12-17 实测）**：`Tools/prepare_103_prop_anim.py` 按 `.mod` 对象层级/世界绑定矩阵 + `.anm`
（30 fps）导出 7 个带 skin+animation 的 glTF（`login_flower00/01/02` 共用 `login_flower00.anm`，无骨骼花瓣由 ANM
逐对象驱动；`login_tree00`/`login_light00` 骨骼+刚性挂件；`20_horse_01/02` physique 蒙皮+挂件；绑定姿态顶点与静态
网格逐顶点一致）；Interchange 导入 `/Game/Moxiang/Skeletal/CharMakeProps/<stem>/...`（SkeletalMesh/Skeleton/
PhysicsAsset/AnimSequence），`build_creation_scene.py` 把 11 个有动画 placement 换成 `SkeletalMeshActor`（单节点 +
`AnimationData` saved_looping/playing 存盘），25 个 `login_flower03` 仍静态；`charmake_scene_check.py` 读回
`CHARMAKE_SCENE: PASS failures=0`（anim=11/11 static=25/25 skel_mesh_ok=7/7）；浮窗 PIE 读回
`PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11`（骨骼位移 1.7–101.6 cm），
`CHARMAKE_PANEL: PASS failures=0`；外景隔约 1 s 两帧 `LXJ507_exterior_t2/t3.png` 像素差 2.89% 集中在树/花/灯区。
盲区：未逐帧对照客户端播放；花瓣循环首尾不闭合（数据本身）；ANM 第四轨未做。证据见 `Docs/NEXT-SESSION.md` 第 549 节。

**复刻修正（LXJ-508，2026-12-17 实测）**：owner「人物创建这块复刻程度很差的」：① 预览角色从 A 聚落墙外
`(2000,-2750,0)` 移到 103 A 聚落客栈大厅过道 `(3160,-1880,0)`（背后长桌长凳/酒坛/木柱灯笼/红格墙/楼梯，探针
`lxj508_probe` 选定），PIE 固定机位改 `OrbitYaw=0 / OrbitPitch=-6`、`ALXJCharMakePawn::SetCharacterYaw(-90)` 面向
镜头，编辑器视角同步 `CAMERA_EYE=(2624,-1853,156)`/`CAMERA_TARGET=(3160,-1850,96)`；② `build_creation_parts.assign_materials`
接入 `build_character.TEXTURE_OVERRIDES`，`SK_CreationBase` 23250→`M_Char_sm_dress02_push`（青绿腰带蓝衣）、
27250→`M_Char_m_foots_push`（深色布靴），`charmake_scene_check.py` 增加 base 材质槽断言（`base_slots=6`）。
`CHARMAKE_SCENE: PASS failures=0`、`CHARMAKE_PANEL: PASS failures=0`，PIE 截图 `Saved/Screenshots/LXJ508_charmake_pie.png`
（角色在客栈大厅、青绿腰带蓝衣 + 深色靴、面向镜头居中偏左、面板/登录条不变）。盲区：无原作截图 4 逐像素对照；103 arch
无屋顶；裤腿在 sm_dress02 下仍偏白（UV 未修）；预览无手持武器；女性 base 未改；字体/助手未做。证据见第 550 节。

**创建预览默认剑（LXJ-509，2026-12-17 实测）**：`LXJFrontEndModes.cpp` 在两性创建 base 上各建 `CreationWeapon`
静态网格组件（`SM_PlayerSword` + `M_Char_gum2`/`_nospec`），`AttachToComponent(BasePose, KeepRelativeTransform, "Bone_R")`；
`ApplyAppearance` 调 `SetPreviewWeaponVisible(World, Sex, Weapon)`（仅当前性别且 `Weapon==0` 可见；武器 1–5 模型未导入
→ 隐藏）。六种武器固定客户端映射（ItemList col32→ModList：11210/13210/15210/17250/19210/21210 + w 版）与挂点
（剑/刀/枪 `Bone_R`、弓 `Bone_L`、拳 `Bone_R`+`_L`→`Bone_L`、暗器 `_r/_l`→`Bip01 R/L Forearm`）记入
`Docs/CHARACTER-WEAPON.md` 第 7 节。`CHARMAKE_PANEL: PASS failures=0`（含 `INFO weapon: male socket Bone_R … cancel
male=1 female=0` 与 4 处武器断言），独立探针 `LXJ509_PIE: PASS … male_visible=True female_visible=False`，截图
`Saved/Screenshots/LXJ509_charmake_sword.png`（右手持剑）。盲区：武器 1–5 未做；剑朝向未与客户端像素对照。证据见第 551 节。

**编辑器预览 stand-in 修正（LXJ-510，2026-12-17 实测）**：owner「人物角色这块还没弄好呀？」——编辑器视口里
`MX_CREATION_PREVIEW` 还是旧 `SK_Man`（1.743×）半埋在地板里。`build_preview_standin` 改用真实
`SK_CreationBase`（scale 1、`SK_CreationBasestand_gum` 存盘、按包围盒脚底落地 z=-27.64），并 spawn
`MX_CREATION_PREVIEW_SWORD`（`StaticMeshActor`，mobility→MOVABLE，`SM_PlayerSword` 挂 `Bone_R`，tag
`CreationEditorPreview`）；`SpawnPreviewCharacter` 读位置后 `SpawnLocation.Z=0` 并在 PIE 隐藏该 tag actor。
`CHARMAKE_SCENE: PASS failures=0`（63 actors，含 preview 脚底/网格/scale/剑断言）、`Capture` 编辑器窗口
`Saved/Screenshots/LXJ510_editor_window.png`（角色站立持剑）、PIE `CHARMAKE_PANEL: PASS failures=0` /
`LXJ509_PIE: PASS`、截图 `LXJ510_charmake_pie.png`。盲区：编辑器 stand-in 只有默认男、编辑器不 tick 动画（bind pose）；
服装 UV（露肩/白裤）另卡。证据见第 552 节。

**创建预览默认服装对齐参考（LXJ-511，2026-12-17 实测）**：owner 参考 `Docs/reference/charmake_front.png`/`back.png` 的
蓝色长袖及膝长袍 + 青绿腰带 + 白色侧摆 + 蓝裤 + 浅色布鞋 = 物品 **23000 轻罗衣**（`23000.mod`＋`M_MooMyung`）+ **27000 土布鞋**
（`27000.mod`＋`M_MooMyung_s`）；旧 base 的 23250 短上衣/白宽裤来自创建表隐藏衣/鞋行过期的 `dwData=24250/28250`（标签是
轻罗衣/土布鞋），且把 `m_body01`/`m_shoes01` 叠在衣服下（客户端是衣/鞋替换 Body/Foot 部件）。`creation_part_lists.py`
按标签精确同名解析 ItemList 物品、`base_parts=[衣,手,鞋]`＋`centre_part`（共享中心不变）；`export_creation_parts.py`
用 `centre_part` 取中心；`export_mod_anim_gltf.py` 的 `--u-islands` 对 23000/27000 及 w 版跳过（原始 UV 与参考一致，
且多 primitive 共用 TEXCOORD accessor 时逐岛镜像会重复翻转搅乱 UV）；两性 base 重导出并在 GUI 内重导入（男 8 槽、女 3 槽）。
编辑器 stand-in 增加默认发型/脸型 Leader Pose followers（`MX_CREATION_PREVIEW_HAIR/FACE`，tag `CreationEditorPreview`）。
`CHARMAKE_SCENE: PASS failures=0`（65 actors、base_slots=7：23000_mat1..6→`M_Char_m_moomyung_push`、27000_mat1→
`M_Char_M_MooMyung_s_push`、无 23250_/27250_ 槽）、`CHARMAKE_PANEL: PASS failures=0`、`LXJ509_PIE: PASS`；
截图 `Saved/Screenshots/LXJ511_editor_view.png`、`LXJ511_charmake_pie.png`（男）、`LXJ511_charmake_pie_female.png`（女）。
盲区：无女性官方参考图；PIE 姿态仍为剑姿（侧摆随腿展开，与站姿参考图观感不同）；预览整组左右手性与参考相反（既有
部件库导出约定，未改）；未重跑 run_tests（无 C++ 改动）。证据见第 553 节。

**【LXJ-780 修订，2027-01-01】** 上面 LXJ-511 的默认装结论已被推翻：`Docs/reference/charmake_front.png` 是游戏内角色截图而非创建界面；2026 基准参考 07/08 的创建预览是红金 KINRIN 甲+靴。创建表隐藏衣/鞋行的 dwData（24250/28250）才是客户端所穿物品：24250 → ModList[152] `23250_lod2.mod`（主网格 `M_Kinrin`，1100v/1012t，`M_kinrin.tif`；该文件另含 68t 代理 `m_kirin2`，文件序在前——`mod_inspect` 只看 meshes[0] 是过去误判来源），28250 → ModList[210] `27250.mod`（`M_kirin_s`，`M_kinrin_s.tif`）；女 `w23250_lod2.mod`/`w27250.mod`（`w_kirin.tif`/`w_kirin_s.tif`）。`Tools/creation_part_lists.py` 改为信任 dwData、`model_for` 不剥 `_lodN`；`build_character.TEXTURE_OVERRIDES` 清空；两性 base 重导出/重导入（5 槽：23250_lod2_mat0/1、m_hand01_mat1、27250_mat1/0；女 w23250_lod2_mat0/1、w_hand01_mat1、w27250_mat1/0）；`charmake_scene_check` BASE_SLOT_PLAN 更新并新增女 base 槽位检查；`creation_motions_check` BASE_MODS=23250_lod2/w23250_lod2、cloth_bones_used 取全部网格并集（12/15 骨）。报告 `Docs/reports/LXJ-780-charmake-default-outfit-kinrin.md`。

**创建预览左右手性根因修正（LXJ-512，2026-12-17 实测）**：UE 显示整组为源数据镜像（左手 `.mod` → 右 glTF → 左手
UE 转换；PIE 探针 `Bone38` 在相机右向反侧，旧 `--u-islands` 只镜像贴图岛）。`export_mod_anim_gltf.py` 新增
`mirror_gltf_x`（S=diag(-1,1,1) 反射 POSITION/NORMAL/绕序/节点 TRS/动画轨道/IBM 共轭）与 `--mirror-x` /
`--no-part-mirror`；`export_creation_parts.py` 全部部件原始 UV + `--mirror-x --no-part-mirror`；34 部件重导出，
GUI 关闭时 `Tools/import_creation_libraries.sh`（新增 `Tools/import_creation_male.py`，两性全库各一次 commandlet）
重导，`build_creation_parts.py` 导入后清除 Interchange PhysicsAsset 引用（女性 base 包围盒 253→149，修 PIE 黑屏）；
同一关闭窗口 `build_all.sh --skip-level` 把 Live-Coding-only C++ 落盘。`CHARMAKE_SCENE: PASS failures=0`（65 actors、
base_slots=7、stand-in feet 48.85）、`CHARMAKE_PANEL: PASS`、`LXJ509_PIE: PASS`、`CREATION_PARTS_LIBRARIES: PASS`；
截图 `LXJ512_charmake_pie.png`（男，斜襟/垂带与参考同侧）、`LXJ512_charmake_pie_female.png`、`LXJ512_editor_view.png`。
盲区：无女性参考图；PIE 仍剑姿（参考站姿）；场景曝光/颜色未改。证据见第 554 节。

**创建预览武器行 1–5 模型接入（LXJ-513，2026-12-17 实测）**：按客户端 `ShowWeapon` + `ItemList col32→ModList_M/W`
把 12 个模型 + 5 个材质接入 `/Game/Moxiang/Skeletal/CharMakeWeapons`（`export_creation_weapons.py` X 镜像导出 →
`build_creation_weapons.py` 官方 Interchange 导入 + 材质槽：拳 `13210/w13210` 两前臂护腕 Skeletal follower（Leader
Pose；95/96 骨，Interchange 丢弃男性第二根骨、骨名净化为 `Bip01-R-Forearm`）、刀 `15210/w15210`→`Bone_R`、枪
`17250/w_17250`→`Bone_R`、弓 `19210/w19210`→`Bone_L`、暗器 `21210_r/_l` 与 `w21210_r/_l`→`Bip01-R/L-Forearm`；
材质按源材质块 `flag&0x100` two_sided、`fShineStrength==0` → Specular 0；`LXJFrontEndModes.cpp` 6 个静态件按行
显隐 + 拳 follower + 调试命令 `LingXuJie.CharMakeWeapon`；相机取景/落地/缩放改用 base 骨骼网格 `CalcBounds`
（挂满武器组件后 `AActor::GetActorBounds` 会算进未显示的长武器）。`CREATION_WEAPONS_EXPORT: PASS (12/12)`、
`CREATION_WEAPONS_BUILD: PASS (12/12)`、`CREATION_WEAPONS: PASS meshes=12 materials=5`、`CREATION_WEAPONS_PIE: PASS
rows=12 sexes=2 problems=0`、`CHARMAKE_PANEL: PASS failures=0`（`INFO weapons: static=12/12 followers=2/2 rows 0-5 both
sexes`）；截图 `LXJ513_pie_{sword,kwon,do,chang,gung,amki}.png` + 女性 `LXJ513_pie_female_{kwon,do,amki}.png`。盲区：无
客户端对照图；拳 `_L` 缺失改 Leader Pose；shine 只做 0/非 0；女性剑仍 `SM_PlayerSword`；拳/弓站姿根骨抬高使固定机位
下拳姿头顶触顶；C++ 只走 Live Coding（磁盘模块 17:27）。证据见第 555 节。

**创建界面助手「香香」+ 武器提示气泡（LXJ-514，2026-12-17 实测，可解码部分）**：`Tools/prepare_helper_ui.py` 解码固定客户端
`Image/2D/helper.tif`（512×128 RGBA，6 帧 60×80；`image_path.bin` index 22）、`InterfaceScript/Helper.bin`（`$HELPER`：
`#SCREENBASE 4 #OFFSET 10 116 #HELPERINFO 10 500 60 80 5000`、6× `#ADDSPRITE 22 rect 100`）、`InterfaceScript/34.bin`
（`$HELPERSPEECHDLG`：225×391、左中锚 offset (10,-50)、`#ACTIVE 0`、9 片气球 + 尾 + 13×13 关闭按钮三态）、
`HelperSpeech_List.bin`（150 页 `#DIALOGUE n`）+ `char_make_options.tsv` 武器 `dwHelperData` 2,4,3,5,6,7 →
`Assets/UI/char_make/T_HelperSprite.png`（512×128）、`T_HelperBalloon.png`（33×33 9-slice，由 1.tif 的 9 片 1px 切片折叠，
防双线性滤波洗成半透明）、`helper_ui.json`；`Tools/build_helper_ui.py` 官方导入 `/Game/UI/CharMake/T_HelperSprite`、
`T_HelperBalloon`。`LXJCreationWidget`（类布局变化 → UBT + 重启，module 18:41:06）加 `HelperSprite`（左中锚 (10,116)，
NativeTick 100ms/帧）、`HelperSpeech`（初始 Collapsed；Box brush 气球 + 尾 + 文字区(留空) + 关闭按钮）、CE_WEAPON 语义
（`StepChoice`/`SetSelection` 改武器且页空 → 打开该武器页；已开不换页；关闭/Reset 隐藏）。`HELPER_UI_PREPARE: PASS`、
`HELPER_UI_TEXTURE: PASS (2 texture(s))`、`CHARMAKE_PANEL: PASS failures=0 | INFO helper: sprite=1 initial_hidden=1
weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5`；截图 `LXJ514_pie_helper.png`、
`LXJ514_pie_helper_speech.png`、`LXJ514_pie_helper_closed.png`。盲区：**气泡文字为空**（`Helper_Msg.bin` base 15042016
未知密钥 blocked，不编造）；锚/尾/关闭按钮位置与 `5000`/respect 语义为数值推断，无原作截图对照。证据见第 556 节。

**创建预览站姿动作换回角色动作表（LXJ-515，2026-12-17 实测）**：owner 反馈「太离谱了，男性角色有弄好么」——根因是创建
预览一直播放 `Titan.pak` 的 `stand_*.anm`（放大版泰坦模型动作），其对 96 骨骨架布条辅助骨 `Bone01..Bone27`（23000 长袍
22 根、w23000 21 根）的旋转键与 `.mod` 绑定局部旋转差 mean 136–141°/max 180°，长袍垂带骨链被翻折成黑色三角。
`Tools/extract_character_sources.py` 从 `Character.pak` 提取 14 个角色动作源（`m001/m004..m009`、`w001/w004..w009`），
`Tools/export_creation_parts.py` 把 base 的 7 段 clip 改为 `man.chx`/`woman.chx` 第 1 槽（`stand_default`）与第 4..9 槽
（`eMotion_Battle_Gum_Standard + 0..5` = 剑/拳/刀/枪/弓/暗器：`stand_gum/kwon/do/chang/gung/amki`），
`Tools/export_mod_anim_gltf.py` 新增 `--clip-names` 保持 `SK_CreationBase<stand_*>` 资产名；两性 base 重导 + GUI 重导
（几何/骨架/IBM/材质未变，仅动画变）；`Tools/creation_motions_check.py` 门禁（14 源 sha、man.chx/woman.chx 槽位、布条骨
全键角差 ≤60°：旧导出 FAIL 14 条 175.7–180°，新导出 PASS 26.0/43.8°）。`CHARMAKE_SCENE: PASS failures=0`
（重跑 `build_creation_scene.py` 后 stand-in feet -96.87→actor z 96.87——新站姿根骨偏移不同，按新包围盒落地）、
`CHARMAKE_PANEL: PASS failures=0`、`CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；浮窗 PIE 截图
`LXJ515_pie_male_sword.png`（男性长袍垂到膝、无黑三角，剑姿 m004）、`LXJ515_pie_male_{kwon,do,chang,gung,amki}.png`
（拳抱拳架、刀垂臂、枪扛肩、弓、暗器掷姿）、`LXJ515_pie_female_sword.png`、编辑器 `LXJ515_editor_view.png`。
盲区：`eMotion_Battle_Gum_Standard` 的枚举数值未从客户端源码取得（4..9 槽由 man.chx 排法 + 姿态语义 + 布条骨一致性推出，
无原作创建界面截图对照）；世界角色 `SK_Character_Stand` 的旧 Titan `stand_default` 未动。证据见第 557 节。

### CREATE-004：男女外观与武器动作

- 开工前在研究区收齐女性身体、8 发型、8 脸型及 6 类武器动作的资料表，未核实的条目标 `⚠️`。
- 分部件网格继续走 Leader Pose；武器按原作 socket 与动作规则接入，不手写平行姿态系统。
- 验收：男女逐项切换无错资产、无姿态崩坏；6 类武器动作分别验证并留图。

**部分结果（LXJ-489，2026-12-16 实测）**：`creation_base` glTF 现导出 `stand_default` + 六个持械站姿
`stand_gum/stand_kwon/stand_do/stand_chang/stand_gung/stand_amki`，官方 Interchange 导入为 7 个
`SK_CreationBasestand_*` AnimSequence；`ALXJCharMakeGameMode::ApplyAppearance` 按武器行切换 base 的单节点动画
（默认剑 = `stand_gum`），并按 `(BuildScale, HeightScale, BuildScale)` 缩放 base/8 发型/8 脸型全部部件、
用包围盒补偿保持脚底世界 Z；两个滑块回调即时通知预览。PIE `CHARMAKE_PANEL: PASS failures=0` 覆盖默认姿态、
武器右到 3=枪、滑块 0.25/0.75 的缩放/脚底/17 部件、Cancel 复原；截图
`Saved/Screenshots/LXJ489_default_stance.png`、`LXJ489_stance_gung_scale.png`。证据见 `Docs/NEXT-SESSION.md` 第 530 节。

**部分结果（LXJ-490，2026-12-16 实测）**：女性创建部件库已按固定客户端表产出并官方导入
`/Game/Moxiang/Skeletal/CreationPartsW`：base `w_body01`+`w_hand01`+`w_shoes01`+`w23250`+`w27250`
（`--rig w_hair01` 重索引到 96 骨女性 rig，395 条权重、0 条回退；7 个持械站姿 clip），8 发型
`w_hair01..05/w_hair_11/w_hair_12/w_hair_13`，8 脸型 `w_face01..08`；男性发型 6–8 按 `HairList_M`
修正为 `m_hair_11/12/13` 并导入。表由 `Tools/creation_part_lists.py` 解
`man.chx/woman.chx`、`HairList/FaceList_M/W`、`ItemList`、`ModList_M/W`（CRC 校验）写入
`Assets/UI/character_creation_parts.json`。读回 `CREATION_PARTS_LIBRARIES: PASS female_parts=17
female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=27 failures=0`。证据见第 531 节。

**部分结果（LXJ-491，2026-12-16 实测）**：`L_CharMake` 现在同时预置男女两套创建部件（各 1 base + 8 发型 +
8 脸型，共 34 个 actor），用 `CreationPreviewSexM/W` 标签只显示当前性别；男性发型 6–8 改指 LXJ-490 导入的
`m_hair_11/12/13`。`ApplyAppearance` 按 sex 切换 base 可见性、按性别过滤发型/脸型可见性；两套 base 各自播放
自己的 7 个持械站姿 clip；身高/体格缩放作用于两套、按各自 base 的包围盒补偿脚底，各自脚底保持。PIE
`CHARMAKE_PANEL: PASS failures=0` 覆盖：默认男显示/女隐藏、sex 右切到侠女后女显示/男隐藏、女性
`SK_CreationBaseWstand_gum`、发型 1/2/3、脸 1/2、武器 3 后两性 `...stand_chang`、发 5–7 新资产
`SK_CreationMHair11/12/13`、两套缩放 `(1.050,0.950,1.050)` 与脚底≤0.5 cm、34 部件缩放、Cancel 复原。
真实 Slate 交互（浮窗 PIE）截图 `Saved/Screenshots/LXJ491_female_default.png`（侠女/双办甜甜/可爱/剑/缩放 1）与
`LXJ491_female_changed.png`（侠女/紫熏衣草/冷艳/弓、缩放 0.956）；女性部件已着色。最终 UBT
`Result: Succeeded`、`bash Tools/run_tests.sh` → `completed=23 failed=0 / ALL TESTS PASSED`。证据见第 532 节。
同时修掉 LXJ-490 命令台导出的 28 个 `M_Char_*` 材质缺 `used_with_skeletal_mesh`（PIE 灰模）的问题，并把这
一置位加进 `Tools/build_character.py` 的新材质路径。
**未完成**：武器模型网格/装备挂预览（原作武器行只换动作）、
站姿枚举顺序未从固定客户端源码独立复核、站姿动作时长/循环未逐帧对照。

**旋转跟随修正（LXJ-493，2026-12-16 实测）**：创建预览是每个部件一个独立 `ASkeletalMeshActor`；
此前 `ALXJCharMakePawn::ApplyCamera` 只对 base 做 `SetActorRotation`，水平拖动时 8 个发型 + 8 个脸型
留在 yaw 0（修复前探针：base 0→45、hair 0→0）。现在按 base 的 `CreationPreviewSex*` tag 把当前性别
17 个 actor 一起转到 `GetCharacterYaw()`；**不把 follower attach 到 base**（base 的 root 是为身高/体格
缩放的 `USkeletalMeshComponent`，attach 会二次缩放）。`LingXuJie.CharMakePanelCheck` 增加 rotation
断言（PIE：`yaw 330.0, sex-0 parts 17, parts off yaw 0`，复位 0.00），并加 `LingXuJie.CharMakeRotate`
调试命令；浮窗截图 `Saved/Screenshots/LXJ493_rotated.png`（发型/脸型随身体转，面板不变）。相机固定、
面板/性别/站姿/缩放/脚底逻辑未改。证据见第 534 节。

### CREATE-005：完整创建闭环

- 将合法 `FLXJCharacterDef` 经 `ULXJFlowSubsystem` 传入目标场景；处理取消、重复进入和创建失败路径。
- 姓名唯一性、持久化及服务端规则若没有原作依据或当前服务支撑，必须单列，不得用本地假成功代替。
- 验收：从进入建角到创建、进入世界、返回再进完整走通；核对跨场景数值与外观，并跑完整自动化和日志门禁。

**第一块结果（LXJ-494，2026-12-16 实测）**：在最终 UBT 模块上用**真实 Slate** 操作面板输入名字
`流转校验`、选 `sex=1 hair=2 face=1 weapon=4`、拖动身高/体格滑块到 `0.00/0.76`，点创建后日志
`INPUT: confirm ...`、`FLOW: character committed ...`、`FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)`；
选角图的 Enter 是 `ALXJSelectGameMode::Tick` 里轮询 `IsInputKeyDown`，PIE 窗口不在 OS 前台时 Win32
按住 Enter 未送达（`foreground=False`，无 SELECT 日志），因此用调试命令 `LingXuJie.SelectEnterKey` 经
`APlayerController::InputKey` + `PlayerInput::ProcessInputStack` 注入并保持 0.5 s；日志
`SELECT: enter -> world`、`FLOW: enter world with committed character: name=流转校验 sex=1 hair=2 face=1 weapon=4 height=0.00 build=0.76`、
`CHAR: applied ... -> mesh scale (1.003, 0.858, 1.003)`；世界探针 `FLOW_WORLD: map=LingXuJie`、pawn `LXJCharacter`、
`mesh=SK_Man scale=(1.003, 0.858, 1.003)`。无已提交角色时选角 Enter 被新守卫拒绝：
`SELECT: enter ignored (no committed character)`，不进入世界（`ALXJSelectGameMode::Tick` 先查 `HasCharacterDef`）。
最终 `build_all.sh --skip-level` → `Result: Succeeded`（module 21:53:48）、`run_tests.sh` → 23/0、面板检查
`CHARMAKE_PANEL: PASS failures=0`。截图 `Saved/Screenshots/LXJ494_pre_create.png`、`LXJ494_world.png`。
**边界**：世界当前是 `LingXuJie`（P0 combat test HUD），不是默认工作图 `L_ReplicaMap17`；`WorldMap()` 未改，需 owner 决定。（LXJ-586 已结：`WorldMap()` → `L_ReplicaMap17`，Shipping 已重烤并真启动到 17 图。LXJ-587 已结：世界玩家按建角 def 显示 creation base + hair/face follower + 所选武器 + 高矮胖瘦。）
世界玩家仍是合并 `SK_Man`，只有身高/体格缩放应用，性别/发型/脸型/武器没有跨场景应用（创建部件与玩家骨架不同）。
选角/登录仍是裸图/占位 HUD；取消按 `CREATION-UI-ORIGINAL.md` 仍是 ResetSelection，不返回登录；重名检查/持久化/服务端规则、
返回再进完整闭环仍未做。进入世界暴露玩家剑材质 `M_Char_gum2`/`_nospec` 缺 Nanite usage flag，已置位保存并
allowlist 一次性警告。证据见第 535 节。

**世界外观可行性 spike（LXJ-495，2026-12-16）**：在 `L_ReplicaMap17` PIE 用调试命令
`LingXuJie.WorldAppearanceSpike 1 0 0` 验证了机制——保留玩家 `SK_Man` 网格作为姿态 leader
（隐藏渲染、`AlwaysTickPoseAndRefreshBones`），把创建女性 base + `w_hair01` + `w_face01`
作为 follower 用 `SetLeaderPoseComponent` 挂到玩家网格上：3 个 follower 全部 spawn，原男网格隐藏，
剑/相机/HUD 保持，`WorldAppearanceReset` 能恢复；截图 `LXJ495_spike.png` / `LXJ495_reset.png`。
**但服装（尤其红色裙摆）因 player/create 部件骨架与 bind pose 不同而明显拉伸/错位，不能作为
可交付的世界外观**；只验证了 `sex=1 hair=0 face=0` 待机，正面/其他发型/移动未验证；本块只 Live Coding，
没有接入 `ApplyCreationDef`。下一步必须先统一/重定向骨架（或按玩家骨架重新导出创建部件），再谈跨场景外观；
当前世界外观仍是“只应用身高/体格”。证据见第 536 节。

**骨架试点（LXJ-496，2026-12-16）**：把女性 base（`w_body01/w_hand01/w_shoes01/w23250/w27250`）用
`export_mod_anim_gltf.py --rig m_body01` 重索引到玩家同源男性骨架：`rig from m_body01.mod: 96 bones
(remapped 395 weight records, 0 fell back to head)`；导入 pilot（11 个资产、8 个材质槽，材质从现有
`SK_CreationBaseW` 复制）到 `/Game/Moxiang/Skeletal/CreationWorldPilot/...`。
**结果仍失败**：PIE 用 `WorldAppearanceSpikeBase` 显示时身体严重扭曲/比例错误（`LXJ496_pilot_base.png`），
说明 `--rig` 只是按骨骼名重索引权重，不能修复女性 mesh 的 bind pose/骨架比例；不能把“0 fallback”当作
可交付。前期用同一 debug 机制测试男性 base（`sex=0`）外观与玩家默认男一致（同源 man.chx 骨架），
但女性需要女性骨架+女性动画或真正的 retarget/bind 转换。未接 `ApplyCreationDef`；pilot 资产未被引用；
下一步需先定骨架/动画方案或由 owner 决定世界外观是否不做。证据见第 537 节。

**选角占位提示与返回登录（LXJ-497，2026-12-16 实测）**：`L_CharSelect` 新增最小 UMG 占位提示
（标题“角色选择”、`角色：<name>`、`按 Enter 进入世界　按 Esc 返回登录`），`ALXJSelectGameMode` 首次 Tick
`CreateWidget` + `AddToPlayerScreen`；`Esc` 经 `ULXJFlowSubsystem::BeginLogin()` 回 `L_Login`。最终 UBT 模块
（module 22:22:51）+ `run_tests` 23/0。PIE 入口：用生产 flow API
（Python `unreal.LXJFlowSubsystem.get(world).commit_character(def)`，name=选角校验 sex=0 hair=2 face=1
height=0.35 build=0.70）触发 `FLOW: character committed` → `L_CharSelect`；`SELECT_PROMPT: has_def=1
name=选角校验`；Esc → `SELECT: escape -> login` / `FLOW: travel -> L_Login`；登录 `LingXuJie.SelectEnterKey`
→ `LOGIN: enter -> character creation` → `L_CharMake`；再 commit 后 `SelectEnterKey` → `SELECT: enter -> world`、
`FLOW: enter world with committed character: ...`、`CHAR: applied ... -> mesh scale (0.991,0.925,0.991)`；
无 def 直开选角：`SELECT_PROMPT: has_def=0 name=-`，Enter 被拒、Esc 仍回登录。截图
`LXJ497_select_prompt.png` / `LXJ497_login_return.png` / `LXJ497_charmake_again.png` /
`LXJ497_world_after_enter.png` / `LXJ497_select_no_def.png`。**偏差**：进入选角用的是生产 flow API 提交有效
def（为验证新增选角提示/返回/登录再入/Enter 世界），本次**没有**重跑真实 Slate 创建按钮；此前 LXJ-494 已在
最终模块验证真实 Slate 创建→选角。选角背景仍是裸图，登录/选角没有原作角色列表/模型预览/鼠标按钮；
登录 HUD 仍是 Canvas 占位；取消仍是 ResetSelection；世界→登录/换角色槽仍未做。证据见第 538 节。

**附加发现（LXJ-497 前置研究，未改代码）**：
- **男性非默认 hair/face 不可用（观察）**：`WorldAppearanceSpike 0 2 1` 日志
  `base=ok hair=ok face=ok followers=3 ... hidden=1`，但 `LXJ497_male_hair2_face1.png` 身体/服装正常、
  头顶无发且看不到所选脸型；非默认男性 hair/face follower 没有正确显示。此前“男性同源机制可用”只覆盖
  `hair=0 face=0`（默认外观），不能声称男性世界外观已可用。根因未查明（可能是 hair/face 子骨架与玩家 leader
  的绑定/pose 问题；创建预览是 base follower 当 leader，世界 spike 是玩家 leader 当所有 follower 的 leader）。
  未修。
- **UI 图集/字体（未找到）**：研究区 `client/Image/2D` 只有 `1–8.tif`，无 9–12；全研究区没有
  `.ttf/.otf/.fnt`；`$CHARMAKEDLG` 的 `#BASICIMAGE (0,253,0,504,389)` 页归属仍未定位。本轮没有改 UI 图集，
  创建面板仍是代码样式（暗底/细金边/默认字体）。

## 五、当前证据边界

CREATE-001 已由当前编辑器内自动化覆盖数据行数、分组、男女选组、姓名规范化、比例换算和性别重置。
CREATE-002（LXJ-488）已在 PIE 真实 UMG 控件上验证鼠标点击/拖动/输入、按钮与滑块绑定、空白名拦截、键盘 Enhanced Input，以及 `创建` → `FLOW: travel -> L_CharSelect`；
CREATE-004 的预览联动部分（LXJ-489）已在 PIE 验证 6 种持械站姿切换与身高/体格缩放（面板检查 PASS、真实 Slate 截图与日志）。
CREATE-004 的女性部件库与男性发型表修正（LXJ-490）已在编辑器中读回 17 个女性部件（7 个 base clip、材质槽全赋值）和 3 个修正后的男性发型（运行时性别显示由 LXJ-491 接上）。
CREATE-004 的运行时性别切换（LXJ-491）已在最终 UBT 模块上通过 PIE 面板检查（两性显示/发型 5–7/各自站姿/两套缩放/Cancel），并有浮窗真实 Slate 截图；女性部件已着色。
CREATE-003 的 103 场景已装进 `L_CharMake`：LXJ-492 的 A 聚落 8 组 + LXJ-504 的 B 外景 12 组 + 36 个 login 道具
+ LXJ-505 的 `103.hfl` 瓦片地面（`M_LZ_103_GroundTile`）+ 平地形（`CHARMAKE_SCENE: PASS failures=0`、PIE 面板回归 PASS）；
LXJ-506 的顶/底登录条 UI（`T_LoginBarTop/Bottom`，PIE 面板回归 PASS）；LXJ-507 的 11 个有 `.anm` 的道具
改为 SkeletalMesh + AnimSequence 循环播放（`PROP_ANIM_PIE: PASS animated=11 ... moved=11`，25 个 flower03 仍静态，
PIE 面板回归 PASS）；LXJ-508 把预览角色/固定机位移到 103 A 聚落客栈室内（背后长桌长凳/酒坛/柱子灯笼/楼梯）
并把 `SK_CreationBase` 默认服装/靴子改为 `M_Char_sm_dress02_push`/`M_Char_m_foots_push`（`CHARMAKE_SCENE`/`CHARMAKE_PANEL` PASS）；
参考截图逐项对照仍未做；相机仍固定机位。
CREATE-004 的创建预览整组旋转跟随（LXJ-493）已在 PIE 验证：`CHARMAKE_PANEL: PASS failures=0`，
报告 `INFO rotation: target yaw 330.0, sex-0 parts 17, parts off yaw 0, reset character 0.00 base 0.0`；
真实 RMB+Mouse2D 的输入映射本次未重新注入（沿用 2026-11-30 的 `INPUT: rotate drag ... -> character yaw 269`），
只测了它调用的同一个 `AddOrbitInput`。
CREATE-005 的第一块（LXJ-494）已在最终 UBT 模块上用真实 Slate 面板走 `L_CharMake` 创建 → `L_CharSelect`
→ `LingXuJie`，日志确认 `FLXJCharacterDef` 贯穿和 `CHAR: applied ... -> mesh scale (1.003, 0.858, 1.003)`，
并验证无已提交角色时选角 Enter 被拒绝；世界探针确认 `map=LingXuJie`、pawn `LXJCharacter`、`mesh=SK_Man`。
最终代码上 `bash Tools/run_tests.sh` 实测 `completed=23 failed=0 / ALL TESTS PASSED`（含 `LingXuJie.Creation.PanelState`）。
这不等于重名检查、持久化/服务端、选角/登录原作 UI、返回再进、世界外观跨场景应用、世界图切换（LingXuJie 之外）
或最终创建闭环已经验收；这些由后续块/owner 决定。

**世界玩家角色 4 条动画源换回 man.chx（LXJ-516，2026-12-17 实测）**：`SK_Man` 的 `stand_default`/`walk_default`/`run_default`
原先仍是 Titan 家族（根骨平移 -1.4 m、靠 `FEET ONCE` 落地）。`extract_character_sources.py` 加 `m002/m003`；
`export_player_character.py` 改 `stand_default→m001`、`walk_default→m002`、`run_default→m003`（`--clip-names` 保名，
`m_gum_01` 不动）→ 重导 `PLAYER_CHARACTER_EXPORT/BUILD: PASS`（glTF 仅 animations 变；AnimSequence 2.000/0.800/0.767/2.033 s）。
`L_ReplicaMap17` PIE：`PLAYER_SWORD: PASS`、`FEET ONCE delta +21.5`（旧 -104.6）、`CLIP -> Run/Sword/Stand` 切换、
截图 `LXJ516_player_{stand,run,sword}.png`；`StopPIE` 后重开 `L_CharMake` 并把相机设回创建机位、`CHARMAKE_SCENE: PASS
failures=0`。盲区：第 2/3 槽语义由步态实测推出；世界外观仍未应用。证据见第 558 节。

**创建预览静态武器网格改挂点骨局部空间（LXJ-517，2026-12-17 实测）**：owner「男性的体型有点像女性」→ 实测创建男装配
无混入女性（男部件/男 96 骨/168.8 cm/缩放 1.0），观感来自 `m004` 侧转站姿 + 剑挂点错位。静态武器 `.mod` 的
`node_matrix` = 所挂手/前臂骨绑定矩阵，客户端公式 `raw × inv(node_matrix) × 骨 result`；旧导出忽略 `node_matrix`、顶点
均值居中（UE 握点离手 30 cm、偏转 ~90°）。`replica_model_gltf.build_model(bone_local=True)` + `export_creation_weapons.py`
静态件改骨局部并加男性剑 `11210 → SM_CreationWeaponSwordM`（13 件，`--check` bone_local 断言）；`build_creation_weapons.py`
加 `gum2` 两块材质（按 shine 选）；`LXJFrontEndModes.cpp` row 0 男剑换新资产（女仍 `SM_PlayerSword`）；commandlet 重导
13 件（`CREATION_WEAPONS_BUILD: PASS (13/13)`）+ UBT 真编（Live Coding 不 patch 静态表数据）；`CREATION_WEAPONS: PASS
meshes=13 materials=7 problems=0`、`CREATION_WEAPONS_PIE: PASS`、截图 `LXJ517_charmake_male_sword.png`（剑尖朝右上，
与离线客户端公式同向）。盲区：世界玩家 `SM_PlayerSword` 仍旧模型空间网格、女 row 0 未换。证据见第 559 节。

**创建预览发型/脸型贴图变体修正（LXJ-518，2026-12-17 实测）**：owner「眼睛好像没有，头发好像没对」→ 同 stem 的 `.tif`/`.dds`
是两张不同图，mod 材质块扩展名才是权威：`.tif` 用 tif 图并 V 翻转（脸、hair03、w_hair01/03、w_hair_13），`.tga` 用 dds 图不翻转
（hair01/02/04/05/_11..13、w_hair02/04/05…、m_hands）。旧 `texture_source` 不看扩展名 + 旧缓存 → T_m_hair01 平涂、T_m_face01
无眼。`build_character.texture_variant/ensure_texture(ext)` + 导入戳重导 + `build_creation_parts --materials-only` + commandlet
`import_creation_textures.sh`（34/34，幂等）+ `creation_textures_check.py`（PASS faces=15 hair=16 skipped=1）；PIE 截图
`LXJ518_charmake_male.png` 眼睛可见、发丝正确。证据见第 560 节。

**创建预览女性剑 `w11210` 骨局部镜像导入（LXJ-520，2026-12-18 实测）**：创建武器行 0 女件由共享男剑 `SM_PlayerSword` 换成女性源
`w11210` 的骨局部镜像网格 `SM_CreationWeaponSwordW`（`export_creation_weapons.py` 14 件，`LXJFrontEndModes.cpp` row 0 女路径、
`LXJCreationWidget.cpp` 期望、`creation_weapons_check.py` 14 网格/PIE 女 row0）；commandlet `CREATION_WEAPONS_BUILD: PASS (14/14)`
两遍 + UBT 模块 13:44:50；编辑器 `CREATION_WEAPONS: PASS meshes=14 materials=7`、浮窗 PIE `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2`、
`CHARMAKE_PANEL: PASS failures=0`；截图 `LXJ520_charmake_female_sword.png`（侠女绿袍右手持 w11210）。盲区：无原作女性创建界面截图；
w11210 `node_matrix` 与女性骨绑定不等（按客户端公式原样，握持只做 PIE 人工确认）。证据见第 562 节。

**选角面板原版 UMG（LXJ-521，2026-12-18 实测）**：`L_CharSelect` 占位提示换成 `CharSelectDlg.bin` 解码的原版面板（197×345 右下锚、
底图/按钮三态 atlas `T_CharMakeAtlas`、标题/标签 选择角色、5 角色槽、创建角色/删除角色/连接/注销；文本 id 171/27/26/28/29/30）；
`Tools/prepare_char_select_ui.py` 解码校验；`LXJSelectWidget` 接现有 Flow（创建→StartCharMake、连接→EnterWorld（仅在有 def 时）、
注销→BeginLogin；删除与槽 1–4 禁用不假成功；槽 0 = 已提交角色名）；`LingXuJie.SelectPanelCheck` +
`Tools/select_panel_check.py`；`run_tests.sh` 23/0；浮窗 PIE 有/无 def 检查 + SlateInspector 真实点击四种按钮日志 + 截图
`LXJ521_select_panel.png`/`LXJ521_select_nodef.png`。盲区：选角场景 97 背景未建（仍空图+日光）、无多角色/删除/持久化、静态图与
标签语义未核实、`#MOVEABLE 1` 拖动/按钮音效未做。证据见第 563 节。

**登录面板数据落盘（LXJ-522，2026-12-18 实测）**：固定客户端 `Image/InterfaceScript/IDDlg.bin`（sha `4e6cbd94…`、decoded sha
`e5531d5d…`）与 `Image/image_msg.bin` 解码落盘为 `Assets/UI/char_login/IDDlg.decoded.txt` + `char_login_layout.json`
（`Tools/prepare_login_ui.py`，`--check` 可复算；`CHAR_LOGIN_UI_PREPARE: PASS`），独立探针 `Saved/scratch/lxj522_verify.py`
`LOGIN_UI_VERIFY: PASS`；含 `$DLG MT_LOGINDLG 197×150`、标题 连接、标签 账号/密码、2 输入框（密码 `#SECRET 1`）、按钮 登录/取消
及三态 atlas 矩形。盲区：`#SCREENBASE 5` 居中锚为数值推断；不含 UI（LXJ-523 做 `ULXJLoginWidget`）；无真实账号认证/服务器/退出流程。
证据见第 564 节。

**登录面板原版 UMG（LXJ-523，2026-12-18 实测）**：`L_Login` 的 Canvas 占位 HUD 换成 `IDDlg.bin` 解码的原版登录面板 `ULXJLoginWidget`
（197×150 居中锚 `(0.5,0.5)` pos `(0,-30)`、`T_CharMakeAtlas` 底图 `(702,0)-(899,150)`、标题 连接、标签 账号/密码、2 个 `UEditableTextBox`
（密码 `SetIsPassword(true)`）、按钮 登录 `(37,114,56,19)` → 现有 `StartCharMake()`、取消禁用）；`ALXJLoginGameMode` Tick 创建 widget、
保留 `LOGIN: HUD up` 与 Enter 路径；`LingXuJie.LoginPanelCheck` + `Tools/login_panel_check.py`；`build_all.sh --skip-level` `Result: Succeeded`
（module 14:47:15）、`run_tests.sh` 23/0、浮窗 PIE `LOGIN_PANEL: PASS failures=0`、SlateInspector Snapshot 文本/输入框/按钮、真实 Click 登录
→ `FLOW: travel -> L_CharMake`、`SelectEnterKey` Enter 路径同、截图 `LXJ523_login_panel.png`、`CHARMAKE_SCENE: PASS`、机位恢复。顺带修正
`LXJSelectWidget.cpp` unity 辅助名冲突（L103）与 `L_CharMake` 预存在动画道具 MIC usage 警告 allowlist（清理待办）。盲区：居中锚为数值推断；
无真实账号认证/服务器/退出流程；`#MOVEABLE`/`#EDITSIZE`/音效未做；无原作截图对照；未打包。证据见第 565 节。

**L_CharMake 动画道具 MIC usage 清理（LXJ-524，2026-12-18 实测）**：7 个 `M_LZ_103_PROP_*` 是 `MaterialInstanceConstant`，用官方
`UMaterialEditingLibrary.SetMaterialUsageOverride(MIC, MATUSAGE_SKELETAL_MESH, true, true)` + `save_loaded_asset` 补 SkeletalMesh usage
（不是 `set_editor_property("used_with_skeletal_mesh")`——MIC 无此属性，L104）；新增 `Tools/fix_creation_prop_material_usage.py/.sh`
（commandlet `PASS assets=7 missing_before=7 changed=7 problems=0`，编辑器二跑 `0/0`）；`Tools/build_creation_scene.py::ensure_skeletal_usage`
在 `prop_material_for` 已存在/新建分支置位；新日志会话 PIE `L_Login→L_CharMake` 无 usage/recompile 警告；删除 LXJ-523 的 15 条 allowlist
后 `log_scan RESULT 0`；`CHARMAKE_SCENE: PASS`、机位恢复 2624,-1853,156。盲区：`prop_material_for` 新建分支未整场景实跑；无道具外观
逐像素对照；未跑测试/打包。证据见第 566 节。

**三面板标题栏拖动（LXJ-525，2026-12-18 实测）**：三个 `$DLG` 的 `#MOVEABLE 1` + `#CAPTIONRECT 0 0 W 19` 落地：新增
`Source/LingXuJie/LXJDialogDrag.h` 共享 helper；`ULXJCreationWidget`/`ULXJSelectWidget`/`ULXJLoginWidget` 各在标题区加透明
`UImage` 热区（`CreationDialogDrag`/`SelectDialogDrag`/`LoginDialogDrag`，`(0,0,W,19)`）并覆盖 `NativeOnMouseButtonDown/Move/Up`
（`CaptureMouse(TakeWidget())`、`CanvasPanelSlot::SetPosition` 夹在视口内、`ReleaseMouseCapture()`，日志 `panel drag start/end pos`）。
一次 sanctioned close → `build_all.sh --skip-level` 首次 C2039（`GetWidgetFromName` 在 UUserWidget，L105）→ 修正 `Result: Succeeded`
（module 15:20:00）、`run_tests.sh` 23/0、重启后浮窗 PIE：三面板拖动前 `LOGIN_PANEL/SELECT_PANEL/CHARMAKE_PANEL` 全 PASS；官方
`SlateInspectorToolset.Drag` 拖标题热区：Login `(0,-30)→(0,35.5)`、Select `(-15,-90)→(-15,0)`（夹取）、Creation
`(-15,-90)→(-15,0)`（夹取），Snapshot 位置对应移动；截图 `LXJ525_login_dragged.png`、`LXJ525_charmake_dragged.png`；`L_CharMake`
机位 `2624,-1853,156` 恢复、`CHARMAKE_SCENE: PASS`。盲区：仅标题 19px 起拖与视口夹取为 `#CAPTIONRECT`/`#MOVEABLE 1` 推断；
无位置持久化/指针样式/音效/原作截图对照；未打包。证据见第 567 节。

**选角角色出场（LXJ-539，2026-12-18 实测）**：`L_CharSelect` PIE 时，`ALXJSelectGameMode::Tick` 首帧按 `ULXJFlowSubsystem` 已提交的
`FLXJCharacterDef`（选角面板槽 0）在 97 圆台中心 `(12575.63,-11980.05,0.29)` 生成创建角色（`SK_CreationBase[W]` + 所选发型/脸型
Leader Pose follower + 所选武器行静态件/拳 follower、`stand_default` clip、身高/体格缩放、0.3 s 落地、面向场景相机）；无 def 空舞台。
角色材质按固定渲染器 VL 环境因子（L117/L118）用运行时 MID（父 `M_LZ_97_OBJ_Baked`、`BaseTex`=原槽材质贴图、`Factor` 0.1255）；
`M_LZ_97_OBJ_Baked` 补 `used_with_skeletal_mesh` + `used_with_nanite`。读回 `LingXuJie.SelectCharCheck` + `Tools/select_char_check.py`：
无 def PASS、男剑/女拳（含拳 follower）/男暗器（两静态件）三套 def 全 PASS（`SELECT_CHAR: PASS actors=3|4 … feet≈0.29 yaw=189.6
materials=…`），面板与 97 动画回归 PASS，截图 `LXJ539_select_char_pie.png` / `_close.png` / 女版两张；编辑器关卡仍 38 actor 无灯。
过程：Live Coding 首次失败于 unity 重编暴露 `LXJLoginWidget.cpp` 局部 `Back` 遮蔽 `LXJHUD.cpp` 匿名命名空间 `Back`（C4459）→ 改名
`BackImage`；修复前一次 PIE 产生 1 条 Nanite usage 警告已补 flag（1 条 allowlist 记录旧行）。盲区：无主 exe → 角色亮度仅固定渲染器
默认环境光（未证实客户端是否另开方向光，画面很暗）；站位/朝向/`stand_default`/武器显示为固定数据+机制推断；只做槽 0，多角色/持久化/
近景机位/世界外观未做。证据见第 581 节。

**选角场景 97 资料落盘（LXJ-526，2026-12-18 实测）**：固定客户端 `extracted/Map/97.map`（sha `028f38f3…`，19 对象：star_001×9、
fire×8、titan×1、wood_lamp×1；无 HFL、0 灯、0 触发、0 区，BOX `(0,-71.05,0)-(18574.96,3802.32,17298.15)`）、`97.stm`（18 材质槽）、
`97_bg.mod`（32 mesh、10611 顶点含 4 个 -431602080 哨兵、有效 10607v / 11059tri、18 材质）、4 组放置模型 `.chr/.mod/.anm` 17 源文件哈希
冻结 → `Tools/prepare_select_scene97.py` 写 `Assets/Map/scene97/97.map.decoded.txt` + `97_scene_layout.json`，`--check` 复算 PASS
（`SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)`）；
核对项目已有 `97_arch.json` 18 组/10607v/11059tri 与 18/18 贴图存在。盲区：无运行时/灯光/相机验证；`rotation_4`/vcl/STM 节点语义
未证；场景搭建与放置模型未做；无原作截图对照。证据见第 568 节。

**选角场景 97 静态建筑（LXJ-527，2026-12-18 实测）**：`Tools/build_select_scene97.py/.sh`（官方 commandlet）按 `97_arch.json` 18 组导入
`T_LZ_97_ARCH_*` 贴图 / `SM_LZ_97_ARCH_*` 网格 / `M_LZ_97_ARCH_*` MIC，并在 `L_CharSelect` 摆 18 个 `MX_LZ_97_ARCH_*` StaticMeshActor +
`Sun/SkyLight/SkyAtmosphere/HeightFog` + `SelectScene97Camera`（AutoActivateForPlayer PLAYER0）；`L_CharSelect` 保持 `LXJSelectGameMode`、23 actor。
命令 `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 mode=True actors=23 saved=True)`（15:47:12）；
面板检查 `SELECT_PANEL: PASS failures=0`；`Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0`（组件材质 override 读回 L106）；
浮窗 PIE 截图 `Saved/Screenshots/LXJ527_select_scene97.png`（洞穴苔壁/Titan 双像/王座/地板，偏暗后 SkyLight 2.5+无阴影重摆）；`log_scan RESULT 0`、
`preflight ready`。盲区：灯光/机位为推断（97.map 无灯无 HFL/无相机）；19 个 97.map 对象未放置；贴图色彩/朝向与 masked 未逐像素/逐 alpha 证；
未碰撞/打包。证据见第 569 节。

**选角场景 97 放置对象数据落盘（LXJ-528，2026-12-18 实测）**：`Tools/prepare_select_scene97_objects.py` 冻结 `97.map` + 4 组
`.chr/.mod/.anm` 13 源哈希，复用项目 `export_mod_gltf.build_gltf`/`prepare_103_props.parse_mod_objects` 导出 4 个静态 glTF 到
`Assets/Moxiang/ue_import/select_scene97/`：`fire` 4v/2tri（1 材质）、`star_001` 20v/10tri（1）、`wood_lamp01` 697v/62tri（22 prim / 4 材质）、
`97_titan_mang` 316v/208tri（2 prim / 1 材质）；写 `Assets/Map/scene97/97_objects_layout.json`（模型 stats/材质/6 PNG 存在/ANM track 元数据/
19 条 placement raw + 建议 UE 变换）。`--check` → `SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: fire 4v/2tri, star_001 20v/10tri,
wood_lamp01 697v/62tri, 97_titan_mang 316v/208tri; 19 placements; 6 textures present)`；独立探针 `Saved/scratch/lxj528_verify_objects.py` PASS
（发现并修正 texture_stem 小写/PNG 大小写匹配，L107）。盲区：无 `.anm` 动画导出（仅元数据）；未导入/摆入 `L_CharSelect`；负 scale/旋转语义与
建议变换未场景验证；无原作截图对照；未打包。证据见第 570 节。


**选角场景 97 放置对象导入与摆放（LXJ-529，2026-12-18 实测）**：`Tools/build_select_scene97.py` + `Tools/select_scene97_check.py`
扩展：官方 commandlet 经 Interchange 导入 4 个静态 glTF（`SM_LZ_97_OBJ_FIRE/STAR_001/WOOD_LAMP01/97_TITAN_MANG`）、6 张纹理
`T_LZ_97_OBJ_*` 与 6 个 `M_LZ_97_OBJ_*` MIC（槽名 `skull_flame01/star_001/dg_lamp04/lamp_wood2/lamp_wood/titana_v3_c`），按
`97_objects_layout.json` 19 条 `proposed` 摆 `MX_LZ_97_OBJ_<MODEL>_L<line>`（location/scale/yaw/cast_shadow 对账），`L_CharSelect`
42 actors（18 arch + 19 obj + 4 灯 + 相机）。首轮截图发现 fire/star 为黑底方块：按 MOD 材质 flag 0x104（火/星）与 PNG RGBA 黑底 +
map17 已验收火焰，新增 `M_LZ_97_OBJ_Additive`（Unlit+Additive+TwoSided，`BaseTex RGB→Emissive`）并把两个 MIC 换父；`SKULL_FLAME01`/
`STAR_001` additive，`TITANA_V3_C` masked，灯木 3 张 opaque；编辑器内重摆后火苗/星点可见、黑块消失。命令 `SELECT_SCENE97_BUILD: PASS
(arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42
saved=True)`；`Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`；浮窗 PIE
`SELECT_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ529_select_scene97_objects.png`（1,218,215 B）。盲区：静态 bind pose、fire
单帧无序列帧、wood_lamp01/东侧 fire 画外、additive 母材质无 SubUV/底边淡出/倍率参数、灯光机位仍推断、无原作截图对照、未打包。证据见第 571 节。


**选角场景 97 fire 卡材质细化（LXJ-530，2026-12-18 实测）**：`Tools/build_select_scene97.py` 新建母材质 `M_LZ_97_OBJ_FireCard`
（Additive/Unlit/TwoSided/`disable_depth_test`、`ScalarParameter Phase`、`BaseTex` 参数化采样；`TextureCoordinate → (uv - fire.gltf
TEXCOORD_0 实测 min)/span` 把原 MOD UV 子区 u 0.004037..0.243977 v 0.003439..0.494544 重映射到 0..1；4×2@30fps SubUV；RGB×1.6；
底边 6% 淡出 `saturate((1-v')/0.06)`；数值同 map17 已验收 `M_Map17_Fire`/`replica_map_fx.VISUAL["fire"]`），新建 MIC
`M_LZ_97_OBJ_FIRE`（BaseTex=`T_LZ_97_OBJ_SKULL_FLAME01`）仅绑 `fire` 模型槽；`wood_lamp01` 火槽保持 `M_LZ_97_OBJ_SKULL_FLAME01`
（全 0..1 UV 锥体，不能共用子区重映射）；其它对象/arch/灯/相机/42 actors 不变；`Tools/select_scene97_check.py` 增 `M_LZ_97_OBJ_FireCard`
属性/Phase/UV 常量（独立从 fire.gltf 计算）/`M_LZ_97_OBJ_FIRE` 父级与 BaseTex/`fire` 槽预期 `M_LZ_97_OBJ_FIRE`。命令
`SELECT_SCENE97_BUILD: PASS (… objects=19/19 … actors=42 saved=True)`；`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 …
actors=42`；浮窗 PIE 两次截图 `LXJ530_select_scene97_fire.png`/`LXJ530_fire_a.png`/`LXJ530_fire_b.png`（裁剪火区哈希不同、火苗形状不同，
SubUV 在动）；`SELECT_PANEL: PASS failures=0`；`log_scan RESULT 0`、`preflight ready`。盲区：非解码 fire.anm；8 个 fire 共享同一 MIC
同步跳动（无逐 actor Phase）；wood_lamp01 火槽静态；star/titan 动画未做；无原作截图对照；未打包。证据见第 572 节。


**选角场景 97 动画数据落盘（LXJ-531，2026-12-18 实测）**：新增 `Tools/prepare_select_scene97_anim.py`（纯 stdlib，复用
`Tools/prepare_103_prop_anim.py::build_model/verify_bind_geometry`，LXJ-507 管线），冻结固定客户端 4 源哈希（与 `97_objects_layout.json`
一致）导出 2 个 skinned glTF 2.0 到 `Assets/Moxiang/ue_import/select_scene97/`：`star_001_anim.gltf`（Root+5 网格对象 joint，
5 条 translation ×599 keys，599f/30fps/19.9333s，20v/10tri/5prim，闭合 0.0006–0.0028 m，最大位移 3.96–9.04 m）、
`97_titan_mang_anim.gltf`（Root+10 骨，1 蒙皮 mesh 158v/208tri/2prim，6 条 rotation ×85 keys，85f/30fps/2.8s，闭合 0.32–6.23°，
最大摆幅 1.39–29.16°）；写 `Assets/Map/scene97/97_anim_layout.json`（stats/通道闭合与位移/10 animated placements + 9 static）。
绑定姿态与静态导出器及 LXJ-528 落盘静态 glTF 逐顶点误差 0.0。`--check` → `SELECT_SCENE97_ANIM_PREPARE: PASS (2 models: …;
10 animated placements; bind geometry == static)`；独立探针 `Saved/scratch/lxj531_verify_anim.py` → `SELECT_SCENE97_ANIM_VERIFY:
PASS (2 glTF: star_001 5ch/599f/19.9333s, 97_titan_mang 6ch/85f/2.8s; bind geometry == static; 10 animated placements)`；`log_scan
RESULT 0`、`preflight ready`。盲区：未导入/播放（下一卡）；未逐帧对照原作；titan 循环闭合最大 6.23°；fire/wood_lamp morph/UV 轨未做；
未打包。证据见第 573 节。


**选角场景 97 动画导入与播放（LXJ-532，2026-12-18 实测）**：`Tools/build_select_scene97.py` 经 Interchange 导入 2 个 `*_anim.gltf` →
`/Game/Moxiang/Skeletal/SelectScene97/<stem>_anim/<stem>_anim/SkeletalMeshes/SK_LZ_97_OBJ_{STAR_001,97_TITAN_MANG}_ANIM{,_Anim,_Skeleton,
_PhysicsAsset}`（10 资产），骨骼槽绑 `M_LZ_97_OBJ_STAR_001`/`M_LZ_97_OBJ_TITANA_V3_C`，两 MIC 补 `MATUSAGE_SKELETAL_MESH` override；
10 个 animated placements（titan L13、star L22–L30）用 `SkeletalMeshActor`（`ANIMATION_SINGLE_NODE` + `AnimationData` looping/playing +
`SetAnimation`/`Play(true)`，同 label/变换/cast_shadow），9 个 static 不变，42 actors。**实测发现并修正 IBM 转置缺陷**：
`prepare_103_prop_anim.build_model` 的 `inverseBindMatrices` 是 row-vector 转置（标准列主序下 `W*IBM≠I`，titan 4.5–11.2/star 16–71.5），
首轮导入后 PIE 截图 titan 蓝色部件被拉成巨翼、星点错位；`Tools/prepare_select_scene97_anim.py` 导出后转置回列主序并加 `W*IBM==I` 自检
（误差 star 2.3e-7/titan 9e-8），重生成 2 glTF（74,260/34,791 B）与 `97_anim_layout.json`（7,408 B，加 `skin_bind_max_error`）；
`Saved/scratch/lxj532_verify_anim_skin.py` 独立 LBS → `SELECT_SCENE97_ANIM_SKIN_VERIFY: PASS (star_001 bind_err=2.3e-07 t0_bbox_err=0.001
max_move=9.04m; 97_titan_mang bind_err=9e-08 t0_bbox_err=0.01 max_move=0.86m)`；**LXJ-507 的 `login_flower00.gltf` 同病（err_std 4.56）
未修，列下一卡**。清掉首轮 10 个错误资产重导后：`SELECT_SCENE97_BUILD: PASS (… objects=19/19 … actors=42 saved=True)`；`SELECT_SCENE97:
PASS failures=0 | arch=18/18 objects=19/19 … actors=42`；PIE 两阶段 `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10
advancing=10 moved=10 problems=0`（dt=1.896 s；star max_dloc 234.4cm；titan 231.6cm/35.87°）；`SELECT_PANEL: PASS`；截图
`LXJ532_select_scene97_anim.png`（1,217,849 B）与 `_b.png`（1,222,507 B，sha 不同，蓝刃/星点两帧不同、外观正常）；`log_scan RESULT 0`（allowlist +1
count 4 自删重导警告）、`preflight ready`。盲区：未逐帧对照原作；star 全 actor 同步相位；占位 Materials 未删；fire/wood morph/UV 未做；未打包。
证据见第 574 节。


**LXJ-507 103 动画道具 IBM 转置修正与重导（LXJ-533，2026-12-18 实测）**：`Tools/prepare_103_prop_anim.py` 的
`inverseBindMatrices` 改为由重建后的 glTF 节点 TRS 层级求逆并按标准列主序写入（原为转置、且花瓣关节 MOD world 与分解 TRS 残差
0.054–0.159），新增 `skin_bind_max_error` 自检（≤1e-3）写入 stats；重新生成 7 个 glTF（`Saved/CharMakePropAnim/`，备份旧文件在
`Saved/scratch/lxj533_old_gltf/`），`--verify` → `PROP_ANIM: PASS models=7 animated=11 static=25`；独立探针
`Saved/scratch/lxj533_verify_prop_anim_skin.py` → `PROP_ANIM_SKIN_VERIFY: PASS (7 models: bind_err<=8.9e-07; bind_bbox_err<=1e-06 m;
old_bind_err 1.92..424)`。sanctioned close（账本 2 条）→ 删 `Content/Moxiang/Skeletal/CharMakeProps` 7 模型 38 文件 → `bash
Tools/build_charmake_scene.sh` → `CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True
problems=0)` → `EditorGuard -Action restart` + `SetupLayout.ps1`；`CHARMAKE_SCENE: PASS failures=0`（65 actors、skel_mesh_ok=7/7）；
PIE `PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11 problems=0`；`CHARMAKE_PANEL: PASS failures=0`；外景两帧
`LXJ533_exterior_a.png`/`_b.png`（稳定帧 diff 2.00% 集中在树/花/灯；目视对比旧 `LXJ507_exterior_t2.png` 树/花不再散成云雾、灯笼归位）；
恢复 `L_CharSelect` 场景机位（42 actors）；`log_scan RESULT 0`、`preflight ready`。盲区：外景目视定性；相位/速度沿用 ANM 推导；占位
Materials 未删；morph/UV 未做；未打包。证据见第 575 节。


**LXJ-534 97 选角场景数据修正（2026-12-18 实测）**：`rotation_4` 按固定 Executive 行向量 `S*R*T` 改为 `actor yaw =
(180 − degrees(angle)) % 360`（line 13 Titan 披风 `124.4231`、line 30 星 `290.0078`；其余 17 行 180 不变）并重生成
`97_objects_layout.json`；独立几何探针证实披风由身前（旧 +180，+376.3 cm）回到静态 Titan 背后（−210.1 cm、贴面中位 59.4 cm）。
新增 `Tools/prepare_select_scene97_arch.py` 从 `97.stm`+`97.vcl` 直接导出 18 组带 `COLOR_0`（烘焙顶点光，0xAARRGGBB）
的 glTF（`select_scene97_arch/`，共 788,801 B，10607v/11059tri）与清单 `97_arch_colors.json`；实测 UE 5.8 OBJ 导入会静默丢
三角形（l181 2523/3051、wall_1 888/1052 等），glTF 导入计数精确。`prepare_select_scene97_anim.py` 撤销 LXJ-532 的 IBM 转置
（接 LXJ-533 修正后的共享列主序导出）。门禁：arch `--check` PASS、独立探针 `colors==97.vcl 10607/10607` 与
`pos+uv==old OBJ 10607/10607`、yaw 探针 PASS、`log_scan RESULT 0`、`preflight ready`。下一卡 LXJ-535：UE 侧改 glTF 导入 +
烘焙光 unlit 母材质 + 披风 yaw + 机位重建 `L_CharSelect`。证据见第 576 节。


**LXJ-535 `L_CharSelect` 重建（2026-12-18 实测）**：`Tools/build_select_scene97.py` 改从 LXJ-534 的 18 个带 `COLOR_0` glTF
经官方 Interchange 导入 `SM_LZ_97_ARCH_*`（`Saved/Logs/select_scene97.log` 逐组三角数全等、合计 11059，修旧 OBJ 导入丢面），
新母材质 `M_LZ_97_ARCH_Baked`（Opaque Unlit two-sided `BaseTex×VertexColor×Gain 1.0`，18 MIC 换父）；`Gain` 试 2.0 过曝后
定 1.0，机位定 `(14100,-9600,620)→(10400,-12800,800)`（候选 `Saved/scratch/lxj534/lxj535_view_g1.png` / `lxj535_view_B.png`）。
sanctioned close + 删 46 个旧生成资产（18 SM + 18 MIC + 10 骨骼）→ `bash Tools/build_select_scene97.sh` → `SELECT_SCENE97_BUILD:
PASS (… actors=42 saved=True)`（0 Error/Warning）→ restart + SetupLayout。`select_scene97_check.py` 扩展母材质/网格三角数
11059/`has_vertex_colors`/MIC 父/相机断言 → `SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`；
PIE `SELECT_SCENE97_ANIM_PIE: PASS`（10/10）、`SELECT_PANEL: PASS`；截图 `LXJ535_select_scene97_view.png`（1,182,574 B）、
`LXJ535_select_scene97_pie.png`（1,542,684 B）：内盘 VCL 暗绿/外圈浅褐、披风在 Titan 背后、神龛/符文壁/圆地板正常；恢复
L_CharSelect 机位；`log_scan RESULT 0`、`preflight ready`。盲区：无原作截图逐像素对照；VCL 公式/Gain 推断；未打包。证据见第 577 节。


**LXJ-536 97 选角场景机位按固定数据修正（2026-12-18 实测）**：复查固定客户端发现 `fire.mod` 卡片在 client X-Y 平面
（法线 ±Z）、`97.map` 8/8 fire 行 `rotation_4=(0,1,0,0)`、`star_001.mod` 5 卡同为 X-Y 平面 → 选角相机须沿 Z 轴；
`97.stm` 墙体/屋顶只覆盖绕圆台中心 0..270°（SE 象限 280..350° 为剖面缺口），圆台 `bottom_01/02/03` 同心 →
相机改南侧看北：`(11800,-7400,900)→(11277,-12373,900)`（yaw -96.0 pitch 0.0）。`build_select_scene97.py`/
`select_scene97_check.py` 常量同步，编辑器重摆 PASS、check PASS；独立探针
`lxj536_verify_camera_evidence.py` PASS（|dot| 南→北=1.000 vs 旧对角 0.654）、编辑器读回
`lxj536_verify_fire_facing.py` PASS（8/8 fire 法线与相机前向 min |dot|=0.9945）；PIE 动画 10/10 + 面板 PASS；
截图 `LXJ536_select_scene97_view.png` / `_pie.png`：神龛火焰、圆台舞台居中、Titan 左中、蓝水晶法坛右、洞顶圆孔同框；
恢复 L_CharSelect 新机位；`log_scan RESULT 0`、`preflight ready`。盲区：精确机位/FOV 仍推断；无原作截图对照；未打包。
证据见第 578 节。

**LXJ-537 97 选角场景按固定 D3D8 固定管线重做材质光照（2026-12-18 实测）**：固定 CN 渲染器 `SS3DRendererForMuk.dll`
（PE32，imports `d3d8.dll`，4DyuchiGXRenderer，init `SetAmbientColor(0xff202020)`）→ arch 母材质 `M_LZ_97_ARCH_Baked`
改伽马空间 `pow(saturate(pow(BaseTex,1/2.2)×VertexColor.RGB×Gain 1.0),2.2)`（VLS lighting FALSE、stage0 MODULATE、stage1
DISABLE）→ 暗洞窟 + 火/水晶局部亮、符文不振眼；移除 LXJ-527 自造日光 4 件套（97.map GX_LIGHT 0）→ 38 actor、lights=0；
新增 `M_LZ_97_OBJ_Baked`（同伽马图 + Factor）并把 4 个非加法对象 MIC 从自造日光受光材质改过来：`titana_v3_c` 0.0425
（`97_titan_mang.mod` 材质 ambient 0x7a 142 面 + 0x0a 66 面，倒序映射面加权 `0.339065×32/255`）、`dg_lamp04/lamp_wood/
lamp_wood2` 0.1255（ambient 0xffffff×32/255）；fire/star/wood pf00 是 ALIGN_VIEW billboard 保持既有 additive/FireCard。
builder/check 同步改并读回伽马节点/MIC Factor；独立探针 `lxj537_verify_fixed_pipeline.py` PASS；编辑器内重摆 PASS、
check PASS（actors=38 lights=none）；PIE 动画 10/10 + 面板 PASS；截图 `LXJ537_select_scene97_view.png`（541,194 B）/
`LXJ537_select_scene97_pie.png`（794,335 B）；恢复机位；`log_scan RESULT 0`（`LogHttp:` 上限 100→300：实测本编辑器会话
MCP 调用触发离线 OpenAI chat 重试，54 min 128 条）、`preflight ready`。盲区：未反编译 CN 渲染器 VL/billboard render、
场景运行期是否覆盖 ambient/emissive/方向光未知（主 exe 缺失）；titan 两原始材质共用单 MIC 加权近似；无原作截图对照；
未改 C++/未打包。证据见第 579 节。

**LXJ-538 97 选角场景固定 CN 渲染器复核与 billboard 修正（2026-12-18 实测）**：反汇编固定 CN `SS3DRendererForMuk.dll` 核实
网格工厂（0x6400ecf0：shade3→CLM/ALIGN_VIEW 0x30→BillBoard vtable 0x6403f80c/rigid 0x100→VLS 0x6403f628/else VL 0x6403f5fc）、
三 Render（slot6：VL 0x64004450 lighting TRUE + D3DMATERIAL8 + SELF_ILLUMIN(0x80)→Emissive=Diffuse + stage0/1 MODULATE；
VLS 0x64005300 lighting FALSE + stage0 MODULATE/stage1 DISABLE；BillBoard 0x6400a2a0 lighting 不开 + stage0 MODULATE/
stage1 DISABLE + FVF 0x102 无 diffuse 白 + 原始贴图×α additive 静态）；`97.map` EFFECT(0x2) 实测 14/19 行（titan、west 4 fire、
star×8、wood）→ VL 材质 Emissive=Diffuse：`titana_v3_c` Factor 修正 0.1327（0x171717 + ambient 0x7a/0x0a × 0x20/255 面加权
0.132745）、lamps Factor 修正 1.0；`M_LZ_97_OBJ_Additive` 改伽马α图 `pow(saturate(pow(BaseTex,1/2.2)×BaseTex.A),2.2)`；
fire 槽直绑 additive MIC（静态原始 UV×α additive，不再用 LXJ-530 FireCard SubUV/1.6/fade，旧资产保留不用）。探针/构建/
读回 PASS（`SELECT_SCENE97_FIXED_PIPELINE: PASS (... effects=14/19 ... titana_v3_c factor=0.13275 ... lamps factor=1.0 ... billboard raw static texture*alpha additive)`、`SELECT_SCENE97_BUILD: PASS (… actors=38 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … lights=none … actors=38`）；PIE 动画 10/10 + 面板 PASS；截图 `LXJ538_select_scene97_view.png`（542,718 B）/`LXJ538_select_scene97_pie.png`（796,902 B）；恢复机位；`log_scan RESULT 0`、`preflight ready`。盲区：EFFECT self-illum 调用链用机制副本+固定 flags；VL 8-bit 舍入未模拟；
titan 单 MIC 加权近似；wood cone VL 加性槽与 fire UE 无 z-write 未拆；无原作截图对照；未改 C++/未打包。证据见第 580 节。

**LXJ-540 选角场景改用固定 CN2025 103 客栈室内（2026-12-18 实测）**：自查 owner「预览区场景不像要复刻的客户端场景」→ 旧 `L_CharSelect` 97
洞窟只来自台服源码 `CharSelect.cpp`（不可作依据），固定 CN2025 数据无 97→选角 证据；owner 2026-11-29 原作截图 ④创建、⑤选角均为室内（木地板/
长桌长凳/酒坛/柱子/灯笼/楼梯 = 固定 103 A 聚落客栈大厅，L_CharMake 已建好）。`Tools/build_creation_scene.py` 加 `--select` 模式（L_CharSelect +
`LXJSelectGameMode` + 103 场景 + `SelectSceneCamera` 位置 (2624,-1853,156)→(3160,-1850,96) FOV50 PLAYER0、无 preview stand-in）+ 新包装
`Tools/build_select_scene.py` + 新检查 `Tools/select_scene_check.py`；删退役 97 工具三件。`LXJFrontEndModes.cpp` 选角出生点改客栈
`SelectCharSpot()=(3160,-1880,0)`、面向相机、删 97 baked MID 覆盖（角色保留受光 `M_Char_*`）、check 改 lit 材质槽读回；Live Coding succeeded。
验证：`build_select_scene.py` → `SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)`；
`select_scene_check.py` → `SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4
camera=SelectSceneCamera(PLAYER0) actors=62`；`charmake_scene_check.py` PASS；PIE 无 def `SELECT_CHAR: PASS no_def actors=0` + `SELECT_PANEL: PASS`；
男剑 `SELECT_CHAR: PASS actors=3 … feet=-0.45 yaw=267.1 scale=(1.040,0.970,1.040) materials=12/12`；女拳 `actors=4 feet=-0.00 yaw=267.1
materials=7/7`；截图 `LXJ540_select_scene_nodef.png`、`LXJ540_select_scene_pie.png`、`LXJ540_select_scene_female.png`（103 客栈 + 受光角色 + 面板）；
恢复视口 (2624,-1853,156)、Status 62 actors/windows none；`log_scan RESULT 0`、`preflight ready`。盲区：固定 CN 主 exe 缺失，选角用 103 客栈及精确
站位/相机为 owner 原作截图 + 固定 103 数据的推断，无逐像素对照。证据见第 582 节。

**LXJ-541 选角→创建→选角往返闭环 PIE 实测（2026-12-18 实测）**：浮窗 PIE 用真实 `SlateInspectorToolset` Click/Type（未直接调 Flow）：
`L_CharSelect`（无 def）点「创建角色」→ `FLOW: travel -> L_CharMake (has character = no)`；创建面板默认态输入名字 `往返校验`、点性别›
（侠女）、武器›（拳）→ 点「创建」→ `INPUT: confirm name=往返校验 sex=1 hair=0 face=0 weapon=1 ...` → `FLOW: travel -> L_CharSelect (has character = yes)`
→ `SELECT: char spawn ... at (3160,-1880,0)`；`select_panel_check` `slot0=往返校验`；`select_char_check: PASS actors=4 ... feet=0.00 yaw=267.1
materials=7/7`。已有 def 再点「创建角色」→ `FLOW: travel -> L_CharMake (has character = yes)`，面板为默认空名字/默认选项（不预填 def；固定
主 exe 缺失无预填证据，不改语义）；输入 `二次建角`、发型›（晴空长发2）、武器››（刀）→ 创建 → `slot0=二次建角`、`SELECT_CHAR: PASS actors=3
name=二次建角 sex=0 hair=1 face=0 weapon=2 feet=-0.72 yaw=267.1 materials=11/11`（旧角色不残留）；截图 `LXJ541_create_fresh.png`、
`LXJ541_create_filled.png`、`LXJ541_create_with_existing_def.png`、`LXJ541_create_second_filled.png`、`LXJ541_select_after_create.png`、
`LXJ541_select_second.png`；StopPIE 恢复视口 (2624,-1853,156)、场景检查 PASS、`log_scan RESULT 0`（探针复用旧 w103 的 1 条警告已 allowlist）；
未改 C++/关卡/面板。证据见第 583 节（§41）。

**LXJ-542 创建界面「检测」按钮/名称校验固定证据调研 → blocked（2026-12-18 实测）**：只读核对固定 CN2025：`CharMakeNewDlg.decoded.txt`
的 `$BTN @중복체크` 有 `CMID_OverlapCheck`/`#FUNC CM_OverlapCheckBtnFunc`/`#BTNTEXT 33`，名字编辑框 `CMID_IDEDITBOX` 只有
`#EDITSIZE 100 16` 无长度字段；`image_msg.bin`（研究区 codec 只读解码）33=检测、13=可以使用的角色名称。14=不可使用的角色名称。
15=角色创建成功。16=角色创建失败。17=角色已满，不可再创建。；220 个 InterfaceScript 155 解码/65 未解码，仅 `CharMakeNewDlg.bin`
含该钩子；研究区 capability-report 指出主客户端可执行体不在安装包内 → 无 `CM_OverlapCheckBtnFunc` 实现/协议与名字规则。裁决 blocked：
不改工程、不造假检测，`Button_OverlapCheck` 保持 `SetIsEnabled(false)`；新增只读证据工具 `Tools/char_make_name_evidence.py` →
`NAME_CHECK_EVIDENCE: PASS ... edit_limit=none rules=none main_exe=absent project_button=disabled verdict=blocked`；文档 §42 与
CREATION-UI-ORIGINAL §8。未改 C++/资产/关卡。证据见第 584 节。

**LXJ-543 创建/登录面板按钮点击音效按固定 #BTNCLICKSOUND 接入（2026-12-18 实测）**：固定脚本 `CharMakeNewDlg.decoded.txt` 启用块
8 个选项箭头 `#BTNCLICKSOUND 55`（创建/取消/检测无字段）、`IDDlg.decoded.txt` OKBTN=53 / ENDBTN=54、`CharSelectDlg.decoded.txt` 无；
SoundList 55=interface\IN_Ch_up.wav、53=IN_button_OK.wav、54=IN_button_Cancel.wav → 已导入 `/Game/Replica/Audio/Loose/interface/`
SoundWave。新增只读证据工具 `Tools/frontend_button_sound_evidence.py` → `UI_SOUND_EVIDENCE: PASS make_arrows=8x55->interface\IN_Ch_up.wav
login_ok=53->interface\IN_button_OK.wav login_cancel=54->interface\IN_button_Cancel.wav make_other=0 select=0 assets=3/3`。实现只改
`.cpp`（Live Coding succeeded）：官方 `FButtonStyle::SetClickedSound(FSlateSound)`（`FSlateSound::SetResourceObject(USoundBase*)`，
`SButton.cpp:650` `FSlateApplication::PlaySound`）设置创建箭头 8 按钮=in_ch_up、登录/取消=in_button_ok/in_button_cancel，并在
`RunPanelCheck` 加读回断言；无音效按钮不改。PIE 真实 Slate：注销→L_Login（`LOGIN: click sound Button_Login = in_button_ok` /
`Button_Cancel = in_button_cancel`）→ 点登录 → L_CharMake（8 条 `CHARMAKE: click sound Button_Row* = in_ch_up`）→
`CHARMAKE_PANEL: PASS failures=0` → 点发型箭头 `INPUT: 晴空长发2`；截图 `LXJ543_login_pie.png`/`LXJ543_charmake_pie.png`；StopPIE
恢复视口 (2624,-1853,156)、场景检查 PASS、`log_scan RESULT 0`。偏差：本会话 Live Coding 后 `LingXuJie.LoginPanelCheck` 控制台派发串到
CharMake lambda（未取得 LOGIN_PANEL PASS，登录音效由构造读回日志+真实点击验证，断言待下次启动复核）；调试 `help` 误触 371 条
LogConsoleManager 警告已逐条精确 allowlist(count 1)；L123。未改资产/关卡。证据见第 585 节。

**LXJ-544 map17/103 MOD 摆件非零角 yaw 数据侧修正（2026-12-18 实测）**：按 L114 行向量 `S*R*T` 公式把两图 MOD 摆件 yaw 由
`(deg(angle)+180)%360` 改为 `(180−deg(angle))%360`；`Tools/replica_map_objects.py`（map17 121 行中 2 行 `Basic_Grass_02`
line30/31 232.1392/236.7228→127.8608/123.2772，119 行 angle=0 仍 180）、`Tools/prepare_103_props.py`（36 行中 27 行非零角变化，
如 20_horse_01 358.7628→1.2372、login_flower03 θ=-1.56 90.6186→269.3814，9 行零角仍 180）；新增 `Tools/verify_prop_yaw_maps.py`
→ `PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060 old_max_error_cm=575.910
zero_angle_rows_180=119+9 samples=792`；重生成 Saved plan：map17 `PLAN_SHA256: 885f3a93…` / `CONVERT: PASS` / `--verify`
`RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS`，103 `PROPS_PLAN: PASS models=8 materials=7 placements=36`；文档 MAP-OBJECTS-17 §3/§8/§10、
SKILL-MAP-RECON、DATA-MAP 同步；`audit_data matches FIXED_PAYLOAD_17`、`log_scan RESULT 0`、`preflight ready`。**未改 UE 关卡/资产**：
L_ReplicaMap17/L_CharMake/L_CharSelect 旧 actor 仍旧 yaw，重摆另卡；未跑 scene check。证据见第 586 节。

**LXJ-545 重摆 103 关卡应用新 yaw plan（2026-12-18 实测）**：按 LXJ-544 `Saved/CharMakeProps/plan.json`（sha `fb909ac2…`）在编辑器重建
`L_CharMake`（`cleared 65 actor(s)`、36 props、preview、`CHARMAKE_SCENE_BUILD: PASS`）与 `L_CharSelect`（`cleared 62 actor(s)`、
`SelectSceneCamera`、`SELECT_SCENE_BUILD: PASS ... camera=1 saved=True`）；`charmake_scene_check.py` `CHARMAKE_SCENE: PASS failures=0`、
`select_scene_check.py` `SELECT_SCENE: PASS failures=0 ... actors=62`；只读探针 27 行非零角读回 `LXJ545_READBACK: PASS ... changed=27/27
horse=1.2372 flower37=269.3814 flower01_20=229.2744 failures=0`（两关各一次）；截图 `LXJ545_charmake_rebuild.png`、
`LXJ545_charselect_rebuild.png`；Status L_CharSelect 62 actors camera 2624,-1853,156 windows none；`log_scan RESULT 0`。
过程偏差：`build_select_scene.py` 包装器曾泄漏 `sys.argv --select` 导致直跑 `build_creation_scene.py` 重建错关卡，且编辑器 sys.modules 缓存旧
`prepare_103_props` 把 plan 覆盖回旧 yaw → 修包装器（try/finally 还原 argv + importlib.reload 数据模块）+ 用 `Saved/scratch/lxj545_build_charmake.py`
重建并核对 plan sha/读回；`LogNavigation` allowlist 计数 8→11（会话重建次数）；L125。map17 未重摆另卡；未做 PIE 视觉对照。证据见第 587 节。

**LXJ-549 创建面板「取消」语义与已有 def 再进创建预填固定证据调研 → blocked（2026-12-18 实测）**：只读核对固定 CN2025：`CharMakeNewDlg.decoded.txt` 的取消块 `CMID_CharCancel`/`CM_CharCancelBtnFunc`/`#BTNTEXT 224`（取消）、创建块 `CMID_CharMake`/`CM_CharMakeBtnFunc`/`#BTNTEXT 50`（创建），编辑框 `CMID_IDEDITBOX` 无默认文本，`CMID_SexType` 无初始 `#TEXT`，`CMID_ManHairType` `#ACTIVE 1`/`CMID_WomanHairType` `#ACTIVE 0`，`CMID_Height`/`CMID_Width` `#GUAGECURVALUE 50`；`image_msg.bin` 1422 条 224=取消/50=创建/12=确定要删除该角色吗？（删除确认），无创建取消确认文案；全部 220 个 InterfaceScript 仅 `CharMakeNewDlg.bin` 含取消/创建钩子（155 解码）；`capability-report.md:405` 主客户端可执行体缺失。工程 `LXJCreationWidget.cpp:1054` Cancel 绑定 `OnCancelClicked`（`:679-682` 仅 `ResetSelection()`；`:417` 重置默认 `Sex=Hair=Face=Weapon=0`/`Height=Build=0.5f`/`Name.Empty()`），全文件无 `GetCharacterDef`/`HasCharacterDef` 预填入口。新增只读证据工具 `Tools/char_cancel_prefill_evidence.py` → `CANCEL_PREFILL_EVIDENCE: PASS ... verdict=blocked`。裁决 **blocked，不改行为**：取消真实语义与再进创建是否预填已提交 def 无固定实现/持久化证据，保持现状（取消=重置、再进创建默认空态，LXJ-541 实测）。未改 C++/关卡/资产/allowlist；证据见第 591 节。

**LXJ-550 L123 控制台命令改静态函数 + UBT 复编复核 LOGIN_PANEL PASS（2026-12-19 实测）**：Source/LingXuJie 全部 14 条 `FAutoConsoleCommand*` file-scope lambda 改命名静态函数 + `CreateStatic`（CreationWidget 7、Login 1、Select 1、FrontEndModes 4、UpperBodySkinningDiagnostic 1；命令名/帮助/行为不变）；编辑器关闭 `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（DLL 11:17:19 含 LXJ-543 按钮音效与读回断言）；`EditorGuard -Action restart` 启动编辑器（pid 8800）+ `SetupLayout` + `lxj540_restore_view.py`（L_CharSelect 62 actors camera 2624,-1853,156）；浮窗 PIE 真实 Slate 注销→L_Login：`LOGIN_PANEL: PASS failures=0`（LXJ-543 登录音效断言首次可执行）；登录→L_CharMake：`CHARMAKE_PANEL: PASS failures=0`（两报告各自落盘，不再串线）；截图 `LXJ550_login_pie.png`/`LXJ550_charmake_pie.png`；StopPIE 恢复视口；`charmake_scene_check`/`select_scene_check` PASS；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`；L123 → reproduced（documented）。未改关卡/资产/allowlist/`.h`。证据见第 592 节。

**LXJ-551 登录图 94 场景资料落盘（2026-12-19 实测）**：新增 `Tools/prepare_login_scene94.py`（`--check` 逐字节复算）→ `LOGIN_SCENE94_PREPARE: PASS (94.map 6 objects (1 placed + 5 zero-transform), 94.stm 2 materials / 2 plane nodes, login_bgall.mod 2 meshes 8v 4tri + camera/camera_target, login_mang.mod 158v 208tri 10 bones / anm 79 frames @30fps, no height_field)`；产出 `Assets/Map/scene94/94.map.decoded.txt` + `94_scene_layout.json`（11 源哈希；94.map 6 行 `login_mang.chr` = 5 零变换 + 1 摆放 trans (-497.184357,-222.121735,2000.515503) scale (0.659533,1.05413,1.0) rot 轴 (0,1,0) 角 1.079999 flags 1000002；0 灯/触发/区 HEIGHT_FIELD NA；94.stm v1 2 材质 login_bg.tga/login_ch.tif + 2 node Plane02/Plane01；login_bgall.mod camera/camera_target 同名 Camera01 + 2 mesh Plane02→login_bg opaque / Plane01→login_ch masked（反转 dwMtlIndex 口径）+ 2 材质；login_mang.chr/mod/anm：10 骨 + mesh c 158v/208tri + 79 帧 @30fps 6 骨 79 旋转键；login_bg.dds DXT1 1024² mips 9；login_ch.tif RGBA8 alpha 零 805664/半 127183/满 115729；login_mang.tif RGBA8 alpha 零 4897/满 60639；工程 `textures_png/login_ch.png` 与 `login_mang.png` 为 RGB 丢 alpha 事实；open_questions 7 条）。未改 C++/关卡/资产/allowlist。证据见第 593 节。

**LXJ-552 登录场景 94 搭建（`L_Login` = 2 贴图平面 + `login_mang` 动画披风 + `LoginSceneCamera`，2026-12-19 实测）**：新增 `Tools/prepare_login_scene94_assets.py`（`--check` 复算）→ `LOGIN_SCENE94_ASSETS: PASS`：`Saved/LoginScene94/{textures/login_{bg,ch,mang}.png（RGBA 保留固定 TIFF alpha）, login_{bg,ch}.obj（原 MOD 顶点/UV，vt 写原始 v）, gltf/login_mang.gltf（10 骨 158v/208tri 6 轨旋转 2.6s skin_bind 7.2e-8）, plan.json}`；新增 `Tools/build_login_scene94.py`+`.sh`（官方 pythonscript commandlet，`editor_restart.py --action close` 合法关闭后）→ `LOGIN_SCENE94_BUILD: PASS (planes=2/2 mang=1/1 camera=1 saved=True mode=True textures=3/3 masters=3/3 mics=3/3 problems=0)`：`L_Login` 4 actor（`MX_LZ_94_BG`/`MX_LZ_94_CH` 原点恒等 + `MX_LZ_94_MANG` loc (-497.1844,-2000.5155,-222.1217) yaw 118.1206 scale (0.6595,1.0,1.0541) cast_shadow=false 单节点循环 + `LoginSceneCamera` eye (-8.9345,-11.7283,0) → Plane02 中心 yaw -89.0581 pitch 12.0029 FOV 56.62 PLAYER0），主材质 `M_LZ_94_Unlit{,_Masked,_Front}`（unlit；Front=translucent+disable_depth_test）与 MIC `M_LZ_94_{BG,CH,MANG}`，旧占位日光已清；过程中发现 UE OBJ 导入再翻 V → 平面 OBJ 改写原始 v 后雕像/背景正立（LXJ-552 实测）；新增 `Tools/login_scene_check.py` → `LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode planes=2/2 mang=1/1 camera=LoginSceneCamera(PLAYER0) actors=4`；浮窗 PIE：`LOGIN_PANEL: PASS failures=0` + 连接面板 + 场景截图 `LXJ552_login_scene_pie.png`；StopPIE 恢复 `L_CharSelect` 62 actors camera 2624,-1853,156；`log_scan RESULT 0`、`preflight ready`。盲区：相机 aim/FOV 为几何推断、5 行零变换未摆、`disable_depth_test` 置顶来自 flags 0x2 线索、无灯/无逐像素原作对照。证据见第 594 节。

**LXJ-554 登录前 8 张 owner 截图对照 → `L_Login` 改按固定 103 室外重建（2026-12-26 实测）**：owner 8 张登录前截图（服务器列表 / 连接 / 启动器 / 二级密码 / 选角×2 / 创建×2）落 `Docs/reference/login_flow/*.png` + `Assets/UI/login_flow/screenshots.json`（sha256/bytes/size/观察文案）；01/02/04 的登录背景是 **103 天安楼室外**（不是 94 金色浮岛）→ `Tools/build_creation_scene.py` 加 `--login`（LEVEL=L_Login、GameMode=LXJLoginGameMode、103 的 20 arch + 36 login 道具 + M_LZ_103_GroundTile + 4 灯、无 preview；`build_login_camera()` = `LoginSceneCamera` eye (18971,-2070,410) yaw -90 pitch 8.4 FOV 70 PLAYER0；login 模式 Sun yaw -55 让门楼正面受光）；新增 `Tools/build_login_scene.py`；`Tools/login_scene_check.py` 改 103 口径 → `LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=4 camera=LoginSceneCamera(PLAYER0) actors=62`；浮窗 PIE `LOGIN_PANEL: PASS failures=0` + 截图 `LXJ554_login_pie.png`；`select_scene_check` / `charmake_scene_check` 回归 PASS；恢复 L_CharSelect 62 actors camera 2624,-1853,156；`log_scan RESULT 0`、`preflight ready`。94 数据/资产/工具留档；本卡未做 UI（登录条/16+ 徽标/保存账号/官网/注册/服务器列表/二级密码/启动器）。证据见第 596 节与 CREATION-SCENE-RESEARCH §50。

**LXJ-555 登录前 UI 补齐——登录条 + 16+ 徽标 + 连接面板 IDDlg_N3（2026-12-26 实测）**：owner 同意并授权用桌面的官方 2026《新墨香》安装作参照；live `IDDlg_N3.bin`（可解，196×150）→ `Assets/UI/login_ui/{IDDlg_N3.decoded.txt,login_ui_layout.json,T_LoginCheckbox.png,T_AgeBadge.png}`（`prepare_login_ui_n3.py --check`，`LOGIN_UI_N3_PREPARE: PASS`）；`build_login_ui.py` 导入 `/Game/UI/Login/T_LoginCheckbox`（18×36，固定 CN2025 page 201 `2D/6.tif` 裁片）与 `T_AgeBadge`（94×119，owner 01 截图裁片）→ `LOGIN_UI_TEXTURES: PASS (2/2)`。`LXJLoginWidget`（UCLASS 布局变，editor_restart close + UBT `Result: Succeeded` + EditorGuard restart）：196×150、标签 y32/60、editbox y31/59；新增 `LoginBarTop/Bottom`（T_LoginBarTop/Bottom）、`LoginAgeBadge`（右上 −28,23，94×119）、`Button_Site`/`Button_Register`（游戏官网/账号注册，新 atlas rect）、`LoginSaveAccount` UCheckBox（16×16 @24,86，默认未选，状态只写日志）+ 文本「保存账号」。`login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`（INFO 196×150 + 新控件断言）；PIE 真实 Slate 点 checkbox → `[checked]` 日志 `LOGIN: save account checkbox = 1 (widget state only, not persisted)`、点 site → `LOGIN: button site clicked (official URL not resolved; no browser)`；截图 `LXJ555_login_pie.png` / `LXJ555_login_checked.png`；`LOGIN_SCENE` PASS、`SELECT_SCENE` PASS、`log_scan RESULT 0`；恢复 L_CharSelect 62 actors camera 2624,-1853,156。盲区：IDDlg_N3/1698 是 live 2026 参照；徽标来自截图；MT_BtnCNFunc URL、MT_CheckBoxIDSaveFunc 持久化未解；Cancel 仍 disabled；服务器列表/二级密码/启动器未做。证据见第 597 节与 CREATION-SCENE-RESEARCH §51。

**LXJ-556 服务器列表对话框按 owner 截图 01 重建（L_Login 的初始界面，2026-12-26 实测）**：`ServerListDlg.bin` blocked（CN2025 与 live 2026 同 sha `44707b1e…`）→ `Assets/UI/login_ui/server_list_layout.json`（owner 01 像素测量：251×388、中心 (0,−27)、标题「服务器列表」、header 200×20「服务器名称」、4 行 top 82/107/132/157 样本 `1 剑啸苍穹(新服)` 黄 / `2 群雄逐鹿` / `3 金戈铁马` / `4 卧虎藏龙`、按钮 连接 41,349 / 退出 139,349 74×19）；`ULXJLoginWidget` 新增 `BuildServerList`（登录条/徽标之下；旧 196×150 plate 两截拉伸作底；4 行 text+透明按钮 → `SelectServer(i)` 改黄；`连接` → 隐藏列表、显示原 `LoginDialogSize`；`退出` 只日志；`LoginDialogSize` 初始 Collapsed、`ServerListSize` 初始可见）；`RunPanelCheck` 状态感知（`state server-list|connect-dialog`）→ PIE 初始 `LOGIN_PANEL: PASS failures=0`，真实 Slate Click 行 2 → 日志 `LOGIN: server row 2 selected` + `LXJ556_server_list_row2_pie.png`，Click 连接 → `server connect -> login dialog` + 连接态 `LOGIN_PANEL: PASS`；截图 `LXJ556_server_list_pie.png` / `LXJ556_after_connect_pie.png`；UBT `Result: Succeeded` (12:28:32) → EditorGuard restart pid 3664 → Live Coding 状态修正成功；`LOGIN_SCENE` PASS、`SELECT_SCENE` PASS、`log_scan RESULT 0`；恢复 L_CharSelect 62 actors camera 2624,-1853,156。盲区：截图测量/缩样服务器名、旧 plate 拉伸近似、无网络连接/退出流程、未做二级密码/启动器。证据见第 598 节与 CREATION-SCENE-RESEARCH §52。

**LXJ-557 二级密码：乱序数字键盘 + 提示 + 确认流程（owner 截图 04，2026-12-26 实测）**：`NumberPad.bin` blocked → `Assets/UI/login_ui/second_password_layout.json`（owner 04 测量：195×210 中心 (1,−26)、标题「二级密码」、X、输入框、乱序键盘 4 2 3 / 5 8 1 / 9 7 6 + 0/删除/确认、黄字「请输入二级密码。」+ 绿字 1266/1267）；只改 `LXJLoginWidget.cpp`（`BuildSecondPasswordLayer` 自由函数 + cpp 级 `static FString SecondPasswordCode()` + `NativeOnMouseButtonDown` 通过 `LXJDialogDrag::IsUnderHandle` 命中 UImage 键区；**不改 .h → 无 UCLASS 布局变 → Live Coding only，不关编辑器**）→ `Live coding succeeded`（12:37:00，pid 3664 不变）。流程：连接面板 登录 → 日志 `LOGIN: button login -> second password` → 二级密码层；空确认 → `second password confirm blocked (empty)`；点 1/2/3/4 → 显示 `****` → 删除 → `***` → 4 → `****` → 确认 → `second password confirm -> character creation (len=4)` + `FLOW: travel -> L_CharMake`；X → 回连接面板 + 日志。三层状态 `LOGIN_PANEL: PASS failures=0`（`INFO state server-list / connect-dialog / second-password`）；截图 `LXJ557_second_password_pie.png`（1,662,235 B）/ `LXJ557_second_password_typed_pie.png`（1,663,414 B）；`SELECT_SCENE` PASS、`log_scan RESULT 0`；恢复 L_CharSelect 62 actors camera 2624,-1853,156。盲区：截图测量、无真实二级密码校验/网络、键盘为 UImage 命中无 hover/pressed、测试码 1234 非 owner 真码。证据见第 599 节与 CREATION-SCENE-RESEARCH §53。

**LXJ-558 启动器本地复刻预览（owner：「启动器，做好后并告诉我位置」，2026-12-26 实测）**：交付 `Docs/launcher_preview/index.html`（+ css/js/assets/board/README/open_preview.cmd）——浏览器打开即见 1149×667 启动器（owner 附件被归一化 1142×658）。`Tools/prepare_launcher_preview.py`（纯 Python，`--check`）读固定 CN2025 `Image/Autopatch/CN/skin.txt`（850 B GBK：dialog main / start 887,495 195×68 / close 1112,155 / minimize 1082,155 / probar 507,445 565×14 / resolution 517,539 152×100 / full 681,539 20×20 / htmlview board 456,178 678×204）+ 8 张 TGA → `assets/*.png`（bg 纯红 251,777 px 色键→alpha；#0063B1 取自 owner 03）；`更新完成`/`CMK26122301`/`1440 X 900` 来自 owner 03（`窗口模式`+标语已在 bg.tga，不重复画；首次渲染重复→删）。资讯区 = 官方公开页 `http://mx.moyoi.cn/launcher1/index.html` 的本地镜像 `board/`（2026-12-26 抓取 25 文件 381,342 B）；`进入游戏`/`关闭`/`最小化` 三态图 + toast、分辨率下拉（示意项）、窗口模式 checkbox 可交互；不真正启动游戏/更新。`LAUNCHER_PREVIEW_PREPARE: PASS (... window 1149x667)`；Edge headless 1149×667 截图 `Saved/Screenshots/LXJ558_launcher_preview.png`；未改 UE 工程/编辑器（pid 3664 保持，L_CharSelect 62 actors camera 2624,-1853,156）。详见 `Docs/LAUNCHER.md` 与第 600 节。

**LXJ-559 启动器返工为原生 Win32 可执行（owner：「不是叫你复刻客户端吗？怎么搞成了网页的形式」，2026-12-26 实测）**：LXJ-558 的 HTML 不是客户端 → 整份 HTML 降级为作图对照（`Docs/launcher_preview` 保留，README/index 标「已退役」）；交付改为
**`Launcher\LXJLauncher.exe`**（`C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe`，855,040 B，64 位 Win32+GDI+，C++，`Launcher\build.ps1` 用 VS2026 cl+rc 编）。新增 `Launcher/{LXJLauncher.cpp,resource.h,launcher.rc,build.ps1,README.md}`；9 个内嵌 RCDATA（8 张 `Docs/launcher_preview/assets/*.png` + `board_snapshot.png`）；窗口 1149×667 WS_POPUP 无边框（拖背景移动；WS_EX_APPWINDOW；SetProcessDPIAware；内存位图 + BitBlt）。true interactions：进入游戏/关闭/最小化三态 + 真窗口行为（进入游戏只 toast、关闭真退出、最小化真 ShowWindow）；窗口模式 checkbox 真切换；分辨率下拉 6 项示意可选；Esc/Enter；WM_NCHITTEST/HTCAPTION；手型。`build.ps1` → `BUILD_OK ... (855040 bytes)`；驱动脚本 `Saved/scratch/lxj558b_drive.py`（Popen+EnumWindows+PrintWindow 1149×667+PostMessage 控件坐标）实测 5 张 shot（`LXJ558_native_launcher.png` 等）、`MINIMIZED True`、`CLOSED exit 0`；`LAUNCHER_PREVIEW_PREPARE --check` PASS；`preflight ready` / `log_scan 0`。`.gitignore` 挡 Launcher exe/obj/res/pdb/ilk；未改 UE。盲区：本地复刻预览，不联网/不更新/不启动游戏；资讯区是 board_snapshot 静态图（无 htmlview 交互）；分辨率选项示意；无 scrollbar 自定义滚动；MHCN.ini 未解。详见 `Docs/LAUNCHER.md` 与第 601 节。

**LXJ-560 启动器去蓝底（owner：「怎么还有蓝色背景，这个启动窗口应该是无背景的，我之前截图是因为我的桌面是纯色背景」，2026-12-26 实测）**：改 `Launcher/LXJLauncher.cpp`：`DrawScene` 的 `#0063B1` 填充 → 纯红 `Color(255,255,0,0)` colour key；`CreateWindowExW` 加 `WS_EX_LAYERED`；Create 后 `SetLayeredWindowAttributes(gWnd, RGB(255,0,0), 0, LWA_COLORKEY)`；`WM_NCHITTEST` 若 `gBg->GetPixel(p)` alpha==0 → `HTTRANSPARENT`（键色区点击穿透）。重建 `BUILD_OK ... LXJLauncher.exe (855552 bytes)`。验证：`lxj560_transparent_check.py`（Popen→EnumWindows→`SetWindowPos(HWND_TOPMOST,SWP_NOACTIVATE)`→`PIL.ImageGrab` 真桌面截图 →`LXJ560_desktop_with_launcher.png` / `LXJ560_launcher_desktop_crop.png` 1149×667：键色区能看到背后其他窗口的内容 = 真透明；`ShowWindow(SW_HIDE)` 同背景差分：rel 5,5 with (217,226,232) without (217,226,231)、100,200 with (200,184,157) without (199,183,155)；rel 400,600 不透明立绘 with (86,107,128) ≠ without (36,36,36)）；`lxj560_hittest_check.py`：keyed 5,5/100,200 → -1 HTTRANSPARENT；art 400,600/panel 700,500 → 2 HTCAPTION；start/checkbox/resolution → 1 HTCLIENT；`lxj558b_drive.py` 透明后回归：5 shot、MINIMIZED True、CLOSED exit 0；`prepare_launcher_preview.py` 的 `bg_color` 说明改口（owner 03 的 #0063B1 是桌面不是窗底；仅旧 HTML 对照件当桌面替身）→ 重算 `--check` PASS。文档：`Docs/LAUNCHER.md`/`Launcher/README.md` 改写透明段、`Docs/launcher_preview/README.md` 注释、LXJ-559 卡顶注、本卡 done、§602。未改 UE 工程/编辑器（pid 3664，L_CharSelect 62 actors camera 2624,-1853,156）。盲区：binary colour key 无 alpha 渐变；桌面截图出现的是测试机其它窗口/壁纸（非我们绘制）；`PrintWindow` 透明区为黑；仍是本地复刻预览不联网/不更新/不启动游戏。

**LXJ-561 登录前 UI 空行为收尾（owner「ok, 继续」，2026-12-26 实测）**：只改 `Source/LingXuJie/LXJLoginWidget.cpp`（include + 匿名空间 `LoginSavedAccountFilePath()` + `NativeConstruct`/`OnSiteClicked`/`OnRegisterClicked`/`OnSaveAccountChanged`/`OnLoginClicked`/`OnServerExitClicked`/`RunPanelCheck` 函数体；不改 .h → 无 UCLASS 布局变 → `Live coding succeeded` 13:41:12 / 13:43:18 / 13:44:17，pid 3664 不变）。**游戏官网** → `UKismetSystemLibrary::LaunchURL("https://mx.moyoi.cn/index.html")`；**账号注册** → `LaunchURL("http://passport.moyoi.com/reg.ftl")`（URL 来自官方公开启动器页 launcher1 镜像的「进入官网」「注册账号」链接，`KismetSystemLibrary.h:1811`）。**保存账号** ↔ `Saved/LXJLoginAccount.txt`（UTF-8 无 BOM，只存账号名无密码）：checked+非空 → `FFileHelper::SaveStringToFile` + 日志 `persisted=1, len=N`；unchecked → `IFileManager::Delete` + `saved account deleted=0/1`；`OnLoginClicked` 若 checked 再存 + `saved account on login = 1`；`NativeConstruct` 读到文件 → `IdBox->SetText` + `SetIsChecked(true)` + `saved account restored (len=N)`。**退出** → `UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false)`（`KismetSystemLibrary.h:649`；PIE 里只停 PIE）。**过程中修**：原 RunPanelCheck 的两条断言 `!SaveCheck->IsChecked()` / `Id->GetText().IsEmpty()` 只在默认态成立（恢复态两次 FAIL 实测）→ 状态感知：checked + 文件存在 → 文件文本 == `LoginIdBox`；id 只查 exists + not secret；INFO 动态 `unchecked` / `checked (saved account restored)`。**验证**（真实 Slate，浮窗 PIE）：Type `lxjtester` 到 tb17 → Snapshot `textbox "lxjtester"` → Click cb5 → `persisted=1, len=9`、文件 `[lxjtester]` 9 B → Snapshot `checkbox [checked]`；site/register 点击日志带两条 URL（新 msedge 进程同时出现；URL 打开后 PIE 失焦 → 需 `lxj561_focus_pie.py` 把 PIE 置前，Click 才再执行）→ Stop/Start PIE → `saved account restored (len=9)` + Snapshot `textbox "lxjtester"`、`checkbox [checked]` + `LOGIN_PANEL: PASS failures=0 | INFO … 保存账号 checkbox checked (saved account restored)`；点 登录 → `saved account on login = 1 (len=9)` + `state second-password` PASS；取消勾选 → `saved account deleted=1`、文件消失、`LOGIN_PANEL PASS`（`state connect-dialog`、`checkbox unchecked`）；再 Stop/Start → 新世界默认空账号/unchecked PASS；`退出` → `server list exit clicked -> QuitGame` → `LOGIN_PANEL: FAIL no PIE world …`、Status editor pid 3664 仍 running。截图 `Saved/Screenshots/LXJ561_login_saved_account.png`（1,655,071 B）。恢复：`lxj540_restore_view.py` → L_CharSelect 62 actors camera 2624,-1853,156；`SELECT_SCENE: PASS failures=0`；`Saved/LXJLoginAccount.txt` 测试后删除（dummy，无真实凭据）；`log_scan 0`（white-list 加一条自己的探针失误 `SlateInspectorToolset: Could not resolve ref ''`，count 1）。盲区：URL 是官方站点链接不是原 client function 恢复；未验证页面内容；持久化文件位置/格式是自选（原 MT_CheckBoxIDSaveFunc 未知）、只存账号名；无网络登录/账号校验/二级密码校验；`取消` 仍 disabled。详见 `CREATION-SCENE-RESEARCH.md` §54 与 NEXT-SESSION §603。

**LXJ-562 二级密码键盘升级 UButton.OnClicked（owner「ok, 继续」，2026-12-26 实测）**：`LXJLoginWidget.h`（UCLASS 布局变）`public:` 加 13 个 `UFUNCTION()`（`OnSecondPasswordDigit0..9Clicked` / `DeleteClicked` / `ConfirmClicked` / `CloseClicked`）；`LXJLoginWidget.cpp`：`BuildSecondPasswordLayer(…, Owner)`，13 个键从 UImage 命中 + 独立文本 → `LoginWidgetMakeButton`（`ULXJPanelButton`/`UButton`，同一 atlas 三态、同名同 rect、同样文本名、X 用四态透明 style）并逐个 `OnClicked.AddDynamic`；新增 `SecondPasswordAppendDigit(Owner,Digit)`；删 `NativeOnMouseButtonDown` 的二级密码 UImage 分派（只留对话框拖动）；`RunPanelCheck` 数字键/额外键断言改 `Cast<UButton>` + enabled + Visible + `OnClicked.IsBound()`，INFO `keypad UButton.OnClicked …`。**合法重启**：`editor_restart.py --action close --reason "LXJ-562 class layout change: 13 new UFUNCTION handlers …"`（13:52:44，ledger 1/60min）→ `build_all.sh --skip-level` → `Result: Succeeded`（13:53:03，module 13:53:02）→ `EditorGuard.ps1 -Action restart`（MCP 13:53:38）→ `SetupLayout.ps1` → 新 pid **15380**（初始 L_Character 4 actors）→ `login_scene_check` 载 L_Login PASS 62 actors。**实测**：Snapshots 见二级密码层按钮 `X` b60 / `4` b61 / `2` b62 / `3` b63 / `5` b64 / `8` b65 / `1` b66 / `9` b67 / `7` b68 / `6` b69 / `0` b70 / `删除` b71 / `确认` b72；`login_panel_check` 初始 PASS、state second-password PASS（keypad UButton.OnClicked）；`LXJ562_second_password_ubutton.png` 1,664,906 B（1286×760，195×210 层/键无位置文案漂移）；空确认 `blocked (empty)`；点 1/2/3/4 → `****` + `digit appended len=1..4`；删除 → `***` + `delete len=3`；再点 4 → `****`；确认 → `confirm -> character creation (len=4)` + `FLOW: travel -> L_CharMake`；第二轮 PIE：连接 b80 → 登录 b84 → X b86 → `second password close -> login dialog` → `LOGIN_PANEL PASS | INFO state connect-dialog`。StopPIE → `lxj540_restore_view.py` → L_CharSelect 62 actors camera 2624,-1853,156 → `SELECT_SCENE PASS failures=0` → `log_scan 0`。盲区：hover/pressed 现在用 atlas Over/Press（以前 UImage 只 normal）→ 悬停有可见差（官方 UButton 自然结果，未逐像素）；需一次 UCLASS 重启（已做）；不新增音效/无校验。详见 `CREATION-SCENE-RESEARCH.md` §55 与 NEXT-SESSION §604。
