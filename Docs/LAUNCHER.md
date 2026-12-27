# 启动器（LXJ-559 原生 Win32 可执行 + LXJ-560 透明窗口 + LXJ-564 真实启动客户端；LXJ-558 HTML 已退役为作图对照）

## 在哪看 / 怎么开

**双击 `Launcher\LXJLauncher.exe`**（`C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe`，64 位 Windows 桌面程序，无控制台）。
窗口标题「新墨香 启动器（本地复刻）」，客户区 **1149×667**，居中显示。

> owner 2026-12-26 指正①：「不是叫你复刻客户端吗？怎么搞成了网页的形式」→ LXJ-558 的浏览器 HTML 不是客户端。
> LXJ-559 已返工为原生 Win32 + GDI+ 窗口程序（C++，MSVC 编译，资源内嵌）。`Docs/launcher_preview/index.html` 那套 HTML 降级为作图对照，**不再是交付物**。
>
> owner 2026-12-26 指正②：「怎么还有蓝色背景，这个启动窗口应该是无背景的，我之前截图是因为我的桌面是纯色背景」→ **LXJ-560**：
> 旧版把 `#0063B1`（owner 03 采样色）当窗体底色填了，是错的——那只是她的纯色桌面从色键透明处透出来的颜色。
> 现在窗口是 `WS_EX_LAYERED` + `LWA_COLORKEY(RGB(255,0,0))`：`bg.tga` 的纯红 colour-key 区**真的透明**，桌面/背后窗口直接可见，键色区鼠标穿透。
> **不再填蓝底（也不要再在任何地方填不透明底）。**

- 源码与构建：[`Launcher/README.md`](../Launcher/README.md)（`LXJLauncher.cpp` / `resource.h` / `launcher.rc` / `build.ps1`）
- 截图（**真实桌面透出**，主图）：`Saved/Screenshots/LXJ560_launcher_desktop_crop.png`（1149×667，635,755 B；抓取时窗口临时 topmost、背后是测试机屏幕上的其它窗口）；
  `LXJ560_desktop_with_launcher.png`（2560×1440 整屏）。`PrintWindow` 的 `LXJ558_native_launcher.png` 透明区是黑（没有桌面）只用于控件回归。
- 素材/布局来源：[`Docs/launcher_preview/`](launcher_preview/README.md) 的 `assets/*.png` + `launcher_layout.json`（固定 CN2025 `skin.txt` + 8 TGA）
  与 `board_snapshot.png`（官方公开 launcher1 页本地镜像的 Edge 截图）

## 原生程序做了什么

- Win32 `CreateWindowExW`（`WS_POPUP|WS_SYSMENU|WS_MINIMIZEBOX`，`WS_EX_APPWINDOW|WS_EX_LAYERED`，无边框，可拖背景；`SetLayeredWindowAttributes(hwnd, RGB(255,0,0), 0, LWA_COLORKEY)`）；
  `WM_NCHITTEST`：`gBg` 该像素 alpha==0 → `HTTRANSPARENT`（键色区点击穿透），控件 → `HTCLIENT`，立绘/黑面板 → `HTCAPTION`；
  GDI+ `Graphics` 画到内存位图再 `BitBlt`（先 `FillRectangle(Color(255,255,0,0))` 纯红 key 底，`bg.png` 的 alpha0 处保留红 → 色键透明）；`SetProcessDPIAware`；`SetCursor` 手型。
- 9 个内嵌 RCDATA（8 张 `Docs/launcher_preview/assets/*.png` + `board_snapshot.png`）经 `FindResource→CreateStreamOnHGlobal→Bitmap::FromStream` 加载，
  不依赖工作目录/外置文件。
- 固定 skin 坐标与三态：`start` (887,495,195×68；GameStart 三段 0/195/390)、`close` (1112,155)/`minimize` (1082,155)（16×16，三段 0/16/32）、
  `bar` (507,445,565×14 满条)、`Resolution.png` 闭合 (517,539,152×20) + 列表 (517,559,152×100)、`Choice.png` (681,539,20×20)；`bg.png` 1149×667 在 0,0；
  `board.png` 456,178,678×204。
- 真交互（`WM_LBUTTONDOWN/UP`、hover、pressed、`SetCapture`）：`进入游戏` → `CreateProcessW` 启动打包客户端（LXJ-564，见下节）；
  `关闭` → 真退出 exe；`最小化` → 真 `ShowWindow(SW_MINIMIZE)`；`窗口模式` checkbox 真切换（默认勾选）；分辨率下拉 6 项可选；
  Esc 关下拉/关窗，Enter 同进入游戏。`窗口模式` + 分辨率决定启动参数（`-windowed` / `-fullscreen`、`-ResX= -ResY= -ForceRes`）。
- 文案：`更新完成` / `CMK26122301` / `1440 X 900` 按 owner 03；`窗口模式` 与「打击私服 抵制外挂 畅游江湖 共建墨香」已在 bg.tga 里，没重复画。

## 复算与验证

```powershell
py Tools/prepare_launcher_preview.py --check
# 实测：LAUNCHER_PREVIEW_PREPARE: PASS (8 TGAs -> docs/launcher_preview/assets PNG; bg keyed 251777 px; skin 7 controls; window 1149x667)
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 实测：BUILD_OK: C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe (855552 bytes)
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch\lxj560_transparent_check.py
# 实测：RECT 705 362 1854 1029 1149 667 → ImageGrab 桌面截图 LXJ560_desktop_with_launcher.png / LXJ560_launcher_desktop_crop.png
#       BGCHECK rel 5 5 with (217,226,232) without (217,226,231) / rel 100 200 with (200,184,157) without (199,183,155)（桌面透出，±1–2）
#       rel 400 600 with (86,107,128) without (36,36,36)（不透明立绘照画）→ CLOSED exit 0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch\lxj560_hittest_check.py
# 实测：keyed 5,5 -> -1 HTTRANSPARENT；keyed 100,200 -> -1；art 400,600 -> 2 HTCAPTION；panel 700,500 -> 2；
#       start 980,530 -> 1 HTCLIENT；checkbox 691,548 -> 1；resolution 570,548 -> 1；CLOSED exit 0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch\lxj558b_drive.py
# 实测（透明后回归）：PrintWindow 1149×667 × 5 shot → checkbox 切换 → 下拉选 1280 X 720 → start toast → MINIMIZED True → CLOSED exit 0
```

`Saved/scratch/lxj558b_drive.py` 用 `subprocess.Popen` 启动 exe、按 PID EnumWindows 找窗、`PrintWindow(PW_RENDERFULLCONTENT)` 截客户区、
`PostMessageW(WM_LBUTTONDOWN/UP)` 到控件坐标（不用系统鼠标）：checkbox (691,548) 勾→未勾→勾；分辨率 (570,548) 开列表→选第 2 项；
进入游戏 (980,530) → toast（LXJ-564 起改为启动客户端，见下节）；最小化 (1090,163) → `IsIconic=True` → `SW_RESTORE`；关闭 (1120,163) → 进程 `exit 0`。
（透明后 `PrintWindow` 图的透明区是黑色；真实桌面效果见 `LXJ560_launcher_desktop_crop.png`。）

## 盲区

- **本地复刻启动器，不是官方启动器**：不联网/不下载更新/不做版本校验/无自动更新逻辑；`进入游戏` 只启动本机已打包的本地复刻客户端（不检查更新/版本/账号）。
- 透明是 `bg.tga` 原始的 binary colour key（alpha 0/255，没有半透明/抗锯齿渐变）；键色区鼠标穿透；`#0063B1` 不再出现于窗口绘制。
- 资讯区是 `board_snapshot.png` 静态图（官方公开页 2026-12-26 本地镜像的 Edge 截图）；**没有** IE htmlview 的悬停/点击/换幻灯片；横幅是
  抓取当天的“春季…”（owner 10 月截图是“策马踏新程”；新闻还是那批 10 月内容）。
- 分辨率 6 项的列表仍是示意（固定 skin 未给列表）；选中的值会传给客户端 `-ResX/-ResY -ForceRes`，未逐个分辨率目测；
  没有做 `scrollbar.tga` 自定义滚动；`MHCN.ini` 不透明未解。
- 窗口无标题栏/边框（WS_POPUP，拖背景移动）；无托盘/单实例/图标/32 位；未对 owner 附件（聊天端归一化 1142×658）做逐像素对比（原生
  按 `bg.tga` 的 1149×667 设计）。HTML 旧版只留作图对照。
- 桌面截图里出现的其它窗口是测试机屏幕上当时的内容（与启动器无关、不是我们画的）；截图只把本窗口临时 topmost（`SWP_NOACTIVATE`），
  随后正常 `WM_CLOSE` 退出。

## LXJ-564：进入游戏 → 打包客户端 → L_Login → 世界（2026-12-26 实测）

- `Launcher/LXJLauncher.cpp`：`进入游戏` 点击 / Enter → `CreateProcessW` 启动本地打包客户端
  （优先 `..\Saved\Package\Shipping\Windows\LingXuJie.exe`，其次 Development；`LXJ_CLIENT_EXE` 可覆盖）；
  参数 `-windowed`/`-fullscreen` + `-ResX= -ResY= -ForceRes`（按界面当前选项）+ `-NoSplash`；已有 `LingXuJie*.exe`
  进程时 toast「客户端已在运行」不重复拉起；每次尝试追加 `Saved\Logs\launcher.log`（`launch ok pid=<pid> exe=... args=...`）；
  找不到 exe 时 toast + MessageBox。`LXJ_CLIENT_EXTRA_ARGS` 仅供测试附加参数。
- `Config/DefaultEngine.ini`：`GameDefaultMap=/Game/Maps/L_Login.L_Login`（`EditorStartupMap` 仍 `L_Character`）。
  Shipping 的 `appGetStartupMap` 会清空命令行（`UnrealEngine.cpp:14041-14045`），所以入口图必须走默认地图设置。
  `Config/DefaultGame.ini`：`+MapsToCook` 加 `L_Login/L_CharMake/L_CharSelect/LingXuJie`；`+DirectoriesToAlwaysCook` 加前端
  `LoadObject` 路径目录（`/Game/UI`、`/Game/Input`、`/Game/Replica/Audio/Loose/interface`、`/Game/Replica/AudioEvent`、
  `/Game/Moxiang/Skeletal/CreationParts{,W}`、`CharMakeWeapons`、`Characters`、`/Game/Characters/Replica`）。
  `Tools/audit_scene_isolation.py` 的默认图断言改为 L_Login。
- **断点（实测）**：首轮打包后，登录/选角界面用默认 `APlayerController` 没开 UI 输入模式 → `GetCursorInfo flags=0`
  （无鼠标光标），系统鼠标点「连接」/第 2 行都没有反应；`Enter` 倒是能切 L_CharMake（LoginGameMode 的轮询键路径）。
  修复：`LXJFrontEndModes.cpp` 匿名空间 `EnsureFrontEndUiInput(PC)` 在 Login/Select 的 Tick 给 PC 设
  `FInputModeGameAndUI`（`DoNotLock`、`SetHideCursorDuringCapture(false)`）+ `SetShowMouseCursor(true)`（与
  `LXJCharMakeController` 同一套官方设置）；Live Coding 14:58:59 `Live coding succeeded` → 重打 Shipping。
- **实测（第二轮 Shipping，2026-12-26 15:02–15:04）**：launcher 点击 → `Saved/Logs/launcher.log`
  `launch ok pid=6292 ... args="...\LingXuJie.exe" -windowed -ResX=1440 -ResY=900 -ForceRes -NoSplash` →
  客户端 `UnrealWindow` pid 6664，client 1440×900 → 截图 `LXJ564_launcher_click_server_list.png`（103 天安楼 + 服务器列表 4 行）；
  `GetCursorInfo flags=1` → 点 连接 → 登录对话框（`LXJ564_click_connect_dialog.png`）→ 点 登录 → 二级密码
  （`LXJ564_click_login_second_password.png`）→ 点 1 2 3 4 → 显示 `****`（`LXJ564_second_password_1234.png`）→ 确认 →
  L_CharMake（`LXJ564_confirm_to_charmake.png`）→ 名称框输入 `tester`（`LXJ564_charmake_typed_name.png`）→ 点 创建 →
  L_CharSelect 槽 tester（`LXJ564_charmake_commit_to_select.png`）→ 点 连接 → LingXuJie 世界（`LXJ564_enter_world.png`，
  HUD/角色可见）。全部在**打包 Shipping 客户端**里，不是编辑器 PIE。
- 重打：`Tools/Package.ps1 -Config Shipping` 退出 0；`Manifest_UFSFiles_Win64.txt` 含四张地图；cook
  `Success - 0 error(s), 6 warning(s)`（3 个 `/Game/Moxiang/Skeletal/Characters/m_character_stand/Materials` 旧材质 SM6
  编译失败 → Default Material，列入盲区）。
- 复现（`Saved/scratch/lxj564_drive.py` → `lxj564_client_click.py` → `lxj564_type.py` 是测试脚本，不入库）：
  ```powershell
  powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
  # BUILD_OK ... LXJLauncher.exe (1023488 bytes)
  py Saved/scratch/lxj564_check_config.py
  # LXJ564_CONFIG: PASS
  & 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj564_drive.py --no-extra-log
  # launcher click → launcher.log launch ok → UnrealWindow → Saved/Screenshots/LXJ564_launcher_click_server_list.png
  ```
- 盲区：本次只测 1440×900 窗口 + `-ForceRes`；其它分辨率/全屏未目测；客户端仍是本地复刻，不联网/不验证账号；
  `选角连接进入世界后的玩家外观` 仍是既有 blocked 项（世界截图可见角色/HUD，但未与原始逐像素对照）；
  cook 的 3 个旧材质告警未修（Default Material）；没有 Shipping 可用的 UE 日志（Shipping 无日志，验证靠截图 +
  launcher.log + 窗口/光标探测）；未测试退出流程/重连/多角色。

## LXJ-586：世界图改为 `L_ReplicaMap17` + 前端 UI 缩放 1:1（2026-12-27 实测）

- **世界图**：`Source/LingXuJie/LXJFlowSubsystem.h` 的 `WorldMap()` 从 `/Game/Maps/LingXuJie`
  （P0 combat test）改为 `/Game/Maps/L_ReplicaMap17`。`Config/DefaultGame.ini` 的 `+MapsToCook` 追加
  `L_ReplicaMap17`（并保留旧的 `LingXuJie`）。Shipping 的 `appGetStartupMap` 在 `UE_BUILD_SHIPPING`
  清空命令行（`UnrealEngine.cpp:14042-14045`），所以命令行指定地图无效，只能走默认入口地图 + 流程换图。
  `Tools/audit_scene_isolation.py` 的 `WORLD` 同步为 `L_ReplicaMap17`（无 GameMode override，287 actors）。
- **重烤/实测**：`Tools\Package.ps1 -Config Shipping` exit 0，`package_cook.log` `FULL COOK`、
  `Cooked packages 2147 / Remain 0`（LXJ-585 是 1776）、`Success - 0 error(s), 0 warning(s)`、`BUILD SUCCESSFUL`；
  paks `LingXuJie-Windows.utoc` 14:19:22，`PACKAGE FRESH by 3.1 min`；`Saved/Cooked/.../ReferencedSet.txt`
  含 `/game/maps/l_replicamap17`（1）与 `/game/replica/map/17_objects`（42）。
  启动器真实点击「进入游戏」→ Shipping（launcher.log `14:20:31 launch ok pid=15392 ... -log`，窗口 pid 14872）
  → 服务器列表「连接」→ 登录「登录」→ 二级密码 1234「确认」→ `L_CharMake` 输入 `tester`「创建」→ `L_CharSelect`
  「连接」→ **`L_ReplicaMap17`**（截图 `Saved/Screenshots/LXJ586_shipping_17_world.png`：兰州广场/红牌坊/竹丛/角色/HUD）。
  本轮测试没有找到生成的 `LXJCharacters.sav`（`%LOCALAPPDATA%\LingXuJie\Saved`、项目 `Saved` 均无），基线保持无存档；
  客户端 `-log` 也没有产出可读的 Shipping 日志（`%LOCALAPPDATA%\LingXuJie\Saved\Logs` 无新文件），证据是窗口截图 + launcher.log。
- **服务器列表窗口偏大（owner：「视口是否有点近」→「启动后那个服务器列表选择窗口」）**：参考
  `Docs/reference/login_flow/01_server_list.png` 里对话框是 **249–251 × 387–389 px**；修复前 Shipping
  `LXJ585_shipping_login.png` 是 **292 × 452 px**（=1.17×）。根因 `Config/DefaultEngine.ini`
  `[/Script/Engine.UserInterfaceSettings] UIScaleRule=ScaleToFit` + `DesignScreenSize=(1024,768)`，在 1440×900
  客户区给 scale=min(1440/1024, 900/768)=1.171875。改为 `DesignScreenSize=(X=1440,Y=900)`（1440×900 下 scale=1.0）。
  重烤后 Shipping 真实截图：服务器列表 **249×386**、16+ 徽标与上下边条同步回到参考比例；CharMake 面板
  **249×388**（设计 251×389）、CharSelect 面板 **194×343**（设计 197×345）。对照图
  `Saved/Screenshots/LXJ586_login_serverlist_before_after.png`（参考 / 修复前 / 修复后）。
- **盲区**：只在 1440×900 `-windowed -ForceRes` 测；其它分辨率按 ScaleToFit 比例缩放未目测；只验到进入 17 世界首屏，
  没跑移动/战斗/性能/逐像素；17 图仍是既有复刻质量；参考 05/07 的 CharMake/CharSelect 面板在右上，代码仍按
  `#OFFSET -15 90` 锚右下（LXJ-586 前就如此，本轮只改缩放，未改锚定）。
- **LXJ-587 补充**：从启动器链路建角（默认男 `tester`）进入 `L_ReplicaMap17` 后，世界里的玩家现在是刚创建的角色
  （creation base `23000+m_hand01+27000` + `m_hair01`/`m_face01` followers + 剑 `SM_CreationWeaponSwordM`），
  不再是旧的固定 `SK_Man`（`23250/27250` 服装）。截图 `Saved/Screenshots/LXJ587_shipping_world_created_character.png`
  与 `LXJ586_shipping_17_world.png` 对照；`LXJ587_before_after_world_character.png` 为 选角 / 修复前 / 修复后 并排。

## LXJ-588：创建/选角面板回右上 + 去掉登录/选角的 16:9 黑边（2026-12-27 实测）

- **问题**：参考 05/07 的 CharSelect/CharMake 面板都在**右上**；代码把固定脚本的 `#SCREENBASE 3` 推断为右下，
  用锚点 `(1,1)` / offset `(-15,-90)`，Shipping 里面板掉在 y≈419（选角）/ 421（创建）。固定脚本
  `CharMakeNewDlg #POINT 772 0 251 389`、`CharSelectDlg #POINT 827 0 197 345` 的 y 都从 0 起，
  `#OFFSET -15 90` 配合参考图 → 右上 `(1,0)` / `(-15,+90)`（内容区 top=90、右距 15）。
- **先修的根因**：`ULXJCreationWidget` / `ULXJSelectWidget` 改 `SetAnchors(1,0)`、`SetAlignment(1,0)`、
  `SetPosition(-15,90)`；C++ `CHARMAKE_PANEL` / `SELECT_PANEL` check 断言该 slot，防回归。PIE 两张图与两个
  check PASS。
- **Shipping 第一轮又发现**：`L_CharSelect` 面板 y=134、`L_Login`/`L_CharSelect` 上下各有 45px 黑边。读回
  `SelectSceneCamera.constrain_aspect_ratio=True`、`LoginSceneCamera.constrain_aspect_ratio=True`；来源是
  `ACameraActor` 构造默认（`Engine/Source/Runtime/Engine/Private/Camera/CameraActor.cpp:27-28`，16:9）。
  1440×900 被字母箱为 1440×810（上下各 45px），`AddToPlayerScreen` 的 UMG 顶锚被下推 45px。
  `Tools/build_creation_scene.py` 的 `build_select_camera()` / `build_login_camera()` 显式设
  `constrain_aspect_ratio=False`（机位、朝向、FOV 不变）；`select_scene_check.py` / `login_scene_check.py`
  加断言并 PASS（`select=62 actors / login=62 actors`）。
- **最终 Shipping（1440×900，真启动器链路）**：`check_package_freshness.py` → `PACKAGE FRESH`；`Package.ps1 -Config
  Shipping` exit 0，`FULL COOK` 2153 包 / 0 error(s), 0 warning(s) / `BUILD SUCCESSFUL`，utoc mtime `15:21:53`。
  `lxj564_drive.py` → `launcher.log 15:22:53 launch ok pid=11436`，Shipping 窗口 pid 12036、client 1440×900；
  服务器列表 → 连接 → 登录 → 二级密码 1234 → 确认 → `L_CharMake` → 输入 tester → 创建 → `L_CharSelect`。
  截图 `Saved/Screenshots/LXJ588_shipping_final_server_list.png`（无 45px 黑边，上下装饰条直达边）、
  `LXJ588_shipping_final_charmake.png`、`LXJ588_shipping_final_select.png`；
  像素测量（`Saved/scratch/lxj588/measure_panels.py`）：CharMake 面板顶边 y=90 / 右边距 15 / 251×389；
  CharSelect 面板顶边 y=90 / 右边距 15 / 197×345；修复前选角为 y=134（黑边）/ 419（旧右下锚）。
  测试角色未生成 `LXJCharacters.sav`（`%LOCALAPPDATA%\LingXuJie\Saved\SaveGames` 与项目 `Saved/SaveGames` 均不存在）；
  启动器与 Shipping 客户端已用各自 hwnd 的 `WM_CLOSE` 关闭，编辑器不受影响。
- **盲区**：只测 1440×900 `-windowed -ForceRes`；其它分辨率/全屏未目测；只证面板位置与相机无黑边，不证明
  CharMake/CharSelect 背景完整（103 A 聚落无屋顶、选角相机仍朝露天、背景元素不齐，另卡）；不逐像素匹配
  字体/贴图/真实登录认证。`Tools/build_creation_scene.py` 的改法是显式覆盖引擎 CameraActor 默认，不是改引擎资产。
