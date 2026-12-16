# 任务卡：LXJ-487（character · 玩家角色重建 + 默认剑挂 Bone_R）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`（工作提交时卡先 done；handoff 指针随后把 `current.json` 改为 done）。
> scope：`character`；基线提交：`9495c8c`（LXJ-486 done 指针）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/CHARACTER-WEAPON.md`、`Docs/CHARACTER-PLAYER-REBUILD.md` 与 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

`L_ReplicaMap17` PIE 里的玩家角色（`ALXJCharacter`）显示为**当前固定客户端源重建的正确网格与 4 条现有动画**（旧 2026-11-29 `m_character_stand.gltf`/旧 `SK_Man` 在 PIE 中蒙皮爆炸），身高按既有约定 161 cm、脚落胶囊底；右手 `Bone_R` 显示默认剑 `11210`（`gum2` 材质）。只做默认剑与玩家角色显示，不改创建界面、其他 5 类武器、装备、地图。

## 验证中发现的两个既有缺陷（本卡内修）

1. **角色尺寸/悬浮**：`SK_Man` 局部 Y 才是身高轴（组件 roll 90），但 `BeginPlay`/`ApplyCreationDef`
   用 `BoxExtent.Z` 算 `BindHeight=92.37 cm`、`scale=1.743`，实际约 294 cm 且悬浮。
   修法：`BindHeight`/`SoleOffset` 改取局部 Y（`CharacterHeightCm=161`、胶囊、移动不动）。
2. **旧玩家网格爆炸**：PIE 中旧 `m_character_stand`/`SK_Man` 是散乱三角形（2026-11-29 导出早于后续
   导出器修复）；先用新 namespace 重导验证，再由 `BuildCharacter` 重新导入当前固定客户端 7 个部件 +
   4 条动画。见 `Docs/CHARACTER-PLAYER-REBUILD.md`。
   **Live Coding 不重跑构造里的 static `FObjectFinder`**：路径改了但 PIE 仍用旧网格，所以在
   `BeginPlay` 也按路径 `LoadObject` 一次；fresh start 时构造硬引用与它同一资产。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 527 节。
- `Docs/CHARACTER-RENDERING-PIPELINE.md` §2/§4；`Docs/CHARACTER-PIPELINE.md`；`Docs/tasks/LXJ-464-character-model-import.md`。
- `Tools/character_options.py`（默认武器 12050 剑 → 11210）、`Assets/UI/char_make_options.json`。
- 固定客户端载荷：`moxiang-study/extracted/Character/11210.mod`、`gum2.dds`、`m_body01.mod` 等；
  `m_gum_01.anm` 在 `Saved/CharacterExtraction/.../character_motion_sources/`，`walk_default`/`run_default`
  在 `moxiang-study/extracted/Titan/`，`stand_default` 在 `Assets/Moxiang/client_sources/anm/`。
- 既有先例：`Tools/build_character.py`（材质/槽位写回）、`Tools/export_mod_anim_gltf.py`、
  `Tools/build_character_replica.py`（官方材质节点与 usage 标记）。

## 官方机制三问

1. **官方机制**：`UStaticMeshComponent` 挂到 `USkeletalMeshComponent` 骨骼 =
   `USceneComponent::SetupAttachment`（`SceneComponent.h:734`）/`AttachToComponent`（`:752`），
   按骨名取变换用 `USkinnedMeshComponent::GetSocketTransform`（`SkinnedMeshComponent.h:1360`）；
   静态网格用 `UStaticMeshComponent::SetStaticMesh`（`StaticMeshComponent.h:450`）。
   glTF 导入用官方 Interchange（`UAssetImportTask`），材质用官方 `UMaterial` +
   `UMaterialEditingLibrary` 的 `MaterialExpressionTextureSample`/`connect_material_property`，
   资产复制用 `EditorAssetLibrary::duplicate_asset`。
2. **官方名字**：`UStaticMeshComponent`、`USceneComponent::SetupAttachment/AttachToComponent`、
   `FAttachmentTransformRules::KeepRelativeTransform`、`USkeletalMesh`、`UAnimSequence`、
   `UMaterial`、`MaterialExpressionTextureSample`、`EditorAssetLibrary::duplicate_asset`。
3. **我们与官方的差**：旧 `SK_Man` 由 2026-11-29 的旧导出生成，与当前导出器修复不一致，PIE 中爆炸；
   且玩家没有武器组件，`m_gum_01` 挥剑时手里无剑；默认剑 `11210` 导入后两槽是 `WorldGridMaterial`。
   现在按官方导入/组件/材质路径补齐，不写自定义渲染或逐帧跟随。

## 允许修改

- 新增 `Tools/export_player_character.py`（纯 Python 导出 7 部件+4 动画）、`Tools/build_player_character.py`
  （编辑器导入 + 按槽名复用旧材质 + 清 importer MIC）、`Tools/build_player_weapon.py`、`Tools/player_weapon_check.py`。
- `Source/LingXuJie/LXJCharacter.cpp`：重建角色路径/4 动画硬引用与 BeginPlay LoadObject、身高轴修正、
  运行时 `UStaticMeshComponent` 挂 `Bone_R`；**不新增 UPROPERTY/UFUNCTION/UCLASS 成员**（走 Live Coding）。
- `Content/Moxiang/Skeletal/Characters/PlayerCharacter/**`（新玩家资产）、
  `Content/Moxiang/Skeletal/Characters/m_character_stand/Meshes/SM_PlayerSword`、
  `Content/Moxiang/Skeletal/Characters/m_character_stand/Materials/M_Char_gum2*`；
  旧 `m_character_stand/SK_Man` 保留作材质来源/回滚。
- `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`（文本 glTF 入库；bin 被 gitignore，由工具重建）；
  `Assets/Map/log_allowlist.json`（只加已定位并修复的一次性探针 traceback，count=1）。
- 新增 `Docs/CHARACTER-WEAPON.md`、`Docs/CHARACTER-PLAYER-REBUILD.md`；更新本卡、`NEXT-SESSION`、`current.json`。
- 临时脚本/截图放 `Saved/scratch/`、`Saved/Screenshots/`。

## 禁止

- 不改旧 `m_character_stand` 的 `SK_Man`/骨架/旧动画（保留回滚）；不改 LXJ-464 的
  `/Game/Replica/Characters/**`、`Content/Replica/**` 与贴图导入资产；不改地图/关卡/灯光/相机默认。
- 不改创建界面（`L_CharMake`）、其他 5 类武器、装备、女性/身高体型；不做 `stand_gum` 等新持械站姿。
- 不关闭/重启编辑器（无类布局改动，必须走 `Tools/live_compile.ps1`）；不跑 `Tools/RunGame.ps1`；
  不批量 GUI 保存 >12 资产；不以改阈值/删测试/白名单掩盖真实错误。
- 不凭目测硬调剑的位置/旋转/缩放：按源数据（武器自身节点变换已烘焙；原作 `AttachWeapon` 无额外偏移
  ⇒ 相对 `Bone_R` 单位变换）实现；若不对，写卡点报告。

## 执行步骤

1. 冻结输入：`11210.mod` SHA-256 `3f9c6402…d0e9c9`、`gum2.dds` SHA-256 `a0138d43…41f766bc3`；核对材质块
   flag=`0x1`、槽 0/1 `fShineStrength=0.8/0.0`；核对 `/Game/Replica/Characters/Character/11210` 与
   `/Game/Replica/Textures/Character/gum2__dds` 存在。核对玩家 7 部件/4 动画在固定客户端抽取中存在。
2. `py Tools/export_player_character.py`：用当前 exporter 导出 7 部件 + stand/walk/run/m_gum_01 到
   `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`；期望 `PLAYER_CHARACTER_EXPORT: PASS`。
3. `bash Tools/uepy.sh Tools/build_player_character.py`：Interchange 导入新 namespace `PlayerCharacter`，
   按槽名复用旧玩家 `M_Char_*` 材质，删 importer MIC；期望 `PLAYER_CHARACTER_BUILD: PASS`（15 槽、95 骨、
   `Bone_R=True`）。
4. `bash Tools/uepy.sh Tools/build_player_weapon.py`：复制 `11210` → `SM_PlayerSword`，建 `M_Char_gum2`/
   `M_Char_gum2_nospec`（`gum2__dds`，槽 0/1，Opaque、单面、`MATUSAGE_STATIC_MESH`）；第二次 `RERUN_CHANGED: 0`。
5. `LXJCharacter.cpp`：角色路径/动画改为 `PlayerCharacter/SK_ManImport/...` + BeginPlay LoadObject；身高轴改 Y；
   运行时创建 `PlayerSword` 并挂 `Bone_R`（相对单位）；`Tools/live_compile.ps1` 期望 `Live coding succeeded`。
6. `L_ReplicaMap17` StartPIE（`options:{}`）：`bash Tools/uepy.sh Tools/player_weapon_check.py` 期望
   `PLAYER_SWORD: PASS`；`HighResShot` stand 与 `LingXuJie.AutoDrive 1` 的 `Sword` 画面；`StopPIE` 并 `reset_view.py`。
7. 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、
   `bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
   可跑则 `bash Tools/run_tests.sh`。卡改 `done`，工作提交后用 `py Tools/handoff.py --spec Saved/scratch/handoff.json`
   写 NEXT-SESSION 与 current.json 指针提交。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready

py Tools/export_player_character.py
# 期望末行：PLAYER_CHARACTER_EXPORT: PASS (...)

bash Tools/uepy.sh Tools/build_player_character.py
# 期望：PLAYER_CHARACTER_BUILD: PASS（slots=15 bad_material=0 bones=95 Bone_R=True）

bash Tools/uepy.sh Tools/build_player_weapon.py
# 期望：PLAYER_WEAPON: PASS；第二次运行 RERUN_CHANGED: 0

bash Tools/uepy.sh Tools/player_weapon_check.py
# （PIE 中）期望：PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword

bash Tools/log_scan.sh
# 期望：RESULT: 0
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望末行：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：固定客户端 7 部件 + 4 动画的当前导出/导入、新玩家 namespace 的 15 槽真材质与 95 骨/Bone_R、
  默认剑 11210 的源身份/材质头/挂 Bone_R、PIE 读回（attach/材质/世界 bounds）、stand 与 Sword 画面、
  尺寸/落地日志、门禁。
- 盲区（未验证不得声称）：不覆盖创建界面武器行、其他 5 类武器、`stand_gum`/持械站姿、装备/饰品、
  女性/身高体型；不做 CN2025 同机位像素对照；未复刻 `fShineStrength=0.8` 的完整 D3D 高光；未做
  Shipping/Development cook 验证（仅保留构造硬引用；BeginPlay 另有 LoadObject）；未逐帧验证全部动画。

## 止损

同一问题两轮没有新证据即停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）。不得用偏移/缩放硬凑、
改阈值、删测试或非官方绕路。Live Coding 失败且不是代码错误时按 AGENTS 停下问 owner，不自行重启。

## 交接

- 完成后：结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 `Docs/NEXT-SESSION.md` 第 528 节 / handoff `work_commit`。
- 验收：`PLAYER_CHARACTER_EXPORT: PASS`、`PLAYER_CHARACTER_BUILD: PASS`（15 槽 / 95 骨 / `Bone_R`）、`PLAYER_WEAPON: PASS`（二次 `RERUN_CHANGED: 0`）、PIE `PLAYER_SWORD: PASS`（socket=`Bone_R`、2 材质 `gum2__dds`）、`FEET: bind 168.88 / scale 0.953`、`FEET ONCE delta -104.6`。
- 偏差与风险：旧 `m_character_stand` 资产保留（材质来源/回滚）；旧网格爆炸原因未逐项二分；未做 CN2025 像素对照、打包 cook 或全项目自动化测试。
- 完整证据：`Docs/CHARACTER-WEAPON.md`、`Docs/CHARACTER-PLAYER-REBUILD.md`、NEXT-SESSION 第 528 节；截图 `Saved/Screenshots/LXJ487_player_sword.png` 与 `LXJ487_player_sword_swing.png`。
