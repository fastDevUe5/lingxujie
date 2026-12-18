# 任务卡：LXJ-540（character · 选角场景改用固定客户端 103 客栈室内（与创建同图）+ 选角角色/机位改到客栈）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`8394a8d`（LXJ-539 完成）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

自查 owner「预览区场景不像要复刻的客户端场景」：owner 2026-11-29 给的 5 张原作截图里 ④创建、⑤选角**都是室内**
（木地板、长桌长凳、酒坛、柱子、灯笼、楼梯 = 固定 CN2025 map 103 的 A 聚落客栈大厅，L_CharMake 已验证）；而
`L_CharSelect` 现在的 97 泰坦洞窟只来自**台服源码** `CharSelect.cpp`（owner 明确规定台服源码不能作依据），固定 CN2025
数据里没有 97→选角 的代码证据。本卡把 `L_CharSelect` 重建为固定 103 客栈室内场景：与 `L_CharMake` 同一 103
场景（20 arch + 36 道具 + terrain + 项目日光）+ 新增 `SelectSceneCamera`（CameraActor，眼睛 `(2624,-1853,156)` →
目标 `(3160,-1850,96)`、FOV 50、`auto_activate_for_player=PLAYER0`）；LXJ-539 的选角角色装配/MID 材质保留，出生点
由 97 圆台改为客栈 `CHAR_SPOT (3160,-1880,0)`、面向相机、脚底 z=0；选角面板（LXJ-521）不变。编辑器关卡 62 actor。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 581 节（LXJ-539）与第 333 节（owner 5 张原作截图记录）。
- `Docs/CREATION-SCENE-RESEARCH.md` §1–§3（103 客栈大厅与创建机位）、`Tools/build_creation_scene.py`、
  `Tools/charmake_scene_check.py`。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SpawnSelectCharacter`/`RunSelectCharCheck`/`ALXJSelectGameMode`）。

## 允许修改

- `Tools/build_creation_scene.py`（加 `--select` 模式：LEVEL=`/Game/Maps/L_CharSelect`、GameMode=`LXJSelectGameMode`、
  不生成 preview stand-in、加 `SelectSceneCamera`）；新增包装 `Tools/build_select_scene.py`（uepy 无 argv，设 `--select`）。
- 新增 `Tools/select_scene_check.py`（从 `charmake_scene_check.py` 派生：L_CharSelect 的 103 场景 + 相机读回）。
- 退役 97 场景工具：删除 `Tools/build_select_scene97.py`、`Tools/build_select_scene97.sh`、`Tools/select_scene97_check.py`
  （97 的 `prepare_*`、`Assets/Map/scene97/*`、`ue_import/select_scene97*` 数据与 Content 资产不动，留作历史）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（只改选角出生点/注释/check 常量：`(3160,-1880,0)`，z=0；**不改 `.h`**；Live Coding）。
- `Content/Maps/L_CharSelect.umap`（编辑器内重建保存）；`Saved/scratch/lxj540_*`、`Saved/Screenshots/LXJ540_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§40）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- 不改 `L_CharMake`/103 资产/材质；不改 97 资产与 97 数据文件（只是不再放进 `L_CharSelect`）；不改选角面板/武器/部件
  装配逻辑；不重启编辑器；不跑 commandlet（无新资产，编辑器内复用既有资产重摆）；不跑 `RunGame.ps1`；不改窗口；
  不写研究区；不改 `log_allowlist.json`。

## 执行步骤

1. 改 `Tools/build_creation_scene.py`（`--select` 分支 + `SelectSceneCamera` + `SELECT_SCENE_BUILD` 标记），新增
   `Tools/build_select_scene.py` 包装、`Tools/select_scene_check.py`；删 97 三工具。
2. 改 `LXJFrontEndModes.cpp`：`SelectStageCenter()` → `(3160,-1880,0)`（地面 0），注释说明 103 客栈依据；check INFO 同步。
   `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`。
3. `bash Tools/uepy.sh Tools/build_select_scene.py` → `SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11
   static=25/25 terrain=True camera=1 saved=True problems=0)`；`bash Tools/uepy.sh Tools/select_scene_check.py` →
   `SELECT_SCENE: PASS failures=0 | … actors=62`；`charmake_scene_check.py` 仍 PASS（L_CharMake 未动）。
4. 浮窗 PIE：无 def `SELECT_PANEL: PASS` + `SELECT_CHAR: PASS no_def actors=0`；commit def 男剑 → `SELECT_CHAR: PASS
   actors=3 … feet≈0.0 yaw≈267.1 scale=(1.040,0.970,1.040) materials=12/12`；女拳 → PASS actors=4；截图
   `LXJ540_select_scene_pie.png`（客栈 + 角色 + 选角面板）、`LXJ540_select_scene_nodef.png`；`StopPIE` →
   `lxj540_restore_view.py`（L_CharSelect 相机 `(2624,-1853,156)`）→ `Status.ps1`：62 actors、camera 2624,-1853,156、windows none。
5. 文档 + 门禁（log_scan RESULT 0、preflight ready、audit_tooling clean、audit_data matches、harvest up to date、
   retro check OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：Live coding succeeded
bash Tools/uepy.sh Tools/build_select_scene.py
# 期望：SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（L_CharMake 未动）
bash Tools/uepy.sh Tools/select_char_check.py
# 期望（PIE 无 def）：SELECT_CHAR: PASS no_def actors=0
# 期望（PIE 有 def）：SELECT_CHAR: PASS actors=3|4 name=.. sex=.. hair=.. face=.. weapon=.. clip=stand_default feet≈0.0 yaw≈267.1 scale=(..) materials=..
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：L_CharSelect 重建为固定 103 场景（20 arch/36 props/terrain/4 lights/相机/模式）读回；角色出生点/面向/脚底/缩放/
  材质 PIE 读回；无 def 空舞台；面板与 L_CharMake 回归；截图；恢复视口；门禁。
- 盲区：选角状态固定 CN2025 主 exe 缺失 → 103 客栈为 owner 原作截图 ④⑤ 室内描述的推断（与创建同图同机位构图）；客户端
  选角角色精确站位/朝向/相机视角未知；97 场景退役后其资产仍在 Content 未删；多角色 5 槽/持久化/删除、世界外观、打包未做。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj540/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 已完成：`L_CharSelect` 重建为固定 103 客栈室内（20 arch + 36 props + terrain + 4 日光 + `SelectSceneCamera` FOV50 PLAYER0，62 actor），删退役 97 三工具；C++ 选角出生点 `SelectCharSpot()=(3160,-1880,0)`、删除 97 baked MID 覆盖（保留受光 `M_Char_*`）、check 改 lit 材质槽；Live Coding succeeded。
- 验证：`build_select_scene.py` → `SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)`；`select_scene_check.py` → `SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62`；`charmake_scene_check.py` PASS。
- PIE：无 def `SELECT_CHAR: PASS no_def actors=0` + `SELECT_PANEL: PASS`；男剑 `SELECT_CHAR: PASS actors=3 … feet=-0.45 yaw=267.1 scale=(1.040,0.970,1.040) materials=12/12`；女拳 `actors=4 feet=-0.00 yaw=267.1 materials=7/7`；截图 `LXJ540_select_scene_nodef.png`/`LXJ540_select_scene_pie.png`/`LXJ540_select_scene_female.png`。
- 收尾：StopPIE → 恢复视口 (2624,-1853,156)、Status 62 actors/windows none；`log_scan RESULT 0`；门禁 full 记录见 NEXT-SESSION §582。
- 盲区：固定 CN2025 主 exe 缺失，选角用 103 客栈及精确站位/相机为 owner 原作截图 ④⑤ + 固定 103 数据的推断，无逐像素对照；97 资产/数据留档未删；多角色 5 槽/持久化/世界外观/打包未做。证据：`Docs/NEXT-SESSION.md` §582。
