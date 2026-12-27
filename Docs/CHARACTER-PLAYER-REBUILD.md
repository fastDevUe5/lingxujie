# 玩家角色重建（LXJ-487）

> 2026-12-16。范围：`ALXJCharacter` 在 `L_ReplicaMap17` PIE 中显示的正确网格/4 条现有动画与尺寸/落地。
> 默认剑挂 Bone_R 另见 [CHARACTER-WEAPON.md](CHARACTER-WEAPON.md)。

## 1. 现象（测量）

在 `L_ReplicaMap17` 进 PIE、`LingXuJie.AutoDrive 1` 前后截 game-world `HighResShot`：旧玩家角色是一条腿和
衣片拉成的散乱三角形堆（`Saved/Screenshots/LXJ487_player_sword.png` 的早期版本、`LXJ487_bindpose_crop.png` 等）。
此时脚本读回 `SK_Man` 为 95 骨、15 槽，`Bone_R` 存在；挂点没问题，问题在网格/蒙皮或动画。

同时 `FEET` 日志暴露尺寸错误（同一轮）：

| 日志 | 旧值（2026-12-16 18:40 前后） | 修后（18:53 最终 PIE） |
| --- | --- | --- |
| `FEET: bind` | `92.37 cm, scale 1.743, sole -53.36, rel Z 3.02` | `168.88 cm, scale 0.953, sole -79.10, rel Z -14.59` |
| `FEET ONCE` | `soles 4043.1 capsule 3720.3 delta -322.8`（>200 未应用） | `soles 3828.3 capsule 3723.7 delta -104.6`（|delta|<200 已应用） |

`SK_Man` 的局部 Y 是身高轴（组件 roll 90），旧代码用 `BoxExtent.Z` 算高度，导致 294 cm、悬浮；
`BindHeight`/`SoleOffset` 改取 Y 后，161 cm 约定才真正成立。

## 2. 旧网格为什么坏、怎么修

- 旧玩家网格来自 `Assets/Moxiang/ue_import/batch/m_character_stand.gltf`（2026-11-29 21:33 导出），
  早于后续导出器修复和当前固定客户端的重新抽取；其导入的 `SK_Man` 在 PIE 中始终显示为散乱三角形。
- 2026-12-16 用当前 `Tools/export_mod_anim_gltf.py` 从当前固定客户端重新导出 **同一 7 个部件**
  （`m_body01`、`m_hair01`、`m_face01`、`m_hand01`、`m_shoes01`、`23250`、`27250`）+
  **4 条当前源动画**（`stand_default`、`walk_default`、`run_default`、`m_gum_01`，从
  `moxiang-study/extracted/Titan/`、`Saved/CharacterExtraction/...`、`Assets/Moxiang/client_sources/anm/`
  里取，具体路径见 `Tools/export_player_character.py` 输出），`--u-islands`，写入新 namespace：
  `/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport`。
- 导入后按槽名复用旧玩家网格的 15 个 `M_Char_*` 材质（旧 `m_character_stand/SK_Man` 保留不动，作为
  材质来源和回滚），删掉 importer 的 15 个 `MaterialInstanceConstant`。
- **材料修复不归本块**：未改任何 `M_Char_*`、旧网格、旧动画或贴图。
- **根因没有做最小化归因**：旧 glTF 具体是导出器哪一项修复（多部件骨索引/四元数/鞋步长等）导致的爆炸未逐项
  二分；结论仅限“旧 2026-11-29 资产在 PIE 中不可用；当前导出+当前固定客户端源重建的资产可用”。
- **Live Coding 的坑**：构造里的 `static ConstructorHelpers::FObjectFinder` 不会被 Live Coding 重新执行。
  只改路径字符串时，PIE 仍显示旧网格，会误判“重建没用”。最终 `LXJCharacter.cpp` 在 `BeginPlay` 里也按路径
  `LoadObject` 一次角色网格；新建编辑器时构造中的硬引用与它指向同一资产。判据是截图与 `FEET`/网格路径读回，
  不是只看编译 `succeeded`。

## 3. 最终资产与代码

- 玩家：`/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Man`
  （95 骨、15 槽全 `Material`、`Bone_R` 存在；材质为旧玩家 `M_Char_*`）。
- 4 动画：`SK_Manstand_default`、`SK_Manwalk_default`、`SK_Manrun_default`、`SK_Manm_gum_01`（同一
  `SK_Man_Skeleton`）。
- `ALXJCharacter` 改为加载上述新路径；`ApplyCreationDef`/`BeginPlay` 身高轴改为局部 Y；
  默认剑由 `Tools/build_player_weapon.py` 建、`LXJCharacter.cpp` 运行时挂 `Bone_R`。
- 构建工具：`Tools/export_player_character.py`（纯 Python 导出）、`Tools/build_player_character.py`（编辑器
  导入/材质/读回）、`Tools/build_player_weapon.py`（默认剑材质/网格）。
- `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf` 入库（文本）；同名 `.bin` 被 `.gitignore`
  挡住，由 `export_player_character.py` 重建。

## 4. 复现与验收

```powershell
py Tools/export_player_character.py
# 期望末行：PLAYER_CHARACTER_EXPORT: PASS (...)

bash Tools/uepy.sh Tools/build_player_character.py
# 实测：materials: 15 slot(s) rebound from the old player, 15 importer instance(s) removed
#       mesh=.../PlayerCharacter/.../SK_Man slots=15 bad_material=0 bones=95 Bone_R=True
# 期望：PLAYER_CHARACTER_BUILD: PASS

bash Tools/uepy.sh Tools/build_player_weapon.py
# 期望：PLAYER_WEAPON: PASS；第二次 RERUN_CHANGED: 0
```

PIE 实测（`L_ReplicaMap17`、`StartPIE` `{"options":{}}`）：

- `FEET: bind 168.88 cm, scale 0.953, sole -79.10, rel Z -14.59`；
  `FEET ONCE: soles 3828.3 capsule 3723.7 delta -104.6`（已应用）。
- `bash Tools/uepy.sh Tools/player_weapon_check.py` →
  `PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword`；
  玩家角色不再散架，右手可见剑（blue blade）；`LingXuJie.AutoDrive 1` 期间日志
  `CLIP -> Sword (speed 880)`、探针 `anim_state=Sword`。
- 截图：`Saved/Screenshots/LXJ487_player_sword.png`（stand）、
  `Saved/Screenshots/LXJ487_player_sword_swing.png`（Sword 中）。
- `bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`；
  `bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` →
  `skill doc : matches FIXED_PAYLOAD_17`。

## 5. 盲区

- 旧 glTF 的爆炸原因没有逐项二分（只证明旧资产坏、新资产好）。
- 未做与原客户端 CN2025 同姿态/同机位像素对照；动画只看了 stand 与 `m_gum_01` 的 Sword 状态，未逐帧验证
  walk/run/sword。
- 未做 Shipping/Development 打包 cook 验证；新玩家/剑资产在 cook 里只进行了构造硬引用与运行时
  LoadObject（BeginPlay）登记，不声称已打包验证。
- 旧 `m_character_stand` 仍留在 Content 中且未被 C++ 引用；未清理（留作材质来源和回滚）。
- 未改创建界面（`L_CharMake`）；创建界面仍用它自己的 `CreationParts` 与单独 `_Anim`。

## 6. LXJ-516：4 条动画源换回 man.chx 第 1/2/3 槽（2026-12-17 实测）

**背景**：LXJ-515 查明 `Titan.pak` 的 `stand_*` 动作族是放大版泰坦模型的动作（布条骨键与 96 骨绑定差
136–141°/max 180°、根骨平移带 ±1.4 m 泰坦坐标偏移）。世界玩家角色 `SK_Man` 的 4 条动画里
`stand_default`（Titan.pak `creation_motion_sources/stand_default.anm`）、`walk_default`/`run_default`
（研究区 `extracted/Titan/*.anm`，`lxj_sources` 解析为 None 只能走研究区 fallback）同属该族：根骨平移
`(0.035, 0.362, -1.406)` / `(0.017, 0.092, -1.446)` / `(-0.016, 0.092, -1.436)`（glTF 米；角色自己的
`m_gum_01` 是 `(0.001, 0.177, -0.045)`），世界玩家实际靠 C++ `FEET ONCE` 落地（LXJ-487 日志
`soles 3828.3 capsule 3723.7 delta -104.6`）。`m_gum_01` 本就是 Character.pak 的 man.chx 第 282 槽 ✓。

**修改**：
- `Tools/extract_character_sources.py`：`CHARACTER_MOTION_ANMS` 追加 `m002.anm`、`m003.anm`（m001 已在），
  从 `Character.pak`（#2814/#2815）写入 `Assets/Moxiang/client_sources/anm/`（不进 git；sha `0a3dec67…`、
  `2cf59d07…` 与提取目录 `motion_sources/` 一致）。
- `Tools/export_player_character.py`：`CLIP_MOTIONS` 映射 `stand_default→m001`、`walk_default→m002`、
  `run_default→m003`、`m_gum_01→m_gum_01`（第 1/2/3 槽 = man.chx 默认 stand/walk/run：m001 站姿 2.000 s 80 tracks、
  m002 行走 0.80 s 79 tracks 双脚交替、m003 奔跑 0.77 s 83 tracks 抬腿跑；实测步态），用
  `lxj_sources.sources.anm(stem)` 解析（不再走 Titan/研究区 fallback）；导出加
  `--clip-names stand_default,walk_default,run_default,m_gum_01` 保持 glTF 动画名（UE 资产名 `SK_Man<clip>` 不变）；
  导出后读回 glTF 断言动画名 == CLIPS、源 basename == 槽位名，clip 行打印 `clip <name> <stem> <path>`。
- 重导：`py Tools/export_player_character.py` → `PLAYER_CHARACTER_EXPORT: PASS`；新旧
  `character_current/m_character_stand.gltf` 对比 `nodes/meshes/skins/materials/scenes` 全同、mesh 视图/IBM 定义同，
  **只 animations 变**（通道 48/44/49/91 → 96/92/99/91）；根骨平移 delta 从 `-1.40 m` 变为
  `stand (0.003,0.046,-0.052) / walk (-0.004,0.006,-0.015) / run (0.002,0.025,-0.105)`（glTF 米）。
  `bash Tools/uepy.sh Tools/build_player_character.py` → `PLAYER_CHARACTER_BUILD: PASS`
  （slots=15 bad_material=0 bones=95 Bone_R=True）；编辑器读回 4 条 AnimSequence 长度 2.000 / 0.800 / 0.767 / 2.033 s。
- C++/材质/网格/武器/UV 未动（仅动画源与 glTF 动画数据变）。

**验证（L_ReplicaMap17 PIE）**：
- `unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_ReplicaMap17")` → `StartPIE {"options":{}}`；
  `bash Tools/uepy.sh Tools/player_weapon_check.py` → `PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword`
  （`ANIM_STATE: Stand`；`WEAPON_WORLD_LOCATION == BONE_R_WORLD_LOCATION`）。
- 日志：`CLIPS: stand=ok walk=ok run=ok sword=2.03s`；`FEET: bind 168.88 cm, scale 0.953, sole -79.10, rel Z -14.59`；
  `FEET ONCE: soles 3684.3 capsule 3705.8 delta +21.5`（旧 `-104.6`：1.4 m 根骨偏移消失）。
- `LingXuJie.AutoDrive 1` 日志状态切换：`CLIP -> Run (speed 34)` → `AUTODRIVE: swing at 2.5s` →
  `CLIP -> Sword (speed 495)` → `CLIP -> Stand (speed 0)`（第一轮还测到 `CLIP -> Walk (speed 578)` → Stand）。
- HighResShot 截图：`Saved/Screenshots/LXJ516_player_stand.png`（Stand：双臂自然下垂；剑按 m001 的 `Bone_R` 轨
  横在肩后 —— 角色动作表对 `Bone_R`/`Bone_L` 的武器挂点动画，原始客户端同数据）、`LXJ516_player_run.png`
  （Run：奔跑持剑）、`LXJ516_player_sword.png`（Sword：`m_gum_01` 挥剑）。
- `StopPIE` → 重新 `load_map("/Game/Maps/L_CharMake")` → 视口相机设回创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4`
  → `CHARMAKE_SCENE: PASS failures=0`（actors=65）；`Status.ps1`：level L_CharMake 65 actors、camera 2624,-1853,156、
  windows none。

**盲区**：`man.chx` 第 2/3 槽 = `walk_default`/`run_default` 由步态实测 + 槽位排法（1..3 默认 stand/walk/run、
4..9 六武器站姿、10..15 六武器 walk、16..21 六武器 run）推出，无客户端源码枚举数值；世界角色持剑站立/奔跑用默认
（非持械） clip（客户端持械会用 `walk_gum` 等，C++ 状态机只引入 4 条 clip 未改）；未逐帧对照客户端步频/速度（未改
播放速率）；世界外观（性别/发型/脸型）仍未应用；`m001` 的 `Bone_R` 武器挂点位（肩后横剑）是否与原客户端画面
完全一致未做像素对照。

## 7. LXJ-519：世界玩家导出镜像 + 骨局部 `SM_PlayerSword` + 站立朝向（2026-12-18 实测）

- `Tools/export_player_character.py` 改用 `--mirror-x --no-part-mirror`、去掉 `--u-islands`（与创建部件 LXJ-512 同规则：X 镜像 + 作者
  原始 UV）；新增 `--check`（对未镜像 raw 构建逐值断言镜像等式 + `TEXCOORD_0` 未变）。重导 `character_current/m_character_stand.gltf`
  （7 部件 + 4 clip 不变）；离线对旧 glTF：POSITION/NORMAL = S·旧 err 0、绕序/节点/IBM/动画 0 错，UV 1264/1500 顶点变化（u-islands 去掉），
  骨架 `Bone_R` x −0.257 → +0.257（`creation_base` +0.266）。
- `SM_PlayerSword`（`Tools/build_player_weapon.py`）不再复制 `/Game/Replica/.../11210`（旧模型空间居中），改为官方 Interchange 导入同源
  骨局部镜像 `batch/creation_weapons/11210.gltf`（bounds origin `(-10.12,-40.14,3.66)` extent `(13.45,78.97,4.21)` cm）；材质槽不变
  （`11210_mat0/1 → M_Char_gum2/M_Char_gum2_nospec`）、`used_with_nanite` 检查、幂等 `RERUN_CHANGED: 0`。
- 额外修正：`LXJCharacter.cpp` 的 `Body` 站立旋转从 `(0,180,90)` 改为 `PlayerBodyRotation=(0,90,90)`（构造 + BeginPlay），修 LXJ-487 换
  当前导出后世界玩家一直面朝 +Y 侧向 90° 的问题（旧 180 是对 2026-11-29 旧 batch glTF 测的；PIE 轴探针：asset −Z(脸)→世界 +Y）；
  `LXJFrontEndModes.cpp` row 0 剑路径从匿名命名空间指针改为内联 `TEXT` 字面量（Live Coding patch 后指针读成 null 的坑，见 §10/CHARACTER-WEAPON）。
- 验证：`py Tools/export_player_character.py --check` → `PLAYER_CHARACTER_CHECK: PASS (mirror == S*raw, authored UVs)`；
  `bash Tools/uepy.sh Tools/build_player_character.py` → `PLAYER_CHARACTER_BUILD: PASS (slots=15 bad_material=0 bones=95 Bone_R=True)`；
  `bash Tools/uepy.sh Tools/build_player_weapon.py` → `PLAYER_WEAPON: PASS`（bounds_extent `(13.45,78.97,4.21)`，再跑 `RERUN_CHANGED: 0`）；
  `L_ReplicaMap17` PIE `player_weapon_check.py` → `PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword`
  （`WEAPON_TO_BONE_R_DISTANCE_CM: 0.000000`、`BONE_R_RIGHT_SIDE_DOT: 17.333`、`SWORD_LOCAL_BOUNDS` 与 glTF 相同、`ANIM_STATE: Stand`）；
  日志 `FEET: bind 168.88 cm, scale 0.953, sole -79.10, rel Z -14.59`、`FEET ONCE: soles 3701.4 capsule 3722.9 delta +21.4`、
  `CLIPS: stand=ok walk=ok run=ok sword=2.03s`、AutoDrive `CLIP -> Run/Walk/Stand/Run` → `AUTODRIVE: swing at 2.5s` → `CLIP -> Sword`
  → `CLIP -> Stand`；截图 `LXJ519_player_stand.png`（背视面向大门、剑斜背）、`LXJ519_player_run.png`、`LXJ519_player_sword.png`
  （`m_gum_01` 挥剑，`anim_state=Sword`）；`L_CharMake` 回归见 CHARACTER-WEAPON §10；`log_scan RESULT 0`、`preflight ready`、
  `audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest_skill up to date`、`retro check OK (99 lessons, L098/L099)`。
- 过程：修改 `LXJCharacter.cpp` 后 `live_compile.ps1` 成功；`LXJFrontEndModes.cpp` 静态表路径变量在 Live Coding 后读成 null
  （`weapon mesh missing ((null))`）→ 改内联字面量 → `editor_restart.py --action close`（reason 不含 compile）→ `build_all.sh --skip-level`
  （`Result: Succeeded`，模块 13:33:02）→ `EditorGuard -Action restart` → `SetupLayout.ps1`。
- 盲区：无客户端同机位像素对照；女性创建 row 0 已由 LXJ-520 换为 `SM_CreationWeaponSwordW`（见 CHARACTER-WEAPON §11）；世界玩家服装仍为
  23250/27250（未换创建默认 23000/27000）；4 clip 未改持械 walk/run；旧 `m_character_stand/SK_Man` 未重建；未跑 `run_tests.sh`；
  未做打包/cook。

## 8. LXJ-587：世界玩家显示建角结果（2026-12-27 实测）

**现象**（owner 2026-12-27：「这场景中的角色 怎么跟创建后的不一样，差别很大」）：进入 `L_ReplicaMap17` 的玩家是固定的
`SK_Man`（`m_body01+m_hair01+m_face01+m_hand01+m_shoes01+23250+27250`），而 `L_CharMake`/`L_CharSelect` 的建角结果是
`23000+m_hand01+27000`（女 `w23000+w_hand01+w27000`）+ 所选 hair/face follower + 所选武器；`ApplyCreationDef` 只设
`HeightScale/BuildScale`，性别/发型/脸型/武器完全不应用。

**修法（官方机制）**：
- `Tools/extract_character_sources.py` 增提 `w002.anm`/`w003.anm`/`w_gum_01.anm`（Character.pak；woman.chx 槽 2/3/282）。
- `Tools/export_creation_parts.py`：两性 creation base 的 job 现在导出 10 条 clip = 7 条站姿 + `walk_default`/`run_default`/
  `m_gum_01`（男 m002/m003/m_gum_01，女 w002/w003/w_gum_01，`--clip-names` 保持逻辑名）；`creation_base.gltf` /
  `creation_base_w.gltf` 重生成，编辑器 `build_creation_parts.py --library {male|female} --only creation_base(_w)` 重导
  （男 11 条动画含 Interchange 自动 `_Anim`、8 槽；女 10 条动画、3 槽）。`Tools/creation_motions_check.py` 的 base 期望
  集合改为 `BASE_CLIPS` 并核对世界切片源/sha/槽位 + cloth 骨角度（世界切片让 male_cloth_max 26.0→59.4°，
  female→48.4°，仍 < 60° 门限，未改阈值）→ `CREATION_MOTIONS: PASS sources=20 slots=20 gltf_clips=20`。
- `Source/LingXuJie/LXJCharacter.cpp::ApplyCreationDef`（只 cpp，未加 UPROPERTY/UFUNCTION）：按 `Sex` 把 `GetMesh()` 的
  SkeletalMesh 换为对应 sex 的 creation base；装载该 base 骨架的 `stand_default/walk_default/run_default/m_gum_01`
  并重置 `CurrentAnimAsset`（`SwordLength` 重算）；`Hair`/`Face` 各一个运行时 `USkeletalMeshComponent`
  （`LXJCreationHair`/`LXJCreationFace`，`SetLeaderPoseComponent(Body, true)`，与选角/建角同一套官方 leader pose）；
  `Weapon` 按 `PREVIEW_WEAPON_COMPONENTS` 6 行：剑/刀/枪挂 `Bone_R`、弓挂 `Bone_L`、暗器 R/L 挂
  `Bip01-R/L-Forearm`（`LXJWeapon0/1` 静态组件），拳 = `LXJCreationKwon` skinned follower；旧的
  `PlayerSword` 组件在应用 def 后隐藏（无 def 直开 PIE 的默认路径不变）。scale/SoleOffset 从新 base 的
  Y bounds 重算（男 148.4 cm→scale 1.084、女 149.0→1.081），`bFeetAdjusted=false` 重跑一次落地校正。
- 编译：`live_compile.ps1` 一次失败 C4458（`ApplyCreationDef` 里局部 `Mesh` 遮蔽 `ACharacter::Mesh`，改名 `WeaponMesh`
  后 succeeded 14:34:53）；`RunTests` 23/23；Shipping `Package.ps1 -Config Shipping` 14:41:52 完成
  （2153 包 0 error/0 warning、`PACKAGE FRESH by 7.3 min`）。

**实测**：
- PIE `L_CharMake` → `unreal.LXJFlowSubsystem.get(world).commit_character(def)`（生产 flow API）→ `L_CharSelect` →
  `LingXuJie.SelectEnterKey` → `L_ReplicaMap17`（本机编辑器 Live Coding 模块 + 之后 UBT 模块的 Shipping）：
  - 男默认 `sex0 hair0 face0 weapon0`：`CHAR: appearance SK_CreationBase sex=0 ... hairComp=1 faceComp=1`，
    `Saved/Screenshots/LXJ587_pie_world_male_default.png`（与 `LXJ587_pie_select_male0.png` 同一套蓝白袍/棕发/剑）。
  - 男 `hair2 face1 height0.4 build0.7`：scale `(1.128, 1.063, 1.128)`，世界 `hairComp=1 faceComp=1`，与选角同人
    （`LXJ587_pie_select_male_hair2_face1.png` vs `LXJ587_pie_world_male_hair2_face1.png`；hair2 正面绿刘海/背面长发同一资产）。
  - 女默认 `sex1 hair0 face0`：`CHAR: appearance SK_CreationBaseW ...`，`LXJ587_pie_world_female.png` 绿色裙装与选角一致；
    `LingXuJie.AutoDrive 1` → 日志 `CLIP -> Run` / `AUTODRIVE: swing at 2.5s` / `CLIP -> Sword` / `CLIP -> Stand`，
    跑/挥剑帧 `LXJ587_pie_world_female_run.png` / `LXJ587_pie_world_female_sword.png` 无炸衣/骨折。
  - 武器行 2 刀（`LXJ587_pie_world_male_weapon2.png`）与行 1 拳（`LXJ587_pie_world_male_weapon1.png`，红色拳套
    follower）世界与选角一致。
- Shipping 真启动（启动器 → `launch ok pid=5100`，`UnrealWindow` pid 1576、1440×900）：建角默认男 `tester` →
  `L_CharSelect`（`LXJ587_shipping_select_created.png`）→ 连接 → `L_ReplicaMap17`
  **`LXJ587_shipping_world_created_character.png`**：世界玩家 = 刚创建的角色（蓝白袍/棕发/剑，不再 `SK_Man` 的
  23250/27250 白裤皮靴）；并排 `LXJ587_before_after_world_character.png`（选角 / 修复前世界 / 修复后世界）。
- 回归：三 scene check PASS；`creation_motions_check PASS`；`RunTests 23/23`；`log_scan 0`；`preflight ready`；
  `audit_data matches FIXED_PAYLOAD_17`；`audit_tooling clean`；测试存档 `Saved/SaveGames/LXJCharacters.sav` 已删、Shipping 后
  `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames` 无新增；编辑器最终 `L_ReplicaMap17` 默认观察位。

**盲区**：不遍历 2×8×8×6 全部组合（抽验男默认、男 hair2/face1、女默认、武器刀/拳；其余按同一表代码路径）；
非剑武器在世界里的攻击动作仍用 `m_gum_01` 剑击切片（只换外观，未做持械 walk/run/sword 族）；世界角色尺寸按
161 cm 与 creation base Y bounds 重算，与建角界面预览的身高比例可能差 ~7%（预览不经 161cm 归一）；
世界与建角的布料/光照不同，仅外形与部件对照，未逐像素；空 def 直开 PIE 仍是旧 `SK_Man` 路径（有意保留）。
