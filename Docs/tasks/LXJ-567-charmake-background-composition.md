# 任务卡：LXJ-567（character · L_CharMake 创建背景构图：站到满铺格窗 + 木地板的室内机位）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`90c700a`（LXJ-566 完成，NEXT-SESSION §608）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 2026-12-26「服务器列表和创建角色相关背景好像复刻得不像原作」→ 本卡只改 **创建角色 `L_CharMake` 的固定机位/站位**（103 的 20 arch/36 props/灯光/材质/几何全不动）：
把 `Tools/build_creation_scene.py` 的 `CHAR_SPOT` 从 `(3160,-1880,0)` 改到 `(3423,-2273,0)`（floor01 木地板上），
`STANDIN_YAW` 与 `ALXJCharMakeGameMode::StartPlay` 的 `OrbitYaw` 从 0/0 改为 **−10**、`CharacterYaw` 从 −90 改 **−100**
（`OrbitPitch=-6`、`Distance=260`、`TargetHeight=88` 不变）。or­bit 公式下相机落到约 `(2900,-2150,156)` 朝 −10°，
背景由现在的「朝东、右半露天」变为 CaptureViewport 候选中最好的**两面红格窗墙 + 桌凳 + 木柱灯笼 + 木地板**室内构图。
`build_creation_scene.py` 的 `set_camera()`（编辑器 CharMake 视角）用**独立** `CHARMAKE_CAMERA_EYE/TARGET`；
**L_CharSelect 的 `SelectSceneCamera`（2624,−1853,156）与 `SelectCharSpot`（3160,−1880,0）不动**。不改灯光、材质、几何、UI。

## 先读

- `Docs/workflow/current.json`、NEXT-SESSION §608、`Docs/CREATION-SCENE-RESEARCH.md` §9（LXJ-508 现机位）与 §40。
- `Assets/UI/login_flow` 原始 owner 截图 `07_charmake_male.png`（室内满屏格窗 + 吊灯 + 桌凳 + 木地板）与当前 `Saved/Screenshots/LXJ564_charmake_typed_name.png` 对比。
- 本轮只读几何：`Saved/scratch/lxj567_bbox.py`（20 arch 包围盒）、`lxj567_walls.py`（wall01/wall02 平面）、
  `lxj567_try_cam.py` + `lxj567_views1..7.json`（CaptureViewport 候选，`Saved/scratch/lxj567_cam/*_crop.png`）。
  最佳候选：`near_wall3`、`final_orbit_p6`（相机 2900,-2150,156 / yaw −10 / pitch −6 / FOV50）。
- `Tools/build_creation_scene.py:40-102`（`CHAR_SPOT`/`CAMERA_EYE`/`CAMERA_TARGET`/`STANDIN_YAW`/`set_camera`/`build_select_camera`）、
  `Tools/charmake_scene_check.py`（SPOT 断言）、`Source/LingXuJie/LXJCharMakePawn.cpp:124-233`（orbit 相机公式）、
  `Source/LingXuJie/LXJFrontEndModes.cpp:888-916`（`StartPlay` 固定 shot）。

## 允许修改

- `Tools/build_creation_scene.py`：`CHAR_SPOT`、`STANDIN_YAW`、`set_camera()` 用新 `CHARMAKE_CAMERA_EYE/TARGET`（`build_select_camera` 的 2624/−1853 不动）。
- `Tools/charmake_scene_check.py`：`SPOT` 改 `(3423,-2273,0)`（以及必要的 docstring）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：仅 `StartPlay` 的 `OrbitYaw=-10`、`SetCharacterYaw(-100)` 与注释（不动类布局）。
- `Docs/tasks/LXJ-567-...md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/CREATION-SCENE-RESEARCH.md` 新节；
  `Saved/scratch/lxj567_*`、`Saved/Screenshots/LXJ567_*.png`；需要时 `py Tools/retro.py add/report`。

## 禁止

- 不改 `L_CharSelect` 的相机/角色生成点/`select_scene_check.py` 期望；不改 `L_Login`；不改灯光/材质/几何/贴图/UI/配置/其它关卡；
  不新增物体/布景（复刻期不做原创布景；缺屋顶是已知资产现实，不在本卡补）。
- 不把临时 CaptureViewport 机位留在编辑器（用完 `lxj540_restore_view.py` 恢复 L_CharSelect）；
  不每次重启编辑器（只改常量 → Live Coding；不动 UCLASS 布局）；不跑 RunGame.ps1；不改阈值来通过检查。

## 执行步骤

1. `py Tools/preflight.py` → ready；Status 记基线（editor pid 9284，L_CharSelect 62 actors，camera 2624,-1853,156，windows none）。
   只读探针已完成：`lxj567_views*.json` → 最佳候选 `near_wall3` / `final_orbit_p6`；`final_orbit_p6`（2900,−2150,156,yaw −10,pitch −6,hfov50）。
2. 改 `Tools/build_creation_scene.py`：`CHAR_SPOT=(3423.0,-2273.0,0.0)`、`STANDIN_YAW=-100.0`；
   新增 `CHARMAKE_CAMERA_EYE=(2900.0,-2150.0,156.0)`、`CHARMAKE_CAMERA_TARGET`（yaw −10/pitch −6 方向）；`set_camera()` 改用它；
   `build_select_camera()` 仍用 `CAMERA_EYE/CAMERA_TARGET=(2624,-1853,156)/(3160,-1850,96)` 不变。`charmake_scene_check.py` SPOT 同步。
3. 改 `LXJFrontEndModes.cpp` 的 `StartPlay`：`OrbitYaw=-10.f`、`SetCharacterYaw(-100.f)`（`OrbitPitch=-6` 不变）。
4. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`（常量改动，无 UCLASS 布局变化，pid 不变）。
5. 重建 L_CharMake：`bash Tools/uepy.sh Tools/build_creation_scene.py` → `CHARMAKE_SCENE_BUILD: PASS ... preview=...`；
   `bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`；
   确认 L_CharMake 编辑器视角 = 新机位；随后 `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` 回 L_CharSelect，
   `select_scene_check.py` → PASS（select 相机仍 2624,-1853,156 未变）。
6. 浮窗 PIE on L_CharMake：`StartPIE` → Snapshot 窗口 → 截图 `Saved/Screenshots/LXJ567_charmake_new.png`；
   日志应有 `CHARMAKE: fixed shot yaw -10 ... character-yaw -100`；`charmake_panel_check`（若存在）应 PASS；
   目检背景 = 两面红格窗墙 + 桌凳 + 木柱灯笼 + 木地板。`StopPIE` → `lxj540_restore_view.py` → select_scene_check PASS。
7. 文档／门禁（log_scan 0、preflight ready、audit_tooling clean、audit_data matches、harvest_skill --check、retro check）→ 提交 → handoff。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望 PREFLIGHT: ready
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望 CHARMAKE_SCENE: PASS failures=0 ... preview=True mode=LXJCharMakeGameMode（preview 在新 SPOT 3423,-2273,0）
bash Tools/uepy.sh Tools/select_scene_check.py
# 期望 SELECT_SCENE: PASS failures=0 ... actors=62（select camera 仍 2624,-1853,156）
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# 期望 RESULT: 0 problem(s) worth reading
```

- PIE 视觉证据：`Saved/Screenshots/LXJ567_charmake_new.png`（与 `Docs/reference/login_flow/07_charmake_male.png` 比）。
- 探针：`Saved/scratch/lxj567_cam/final_orbit_p6_crop.png`（新机位候选）、`Saved/scratch/lxj567_views6.json`。

## 覆盖范围与盲区

- 覆盖：机位/站位常量变更后 builder PASS + checker PASS；PIE `fixed shot yaw -10 character-yaw -100` 日志与截图；L_CharSelect 回归（相机不变）；
  编辑器视角恢复；门禁。
- 盲区：机位是 owner 截图的构图匹配（103 数据无相机字段），不是客户端原相机数值；103 arch 本身无屋顶 → 画面顶部仍会有天空缝隙；
  本卡不改灯光/材质/几何/UI，故不能保证逐像素像原作；L_Login 背景不在本卡。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值或删断言掩盖。
若新机位在 PIE（有角色/面板）里比探针差 → 用 CaptureViewport 回退到次优候选（`cur_y-30` 等）或回滚本卡常量，保持旧机位可用。

## 交接

- 完成后把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj567/handoff_spec.json`（带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、
  `py Tools/harvest_skill.py --check`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 完成：`Tools/build_creation_scene.py` 的 `CHAR_SPOT` (3160,-1880)→**(3423,-2273,0)**（floor01 木地板）、`STANDIN_YAW` −90→−100、`set_camera()` 改独立 `CHARMAKE_CAMERA_EYE=(2900,-2150,156)`/`TARGET=(3879.4,-2322.7,51.5)`；`LXJFrontEndModes.cpp` `StartPlay` `OrbitYaw` 0→**−10**、`SetCharacterYaw` −90→**−100**（pitch −6 / distance 260 / target-z 88 不变）；`charmake_scene_check.py` `SPOT` 同步。
- 验收：`live_compile.ps1` → `Live coding succeeded` 18:23:35（pid 9284 不变）；`build_creation_scene.py` cleared 65 → `CHARMAKE_SCENE_BUILD: PASS`；`charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`（preview 新 SPOT）；PIE → `CHARMAKE: fixed shot yaw -10 pitch -6 distance 260 target-z 88 character-yaw 260` + 截图 `Saved/Screenshots/LXJ567_charmake_new.png`（1,105,029 B，1286×760：两面红格窗墙 + 桌凳 + 木柱灯笼 + 木地板）；`select_scene_check.py` → `SELECT_SCENE: PASS`（相机仍 2624,-1853,156）；`RunTests.ps1` 23/23；log_scan 0 / preflight ready / audit_tooling clean / audit_data matches / harvest up to date / retro OK。
- 偏差与风险：无（只改 CharMake 机位/站位/朝向；L_CharSelect、L_Login、灯光/材质/几何/UI 未动）。盲区：机位是 owner 07 截图构图的 CaptureViewport 匹配（103 无相机数据）；103 arch 本身无屋顶 → 画面右上仍透出天空；未解决登录背景，也未逐像素一致。
- 完整证据：`Docs/NEXT-SESSION.md` §609、`Saved/scratch/lxj567_cam/final_orbit_p6_crop.png`、`Saved/scratch/lxj567_logtail.txt`。
