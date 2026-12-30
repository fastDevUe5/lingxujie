# LXJ-732 登录 UI 三态（普通／悬停／按下）真实状态读回

- 任务卡：`Docs/tasks/LXJ-732-login-button-live-state.md`
- 基线提交：`69f2e152`（LXJ-731 工作提交）；开卡提交 `84a67f93`；工作提交见 `Docs/workflow/current.json`
- 结论：`LingXuJie.LoginPanelCheck` 新增 live-state 段，用 `FSlateApplication` 公共输入事件 API 真实驱动当前可见面板的每个可用 `UButton`，读回 `SButton::IsHovered()/IsPressed()/GetBorderImage()` 按 普通→悬停→按下→（移开抬起）普通 切换，且不触发 `OnClicked` 副作用；三种面板状态各跑一次全部 `LOGIN_PANEL: PASS failures=0`。

## 1. 引擎依据（为什么这样读）

| 项 | 源码位置 | 事实 |
| --- | --- | --- |
| 公共输入事件 API | `Engine/Source/Runtime/Slate/Public/Framework/Application/SlateApplication.h` L1292 `ProcessMouseMoveEvent`、L1302 `ProcessMouseButtonDownEvent`、L1310 `ProcessMouseButtonUpEvent` | 官方 `SlateInspectorToolset::Hover/SimulateClick` 走的就是这条路径（`SlateInspectorToolset.cpp` L86-163、L308-330），不是模拟 OS 输入 |
| SButton 画哪张图 | `Runtime/Slate/Public/Widgets/Input/SButton.h` L32 继承 `SBorder`；`SBorder::GetBorderImage()` 返回当前 `BorderImageAttribute` 值 | `SButton::UpdateBorderImage`（`SButton.cpp` L227-238）按 `IsPressed`/`IsHovered` 切 `Style->Pressed/Hovered/Normal/Disabled` 图像——直接比较 `GetBorderImage() == &Style.Normal/Hovered/Pressed` 就是读回“现在实际画哪张” |
| 为什么要比较图像指针而不是 `GetForegroundColor()` | `SWidget.cpp` L1151-1155 `SWidget::GetForegroundColor()` 固定返回 `FSlateColor::UseForeground()`；`SButton.cpp` L241-262 `UpdateForegroundColor` 在 `UseStyle` 时按状态选 `Style->Pressed/Hovered/NormalForeground` 写进 `BorderForegroundColorAttribute` | `GetForegroundColor()` 读不到实时状态色；文字色断言由既有 `CheckButtonState`（三态 `FButtonStyle` 前景色）+“标签 `GetColorAndOpacity()` 未指定（`IsColorSpecified()==false`，即用按钮前景色）”覆盖，本卡读回实际绘制的状态图像 |
| 按下捕获与点击条件 | `SButton.cpp` L351-389 `OnMouseButtonDown`（`ClickMethod` 为 `DownAndUp` 时 `Reply CaptureMouse`）；L403-464 `OnMouseButtonUp`（`Release()` 后仅当 `IsHovered()` 成立才 `ExecuteOnClick()`） | 按下后把指针移开再抬起 → 不触发 `OnClicked`；本卡用这一点断言无副作用，不污染二级密码/面板状态 |
| 初始悬停的可能 | `SButton::IsHovered()`（`SWidget.h` L1039）由 Slate 指针路径维护；面板切换后若指针正停在新按钮上，按钮可能已是 Hovered | 因此先 `SetCursorPos(Away)+ProcessMouseMoveEvent` 把指针移出，再断言普通态 |

## 2. 实现

- `Source/LingXuJie/LXJLoginWidget.cpp`：文件顶部 include 区新增 `Framework/Application/SlateApplication.h`、`Input/Events.h`、`Widgets/Input/SButton.h`、`Widgets/SWindow.h`；仅改 `RunPanelCheck` 函数体（L1816-1960），不新增/删除任何 UCLASS/UPROPERTY/UFUNCTION 成员，不改布局 JSON/图集/视觉参数。
- live-state 段（在 `if (Failures == 0)` 汇总前）：
  - 按当前可见面板收集可用按钮（`GetIsEnabled()`）：`server-list`：`Button_ServerConnect`、`Button_ServerExit`（`Button_Site`/`Button_Register` 在 `LoginDialogCanvas` 内，该画布在服务器列表状态是折叠的，未布局，不能做 live 断言）；`connect-dialog`：`Button_Site`、`Button_Register`、`Button_Login`（`Button_Cancel` 禁用，不列入）；`second-password`：`SecondPasswordKey0..9`、`SecondPasswordKeyDelete`、`SecondPasswordKeyConfirm`、`SecondPasswordKeyClose`。
  - 每个按钮：`Button->GetCachedWidget()` → `StaticCastSharedPtr<SButton>`，`GetTickSpaceGeometry()` 取 `LocalSize` 与中心 `GetAbsolutePositionAtCoordinates(0.5,0.5)`，`SlateApp.FindWidgetWindow(SlateButton)` 找宿主窗口；`Away = Window->GetPositionInScreen() + (6,6)`。
  - 断言链（失败走 `FAIL live-state <按钮>: ...` 并计入 `Failures`，`BeforeMove` 诊断只进失败信息）：移出指针→`!IsHovered() && !IsPressed() && GetBorderImage()==&Style.Normal`；移入中心→`IsHovered() && GetBorderImage()==&Style.Hovered`；`ProcessMouseButtonDownEvent(Window->GetNativeWindow(), FPointerEvent(..., {LeftMouseButton}, LeftMouseButton, ...))`→`IsPressed() && GetBorderImage()==&Style.Pressed`；移出后 `ProcessMouseButtonUpEvent(FPointerEvent(..., NoButtons, LeftMouseButton, ...))`→`!IsPressed() && !IsHovered() && GetBorderImage()==&Style.Normal`。
  - 全部按钮跑完后 `SetCursorPos(SavedCursorPos)+ProcessMouseMoveEvent` 还原指针；断言 `SecondPasswordCode()` 位数未变、三块面板（`ServerListSize`/`Box`/`SecondSize`）可见性状态未变；`if (Failures == 0)` 时报告追加 `INFO live-state buttons=%d state=%s`。

## 3. 调试记录（如实记录）

- 第一次 PIE 运行：`FAIL live-state Site/Register: not arranged or no window (0.0x0.0)`——它们在 `LoginDialogCanvas` 内，服务器列表状态下该画布折叠，属预期；把 server-list 列表收窄为实际可见可用的 2 个按钮，并在代码里写明原因。
- 第二次 PIE 运行 `second-password`：`FAIL live-state SecondPasswordKey0: normal state not shown before hover`（`BeforeMove` 显示 `hovered=1`）。**hypothesis**：上一步 SlateInspector `Click` 登录按钮后指针停在原处，面板切到二级密码后指针正落在 `SecondPasswordKey0` 上，Slate 路径已把它标为 Hovered。处理：在断言普通态之前先把指针移到窗口角落（`SetCursorPos+ProcessMouseMoveEvent`），再断言 `Normal`；保留 `BeforeMoveState` 进失败信息。之后 StopPIE→重新 StartPIE 全新复跑，三态全部 PASS，未再出现该失败。未把该现象归为产品缺陷；根因未单独证明，标 hypothesis。
- 调试期间产生的两条日志噪声（短工具集名 `SlateInspectorToolset` 重复 1 次；Live Coding 后旧 ref `'b208'` 失效 1 次）已按“查清了的”写入 `Assets/Map/log_allowlist.json`（带数量上限：1→2 与新增 count 1）。

## 4. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded`（PID 不变） | `[2026.12.30-12.36.25:481][32]LogLiveCoding: Display: Live coding succeeded`；编辑器 PID 5652 全程不变 |
| PIE（`L_Login`）`bash Tools/uepy.sh Tools/login_panel_check.py` 三态各一次 | `LOGIN_PANEL: PASS failures=0` | `Saved/AgentScratch/lxj732_report_server-list.txt`：`PASS failures=0` + `INFO live-state buttons=2 state=server-list`；`lxj732_report_connect-dialog.txt`：`PASS failures=0` + `INFO live-state buttons=3 state=connect-dialog`；`lxj732_report_second-password.txt`：`PASS failures=0` + `INFO live-state buttons=13 state=second-password`（驱动 `Saved/AgentScratch/lxj732_sequence.py`） |
| 官方 SlateInspector `Hover`+`Screenshot` 目视 | 悬停态与普通态可见差异 | `Saved/AgentScratch/lxj732_normal_server.png`（74×18，指针在“退出”上时的“连接”普通态）与 `lxj732_hover_server2.png`（74×18，`Hover` 连接后的悬停态）；并排 4× `lxj732_normal_vs_hover_4x.png`：普通态深蓝底浅白字、悬停态更亮钢蓝底偏黄字，像素差异 1181/1332 像素（平均通道差 26.54） |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)` |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `py Tools/harvest_skill.py --check` | up to date | `class register is up to date` |
| `py Tools/audit_data.py` | 末行 `skill doc : matches FIXED_PAYLOAD_17` | `skill doc : matches FIXED_PAYLOAD_17`；既有 `PROBLEM : 1 input file hashes differ from the ledger`（研究区输入 hash 漂移 BLK-001，非本卡引入） |

文件变更：`Source/LingXuJie/LXJLoginWidget.cpp`；`Assets/OriginalClient/manifests/p4-ui-alignment.json` 中 `LXJLoginWidget.cpp` 的 3 处 sha256 由 `8ff5b028…` 重钉为 `1df9c8574dc77c30d6929fbb22507e54bca32525b5d900a66f3282f4b1deb603`；`Assets/Map/log_allowlist.json`（短工具集名 count 1→2；新增 `SlateInspectorToolset: Could not resolve ref 'b208'` count 1）。

收尾状态：`StopPIE` → `Saved/AgentScratch/lxj731_load_default.py`（`LXJ731 LOAD_DEFAULT True` 回 `/Game/Maps/L_ReplicaMap17`）→ `Tools/reset_view.py`（`VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`）→ `Tools/Status.ps1`：编辑器 5652 运行、MCP 8000 listening、guard healthy、关卡 `L_ReplicaMap17` 287 actors、相机默认 `default view: yes`、`windows: none`。

## 5. 覆盖范围与盲区

- 覆盖：三种面板状态（server-list 2 个 / connect-dialog 3 个 / second-password 13 个按钮）的 `SButton` 真实状态机（hover/press 的 `IsHovered/IsPressed/GetBorderImage` 读回）+ 释放移开不触发点击副作用 + 官方 `SlateInspector Hover` 截图目视（连接按钮普通 vs 悬停）。
- 盲区：只用 `FSlateApplication::ProcessMouse*Event` 合成事件，不等于 OS 级真实鼠标输入；`GetForegroundColor()` 返回 `UseForeground()` 读不到实时色，文字三态色仍由既有 `CheckButtonState` 的 `FButtonStyle` 前景色 + 标签 `UseForeground` 断言覆盖，没有像素级测文字颜色随状态变化（截图目视可见悬停字色偏黄）；禁用按钮（`Button_Cancel`）不做 hover/press 切换断言；二级密码键序与 `#TEXTXY` 语义不在本卡；截图只覆盖 server-list 的“连接”按钮，未逐按钮截图。
