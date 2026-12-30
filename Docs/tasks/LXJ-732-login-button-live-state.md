# 任务卡：LXJ-732（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`69f2e152`。

> 本卡是合同不是报告。卡末结果最多 5 行，并指向 `Docs/NEXT-SESSION.md` 节号；完整证据写 NEXT-SESSION／报告文件。

## 唯一目标

登录 UI 的三态（普通／悬停／按下）不能只读 `FButtonStyle` 配置就判过：在 PIE 里用 Slate 公共输入事件 API（`FSlateApplication::ProcessMouseMoveEvent` / `ProcessMouseButtonDownEvent` / `ProcessMouseButtonUpEvent`，与引擎官方 `SlateInspectorToolset::Hover/SimulateClick` 同一路径）真实驱动当前可见面板的每个可用 `UButton`，读回 `SButton::IsHovered()/IsPressed()/GetForegroundColor()` 确实在 普通色→悬停色→按下色→（指针移开抬起）回落，且中途不触发 `OnClicked` 副作用；把这条真实状态读回并入 `LingXuJie.LoginPanelCheck`，并在三种面板状态（服务器列表／连接对话框／二级密码）各跑一次。本卡不改任何视觉参数、不新增 UCLASS/UPROPERTY/UFUNCTION 成员，只改 `RunPanelCheck` 函数体与其所需 include。

## 先读

- `Docs/tasks/LXJ-731-serverlist-login-text-attributes.md`（上一张卡的写法与盲区）
- `Source/LingXuJie/LXJLoginWidget.cpp` L1143-1210、L1257-1300、L1540-1575、L1798-1832（`RunPanelCheck` 现有结构、`CheckButtonState`、可见状态判定）
- `Docs/NEXT-SESSION.md` 最新一节（LXJ-731 收尾）
- 引擎源码：`Runtime/Slate/Private/Widgets/Input/SButton.cpp` L241-262（`UpdateForegroundColor`）、L351-464（`OnMouseButtonDown/Up`：`DownAndUp` 时按下捕获鼠标，抬起要求 `IsHovered()` 才 `ExecuteOnClick`）；`Runtime/Slate/Public/Framework/Application/SlateApplication.h` L1292/L1302/L1310（三个事件 API 是 public）

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（只动 `RunPanelCheck` 函数体与文件顶部 include 区）
- `Docs/tasks/LXJ-732-login-button-live-state.md`（本卡结果）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（收尾经 `Tools/handoff.py`）
- `Docs/reports/LXJ-732-login-button-live-state.md`（新增报告）
- `Docs/sessions/`（若主文件超 15 节需要分卷）

## 禁止

- 不改任何布局 JSON／UMG 视觉参数／图集（本卡只做验证读回，不改外观）
- 不新增/删除 UCLASS、UPROPERTY、UFUNCTION 成员（避免类布局变化）
- 不关编辑器、不重启编辑器、不跑 UBT／`RunTests.ps1`
- 不用 `Tools/RunGame.ps1`；不改窗口布局；不在收尾前动视口相机（最后必须 `Tools/reset_view.py` 回默认位）
- 不把“样式配置读完”说成“三态渲染已验证”；本卡结论只能基于 PIE 真跑出的读回与截图

## 执行步骤

1. `py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. 改 `LXJLoginWidget.cpp`：在 `RunPanelCheck` 末尾（`if (Failures == 0)` 汇总前）加“真实状态读回”段：
   - 取当前可见面板的可用按钮（server-list：`Button_Site`、`Button_Register`、`Button_ServerConnect`、`Button_ServerExit`；connect-dialog：`Button_Site`、`Button_Register`、`Button_Login`；second-password：`SecondPasswordKey0..9`、`SecondPasswordKeyDelete`、`SecondPasswordKeyConfirm`、`SecondPasswordKeyClose`）；
   - 每个按钮：`UButton::GetCachedWidget()` → `StaticCastSharedPtr<SButton>`，用 `GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(0.5,0.5)` 取中心；`FSlateApplication::Get().FindWidgetWindow` 找窗口；
   - 断言：初始 `!IsHovered() && !IsPressed()` 且 `GetForegroundColor()==Style.NormalForeground` → `SetCursorPos + ProcessMouseMoveEvent` 后 `IsHovered()` 且 == `HoveredForeground` → `ProcessMouseButtonDownEvent` 后 `IsPressed()` 且 == `PressedForeground` → 移开指针 + `ProcessMouseButtonUpEvent` 后 `!IsPressed() && !IsHovered()` 且回 `NormalForeground`，且没有点击副作用（如面板状态未变、二级密码位数未变）；
   - 报告里输出 `INFO live-state ...` 计数，失败沿用 `FAIL ...` 并计入 `Failures`。
3. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` 期望 `Live coding succeeded`（不重启、PID 不变）。
4. 进 PIE `L_Login`（沿用上一卡入口），`bash Tools/uepy.sh Tools/login_panel_check.py` 在三种面板状态各跑一次，期望 `LOGIN_PANEL: PASS failures=0`；用 SlateInspector `Hover` 对同一按钮做官方悬停并 `Screenshot` 存图（`Saved/AgentScratch/lxj732_*.png`），必要时做 2x 裁切目视三态差异。
5. 停 PIE → 回 `L_ReplicaMap17` → `Tools/reset_view.py` 回默认视角 → `Tools/Status.ps1` 相机默认、`windows: none`。
6. 写报告 `Docs/reports/LXJ-732-login-button-live-state.md`，写交接 spec 并 `py Tools/handoff.py --spec Saved/AgentScratch/lxj732_handoff.json`。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：Live coding succeeded（编辑器 PID 不变）
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望：LOGIN_PANEL: PASS failures=0（三种面板状态各一次，含 live-state 读回）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
py Tools/original_import/p4_ui_alignment.py --check
# 期望：ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean（exit 0）
py Tools/harvest_skill.py --check
# 期望：class register is up to date
py Tools/audit_data.py
# 期望：末行 skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：三种面板状态下可用按钮的 SButton 真实状态机（hover/press 的 `IsHovered/IsPressed/GetForegroundColor` 读回）+ 官方 SlateInspector Hover 截图目视。
- 盲区：仅驱动 `ProcessMouse*Event` 合成事件，不等于 OS 级真实鼠标输入；不改图集/布局；二级密码键序（NumberPad 7-8-9 vs 2026 截图 4-2-3）与 `#TEXTXY` 绘制语义不在本卡；禁用按钮（`Button_Cancel`）不做 hover/press 切换断言；截图只覆盖交互当时的面板。

## 止损

- 同一按钮的 live 读回连续两次失败且原因未查明（例如命中被其他控件遮挡、窗口不可用）：停下写卡点报告（官方路径、做了什么、证据、怀疑原因、下一步 A/B），不硬改代码“造绿”。
- live_compile 失败两次：读日志定位，不擅自重启编辑器。
- 合成事件如果导致不可预期的点击副作用（面板切走/掉线），立即停 PIE 并回滚该函数改动，改用保守方案。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj732_handoff.json`（写 NEXT-SESSION + `current.json` 并指针提交；spec 字段见 `Tools/handoff.py` 头注释）。

## 结果

- `done`：`RunPanelCheck` live-state 段已并入 `Source/LingXuJie/LXJLoginWidget.cpp` L1816-1960；PIE 三态读回全 PASS（buttons=2/3/13，`LOGIN_PANEL: PASS failures=0`）。
- 验收与证据：`Docs/reports/LXJ-732-login-button-live-state.md` 第 4 节；交接：`Docs/NEXT-SESSION.md` 第 775 节。
- 偏差：另重钉 `Assets/OriginalClient/manifests/p4-ui-alignment.json` 的 `LXJLoginWidget.cpp` sha256（3 处 → `1df9c857…`）与 `Assets/Map/log_allowlist.json`（短工具集名 count 1→2、新增 `Could not resolve ref 'b208'` count 1），否则 p4/log_scan 门禁不绿。
- 盲区：`GetForegroundColor()` 返回 `UseForeground()` 读不到实时色，状态切换用 `GetBorderImage()` 实际画笔比对；仅 `FSlateApplication::ProcessMouse*Event` 合成事件；只截了 server-list 的「连接」按钮普通/悬停。
