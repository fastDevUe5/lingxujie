# 创建界面素材包：已解码的 `$CHARMAKEDLG` 脚本 + 图集矩形（2026-12-16）

> 状态：**已实测**（固定客户端 `C:\Users\tk\Desktop\mx\MXCN_241028.exe` 解包的 `client/` 只读）。
> 这份文件是工程侧用到的**来源事实**；实现见 `Source/LingXuJie/LXJCreationWidget.cpp`（LXJ-500）。
> 研究区自己的规则/清单在 `C:\Users\tk\Desktop\moxiang-study`；本文件只记录已核实的结论与复现命令。

## 1. UI 脚本：`Image/InterfaceScript/CharMakeNewDlg.bin`

- 研究区 `Reports/mhfile-records.jsonl`：`status=decoded`，CMHFile `version=20161502 type=2459 payload_size=8630 version_base=20150413 mode=aes-256-ecb`，`decoded_text_kind=cp949`，`decoded_sha256=291c0e67f54e0ed75fa51c1cb0e07728432dba50a31c63e4f833bb5e0575d1ca`。
- 解码文本（cp949 → UTF-8，435 行）存于 `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（文本，入库）。
- 复现解码（用研究区的官方 CMHFile 编解码器，只读客户端文件）：
  ```bash
  py Saved/scratch/decode_charmake_script.py
  # 期望：status decoded ... text_kind cp949 sha256 291c0e67f54e0ed75fa51c1cb0e07728432dba50a31c63e4f833bb5e0575d1ca
  #       chars 8557 -> Saved/scratch/CharMakeNewDlg.decoded.txt
  ```
  （脚本在 `Saved/scratch/`，只做一次解码；研究区工具本身是 `Tools/mhfile_codec.py`。）
- 脚本关键值：`#POINT 772 0 251 389`、`#SCREENBASE 3`、`#WINDOWBASE 3`、`#OFFSET -15 90`、`#CAPTIONRECT 0 0 251 19`、`#MOVEABLE 1`。标题 `$STATIC` 在 `(15,3)`，`#FONTIDX 2`，`#FGCOLOR 255 255 255`，`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1`。**LXJ-588 锚定更正**：`#POINT` 的 y=0 与参考 07 的右上位置表明 `#OFFSET -15 90` 是内容区右上锚（top=90、右 15），不是旧文档推断的右下；CharSelect 的 `#POINT 827 0 197 345` / `#OFFSET -15 90` 同理。

## 2. 图集：`Image/2D/1.tif` = page 0

- `#BASICIMAGE ( page x1 y1 x2 y2 )`：**第一个数是图集页（0 起），后四个是像素矩形**。
  `$CHARMAKEDLG` 的 `#BASICIMAGE ( 0 253 0 504 389 )` = page 0、矩形 `(253,0)-(504,389)`，正好 251×389。
- 所以 `#BASICIMAGE ( 0 882 174 983 195 )` = 同页 `(882,174)-(983,195)` = 101×21 的值框底图。
- 8 张编号页都是 1024×1024；TIF 实际是**每像素 4 个 8-bit 样本**（`SamplesPerPixel=4`、`BitsPerSample=(8,8,8,8)`、`ExtraSamples=0`、未压缩）。Pillow 会把第 4 通道丢掉（显示为 RGB），必须按原始条带读成 RGBA。
  第 4 通道是透明度**实测**：对话框主体 `(76,76,76,179)`（2025 1.tif；**2026 1.tif 为 `(76,76,76,195)`**，见下）、标题栏 `(53,81,102,255)`、叶形箭头外侧 alpha 0；叠在品红上可看到主体透明、标题栏/边框/角饰不透明。
- **2026 重取（LXJ-764，D41 验收基准）**：`Tools/prepare_charmake_atlas.py` 默认源已改为 2026 已装客户端 `C:\MoyoI\新墨香\Image\2D\1.tif`（sha256 `ab650b69…`；2025 固定源 `5b560d79…` 可用 argv[1] 显式传入复现旧 PNG `d6d21c8f…`）。2025→2026 整图差 154,778 px；实现用到的 rect 内**只差 alpha**（RGB 0 差）：对话框底（创建/服务器列表）`(253,0)-(504,389)` 89,431/97,639 px（86,625 px α+16：179→195）、选角/二级密码底 `(505,0)-(701,345)` 60,486/67,620 px（同样 α+16）、按钮/关闭/数字键/退出角 6–9 px α→0、四角 α→0；用到 rect 外另有 4,043 px 含 RGB 差（未用 art）。台账 `Assets/OriginalClient/manifests/ui-atlas-2026-apply.json`（`py Tools/ui_atlas_2026_apply.py --check`）；UE 重导 `Tools/build_charmake_atlas.py` 后导出回读 == 2026 PNG 1,048,576/1,048,576 像素（`X.APPLY.UI_2026`）。
- 复现提取（项目内工具，纯标准库，不依赖 Pillow）：
  ```bash
  py Tools/prepare_charmake_atlas.py
  # 期望：TIFF 1024x1024 samples=4 extra=0
  #       wrote Assets\UI\char_make\T_CharMakeAtlas.png (294913 bytes) sha256=d3ee52fa2d8f623cc2026b248653f90c7d576191f0595499937db4f112e4a3f3
  #       RGBA sha256=6b1c7e29f6ebb525cd0d8c389669ba99487aa5db67d074f4914110925731d3fb
  #       alpha sample: dialog body=195 titlebar=255
  # 2025 固定源复现（旧 PNG）：py Tools/prepare_charmake_atlas.py C:\Users\tk\Desktop\moxiang-study\client\Image\2D\1.tif <out.png> -> sha256=d6d21c8f…
  ```
  输出是导入源（`Assets/` 的二进制不入库）。

### 用到的矩形（page 0 = 1.tif，像素坐标含左上、不含右下）

| 元件 | 矩形 (x1,y1)-(x2,y2) | 尺寸 | 备注 |
| --- | --- | --- | --- |
| 对话框底图 | (253,0)-(504,389) | 251×389 | 主体 alpha 179（2025 1.tif）/ 195（2026 1.tif，LXJ-764 已按 2026 重取；场景透出） |
| 值框底图 | (882,174)-(983,195) | 101×21 | `$STATIC` 在值文字上方 5 px |
| 名字输入框底图 | (852,195)-(972,216) | 120×21 | `#EDITSIZE 100 16`，文字 `#TEXTXY 10 0` |
| 按钮（normal） | (791,152)-(847,171) | 56×19 | 重名检查 / 创建 / 取消共用 |
| 按钮（hover） | (791,171)-(847,190) | 56×19 | |
| 按钮（pressed） | (791,191)-(847,209) | 56×19 | |
| 左箭头（normal） | (604,612)-(626,631) | 22×19 | 按钮点 25×15 |
| 左箭头（hover） | (604,631)-(626,650) | 22×19 | |
| 左箭头（pressed） | (604,650)-(626,669) | 22×19 | |
| 右箭头（normal） | (627,612)-(649,631) | 22×19 | |
| 右箭头（hover） | (627,631)-(649,650) | 22×19 | |
| 右箭头（pressed） | (627,650)-(649,669) | 22×19 | |
| 数值条底图 | (706,327)-(813,342) | 107×15 | `$STATIC` 在 (85,271)/(85,301) |
| 数值条手柄 | (816,330)-(828,342) | 12×12 | `$GUAGEBAR` 在 (95,275)/(95,305) 157×12 |
| 旧名字框（已注释） | (671,376)-(807,397) | 136×21 | 脚本里 `@#BASICIMAGE` 停用 |

- 被 `@` 注释掉的还有：衣服/鞋两行（含它们的所有箭头），以及旧的 `#BASICIMAGE` 输入框；脚本里当前生效的就是上表 + 标题/标签/值文字。
- 选项文字 id（`#TEXT`）：标题 173、名称 38、性别 51、发型 41、脸型 42、武器 44、身高 52、体型 53；按钮 `#BTNTEXT`：检测 33、创建 50、取消 224。对应中文文本见 §3b（`image_msg.bin`，LXJ-501 已核实）；**选项值**（侠士/啡色短发1/鹰眼1/剑…）见 §3c。

## 3. 导入到 UE

- 资产：`/Game/UI/CharMake/T_CharMakeAtlas`（由 `Assets/UI/char_make/T_CharMakeAtlas.png` 用官方 `TextureTools.import_file` 导入）。
- 设置（官方）：`lod_group=TEXTUREGROUP_UI`、`mip_gen_settings=TMGS_NO_MIPMAPS`、`compression_settings=TC_EDITOR_ICON`（UserInterface2D/RGBA）、`srgb=True`；尺寸 1024×1024。
- 代码里用 `FSlateBrush::SetUVRegion` 选矩形（`LXJCreationWidget.cpp` 的 `MakeAtlasBrush`）；资产缺失时保留旧的深色兜底背景/文字按钮（不崩）。
- 改面板后：`powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（只改 .cpp，无类布局变化 → Live Coding）；浮窗 PIE + `SlateInspectorToolset` 验收。

## 3b. UI 文本表：`Image/image_msg.bin`

- 接口脚本里的 `#TEXT 173` / `#BTNTEXT 50` 等 id 解析在这张表里：CMHFile `version=20270716 type=18468 payload=22117 base=20230131 mode=aes-256-ecb`，解码为 **GBK** 文本（每行 `id<TAB>文本`；`image_msg.bin` 文本表解码实测）。
- 复现：
  ```bash
  py Tools/prepare_ui_text.py
  # 期望：decoded 22117 bytes as gbk ...；打印 33 检测 / 38 名称 / 41 发型 / 42 脸型 / 44 武器 /
  #       50 创建 / 51 性别 / 52 身高 / 53 体型 / 173 创建角色 / 224 取消；写 Assets/UI/char_make/ui_text_ids.tsv
  ```
- 创建面板用到的 id（**已核实**）：`33 检测`、`38 名称`、`41 发型`、`42 脸型`、`44 武器`、`50 创建`、`51 性别`、`52 身高`、`53 体型`、`173 创建角色`、`224 取消`。
  **旧工程文档/代码里的「名字 / 头发 / 脸 / 体格 / 重名检查」是转写偏差**，2026-12-16 起已按上表改正（LXJ-501）。
- `image_msg.bin` 里**没有**创建选项的中文名（如 侠士/啡色短发1/鹰眼1）；那些来自 `Resource/Client/CharMake_SelectOption.bin`（见 §3c）。

## 3c. 选项值表：`Resource/Client/CharMake_SelectOption.bin`

- 固定客户端文件 CMHFile `version=20151167 type=42 payload_size=712 base=20150413 mode=aes-256-ecb`，sha256
  `9e81996a1ae4623cfb1e776c34d3a79d80636c663b55e1bdb643254a423268bf`；payload 为 GBK 文本：8 行，每行
  `<count>\t<CMID_*>` + `<count>` 组 `<label>\t<dwData>\t<dwHelperData>`，共 42 项。
- 发型/脸型标签含 1 基尾号（`啡色短发1`…`黄色饿狼8`、`鹰眼1`…`奇特8`），性别/衣/鞋/武器没有；
  客户端 `SetStaticText(Value->strName)` 原样显示。
- 工程快照：`Assets/UI/char_make/char_make_options.tsv` →
  `Assets/UI/char_make_options.json` → `Assets/UI/CharMakeOptions.csv` → `/Game/UI/DT_CharMakeOptions`。
- 复现：
  ```bash
  py Tools/prepare_char_make_options.py
  # 期望：status=decoded version=20151167 type=42 payload=712 base=20150413 aes-256-ecb；8 groups, 42 options
  py Tools/creation_data.py --check
  # 期望：data matches the models (5 part categories, 8 named option groups)
  ```

## 3d. 登录条：`Image/2D/login_bar_{tm,bm}_1024.tif`（LXJ-506）

- 固定客户端 `CharMake.cpp:58-59` 载入 `image/2D/login_bar00.TIF`（顶）与 `login_bar02.TIF`（底），`AfterRender`
  在 1024×768 设计格画在 `(0,0)` 与 `(0,640)`；每条 1024×128。固定客户端对应文件：
  `login_bar_tm_1024.tif`（sha256 `00c25ddf…`，opaque rows 0..75，顶条）、`login_bar_bm_1024.tif`
  （`3271c6c3…`，opaque rows 52..127，底条）、`login_bar_bm_logo_1024.tif`（底条带厂牌，未用）。
- 两者与 1.tif 同样是未压缩 8-bit 4 样本 TIFF（第 4 通道 alpha）。
- `py Tools/prepare_login_bars.py` → `Assets/UI/char_make/T_LoginBarTop.png`（`ba618cb9…`）、
  `T_LoginBarBottom.png`（`4e615796…`）→ `/Game/UI/CharMake/T_LoginBarTop/Bottom`
  （`TEXTUREGROUP_UI` / `TMGS_NO_MIPMAPS` / `TC_EDITOR_ICON` / sRGB）→ `LXJCreationWidget.cpp` 的
  `LoginBarTop`（anchors 0,0–1,0，offsets 0,0,0,128）与 `LoginBarBottom`（anchors 0,1–1,1，offsets 0,−128,0,128）。
- 实测（浮窗 PIE 1286×760）：SlateInspector 两条 image `pos=643,371 size=1362,128` 与 `pos=643,973 size=1362,128`；
  截图 `Saved/Screenshots/LXJ506_login_bars.png`。

## 3e. 助手「香香」与武器提示气泡（LXJ-514）

**来源（固定客户端，只读）**：

| 文件 | sha256 | 内容 |
| --- | --- | --- |
| `Image/2D/helper.tif` | `a5300044…` | 512×128 未压缩 RGBA（4 样本）TIFF，6 帧 60×80 精灵（透明底） |
| `Image/image_path.bin` | `a1209a94…` | CMHFile base 20230131 文本表；index **22** → `./image/2D/helper.tif 512 128` |
| `Image/InterfaceScript/Helper.bin`（`$HELPER`） | `7e2270f8…` | `#SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 116`；`#HELPERINFO 10 500 60 80 5000`；`$MOTION { #MOTIONINFO 0 6; 6× #ADDSPRITE 22 <rect> 100 }`：rect (67,25)-(127,105)、(131..191)、(195..255)、(259..319)、(323..383)、(387..447)，y 25..105 |
| `Image/InterfaceScript/34.bin`（`$HELPERSPEECHDLG`） | `6d75d928…` | `#POINT 100 100 225 391`；`#SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 -50`；`#ACTIVE 0`；`#AUTOCLOSE 0`；`#LINEHEIGHT 20`；`#TEXTRECT 10 15 202 385`；`#BALLOONIMAGEBORDER 8`；`#BALLOONIMAGETOP/MIDDLE/BOTTOM` 各 3 片（page 0 = 1.tif：(555,393)-(563,401)(564,393)-(565,401)(567,393)-(575,401) / (555,403).. (564,403).. (567,403).. / (555,407).. (564,407).. (567,407)-(575,415)）；`#BALLOONIMAGETAIL (0 579 393 594 409)`；`$BTN HSI_EXITBTN #POINT 295 0 13 13` 三态 `(925,11)-(938,24)` / `(925,24)-(938,37)` / `(925,37)-(938,50)` |
| `Image/HelperSpeech_List.bin`（`$SPEECH`） | `245d692c…` | 150 页：`#PAGEINFO n 1 0` + `#DIALOGUE n`（n=1..150 同号） |
| `Image/Helper_Msg.bin` | `3e85fae0…` | **blocked**：CMHFile base 15042016 密钥未知（研究区 145 个 blocked 之一）→ 150 条对话文字不可解码 |

客户端行为（`Saved/scratch/original_render_audit/CharMakeFull.cpp:79-80`、`CharMakeManager.cpp:413-438`）：`Init` 后
`HELPERMGR->Init(); HELPERMGR->ShowRespect(1, FALSE);`；武器行变化（CE_WEAPON）时 `HELPERMGR->SetActive(TRUE)`，且仅当
`pHelpDlg->IsListEmpty()` 时 `ChangeSpeechDlg(option->dwHelperData, FALSE)`——`dwHelperData` 武器依次 **2,4,3,5,6,7**
（剑/拳/刀/枪/弓/暗器，`char_make_options.tsv`）；气泡已开（列表非空）时再切武器不换页；`Release()` 在离开创建状态时调用。

**工程实现**：

- `py Tools/prepare_helper_ui.py`（`--check` 复验）：解码校验上表并写
  `Assets/UI/char_make/helper_ui.json`（常量快照）+ 两个 PNG（入库的只有 JSON/脚本）：
  - `Assets/UI/char_make/T_HelperSprite.png` 512×128 RGBA（`helper.tif` 原始条带直读，sha `55f78535…`）；
  - `Assets/UI/char_make/T_HelperBalloon.png` 33×33 RGBA —— 9 片图集切片折叠成 **9-slice 贴图**（8 px 边 + 17 px 中心 +
    8 px 边，中心 rgba 240,240,240,255，sha `c2de8825…`）。原因：原切片是 1 px 细条（中间 1×1），直接按 UV 区域拉伸会被
    Slate 双线性滤波洗成半透明（首次 PIE 实测气球透出场景）；折叠后配 `FSlateBrush DrawAs=Box, Margin 8/33` 填充不透明。
  - `py Tools/build_helper_ui.py`（`bash Tools/uepy.sh Tools/build_helper_ui.py`，幂等）：官方 `AssetImportTask` +
    `TextureFactory` 导入 `/Game/UI/CharMake/T_HelperSprite`、`/Game/UI/CharMake/T_HelperBalloon`（`TEXTUREGROUP_UI`、
    `TMGS_NO_MIPMAPS`、`TC_EDITOR_ICON`、`sRGB=True`，同 T_CharMakeAtlas）；输出 `HELPER_UI_TEXTURE: PASS (2 texture(s))`。
- `LXJCreationWidget.h/.cpp`（**类布局变化 → 真实 UBT + 重启编辑器**，模块 18:41:06）：
  - `HelperSprite`（`UImage`，T_HelperSprite 6 帧 UV 选区，`NativeTick` 100 ms/帧循环）：根画布锚左中（`#SCREENBASE 4`
    → anchors (0,0.5)，position (10,116) → 1024×768 下 (10,500)-(70,580) 与 `#HELPERINFO 10 500` 一致，槽 60×80）；
  - `HelperSpeech`（`UCanvasPanel`，初始 `Collapsed` = `#ACTIVE 0`）：锚左中 position (10,-50) → (10,334)，225×391；
    `HelperBalloon`（T_HelperBalloon Box brush）+ `HelperBalloonTail`（atlas (579,393)-(594,409)，放底边左侧外探 8px）+
    `HelperSpeechText`（TEXTRECT (10,15)-(202,385)，行高 20，**文字留空**：Helper_Msg blocked）+ `HelperSpeechClose`
    （13×13 三态按钮，放气泡右上角，`OnHelperSpeechClose` → 隐藏清空）；
  - 行为：`StepChoice`/`SetSelection` 改变 `Weapon` 且 `HelperSpeechPage == 0` → `ShowHelperSpeech(Weapon)` 打开该武器
    `dwHelperData` 页（`WeaponHelperData[6] = {2,4,3,5,6,7}`）；已开时忽略后续武器变化（`IsListEmpty` 语义）；关闭按钮 →
    隐藏并清零；`ResetSelection`/取消 → 隐藏（对应 `Release`）。
  - `CharMakePanelCheck` 新增段：精灵贴图/槽位、气泡槽位、初始隐藏、武器右一次→page 4 且可见、再右两次→仍 page 4、
    关闭按钮→隐藏、关闭后再右→武器 4 page 6、Reset→隐藏、`SetSelection` 1..5 各页（4/3/5/6/7）齐、文字为空；
    `INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5`。

**实测**：`py Tools/prepare_helper_ui.py --check` → `HELPER_UI_PREPARE: PASS (... balloon tile: 33x33 ... centre rgba
[240, 240, 240, 255])`；`bash Tools/uepy.sh Tools/build_helper_ui.py` → `HELPER_UI_TEXTURE: PASS (2 texture(s))`；
`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（module 18:41:06）；重开编辑器后 `CHARMAKE_SCENE: PASS
failures=0`、`CREATION_WEAPONS: PASS`、浮窗 PIE `CHARMAKE_PANEL: PASS failures=0 | INFO helper: sprite=1 initial_hidden=1
weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5`；SlateInspector 树：初始 `image ... size=60,80`
（helper），点武器右箭头 `b27` 后出现 `image ... size=225,391`（气球）+ `image ... size=15,16`（尾）+ `button ... size=13,13`
（关闭），点关闭后三者消失、helper 仍在；三次快速截图 diff 显示精灵帧在推进。截图 `Saved/Screenshots/LXJ514_pie_helper.png`
（默认：香香在左侧 mid 区域）、`LXJ514_pie_helper_speech.png`（武器 拳：白色不透明气泡 225×391 + 左下尾 + 右上关闭按钮）、
`LXJ514_pie_helper_closed.png`（关闭后）。`log_scan RESULT 0`（新增 allowlist：`SlateInspectorToolset: Could not resolve
ref 'w3'` 一次，探针误用）。

**盲区（推断，不得声称与原作一致）**：**气泡文字为空**（Helper_Msg.bin base 15042016 未知密钥，研究区 blocked；不编造）；
锚点语义（`#SCREENBASE 4` = 左中锚 → offset (10,116) 得 (10,500) 与 HELPERINFO 吻合）由 Helper.bin 数值反推，未从客户端源码
证实；气泡位置 (10, 0.5H-50)、尾图位置（脚本无坐标，放底边左侧）、`#BTN #POINT 295 0` 超出 225 宽（改放气泡右上角）、
`#HELPERINFO` 末尾 `5000` 的含义、`ShowRespect(1, FALSE)` 的 respect 语义（表情/动作）、文字颜色（脚本无 #FGCOLOR）
均未验证；气泡逐页翻页/自动关闭（`#AUTOCLOSE 0`）未做；无原始截图可逐像素对照。

## 3f. 选角面板：`Image/InterfaceScript/CharSelectDlg.bin`（LXJ-521，2026-12-18）

- 来源（固定客户端只读）：`CharSelectDlg.bin` CMHFile `version=20153514 type=42`（cp949）sha256 `a54ce8af…`，
  decoded sha256 `980c0db10d5471ee69fed019265f8e425723b842dfc40554a1c7946f0de15640`；文本 id 取自 `Image/image_msg.bin`
  （decoded sha `185524df…`）：171 选择角色、27 选择角色、26 创建角色、28 删除角色、29 连接、30 注销。
  解码文本的**外层 `$DLG` 缺最后一个 `}`**（14 个 `{` / 13 个 `}`），客户端脚本解析器容忍；`prepare_char_select_ui.py`
  的块解析对外层允许 EOF 闭合，内层仍必须配平。解码文本 `Assets/UI/char_select/CharSelectDlg.decoded.txt`，
  布局常量 `Assets/UI/char_select/char_select_layout.json`（`py Tools/prepare_char_select_ui.py --check` →
  `CHAR_SELECT_UI_PREPARE: PASS (CharSelectDlg 197x345, 5 slots, 4 buttons, texts 171/27/26/28/29/30)`）。
- 复用 `/Game/UI/CharMake/T_CharMakeAtlas`（`Image/2D/1.tif` page 0，已导入；无新贴图导入）。

| 元件 | 脚本值 | 图集/文本 |
| --- | --- | --- |
| 对话框 | `#POINT 827 0 197 345`、`#SCREENBASE 3 #WINDOWBASE 3 #OFFSET -15 90`、`#CAPTIONRECT 0 0 197 19`、`#MOVEABLE 1` | 底图 `(505,0)-(701,345)` |
| 标题 | `$STATIC (15,3)`、`#FONTIDX 2`、`#SHADOW 1 (1,1)` | `#TEXT 171` = 选择角色 |
| 标签 | `$STATIC (67,107) 61×11` | `#TEXT 27` = 选择角色 |
| 左/右静态图 | `(14,103) 46×19`、`(136,103) 46×19` | `(928,88)-(974,107)`、`(943,128)-(989,147)` |
| 创建角色 | `$BTN (24,37) 146×19`、`#TEXTXY 37 4`、白色 225,225,225 | 文本 26；三态 `(702,267)-(848,286)/(702,286)-(848,305)/(702,305)-(848,324)` |
| 删除角色 | `$BTN (24,62) 146×19`、`#TEXTXY 43 4` | 文本 28（**禁用**：无持久化/服务端，不假删除） |
| 5 个角色槽 | `$PUSHUPBTN (24,130/155/180/205/230) 146×19`、`#TEXTXY 6 4`、`CS_BtnFuncFirst..FifthChar` | 无文本 id（运行时填角色名）；槽 0 = 已提交 `FLXJCharacterDef.Name`，槽 1–4 禁用 |
| 连接 | `$BTN (24,270) 146×19`、`#TEXTXY 63 4`、黄色 225,225,0 | 文本 29；有 def → `EnterWorld()`，无 def 记 `SELECT: connect ignored (no committed character)` |
| 注销 | `$BTN (24,295) 146×19`、`#TEXTXY 58 4` | 文本 30；`BeginLogin()` |

- 实现：`Source/LingXuJie/LXJSelectWidget.*`（UMG C++ 树；`ULXJPanelButton` 三态图集按钮；`RefreshFromFlow` 更新槽 0 并保留
  `SELECT_PROMPT: has_def=.. name=..` 日志；创建/连接/注销/槽 0 回调记 `SELECT: ...` 日志并调 `ULXJFlowSubsystem`）。
  `LingXuJie.SelectPanelCheck`（控制台，写 `Saved/scratch/select_panel_check.txt`）+ `Tools/select_panel_check.py` 读回
  197×345/锚点 (-15,-90)/back 图/标题标签/按钮文本与禁用态/槽 0 文本。
- 验证（浮窗 PIE `L_CharSelect`）：

```bash
py Tools/prepare_char_select_ui.py --check
# 期望：CHAR_SELECT_UI_PREPARE: PASS (CharSelectDlg 197x345, 5 slots, 4 buttons, texts 171/27/26/28/29/30)
bash Tools/uepy.sh Tools/select_panel_check.py        # 无 def PIE
# 实测：SELECT_PANEL: PASS failures=0 | INFO dialog 197x345 anchor (1,1) pos (-15,-90); title/header 选择角色; buttons create/connect/logout enabled, delete disabled; slots 5 slot0=(empty)
bash Tools/uepy.sh Tools/select_panel_check.py        # 有 def（flow commit 选角校验）PIE
# 实测：SELECT_PANEL: PASS failures=0 | … slots 5 slot0=选角校验
```

- 实测：浮窗 PIE 无 def：`SELECT_PROMPT: has_def=0 name=-`、`SelectEnterKey` → `SELECT: enter ignored (no committed character)`、
  `SelectEscapeKey` → `SELECT: escape -> login` / `FLOW: travel -> /Game/Maps/L_Login (has character = no)`、Click 连接 →
  `SELECT: connect ignored (no committed character)`；截图 `Saved/Screenshots/LXJ521_select_nodef.png`。有 def（PIE 内 Python
  `LXJFlowSubsystem.commit_character(name=选角校验 sex=0 hair=2 face=1 height=0.35 build=0.70)`）→ `SELECT_PROMPT: has_def=1
  name=选角校验`；SlateInspector Snapshot：`window … [ref=w4]` 下 `image size=197,345`、`text 选择角色`×2、`button 创建角色`、
  `button 删除角色 [disabled]`、槽 0 `button 选角校验` + 4 个 disabled 槽、`button 连接`、`button 注销`；截图
  `Saved/Screenshots/LXJ521_select_panel.png`。真实 Slate Click：槽 0 → `SELECT: slot 0 clicked name=选角校验`；连接 →
  `SELECT: connect -> world` / `FLOW: enter world with committed character`；注销 → `SELECT: logout -> login` / `FLOW: travel
  -> /Game/Maps/L_Login`；创建角色 → `SELECT: button create -> character creation` / `FLOW: travel -> /Game/Maps/L_CharMake`。
  `bash Tools/run_tests.sh` → `completed=23 failed=0 / ALL TESTS PASSED`（module 13:57:51）。
- 盲区：`L_CharSelect` 背景仍是空图 + 日光（97 号洞窟/泰坦王座地图未建，另案）；没有 5 个真实角色槽、删除、持久化/服务端
  （槽 1–4 禁用、删除禁用、连接无 def 拒绝）；右/左静态图与标签 27「选择角色」的客户端运行时语义（槽位名/翻页？）未从源码
  核实，只按脚本原值摆放；`#MOVEABLE 1` 拖动未做；`#BTNCLICKSOUND` 未做；无原作截图逐像素对照。

## 3g. 登录面板：`Image/InterfaceScript/IDDlg.bin`（LXJ-522，2026-12-18）

- 来源（固定客户端只读）：`Image/InterfaceScript/IDDlg.bin` CMHFile `version=20152059 type=42`（cp949）sha256
  `4e6cbd94006bb1d5e0160dd64ad5f24ca7c8bd91dca78e087d978eaa7295c418`，decoded sha256
  `e5531d5dfb084226af6049efd0c21309f6ce6bb15f2ba87c44a9641cc0324a91`（1604 bytes / 1598 chars）；
  文本 id 取自 `Image/image_msg.bin`（sha256 `bf81d0d098c7255231dd1969cbc91e6934059752c1a32cc24c62ca7b424a9af8`，
  decoded sha256 `185524df0360608fb353cc85c7ca72cd8d5db5e71b50e86da551c634f57028a0`）：
  170 连接、23 账号、24 密码、25 登录、224 取消。
- 落盘（`Tools/prepare_login_ui.py`，`--check` 可复算）：`Assets/UI/char_login/IDDlg.decoded.txt`（解码文本，UTF-8 LF）与
  `Assets/UI/char_login/char_login_layout.json`（源哈希 + 原始常量 + 解析文本）。
  ```bash
  py Tools/prepare_login_ui.py --check
  # 实测：CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)
  py Saved/scratch/lxj522_verify.py
  # 实测：LOGIN_UI_VERIFY: PASS (IDDlg 197x150, texts 170/23/24/25/224, 3 statics, 2 editboxes, 2 buttons)
  ```
- 脚本原值（`$DLG MT_LOGINDLG`）：
  - `#POINT 412 279 197 150`、`#SCREENBASE 5 #WINDOWBASE 5 #OFFSET 0 -30`、`#CAPTIONRECT 0 0 197 19`、
    `#BASICIMAGE (0 702 0 899 150)`、`#MOVEABLE 1`、`#ACTIVE 0`；
  - `$STATIC`：标题 `(15,3,0,0)` `#TEXT 170`（连接，`#FGCOLOR 255 255 255`、`#FONTIDX 2`、`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、
    `#SHADOWTEXTXY 1 1`）；标签 `(20,42,30,18)` `#TEXT 23`（账号，`#TEXTALIGN 1`）；标签 `(20,74,30,18)` `#TEXT 24`（密码，`#TEXTALIGN 1`）；
  - `$EDITBOX`：`MT_IDEDITBOX` `(58,41,120,21)` `#EDITSIZE 300 200` `#TEXTCOLOR 255 255 255 255 255 255` `#FUNC MT_EditReturnFunc`；
    `MT_PWDEDITBOX` `(58,73,120,21)` `#EDITSIZE 100 16` `#SECRET 1` `#TEXTCOLOR 255 255 255 255 255 255` `#FUNC MT_EditReturnFunc`；
    两者 `#BASICIMAGE (0 852 195 972 216)`（120×21）；
  - `$BTN`：`MT_OKBTN`/`MT_LogInOkBtnFunc` `(37,114,56,19)` `#BTNTEXT 25 225 225 225 …` `#TEXTXY 11 4` `#TEXTALIGN 2`；
    `MT_ENDBTN`/`MT_ExitBtnFunc` `(107,114,56,19)` `#BTNTEXT 224 225 225 225 …` `#TEXTXY 16 4` `#TEXTALIGN 2`；三态图
    `(791,152)-(847,171)` / `(791,171)-(847,190)` / `(791,191)-(847,209)`。
- **锚点推断（未从客户端源码证实）**：`#SCREENBASE 5` 记为居中锚：`(1024-197)/2 ≈ 412`、`(768-150)/2 - 30 = 279` 与 `#POINT`
  吻合；LXJ-523 将按 anchors/alignment `(0.5,0.5)`、position `(0,-30)` 摆放。`#TEXTALIGN 1`/`#TEXTXY`/`#EDITSIZE`/`#MOVEABLE 1`/
  `#BTNCLICKSOUND` 的运行时语义未验证；本卡只做数据落盘，不建 UI（LXJ-523）。
- **实现（LXJ-523，2026-12-18 实测）**：`ULXJLoginWidget`（`Source/LingXuJie/LXJLoginWidget.h/.cpp`）按上述原值建 UMG：`LoginDialogSize`
  197×150 anchors/alignment `(0.5,0.5)` position `(0,-30)`、`LoginDialogBack` 图集 rect `(702,0)-(899,150)`、`LoginTitle` 连接、
  `LoginIdLabel`/`LoginPasswordLabel` 账号/密码、`LoginIdBox`/`LoginPasswordBox`（`UEditableTextBox`，底图 `(852,195)-(972,216)`，密码
  `SetIsPassword(true)`，位置 `(58,41)/(58,73)` 120×21）、`Button_Login` 登录 `(37,114,56,19)`、`Button_Cancel` 取消 `(107,114,56,19)`
  禁用；登录按钮回调 `StartCharMake()`；`ALXJLoginGameMode` Tick 创建 widget（`AddToPlayerScreen(10)`）、保留 `LOGIN: HUD up`（`NativeConstruct`）
  与 Enter 边沿 `LOGIN: enter -> character creation`。`LingXuJie.LoginPanelCheck` + `Tools/login_panel_check.py` 读回。浮窗 PIE
  `LOGIN_PANEL: PASS failures=0 | INFO dialog 197x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码; editboxes id(visible)/pwd(secret); buttons login enabled, cancel disabled`；
  SlateInspector Snapshot `w4`：text 连接/账号/密码、textbox `tb1/tb3` `(1245,672)/(1245,702)` 120×21、button 登录 enabled（`b50`）/取消
  disabled（`b51`）；真实 Click `b50` → `LOGIN: button login -> character creation` / `FLOW: travel -> /Game/Maps/L_CharMake`；第二轮
  `SelectEnterKey` → `LOGIN: enter -> character creation` / `FLOW: travel -> /Game/Maps/L_CharMake`；截图 `Saved/Screenshots/LXJ523_login_panel.png`。
  构建时发现 UBT unity 把 `LXJSelectWidget.cpp` 与 `LXJCreationWidget.cpp` 合并导致匿名命名空间辅助名冲突，select 侧已全部改 `Select*`
  前缀（L103）。

## 3h. 对话框标题栏拖动（`#MOVEABLE 1`，LXJ-525，2026-12-18）

- 固定客户端三个 `$DLG` 都标 `#MOVEABLE 1` + `#CAPTIONRECT 0 0 W 19`（`CharMakeNewDlg.bin` 251×389、`CharSelectDlg.bin`
  197×345、`IDDlg.bin` 197×150）；原实现三个面板都固定。共享头 `Source/LingXuJie/LXJDialogDrag.h`（inline：按大小盒名取
  `UCanvasPanelSlot`、`FGeometry::AbsoluteToLocal` 转本地鼠标、`ClampPosition` 夹在视口内、`IsUnderHandle` 限制只在标题热区起拖）。
  三个面板 `BuildTree` 在底图之后加透明可命中 `UImage`（`LoginDialogDrag`/`SelectDialogDrag`/`CreationDialogDrag`，`(0,0,W,19)`、
  `ESlateVisibility::Visible`）；三个 `UUserWidget` 覆盖 `NativeOnMouseButtonDown/NativeOnMouseMove/NativeOnMouseButtonUp`：
  左键按标题热区 → `CaptureMouse(TakeWidget())` → 移动 `CanvasPanelSlot::SetPosition` 并夹视口 → 松开 `ReleaseMouseCapture()`；
  日志 `LOGIN/SELECT/CHARMAKE: panel drag start/end pos=(x,y)`。
- 验证（浮窗 PIE + 官方 `SlateInspectorToolset.Drag`）：`L_Login` `LOGIN_PANEL: PASS failures=0`（拖动前默认位）；Snapshot `i48`
  （1190,633 197×19 热区）→ Drag `i48→i47` 返回 true → 日志 `start pos=(0.0,-30.0)` / `end pos=(0.0,35.5)`；Snapshot 后 `i47/i48` 移到
  (1190,695)（本地 slot Δ65.5 × UI scale≈0.9466 = 62 px）；截图 `LXJ525_login_dragged.png`。`L_CharSelect` `SELECT_PANEL: PASS
  failures=0`；Drag `i59→i58` → `start (-15.0,-90.0)` / `end (-15.0,0.0)`（夹在视口底边）；Snapshot `i58/i59` (1724,684→769)。
  `L_CharMake` `CHARMAKE_PANEL: PASS failures=0`；Drag `i72→i71` → `start (-15.0,-90.0)` / `end (-15.0,0.0)`（夹取）；Snapshot
  `i71/i72` (1673,643→727)；截图 `LXJ525_charmake_dragged.png`。`CHARMAKE_SCENE: PASS failures=0`、机位 `2624,-1853,156` 恢复。
- 盲区：拖动用 `UUserWidget` NativeOnMouse* + `CaptureMouse`（官方 UMG 事件路径，非 Slate 窗口类）；"仅标题 19px 起拖 + 夹在视口内"
  是按 `#CAPTIONRECT`/`#MOVEABLE 1` 的实现推断（客户端是否夹取/可越界/记住位置未证实）；未做拖动中/松手指针样式与音效；无跨场景位置
  持久化（每次进场景回默认位）；无原作拖动截图对照；未做打包/cook。

## 4. 还没解决

- **字体**：`#FONTIDX 2` 对应的字体/字号没有从固定客户端解出；固定客户端没有 `.ttf/.otf/.fnt`（研究区清单结论），`MHCN.ini` 是不透明字节流；扫描散装 exe/dll 只查到启动器的字体名（`MHExecuter.exe` 的 Arial、`MHAutoPatch.exe` 的 宋体/MS Shell Dlg），**没有找到游戏内字体名**。很可能是 Windows 系统字体（**假设**，未证实）。现在用引擎默认字体。
- **数值条（GUAGEBAR，2026-12-16 LXJ-502 已换图集）**：`USlider` 的 `FSliderStyle` 使用图集轨道 `(706,327)-(813,342)`（拉宽到控件 157 宽）和 12×12 手柄 `(816,330)-(828,342)`；实测这张 12×12 手柄是一个带红点的四向箭头图标（不是圆钮），图集轨道两端各有圆头。脚本里另有一个静态轨道 `(85,271)/(85,301)` 107×15 未单独绘制——它与 157×12 数值条的关系未核实。
- 标题栏/按钮的文字阴影、hover 颜色按脚本数值做了近似（`#BTNTEXT` 的 225/255 颜色语义未完全核实）；名字框的提示文字已去掉（原作用空框）。
- 本块只测了 1286×760 的浮窗 PIE。

## 5. 按钮点击音效（LXJ-543，2026-12-18）

- 固定 `#BTNCLICKSOUND` 引用：`CharMakeNewDlg.decoded.txt` 启用块 8 个选项箭头（Sex/Hair/Face/Weapon × Left/Right）= 55；
  `IDDlg.decoded.txt` `MT_OKBTN`=53、`MT_ENDBTN`=54；`CharSelectDlg.decoded.txt` 无；创建/取消/检测无字段。
- SoundList.bin（块 4AD 解码）映射：55=`interface\IN_Ch_up.wav`、53=`interface\IN_button_OK.wav`、54=`interface\IN_button_Cancel.wav`
  → 已导入 SoundWave `/Game/Replica/Audio/Loose/interface/{in_ch_up,in_button_ok,in_button_cancel}`。
- 工程已用官方 UMG `FButtonStyle::SetClickedSound(FSlateSound)` 接入（创建 8 箭头 + 登录 2 按钮；无字段按钮保持静音）。
  复现：`py Tools/frontend_button_sound_evidence.py` → `UI_SOUND_EVIDENCE: PASS ...`。证据见 `Docs/CREATION-SCENE-RESEARCH.md` §43。
