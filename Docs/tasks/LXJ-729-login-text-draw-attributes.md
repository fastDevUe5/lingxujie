# 任务卡：LXJ-729（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`3f06ff17`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把登录对话框与顶部按钮/复选框的固定源**文字绘制属性**数据化，并让 C++ 的文字阴影与固定源一致：

① 两份生成器把脚本里的文字绘制属性写进布局 JSON（缺省值按 `cScriptManager.cpp` 解析初值）：
- 通用：`text_xy`（`#TEXTXY`，缺省 `[5,6]`）、`align_name`（`#TEXTALIGN`：0 `left`／1 `right`／2 `center`，缺省 `left`＝`TXT_LEFT|TXT_TOP`）。
- STATIC（`#FGCOLOR` 缺省 `[0,0,0]`；`#SHADOW` 缺省 false、`#SHADOWCOLOR` 缺省 `[10,10,10]`、`#SHADOWTEXTXY` 缺省 `[0,0]`）：`fg_color`、`shadow`、`shadow_color`、`shadow_xy`。
- EDITBOX：`text_color_nonactive`（`#TEXTCOLOR` 后 3 数；前 3 数已在 `text_color`）＋通用字段（脚本均无覆盖 → 缺省）。
- BTN：已有 `text_xy`/`text_align`/`text_color`/`text_color_three_state`，补 `align_name`、`shadow`、`shadow_color`、`shadow_xy`。
- N3 CHECKBOX：补 `fg_color`、`text_xy`、`align_name`；**不写 shadow 字段**（固定源 `WT_CHECKBOX` 分支 3812-3823 不调用 `SetShadow*`）。

② `Source/LingXuJie/LXJLoginWidget.cpp`：`LoginWidgetMakeText` 默认**不设阴影**（固定源缺省 `bShadow=FALSE`），只有显式 `#SHADOW 1` 的标题保留阴影，颜色精确 `10/255`、偏移 `(1,1)`：
- 登录对话框标题（`IDDlg.decoded.txt:19-21` `#SHADOW 1 #SHADOWCOLOR 10 10 10 #SHADOWTEXTXY 1 1`）；
- 服务器列表标题（`ServerListDlg.bin` 行 20-22 同值，`Saved/AgentScratch/lxj729_decode_check.py` 实测）；
- 其余文字（labels、两个字输入框文字、登录/取消/顶部两按钮文字、checkbox 标签、服务器列表行/表头/按钮、NumberPad 全部文字）无阴影（`NumberPad.bin` 无 `#SHADOW`，实测同上）。

验收：两份 `--check` PASS；重跑两生成器后 `git diff` 为空；`p4_ui_alignment.py --check` PASS（重钉后计数不变）；`live_compile.ps1` `Live coding succeeded`；PIE 登录画面截图确认标题仍有 1px 深色阴影、其余文字无阴影；`audit_tooling.sh` `RESULT: clean`；`log_scan.sh` `RESULT: 0`；`preflight.py` `PREFLIGHT: ready`。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 771 节（最新）
- `Docs/reports/LXJ-727-login-text-attributes.md`、`Docs/reports/LXJ-728-login-layout-generator-fields.md`
- `Tools/prepare_login_ui.py`、`Tools/prepare_login_ui_n3.py`
- `Source/LingXuJie/LXJLoginWidget.cpp`（`LoginWidgetMakeText` 183-196、`BuildLoginDialog` 560-734、`BuildServerList` 736-880）
- 研究区 `.scratch/lunaref_utf8/_Client_LUNA_interface_cScriptManager.cpp.txt`：缺省 2576-2652、`#TEXTXY` 2784-2790、`#TEXTCOLOR` 2855-2862、`#SHADOW*` 2910-2925、`#TEXTALIGN` 2987-2991、应用点 3689-3709 / 3737-3753 / 3812-3837；`_Client_LUNA_interface_cWindowDef.h.txt:105-109`
- `Assets/UI/char_login/IDDlg.decoded.txt`、`Assets/UI/login_ui/IDDlg_N3.decoded.txt`

## 允许修改

- `Tools/prepare_login_ui.py`、`Tools/prepare_login_ui_n3.py`
- `Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`（生成器输出）
- `Tools/original_import/p4_ui_alignment.py`（只改这两个 JSON 的 sha256 钉；新值由 `Saved/AgentScratch/lxj729_repin_manifest.py` 算出）
- `Source/LingXuJie/LXJLoginWidget.cpp`（只改文字阴影开关/颜色/偏移及其注释；不改几何、字号、文本、按钮样式）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/reports/LXJ-729-*.md`、本卡

## 禁止

- 不改坐标/atlas/文字几何与字号基线；**不把 `#TEXTXY` 应用到 Slate 位置**（原客户端 `cStatic`/`cButton` 渲染源码不在反编译集内，语义未查明，只记数据，写进盲区）。
- 不改字族 `2002_EYA.ttf`（缺字体文件，另卡）。
- 不扩大其他对话框（CharMake/CharSelect/CharMakeName 等）。
- 不重启编辑器（`live_compile.ps1` 即可）；不重烤 Shipping；不关编辑器；不跑 `RunGame.ps1`。
- 不扩大任务；同一问题两轮没有新证据就停；不动人的文件。

## 执行步骤

1. `Tools/prepare_login_ui.py`：加 `TEXT_ALIGN_NAMES` 与 `text_draw_fields(body)`（`text_xy`/`align_name`/`shadow`/`shadow_color`/`shadow_xy`）；statics 在 `align` 后、`font` 前后按磁盘 JSON 键序写 `align_name`/`text_xy`/`fg_color`/`shadow`/`shadow_color`/`shadow_xy`；editboxes 加 `text_color_nonactive` 与通用字段；buttons 加 `align_name`、shadow 字段（保留现有 `text_xy`/`text_color*`）。
2. `Tools/prepare_login_ui_n3.py`：title/labels/editboxes/bottom_buttons/top_buttons 同规则补字段；checkbox 加 `fg_color`/`text_xy`/`align_name`，不写 shadow。
3. 跑两个生成器写盘，逐字段核对 JSON 键序（工具 `--check` 要求字节一致：如键序不同，调整写法直到 PASS）。
4. `p4_ui_alignment.py --check` 报 sha256 mismatch → 算新 sha256、改钉（只改这两个 JSON 的值），重跑 `--check` 期望 `PASS panels=5 elements=100 matched=97 ... deviation_registered=3`。
5. `LXJLoginWidget.cpp`：`LoginWidgetMakeText(..., FName WidgetName, bool bShadow = false)`，`bShadow=true` 时 `SetShadowOffset(FVector2D(1,1)); SetShadowColorAndOpacity(FLinearColor(10.f/255.f, 10.f/255.f, 10.f/255.f, 1.f))`，否则 `SetShadowOffset(FVector2D(0,0)); SetShadowColorAndOpacity(FLinearColor::Transparent)`；登录标题与服务器列表标题传 `true`，并更新 LXJ-727 的注释措辞。
6. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` 编译；PIE 打开 `L_Login`，等 `LOGIN_PANEL PASS`；截登录对话框图（含顶部按钮/checkbox）；确认标题阴影仍在、其余文字无阴影；`StopPIE` → 载回 `/Game/Maps/L_ReplicaMap17` → `reset_view.py`。
7. 全量门禁 + 报告 `Docs/reports/LXJ-729-login-text-draw-attributes.md` + 卡末结果（≤5 行）+ `Saved/scratch/handoff.json` + `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/prepare_login_ui.py --check
# CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)
py Tools/prepare_login_ui_n3.py --check
# LOGIN_UI_N3_PREPARE: PASS (IDDlg_N3 196x150 ... T_AgeBadge 94x119)
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 ... deviation_registered=3
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
bash Tools/audit_tooling.sh
# RESULT: clean
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：两份布局 JSON 的文字绘制属性（`text_xy`/`align_name`/`fg_color`/`shadow`/`shadow_color`/`shadow_xy`/`text_color_nonactive`）由固定源脚本可复算且字节一致；C++ 文字阴影开关/颜色/偏移与固定源 `#SHADOW*` 一致（编辑器内 PIE 截图确认）。
- 盲区：`#TEXTXY` 的像素落点仍未应用到 Slate（渲染源码不在反编译集内，只记录字段）；`2002_EYA.ttf` 字族仍缺；不验证悬停/按下三态渲染；ServerList 行数据仍是截图样本；未重烤 Shipping、未跑 `RunTests`；只验编辑器内 PIE。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删字段或改 JSON 迁就脚本掩盖漂移。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（未提交的交接不算完成）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 已完成：两份生成器回写 `text_xy`/`align_name`/`fg_color`/`shadow`/`shadow_color`/`shadow_xy`/`text_color_nonactive`，C++ 只有两处 `#SHADOW 1` 标题（连接 / 服务器列表）带阴影（10/255、(1,1)）；工作提交见 `current.json`、报告 `Docs/reports/LXJ-729-login-text-draw-attributes.md`。
- 验收 PASS：两份 `--check`、重跑生成器无新增改动、`p4_ui_alignment.py --check`（重钉后 matched=97 deviation_registered=3）、`Live coding succeeded`、`LOGIN_PANEL: PASS failures=0`、PIE 两态截图 `Saved/Screenshots/LXJ729_pie_server_list.png` / `LXJ729_pie_login_dialog.png`、`audit_tooling.sh` clean、`log_scan.sh` 0、`preflight.py` ready。
- 偏差：p4 账本源钉实际在 `Assets/OriginalClient/manifests/p4-ui-alignment.json`（非卡写的 `Tools/original_import/p4_ui_alignment.py`），连同 C++ sha256 一起重钉；未改工具本身。
- 盲区：`#TEXTXY` 仍未用于 Slate 位置；`2002_EYA.ttf` 仍缺；未重烤 Shipping / 未跑 `RunTests`；详见 NEXT-SESSION 第 772 节与报告。
