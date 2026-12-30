# LXJ-730 二级密码对话框（NumberPad）文字字号与阴影按固定源对齐

- 任务卡：`Docs/tasks/LXJ-730-numberpad-text-attributes.md`
- 基线提交：`f620e218`（LXJ-729 handoff 指针）；开卡提交 `3185216c`；工作提交见文末 / `current.json`
- 结论：二级密码层（固定源 CN2025 `NumberPad.bin`）的 `#FONTIDX` / `#SHADOW` / `#SHADOWCOLOR` / `#SHADOWTEXTXY` 已落到 UMG 并由 `RunPanelCheck` 读回断言；Live Coding 成功、PIE `LOGIN_PANEL: PASS failures=0`、截图目视与固定源一致。

## 1. 固定源与引擎依据

| 项 | 固定源依据 | 值 |
| --- | --- | --- |
| 字号表 | 研究区 `.scratch/lunaref_utf8/_Client_LUNA_interface_cWindowManager.cpp.txt:205`（lfHeight −11）/ `:235`、`:241`（lfHeight −14） | `#FONTIDX 0` → 11 px；`#FONTIDX 2` → 14 px；Slate pt = px × 72 / 96（`FontCacheFreeType.cpp:129` `FixedFontSize * RenderDPI / 72`，`RenderDPI=96`），即 8.25 pt / 10.5 pt |
| 解析初值 | 同 `cScriptManager.cpp:2618-2648` | `bShadow` 缺省 FALSE；`dwShadowColor` 缺省 `{10,10,10}`；`shadowTextX/Y` 缺省 0 |
| 应用点 | 同 `cScriptManager.cpp:3711-3715`（WT_STATIC）、`:3754-3759`（WT_PUSHUPBUTTON） | `#SHADOW 1` 时设阴影颜色 `#SHADOWCOLOR` 与偏移 `#SHADOWTEXTXY`；按钮分支同样应用 |
| `NumberPad.bin` 标题 `二级密码` | `Saved/AgentScratch/lxj725_NumberPad_cp949.txt:13-22` | `#TEXTXY 0 0`、`#FONTIDX 2`、`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1` → 14 px + 阴影 (1,1)/(10,10,10) |
| `NumberPad.bin` 提示三行（NUMBERPAD_STC_NOTICE 与 noticeLine1/2） | 同文件行 40–71 | `#SHADOW 1`、`10 10 10`、`1 1`、`#FONTIDX 2`、`#TEXTALIGN 2` → 14 px + 阴影 |
| `NumberPad.bin` 确认键（NUMBERPAD_BTN_OK） | 同文件行 73–86 | `#TEXTXY 0 4`、`#TEXTALIGN 2`，无 `#SHADOW`、无 `#FONTIDX` → 11 px、无阴影 |
| `NumberPad.bin` 掩码显示框（NUMBERPAD_EDT_PW） | 同文件行 29–38 | 无 `#SHADOW`、无 `#FONTIDX` → 11 px、无阴影 |
| `NumberPad.bin` 数字键 0–9 与「删除」 | 同文件行 105–270 | 无 `#FONTIDX`（→ 11 px），每键 `#SHADOW 1`、`10 10 10`、`1 1` → 11 px + 阴影 |
| 关闭键 | 同文件行 90–103 | 无文字，不变 |

## 2. 实现

### 2.1 `Source/LingXuJie/LXJLoginWidget.cpp`（`BuildSecondPasswordLayer`，L355 起）

- 注释（L195–200）更新为：登录/服务器列表标题、NumberPad 标题/提示/两行警告/数字键/删除键带 `#SHADOW 1`；确认键与掩码显示框无阴影。
- Title（L388–391）：`LoginWidgetMakeText(..., LoginWidgetFontPointsFromPx(14), ...)` + `LoginWidgetApplyScriptShadow(Title)`（L393）。
- Display 掩码（L396）：`LoginWidgetFontPointsFromPx(11)`，不加阴影。
- 数字键 1–9 循环（L417–427）：按钮第 4 参改 `LoginWidgetFontPointsFromPx(11)`（原为整型 11，数值相同，改为经统一换算函数）；按钮创建后 `LoginWidgetApplyScriptShadow(Cast<UTextBlock>(Key->GetContent()))`（L427）。
- 0 键（L456）与删除键（L470）：同样函数换算 11 px + `LoginWidgetApplyScriptShadow`。
- 确认键（L472–477）：字号 12 → `LoginWidgetFontPointsFromPx(11)`，不加阴影。
- Prompt / Warning1 / Warning2（L489–503）：字号 15 / 13 / 13 → `LoginWidgetFontPointsFromPx(14)`，均 `LoginWidgetApplyScriptShadow`。
- 阴影实现沿用 LXJ-729 的 `LoginWidgetApplyScriptShadow(UTextBlock*)`（L202）：`SetShadowOffset(1,1)`、`SetShadowColorAndOpacity(10/255, 10/255, 10/255, 1)`；官方机制为 UMG `UTextBlock::SetShadowOffset` / `SetShadowColorAndOpacity`（`UMG/Public/Components/TextBlock.h`），未新增自绘。

### 2.2 `RunPanelCheck` 断言（L1216 起新增 `CheckShadow` lambda，L1625 起调用）

- `CheckShadow(WidgetName, bExpected)`：有阴影断言 `GetShadowOffset()==(1,1)` 且 `GetShadowColorAndOpacity()` 为 `(10/255,10/255,10/255,1)`（容差 0.001）；无阴影断言 `ShadowColor.A <= 0.001`（`TextBlock.cpp:27-29` 默认透明阴影）。
- 字号断言：`CheckFontPoints(SecondPasswordTitleText / PromptText / Warning1Text / Warning2Text, LoginWidgetFontPointsFromPx(14))`；`CheckFontPoints(SecondPasswordConfirmText / SecondPasswordDisplay / SecondPasswordDeleteText, LoginWidgetFontPointsFromPx(11))`；`SecondPasswordDigit0Text..9Text` 循环 11 px。
- 阴影断言：Title/Prompt/Warning1/Warning2/DeleteText 与 `SecondPasswordDigit0Text..9Text` 期望 true；ConfirmText、Display 期望 false。

## 3. 布局 JSON 与 P4 账本

- `Assets/UI/login_ui/second_password_layout.json`：
  - `dialog.title`：删 `font_index`/`font_size`，改为 `font:2, font_px:14, font_pt:10.5, shadow:true, shadow_color:[10,10,10], shadow_xy:[1,1]`；
  - `dialog.edit_box`：`font:0, font_px:11, font_pt:8.25, shadow:false, shadow_color:[10,10,10], shadow_xy:[0,0]`；
  - `dialog.keypad`：顶层 `font:0/11/8.25/shadow true/[10,10,10]/[1,1]`（数字键 1–9）；`zero`、`delete` 同值（各带 `font/shadow` 字段）；`confirm` 为 `font:0/11/8.25, shadow:false, [10,10,10], [0,0]`；
  - `dialog.prompts[0..2]`：删 `font_size`，改为 `font:2, font_px:14, font_pt:10.5, shadow:true, shadow_color:[10,10,10], shadow_xy:[1,1]`（颜色/几何/文案不变）；
  - `tokens.unknown_tokens` 去掉已查明的 `"font_index 2 pixel size mapping"`；新增 `resolved_tokens_lxj730`（字号→像素→pt 换算、`#SHADOW` 缺省与默认值、`#FONTIDX` 缺省 0）；新增 `keypad.digit_text_note`。
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`：`Source/LingXuJie/LXJLoginWidget.cpp` 3 处 sha256 `fa4eb7d1…` → `365d0173caeab23557341a324e22027a1f9811d1598cc0ec2c00fdd747f72b4c`；`Assets/UI/login_ui/second_password_layout.json` sha256 `bd74a3a8…` → `9858b55384313fa6fc68330e289113430154eaefa5b798bc405176d6f5423cb5`。
- **偏差申报**：① 任务卡「允许修改」列了 `Tools/prepare_login_ui_n3.py`，但实测 `second_password_layout.json` 没有生成器（`grep -rln 'second_password_layout' Tools` 仅命中 `Tools/original_import/p4_ui_alignment.py` 与任务卡），本卡直接手改该 JSON，未改生成器（`Tools/prepare_login_ui_n3.py --check` 仍 PASS）；② 卡里写字段名 `shadow_text_xy`，实际 JSON 沿用 LXJ-729 已落地 schema 的 `shadow_xy`，与 `char_login_layout.json` / `login_ui_layout.json` 一致；③ 卡里「只重钉 `LXJLoginWidget.cpp` 与 `second_password_layout.json`」照做，但 C++ 的 3 处源钉（login_dialog/server_list/second_password）都指向同一文件，故 3 处一起更新。

## 4. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded` | `[2026.12.30-12.00.13:365][214]LogLiveCoding: Display: Live coding succeeded`（此前 11.59.39 一次；编辑器 PID 5652 不变） |
| PIE（`L_Login`）`bash Tools/uepy.sh Tools/login_panel_check.py` | `LOGIN_PANEL: PASS failures=0` | `[2026.12.30-12.01.34:990][925]LogTemp: [LingXuJie] LOGIN_PANEL: PASS failures=0`（含第二密码层字号/阴影读回断言） |
| `py Tools/prepare_login_ui_n3.py --check` | `LOGIN_UI_N3_PREPARE: PASS (...)` | `LOGIN_UI_N3_PREPARE: PASS (IDDlg_N3 196x150 labels y32/60 edit y31/59 top-buttons 2 ... T_AgeBadge 94x119)`（控制台中文按 GBK 显示乱码，文件字节一致） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`；`login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered` |
| PIE 截图 | 面板与固定源属性一致 | `Saved/Screenshots/LXJ730_pie_second_password.png`（1442×932）；2× 裁切 `Saved/AgentScratch/lxj730_pw_panel_2x.png`（440×440，面板）、`lxj730_pw_prompts_2x.png`（1800×180，三行提示）；目视标题「二级密码」、数字键 7-8-9/4-5-6/1-2-3、宽 0 键、删除、确认均有 1px 深阴影；确认键与掩码显示框无阴影；三行提示字号放大到 14 px 且带阴影 |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready` |
| `py Tools/harvest_skill.py --check` | up to date | `class register is up to date` |
| `py Tools/audit_data.py` | 无新增问题 | `outputs 115/115`、`skill doc : matches FIXED_PAYLOAD_17`；既有 `PROBLEM : 1 input file hashes differ from the ledger`（BLK-001，研究区 `Docs/replica-manifest.json` 输入 hash 漂移，非本卡引入） |

PIE 操作链：`Saved/AgentScratch/lxj726_load_login.py`（`LXJ726 LOAD_LOGIN True`）→ `StartPIE` → `login_panel_check.py` PASS → SlateInspector 根快照 `Saved/AgentScratch/lxj727_snap_root.json` 取 PIE 浮窗→ `Snapshot {"ref":"w19"}` → `Click` 登录框「连接」（`b124`）、再点「登录」（`b128`）打开二级密码框 → `Screenshot {"ref":"w19"}` → `StopPIE` → `lxj726_restore_editor.py`（`LXJ726 LOAD_DEFAULT True` 回 `/Game/Maps/L_ReplicaMap17`）→ `Tools/reset_view.py`；`Tools/Status.ps1` 显示编辑器 5652 运行、相机 `8950, -6200, 3900 yaw 0 pitch -2`（默认视角 yes）、`windows: none`。

## 5. 覆盖范围与盲区

- 覆盖：UMG 挂载后二级密码层全部 `UTextBlock`（标题、掩码显示、提示/两行警告、数字 0–9、删除、确认）的 `GetFont().Size` 与阴影偏移/颜色由 `RunPanelCheck` 读回；PIE 截图 2× 目视；JSON 与固定源字段逐项对应；P4 账本 sha256 重钉后 PASS。
- 盲区：字族仍是引擎默认字体（`2002_EYA.ttf` 缺，字形与原件不同）；`#TEXTXY` 的绘制语义仍未落（只写了按钮 `#TEXTXY 0 4` 的数据，未应用到 Slate 位置）；提示文字「请输入二级密码。」是运行时字符串（固定源 `#TEXT` 为空）；只验编辑器内 PIE，未重烤 Shipping / 未启动器读回；未跑 `RunTests`；`second_password_layout.json` 无生成器守护（手改，靠 P4 账本 sha256 钉住）；2026 截图字高 15/13 与固定源 `#FONTIDX 2` = 14 px 的差异按 owner 2026-12-30 裁决以固定源为准。
