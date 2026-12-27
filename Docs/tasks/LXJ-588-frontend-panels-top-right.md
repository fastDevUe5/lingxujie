# 任务卡：LXJ-588（character · 创建/选角面板按固定脚本锚到右上）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`c509397`（owner 2026-12-27：「进入世界前的启动、登录、角色创建等是否问题已经修复完，我看有些地方还是乱的」）。

## 唯一目标

只修正 `L_CharMake` / `L_CharSelect` 两个 UMG 面板的锚定语义（位置结论以 1440×900 实拍为准）：
CharMake 的 251×389 面板与 CharSelect 的 197×345 面板应**锚右上，内容区 offset (-15, +90)**，即面板顶边
`y=90`（含 Windows 标题栏的整窗截图约 `y≈112`），而不是现在的右下锚 `(1,1)`、`offset (-15,-90)`（内容区顶边
`y≈421` / `y≈465`）。PIE 与重烤后的 Shipping 启动器链路各截一张图，并用 C++ check 断言锁住锚点/偏移。

Shipping 第一轮实拍又发现：CharSelect 面板落在 `y=134` 而非 90，L_Login / L_CharSelect 上下各有 45px 黑边。
根因已读回：`ACameraActor` 构造默认 `constrain_aspect_ratio=true`（引擎 `CameraActor.cpp:27-28`，AspectRatio=16:9），
1440×900 被字母箱为 1440×810（上下各 45px），`AddToPlayerScreen` 的 UMG 坐标因此只落在中间 810 高区域；
`SelectSceneCamera` 与 `LoginSceneCamera` 都是这种 CameraActor。**同一根因内**将这两台相机的
`constrain_aspect_ratio` 设为 false（不动机位/FOV/构图），让 UMG 取回整屏 1440×900（登录的黑边同时消失）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §629 与 §628
- `Assets/UI/char_make/CharMakeNewDlg.decoded.txt:3-9`、`Assets/UI/char_select/CharSelectDlg.decoded.txt:3-8`
- `Docs/reference/login_flow/{05_char_select,07_charmake_male}.png`
- `Source/LingXuJie/LXJCreationWidget.cpp:757-771`、`Source/LingXuJie/LXJSelectWidget.cpp:163-176`、
  `Source/LingXuJie/LXJDialogDrag.h:57-81`
- `Docs/CREATION-UI-ORIGINAL.md:36-51`（旧文档把 `#SCREENBASE 3` 推成右下，需同步更正）

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.cpp`、`Source/LingXuJie/LXJSelectWidget.cpp`（只改对话框 slot 锚点/对齐/
  偏移、注释与 PIE check 断言/INFO；不新增 UPROPERTY/UFUNCTION、不改类布局）
- `Tools/build_creation_scene.py`（只给 `SelectSceneCamera` / `LoginSceneCamera` 设
  `constrain_aspect_ratio=False`；不改机位/FOV/资产/摆位）、`Tools/select_scene_check.py`、
  `Tools/login_scene_check.py`（加约束断言）
- `Docs/CREATION-UI-ORIGINAL.md`、`Docs/CREATION-UI-ATLAS.md`（只更正/补充锚定证据）
- `Docs/tasks/LXJ-588-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、`Docs/CREATION-PLAN.md`
- `Saved/Screenshots/LXJ588_*`、`Saved/scratch/lxj588/*`、`Saved/Package/Shipping/**`（重烤产物）

## 禁止

- 不改 `L_Login` 三个对话框（中心/上置按钮/服务器列表已有参考证据）、不改 UI 贴图/字号/面板内容；
  只允许关 `LoginSceneCamera` 的 `constrain_aspect_ratio` 去掉黑边，不改登录机位/FOV/场景构图。
- 不改 103 场景、角色、灯光、材质；不试图在本卡修 CharMake/CharSelect 背景露天/缺屋顶（另卡）。
- 不绕过 `editor_restart.py`、不手动关编辑器；不把旧包当新验证；不删检查/放宽阈值。
- 用户未跟踪的 `Assets.zip` / `Content.zip` 一律不碰。

## 执行步骤

1. 认领：`current.json` `in_progress` + `next_task`，提交本卡与指针。
2. 改两个 Widget：`SetAnchors(FAnchors(1.f, 0.f))`、`SetAlignment(FVector2D(1.f, 0.f))`、
   `SetPosition(FVector2D(-15.f, 90.f))`。证据：CharMake `#POINT 772 0 251 389` 与 CharSelect
   `#POINT 827 0 197 345` 的 y 都从 0 起；`#OFFSET -15 90` 的 y=+90 放到顶边即 1440×900 内容区 top=90、
   右距 15；参考 07 截图面板 top≈112（标题栏约 22），05 截图为同量级，而右下锚实测 y≈421/465。
3. `RunPanelCheck` 新增/改断言：CharMake 251×389、anchors min/max=(1,0)、alignment=(1,0)、pos=(-15,90)；
   CharSelect 同步改旧 `(1,1)/(-15,-90)` 断言与 INFO 文本。只改 cpp → `Tools/live_compile.ps1`。
3b. Shipping 实测偏移根因：`Tools/build_creation_scene.py` 的 `build_select_camera()` /
   `build_login_camera()` 对 CameraComponent 设 `constrain_aspect_ratio=False`；`select_scene_check.py` /
   `login_scene_check.py` 断言为 False。重建 `L_CharSelect` / `L_Login`（`build_select_scene.py` /
   `build_login_scene.py`），checker 必须 PASS。
4. PIE 验收：载 `L_CharMake` → 浮窗开始 PIE → `Saved/scratch/charmake_panel_check.py`（期望 PASS）+
   SlateInspector 截图；`StopPIE` → 载 `L_CharSelect` → 浮窗开始 PIE → `Tools/select_panel_check.py`（期望 PASS）+
   截图。两张图量面板内容区 top≈90、right margin≈15。登录面板 check 做一次回归（不改它的锚）。
5. 回归：三 scene check PASS、`RunTests` 23/23、`log_scan RESULT 0`、`preflight ready`。
6. Shipping：`check_package_freshness.py` 核对；需要时通过 `editor_restart.py --action close` 合法关闭编辑器，
   `Tools\Package.ps1 -Config Shipping`（`Success - 0 error(s), 0 warning(s)` / `BUILD SUCCESSFUL` / FRESH），
   重启编辑器 → `SetupLayout` → 恢复 `L_ReplicaMap17` 默认观察位。
7. 真启动启动器链路（`Saved/scratch/lxj564_drive.py` + client click/type 脚本）到 `L_CharMake` / `L_CharSelect`：
   截 `LXJ588_shipping_charmake_top_right.png` / `LXJ588_shipping_select_top_right.png`，量 top/右边距；
   关闭启动器与客户端；删除本轮测试存档（若生成）。
8. 收尾：同步文档/卡结果 → 写 `Docs/NEXT-SESSION.md` → `handoff.py`；`log_scan` / `preflight` /
   `audit_tooling` / `audit_data`；最终编辑器回 `L_ReplicaMap17` 默认观察位、无 PIE、窗口布局正确。

## 验收命令与期望

```powershell
py Tools/preflight.py                                    # PREFLIGHT: ready
Select-String -Path Source/LingXuJie/LXJCreationWidget.cpp -Pattern 'FAnchors\(1\.f, 0\.f\)|SetPosition\(FVector2D\(-15\.f, 90\.f\)\)'   # 命中
Select-String -Path Source/LingXuJie/LXJSelectWidget.cpp  -Pattern 'FAnchors\(1\.f, 0\.f\)|SetPosition\(FVector2D\(-15\.f, 90\.f\)\)'   # 命中
# 编辑器内 PIE：L_CharMake
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0 ... INFO dialog 251x389 anchor (1,0) pos (-15,90)
# PIE：L_CharSelect
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0 ... INFO dialog 197x345 anchor (1,0) pos (-15,90)
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 ... camera=SelectSceneCamera(PLAYER0)（source asserts constrain_aspect_ratio=False）
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 ... camera=LoginSceneCamera(PLAYER0)（source asserts constrain_aspect_ratio=False）
powershell -ExecutionPolicy Bypass -File Tools/RunTests.ps1   # completed=23 failed=0 / ALL TESTS PASSED
py Tools/check_package_freshness.py                    # PACKAGE FRESH
Select-String -Path Saved/Logs/package_cook.log -Pattern 'Success - 0 error|BUILD SUCCESSFUL' | Select-Object -Last 2
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh      # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                                 # skill doc : matches FIXED_PAYLOAD_17
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh # RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：两个面板 slot 的 anchors/alignment/position 体积与 PIE check；1440×900 的 Shipping 实拍位置；三 scene check
  与 23 tests 回归；两相机 `constrain_aspect_ratio=False` 读回；包新鲜度；登录面板未改动的回归。
- 盲区：本卡只证明面板位置，不能证明 CharMake/CharSelect 的背景场景完整（当前截图右侧仍有天空/空地面/缺屋顶，
  属 LXJ-567 已知盲区，另卡）、不逐像素匹配字体/贴图/服务器列表样例、不覆盖非 1440×900 分辨率、
  不证明 `#SCREENBASE` 的其它编号语义（仅本轮修正的 3 有 `#POINT`+offset+参考图三方证据）。

## 止损

同一问题两轮无新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值/删测试/绕官方路径。
打包/重启受冷却限制就等待，不 `--force`，不擅自关编辑器。

## 交接

- 完成后写 `Docs/NEXT-SESSION.md` 新节并 `py Tools/handoff.py --spec Saved/scratch/lxj588/handoff_spec.json --allow-dirty`。
- 收尾：`bash Tools/log_scan.sh`（RESULT 0）、`py Tools/preflight.py`（ready）、`bash Tools/audit_tooling.sh`（clean）。

## 结果（≤5 行）

- 提交：`0c9a841`（面板右上锚点 + PIE check）、`f2d1e7a`（Select/Login 相机去 16:9 约束 + scene check 断言）；指针见 handoff。
- 验收：PIE `CHARMAKE_PANEL: PASS ... anchor (1,0) pos (-15,90)`、`SELECT_PANEL: PASS ... anchor (1,0) pos (-15,90)`；三 scene check PASS；RunTests 23/23。
- Shipping：2153 包 0 error/0 warning、FRESH；启动器真启动 1440×900 实测 CharMake/CharSelect 面板顶边均 y=90、右边距 15；登录/选角 45px 黑边消失（截图 `LXJ588_shipping_final_*.png`）。
- 偏差/风险：本轮只修面板锚定 + CameraActor 16:9 约束；背景露天/无屋顶、选角无上下条、助手文字/检测/取消/账号/更新器等仍未修；只验 1440×900 windowed。
- 完整证据：`Docs/NEXT-SESSION.md` §630；截图/量测在 `Saved/Screenshots/LXJ588_*`、`Saved/scratch/lxj588/*`。
