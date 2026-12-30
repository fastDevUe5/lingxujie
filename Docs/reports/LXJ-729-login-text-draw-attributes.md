# LXJ-729 登录文字绘制属性（#TEXTXY / #TEXTALIGN / #FGCOLOR / #TEXTCOLOR / #SHADOW*）与标题阴影

- 任务卡：`Docs/tasks/LXJ-729-login-text-draw-attributes.md`
- 基线提交：`3f06ff17`（LXJ-728 handoff 指针）；开卡提交 `c7872a01`；工作提交见文末 / `current.json`
- 结论：两份登录布局生成器把固定源脚本里的文字绘制属性写进布局 JSON（缺省值按 `cScriptManager.cpp:2574-2648` 初值），重跑生成器不再丢失；`LXJLoginWidget.cpp` 的 `LoginWidgetMakeText` 不再默认加阴影，只有 `#SHADOW 1` 的两处标题（登录对话框标题「连接」、服务器列表标题「服务器列表」）保留阴影，颜色 `10/255`、偏移 `(1,1)`，其余文字无阴影；Live Coding 成功、PIE 截图与读回断言均 PASS。

## 1. 固定源与引擎依据

| 项 | 固定源依据 | 值 |
| --- | --- | --- |
| 解析初值 | 研究区 `.scratch/lunaref_utf8/_Client_LUNA_interface_cScriptManager.cpp.txt` 2574-2648 | `active/nonactiveTextColor={0,0,0}`、`fgColor={0,0,0}`、`textXY={5,6}`（:2618）、`nTextAlign=TXT_LEFT\|TXT_TOP`（:2626）、`shadowTextX/Y=0`（:2645-2646）、`dwShadowColor={10,10,10}`（:2647）、`bShadow=FALSE`（:2648） |
| 位标志 | `_Client_LUNA_interface_cWindowDef.h.txt:105-109` | `TXT_LEFT=1`、`TXT_RIGHT=2`、`TXT_CENTER=4`、`TXT_TOP=128`、`TXT_BOTTOM=256` |
| 解析器 | 同 `cScriptManager.cpp` | `#TEXTXY` :2784-2786、`#TEXTCOLOR` :2854-2860（active RGB + nonactive RGB）、`#FGCOLOR` :2866-2869、`#SHADOW` :2912-2913、`#SHADOWCOLOR` :2915-2918、`#SHADOWTEXTXY` :2920-2922、`#TEXTALIGN` :2987-2991（0→left / 1→right / 2→center） |
| 应用点 | 同 `cScriptManager.cpp` | `WT_STATIC` :3711-3715（textXY / align / fgColor / shadow*）；`WT_PUSHUPBUTTON` :3754-3759（textXY / align / shadow*）；`WT_CHECKBOX` :3812-3823（仅 fgColor）；`WT_EDITBOX` :3836-3851（align、active/nonactive 文字色，无 textXY / shadow*） |
| CN2025 `IDDlg` 标题 | `Assets/UI/char_login/IDDlg.decoded.txt:19-21` | `#TEXTXY 0 0`、`#FGCOLOR 255 255 255`、`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1` |
| CN2025 `IDDlg` 标签/编辑框/按钮 | 同 `IDDlg.decoded.txt` | 标签 `#TEXTALIGN 1`、无 `#TEXTXY/#SHADOW`；编辑框 `#TEXTCOLOR` 6 数（active+nonactive 均 255）；按钮 `#TEXTXY 11 4` / `16 4`、`#TEXTALIGN 2`、无 `#SHADOW` |
| N3 `IDDlg_N3` | `Assets/UI/login_ui/IDDlg_N3.decoded.txt` | 标题同 `#SHADOW 1 #SHADOWCOLOR 10 10 10 #SHADOWTEXTXY 1 1`；标签/按钮/复选标签无 `#SHADOW`；顶部按钮 `#TEXTXY 0 4`、`#TEXTALIGN 2`；底部按钮 `#TEXTXY 16 4` / `11 4`、`#TEXTALIGN 2`；复选标签 `$STATIC #TEXT 1698` 无 `#TEXTALIGN` |
| `ServerListDlg.bin` 标题 | `Saved/AgentScratch/lxj729_decode_check.py` 实测（研究区 `mhfile_codec.decode_record`） | 行 20-22 `#TEXTXY 0 0`、`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1`；按钮 行 54-55 / 71-72 `#TEXTXY 0 4`、`#TEXTALIGN 2` |
| `NumberPad.bin` | 同一实测脚本 | 只有 `#TEXTXY 0 0`，无 `#SHADOW` |

## 2. 实现

### 2.1 `Tools/prepare_login_ui.py`（CN2025 `IDDlg`）

- 新增 `TEXT_ALIGN_NAMES = {0:"left",1:"right",2:"center"}`、`text_align_name(body)`（未登记值直接 `SystemExit`）、`text_xy_fields(body)`（缺省 `[5,6]`）、`shadow_fields(body)`（`#SHADOW n` 真/假，缺省 false；`shadow_color` 缺省 `[10,10,10]`；`shadow_xy` 缺省 `[0,0]`）、`color_or_default(body, tag, default)`。
- `parse_layout`：statics 增 `align_name` / `text_xy` / `fg_color` 与 `shadow/shadow_color/shadow_xy`（经 `entry.update(shadow_fields(body))`，键序排在 font 三字段之后）；editboxes 增 `text_color_nonactive`（`#TEXTCOLOR` 后 3 数，缺省 `[0,0,0]`；`text_color` 无值时由 `None` 改为 `[0,0,0]`，与初值一致）、`align` 原始 int、`align_name`；buttons 增 `align_name`、`shadow/shadow_color/shadow_xy`（保留原有 `text_xy` / `text_align` / `text_color*`）。

### 2.2 `Tools/prepare_login_ui_n3.py`（N3 `IDDlg_N3`）

- 新增 `_int_list` / `_raw_align` / `_align_name` / `_text_xy` / `_color` / `_shadow_fields`、`static_draw(body)`（align + align_name + text_xy + fg_color）、`editbox_draw(body)`（text_color + text_color_nonactive + align + align_name）、`static_block(script_text, text_id)`、`control_block(script_text, marker, control_id)`（按 `$STATIC #TEXT <id>` / `$<marker> #ID <id>` 取块体）。
- `build()` 用脚本块给 title/labels/editboxes/bottom_buttons/top_buttons 填新字段；`checkbox` 块增 `fg_color`（复选框自身 `#FGCOLOR`，缺省 `[0,0,0]`）与标签文字字段 `text_align` / `text_align_name` / `text_xy` / `text_fg_color` / `text_shadow` / `text_shadow_color` / `text_shadow_xy`（全部取自复选标签 `$STATIC #TEXT 1698`；复选框控件自身没有 shadow 字段，符合 `WT_CHECKBOX` 分支不调用 `SetShadow*`）。
- 新增断言：N3 标题 `#SHADOW 1 / 10 10 10 / 1 1` 必须成立；顶部两按钮、四个按钮（顶部+底部）、STATIC 23/24/1698 的 `#SHADOW` 缺省值必须为 false/10,10,10/0,0；偏离直接 `SystemExit`。

### 2.3 `Source/LingXuJie/LXJLoginWidget.cpp`

- `LoginWidgetMakeText`（L183 起）删去原有 `SetShadowOffset(FVector2D(1,1))` 与 `SetShadowColorAndOpacity(FLinearColor(0.04f,0.04f,0.04f,1.f))`（原实现等于给所有文字加阴影，与固定源 `bShadow` 缺省 FALSE 不符）。
- 新增 `void LoginWidgetApplyScriptShadow(UTextBlock* Block)`（L200 起，注释引用 `cScriptManager.cpp:2648` 缺省与 `:3711-3715` 的 `#SHADOW` 应用点，以及 `:3754-3759` 按钮分支不设阴影），设 `SetShadowOffset(FVector2D(1.f,1.f))` 与 `SetShadowColorAndOpacity(FLinearColor(10.f/255.f, 10.f/255.f, 10.f/255.f, 1.f))`。
- 仅登录对话框标题（`BuildLoginDialog`，L625 对 `LoginWidgetMakeText(WidgetTree, TEXT("连接"), ...)` 的 `Title` 调用）与服务器列表标题（`BuildServerList`，L792 对 `TEXT("服务器列表")` 的 `Title` 调用）调用 `LoginWidgetApplyScriptShadow`。
- 官方机制：文字阴影走 `UTextBlock::SetShadowOffset` / `SetShadowColorAndOpacity`（UMG `TextBlock.h`，LXJ-727 已证实其通过 `UTextLayoutWidget` 的 ShadowOffset/ShadowColorAndOpacity 属性生效）；未新增自绘、未改几何 / 字号 / 文字 / 按钮样式。

## 3. 布局 JSON 与 P4 账本

- `Assets/UI/char_login/char_login_layout.json`：title + `align_name:"left"` / `text_xy:[0,0]` / `fg_color:[255,255,255]` / `shadow:true` / `shadow_color:[10,10,10]` / `shadow_xy:[1,1]`；labels + `align_name:"right"` / `text_xy:[5,6]`（缺省）/ `fg_color:[255,255,255]` / `shadow:false` / `[10,10,10]` / `[0,0]`；editboxes + `text_color_nonactive:[255,255,255]` / `align:null` / `align_name:"left"`；buttons + `align_name:"center"` / `shadow:false` / `[10,10,10]` / `[0,0]`。
- `Assets/UI/login_ui/login_ui_layout.json`：title + 同登录标题（`shadow:true`）；labels + `align_name:"right"`、`shadow:false`；editboxes + `text_color_nonactive`、`align_name:"left"`；bottom_buttons（MT_OKBTN/MT_ENDBTN）+ `text_xy` / `text_align:2` / `align_name:"center"` / shadow 缺省；top_buttons（MT_BTN_SITE/MT_BTN_REGIST）+ `text_xy:[0,4]` / `text_align:2` / `align_name:"center"` / shadow 缺省；checkbox + `fg_color` / `text_align:null` / `text_align_name:"left"` / `text_xy:[5,6]` / `text_fg_color:[255,255,255]` / `text_shadow:false` / `text_shadow_color:[10,10,10]` / `text_shadow_xy:[0,0]`。
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`：`char_login_layout.json` → `c2d0887f4775357e48fe59658b64a573716dc197a0f948cb77c6e82a5635a2f8`、`login_ui_layout.json` → `07b8a80e4078a679684247bd3869af1fbdc6e2777c7708beebc307da1b0d89d4`、`Source/LingXuJie/LXJLoginWidget.cpp` 3 处（login_dialog/server_list/second_password）`7f630214…` → `fa4eb7d16d4c8cdf074fd362b852d7b93548f3f9f96f40175a28f2ef9f7e9984`。
- **偏差申报**：本卡「允许修改」写的是 `Tools/original_import/p4_ui_alignment.py`（只改这两个 JSON 的钉），但 p4 账本的源钉实际存放在 `Assets/OriginalClient/manifests/p4-ui-alignment.json`；C++ 改动后该账本的 `LXJLoginWidget.cpp` 3 处 sha256 也一起重钉（否则 `p4_ui_alignment.py --check` 因源 hash 不符 FAIL）。未改 `Tools/original_import/p4_ui_alignment.py` 本身；重钉只改值，不改计数/判定。

## 4. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `py Tools/prepare_login_ui.py --check` | `CHAR_LOGIN_UI_PREPARE: PASS (...)` | `CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)` |
| `py Tools/prepare_login_ui_n3.py --check` | `LOGIN_UI_N3_PREPARE: PASS (...)` | `LOGIN_UI_N3_PREPARE: PASS (IDDlg_N3 196x150 labels y32/60 edit y31/59 top-buttons 2 (游戏官网/账号注册) checkbox 16x16 @(24,86) text 1698 保存账号; T_LoginCheckbox 18x36; T_AgeBadge 94x119)`（控制台中文按 GBK 乱码显示，文件字节一致） |
| 不带 `--check` 重跑两个生成器 | 无新增改动 | 重跑后 `git status --short` 仍只有 6 个已改文件（生成器输出稳定，布局 JSON 无额外变化） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3` | 重钉后 `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`；`login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered` |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded` | `LogLiveCoding: Display: Live coding succeeded`（编辑器 PID 5652 不变；19:30:33） |
| PIE（`L_Login`）`bash Tools/uepy.sh Tools/login_panel_check.py` | `LOGIN_PANEL: PASS failures=0` | `LOGIN_PANEL: PASS failures=0`（日志 19:31:25；读回断言通过） |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（19:52） |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready` |
| `py Tools/harvest_skill.py --check` | up to date | `class register is up to date` |
| `py Tools/audit_data.py` | `skill doc : matches FIXED_PAYLOAD_17` | `outputs 115/115`、`skill doc : matches FIXED_PAYLOAD_17`；`inputs: 10/11 match` 与 `PROBLEM: 1 input file hashes differ from the ledger`（既有 BLK-001 研究区 `Docs/replica-manifest.json` 尺寸/sha 漂移，本卡未改该文件、非本卡引入，历节已登记） |

**PIE 截图**（SlateInspector `Screenshot`/`Snapshot`/`Click`，PIE 浮窗 `w16`）：
- 服务器列表态 `Saved/Screenshots/LXJ729_pie_server_list.png`（1442×932，标题「服务器列表」仍带 1px 深色右下阴影；表头「服务器名称」、行号/服务器名、按钮文字无阴影）。
- 点 `连接`（ref `b115`）后登录对话框态 `Saved/Screenshots/LXJ729_pie_login_dialog.png`（1442×932）；2× 裁切 `Saved/AgentScratch/lxj729_login_panel_2x.png`（480×340）与 `Saved/AgentScratch/lxj729_serverlist_panel_2x.png`（560×470）用于目视对照：标题「连接」保留细深色阴影，账号/密码标签、保存账号文字、登录/取消按钮文字、顶部两按钮文字均无阴影；与 `Docs/reference/login_flow/02_login_dialog.png` 对照阴影特征一致。
- 收尾：`StopPIE` → `LXJ726 LOAD_DEFAULT True`（回到 `/Game/Maps/L_ReplicaMap17`，保证 PIE 停在登录画面不影响下一块）→ `python Tools/reset_view.py`（`VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`）；`Tools\Status.ps1`：editor pid 5652、`camera default view: yes`、`windows: none`。

## 5. 覆盖范围与盲区

- 覆盖：两份布局 JSON 的全部文字绘制字段由固定源脚本可复算且 `--check` 字节一致（含缺省值与 `#SHADOW` 断言）；C++ 文字阴影只作用于两处 `#SHADOW 1` 标题、颜色 `10/255`、偏移 `(1,1)`；Live Coding 编译成功；PIE 读回断言 `LOGIN_PANEL: PASS failures=0`；PIE 截图两态可见阴影差异；P4 账本重钉后 `p4_ui_alignment.py --check` PASS。
- 盲区：
  1. `#TEXTXY` 的文字偏移仍未应用到 Slate 位置（固定在 `cStatic`/`cButton` 的 `Render` 不在研究区反编译集内，语义未查明；本卡只数据化）；
  2. 字族 `2002_EYA.ttf` 仍缺（另卡）；
  3. `ServerListDlg.bin` 的 `#SHADOW` 只数据化在 `Saved/AgentScratch/lxj729_decode_check.py` 实测，未写进生成器（ServerList 生成器本卡未列入范围）；`NumberPad.bin` 同；
  4. 未做真实悬停/按下三态渲染像素验证（沿用 LXJ-727 盲区）；
  5. 只验编辑器内 PIE；未重烤 Shipping、未启动器读回；未跑 `RunTests`（编辑器占用 DLL，需 owner 同意关编辑器）；
  6. `audit_data.py` 的 1 个输入 hash 差异为既有 BLK-001（`Docs/replica-manifest.json`），非本卡范围。
