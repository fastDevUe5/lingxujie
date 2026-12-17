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
- 脚本关键值：`#POINT 772 0 251 389`、`#SCREENBASE 3`、`#WINDOWBASE 3`、`#OFFSET -15 90`、`#CAPTIONRECT 0 0 251 19`、`#MOVEABLE 1`。标题 `$STATIC` 在 `(15,3)`，`#FONTIDX 2`，`#FGCOLOR 255 255 255`，`#SHADOW 1`、`#SHADOWCOLOR 10 10 10`、`#SHADOWTEXTXY 1 1`。

## 2. 图集：`Image/2D/1.tif` = page 0

- `#BASICIMAGE ( page x1 y1 x2 y2 )`：**第一个数是图集页（0 起），后四个是像素矩形**。
  `$CHARMAKEDLG` 的 `#BASICIMAGE ( 0 253 0 504 389 )` = page 0、矩形 `(253,0)-(504,389)`，正好 251×389。
- 所以 `#BASICIMAGE ( 0 882 174 983 195 )` = 同页 `(882,174)-(983,195)` = 101×21 的值框底图。
- 8 张编号页都是 1024×1024；TIF 实际是**每像素 4 个 8-bit 样本**（`SamplesPerPixel=4`、`BitsPerSample=(8,8,8,8)`、`ExtraSamples=0`、未压缩）。Pillow 会把第 4 通道丢掉（显示为 RGB），必须按原始条带读成 RGBA。
  第 4 通道是透明度**实测**：对话框主体 `(76,76,76,179)`、标题栏 `(53,81,102,255)`、叶形箭头外侧 alpha 0；叠在品红上可看到主体透明、标题栏/边框/角饰不透明。
- 复现提取（项目内工具，纯标准库，不依赖 Pillow）：
  ```bash
  py Tools/prepare_charmake_atlas.py
  # 期望：TIFF 1024x1024 samples=4 extra=0
  #       wrote Assets\UI\char_make\T_CharMakeAtlas.png ... sha256=d6d21c8f2a923460748ef7406c3f3097e537ea9a18e43460d47c8319350930fa
  #       alpha sample: dialog body=179 titlebar=255
  ```
  输出是导入源（`Assets/` 的二进制不入库）。

### 用到的矩形（page 0 = 1.tif，像素坐标含左上、不含右下）

| 元件 | 矩形 (x1,y1)-(x2,y2) | 尺寸 | 备注 |
| --- | --- | --- | --- |
| 对话框底图 | (253,0)-(504,389) | 251×389 | 主体 alpha 179（场景透出） |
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

## 4. 还没解决

- **字体**：`#FONTIDX 2` 对应的字体/字号没有从固定客户端解出；固定客户端没有 `.ttf/.otf/.fnt`（研究区清单结论），`MHCN.ini` 是不透明字节流；扫描散装 exe/dll 只查到启动器的字体名（`MHExecuter.exe` 的 Arial、`MHAutoPatch.exe` 的 宋体/MS Shell Dlg），**没有找到游戏内字体名**。很可能是 Windows 系统字体（**假设**，未证实）。现在用引擎默认字体。
- **数值条（GUAGEBAR，2026-12-16 LXJ-502 已换图集）**：`USlider` 的 `FSliderStyle` 使用图集轨道 `(706,327)-(813,342)`（拉宽到控件 157 宽）和 12×12 手柄 `(816,330)-(828,342)`；实测这张 12×12 手柄是一个带红点的四向箭头图标（不是圆钮），图集轨道两端各有圆头。脚本里另有一个静态轨道 `(85,271)/(85,301)` 107×15 未单独绘制——它与 157×12 数值条的关系未核实。
- 标题栏/按钮的文字阴影、hover 颜色按脚本数值做了近似（`#BTNTEXT` 的 225/255 颜色语义未完全核实）；名字框的提示文字已去掉（原作用空框）。
- 本块只测了 1286×760 的浮窗 PIE。
