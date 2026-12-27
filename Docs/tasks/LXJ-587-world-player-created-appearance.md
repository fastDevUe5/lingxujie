# 任务卡：LXJ-587（character · 世界玩家显示建角结果：创建部件组合 + 世界动画，替代固定 SK_Man）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`a55fafc`（owner 2026-12-27：「这场景中的角色 怎么跟创建后的不一样，差别很大」）。

## 唯一目标

进入世界（`L_ReplicaMap17`，PIE 或 Shipping 启动器链路）的玩家角色要显示为**建角的结果**，与 `L_CharMake`/`L_CharSelect` 里看到的拼装一致，而不是固定 `SK_Man`：

- 外形：`Sex` 选 base（男 `23000+m_hand01+27000` / 女 `w23000+w_hand01+w27000`）+ `Hair`/`Face` 选对应 follower（`SetLeaderPoseComponent` 挂在 base 上）+ `Weapon` 选 6 行武器（剑/拳/刀/枪/弓/暗器）+ `Height`/`Build` 缩放；
- 动画：stand/walk/run/sword 在该 sex 的 creation base 自己骨架上播 —— 给两性 creation base 增导世界切片：male `m001/m002/m003/m_gum_01`、female `w001/w002/w003/w_gum_01`（`stand_default` 已有）。
- 验收：PIE（男默认、男非默认 hair/face、女）+ Shipping 真启动启动器链路建角进世界，世界角色与 `L_CharSelect` 同角色并排对照一致；`RunTests`/三 scene check/门禁全过。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §628、§536/§537/§538（LXJ-495/496/497 世界外观 spike 的证据与已知坑）
- `Source/LingXuJie/LXJCharacter.cpp`（构造里的固定 `SK_Man`/4 条动画、BeginPlay 的 `FEET`/`PlayerSword`、`ApplyCreationDef` 目前只设缩放）、`LXJGameMode.cpp`（StartPlay→ApplyCreationDefToPlayer）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`ALXJCharMakeGameMode::SpawnPreviewCharacter`/`ApplyAppearance`/`ApplyPreviewScale`、`PREVIEW_WEAPON_COMPONENTS` 6 行武器表、hair/face follower 拼装）、`LXJCharMakePawn.cpp` 注释
- `Source/LingXuJie/LXJCreationWidget.cpp:2200-2490`（LXJ-495/496 的 `WorldAppearanceSpike`/`Reset` 官方 `SetLeaderPoseComponent` 机制，现仍在模块里）
- `Tools/export_creation_parts.py`（base job 的 clips/motions、`--only`/`--check`）、`Tools/build_creation_parts.py`（`--library/--only` 重导）、`Tools/extract_character_sources.py`（`CHARACTER_MOTION_ANMS`）、`Tools/creation_motions_check.py`（base glTF clip 名门禁）
- `Assets/UI/character_creation_parts.json`（base = 23000/hand/27000；男 rig `m_body01`，女 base_rig `w_hair01`）；`Docs/CHARACTER-PLAYER-REBUILD.md`
- 证据：`Saved/Screenshots/LXJ587_created_vs_world_character.png`（建角/选角 vs 世界）、`LXJ496_male_spike.png`（男 base follower 衣服对、头发/脸没出来）、`LXJ497_male_hair2_face1.png`

## 允许修改

- `Tools/extract_character_sources.py`：提取 `w002.anm`/`w003.anm`/`w_gum_01.anm` 进 `Assets/Moxiang/client_sources/anm/`（若 Character.pak 里确实有）
- `Tools/export_creation_parts.py`：base job 增加世界 clip（`walk_default`/`run_default`/`m_gum_01` 两性来源：m002/w002、m003/w003、m_gum_01/w_gum_01），保持 `--clip-names`
- `Tools/creation_motions_check.py`：base glTF 期望 clip 集合与新增世界切片同步（按事实加，不放宽 cloth 角度阈值；若世界切片 cloth 角超限先查是否真会折成尖刺，不靠调阈值通过）
- `Assets/Moxiang/ue_import/batch/creation/creation_base*.gltf`（重新生成）；重导 `Content/Moxiang/Skeletal/CreationParts/creation_base/**`、`CreationPartsW/creation_base_w/**`（2 base + 新动画，不超过 12 条，编辑器内）
- `Source/LingXuJie/LXJCharacter.cpp`（`ApplyCreationDef` 按 def 换 base/骨架动画、hair/face follower、武器；BeginPlay 默认路径不改；**尽量不改 .h、不加新成员**，运行时组件用名字管理）
- `Docs/tasks/LXJ-587-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、`Docs/CHARACTER-PLAYER-REBUILD.md`/`Docs/CREATION-PLAN.md`/`Docs/SKILL-MAP-RECON.md`（同步）、教训、`Saved/Screenshots/LXJ587_*`、`Saved/scratch/lxj587/*`、`Saved/Package/Shipping/**`（重烤）

## 禁止

- 不改 17 图/103 场景/角色创建库的资产清单、贴图、材质、布局；不改 `L_CharMake`/`L_CharSelect` 场景演员；不改 `apply creation` 之外的走/跑/跳/战斗逻辑与数值。
- 不改 `WorldMap()`/`MapsToCook`（LXJ-586 刚定）；不改创建面板布局；不改启动器/编辑器窗口尺寸。
- 不用非官方做法（手改骨架/在 rig 上重索引女性 base 的老路 LXJ-496 已证失败）；不用改阈值/删检查/假动画掩盖。
- 不绕过 `editor_restart.py` 关/重启编辑器、不 `--force`；不动用户 `Assets.zip`/`Content.zip`；测试存档/临时局内文件验完清掉恢复基线。

## 执行步骤

1. 认领（本卡 + `current.json` `in_progress` + commit）。
2. 数据：`py Tools/extract_character_sources.py`（加 w002/w003/w_gum_01）→ 确认 `Assets/Moxiang/client_sources/anm/` 有 3 个新文件；`export_creation_parts.py` 加世界 clip → `--check` → 重导两性 `creation_base` glTF；编辑器 `bash Tools/uepy.sh Tools/build_creation_parts.py --library male --only creation_base`、female `creation_base_w`；`creation_motions_check.py` 期望同步并 PASS；确认动画资产 `SK_CreationBase<clip>`/`SK_CreationBaseW<clip>` 存在且骨数/骨架正确。
3. C++（只 cpp，走 `live_compile.ps1`）：`ALXJCharacter::ApplyCreationDef(Definition)`：按 `Sex` 把 `Body` 换成 creation base、装载并切换 4 条世界动画（stand/walk/run/sword，`SwordLength` 重算，`CurrentAnimAsset` 置空重播）；按 `Hair`/`Face` 建/换 follower 组件（`SetLeaderPoseComponent(Body)`，名字固定便于重入）；按 `Weapon` 换武器组件（复用 `PlayerSword` 或运行时静态/骨骼组件，6 行按 `PREVIEW_WEAPON_COMPONENTS` 的资产与 Bone；拳 = skinned follower）；算 base scale/RelZ（用新 mesh 的 Y bounds 与 `CharacterHeightCm`），`bFeetAdjusted=false` 重新落地；日志 `CHAR: appearance ...`（sex/hair/face/weapon/base/followers）。
4. PIE 验证（`L_CharMake` 浮窗 PIE → flow API 提交 def → `L_CharSelect` → `SelectEnterKey` → `L_ReplicaMap17`；或等价的真实按钮路径）：男默认 `0/0/0/0`、男非默认 `0/2/1/0`、女默认 `1/0/0/0`（至少这三个）；截图 `Saved/Screenshots/LXJ587_pie_*.png`，与 `L_CharSelect` 同人对照；日志无 missing mesh/skeleton 警告。测试用 def 走 `unreal.LXJFlowSubsystem.get(world).commit_character(def)`（生产 API），档案在 `Saved/SaveGames`，验完删。
5. 回归：`RunTests` 23/23；`select_scene_check`/`login_scene_check`/`charmake_scene_check` PASS（L_CharMake 的拼装/预览不回归）；`creation_motions_check` PASS；`log_scan RESULT: 0`。
6. Shipping：冷却允许后 `editor_restart.py --action close` → `Package.ps1 -Config Shipping`（0 error/0 warning、BUILD SUCCESSFUL、FRESH）→ `EditorGuard restart` → `SetupLayout` → 启动器真实链路建角（默认男）→ 进 `L_ReplicaMap17` → 截图 `Saved/Screenshots/LXJ587_shipping_world_created_character.png` 与 `LXJ586_charmake_commit_to_select.png`/`LXJ586_shipping_17_world.png` 对照；删本轮测试存档（若有）。
7. 收尾：`preflight` ready、`log_scan 0`、`audit_data matches`、`audit_tooling clean`、`retro.py check`；编辑器回 `L_ReplicaMap17` 默认观察位 `8950,-6200,3900 yaw 0 pitch -2`、Shipping 已关；文档同步；卡结果 + NEXT-SESSION §629 + handoff（`--allow-dirty`）。

## 验收命令与期望

```powershell
py Tools/preflight.py                                              # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/creation_motions_check.py  # (纯 Python 可直接 py) CREATION_MOTIONS: PASS
py Tools/creation_motions_check.py                                 # CREATION_MOTIONS: PASS ... gltf_clips=... （两性 base 含世界切片）
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh             # RESULT: 0 problem(s) worth reading
# 编辑器内：
#   & 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py   # SELECT_SCENE: PASS failures=0
#   & 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py    # LOGIN_SCENE: PASS failures=0
#   & 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
py Tools/check_package_freshness.py                                # PACKAGE FRESH（重烤后）
Select-String -Path Saved/Logs/package_cook.log -Pattern 'Success - 0 error|BUILD SUCCESSFUL' | Select-Object -Last 2
py Tools/audit_data.py                                             # skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：两性 creation base 的世界切片数据（源/槽位/cloth 角/glTF clip 名）；`ApplyCreationDef` 按 def 的性别/发型/脸型/武器/服装/高矮胖瘦换装；PIE 男默认/男非默认/女；世界动画可播；`L_CharMake`/`L_CharSelect` 回归；Shipping 默认男真启动链路。
- 盲区：不遍历 2×8×8×6 全部组合（抽验男默认、男非默认 hair/face、女默认；武器逐行数据核对 + 至少 1 个非剑行抽验）；非剑武器的攻击动作仍用世界现有 sword 挥击切片（仅外观换成所选武器，动作未做）；女性世界走/跑/剑击来自 woman.chx 同槽位，未与原作逐帧对照；不保证与建角预览逐像素一致（世界光照/距离不同，比外形与部件）；只验 1440×900 windowed。

## 止损

同一问题两轮没有新证据就停并写卡点报告（做了什么／证据／怀疑原因 A/B/C）；资产/骨架方案失败就回滚 `a55fafc` 的改动，不靠改阈值/删检查/非官方重索引掩盖；`editor_restart.py` 被限流就等冷却，不 `--force`。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/lxj587/handoff_spec.json --allow-dirty`；未提交的交接不算完成。收尾 `log_scan` / `preflight` / `audit_tooling`。

## 结果（≤5 行）

- 提交：工作提交 `265cf60`（`LXJCharacter.cpp` + `extract_character_sources.py`/`export_creation_parts.py`/`creation_motions_check.py` + 两性 `creation_base*.gltf`）；卡结果/文档提交与指针见 handoff。
- 根因：`L_ReplicaMap17` 世界玩家固定 `SK_Man`（`m_body01+m_hair01+m_face01+m_hand01+m_shoes01+23250+27250`），建角是 `23000+m_hand01+27000`（女 `w23000+w_hand01+w27000`）+ 所选 hair/face/weapon，`ApplyCreationDef` 只设高矮胖瘦。
- 修：两性 creation base 增导 `walk_default/run_default/m_gum_01`（10 clip/sex；w002/w003/w_gum_01 从 Character.pak 提）并重导；`ApplyCreationDef` 按 def 换 base/骨架动画、挂 hair/face（`SetLeaderPoseComponent`）、换 6 行武器（剑/刀/枪 Bone_R、弓 Bone_L、暗器 R/L 前臂、拳 skinned follower）、重算 scale/RelZ；`creation_motions_check PASS (sources=20 slots=20 gltf_clips=20)`。
- 验收：PIE 男默认/男 hair2 face1/女默认/武器刀+拳，世界=选角同一人；AutoDrive 日志 `CLIP -> Run/Sword/Stand`，帧无炸衣；`RunTests 23/23`、三 scene check PASS；Shipping `2153` 包 0 error/0 warning、`PACKAGE FRESH by 7.3 min`，启动器链路建角 `tester` 进 `L_ReplicaMap17` → `Saved/Screenshots/LXJ587_shipping_world_created_character.png`（并排 `LXJ587_before_after_world_character.png`）；`preflight ready`、`log_scan 0`、lessons=150 (L150)、编辑器最终 `L_ReplicaMap17` 默认观察位、Shipping/启动器已关。
- 盲区：不遍历 2×8×8×6 全部组合；非剑武器世界攻击仍用 `m_gum_01` 剑击切片（只换外观）；世界角色按 161 cm 与 base bounds 重算，与建角预览身高比约差 7%；无 def 直开 PIE 仍是旧 `SK_Man`（保留）；未逐像素。完整证据 `Docs/NEXT-SESSION.md` §629。
