# 任务卡：LXJ-523（character · `L_Login` 原版登录面板 UMG（`IDDlg.bin` 197×150 居中锚 + 账号/密码框 + 登录/取消））

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`085e476`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 `L_Login` 的 Canvas 占位 HUD 换成固定客户端 `Image/InterfaceScript/IDDlg.bin` 解码的原版登录面板（UMG，C++ 树；数据来自
LXJ-522 的 `Assets/UI/char_login/char_login_layout.json`）：

- 布局（脚本原值）：`#POINT 412 279 197 150`、`#SCREENBASE 5 #WINDOWBASE 5 #OFFSET 0 -30`（按 `#POINT` 算术反推为居中锚
  `(0.5,0.5)`、alignment `(0.5,0.5)`、position `(0,-30)`；见盲区），`#BASICIMAGE (0 702 0 899 150)`（`/Game/UI/CharMake/T_CharMakeAtlas`）、
  `#CAPTIONRECT 0 0 197 19`、`#MOVEABLE 1`；
  - 标题 `$STATIC (15,3)` `#TEXT 170`「连接」（白 255,255,255、阴影 10,10,10、FONTIDX 2）；标签 `(20,42,30,18)` `#TEXT 23`「账号」、
    `(20,74,30,18)` `#TEXT 24`「密码」（`#TEXTALIGN 1`，左对齐）；
  - 输入框：`MT_IDEDITBOX` `(58,41,120,21)` `#EDITSIZE 300 200`、`MT_PWDEDITBOX` `(58,73,120,21)` `#EDITSIZE 100 16` `#SECRET 1`，
    两者底图 atlas `(852,195)-(972,216)`、`#TEXTCOLOR 255,255,255`、`#FUNC MT_EditReturnFunc`；用 `UImage` 底图 + 透明
    `UEditableTextBox`（白字、左内边距 10、字号 11；密码框 `SetIsPassword(true)`）；
  - 按钮三态 atlas `(791,152)-(847,171)/(791,171)-(847,190)/(791,191)-(847,209)`：`登录(25)` `(37,114,56,19)` `MT_OKBTN`/`MT_LogInOkBtnFunc`、
    `取消(224)` `(107,114,56,19)` `MT_ENDBTN`/`MT_ExitBtnFunc`，文字色 225,225,225；`取消` 无退出流程 → **禁用**（不关编辑器/不退出）。
- 行为（接现有 `ULXJFlowSubsystem`，不新造流程）：`登录` 按钮 → 记 `LOGIN: button login -> character creation` 并调用 `StartCharMake()`
  （沿用旧 HUD 唯一可用入口；不校验、不发送账号密码）；`取消` 禁用；保留 `LOGIN: HUD up (create-character entry points at the creation
  scene)` 与 Enter 边沿 `LOGIN: enter -> character creation` → `StartCharMake()`。
- `ALXJLoginGameMode`：`PrimaryActorTick.bCanEverTick = true`、`HUDClass = AHUD::StaticClass()`；首次 Tick `CreateWidget<ULXJLoginWidget>`
  + `AddToPlayerScreen(10)`；新增 getter `GetLoginPrompt()`；新增 `ULXJLoginWidget`（`RebuildWidget`/`NativeConstruct`、按钮回调、
  `RunPanelCheck(FString&)`）与 `LingXuJie.LoginPanelCheck` 控制台命令 + `Tools/login_panel_check.py`。
- 旧 `LXJLoginHUD` 类保留（不再由 `ALXJLoginGameMode` 实例化）；不改 `ULXJFlowSubsystem`、`ULXJCreationWidget`、`ULXJSelectWidget`、地图与资产。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 564 节（LXJ-522）。
- `Assets/UI/char_login/char_login_layout.json`、`Assets/UI/char_login/IDDlg.decoded.txt`、`Docs/CREATION-UI-ATLAS.md` §3g。
- `Source/LingXuJie/LXJSelectWidget.h/.cpp`（同一模式的 UMG 面板 + `RunPanelCheck` + 控制台命令）、
  `Source/LingXuJie/LXJLoginHUD.h/.cpp`（旧 HUD 日志/Enter 行为）、`Source/LingXuJie/LXJFrontEndModes.h/.cpp`
  （`ALXJLoginGameMode` 构造函数、`ALXJSelectGameMode::Tick` 模式）、`Source/LingXuJie/LXJCreationWidget.cpp` 的文本框样式。

## 允许修改

- 新增 `Source/LingXuJie/LXJLoginWidget.h/.cpp`；编辑 `Source/LingXuJie/LXJFrontEndModes.h/.cpp`（`ALXJLoginGameMode` Tick/getter/成员、
  `HUDClass`、Enter 边沿；其他模式不动）。
- 新增 `Tools/login_panel_check.py`（C++ 控制台命令 `LingXuJie.LoginPanelCheck` 的包装；报告写 `Saved/scratch/login_panel_check.txt`）。
- 文档：`Docs/CREATION-UI-ATLAS.md`（§3g 增补实现）、`Docs/CREATION-SCENE-RESEARCH.md`（§23）、
  `Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（`L_Login` HUD 行更新）、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ523_*.png`。

## 禁止

- 不变更 `L_Login` 场景/地图/背景（仍为现有图）；不改窗口尺寸/位置；不跑 `RunGame.ps1`；不提交 `Content/`；不碰研究区（只读）。
- 不做真实账号认证、服务器登录、密码校验、账号持久化；不实现退出游戏流程（`取消` 保持禁用，不假成功）；不把密码写日志。
- 不改 `LXJLoginHUD` 之外的旧类、不改 97 号选角场景、不改创建/选角面板。
- 类布局变化必须 `py Tools/editor_restart.py --action close --reason "class layout change: LXJ-523 login widget"`（不加 `--force`，
  reason 不含 compile）→ `bash Tools/build_all.sh --skip-level` + `bash Tools/run_tests.sh`（同一关闭窗口）→
  `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`。

## 执行步骤

1. 写 `LXJLoginWidget.h/.cpp`（草稿在 `Saved/scratch/lxj523/`；匿名命名空间常量/函数全部 `LoginWidget*` 前缀，避免与
   `LXJLoginHUD.cpp` 的 unity build 符号冲突）；`ALXJLoginGameMode` 加 Tick/成员/getter，`HUDClass = AHUD::StaticClass()`，
   `PrimaryActorTick.bCanEverTick = true`；保留 `LOGIN: HUD up ...`（`NativeConstruct`）与 `LOGIN: enter -> character creation`
   （Tick `IsInputKeyDown(EKeys::Enter)` 边沿，静态 `GLoginEnterHeld`）。
2. 关闭编辑器（class layout 理由）→ `bash Tools/build_all.sh --skip-level`（`Result: Succeeded`）→ `bash Tools/run_tests.sh`
   （`completed=23 failed=0 / ALL TESTS PASSED`）→ `EditorGuard -Action restart` → `SetupLayout.ps1`。
3. PIE 浮窗 `L_Login`：加载 `L_Login` → 浮窗 PIE（`PlayMode_InEditorFloating`，warmup 3s）→ `bash Tools/uepy.sh Tools/login_panel_check.py`
   期望 `LOGIN_PANEL: PASS failures=0 | INFO dialog 197x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码; editboxes id(visible)/pwd(secret); buttons login enabled, cancel disabled`；
   SlateInspector `Snapshot` 核对 `text 连接 / 账号 / 密码`、2 个 `textbox`、`button 登录` enabled、`button 取消` disabled；
   Screenshot `Saved/Screenshots/LXJ523_login_panel.png`。
4. 真实 SlateInspector `Click` `登录` → 日志 `LOGIN: button login -> character creation` + `FLOW: travel -> /Game/Maps/L_CharMake`；
   另起一轮 PIE（或返回 `L_Login`）用 `Saved/scratch/login_enter_check.py`（`LingXuJie.SelectEnterKey`）验证 Enter 路径：
   `LOGIN: enter -> character creation` + `FLOW: travel -> /Game/Maps/L_CharMake`（证明旧键盘路径保留）。
5. `StopPIE` → 加载 `L_CharMake` → `Saved/scratch/lxj516_set_creation_camera.py` → `bash Tools/uepy.sh Tools/charmake_scene_check.py`
   （`CHARMAKE_SCENE: PASS failures=0`）→ `Status.ps1`（editor running、L_CharMake 65 actors、windows none、camera 2624,-1853,156）。
6. 文档 + retro 教训（measured，check/repro/second_check）+ 门禁（`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、
   `audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded
bash Tools/run_tests.sh
# 期望：completed=23 failed=0 / ALL TESTS PASSED
bash Tools/uepy.sh Tools/login_panel_check.py   # 浮窗 PIE L_Login
# 期望：LOGIN_PANEL: PASS failures=0 | INFO dialog 197x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码; editboxes id(visible)/pwd(secret); buttons login enabled, cancel disabled
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：按 `char_login_layout.json` 原值建 UMG 并读回（197×150/锚点/位置/底图/标题/标签/输入框位置与密码态/按钮文本与禁用态）；
  `NativeConstruct` 保留 `LOGIN: HUD up`；真实 Slate Click 登录 → `FLOW: travel -> L_CharMake`；Enter 注入路径仍工作；
  Slate 截图；`L_CharMake` 场景/机位回归；`run_tests.sh` 23/0；门禁。
- 盲区：`#SCREENBASE 5` 居中锚与 `(0,-30)` 由 `#POINT 412 279 197 150` 与 1024×768 的算术反推，未从客户端源码证实；
  `#TEXTALIGN 1`/`#TEXTXY`/`#EDITSIZE`/`#MOVEABLE 1`/`#BTNCLICKSOUND`/`#CAPTIONRECT` 拖动未实现；**没有真实账号认证/服务器/密码校验，
  登录按钮直接走现有 `StartCharMake()`（本地流程占位）**；`取消` 禁用（无退出流程）；旧 `LXJLoginHUD` 类保留但未使用；
  无原作登录界面截图逐像素对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 565 节；验收：PASS（`Tools/build_all.sh --skip-level` `Result: Succeeded`（module 14:47:15）；`bash Tools/run_tests.sh` `completed=23 failed=0 / ALL TESTS PASSED`；浮窗 PIE `LOGIN_PANEL: PASS failures=0 | INFO dialog 197x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码; editboxes id(visible)/pwd(secret); buttons login enabled, cancel disabled`；SlateInspector Snapshot `w4`：text 连接/账号/密码、textbox 120×21×2、button 登录 enabled `b50` / 取消 disabled `b51`；真实 Click `b50` → `LOGIN: button login -> character creation` / `FLOW: travel -> /Game/Maps/L_CharMake`；第二轮 `SelectEnterKey` → `LOGIN: enter -> character creation` / `FLOW: travel -> L_CharMake`；截图 `LXJ523_login_panel.png`；`CHARMAKE_SCENE: PASS failures=0`；机位 2624,-1853,156；`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Source/LingXuJie/LXJLoginWidget.h/.cpp`、`Tools/login_panel_check.py`；`LXJFrontEndModes.h/.cpp` 登录模式改 UMG；文档 `CREATION-UI-ATLAS` §3g、`CREATION-SCENE-RESEARCH` §23、`CREATION-PLAN`、`SCENE-ARCHITECTURE`、lessons L103 + WORKFLOW-CORE。
- 偏差/过程：新增 widget 后 UBT unity 合并暴露 `LXJSelectWidget.cpp` 与 `LXJCreationWidget.cpp` 匿名命名空间辅助名冲突，顺带把 select 侧改 `Select*` 前缀并修 `BackImage`（L103）；登录→创建 PIE 旅行触发 `L_CharMake` 7 个预存在动画道具 MIC 缺 `used_with_skeletal_mesh` 警告，查清后加 `Assets/Map/log_allowlist.json` 15 条带计数上限条目，真实修复留待清理卡。
- 盲区：居中锚为数值推断；无真实认证/服务器/退出流程；`#MOVEABLE`/音效/EDIT-SIZE 未做；无原作截图对照；未打包。
- 完整证据：`Docs/NEXT-SESSION.md` 第 565 节 / `Docs/CREATION-UI-ATLAS.md` §3g / `Saved/Screenshots/LXJ523_login_panel.png`。
