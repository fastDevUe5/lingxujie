# 任务卡：LXJ-513（character · 创建预览武器行 1–5 模型接入：拳/刀/枪/弓/暗器）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`7d4619e`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

创建预览当前只有武器行 0 剑（`CreationWeapon`→`SM_PlayerSword`，LXJ-509），行 1–5 选着空手。按固定客户端 `AppearanceManager.cpp::ShowWeapon`（`Part3DType=1` 走 `PartType != -1 && PartType != 3` 分支）与 `ItemList col32 → ModList_M/W`（`Docs/CHARACTER-WEAPON.md` §7）接入 **12 个模型 + 5 个材质**，并在 PIE 逐行显隐：

| 行 | 武器 | M 模型 / W 模型 | 客户端挂点 | 源材质块（texture / flag / shine） |
| --- | --- | --- | --- | --- |
| 1 | 拳（kwon） | `13210` / `w13210`（96 骨，2 mesh：Object02 100% `Bip01 R Forearm`、Object01 100% `Bip01 L Forearm`） | `Bone_R` + `_L`→`Bone_L`（`13210_L.mod` 不存在） | `k01.tga` ×2，`0x101`（2SIDE），shine 0 |
| 2 | 刀（do） | `15210` / `w15210`（0 骨） | `Bone_R` | `do2.tga`，`0x1`，shine 0 |
| 3 | 枪（chang） | `17250` / `w_17250`（0 骨） | `Bone_R` | `17250.tga`，`0x101`，shine 0 |
| 4 | 弓（gung） | `19210` / `w19210`（0 骨；56% inward normals 由导出器修复） | `Bone_L` | `19210.tga`，`0x101`，shine 0 |
| 5 | 暗器（amki） | `21210_r`+`21210_l` / `w21210_r`+`w21210_l`（0 骨；基模 `21210.mod`/`w21210.mod` 客户端不挂） | `Bip01 R Forearm` / `Bip01 L Forearm` | `21210.tga`，`0x101`，shine 7.0（非 0 → UE 默认 Specular；0 → Specular 常量 0，同剑口径） |

做法：① 导出器新工具输出 **X 镜像** glTF（LXJ-512 手性规则）到 `Assets/Moxiang/ue_import/batch/creation_weapons/`：静态件用 `replica_model_gltf.parse_mod/build_model` + `export_mod_anim_gltf.mirror_gltf_x`；骨骼件 `13210/w13210` 用 `export_mod_anim_gltf.py --mirror-x`（clip `stand_default.anm`）；② 官方 Interchange（`AssetImportTask` + `UInterchangePipelineStackOverride`：`bImportMaterials=False`、`scene_name_sub_folder=False`、`asset_type_sub_folders=False`、`bUseSourceNameForAsset=False` + `AssetName`）导入 `/Game/Moxiang/Skeletal/CharMakeWeapons/`（`SK_CreationWeaponKwonM/W`；`SM_CreationWeapon{Do,Chang,Gung,AmkiR,AmkiL}{M,W}`），5 个材质 `M_Char_{k01_2s_nospec,do2_nospec,17250_2s_nospec,19210_2s_nospec,21210_2s}`（贴图复用 `/Game/Replica/Textures/Character/*__dds`），静态件写 `static_materials`，骨骼件写 `materials` 并清 `physics_asset`（LXJ-512 包围盒教训）；③ C++：静态件在每性 base 上建 `UStaticMeshComponent`（名字 `CreationWeapon`（剑，保留）/`CreationWeaponDo`/`CreationWeaponChang`/`CreationWeaponGung`/`CreationWeaponAmkiR`/`CreationWeaponAmkiL`，`AttachToComponent(BasePose, KeepRelativeTransform, <上表骨骼>)` 无额外偏移）；拳为 `ASkeletalMeshActor` follower（`SpawnPart` + `SetLeaderPoseComponent(BasePose, true)`，tag `CreationPreviewWeapon1` + 性别 tag，随 `IsPreviewPart` 缩放/落地）；`SetPreviewWeaponVisible(World, Sex, Weapon)` 按行显隐；`CharMakePanelCheck` 加武器断言。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 554 节。
- `Docs/CHARACTER-WEAPON.md`（§4 剑的材质/组件先例、§7 六种武器映射与挂点）。
- `Saved/scratch/research/AppearanceManager.cpp:2000-2330`（`ShowWeapon`）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SetPreviewWeaponVisible`、`SpawnPreviewCharacter`、`IsPreviewPart`、`ApplyPreviewScale`、`SpawnPart`）、`Source/LingXuJie/LXJCreationWidget.cpp`（`CharMakePanelCheck` 武器段 1016-1056 / 1178 / 1213-1231 / 1281-1296）。
- `Tools/export_mod_anim_gltf.py`（`mirror_gltf_x`）、`Tools/replica_model_gltf.py`（`parse_mod`/`build_model`）、`Tools/build_player_weapon.py`（材质与 `flag & 0x100 = 2SIDE` 口径）、`Tools/build_creation_parts.py`（`clear_physics_asset`/`rebuild_slots` 先例）、`Tools/replica_model_import.py`（Interchange override）、`Tools/import_creation_libraries.sh`（commandlet 入口）。
- `Saved/scratch/charmake_panel_check.py`、`Saved/scratch/lxj509_probe_weapon.py`。

## 允许修改

- 新增 `Tools/export_creation_weapons.py`、`Tools/build_creation_weapons.py`、`Tools/import_creation_weapons.py`、`Tools/import_creation_weapons.sh`、`Tools/creation_weapons_check.py`。
- `Assets/Moxiang/ue_import/batch/creation_weapons/*.gltf|*.bin`（文本 glTF 入库，`.bin` 已 ignore）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（武器表/组件/follower/显隐）、`Source/LingXuJie/LXJCreationWidget.cpp`（仅 `LingXuJie.CharMakePanelCheck` 武器断言与 `ScaledParts` 计数）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ513_*.png`、文档（`Docs/CHARACTER-WEAPON.md`、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`）。

## 禁止

- 不改 `SM_PlayerSword` / 玩家 `PlayerCharacter` / 其他关卡；不碰 `CreationParts` 现有部件资产/材质、`creation_base` 网格/动画（剑沿用 `SM_PlayerSword`）。
- 不新增/删除 UPROPERTY/UFUNCTION/UCLASS 成员（类布局不变 → Live Coding）；不建占位几何；不改面板 UI/数据表/站姿动画/机位/场景。
- 不碰研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制。
- 关闭 GUI 编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（≤3 次/小时）；关闭窗口内跑官方 commandlet；重开后 `EditorGuard.ps1 -Action restart`（如未运行）+ `SetupLayout.ps1`。>12 资产：先编辑器内 ≤12 条 pilot，再 commandlet 全量 + 幂等复跑。

## 执行步骤

1. 写 `export_creation_weapons.py`：12 个模型导出（静态：`replica_model_gltf.parse_mod`+`build_model`+`mirror_gltf_x`；`13210/w13210`：`export_mod_anim_gltf.py <mod> stand_default.anm <out> --mirror-x`）；`--check` 验证文件与镜像数学（POSITION/NORMAL = S·未镜像、绕序交换、节点 translation/rotation 共轭、IBM 共轭；骨骼件 96 骨、动画轨道已镜像）。
2. 写 `build_creation_weapons.py`：5 材质（BaseColor←贴图、Roughness 0.85、shine==0→Specular 0、two_sided=`flag&0x100`、usages）+ 12 模型 Interchange 导入（override，`replace_existing=True`）+ 槽位分配（静态 `static_materials`；骨骼 `rebuild_slots` + `clear_physics_asset`）+ `--check` 读回 + `CREATION_WEAPONS_BUILD: PASS`/`FAIL`；`import_creation_weapons.py` + `import_creation_weapons.sh`（commandlet 入口）。
3. 编辑器内 pilot（≤12 资产：5 材质 + `15210` + `19210`）：`bash Tools/uepy.sh Tools/build_creation_weapons.py --only 15210,19210`（经 scratch wrapper 传参）→ 读回 PASS。
4. `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: import 12 creation weapon models (batch rule)"` → `bash Tools/import_creation_weapons.sh` → `CREATION_WEAPONS_BUILD: PASS (12/12)` → 再跑一次 `build_creation_weapons.py --check` 经 commandlet（或重开后 uepy）确认幂等。
5. 重开编辑器（`EditorGuard.ps1 -Action restart` 若未运行，否则 `editor_restart.py --reason "commandlet import finished; reopen editor for verification"`）→ `SetupLayout.ps1` → `bash Tools/uepy.sh Tools/build_creation_scene.py`（重开 L_CharMake）→ `charmake_scene_check.py` PASS。
6. 改 C++（`LXJFrontEndModes.cpp` 武器组件/follower/`SetPreviewWeaponVisible`；`LXJCreationWidget.cpp` 面板检查）→ `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`。
7. 浮窗 PIE：`charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；`bash Tools/uepy.sh Tools/creation_weapons_check.py` → `CREATION_WEAPONS_PIE: PASS`（逐行/逐性读回组件、网格、挂点、可见性）；逐行截图 `Saved/Screenshots/LXJ513_pie_{kwon,do,chang,gung,amki}.png`（男；女至少刀/暗器或由脚本切女截一张）；`StopPIE`；`Status.ps1` 留 `L_CharMake` 创建视角 `windows: none`。
8. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/export_creation_weapons.py --check
# 期望：CREATION_WEAPONS_EXPORT: PASS (12 models)
bash Tools/import_creation_weapons.sh
# 期望：CREATION_WEAPONS_IMPORT: PASS（日志 CREATION_WEAPONS_BUILD: PASS (12/12)）
bash Tools/uepy.sh Tools/creation_weapons_check.py
# 期望（编辑器非 PIE）：CREATION_WEAPONS: PASS meshes=12 materials=5 problems=0
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0（含 INFO weapon 行：6 行武器组件/follower 挂点与显隐）
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 浮窗 PIE 中
# 期望：CREATION_WEAPONS_PIE: PASS rows=6 sexes=2 problems=0（逐行仅当前性别当前武器可见、挂点/网格正确）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：镜像 glTF 逐值数学核对 + `--check`；官方 commandlet 导入与 `--check` 读回（12 网格类/槽/材质绑定/贴图、5 材质 two_sided/Specular/usage、骨骼件 96 骨与无 PhysicsAsset）；PIE 逐行/逐性显隐与挂点（C++ 面板检查 + 独立 uepy 探针）；逐行截图目视；既有场景/缩放/面板回归；日志/工作流/数据/教训门禁。
- 盲区：无固定客户端各武器站姿截图可逐像素对照（武器朝向/位置沿用客户端"挂骨无额外偏移"与 LXJ-487/509 同骨架先例，只验证截图观感合理）；拳的客户端 `_L` 变体文件不存在，UE 改为 Leader Pose 跟随 base 双前臂（数据本身两 mesh 各 100% 权重到 `Bip01 R/L Forearm`）；`fShineStrength` 只复刻 0/非 0 开关（21210 shine 7.0 不还原 D3D 高光强度）；女性剑仍用 `SM_PlayerSword`（w11210 未换，不在本卡）；未跑 `run_tests.sh`（只改非反射 C++ 逻辑则按先例不跑，若新增反射成员才走 UBT/测试）；未逐帧检查动作中武器挥动。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 555 节；验收：PASS（`CREATION_WEAPONS_EXPORT: PASS (12/12 models)`；`CREATION_WEAPONS_INPUTS: PASS`；`CREATION_WEAPONS_BUILD: PASS (12/12)` / `CREATION_WEAPONS_IMPORT: PASS`；`CREATION_WEAPONS: PASS meshes=12 materials=5 problems=0`；`CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；`CHARMAKE_PANEL: PASS failures=0 | INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes`；`CHARMAKE_SCENE: PASS failures=0`；`log_scan RESULT 0`；`preflight ready`）。
- 偏差与风险：Interchange 丢弃男性 `13210` 第二根骨 `Bip01 Footsteps` → 导入骨架 95 骨（同 SK_CreationBase），骨名净化为 `Bip01-R-Forearm`/`Bip01-L-Forearm`（挂点用 UE 骨名）；每性 base 挂 6 个静态组件后 `AActor::GetActorBounds` 含未显示武器 → 取景/落地/缩放改用 base 骨骼网格 `CalcBounds`（数值与 LXJ-512 一致）；静态武器材质首轮 PIE 报 `missing usage flag Nanite` → 补 `used_with_nanite=True` 存盘（`--materials-only`，allowlist 3 条 + recompile 额度 2→5）；C++ 只走 Live Coding（磁盘模块仍 17:27，下次关编辑器窗口需 `build_all.sh --skip-level` 落盘）。
- 盲区：无客户端武器站姿对照图；拳 `_L` 变体缺失改 Leader Pose；shine 只做 0/非 0；女性剑仍 `SM_PlayerSword`；`w15210` 比男刀小（源数据）；拳/弓站姿根骨抬高使固定机位下拳姿头顶触顶；未跑 `run_tests.sh`。
- 完整证据：`Docs/NEXT-SESSION.md` 第 555 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 14 节 / `Docs/CHARACTER-WEAPON.md` 第 8 节 / `Saved/Screenshots/LXJ513_pie_{sword,kwon,do,chang,gung,amki}.png`、`LXJ513_pie_female_{kwon,do,amki}.png`
