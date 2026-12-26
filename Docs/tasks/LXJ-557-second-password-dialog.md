# 任务卡：LXJ-557（character · 二级密码：乱序数字键盘 + 提示 + 确认流程，owner 截图 04）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`7734227`（LXJ-556 交接指针，NEXT-SESSION §598）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。
> **后续（LXJ-562，2026-12-26）**：二级密码键盘的 UImage 命中 + NativeOnMouseButtonDown 分派已升级为 13 个 `UButton.OnClicked`
> （13 个 UFUNCTION + 一次合法 UBT 重启，pid 15380）；见 `Docs/tasks/LXJ-562-second-password-ubutton.md`。

## 唯一目标

owner「ok, 继续」→ 做**二级密码**（owner 截图 04）。`NumberPad.bin` 仍 blocked（CN2025/live 2026 同 sha `2c7f0323…`、
`unknown_aes_key_version_15042016`）→ 按 owner 04 截图像素测量在 `ULXJLoginWidget` 里做 UMG：

1. 新增 `Assets/UI/login_ui/second_password_layout.json`（owner 04 测量）：对话框 **195×210**，中心锚 (0.5,0.5) alignment (0.5,0.5)
   offset **(1,−26)**；标题「二级密码」@ (15,2) font 16；右上 `X` @ (170,1,22,22)；输入框 atlas editbox 背景 @ (37,33,124,23)；
   **乱序键盘** rows `[[4,2,3],[5,8,1],[9,7,6]]`，列 x 30/80/130、行 y 64/89/114、每键 38×20；`0` 宽键 (30,139,88,20)、
   `删除` (130,139,38,20)、`确认` (100,172,68,22，黄字)；对话框下：黄字「请输入二级密码。」(-102.5,222,400,24,font15)、
   绿字「二级密码仅用于游戏内，」(1266) 与「官方不会以任何形式要求玩家在“任何网页”中输入二级密码！」(1267)（CN2025 image_msg 有；
   「请输入二级密码。」不在 message 表，仅截图）；文字颜色黄/绿。
2. `ULXJLoginWidget` 新增 `SecondPasswordSize` 层（标题条/正文用 `T_CharMakeAtlas` 旧 196×150 plate 两截拉伸：title strip
   (702,0)-(898,20)→195×20、body (702,20)-(898,150)→195×190）；键盘键= `UImage`（atlas 按钮 rect 视觉）+ `UTextBlock` 数字 +
   可见的空命中 image 名（`SecondPasswordKey0..9`/`KeyDelete`/`KeyConfirm`/`KeyClose`）。
   **不新增 UPROPERTY/UFUNCTION/成员（无 UCLASS 布局变 → 只 Live Coding，不再关编辑器：60 分钟窗内已有 3 次合法 UBT 重启）**：
   键按下用现有 `NativeOnMouseButtonDown` + `LXJDialogDrag::IsUnderHandle(this, 命中名, InMouseEvent)` 分派；输入码放 cpp 级
   `static FString SecondPasswordCode()`（本工程只一个登录 widget 实例）；显示为 `*` 重复（`SecondPasswordDisplay`）。
3. 流程：`OnLoginClicked`（连接面板 登录）→ 日志 `LOGIN: button login -> second password`，隐藏 `LoginDialogSize`、显示
   `SecondPasswordSize`、清空码；点数字 append（日志只记 `len=N`，**不记具体码/不用 owner 真二级密码**）；`删除` 去掉末位；
   `确认`：空码 → 日志 `LOGIN: second password confirm blocked (empty)` 不切场景；非空 → 日志
   `LOGIN: second password confirm -> character creation` + `ULXJFlowSubsystem::StartCharMake()`（登录按钮原来的路线）；
   `X` → 隐藏二级密码、恢复 `LoginDialogSize`、清码（日志 `LOGIN: second password close -> login dialog`）。
4. `RunPanelCheck` 扩：三层（服务器列表 / 连接面板 / 二级密码）恰好一个可见，INFO state 加 `second-password`；
   二级密码 195×210/中心 (1,−26)/标题/3 段提示文案/输入框/10 个数字+删除+确认+关闭 的文本与命中 widget 存在且可命中（Visibility Visible）/
   键盘位置（按 layout 计算）/显示 `*` 长度 == 码长度（码为空时显示空）。
   **两阶段期望**：初始 server-list PASS；点连接→connect-dialog PASS；点登录→second-password PASS。
5. 验证：Live Coding `Tools/live_compile.ps1` → `Live coding succeeded`（PID 不变）；
   PIE → Snapshot/Click 真实 Slate：服务器列表 → 连接 → 登录 → **二级密码截图 `LXJ557_second_password_pie.png`** →
   空确认拦截日志 → 点 `1 2 3 4`（layout 的乱序键）→ 显示 `****` + `LXJ557_second_password_typed_pie.png` → `删除` → `***` →
   再 `4` → `****` → `确认` → 日志 + FLOW travel 到 L_CharMake（StartCharMake）→ `StopPIE` → `lxj540_restore_view.py` →
   `L_CharSelect` 62 actors camera `2624,-1853,156` → `select_scene_check` PASS → `log_scan RESULT 0`。
6. 文档（CREATION-SCENE-RESEARCH 新节、CREATION-PLAN、SCENE-ARCHITECTURE 3.1 HUD 列、任务卡、NEXT-SESSION、current.json）→ 门禁 → 提交 → handoff。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §598（LXJ-556）、`Docs/CREATION-SCENE-RESEARCH.md` §52。
- `Source/LingXuJie/LXJLoginWidget.h/.cpp`（LXJ-555/556 版）；`Source/LingXuJie/LXJDialogDrag.h` 的 `IsUnderHandle`；
  `Saved/scratch/lxj557_*.py|txt`（测量/文本 id：`1020 二级密码`、`1266 二级密码仅用于游戏内，`、`1267 官方不会…！`）。
- owner 04 截图 `Docs/reference/login_flow/04_second_password.png`；图像 `Saved/scratch/lxj555_ui/secondpw_*`。

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（仅 cpp；**不改 .h → 不新增反射成员**，Live Coding）。
- 新增 `Assets/UI/login_ui/second_password_layout.json`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`；`Saved/scratch/lxj557_*`、`Saved/Screenshots/LXJ557_*`。
- 不改其他关卡/资产/`Content` 已有文件。

## 禁止

- 不改研究区、不改 `Assets/Map/*`、`Docs/reference/*`、`Assets/UI/char_*`、`Assets/UI/login_ui` 既有 5 文件；不改场景/GameMode/机位/日光；
- 不改创建/选角面板；不改 `log_allowlist`；不把 owner 的二级密码/账号凭据写进任何文件/日志；测试用 `1234`/`123`（不是 owner 真码）；
- 不调用 `editor_restart.py`/关编辑器（60 分钟窗内已 3 次；本卡无 UCLASS 布局变，只 Live Coding）；不 `taskkill`/`Stop-Process`；不跑 `RunGame.ps1`；
- 不做真实二级密码校验/网络/登录；不在日志里打印具体按键码；不宣称 `NumberPad.bin` 已解。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Status.ps1` 记录（pid 3664 / L_CharSelect 62 / camera 2624,-1853,156）。
2. 写 `second_password_layout.json` → 改 `LXJLoginWidget.cpp`（只 cpp）→ `Tools/live_compile.ps1` → `Live coding succeeded`。
3. `login_scene_check` → 浮窗 PIE → `login_panel_check`（初始）→ 真实 Slate：连接 → 登录 → `login_panel_check`（second-password）→ 截图 →
   空确认/数字/删除/确认 → 读日志 → 截图 → 旅行到 L_CharMake → StopPIE → `lxj540_restore_view.py` → `select_scene_check` → `log_scan`。
4. 文档 + 门禁 + 提交 + handoff（spec `Saved/scratch/handoff_lxj557.json`）。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：Live coding succeeded（PID 不变）
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（三个状态各自）：LOGIN_PANEL: PASS failures=0（INFO state server-list / connect-dialog / second-password）
bash Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode ... actors=62
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624,-1853,156
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：owner 04 测量落盘；二级密码层 195×210/标题/3 段提示/输入框/乱序键盘/0/删除/确认/关闭 的读回与命中；三层恰好一个可见；
  真实 Slate 路径（连接→登录→二级密码→空确认拦截→数字→删除→确认→StartCharMake travel）与截图；回归；恢复 L_CharSelect；门禁。
- 盲区：`NumberPad.bin` blocked → 几何/文案全由 owner 04 截图测量（`请输入二级密码。` 不在 message 表）；底图旧 plate 拉伸近似；
  二级密码无真实校验/无服务端/无次数限制；输入显示 `*` 为自定表现（截图里输入框为空，未见真实掩码字符）；键盘按钮是 UImage 命中 +
  `NativeOnMouseButtonDown`（不是 UButton.OnClicked；为避开 UCLASS 布局变更）——无 hover/pressed 视觉态；`X`/`删除`/`确认` 语义是合理推断；
  未做启动器；未逐像素整屏；未打包/cook。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查/改其它关卡掩盖。Live Coding 失败（非类布局）先读错误日志，不重启。

## 交接

- 完成后：写 `Saved/scratch/lxj557_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj557.json`（spec 带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 数据：`Assets/UI/login_ui/second_password_layout.json`（owner 04 测量 195×210 中心 (1,−26)、标题 二级密码、X、输入框、乱序键盘 4 2 3 / 5 8 1 / 9 7 6 + 0 宽键 + 删除 + 确认黄字、黄字「请输入二级密码。」+ 绿字 1266/1267）；`NumberPad.bin` blocked。
- 实现：只改 `LXJLoginWidget.cpp`（自由函数 `BuildSecondPasswordLayer` + cpp 级 `SecondPasswordCode()` + `NativeOnMouseButtonDown` 里 `LXJDialogDrag::IsUnderHandle` 命中 Visible UImage 键区；不改 .h → 无 UCLASS 布局变 → Live Coding only）→ `Live coding succeeded` 12:37:00，pid 3664 不变。`OnLoginClicked` → 二级密码；空确认 blocked；非空确认 → StartCharMake；X → 连接面板。
- 验证：`LOGIN_PANEL: PASS failures=0`（`state server-list / connect-dialog / second-password` 三态）；真实 Slate 点击 1234 → `text "****"` + `digit appended (len=1..4)`；删除 → `"***"`；确认 → `second password confirm -> character creation (len=4)` + `FLOW: travel -> L_CharMake`；第二轮 X → `second password close -> login dialog` + connect-dialog PASS；截图 `LXJ557_second_password_pie.png`（1,662,235 B）/ `LXJ557_second_password_typed_pie.png`（1,663,414 B）；`SELECT_SCENE` PASS、`log_scan 0`；恢复 L_CharSelect 62 actors camera 2624,-1853,156；pid 3664 / windows none。
- 盲区：截图测量/提示 1 行非 message 表；无真实校验/网络/次数；`*` 掩码为自定；键盘为 UImage 命中（无 hover/pressed）；X/删除/确认语义合理推断；测试码 1234 非 owner 真码、日志不记码；未做启动器/未打包。证据：`Docs/NEXT-SESSION.md` §599、CREATION-SCENE-RESEARCH §53。
