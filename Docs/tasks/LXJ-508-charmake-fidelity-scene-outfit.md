# 任务卡：LXJ-508（character · 创建界面复刻修正：客栈室内机位 + 默认服装/靴子贴图）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`50f26f5`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

针对 owner「人物创建这块复刻程度很差」做两项可验收修正：
1. **场景/机位**：把 `L_CharMake` 的预览角色从 A 聚落墙外 `(2000,-2750,0)` 移到 103 A 聚落客栈大厅室内木地板区 `CHAR_SPOT=(3160,-1880,0)`（背后是长桌长凳、酒坛、木柱与灯笼、红窗格墙、楼梯——owner 原作截图 ④ 的室内元素），PIE 固定机位改为从西向东看（`OrbitYaw=0`、`OrbitPitch=-6`，相机约 `(2624,-1853,156)`，自动取景 60% 身高的既有逻辑不改），角色默认面朝镜头（`CharacterYaw=-90`）；编辑器默认视角同步为同一构图（`CAMERA_EYE/CAMERA_TARGET`）；面板锚点/构图（角色偏左、右 1/4 面板位）不变。
2. **默认外观贴图**：创建预览 base `SK_CreationBase` 的衣服/靴子槽改为原作参考的 `M_Char_sm_dress02_push`（青绿腰带、蓝裤、白内衬）与 `M_Char_m_foots_push`（深色布靴），不再用 `sm_dress01`（红腰带白裤）/`M_kinrin_s`（红金靴）；`Tools/build_creation_parts.py::assign_materials` 接入 `build_character.TEXTURE_OVERRIDES`（`{"23250":"sm_dress02","27250":"m_foots"}`），并重指派现有 base 材质。

验收：`CHARMAKE_SCENE: PASS failures=0`（含新 `SPOT` 与 base 材质槽断言）；`CHARMAKE_PANEL: PASS failures=0`；浮窗 PIE 截图 `Saved/Screenshots/LXJ508_charmake_pie.png` 可见室内客栈背景 + 青绿腰带蓝衣 + 深色靴。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 549 节。
- `Docs/CREATION-SCENE-RESEARCH.md`（第 1–3、6 节；owner 原作截图 ④ 为室内：木地板、长桌长凳、酒坛、柱子、灯笼、楼梯）。
- `Docs/CREATION-UI-ORIGINAL.md` 第 1、2 节；`Docs/CHARACTER-ASSETS.md` 第 74–75 行（24250→`sm_dress02`、28250→`m_foots`）与 `Docs/reference/charmake_front.png`。
- `Tools/build_creation_scene.py`（`CHAR_SPOT`/`CAMERA_EYE`/`HEAD_HEIGHT`/`build_preview_standin`/`set_camera`）、`Tools/charmake_scene_check.py`（`SPOT`）、`Tools/build_creation_parts.py::assign_materials`、`Tools/build_character.py`（`TEXTURE_OVERRIDES`/`ensure_material`）。
- `Source/LingXuJie/LXJCharMakePawn.h/.cpp`（`ApplyCamera`/`CharacterYaw`/`AddOrbitInput`）、`Source/LingXuJie/LXJFrontEndModes.cpp::ALXJCharMakeGameMode::StartPlay`（固定机位数值）。

## 允许修改

- `Tools/build_creation_scene.py`：`CHAR_SPOT`、相机常量（`CAMERA_EYE`/新增 `CAMERA_TARGET`）、`build_preview_standin` 的站立 yaw、`set_camera` 目标。
- `Tools/charmake_scene_check.py`：`SPOT` 更新；新增创建预览 base 材质槽断言（`23250_*`→`M_Char_sm_dress02_push`、`27250_*`→`M_Char_m_foots_push`；缺资产记 FAIL）。
- `Tools/build_creation_parts.py`：`assign_materials` 使用 `helpers["TEXTURE_OVERRIDES"]`。
- `Source/LingXuJie/LXJCharMakePawn.h`：新增非反射公有方法 `SetCharacterYaw(float)`（只改函数体，无类布局变化）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`ALXJCharMakeGameMode::StartPlay` 的固定机位常数（`OrbitYaw=0`、`OrbitPitch=-6`、`CharacterYaw=-90`）与注释。
- `Saved/scratch/*`（探针/截图/材质重指派脚本）、`Saved/Screenshots/LXJ508_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不改面板 UI/布局/文案/选项/滑块/委托/数据表/登录条；不改 103 地形/20 组 arch/36 道具/日光/雾/天光/道具动画；不改 `login_flower03` 静态 actor。
- 不改女性 base 材质（`w23250`/`w27250`：无原作证据，保持现状）；不新建材质资产（复用既有 `M_Char_sm_dress02_push`/`M_Char_m_foots_push`）；不删任何旧资产。
- 不改 `ALXJCharMakePawn::ApplyCamera` 的取景算法与相机偏移；不改 `AddOrbitInput` 的固定机位语义；不恢复自由旋转/缩放（owner 2026-12-01 决定）。
- 不碰研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制；不批量保存（改的是已存在资产槽位 ≤ 12 项，编辑器内直接改）。

## 执行步骤

1. 场景：`Tools/build_creation_scene.py` 设 `CHAR_SPOT=(3160,-1880,0)`、`CAMERA_EYE=(2624,-1853,156)`、`CAMERA_TARGET=(3160,-1850,96)`、preview stand-in yaw `-90`；`charmake_scene_check.py` 的 `SPOT` 同步。
2. 编辑器内 `bash Tools/uepy.sh Tools/build_creation_scene.py`（既有资产全部复用 → placement-only，0 新建资产）→ `CHARMAKE_SCENE_BUILD: PASS`，保存关卡与编辑器视角。
3. C++：`LXJCharMakePawn.h` 加 `SetCharacterYaw(float)`；`LXJFrontEndModes.cpp` `StartPlay` 改固定机位（`OrbitYaw=0`、`OrbitPitch=-6`、`CharacterYaw=-90`）→ `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`（期望 `Live coding succeeded`）。
4. 贴图：`build_creation_parts.py::assign_materials` 加 `TEXTURE_OVERRIDES`；写 `Saved/scratch/lxj508_fix_base_materials.py` 加载 `SK_CreationBase`，用 `build_character` helpers 对每个槽按同一规则重指派并写回 `materials`、保存；读回槽位 → 23250→`M_Char_sm_dress02_push`、27250→`M_Char_m_foots_push`、其余槽不变。
5. 验证：`bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`；浮窗 PIE：`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；SlateInspector Screenshot → `Saved/Screenshots/LXJ508_charmake_pie.png`（室内客栈背景 + 青绿腰带蓝衣 + 深色靴）；`StopPIE`；恢复 `L_CharMake` 创建视角（`Saved/scratch/lxj507_set_camera.py` 同款调用，改目标为 `CAMERA_TARGET`）并保存。
6. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（preview 在 3160,-1880,0；base 材质 23250→sm_dress02_push、27250→m_foots_push）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0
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

- 覆盖：新 `CHAR_SPOT`/相机与 PIE 固定机位（`OrbitYaw=0`、`CharacterYaw=-90`）经 PIE 面板检查与 SlateInspector 截图确认；编辑器默认视角读回；base 材质槽读回断言（进 `charmake_scene_check.py`）；`build_creation_parts.py` 未来重建沿用 override；日志/工作流/数据/教训门禁。
- 盲区：没有 owner 的原作截图 ④ 可逐像素对照——室内元素（长桌长凳/酒坛/柱子/灯笼/楼梯）按 `lxj508_probe` 的 CaptureViewport 探针选定；103 这套 arch 无屋顶（顶视开放），天空/远处蓝色 sky_plane 会入镜（未改几何）；女性 base 材质未改；角色默认站姿/发型/脸未改；HUD 字体/助手「香香」未做（另卡）；未重跑 C++ 自动化测试（只改机位常数与一个非反射 setter，仍跑 `run_tests.sh` 视时间）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 550 节；验收：PASS（`CHARMAKE_SCENE_BUILD: PASS … anim=11/11 static=25/25 problems=0`；`Live coding succeeded`；`CHARMAKE_SCENE: PASS failures=0` base_slots=6 preview=True；`CHARMAKE_PANEL: PASS failures=0`）。
- 偏差与风险：无可逐像素对照的原作截图 4；103 arch 无屋顶/远处 sky_plane 入镜；裤腿在 sm_dress02 下仍偏白（UV 未修）；预览无手持武器；女性 base 未改；C++ 仅 Live Coding（磁盘模块仍 12:33）；未重跑 run_tests。
- 完整证据：`Docs/NEXT-SESSION.md` 第 550 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 9 节 / `Saved/Screenshots/LXJ508_charmake_pie.png`
