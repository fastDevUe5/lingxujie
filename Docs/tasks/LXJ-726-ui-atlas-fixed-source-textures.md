# 任务卡：LXJ-726（登录 UI：服务器列表/二级密码按固定源换原版 atlas 贴图与 BTNTEXT 三色）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`original_client_alignment`；基线提交：`3d9c2cab`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行** + 指向 NEXT-SESSION 节号；完整证据写报告与 NEXT-SESSION。

## 唯一目标

把 `ServerListDlg.bin` / `NumberPad.bin` 固定源已经给出的**贴图与按钮文字色**落到 `ULXJLoginWidget` 的两层 UMG 上，替换 LXJ-725 遗留的「近似自绘」：

1. 服务器列表底板：`#BASICIMAGE (0,253,0)-(504,389)` → atlas `(253,0)-(504,389)` 251×389 单图；删除自绘 196×150 近似两段。
2. 列表头：`#HEADIMAGE (0,484,580,684,600)` 按 `(imgIdx x0 y0 x1 y1)` 语义 = atlas `(484,580)-(684,600)` 200×20（**更正 LXJ-725 误读的 580×116**）；行悬停/按下用 `#LISTOVERIMAGE (0,1016,257,1017,267)` = `(1016,257)-(1017,267)` 1×10 九宫/拉伸；`#LISTSCALE 200 2.5` 只登记语义未查明，先不猜。
3. 服务器列表「连接」「退出」：FButtonStyle 三态贴图分别 `(702,209)-(777,227)` / `(702,228)-(777,246)` / `(702,249)-(777,267)`；`#BTNTEXT` 三态色：连接 normal (255,255,220) / over (255,255,150) / press (255,255,0)，退出 normal (225,225,225) / over (255,255,150) / press (255,255,0)。官方机制：`FButtonStyle::SetNormalForeground/SetHoveredForeground/SetPressedForeground`（SlateTypes.h:546-547；SButton.cpp:242-261 按状态 `SetForegroundColor`），文字用 `UTextBlock::SetColorAndOpacity(FSlateColor::UseForeground())` 跟随按钮前景色（SlateColor.h:104-111、198-200 的 `UseForeground()`；STextBlock.cpp:192/307 取 InWidgetStyle 前景色）。
4. 二级密码：底板两段 `(505,0)-(701,110)` 196×110 @(0,0) + `(505,244)-(701,344)` 196×100 @(0,110)（可见总高 210）；关闭键无文字，三态图 `(899,133)-(920,152)` / `(899,113)-(920,132)` / `(920,113)-(941,132)`；数字键 1–9 与删除键三态 `(702,152)-(739,171)` / `(702,171)-(739,190)` / `(702,190)-(739,209)`；0 键与确认键三态 `(702,209)-(777,227)` / `(702,228)-(777,246)` / `(702,249)-(777,267)`；`#BTNTEXT` 三态色（normal / over / press）：数字 1–9 与删除 normal (255,255,255) / over (255,255,0) / press (255,255,0)；0 键 normal (255,255,255) / over (255,255,0) / press (255,255,0)；确认 normal (225,225,100) / over (255,255,0) / press (255,255,0)。三层颜色都通过 `FButtonStyle` 三态前景 + `UseForeground()` 写，不是单态色；不保留「X」文字。
5. `RunPanelCheck` 增补：两层底板/表头/按钮贴图资源必须为 `/Game/UI/CharMake/T_CharMakeAtlas` 且 UVRegion 等于固定源矩形（归一化 1/1024）；按钮三态贴图/前景色断言；关闭键文本为空。同步两份 `Assets/UI/login_ui/*_layout.json`（`plate_source` 改成实际固定源矩形、`unknown_tokens` 去掉已查明的、补 `button_style`/`states`）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 768 节
- `Docs/reports/LXJ-725-serverlist-numberpad-fixed-source.md`
- `Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt`、`Saved/AgentScratch/lxj725_NumberPad_cp949.txt`
- `Source/LingXuJie/LXJLoginWidget.cpp`、`Assets/UI/login_ui/server_list_layout.json`、`Assets/UI/login_ui/second_password_layout.json`

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（仅 ServerList / SecondPassword 的贴图、样式、文字色与 RunPanelCheck 断言；不新增类成员）
- `Source/LingXuJie/LXJLoginWidget.h`（仅在确需时；类布局变化要关编辑器走 UBT，不优先）
- `Assets/UI/login_ui/server_list_layout.json`、`Assets/UI/login_ui/second_password_layout.json`
- `Tools/original_import/p4_ui_alignment.py`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`（仅在账本/门禁需要跟随时）
- `Docs/tasks/LXJ-726-*.md`、`Docs/reports/LXJ-726-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Saved/AgentScratch/`、`Saved/scratch/`、`Saved/Screenshots/`（临时脚本与证据，不入库）

## 禁止

- 不联网、不运行原客户端/启动器、不碰原版安装目录；研究区只读。
- 不改其他面板、不改登录对话框/角色创建的既有贴图；不改美术/资产基线；不动 `Tools/audit_original_replica.py` 阈值/负例；不删测试。
- 不把未查明的 `#LISTSCALE`、`CREATE 2`、`^e`、按键运行时乱序写成已验证。
- 不擅自关闭编辑器；C++ 先 `Tools/live_compile.ps1`；`build_all.sh --skip-level` 只在需要磁盘模块时且编辑器不占 DLL。
- 不改 `T_CharMakeAtlas` 资产本身（1.tif 已导入且区域正确）。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`。
2. 改 `LXJLoginWidget.cpp` 的贴图/样式/文字色 + `RunPanelCheck`（按官方 `FButtonStyle` 前景色 + `FSlateColor::UseForeground()`）；一次只做服务器列表，编译读回后再做二级密码。
3. 同步两份布局 JSON。
4. `Tools/live_compile.ps1` → 真实 PIE（L_Login）→ `bash Tools/uepy.sh Tools/login_panel_check.py` → 截图两层；StopPIE 回 `L_ReplicaMap17` → `Tools/reset_view.py`。
5. 重生/校验 P4 账本；写报告、NEXT-SESSION 新节；`py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready
py Tools/original_import/p4_ui_alignment.py --check --self-test
# SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# Live coding succeeded
bash Tools/uepy.sh Tools/login_panel_check.py
# LOGIN_PANEL: PASS failures=0
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh
# RESULT: clean
py Tools/harvest_skill.py --check
# class register is up to date
```

截图：`Saved/Screenshots/lxj726_pie_serverlist.png`、`Saved/Screenshots/lxj726_pie_numberpad.png`（尺寸随视口）。

## 覆盖范围与盲区

- 覆盖：两层四类贴图区域、按钮三态贴图/前景色、关闭键无文字、布局 JSON 与自检断言、PIE 读回、门禁。
- 盲区：`#LISTSCALE 200 2.5` / `CREATE 2` / 行号列 `^e` / 数字键盘运行时乱序的真实语义；`BTNTEXT` 颜色数值按 CN2025 固定源写出，不与 2026 截图逐像素比对；Shipping 未重烤。

## 止损

同一问题两轮没有新证据就停下，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值、不删测试、不把推测写成已验证。

## 交接

- 完成后：正文写进 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 验收：p4_ui_alignment `PASS panels=5 elements=100 matched=97` + `SELF-TEST: PASS`；Live coding succeeded；PIE `LOGIN_PANEL: PASS failures=0`；preflight ready、log_scan `RESULT: 0`、audit_tooling `RESULT: clean`、harvest_skill up to date。
- 范围：服务器列表/二级密码的底板、表头、列表悬停、按钮三态、关闭图标全部换成固定源 atlas 区域，按钮文字用 `FButtonStyle` 三态前景 + `UseForeground()`。
- 偏差与风险：`#BTNTEXT` 三色按固定源（数字/删除 hover 黄、确认 normal 暖黄 225,225,100）；关闭键去文字改图标；`#LISTSCALE/CREATE 2/^e` 与运行时键序机制仍未查明；只验编辑器内 PIE，未重烤 Shipping、未重跑 RunTests。
- 完整证据：`Docs/NEXT-SESSION.md` 第 769 节 / `Docs/reports/LXJ-726-ui-atlas-fixed-source-textures.md`
