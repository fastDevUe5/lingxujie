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
