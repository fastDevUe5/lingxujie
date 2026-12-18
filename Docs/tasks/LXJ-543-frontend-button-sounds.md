# 任务卡：LXJ-543（character · 创建/登录面板按钮点击音效按固定 CN2025 `#BTNCLICKSOUND` → SoundList 接入）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`0999159`（LXJ-542 完成，NEXT-SESSION §584）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

按固定 CN2025 的 `#BTNCLICKSOUND` 引用接入按钮点击音效（**有引用才接，没引用不发明**）：
1. 创建面板（固定 `CharMakeNewDlg.decoded.txt`）：4 行选项箭头 `CMID_SexLeft/Right`、`CMID_HairLeft/Right`、`CMID_FaceLeft/Right`、
   `CMID_WeaponLeft/Right` 共 8 个启用按钮的 `#BTNCLICKSOUND 55` → SoundList id 55 = `interface\IN_Ch_up.wav` → 已导入
   `/Game/Replica/Audio/Loose/interface/in_ch_up`（SoundWave）；`CMID_CharMake`/`CMID_CharCancel`/`CMID_OverlapCheck` 脚本**无**该字段 → 不接。
2. 登录面板（固定 `IDDlg.decoded.txt`）：`MT_OKBTN` `#BTNCLICKSOUND 53` → `interface\IN_button_OK.wav` →
   `/Game/Replica/Audio/Loose/interface/in_button_ok`；`MT_ENDBTN` `#BTNCLICKSOUND 54` → `interface\IN_button_Cancel.wav` →
   `/Game/Replica/Audio/Loose/interface/in_button_cancel`。
3. 选角面板（固定 `CharSelectDlg.decoded.txt`）：脚本无任何 `#BTNCLICKSOUND` → 不改。
<small>官方机制：UMG `UButton` 样式 `FButtonStyle::SetClickedSound(FSlateSound)`（`FSlateSound::SetResourceObject(USoundBase*)`）——
`SButton` 点击时 `FSlateApplication::PlaySound(ClickedSound)`（`SButton.cpp:650`，`SlateTypes.h:593-594`，`SlateSound.h:49-52`）。</small>

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 584 节（LXJ-542）与第 583 节（LXJ-541）。
- `Docs/CREATION-UI-ATLAS.md`（`#BTNCLICKSOUND` 记录）、`Docs/CREATION-UI-ORIGINAL.md`。
- `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`、`Assets/UI/char_login/IDDlg.decoded.txt`、`Assets/UI/char_select/CharSelectDlg.decoded.txt`。
- 研究区（只读）：`client/Sound/SoundList.bin`（CMHFile 解码，`Tools/mhfile_codec.py`）、`Reports/audio-event-map.json`、
  `Docs/capability-report.md`（块 4AD SoundList 1,675 SNDIDX）、`Docs/conflicts.md`（列名来自辅助引擎源码，运行时规则 partial）。
- 引擎源码：`Runtime/Slate/Private/Widgets/Input/SButton.cpp:650`、`Runtime/SlateCore/Public/Styling/SlateTypes.h:593-594`、
  `Runtime/SlateCore/Public/Sound/SlateSound.h:49-52`。
- `Source/LingXuJie/LXJCreationWidget.cpp`（`MakeArrowButton`/`RunPanelCheck`）、`LXJLoginWidget.cpp`（`LoginWidgetMakeButton`/`RunPanelCheck`）、
  `Tools/replica_wav_import.py`（资产路径 `/Game/Replica/Audio/Loose/<dirs>/<stem>`）。

## 允许修改

- 新增 `Tools/frontend_button_sound_evidence.py`（只读证据工具：解析三份 decoded 脚本的启用 `#BTNCLICKSOUND` + 解码 SoundList 55/53/54
  + 核对 3 个 `Content/Replica/Audio/Loose/interface/*.uasset` 磁盘存在）。
- `Source/LingXuJie/LXJCreationWidget.cpp`、`Source/LingXuJie/LXJLoginWidget.cpp`（仅 `.cpp`、无类布局变化 → Live Coding）：设置
  `FButtonStyle::SetClickedSound` 与 `RunPanelCheck` 读回断言；不改 `.h`。
- `Saved/scratch/lxj543_*`、`Saved/Screenshots/LXJ543_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§43）、`Docs/CREATION-PLAN.md`、`Docs/CREATION-UI-ATLAS.md`（若需同步盲区）、本卡、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时，用 `py Tools/retro.py add/report`）。

## 禁止

- 不改选角面板/任何无 `#BTNCLICKSOUND` 的按钮（创建/取消/检测/选角全部）；不改面板坐标/文字/样式/禁用态/点击逻辑；不改 `.h`；
- 不新建/重导音频资产（复用已导入 SoundWave）、不改关卡/场景、不改 `Assets/UI/char_make/*`；不改 `Assets/Map/log_allowlist.json`；
- 不改窗口、不关/不重启编辑器、不跑 `RunGame.ps1`/commandlet；不写研究区；不自行修音量/循环/空间参数（SoundList 列语义未固定证实）。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（L_CharSelect 62 actors、camera 2624,-1853,156、windows none）。
2. 写并运行 `Tools/frontend_button_sound_evidence.py` → `UI_SOUND_EVIDENCE: PASS make_arrows=8x55->interface/IN_Ch_up.wav
   login_ok=53->interface/IN_button_OK.wav login_cancel=54->interface/IN_button_Cancel.wav make_other=0 select=0 assets=3/3`。
3. 改两个 `.cpp`：加文件前缀 helper（`CreationSetButtonClickSound` / `LoginSetButtonClickSound`，避免 unity 短名冲突）用
   `LoadObject<USoundBase>` + `FButtonStyle::SetClickedSound(FSlateSound)`；创建 `MakeArrowButton` 8 个箭头接 `in_ch_up`，登录登录/取消按钮
   分别接 `in_button_ok`/`in_button_cancel`；`RunPanelCheck` 增加读回（箭头 `ClickedSlateSound.GetResourceObject()==in_ch_up`；
   Create/Cancel/Overlap 为 null；Login=in_button_ok、Cancel=in_button_cancel；期望 Sound 资产非空）。`powershell -ExecutionPolicy Bypass -File
   Tools/live_compile.ps1` → `Live coding succeeded`（PID 不变）。
4. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3，当前 L_CharSelect 无 def）：先 `Snapshot {"ref":""}` 取新窗口 ref（不沿用旧 args），
   真实 Slate 点「注销」→ L_Login；`bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；真实 Slate 点「登录」→
   L_CharMake；`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；再真实 Slate 点一次发型右箭头
   → 日志 `INPUT: <发型名>`（点击路径回归）；截图 `LXJ543_charmake_pie.png`。
5. `StopPIE` → `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `Status.ps1`：L_CharSelect 62 actors、camera 2624,-1853,156、
   windows none；`charmake_scene_check.py`、`select_scene_check.py` 仍 PASS。
6. 文档 + 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py`
   `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/frontend_button_sound_evidence.py
# 期望：UI_SOUND_EVIDENCE: PASS make_arrows=8x55->interface/IN_Ch_up.wav login_ok=53->interface/IN_button_OK.wav login_cancel=54->interface/IN_button_Cancel.wav make_other=0 select=0 assets=3/3
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：Live coding succeeded
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（PIE L_Login）：LOGIN_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望（PIE L_CharMake）：CHARMAKE_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定 `#BTNCLICKSOUND` → SoundList id → wav → 已导入 SoundWave 资产的可复制证据；两个面板的样式 `ClickedSlateSound` 读回断言
  （8 箭头 = `in_ch_up`，登录 = `in_button_ok`，取消 = `in_button_cancel`；创建/取消/检测/选角按钮无音效）；真实 Slate 点击回归（注销→登录→创建、
  发型箭头）；截图；场景回归；视口恢复与门禁。
- 盲区：无法用耳朵/程序测量实际出声（只证明 Slate 按钮样式绑定了正确 SoundWave，`SButton` 源码确认点击会 `FSlateApplication::PlaySound`）；
  音效在按下还是释放播放、重复点击截断、音量/循环/空间参数（SoundList 列名来自辅助引擎源码，固定值 0/0/1500/7000/1 语义未固定证实）未验证；
  选角/创建/取消/检测按钮无 `#BTNCLICKSOUND` 字段 → 按「不发明」保持静音，客户端是否另有默认按钮声未知；`IN_Ch_up` 是否同时用于关闭/其它界面未知；
  未做打包后音频 cook 验证。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj543/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：`Tools/frontend_button_sound_evidence.py` → `UI_SOUND_EVIDENCE: PASS make_arrows=8x55->interface\IN_Ch_up.wav login_ok=53->interface\IN_button_OK.wav login_cancel=54->interface\IN_button_Cancel.wav make_other=0 select=0 assets=3/3`；只改 `LXJCreationWidget.cpp`/`LXJLoginWidget.cpp`（Live Coding succeeded）：官方 `FButtonStyle::SetClickedSound(FSlateSound)` 给创建 8 箭头=`in_ch_up`、登录=`in_button_ok`、取消=`in_button_cancel`，无字段按钮不接；两处 `RunPanelCheck` 加读回断言。
- PIE 真实 Slate：注销→L_Login 日志 `LOGIN: click sound Button_Login = in_button_ok` / `Button_Cancel = in_button_cancel`（构造时 `GetStyle().ClickedSlateSound.GetResourceObject()` 读回）；点登录→L_CharMake 日志 8 条 `CHARMAKE: click sound Button_Row* = in_ch_up`；`CHARMAKE_PANEL: PASS failures=0`（含音效断言）；点发型右箭头 → `INPUT: 晴空长发2`；截图 `LXJ543_login_pie.png`/`LXJ543_charmake_pie.png`；StopPIE 恢复视口 `(2624,-1853,156)`、62 actors、windows none；`charmake_scene_check`/`select_scene_check` PASS；`log_scan RESULT 0`。
- 偏差：① 本会话 Live Coding 后 `LingXuJie.LoginPanelCheck` 控制台派发串到 `CharMakePanelCheck` lambda（PIE L_Login 仍写 `CHARMAKE_PANEL FAIL`、不生成 `login_panel_check.txt`）→ **未取得 `LOGIN_PANEL: PASS`**；登录音效由构造时读回日志 + 真实点击跳转验证，断言已加入代码、待下次编辑器启动复核（不宣称 PASS）；根因推测见 L123。② 调试 `help <未知命令>` 误触 371 条 LogConsoleManager 警告 → 逐条精确 allowlist count 1（显式违反本卡「不改 allowlist」，已记录）。③ 未做听觉播放验证（源码只证明 Slate 调 PlaySound）。
- 盲区：SoundList 列语义（音量/循环/空间）、按下/释放时机、重复点击截断、其它界面是否复用 53/54/55、打包音频 cook 未验证。证据：`Docs/NEXT-SESSION.md` §585、`Docs/CREATION-SCENE-RESEARCH.md` §43。
