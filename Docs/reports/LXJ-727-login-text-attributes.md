# LXJ-727 登录对话框文字属性：FONTIDX 字号 / TEXTALIGN 对齐 / BTNTEXT 三态前景色

- 任务卡：`Docs/tasks/LXJ-727-login-text-attributes.md`
- 基线提交：`486c1027`（LXJ-726 handoff 指针；工作提交见文末 / `current.json`）
- 结论：登录对话框（CN2025 `IDDlg`）标题改 14px→10.5pt、其余文字与编辑框 11px→8.25pt、`账号`/`密码` 两个标签改右对齐；登录/取消按钮（MT_OKBTN/MT_ENDBTN）与 N3 顶部两个按钮（MT_BTN_SITE/MT_BTN_REGIST）的文字改用 `FButtonStyle` 三态前景 + `UseForeground()`；两份布局 JSON 记录 `font` 字段与三态色；`RunPanelCheck` 读回断言与 PIE 截图均 PASS。

## 1. 固定源与引擎换算

| 项 | 固定源 / 引擎依据 | 值 |
| --- | --- | --- |
| 对话框标题 `#FONTIDX 2` | `Assets/UI/char_login/IDDlg.decoded.txt`；研究区 `_Client_LUNA_interface_cWindowManager.cpp.txt` Init 的 FONT2 = `lfHeight -14`；`cScriptManager.cpp.txt` fontIdx 缺省 0（`cWindow.cpp` `m_wFontIdx = 0`） | 14px → 10.5pt |
| 标签 / 编辑框 / 按钮文字（无 `#FONTIDX`） | 同上，FONT0 = `lfHeight -11` | 11px → 8.25pt |
| N3 `保存账号` 文字 | `Assets/UI/login_ui/IDDlg_N3.decoded.txt` `#FONTIDX 0` | 11px → 8.25pt |
| N3 顶部两按钮 `MT_BTN_SITE` / `MT_BTN_REGIST` | `IDDlg_N3.decoded.txt`，无 `#FONTIDX` | 11px → 8.25pt |
| 标签对齐 `#TEXTALIGN 1` | 研究区 `cScriptManager.cpp.txt`：0 LEFT / 1 RIGHT / 2 CENTER | 右对齐；保存账号文字（N3）无覆盖 → 左对齐 |
| MT_OKBTN / MT_ENDBTN `#BTNTEXT` | `IDDlg.decoded.txt:47/60` `#BTNTEXT 25/224` | normal (225,225,225) / over (255,255,255) / press (255,255,255) |
| MT_BTN_SITE / MT_BTN_REGIST `#BTNTEXT` | `IDDlg_N3.decoded.txt` `#BTNTEXT 1198/1199` | normal (225,225,225) / over (255,255,255) / press (255,255,50) |
| Slate 字号单位 | `Engine/Source/Runtime/SlateCore/Public/Fonts/SlateFontInfo.h:15`（`RenderDPI = 96`）、`:175`（`float Size`，点）；`Private/Fonts/FontCacheFreeType.cpp:119-135` `ComputeFontPixelSize`：`((FixedFontSize * RenderDPI) + 36) / 72` | px = pt × 96 / 72 → pt = px × 72 / 96 |

**来源冲突记录**：2026 N3 参考脚本对 OK/ENDBTN 的 `#BTNTEXT` 覆盖为 255,255,150 / 255,255,0；本工程对话框几何按 CN2025 固定源（owner 2026-12-30 裁决，LXJ-724），所以 OK/ENDBTN 取 CN2025 的 225,225,225 / 255,255,255 / 255,255,255，仅顶部两个按钮取 N3 扩展值（与 LXJ-726 服务器列表/二级密码的取值规则一致）。

## 2. 实现（`Source/LingXuJie/LXJLoginWidget.cpp`）

- 新增 `float LoginWidgetFontPointsFromPx(int32 Px) { return static_cast<float>(Px) * 72.f / 96.f; }`（约 L85），注释引用上述 Slate 源码行。
- `LoginWidgetMakeText(..., float Size, ...)`、`LoginWidgetMakeButton(..., float FontSize, ...)` 字号参改 `float`；标题传 `LoginWidgetFontPointsFromPx(14)`，`账号`/`密码`/`保存账号`/四个按钮文字传 `LoginWidgetFontPointsFromPx(11)`。
- `LoginWidgetMakeEditBox` 的 `Style.TextStyle.Font.Size = LoginWidgetFontPointsFromPx(11)`（原为 11）。
- `IdLabel` / `PasswordLabel`：`SetJustification(ETextJustify::Right)`（原 Left）；标题保持 Left，保存账号文字 Left。
- 登录/取消按钮改用 `LoginWidgetApplyButtonTextStyle(LoginButton, Atlas, LoginWidgetButtonNormal, LoginWidgetButtonOver, LoginWidgetButtonPress, 225/255, 255/255, 255/255)`（Cancel 同；标签 `SetColorAndOpacity(FSlateColor::UseForeground())` 跟随按钮前景）。
- 顶部 `游戏官网`/`账号注册` 同样改用 `LoginWidgetApplyButtonTextStyle(..., LoginWidgetTopButtonNormal, LoginWidgetTopButtonNormal, LoginWidgetTopButtonPress, 225/255, 255/255, 50/255)`；删除废弃的 `LoginWidgetMakeTopButtonStyle`（无其他调用者）。
- 官方机制：字号走 `FSlateFontInfo::Size`（点）与 `UTextBlock::SetFont`；对齐走 `UTextLayoutWidget::SetJustification`；按钮三态前景色走 `FButtonStyle::SetNormalForeground/SetHoveredForeground/SetPressedForeground`（`SlateTypes.h`）——沿用 LXJ-726 已建立的官方路径，不新增自绘。

## 3. `RunPanelCheck` 新增断言（LXJLoginWidget.cpp:1158-1331）

- `CheckFontPoints`：`LoginTitle` 10.5、`LoginIdLabel` / `LoginPasswordLabel` / `LoginSaveAccountText` / `LoginButtonText` / `CancelButtonText` / `SiteButtonText` / `RegisterButtonText` 各 8.25（`GetFont().Size`，容差 0.01）。
- `CheckTextJustify`：标题 Left、两个标签 Right、保存账号 Left。`UTextBlock` 只暴露 `SetJustification`，`Justification` 是 `UTextLayoutWidget` 的 protected `UPROPERTY`（`TextWidgetTypes.h:136`），所以用 `FindFProperty<FProperty>(UTextLayoutWidget::StaticClass(), TEXT("Justification"))` 反射读回。
- 编辑框：`Id->GetWidgetStyle().TextStyle.Font.Size` 与 `Password->...Font.Size` 各 ≈ 8.25。
- `CheckButtonState` 增三态前景色断言（`Style.NormalForeground/HoveredForeground/PressedForeground.GetSpecifiedColor()`，容差 0.002）：`Button_Login` / `Button_Cancel` = 225/255/255；`Button_Site` / `Button_Register` = 225/255/50；同时保留 LXJ-726 的 atlas 矩形断言。
- 四个按钮的 `UTextBlock` 标签 `GetColorAndOpacity() == FSlateColor::UseForeground()`。
- **编译一轮失败与修正**：第一次 Live Coding 报 `LXJLoginWidget.cpp(1171,36): error C2039: "GetJustification": 不是 "UTextBlock" 的成员`（日志 11.29.37 `Live coding failed`）；改为上述 UPROPERTY 反射读回后 11.30.32 `Live coding succeeded`。

## 4. 布局 JSON 与 P4 账本

- `Assets/UI/char_login/char_login_layout.json`：`title` +`font:2 / font_px:14 / font_pt:10.5`；`labels[0..1]` +`font:0 / font_px:11 / font_pt:8.25 / align:1`；`editboxes[0..1]` +`font:0 / font_px:11 / font_pt:8.25`；`buttons[0..1]`（MT_OKBTN/MT_ENDBTN）+`font:0 / font_px:11 / font_pt:8.25 / text_color_three_state:[[225,225,225],[255,255,255],[255,255,255]]`。
- `Assets/UI/login_ui/login_ui_layout.json`：`title` +`font:2 / font_px:14 / font_pt:10.5`；`labels` / `editboxes` / `bottom_buttons` +`font:0 / font_px:11 / font_pt:8.25`；`bottom_buttons` 三态 `[[225,225,225],[255,255,255],[255,255,255]]`；`top_buttons` +`font:0 / font_px:11 / font_pt:8.25 / text_color_three_state:[[225,225,225],[255,255,255],[255,255,50]]`。
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`：只重钉 `login_dialog` / `server_list` / `second_password` 三处 sources 的 sha256 —— `char_login_layout.json` → `b3a37b4ef3ec126a7d6fdaeb3c2a854d41194af2b9be60bacdf2caf60d70fc71`，`login_ui_layout.json` → `2992db6b24edb5e1fb333016c678e7e407bdecab683f9795ff8d0ccc368de82e`，`LXJLoginWidget.cpp` → `7f63021457e9df1fc7cd091762550431469b91506336494846c29337e14f1932`。

## 5. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded` | 11.30.32 `LogLiveCoding: Display: Live coding succeeded`（编辑器 PID 5652 不变；前一轮 11.29.37 失败已修正） |
| PIE（`L_Login`）`bash Tools/uepy.sh Tools/login_panel_check.py` | `LOGIN_PANEL: PASS failures=0` | `LOGIN_PANEL: PASS failures=0`（日志 11.31.25 完整行；输出 `Saved/AgentScratch/lxj727_login_panel.txt`，含 `title 连接; labels 账号/密码 @y42/74; buttons login enabled, cancel disabled; top buttons 游戏官网/账号注册; 保存账号 checkbox unchecked (16x16 @24,86)`） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3` | `PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3`；`login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered` |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（19:34:10） |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready`（log / workflow / retro / handoff / kb 均 0） |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `py Tools/audit_data.py` | skill doc matches | `outputs 115/115`、`skill doc : matches FIXED_PAYLOAD_17`；`PROBLEM: 1 input file hashes differ`（`Docs/replica-manifest.json` expected `96bfea43…c6a4a` got `883c4cfb…bf1e08`）——**本块未改该文件、非本块引入**，与 LXJ-726 申报的既有研究区输入一致 |
| `py Tools/harvest_skill.py --check` | up to date | `class register is up to date` |

**PIE 截图**（SlateInspector `Screenshot` / `Snapshot` / `Click`）：
- 服务器列表态：`Saved/Screenshots/LXJ727_pie_server_list.png`（1442×932；标题「服务器列表」明显放大到 10.5pt）。
- 点 `连接`（ref b80）后的登录对话框态：`Saved/Screenshots/LXJ727_pie_login_dialog.png`（1442×932）；2× 裁剪 `Saved/AgentScratch/lxj727_login_panel_2x.png` 可见「连接」标题放大、「账号」「密码」右对齐紧贴输入框左侧、登录亮/取消灰、顶部两按钮 8.25pt 文字。
- 与 2026 原版参考 `Docs/reference/login_flow/02_login_dialog.png` 对照：对话框标题/标签字号层级、标签右对齐、按钮文字亮暗关系一致（字族不同，见盲区）。

**收尾动作**：`StopPIE`（`{"options":{}}`）→ `LXJ722 LOAD_REPLICA True` → `python Tools/reset_view.py`（`VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`，`Status.ps1` 报 `camera default view: yes`、`windows: none`）；`SetupLayout.ps1 -DryRun` 确认 editor `0,0 1494x864`、content `0,870 1494x516`、chat `1500,646 1040x740` 未变。

## 6. 覆盖范围与盲区

- 覆盖：UMG 实测读回（`RunPanelCheck` 改后断言全部通过）——8 个文字控件 + 2 个编辑框的 Slate 点数、4 个文字控件的对齐属性、登录/取消/顶部两按钮的 `FButtonStyle` 三态前景色与 atlas 矩形、4 个按钮标签 `UseForeground`；两份布局 JSON 字段；P4 账本 sha256 重钉；`p4_ui_alignment.py --check`；PIE 截图可见的字号与标签对齐变化。
- 盲区：
  1. `2002_EYA.ttf` 字族缺失（研究区与工程均无），只对齐像素高度，字形/字宽与原版不同；
  2. `#TEXTXY` 文字偏移与按钮内文字水平位置未落（脚本绘制语义未查明）；
  3. `#SHADOW` 缺省 FALSE 与当前全部文字带阴影的差异未处理；
  4. 只验编辑器内 PIE，未重烤 Shipping、未启动器读回；未重跑 `RunTests`（编辑器占用 DLL；需 owner 同意关编辑器）；
  5. `RunPanelCheck` 是新进程内的自动读回，悬停/按下的三态色只断言了 `FButtonStyle` 字段值，未用真实鼠标悬停/按下截图验证渲染像素。
  6. `audit_data.py` 的 1 个 input hash 差异为既有的 `Docs/replica-manifest.json`，未查明/未处理（非本块范围）。
