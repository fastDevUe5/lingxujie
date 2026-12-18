# 任务卡：LXJ-520（character · 创建预览女性剑 `w11210` 骨局部镜像导入）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`d947bcc`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner「ok, 继续完善角色创建功能」：创建预览武器行 0（剑）的**女性**件从共享男性 `SM_PlayerSword` 换成女性源 `w11210.mod`
自己的骨局部镜像网格 `SM_CreationWeaponSwordW`（与 LXJ-517 男性剑同规则：`raw × inv(node_matrix)` + `mirror_gltf_x`）。实测
`w11210.mod`：0 骨、190 顶点 / 310 三角、2 个材质块 `gum2.tga`（`flag=0x1`、`shine 0.8/0.0` → 复用 `M_Char_gum2` /
`M_Char_gum2_nospec`）、节点 `node_matrix` 存在、与 `11210` 同拓扑但不同长度（z 115 vs 157 cm，非 X 镜像）。
`export_creation_weapons.py` 增加 `w11210` 条目并导出 `batch/creation_weapons/w11210.gltf`；`build_creation_weapons.py`
走官方 commandlet 导入 `.../w11210/SM_CreationWeaponSwordW`（14 模型、7 材质）；`LXJFrontEndModes.cpp` row 0 女路径指向新资产；
`LXJCreationWidget.cpp` 面板检查期望与 `creation_weapons_check.py` 同步（`meshes=14`、PIE 女 row 0 网格名）；浮窗 PIE 验证
两性 6 武器行可见性/网格/挂点并截女性默认剑预览；恢复 `L_CharMake` 创建机位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 561 节（LXJ-519）。
- `Docs/CHARACTER-WEAPON.md` §7/§9/§10、`Docs/CREATION-SCENE-RESEARCH.md` §15/§18。
- `Tools/export_creation_weapons.py`、`Tools/build_creation_weapons.py`、`Tools/import_creation_weapons.sh` /
  `Tools/import_creation_weapons.py`、`Tools/creation_weapons_check.py`、`Tools/replica_model_gltf.py`（`build_model` `bone_local`）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`PREVIEW_WEAPON_COMPONENTS` row 0）、`Source/LingXuJie/LXJCreationWidget.cpp`
  （`WeaponExpect` row 0 / `INFO weapons` 行）。

## 允许修改

- `Tools/export_creation_weapons.py`（`WEAPONS` 加 `w11210 → SM_CreationWeaponSwordW`，文档注释更新为 14 件）。
- `Assets/Moxiang/ue_import/batch/creation_weapons/w11210.gltf`（文本入库；`.bin` 不入库；其它 glTF 若字节不变不动）。
- `Tools/creation_weapons_check.py`（`MESHES` 加 `w11210`；`STATIC_ROWS` 女 row 0 改 `SM_CreationWeaponSwordW`；docstring 14）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（仅 row 0 女路径与注释）、`Source/LingXuJie/LXJCreationWidget.cpp`
  （`WeaponExpect` row 0 女名与注释；`INFO weapons: static=12/12` 分量数不变，仍为 6 组件×2）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ520_*.png`、文档（`Docs/CHARACTER-WEAPON.md`、`Docs/CREATION-SCENE-RESEARCH.md`、
  `Docs/CREATION-PLAN.md`、`Docs/CHARACTER-ASSETS.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`）。

## 禁止

- 不改世界玩家 `SM_PlayerSword` / `SK_ManImport` / `LXJCharacter.cpp`；不改其它武器资产/材质公式/贴图；不改女性骨架/部件/发型/脸型；
  不改 `build_creation_scene.py` 的编辑器 stand-in（男 `SM_CreationWeaponSwordM` 不变）；不改 `eMotion_Battle_Gum_Standard` 站姿逻辑。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 或 `.bin`；>12 资产导入/保存必须关闭 GUI 编辑器走官方 commandlet
  （`Tools/import_creation_weapons.sh`）；改 C++ 静态表数据必须 UBT `build_all.sh --skip-level` + 重开编辑器（Live Coding 不 patch 静态表；
  `editor_restart.py --action close` 的 reason 不得含 "compile"）；不碰研究区（只读）。

## 执行步骤

1. `Tools/export_creation_weapons.py` WEAPONS 加 `w11210`；`py Tools/export_creation_weapons.py` → `--check`
   （w11210 静态件 `bone_local` 断言 `raw×inv(node_matrix)` 镜像 ≤1e-4 m；14/14 PASS）；`git status` 确认其它 13 件 glTF 无变化。
2. `py Tools/build_creation_weapons.py --verify-inputs` → 14 models / blocks / 7 materials PASS（w11210 两块 `gum2` shine 0.8/0.0 →
   `M_Char_gum2`/`M_Char_gum2_nospec`）。
3. `Tools/creation_weapons_check.py` 加 `w11210` MESHES 条目、`STATIC_ROWS` 女 row 0 = `SM_CreationWeaponSwordW`；docstring 14。
4. C++：`LXJFrontEndModes.cpp` `PREVIEW_WEAPON_COMPONENTS` row 0 女路径 → `/Game/Moxiang/Skeletal/CharMakeWeapons/w11210/SM_CreationWeaponSwordW.SM_CreationWeaponSwordW`；
   `LXJCreationWidget.cpp` `WeaponExpect` row 0 女名 → `SM_CreationWeaponSwordW`（注释同步）。
5. 关闭编辑器 `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: import 14 creation weapon meshes (w11210 female sword) + static table row 0 female path"` →
   `bash Tools/import_creation_weapons.sh`（期望 `CREATION_WEAPONS_BUILD: PASS (14/14)` / `CREATION_WEAPONS_IMPORT: PASS`）→
   `bash Tools/build_all.sh --skip-level`（`Result: Succeeded`）→ `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` →
   `powershell -ExecutionPolicy Bypass -File Tools/SetupLayout.ps1` → 打开 `L_CharMake`。
6. 编辑器 `bash Tools/uepy.sh Tools/creation_weapons_check.py`（`CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0`，
   `BOUNDS SM_CreationWeaponSwordW ue==gltf_bone_local`）→ `charmake_scene_check.py` PASS → 浮窗 PIE
   `StartPIE {"options":{"bSimulate":false,"playMode":"PlayMode_InEditorFloating","warmupSeconds":3}}` →
   `charmake_panel_check.py` PASS（含 `INFO weapons: static=12/12`）→ `creation_weapons_check.py`
   （`CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`，`STATIC sex 1 CreationWeapon row 0 mesh=SM_CreationWeaponSwordW`）→
   `LingXuJie.CharMakeWeapon 1 0` 后 HighResShot `Saved/Screenshots/LXJ520_charmake_female_sword.png`（女性默认剑预览）→
   `StopPIE` → 创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `charmake_scene_check.py` PASS → `Status.ps1`（65 actors / windows none）。
7. 文档 + retro 教训（measured，check/repro/second_check）+ 门禁（`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、
   `audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/export_creation_weapons.py
# 期望：w11210 static SM_CreationWeaponSwordW …；末行 CREATION_WEAPONS_EXPORT: PASS (14/14 models written to …)
py Tools/export_creation_weapons.py --check
# 期望：w11210 static … bone_local=<=1e-4 OK；CREATION_WEAPONS_EXPORT: PASS (14/14 models)
py Tools/build_creation_weapons.py --verify-inputs
# 期望：w11210 2 block(s): gum2.tga flag=0x1 shine=0.8 -> M_Char_gum2; gum2.tga flag=0x1 shine=0.0 -> M_Char_gum2_nospec；CREATION_WEAPONS_INPUTS: PASS
bash Tools/import_creation_weapons.sh
# 期望：CREATION_WEAPONS_IMPORT: PASS（log Saved/Logs/creation_weapons_import.log：CREATION_WEAPONS_BUILD: PASS (14/14)；二次跑幂等）
bash Tools/uepy.sh Tools/creation_weapons_check.py
# 期望：BOUNDS SM_CreationWeaponSwordW ue=(…) gltf_bone_local=(…)；CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0
bash Tools/uepy.sh Tools/creation_weapons_check.py   # 浮窗 PIE 中
# 期望：STATIC sex 1 CreationWeapon row 0 mesh=SM_CreationWeaponSwordW；CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0 | INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes | INFO weapon: male … mesh SM_CreationWeaponSwordM, cancel male=1 female=0
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`w11210.mod` 来源（0 骨 190v/310tri、2 个 `gum2` 块 shine 0.8/0.0）；导出 glTF 骨局部独立断言（`raw×inv(node_matrix)`
  再镜像 ≤1e-4 m）与 14 件 `--check`；14 件官方 commandlet 导入（关 GUI）与幂等；编辑器读回 14 网格/7 材质/槽/材质名/骨局部
  bounds（`SM_CreationWeaponSwordW`）；浮窗 PIE 两性 6 行可见性/网格名/挂点 + 面板检查；女性默认剑预览截图；场景/机位回归；门禁。
- 盲区：无原作女性创建界面截图可逐像素对照（只做客户端公式导出与 PIE 观感截图）；`w11210` 的 `node_matrix` 与 `w_hair01`/
  `w_body01` 等女性 96 骨 rig 的 `Bip01 R Hand` 绑定矩阵**不相等**（max diff 24.8；只有 `w_17250`/`w21210_r/l` 精确等于女性骨
  绑定矩阵）——按客户端公式 `raw×inv(node_matrix)` 原样导出，女性握持位置只做 PIE 截图人工确认，未与客户端实际渲染像素对照；
  女性 row 0 仍挂 `Bone_R`（客户端 `ShowWeapon` 无额外偏移）；其余武器行既有现象（w15210 较小、拳/弓站姿根骨抬高、shine 只做
  0/非 0）未改；未跑 `run_tests.sh`（无玩法逻辑/反射改动，仅 C++ 静态字符串路径与检查期望）；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 562 节；验收：PASS（`CREATION_WEAPONS_EXPORT: PASS (14/14 models)`（w11210 `bone_local=2.69e-08`）；`CREATION_WEAPONS_INPUTS: PASS`（14 models / 18 blocks / 7 materials）；`CREATION_WEAPONS_BUILD: PASS (14/14)` ×2（幂等）；`CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0`（`BOUNDS SM_CreationWeaponSwordW ue=(15.19,65.89,2.85) gltf_bone_local=(15.19,65.89,2.85)`）；浮窗 PIE `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`（`STATIC sex 1 CreationWeapon row 0 mesh=SM_CreationWeaponSwordW`）；`CHARMAKE_PANEL: PASS failures=0`（`static=12/12`）；`CHARMAKE_SCENE: PASS failures=0`；`log_scan RESULT 0`、`preflight ready`）。
- 修改：`Tools/export_creation_weapons.py`（`WEAPONS` 加 `w11210 → SM_CreationWeaponSwordW`）、新增 `Assets/Moxiang/ue_import/batch/creation_weapons/w11210.gltf`、`Tools/creation_weapons_check.py`（MESHES/STATIC_ROWS `meshes=14`）、`Tools/build_creation_weapons.py`/`import_creation_weapons.sh` 注释计数、`Source/LingXuJie/LXJFrontEndModes.cpp` row 0 女路径、`Source/LingXuJie/LXJCreationWidget.cpp` `WeaponExpect` row 0 女名。
- 偏差/过程：`w11210.node_matrix` 与女性 96 骨 rig 的 `Bip01 R Hand` 绑定矩阵不等（max diff 24.8），按客户端公式对存储矩阵原样 `inv`，不替换骨绑定（记 L100）；commandlet 导入后 UBT `build_all.sh --skip-level`（`Result: Succeeded`，模块 13:44:50）+ 重开编辑器（`editor_restart` 记录 close ×2：首导 + 幂等复跑）。
- 盲区：无原作女性创建界面截图逐像素对照（握持只做 PIE 截图人工确认）；女性 row 0 仍挂 `Bone_R` 无额外偏移；其余武器既有现象未改；未跑 `run_tests.sh`（无玩法逻辑/反射改动）；未做打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 562 节 / `Docs/CHARACTER-WEAPON.md` §11 / `Docs/CREATION-SCENE-RESEARCH.md` §20 / `Saved/Screenshots/LXJ520_charmake_female_sword.png`
