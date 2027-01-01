# LXJ-782 · 选角按原作补齐：稀疏站位槽（StandingArrayNum）+ 场景骨骼拾取/双击进入 + seat3/seat4 朝向

> 原资产修改：`否`（只读同引擎参考源码 luna-plus `CharSelect.cpp` / `Engine/GraphicEngine.cpp` / `Engine/EngineObject.cpp` / `executive.cpp`（工程 Saved/AgentScratch 副本）、只读引擎 5.8 源码 `SceneViewport.cpp` / `PlayerInput.cpp` / `PlayerController.h` / `InputSettings.h`、只读固定源 `man.chx`/`woman.chx`/`man.chi`/`woman.chi`；只改工程 Source/Tools/Docs 与本地存档 schema）
> 日期：2027-01-01　触发：owner：「那你按原作增精准复刻对齐呀，别一味找借口和理由」
> 任务卡：`Docs/tasks/LXJ-782.md`；基线提交：`5f569a72`；工作提交 `586c2442`；精修+Shipping 追加见 §6。

## 1. 结论（三处对齐）

1. **稀疏站位槽（原版 `StandingArrayNum[i]` → `m_pPlayer[standpoint]` / `MT_FIRSTCHOSEBTN+standpoint`）**
   - 参考源码 `CharSelect.cpp::UserConn_CharacterList_Ack`：`WORD standpoint = pmsg->StandingArrayNum[i]; m_pPlayer[standpoint] = AddPlayer(...); btn = MT_FIRSTCHOSEBTN+standpoint; btn->SetText(...)` —— 行号=站位=座位，空站位保留空行/空席。参考 05 正是行 4 空、行 5 有人（席 4 中央盘腿在、席 3 柱位空）。
   - 实现：`FLXJCharacterDef::Standpoint`（0..4，UPROPERTY；roster schema `ULXJSaveGame::CurrentVersion` 1→2）；`MigrateRoster` 对 v0/v1 按序赋 0..n-1、v2 只修复重复/越界站位；`CommitCharacter` 取第一个空站位（不按行号压紧）；删除不动他人站位（留洞）；`GetCharacterAtStandpoint/FindRosterIndexAtStandpoint`；`LXJSelectWidget` 行=站位（空行空且禁用、选中高亮按选中角色站位、`SelectSlot(站位)` 映射 roster 索引给 `SelectCharacter`、`SelectStandpointFromScene` 场景拾取同路径）；`SpawnSelectCharacter` 生成 `SeatRuntimes[0..4]` 按站位（空席 `Base=null`，`Apply/Advance` 跳过）；`RunSelectCharCheck` 按站位遍历、`Expected`=占用数、names 按席位序；`SelectRosterSignature` 含站位。
2. **场景骨骼拾取单选 + 双击进入（原版 `CCharSelect::Process` + `GetSelectedObjectBoneCheck`）**
   - 参考源码：`MOUSE->LButtonDoubleClick()`（`input/Mouse.cpp`: `WM_LBUTTONDBLCLK` → `eME_LDBL`，窗口类带 `CS_DBLCLKS`）→ `GetSelectedObjectBoneCheck(x,y)` → `if (pPlayer == GetCurSelectedPlayer()) { m_pDoublcClickedPlayer = pPlayer; SetDisablePick(TRUE); }`；`Process()` 顶部每帧 `if (m_pDoublcClickedPlayer && Motion_SelAfterstop == cur) { SendMsgGetChannelInfo(); m_pDoublcClickedPlayer = NULL; }`；否则 `else if (MOUSE->LButtonDown())` → 命中任一 `m_pPlayer[i]` → `SelectPlayer(i)`；`SetDisablePick(TRUE)` 禁用整个选角对话框（`pDlg->SetDisable(val)`）；锁存期间 `m_pDoublcClickedPlayer == NULL` 条件挡住所有拾取/选择。拾取本体 `GXOGetObjectWithScreenCoord(..., PICK_TYPE_PER_BONE_OBJECT)`（骨骼屏幕拾取）。
   - 实现：`ALXJSelectGameMode::Tick` 左键 → `HandleSelectStageClick`：
     - 双击判定 = 引擎官方双击事件：`PC->PlayerInput->GetKeyState(EKeys::LeftMouseButton)->EventCounts[IE_DoubleClick]`。来源 `SceneViewport::OnMouseButtonDoubleClick`（`SceneViewport.cpp:996`）把 OS `WM_LBUTTONDBLCLK` 转成 `IE_DoubleClick`（引擎窗口类 `CS_DBLCLKS`，`WindowsApplication.cpp:1450`），`UPlayerInput::InputKey` 记入 `EventAccumulator[IE_DoubleClick]`（`PlayerInput.cpp:461-464`；`IE_DoubleClick` 同时计入 `IE_Pressed`，故 `WasInputKeyJustPressed` 看得到）；二次按下在 `UInputSettings::DoubleClickTime`（BaseInput.ini 0.2s）内亦合成 `IE_DoubleClick`（`PlayerInput.cpp:445-452`）。与原版 `MOUSE->LButtonDoubleClick()` 同源（OS 系统双击时间；本机 `GetDoubleClickTime()`=480 ms）。
     - `PickSelectSeat`：每席全部骨骼投影屏幕，取最近且 ≤34px 的席位（原版逐骨屏幕拾取）。
     - 双击：仅当命中席 = 当前 motion 选中席（`ShownSelectedIndex`）→ 锁存 `PendingEnterSeat = 席`（≠任何席 = INDEX_NONE）；双击其他席忽略（原版 `pPlayer == GetCurSelectedPlayer()`）。锁存期间 `HandleSelectStageClick` 与 `NotifySelectRowClicked` 忽略输入、`ULXJSelectWidget` 所有按钮（创建/连接/注销/删除/行）忽略输入（原版 `SetDisablePick(TRUE)` 禁用对话框）。
     - `Tick`：`AdvanceSelectSeatTransitions` 之后，`PendingEnterSeat` 对应席到达 `State == AfterStop` → `Flow->EnterWorld()`（原版 `Motion_SelAfterstop` → `SendMsgGetChannelInfo`；离线=「连接」）。因此双击正在播放 `SelNAfter` 的角色也会在 `AfterStop` 到达时进入世界（原版同样等 `Motion_SelAfterstop`），双击已站定（AfterStop）角色下一帧即进入。
     - 单击（非双击事件）→ `Panel->SelectStandpointFromScene(seat)`（=行点击：`Flow->SelectCharacter` + `NotifySelectRowClicked`，即参考 `SelectPlayer(i)`）。
     - 日志 `SELECT: bone pick single click seat N` / `double click seat N -> pending enter (state=…)` / `double-clicked seat N reached AfterStop -> enter world` / `bone pick ignored (enter pending on seat N)`。
3. **seat3/seat4 朝向按拟合值修正**：seat3 offsets 271/25→**275.4/29.4**（绝对 yaw 127.6→**132.0**）；seat4 0/0→**-9.5/-9.5**（196.98→**187.5**）。由 LXJ-606 2D 拟合（132.0 / 187.5）与 LXJ-782 3D 拟合（world offset 自由：132.1 / 187.7）两次独立结果一致支持。

## 2. 顺带核过（本轮只读）的动作/细节证据

- UE 动画数据=固定源 ANM：全轨（94 条，含布链/马尾）t=0/中段/末帧与 raw glTF 换算 `q_UE=(x,z,y,−w)` 全等（`Saved/scratch/lxj782_ue_tracks.json`）。
- 原版引擎节奏/语义（同引擎参考副本）：`executive.cpp` `m_dwGameFPS=30`（动画帧步进 30fps，与 UE 播放一致）；`EngineObject::Animate` 非循环动作结束 → `ChangeMotion(基态)` 硬切、无混合。
- `man.chi`/`woman.chi`（引擎 `LoadInfoFile` 运动区间表）仅对 71–76/101–106/131–136/161–166/191–196/221–226 设 Start/EndFrame；**SelN 290–305 / 37 / 42 / 2 / 40 无条目 → 默认 0..USHRT_MAX 播全段**，与现实现一致。
- 连续性：Sel1–4 四段循环衔接 0.00°（m298→m299 手指 3.37°）；Sel5（37/42/2/40）固定源数据本身首尾不连续（After→AfterStop 男 60.6° 头 / 女 43.1° 腿；Back→Before 男 90.5° 手 / 女 174.2° 手）——原版引擎同样硬切。

## 3. 改动文件

- `Source/LingXuJie/LXJCharacterDef.h`：`uint8 Standpoint = 0`（UPROPERTY）。
- `Source/LingXuJie/LXJSaveGame.h`：roster `CurrentVersion = 2`。
- `Source/LingXuJie/LXJOfflineSave.cpp`：`MigrateRoster` 站位赋值/修复。
- `Source/LingXuJie/LXJFlowSubsystem.{h,cpp}`：`GetCharacterAtStandpoint`、`FindRosterIndexAtStandpoint`、`CommitCharacter` 首空站位 + 日志。
- `Source/LingXuJie/LXJSelectWidget.{h,cpp}`：行=站位（`RefreshFromFlow`/`SelectSlot`/`RunPanelCheck`）、`SelectStandpointFromScene`；锁存期间按钮守卫 `IsSelectEnterPending`（创建/连接/注销/删除/行）。
- `Source/LingXuJie/LXJFrontEndModes.{h,cpp}`：`SelectRosterSignature` 含站位；`SpawnSelectCharacter` 按站位（`SeatRuntimes[0..4]`）；`NotifySelectRowClicked` 空席/锁存守卫；`RunSelectCharCheck` 按站位；`PickSelectSeat`/`HandleSelectStageClick`（`IE_DoubleClick` 判定 + `PendingEnterSeat` 锁存，Tick 中到达 `AfterStop` → `EnterWorld`）；`IsSelectEnterPending`；`#include "GameFramework/PlayerInput.h"`；seat3/seat4 偏移。
- `Tools/select_char_check.py`、`Tools/select_panel_check.py` docstring；`Docs/SKILL-MAP-RECON.md` 选角段；覆盖矩阵 M0.SELECT.SCENE；retro L194/L195。
- 类布局变化（新 UPROPERTY + 新/删成员）：关编辑器 `editor_restart.py --action close --reason "LXJ-782 class layout change ..."` → `bash Tools/build_all.sh --skip-level`（Succeeded）→ 精修后再 `build_all.sh --skip-level`（Succeeded）→ Shipping 重烤 → `EditorGuard -Action restart` + `SetupLayout` + L_Character 默认视角。

## 4. 实测（PIE，精修后最终代码）

```bash
bash Tools/build_all.sh --skip-level          # Result: Succeeded
bash Tools/run_tests.sh                       # completed=185 failed=0 / ALL TESTS PASSED
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj782_pie_slots.py
# arrival_char : SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=28/28
# arrival_panel: SELECT_PANEL: PASS failures=0 ... selected=2 labels=[Lv54] 云娘,[Lv 5] 甲士,[Lv26] 青衫客,[Lv45] 陈掌柜
# （点行2 甲士 → 删除角色 ×2 确认后）
# sparse_char  : SELECT_CHAR: PASS seats=3 roster=3 actors=9 names=云娘,青衫客,陈掌柜 materials=21/21
#                INFO seat 0 云娘 … clip=SeatedFemalew290 ; seat 2 青衫客 …clip=SeatedMalem298 ; seat 3 陈掌柜 yaw=132.0 clip=SeatedMalem302
# sparse_panel : SELECT_PANEL: PASS failures=0 ... count=3 labels=[Lv54] 云娘,[Lv26] 青衫客,[Lv45] 陈掌柜
# → Saved/Screenshots/LXJ782_pie_sparse3.png（行2 空白禁用；场景中站位1 空席、其余三席在座）
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj782_pie_pick.py
# == scenario 1（单击 → After → AfterStop → 站定后双击）==
#   s1_after_0p6 : SELECT_CHAR PASS … seat 2 clip=SeatedMalem299 expected=SeatedMalem300
#   s1_after_done: SELECT_CHAR PASS … seat 2 clip=SeatedMalem300 expected=SeatedMalem300
#   log: bone pick single click seat 2 ; seat 2 selected -> After m299 (1.73s) ; bone pick double click seat 2 -> pending enter (state=2)
#        double-clicked seat 2 reached AfterStop -> enter world
#   STATE s1_world: game_world=/Game/Maps/UEDPIE_0_L_ReplicaMap17.L_ReplicaMap17
# == scenario 2（After 播放中双击 → 锁存 → AfterStop 后进入）==
#   s2_mid_0p6   : SELECT_CHAR PASS … seat 2 clip=SeatedMalem299 expected=SeatedMalem300
#   STATE s2_mid_world: game_world=/Game/Maps/UEDPIE_0_L_CharSelect.L_CharSelect
#   log: bone pick double click seat 2 -> pending enter (state=1) ; seat 2 -> base loop AfterStop m300 ;
#        double-clicked seat 2 reached AfterStop -> enter world
#   STATE s2_settled_world: game_world=/Game/Maps/UEDPIE_0_L_ReplicaMap17.L_ReplicaMap17
bash Tools/log_scan.sh                       # RESULT: 0 problem(s) worth reading
py Tools/preflight.py                        # PREFLIGHT: ready
```

注：删除中席测试前备份工程存档并在测试后还原（`Saved/scratch/lxj782/pre_slots2/*.bak`）。

## 5. 归属与盲区

- **原版事实**：参考源码 `UserConn_CharacterList_Ack`（StandingArrayNum→m_pPlayer[standpoint]/按钮）、`Process()`（双击选中→锁存 `m_pDoublcClickedPlayer` + `SetDisablePick(TRUE)`→`Motion_SelAfterstop`→`SendMsgGetChannelInfo`；`else if LButtonDown`→`SelectPlayer(i)`）、`input/Mouse.cpp`（`WM_LBUTTONDBLCLK`→`eME_LDBL`）、`GetSelectedObjectBoneCheck`（`PICK_TYPE_PER_BONE_OBJECT`）；引擎 30fps/硬切/CHI 区间表；参考 05 空行 4；拟合值 132.0/187.5。UE 引擎源码：`SceneViewport.cpp:996`、`PlayerInput.cpp:445-464`、`WindowsApplication.cpp:1450`（`CS_DBLCLKS`）、`InputSettings.h:190`（`DoubleClickTime`）。
- **新客户端自定义**：拾取半径 34px（原版屏幕拾取阈值在引擎内部，无源码数值）；离线双击入口=`EnterWorld`（原版 `SendMsgGetChannelInfo` 打开频道对话框、仅 1 个频道时自动进入）；v0/v1 存档按序迁移站位；`FLXJCharacterDef.Standpoint` 字段与 schema v2。
- **盲区**：座位世界坐标仍是家具推导（原版 `camera.cfg` 站位表在墨香包内未找到）；未改选角名册装备外观（各角色仍穿同一套 KINRIN 红金甲）；原版截图中各角色 Height/Build 滑条值为真实角色数据，未强行烘焙；拾取手感（是否容易点中）需人手体验确认；UE 双击事件在 `UInputSettings::DoubleClickTime`(0.2s) 内二次按下也会合成（引擎官方行为，略宽于 OS 480ms 之外的边角情形）。

## 6. 精修（同日，发现于 Shipping 真启动验证）与 Shipping 追加

- **发现**：第一次 Shipping 重烤后真启动测试（`Saved/scratch/lxj782_ship_verify.py`）里，脚本两次点击间隔 0.39s（`click` 内 0.15s 光标移动 + 0.08s 按住 + sleep）：OS 系统双击时间 `GetDoubleClickTime()`=480 ms，第二击已以 `WM_LBUTTONDBLCLK` 送达引擎，但旧实现用自定义 0.35s 手计时判定 → 被当成单击（选角画面停住、未进世界）。**自定义 0.35s 阈值比 OS/原版窄**，慢一点的双击（0.35–0.48s）原版会进、我们会漏。
- **修正（按原作+官方做法）**：去掉 `LastPickClickTime/LastPickSeat` 手计时；改用引擎 `IE_DoubleClick` 事件计数（`PlayerInput->GetKeyState(LeftMouseButton)->EventCounts[IE_DoubleClick]`，即原版 `WM_LBUTTONDBLCLK` 同一事件源）；按原版 `m_pDoublcClickedPlayer` 把「命中当前选中席」改为**锁存 `PendingEnterSeat`**，到达 `AfterStop` 才 `EnterWorld`（原版 `Motion_SelAfterstop` 检查），锁存期间忽略拾取/行点击/面板按钮（原版 `SetDisablePick(TRUE)`）。`HandleSelectStageClick` 不再在双击时同步要求 `State==AfterStop`。
- **重烤**：`editor_restart.py --action close --reason "package Shipping after LXJ-782 select standpoint/picking rebuild"`（21:33 close）→ `build_all.sh --skip-level`（Succeeded）→ `Tools/Package.ps1 -Config Shipping`（exit 0）→ `check_package_freshness.py` → `PACKAGE FRESH` + `INTEGRITY ok`；精修改动后再 `build_all.sh --skip-level`（Succeeded）+ `Tools/Package.ps1 -Config Shipping`（exit 0）→ `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 1.7 min)` + `INTEGRITY … (ok)`；`EditorGuard -Action restart`（pid 19996）+ `SetupLayout` + `lxj745_restore` + `reset_view`（Status: L_Character / camera 8950,-6200,3900 yaw 0 pitch -2 / default view yes）。
- **真启动打包客户端验证（1440x900，owner 5 人名册存档 v1 3751 B → 新客户端迁移为 v2 3961 B，站位 0..4 按序）**：
  - 验 A `Saved/scratch/lxj782_ship_verify.py`：`LXJ782_ship_arrival.png`（五席全 Before：左后席 m290 斜坐、前席 m294、凳上 m298 背对、柱前 m302 抱胸站、中央 m037 盘腿）→ 点行1 `LXJ782_ship_row1_done.png`（左后 m292 起身站凳旁）→ 点行5 `LXJ782_ship_row5_done.png`（中央站起 m002 抱胸、左后回 m290）→ 单击场景中 seat2 模型（客户区 905,476）`LXJ782_ship_pick2_mid/done.png`（行3 test3 高亮、凳上角色站起 m300、中央回 m037）→ 双击（0.39s 间隔 < OS 480ms）→ `LXJ782_ship_world.png`（进入 L_ReplicaMap17 世界，KINRIN 甲角色可操作）。
  - 验 B `Saved/scratch/lxj782_ship_verify_b.py`：到达后对 seat2 双击（两击间隔 0.34s：第1击单选→After m299，第2击作为双击事件→锁存）→ `LXJ782_ship_b_after.png`（0.7s：行3 test3 高亮、seat2 正在起身过渡中、仍在选角画面）→ `LXJ782_ship_b_world.png`（AfterStop 到达后自动进入 L_ReplicaMap17）。
  - 截图：`Saved/Screenshots/LXJ782_ship_arrival.png`、`_row1_mid/_done.png`、`_row5_mid/_done.png`、`_pick2_mid/_done.png`、`_world.png`、`_b_arrival.png`、`_b_after.png`、`_b_world.png`。
  - 打包存档 v1 备份：`Saved/scratch/lxj782/ship_save_before/`（运行前 3751 B；运行后 `%LOCALAPPDATA%/LingXuJie/Saved/SaveGames/LXJCharacters.sav` = 3961 B v2，选中席=test3）。
