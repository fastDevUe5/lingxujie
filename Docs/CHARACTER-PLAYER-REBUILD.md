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
