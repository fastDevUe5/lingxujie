# LXJ-559 / LXJ-560 · 新墨香 启动器（原生 Win32 可执行）

## 打开

**双击 `Launcher\LXJLauncher.exe`**（本机 855,552 B，64 位，无控制台窗口）。
窗口标题「新墨香 启动器（本地复刻）」，客户区 1149×667，居中显示。拖背景空白处可以移动窗口；`Esc` 关下拉或关窗；`Enter` 同「进入游戏」。

这是把 LXJ-558 的 HTML 预览**返工为真正的 Windows 桌面窗口程序**（Win32 + GDI+，C++，不经过浏览器、不用 UE）。
**仍是本地复刻预览，不是官方启动器**：不联网、不更新、不启动游戏。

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
- `进入游戏`：hover/pressed 三态（GameStart 的 3 段）+ 点击 toast「进入游戏（本地复刻预览：不启动游戏客户端）」，2.6 s 自动消失。
- `关闭`：真的 `PostMessage(WM_CLOSE)` 退出 exe；`最小化`：真的 `ShowWindow(SW_MINIMIZE)`（任务栏可还原）。
- `窗口模式` checkbox：点一下真切换（Choice.tga 两半格）；默认勾选（owner 截图 03）。
- 分辨率下拉：点开绘制 6 项（**示意**：固定 skin 没给列表），选一项改显示并 toast；不改任何系统设置。
- `更新完成`、`CMK26122301`、`1440 X 900` 按 owner 03 截图画出（`窗口模式` 与「打击私服…」已在 bg.tga 里，不重复画）。
- 资讯区是 `board_snapshot.png`（官方公开页 `launcher1` 的 2026-12-26 本地镜像的 Edge 截图）——**静态图**，没有 IE htmlview 的悬停/点击/幻灯片。

## 盲区（明说）

不连官方服务器/不下载更新/不校验版本/不启动游戏客户端/无自动更新逻辑；资讯区静态；
分辨率选项示意；无 `scrollbar.tga` 自定义滚动；`MHCN.ini` 不透明未解；窗口无边框无标题栏（WS_POPUP，靠拖背景移动）；
未做托盘/单实例/图标/32 位；未对 owner 附件（被归一化 1142×658）逐像素比对（原生按 1149×667 设计）。
透明只有 binary colour key，没有 alpha 渐变；键色区点击穿透。上一版 HTML `Docs/launcher_preview/index.html` 已退役，只留作图对照。

## 验证

```powershell
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 实测：BUILD_OK ... LXJLauncher.exe (855552 bytes)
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
