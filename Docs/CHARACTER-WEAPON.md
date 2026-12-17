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
- 模型自身：11210 的 2 个对象没有骨骼（`mod_inspect`：0 bones），其顶点与 `NODE_TM` 一起由导出器
  烘焙成 glTF 网格；因此“挂到 `Bone_R`、相对变换单位”就是原作 `Attach` 的 UE 对应——**不在 UE 里
  再手调位置/旋转/缩放**。这与 `CHARACTER-RENDERING-PIPELINE.md` §2 的 BONE.v3Offset 规则同类：
  源模型自己的节点变换已经是它的本地放置。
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
