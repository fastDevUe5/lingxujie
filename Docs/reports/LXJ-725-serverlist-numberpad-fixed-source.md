# LXJ-725（P4-05）ServerListDlg.bin / NumberPad.bin 固定源解析、对齐与实现更新

- 任务卡：`Docs/tasks/LXJ-725-serverlist-numberpad-fixed-source.md`
- 基线提交：`3725da4f`（LXJ-724）
- 结果：`py Tools/original_import/p4_ui_alignment.py --check --self-test` → `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`，`SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)`。

## 1. 固定源：文件、解码与复现命令

研究区只读（研究 → 工程单向），本块未修改研究区任何文件；研究区资料表未同步更新，全部证据收在本报告。

| 逻辑 | 文件（研究区 `C:\Users\tk\Desktop\moxiang-study` 下） | 字节 | sha256 | version / type / version_base | 解码后 sha256 |
| --- | --- | --- | --- | --- | --- |
| 服务器列表 | `client/Image/InterfaceScript/ServerListDlg.bin` | 1726 | `44707b1e57627f3e5a002ae36f5fc0e77a5ac417004f8d627d43fd59087ef921` | 15044563 / 836 / 15042016 | `9e7cc62400bbf760427799593c471b294acba4876b91605fe3d09a0f92c67b6e` |
| 二级密码 | `client/Image/InterfaceScript/NumberPad.bin` | 6270 | `2c7f03237d4bece05f52317088c084c99adfb9eb5f0f69f36195bd2d000ae950` | 15048306 / 42 / 15042016 | `dd69be4175f25d7cbfcacf8753f666f7dec59bd481442c6e8624358f9e601aa6` |

- 解密：研究区 `Tools/mhfile_codec.py` 的 `decode_record()`（`aes-256-ecb`，`version_base=15042016`），解码后为 CP949 文本；`cp949` 解码文本副本：
  `Saved/AgentScratch/lxj725_ServerListDlg_cp949.txt`（76 行）、`Saved/AgentScratch/lxj725_NumberPad_cp949.txt`（272 行，含注释掉的旧值）。
- 复现命令（纯只读）：
  ```bash
  py Saved/AgentScratch/lxj725_decode_verify2.py
  # FILE ServerListDlg.bin bytes=1726 sha256=44707b1e...7ef921
  #   status=ok reason=none info=codec=... version=15044563 type=836 version_base=15042016 ...
  #   decoded bytes=1711 sha256=9e7cc624...c67b6e
  #   cp949_lines=76 first='...' point='#POINT 385 200 251 389'
  # FILE NumberPad.bin bytes=6270 sha256=2c7f0323...0ae950
  #   decoded bytes=6248 sha256=dd69be41...601aa6
  #   cp949_lines=272 first='...' point='#POINT 412 379 196 200'
  ```
  （期望：两文件 `status=ok`，sha 与上表一致；实际输出已核。）
- 文本 id 来源（研究区 `image_msg` 资料）：`471` 服务器列表、`472` 连接、`473` 退出、`475` 服务器名称、`1020` 二级密码、`221` 确认、`267` 删除、`1266/1267` 两行二级密码提示、`84–97` 数字 0–9（84=1、85=2、86=3、87=4、88=5、89=6、90=7、91=8、96=9、97=0）。
- 说明：`服务器名称`、`服务器列表`、`二级密码`、`连接`、`退出`、`确认`、`删除` 的文案取自 `image_msg`；`请输入二级密码。` 在 `image_msg` 中无对应 id，仅见 2026 参考截图；行号 1–4 与四个服务器名为运行时数据，不是固定源文本。

## 2. 资料表（固定源 → 现有实现 → 新实现）

### 2.1 `ServerListDlg.bin`

| 项 | 固定源（CN2025 脚本） | 旧实现（2026 截图量测） | 新实现（`Source/LingXuJie/LXJLoginWidget.cpp`） |
| --- | --- | --- | --- |
| 窗口 | `#POINT 385 200 251 389`（251×389，`#SCREENBASE 5` 中心锚点） | 251×388，offset (0,-27) | `Size 251×389`，`LayerSlot` 中心锚点/居中对齐，位置 `(0,-50)`（行 656-663） |
| 标题 | `STATIC POINT 15 3 0 0 FONTIDX 2 TEXT 471 服务器列表` SHADOW 1 | `14,3,180,26` | `15,3,180,26`，左对齐、15pt、白色（行 690） |
| 列表控件 | `LISTCTRL POINT 30 30 200 350`，`CREATE 2`，`COLS 2`，`ROWS 10`，`HEADHEIGHT 23`，`BODYHEIGHT 25`，`@BODYIMAGE`，`HEADIMAGE (0,484)-(580,600)`，`LISTOVERIMAGE (0,1016,257)-(1017,267)`，`LISTSCALE 200 2.5` | 无对应独立控件（手写在 CanvasPanel 上） | 保持手写（`UListView` 无官方等价）；列头条 `30,30,200,(23-3)` 视觉保留 |
| 列 0 | `INSERTCOLUMN 0 22 65`（行号列，文本 `^e`） | 行号框 `24,y,26,22` | 左对齐 `30,y,65,25`，13pt 居中/左对齐按原版 |
| 列 1 | `INSERTCOLUMN 1 475 120`（`服务器名称`） | 表头 `30,30,200,20` 居中、行名 `98,y,148,22` | 表头列 1 `95,30,120,23`（=30+65）左对齐；行名 `95,y,120,25` 左对齐（行 704/716/721） |
| 行 | `POINT 30 30` + `HEADHEIGHT 23` + `BODYHEIGHT 25` → 行顶 `y=53+25*i` | `82+25*i` | `Top = 53.f + 25.f * Row`（行 710）；数字/名称/行点击区随之 |
| 行点击区 | 行本身（无单独控件） | `20,Top-2,210,26` | 决定沿用实现（`30,Top,200,25`，与列表控件同宽），非固定源元素 → 见盲区 |
| 连接按钮 | `#POINT 40 350 75 19`，`TEXTXY 0 4`，`TEXTALIGN 2`，`TEXT 472 连接`，按钮三态图 `(702,209)-(777,227)` / `(702,228)-(777,246)` / `(702,249)-(777,267)`（75×18） | `41,349,74,19` | `40,350,75,19`（行 748） |
| 退出按钮 | `#POINT 140 350 75 19`，同三态图，`TEXT 473 退出` | `139,349,74,19` | `140,350,75,19`（行 755） |
| 底图/标题条 | `#BASICIMAGE (0,253,0)-(504,389)` 即 251×389 整图（窗口）+ `CAPTIONRECT 0 0 251 21` | 自绘近似底板 251×29 + 251×359 | 宽度同步 251（`ServerListTitleBar 251×29`、`ServerListBody 251×360`）；贴图本身仍是近似，不作像素级比对 |
| 选中色 | 无固定源颜色（运行时） | 选中黄 (1,0.93,0.17)，未选中白 | 不变 |

### 2.2 `NumberPad.bin`

| 项 | 固定源（CN2025 脚本） | 旧实现（2026 截图量测） | 新实现（`LXJLoginWidget.cpp`） |
| --- | --- | --- | --- |
| 窗口 | `#POINT 412 379 196 200`，`#OFFSET 0 -30`，`#SCREENBASE 5`，`#CAPTIONRECT 0 0 196 19` | 195×210，offset (1,-26) | `Size 196×200`，位置 `(0,-30)`（行 283-290） |
| 底板 | 窗口图 `(0,505,0)-(701,110)` 196×110 + 第二个 STATIC `POINT 0 110 196 100 BASICIMAGE (0,505,244)-(701,344)` 196×100 = 可见高 210（超出 `#POINT` 高 200 共 10 px） | 自绘近似 195×210 | 标题条 `0,0,196,20` + 主体 `0,20,196,190`（保持可见底图 210 行为；见偏差说明） |
| 标题 | `STATIC POINT 15 3 0 0 TEXT 1020 二级密码 FONTIDX 2` | `15,2,120,22` 16pt 白 | `15,3,120,22`（行 313） |
| 编辑框 | `EDITBOX POINT 38 35 120 21 BASICIMAGE (0,852,195)-(972,216) EDITSIZE 120 4 TEXTCOLOR 255 255 0 SECRET 1 READONLY 1 TEXTALIGN 2` | `37,33,124,23` 盒子 + 白字 12pt | 盒子 `38,35,120,21`（行 307），显示文本框 `38,35,120,21`，颜色改黄 `(1,1,0,1)`（行 315-318） |
| 关闭键 | `$BTN @Exit ID NUMBERPAD_BTN_CANCEL POINT 175 0 21 19`，三态图 `(0,899,133)-(920,152)` / `(899,113)-(920,132)` / `(920,113)-(941,132)`，无文字 | `170,1,22,22` 透明按钮字 "X" | `175,0,21,19`（行 334）；仍用文字 X，贴图未换（见盲区） |
| 数字键 | 9 键 `POINT 31/81/131, 65/90/115, 37 20`，`FUNC NumberPad_DlgFunc`，`TEXTXY 0 4 TEXTALIGN 2`，键序 `7 8 9 / 4 5 6 / 1 2 3`（`TEXT 90/91/96` 等） | `30+50c, 64+25r, 38×20`，键序 `4 2 3 / 5 8 1 / 9 7 6` | `KeyDigits = {{7,8,9},{4,5,6},{1,2,3}}`（行 338），放置 `31+50c, 65+25r, 37,20`（行 361） |
| 0 键 | `POINT 31 140 86 20`，`SCALE 1.15 1`，图 `(702,209)-(777,227)` 等 | `30,139,88,20` | `31,140,86,20`（行 369） |
| 删除键 | `POINT 131 140 37 20`，`TEXT 267 删除` | `130,139,38,20` | `131,140,37,20`（行 375） |
| 确认键 | `POINT 101 173 67 19`，`SCALE 1.2 1.1`，`TEXT 221 确认` | `100,172,68,22` | `101,173,67,19`（行 381） |
| 提示 1 | `STATIC POINT -390 215 998 20 FGCOLOR 255 255 0 FONTIDX 2 TEXTALIGN 2`（无 TEXT） | `-102.5,222,400,24` 黄 (1,0.95,0.1) 15pt | `-390,215,998,20`，黄 `(1,1,0,1)`（行 390） |
| 提示 2 | `POINT -390 250 998 20 FGCOLOR 0 255 0 TEXT 1266` | `-102.5,249,400,22` 绿 (0.1,0.95,0.2) 13pt | `-390,250,998,20`，绿 `(0,1,0,1)`（行 394） |
| 提示 3 | `POINT -390 270 998 20 FGCOLOR 0 255 0 TEXT 1267` | `-102.5,276,400,22` | `-390,270,998,20`（行 398） |
| 提示文字 | `1266` 二级密码仅用于游戏内， / `1267` 官方不会以任何形式要求玩家在“任何网页”中输入二级密码！；提示 1 文案只来自截图 | 同 | 文案不变 |

### 2.3 与 2026 截图的交叉核对（量测脚本 `Saved/AgentScratch/lxj725_measure3.py`、`lxj725_measure4.py`，仅 PIL 读像素）

- `Docs/reference/login_flow/01_server_list.png`（1441×921）：对话框外框 y=229..617（含 389 px），中心 (0,−50) 与客户区中心一致；表头深色条 x=626..825（200 宽，rel 30..229）、y=259..278（20 高，rel 30..49）→ 说明 `HEADHEIGHT 23` 中表头 20 px、余下 3 px 为间隔，现有表头条 `[30,30,200,20]` 正确，仅文字改动；数字墨迹 x=629..633、服务器名墨迹 x=694..、行墨迹 y=286/311/336/361（步长 25）与 `y=53+25i`（30+23 起始）一致。
- `Docs/reference/login_flow/04_second_password.png`（1434×917）：标题栏蓝条 y=341..360（20 高）、对话框顶边 y=340、底边 y=547..549 → 可见底板 340..549 共 210 px，而 `#POINT` 高 200：说明运行时底板图 110+100 溢出窗口 200（旧量测 195×210 的来源）；编辑框 rel y=35..55（21 高）、键盘三行 rel y=65..82 / 90..107 / 115..132、亮边 x 起 655/705/755（rel 31/81/131，宽 37）、0 键 rel y=140..157 —— 与固定源一致；提示黄字墨迹 rel y≈220..234（固定源 y=215 高 20 + 字体基线）、两行绿字 rel y≈250 / 270；水平中心 `-390+998/2=109`（rel 中心 98 + 11）。**可见键序为 4 2 3 / 5 8 1 / 9 7 6，与固定源脚本 7 8 9 / 4 5 6 / 1 2 3 不同（见 §4）。**

## 3. 改动文件与门禁

| 文件 | 改动 |
| --- | --- |
| `Assets/UI/login_ui/server_list_layout.json` | 重写为固定源 schema（`dialog{width 251,height 389,point,screenbase,windowbase,anchor,alignment,offset[0,-50],caption_rect,basic_image,title,list_ctrl{point,rows,cols,head_height,body_height,columns,head_image,list_over_image,list_scale},rows(samples),row_text_size,selected_color,normal_color},buttons[{id,key,text,text_id,rect,text_align,text_xy,atlas}],plate_source,source{kind CN2025 固定接口脚本, sha, decoded_sha, codec, previous, screenshot_cross_check, unknown_tokens, runtime_text_note}`）；保留 `plate_source` 近似说明与 `previous` 旧量测 |
| `Assets/UI/login_ui/second_password_layout.json` | 重写为固定源 schema（`dialog{width 196,height 200,point,offset[0,-30],caption_rect,basic_image,body_image,title,edit_box{rect,atlas_rect,edit_size,secret,readonly,align,text_color},close,keypad{rows,col_x,row_y,digit_size,zero,delete,confirm},prompts[3]{id,text,text_id,rect,font_size,color},behaviour}` + `source{...previous, screenshot_cross_check, keypad_label_note, unknown_tokens}`）；键序按固定源 `7 8 9 / 4 5 6 / 1 2 3`，颜色 `(1,1,0,1)` / `(0,1,0,1)` / `(0,1,0,1)` |
| `Tools/original_import/p4_ui_alignment.py` | `inv_server` 从 `list_ctrl` 推导 `header=[px+col0.width, py, col1.width, head_height]` 与行 `number=[px, py+head_height+i*body_height, col0.width, body_height]`、`name=[px+col0.width, …, col1.width, body_height]`（full 比较）；`inv_second` 读 `title.point` / `edit_box.rect`；docstring 更新；负例 `panel-status-tamper` 改为篡改 `char_make` 状态（`server_list` 全 matched 后旧负例不再被拒）；自测仍 15 例 |
| `Assets/OriginalClient/manifests/p4-ui-alignment.json` | 由 `Saved/scratch/build_p4_ui_ledger.py` 重生（不入库脚本）；`sources` 钉住新 JSON 与 C++ 的 sha256；`summary = {panels 5, elements 100, by_status {matched 97, deviation_registered 3}}`；`task` 保持 `LXJ-723` + `updated_by: LXJ-725 ...`（门禁要求 task 仍为 LXJ-723） |
| `Source/LingXuJie/LXJLoginWidget.cpp` | §2 两张表的“新实现”列（只改 ServerList / SecondPassword 字面量、颜色与键序，自检 `RunPanelCheck` 同步：尺寸/位置/列/行/按钮/键/提示文字 断言与 INFO 文案）；另加 7 处 `CheckPlacement`（两个标题、表头、显示文本、三条提示） |
| `Source/LingXuJie/LXJLoginWidget.h` | 两层注释同步固定源说明 |

未改：美术/贴图/资产基线、`Tools/audit_original_replica.py`、测试、其他面板几何、按钮贴图区域、`BTNTEXT` 颜色语义。

## 4. 偏差、决定与盲区

- **键序冲突（未查明）**：固定源脚本 `NumberPad.bin` 键位顺序为 `7 8 9 / 4 5 6 / 1 2 3`；2026 参考截图（`04_second_password.png`）可见为 `4 2 3 / 5 8 1 / 9 7 6`。研究区只有 `cNumberPadDialog.h` 对 `cNumberPadDialog` 的引用，无其实现源码，无法证明运行时是否洗牌/重映射。按 owner 裁决（版本来源统一以研究区 CN2025 固定源为准，2026 仅参考）采用固定源键序，并登记为本卡盲区；`second_password_layout.json.source.keypad_label_note` 与账本 `blind_spots` 已写明。**待解问题**：该键序差异的具体运行时机制/是否存在配置开关。
- **底板溢出 10 px**：固定源窗口 `#POINT` 高 200，而窗口底板图 196×110 + 第二个 STATIC 196×100 = 210；2026 截图实测可见底板 340..549=210 px。实现保持可见底板 210（标题条 20 + 主体 190），窗口 `SizeBox` 与槽位按 `#POINT 196×200`。CanvasPanel 不裁剪，提示文字 x=−390 已在界外是既有先例。
- **文字/颜色**：编辑框显示文本按 `EDITBOX TEXTCOLOR 255 255 0` 改为黄色；提示 1 黄 `(1,1,0,1)`、提示 2/3 绿 `(0,1,0,1)`；标题保持原实现 15/16pt；`BTNTEXT` 三色格式（`"id 225 225 225 255 255 150 255 255 0"`）语义未查明，未改按钮文字颜色（仍连接/确认金色、退出/删除/数字白）。
- **按钮贴图/底板贴图仍为近似**：固定源给出三态图 atlas 区域（如连接 `702,209–777,227` 等、关闭 `0,899…`），本块只改几何/文字/颜色，未替换贴图；`#LISTSCALE 200 2.5`、`HEADIMAGE 580×116`、`LISTOVERIMAGE (0,1016,257)-(1017,267)`、行号列 `TEXT ^e`、`CREATE 2` 等 token 的运行时语义未查明，已写入 JSON `unknown_tokens` 与账本 `blind_spots`。
- **行点击区**：决定按列表控件范围 `30,Top,200,25`（原为 `20,Top-2,210,26` 的手写近似，固定源行本身即 LISTCTRL 的行区域）；非固定源独立元素，不影响账本行（账本只记 number/name 两个列元素）。
- **行号/服务器名文本**：`1 2 3 4` 与 `剑啸苍穹(新服)/群雄逐鹿/金戈铁马/卧虎藏龙` 是运行时数据/2026 界面显示值，不是 CN2025 脚本内文本；保留为样本值并在 JSON `runtime_text_note` 标注。
- **研究区文档**：任务卡禁止写研究区，故未在研究区补资料表；资料表即本报告 §1–§2。
- **磁盘模块/RunTests**：C++ 字面量改动经 `powershell -File Tools/live_compile.ps1` → `Live coding succeeded` 在编辑器内生效，并在真实 PIE（`PlayMode_InEditorFloating`）验证；随后 `bash Tools/build_all.sh --skip-level` 因编辑器占用 DLL 失败（`LNK1104`），按“不擅自关闭编辑器”未再关闭重编，故本块未重跑 `RunTests.ps1`（无测试引用旧几何值，已 grep 确认）。下次 commandlet/打包前需正常构建一次。
- **打包 Shipping 副本**：未重烤、未启动启动器；PIE 验证只覆盖编辑器内。

## 5. 验证记录（命令 + 实际结果）

```text
py Saved/scratch/build_p4_ui_ledger.py
  WROTE .../Assets/OriginalClient/manifests/p4-ui-alignment.json elements=100 errors=0
  counts: {'matched': 97, 'deviation_registered': 3}
  panels: {'login_dialog': 'matched', 'server_list': 'matched', 'second_password': 'matched',
           'char_select': 'matched', 'char_make': 'deviation_registered'}

py Tools/original_import/p4_ui_alignment.py --check --self-test
  ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0
    screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested
  SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)

powershell -File Tools/live_compile.ps1
  Live coding succeeded            （编辑器 PID 5652 不变）

Tools/login_panel_check.py（真实 PIE，L_Login，PlayMode_InEditorFloating）
  LOGIN_PANEL: PASS failures=0
  INFO state server-list; ...; server list 251x389 centre (0,-50): title 服务器列表 @15,3;
    header 服务器名称 @95,30 120x23; rows 1 剑啸苍穹(新服) [yellow] / 2 群雄逐鹿 / 3 金戈铁马 / 4 卧虎藏龙;
    buttons 连接 40,350 75x19 / 退出 140,350 75x19;
    second password 196x200 centre (0,-30): title 二级密码; prompt 请输入二级密码。(-390,215 998x20);
    warnings ...; keypad UButton.OnClicked 7 8 9 / 4 5 6 / 1 2 3 + 0(wide @31,140 86x20)/
    删除(@131,140 37x20)/确认(@101,173 67x19)/close X(@175,0 21x19); masked display len=0

PIE 截图：Saved/Screenshots/lxj725_pie_serverlist.png（1442×932，SlateInspector Screenshot window w5）
  服务器列表 251×389 居中偏上、标题左对齐 rel 15、表头列 1 左对齐 rel 95、行号 rel 30、行名 rel 95、行距 25、按钮 40/140。
  已肉眼核对与 2026 参考 01_server_list.png 布局一致（贴图为近似自绘，非像素比对）。

py Tools/preflight.py           → PREFLIGHT: ready
bash Tools/log_scan.sh          → RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh     → RESULT: clean
py Tools/audit_data.py          → skill doc : matches FIXED_PAYLOAD_17（仍 1 条既有研究区输入哈希差异，非本块引入）
py Tools/harvest_skill.py --check → class register is up to date
```

收尾：`StopPIE` → 载回 `L_ReplicaMap17`（`LXJ722 LOAD_REPLICA True`）→ `Tools/reset_view.py` → `VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`；编辑器保持运行（不擅自关闭）。

## 6. 下一步候选

1. `original_client_alignment`：继续按固定源推进其余面板/行为（例如把按钮/底板贴图 atlas 与 `BTNTEXT` 颜色语义纳入；查明 NumberPad 运行时键序机制）。
2. `p4_runtime_extras`：补 ESC/悬停等交互路径、打包 Shipping 副本运行时读回、commandlet 正常构建 + RunTests。
