# LXJ-733 登录 UI `#TEXTXY` 绘制语义（固定源落地 + Slate 读回）

- 任务卡：`Docs/tasks/LXJ-733-textxy-drawing-semantics.md`
- 基线提交：`45dfd746`（LXJ-732 交接指针）；开卡提交 `3e901f86`；工作提交见 `Docs/workflow/current.json`
- 结论：固定源（研究区当前解码的 CN2025 客户端 luna 源码）的 `#TEXTXY` 语义已落地到登录 UI 的 9 个静态文本（`UTextLayoutWidget::SetMargin`）与 18 个居中按钮文字（`UButtonSlot` Padding 顶距 + `HAlign_Fill`/`VAlign_Top`），`RunPanelCheck` 用 `STextBlock::GetMargin()` 与 `UButtonSlot::GetPadding/GetHorizontalAlignment/GetVerticalAlignment` 逐控件读回；编辑器内 PIE 跑 `login_panel_check.py` 得 `LOGIN_PANEL: PASS failures=0`。

## 1. 固定源语义与引擎依据

| 项 | 出处（固定源 UTF-8 副本 `Saved/AgentScratch/lunaref_ui_utf8/`） | 事实 |
| --- | --- | --- |
| 默认值与无条件覆盖 | `cScriptManager.cpp:2618` 逐控件初始化 `textXY = (5,6)`；`:3702` WT_STATIC、`:3748` WT_PUSHUPBUTTON、`:3794` WT_BUTTON | 未写 `#TEXTXY` 的 static/button 用 `(5,6)`，`#TEXTXY` 解析在 `:2784-2786` |
| 静态文本绘制 | `cStatic.cpp:169-199 cStatic::SetRenderArea()` | 左对齐文字左缘 = `abs.x + textXY.x`；右对齐右缘 = `abs.x + width - textXY.x`；居中忽略 `textXY.x`；三者文字顶 = `abs.y + textXY.y` |
| 按钮文字绘制 | `cButton.cpp:283-318 cButton::SetRenderArea()` | 与静态文本同公式；`:302-305` 的 `BtnTextAni` 位移随后被 `:307-310` 覆盖，无净效果 |
| 编辑框 | `cEditBox.cpp:41` `m_nAlign = TXT_LEFT`；`cScriptManager.cpp:3832-3857` | 编辑框不用 textXY，保持现状 |
| 官方 UMG 落地 | `Engine/Source/Runtime/UMG/Public/Components/TextWidgetTypes.h:92` `UTextLayoutWidget::SetMargin`；`Engine/Source/Runtime/UMG/Public/Components/ButtonSlot.h:43/48/53` `SetPadding/SetHorizontalAlignment/SetVerticalAlignment` | 静态文本用 `UTextBlock::SetMargin(FMargin)`（内部同步给 `STextBlock`）；按钮文字用内容槽 `UButtonSlot` 的 padding 与对齐 |
| 读回 | `Engine/Source/Runtime/Slate/Public/Widgets/Text/STextBlock.h:311` `GetMargin()`；`Engine/Source/Runtime/SlateCore/Public/Widgets/SWidget.h:1599` `GetTickSpaceGeometry()` | `StaticCastSharedPtr<STextBlock>(Block->GetCachedWidget())` 读回 margin；`Cast<UButtonSlot>(Button->GetContentSlot())` 读回 padding/对齐 |

## 2. 落地规则（保持 widget 槽位 = 脚本 `#POINT` rect 不动）

- 静态文本：`Margin.Top = textXY.y`；左对齐 `Margin.Left = textXY.x`；右对齐 `Margin.Right = textXY.x`；居中左右都不加。`UTextBlock` 的 Justification 不变。
- 按钮文字：`UButtonSlot` 设 `HAlign_Fill` + `VAlign_Top`；居中 `Padding = (0, textXY.y, 0, 0)`（左对齐 `(textXY.x, y, 0, 0)`、右对齐 `(0, y, textXY.x, 0)`，当前控件无此情况）。默认控件槽位是居中 + Padding `(4,2,4,2)`，改为上述后文字顶从脚本的 `textXY.y` 起算。
- 逐控件值（`Saved/AgentScratch/lxj733_script_controls.txt` 解码证据）：
  - ServerListDlg：标题 `(0,0)` 左；连接/退出 `(0,4)` 居中。
  - NumberPad（二级密码）：标题 `(0,0)` 左；三条提示 STATIC 无 `#TEXTXY` → `(5,6)` 居中；0–9/删除/确认 `(0,4)` 居中。
  - 登录框：标题 `(0,0)` 左；账号/密码标签 `(5,6)` 右；保存账号 `(5,6)` 左；游戏官网/账号注册 `(0,4)` 居中；登录 `(11,4)` 居中；取消 `(16,4)` 居中（禁用仍应用）。

## 3. 实现

- `Source/LingXuJie/LXJLoginWidget.cpp`（+155 行，纯新增，无删改；无新增/删除 UCLASS/UPROPERTY/UFUNCTION）：
  - include `Widgets/Text/STextBlock.h`；
  - 匿名命名空间新增 `void LoginWidgetApplyTextXY(UTextBlock* Block, int32 TextX, int32 TextY, int32 Align)` 与 `void LoginWidgetApplyButtonTextXY(UButton* Button, int32 TextX, int32 TextY, int32 Align)`；
  - 调用点：`BuildTree`（LoginTitle 0,0,0；LoginIdLabel/LoginPasswordLabel 5,6,1；LoginSaveAccountText 5,6,0；SiteButton/RegisterButton 0,4,2；LoginButton 11,4,2；Cancel 16,4,2）、`BuildServerList`（ServerListTitleText 0,0,0；ConnectButton/ExitButton 0,4,2）、`BuildSecondPassword`（SecondPasswordTitleText 0,0,0；Key 0–9 0,4,2；ZeroKey/DeleteKey/ConfirmKey 0,4,2；Prompt/Warning1/Warning2 5,6,2）；
  - `RunPanelCheck` 新增 `CheckTextMargin(name, L, T, R, B)` 与 `CheckButtonTextSlot(name, L, T, R)` 两个 lambda 与对应断言（9 个静态文本 + `SecondPasswordDisplay` margin 全 0 + 18 个居中按钮）。
- `Assets/UI/login_ui/server_list_layout.json`：`source.blind_spots_lxj731.text_xy_semantics` 由“只记录、未应用”改为固定源结论与实现说明；`list_ctrl_text` 不变。
- `Assets/UI/login_ui/second_password_layout.json`：`title.text_xy=[0,0]`；`keypad.digits_text_xy=[0,4]` + `text_xy_note`；`zero/delete/confirm.text_xy=[0,4]`；三条 `prompts[].text_xy=[5,6]` 与 `align="center"`；几何/atlas/文案/颜色/字号/阴影不动。
- `Assets/UI/login_ui/login_ui_layout.json`、`Assets/UI/char_login/char_login_layout.json`：已记录正确的 `text_xy`（title `[0,0]`、labels 23/24 `[5,6]` right、top buttons `[0,4]`、MT_OKBTN `[11,4]`、MT_ENDBTN `[16,4]`、checkbox `[5,6]` left），未改。
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`：`updated_by` 改为 LXJ-733 说明；重钉 `Source/LingXuJie/LXJLoginWidget.cpp` 3 处（`ebe8827d3fa33477322953d48c82303e059ab867e3ae23cce7479dbfa444f961`）、`server_list_layout.json`（`8ef3c9f5f6c798ff9f867b006c667521af385acd2b1516a9b827434681b57bfc`）、`second_password_layout.json`（`9551974dfefdbd4525fdbab4c1605e8b1333dea54ceffb90c40c16853c07911f`）。

## 4. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded`（PID 不变） | `Live coding succeeded`；编辑器 PID 5652 不变（见 NEXT-SESSION 本节） |
| PIE `L_Login` + `bash Tools/uepy.sh Tools/login_panel_check.py` | `LOGIN_PANEL: PASS failures=0` | 三面板跑通（`Saved/AgentScratch/lxj733_report_{server-list,connect-dialog}.txt` PASS；`Saved/AgentScratch/lxj733_check_final2.txt`：`LOGIN_PANEL: PASS failures=0 | INFO live-state buttons=13 state=second-password`） |
| 截图（SlateInspector `Screenshot`，PIE） | 三面板画面 | `Saved/AgentScratch/lxj733_shot_server.png`、`lxj733_shot_connect.png`、`lxj733_shot_pw2.png`（1442×932 预览窗口；连接/退出、登录/取消文字位置与固定源一致） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested` |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `py Tools/harvest_skill.py --check` | up to date | `class register is up to date` |
| `py Tools/audit_data.py` | 末行 `skill doc : matches FIXED_PAYLOAD_17` | `skill doc : matches FIXED_PAYLOAD_17`（既有 `PROBLEM : 1 input file hashes differ from the ledger` 研究区输入 hash 漂移 BLK-001，非本卡引入） |

收尾状态：`StopPIE` → `Saved/AgentScratch/lxj731_load_default.py`（`LXJ731 LOAD_DEFAULT True` 回 `/Game/Maps/L_ReplicaMap17`）→ `Tools/reset_view.py` → `Tools/Status.ps1`：编辑器 5652 运行、MCP 8000 listening、guard healthy、关卡 `L_ReplicaMap17` 287 actors、相机 `8950, -6200, 3900 yaw 0 pitch -2`、`default view: yes`、`windows: none`。

## 5. 调试记录（如实）

- 第一次在二级密码面板调用 `login_panel_check.py` 时返回 `LOGIN_PANEL: FAIL failures=1 | FAIL live-state SecondPasswordKey0: normal state not shown before hover (hovered=1 ... cursor=(66,126); before-move hovered=1 ... cursor=(747,620); center=(757,622) away=(66,126))`，紧接着再跑一次同一命令即 `PASS`。机制（hypothesis，与 LXJ-732 报告第 3 节同一现象）：Slate 的指针命中路径由鼠标事件/下一帧刷新维护，面板刚切换后指针停在旧“登录”按钮位置（747,620），读回在 Slate 更新悬停路径之前取样。`#TEXTXY` 读回断言（margin / button slot）两次都通过，该瞬态只出现在 LXJ-732 的 live-state 读回段；本卡未改 live-state 段（不在允许修改范围），记为已知 LXJ-732 读回时序盲区，未作为产品缺陷。
- 编译过程（Live Coding，PID 不变）：第一次 C2039（`SButton` 无 `GetCachedWidget`）→ 改用 `UButton`/`UTextBlock` 基类 `UWidget::GetCachedWidget()` 转 `SWidget` 公开接口；第二次 C2248（`IsWidgetDirectlyHovered` 为 protected）→ 放弃该调用，最终只保留 `STextBlock::GetMargin()` 与 `UButtonSlot` 公开 getter 的读回；之后 Live Coding succeeded。

## 6. 覆盖范围与盲区

- 覆盖：三块面板 9 个静态文本 + `SecondPasswordDisplay`（编辑框不应用 textXY）+ 18 个居中按钮文字的 textXY 语义（`STextBlock::GetMargin()` / `UButtonSlot` 读回）；既有几何、字号、颜色、阴影、对齐断言不动；PIE 截图目视三面板。
- 盲区：字族仍为引擎默认（`2002_EYA.ttf` 缺，字形/字宽与原版不同，无法逐像素比原版截图）；`list_ctrl` 表头/行字号与行色无固定源证据；只验编辑器内 PIE，未重烤 Shipping / 启动器读回；未跑 RunTests；未启动原版客户端比对。
