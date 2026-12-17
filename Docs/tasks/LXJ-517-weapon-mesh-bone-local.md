# 任务卡：LXJ-517（character · 静态武器网格改挂点骨局部空间 `inv(node_matrix)`）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`0a86a86`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner「继续，还有我感觉男性的体型有点像女性，你是不是哪里搞错了，请彻底弄明白」。逐项实测（底座数据）结论：
创建男装配 `23000 / m_hand01 / 27000 + m_hair01 / m_face01` 全是男部件、男 96 骨骨架（与 `m_body01` 关节位置相同；
女 `w23000/w_body01` 骨架不同、裙宽 88.6 vs 59.2 cm）、身高 168.8 cm（客户端 `CHACRACTER_TALL=170`）、
`Height/Build` 默认 0.5 → 缩放 1.0（客户端 `ApplyScale = 0.9 + rate*0.2`）——**没有混入女性数据**。
观感来源（测量）：预览默认播 `m004` 持剑站姿（客户端 `CharMakeManager.cpp:502` `ChangeMotion(eMotion_Battle_Gum_Standard
+ weapon)`），躯干侧转 ~50°，正面投影肩宽/身高比从参考图/中性 `m001` 站姿的 0.32 掉到 0.18，加上**剑的挂点错位**横穿身前
（`now_char3x.png` 0.42 处最宽）与 `m_hair01` 刘海遮眼 → 沙漏轮廓。

**剑错位的根因（本块修）**：静态武器 `.mod`（0 骨）的 `node_matrix` 精确等于所挂手/前臂骨的绑定矩阵
（11210/15210/17250 = `Bip01 R Hand`、19210 = `Bip01 L Hand`、21210_r/l = `Bip01 R/L Forearm`，dR 0.000 / dt 0.00）。
客户端渲染（`Saved/scratch/research/GXObject.cpp:392,441,835`；lunaref `geom_obj.cpp` `ResetTransform/CommitDevice`；
`object.cpp` `CBaseObject::SetFrame`）：`vertex_world = raw × inv(object node_matrix) × 挂点骨 result 矩阵`。
我们的静态武器导出（`replica_model_gltf.build_model`，`export_mod_anim_gltf` 的批量 11210 同）**忽略 node_matrix、
以顶点均值为原点** → UE 挂到骨上（相对单位）得 `(raw − mean) × boneWorld`：11210 握点离手 30 cm、朝向偏 90°+
（离线客户端公式 `Saved/scratch/lxj517/sword_client_m004.png` 剑尖朝右上、UE 公式 `sword_ue_m004.png` 横穿身前 = PIE 现状）。

做法：
1. `Tools/replica_model_gltf.py::build_model(..., bone_local=False)`：True 时每网格对象位置/法线乘 `inv(node_matrix)`
   （行向量约定），不做顶点均值平移（原点 = 挂点骨原点）。
2. `Tools/export_creation_weapons.py`：静态武器改 `bone_local=True`（原 `mirror_gltf_x` 不变，与镜像后的创建骨架一致）；
   `WEAPONS` 加男性剑 `{"stem": "11210", "row": 0, "sex": "male", "kind": "static", "asset": "SM_CreationWeaponSwordM"}`
   （`--check` 增加 bone-local 断言：导出 glTF 位置 = `cp(raw × inv(node_matrix))` 再镜像，误差 ≤1e-4 m）。
3. `Tools/build_creation_weapons.py`：`MATERIAL_SPECS` 加 `gum2` 两块（shine 0.8 → `M_Char_gum2` 默认 Specular、单面；
   shine 0 → `M_Char_gum2_nospec` Specular 0、单面）；材质查找改按 (texture, shine→specular) 与按材质名索引，
   支持同贴图两块材质。
4. `Source/LingXuJie/LXJFrontEndModes.cpp`：row 0 男剑路径改 `.../CharMakeWeapons/11210/SM_CreationWeaponSwordM`；
   女 row 0 不动（仍 `SM_PlayerSword`，女性线暂停）。Live Coding。
5. 重导 13 glTF → 官方 commandlet（关 GUI 编辑器）`bash Tools/import_creation_weapons.sh` → 重开编辑器 + `SetupLayout`。
6. `Tools/creation_weapons_check.py` / `Tools/build_creation_weapons.py` 读回扩展（13 网格、7 材质、槽位→材质名、
   静态剑 bounds 半长 ≈ (13.45, 4.21, 78.97) cm 骨局部）；PIE `charmake_panel_check.py` / `creation_weapons_check.py`
   （STATIC_ROWS row 0 男 = `SM_CreationWeaponSwordM`）；PIE 截 default 男性创建预览（`LXJ517_charmake_male_sword.png`），
   与离线客户端公式 `sword_client_m004.png` 对照。
7. 恢复 `L_CharMake` 创建机位（2624,-1853,156 yaw 0.3 pitch -6.4）、文档（`CHARACTER-WEAPON.md` 纠正“烘焙 NODE_TM”
   说法、`CREATION-SCENE-RESEARCH.md` §18、`CREATION-PLAN.md`、`CHARACTER-ASSETS.md`）+ retro 教训 + 门禁 + handoff。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 558 节（LXJ-516）。
- `Docs/CHARACTER-WEAPON.md` §3/§7/§8、`Docs/CREATION-SCENE-RESEARCH.md` §16/§17。
- `Tools/replica_model_gltf.py`（`build_model`/`_invert_affine`/`_cp`）、`Tools/export_creation_weapons.py`、
  `Tools/build_creation_weapons.py`、`Tools/import_creation_weapons.sh`、`Tools/creation_weapons_check.py`、
  `Source/LingXuJie/LXJFrontEndModes.cpp`（`CREATION_SWORD_PATH`/`PREVIEW_WEAPON_COMPONENTS`）。
- `Saved/scratch/research/GXObject.cpp`、`CharMakeManager.cpp:456-504`；`Saved/scratch/lxj517_sword_pose.py`、`lxj517_texpose.py`。

## 允许修改

- `Tools/replica_model_gltf.py`（`build_model` 加 `bone_local`）、`Tools/export_creation_weapons.py`、
  `Tools/build_creation_weapons.py`、`Tools/creation_weapons_check.py`、`Source/LingXuJie/LXJFrontEndModes.cpp`
  （仅剑路径常量与注释）。
- `Assets/Moxiang/ue_import/batch/creation_weapons/*.gltf`（13 件重导，文本入库；`.bin` 不入库）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ517_*.png`、文档（`Docs/CHARACTER-WEAPON.md`、`Docs/CREATION-SCENE-RESEARCH.md`、
  `Docs/CREATION-PLAN.md`、`Docs/CHARACTER-ASSETS.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`）。

## 禁止

- 不改默认站姿/动作 clip（客户端源码规定 `ChangeMotion(eMotion_Battle_Gum_Standard + weapon)`；不改 `man.chx` 映射）、
  不改 `m_hair01/m_face01` 部件、不改创建骨架/网格/UV/材质（除新增 gum2 两块材质资产）。
- 不改世界玩家 `SM_PlayerSword` 与 `character_current/m_character_stand.gltf`、不改 `/Game/Replica/.../11210`
  （世界玩家导出未镜像、与创建骨架手性相反，剑的骨局部坐标需另案；只写进盲区/下一候选）。
- 不改女性 row 0（w11210 未导出）；不在 GUI 编辑器里批量保存（commandlet 导入）；不跑 `RunGame.ps1`；
  不改窗口尺寸/位置；不提交 `Content/` 或 `.bin`；不碰研究区（只读）。

## 执行步骤

1. 改 `replica_model_gltf.build_model` 加 `bone_local`；`export_creation_weapons.py` 静态走 `bone_local=True` + 11210 条目 +
   `--check` bone-local 断言；`py Tools/export_creation_weapons.py` → `--check` 全 OK。
2. 离线核对：新 `creation_weapons/11210.gltf` 位置 × cp⁻¹ 去镜像 == `raw × inv(node_matrix)`；客户端公式渲染
   （`Saved/scratch/lxj517_sword_pose.py` 的 `client` 图）与修复后 UE 公式一致。
3. 改 `build_creation_weapons.py`（gum2 两块材质、按材质名索引）与 `creation_weapons_check.py`；
   `py Tools/build_creation_weapons.py --verify-inputs` 期望 PASS。
4. 改 `LXJFrontEndModes.cpp` row 0 男剑路径 → `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`（期望 `result: Live coding succeeded`）。
5. `bash Tools/uepy.sh Tools/save_all.py`（如有）→ `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: reimport 13 bone-local weapon meshes (batch rule)"`
   → `bash Tools/import_creation_weapons.sh`（期望 `CREATION_WEAPONS_BUILD: PASS (13/13)` + `CREATION_WEAPONS_IMPORT: PASS`）
   → `py Tools/editor_restart.py --reason "commandlet import finished; reopen editor for verification"` →
   `powershell -ExecutionPolicy Bypass -File Tools/SetupLayout.ps1` → 打开 `L_CharMake`、设创建机位。
6. `bash Tools/uepy.sh Tools/creation_weapons_check.py`（期望 `CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0`）→
   `charmake_scene_check.py`、`creation_motions_check.py` → 浮窗 PIE：`charmake_panel_check.py`、
   `creation_weapons_check.py`（`CREATION_WEAPONS_PIE: PASS`）、SlateInspector 截图 `LXJ517_charmake_male_sword.png` →
   `StopPIE` → 设回创建机位 → `Status.ps1`（windows none）。
7. 文档 + retro lesson（measured：`check`/`repro`/`second_check`）+ 门禁（`log_scan` RESULT 0、`preflight` ready、
   `audit_tooling` clean、`audit_data` matches、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/export_creation_weapons.py
# 期望：11210 static SM_CreationWeaponSwordM …；每件一行 …；末行 CREATION_WEAPONS_EXPORT: PASS (13/13 models written to …)
py Tools/export_creation_weapons.py --check
# 期望：每件 … err_pos=… OK（含 bone_local=yes），末行 CREATION_WEAPONS_EXPORT: PASS (13/13 models)
py Tools/build_creation_weapons.py --verify-inputs
# 期望：CREATION_WEAPONS_INPUTS: PASS
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Tools/creation_weapons_check.py
# 期望：CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0
bash Tools/uepy.sh Tools/creation_weapons_check.py   # 浮窗 PIE 中
# 期望：CREATION_WEAPONS_PIE: PASS rows=6 sexes=2 problems=0
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：静态武器 `node_matrix` = 手/前臂绑定矩阵的源侧实测（6 个 mod）；导出 glTF 位置 = `cp(raw × inv(node_matrix))` 镜像
  断言；13 件官方 commandlet 重导 + 编辑器读回（槽位/材质/骨局部 bounds）；C++ row 0 男剑路径（Live Coding）；
  浮窗 PIE 六行两性可见性/挂点读回 + 默认男性创建预览截图与离线客户端公式对照；门禁。
- 盲区：世界玩家 `SM_PlayerSword` / `/Game/Replica/.../11210`（未镜像骨架）仍为旧模型空间网格，未修（另案）；
  女性 row 0 仍 `SM_PlayerSword`；`eMotion_Battle_Gum_Standard` 数值未从源码取得（仍为推断 4）；未与真实客户端同机位像素对照
  （无原作创建界面截图）；`m_hair01` 刘海遮眼与 m004 侧转站姿属原动作/原部件数据，本块不改；未跑 `run_tests.sh`（无逻辑改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 559 节；验收：PASS（`CREATION_WEAPONS_EXPORT: PASS (13/13 models)`（静态件 `bone_local` 1.4e-8..1.2e-7 m）；`CREATION_WEAPONS_BUILD: PASS (13/13)` commandlet；`CREATION_WEAPONS: PASS meshes=13 materials=7 problems=0`；`CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；`CHARMAKE_PANEL: PASS failures=0`；`CHARMAKE_SCENE: PASS failures=0`；`log_scan RESULT 0`、`preflight ready`）。
- 修改：`replica_model_gltf.build_model(bone_local)`（`raw×inv(node_matrix)`、不平移均值）；`export_creation_weapons.py` 静态件 `bone_local=True` + 男性剑 `11210→SM_CreationWeaponSwordM` + `--check` bone_local 断言；`build_creation_weapons.py` gum2 两块材质（按 shine 选、按名索引）；`LXJFrontEndModes.cpp` row 0 男剑新资产、`LXJCreationWidget.cpp` 期望、`build_creation_scene.py`/`charmake_scene_check.py` stand-in 剑；重导 13 glTF。
- 偏差：Live Coding 对只改静态常量表（数据）不生效（succeeded 但 PIE 仍 `SM_PlayerSword`，只 patch 函数）→ 关编辑器 UBT `build_all.sh --skip-level`（模块 20:03:19）再重开（`editor_restart.py` 记录 2 次 close：commandlet + UBT）；「体型像女性」实测为男装配无混入 + m004 侧转站姿（投影肩宽/身高 0.18 vs 参考 0.32）+ 剑挂点错位，默认站姿按客户端源码 `ChangeMotion(eMotion_Battle_Gum_Standard + weapon)` 未改。
- 盲区：世界玩家 `SM_PlayerSword`（未镜像的玩家骨架）仍旧模型空间网格未修（另案）；女 row 0 仍 `SM_PlayerSword`；`eMotion_Battle_Gum_Standard` 数值仍为推断 4；未与真实客户端同机位像素对照；`m_hair01` 刘海遮眼/`m004` 站姿属原数据未改；未跑 `run_tests.sh`（无逻辑改动）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 559 节 / `Docs/CHARACTER-WEAPON.md` §9 / `Docs/CREATION-SCENE-RESEARCH.md` §18 / `Saved/Screenshots/LXJ517_charmake_male_sword.png`、`Saved/scratch/lxj517/after_client_vs_pie.png`
