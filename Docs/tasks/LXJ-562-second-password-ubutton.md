# 任务卡：LXJ-562（character · 二级密码键盘升级 `UButton.OnClicked`：UCLASS 布局变 → 一次合法 UBT 重启）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`2a48bf3`（LXJ-561 交接指针，NEXT-SESSION §603）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 2026-12-26「ok, 继续」→ 接 `next_candidates`：**把二级密码键盘从「UImage 命中 + NativeOnMouseButtonDown」升成真正的
`UButton.OnClicked`**（LXJ-557 的明知盲区；当时为躲 UCLASS 布局变/重启而做的 UImage 命中）。UI 位置/文案/尺寸/颜色/流程不变。

1. **`Source/LingXuJie/LXJLoginWidget.h`**（UCLASS 布局变，必须 UBT）：在 `public:`（`RunPanelCheck` 后）加 13 个
   `UFUNCTION()` no-arg handlers：`OnSecondPasswordDigit0Clicked` … `OnSecondPasswordDigit9Clicked`、`OnSecondPasswordDeleteClicked`、
   `OnSecondPasswordConfirmClicked`、`OnSecondPasswordCloseClicked`（`FOnButtonClickedEvent` 是无参动态多播，只能一个按钮一个 UFUNCTION）。
   不加 UPROPERTY、不加数据成员。
2. **`Source/LingXuJie/LXJLoginWidget.cpp`**：
   - `BuildSecondPasswordLayer(Tree, Root, Atlas, Owner)` 加 `ULXJLoginWidget* Owner` 参数（BuildTree 调用传 `this`）。
   - 13 个键（10 数字 + 删除 + 确认 + X）从 `UImage + 独立 UTextBlock` 换成 `LoginWidgetMakeButton(...)` 得到的
     `ULXJPanelButton`（`UButton`，`InitIsFocusable(false)`；同一 atlas normal/over/pressed 三态；同名 `SecondPasswordKey0..9/Delete/
     Confirm/Close`，同文本名 `SecondPasswordDigit<N>Text/DeleteText/ConfirmText/CloseText`，同 rect：列 x 30/80/130、行 y 64/89/114、
     键 38×20；0 30,139,88×20；删除 130,139,38×20；确认 100,172,68×22；close 170,1,22×22）。
     X 键用 `FButtonStyle` 四态透明（保持只显示 X 字形，无底板）。每个 `->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPassword…Clicked)`.
   - 新增匿名空间 helper `SecondPasswordAppendDigit(Owner, Digit)`（≤16 位，掩码刷新，日志只记长度）；10 个数字 handler 调用它；删除 / 确认（空=blocked、
     non-empty → `Flow->StartCharMake()`）/ X（回 LoginDialog）用原 LXJ-557 逻辑搬进新 handler。
   - **删掉** `NativeOnMouseButtonDown` 里整段 `IsSecondPasswordOpen` 的 UImage/IsUnderHandle 分派（按钮会消费按下并自己 OnClicked）；
     只保留登录对话框拖动（`LoginDialogDrag`）。
   - `RunPanelCheck`：数字键循环从 `Cast<UImage>(...GetVisibility()==Visible)` 改成 `Cast<UButton>` + `GetIsEnabled()` + Visible +
     `OnClicked.IsBound()`；额外键循环加入 `SecondPasswordKey0` 并同样断言；INFO `keypad` 文案加 `UButton.OnClicked`。
3. **编译/重启（合法）**：`editor_restart.py --action close --reason "LXJ-562 class layout change: 13 new UFUNCTION handlers for the second-password UButton.OnClicked keypad"`
   （理由里不写 compile）→ `& 'C:\Program Files\Git\bin\bash.exe' Tools/build_all.sh --skip-level` → `Result: Succeeded` →
   `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` → Status pid。
   `editor_restart.py --status` 期望：过去 60 分钟 1 次（本卡）。
4. 测试：`login_scene_check` → StartPIE → `login_panel_check` 初始 PASS → Snapshot → Click 连接 → Click 登录 → Snapshot（二级密码层现在是
   button 键：`4 2 3 / 5 8 1 / 9 7 6 / 0 删除 确认 X`）+ `login_panel_check` `state second-password` PASS →
   空确认 → `blocked (empty)`；点 1/2/3/4 → display `****` + 4 条 `digit appended (len=1..4)`；删除 → `***`；4 → `****`；确认 →
   `confirm -> character creation (len=4)` + `FLOW: travel -> L_CharMake`。第二轮 PIE → 连接/登录 → X → `close -> login dialog` →
   `state connect-dialog` PASS。StopPIE → 恢复 `L_CharSelect`（`lxj540_restore_view.py`）→ `select_scene_check` PASS → `log_scan 0`。
   截图 `Saved/Screenshots/LXJ562_second_password_ubutton.png`（或复用同状态截图）。
5. 文档：`Docs/CREATION-SCENE-RESEARCH.md` 新节、`Docs/CREATION-PLAN.md` LXJ-562 条、本卡 done、`Docs/workflow/current.json`、NEXT-SESSION、提交 + handoff。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §603、§599（LXJ-557 原实现）、`Docs/tasks/LXJ-557-second-password-dialog.md`。
- `Source/LingXuJie/LXJLoginWidget.{h,cpp}`：`BuildSecondPasswordLayer` / `NativeOnMouseButtonDown` / `RunPanelCheck` / `LoginWidgetMakeButton` /
  `LoginWidgetMakeText` / `SecondPasswordCode` / `SecondPasswordRefreshDisplay` / `IsSecondPasswordOpen`。
- `Source/LingXuJie/LXJCreationWidget.h:31-43` `ULXJPanelButton`；`Components/Button.h` `OnClicked` (`FOnButtonClickedEvent`) / `AddDynamic`。
- 合法重启工具：`Tools/editor_restart.py`、`Tools/EditorGuard.ps1`、`Tools/SetupLayout.ps1`、`Tools/build_all.sh`.

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.h`、`Source/LingXuJie/LXJLoginWidget.cpp`。
- `Docs/tasks/LXJ-562-second-password-ubutton.md`、`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- `Saved/scratch/lxj562_*`、`Saved/Screenshots/LXJ562_*.png`。
- 运行 `editor_restart.py --action close` + UBT + EditorGuard restart；`Saved/editor_restarts.json` ledger 自动记录。

## 禁止

- 不 New UPROPERTY/成员；不改 UI 坐标/文案/颜色（X 仍无底板）；不改 LXJ-561 的 URL/账号持久化/退出；不改 Launcher/Source 其他文件；
- 不跳过校验把 RunPanelCheck 的 UButton 断言放宽；失败就停；不 `taskkill`/`Stop-Process` 编辑器；不 `RunGame.ps1`；不写研究区；不提交 Saved；
- 不把「UImage 命中升 UButton」说成外观/玩家可见行为变更（hover/pressed 三态视觉是 UButton 的自然结果，要如实记）。

## 执行步骤

1. preflight ready → 改 header/cpp → `editor_restart.py --status`（0/free）→ `--action close`（reason 见上）→
   `bash Tools/build_all.sh --skip-level`（期望 `Result: Succeeded`）→ `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` → Status（新 pid）。
2. `login_scene_check`（load L_Login）→ StartPIE → `login_panel_check` 初始 PASS → Snapshot → 连接 → 登录 → 二级密码 Snapshot
   （按名字找 `button "4"` 等）→ `login_panel_check` state second-password PASS（INFO keypad UButton.OnClicked）。
3. Slate 点击 4/2/3/1? 按 LXJ-557 用 1/2/3/4（`SecondPasswordKey1` 等按钮的 ref 从 Snapshot 找）→ `****` + log len=1..4 → 删除 → `***` → 4 → `****` →
   确认 → `FLOW: travel -> L_CharMake`。第二轮 PIE → 连接/登录 → X → `close -> login dialog` → `state connect-dialog` PASS。
4. StopPIE → `lxj540_restore_view.py` → `select_scene_check` PASS → `log_scan 0` → 文档/门禁/提交/handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/editor_restart.py --status
# 改后/重启后：restarts in the last 60 minutes: 1 (limit 3)
powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action check
# 期望：CHECK: healthy（新 pid；MCP 8000 ready）
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_panel_check.py
# 初始 PASS (server-list)；进入二级密码 PASS (state second-password) … keypad UButton.OnClicked 4 2 3 / 5 8 1 / 9 7 6 …
# Slate：Click 连接 → Click 登录 → Snapshot button "4"/"2"/"3"/… → 空确认 blocked (empty)
#   → 点 1 2 3 4 → text "****" + digit appended len=1..4 → 删除 → "***" → 4 → "****" → 确认 → FLOW: travel -> L_CharMake
#   → 第二轮 PIE → 连接/登录 → X → second password close -> login dialog → state connect-dialog PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 | level=L_CharSelect … actors=62
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：13 个真实 UButton.OnClicked 绑定（数字 0–9 / 删除 / 确认 / X）；UImage 命中与 NativeOnMouseButtonDown 分派已删除；
  同 rect/文本/掩码/流程不变；RunPanelCheck 断言 UButton enabled+Visible+OnClicked bound；空确认拦、1234→****、删除→***、确认→L_CharMake、X→connect-dialog；
  合法 1 次重启（ledger）；恢复 L_CharSelect；log_scan 0。
- 盲区：hover/pressed 视觉改用 LoginWidgetButtonOver/Press atlas（以前 UImage 只有 normal）是一处可见变化，需如实记；X 的 UButton style 四态透明
  与之前视觉相同；不联网/不做二级密码校验；不新增音效/不改 UCLASS 之外的成员；重启后由 `EditorGuard` 拉起的新 pid 可能不在原位置（SetupLayout 已跑）；
  未做全屏对照/未逐像素；`SecondPasswordSize` 仍 center (1,-26) 195×210。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查。若 UBT 失败：读 build_all 输出（UHT 的
`UFUNCTION`/generated.h 错误），修到 `Result: Succeeded` 再启动 Editor；不得直接 taskkill 编辑器。
若重启后 editor 状态不对：先 EditorGuard check、Status、SetupLayout；不还原到旧 UImage 实现当「通过」。

## 交接

- 完成后：写 `Saved/scratch/lxj562_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj562.json`（带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`。

## 结果（≤5 行）

- 完成：`LXJLoginWidget.h` 加 13 个 `UFUNCTION()`（`OnSecondPasswordDigit0..9Clicked`/`DeleteClicked`/`ConfirmClicked`/`CloseClicked`）；`LXJLoginWidget.cpp` 13 个键从 UImage 命中 → `LoginWidgetMakeButton`（ULXJPanelButton，同 atlas 三态/同名/同 rect/同文本名，`OnClicked.AddDynamic`），X 用四态透明 style；`BuildSecondPasswordLayer(…, Owner)`；删 `NativeOnMouseButtonDown` 的二级密码分派；`RunPanelCheck` 改 `Cast<UButton>`+enabled+Visible+`OnClicked.IsBound()`（含 0/删除/确认/X），INFO `keypad UButton.OnClicked …`。
- 合法重启：`editor_restart.py --action close` 13:52:44（ledger 60min=1）→ `build_all.sh --skip-level` → `Result: Succeeded`（13:53:03）→ `EditorGuard -Action restart` → `SetupLayout` → 新 pid **15380**；`login_scene_check` 载 L_Login PASS 62 actor。初始 `LOGIN_PANEL PASS` server-list → Snapshot/Click 连接 b54 → 登录 b58 → 二级密码 Snapshot（w4）button `X` b60、4 b61、2 b62、3 b63、5 b64、8 b65、1 b66、9 b67、7 b68、6 b69、0 b70、`删除` b71、`确认` b72 → `LOGIN_PANEL PASS … state second-password … keypad UButton.OnClicked …` → 截图 `Saved/Screenshots/LXJ562_second_password_ubutton.png`（1,664,906 B，1286×760）。
- 实测：空确认 b72 → `blocked (empty)`；点 1(b66)/2(b62)/3(b63)/4(b61) → `text "****"` + `digit appended len=1..4`；删除 b71 → `text "***"` + `delete len=3`；4 → `text "****"`；确认 b72 → `confirm -> character creation (len=4)` + `FLOW: travel -> L_CharMake`。第二轮：连接 b80 → 登录 b84 → X b86 → `second password close -> login dialog` → `LOGIN_PANEL PASS | INFO state connect-dialog`。StopPIE → `lxj540_restore_view.py` → L_CharSelect 62 actor camera 2624,-1853,156 → `SELECT_SCENE PASS` → `log_scan RESULT 0`；Status editor pid 15380 / L_CharSelect / windows none。
- 盲区：hover/pressed 现在用 atlas Over/Press（UImage 只有 normal）→ 悬停可能有可见差，未逐像素；需要一次 UCLASS 重启（已做，ledger 1/60min）；不改文案/流程/音效；无网络校验。证据：NEXT-SESSION §604、CREATION-SCENE-RESEARCH §55。
