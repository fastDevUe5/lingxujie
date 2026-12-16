# 任务卡：LXJ-488（character · CREATE-002 可操作的 UMG 原作面板）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`b7d34b6`（LXJ-487 done 指针）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。
> 这是 owner 2026-12-16“先完成角色创建界面”的第一块（`Docs/CREATION-PLAN.md` 的 CREATE-002）。

## 唯一目标

`L_CharMake` PIE 的创建面板按原作 `$CHARMAKEDLG`（251×389、锚右下右 15 / 底 90）布局与文案成为可操作的 UMG：名字 `UEditableTextBox`（去首尾空白、空白不可创建）、性别/头发/脸/武器四行 `‹ ›` `UButton`、身高/体格两条 0..1 `USlider`、创建/取消 `UButton`；鼠标操作与 Enhanced Input 驱动同一份状态，选项变化立即驱动预览（发型/脸型可见性）。只改面板与其必要输入接线；不改场景地图、不导入女性/武器/UI 图集资产。

## 官方机制三问

1. **官方机制**：UMG 控件 `UEditableTextBox` / `USlider` / `UButton`（`UMG/Public/Components/*.h`），动态委托用 `AddDynamic`；鼠标与 UI 共用输入用 `APlayerController::SetInputMode(FInputModeGameAndUI)` + `bShowMouseCursor`
   （`Engine/Classes/GameFramework/PlayerController.h:1649`、`:526`）。
2. **官方名字**：`UEditableTextBox::OnTextChanged/OnTextCommitted`、`USlider::OnValueChanged`、`UButton::OnClicked`、`UButton::InitIsFocusable(false)`、`FInputModeGameAndUI::SetLockMouseToViewportBehavior/SetHideCursorDuringCapture`。
3. **与官方差**：现在面板只有文本标签，键盘 Enhanced Input 改状态，名字写死“少侠”，没有鼠标输入模式、没有选中行提示、没有滑块/按钮。按官方改成真实 UMG 控件与同一状态，不写 Canvas/逐帧轮询。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 528 节（最新）与 453/454 节。
- `Docs/CREATION-PLAN.md`、`Docs/CREATION-UI-ORIGINAL.md`（面板坐标/行序/文案与交互）。
- `Source/LingXuJie/LXJCreationWidget.{h,cpp}`、`LXJCharMakeController.{h,cpp}`、`LXJFrontEndModes.{h,cpp}`、`LXJCharacterDef.h`、`LXJCharMakeTable.h`、`LXJFlowSubsystem.{h,cpp}`。
- `Docs/UE5-Knowledge/deepseek-agent-handbook.md`（UMG/Enhanced Input 官方路径与反模式）。

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.h/.cpp`（面板控件树、回调、状态接口）。
- `Source/LingXuJie/LXJCharMakeController.h/.cpp`、`LXJFrontEndModes.h/.cpp`（仅面板接线与输入模式；不改其他玩法）。
- `Source/LingXuJie/Private/Tests/LXJCreationStateTests.cpp`（补面板状态测试）。
- `Docs/CREATION-PLAN.md`（只更新 CREATE-002 状态与实测事实）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- `Saved/scratch/` 验证脚本、`Saved/Screenshots/` 截图。

## 禁止

- 不改地图/关卡/相机默认/灯光（不重建 `L_CharMake`/`L_Character`，不建 103 场景）；不导入任何资产（女性、6 武器、UI 图集都不动）；不改 DataTable 选项内容。
- 不退回 Canvas HUD / `AHUD` 绘制 / 逐帧 `IsInputKeyDown` 轮询；不写平行输入系统。
- 不擅自关/重启编辑器；只有新增 UPROPERTY/UFUNCTION（类布局变化）才关：`py Tools/editor_restart.py --action close --reason "class layout change: ..."` → 编辑器关闭后 `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart -ApplyLayout` + `SetupLayout.ps1`。不跑 `Tools/RunGame.ps1`；不批量 GUI 保存。
- 不靠改阈值/删测试/白名单掩盖错误；不扩大任务（武器动作、身高体型缩放应用到预览、女性、创建闭环留给后续卡）。

## 执行步骤

1. 冻结现状：当前 PIE 创建面板截图、`bash Tools/run_tests.sh` 基线（编辑器关闭时跑）、现有日志。
2. 重写 `ULXJCreationWidget::BuildTree` 为绝对坐标 Canvas 布局（251×389、锚右下右 15 / 底 90；坐标取自 `CREATION-UI-ORIGINAL.md` 第 2 节）：标题、名字输入 + 标签 + 重名检查（禁用占位，不冒充服务）、四行值文本与 `‹ ›` 按钮、身高/体格 `USlider` + 百分比、创建/取消按钮；选中行高亮；根与容器 `SelfHitTestInvisible`，按钮 `InitIsFocusable(false)`。
3. 同一状态：`StepRow/StepChoice/SetSelection/ResetSelection` 与按钮/滑块/文本框回调共用 `Sex/Hair/Face/Weapon/Height/Build/Name`；任何变化刷新文本并调用 GameMode `ApplyAppearance`；`TryCommit()` 校验 `HasValidName()`（空则日志 `create blocked` + `SetError`，不提交），合法才调 `ULXJFlowSubsystem::CommitCharacter`；控制器 Confirm 走同一个 `TryCommit()`。
4. `ALXJCharMakeController::BeginPlay` 设 `FInputModeGameAndUI` + `SetShowMouseCursor(true)`（不锁鼠标、不隐藏光标）；确认 Enhanced Input 的 Move/Confirm/Cancel/Rotate/Zoom 仍生效。
5. 验证：编辑器关闭时 build + tests；重启后 `L_CharMake` PIE：真实鼠标点名字框输入、点 `‹ ›` 换发型/脸/武器、拖两条滑块、空白点创建被拦、取消回默认；留截图与日志。
6. 收尾：门禁全跑；卡改 `done`；工作提交；`py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready

bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded

bash Tools/run_tests.sh
# 期望：ALL TESTS PASSED（含新增 LingXuJie.Creation.Panel 测试）

bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 前置：编辑器停在 L_CharMake 且 PIE 运行中
# 期望：CHARMAKE_PANEL: PASS ...（控件齐全、绑定有效、空名不可提交）

bash Tools/log_scan.sh
# 期望：RESULT: 0

bash Tools/audit_tooling.sh
# 期望：RESULT: clean

py Tools/audit_data.py
# 期望末行：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：面板控件树/布局（相对原作坐标）、名字输入与空白校验、四行按钮与两条滑块的鼠标与 Enhanced Input 共用状态、创建/取消路径、预览发型/脸型即时联动、输入模式与真实鼠标点击证据。
- 盲区（未验证不得声称）：重名检查服务未实现（按钮禁用占位）；取消只回默认、不返回登录场景（CREATE-005）；身高/体格只改面板状态、尚未缩放预览（CREATE-004）；武器行只改数据、未接 6 种持械站姿/武器网格（CREATE-004）；女性网格未导入；UI 图集底图/毛笔字体未接入（本块只用代码样式）；文案 id 未与消息表对账；未做 1024×768 原作截图逐像素对照；未做 Shipping cook。

## 止损

同一问题两轮没有新证据就停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。编辑器类布局重启只走 `Tools/editor_restart.py`，Live Coding 失败不是代码错误时停下问 owner。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 `a2640bb`（指针 `5f9e6ab`）。
- 验收：PIE `CHARMAKE_PANEL: PASS failures=0`（控件树/动态绑定/空名拦截/按钮/滑块/键盘 Enhanced Input `INPUT: move axis (1.0, 0.0)`）；`bash Tools/run_tests.sh` → `completed=23 failed=0 / ALL TESTS PASSED`。
- 实测创建闭环：真实 Slate 点击 `创建` → `INPUT: confirm name=少侠 sex=0 hair=1 face=1 weapon=1 height=0.18 build=0.18` → `FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)`；原始日志为 UTF-8 正确中文（MCP 输出中文显示为乱码是工具回传编码问题）。
- 偏差与风险：重名检查按钮禁用占位（服务未实现）；取消只回默认（返回登录属 CREATE-005）；身高/体格/武器仅改状态、未应用到预览（CREATE-004）；UI 图集/毛笔字体未接入，仍是代码样式；键盘走 `InputKey` + 显式 `ProcessInputStack` 验证（owner 的诛仙窗口占操作系统前台，PIE 未聚焦），真实鼠标用 Slate 事件验证。
- 完整证据：`Docs/NEXT-SESSION.md` 第 529 节；截图 `Saved/Screenshots/LXJ488_panel_color.png`（浮窗整屏，含 UMG）、`LXJ488_panel_viewport.png`（编辑器视口取景）；脚本 `Saved/scratch/charmake_panel_check.py`。
