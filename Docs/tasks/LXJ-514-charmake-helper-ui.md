# 任务卡：LXJ-514（character · 创建界面左侧助手「香香」+ 武器提示气泡，可解码部分）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`77534fb`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

创建界面左侧的助手「香香」（`CCharMake::Init`: `HELPERMGR->Init(); HELPERMGR->ShowRespect(1, FALSE);`）与武器提示气泡（`CharMakeManager.cpp` `CE_WEAPON`：`HELPERMGR->SetActive(TRUE)`；`if(pHelpDlg->IsListEmpty()) HELPERMGR->ChangeSpeechDlg(option->dwHelperData, FALSE);`）的**可解码部分**接入 `ULXJCreationWidget`。固定客户端来源（均已核实解码）：

| 文件 | 解码/内容 |
| --- | --- |
| `Image/2D/helper.tif`（sha256 `a5300044…`，512×128，4 样本 RGBA 未压缩 TIFF） | 6 帧 60×80 精灵（透明底）；`Image/image_path.bin` index 22 → 该文件 |
| `Image/InterfaceScript/Helper.bin`（`$HELPER`，base 20150413） | `#SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 116`；`#HELPERINFO 10 500 60 80 5000`；`$MOTION { #MOTIONINFO 0 6; 6× #ADDSPRITE 22 <rect> 100 }` rect (67,25)-(127,105)、(131..191)、(195..255)、(259..319)、(323..383)、(387..447)，y 25..105 |
| `Image/InterfaceScript/34.bin`（`$HELPERSPEECHDLG`，base 20150413） | `#POINT 100 100 225 391`；`#SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 -50`；`#ACTIVE 0`；`#AUTOCLOSE 0`；`#LINEHEIGHT 20`；`#TEXTRECT 10 15 202 385`；`#BALLOONIMAGEBORDER 8`；`#BALLOONIMAGETOP/MIDDLE/BOTTOM` 各 3 片（page 0 = 1.tif：(555,393)-(563,401)(564,393)-(565,401)(567,393)-(575,401) / (555,403).. (564,403).. (567,403).. / (555,407).. (564,407).. (567,407)-(575,415)）；`#BALLOONIMAGETAIL (0 579 393 594 409)`；`$BTN HSI_EXITBTN #POINT 295 0 13 13` 三态 `(0 925 11 938 24)/(0 925 24 938 37)/(0 925 37 938 50)` |
| `Image/HelperSpeech_List.bin`（`$SPEECH`，base 20040308） | 150 页，`#PAGEINFO n 1 0` + `#DIALOGUE n`（n=1..150 同号） |
| `Assets/UI/char_make/char_make_options.tsv` | 武器 `dwHelperData`：剑 2、拳 4、刀 3、枪 5、弓 6、暗器 7（其余行 0） |
| `Image/Helper_Msg.bin` | **blocked**（CMHFile base 15042016 密钥未知，研究区 145 个 blocked 之一）：150 条对话**文字不可解码** → 气泡文字区留空，不编造文本（盲区） |

做法：① 新 `Tools/prepare_helper_ui.py`（纯 stdlib + 研究区 `mhfile_codec` 只读）：解码校验上表并写 `Assets/UI/char_make/helper_ui.json`（常量快照）+ 从 `helper.tif` 原始条带生成 RGBA PNG `Assets/UI/char_make/T_HelperSprite.png`（512×128，sha 记录）；`--check` 复验。② 新 `Tools/build_helper_ui.py`：官方 `AssetImportTask` + `TextureFactory` 导入 `/Game/UI/CharMake/T_HelperSprite` 并设 `TEXTUREGROUP_UI`/`TMGS_NO_MIPMAPS`/`TC_EDITOR_ICON`/`sRGB`（同 T_CharMakeAtlas 设置），幂等读回。③ `Source/LingXuJie/LXJCreationWidget.h/.cpp`（**新增 UPROPERTY/UFUNCTION → 类布局变化：关闭编辑器走 `Tools/build_all.sh --skip-level` 真实 UBT 构建再重开**）：
- 助手精灵 `HelperSprite`（`UImage`，T_HelperSprite 6 帧 UV 选区，`NativeTick` 100 ms/帧循环）：根画布锚左中（`#SCREENBASE 4` → anchors (0,0.5)，position (10,116)，60×80 → 设计 1024×768 下 (10,500)-(70,580) 与 `#HELPERINFO 10 500 60 80` 一致）；
- 提示气泡 `HelperSpeech`（初始 `Collapsed`，`#ACTIVE 0`）：锚左中 position (10,-50) → (10,334)，225×391；9 片气泡框（atlas 矩形，border 8 的 8/8/8 布局）+ 尾图（579,393-594,409）+ 文字区 `UTextBlock`（TEXTRECT 10,15 202×385，行高 20；**文字因 Helper_Msg blocked 留空**）+ 关闭按钮（13×13 三态 atlas 925,11/925,24/925,37 → `OnSpeechCloseClicked` 隐藏）；
- 行为照 `CharMakeManager.cpp`：武器选项变化（`StepChoice` 改变 Weapon / `SetSelection`）时若气泡未打开 → 打开并记录该行 `dwHelperData`（2/4/3/5/6/7）；气泡已打开时再切武器不换页（`IsListEmpty` 语义）；关闭按钮 → 隐藏并清空；`ResetSelection`/取消 → 隐藏。
- `LingXuJie.CharMakePanelCheck` 增加断言：`HelperSprite` 存在且贴图 `T_HelperSprite`、60×80 槽；初始 `HelperSpeech` 隐藏；切武器后可见且当前页=该武器 helperData（2/4/3/5/6/7 逐一或关键行）；`HSI_EXITBTN` 点击后隐藏；已打开时不换页；`ResetSelection` 隐藏；`INFO helper:` 报告行。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 555 节。
- `Saved/scratch/original_render_audit/CharMakeFull.cpp:79-80,145`、`CharMakeManager.cpp:413-438`（CE_WEAPON 的 HELPERMGR 调用）。
- `Docs/CREATION-UI-ATLAS.md`（atlas 矩形/贴图设置/`T_CharMakeAtlas` 先例）、`Docs/CREATION-UI-ORIGINAL.md`（面板、锚定）、`Tools/prepare_login_bars.py`（TIFF 4 样本 RGBA 读取先例）、`Tools/prepare_charmake_atlas.py`。
- `Source/LingXuJie/LXJCreationWidget.h/.cpp`（`BuildTree`、`MakeAtlasBrush`、`Place`、`StepChoice`、`ResetSelection`、`CharMakePanelCheck` 起始段）。
- `Saved/scratch/lxj514/Image_InterfaceScript_Helper.bin.txt`、`Image_HelperSpeech_List.bin.txt`（本卡已解码）、`Saved/scratch/lxj514_probe_helper.py`。

## 允许修改

- 新增 `Tools/prepare_helper_ui.py`、`Tools/build_helper_ui.py`、`Tools/helper_ui_check.py`（可选）。
- `Assets/UI/char_make/T_HelperSprite.png`、`Assets/UI/char_make/helper_ui.json`（文本）。
- `Source/LingXuJie/LXJCreationWidget.h`、`Source/LingXuJie/LXJCreationWidget.cpp`（仅本卡 UI 与面板检查断言）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ514_*.png`、文档（`Docs/CREATION-UI-ATLAS.md`、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`）。

## 禁止

- 不编造对话文字（Helper_Msg blocked：文字区留空；不把推测写成原文）；不改 `Helper.bin`/`34.bin` 语义去"发明"布局外的元素。
- 不新增/改 DataTable 行结构（`dwHelperData` 用 `char_make_options.tsv` 核对的常量表 `{2,4,3,5,6,7}`）；不改已有面板控件的位置/行为、3D 预览、武器/部件资产、玩家角色/关卡/场景；不碰研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制。
- 关闭编辑器只走 `py Tools/editor_restart.py --action close --reason "class layout change: …"`（记录 + 限速）；在关闭窗口内 `bash Tools/build_all.sh --skip-level`（只编译，不重建关卡，同时把 LXJ-513 的 Live-Coding-only C++ 落盘）；重开用 `Tools\EditorGuard.ps1 -Action restart` + `Tools\SetupLayout.ps1`；不跑 `RunGame.ps1`。

## 执行步骤

1. 写 `Tools/prepare_helper_ui.py`：读固定客户端（经 `lxj_sources`/研究区根，只读）解码校验 4 个源文件 + `helper.tif` → PNG/JSON；`--check` PASS。
2. 写 `Tools/build_helper_ui.py` 并在编辑器内 `bash Tools/uepy.sh Tools/build_helper_ui.py` → 导入 `T_HelperSprite` + UI 设置 → `HELPER_UI_TEXTURE: PASS`（重跑幂等）。
3. 改 `LXJCreationWidget.h/.cpp`（精灵 + 气泡 + 行为 + 面板检查断言）。
4. `py Tools/editor_restart.py --action close --reason "class layout change: LXJ-514 helper UI adds UPROPERTY/UFUNCTION to ULXJCreationWidget"` → `bash Tools/build_all.sh --skip-level`（Result: Succeeded，模块 mtime 更新）→ `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/build_creation_scene.py`（重开 L_CharMake）→ `charmake_scene_check.py` PASS。
5. 浮窗 PIE：`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`（含 `INFO helper:` 行）；`bash Tools/uepy.sh Tools/creation_weapons_check.py` → `CREATION_WEAPONS_PIE: PASS`；SlateInspector Snapshot 确认 `HelperSprite`/`HelperSpeech` 控件；截图 `Saved/Screenshots/LXJ514_pie_helper.png`（默认：香香在左下）→ 点/驱动武器右箭头后 `LXJ514_pie_helper_speech.png`（气泡可见 + 关闭按钮）→ 点关闭后 `LXJ514_pie_helper_closed.png`（气泡隐藏）；`StopPIE`；`Status.ps1` 留 `L_CharMake` 创建视角 `windows: none`。
6. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_helper_ui.py --check
# 期望：HELPER_UI_PREPARE: PASS (512x128 RGBA, 6 frames, 150 speech pages, weapon helper 2,4,3,5,6,7)；balloon tile: 33x33 (border 8, centre 17, margin 0.242424, centre rgba [240, 240, 240, 255])
bash Tools/uepy.sh Tools/build_helper_ui.py
# 期望：HELPER_UI_TEXTURE: PASS (2 texture(s))（/Game/UI/CharMake/T_HelperSprite 512x128、T_HelperBalloon 33x33，UI group，no mip，TC_EDITOR_ICON，sRGB）
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded（磁盘模块 mtime 更新）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0 | … | INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 浮窗 PIE 中
# 期望：CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：固定客户端 4 个源文件解码值与 sha（Helper.bin / 34.bin / HelperSpeech_List.bin / image_path.bin + helper.tif）；PNG 逐像素=TIFF 4 样本（sha/alpha 框）；`T_HelperSprite`/`T_HelperBalloon` 官方导入设置读回；C++ 面板检查断言（精灵存在/贴图/尺寸、初始隐藏、切武器打开对应 helperData 页、已开不换页、关闭按钮隐藏、Reset 隐藏）；PIE 截图目视；既有场景/武器/面板回归；日志/工作流/数据/教训门禁。
- 盲区：**对话文字不可解码**（`Helper_Msg.bin` 与 145 个 base 15042016 记录研究区 blocked；气泡文字区留空，不编造）；没有原作用户截图可对照——气泡 225×391 的位置按 `#SCREENBASE 4` 左中锚 + `#OFFSET 10 -50` 与 Helper.bin `#HELPERINFO 10 500` 的数值推断（与面板锚定规则一致），尾图位置（脚本未给坐标：放在气泡左下外侧）、`#HELPERINFO` 末尾 5000 的含义、`#BTN #POINT 295 0` 超出 225 宽（关闭按钮放在气泡右上角）都是推断，未验证；`ShowRespect(1, FALSE)` 的 respect 语义（表情/动作切换）未做；气泡逐页翻页/超链接未做（HelperSpeech 每页 1 个 DIALOGUE、无 HYPERLINK）；不证明客户端实际显示与我们的布局逐像素一致。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 556 节；验收：PASS（`HELPER_UI_PREPARE: PASS (512x128 RGBA, 6 frames, 150 speech pages, weapon helper 2,4,3,5,6,7)`；`HELPER_UI_TEXTURE: PASS (2 texture(s))`；`build_all --skip-level Result: Succeeded`；`CHARMAKE_SCENE: PASS failures=0`；浮窗 PIE `CHARMAKE_PANEL: PASS failures=0 | INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5`；`CREATION_WEAPONS_PIE: PASS`；`log_scan RESULT 0`；`preflight ready`）。
- 偏差与风险：首次尝试用 9 个 UImage 直接拉伸图集 1px 切片，PIE 实测气球被双线性滤波洗成半透明 → 改为 `prepare_helper_ui.py` 折叠 33×33 9-slice 贴图 `T_HelperBalloon` + `DrawAs=Box, Margin 8/33`（不透明 240,240,240）；`TextureFactory` 在 5.8.4 无 `srgb` 属性（import 后设值+保存，同既有 UI 贴图路径）；类布局变化走关闭→`build_all --skip-level`→重开（最终 module 18:41:06，重开后 panel check 复跑 PASS）；`Assets/Map/log_allowlist.json` 加 1 条探针误用（`Could not resolve ref 'w3'`）。
- 盲区：气泡文字为空（`Helper_Msg.bin` base 15042016 未知密钥，研究区 blocked，不编造）；锚点/尾图/关闭按钮位置/`5000`/respect 语义均按脚本数值推断且无原作截图可对照；未跑 `run_tests.sh`。
- 完整证据：`Docs/NEXT-SESSION.md` 第 556 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 15 节 / `Docs/CREATION-UI-ATLAS.md` 第 3e 节 / `Saved/Screenshots/LXJ514_pie_helper.png`、`LXJ514_pie_helper_speech.png`、`LXJ514_pie_helper_closed.png`
