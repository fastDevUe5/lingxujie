# 启动器（LXJ-559 · 原生 Win32 可执行；LXJ-558 HTML 已退役为作图对照）

## 在哪看 / 怎么开

**双击 `Launcher\LXJLauncher.exe`**（`C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe`，64 位 Windows 桌面程序，无控制台）。
窗口标题「新墨香 启动器（本地复刻）」，客户区 **1149×667**，居中显示。

> owner 2026-12-26 指正：「不是叫你复刻客户端吗？怎么搞成了网页的形式」→ LXJ-558 的浏览器 HTML 不是客户端。
> LXJ-559 已返工为原生 Win32 + GDI+ 窗口程序（C++，MSVC 编译，资源内嵌）。`Docs/launcher_preview/index.html` 那套 HTML 降级为作图对照，**不再是交付物**。

- 源码与构建：[`Launcher/README.md`](../Launcher/README.md)（`LXJLauncher.cpp` / `resource.h` / `launcher.rc` / `build.ps1`）
- 截图（PrintWindow 实测）：`Saved/Screenshots/LXJ558_native_launcher.png`（1149×667，518,582 B）
- 素材/布局来源：[`Docs/launcher_preview/`](launcher_preview/README.md) 的 `assets/*.png` + `launcher_layout.json`（固定 CN2025 `skin.txt` + 8 TGA）
  与 `board_snapshot.png`（官方公开 launcher1 页本地镜像的 Edge 截图）

## 原生程序做了什么

- Win32 `CreateWindowExW`（`WS_POPUP|WS_SYSMENU|WS_MINIMIZEBOX`，`WS_EX_APPWINDOW`，无边框，可拖背景；`WM_NCHITTEST` 背景=HTCAPTION / 控件=HTCLIENT）；
  GDI+ `Graphics` 画到内存位图再 `BitBlt`；`SetProcessDPIAware`；`SetCursor` 手型。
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
# 实测：BUILD_OK: C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe (855040 bytes)
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj558b_drive.py
# 实测：WINDOW … hwnd …, pid … → PrintWindow 1149×667 × 5 张 shot → checkbox 状态切换 OK → 下拉 → 选 1280 X 720 →
#       start toast OK → MINIMIZED True → CLOSED exit 0
```

`Saved/scratch/lxj558b_drive.py` 用 `subprocess.Popen` 启动 exe、按 PID EnumWindows 找窗、`PrintWindow(PW_RENDERFULLCONTENT)` 截客户区、
`PostMessageW(WM_LBUTTONDOWN/UP)` 到控件坐标（不用系统鼠标）：checkbox (691,548) 勾→未勾→勾；分辨率 (570,548) 开列表→选第 2 项；
进入游戏 (980,530) → toast；最小化 (1090,163) → `IsIconic=True` → `SW_RESTORE`；关闭 (1120,163) → 进程 `exit 0`。

## 盲区

- **本地复刻预览，不是官方启动器**：不联网/不下载更新/不做版本校验/不启动游戏客户端/无自动更新逻辑。
- 资讯区是 `board_snapshot.png` 静态图（官方公开页 2026-12-26 本地镜像的 Edge 截图）；**没有** IE htmlview 的悬停/点击/换幻灯片；横幅是
  抓取当天的“春季…”（owner 10 月截图是“策马踏新程”；新闻还是那批 10 月内容）。
- 分辨率 6 项是示意（固定 skin 未给列表）；没有做 `scrollbar.tga` 自定义滚动；`MHCN.ini` 不透明未解。
- 窗口无标题栏/边框（WS_POPUP，拖背景移动）；无托盘/单实例/图标/32 位；未对 owner 附件（聊天端归一化 1142×658）做逐像素对比（原生
  按 `bg.tga` 的 1149×667 设计）。HTML 旧版只留作图对照。
