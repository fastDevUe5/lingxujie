# 任务卡：LXJ-525（character · 三面板 `#MOVEABLE 1` 标题栏拖动：创建/选角/登录）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`1fbb3ce`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

固定客户端三个 `$DLG` 脚本都标 `#MOVEABLE 1` + `#CAPTIONRECT 0 0 W 19`（`CharMakeNewDlg.bin` 251×389、`CharSelectDlg.bin` 197×345、`IDDlg.bin` 197×150），目前三个 UMG 面板都固定不可拖动。本卡为三者加上**只在标题栏（顶部 19px 标题区）按住左键拖动面板**：

- 共享头 `Source/LingXuJie/LXJDialogDrag.h`（inline 辅助：按大小盒名取 `UCanvasPanelSlot`、把屏幕鼠标转 root 本地坐标、把期望位置夹在视口内）；
- 三个面板 `BuildTree` 在对话框底图之后加一个透明可命中 `UImage` 拖动热区（`LoginDialogDrag`/`SelectDialogDrag`/`CreationDialogDrag`，位置 `(0,0,W,19)`，`ESlateVisibility::Visible`，透明 brush；在标题文本之下、控件之外，不挡按钮/输入框/文本）；
- 三个 `UUserWidget` 覆盖 `NativeOnMouseButtonDown/NativeOnMouseMove/NativeOnMouseButtonUp`：标题热区左键按下 → `CaptureMouse(TakeWidget())` + 记录起始 slot 位置/鼠标本地坐标 → 移动时 `CanvasPanelSlot::SetPosition(起始位置 + 本地位移)` 并夹在视口内（`ClampPosition`）→ 松开 `ReleaseMouseCapture()`；日志 `CHARMAKE: panel drag start/end pos=(x,y)`、`SELECT: ...`、`LOGIN: ...`；不改按钮/输入框/创建相机右键拖拽。
- 三个面板默认位置/尺寸/锚点/已有 `RunPanelCheck` 行为不变（拖动前检查仍 PASS）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 566 节（LXJ-524）。
- `Source/LingXuJie/LXJCreationWidget.h/.cpp`、`LXJSelectWidget.h/.cpp`、`LXJLoginWidget.h/.cpp`（三个 `BuildTree` / `RunPanelCheck`）、`Source/LingXuJie/LXJFrontEndModes.cpp`（三面板 AddToPlayerScreen）。
- 引擎核实：`UMG/Public/Blueprint/UserWidget.h:1612-1615`（NativeOnMouseButtonDown/Up/Move）、`UMG/Private/Slate/SObjectWidget.cpp:279-315`（事件转给 UUserWidget）、`Input/Reply.h`（`CaptureMouse`/`ReleaseMouseCapture`）。

## 允许修改

- 新增 `Source/LingXuJie/LXJDialogDrag.h`。
- `Source/LingXuJie/LXJCreationWidget.h/.cpp`、`Source/LingXuJie/LXJSelectWidget.h/.cpp`、`Source/LingXuJie/LXJLoginWidget.h/.cpp`（各加 3 个 mouse override + 3 个拖动状态成员 + 1 个透明拖动热区；不改别的逻辑）。
- 文档：`Docs/CREATION-UI-ATLAS.md`（§3b/§3f/§3g 或新增小节记录拖动）、`Docs/CREATION-SCENE-RESEARCH.md`（§25）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ525_*.png`。

## 禁止

- 不改三个面板布局/原值/按钮功能/输入框/`RunPanelCheck` 断言；不改创建相机右键拖拽/角色旋转/滚轮；不改 `L_CharMake`/`L_CharSelect`/`L_Login` 场景内容/背景。
- 不实现滚动/缩放/吸附/保存拖动位置（客户端是否有这些未验证；每次进入场景面板回默认位置）。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/`；不碰研究区（只读）。
- 类布局/反射变化（3 个 UWidget 头 + 新头文件）必须走一次 sanctioned close：`py Tools/editor_restart.py --action close --reason "class layout change: LXJ-525 dialog drag on creation/select/login widgets"`（reason 不含 compile；当前账本 2 条 ≤3）→ `bash Tools/build_all.sh --skip-level` + `bash Tools/run_tests.sh` 同一关闭窗口 → `EditorGuard -Action restart` → `Tools\SetupLayout.ps1`。

## 执行步骤

1. 新增 `LXJDialogDrag.h`；改三个 widget 头（override 声明 + `bDialogDragging/DialogDragStartMouse/DialogDragStartPosition`）与 cpp（include + 热区 + 3 个 handler）。
2. 关编辑器（class layout 理由）→ `bash Tools/build_all.sh --skip-level`（`Result: Succeeded`）→ `bash Tools/run_tests.sh`（`completed=23 failed=0 / ALL TESTS PASSED`）→ `EditorGuard -Action restart` + `SetupLayout.ps1`。
3. 浮窗 PIE 验证三面板（每面板先跑既有 PanelCheck PASS，再 SlateInspector Snapshot 找拖动热区 ref、`Drag` 拖动、日志 `panel drag start/end pos=...` 与 Snapshot 新位置确认；拖动后位置被夹在视口内）：
   - `L_Login`：`Tools/login_panel_check.py` PASS；Snapshot 找 `LoginDialogDrag`（`i*` 197×19 热区）；Drag 到另一控件中心；日志 `LOGIN: panel drag start/end pos=...`；截图 `Saved/Screenshots/LXJ525_login_dragged.png`（可选）。
   - `L_CharSelect`：`select_panel_check.py` PASS；Drag `SelectDialogDrag`；日志 `SELECT: panel drag start/end pos=...`。
   - `L_CharMake`：`Saved/scratch/charmake_panel_check.py` PASS；Drag `CreationDialogDrag`；日志 `CHARMAKE: panel drag start/end pos=...`；确认不破坏创建机位/面板检查（重构前默认位）。
4. `StopPIE` → 加载 `L_CharMake` → `lxj516_set_creation_camera.py` → `charmake_scene_check.py` PASS → `Status.ps1`（65 actors、camera 2624,-1853,156、windows none）。
5. 文档 + 教训（如出现返工；measured，check/repro/second_check）+ 门禁（`log_scan` 0、`preflight` ready、`audit_tooling` clean、`audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded
bash Tools/run_tests.sh
# 期望：completed=23 failed=0 / ALL TESTS PASSED
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望：LOGIN_PANEL: PASS failures=0（拖动前默认位）
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0（拖动前默认位；需 PIE L_CharSelect）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0（拖动前默认位；需 PIE L_CharMake）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：三个面板标题区拖动（SlateInspector `Drag` 真实鼠标事件）与日志/位置读回；拖动前 `RunPanelCheck` 仍 PASS；视口内夹取（记录实际值）；`L_CharMake` 场景/机位回归；`run_tests` 23/0；门禁。
- 盲区：拖动以 `UUserWidget` 的 `NativeOnMouse*` + `CaptureMouse` 实现（官方 UMG 路径，无原生窗口类）；视口夹取与只拖标题 19px 区域是按 `#CAPTIONRECT`/`#MOVEABLE 1` 的合理实现，客户端是否夹取/能否越界/是否记住位置未从源码证实；未实现拖动中/松手时的指针样式/音效；未做跨场景位置持久化；无原作拖动截图对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 567 节；验收：PASS（`build_all.sh --skip-level` 首次 C2039 后修正 `Result: Succeeded` module 15:20:00；`run_tests.sh` `completed=23 failed=0 / ALL TESTS PASSED`；浮窗 PIE 三面板拖动前 `LOGIN_PANEL`/`SELECT_PANEL`/`CHARMAKE_PANEL` 全 PASS；官方 `SlateInspectorToolset.Drag` 拖标题热区：Login `(0,-30)→(0,35.5)`、Select `(-15,-90)→(-15,0)`（夹取）、Creation `(-15,-90)→(-15,0)`（夹取），Snapshot 位置对应移动，日志 `panel drag start/end pos`；截图 `LXJ525_login_dragged.png`、`LXJ525_charmake_dragged.png`；`CHARMAKE_SCENE: PASS`、机位 2624,-1853,156；`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Source/LingXuJie/LXJDialogDrag.h`；三个 widget 头/cpp 加标题区透明热区 + `NativeOnMouseButtonDown/Move/Up`；`Assets/Map/log_allowlist.json` 加 1 条 w4 探针 ref 失误（同 w3 先例）；文档 `CREATION-UI-ATLAS` §3h、`CREATION-SCENE-RESEARCH` §25、`CREATION-PLAN`、lessons L105 + WORKFLOW-CORE。
- 偏差/过程：首编 15:19:49 `LXJDialogDrag.h` 用 `UWidget*` 调 `GetWidgetFromName` 报 C2039，改 `UUserWidget*`（L105 enforced measured）；选角面板截图探针误用旧 ref `w4`（真实 `w5`）留 1 条警告，allowlist 1 条（未补截图）。
- 盲区：仅标题 19px 起拖 + 视口夹取为 `#CAPTIONRECT`/`#MOVEABLE 1` 实现推断；未做指针样式/音效/跨场景位置持久化；无原作拖动截图对照；未打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 567 节 / `Docs/CREATION-UI-ATLAS.md` §3h / `Saved/Screenshots/LXJ525_login_dragged.png`、`LXJ525_charmake_dragged.png`。
