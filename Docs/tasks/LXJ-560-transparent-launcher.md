# 任务卡：LXJ-560（character · 启动器窗口去掉蓝底：WS_EX_LAYERED + LWA_COLORKEY 真透明）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`ab4e1f5`（LXJ-559 交接指针，NEXT-SESSION §601）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 2026-12-26：「**怎么还有蓝色背景，这个启动窗口应该是无背景的，我之前截图是因为我的桌面是纯色背景**」。
→ LXJ-559 的原生窗口里 `DrawScene` 先填了 `#0063B1`（误把 owner 03 截图采样的桌面色当窗体底色）。**去掉蓝底，窗口按
`bg.tga` 的纯红 colour key 真透明**（桌面/后面的窗口透出来；键色区鼠标穿透）。

1. `Launcher/LXJLauncher.cpp`：
   - `DrawScene`：`FillRectangle(Color(255,0,99,177))` → `FillRectangle(Color(255,255,0,0))`（纯红 colour key 底）；`bg.png` 的 alpha0 处保留红；
     Board/进度条/按钮/文字照旧叠在上面（都不在键色区）。
   - `CreateWindowExW` 扩展样式加 `WS_EX_LAYERED`；Create 后 `SetLayeredWindowAttributes(gWnd, RGB(255,0,0), 0, LWA_COLORKEY);`。
   - `WM_NCHITTEST` 开头：若 `gBg` 在该像素 alpha==0 → `return HTTRANSPARENT;`（键色区点击穿透；其它逻辑不变：控件 HTCLIENT，黑面板/立绘 HTCAPTION）。
   - 头注释改：蓝是 owner 桌面透出，不是窗口底；不再填蓝。
2. 重建：`Launcher\build.ps1` → `BUILD_OK ... LXJLauncher.exe (855552 bytes)`（原 855,040）。
3. 验证：
   - `Saved/scratch/lxj560_transparent_check.py`：Popen 启动 → EnumWindows 按 PID 找窗 → `SetWindowPos(HWND_TOPMOST, SWP_NOACTIVATE)` →
     `PIL.ImageGrab.grab()` 真实桌面截图 `Saved/Screenshots/LXJ560_desktop_with_launcher.png` + 按窗矩形裁 `LXJ560_launcher_desktop_crop.png`
     （1149×667；键色区里能看到桌面其它窗口/壁纸——**不是蓝底**）；`ShowWindow(SW_HIDE)` 截同一背景 without；对比键色点
     (5,5)/(100,200) 近似相同（±1–2，桌面取整/动态），不透明点 (400,600) 不同。WM_CLOSE → exit 0。
   - `Saved/scratch/lxj560_hittest_check.py`：SendMessage(WM_NCHITTEST) → 键色 (5,5)/(100,200) = **-1 HTTRANSPARENT**；
     不透明立绘 (400,600)/黑面板 (700,500) = **2 HTCAPTION**；进入游戏 (980,530)/checkbox (691,548)/分辨率 (570,548) = **1 HTCLIENT**。
   - 回归：`Saved/scratch/lxj558b_drive.py` 再跑（透明改动后控件照常）：5 张 shot、`MINIMIZED True`、`CLOSED exit 0`。
     `PrintWindow` 的图现在透明区显示黑（无蓝）——桌面版看 `LXJ560_launcher_desktop_crop.png`。
   - `py Tools/prepare_launcher_preview.py --check`（把 `bg_color` 注释改口后重算）→ PASS；preflight ready；log_scan 0。
4. 文档改口：`Launcher/README.md`、`Docs/LAUNCHER.md`（透明机制/新 exe 大小/新截图/盲区）、`Docs/launcher_preview/README.md`（#0063B1 是桌面不是窗底）、
   `Docs/tasks/LXJ-559-native-launcher.md` 顶注（LXJ-560 已去蓝底，exe 855,552）、`Docs/CREATION-PLAN.md` LXJ-560 条、
   `Tools/prepare_launcher_preview.py` 的 `bg_color` 说明、NEWT-SESSION、本卡 done、current.json；提交 + handoff。
   `.gitignore` 仍挡住 Launcher 的 exe/obj/res/pdb/ilk。**不改 UE 工程/编辑器**（pid 3664，L_CharSelect 62 actors camera 2624,-1853,156）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §601、`Docs/tasks/LXJ-559-native-launcher.md`、`Launcher/LXJLauncher.cpp`（DrawScene/NCHITTEST/wWinMain）、
  `Docs/LAUNCHER.md`、`Launcher/README.md`、`Docs/launcher_preview/launcher_layout.json`。
- `Saved/scratch/lxj558b_drive.py`（控件回归）、`lxj560_transparent_check.py`、`lxj560_hittest_check.py`（本轮新建）。

## 允许修改

- `Launcher/LXJLauncher.cpp`、`Launcher/README.md`；`Docs/LAUNCHER.md`、`Docs/launcher_preview/README.md`、`Docs/launcher_preview/launcher_layout.json`（prepare 重算）、
  `Tools/prepare_launcher_preview.py`（只改 bg_color 说明/新增 note）；`Docs/tasks/LXJ-560-transparent-launcher.md`、`Docs/tasks/LXJ-559-native-launcher.md` 顶注、
  `Docs/CREATION-PLAN.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`；`Saved/scratch/lxj560_*`、`Saved/Screenshots/LXJ560_*`、`LXJ558_native_*.png`（驱动重跑覆盖）。
- 生成不入库：`Launcher/LXJLauncher.exe/.obj/.res`。

## 禁止

- 不填任何不透明窗口底色/壁纸；不用 UpdateLayeredWindow 重写整套；不改控件坐标/三态/文案；不改 skin/TGA/board_snapshot；
- 不动 UE/编辑器（pid 3664 保持）；不重启/关闭编辑器；不关闭别人的窗口（截图只把我们自己的窗口临时置顶 NOACTIVATE，再正常 WM_CLOSE）；
- 不提交 exe/obj/res；不写 owner 凭据。

## 执行步骤

1. 改 `Launcher/LXJLauncher.cpp`（red key fill / WS_EX_LAYERED+LWA_COLORKEY / WM_NCHITTEST HTTRANSPARENT）→ `Launcher\build.ps1`。
2. 跑 `lxj560_transparent_check.py`（桌面截图 + hide/unhide 差分）与 `lxj560_hittest_check.py`；跑 `lxj558b_drive.py` 回归。
3. 看 `LXJ560_launcher_desktop_crop.png`（应见窗口后面其他内容，不再是蓝底色）；文档改口；门禁；提交；handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 实测：BUILD_OK: C:\Users\tk\Desktop\lingxujie\Launcher\LXJLauncher.exe (855552 bytes)
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj560_transparent_check.py
# 实测：WINDOW 新墨香 启动器（本地复刻）… RECT 705 362 1854 1029 1149 667；
#       BGCHECK rel 5 5 with (217,226,232) without (217,226,231) / rel 100 200 …；CLOSED exit 0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj560_hittest_check.py
# 实测：keyed 5,5 -> -1；keyed 100,200 -> -1；art 400,600 -> 2；panel 700,500 -> 2；start/checkbox/resolution -> 1；CLOSED exit 0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj558b_drive.py
# 实测：5 张 PrintWindow shot → MINIMIZED True → CLOSED exit 0
py Tools/prepare_launcher_preview.py --check
# 期望：LAUNCHER_PREVIEW_PREPARE: PASS (... window 1149x667)
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：去蓝底后真实桌面（ImageGrab，窗口临时 topmost + NOACTIVATE）截图证明键色区能看到背后的窗口/桌面；with/without 差分键色点一致；
  WM_NCHITTEST 对键色返回 HTTRANSPARENT、控件 HTCLIENT、立绘/面板 HTCAPTION；重建后的全部控件回归成功（MINIMIZED True / exit 0）。未改 UE。
- 盲区：**仍是本地复刻预览**，不联网/不更新/不启动游戏；资讯区 board_snapshot 静态图；分辨率选项示意；没有做 32 位/托盘等。
  透明为 binary colour key（`bg.tga` 原始的 alpha 0/255，无半透明渐变、无抗锯齿 alpha）；桌面截图里出现的其它窗口是测试机当时屏幕上的
  内容（与启动器无关，不是我们画的）；`PrintWindow` 的透明区呈黑（无桌面）→ 以桌面截图为准。文件大小 855,552 B。
  旧的 `Tools/prepare_launcher_preview.py --check` 输出里的 `window 1149x667` 与 `bg keyed 251777 px` 不变。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查。若截图出现蓝底仍存在，先查 `DrawScene` 是否还填 `#0063B1` / 是否用了旧的 exe。

## 交接

- 完成后：写 `Saved/scratch/lxj560_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj560.json`（带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`。

## 结果（≤5 行）

- 修好了：`Launcher/LXJLauncher.cpp` 去 `#0063B1` 填充 → 纯红 colour key；`WS_EX_LAYERED` + `SetLayeredWindowAttributes(hwnd, RGB(255,0,0), 0, LWA_COLORKEY)`；`WM_NCHITTEST` 对 `gBg` alpha==0 的像素返回 `HTTRANSPARENT`。重建 `BUILD_OK ... LXJLauncher.exe (855552 bytes)`。
- 真透明：`lxj560_transparent_check.py` 的 `ImageGrab` 桌面截图 `LXJ560_launcher_desktop_crop.png`（1149×667 635,755 B）里键色区看到背后窗口/桌面；with 与 without（`SW_HIDE`）同点差分：5,5 (217,226,232)/(217,226,231)、100,200 (200,184,157)/(199,183,155)；不透明立绘 400,600 不同（86,107,128 vs 36,36,36）。
- `lxj560_hittest_check.py`：keyed 5,5 / 100,200 → `-1 HTTRANSPARENT`；art 400,600 / panel 700,500 → `2 HTCAPTION`；start 980,530 / checkbox 691,548 / resolution 570,548 → `1 HTCLIENT`；CLOSED exit 0。回归 `lxj558b_drive.py`：5 shot、MINIMIZED True、CLOSED exit 0。
- 文档改口：LAUNCHER.md、Launcher/README.md、launcher_preview/README.md、LXJ-559 卡顶注、`Tools/prepare_launcher_preview.py` 的 bg_color 说明（重算 `--check` PASS）、CREATION-PLAN LXJ-560、NEXT-SESSION §602；preflight ready、log_scan 0；未改 UE/编辑器（pid 3664）。
