# 任务卡：LXJ-554（character · 登录前 8 张 owner 截图对照 + `L_Login` 改按固定 103 室外重建）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`3147680`（LXJ-553 交接指针，NEXT-SESSION §595）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 2026-12-26 给了 8 张原作登录前截图（sha256 见 `Assets/UI/login_flow/screenshots.json`）：服务器列表、连接、启动器、二级密码、
选角×2、创建×2。**截图里 4 张登录界面（服务器列表／连接／二级密码）的背景都是固定 103 的**天安楼室外**（樱花树、酒旗、马、天安楼匾），
不是 LXJ-552 用 94 图搭的金色浮岛**。按 LXJ-540（选角场景以 owner 截图为准改用 103 客栈）先例，本卡只把 `L_Login` 的场景换成 103 室外：

1. `Tools/build_creation_scene.py` 新增 `--login` 模式：`LEVEL=/Game/Maps/L_Login`、`GAME_MODE_PATH=/Script/LingXuJie.LXJLoginGameMode`、
   复用 103 的 20 组 arch + 36 个 login 道具 + `M_LZ_103_GroundTile` 地形 + 4 件日光；不建 preview stand-in；
   - 新增 `build_login_camera()`：`LoginSceneCamera`（CameraActor）：eye `(18971,-2070,410)`、yaw `-90`、pitch `8.4`、FOV `70`、
     `auto_activate_for_player=PLAYER0`（由 owner 截图的屋顶/门/院落对位，用 `CaptureViewport(captureTransform)` 候选机位试拍得出）；
   - `build_daylight(sun_yaw)`：login 模式 Sun yaw `-55`（pitch -42 等其余值不动）——当前 yaw 35 时门楼是背光面（LXJ-504 盲区），
     owner 截图里门楼正面受暖光；
   - 保存关卡 → 打印 `LOGIN_SCENE_BUILD: PASS (...)`。
2. 新增 `Tools/build_login_scene.py` 包装（设 `sys.argv=[..., "--login"]`，恢复 argv，同 `build_select_scene.py` 约定）。
3. `Tools/login_scene_check.py` 改为 103 口径（从 `Tools/select_scene_check.py` 派生）：level/mode/62 actor（20 arch + 36 props + terrain +
   4 lights + `LoginSceneCamera`）、相机位置/朝向/FOV/PLAYER0、20 arch 标签、36 道具摆位/动画、地面材质 4 贴图、无 `MX_LZ_94_*` 残留。
   期望：`LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=4 camera=LoginSceneCamera(PLAYER0) actors=62`。
4. 证据落盘：8 张 owner 截图（LFS PNG）→ `Docs/reference/login_flow/`，sha256/尺寸清单 `Assets/UI/login_flow/screenshots.json`；
   `Docs/CREATION-SCENE-RESEARCH.md` 新 §50 写逐张对照 + 差异清单（本卡不改的 UI 差异：登录条/16+ 徽标、`保存账号`/游戏官网/账号注册、
   服务器列表、二级密码、启动器都未做；`ServerListDlg.bin`/`NumberPad.bin`/`IDDlg_N.bin` 是未知 AES key 版本 → blocked）。
5. PIE：`L_Login` 浮窗 PIE → `Tools/login_panel_check.py` `LOGIN_PANEL: PASS failures=0` → 截图 `Saved/Screenshots/LXJ554_login_pie.png`
   → `StopPIE` → `Saved/scratch/lxj540_restore_view.py` 恢复 `L_CharSelect` 62 actors camera `2624,-1853,156`。
6. 文档同步（CREATION-SCENE-RESEARCH、CREATION-PLAN、SCENE-ARCHITECTURE 3.1、任务卡、NEXT-SESSION、current.json）、门禁、提交。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §595（LXJ-553）、§594（LXJ-552）、`Docs/CREATION-SCENE-RESEARCH.md` §40（LXJ-540 先例）、§48/§49（94）。
- `Tools/build_creation_scene.py`（`--select` 分支、`build_daylight`、`build_select_camera`、`main`）、`Tools/build_select_scene.py`、
  `Tools/select_scene_check.py`、`Tools/login_scene_check.py`、`Tools/login_panel_check.py`、`Tools/lxj540_restore_view.py`。
- owner 截图副本 `Saved/scratch/lxj554_owner_shots/*.png`（本轮从 attachments 复制，sha256 与原件一致）。

## 允许修改

- `Tools/build_creation_scene.py`（只加 `--login` 分支/参数；不改默认与 `--select` 行为）、新增 `Tools/build_login_scene.py`、
  重写 `Tools/login_scene_check.py`。
- 生成（不入库）：`Saved/scratch/lxj554_*`、`Saved/Screenshots/LXJ554_*`；Content：`Content/Maps/L_Login.umap`。
- 新增 `Docs/reference/login_flow/*.png`、`Assets/UI/login_flow/screenshots.json`；文档 `Docs/CREATION-SCENE-RESEARCH.md`（§50）、
  `Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- 不改 C++/`.h`/UMG 面板（登录条、16+ 徽标、保存账号、官网/注册、服务器列表、二级密码、启动器均为后续卡）；不改 `L_CharMake`/`L_CharSelect`；
- 不删 94 资产/`Assets/Map/scene94/*`/`Saved/LoginScene94/*`/`Tools/prepare_login_scene94*.py`/`Tools/build_login_scene94.*`（保留历史）；
- 不改 `Assets/UI/*` 既有文件、`Assets/Map/log_allowlist.json`、窗口尺寸/位置；不写研究区；不跑 `RunGame.ps1`；不非 `editor_restart.py` 关/重启编辑器；
- 不宣称逐像素一致：机位是 owner 截图 + 几何推断的近似；不改 94 的结论（§48/§49 仍在，L_Login 不再用它）。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（editor pid 14896 / `L_CharSelect` 62 actors / camera `2624,-1853,156`）。
2. 证据落盘：复制 8 张截图 → `Docs/reference/login_flow/`；写 `Assets/UI/login_flow/screenshots.json`（name/sha256/size/说明）；
   写 §50 对照结论（逐张 UI 文本、与现状差异）。
3. 改 `Tools/build_creation_scene.py`（`--login`）+ 新增 `Tools/build_login_scene.py`；`bash Tools/uepy.sh Tools/build_login_scene.py`
   → `LOGIN_SCENE_BUILD: PASS (...)`；`bash Tools/uepy.sh Tools/login_scene_check.py` → `LOGIN_SCENE: PASS failures=0 ... actors=62`。
4. 若画面构图/光照不对：只调 login 机位/日光参数重跑 builder（不改其他关卡）。
5. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）→ `bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`
   → SlateInspector Screenshot → `Saved/Screenshots/LXJ554_login_pie.png` → `StopPIE` → `Saved/scratch/lxj540_restore_view.py` → `Status.ps1`（windows none）。
6. 文档 + 门禁 + 工作提交 + `py Tools/handoff.py --spec Saved/scratch/handoff_lxj554.json`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/uepy.sh Tools/build_login_scene.py
# 期望：LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=4 camera=LoginSceneCamera(PLAYER0) actors=62
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（PIE L_Login）：LOGIN_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624,-1853,156 yaw 0.3 pitch -6.4
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：`L_Login` 103 室外（20 arch + 36 props + terrain + 4 lights + `LoginSceneCamera`）读回；相机 eye/yaw/pitch/FOV/PLAYER0；
  PIE 登录面板 PASS + 截图目视；8 张 owner 截图哈希落盘与逐张对照；恢复 `L_CharSelect`；门禁。
- 盲区：登录机位/FOV/日光 yaw 来自 owner 截图构图测量 + 候选机位试拍，**不是**固定数据里的相机（`103.map` 无相机字段）；未逐像素对齐；
  owner 截图的 UI 新控件（登录条/16+ 徽标/保存账号/官网/注册/服务器列表/二级密码/启动器）本卡不做；`IDDlg_N.bin`/`ServerListDlg.bin`/
  `NumberPad.bin` 仍是未知 AES key（blocked，只能按截图观察）；94 的 5 行零变换与 FOV 讨论不因此关闭；未做打包/cook。

## 止损

同一个问题两轮没有新证据就停下写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改阈值、删检查或改其他关卡来掩盖。
若画面与 owner 截图差异大，只允许调 login 机位/日光参数重跑，最多 3 轮，仍不像就记录并问人。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff_lxj554.json`（spec 带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 对照：owner 8 张截图 → `Docs/reference/login_flow/*.png` + `Assets/UI/login_flow/screenshots.json`；01/02/04 的登录背景是 103 天安楼室外（不是 94）→ `L_Login` 按 103 室外重建；CREATION-SCENE-RESEARCH §50。
- 实现：`build_creation_scene.py --login`（62 actor = 20 arch + 36 login 道具 + 地形 + 4 灯 + `LoginSceneCamera` eye (18971,-2070,410) yaw -90 pitch 8.4 FOV 70 PLAYER0，Sun yaw -55，`LXJLoginGameMode`）+ `Tools/build_login_scene.py`；`login_scene_check.py` 改 103 口径。
- 验证：`LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)`；`LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=4 camera=LoginSceneCamera(PLAYER0) actors=62`；PIE `LOGIN_PANEL: PASS failures=0` + `LXJ554_login_pie.png`（1,835,476 B）；select/charmake check PASS；log_scan 0；恢复 L_CharSelect 62 actors camera 2624,-1853,156。
- 盲区：机位/FOV/Sun yaw 是截图构图测量+候选试拍（非固定数据，未逐像素）；UI 未做（登录条 / 16+ 徽标 / 保存账号 / 官网 / 注册 / 服务器列表 / 二级密码 / 启动器；`IDDlg_N`/`ServerListDlg`/`NumberPad`/`CodeDlg` blocked）；94 数据/资产/工具留档。证据：`Docs/NEXT-SESSION.md` §596。
