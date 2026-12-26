# 任务卡：LXJ-559（character · 启动器改为原生 Win32 可执行：`Launcher\LXJLauncher.exe`，取代 HTML 交付）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`db84768`（LXJ-558 交接指针，NEXT-SESSION §600）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。
> **后续（LXJ-560）**：owner 指出 03 截图的蓝是她的纯色桌面透出，不是窗口底 → 本卡里的蓝色填充作废；`Launcher/LXJLauncher.cpp` 已改
> 纯红 colour key + `WS_EX_LAYERED` + `LWA_COLORKEY` + 键色区 `HTTRANSPARENT`（无底色），exe 855,552 B。见 `Docs/tasks/LXJ-560-transparent-launcher.md`。

## 唯一目标

owner 2026-12-26 指出：「**不是叫你复刻客户端吗？怎么搞成了网页的形式**」。LXJ-558 交的 `Docs/launcher_preview/index.html` 是 HTML，不是
客户端。**改为原生 Windows 桌面启动器可执行文件**（Win32 + GDI+，C++，无 UE、无浏览器）：

1. `Launcher/LXJLauncher.cpp`（约 16.5 KB）：`wWinMain` + `RegisterClassExW` / `CreateWindowExW`（WS_POPUP|WS_SYSMENU|WS_MINIMIZEBOX，
   WS_EX_APPWINDOW；客户区 **1149×667**；标题「新墨香 启动器（本地复刻）」；居中工作区；`SetProcessDPIAware`；GDI+ 内存位图 +
   `BitBlt` 到窗口）。
   - 资源全部内嵌（`launcher.rc` RCDATA：8 张 `Docs/launcher_preview/assets/*.png` + `Docs/launcher_preview/board_snapshot.png`；`resource.h` ID 101–109；
     `LoadPngResource`：FindResource→LoadResource→GlobalAlloc/CreateStreamOnHGlobal→`Gdiplus::Bitmap::FromStream`）。
   - 画面（固定 CN2025 `skin.txt` 坐标）：蓝底 `#0063B1`→`bg.png` 1149×667 原大→ `board.png` 456,178,678×204 → `bar.png` 507,445,565×14 →
     `更新完成` (507,417) / `CMK26122301`（右侧 1055,417 右对齐）→ `GameStart` 三态 (887,495,195×68：normal/hover/pressed 源 x 0/195/390) →
     `Close`/`Minimization` 三态 (1112,155 / 1082,155，16×16，源 x 0/16/32) → `Resolution.png` (517,539,152×20)+文字 → `Choice.png`
     (681,539,20×20，勾选=右半格 20,0) → 下拉列表（打开时 517,559,152×100；6 项示意分辨率，当前项深灰底）。
   - 交互（真窗口、真鼠标，不靠浏览器）：`WM_LBUTTONDOWN/WM_LBUTTONUP/WM_MOUSEMOVE/WM_MOUSELEAVE` 命中矩形 + hover/pressed 三态 + `SetCapture`；
     `进入游戏` → toast（2.6s 定时 WM_TIMER 清掉，**不启动游戏**）；`关闭` → `PostMessage(WM_CLOSE)` 真实退出；`最小化` → `ShowWindow(SW_MINIMIZE)`；
     `窗口模式` checkbox 真实切换勾选态并 toast；分辨率下拉打开/选 6 项示意项并 toast（不改系统设置）；`WM_NCHITTEST` 背景=HTCAPTION
     （可拖窗口，控件区/下拉打开时=HTCLIENT），`WM_NCLBUTTONDBLCLK` 吃掉；`WM_SETCURSOR` 控件区手型；Esc 关下拉或关窗、Enter 视作进入游戏 toast。
   - `Launcher/build.ps1`（ASCII，只做启动命令）：call VS2026 `vcvars64.bat` → `rc /nologo /fo launcher.res launcher.rc` →
     `cl /nologo /utf-8 /EHsc /std:c++17 /O2 /DUNICODE /D_UNICODE LXJLauncher.cpp launcher.res /Fe:LXJLauncher.exe /link /SUBSYSTEM:WINDOWS`
     → 打印 `BUILD_OK: ...\Launcher\LXJLauncher.exe (N bytes)`。产物 exe 放 `Launcher\LXJLauncher.exe`（本机 855,040 B），
     `.gitignore` 加 `Launcher/*.exe|*.obj|*.res|*.pdb|*.ilk`（源码/rc/ps1 入库，二进制不入库）。
   - `Launcher/README.md`：位置、构建命令、实现边界；`Docs/LAUNCHER.md` 改口「原生 exe 是交付，`Docs/launcher_preview` HTML 退役为作图对照」；
     LXJ-558 卡顶加「已被 LXJ-559 取代」注。
2. 验证（`Saved/scratch/lxj558b_drive.py`，bundled Python + Pillow）：`subprocess.Popen(LXJLauncher.exe)` → EnumWindows 按 PID 找窗 →
   `PrintWindow(PW_RENDERFULLCONTENT)` 截客户区 1149×667 → `Saved/Screenshots/LXJ558_native_launcher.png`（518,582 B）；
   `PostMessageW(WM_LBUTTONDOWN/UP)` 到控件坐标（不用 OS 鼠标）：checkbox 691,548 切未选→截图 `LXJ558_native_checkbox_off.png`；再点回勾选；
   点分辨率 570,548 → 截图 `LXJ558_native_resolution_list.png` → 选第 2 项 1280 X 720 → 截图 `LXJ558_native_resolution_1280.png`；
   点进入游戏 (980,530) → 截图 `LXJ558_native_start_toast.png`；点最小化 (1090,163) → `IsIconic=True` → `ShowWindow(SW_RESTORE)`；
   点关闭 (1120,163) → 进程 `exit 0`。
3. 文档：`Docs/NEXT-SESSION.md` 新节、`Docs/LAUNCHER.md`、`Launcher/README.md`、`Docs/CREATION-PLAN.md` LXJ-559 条、本卡 done、current.json；
   门禁 + 工作提交 + handoff（`Saved/scratch/handoff_lxj559.json`）。**不改 UE 工程/编辑器**（pid 3664，L_CharSelect 62 actors camera 2624,-1853,156 不动）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §600（LXJ-558）、`Docs/LAUNCHER.md`、`Docs/tasks/LXJ-558-launcher-preview.md`。
- `Launcher/`（新）、`Docs/launcher_preview/assets/*.png`、`Docs/launcher_preview/board_snapshot.png`、`Docs/launcher_preview/launcher_layout.json`。
- VS2026：`C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.52.37025\bin\Hostx64\x64\cl.exe`；
  `…\VC\Auxiliary\Build\vcvars64.bat`；Windows SDK 10.0.26100（rc.exe）。`Saved/scratch/lxj558b_drive.py`。

## 允许修改

- 新增 `Launcher/**`（源码/资源脚本/构建脚本/README）、`Docs/tasks/LXJ-559-native-launcher.md`；
  `Docs/LAUNCHER.md`、`Docs/launcher_preview/README.md` 与 `index.html` 的「已退役对照」标注、`Docs/CREATION-PLAN.md`、`Docs/tasks/LXJ-558-launcher-preview.md` 顶注、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`.gitignore`（仅 Launcher 构建产物 5 行）；`Saved/scratch/lxj558b_*`、`Saved/Screenshots/LXJ558_native_*`。
- 生成不入库：`Launcher/LXJLauncher.exe`、`.obj/.res`（.gitignore 已挡）。

## 禁止

- 不用浏览器/HTML/Electron/UWP 作为交付；不改 `Source/`、`Content/`、`Assets/`、`Tools/` 的 UE 部分；不动编辑器；不登录官方客户端；不启动游戏；
- 不写 owner 凭据；不对系统做永久设置更改（分辨率下拉只改显示）；不声称是官方启动器；不冒称做了自动更新/版本校验/进程检测；
- 不提交 exe/obj/res；不重启/关闭编辑器；不 `taskkill`/`Stop-Process` 无关进程；不跑 `RunGame.ps1`。

## 执行步骤

1. `powershell -ExecutionPolicy Bypass -File Launcher\build.ps1` → `BUILD_OK ...LXJLauncher.exe (855040 bytes)`。
2. 跑 `Saved/scratch/lxj558b_drive.py` 驱动（启动/截图/checkbox/下拉/toast/最小化/关闭）→ 目视 `LXJ558_native_launcher.png`。
3. 文档改口（HTML 退役对照 → 原生 exe 交付）；`.gitignore` 挡构建产物；门禁；提交；handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 实测：BUILD_OK: C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe (855040 bytes)
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj558b_drive.py
# 实测：WINDOW … hwnd … pid …；5 张 1149×667 PrintWindow shots；MINIMIZED True；CLOSED exit 0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：原生 Win32 窗口 exe 真的创建/显示/关闭（进程 exit 0）；1149×667 客户区；9 份内嵌 RCDATA 资源加载；skin 全控件位置/三态绘制；
  checkbox 状态/分辨率下拉选项/进入游戏 toast/最小化/关闭通过 PostMessage 真消息驱动并截图验证；重建脚本 `build.ps1` 可重复编译；门禁。
- 盲区：**仍是本地复刻预览，不是官方启动器**：不连官网/不下载更新/不做版本校验/不启动游戏客户端/无自动更新逻辑；资讯区是
  `board_snapshot.png` 静态图（官方 launcher1 页 2026-12-26 镜像的 Edge 截图；不能像 IE htmlview 那样悬停/点击/换幻灯片；横幅与 owner 10 月
  截图不同）；分辨率 6 项是示意（固定 skin 没给列表）；没有做 `scrollbar.tga` 自定义滚动；`MHCN.ini` 不透明未解；窗口无标题栏/边框
  （WS_POPUP，可拖背景）；无托盘/单实例/图标；未做 32 位；未做可视化主题；未对照逐像素（owner 附件被归一化 1142×658 vs 原生 1149×667）。
  HTML 版 `Docs/launcher_preview` 只留作图对照，已退役。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查。编译失败先读 cl 输出（/utf-8 缺失会把中文宽字面量读坏）。

## 交接

- 完成后：写 `Saved/scratch/lxj559_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj559.json`（带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`。

## 结果（≤5 行）

- 交付位置：**双击 `C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe`**（855,040 B，64 位 Win32+GDI+，无控制台；客户区 1149×667，标题「新墨香 启动器（本地复刻）」）。LXJ-558 的 HTML 已标「已退役，仅作图对照」。
- 源码/构建：`Launcher/{LXJLauncher.cpp,resource.h,launcher.rc,build.ps1,README.md}`，9 个内嵌 RCDATA（8 张 `Docs/launcher_preview/assets/*.png` + `board_snapshot.png`）；`build.ps1` → `BUILD_OK ... (855040 bytes)`；`.gitignore` 挡 Launcher exe/obj/res/pdb/ilk。
- 真交互：三态 进入游戏/关闭/最小化 + hover；进入游戏 toast、关闭真退出、最小化真 ShowWindow；窗口模式 checkbox 真切换（默认勾选）；分辨率下拉 6 项示意可选；Esc/Enter；拖背景移动。
- 验证（`Saved/scratch/lxj558b_drive.py`，Popen+EnumWindows+PrintWindow 1149×667+PostMessage）：5 张 `LXJ558_native_*.png`（主图 518,582 B）；`MINIMIZED True`；`CLOSED exit 0`；`LAUNCHER_PREVIEW_PREPARE --check` PASS；preflight ready；log_scan 0；未改 UE/编辑器。
- 盲区：本地复刻预览，不联网/不更新/不启动游戏；资讯区=board_snapshot 静态图（无 htmlview 交互、横幅为抓取当天）；分辨率选项示意；无 scrollbar 自定义滚动；MHCN.ini 未解；无托盘/单实例/图标/32 位。证据：`Docs/NEXT-SESSION.md` §601、`Docs/LAUNCHER.md`、`Launcher/README.md`。
