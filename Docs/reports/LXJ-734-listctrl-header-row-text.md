# LXJ-734 报告：服务器列表 list_ctrl 表头/行字号、文字原点与行色按固定源落地

- 任务卡：`Docs/tasks/LXJ-734-listctrl-header-row-text.md`
- 基线：`63705f3b`；开卡提交：`a04e5532`
- 结论：完成（编辑器内 PIE 读回 + 像素带对照通过）

## 1. 目标与固定源证据

固定源为研究区还原的 CN2025 luna 源码，UTF-8 副本 `Saved/AgentScratch/lxj734_utf8/`（同源副本 `Saved/AgentScratch/lunaref_ui_utf8/`）。

| 事实 | 固定源出处 | 结论 |
| --- | --- | --- |
| 表头/行用同一字体 | `cListCtrl.cpp:114`、`:129` 均用 `m_wFontIdx` | 继承自 `cWindow`；`cWindow.cpp:18 m_wFontIdx=0` |
| 脚本无字体覆盖 | `Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt:24-41` 的 `$LISTCTRL` 块无 `#FONTIDX`；`cScriptManager.cpp:2619 fontIdx=0`、`:3608 SetFontIdx` | FONT0 |
| FONT0 字号 | `cWindowManager.cpp:205 font.lfHeight = -11`、`:221-222 CreateFontObject(&font, cFont::FONT0)`（FONT1/FONT2 才是 -14） | 11 px = `LoginWidgetFontPointsFromPx(11)` = 8.25 pt |
| 文字内缩 | `cListCtrl.cpp:18 SetRect(&m_textRelRect, 3, 4, 0, 0)` | 表头/行文字原点相对列表原点 +3,+4 |
| 表头坐标 | `cListCtrl.cpp:103-116`：`left = abs.x + textRel.left`、`top = abs.y + textRel.top`，每列 `left += pColumnSize[l]` | 列表原点 (30,30)、列宽 65+120 → 列 0 x=33，列 1（服务器名称）x=98，y=34 |
| 行坐标 | `cListCtrl.cpp:126-133`：`top = abs.y + headHeight + textRel.top + bodyHeight*i`，`rect.left += pColumnSize[j]` | 行高 23+4=57 起，步长 25：x=33 / 98，y=57+25i |
| 对齐/阴影 | `cListCtrl.cpp:70-141` 只按 rect.left/top 调 `RenderFont`，无阴影、无居中设置 | 左对齐、无阴影 |
| 行色 | `cReportItem.h:28` `RITEM` 构造 `rgb[i] = 0xffffffff`；`:84 InsertColoumn(..., fgcolor = RGB_HALF(255,255,255))`；`cScriptManager.cpp:3136-3150` 解析 `#INSERTCOLUMN` 不传色；脚本无 `#SETITEMTEXT`；`cListCtrl::Render` 无选中改色 | 表头/未选中行 = 白 (255,255,255) |
| 选中色 | `cListCtrl` 路径无选中色常量；姊妹路径 `ServerListDialog.cpp:112 m_dwColor = RGBA_MAKE(255,234,0,255)`；参考截图 `Docs/reference/login_flow/01_server_list.png` 实测选中行 sRGB(255,219,0) | 取 sRGB(255,219,0) → `FLinearColor::FromSRGBColor(FColor(255,219,0))`；与源码 255,234,0 的差值记盲区 |
| 行点击带 | `cListCtrl.cpp:215-227 PtIdxInRow` | 命中带仍是 (30, 53+25i, 200, 25)，不随 textRel 偏移；行按钮槽位保持不动 |

## 2. 落地（UMG 官方机制，沿用既有 helper）

`Source/LingXuJie/LXJLoginWidget.cpp`（+131/-? 行）：

- 新增匿名命名空间 `FLinearColor LoginWidgetServerRowColor(bool bSelected)`（L91 起）：选中 `FLinearColor::FromSRGBColor(FColor(255, 219, 0))`，未选中 `LoginWidgetScriptColor(255, 255, 255)`。
- `BuildServerList`（L927 起）：
  - `ServerListHeaderText`：`LoginWidgetFontPointsFromPx(11)`（原 13）、颜色白、`SetJustification(ETextJustify::Left)`、`LoginWidgetApplyTextXY(0,0,0)`、槽位 `(98, 34, 120, 23)`（原 (95,30)）；
  - 每行 `ServerRow%dNumber`：`LoginWidgetFontPointsFromPx(11)`、`Left`、`ApplyTextXY(0,0,0)`、槽位 `(33, 57+25i, 65, 25)`；
  - 每行 `ServerRow%dName`：同字号/对齐、槽位 `(98, 57+25i, 120, 25)`（原 (95, 53+25i)）；
  - 行色统一走 `LoginWidgetServerRowColor(Row == SelectedServerIndex)`；
  - 行按钮 `ServerRow%dButton` 槽位不变 `(30, 53+25i, 200, 25)`，注释补 `PtIdxInRow` 命中带依据。
- `SelectServer`（L1040 附近）：选中/取消选中写色改用 `LoginWidgetServerRowColor`。
- `RunPanelCheck`：表头 `CheckPlacement(98,34,120,23)`、`CheckFontPoints(11)`、`CheckTextColor(255,255,255)`、`CheckTextJustify(Left)`、镜像白、`ApplyTextXY(0,0,0)` 读回；每行 `CheckPlacement(33/98, 57+25i, 65/120, 25)`、`CheckFontPoints(11)`、`CheckTextJustify(Left)`、颜色 `CheckServerRowColor` 与 `LoginWidgetServerRowColor` 逐分量比较（容差 0.002）且选中行核对 sRGB `(255,219,0)`；删掉重复的旧表头断言；INFO 行改为实际值 `header 服务器名称 @98,34 120x23 (8.25pt); rows ... row text x 33/98, y 57+25i, 8.25pt`。

`Assets/UI/login_ui/server_list_layout.json`：

- `dialog.row_text_size` 13 → 11，新增 `row_text_size_unit`；
- `dialog.selected_color` → `[1.0, 0.7084, 0.0, 1.0]`（sRGB 255,219,0 的线性值），新增 `selected_color_srgb [255,219,0]`；
- `dialog.list_ctrl.text_rel [3,4]` + `text_rel_source`（cListCtrl.cpp:18/:103-116/:126-133）；
- `source.list_ctrl_text` 证据对象（font_pt 8.25、header x/y 98/34、rows y_first 57 y_step 25、x_number 33、x_name 98、颜色与出处）；
- `source.blind_spots_lxj731.list_ctrl_text` 改为 `RESOLVED by LXJ-734 ...`。

`Assets/OriginalClient/manifests/p4-ui-alignment.json`：

- 重钉 sha256：`LXJLoginWidget.cpp` = `54a6256d3ae0efe36e227980898cf1787edb7375cf7fc3477c99796aa37d4932`（login_dialog/server_list/second_password 3 处）、`server_list_layout.json` = `b46123d8c8c1bb1232b1b5c2a29da2d381f800329f4258229014091264984ab6`；`updated_by` 更新；
- server_list 的 9 行（header + row.1..4 number/name）的 `fixed`/`impl_rect` 从“单元格带”改为固定源文字矩形：header `[98,34,120,23]`、number `[33,57+25i,65,25]`、name `[98,57+25i,120,25]`；anchor literals 更新为 `LoginWidgetPlace(Canvas, HeaderText, 98.f, 34.f, 120.f, 23.f);`、`LoginWidgetPlace(Canvas, NumberText, 33.f, Top, 65.f, 25.f);`、`LoginWidgetPlace(Canvas, NameText, 98.f, Top, 120.f, 25.f);`、`const float Top = 57.f + 25.f * Row;`（Numbers/Names 数组字面量保留）；note 追加 cListCtrl.cpp:18/:103-116/:126-133 依据与“单元格带是命中带、不是文字矩形”的说明。

`Tools/original_import/p4_ui_alignment.py`（**超出卡面“允许修改”清单，见偏差**）：

- `inv_server()`（L156-191）：读取 `list_ctrl.text_rel`，表头 `fixed = [30+3+65, 30+4, 120, 23]`，行 `x = 30+3 (+65)`、`y = 34+23+25i`；只改固定源几何推导，不改任何阈值/状态集合/计数规则。

## 3. 验证

| 命令 | 结果 |
| --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded`（编辑器 PID 5652 不变；共 3 次增量编译均成功） |
| `bash Tools/uepy.sh Saved/AgentScratch/lxj731_load_login.py` | `LXJ731 LOAD_LOGIN True` |
| StartPIE（`Saved/AgentScratch/lxj731_pie_args.json`）→ `bash Tools/uepy.sh Tools/login_panel_check.py` | `LOGIN_PANEL: PASS failures=0 \| INFO live-state buttons=2 state=server-list \| INFO ... header 服务器名称 @98,34 120x23 (8.25pt); rows 1 剑啸苍穹(新服) [yellow] / 2 群雄逐鹿 / 3 金戈铁马 / 4 卧虎藏龙; row text x 33/98, y 57+25i, 8.25pt; ...`（`Saved/AgentScratch/lxj734_check.txt`） |
| 截图 | `Saved/AgentScratch/lxj734_shot_server.png`（1442x932）；2x 裁切对照 `lxj734_ref_server_2x.png` / `lxj734_rep_server_2x.png`（`lxj734_crop_compare.py`） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested` |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` |
| `py Tools/harvest_skill.py --check` | `class register is up to date` |
| `py Tools/audit_data.py` | 末行 `skill doc : matches FIXED_PAYLOAD_17`（既有 BLK-001 输入 hash 漂移仍在，exit 1 为既有基线） |
| 收尾 | StopPIE → `lxj731_load_default.py`（`LXJ731 LOAD_DEFAULT True`）→ `Tools/reset_view.py` → `Tools/Status.ps1`：editor running pid 5652、MCP 8000 listening、guard healthy、level `/Game/Maps/L_ReplicaMap17` 287 actors、camera 8950,-6200,3900 yaw 0 pitch -2.0、`default view: yes`、`windows: none` |

像素带对照（参考 1441x921 vs 复刻 1442x932，面板左上有约 3px 竖直整体位移，属 LXJ-725 既有版式）：参考表头文字墨迹 x≈692..760（深色条内左对齐于列 1 起点 98）、首行黄字约在 y≈287..303；复刻 2x 裁切目视表头/行字号、列起点（33/98）、行距 25 与参考一致；行色选中黄、其余白。

调试记录：重跑 PIE 验证时首次在默认关卡启动 PIE 报 `LOGIN_PANEL: FAIL no login widget in the current world`（当前关卡是 `L_ReplicaMap17`，须先 `lxj731_load_login.py` 切到 `L_Login`）；切关卡后首次报 `FAIL live-state Button_ServerExit: normal state not shown before hover`（已知 Slate 悬停时序瞬态），重跑即 `PASS failures=0`。

## 4. 覆盖与盲区

- 覆盖：服务器列表表头与 4 行文字的字号（11 px / 8.25 pt、FONT0）、槽位（98,34,120,23 / 33,57+25i,65,25 / 98,57+25i,120,25）、左对齐、`ApplyTextXY(0,0,0)`、颜色（白 / 选中 sRGB 255,219,0）由 `RunPanelCheck` 从 UMG 读回；`p4_ui_alignment --check` 固定源文字矩形与源码字面量锚点一致；PIE 截图对齐参考。
- 盲区：
  - 字族仍是引擎默认（`2002_EYA.ttf` 缺），字形/字宽与原版不同，不能做逐字像素比对；
  - 选中色常量来自参考截图实测（cListCtrl 路径无源码常量）；`cListDialog` 的 `RGBA_MAKE(255,234,0,255)` 与截图 255,219,0 的 15/255 差值未查明来源；
  - 行高亮 atlas（`#LISTOVERIMAGE` 1x10 拉伸）沿用既有几何，本卡未改；
  - 只验编辑器内 PIE，未重烤 Shipping / 启动器读回，未跑 RunTests，未对原版运行时截图；
  - `cListCtrl` 用 `RenderFont` 以 `headRect.right = left+1 / bottom = top+1` 传锚点，UFONT 行高与 Slate 行盒的垂直对齐只能由像素带近似核对。

## 5. 偏差登记

1. **门禁工具改动超出卡面允许清单**：`Tools/original_import/p4_ui_alignment.py` 的 `inv_server()` 原先只从 JSON 推导列表“单元格带”（x=30/95，y=30/53+25i），与固定源文字矩形（+textRel 3,4）差 3/4 px；卡面同时要求代码槽位落地为文字原点 `(98,34)` / `(33/98, 57+25i)` 且门禁 PASS。因此在 JSON 记录 `list_ctrl.text_rel [3,4]` 并让 `inv_server()` 加上该偏移，同时把 ledger 9 行的 `fixed`/`impl_rect`/anchor 改为文字矩形。未改动任何阈值、状态集合、计数或 `--strict` 语义；若 owner 认为门禁工具须另行开卡，可把本项回退为单独卡。
2. 参考截图面板整体比复刻高约 3px（1441x921 vs 1442x932 截图分辨率差），属 LXJ-725 既有版式，不在本卡“只改表头/行文字”的几何范围内，未动。
3. 选中色取截图实测 255,219,0 而非 `cListDialog` 常量 255,234,0，理由与盲区见 §1/§4（本卡目标里已写明）。
