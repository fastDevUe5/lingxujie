# 任务卡：LXJ-727（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`486c1027`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

登录对话框文字属性按 CN2025 固定源 IDDlg 落位并在 UMG 读回：
① 字号：标题 `#FONTIDX 2`（FONT2 = lfHeight -14 → 14px）→ Slate 10.5pt；labels／编辑框／登录取消按钮缺省 FONTIDX 0（FONT0 = lfHeight -11 → 11px）→ 8.25pt；N3 保存账号 `#FONTIDX 0` → 8.25pt、N3 顶部两按钮缺省 → 8.25pt。
② 对齐：labels `#TEXTALIGN 1` = 右对齐（当前实现 Left）。
③ 三态字色：MT_OKBTN / MT_ENDBTN `#BTNTEXT` normal (225,225,225) / over (255,255,255) / press (255,255,255)；N3 MT_BTN_SITE / MT_BTN_REGIST normal (225,225,225) / over (255,255,255) / press (255,255,50)。
④ 两份布局 JSON 记录 font 字段与三态色；RunPanelCheck 增断言；PIE 读回 `LOGIN_PANEL: PASS failures=0`。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 769 节（最新）
- 研究区：`.scratch/lunaref_utf8/_Client_LUNA_interface_cWindowManager.cpp.txt`（Init 内 FONT0/FONT2 lfHeight）、`cScriptManager.cpp.txt`（fontIdx 缺省 0；TEXTALIGN 0 LEFT / 1 RIGHT / 2 CENTER）、`cWindow.cpp`（m_wFontIdx = 0）
- 引擎：`Engine/Source/Runtime/SlateCore/Public/Fonts/SlateFontInfo.h:15`（RenderDPI = 96）、`:175`（float Size）；`Private/Fonts/FontCacheFreeType.cpp:119-135`（像素 = (size×96+36)/72 → pt = px×72/96）
- 工程：`Assets/UI/char_login/IDDlg.decoded.txt`、`Assets/UI/login_ui/IDDlg_N3.decoded.txt`、`Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`、`Source/LingXuJie/LXJLoginWidget.cpp`
- 参考：`Docs/reference/login_flow/02_login_dialog.png`（2026 截图 1:1 像素，账号/密码文字靠标签框右边可见）

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`
- `Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`（只重钉 sources 的 sha256）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/reports/LXJ-727-*.md`、本卡、`Docs/tasks/LXJ-726-*.md`（如需）

## 禁止

- 不新增 2002_EYA.ttf 字体资产（研究区与工程均无此文件；本卡只做字号／对齐／三态色，字族仍为引擎默认字体）。
- 不改坐标基线、atlas 区域与 ServerList／NumberPad／选角／创建面板。
- 不重启编辑器（改 C++ 走 `Tools/live_compile.ps1`）；不新增 UPROPERTY／UFUNCTION／UCLASS 成员。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器。
- 批量资产规则：本卡不涉及资产导入／保存。

## 执行步骤

1. `LXJLoginWidget.cpp`：加 `float LoginWidgetFontPointsFromPx(int32 Px)`（`Px * 72.f / 96.f`，注释指向 SlateFontInfo.h:15 / FontCacheFreeType.cpp:119-135）；`LoginWidgetMakeText` 字号参改 `float`；标题 10.5、labels／保存账号／按钮 8.25、`LoginWidgetMakeEditBox` 的 `Style.TextStyle.Font.Size = 8.25f`；labels `SetJustification(ETextJustify::Right)`。
2. 登录／取消按钮改用 `LoginWidgetApplyButtonTextStyle(Button, Atlas, Normal, Over, Press, 225/255, 255/255, 255/255)`；顶部两按钮改用同一 helper：`(TopButtonNormal, TopButtonNormal, TopButtonPress, 225/255, 255/255, 50/255)`；废弃 `LoginWidgetMakeTopButtonStyle` 若无人调用则删除。
3. `RunPanelCheck` 增：每个文字的 `GetFont().Size` 断言、labels `GetJustification() == Right`、`CheckButtonState` 检查 Login／Cancel（三态 atlas 矩形 + 225/255/255）与 Site／Register（normal/over = TopButtonNormal、press = TopButtonPress、225/255/50）；按钮文字改为 `UseForeground` 可用 `GetColorAndOpacity().GetSpecifiedColor()` 或 IsColorSpecified 断言。
4. 布局 JSON：`char_login_layout.json` title 加 `"font": 2`、labels 加 `"font": 0`、editboxes 加 `"font": 0`、buttons 加 `"font": 0` 与 `"text_color_three_state": [[225,225,225],[255,255,255],[255,255,255]]`；`login_ui_layout.json` top_buttons 加三态色。
5. 用 `Saved/scratch/` 下一次脚本重钉 `p4-ui-alignment.json` 中 `LXJLoginWidget.cpp` 与两份布局 JSON 的 sha256。
6. `Tools/live_compile.ps1` → PIE L_Login → `bash Tools/uepy.sh Tools/login_panel_check.py` → 截图 → StopPIE → L_ReplicaMap17 → `reset_view.py`。
7. 报告 `Docs/reports/LXJ-727-login-text-attributes.md` + NEXT-SESSION 新节 + `handoff.py`。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
bash Tools/uepy.sh Tools/login_panel_check.py
# LOGIN_PANEL: PASS failures=0
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 ... deviation_registered=3
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：UMG 挂载后的字号点数、labels 对齐、登录／取消／顶部按钮三态前景色与 atlas 矩形（RunPanelCheck 读回），以及 PIE 截图可见文字大小与位置变化。
- 盲区：字体族 `2002_EYA.ttf` 缺失，字形与原件不同（只对齐像素高度）；`#TEXTXY` 文字偏移与按钮内文字水平位置未落（脚本绘制语义未查明）；阴影 `#SHADOW` 缺省 FALSE 与当前全部文字带阴影的差异未处理；未重烤 Shipping／未启动器读回；未重跑 RunTests。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（未提交的交接不算完成）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 验收：`p4_ui_alignment.py --check` `PASS panels=5 elements=100 matched=97 deviation_registered=3`；`Live coding succeeded`（一轮 C2039 后改 UPROPERTY 反射读回）；PIE `LOGIN_PANEL: PASS failures=0`；`log_scan RESULT: 0`、`preflight ready`、`audit_tooling clean`、`harvest_skill up to date`。
- 范围：标题 FONTIDX 2 = 14px→10.5pt；其余文字/编辑框 FONTIDX 0 = 11px→8.25pt；`账号`/`密码` `TEXTALIGN 1` 右对齐；登录/取消（225/255/255）与顶部两按钮（225/255/50）文字三态色走 `FButtonStyle` 三态前景 + `UseForeground()`；两份 JSON 记 `font` 字段与三态色；P4 账本重钉 3 个 sha256。
- 偏差与风险：`2002_EYA.ttf` 缺族（只对齐像素高度）；`#TEXTXY`/`#SHADOW` 未处理；只验编辑器内 PIE，未重烤 Shipping/启动器读回/未跑 RunTests；`audit_data` 1 个既有 input hash 差异（`Docs/replica-manifest.json`，非本块引入）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 770 节 / `Docs/reports/LXJ-727-login-text-attributes.md`
