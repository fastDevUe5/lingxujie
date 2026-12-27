# 角色武器：默认剑（11210）与挂点（LXJ-487）

> 范围：固定客户端默认剑 `11210` 的素材、材质头、挂点与 UE 接入。
> 只覆盖“默认剑挂在玩家右手”，不覆盖其他 5 类武器、装备/衣服/饰品、创建界面武器行、`stand_gum` 等持械站姿。
> 证据分级：**固定客户端实测**（原载荷/反编译） > **工程实测**（UE 读回/PIE） > **文档先例**。未验证项标 `⚠️`。

> **2026-12-16 最终态**：玩家角色网格已改由当前固定客户端源重建到 `PlayerCharacter` namespace
> （旧 `m_character_stand/SK_Man` 在 PIE 中蒙皮爆炸，见 [CHARACTER-PLAYER-REBUILD.md](CHARACTER-PLAYER-REBUILD.md)）。
> 剑本体/挂点/材质不变：`SM_PlayerSword` + `M_Char_gum2`/`M_Char_gum2_nospec`，挂 `Bone_R`、相对单位。

## 1. 默认武器选择

- 创建选项表 `Assets/UI/char_make_options.json`（由 `DT_CharMakeOptions` 同一来源）：`weapon` 组 6 项，第 0 项是 `剑`、`value=12050`。
- 物品到模型映射：`Tools/character_options.py:50-54` 的 `ITEM_TO_MODEL` 把 `12050 → 11210`；同表的 `24250 → 23250`、`28250 → 27250`。旧研究区文档的 `NEXT-SESSION.md` 第 329/379 节也记为 `12050 剑 → 11210.mod`。
- 本工程不重新解码 ItemList/ModList 来证明 `12050 → 11210`（那是早期研究区结论）；本块用它是因为它是工程现有唯一、已在上层创建选项和用户实际预览里使用的默认剑映射。**⚠️ 未从固定 CN2025 表重新独立取值**。

## 2. 固定载荷（只读）

| 文件 | 大小 | SHA-256 | 内容 |
| --- | ---: | --- | --- |
| `moxiang-study/extracted/Character/11210.mod` | 11,384 | `3f9c64023e50d91a453cb193440654d1a459e687518efd91c3c50582b8d0e9c9` | 0 骨、190 顶点、310 三角、2 个面组；2 个材质块均为 `gum2.tga`；mesh flag `0x0` |
| `moxiang-study/extracted/Character/gum2.dds` | 174,888 | `a0138d4387706243dfad93d5164cb34f053a210efc3d5d33dfbae0041f766bc3` | 贴图源（同名 `.dds`，LXJ-454 已导入为 `UTexture2D`） |

MOD 材质块（payload +0x18 是 `fShineStrength`，+0x5A0 是 `dwFlag`；出处 `Saved/scratch/original_render_audit/MaterialManager.cpp:238-243`、`typedef.h:825-852`）：

| 材质块 | 贴图 | `fShineStrength` | `fTransparency` | `dwFlag` | 原作渲染含义 |
| --- | --- | ---: | ---: | --- | --- |
| 0（`11210_mat0`） | `gum2.tga` | 0.8 | 0.0 | `0x1` | 高光启用；非 2SIDE；不透明 |
| 1（`11210_mat1`） | `gum2.tga` | 0.0 | 0.0 | `0x1` | 高光关闭（`VLMeshObject.cpp:297-300` 据此关 `D3DRS_SPECULARENABLE`）；非 2SIDE |

复现：

```powershell
py Tools/build_player_weapon.py --verify-inputs
# 期望：
#   block 0 name=gum2 texture=gum2.tga flag=0x1 shine_strength=0.800000 transparency=0.000000
#   block 1 name=gum2 texture=gum2.tga flag=0x1 shine_strength=0.000000 transparency=0.000000
#   INPUTS: PASS
py Tools/mod_inspect.py C:\Users\tk\Desktop\moxiang-study\extracted\Character\11210.mod
# 期望：0 bones / 190 verts, 310 tris, 2 groups / material 0,1: gum2.tga / RESULT: OK
```

## 3. 挂点与放置

- 固定客户端：`ClientGameDefine.h:53` `#define WEAPON_ATTACH_BONENAME_R "Bone_R"`；
  `AppearanceManager.cpp:2082` 等 `pEngineObject->AttachWeapon(pWeapon1, WEAPON_ATTACH_BONENAME_R);`
  `EngineObject.cpp:772-778` 的 `AttachWeapon` 只是 `pWeaponObject->Attach(this, szObjectName)`，
  **没有额外偏移参数**；`EngineObject.cpp:455-469` 直接转发到 `GXOAttach`。
- 模型自身：11210 的 2 个对象没有骨骼（`mod_inspect`：0 bones），其 `node_matrix` 精确等于 `Bip01 R Hand` 的绑定矩阵。
  客户端渲染挂接对象：`CBaseObject::SetFrame`（父矩阵 = 挂点骨 result 矩阵）+ `CMeshObject::ResetTransform/CommitDevice`
  （`vertex × inv(m_TM.mat4) × result`）→ **`vertex_world = raw × inv(node_matrix) × 骨 result`**（`GXObject.cpp` `PostAttach`
  存 `GetObjectResultMatrix` 指针）。所以挂点网格必须以**挂点骨局部空间**导出（LXJ-517：`raw × inv(node_matrix)`，原点在骨），
  UE 挂到骨上相对单位即原作 `Attach` 的对应；**不在 UE 里再手调位置/旋转/缩放**。旧导出忽略 `node_matrix`、以顶点均值
  居中（模型空间），挂 Bone_R 会偏转 ~90°、握点离手 30 cm——见 §9 与 §7/§8 的说明（后者所述网格为旧模型空间，已于 LXJ-517 重导）。
- 工程实测：玩家网格 `SK_Man` 是 95 骨、包含 `Bone_R` 与 `Bone_L`（见下），可以按名挂接。

```powershell
bash Tools/uepy.sh Saved/scratch/probe_character_weapon.py
# 实测（2026-12-16）：
#   WEAPONPROBE: SK_Man bones=95 Bone_R=True Bone_L=True Bip01_R_Hand=False
#   WEAPONPROBE: SK_Man slots=15
```

## 4. UE 资产与官方机制

- 导入资产（LXJ-464 只导入几何，未绑材质）：
  `/Game/Replica/Characters/Character/11210` 是 `StaticMesh`；两个槽
  `11210_mat0` / `11210_mat1` 都是 `WorldGridMaterial`；UE bounds
  origin `(-1.373, 0.018, -11.151)`、extent `(9.675, 12.930, 78.566)`（cm）。
- 贴图资产：`/Game/Replica/Textures/Character/gum2__dds` 是 `UTexture2D`（LXJ-454）。
- 官方机制：`UStaticMeshComponent` 挂到 `USkeletalMeshComponent` 的骨骼/插槽由
  `USceneComponent::SetupAttachment`（`Engine/Source/Runtime/Engine/Classes/Components/SceneComponent.h:734`）
  与 `AttachToComponent`（同文件 `:752`）提供；`USkinnedMeshComponent::GetSocketTransform/DoesSocketExist`
  （`SkinnedMeshComponent.h:1360/:1361`）负责按骨名取变换；`UStaticMeshComponent::SetStaticMesh`
  （`StaticMeshComponent.h:450`）设网格；官方 `UMaterial` + `UMaterialEditingLibrary` 的
  `MaterialExpressionTextureSample` / `connect_material_property` 建材质，`EditorAssetLibrary::duplicate_asset`
  复制导入资产。实现见 `Tools/build_player_weapon.py` 与 `Source/LingXuJie/LXJCharacter.cpp`。
- 本块创建的资产（`/Game` 路径，Content 不入库）：
  - `.../m_character_stand/Meshes/SM_PlayerSword` = `11210` 的官方复制，两个槽改绑下面的材质；
  - `.../m_character_stand/Materials/M_Char_gum2` = `gum2__dds` BaseColor + 粗糙度 0.85（槽 0，Specular 保持 UE 默认）；
  - `.../m_character_stand/Materials/M_Char_gum2_nospec` = 同上 + Specular 常量 0（槽 1）；
  - 两个材质都设 `MATUSAGE_STATIC_MESH`、Opaque、单面（源 flag 0x1，不是 2SIDE）。
  - 原 `/Game/Replica/Characters/Character/11210` 不改，LXJ-464 的导入台账保持原状。

构建与读回：

```powershell
bash Tools/uepy.sh Tools/build_player_weapon.py
# 期望末行：PLAYER_WEAPON: PASS
# 第二次运行期望：RERUN_CHANGED: 0
```

## 5. PIE 验收（玩家实际持有）

1. 编辑器打开 `L_ReplicaMap17`，MCP `StartPIE` `{"options":{}}`。
2. `bash Tools/uepy.sh Tools/player_weapon_check.py`（见该文件；PIE 中读取玩家组件）：
   期望 `PLAYER_SWORD: PASS`，包括：
   - 玩家有 `PlayerSword` 组件、父组件 `CharMesh`、attach socket `Bone_R`、StaticMesh `SM_PlayerSword`；
   - 两个材质槽指向 `M_Char_gum2` / `M_Char_gum2_nospec`，材质是 `UMaterial` 且 BaseColor 纹理为 `gum2__dds`；
   - 记录剑组件世界 bounds 与 `Bone_R` 世界位置、两者关系（用于对照源放置）。
3. 画面：PIE 内 `HighResShot` 抓 stand 与 `m_gum_01`（`LingXuJie.AutoDrive 1` 或受控挥剑）至少各一张；
   人眼确认剑在右手、朝向合理。
4. `StopPIE`，编辑器视口恢复 `8950,-6200,3900 yaw 0 pitch -2`。

2026-12-16 实测（最终 `PlayerCharacter` 网格）：

- `PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword`；
  `WEAPON_WORLD_LOCATION` 与 `BONE_R_WORLD_LOCATION` 完全相同（距离 `0.000000 cm`）；
  剑世界 bounds `min=(8896.73,-6304.95,3777.73) max=(9028.57,-6184.40,3813.19)`；
- stand：`Saved/Screenshots/LXJ487_player_sword.png`；`LingXuJie.AutoDrive 1` 的
  `CLIP -> Sword (speed 880)` / `anim_state=Sword`：`Saved/Screenshots/LXJ487_player_sword_swing.png`；
- 完整重建/落地数值见 `Docs/CHARACTER-PLAYER-REBUILD.md` §4。

## 6. 覆盖与盲区

- 覆盖：固定 11210/gum2 身份与材质头（SHA/flag/ShineStrength）、玩家骨架 `Bone_R` 存在、
  官方组件挂接/材质节点/复制资产路径、PIE 读回的组件关系与材质、截图、日志与工作流门禁。
- 盲区（未验证，不得声称）：
  - 其他 5 种武器、装备/衣服/饰品、创建界面 `L_CharMake` 的武器行与 6 种持械站姿（`eMotion_Battle_Gum_Standard + i`）未做；
  - `fShineStrength=0.8` 的完整 D3D 固定管线高光不等价于 UE `UMaterial` 默认 Specular，仅复刻了“0 → Specular=0 / 非 0 → 默认”的开关口径；
  - 未做与 CN2025 客户端同姿态同机位的像素/截图对照；
  - 未做 Shipping/Development 打包的 cook 包含性验证（只在构造里加了硬引用）；
  - 未逐帧检查 walk/run/sword 全部动画，也不证明其他骨架/网格。

## 7. 六种武器映射与创建预览默认剑（LXJ-509，2026-12-17）

- **固定客户端映射已解**（`Tools/creation_part_lists.py` 的 `read_item_col32`/`read_modlist`：
  `client/Resource/ItemList.bin` col32 → `client/Resource/Client/ModList_M/W.bin`）：

| 武器行 | item / col32 | M 模型 | W 模型 | mod_inspect | 客户端挂点（`ShowWeapon`） |
| --- | --- | --- | --- | --- | --- |
| 剑 | 12050 / 21 | `11210` | `w11210` | 0 骨 190v `gum2.tga` | `Bone_R`（`WEAPON_ATTACH_BONENAME_R`） |
| 拳 | 14050 / 330 | `13210` | `w13210` | **96 骨** 2 mesh 各 262v、physique 权重、`k01.tga` | `Bone_R` + `_L` 变体 `Bone_L`（无 `13210_L.mod`，疑同骨架蒙皮件） |
| 刀 | 16050 / 331 | `15210` | `w15210` | 0 骨 132v `do2.tga` | `Bone_R` |
| 枪 | 18050 / 414 | `17250` | `w_17250` | 0 骨 449v `17250.tga` | `Bone_R` |
| 弓 | 20050 / 336 | `19210` | `w19210` | 0 骨 572v `19210.tga`（56% inward normals） | `Bone_L`（`WEAPON_ATTACH_BONENAME_L`） |
| 暗器 | 22050 / 337 | `21210`（另有 `21210_r/l.mod`） | `w21210`（含 R/L 两 mesh）；另有 `w21210_r/l` | 94v/377v `jukwhachim.tga`/`21210.tga` | `_R`/`_L` 变体 → `Bip01 R Forearm` / `Bip01 L Forearm` |

- **创建预览默认剑（LXJ-509）**：`LXJFrontEndModes.cpp` 在每性创建 base（`SK_CreationBase` 95 骨 / `SK_CreationBaseW` 96 骨，
  都有 `Bone_R`/`Bone_L`，PIE 探针）上 `NewObject<UStaticMeshComponent>` 命名 `CreationWeapon`，
  `AddInstanceComponent` + `RegisterComponent` + `AttachToComponent(BasePose, KeepRelativeTransform, "Bone_R")`，
  网格复用既有 `SM_PlayerSword`（`/Game/Moxiang/Skeletal/Characters/m_character_stand/Meshes/SM_PlayerSword`，
  `M_Char_gum2`/`_nospec`）；`ApplyAppearance` 调 `SetPreviewWeaponVisible(World, Sex, Weapon)`：只有
  `Side == 当前性别 && Weapon == 0` 可见——武器行 1–5 的模型尚未导入，选它们时隐藏剑（不显示占位几何）。
  `LingXuJie.CharMakePanelCheck` 增加断言（默认男可见挂在 `Bone_R`、`SM_PlayerSword`；性别右切→女可见男隐藏；
  武器右切到 3→都隐藏；Cancel→男可见）并输出 `INFO weapon: male socket Bone_R parent SkeletalMeshComponent0
  mesh SM_PlayerSword, cancel male=1 female=0`。截图 `Saved/Screenshots/LXJ509_charmake_sword.png`
  （剑在右手、剑身横过身前，客栈大厅背景 + 青绿腰带蓝衣 + 深色靴）。
- **未做**：武器行 1–5 的模型导入/材质/挂点（上表已备好来源与挂点；13210 是 96 骨蒙皮件需按骨骼网格或跟随姿态处理）；
  暗器双持 `_r/_l`；与固定客户端同机位像素对照。

## 8. 武器行 1–5 模型接入（LXJ-513，2026-12-17）

- **资产（Content 不入库，`Tools/export_creation_weapons.py` + `Tools/build_creation_weapons.py` 可重建）**：
  `/Game/Moxiang/Skeletal/CharMakeWeapons/<stem>/<asset>`，X 镜像导出（同 LXJ-512 `mirror_gltf_x`），官方 Interchange
  导入（`bImportMaterials=False`、扁平目录、`AssetName`）：

  | 行 | 网格资产（M / W） | 类型 | 挂点（UE 骨骼名） | 材质（source texture / flag / shine → 资产） |
  | --- | --- | --- | --- | --- |
  | 1 拳 | `13210/SK_CreationWeaponKwonM` / `w13210/SK_CreationWeaponKwonW` | Skeletal（95 / 96 骨） | Leader Pose follower（base 为 leader；两 mesh 各 100% 权重 `Bip01 R/L Forearm`） | `k01.tga` ×2，`0x101` 2SIDE，shine 0 → `M_Char_k01_2s_nospec`（Specular 0，SkeletalMesh usage） |
  | 2 刀 | `15210/SM_CreationWeaponDoM` / `w15210/SM_CreationWeaponDoW` | Static | `Bone_R` | `do2.tga`，`0x1`，shine 0 → `M_Char_do2_nospec`（单面，Specular 0） |
  | 3 枪 | `17250/SM_CreationWeaponChangM` / `w_17250/SM_CreationWeaponChangW` | Static | `Bone_R` | `17250.tga`，`0x101`，shine 0 → `M_Char_17250_2s_nospec` |
  | 4 弓 | `19210/SM_CreationWeaponGungM` / `w19210/SM_CreationWeaponGungW` | Static | `Bone_L` | `19210.tga`，`0x101`，shine 0 → `M_Char_19210_2s_nospec` |
  | 5 暗器 | `21210_r/SM_CreationWeaponAmkiRM`、`21210_l/…LM` / `w21210_r/…RW`、`w21210_l/…LW` | Static | `Bip01-R-Forearm` / `Bip01-L-Forearm` | `21210.tga`，`0x101`，shine 7.0（非 0）→ `M_Char_21210_2s`（two_sided，UE 默认 Specular） |

  材质在 `/Game/Moxiang/Skeletal/CharMakeWeapons/Materials/`，贴图复用 `/Game/Replica/Textures/Character/<tex>__dds`
  （LXJ-454）；静态件材质另设 `used_with_nanite=True`（Interchange 静态网格默认 Nanite，缺 flag 时 PIE 报
  `missing usage flag Nanite`；`build_creation_weapons.py --materials-only` 可幂等补 flag 并存盘）。`13210` 是 96 骨蒙皮件（客户端 `ShowWeapon` 挂 `Bone_R` 并试挂不存在的 `13210_L.mod` → `Bone_L`）；
  UE 用官方 `SetLeaderPoseComponent(BasePose, true)` 让两 mesh 随 base 的 `Bip01-R/L-Forearm` 跟随（创建预览
  hair/face 同机制）。实测导入：Interchange 把骨名净化为 `Bip01-R-Forearm`；男性 `13210` 的第二根骨
  `Bip01 Footsteps` 被丢弃 → 95 骨（同 `SK_CreationBase` 95），女性 `w13210` 96 骨（同 `SK_CreationBaseW` 96）。
- **C++（`LXJFrontEndModes.cpp`）**：`PREVIEW_WEAPON_COMPONENTS[]` 静态件组件（名字 / 行 / 骨骼 / 两性网格，
  `AttachToComponent(BasePose, KeepRelativeTransform, <bone>)` 相对单位、无额外偏移）；`PREVIEW_WEAPON_KWON_MESHES[]`
  follower（tag `CreationPreviewWeapon1` + 性别 tag）；`SetPreviewWeaponVisible` 按 (Sex, Weapon) 切可见性；调试命令
  `LingXuJie.CharMakeWeapon <sex> <row>`。**注意**：每性 base 挂满 6 个静态武器组件后 `AActor::GetActorBounds` 会把
  未显示的长武器/碎片算进去，所以相机取景（`ALXJCharMakePawn::PreviewBodyBounds`）、落地抬升/缩放补偿
  （`PreviewBaseBounds`）与面板 `BaseFeetZ` 一律用 base **骨骼网格组件** 的 `CalcBounds`。
- **验证**：`py Tools/export_creation_weapons.py --check` → `CREATION_WEAPONS_EXPORT: PASS (12/12 models)`（镜像逐值
  err 0）；`py Tools/build_creation_weapons.py --verify-inputs` → `CREATION_WEAPONS_INPUTS: PASS`（14 材质块）；
  `bash Tools/import_creation_weapons.sh` → `CREATION_WEAPONS_BUILD: PASS (12/12)` / `CREATION_WEAPONS_IMPORT: PASS`
  （日志 `Saved/Logs/creation_weapons_import.log`）；`bash Tools/uepy.sh Tools/creation_weapons_check.py` →
  `CREATION_WEAPONS: PASS meshes=12 materials=5 problems=0`（编辑器）与 `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2
  problems=0`（浮窗 PIE）；`CHARMAKE_PANEL: PASS failures=0 | INFO weapons: static=12/12 followers=2/2 rows 0-5 both
  sexes`；截图 `Saved/Screenshots/LXJ513_pie_{sword,kwon,do,chang,gung,amki}.png` + `LXJ513_pie_female_{kwon,do,amki}.png`。
- **盲区**：没有客户端武器站姿截图逐像素对照；拳 `_L` 变体文件缺失（UE 改 Leader Pose）；Shine 只复刻 0/非 0；
  女性剑仍是 `SM_PlayerSword`（w11210 未换）；`w15210` 比男性 15210 小（源数据）；拳/弓站姿根骨抬高约 11 cm 使固定
  机位下拳姿头顶触顶（站姿/机位未改）；C++ 只走 Live Coding（磁盘模块 17:27）。

## 9. 静态武器网格改挂点骨局部空间 `inv(node_matrix)`（LXJ-517，2026-12-17）

**背景**：owner「我感觉男性的体型有点像女性，你是不是哪里搞错了」→ 底层实测创建男装配全是男部件
（`23000 / m_hand01 / 27000 + m_hair01 / m_face01`、男 96 骨骨架关节位置同 `m_body01`、身高 168.8 cm ≈ 客户端
`CHACRACTER_TALL` 170、`Height/Build` 0.5 → 缩放 1.0，女 `w23000/w_body01` 骨架不同 88.6 vs 59.2 cm），无女性数据混入。
观感来自 `m004` 侧转站姿（正面投影肩宽/身高 0.18 vs 参考图/中性 `m001` 0.32）+ **剑挂点错位**：静态武器 `.mod` 的
`node_matrix` 精确等于所挂骨绑定矩阵（11210/15210/17250 = `Bip01 R Hand`、19210 = `Bip01 L Hand`、21210_r/l =
`Bip01 R/L Forearm`，dR 0.000 / dt 0.00，6 个 mod）。客户端公式 `vertex_world = raw × inv(node_matrix) × 骨 result`
（`Saved/scratch/research/GXObject.cpp:392,441,835`；lunaref `geom_obj.cpp` `ResetTransform/CommitDevice`、`object.cpp`
`SetFrame`）。旧导出（`replica_model_gltf.build_model`、批量 `11210` 同）忽略 `node_matrix`、以顶点均值居中 → UE 挂
`Bone_R`（相对单位）得 `(raw − mean) × boneWorld`：11210 握点离手 30 cm、朝向偏 ~90°（离线客户端公式
`Saved/scratch/lxj517/sword_client_m004.png` 剑尖右上 vs UE 公式 `sword_ue_m004.png` 横穿身前 = 修复前 PIE 截图）。

**改动**：
- `Tools/replica_model_gltf.py::build_model(..., bone_local=False)`：True 时每网格对象位置/法线乘 `inv(node_matrix)`
  （行向量）、`centre = [0,0,0]`（原点 = 挂点骨原点，不做顶点均值平移）。
- `Tools/export_creation_weapons.py`：静态武器 `bone_local=True`（`mirror_gltf_x` 不变；创建骨架是镜像导出，网格同规则镜像）；
  `WEAPONS` 加男性剑 `11210 → SM_CreationWeaponSwordM`（共 13 件）；`--check` 新增独立 `bone_local_problems`（导出
  POSITION == cp(raw × inv(node_matrix)) 再镜像，≤1e-4 m）。
- `Tools/build_creation_weapons.py`：`MATERIAL_SPECS` 加 `gum2` 两块（shine 0.8 → `M_Char_gum2` 默认 Specular；shine 0 →
  `M_Char_gum2_nospec` Specular 0；均单面）；`spec_for_texture(texture, block)` 按 block shine 选材质；材质表按材质名索引。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：row 0 `CREATION_SWORD_PATH_M = .../CharMakeWeapons/11210/SM_CreationWeaponSwordM`、
  `_W` 仍 `SM_PlayerSword`；`LXJCreationWidget.cpp` 面板检查期望同步；editor stand-in（`Tools/build_creation_scene.py`、
  `Tools/charmake_scene_check.py`）剑同为新资产。
- 重导 13 glTF；关闭 GUI 编辑器跑官方 commandlet `bash Tools/import_creation_weapons.sh` → `CREATION_WEAPONS_BUILD: PASS (13/13)`。
- 过程坑：只改静态常量表（数据）时 Live Coding 报 succeeded 但 PIE 仍用旧路径（Live Coding 只 patch 函数）→
  `py Tools/editor_restart.py --action close --reason "..."` → `bash Tools/build_all.sh --skip-level`（UBT 真编，模块
  20:03:19）→ `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1`。

**验证**：

```bash
py Tools/export_creation_weapons.py --check
# 期望：每件 static … bone_local<=1e-4  OK；末行 CREATION_WEAPONS_EXPORT: PASS (13/13 models)
py Tools/build_creation_weapons.py --verify-inputs
# 期望：11210 2 block(s): gum2.tga flag=0x1 shine=0.8 -> M_Char_gum2; gum2.tga flag=0x1 shine=0.0 -> M_Char_gum2_nospec … CREATION_WEAPONS_INPUTS: PASS
bash Tools/uepy.sh Tools/creation_weapons_check.py
# 期望：CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0（BOUNDS SM_CreationWeaponSwordM ue=(13.45,78.97,4.21) gltf_bone_local=(13.45,78.97,4.21)）
bash Tools/uepy.sh Tools/creation_weapons_check.py   # 浮窗 PIE
# 期望：CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0（STATIC sex 0 CreationWeapon row 0 mesh=SM_CreationWeaponSwordM）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
```

实测：导出 13/13（`bone_local` max err 1.4e-8..1.2e-7 m）；`--verify-inputs` 13 models / 16 material blocks / 7 materials PASS；
commandlet 导入 `CREATION_WEAPONS_BUILD: PASS (13/13)`（`Saved/Logs/creation_weapons_import.log`，新材质 `M_Char_gum2` /
`M_Char_gum2_nospec`，读回 bounds 55 行见 NEXT-SESSION 559）；`CHARMAKE_PANEL: PASS failures=0 | INFO weapon: male socket
Bone_R … mesh SM_CreationWeaponSwordM, cancel male=1 female=0`；截图 `Saved/Screenshots/LXJ517_charmake_male_sword.png`
（浮窗 PIE 默认男性创建预览：右手握柄在腰侧、剑尖斜向画面右上，与离线客户端公式 `sword_client_m004.png` 同向；
对照图 `Saved/scratch/lxj517/after_client_vs_pie.png`）、编辑器视角 `Saved/scratch/lxj517_view2.png`。

**盲区**：世界玩家 `SM_PlayerSword`（`/Game/Replica/Characters/Character/11210` 复制件，世界玩家 `SK_Man` 未镜像、与创建骨架
手性相反）仍是旧模型空间网格、未修（另案）；女性 row 0 仍 `SM_PlayerSword`（w11210 未导出）；默认站姿 `m004` 与
`m_hair01` 刘海遮眼属客户端源码动作/原部件数据，未改；`eMotion_Battle_Gum_Standard` 数值仍是推断（4）；无原作创建界面截图
可逐像素对照。

## 10. 世界玩家镜像统一手性 + 骨局部 `SM_PlayerSword` + 站立朝向修正（LXJ-519，2026-12-18）

**背景**：LXJ-517 遗留：世界玩家 `ALXJCharacter` 的网格 `character_current/m_character_stand.gltf` 以 `--u-islands`
导出、未镜像（骨架 `Bone_R` x=`-0.257`，创建基镜像后 `+0.266`，与创建骨架手性相反），`SM_PlayerSword` 是旧
`/Game/Replica/Characters/Character/11210` 复制件（模型空间居中，origin `(-1.38,0.02,-11.15)` extent `(9.68,12.93,78.57)` cm），
不是客户端公式的骨局部网格。

**改动**：
- `Tools/export_player_character.py`：去 `--u-islands`，加 `--mirror-x --no-part-mirror`（与创建部件 LXJ-512 同规则：X 镜像 + 作者原始 UV；
  7 部件与 4 条 `man.chx` clip 不变）；新增 `--check`：对同一输入做未镜像 raw 构建，逐值断言导出的 POSITION/NORMAL/绕序/节点 TRS/动画/IBM
  = S·raw（复用 `export_creation_weapons.mirror_problems`）且 TEXCOORD_0 未变（= 作者原始 UV）。重导
  `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`；与旧 glTF 离线比对 POSITION/NORMAL err 0、绕序 0、节点 0、
  IBM 0/96、动画 378 轨 0；UV 1264/1500 顶点变化（旧 u-islands 被去掉）；骨架 `Bone_R` x −0.257 → **+0.257**（`creation_base` +0.266）。
- `Tools/build_player_weapon.py`：`SM_PlayerSword` 改为官方 Interchange 路径（`InterchangeGenericAssetsPipeline` + `AssetImportTask`
  `replace_existing=True`，`asset_name=SM_PlayerSword`、`import_materials=False`、`recompute_normals=False`）导入与创建男剑同源的
  `batch/creation_weapons/11210.gltf`（骨局部 `raw × inv(node_matrix)` + mirror-x）；已有资产 bounds 已符合 glTF 时跳过导入（幂等
  `RERUN_CHANGED: 0`）；`material_state`/`ensure_material` 增加 `used_with_nanite` 检查；`check_mesh` 增加骨局部 bounds 断言
  （glTF accessor → UE 轴 `(x,z,y)`：origin `(-10.12,-40.14,3.66)` extent `(13.45,78.97,4.21)` cm）。
- `Tools/player_weapon_check.py`：新增 `SWORD_LOCAL_BOUNDS`（骨局部 glTF 逐值 ±0.6 cm）与 `BONE_R_RIGHT_SIDE_DOT`
  （`Bone_R` 世界位置在 actor right 上的投影必须 >0）。
- `Source/LingXuJie/LXJCharacter.cpp`（**额外修正**，card 允许「如真需要才 Live Coding 并注明」）：`PlayerBodyRotation = FRotator(0,90,90)`
  （构造与 `BeginPlay` 都设，后者让 Live Coding 在本进程立即生效）；原 `(0,180,90)` 是对 2026-11-29 旧 batch glTF（根骨旋转不同）测的，
  LXJ-487 换当前导出后世界玩家一直面朝 **+Y 侧向 90°**（轴探针：`FRotator(0,180,90)` 下 asset −Z(脸) → +Y；before probe `Bone_R`
  right_dot `-22.36`）；改后 asset −Z→+X（胶囊前方）、asset +X(解剖右)→+Y，`Bone_R` right_dot `+17.333`，截图背对镜头面向大门。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`PREVIEW_WEAPON_COMPONENTS` row 0 的两个路径从匿名命名空间指针变量改为内联 `TEXT` 字面量
  （Live Coding 只 patch 了 LXJCharacter.cpp 后，那两个指针在静态表里读成 null → `weapon mesh missing ((null))`、两性缺
  `CreationWeapon`；改内联字面量 + `build_all.sh --skip-level` + 重开编辑器后正常）。

**验证（2026-12-18 实测）**：

```bash
py Tools/export_player_character.py
# 期望/实测：mirror-x: reflected the whole model across X ...；PLAYER_CHARACTER_EXPORT: PASS (…/character_current/m_character_stand.gltf)
py Tools/export_player_character.py --check
# 实测：mirror: err_pos=0.00e+00 err_nrm=0.00e+00 uvs_identical=True；PLAYER_CHARACTER_CHECK: PASS (mirror == S*raw, authored UVs)
py Tools/build_player_weapon.py --verify-inputs
# 实测：SWORD_GLTF: bone_local origin=(-10.12, -40.14, 3.66) extent=(13.45, 78.97, 4.21)；INPUTS: PASS
bash Tools/uepy.sh Tools/build_player_character.py
# 实测：PLAYER_CHARACTER_BUILD: PASS（slots=15 bad_material=0 bones=95 Bone_R=True）
bash Tools/uepy.sh Tools/build_player_weapon.py
# 实测：SWORD_MESH: …/SM_PlayerSword slots=2 bounds_origin=(-10.116,-40.135,3.657) bounds_extent=(13.446,78.966,4.213) gltf_expected=(-10.12,-40.14,3.66)/(13.45,78.97,4.21)；PLAYER_WEAPON: PASS；再跑 RERUN_CHANGED: 0
bash Tools/uepy.sh Tools/player_weapon_check.py   # L_ReplicaMap17 PIE
# 实测：WEAPON_TO_BONE_R_DISTANCE_CM: 0.000000；BONE_R_RIGHT_SIDE_DOT: 17.333；SWORD_LOCAL_BOUNDS: origin=(-10.12,-40.14,3.66) extent=(13.45,78.97,4.21) gltf_bone_local=(…)/(…)；PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 实测：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 实测：RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
py Tools/preflight.py
# 实测：PREFLIGHT: ready
```

- 世界 PIE（`L_ReplicaMap17`，`StartPIE {"options":{}}`，UBT 模块 + 重开编辑器后）：`player_weapon_check.py` PASS（上述值）；
  日志 `CLIPS: stand=ok walk=ok run=ok sword=2.03s`、`FEET: bind 168.88 cm, scale 0.953, sole -79.10, rel Z -14.59`、
  `SWORD: SM_PlayerSword attached to CharacterMesh0 / Bone_R`、`FEET ONCE: soles 3701.4 capsule 3722.9 delta +21.4`；
  AutoDrive 日志 `CLIP -> Run` → `CLIP -> Walk` → `CLIP -> Stand` → `CLIP -> Run` → `AUTODRIVE: swing at 2.5s` → `CLIP -> Sword` → `CLIP -> Stand`；
  HighResShot 截图 `Saved/Screenshots/LXJ519_player_stand.png`（背视：面向大门，剑斜背在背上）、`LXJ519_player_run.png`（奔跑背视）、
  `LXJ519_player_sword.png`（`m_gum_01` 挥剑，`anim_state=Sword`）；改前 `LXJ516_player_stand.png` 为侧向 90° 站姿。
- 创建预览回归（`L_CharMake`）：`charmake_scene_check.py` PASS（actors=65）；浮窗 PIE `charmake_panel_check.py` PASS
  （`INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes`、`INFO weapon: male … mesh SM_CreationWeaponSwordM, cancel male=1 female=0`）；
  `creation_weapons_check.py` 编辑器 `CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0`（BOUNDS 11 行 ue == gltf_bone_local），
  浮窗 PIE `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`（`STATIC sex 1 CreationWeapon row 0 mesh=SM_PlayerSword`）；
  `StopPIE` → 创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `CHARMAKE_SCENE: PASS failures=0` → `Status.ps1`：level L_CharMake
  65 actors、windows none。
- 门禁：`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、
  `harvest_skill --check up to date`、`retro check OK (99 lessons, L098/L099)`。

**盲区**：无与原客户端同姿态同机位像素对照（截图仅与离线镜像等式/旧图对照）；4 条 clip 仍是 `m001/m002/m003 + m_gum_01`（未改持械
walk/run 动作）；女性创建 row 0 已由 LXJ-520 换为 `SM_CreationWeaponSwordW`（w11210 骨局部镜像，见 §11）；世界玩家服装仍为
23250/27250（不换创建默认 23000/27000，世界外观继续暂停）；旧 `m_character_stand/SK_Man` 资产保留未重建；未跑 `run_tests.sh`
（无玩法逻辑改动，仅 C++ 旋转常量与静态路径表）；未做打包/cook。

## 11. 创建预览女性剑 `w11210` 骨局部镜像导入 `SM_CreationWeaponSwordW`（LXJ-520，2026-12-18）

**背景**：LXJ-517/519 遗留——创建武器行 0（剑）的女件仍用共享男件 `SM_PlayerSword`（LXJ-519 后为男 11210 的骨局部镜像网格；
女性源是 `w11210.mod`：0 骨 190v/310tri、2 个 `gum2.tga` 块 `flag=0x1` shine 0.8/0.0、与 11210 同拓扑但长度不同（导出骨局部
UE extent `(15.19,65.89,2.85)` cm vs 男 `(13.45,78.97,4.21)`））。

**改动**：
- `Tools/export_creation_weapons.py`：`WEAPONS` 加 `w11210 → SM_CreationWeaponSwordW`（row 0 female static；共 14 件）；
  `replica_model_gltf.build_model(..., bone_local=True)` + `mirror_gltf_x`（与男剑同规则：`raw × inv(node_matrix)` 再镜像）。
  注意 `w11210` 的 `node_matrix` **不等于**女性 rig（`w_hair01`/`w_body01`/`w23000`/`w_hand01` 等 96 骨 mod）的
  `Bip01 R Hand` 绑定矩阵（max diff 24.8；女性静态件里只有 `w_17250`/`w21210_r/l` 精确等于骨绑定矩阵），按客户端公式对存储矩阵原样
  应用 `inv(node_matrix)`，不替换为骨绑定。
- 重导 `Assets/Moxiang/ue_import/batch/creation_weapons/w11210.gltf`（文本；其它 13 件字节不变）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`PREVIEW_WEAPON_COMPONENTS` row 0 女路径 →
  `/Game/Moxiang/Skeletal/CharMakeWeapons/w11210/SM_CreationWeaponSwordW.SM_CreationWeaponSwordW`；
  `Source/LingXuJie/LXJCreationWidget.cpp`：`WeaponExpect` row 0 女名 → `SM_CreationWeaponSwordW`。
- `Tools/creation_weapons_check.py`：`MESHES` 加 `w11210`（14 网格/7 材质）；`STATIC_ROWS` 女 row 0 → `SM_CreationWeaponSwordW`。
- 官方 commandlet 导入（关 GUI 编辑器）：`bash Tools/import_creation_weapons.sh` → `CREATION_WEAPONS_BUILD: PASS (14/14)`，
  二次跑仍 PASS 14/14（幂等）；UBT `bash Tools/build_all.sh --skip-level`（`Result: Succeeded`，模块 13:44:50）→ 重开编辑器。

**验证（2026-12-18 实测）**：

```bash
py Tools/export_creation_weapons.py
# 实测：w11210 static SM_CreationWeaponSwordW 1 prim(s) w11210_mat0, w11210_mat1；CREATION_WEAPONS_EXPORT: PASS (14/14 models written to …)
py Tools/export_creation_weapons.py --check
# 实测：w11210 static SM_CreationWeaponSwordW err_pos=0.00e+00 err_nrm=0.00e+00 bone_local=2.69e-08 OK；CREATION_WEAPONS_EXPORT: PASS (14/14 models)
py Tools/build_creation_weapons.py --verify-inputs
# 实测：w11210 2 block(s): gum2.tga flag=0x1 shine=0.8 -> M_Char_gum2; gum2.tga flag=0x1 shine=0.0 -> M_Char_gum2_nospec；weapon mod sources: 14 models, 18 material blocks checked, 7 materials in plan；CREATION_WEAPONS_INPUTS: PASS
bash Tools/import_creation_weapons.sh
# 实测：CREATION_WEAPONS_BUILD: PASS (14/14)；CREATION_WEAPONS_IMPORT: PASS（Saved/Logs/creation_weapons_import.log）；第二遍仍 PASS (14/14)
bash Tools/uepy.sh Tools/creation_weapons_check.py
# 实测：BOUNDS SM_CreationWeaponSwordW ue=(15.19,65.89,2.85) gltf_bone_local=(15.19,65.89,2.85)；CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0（BOUNDS 12 行）
bash Tools/uepy.sh Tools/creation_weapons_check.py   # 浮窗 PIE
# 实测：STATIC sex 1 CreationWeapon row 0 mesh=SM_CreationWeaponSwordW；CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE
# 实测：CHARMAKE_PANEL: PASS failures=0 | INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes | INFO weapon: male … mesh SM_CreationWeaponSwordM, cancel male=1 female=0
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 实测：CHARMAKE_SCENE: PASS failures=0（actors=65）
bash Tools/log_scan.sh
# 实测：RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
py Tools/preflight.py
# 实测：PREFLIGHT: ready
```

- 截图：浮窗 PIE 发 `LingXuJie.CharMakeWeapon 1 0` 后 HighResShot → `Saved/Screenshots/LXJ520_charmake_female_sword.png`
  （侠女绿袍在客栈大厅，右手握 `w11210` 剑、剑柄在手、剑身斜向下，无错位拉伸）。
- 回归：`StopPIE` → 创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `CHARMAKE_SCENE: PASS failures=0` → `Status.ps1`：
  level L_CharMake 65 actors、windows none；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、
  `harvest_skill --check up to date`、`retro check OK (100 lessons, L100)`。过程：`editor_restart.py --action close` ×2（commandlet 14 件 +
  幂等复跑）→ `import_creation_weapons.sh` → `build_all.sh --skip-level` → `EditorGuard restart` → `SetupLayout`。

**盲区**：无原作女性创建界面截图逐像素对照（仅按客户端公式导出 + PIE 截图人工确认握持观感）；`w11210.node_matrix` 与女性 96 骨 rig
的 `Bip01 R Hand` 绑定矩阵不相等（见上），握持姿态/位置未与客户端实际渲染对照；女性 row 0 仍挂 `Bone_R` 无额外偏移（客户端
`ShowWeapon` 语义）；其余武器行既有现象（w15210 较小、拳/弓站姿根骨抬高、shine 只做 0/非 0、`w_face07` 缺源）未改；未跑 `run_tests.sh`
（无玩法逻辑/反射改动，仅 C++ 静态字符串路径与检查期望）；未做打包/cook。

## LXJ-587：世界玩家按建角所选武器显示（2026-12-27）

有已提交角色 def 时，世界玩家（`L_ReplicaMap17`）的武器不再固定 `SM_PlayerSword`：`ApplyCreationDef` 按 def 的
`Weapon` 0..5 与 `LXJFrontEndModes.cpp` 的 `PREVIEW_WEAPON_COMPONENTS` 同一张表挂 creation 武器 —— 剑/刀/枪挂
`Bone_R`、弓挂 `Bone_L`、暗器 R/L 挂 `Bip01-R/L-Forearm`（`LXJWeapon0/1` 静态组件，`SM_CreationWeapon*` 资产），
拳（row 1）是 `LXJCreationKwon` skinned follower（`SetLeaderPoseComponent`）。旧 `PlayerSword` 组件在应用 def 后
隐藏；**无 def 的直开 PIE 仍走 `SM_PlayerSword`**（`player_weapon_check.py` 的 `PLAYER_SWORD: PASS ... SM_PlayerSword`
只覆盖这条无 def 路径，有 def 的世界武器证据见 CHARACTER-PLAYER-REBUILD §8 的 PIE 截图 `LXJ587_pie_world_male_weapon1/2.png`）。
世界攻击仍播 `m_gum_01` 剑击切片，非剑武器的持械 walk/run/sword 动作未做（见 §8 盲区）。
