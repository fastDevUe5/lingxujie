# 任务卡：LXJ-731（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`35037f7c`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把 ServerListDlg.bin（固定源，解码文本 `Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt`）原本漏记的绘制属性写进 `Assets/UI/login_ui/server_list_layout.json`，并让 UMG 的文字属性与固定源一致、由 RunPanelCheck 读回：
① `dialog.title`（`$STATIC`：`#TEXTXY 0 0`、`#FGCOLOR 255 255 255`、无 `#TEXTALIGN` → `align` null / `align_name` "left"、`#FONTIDX 2` → `font` 2 / `font_px` 14 / `font_pt` 10.5、`#SHADOW 1` / `shadow_color` [10,10,10] / `shadow_xy` [1,1]）补全字段，并删除旧字段 `font_index`（与 `char_login_layout.json` / `login_ui_layout.json` / `second_password_layout.json` 的 `font`/`font_px`/`font_pt` 命名统一）。
② `dialog.buttons[connect|exit]`：无 `#FONTIDX` → `font` 0 / `font_px` 11 / `font_pt` 8.25；`#TEXTALIGN 2` 补 `align_name` "center"（`text_align` 2、`text_xy` [0,4] 已有）；无 `#SHADOW` → `shadow` false / `shadow_color` [10,10,10] / `shadow_xy` [0,0]；保留既有 `text_color_rgb` 三态色字段名。
③ `BuildServerList`：标题字号从裸 15 改 `LoginWidgetFontPointsFromPx(14)`（= 10.5 pt），保留已有阴影 (1,1)/(10,10,10)、Left、白色；两个按钮字号从 12 改 `LoginWidgetFontPointsFromPx(11)`（= 8.25 pt），保留 Center、UseForeground 三态色、无阴影。表头/行文字（现状 13 pt）**不动**，与 `list_ctrl` 字体/颜色一起登记为盲区（`cScriptManager` `WT_LISTCTRL` 不应用文字属性，`cListCtrl` 源码不在研究区反编译集）。
④ `RunPanelCheck` 增读回断言：服务器列表标题 font 10.5 pt + 阴影 (1,1)/(10,10,10) + Left + 文本色白；Connect/Exit 按钮 Label font 8.25 pt + Justify Center + 无阴影；登录对话框（`char_login_layout.json` / `login_ui_layout.json` 已有字段）标题 font 10.5 pt + 阴影 + Left + 白，账号/密码/保存账号标签 8.25 pt + 无阴影 + 白，编辑框文本色白 + 字体 8.25 pt（如可读回字体），底部/顶部按钮 Label 8.25 pt + Justify Center + 无阴影。读回若发现实现与固定源不符，按固定源修正（仅限文字色/字号/阴影/对齐），并在报告记录改前改后。
⑤ `Assets/OriginalClient/manifests/p4-ui-alignment.json` 重钉 `Source/LingXuJie/LXJLoginWidget.cpp`（login_dialog/server_list/second_password 三处）与 `server_list_layout.json` 的 sha256；门禁 PASS。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 773 节
- 固定源解码：`Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt`（`$STATIC` 标题、两个 `$BTN`、`$LISTCTRL`）
- 研究区 `.scratch/lunaref_utf8/_Client_LUNA_interface_cScriptManager.cpp.txt`：行 2619（`fontIdx = 0` 缺省）、行 2767-2768（`#FONTIDX`）、行 2784-2786（`#TEXTXY`）、行 2912-2913（`#SHADOW`）、行 2987-2991（`#TEXTALIGN` 0/1/2 → TXT_LEFT/TXT_RIGHT/TXT_CENTER）、行 3608（`wnd->SetFontIdx(fontIdx)`）、行 3700-3709（WT_STATIC）、行 3730-3754（WT_PUSHUPBUTTON）、行 3832-3857（WT_EDITBOX）、行 3884-3891（WT_LISTCTRL）
- 工程：`Source/LingXuJie/LXJLoginWidget.cpp`（`BuildServerList` 在 L769 起；`RunPanelCheck` 在 L1135 起）、`Assets/UI/login_ui/server_list_layout.json`、`Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`、参考卡 `Docs/tasks/LXJ-730-numberpad-text-attributes.md`

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（`BuildServerList` 字号调用、注释、`RunPanelCheck` 断言；不新增 UPROPERTY/UFUNCTION/UCLASS 成员）
- `Assets/UI/login_ui/server_list_layout.json`（只增文字属性字段、删 `title.font_index`、补盲区说明；几何/atlas/文案/行色不动）
- `Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`（仅当读回断言发现与固定源不符时补/改文字色/字号/阴影/对齐字段；无发现则不动）
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`（只重钉上述文件的 sha256）
- `Docs/reports/LXJ-731-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、`Saved/AgentScratch/`（临时脚本/截图）

## 禁止

- 不改登录对话框/二级密码现有几何、atlas、文案、三态色；不改 `list_ctrl` 表头/行字号 13 与行色（盲区，未有固定源证据不得臆定为 11 px）。
- 不新增 2002_EYA 字族；不应用 `#TEXTXY` 绘制语义（`cStatic`/`cButton` Render 不在反编译集，先只记录字段）；不改 `server_list_layout.json` 之外的布局文件几何。
- 不重启编辑器（改 C++ 走 `Tools/live_compile.ps1`）；不重烤 Shipping；不跑 RunTests；不删改测试与门禁阈值。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 批量资产规则：本卡不涉及资产导入/保存。

## 执行步骤

1. 写本卡（`in_progress`）、更新 `Docs/workflow/current.json`（`status` `in_progress` + `next_task{id,file,objective}`）并单独提交开卡。
2. `server_list_layout.json`：`dialog.title` 改为 `{"text": "服务器列表", "text_id": 471, "point": [15, 3, 0, 0], "align": null, "align_name": "left", "text_xy": [0, 0], "fg_color": [255, 255, 255], "font": 2, "font_px": 14, "font_pt": 10.5, "shadow": true, "shadow_color": [10, 10, 10], "shadow_xy": [1, 1]}`；两个按钮各加 `"align_name": "center"`, `"font": 0`, `"font_px": 11`, `"font_pt": 8.25`, `"shadow": false`, `"shadow_color": [10, 10, 10]`, `"shadow_xy": [0, 0]`；`source` 内加 `blind_spots_lxj731` 记录 `list_ctrl` 字体/颜色/表头行字号与 `#TEXTXY` 语义未查明。
3. `LXJLoginWidget.cpp`：`BuildServerList` 标题 `LoginWidgetMakeText(..., LoginWidgetFontPointsFromPx(14), ...)`、按钮 `LoginWidgetMakeButton(..., LoginWidgetFontPointsFromPx(11), ...)`；补注释（固定源 #FONTIDX 2/#FONTIDX 缺省 0、#SHADOW、#TEXTALIGN 2）；`RunPanelCheck` 增上述读回断言（复用 `CheckFontPoints` / `CheckTextJustify` / `CheckShadow`，新增 `CheckTextColor` 白/三态色读取；`UTextBlock::GetColorAndOpacity()`）。若登录对话框文字属性与固定源不符，按固定源修正对应 `LoginWidgetMake*` 调用并记录。
4. `Saved/AgentScratch/` 临时脚本重钉 `p4-ui-alignment.json` 里 `Source/LingXuJie/LXJLoginWidget.cpp`（3 处）与 `Assets/UI/login_ui/server_list_layout.json`（如有其它源文件改动也一并重钉）的 sha256；`py Tools/original_import/p4_ui_alignment.py --check` → PASS。
5. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`；PIE 载 `L_Login`（`Saved/AgentScratch/lxj730_pie_args.json` 模式，先 StopPIE/载关卡命令参照第 773 节），`bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；SlateInspector 截图服务器列表与登录框（2× 裁切）；StopPIE → 载 `L_ReplicaMap17` → `bash Tools/uepy.sh Tools/reset_view.py`；`powershell -ExecutionPolicy Bypass -File Tools/Status.ps1` 相机默认 yes、windows none。
6. 报告 `Docs/reports/LXJ-731-serverlist-login-text-attributes.md`；NEXT-SESSION 新节；`Saved/AgentScratch/lxj731_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj731_handoff.json`。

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

- 覆盖：UMG 挂载后服务器列表标题/按钮与登录对话框文字的 `GetFont().Size`、`Justification`、阴影 offset/颜色、`GetColorAndOpacity()` 由 RunPanelCheck 读回；布局 JSON 字段与固定源解码文本一致；P4 账本 sha256 重钉后 PASS；PIE 截图目视。
- 盲区：字族仍为引擎默认（2002_EYA 缺，字形与原件不同）；`#TEXTXY` 文字偏移语义未应用；`cListCtrl` 表头/行字号与颜色（源码不在反编译集）保持 13 pt 未验证；只验编辑器内 PIE，未重烤 Shipping/启动器读回；未跑 RunTests；读回的是控件属性，不是像素测量。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj731_handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/harvest_skill.py --check`（`up to date`）、`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`server_list_layout.json` 补全 `ServerListDlg.bin` 标题/按钮文字属性（`font/font_px/font_pt/shadow*/fg_color/align_name/text_xy`）；`BuildServerList` 标题 15→10.5 pt、按钮 12→8.25 pt；`RunPanelCheck` 增 `CheckTextColor` 与服务器列表/登录框文字色、字号、阴影、对齐读回断言；报告 `Docs/reports/LXJ-731-serverlist-login-text-attributes.md`，证据见 NEXT-SESSION 第 774 节。
- 验收：`Live coding succeeded` → `LOGIN_PANEL: PASS failures=0` → `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 deviation_registered=3` → `log_scan RESULT: 0` → `PREFLIGHT: ready`。
- 偏差：`Assets/Map/log_allowlist.json` 增 1 条（本轮跨会话复用旧 Slate ref `w19` 的操作失误，`count:1`）；`char_login_layout.json` / `login_ui_layout.json` 无需改；字族（2002_EYA）、`#TEXTXY` 语义、`list_ctrl` 13 pt 表头/行字号与颜色、Shipping 重烤与 RunTests 仍为盲区。
