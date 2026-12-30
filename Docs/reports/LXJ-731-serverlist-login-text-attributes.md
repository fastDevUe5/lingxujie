# LXJ-731 服务器列表与登录对话框文字属性按固定源对齐

- 任务卡：`Docs/tasks/LXJ-731-serverlist-login-text-attributes.md`
- 基线提交：`35037f7c`（LXJ-730 handoff 指针）；开卡提交 `26dc9018`；工作提交见 `Docs/workflow/current.json`
- 结论：`ServerListDlg.bin` 与 `IDDlg.bin` 的字号、阴影、文字色、对齐已落到 `server_list_layout.json` 与 `LXJLoginWidget.cpp`，`RunPanelCheck` 读回断言全部通过；PIE `LOGIN_PANEL: PASS failures=0`，截图目视与固定源属性一致。

## 1. 固定源与引擎依据

| 项 | 固定源依据 | 值 |
| --- | --- | --- |
| 字号/阴影/对齐解析 | 研究区 `.scratch/lunaref_utf8/_Client_LUNA_interface_cScriptManager.cpp.txt`：`:2619` `fontIdx = 0` 缺省；`:2767-2768` `#FONTIDX`；`:2784-2786` `#TEXTXY`；`:2912-2913` `#SHADOW`；`:2987-2991` `#TEXTALIGN` 0/1/2 → left/right/center；`:3608` `wnd->SetFontIdx(fontIdx)` | `#FONTIDX 2` → 14 px = 10.5 pt；缺省 0 → 11 px = 8.25 pt；`#TEXTALIGN 2` → 居中；无 `#TEXTALIGN` → 左对齐 |
| 属性应用点 | 同 `cScriptManager.cpp`：`:3700-3709` `WT_STATIC`（`SetTextAlpha`/`SetTextXY`/`SetStaticText`/`SetAlign`/`SetFGColor`/`SetShadowTextXY`/`SetShadowColor`/`SetShadow`）；`:3730-3754` `WT_PUSHUPBUTTON`（`SetText` 三态色/`SetTextXY`/`SetTextAni`/`SetAlign`/阴影）；`:3832-3857` `WT_EDITBOX`（`SetAlign`/`SetSecret`/`SetActiveTextColor`/`SetNonactiveTextColor`/`SetReadOnly`/`SetCaretColor`/`SetTextOffset`）；`:3884-3891` `WT_LISTCTRL`（只有 `Init`/`InitListCtrl`/`InitListCtrlImage`/`SetOverImageScale`/`SetSelectOption`，**不应用文字属性**） | `$STATIC` 颜色/阴影直接作用于文本；按钮文字色由 `#BTNTEXT` 三态色提供；`WT_LISTCTRL` 字号/颜色来自 `cListCtrl` 默认，源码不在反编译集 |
| `ServerListDlg.bin` 标题 `服务器列表` | `Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt` 行 11–20：`#POINT 15 3 0 0`、`#FGCOLOR 255 255 255`、`#TEXT 471`、`#TEXTXY 0 0`、`#FONTIDX 2`、`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1`，无 `#TEXTALIGN` | 14 px + 阴影 (1,1)/(10,10,10) + 左对齐 + 白字 |
| `ServerListDlg.bin` 两个 `$BTN`（`SL_BTN_CONNECT` / `SL_BTN_EXIT`） | 同文件行 47–71：`#TEXTXY 0 4`、`#TEXTALIGN 2`、`#BTNTEXT 472 255 255 220 255 255 150 255 255 0`（连接）/`473 225 225 225 255 255 150 255 255 0`（退出），无 `#FONTIDX`、无 `#SHADOW` | 11 px、居中、无阴影、三态色保持原样 |
| `ServerListDlg.bin` `$LISTCTRL` | 同文件行 21–38：无 `#FONTIDX`/`#SHADOW`/`#FGCOLOR`/`#TEXTALIGN`（解析器对 `WT_LISTCTRL` 也不应用） | 盲区：现有 13 pt 表头/行字号与行色保持不变，未验证 |
| 登录对话框（`IDDlg.bin`）文字属性 | `Assets/UI/char_login/char_login_layout.json`（`title.font 2/14/10.5, shadow true, [1,1], align_name left, fg [255,255,255]`；labels/按钮/编辑框同文件）+ `Assets/UI/login_ui/login_ui_layout.json` + `Assets/UI/login_ui/IDDlg_N3.decoded.txt`（出自 `Docs/CREATION-SCENE-RESEARCH.md` 节 51 / 行 2237 起） | 标题 14 px 带阴影白字左对齐；账号/密码/保存账号 11 px 白字无阴影；顶部/底部按钮 11 px 居中无阴影；编辑框文字色白 |

## 2. 实现

### 2.1 `Source/LingXuJie/LXJLoginWidget.cpp`

- `BuildServerList` 标题（L810–815）：`LoginWidgetMakeText(..., LoginWidgetScriptWhite, LoginWidgetFontPointsFromPx(14), FName("ServerListTitleText"))`，保留 `LoginWidgetApplyScriptShadow(Title)`、Left、白字（原为裸 15 pt）；注释写明固定源 `#FONTIDX 2` / `#SHADOW` / `#FGCOLOR` / 无 `#TEXTALIGN`。
- 表头 `HeaderText`（L830–835）：仅补盲区注释，13 pt 不变。
- 按钮 `ConnectButton`（L887–891）、`ExitButton`（L902–906）：字号从 12 改 `LoginWidgetFontPointsFromPx(11)`；保留 Center（`LoginWidgetMakeButton`）、`ApplyButtonTextStyle` 三态色、无阴影；注释写明固定源缺省 `#FONTIDX 0`、`#TEXTALIGN 2`、`#SHADOW` 缺省 false。
- `RunPanelCheck`（L1135 起）：
  - 新增 `CheckTextColor` lambda（L1257 起）：用官方 `UTextBlock::GetColorAndOpacity().GetSpecifiedColor()`（`UMG/Public/Components/TextBlock.h`）读回 UMG 文本颜色，与 `LoginWidgetScriptColor(R,G,B)` 比，容差 0.002。
  - 登录对话框（L1257–1290）：`LoginTitle` 阴影 true + 颜色白；`LoginIdLabel`/`LoginPasswordLabel`/`LoginSaveAccountText` 颜色白；`LoginIdLabel`/`LoginPasswordLabel`/`LoginSaveAccountText`/`LoginButtonText`/`CancelButtonText`/`SiteButtonText`/`RegisterButtonText` 阴影 false；四个按钮文字 `Justify Center`（`CheckTextJustify` 读 `UTextLayoutWidget::Justification`）。
  - 编辑框（L1370–1382）：`GetWidgetStyle().ForegroundColor` / `FocusedForegroundColor` 均为白（对应 `SetActiveTextColor` / `SetNonactiveTextColor`）。
  - 服务器列表（L1542–1558）：`ServerListTitleText` 10.5 pt + Left + 阴影 true + 白；`ServerConnectText` / `ServerExitText` 8.25 pt + Center + 阴影 false。
  - 以上断言全部通过，未发现登录对话框现有实现与固定源不符，`char_login_layout.json` / `login_ui_layout.json` 未改。

### 2.2 `Assets/UI/login_ui/server_list_layout.json`

- `dialog.title`：改 `{"text":"服务器列表","text_id":471,"point":[15,3,0,0],"align":null,"align_name":"left","text_xy":[0,0],"fg_color":[255,255,255],"font":2,"font_px":14,"font_pt":10.5,"shadow":true,"shadow_color":[10,10,10],"shadow_xy":[1,1]}`（删旧 `font_index`、旧字符串 `align` 改为 null + `align_name`）。
- `dialog.buttons[connect|exit]`：各加 `"align_name":"center"`, `"font":0`, `"font_px":11`, `"font_pt":8.25`, `"shadow":false`, `"shadow_color":[10,10,10]`, `"shadow_xy":[0,0]`；既有 `text_align:2`、`text_xy:[0,4]`、`text_color_rgb` 与 atlas 不动。
- `source.blind_spots_lxj731`：记录 `list_ctrl` 表头/行字体颜色无固定源、`#TEXTXY` 绘制语义未查明。
- 无生成器（`second_password_layout.json` 同例），手改并由 P4 账本 sha256 钉住。

## 3. P4 账本与日志门禁

- `Assets/OriginalClient/manifests/p4-ui-alignment.json`：`Source/LingXuJie/LXJLoginWidget.cpp` 3 处 sha256 `365d0173caea…` → `8ff5b028cb03c2cf9770cf1ee14dc857540c0b303ec91df30165cb68a82e6e63`；`Assets/UI/login_ui/server_list_layout.json` sha256 `35f668e54eed…` → `f8011350f652be5e0a5f823e6fb5bb039081116a456bdd01010a688de85a2ff3`。
- `Assets/Map/log_allowlist.json`：新增 1 条（`pattern`: `SlateInspectorToolset: Could not resolve ref 'w19'`, `recorded`: 2026-12-30, `count`: 1）。原因：本轮第一次 Snapshot 复用了上一会话遗留的控件引用 `w19`；该工具集引用按每次快照分配、跨会话/PIE 重启失效，同一工具改用 `{"ref":""}` 立即取到全部窗口。属操作失误，不是产品缺陷，带数量上限记录。

## 4. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded` | `Live coding succeeded`（编辑器 PID 5652 不变） |
| PIE（`L_Login`）`bash Tools/uepy.sh Tools/login_panel_check.py` | `LOGIN_PANEL: PASS failures=0` | `LOGIN_PANEL: PASS failures=0`（含新增文本色/字号/阴影/对齐读回断言） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`；`login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered` |
| PIE 截图 | 面板文字属性与固定源一致 | `Saved/AgentScratch/lxj731_shot_server.png`（1442×932）、`lxj731_shot_login.png`；2× 裁切 `Saved/AgentScratch/lxj731_server_panel_2x.png`（640×880）、`lxj731_login_panel_2x.png`（530×420）；目视服务器列表标题带阴影、表头「服务器名称」居中、行 1 黄色 / 2–4 白色、连接/退出白字居中无阴影；登录框标题「连接」白字带阴影、账号/密码右对齐白字、保存账号白字、游戏官网/账号注册/登录/取消文字居中（取消禁用灰） |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（白名单新增 1 条后） |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready` |
| `py Tools/harvest_skill.py --check` | up to date | `class register is up to date` |
| `py Tools/audit_data.py` | 无新增问题 | `skill doc : matches FIXED_PAYLOAD_17`；既有 `PROBLEM : 1 input file hashes differ from the ledger`（BLK-001，研究区 `Docs/replica-manifest.json` 输入 hash 漂移，非本卡引入） |

PIE 操作链：`Saved/AgentScratch/lxj731_load_login.py`（`LXJ731 LOAD_LOGIN True`）→ StartPIE → `login_panel_check.py` PASS → SlateInspector `Snapshot {"ref":""}` 取 PIE 浮窗 `w22` → Screenshot 服务器列表 → `Click {"ref":"b150"}`（连接）打开登录框 → Snapshot → Screenshot 登录框 → `StopPIE` → `Saved/AgentScratch/lxj731_load_default.py`（`LXJ731 LOAD_DEFAULT True` 回 `/Game/Maps/L_ReplicaMap17`）→ `bash Tools/uepy.sh Tools/reset_view.py`；`Tools/Status.ps1`：编辑器 5652 运行、MCP 8000 listening、guard healthy、关卡 287 actors、相机 `8950, -6200, 3900 yaw 0 pitch -2.0 default view: yes`、`windows: none`。

## 5. 覆盖范围与盲区

- 覆盖：服务器列表标题/表头/按钮与登录对话框标题/标签/按钮/编辑框的 UMG `GetFont().Size`、`Justification`、阴影 offset/颜色、`GetColorAndOpacity()`、`FEditableTextBoxStyle` 前景色由 `RunPanelCheck` 读回；`server_list_layout.json` 字段逐项对照固定源；P4 账本 sha256 重钉后 PASS；PIE 截图 2× 目视。
- 盲区：字族仍是引擎默认（`2002_EYA` 字族缺，字形与原件不同）；`#TEXTXY`（如按钮 `0 4`、标题 `0 0`）绘制语义未应用，只记录字段；`list_ctrl` 表头/行字号（13 pt）与行色无固定源证据，未加断言、未验证；读回的是控件属性而非像素测量；只验编辑器内 PIE，未重烤 Shipping / 启动器读回；未跑 `RunTests`；`server_list_layout.json` 无生成器守护（手改，靠 P4 账本钉住）。
- 偏差申报：① 任务卡「允许修改」未列 `Assets/Map/log_allowlist.json`，实际为收口日志门禁新增 1 条带原因与 `count:1` 上限的条目（见上节）；② 任务卡第 4 步称重钉时按实际改动同步重钉（本轮即 `LXJLoginWidget.cpp` 与 `server_list_layout.json` 两文件）。
