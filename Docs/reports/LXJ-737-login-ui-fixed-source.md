# LXJ-737 报告：登录 UI 固定源复刻阶段收口（字体替代 + 全项盘点 + 按钮三态）

- 阶段 goal：`goal-eff1ee84-c939-4327-b220-21bd2452de9a`（树 `tree-8da7e7b91114d819`「登录 UI 固定源复刻收口」）；本阶段按 owner 指令不逐项开任务卡，故无 `Docs/tasks/LXJ-737-*.md`。
- 基线：`b971608c`（`docs(handoff): point current.json at 94b24730 (LXJ-736 blocked)`）
- 范围：登录 3 面板（login_dialog / server_list / second_password，共 49 项）的固定源复刻证据收口；不改 char_select / char_make，不启动原客户端、不联网、不做 B01–B10、不关闭编辑器。
- 结论：**阶段收口完成**——① 原版私有字体 `2002_EYA.ttf` 仍离线不可得（blocked），以 Windows SimSun 合理替代并记 `hypothesis_only`（C1），UFont 资产已落盘；② 全项盘点表 49 项 = verified 42 / hypothesis_only 7 / needs_owner 0 / blocked 0（收口时 43/6，LXJ-737-fix 把保存账号两元素改记 `hypothesis_only` 并登记 deviation_registered；LXJ-738 把 `server_list` 的 `row.1.number` 改记 verified），另下游 51 项仅静态账本、横切 C1–C11、盲区 O1–O11；③ 单次 PIE 内 22 个按钮 × 正常/悬停/按下三态全部读回并截图，**22/22 verified**（69 张 PNG + 3 张联系表 + 汇总表）；④ 账簿重钉 sha、全套门禁通过、PIE 已停、默认关卡/默认视角已还原；⑤ 收口后按 owner 报画面修 **LXJ-737-fix**：「保存账号」行重叠密码已修（派生落位 `hypothesis_only` + `RunPanelCheck` 不相交断言 + 三面板 PASS + 4x 截图）；⑥ 收口后 **LXJ-738** 裁决选中行色为参考截图实测 sRGB(255,219,0)（CN2025 `$LISTCTRL -> cListCtrl` 路径，不用兄弟版本 `cListDialog` 的 255,234,0）+ 机械门禁 `Tools/audit_server_list_color.py` PASS，详见 `Docs/reports/LXJ-738-server-list-row-color.md`。

> **后续更新（LXJ-739，owner 2026-12-30 22:41 三裁决）**：① 字体「无所谓」→ C1 `owner_waived`、C2 `closed_by_owner`，不再 blocked；② 以本机已装客户端 `C:\MoyoI\新墨香` 为唯一基线、不比较版本 → 登录对话框改 N3 布局（196×150，label y32/60，editbox y31/59，checkbox 24,86 / 43,84），服务器列表选中行黄 (255,219,0)、4 个服务器名、提示语「请输入二级密码。」、数字键盘键序 **4 2 3 / 5 8 1 / 9 7 6** 全部 verified；登录 3 面板盘点 **49/49 verified**。最终状态与复现命令见 `Docs/reports/LXJ-739-installed-client-baseline.md`；以下各节保留为 LXJ-737/738 当时记录，其中「blocked / hypothesis_only」表述已被 LXJ-739 覆盖。

## 1. 交付物与复现命令

| 交付物 | 路径 | 复现/校验命令（期望） |
| --- | --- | --- |
| 盘点表 | `Saved/AgentScratch/lxj737_stage_inventory.md`（+ `.json`） | `py Saved/AgentScratch/lxj737_inventory_probe.py` → `elements total=100`；`evidence_map verified=84 hypothesis_only=13 blocked=1 needs_owner=0 gap=2` |
| 三态原始记录 / PNG | `Saved/AgentScratch/lxj737_tristate_records.json`、`Saved/scratch/lxj737_tristate/<panel>__<widget>__<mode>.png`（69 张） | `Saved/AgentScratch/lxj737_tristate_run.log` 末行 `DONE all_ok=True records=22` |
| 三态汇总对照表 | `Saved/AgentScratch/lxj737_tristate_table.md/.csv/.json` + 联系表 `lxj737_tristate_server-list.png` / `_login-dialog.png` / `_second-password.png` | `& "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" Saved/AgentScratch/lxj737_tristate_table.py` → `TABLE rows=22 ok=22 sheets=3` |
| 字体资产（磁盘，不入 git） | `Content/UI/Login/Fonts/T_LoginScriptFont.uasset`（18,315,690 B，FontFace）、`Content/UI/Login/Fonts/T_LoginScriptFont_Font.uasset`（6,634 B，UFont） | 阶段末 `Get-ChildItem Content\UI\Login\Fonts` 两文件均在；PIE 内 `LoginWidgetScriptFontObject()` 读回见 `LOGIN_PANEL` INFO 行 |
| 源码 | `Source/LingXuJie/LXJLoginWidget.cpp` | `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded` |
| 账簿重钉 | `Assets/OriginalClient/manifests/p4-ui-alignment.json` | `py Tools/original_import/p4_ui_alignment.py --check` → `PASS panels=5 elements=100 matched=97 ... deviation_registered=3`（LXJ-737-fix 后：`matched=95 ... deviation_registered=5`，保存账号两元素改记 deviation_registered） |
| 日志白名单 | `Assets/Map/log_allowlist.json`（Live coding failed 4→5，已注明原因） | `& "C:\Program Files\Git\bin\bash.exe" Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading` |

## 2. 子项「字体替换（SimSun 替代 2002_EYA）」（hypothesis_only，C1；固定源本身 blocked，C2）

- 固定源事实：原版从 `Data/Interface/Windows/2002_EYA.ttf` 以 `FR_PRIVATE` 注册面名 `2002_EYA`，登录 UI 的 FONT0(-11)/FONT2(-14) 等 6 个字号都依赖它（LXJ-736 报告 `Docs/reports/LXJ-736-eya-font.md`）。离线来源（原版安装目录/研究区/系统字体 286/安装器条目/整目录 grep/工程内）均无该字体文件。
- 替代选择（`hypothesis_only`，发行期必须换授权字体）：用 `Saved/AgentScratch/lxj737_fontscore.py` 对参考截图字形量化，Windows SimSun（simsun.ttc face0）IoU **0.861**（test 行 1.00 / 选中 0.92@12px），其余候选 0.27–0.43；`lxj737_extract_ttf.py` 提取 `Saved/AgentScratch/lxj737_simsun.ttf`（18,314,228 B）。
- 官方导入：`lxj737_import_font.py` 经 `unreal.FontFileImportFactory` 导入 `/Game/UI/Login/Fonts/T_LoginScriptFont`（FontFace，sub_faces `["SimSun (Regular)"]`）与同目录 `T_LoginScriptFont_Font`（UFont，RUNTIME/ASSET，legacy_font_size 9）。
- C++ 接入 `Source/LingXuJie/LXJLoginWidget.cpp`：
  - `:124-130` `LoginWidgetScriptFontPath` / `LoginWidgetScriptFontObject()`（`LoadObject<UObject>(nullptr, path)`，失败回退 StyleTemplate 字体）；
  - `:132` `LoginWidgetMakeScriptFont(float Size, const FSlateFontInfo& StyleTemplate)`；`:237` 文本 `Block->SetFont(...)`；`:405` 编辑框 `Style.TextStyle.Font = ...`（11px）；
  - `:1353`/`:1594` `RunPanelCheck` 读回断言：文本 `Block->GetFont().FontObject == ScriptFont`、编辑框 `GetWidgetStyle().TextStyle.Font.FontObject == LoginScriptFont`；`:2250` INFO 输出 `script face SimSun (/Game/UI/Login/Fonts/T_LoginScriptFont_Font, LXJ-737 substitute for 2002_EYA)`。
- 验证：Live Coding 成功（日志 13:44:47 UTC = 本地 21:44:47，`Live coding succeeded`）；`Saved/AgentScratch/lxj737_stage1.py` 三面板运行 `LOGIN_PANEL: PASS failures=0`（server-list / connect-dialog / second-password；second-password 首次 FAIL 为已知 live-state SecondPasswordKey0 瞬态，重跑 PASS）；截图 `Saved/AgentScratch/lxj737_shot_server_font.png`、`lxj737_shot_dialog_font.png`、`lxj737_shot_numberpad_font.png`，4x 对比 `lxj737_after_title_ref_top_ours_bottom_4x.png`、`lxj737_after_rows_ref_top_ours_bottom_4x.png`。
- **落盘修复（阶段末发现并处理）**：回合内 `T_LoginScriptFont_Font.uasset` 起初只在编辑器内存（PIE 期间资产保存被拒：`The Editor is currently in a play mode.`），磁盘只有 FontFace。StopPIE 后用 `Saved/AgentScratch/lxj737_font_save.py`（`EditorLoadingAndSavingUtils.save_packages([pkg], only_dirty=False)` → True，`EditorAssetLibrary.save_asset` → True）落盘；复查 `Content/UI/Login/Fonts/` 两文件存在（6,634 B / 18,315,690 B）。落盘后属性读回 `font_cache_type=RUNTIME`、`runtime_font_source=ASSET`、`legacy_font_size=9`。
- 如实记录的替代差异：SimSun 笔画比原版点阵细、标题略小/略淡（按 14px 字号保留，未加粗）；见盲区 O8。原版字形一致性无法证明。

## 3. 子项「全项盘点（stage-inventory）」

- `Saved/AgentScratch/lxj737_stage_inventory.md`：账本 `p4-ui-alignment.json`（sha256 `029241173c5ac69193d4bff98990fa2beeddc4cf62791b27e0d4ecbff3db5cdb`，重钉前）summary `panels=5 elements=100 matched=97 deviation_registered=3`（LXJ-737-fix 后 `matched=95 deviation_registered=5`）。
- 计数：登录 3 面板 49 项 = **verified 42 / hypothesis_only 7 / needs_owner 0 / blocked 0**（收口时 43/6；LXJ-737-fix 后保存账号 checkbox.box / checkbox.text 2 项改记 hypothesis_only 派生落位；LXJ-738 后 `server_list` row.1.number 改记 verified）；下游 char_select(15)+char_make(36)=51 项 `out_of_stage_static`（其中 3 项 owner 已裁决 deviation_registered）；横切 C1–C11（hypothesis_only 8 / blocked 1 / verified 2）；盲区 O1–O11。
- 运行时证据：`Tools/login_panel_check.py`（PIE 内 `bash Tools/uepy.sh Tools/login_panel_check.py`）与 `lxj737_stage1.py` 的 `LOGIN_PANEL: PASS failures=0`；各面板 `INFO state ... dialog ...`、`INFO live-state buttons=13`（登录/服务器各按钮 + 行按钮由 RunPanelCheck 静态刷读取，本阶段三态遍历补证）。
- 7 项 hypothesis_only（LXJ-738 已将 `row.1.number` 选中黄 C4 转为 verified，不再计入）：4 个服务器名 `row.1.name`/`row.2.name`/`row.3.name`/`row.4.name`（2026 截图样本，C5）、`second_password` 的 `prompt.0`「请输入二级密码。」（仅 2026 截图可见，C6），以及 LXJ-737-fix 后 `login_dialog` 的 `checkbox.box` / `checkbox.text`（CN2025 无该控件，派生落位 24,96,16,16 / 43,94,90,18，C11）。字体替代（C1）影响所有带字元素的字族，但元素本身的几何/文本/样式均已 verified（保存账号两项除外，几何为派生）。

## 4. 子项「按钮三态批量遍历（lxj737-button-tri-state）」

- 引擎接口确认：`C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\...\SlateInspectorToolset.h`（插件源码）中 `Hover`、`SimulateClick`、`Screenshot`、`ReadState`、`Move`、`Press`/`Release` 等公开接口；**插件无「按下保持」接口**（`SimulateClick` 内部 down+up 同帧），故按住态由 Hover 后 `ProcessMouseButtonDownEvent` + 按住期间 `Screenshot` 实现。
- C++ 新控制台命令（`Source/LingXuJie/LXJLoginWidget.cpp`）：`:2488` `LingXuJie.LoginPanelTriPark`、`:2493` `...TriHover`、`:2498` `...TriDown`、`:2503` `...TriUp`、`:2513` `...TriClick`；走 Slate `FSlateApplication::ProcessMouse*Event` + 读回 `SButton` Palette（Normal/Hovered/Pressed 的 border 资源名）。Live Coding 成功（14:04:43 UTC 最终编译）。
- 遍历脚本 `Saved/AgentScratch/lxj737_tristate.py`（`bash Tools/uepy.sh Saved/AgentScratch/lxj737_tristate.py`）：单次 PIE 从 server-list 起，对 22 个启用按钮逐一 park → hover → down(截图) → up；面板切换用 `LoginPanelTriClick`。日志 `Saved/AgentScratch/lxj737_tristate_run.log` 末行 `DONE all_ok=True records=22`；截图 69 张（22×3 + 3 面板正常态）在 `Saved/scratch/lxj737_tristate/`。
- 汇总表 `Saved/AgentScratch/lxj737_tristate_table.md`：22/22 按钮三态读回 + 像素变化判定 verified；像素差异 = 裁剪区（rect 扩 2px）RGB 任一通道差 ≥8 的像素数，mean 为平均绝对差。**固定源预期同像素两类**（不是漏刷）：
  - `ServerRow0..3Button`：fixed `#LISTOVERIMAGE` 只有一张 1x10 竖条 `(1016,257)-(1017,267)`，hovered 与 pressed 共用同一 `FSlateBrush` → N→H = 4975/4776/4973/4975 px，**H→P = 0**；
  - `SecondPasswordKeyClose`：fixed `NumberPad.bin` 的 normal `(899,133)-(920,152)` 与 over `(899,113)-(920,132)` 在 `T_CharMakeAtlas.png` 逐像素相同（`lxj737_atlas_probe.py` 实测 0 px）→ **N→H = 0**，H→P = 169 px。
  - 其余 17 个按钮 N→H 与 H→P 均 >0（最小 login-dialog Button_Site N→H=61 px、mean 0.913；行按钮 N→H 约 4.8–5.0k px）。
- 逐项关键数字（N→H / H→P，px）：server-list Connect 1237/1308、Exit 1237/1308、Row0–3 4975/0、4776/0、4973/0、4975/0；login-dialog Site 61/1222、Register 62/1221、Login 844/996；second-password Key7 570/628、8 567/621、9 567/616、4 565/611、5 566/619、6 569/619、1 567/617、2 568/624、3 568/621、0 1500/1567、Delete 573/633、Confirm 1127/1190、Close 0/169。完整表见 `lxj737_tristate_table.md/.csv/.json`。
- 观察（未查明，如实记录）：`SlateInspectorToolset.Click` 返回 True 但未触发 `UButton::OnClicked`（面板未切换）；改用自写的 `FSlateApplication::ProcessMouseButtonDownEvent/UpEvent` 的 `LoginPanelTriClick` 后有效。本阶段不宣称原因已查明。
- 已知瞬态：切到 second-password 后首次 `RunPanelCheck` FAIL failures=1（`live-state FirstFailure=SecondPasswordKey0`），重试一次 PASS（LXJ-735 已记）。

## 4.1 缺陷修复 LXJ-737-fix：「保存账号」行重叠密码（owner 2026-12-30 22:17 报画面）

- 现象：登录对话框（connect-dialog）里「保存账号」复选框与文字压住「密码」标签和密码输入框下沿（修前 4x：`Saved/AgentScratch/lxj737_dialog_bug_4x.png`）。
- 根因：登录框主体按 CN2025 `IDDlg.bin`（密码标签 y=74、密码框 `(58,73,120,21)` 底 94、底部按钮 y=114..133），但「保存账号」行照抄 2026 `IDDlg_N3.bin` 坐标（复选框 `(24,86,16,16)`、文字 `(43,84,90,18)`）；N3 密码框在 y=59..80 不冲突，CN2025 却冲突。上一轮盘点只读回资源与各自槽位，没做矩形相交检查，是验证盲区（O2 当时只标了勾选视觉/UV 未验）；交付时也未就修前对话框裁剪图做目视对照。
- 修复（`hypothesis_only` 派生落位；CN2025 固定源没有该控件）：取密码框底 94 与按钮顶 114 之间空带：复选框 `(24,96,16,16)`、文字 `(43,94,90,18)`（各留 2px，保留 N3 文字盒比复选框高 1px 的关系）。`Assets/UI/login_ui/login_ui_layout.json` 参考原值不改。
- 防回归断言（`Source/LingXuJie/LXJLoginWidget.cpp` `RunPanelCheck`）：`CheckPlacement(LoginSaveAccount, 24,96,16,16)`、`CheckPlacement(LoginSaveAccountText, 43,94,90,18)`；对新矩形与 {LoginIdLabel, LoginIdBox, LoginPasswordLabel, LoginPasswordBox, LoginPasswordBoxBack, Button_Login, Button_Cancel} 做 AABB 相交断言（相交即 `%s overlaps %s` 失败）；INFO 行同步 `@24,96 / label @43,94 derived LXJ-737-fix`。
- 验证：`powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`（22:18:42、22:22:25 两次）；`py Saved/AgentScratch/lxj737_stage1.py` → server-list / connect-dialog `LOGIN_PANEL: PASS failures=0`（second-password 首次为已知 SecondPasswordKey0 瞬态，`bash Tools/uepy.sh Tools/login_panel_check.py` 复跑 `PASS failures=0`）；新截图覆盖 `Saved/AgentScratch/lxj737_shot_*_font.png`，修后 4x `Saved/AgentScratch/lxj737_dialog_fix_4x.png`（`Saved/AgentScratch/lxj737_fix_crop.py` 裁切）目视密码标签完整、密码框无遮挡、保存账号行不与按钮重叠。
- 残留：复选框 checked/unchecked 视觉与图集 UV 上下半区映射仍未读回（O2 原义），本修复只解决几何重叠并加了不相交断言。
- 账簿同步（`Assets/OriginalClient/manifests/p4-ui-alignment.json`）：`checkbox.box` / `checkbox.text` 的 anchor literal 改为新落位、`impl_rect` 改为 `24,96,16,16` / `43,94,90,18`、`status` 由 `matched` 改 `deviation_registered` 并加 `note` + `registered_in`（LXJ-737-fix / NEXT-SESSION 781）；`login_dialog` 面板 status 同步、summary `matched 97→95`、`deviation_registered 3→5`。`py Tools/original_import/p4_ui_alignment.py --check` → `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=95 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=5 strict=not-requested`，`PANELS: login_dialog=deviation_registered server_list=matched second_password=matched char_select=matched char_make=deviation_registered`，exit 0。
- 收口门禁复跑（22:24 后）：`p4_ui_alignment --check` PASS（matched=95 / deviation_registered=5）；`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/audit_data.py` → `outputs 115/115 hashes match`、`skill doc : matches FIXED_PAYLOAD_17`（1 项既有研究区输入漂移，exit 1 属既有 BLK-001）；pins 重钉为 `Source/LingXuJie/LXJLoginWidget.cpp 0805d4007072ed5ab180e832a365e7846057847769a3887c7f0b0cf208dec8cc`（3 处）。

## 5. hypothesis_only / blocked 汇总

| ID | 项 | 状态 | 依据 |
| --- | --- | --- | --- |
| C1 | 脚本字族：SimSun 替代 2002_EYA | **owner_waived**（LXJ-739） | owner 2026-12-30「这个字体无所谓」：接受 SimSun 替代（已落盘并三面板读回）；不冒充字形 verified |
| C2 | 原版私有字体 2002_EYA.ttf 本身 | **closed_by_owner**（LXJ-739） | LXJ-736 查明离线不可得；owner 裁决字体无所谓，该获取项关闭，不再 blocked |
| C3 | 年龄徽章 T_AgeBadge 美术/圆角 alpha | hypothesis_only | owner 截图裁剪 + 几何 alpha mask（layout:604-618） |
| C4 | 服务器列表选中行黄色 | **verified**（LXJ-738 更新） | LXJ-738 查明：CN2025 走 `$LISTCTRL -> cListCtrl`，`(255,234,0)` 属另一版本 `cListDialog` 路径、非基线；参考截图硬测量选中行仅 `(255,219,0)` ×362、面板 0 个 `(255,234,0)`；门禁 `Tools/audit_server_list_color.py` PASS；15/255 版本差保留为盲区 |
| C5 | 4 个服务器名 | **verified**（LXJ-739） | 已装客户端参考截图 `01_server_list.png` 实际显示 |
| C6 | 二级密码提示语 prompt.0 | **verified**（LXJ-739） | 已装客户端参考截图 `04_second_password.png` 实际显示 + PIE 读回 |
| C7 | 数字键盘键序（已装客户端实测 4-2-3/5-8-1/9-7-6） | **verified**（LXJ-739） | 按已装客户端实测改实现并 PIE 位置读回；脚本静态序保留为 script_rows 盲区 |
| C10 | 旧基线差异比较 | **closed_by_owner**（LXJ-739） | owner 改以已装客户端为唯一基线，旧差异不再作为验收项 |
| C11 | 「保存账号」行落位 | **verified**（LXJ-739） | 已装客户端 IDDlg_N3.bin：复选框 (24,86,16,16)、文字 (43,84,90,18)；PIE 读回 707,583 / 726,581 一致；旧派生落位 (24,96)/(43,94) 已撤销 |
| C1 备注 | 替代字体的发行授权 | debt | 发行期须换授权字体，本阶段不展开 |

## 6. 覆盖范围与盲区（不冒充已验证）

| ID | 盲区 | 本阶段处理/状态 |
| --- | --- | --- |
| O1 | 行按钮 live 三态 + 全体按钮三态截图矩阵 | **已收口**：22/22 verified（server-list 6 + login-dialog 3 + second-password 13） |
| O2 | 保存账号复选框 checked/unchecked 视觉与 UV 条带上下半区映射 | 未验（视觉/UV）；但保存账号行与密码/按钮的**几何重叠缺陷已在 LXJ-737-fix 修复**并加入不相交断言（见 4.1） |
| O3 | 二级密码提示/警告/输入显示颜色（黄 255,255,0；绿 0,255,0）与输入显示颜色 | RunPanelCheck 无颜色读回，仅代码 + 截图采样 |
| O4 | 按钮/行点击的行为结果（官网/注册/连接/退出/关闭/选行） | 未验，不联网、不启原客户端；只验 OnClicked 绑定与三态外观 |
| O5 | PIE 合成事件非 OS 级输入；状态读回非逐像素断言 | 截图目视为补充证据，非像素级断言 |
| O6 | 未重烤 Shipping / 启动器读回 | 未验；既有 `p4_ship_verify` 需 owner 确认，本阶段不做 |
| O7 | char_select（15 项）与 char_make（36 项）运行时读回/截图 | 仅账本静态门禁（含 3 项 owner 已裁决 deviation） |
| O8 | 字体替代的视觉差异 | SimSun 比原版点阵细、标题略小/略淡；hypothesis_only |
| O9 | UFont 落盘后的**冷启动**读回（编辑器重启后重新加载） | 未验：`Content/UI/Login/Fonts/T_LoginScriptFont_Font.uasset` 已落盘（6,634 B）并在当前进程读回正常；`EditorAssetLibrary.unload_asset` 在 UE 5.8 Python 不存在，重启受硬规则限制，本阶段不为验证重启编辑器。属残留盲区 |
| O10 | `SlateInspectorToolset.Click` 返回 True 但未触发 UButton OnClicked | 观察：改用自写 ProcessMouseButtonDown/Up 后有效；原因未查明，不影响三态主结论 |
| O11 | 三态联系表（`lxj737_tristate_*.png`）第三列右侧叠加了像素统计文字，个别行文字压到边 | 仅展示层瑕疵，原始单图与 `records.json` 数据不受影响；不影响 verified 判定 |

- 覆盖范围总结：本阶段证据覆盖 ① 登录 3 面板 49 项几何/文本/样式静态+运行时读回；② 22 个启用按钮的 Normal/Hovered/Pressed 状态读回与像素差量化；③ 字体资产内容、读回（进程内）与 PIE 三面板 PASS。不覆盖：原版客户端真实输入行为、逐像素与参考图对齐、冷启动字体加载、Shipping 包、下游 2 面板运行时、复选框勾选映射、提示文字颜色读回。

## 7. 门禁与收尾实测（2026-12-30 本地 22:12–22:13）

| 命令 | 期望 | 实际 |
| --- | --- | --- |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 ... deviation_registered=3`（阶段收口时）；LXJ-737-fix 后 `PASS panels=5 elements=100 matched=95 ... deviation_registered=5` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`（收口时 exit 0；修复后 matched=95 deviation_registered=5，PANELS login_dialog=deviation_registered，exit 0） |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading` | 首次报 `OVER x5 LogLiveCoding: Live coding failed (allowed 4)`；查清为 LXJ-737 新辅助命令的真实编译错误（`error C2039 AsShared` + 级联 `C7505`，13:59:50 UTC 失败→14:00:23 UTC 编译成功），按白名单规则将 `Assets/Map/log_allowlist.json` 的该条 count 4→5 并写明原因；复跑 `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；exit 0 |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready`（log/workflow/retro/handoff/kb 问题均 0）；exit 0 |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean`（workflow problems 0）；exit 0 |
| `py Tools/harvest_skill.py --check` | `class register is up to date` | `class register is up to date`；exit 0 |
| `py Tools/audit_data.py` | 末行 `skill doc : matches FIXED_PAYLOAD_17`（exit 1 为既有 BLK-001 研究区输入 hash 漂移） | `inputs 10/11 match`、`outputs 115/115 hashes match`、`PROBLEM: 1 input file hashes differ from the ledger`（既有 `Docs/replica-manifest.json` 研究区输入漂移，LXJ-736 已证明非本块）、`skill doc : matches FIXED_PAYLOAD_17`；exit 1 |
| 账簿重钉 `py Saved/AgentScratch/lxj737_repin.py` | 只重钉 `Source/LingXuJie/LXJLoginWidget.cpp`，不得有意外漂移 | `repin: login_dialog/server_list/second_password ... 2150ff4b90b35d4fd0b5b9282d03f203cc36b5a023d029014fc48c9d7d1c4da3`；`manifest pins updated: 3` |
| `bash Tools/uepy.sh Saved/AgentScratch/lxj737_stoppie.py` | PIE 停止 | `StopPIE: None`（已停） |
| `bash Tools/uepy.sh Saved/AgentScratch/lxj731_load_default.py` | `LXJ731 LOAD_DEFAULT True` | `LXJ731 LOAD_DEFAULT True` |
| `bash Tools/uepy.sh Tools/reset_view.py` | 默认视角 | 日志 `[LingXuJie] VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`（14:12:50 UTC） |
| `powershell -ExecutionPolicy Bypass -File Tools/Status.ps1` | default view yes、windows none | `editor: running (pid 5652)`、`level: /Game/Maps/L_ReplicaMap17 \| actors 287`、`camera: 8950, -6200, 3900 yaw 0 pitch -2.0`、`default view: yes`、`windows: none`；收尾时 `git dirty 4`（工作提交前） |
| 缺陷修复复验（LXJ-737-fix，22:18–22:24） | live_compile 成功；三面板 PASS，新断言生效；账簿门禁 PASS | `Live coding succeeded` ×2（22:18:42、22:22:25）；`py Saved/AgentScratch/lxj737_stage1.py`：server-list PASS failures=0、connect-dialog PASS failures=0、second-password 首次已知瞬态；`bash Tools/uepy.sh Tools/login_panel_check.py` 复跑 `LOGIN_PANEL: PASS failures=0`，INFO `保存账号 checkbox unchecked (16x16 @24,96; label @43,94 derived LXJ-737-fix)`；修后 4x 截图 `lxj737_dialog_fix_4x.png` 目视无重叠；`p4_ui_alignment --check` → PASS matched=95 deviation_registered=5；`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、`harvest_skill --check` up to date、`audit_data` outputs 115/115 + skill doc matches（既有 1 项研究区输入漂移） |

- 本次工作提交包含：`Source/LingXuJie/LXJLoginWidget.cpp`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`、`Assets/Map/log_allowlist.json`、`Docs/reports/LXJ-737-login-ui-fixed-source.md`；`Docs/workflow/current.json` + `Docs/NEXT-SESSION.md` 的指针更新由 `py Tools/handoff.py --spec Saved/AgentScratch/lxj737_handoff.json` 单独提交（指针提交只含这两个文件）。
- `Content/UI/Login/Fonts/T_LoginScriptFont.uasset`（FontFace，18,315,690 B）与 `T_LoginScriptFont_Font.uasset`（UFont，6,634 B）按硬约束 5 不入 git；`Saved/AgentScratch/lxj737_*`、`Saved/scratch/lxj737_tristate/` 为不入库的临时/证据脚本与图片。
- 编辑器 PID 5652 保持运行（未关闭、未重启）；live_compile 期间 PID 不变。
- 已知瞬态不影响结论：second-password 切换后首次 RunPanelCheck 报 SecondPasswordKey0，重跑 PASS（LXJ-735 已记）；`SlateInspectorToolset.Click` 未触发 OnClicked（O10）。

## 8. 下一步建议（交 owner）

1. 如需原版字形一致性：由 owner 提供合法 `2002_EYA.ttf`（C2 解除 blocked），另卡替换 SimSun 资产并重跑本报告第 1 节复现命令（含 `lxj737_stage1.py` 三面板 PASS 与 4x 对比）。
2. 若要消除 O9：在允许关闭/重启编辑器的窗口做一次冷启动，重跑 `lxj737_stage1.py` 三面板 PASS，确认 UFont 从磁盘加载；本阶段未做。
3. 其余未验项（O2 勾选视觉/UV、O3/O4/O6/O7/O10/O11）按各自说明另案，均不冒充已验证；「保存账号」行几何重叠已由 LXJ-737-fix 修复（C11 hypothesis_only）。
