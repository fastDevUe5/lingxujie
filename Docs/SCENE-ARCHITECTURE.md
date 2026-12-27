# 多场景架构：官方机制、隔离规则、衔接方式

> 问题：用户要"不同场景互不影响，后面又能互相衔接"。这份文档只回答**官方提供什么**、
> **本项目选哪一种**、**怎么保证不互相污染**。所有 API 都标了引擎源码行号，可自行复核。

## 1. 官方没有"场景管理器"，给的是四个积木

UE 不存在一个 `SceneManager` 类。官方的做法是把"场景"拆成 **地图 + GameMode + GameInstance** 三件，
再按需要叠一个流式关卡。四个积木（全部在引擎源码里核实）：

| 积木 | 官方出处 | 作用 |
| --- | --- | --- |
| **每张图可以指定自己的 GameMode** | `AWorldSettings::DefaultGameMode`（`Engine/Classes/GameFramework/WorldSettings.h:634`） | 场景级隔离的**主机制**：换图就换玩法类，不需要代码里写 `if (Scene == X)` |
| **GameMode 决定 Pawn / PlayerController / HUD** | `AGameModeBase::DefaultPawnClass` / `PlayerControllerClass` / `HUDClass`（`GameModeBase.h:108 / 96 / 104`） | 一个场景的"用什么角色、什么输入、什么界面"全在这里，三者可以被整组换掉 |
| **换图** | `UGameplayStatics::OpenLevel(WorldContext, LevelName, bAbsolute, Options)`（`Kismet/GameplayStatics.h:340`）；软引用版 `OpenLevelBySoftObjectPtr`（`:350`） | 硬切换；**软引用版不会把别的图硬打进包**，是内容隔离的关键细节 |
| **跨场景状态** | `UGameInstance` 活过一次换图；`UGameInstance::GetSubsystem<T>()`（`Engine/Classes/Engine/GameInstance.h:440`） | 唯一官方指定的"会话级"存放点：建角结果放这里，进世界时取 |
| （可选）同一世界内叠加场景 | `ULevelStreamingDynamic::LoadLevelInstance`（`Engine/Classes/Engine/LevelStreamingDynamic.h:89/92`） | 无黑屏切换/大厅套小场景；本项目**不需要**（会把场景之间的内存和光照耦合起来） |
| （可选）网络无缝旅行 | `SeamlessTravel`（`GameInstance.h:55-57` 的 travel 通知） | 联机换图不重连；单机原型**不需要** |
| （可选）按场景 cook/加载 | `UAssetManager::GetPrimaryAssetIdList`（`Engine/Classes/Engine/AssetManager.h:281`） | 按 PrimaryAsset 标签分场景打包，做发行版再考虑 |

**这正是原作的结构**：客户端每个界面是一个 `CGameState`（`MainTitle`/`CCharMake`/`CCharSelect`/`GameIn`），
每个状态 `Init` 时 `MAP->InitMap(N)` 载自己的地图，状态结束 `Release` 自己的资源。UE 里最贴近的对应就是
**一张图 + 一个 GameMode + GameInstance 存跨状态数据**。

## 2. 三种可选架构（本项目怎么选）

| 方案 | 做法 | 隔离性 | 衔接 | 成本 | 适合 |
| --- | --- | --- | --- | --- | --- |
| **A. 一图一 GameMode（推荐）** | 登录/建角/选角/世界各一张图，各配 GameMode；换图用 `OpenLevel`；跨场景数据放 `UGameInstanceSubsystem` | **强**：图、类、资源全分开，谁都不引用谁 | 靠 subsystem 传一个纯数据 `USTRUCT` | 低 | 单机 PVE、体量小、要快 |
| B. 单图 + 状态机（现状） | 只有 `LingXuJie`，界面全塞进 `ALXJHUD`，用 CVar 开关 | 弱：一个 HUD 管全世界；场景光照/相机互相打架 | 直接函数调用 | 最低 | 原型验证 |
| C. 单世界 + 流式叠加 | 一个持久世界，各场景是流式关卡，用变换/可见性切换 | 中：共享世界，光照/物理/GC 互相影响 | 无黑屏 | 最高 | 大厅+副本、无缝 |

**结论：选 A。** 现在这个"占位界面"就是方案 B 的产物（CVar 开关 + 一个 HUD），它能验证交互，
但**撑不起"登录→建角→选角→进世界"**：换场景要换 Pawn/相机/输入/UI，B 会在 `ALXJHUD` 里堆成 if 山。

## 3. 目标结构（方案 A）

### 3.1 地图（每张图在 World Settings 里指自己的 GameMode）

| 地图 | 内容 | GameMode | Pawn / PC / HUD |
| --- | --- | --- | --- |
| `L_Login` | **LXJ-554 起 = 固定 CN2025 map 103 天安楼室外登录场景（62 actor：20 arch + 36 login 道具 + `M_LZ_103_GroundTile` 地形 + 4 灯（Sun yaw -55）+ `LoginSceneCamera`（eye (18971,-2070,410)、yaw -90 / pitch 8.4、FOV 70、PLAYER0）；GameMode=`LXJLoginGameMode`）**。历史：LXJ-552 的 94 金色浮岛登录图（4 actor：`MX_LZ_94_BG`/`CH` + `login_mang` + 旧 `LoginSceneCamera` FOV 56.62）已在 L_Login 退役，94 的资产/数据/工具留档（`Assets/Map/scene94/*`、`Saved/LoginScene94/*`、`prepare_login_scene94*.py`、`build_login_scene94.*`） | `ALXJLoginGameMode` | 无 Pawn；`ALXJFrontEndPC`；`ULXJLoginWidget`（UMG：LXJ-555 起按 live 2026 `IDDlg_N3` 196×150 面板 + 上置 游戏官网/账号注册 + 保存账号 checkbox；登录条 T_LoginBarTop/Bottom + 16+ 徽标 T_AgeBadge；LXJ-523 旧 IDDlg 版为历史；LXJ-556 起 `ULXJLoginWidget` 首屏为服务器列表层 `ServerListSize`（251×388：标题 服务器列表 / 表头 服务器名称 / 4 行样本 / 连接·退出；点连接才显示连接面板；LXJ-557 起点 登录 显示 `SecondPasswordSize` 二级密码层 195×210（乱序键盘 4 2 3/5 8 1/9 7 6 + 0/删除/确认 + X + 黄/绿提示，确认非空后 `StartCharMake`））；旧 `ALXJLoginHUD` 保留未用） |
| `L_CharMake` | **LXJ-568：arch = `SM_LZ_103C_*` + Unlit `M_LZ_103C_ARCH_Baked`（103.vcl 顶点烘焙光，103.map GX_LIGHT 0）；daylight 只照角色/道具**；103 全 20 组 arch（A 聚落 8 + B 外景 12）+ 36 个 login 道具 + 103.hfl 瓦片地面（`M_LZ_103_GroundTile`）；角色 stand-in 在 floor01 木地板 `(3423,−2273,0)`，PIE 固定机位 OrbitYaw −10 / CharacterYaw −100（LXJ-567，相机约 (2900,−2150,156) 朝两面格窗墙）；早先 stand-in 曾在 wall01 前 `(2000,−2750,0)`（LXJ-533：7 个动画道具 flower00/01/02、tree00、light00、horse01/02 的骨骼资产已由修正列主序 IBM 的 glTF 重导，11 个 SkeletalMeshActor 单节点循环） | `ALXJCharMakeGameMode` | `ALXJCharMakePawn`（固定机位，右键横拖转角色）；`ULXJCreationWidget`（UMG `$CHARMAKEDLG` 面板） |
| `L_CharSelect` | **LXJ-540 起 = 固定 103 客栈室内场景（与 `L_CharMake` 同图同机位构图，62 actor：20 arch + 36 道具 + 103.hfl 瓦片地面 + 4 项目日光 + `SelectSceneCamera` (2624,-1853,156)→(3160,-1850,96) FOV50 PLAYER0）；选角角色在客栈 `(3160,-1880,0)` 面向相机、保留正常受光 `M_Char_*` 材质；97 场景在 L_CharSelect 退役（97 资产/数据留档）**。历史：选角（原作 97；LXJ-527 静态 18 组 `97_arch` 场景 + 4 灯 + 机位；LXJ-529 已摆 97.map 19 个对象 actor：8 fire/9 star_001/1 titan_mang/1 wood_lamp01，42 actor；LXJ-530 fire 模型改用 `M_LZ_97_OBJ_FIRE` ← `M_LZ_97_OBJ_FireCard`：原 UV 子区→0..1、4×2@30fps SubUV、emissive 1.6、底边淡出 6%、additive unlit two-sided、`disable_depth_test`；star/wood_lamp01 火槽仍 `M_LZ_97_OBJ_Additive` 静态；LXJ-532 10 个 animated actor 换 `SkeletalMeshActor`：star_001×9 + 97_titan_mang×1 播 `/Game/Moxiang/Skeletal/SelectScene97/<stem>_anim/.../SK_LZ_97_OBJ_<GLTF>_ANIM{,_Anim}` 单节点循环（IBM 修正为标准列主序），fire×8 + wood_lamp01×1 仍静态；LXJ-534/535：18 arch 改从带 `COLOR_0`（97.vcl 烘焙光）的 `select_scene97_arch/*.gltf` 经官方 Interchange 导入（三角数 11059 全保留，旧 OBJ 导入丢面），母材质 `M_LZ_97_ARCH_Baked`（Unlit two-sided，LXJ-537 改为 D3D8 伽马空间 `pow(saturate(pow(BaseTex,1/2.2)×VertexColor.RGB×Gain 1.0),2.2)`）18 MIC；披风 yaw 124.4231 在静态 Titan 背后、star L30 yaw 290.0078；机位 `SelectScene97Camera` (11800,-7400,900)→(11277,-12373,900)（LXJ-536：fire/star 卡片法线 ±Z + 墙体/屋顶仅 0..270° 剖面 + 圆台圆心 → 南侧看北 yaw -96.0 pitch 0.0）；LXJ-537：移除自造日光 4 件套（固定 97.map GX_LIGHT 0）→ 38 actor、无灯；4 个非加法对象 MIC 改 `M_LZ_97_OBJ_Baked`（同伽马图 + Factor：titan 0.0425、lamp 0.1255，来自固定 MOD 材质 ambient × 固定渲染器全局环境光 0xff202020）；LXJ-538 固定 CN 反汇编复核 EFFECT(0x2) 自发光 Emissive=Diffuse → titan Factor 0.1327、lamps 1.0；additive 母材质改伽马α图 `pow(saturate(pow(BaseTex,1/2.2)×BaseTex.A),2.2)`；fire 槽改直绑 additive MIC（静态原始 UV×α additive，FireCard 旧资产保留不用）；LXJ-539 PIE `ALXJSelectGameMode::Tick` 首帧按已提交 `FLXJCharacterDef`（槽 0）在圆台中心 `(12575.63,-11980.05,0.29)` 生成创建角色（base+hair+face+weapon、`stand_default`、缩放/落地/面向相机），运行时 MID `M_LZ_97_OBJ_Baked`（BaseTex 原材质贴图、Factor 0.1255，母材质补 SkeletalMesh+Nanite usage）；无 def 空舞台；编辑器关卡仍 38 actor 无灯 | `ALXJSelectGameMode` | 无 Pawn；`ULXJSelectWidget`（UMG `CharSelectDlg` 面板）；`SelectSceneCamera`（LXJ-540，AutoActivateForPlayer Player0；旧 `SelectScene97Camera` 随 97 场景退役）；PIE 角色演员 `SelectChar*` |
| `L_ReplicaMap17` | **LXJ-586 起是世界图**：兰州复刻世界（287 actor：263 StaticMeshActor + 17 PointLight + 2 DirectionalLight + SkyLight/SkyAtmosphere/PostProcessVolume/ExponentialHeightFog + `MX_PLAYERSTART` (8950,-6200,3875)）；WorldSettings 无 GameMode override → 走项目默认 `GlobalDefaultGameMode` | `ALXJGameMode`（默认） | `ALXJCharacter` / `ALXJHUD`（不动；HUD 仍是 P0 COMBAT TEST 占位） |
| `LingXuJie` | P0 combat test（旧世界图；LXJ-586 起 `WorldMap()` 不再指向它，仍保留在 `MapsToCook` 里） | 无 override（项目默认 `ALXJGameMode`） | `ALXJCharacter` / `ALXJHUD` |

**LXJ-588 前端相机**：`L_CharSelect` 的 `SelectSceneCamera` 与 `L_Login` 的 `LoginSceneCamera` 是 `ACameraActor`，
其 `CameraComponent` 默认 `constrain_aspect_ratio=true`（16:9）；在 1440×900 客户区会字母箱成 1440×810（上下各 45px 黑边），
并使 `AddToPlayerScreen` 的 UMG 根只占中间 810px 高——右上/顶锚面板因此被下推 45px。`Tools/build_creation_scene.py` 的
`build_select_camera` / `build_login_camera` 已显式设 `constrain_aspect_ratio=False`（机位/朝向/FOV 不变），
`select_scene_check.py` / `login_scene_check.py` 读回断言为 false。`L_CharMake` 用 Pawn 的 CameraComponent（默认 false）。
面板锚定：`L_CharMake` 251×389 / `L_CharSelect` 197×345 均为内容区右上 `(1,0)`、offset `(-15,+90)`（LXJ-588）。

### 3.2 跨场景唯一的数据契约

```cpp
USTRUCT(BlueprintType)
struct FLXJCharacterDef
{
    FString Name;
    uint8 Sex;        // 0 侠士 / 1 侠女
    uint8 Hair, Face, Weapon;
    float Height;     // 0..1 -> 0.9 + r*0.2
    float Build;      // 同上
};
```

放在**共享**模块（`Source/LingXuJie/LXJCharacterDef.h`），**不引用任何场景资产**。
它是场景之间唯一的桥，别的一律不许跨界传。

### 3.3 流程（`ULXJFlowSubsystem : UGameInstanceSubsystem`）

```cpp
BeginLogin();                               // -> OpenLevel(L_Login)
StartCharMake();                            // -> OpenLevel(L_CharMake)
CommitCharacter(const FLXJCharacterDef&);   // 存 def，校验通过
EnterWorld();                               // -> OpenLevel(L_ReplicaMap17)（LXJ-586 起）
GetCharacterDef() const;                    // 世界 GameMode 建角时取
```

- GameInstance 在换图时存活（引擎保证），所以 `CommitCharacter` 之后 `OpenLevel` 不会丢数据；
- 世界侧唯一的改动：`ALXJGameMode` 生成 Pawn 后，从 subsystem 取 `FLXJCharacterDef` 应用
  （外观/身高/名字）。**没有 def 时用现有默认**，所以现有流程完全不受影响；
- 建角场景销毁即释放（`OpenLevel` 换图自动回收 World 级对象），不需要手动清理艺术资源。
- **入口图（LXJ-564，2026-12-26）**：`Config/DefaultEngine.ini` 的 `GameDefaultMap=/Game/Maps/L_Login.L_Login`。
  Shipping 的 `appGetStartupMap` 会清空命令行（`Engine/Source/Runtime/Engine/Private/UnrealEngine.cpp:14041-14045`），
  命令行地图不能作为发行入口，所以入口由工程设置给出；`EditorStartupMap` 仍是 `L_Character`。
  客户端从服务器列表起步 → `ULXJFlowSubsystem` 的 `StartCharMake / CommitCharacter / EnterWorld` 逐张 `OpenLevel`；
  `Tools/audit_scene_isolation.py` 已按新入口断言。

## 4. 隔离规则（硬约束，写进 review）

1. **场景资产各自目录**：`Content/Scenes/CharMake/`、`Content/Scenes/Login/`……世界场景保持现有目录；
2. **场景之间不出现硬引用**：别的场景的地图/资产只允许 `TSoftObjectPtr` 或名字字符串
   （否则 cooker 会把建角场景的图打进世界包，违背隔离初衷，见 `OpenLevelBySoftObjectPtr` 的用意）；
3. **界面跟着场景 GameMode 走**，不共享全局 HUD；
4. **输入跟着场景 Pawn/PC 走**：建角场景不应读任何战斗键（现状 `ALXJCharacter` 用 `IsInputKeyDown`
   轮询全局键，所以必须靠"场景里不生成 ALXJCharacter"来隔离，而不是靠判断）；
5. **相机是场景自己的**：建角 `ALXJCharMakePawn` 的相机随图销毁；
6. **跨界只传 `FLXJCharacterDef`**（POD），不传 UObject 指针、不传关卡 actor。

## 5. 落地清单（按现有代码）

| 要做 | 文件 | 说明 |
| --- | --- | --- |
| `FLXJCharacterDef` | `Source/LingXuJie/LXJCharacterDef.h`（新） | 纯数据 + 从 `char_make_options` 取值 |
| `ULXJFlowSubsystem` | `LXJFlowSubsystem.{h,cpp}`（新） | 上面那 4 个方法 + 日志 |
| 三个前端 GameMode | `LXJFrontEndModes.{h,cpp}`（新） | 各自指自己的 PC/HUD/Pawn |
| 建角 Pawn（相机旋转/滚轮） | `LXJCharMakePawn.{h,cpp}`（新） | 对应原作 `CCharMakeCamera` |
| 建角 HUD（面板） | 扩展现有 `ALXJHUD` 或新 `LXJCharMakeHUD` | 面板坐标见 `CREATION-UI-ORIGINAL.md` |
| 世界侧应用 def | `LXJGameMode.cpp` / `LXJCharacter` | 没有 def 时保持现状 |
| 地图 4 张 | `Content/Maps/L_*` | 建角图放 103 全 20 组 arch + 36 个 login 道具 + 平地形（`build_creation_scene.py` + `prepare_103_props.py`） |

**过渡策略**：先只加 `FLXJCharacterDef` + `ULXJFlowSubsystem` + 建角 GameMode/Pawn/HUD，
`L_CharMake` 用 103 全 20 组 arch + 36 个 login 道具（A 聚落 LXJ-492；B 外景与道具 LXJ-504）；登录/选角两张图**留空占位**，等建角跑通再补。
这样每一步都能单独验证，也不会再出现"一个 HUD 管三个场景"的混乱。

## 6. 验收（每条都要能机器检查）

| 验收 | 怎么验 |
| --- | --- |
| 每张图确实指向自己的 GameMode | `py Tools/audit_project_config.py` 之外新加一条：Python 读每张 `.umap` 的 WorldSettings `DefaultGameMode` 并打印 → 期望与第 3.1 节表一致 |
| 换图后 def 还在 | PIE：`StartCharMake()` → 控制台提交一个 def → `EnterWorld()` → 日志打印 `FLOW: def ...` 非空 |
| 场景之间没有硬引用 | `AssetRegistry` 查 `L_CharMake` 资产的依赖，期望不含 `L_Login` / `L_ReplicaMap17` 的包 |
| 建角场景没有战斗输入 | PIE 内按 `1/2/J/LMB`，日志里不出现 `Used slot`；只有相机日志 |
| 世界场景不受影响 | 现有 22 条自动化测试全绿 + `log_scan RESULT: 0` |

> 注：Epic 的 Lyra 示例用的也是"前端地图 + 各自 GameMode + Experience 选择"这套思路，
> 但本机没有那份示例工程，⚠️ 未核实细节，故本文只把机制建立在引擎源码上。
