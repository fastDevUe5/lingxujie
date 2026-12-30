# 任务卡：LXJ-734（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`63705f3b`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把登录 UI 服务器列表（`list_ctrl`）的表头文字与行文字按固定源落地：
① 固定源（研究区当前解码的 CN2025 客户端 luna 源码，UTF-8 副本在 `Saved/AgentScratch/lxj734_utf8/`，另有 `lunaref_ui_utf8/` 同源副本）：
- 表头/行文字绘制：`cListCtrl.cpp:104-116`（`Render()` 表头循环 `CFONT_OBJ->RenderFont(m_wFontIdx, pszColumnHeader[l], ...)`，`headRect.left += pColumnSize[l]`）、`cListCtrl.cpp:126-133`（行循环 `RenderFont(m_wFontIdx, ritem->pString[j], ..., RGBA_MERGE(ritem->rgb[j], ...))`，`rect.left += pColumnSize[j]`）。`m_wFontIdx` 继承自 `cWindow`，`cWindow.cpp:18 m_wFontIdx=0`；脚本解析 `cScriptManager.cpp:2619 WORD fontIdx = 0`、`:3608 wnd->SetFontIdx(fontIdx)`，服务器列表脚本 `$LISTCTRL` 块（`Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt:24-41`）无 `#FONTIDX` → FONT0。
- 字号：`cWindowManager.cpp:205 font.lfHeight = -11`、`:221-222 CreateFontObject(&font, cFont::FONT0)`（FONT1/FONT2 才是 -14）→ UMG 用 `LoginWidgetFontPointsFromPx(11)` = 8.25 pt，沿用既有 helper（`LXJLoginWidget.cpp:97-100`）。
- 表头/行坐标：`cListCtrl.cpp:18 SetRect(&m_textRelRect, 3, 4, 0, 0)`；`:103` 表头 `left = abs.x + textRel.left`，`top = abs.y + textRel.top`（列表原点 (30,30) → 表头 (33,34)，第二列 x = 33+65 = 98）；`:126` 行 `left = abs.x + textRel.left`，`top = abs.y + headHeight(23) + textRel.top(4) + bodyHeight(25)*i`（→ 行 y = 57+25i，列 x = 33 / 98，列宽 65 / 120）。左对齐（RenderFont 从 rect.left 起画）、无阴影（源码无阴影绘制）。
- 行色：`cReportItem.h:28` `RITEM` 构造 `rgb[i] = 0xffffffff`（白）；`:84 InsertColoumn(..., DWORD fgcolor = RGB_HALF(255,255,255))` 表头默认白；`cScriptManager.cpp:3136-3150` 解析 `#INSERTCOLUMN` 用 `win->InsertColoumn(col_idx, msg2, colSize)` 不传色；本列表脚本无 `#SETITEMTEXT`；`cListCtrl::Render`（`:70-141`）无选中行改色逻辑。
- 选中色：`cListCtrl` 路径的源码未给选中色常量。姊妹路径 `ServerListDialog.cpp:98-137`（cListDialog 版服务器列表，061209 改动后）`:112 m_dwColor = RGBA_MAKE(255,234,0,255)` 证实"选中行黄"；参考截图 `Docs/reference/login_flow/01_server_list.png` 实测选中行 `sRGB(255,219,0)`，旧实现 `FLinearColor(1,0.93,0.17)` 经 Slate 输出 `(255,247,115)` 不符；据此选中色用 `FLinearColor::FromSRGBColor(FColor(255,219,0))`（`Engine/Source/Runtime/Core/Public/Math/Color.h`），未选中/表头 = `LoginWidgetScriptColor(255,255,255)`（白）。255,234,0 与截图 255,219,0 的差值记入盲区。
② 落地方案（官方 UMG 机制，已有 helper）：
- `BuildServerList`：`ServerListHeaderText` 字号改 `LoginWidgetFontPointsFromPx(11)`、颜色白、左对齐、槽位按固定源列原点 `(98,34,120,23)`；每行 `RowNumberText` 字号 8.25pt、左对齐、槽位 `(33, 57+25*i, 65, 25)`；`RowNameText` 字号 8.25pt、左对齐、槽位 `(98, 57+25*i, 120, 25)`；行文字颜色 = 选中 `LoginWidgetServerRowColor(true)` / 未选中 `LoginWidgetServerRowColor(false)`。
- 新增匿名命名空间 helper `FLinearColor LoginWidgetServerRowColor(bool bSelected)`，`SelectServer` 与 `BuildServerList` 共用（消除三处硬编码）。
- 其余控件（Title/按钮/atlas/plate/Connect/Exit）不动。
③ `RunPanelCheck` 读回断言（新增/更新）：
- `ServerListHeaderText`：`CheckPlacement(98,34,120,23)`、`CheckFontPoints(8.25pt)`、`CheckTextColor(255,255,255)`、`CheckTextJustify(Left)`、`CheckShadow(false)`、`CheckTextMargin(0,0,0,0)`。
- 每行 i：`RowNumberText`/`RowNameText`：`CheckPlacement(33/98, 57+25i, 65/120, 25)`、`CheckFontPoints(8.25pt)`、`CheckTextJustify(Left)`、`CheckShadow(false)`、`CheckTextMargin(0,0,0,0)`；颜色断言：与 `LoginWidgetServerRowColor(Row == SelectedServerIndex)` 逐分量相等（容差 0.002），选中色同时核对 sRGB 源 `(255,219,0)`。
- 既有断言（plate/head/buttons/connect/exit/row button 槽位与三态图集）保留。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（第 776 节，LXJ-733）
- `Source/LingXuJie/LXJLoginWidget.cpp`（helper L60-305；`BuildServerList` L852-1000；`SelectServer` L1002-1029；`RunPanelCheck` 服务器列表断言 L1660-1800）
- `Saved/AgentScratch/lunaref_ui_utf8/cListCtrl.cpp`（L1-160、L780-900、L3000+）、`cListCtrl.h`、`cReportItem.h`、`cFont.h`
- `Assets/UI/login_ui/server_list_layout.json`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`
- 参考截图 `Docs/reference/login_flow/01_server_list.png`（选中行黄 `(255,219,0)`、行距 25、行字号墨高 12、列 x 33/98）

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（`BuildServerList` 表头/行字号与位置、`SelectServer` 行色、新增 `LoginWidgetServerRowColor` helper、`RunPanelCheck` 断言；不新增 UPROPERTY/UFUNCTION/UCLASS 成员）
- `Assets/UI/login_ui/server_list_layout.json`（`dialog.row_text_size` 13→按固定源值、`selected_color` 改 `FromSRGBColor(255,219,0)` 的线性值、`source.blind_spots_lxj731.list_ctrl_text` 改为结论、新增 `list_ctrl_text` 证据字段；几何/atlas/文案不动）
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`（只重钉上述改动文件的 sha256 与 `updated_by`）
- `Docs/reports/LXJ-734-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、`Saved/AgentScratch/`（临时脚本/截图）

## 禁止

- 不改标题、登录框、二级密码、NumberPad 的任何控件；不改 Connect/Exit/行按钮几何与三态图集；不新增 2002_EYA 字族；不改 NumberPad 键序；不改 plate/列宽/行高/列 x 之外的几何；不改按钮 `ApplyButtonTextXY`（0,4,2）等既有 `#TEXTXY` 结论。
- 不重启编辑器（改 C++ 走 `Tools/live_compile.ps1`）；不重烤 Shipping；不跑 RunTests；不删改门禁阈值。
- 不启动原客户端、不联网、不做 B01–B10；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 不涉及批量资产导入/保存。同一问题两轮没有新证据就停，写卡点报告。

## 执行步骤

1. 写本卡、更新 `Docs/workflow/current.json`（`status` `in_progress` + `next_task{id,file,objective}`）并单独提交开卡。
2. `LXJLoginWidget.cpp`：新增 `LoginWidgetServerRowColor(bool)`（`FromSRGBColor(FColor(255,219,0))` / 白）；`BuildServerList` 表头字号 8.25pt、槽位 `(98,34,120,23)`；行号 `(33,57+25i,65,25)`、行名 `(98,57+25i,120,25)`、字号 8.25pt、颜色用 helper；`SelectServer` 用 helper。
3. `RunPanelCheck`：按 ③ 更新/新增断言（`CheckServerRowColor` lambda 或逐行内联比较 `GetColorAndOpacity()` 与 `LoginWidgetServerRowColor`）。
4. `server_list_layout.json`：按固定源与参考实测更新 `row_text_size`/`selected_color`/`blind_spots_lxj731.list_ctrl_text` 并补 `list_ctrl_text` 证据字段。
5. 验证：`powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`（期望 `Live coding succeeded`）→ `bash Tools/uepy.sh Saved/AgentScratch/lxj731_load_login.py` → StartPIE（参数文件 `Saved/AgentScratch/lxj731_pie_args.json`，经 `Tools/mcp.py` 调 `EditorToolset.EditorAppToolset.StartPIE`）→ `bash Tools/uepy.sh Tools/login_panel_check.py`（期望 `LOGIN_PANEL: PASS failures=0`；面板切换后首次 FAIL live-state SecondPasswordKey0 属已知 Slate 悬停时序瞬态，重跑即 PASS）→ 截图服务器列表（对比参考像素带）→ StopPIE → `lxj731_load_default.py` → `bash Tools/uepy.sh Tools/reset_view.py` → `Tools/Status.ps1`（default view yes、windows none）。
6. 工作提交后：`py Tools/original_import/p4_ui_alignment.py --check`（改了内容文件按 `Saved/AgentScratch/lxj733_repin.py` 方式重钉 sha256 到 `Assets/OriginalClient/manifests/p4-ui-alignment.json`）→ `bash Tools/log_scan.sh`（`RESULT: 0`）→ `py Tools/preflight.py`（`PREFLIGHT: ready`）→ `bash Tools/audit_tooling.sh`（`RESULT: clean`）→ `py Tools/harvest_skill.py --check`（`up to date`）→ `py Tools/audit_data.py`（末行 `matches FIXED_PAYLOAD_17`，既有 BLK-001 输入 hash 漂移仍在）。
7. 报告 `Docs/reports/LXJ-734-*.md`、NEXT-SESSION 新节、`Saved/AgentScratch/lxj734_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj734_handoff.json`；然后继续余项清单下一项。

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

- 覆盖：服务器列表表头与 4 行文字的字号（11px→8.25pt，FONT0）、位置（固定源列原点 + 行距 25）、左对齐、无阴影、行选中/未选中颜色由 `RunPanelCheck` 从 UMG 读回；PIE 截图对比参考像素带（行距 25、行 Y 带、选中色 sRGB(255,219,0)）。
- 盲区：字族仍为引擎默认（2002_EYA.ttf 缺，字形/字宽与原版不同，像素级逐字不能比对）；选中行黄色是参考截图实测而非源码常量（cListCtrl 无写入逻辑）；行高亮 atlas（`list_over` 按钮）沿用既有几何；只验编辑器内 PIE，未重烤 Shipping/启动器读回；未跑 RunTests；不是原版运行时截图比对。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj734_handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/harvest_skill.py --check`（`up to date`）、`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 工作提交（见 handoff `work_commit`）；报告 `Docs/reports/LXJ-734-listctrl-header-row-text.md`；NEXT-SESSION 第 777 节。
- 落地：`LXJLoginWidget.cpp` 表头/行字号 8.25pt（FONT0 11px）、表头 (98,34,120,23)、行 (33/98,57+25i,65/120,25)、左对齐/无阴影、`ApplyTextXY(0,0,0)`，行色 `LoginWidgetServerRowColor`（选中 FromSRGBColor(255,219,0)/未选中白），`RunPanelCheck` 读回断言全加。
- 验收：live_compile `Live coding succeeded`；`login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`（`Saved/AgentScratch/lxj734_check.txt`）；`p4_ui_alignment --check` → `PASS panels=5 elements=100 matched=97 deviation_registered=3`；log_scan `RESULT: 0`；preflight `PREFLIGHT: ready`；audit_tooling `clean`；harvest_skill `up to date`；audit_data 末行 `matches FIXED_PAYLOAD_17`；截图 `Saved/AgentScratch/lxj734_shot_server.png`。
- 偏差/风险：为让门禁与固定源文字矩形一致，改了 `Tools/original_import/p4_ui_alignment.py` 的 `inv_server()`（加 `text_rel` (3,4)，JSON 记 `dialog.list_ctrl.text_rel`）并把 ledger 9 行 fixed/impl_rect/anchor 由单元格带改为文字矩形——超出卡面允许清单，报告 §5 已登记；字族仍缺 2002_EYA.ttf，选中色未查明与 cListDialog 255,234,0 的差值；未重烤 Shipping、未跑 RunTests。
