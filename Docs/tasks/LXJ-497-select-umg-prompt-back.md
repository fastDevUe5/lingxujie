# 任务卡：LXJ-497（front-end 流程：L_CharSelect UMG 提示 + Esc 返回登录）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`87d3727`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

给 `L_CharSelect` 一个**可见的最小 UMG 提示**（占位选角界面）：显示已创建角色的名字、`Enter 进入世界`、`Esc 返回登录`；按 `Esc` 走 `ULXJFlowSubsystem::BeginLogin()` 回 `L_Login`。验证完整循环：从 `L_CharMake` 创建 → `L_CharSelect`（新提示）→ `Enter` 进世界；以及 `L_CharSelect` → `Esc` → `L_Login` → `Enter` → 再次进入 `L_CharMake`。**只做这个占位提示/返回路径**：不做原作选角角色列表/模型预览、不做登录 UI 重做、不改世界外观、`ApplyCreationDef`、`WorldMap` 或创建界面。

## 官方机制三问

1. **官方机制**：界面用 UMG 的 `UUserWidget`（项目硬规则：界面禁止再用 `AHUD`+Canvas 手绘）。新 `ULXJSelectWidget` 由 `ALXJSelectGameMode` 用 `CreateWidget<ULXJSelectWidget>` 创建并 `AddToPlayerScreen`，在 `NativeConstruct` 里通过 `ULXJFlowSubsystem::Get(GetOwningPlayer())` 读取 committed def 的名字。Esc/Enter 仍由 select GameMode 的 `Tick` 用现有 `APlayerController::IsInputKeyDown` 边沿轮询（和现有 select Enter、login HUD Enter 同一路径），**不新增游戏输入架构**；原项目该处仍是 Enhanced Input 改造前的已知债务，不在本卡扩大。
2. **官方名字**：`UUserWidget` / `CreateWidget` / `AddToPlayerScreen` / `NativeConstruct` / `UCanvasPanel` / `USizeBox` / `UBorder` / `UTextBlock`；`ALXJSelectGameMode::Tick`；`ULXJFlowSubsystem::BeginLogin` / `HasCharacterDef` / `GetCharacterDef().Name`；调试输入命令 `LingXuJie.SelectEscapeKey`（新增，和已有 `LingXuJie.SelectEnterKey` 同样走 `APlayerController::InputKey` + `PlayerInput::ProcessInputStack` + 0.5 s release，不直接调 `BeginLogin`）。
3. **与官方差**：现有 select 场景是裸图，GameMode 的注释写明“a real slot list replaces it later”；本卡只加占位提示和返回键，**不是**原作选角界面，也不显示角色模型/槽列表。登录 HUD 仍是原 Canvas 占位（不在本卡改）；创建界面仍是已完成的 UMG 面板。若登录 HUD 在返回后不接受注入 Enter，说明这是流程缺口，停下记录，不偷偷重做登录 UI。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 537 节（LXJ-496 结果）。
- `Source/LingXuJie/LXJFrontEndModes.h/.cpp` 的 `ALXJSelectGameMode::Tick`（约 689–735 行）、`Source/LingXuJie/LXJLoginHUD.cpp` 的 Enter 轮询（约 43–54 行）。
- `Source/LingXuJie/LXJCreationWidget.h/.cpp` 的 UMG 树构建（`RebuildWidget`、`MakeText`、暗底+金边 `UBorder`）和 `LingXuJie.SelectEnterKey` 调试命令（约 1306–1355 行）。
- `Source/LingXuJie/LXJFlowSubsystem.h/.cpp` 的 `HasCharacterDef/GetCharacterDef/BeginLogin/EnterWorld`，以及 `LXJCreationWidget.cpp` 的 `TryCommit` 里 flow 的用法。
- `Docs/CREATION-UI-ORIGINAL.md` 第 9 节（选角/登录是占位、原作 UI 未复刻），确认本卡不声称原作选角 UI。

## 允许修改

- 新增 `Source/LingXuJie/LXJSelectWidget.h`、`Source/LingXuJie/LXJSelectWidget.cpp`：最小 UMG 提示（角色名、Enter/Esc 文案；无按钮/无输入焦点）。
- `Source/LingXuJie/LXJFrontEndModes.h`：`ALXJSelectGameMode` 加 `TObjectPtr<ULXJSelectWidget>` 持有提示（需要 UBT）；`.cpp`：Tick 里首次创建并 `AddToPlayerScreen`，增加 Esc 边沿返回登录。
- `Source/LingXuJie/LXJCreationWidget.cpp`：只添加调试命令 `LingXuJie.SelectEscapeKey`（复制现有 SelectEnterKey 的注入方式，EKeys::Escape；不改现有命令/面板逻辑）。
- 本卡、`Docs/CREATION-PLAN.md`（记录选角提示/返回登录的占位边界，以及本轮前置研究：UI 图集页/字体未找到、男性 hair2/face1 spike 的发现）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/WORKFLOW-CORE.md`/`lessons.json`（如新增教训）。
- `Saved/scratch/`：PIE 脚本、截图 `LXJ497_*.png`、本卡测试脚本。

## 禁止

- 不加选角角色列表、角色模型预览、重名服务/持久化/服务器规则；不改 `L_CharMake` 面板、预览、场景、创建库/生产资产；不改 `WorldMap()`/`ALXJCharacter::ApplyCreationDef`/世界外观；不修 LXJ-496 的女性骨架或男性 hair/face 问题（只记录）。
- 不用 Canvas HUD 画新提示；不改登录 HUD 的布局/逻辑（除非测试证明登录 Enter 不能返回，则停下报告）；不改窗口布局/相机；不做 >12 资产导入（本卡无资产导入）。
- 新增 UCLASS/UPROPERTY → 只做一次最终 UBT（先看 1 小时重启预算）；其他 cpp 改动先 Live Coding。不要关闭编辑器去重建关卡；不跑 RunGame。
- 不把占位提示写成“原作选角 UI”；不把 `Enter` 作为唯一进入方式（Esc 返回必须真实可用）；如果 Esc 返回后登录 Enter 不能再次进入建角，记录阻断并停止，不伪造完整循环。

## 执行步骤

1. 写 `LXJSelectWidget`：`UCLASS`，`RebuildWidget` 构建 `UCanvasPanel` 根（全屏、`SelfHitTestInvisible`）→ 屏幕中央 `USizeBox`（约 560×178）→ 1px 金边 `UBorder` + 暗底 `UBorder` → 内层 `UCanvasPanel`，放标题（“角色选择”）、`NameText`（“角色：<name>”）、`HintText`（“按 Enter 进入世界　按 Esc 返回登录”）；用创建面板的暗底/金边配色（`PanelBack/PanelEdge/PanelGold/PanelInk`）。`NativeConstruct` 调 `RefreshFromFlow`：有 def 显示名字和两个键；无 def 显示“未找到已创建角色”和“按 Esc 返回登录”。文本全部 `SelfHitTestInvisible`。不建任何按钮/焦点。
2. 改 `ALXJSelectGameMode`：`LXJFrontEndModes.h` 前置声明 `ULXJSelectWidget` 加 `UPROPERTY(Transient) TObjectPtr<ULXJSelectWidget> SelectPrompt;`；`.cpp` Tick 在 PC 存在后首次 `CreateWidget<ULXJSelectWidget>(PC, ULXJSelectWidget::StaticClass())` → `AddToPlayerScreen(10)`；保留现有 Enter 逻辑；增加 `Escape` 的边沿检测（新静态 `GSelectEscapeHeld`），按下时 `ULXJFlowSubsystem::Get(World)->BeginLogin()`，日志 `SELECT: escape -> login`；无 flow 日志 `SELECT: escape ignored (no flow subsystem)`；不直接调用 EnterWorld。
3. 在 `LXJCreationWidget.cpp` 加调试命令 `LingXuJie.SelectEscapeKey`：沿用 `SelectEnterKey` 的 `FSlateApplication::SetAllUserFocusToGameViewport` + `PC->InputKey(EKeys::Escape, IE_Pressed)` + `ProcessInputStack` + 0.5 s release；日志 `FLOW: select Escape key-down injected (0.5 s)`。
4. 先 Live Coding 编译 cpp 改动（新 UCLASS/UPROPERTY 需最终 UBT，先看预算），然后在编辑器里做最终 UBT：`py Tools/editor_restart.py --status` 确认预算；按流程关闭 GUI → `bash Tools/build_all.sh --skip-level` → `bash Tools/run_tests.sh` → 重启编辑器 → `SetupLayout.ps1` → `Status.ps1`（相机默认）。之后回到 `L_CharMake`/`L_ReplicaMap17` 状态。
   - 若预算不允许：不强行关编辑器；记录并在下一轮补 UBT，不把 Live Coding 的内存状态当落盘。
5. PIE 验证：
   - (a) 从 `L_CharMake` 用真实流程创建（可用既有 Slate 流程脚本，或既有 `LingXuJie` 测试流程）→ 到 `L_CharSelect`；截图 `Saved/Screenshots/LXJ497_select_prompt.png`，确认提示显示 committed 名字和 Enter/Esc；日志有 `FLOW: character committed` / `FLOW: travel -> /Game/Maps/L_CharSelect`。
   - (b) 在 select 用 `bash Tools/uepy.sh Saved/scratch/select_escape_check.py` 触发 `LingXuJie.SelectEscapeKey`；确认 `SELECT: escape -> login` 与 `FLOW: travel -> /Game/Maps/L_Login`；截图 `LXJ497_login_return.png`。
   - (c) 在 login 用 `bash Tools/uepy.sh Saved/scratch/login_enter_check.py` 触发已有的 `LingXuJie.SelectEnterKey`；确认 `LOGIN: enter -> character creation`，回到 `L_CharMake`；截图 `LXJ497_charmake_again.png`。
   - (d) 从 select 用已有 `LingXuJie.SelectEnterKey` 确认 Enter 进世界仍成功（`SELECT: enter -> world`、`FLOW: enter world with committed character`、世界 `CHAR: applied`），证明新提示没有挡住 Enter。
   - (e) 直接 PIE `L_CharSelect`（无 def）：提示显示未找到角色；按 Enter 仍被 `SELECT: enter ignored (no committed character)` 挡住；Esc 回登录。若时间不允许可单列未验证项，但不要声称验证过。
6. 收尾：停 PIE；恢复 `L_ReplicaMap17` 默认机位（`reset_view.py` 后 MCP `SetCameraTransform`；Status `default view: yes`）；`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill --check`/`retro check`；写结果卡/提交/handoff。记录本轮 UI 资源调研（`ui/2D/1–8` 无 9–12、无 ttf，`$CHARMAKEDLG` 页归属仍未定位）与前置男性 hair2/face1 spike 发现（非默认男性发型/脸型在玩家 leader 上缺失）为后续卡点，不在本卡修。

## 验收命令与期望

```bash
py Tools/editor_restart.py --status
bash Tools/build_all.sh --skip-level
bash Tools/run_tests.sh
# 期望 UBT Result: Succeeded；测试通过
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# cpp-only 改动先 Live Coding；最终 UBT 落盘（new UCLASS/UPROPERTY）
# PIE 流程后：
bash Tools/uepy.sh Saved/scratch/select_escape_check.py
# 日志期望 [LingXuJie] SELECT: escape -> login + FLOW: travel -> /Game/Maps/L_Login
bash Tools/uepy.sh Saved/scratch/login_enter_check.py
# 日志期望 [LingXuJie] LOGIN: enter -> character creation + FLOW: travel -> /Game/Maps/L_CharMake
bash Tools/uepy.sh Saved/scratch/select_enter_check.py
# 日志期望 [LingXuJie] SELECT: enter -> world + FLOW: enter world with committed character
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`L_CharSelect` UMG 提示的可见性/文本（有/无 def）、Enter 进入世界不回归、Esc 返回登录日志与地图切换、登录 Enter 重新进入建角、最终 UBT/测试/日志/默认机位。
- 盲区：不是原作选角界面（无角色列表、无模型预览、无鼠标按钮、无按钮点击）；登录 HUD 仍是 Canvas 占位；无重名/持久化/服务器；无世界外观、女性玩家骨架/动画，男性非默认 hair/face 仍不可用（本轮只记录）；无中途保存/多次角色槽；键位是现有轮询路径，不是 Enhanced Input；若只跑到日志而未实际看到提示，不得写视觉验证通过。

## 止损

如果最终 UBT 失败（新 UCLASS/UPROPERTY 或 include 错误），按项目流程只做代码修复后重新 UBT（注意预算），不绕过/不删新类来掩盖。Esc 返回后若登录 Enter 不触发（登录 HUD 不轮询注入的 Enter 或地图未切换），记录日志/截图并停止，不修改登录 UI、不伪造循环。新提示如果遮住/拦截 Enter/Esc 或挡视野，先修复提示的 HitTest/布局，再继续。不要为了本卡去修世界外观/女性骨架/男性 hair face。

## 交接

- 完成后：将结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json --allow-dirty`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/retro.py check`。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `ef2129f`、handoff 指针 `fce9663`；验收：最终 UBT `Result: Succeeded`（module 22:22:51）、`run_tests` 23/0；PIE（flow API 提交 name=选角校验 sex=0 hair=2 face=1 height=0.35 build=0.70）`SELECT_PROMPT: has_def=1 name=选角校验`；Esc → `SELECT: escape -> login` / `FLOW: travel -> L_Login`；登录 `SelectEnterKey` → `LOGIN: enter -> character creation` → `L_CharMake`；再 commit 后 `SelectEnterKey` → `SELECT: enter -> world` / `CHAR: applied ... mesh scale (0.991,0.925,0.991)`；无 def 直开：`SELECT_PROMPT: has_def=0`，Enter 被拒、Esc 回登录；`log_scan RESULT: 0`、`preflight ready`。
- 偏差与风险：进入选角由生产 flow API 提交有效 def（`unreal.LXJFlowSubsystem.get(world).commit_character`），**未重跑真实 Slate 创建按钮**（LXJ-494 已验真实 Slate 创建→选角）；提示是占位 UMG（裸图选角、无原作角色列表/模型预览/鼠标按钮；登录仍 Canvas 占位）；UI 图集/字体仍未找到；附加研究男性 hair2/face1 follower 不显示（只观察、未修）；世界外观仍未实现；完整证据：`Docs/NEXT-SESSION.md` 第 538 节 / `Saved/scratch/`。
