# LXJ-559 / LXJ-560 / LXJ-564 · 新墨香 启动器（原生 Win32 可执行）

## 打开

**双击 `Launcher\LXJLauncher.exe`**（本机 855,552 B，64 位，无控制台窗口）。
窗口标题「新墨香 启动器（本地复刻）」，客户区 1149×667，居中显示。拖背景空白处可以移动窗口；`Esc` 关下拉或关窗；`Enter` 同「进入游戏」。

这是把 LXJ-558 的 HTML 预览**返工为真正的 Windows 桌面窗口程序**（Win32 + GDI+，C++，不经过浏览器、不用 UE）。
**本地复刻启动器，不是官方启动器**：不联网、不更新。**LXJ-564 起「进入游戏」会真正启动本地打包客户端**
（优先 `..\Saved\Package\Shipping\Windows\LingXuJie.exe`，其次 Development；环境变量 `LXJ_CLIENT_EXE` 可覆盖路径）。
客户端的默认入口是 `/Game/Maps/L_Login`（服务器列表），登录链路由 `ULXJFlowSubsystem` 换图到 L_CharMake → L_CharSelect → LingXuJie。

**LXJ-560：窗口没有底色**。owner 指出 03 截图里的蓝是她的纯色桌面透出来的；旧版把采样到的 `#0063B1` 画成底是错的。
现在窗口是 `WS_EX_LAYERED` + `LWA_COLORKEY(RGB(255,0,0))`：`bg.tga` 的纯红 colour-key 区**真的透明**（桌面/背后窗口直接可见），
键色区鼠标也穿透（`WM_NCHITTEST` 返回 `HTTRANSPARENT`）。**不要在任何地方再填蓝底/任何不透明窗口底色。**

## 源码与构建

| 文件 | 作用 |
| --- | --- |
| `LXJLauncher.cpp` | `wWinMain` + `CreateWindowExW`（WS_POPUP 无边框 + WS_EX_LAYERED + LWA_COLORKEY）、GDI+ 绘制 + `BitBlt`；鼠标消息驱动控件 |
| `resource.h` / `launcher.rc` | 9 个内嵌 RCDATA：`..\Docs\launcher_preview\assets\{bg,GameStart,Close,Minimization,bar,Resolution,scrollbar,Choice}.png` + `board_snapshot.png` |
| `build.ps1` | VS2026 `vcvars64.bat` → `rc` → `cl /utf-8 /EHsc /std:c++17 /O2 /DUNICODE /D_UNICODE … /link /SUBSYSTEM:WINDOWS` |

```powershell
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 实测：BUILD_OK: C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe (855552 bytes)
```

产物 `LXJLauncher.exe` / `.obj` / `.res` / `.pdb` 被 `.gitignore` 挡住、不入库；源码/rc/ps1/README 入库。
背景/TGAs/chk 来自固定 CN2025 `moxiang-study/client/Image/Autopatch/CN/skin.txt` + TGA；PNG 由
`Tools/prepare_launcher_preview.py --check` 复算（`bg.tga` 纯红 251,777 px 色键 → alpha）。`#0063B1` 只是 owner 03 的桌面采样色，
旧 HTML 对照件曾拿它当底；**原生版不画蓝**。

## 透明窗口（LXJ-560）

- `DrawScene` 先 `FillRectangle(Color(255,255,0,0))` 纯红；`bg.png` 的 alpha=0 处保留纯红 → `LWA_COLORKEY(RGB(255,0,0))` 让这些像素透明。
- `CreateWindowExW(..., WS_EX_APPWINDOW | WS_EX_LAYERED, ..., WS_POPUP|WS_SYSMENU|WS_MINIMIZEBOX, ...)`；
  Create 后 `SetLayeredWindowAttributes(gWnd, RGB(255,0,0), 0, LWA_COLORKEY)`。
- `WM_NCHITTEST`：若 `gBg->GetPixel(p)` 的 alpha==0 → `return HTTRANSPARENT`（键色区点击穿透）；控件 → `HTCLIENT`；立绘/黑面板 → `HTCAPTION`（拖窗）。
- 透明是 `bg.tga` 原始的 binary colour key（无半透明/抗锯齿 alpha 渐变）；`PrintWindow` 截出的透明区是黑色（没有桌面），
  要看真实效果用桌面截图 `Saved/Screenshots/LXJ560_launcher_desktop_crop.png`。

## 画什么 / 能点什么

- 固定 skin 坐标：`start` (887,495,195×68)、`close` (1112,155,16×16)、`minimize` (1082,155,16×16)、`probar` (507,445,565×14)、
  `resolution` 闭合 (517,539,152×20) + 列表 (517,559,152×100)、`full` checkbox (681,539,20×20)、board (456,178,678×204)。
- `进入游戏`：hover/pressed 三态（GameStart 的 3 段）；点击（或 Enter）→ `CreateProcessW` 启动打包客户端，命令行为
  `"<exe>" -windowed|-fullscreen -ResX=w -ResY=h -ForceRes -NoSplash`（按界面当前选项）；成功 toast「正在启动游戏客户端…」，
  找不到 exe 弹出错误框；已有 `LingXuJie*.exe` 进程时 toast「游戏客户端已在运行」不重复拉起。
  每次尝试追加一行到 `..\Saved\Logs\launcher.log`：`launch ok pid=<pid> exe=<path> args=<...>` / `launch failed ...` / `launch skipped ...`。
  环境变量 `LXJ_CLIENT_EXTRA_ARGS` 可给测试附加参数（如 `-log`）。
- `关闭`：真的 `PostMessage(WM_CLOSE)` 退出 exe；`最小化`：真的 `ShowWindow(SW_MINIMIZE)`（任务栏可还原）。
- `窗口模式` checkbox：点一下真切换（Choice.tga 两半格）；默认勾选（owner 截图 03）。
- 分辨率下拉：点开绘制 6 项（列表仍是固定 skin 没给列表的示意）；选一项改显示并 toast「下次进入游戏生效」，启动时作为 `-ResX/-ResY -ForceRes` 传给客户端。
- `更新完成`、`CMK26122301`、`1440 X 900` 按 owner 03 截图画出（`窗口模式` 与「打击私服…」已在 bg.tga 里，不重复画）。
- 资讯区是 `board_snapshot.png`（官方公开页 `launcher1` 的 2026-12-26 本地镜像的 Edge 截图）——**静态图**，没有 IE htmlview 的悬停/点击/幻灯片。

## 盲区（明说）

不连官方服务器/不下载更新/不校验版本/无自动更新逻辑；资讯区静态；客户端是本机打包的本地复刻（`Saved/Package/...`），
没有网络登录/账号校验；分辨率列表的选择只作为启动参数（未逐一目测）；无 `scrollbar.tga` 自定义滚动；`MHCN.ini` 不透明未解；
窗口无边框无标题栏（WS_POPUP，靠拖背景移动）；
未做托盘/单实例/图标/32 位；未对 owner 附件（被归一化 1142×658）逐像素比对（原生按 1149×667 设计）。
透明只有 binary colour key，没有 alpha 渐变；键色区点击穿透。上一版 HTML `Docs/launcher_preview/index.html` 已退役，只留作图对照。

## 验证

```powershell
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 实测：BUILD_OK ... LXJLauncher.exe (1023488 bytes)（LXJ-564 后；LXJ-560 时是 855552）
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj560_transparent_check.py
# 实测：RECT 705 362 1854 1029 → ImageGrab LXJ560_desktop_with_launcher.png / LXJ560_launcher_desktop_crop.png（1149×667）
#       BGCHECK rel 5 5 with (217,226,232) without (217,226,231) / rel 100 200 with (200,184,157) without (199,183,155)（桌面透出，±1–2）
#       → CLOSED exit 0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj560_hittest_check.py
# 实测：keyed 5,5 -> -1 HTTRANSPARENT；keyed 100,200 -> -1；art 400,600 -> 2 HTCAPTION；panel 700,500 -> 2；
#       start 980,530 -> 1 HTCLIENT；checkbox 691,548 -> 1；resolution 570,548 -> 1；CLOSED exit 0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj558b_drive.py
# 实测（透明后回归）：5 张 PrintWindow 1149×667 shot → MINIMIZED True → CLOSED exit 0
```

截图：`Saved/Screenshots/LXJ560_launcher_desktop_crop.png`（**真实桌面透出**，主图）、`LXJ560_desktop_with_launcher.png`（2560×1440 整屏）；
回归 `LXJ558_native_launcher.png`（PrintWindow，透明区是黑）与 `LXJ558_native_checkbox_off.png`、`LXJ558_native_resolution_list.png`、
`LXJ558_native_resolution_1280.png`、`LXJ558_native_start_toast.png`（LXJ-560 重跑后的大小见 NEXT-SESSION §602）。

### LXJ-564 真链路（2026-12-26 实测，Shipping 打包客户端）

```powershell
# 1) 启动器点「进入游戏」→ launcher.log 记 launch ok + 客户端 UnrealWindow 1440×900
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj564_drive.py --no-extra-log
# → Saved/Logs/launcher.log: launch ok pid=6292 ... -windowed -ResX=1440 -ResY=900 -ForceRes -NoSplash
# → Saved/Screenshots/LXJ564_launcher_click_server_list.png（103 天安楼 + 服务器列表 4 行）
# 2) 系统鼠标（SendInput）+ 键盘（SendInput Unicode）：连接 → 登录 → 二级密码 1/2/3/4 → 确认 → L_CharMake →
#    名称框 tester → 创建 → L_CharSelect → 连接 → LingXuJie 世界
#    截图：LXJ564_click_connect_dialog / click_login_second_password / second_password_1234 / confirm_to_charmake /
#          charmake_typed_name / charmake_commit_to_select / enter_world .png（Saved/Screenshots/）
```

关键修复：登录/选角的默认 `APlayerController` 在打包客户端里没有鼠标光标（`GetCursorInfo flags=0`）→
点按钮没反应；`LXJFrontEndModes.cpp` 给两个 GameMode 的 Tick 加 `EnsureFrontEndUiInput(PC)`：
`FInputModeGameAndUI` + `SetShowMouseCursor(true)`（同 `LXJCharMakeController`），修后 `flags=1` 全链可点。
注意：编辑器 PIE 的 SlateInspector 直点会绕过这一点，不能当作真实客户端可点的证据。
