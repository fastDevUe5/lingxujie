# 启动器（LXJ-559 原生 Win32 可执行 + LXJ-560 透明窗口；LXJ-558 HTML 已退役为作图对照）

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
- 真交互（`WM_LBUTTONDOWN/UP`、hover、pressed、`SetCapture`）：`进入游戏` → toast 2.6s（**不启动游戏**）；`关闭` → 真退出 exe；`最小化` → 真
  `ShowWindow(SW_MINIMIZE)`；`窗口模式` checkbox 真切换（默认勾选）；分辨率下拉 6 项**示意**可选；Esc 关下拉/关窗，Enter 同进入游戏。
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
进入游戏 (980,530) → toast；最小化 (1090,163) → `IsIconic=True` → `SW_RESTORE`；关闭 (1120,163) → 进程 `exit 0`。
（透明后 `PrintWindow` 图的透明区是黑色；真实桌面效果见 `LXJ560_launcher_desktop_crop.png`。）

## 盲区

- **本地复刻预览，不是官方启动器**：不联网/不下载更新/不做版本校验/不启动游戏客户端/无自动更新逻辑。
- 透明是 `bg.tga` 原始的 binary colour key（alpha 0/255，没有半透明/抗锯齿渐变）；键色区鼠标穿透；`#0063B1` 不再出现于窗口绘制。
- 资讯区是 `board_snapshot.png` 静态图（官方公开页 2026-12-26 本地镜像的 Edge 截图）；**没有** IE htmlview 的悬停/点击/换幻灯片；横幅是
  抓取当天的“春季…”（owner 10 月截图是“策马踏新程”；新闻还是那批 10 月内容）。
- 分辨率 6 项是示意（固定 skin 未给列表）；没有做 `scrollbar.tga` 自定义滚动；`MHCN.ini` 不透明未解。
- 窗口无标题栏/边框（WS_POPUP，拖背景移动）；无托盘/单实例/图标/32 位；未对 owner 附件（聊天端归一化 1142×658）做逐像素对比（原生
  按 `bg.tga` 的 1149×667 设计）。HTML 旧版只留作图对照。
- 桌面截图里出现的其它窗口是测试机屏幕上当时的内容（与启动器无关、不是我们画的）；截图只把本窗口临时 topmost（`SWP_NOACTIVATE`），
  随后正常 `WM_CLOSE` 退出。
