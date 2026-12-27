# 创建角色界面（原作复刻）——资料表

> **状态（2026-11-29）**：资料已齐，**实现从 0 开始重做**。
> 原 `Docs/CREATION-UI.md` 写的是"角色先不进场景、不做 3D 预览"，**那一条是错的**：
> 人指出原作创建界面是**独立场景、人物可预览**，查源码证实了这一点（见第 1 节）。
> 那个 Canvas 占位界面（`LXJCreation.*`）保留为**纯函数/测试骨架**，不再是目标形态。

## 1. 结论：原作是"独立 GameState + 登录图场景 + 右上角面板"

`CCharMake` 继承 `CGameState`（**一个独立游戏状态，不是主城里的弹窗**），做三件事：

| 做的事 | 代码位置 | 具体值 |
| --- | --- | --- |
| 载入场景 | `CCharMake::Init` | `MAP->InitMap(103)` —— **登录图 103** |
| 放角色 | `Init` / `Process` | `CHARMAKEMGR->CreateNewCharacter(&g_v3CreatePos)`，位置 `(16021.42, 0.0, 12884.08)`，朝向 **40°** |
| 相机 | `Init` | eye `(16307.26, 30.64, 12567.24)`，rot `(-6.1368, -6.9662, 0)`，模式 `eCM_LOGIN`；专用 `CCharMakeCamera` |
| 装饰 | `AfterRender` | 顶部/底部两条 `login_bar` 图片（顶部 `(0,0)`、底部 `(0,640)`，1024×128 RGBA；2026-12-17 LXJ-506 已画进 `ULXJCreationWidget`） |

**交互**（`CCharMake::Process`）：

- **右键拖动**：竖直方向拖 → 转相机（`RotateCamera`）；水平方向拖 → 转角色
  （`m_fAngle -= dx * CHARROTATE_RATE * 30`，`CHARROTATE_RATE = 0.01f` → **0.3°/像素**）；
- **滚轮**：`ZoomInCamera` / `ZoomOutCamera`；
- **每帧** `CHARMAKEMGR->ApplyScale()` 把身高/体格条换算成缩放：
  `Height = 0.9 + rate*0.2`，`Width = 0.9 + rate*0.2`，`SetScale(W, H, W)`（**0.9–1.1 倍**）。

**复现命令**（源码是 CP949，先转码再读）：

```bash
py Tools/read_study_source.py "C:/Users/tk/Desktop/moxiang-study/client_src/tw/[Client]MH/CharMake.cpp"
py Tools/read_study_source.py "C:/Users/tk/Desktop/moxiang-study/client_src/tw/[Client]MH/CharMakeManager.cpp"
py Tools/read_study_source.py "C:/Users/tk/Desktop/moxiang-study/client_src/tw/[Client]MH/CharMakeCamera.h"
# 期望：Saved/scratch/research/ 下三个 UTF-8 副本，头几行是类声明
```

## 2. 界面：`$CHARMAKEDLG`（逐元素坐标，设计分辨率 1024×768）

> **LXJ-586 更正**：参考 1440×900 截图里三个前端面板是按设计像素 **1:1** 显示的（服务器列表参考 01 实测
> 249–251×387–389 px；CharMake 251×389、CharSelect 197×345）。上面的「1024×768 设计分辨率」只是原脚本坐标格，
> 不是要放大到 1440×900 的 DPI 目标——`DesignScreenSize=(1024,768)` 曾让 Shipping 的服务器列表变成 292×452
> （1.17×），现已改 `DesignScreenSize=(1440,900)`（1440×900 客户区 scale=1.0）。
>
> **LXJ-588 补充**：`L_CharSelect` / `L_Login` 用的是 `ACameraActor`；它构造时默认
> `constrain_aspect_ratio=true`（16:9，`Engine/Source/Runtime/Engine/Private/Camera/CameraActor.cpp:27-28`），
> 在 1440×900 客户区会上下各留 45px 黑边，并把 `AddToPlayerScreen` 的 UMG 根放进中间 810px 高区域——顶锚面板
> 会从 y=90 下移到 y≈135。已在 `Tools/build_creation_scene.py` 的 select/login 相机上设 false，并由
> `select_scene_check.py` / `login_scene_check.py` 读回断言。CharMake 用自己的 Pawn CameraComponent（默认 false）。

脚本：2026-12-16 已从固定客户端 `Image/InterfaceScript/CharMakeNewDlg.bin` 解码（CMHFile，sha256 `291c0e67…`），435 行存于 `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`；图集矩形与文本 id 的核实见 `Docs/CREATION-UI-ATLAS.md`。

| 项 | 值 |
| --- | --- |
| 窗口 | `$CHARMAKEDLG`，`#POINT 772 0 251 389`（**右侧竖条，251×389**） |
| 锚定 | `#SCREENBASE 3` / `#WINDOWBASE 3` + `#OFFSET -15 90` → **LXJ-588 更正：右上角，右 15px、顶 90px**。依据：`#POINT 772 0 251 389` 的 y 从 0 起，`#OFFSET` 的 +90 落到顶边；参考 `07_charmake_male.png` 面板顶边约 112（含 Windows 标题栏约 22，内容区约 90）。旧「右下、底 90」只是没有源码证据时的推断，实测把面板放到了 y≈421。 |
| 底图 | `#BASICIMAGE (0, 253, 0, 504, 389)` = 图集页 0（`Image/2D/1.tif`）矩形 `(253,0)-(504,389)`，251×389；详细矩形表见 `Docs/CREATION-UI-ATLAS.md` |
| 标题栏 | `#CAPTIONRECT 0 0 251 19`，标题 `#TEXT 173`，`#FONTIDX 2` |
| 可拖动 | `#MOVEABLE 1` |

面板内元素（x, y, w, h；文字 id 指向消息表）：

| 元素 | id | 位置 | 说明 |
| --- | --- | --- | --- |
| 名字 标签 | `#TEXT 38` | 21,56 | |
| 名字 输入框 | `CMID_IDEDITBOX` | 60,50 120×21 | `#EDITSIZE 100 16` |
| 重名检查 按钮 | `CMID_OverlapCheck` | 185,52 56×19 | `#FUNC CM_OverlapCheckBtnFunc`，文字 33 |
| 性别 标签 | `#TEXT 51` | 21,110 | |
| 性别 值 | `CMID_SexType` | 91,110 100×20 | 居中，底图 (882,174–983,195) |
| 头发 标签 | `#TEXT 41` | 21,140 | |
| 男发型 值 | `CMID_ManHairType` | 91,140 100×20 | 与女发型同位置、互斥显示 |
| 女发型 值 | `CMID_WomanHairType` | 91,140 100×20 | 初始 `#ACTIVE 0` |
| 脸 标签 | `#TEXT 42` | 21,170 | |
| 男脸 值 | `CMID_ManFaceType` | 91,170 100×20 | |
| 女脸 值 | `CMID_WomanFaceType` | 91,170 100×20 | 初始 `#ACTIVE 0` |
| 衣服 标签/值 | `#TEXT 40` / `CMID_ClothType` | 21,160 / 91,160 | **脚本里整行被 `@` 注释掉 → 原作灰/隐藏** |
| 鞋 标签/值 | `#TEXT 43` / `CMID_BootType` | 21,190 / 91,190 | 同上，`@` 注释 |
| 武器 标签 | `#TEXT 44` | 21,220 | |
| 武器 值 | `CMID_WeaponType` | 91,220 100×20 | |
| 身高 标签 | `#TEXT 52` | 21,275 | |
| 身高 条 | `CMID_Height`（`GUAGEBAR`） | 95,275 157×12 | `#GUAGEMINVALUE 0` / `MAX 100` / `CUR 50` |
| 体格 标签 | `#TEXT 53` | 21,305 | |
| 体格 条 | `CMID_Width`（`GUAGEBAR`） | 95,305 157×12 | 同上，初始 50 |
| 创建 按钮 | `CMID_CharMake` | 53,350 56×19 | `#FUNC CM_CharMakeBtnFunc`，文字 50 |
| 取消 按钮 | `CMID_CharCancel` | 143,350 56×19 | `#FUNC CM_CharCancelBtnFunc`，文字 224 |

> 2026-12-16 核实（`Image/image_msg.bin`）：这些文字 id 的中文是 **38 名称 / 41 发型 / 42 脸型 / 53 体型 / 33 检测 / 173 创建角色 / 50 创建 / 224 取消 / 51 性别 / 44 武器 / 52 身高**。上表里的「名字 / 头发 / 脸 / 体格 / 重名检查」是旧转写，按此表改正（LXJ-501）。

每行两侧的 `‹ ›` 按钮（25×15，`#FUNC CM_OptionSelectBtnFunc`）：

| 行 | 左 | 右 |
| --- | --- | --- |
| 性别 | `CMID_SexLeft` 60,108 | `CMID_SexRight` 200,108 |
| 头发 | `CMID_HairLeft` 60,138 | `CMID_HairRight` 200,138 |
| 脸 | `CMID_FaceLeft` 60,167 | `CMID_FaceRight` 200,167 |
| 衣服 | `CMID_ClothLeft` 60,157 @ | `CMID_ClothRight` 200,157 @ |
| 鞋 | `CMID_BootLeft` 60,186 @ | `CMID_BootRight` 200,186 @ |
| 武器 | `CMID_WeaponLeft` 60,217 | `CMID_WeaponRight` 200,217 |

**注意**：原作的行顺序是 **名字 / 性别 / 头发 / 脸 / (衣服) / (鞋) / 武器 / 身高 / 体格**，
比现在占位界面的 5 行多了 **性别、武器、身高、体格** 四项。

```bash
# 复现（429 行脚本；grep 会把该文件当二进制，用 -a）
grep -a -n 'CMID_\|#TEXT\|#POINT' "C:/Users/tk/Desktop/moxiang-study/tables/Image_InterfaceScript_CharMakeNewDlg.bin.csv" | head -40
```

## 3. 选项数据：42 项，带中文名（原作显示的就是这些）

来源（2026-12-17 LXJ-503 按固定客户端重核）：`client/Resource/Client/CharMake_SelectOption.bin`
（CMHFile `version=20151167 type=42 payload_size=712 base=20150413 mode=aes-256-ecb`，sha256
`9e81996a1ae4623cfb1e776c34d3a79d80636c663b55e1bdb643254a423268bf`），payload 是 GBK 文本表：
每行 `count \t CMID_* \t` + `count` 组 `<label> \t <dwData> \t <dwHelperData>`，共 8 行 42 项。
旧研究表 `moxiang-study/tables/char_make_options.csv` 已随研究区重建（2026-12-10）消失。

- 工程快照：`Assets/UI/char_make/char_make_options.tsv`（`static_id, index, label, value, helper`），由
  `py Tools/prepare_char_make_options.py` 只读固定客户端 + 研究区 `mhfile_codec` 生成；
  `Tools/creation_data.py` 读它产出 `Assets/UI/char_make_options.json` → `Tools/build_charmake_table.py` → `DT_CharMakeOptions`。
- 标签按固定客户端**原样**：发型/脸型的 `strName` 自带 1 基尾号（`啡色短发1` … `黄色饿狼8`、`鹰眼1` … `奇特8`），
  性别/衣服/鞋/武器没有尾号。客户端源码 `cCharMakeManager::LoadUserSelectOption` 逐字段读
  `GetString → strName / GetDword → dwData / GetDword → dwHelperData`，`SetUserSelections` 把
  `strName` 原样 `SetStaticText`（TW 源码副本 `Saved/scratch/research/CharMakeManager.cpp:183-231,279-301`；
  显示语义来自旧研究区源码副本，固定 CN2025 可执行受保护未反汇编）。
- 第三列 `dwHelperData`：性别/发/脸/衣/鞋为 0；武器依次 `2,4,3,5,6,7`（助手提示 speech id，
  `HELPERMGR->ChangeSpeechDlg(option->dwHelperData)`）；项目表结构未存这一列，仅记在 TSV 里。

| 组 | 项数 | 中文名（按 index；`value` 即 `dwData`） |
| --- | --- | --- |
| `CMID_SexType` | 2 | 侠士(0) / 侠女(1) |
| `CMID_ManHairType` | 8 | 啡色短发1, 晴空长发2, 飞龙在天3, 黑夜飘逸4, 绿草如茵5, 啡色凤冠6, 深绿芍药7, 黄色饿狼8 |
| `CMID_WomanHairType` | 8 | 双办甜甜1, 紫熏衣草2, 深海碧蓝3, 绿意盎然4, 黑发秀丽5, 深红战火6, 黑色龙簪7, 蓝色火焰8 |
| `CMID_ManFaceType` | 8 | 鹰眼1, 慈祥2, 杀戮3, 豪侠4, 刀疤5, 冷静6, 纹身7, 奇特8 |
| `CMID_WomanFaceType` | 8 | 可爱1, 冷艳2, 温柔3, 调皮4, 忧郁5, 抚媚6, 优雅7, 高贵8 |
| `CMID_ClothType` | 1 | 轻罗衣（物品 24250） |
| `CMID_BootType` | 1 | 土布鞋（物品 28250） |
| `CMID_WeaponType` | 6 | 剑(12050) / 拳(14050) / 刀(16050) / 枪(18050) / 弓(20050) / 暗器(22050) |

**默认值**：`SetUserSelections()` 每组取第 0 项 → 侠士 / 啡色短发1 / 鹰眼1 / 剑；身高体格条初值 50 → 缩放 1.0。

**换性别的连带行为**（`ReplaceCharMakeInfo` 的 `CE_SEX` 分支）：发型/脸/衣/鞋 **全部重置为 0**，
并把角色对象丢掉重建（`AddGarbageObject` + `m_pNewPlayer = NULL`）——因为男女是两套模型。

**换武器**：不改模型，改的是**动作**（`ChangeMotion(eMotion_Battle_Gum_Standard + index)`），
即 6 种武器各有自己的持械站姿；同时触发帮助提示（`dwHelperData`）。

```bash
py Tools/prepare_char_make_options.py
# 期望：status=decoded version=20151167 type=42 payload=712 base=20150413 aes-256-ecb；
#       8 groups, 42 options（啡色短发1 / 晴空长发2 / 鹰眼1 / 双办甜甜1 …）；wrote Assets\UI\char_make\char_make_options.tsv
```

## 4. 场景：map 103（登录图）

| 项 | 值 | 出处 |
| --- | --- | --- |
| 地图 | `103.map`，`103.stm`，`103.hfl` | `tables/maps.csv`、`resources/stm/`、`resources/hfl/` |
| 物体 | **36 个** | `tables/map_objects.csv` 中 `103,` 开头的行 |
| 道具构成 | `login_flower03.MOD`×25、`login_flower01.chr`×4、`login_flower00.chr`×2、`login_tree00.chr`、`login_light00.chr`、`login_flower02.chr`、`20_horse_01.chr`、`20_horse_02.chr` | 同上 |
| 地形尺寸 | `box_max 51200, 4418.7, 51200`，`box_min 0, -199.5, -137.2` | `tables/maps.csv` |

`login_*` 全是登录图专属装饰（花/树/灯），外加两匹马。**这就是创建角色时背后的画面。**

```bash
grep '^103,' "C:/Users/tk/Desktop/moxiang-study/tables/map_objects.csv" | awk -F, '{print $2}' | sort | uniq -c
# 期望：25 login_flower03.MOD / 4 login_flower01.chr / 2 login_flower00.chr / 各 1 的 tree00, light00, flower02, horse_01, horse_02
```

## 5. 项目现状与差距

| 需要 | 现状 | 差距 |
| --- | --- | --- |
| 场景 103 | **没有**（工程只建了兰州图） | 要 bake `103.hfl` 地形 + 36 个 `login_*` 道具 |
| 角色网格 | `SK_Man` **单网格**（body01+hair01+face01+hands+shoes01 已合并） | 预览要**分部件**才换得动 |
| 发型 8 / 脸 8 | 只有 `m_hair01` / `m_face01` 的模型与贴图 | 其余 7+7 套要导入 |
| 侠女 | **没有** | 整套女性模型/贴图都没有 |
| 武器 6 种 | 没有武器模型资产 | 要按物品表 12050…22050 取模型 |
| 界面底图 | 有 UI 图集 PNG（`ui/2D/1–12.png`，各 1024×1024） | 要定位 `$CHARMAKEDLG` 那片并裁切导入 |
| 顶部/底部装饰条 | 固定客户端 `Image/2D/login_bar_tm_1024.tif`（顶）/ `login_bar_bm_1024.tif`（底） | LXJ-506 已解码并上屏（`T_LoginBarTop/Bottom`） |

## 6. 复刻计划（按块做，每块截图验收）

| 块 | 内容 | 验收 |
| --- | --- | --- |
| **A 场景+机位** | 新关卡 `LXJCharMake`：103 地形 + 36 道具 + `SK_Man` 站在 `(16021,0,12884)` 朝 40° + 相机 eye/rot 照原作 + 右键旋转/滚轮缩放 | 截图与原作同机位；PIE 里拖动/滚轮生效（日志 `CREATE:`） |
| **B 面板** | 按第 2 节坐标复刻 `CHARMAKEDLG`（1024×768 设计分辨率 → DPI 缩放）：标题/名字/性别/头发/脸/武器/身高/体格 + `‹ ›` + 创建/取消；顶部底部装饰条 | 截图：面板位置/尺寸/中文文案与原作一致 |
| **C 预览联动** | 部件化角色（body/hair/face/hands/shoes 各自组件）+ 换发型/换脸立即生效；身高/体格条 → 0.9–1.1 缩放 | 同一机位三张截图：三种发型/三种身高 |
| **D 流程** | 名字输入、重名检查（本地占位）、创建 → 记录选择（暂不写存档）、取消 → 回默认 | 日志 `CREATE: ...` + 测试全绿 |

**先做 A 还是先做 B**：A 需要 bake 一张新地形（较慢，一次约几分钟），B 只要 UI 与已有个体网格。
建议 **B 先做**（当天可见成果），A 紧随其后；最终两者合并成同一个界面。

## 7. 未核实 ⚠️

1. ~~**UI 图集页归属**~~（2026-12-16 已解决）：解码 `CharMakeNewDlg.bin` 后确认 `#BASICIMAGE (page x1 y1 x2 y2)`，page 0 = `client/Image/2D/1.tif`，矩形 `(253,0)-(504,389)`；图集 TIF 的第 4 通道是 alpha（Pillow 默认会丢）。全部矩形见 `Docs/CREATION-UI-ATLAS.md`。
2. ~~**中文文案 id**~~（2026-12-16 已解决）：UI 文本 id 在 `Image/image_msg.bin`（CMHFile 解码，GBK：`id<TAB>文本`），不在聊天表；已核实 33 检测 / 38 名称 / 41 发型 / 42 脸型 / 44 武器 / 50 创建 / 51 性别 / 52 身高 / 53 体型 / 173 创建角色 / 224 取消（`Tools/prepare_ui_text.py` → `Assets/UI/char_make/ui_text_ids.tsv`）。旧「名字/头发/脸/体格/重名检查」已改正。
3. **顶部/底部装饰条**（2026-12-17 LXJ-506 已实现，部分核实）：固定客户端 `Image/2D/` 有
   `login_bar_tm_1024.tif`（顶，1024×128，opaque rows 0..75）、`login_bar_bm_1024.tif`（底，opaque rows 52..127）、
   `login_bar_bm_logo_1024.tif`（底带「墨游/eyasoft」厂牌）。已按 `tm=顶条 / bm=底条` 解码（`Tools/prepare_login_bars.py`
   → `T_LoginBarTop/Bottom`）并在 `/Game/UI/CharMake/T_LoginBarTop/Bottom` 上屏（顶 anchors 上沿拉满宽、底 anchors
   下沿拉满宽，在对话框之下）。源码写 `login_bar00.TIF` / `login_bar02.TIF`，与 `_1024` 文件名的一一对应未逐字节核实；
   厂牌版底条未用。⚠️
4. **侠女、6 种武器模型**在工程里完全缺失，是否本期做要人拍板。
5. `CCharMakeCamera` 的缩放上下限还没读（`CharMakeCamera.cpp` 476 行，下一步读）。

## 8. 名称「检测」按钮固定证据（LXJ-542，2026-12-18，blocked）

- 固定 `CharMakeNewDlg.decoded.txt`：`$BTN @중복체크` 块 = `#ID CMID_OverlapCheck`、`#FUNC CM_OverlapCheckBtnFunc`、`#BTNTEXT 33`；
  `$EDITBOX @이름에디트`（`CMID_IDEDITBOX`）= `#EDITSIZE 100 16`，无长度/字符限制字段。
- 固定 `image_msg.bin`（研究区 `mhfile_codec` 只读解码）：33=检测；13=可以使用的角色名称。14=不可使用的角色名称。
  15=角色创建成功。16=角色创建失败。17=角色已满，不可再创建。
- 研究区 `Docs/capability-report.md:405`：主客户端可执行体不在安装包内（`MHClient-Connect.exe` 无网络导入，另受 Themida 保护）。
  因此 `CM_OverlapCheckBtnFunc` 的实现/协议、名字长度/字符集/保留字/重名规则均不可得，全部 InterfaceScript 仅 `CharMakeNewDlg.bin`
  出现该钩子（155/220 解码）。
- 裁决：**blocked，不做本地假检测**；工程 `Button_OverlapCheck` 保持 `SetIsEnabled(false)`。复现：`py Tools/char_make_name_evidence.py`
  → `NAME_CHECK_EVIDENCE: PASS ... edit_limit=none rules=none main_exe=absent project_button=disabled verdict=blocked`。

## 9. 「取消」按钮与再进创建预填固定证据（LXJ-549，2026-12-18，blocked）

- 固定 `CharMakeNewDlg.decoded.txt`：`$BTN @취소 버튼` = `#ID CMID_CharCancel`、`#FUNC CM_CharCancelBtnFunc`、`#BTNTEXT 224`（取消）；
  `$BTN @만들기 버튼` = `#ID CMID_CharMake`、`#FUNC CM_CharMakeBtnFunc`、`#BTNTEXT 50`（创建）；`CMID_IDEDITBOX` `#EDITSIZE 100 16`
  无默认文本字段；`CMID_SexType` 无初始 `#TEXT`；`CMID_ManHairType` `#ACTIVE 1`、`CMID_WomanHairType` `#ACTIVE 0`；
  `CMID_Height`/`CMID_Width` `#GUAGECURVALUE 50`（固定默认值，非已提交角色数据）。
- 固定 `image_msg.bin`：224=取消、50=创建、12=确定要删除该角色吗？（删除角色确认）；无「取消」+「创建/角色/名字/名称」的取消确认文案；
  全部 220 个 InterfaceScript 仅 `CharMakeNewDlg.bin` 含取消/创建钩子（155 解码）；主客户端可执行体缺失（`capability-report.md:405`）。
- 工程现状：`LXJCreationWidget.cpp:1054` Cancel 绑定 `OnCancelClicked`，`:679-682` 仅调 `ResetSelection()`（`:417` 重置为默认
  `Sex=Hair=Face=Weapon=0`、`Height=Build=0.5f`、`Name.Empty()`）；全文件无 `GetCharacterDef`/`HasCharacterDef` 预填入口。
- 裁决：**blocked，不改行为**——取消真实语义与再进创建是否预填已提交 def 均无固定实现/持久化证据，保持现状（取消=重置、
  再进创建=默认空态，LXJ-541 实测）。复现：`py Tools/char_cancel_prefill_evidence.py` →
  `CANCEL_PREFILL_EVIDENCE: PASS ... verdict=blocked`。
