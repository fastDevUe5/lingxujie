# LXJ-739 报告：owner 2026-12-30 裁决落地——以已装客户端为唯一基线（登录 UI 三面板）

- 基线提交：`d4ecd07b`（`docs(ui): LXJ-737 stage report aligns with LXJ-738 row.1.number verified`）。
- owner 裁决（2026-12-30 22:41，原话按条）：
  1. 「这个字体无所谓」——2002_EYA.ttf 不再阻塞，接受现有 SimSun 替代（LXJ-736 已落盘、已接入三面板）。
  2. 「按目前所复刻的原作客户端参照，而且我不是说了吧不要去纠结版本，请记住按现在我电脑上安装的原作客户端为准」——基线 = 本机 `C:\MoyoI\新墨香` 的实际文件与实测截图，不再比较 CN2025 / 2026 两个版本。
  3. 「与第2点一样」——同上，适用于全部对照项（含数字键盘键序与服务器列表/提示语/选中行色）。
- 结论：登录 UI 三面板（login_dialog / server_list / second_password）**49/49 verified**；字体条 `owner_waived`，2002_EYA.ttf 获取项 `closed_by_owner`；`p4_ui_alignment --check` → `PASS panels=5 elements=100 matched=97 ... deviation_registered=3`（仅下游 char_make 3 项既有偏差）；PIE `LOGIN_PANEL: PASS failures=0`。

## 1. 基线核实（已装客户端）

| 项 | 已装客户端（`C:\MoyoI\新墨香`） | 旧用的 CN2025 解码 | 处理 |
| --- | --- | --- | --- |
| 登录对话框脚本 | 存在 `IDDlg_N3.bin`（N3 版布局） | `IDDlg.bin`（197×150、label y 42/74、editbox y 41/73） | 按 N3：dialog 196×150、label y 32/60、editbox y 31/59、checkbox (24,86,16,16)、文字 (43,84)；顶栏按钮「游戏官网/账号注册」见 `02_login_dialog.png` |
| 保存账号复选框 | 参考截图 `02_login_dialog.png` 的复选框/文字位置与 N3 (24,86)/(43,84) 吻合 | CN2025 无该控件，LXJ-737-fix 曾派生落位 (24,96)/(43,94) | 改为 N3 值，不再是 deviation |
| 服务器列表 | `01_server_list.png`：选中行黄字实测 sRGB(255,219,0)、4 个名称、表头/未选行纯白 | 兄弟路径 `ServerListDialog.cpp` (255,234,0) | 已装客户端为基线 → `(255,219,0)` verified（LXJ-738 不变） |
| 二级密码 | `04_second_password.png`：键面 **4 2 3 / 5 8 1 / 9 7 6**，提示「请输入二级密码。」 | 脚本静态序 7 8 9 / 4 5 6 / 1 2 3 | 实现改已装客户端显示序；脚本序保留为 `script_rows` 盲区记录 |

说明：研究区 `cNumberPadDialog.cpp` 反编译（Linking / OnActionEvent）属另一份源码/兄弟版本，按 owner 指令不再作为已装客户端的依据；键序洗牌机制**未查明**，只按已装客户端实际显示落地，不发明规则。

## 2. 改动文件

| 文件 | 改动 |
| --- | --- |
| `Source/LingXuJie/LXJLoginWidget.cpp` | 登录对话框 `SetWidthOverride(196.f)` / 高度 150；label y 32/60；editbox y 31/59；checkbox (24,86,16,16)、文字 (43,84,90,18)；`LoginWidgetPlace` 对应检查值；数字键盘 `const int32 KeyDigits[3][3] = {{4, 2, 3}, {5, 8, 1}, {9, 7, 6}};`；`RunPanelCheck` 期望值同步 |
| `Assets/UI/login_ui/login_ui_layout.json` | source 注记改为已装客户端 N3 基线；checkbox 坐标 24,86 / 43,84 |
| `Assets/UI/login_ui/second_password_layout.json` | keypad rows 改 [[4,2,3],[5,8,1],[9,7,6]]（保留原脚本序为 script_rows），note 记录证据 sha |
| `Tools/original_import/p4_ui_alignment.py` | `inv_login()` 改从 `ref`（login_ui_layout.json + N3）推导：dialog size/offset、title/labels/editboxes/bottom_buttons/top_buttons/checkbox/badge；去掉 LOGIN_CN_J 依赖 |
| `Assets/OriginalClient/manifests/p4-ui-alignment.json` | 重钉源 sha；login_dialog 面板由 `deviation_registered` 转 `matched`；second_password 键位 order/fixed/anchors 更新；summary 更新 |

## 3. 验证（可复制命令 + 实际输出）

| 命令 | 期望 / 实际 |
| --- | --- |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded`（PID 5652 不变） |
| `py Tools/original_import/p4_ui_alignment.py --check` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`；`PANELS: login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered`；exit 0 |
| `py Tools/original_import/p4_ui_alignment.py --self-test` | `SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)` |
| `py Tools/audit_server_list_color.py` | `RESULT: PASS (screenshot row1 (255,219,0) x362-equivalent, no 255,234,0, layout+source match)` |
| PIE 三阶段 `LOGIN_PANEL`（`Saved/AgentScratch/lxj739_verify.py`） | server-list / connect-dialog / second-password 均 `PASS failures=0`（second-password 首次因已知 cursor 残留 hover 瞬态 FAIL 一次，重试 PASS） |
| PIE snapshot 读回 | dialog 196×150 pos (0,-30)；checkbox pos=707,583 size=16,16 ref=cb20（origin 683,497 → 相对 24,86）；文字「保存账号」pos=726,581 size=90,18（相对 43,84）；键面 4/2/3 y537 x714/764/814、5/8/1 y562、9/7/6 y587，size=37,20 |
| 截图 | `Saved/AgentScratch/lxj739_dialog.png`（登录对话框 N3 布局、顶栏按钮、保存账号行与密码框不重叠）、`Saved/AgentScratch/lxj739_numpad.png`（键面 4 2 3 / 5 8 1 / 9 7 6，0 宽键 + 删除、确认正常） |
| 盘点表 | `py Saved/AgentScratch/lxj737_stage_inventory.py` → `INV: stage_counts {"verified": 49}`、`out_counts {"out_of_stage_static": 51}`、`cross_counts {"owner_waived": 1, "closed_by_owner": 2, "hypothesis_only": 1, "verified": 6}`、`missing_evidence []` |

## 4. 阶段五项状态（最终）

| 项 | 状态 | 依据 |
| --- | --- | --- |
| #TEXTXY 绘制语义 | verified | LXJ-733：9 静态文本 `UTextLayoutWidget::SetMargin`、18 居中按钮 `UButtonSlot` Padding 顶距，`RunPanelCheck` 读回 PASS |
| 2002_EYA.ttf 字族 | **owner_waived** | owner「这个字体无所谓」：接受 SimSun 替代（T_LoginScriptFont / T_LoginScriptFont_Font，已落盘并三面板读回）；不冒充原版字形；发行期授权另案（debt） |
| list_ctrl 表头/行字号与行色 | verified | LXJ-734（字号/颜色属性）+ LXJ-738（选中行 sRGB(255,219,0) 实测+门禁）；本轮 owner 基线确认 |
| NumberPad 运行时键序 | verified | 已装客户端 `04_second_password.png` 实测 4 2 3 / 5 8 1 / 9 7 6，实现与 PIE 位置读回一致；脚本静态序保留为盲区 |
| 逐按钮三态截图 | verified | LXJ-737：22 按钮 × normal/hover/pressed，69 张 PNG + 3 联系表 + 汇总表，22/22 verified |

## 5. 横切项（最终）

| ID | 项 | 状态 |
| --- | --- | --- |
| C1 | 脚本字族 SimSun 替代 | owner_waived |
| C2 | 2002_EYA.ttf 本身 | closed_by_owner |
| C3 | 年龄徽章美术/alpha | hypothesis_only（owner 截图裁剪） |
| C4 | 列表选中行黄色 | verified（sRGB(255,219,0) 实测 + 门禁） |
| C5 | 4 个服务器名 | verified（已装客户端参考截图） |
| C6 | 二级密码提示语 | verified（已装客户端参考截图 + PIE 读回） |
| C7 | 数字键盘键序 | verified（已装客户端参考截图 + PIE snapshot；洗牌机制未查明，仅记录） |
| C8/C9 | 底板 atlas / BTNTEXT 绑定 | verified（LXJ-726 / RunPanelCheck） |
| C10 | 旧基线差异比较 | closed_by_owner（不再作为验收项） |

## 6. 盲区（不冒充已验证）

- 数字键盘：已装客户端画面 4 2 3 / 5 8 1 / 9 7 6 的原因（洗牌/随机种子/客户端内配置）**未查明**；只按显示结果落地，不推导规则。
- 字体：SimSun 字形与原版点阵不同，owner 已豁免；不记为字形 verified。
- O2 保存账号 checked/unchecked 视觉与 18×36 条带上/下半区 UV 映射仍未读回；O3 提示/警告颜色无读回；O4 点击行为结果未验（不联网）；O5 PIE 合成事件非 OS 级；O6 Shipping 未重烤；O7 char_select(15)/char_make(36) 仅静态账本（char_make 3 项既有 `deviation_registered`）；O9 冷启动字体加载未验。
- 覆盖范围：已装客户端侧只读取文件与截图（未启动原客户端）；本机 PIE 读回与截图是 UE 侧证据。
