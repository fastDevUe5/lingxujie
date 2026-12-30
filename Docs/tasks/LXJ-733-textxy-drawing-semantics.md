# 任务卡：LXJ-733（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`45dfd746`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定源（研究区当前解码的 CN2025 客户端 luna 源码）的 `#TEXTXY` 绘制语义按官方的 UMG 文本布局属性落地到登录 UI 的静态文本与按钮文字上，并在 `RunPanelCheck` 读回：
① 固定源（`Saved/AgentScratch/lunaref_ui_utf8/`）：
- `cStatic.cpp:169-199 cStatic::SetRenderArea()`：左对齐 `TxtPosX = abs.x + textXY.x`；右对齐 `= abs.x + width - textXY.x - textExtent`；居中 `= abs.x + (width - textExtent)/2`（忽略 textXY.x）；三者 `renderRect.top = abs.y + textXY.y`。
- `cButton.cpp:283-318 cButton::SetRenderArea()` 同公式（:302-305 的 BtnTextAni 位移随后被 :307-310 覆盖，无净效果）。
- `cScriptManager.cpp:2618` 逐控件初始化 `textXY = {5,6}`；WT_STATIC `:3702`、WT_PUSHUPBUTTON `:3748`、WT_BUTTON `:3794` **无条件** `SetTextXY(textXY.x, textXY.y)` → 脚本未写 `#TEXTXY` 的 static/button 用 (5,6)，构造值 (0,0)/(5,4) 被覆盖。
- `cEditBox.cpp:41 m_nAlign = TXT_LEFT`，cEditBox 不用 textXY（只按 align；`cScriptManager.cpp:3832-3857` 不对它应用）。
② 固定源解码出的逐控件值（`lxj733_script_controls.txt` 为证据）：
- ServerListDlg：标题 `#TEXTXY 0 0`（左）；Button_ServerConnect/ServerExit `0 4`、居中。
- NumberPad：标题 `0 0`（左）；三条提示 STATIC 无 `#TEXTXY` → (5,6)、居中；0-9/删除/确认 `0 4`、居中；编辑框居中但不用 textXY。
- 登录框（`login_ui_layout.json` 已有字段）：标题 `0 0` 左；账号/密码标签 (5,6) 右；保存账号 (5,6) 左；顶部按钮 `0 4` 居中；OK `11 4`、Cancel `16 4` 居中。
③ 落地方案（官方机制，保持 widget 槽位=脚本 `#POINT` rect 不动，现有 CheckPlacement 继续有效）：
- 静态文本：`UTextBlock` 基类 `UTextLayoutWidget::SetMargin(const FMargin&)`（`Engine/Source/Runtime/UMG/Public/Components/TextWidgetTypes.h:92`，内部 `SynchronizeTextLayoutProperties` 把 Margin 同步给 `STextBlock` L115）。左：`Margin.Left=textXY.x`；右：`Margin.Right=textXY.x`；居中：左右都不加；三者 `Margin.Top=textXY.y`。
- 按钮文字：`UButtonSlot`（`Components/ButtonSlot.h:43 SetPadding/48 SetHorizontalAlignment/53 SetVerticalAlignment`）：`HAlign_Fill` + `VAlign_Top` + `Padding(0, textXY.y, 0, 0)`（居中按钮；左/右对齐按钮为 Padding.Left/Right=textXY.x）。Label 维持 `ETextJustify::Center`。
- 编辑框不应用 textXY（保持现状）。
④ `RunPanelCheck` 增读回断言：`StaticCastSharedPtr<STextBlock>(Block->GetCachedWidget())->GetMargin()`（`Widgets/Text/STextBlock.h:311`）等于期望；按钮 `UButtonSlot` 的 `GetPadding()/GetVerticalAlignment()/GetHorizontalAlignment()` 等于期望；三块面板（server-list、connect-dialog、second-password）的主控件逐一覆盖。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Source/LingXuJie/LXJLoginWidget.cpp`（helper L188-305；BuildSecondPassword L351-515；BuildLoginDialog L620-765；BuildServerList L782-920；RunPanelCheck L1135-1970）
- `Assets/UI/login_ui/server_list_layout.json`、`login_ui_layout.json`、`second_password_layout.json`、`Assets/UI/char_login/char_login_layout.json`
- 固定源 UTF-8 副本：`Saved/AgentScratch/lunaref_ui_utf8/`（cStatic.cpp / cButton.cpp / cEditBox.cpp / cScriptManager.cpp）

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（新增匿名命名空间 helper 与断言、include；不新增 UPROPERTY/UFUNCTION/UCLASS 成员）
- `Assets/UI/login_ui/server_list_layout.json`、`second_password_layout.json`、`login_ui_layout.json`、`Assets/UI/char_login/char_login_layout.json`（仅 `source` 盲区说明改为固定源结论；`second_password_layout.json` 的键/提示/标题补 `text_xy` 字段；几何/atlas/文案/颜色/字号不动）
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`（只重钉上述改动文件的 sha256）
- `Docs/reports/LXJ-733-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、`Saved/AgentScratch/`（临时脚本/截图）

## 禁止

- 不改任何控件的 `#POINT` 几何、图集、文案、字号/字体、颜色、阴影、对齐（只加 textXY 的绘制位置语义）；不改 `list_ctrl` 字号/行色；不新增 2002_EYA 字族；不改 NumberPad 键序。
- 不重启编辑器（改 C++ 走 `Tools/live_compile.ps1`，只加函数体/helper 不算类布局变化）；不重烤 Shipping；不跑 RunTests；不删改门禁阈值。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 不涉及批量资产导入/保存。

## 执行步骤

1. 写本卡、更新 `Docs/workflow/current.json`（`status` `in_progress` + `next_task{id,file,objective}`）并单独提交开卡。
2. `LXJLoginWidget.cpp` 匿名命名空间新增：
   - `void LoginWidgetApplyTextXY(UTextBlock* Block, int32 TextX, int32 TextY, int32 Align)`（Align: 0/null=左，1=右，2=居中）：按 ③ 设 `Block->SetMargin(FMargin(...))`；
   - `void LoginWidgetApplyButtonTextXY(UButton* Button, int32 TextX, int32 TextY, int32 Align)`：`Cast<UButtonSlot>(Button->GetContentSlot())` 设水平/垂直对齐与 Padding；
   - 在 BuildServerList / BuildLoginDialog / BuildSecondPassword 的每个文本与按钮创建后调用（Title 0,0；标签 5,6；提示 5,6；按钮 0,4/11,4/16,4 等按固定源）。
3. JSON：更新 `source.blind_spots_lxj731.text_xy_semantics` 为固定源结论与出处；`second_password_layout.json` 增加 `title.text_xy`、`prompts[].text_xy`、键/0/删除/确认 `text_xy`（无 `#TEXTXY` 的用 (5,6)）。若 `login_ui_layout.json`/`server_list_layout.json` 已记录正确值则只改盲区文本。
4. `RunPanelCheck` 新增 `CheckTextMargin`（Slate `STextBlock::GetMargin()`）与 `CheckButtonTextSlot`（`UButtonSlot::GetPadding/GetVerticalAlignment/GetHorizontalAlignment`），对三块面板逐控件断言固定源期望值；失败结论打印真实期望/实际。
5. 重钉 `p4-ui-alignment.json` 里改动文件的 sha256：`py Tools/original_import/p4_ui_alignment.py --check` → PASS。
6. 验证：`powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`（期望 `Live coding succeeded`）→ 载 `L_Login`（`Saved/AgentScratch/lxj731_load_login.py`）→ `bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0` → 截图（服务器列表、登录框、二级密码；SlateInspector Screenshot 或 Check 输出）→ StopPIE → `lxj731_load_default.py` → `bash Tools/uepy.sh Tools/reset_view.py` → `py Tools/... Status`。
7. 报告 `Docs/reports/LXJ-733-textxy-drawing-semantics.md`；NEXT-SESSION 新节；`Saved/AgentScratch/lxj733_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj733_handoff.json`。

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
bash Tools/audit_tooling.sh
# RESULT: clean
py Tools/harvest_skill.py --check
# class register is up to date
py Tools/audit_data.py
# 末行 skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 输入 hash 漂移仍在）
```

## 覆盖范围与盲区

- 覆盖：登录 UI 三块面板静态文本与按钮文字的 textXY 绘制偏移由 RunPanelCheck 从 Slate `STextBlock::GetMargin()` 与 `UButtonSlot` 读回，与固定源解码值一致；widget 槽位几何、字号、颜色、阴影、对齐未动（既有断言继续覆盖）；PIE 截图目视。
- 盲区：字族仍是引擎默认（2002_EYA.ttf 缺，字形/字宽与原版不同，像素级文本位置不能与原件逐像素比对）；`list_ctrl` 字号/行色未验证；只验编辑器内 PIE，未重烤 Shipping/启动器读回；未跑 RunTests；不是原版运行时截图比对。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj733_handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/harvest_skill.py --check`（`up to date`）、`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/workflow/current.json` 的 `last_completed.commit`（开卡 `3e901f86`）；证据全文见 `Docs/reports/LXJ-733-textxy-drawing-semantics.md` 与 `Docs/NEXT-SESSION.md` 第 776 节。
- 改动：`Source/LingXuJie/LXJLoginWidget.cpp` +155 行（`LoginWidgetApplyTextXY`/`LoginWidgetApplyButtonTextXY` 落地 + `RunPanelCheck` 的 `CheckTextMargin`/`CheckButtonTextSlot` 读回）；`server_list_layout.json`、`second_password_layout.json` 补 `text_xy` 字段与盲区结论；`p4-ui-alignment.json` 重钉 3 个文件 sha256。
- 验收：Live Coding `succeeded`（PID 5652 不变）；PIE `login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`（second-password：`INFO live-state buttons=13`；server-list/connect-dialog 同 PASS）；`p4_ui_alignment.py --check` → `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 ... deviation_registered=3`；`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、`harvest_skill --check` up to date、`audit_data` 末行 `matches FIXED_PAYLOAD_17`。
- 偏差/风险：字族仍为引擎默认（缺 2002_EYA.ttf）、`list_ctrl` 表头/行字号行色未验、未烤 Shipping、未跑 RunTests；面板切换后立即调用 `login_panel_check.py` 可能复现 LXJ-732 live-state 瞬态 FAIL，重跑即 PASS。
