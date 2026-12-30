# 任务卡：LXJ-730（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`f620e218`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

二级密码对话框（固定源 CN2025 `NumberPad.bin`，`Saved/AgentScratch/lxj725_NumberPad_cp949.txt`）的文字字号与阴影按固定源落进 UMG 并由 RunPanelCheck 读回：
① `$STATIC` 标题「二级密码」（#FONTIDX 2、#SHADOW 1）、NUMBERPAD_STC_NOTICE 提示（#FONTIDX 2、#SHADOW 1）、两行警告 noticeLine1/2（#FONTIDX 2、#SHADOW 1）：字号统一 14 px（= FONT2 lfHeight −14，Slate 10.5 pt；现实现 16/15/13 px 混用）并开启阴影 `#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1`（`SetShadowOffset(1,1)`、颜色 `(10/255, 10/255, 10/255, 1)`）。
② 数字键 0–9 与「删除」（`$BTN` 行 105–270，缺省 #FONTIDX 0 = 11 px，均带 #SHADOW 1 / #SHADOWCOLOR 10 10 10 / #SHADOWTEXTXY 1 1）：字号保持 11 px（Slate 8.25 pt，现实现已是 11），文字开启同样的阴影。
③ 「确认」键（NUMBERPAD_BTN_OK，行 73–86，无 #SHADOW、无 #FONTIDX）：字号从 12 px 改 11 px（8.25 pt），保持无阴影；EDITBOX 掩码显示（NUMBERPAD_EDT_PW，行 29–38，无 #SHADOW、无 #FONTIDX）：字号从 12 px 改 11 px（8.25 pt），无阴影；关闭键无文字。
④ `Assets/UI/login_ui/second_password_layout.json` 记录各项的 `font`/`font_px`/`font_pt`/`shadow`/`shadow_color`/`shadow_text_xy`（title/prompts/keypad）；`Assets/OriginalClient/manifests/p4-ui-alignment.json` 重钉 `LXJLoginWidget.cpp` 与该 JSON 的 sha256；`RunPanelCheck` 增字号/阴影断言；PIE 读回 `LOGIN_PANEL: PASS failures=0` 并截图。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 772 节（最新节：LXJ-729 登录文字绘制属性）
- 任务卡 `Docs/tasks/LXJ-727-login-text-attributes.md`（FONT0 = lfHeight −11 → 11 px、FONT2 = lfHeight −14 → 14 px 的来源；`LoginWidgetFontPointsFromPx`）
- 固定源解码：`Saved/AgentScratch/lxj725_NumberPad_cp949.txt`（行 13–22 标题；行 40–71 三行 notice；行 73–86 OK；行 105–270 键 0–9 与删除）
- 研究区：`.scratch/lunaref_utf8/_Client_LUNA_interface_cWindowManager.cpp.txt` 行 205（lfHeight −11）/ 行 235/241（lfHeight −14）；`_Client_LUNA_interface_cScriptManager.cpp.txt` 行 2618–2648（textXY 缺省 5,6；textAlign 缺省 TXT_LEFT|TXT_TOP；bShadow 缺省 FALSE），行 3711–3715（WT_STATIC 应用 #SHADOWCOLOR/#SHADOWTEXTXY），行 3754–3759（WT_PUSHUPBUTTON）
- 工程：`Source/LingXuJie/LXJLoginWidget.cpp`（`LoginWidgetApplyScriptShadow` 在 L200；`BuildSecondPasswordLayer` 在 L355；`RunPanelCheck` 第二密码断言在 L1525 起）、`Assets/UI/login_ui/second_password_layout.json`

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（只改第二密码层文字的字号/阴影、注释与 RunPanelCheck 断言；不新增 UPROPERTY/UFUNCTION/UCLASS 成员）
- `Assets/UI/login_ui/second_password_layout.json`（只增文字属性字段与注释；几何/atlas/文案不动）
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`（只重钉 `Source/LingXuJie/LXJLoginWidget.cpp` 与 `Assets/UI/login_ui/second_password_layout.json` 的 sha256）
- `Docs/reports/LXJ-730-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、`Saved/AgentScratch/`（临时脚本/截图）

## 禁止

- 不改 `LXJLoginWidget.cpp` 之外的 C++/头文件；不改 ServerListDlg/IDDlg/IDDlg_N3 的已有字号、阴影调用与布局 JSON；不改坐标、atlas 区域、文案、三态色。
- 不新增 2002_EYA 字族（仍缺）；不处理 `#TEXTXY` 绘制语义（仍未知）。
- 不重启编辑器（改 C++ 走 `Tools/live_compile.ps1`）；不重烤 Shipping；不删改测试与门禁阈值。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 批量资产规则：本卡不涉及资产导入/保存。

## 执行步骤

1. `LXJLoginWidget.cpp`：更新 L196–199 注释（固定源只有 IDDlg/IDDlg_N3/ServerListDlg 标题与 NumberPad 标题/三行 notice/0–9/删除带 #SHADOW 1；登录按钮、确认键、复选框无阴影）。`BuildSecondPasswordLayer`：
   - Title `LoginWidgetMakeText(..., LoginWidgetFontPointsFromPx(14), ...)` 后 `LoginWidgetApplyScriptShadow(Title)`；
   - Display `LoginWidgetMakeText(..., LoginWidgetFontPointsFromPx(11), ...)`，无阴影；
   - 0–9 键与删除键：`LoginWidgetMakeButton` 的第 4 参字号 11 保持（改传 `LoginWidgetFontPointsFromPx(11)`），按钮创建后 `LoginWidgetApplyScriptShadow(Cast<UTextBlock>(Key->GetContent()))`（0–9、删除）；ConfirmKey 改 `LoginWidgetFontPointsFromPx(11)`，不加阴影；
   - Prompt 改 14 px 并加阴影；Warning1/Warning2 改 14 px 并加阴影。
2. `RunPanelCheck`：新增 `CheckShadow(Block, Name, bExpected)` 风格断言（`GetShadowOffset().Equals(FVector2D(1,1))` 且 `GetShadowColorAndOpacity().R == 10.f/255.f`），对标题/提示/两行警告/10 个数字/删除断言有阴影，对确认键断言无阴影（offset 0、alpha 0 或颜色等于默认）；断言标题/提示/警告 `GetFont().Size == 10.5f`，确认键/掩码显示/数字键 `GetFont().Size == 8.25f`。
3. `second_password_layout.json`：`dialog.title`、`edit_box`、`prompts[0..2]`、`keypad` 各项加 `font`/`font_px`/`font_pt`/`shadow`/`shadow_color`/`shadow_text_xy`，字段值逐项对应固定源（title 2/14/10.5/true/[10,10,10]/[1,1]；edit_box 0/11/8.25/false；prompts 2/14/10.5/true/[10,10,10]/[1,1]；digits/zero/delete 0/11/8.25/true/[10,10,10]/[1,1]；confirm 0/11/8.25/false）。
4. `Saved/AgentScratch/` 临时脚本重钉 `p4-ui-alignment.json` 里 `Source/LingXuJie/LXJLoginWidget.cpp` 与 `Assets/UI/login_ui/second_password_layout.json` 的 sha256，然后 `py Tools/original_import/p4_ui_alignment.py --check` → PASS。
5. `py Tools/preflight.py` → ready；`powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`；PIE 载 `L_Login`（`Saved/AgentScratch/lxj729_pie_args.json` 模式，先 StopPIE/载关卡命令参照第 772 节），`bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；点「连接」打开登录框、点「登录」（空账号/密码）打开二级密码框，SlateInspector 截图；StopPIE → 载 L_ReplicaMap17 → `bash Tools/uepy.sh Tools/reset_view.py`；`powershell -ExecutionPolicy Bypass -File Tools/Status.ps1` 相机默认 yes、windows none。
6. 报告 `Docs/reports/LXJ-730-numberpad-text-attributes.md`；NEXT-SESSION 新节；`Saved/AgentScratch/lxj730_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj730_handoff.json`。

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

- 覆盖：UMG 挂载后第二密码层各 UTextBlock 的字号（GetFont().Size）与阴影（offset/颜色）由 RunPanelCheck 读回；PIE 截图目视标题/提示/键字阴影与字号；布局 JSON 与固定源字段一致；P4 账本 sha256 重钉后 PASS。
- 盲区：字族仍为引擎默认（2002_EYA 缺，字形与原件不同）；`#TEXTXY` 文字偏移/按钮内水平位置仍未落；提示文字「请输入二级密码。」是运行时字符串（固定源 #TEXT 空）；只验编辑器内 PIE，未重烤 Shipping/启动器读回；未跑 RunTests；2026 截图字高 15/13 与固定源 #FONTIDX 2=14 px 的差异以固定源为准（owner 2026-12-30 裁决）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj730_handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`python Tools/harvest_skill.py --check`（`up to date`）、`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：二级密码层标题/提示/警告 14 px + 阴影，数字 0–9 / 删除 11 px + 阴影，确认键与掩码显示 11 px 无阴影；报告 `Docs/reports/LXJ-730-numberpad-text-attributes.md`，证据见 NEXT-SESSION 第 773 节。
- 验收：`Live coding succeeded`（12.00.13）→ `LOGIN_PANEL: PASS failures=0`（12.01.34）→ `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 deviation_registered=3` → `log_scan RESULT: 0` → `PREFLIGHT: ready`。
- 偏差：`second_password_layout.json` 无生成器（手改，靠 P4 账本 sha 钉住），字段名按既有 schema 用 `shadow_xy`；字族、`#TEXTXY` 应用、Shipping 重烤与 RunTests 仍为盲区。
