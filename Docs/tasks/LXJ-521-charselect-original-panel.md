# 任务卡：LXJ-521（character · L_CharSelect 原版选角面板 UMG（`CharSelectDlg.bin` 布局/文本 + 现有 flow 动作））

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`939282c`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner「继续」→ `current.json` 候选第 2 项（选角/登录 UI 原生化）的第一块：把 `L_CharSelect` 的占位提示（居中 560×178 暗底
文字）换成固定客户端 `Image/InterfaceScript/CharSelectDlg.bin` 解码出的原版 `$DLG` 选角面板（UMG，C++ 树）：

- 布局（脚本原值）：`#POINT 827 0 197 345`、`#SCREENBASE 3 #WINDOWBASE 3 #OFFSET -15 90`（右下锚）、
  `#BASICIMAGE (0 505 0 701 345)`（`/Game/UI/CharMake/T_CharMakeAtlas`，已存在）、`#CAPTIONRECT 0 0 197 19`、`#MOVEABLE 1`；
  - 标题 `$STATIC (15,3)` `#TEXT 171`（`选择角色`）；标签 `(67,107) 61×11` `#TEXT 27`（`选择角色`）；静态图
    `(14,103) 46×19` atlas `(928,88)-(974,107)` 与 `(136,103) 46×19` atlas `(943,128)-(989,147)`；
  - 按钮三态 atlas `(702,267)-(848,286)/(702,286)-(848,305)/(702,305)-(848,324)`：`创建角色(26)` (24,37,146,19)、
    `删除角色(28)` (24,62,146,19)、`连接(29)` (24,270,146,19) 文字色 `225,225,0`、`注销(30)` (24,295,146,19)；
  - 5 个角色槽按钮 `$PUSHUPBTN`（同三态图，x24 y130/155/180/205/230 146×19，`CS_BtnFuncFirst..FifthChar`）。
- 行为接到现有 `ULXJFlowSubsystem`（不新造流程）：`创建角色` → `StartCharMake()`；`连接` → 有 def 时 `EnterWorld()`、无 def
  记 `SELECT: connect ignored (no committed character)`；`注销` → `BeginLogin()`；`删除角色` 无持久化/服务端 → **禁用**（不假成功）；
  槽 0 显示已提交 `FLXJCharacterDef.Name`（无 def 为空字符串），槽 1–4 禁用；Enter/Esc 键盘路径与 `SELECT_PROMPT: has_def=.. name=..`
  日志保留。新增 `LingXuJie.SelectPanelCheck`（PIE 读回控件/锚点/文本/禁用态/槽名）与 `Tools/select_panel_check.py` 包装。
- 新增 `Tools/prepare_char_select_ui.py`（解码 `CharSelectDlg.bin` + `image_msg.bin` ids 171/27/26/28/29/30，写
  `Assets/UI/char_select/CharSelectDlg.decoded.txt`、`char_select_layout.json`；`--check` 可复算）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 562 节（LXJ-520）。
- `Docs/CREATION-PLAN.md`（CREATE-005）、`Docs/CREATION-SCENE-RESEARCH.md` §1（三界面地图）/§?（选角）、`Docs/CREATION-UI-ATLAS.md`。
- `Source/LingXuJie/LXJSelectWidget.h/.cpp`、`Source/LingXuJie/LXJFrontEndModes.h/.cpp`（`ALXJSelectGameMode::Tick`）、
  `Source/LingXuJie/LXJFlowSubsystem.h`、`Source/LingXuJie/LXJCreationWidget.cpp`（atlas 按钮/文本/Place 辅助、`CharMakePanelCheck` 模式）。
- `Tools/prepare_ui_text.py` / `Tools/prepare_helper_ui.py`（研究区 `mhfile_codec.decode_record` 只读用法）、`Saved/scratch/select_*.py`。

## 允许修改

- 新增 `Tools/prepare_char_select_ui.py`、`Tools/select_panel_check.py`、`Assets/UI/char_select/CharSelectDlg.decoded.txt`、
  `Assets/UI/char_select/char_select_layout.json`（文本入库）。
- `Source/LingXuJie/LXJSelectWidget.h/.cpp`（重写为原版面板 + 回调 + 读回方法/控制台命令；类布局变化走 UBT）、
  `Source/LingXuJie/LXJFrontEndModes.h/.cpp`（仅必要处：`ALXJSelectGameMode` 的 widget getter/日志；Enter/Esc 逻辑不动）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ521_*.png`、文档（`Docs/CREATION-UI-ATLAS.md`、`Docs/CREATION-SCENE-RESEARCH.md`、
  `Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、
  `Docs/WORKFLOW-CORE.md`）。

## 禁止

- 不建 97 号选角场景（`L_CharSelect` 背景仍为空图 + 日光，另案）；不改 `L_CharMake` / `ULXJCreationWidget` / 世界玩家 / 角色网格 / 武器。
- 不实现真实登录认证、角色删除、多角色持久化/服务端（无依据不假成功）；`删除角色` 禁用、槽 1–4 禁用；`连接` 无 def 不得进世界。
- 不改窗口尺寸/位置；不跑 `RunGame.ps1`；不提交 `Content/`；不碰研究区（只读）；>12 资产导入无（不导入新贴图，复用 `T_CharMakeAtlas`）。
- 类布局变化必须 `editor_restart.py --action close --reason "class layout change: ..."`（reason 不含 compile）→ `bash Tools/build_all.sh --skip-level` →
  `EditorGuard -Action restart` + `SetupLayout.ps1`，并跑 `run_tests.sh`。

## 执行步骤

1. `Tools/prepare_char_select_ui.py`：校验 `CharSelectDlg.bin`（sha `a54ce8af…`、decoded sha `980c0db1…`、version 20153514 type 42 cp949）与
   `image_msg.bin` ids {171,27,26,28,29,30}，写解码 txt + 布局 JSON；`py Tools/prepare_char_select_ui.py --check` 期望 PASS。
2. 重写 `LXJSelectWidget`：按脚本原值建 UMG（`SelectDialog` 197×345 右下锚 (-15,-90)；`SelectDialogBack` 图集矩形；`SelectTitle`/`SelectHeaderLabel`
   文字；`SelectHeaderLeft/Right` 图；`Button_Create/Delete/Connect/Logout`（三态 atlas 按钮 + 居中文字/颜色/偏移）；
   `Button_Slot0..4`（pushup 同三态图，槽 0 显示 def.Name，1–4 禁用）；`Button_Delete` 禁用）。回调：
   `OnCreateClicked` / `OnConnectClicked` / `OnLogoutClicked` / `OnSlot0Clicked`（记 `SELECT: ...` 日志 + Flow 调用）；
   `RefreshFromFlow` 更新槽 0 + 保留 `SELECT_PROMPT: has_def=.. name=..`；保留 `RebuildWidget`/`NativeConstruct`。
   加 `ULXJSelectWidget::RunPanelCheck(FString& OutReport)` 与 `LingXuJie.SelectPanelCheck` 控制台命令（读回：对话框尺寸/锚点、
   back 图、标题/标签文本、连接文字颜色、删除禁用、5 槽存在/槽 0 文本==def.Name、无 def 时槽 0 为空），
   `ALXJSelectGameMode` 加公开 getter（或成员内调用）。
3. 关闭编辑器（class layout 理由）→ `bash Tools/build_all.sh --skip-level`（`Result: Succeeded`）→ `EditorGuard -Action restart` → `SetupLayout.ps1`。
4. PIE 验证：
   - 直接 PIE `L_CharSelect`（无 def）：`bash Tools/uepy.sh Tools/select_panel_check.py` PASS（`has_def=0` 槽 0 空）；
     `select_enter_check.py` → `SELECT: enter ignored (no committed character)`；`select_escape_check.py` → `SELECT: escape -> login`、
     `FLOW: travel -> L_Login`；SlateInspector Screenshot `Saved/Screenshots/LXJ521_select_nodef.png`。
   - 带 def：加载 `L_CharMake` 浮窗 PIE → `Saved/scratch/select_commit_def.py`（生产 flow API commit `选角校验`）→ `FLOW: travel -> L_CharSelect`、
     `SELECT_PROMPT: has_def=1 name=选角校验` → `select_panel_check.py` PASS（槽 0 文本 `选角校验`）；SlateInspector Snapshot 核对标题/按钮/槽名，
     Screenshot `Saved/Screenshots/LXJ521_select_panel.png`；真实 SlateInspector Click `注销` → `SELECT: logout -> login`、`FLOW: travel -> L_Login`
     （或 `连接` → `SELECT: connect -> world`、`FLOW: enter world with committed character`）；另一按钮用第二条 PIE 轮次验证。
   - `StopPIE` → 加载 `L_CharMake` → 创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `charmake_scene_check.py` PASS → `Status.ps1`（65 actors / windows none）。
5. `bash Tools/run_tests.sh`（类布局变化）期望 `completed=23 failed=0 / ALL TESTS PASSED`。
6. 文档 + retro 教训（measured，check/repro/second_check）+ 门禁（`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、
   `audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_char_select_ui.py --check
# 期望：CHAR_SELECT_UI_PREPARE: PASS (CharSelectDlg 197x345, 5 slots, 4 buttons, texts 171/27/26/28/29/30)
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded（module 时间在源改动之后）
bash Tools/run_tests.sh
# 期望：completed=23 failed=0 / ALL TESTS PASSED
bash Tools/uepy.sh Tools/select_panel_check.py   # 浮窗 PIE L_CharSelect（有/无 def）
# 期望：SELECT_PANEL: PASS ...（dialog 197x345 anchor (-15,-90) title/header/buttons/slots 断言）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`CharSelectDlg.bin`/`image_msg.bin` 源哈希与解码文本复算；面板布局/图集矩形/文本 id/按钮功能名逐项对照脚本；
  UMG 控件读回（尺寸/锚点/文本/禁用态/槽名）；交互（Enter/Esc 仍工作；Create/Connect/Logout 至少真实点击或回调验证；
  无 def 时 Connect/Enter 被拒；Delete 禁用）；Slate 截图；L_CharMake 场景/机位回归；`run_tests.sh`；门禁。
- 盲区：`L_CharSelect` 背景仍是空图 + 日光（97 号洞窟/泰坦王座场景未建，另案）；没有 5 个真实角色槽/删除/持久化/服务端
  （槽 1–4 禁用、删除禁用、连接在无 def 时拒绝）；箭头静态图与标签 `选择角色` 的客户端运行时含义（是否显示槽位名/翻页）未从
  源码核实，只按脚本原值摆放；`#MOVEABLE 1` 面板拖动未做（与创建面板一样未做拖动）；按钮点击音效（`#BTNCLICKSOUND`）未做；
  无原作选角界面截图逐像素对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 563 节；验收：PASS（`CHAR_SELECT_UI_PREPARE: PASS (CharSelectDlg 197x345, 5 slots, 4 buttons, texts 171/27/26/28/29/30)`；`Tools/build_all.sh --skip-level` `Result: Succeeded`（module 13:57:51）；`bash Tools/run_tests.sh` `completed=23 failed=0 / ALL TESTS PASSED`；浮窗 PIE `SELECT_PANEL: PASS failures=0`（无 def 槽 0 空 / 有 def 槽 0 `选角校验`）；真实 Slate Click：槽 0 / 连接 / 注销 / 创建角色 全部触发对应 `SELECT:` 日志与 `FLOW: travel`；截图 `LXJ521_select_nodef.png`、`LXJ521_select_panel.png`；`CHARMAKE_SCENE: PASS`、`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Tools/prepare_char_select_ui.py`、`Tools/select_panel_check.py`、`Assets/UI/char_select/CharSelectDlg.decoded.txt`、`char_select_layout.json`；重写 `Source/LingXuJie/LXJSelectWidget.h/.cpp`（原版 197×345 面板 + Flow 回调 + `LingXuJie.SelectPanelCheck`）；`LXJFrontEndModes.h` 加 `GetSelectPrompt()`。
- 偏差/过程：解码文本外层 `$DLG` 缺最后 `}`（14 开 13 闭，解析允许顶层 EOF 闭合，L101）；不创建 97 背景、删除角色与槽 1–4 禁用（无持久化/多角色）、槽 0 = 提交角色名；同一小时 5 次 sanctioned close（LXJ-519 静态表 / LXJ-520 commandlet×2 / LXJ-521 类布局与测试前关闭，后两次 `--force` 并写明原因）使 `audit_workflow` 报 `5 editor restarts in the last hour`、`preflight blocked`，按规则不改账本/阈值，如实等条目老化后再收尾（L102 documented）。
- 盲区：`L_CharSelect` 背景仍是空图 + 日光（97 号地图未建）；无 5 个真实角色槽/删除/持久化/服务端；静态左右图与标签 27「选择角色」的运行时语义未从源码核实；`#MOVEABLE 1` 拖动与 `#BTNCLICKSOUND` 未做；无原作选角界面截图逐像素对照；未做打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 563 节 / `Docs/CREATION-UI-ATLAS.md` §3f / `Docs/CREATION-SCENE-RESEARCH.md` §21 / `Saved/Screenshots/LXJ521_select_panel.png`、`LXJ521_select_nodef.png`
