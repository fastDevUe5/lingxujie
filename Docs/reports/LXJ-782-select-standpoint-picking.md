# LXJ-782 · 选角按原作补齐：稀疏站位槽（StandingArrayNum）+ 场景骨骼拾取/双击进入 + seat3/seat4 朝向

> 原资产修改：`否`（只读同引擎参考源码 luna-plus `CharSelect.cpp` / `Engine/GraphicEngine.cpp` / `Engine/EngineObject.cpp` / `executive.cpp`（工程 Saved/AgentScratch 副本）、只读固定源 `man.chx`/`woman.chx`/`man.chi`/`woman.chi`；只改工程 Source/Tools/Docs 与本地存档 schema）
> 日期：2027-01-01　触发：owner：「那你按原作增精准复刻对齐呀，别一味找借口和理由」
> 任务卡：`Docs/tasks/LXJ-782.md`；基线提交：`5f569a72`。

## 1. 结论（三处对齐）

1. **稀疏站位槽（原版 `StandingArrayNum[i]` → `m_pPlayer[standpoint]` / `MT_FIRSTCHOSEBTN+standpoint`）**
   - 参考源码 `CharSelect.cpp::UserConn_CharacterList_Ack`：`WORD standpoint = pmsg->StandingArrayNum[i]; m_pPlayer[standpoint] = AddPlayer(...); btn = MT_FIRSTCHOSEBTN+standpoint; btn->SetText(...)` —— 行号=站位=座位，空站位保留空行/空席。参考 05 正是行 4 空、行 5 有人（席 4 中央盘腿在、席 3 柱位空）。
   - 实现：`FLXJCharacterDef::Standpoint`（0..4，UPROPERTY；roster schema `ULXJSaveGame::CurrentVersion` 1→2）；`MigrateRoster` 对 v0/v1 按序赋 0..n-1、v2 只修复重复/越界站位；`CommitCharacter` 取第一个空站位（不按行号压紧）；删除不动他人站位（留洞）；`GetCharacterAtStandpoint/FindRosterIndexAtStandpoint`；`LXJSelectWidget` 行=站位（空行空且禁用、选中高亮按选中角色站位、`SelectSlot(站位)` 映射 roster 索引给 `SelectCharacter`、`SelectStandpointFromScene` 场景拾取同路径）；`SpawnSelectCharacter` 生成 `SeatRuntimes[0..4]` 按站位（空席 `Base=null`，`Apply/Advance` 跳过）；`RunSelectCharCheck` 按站位遍历、`Expected`=占用数、names 按席位序；`SelectRosterSignature` 含站位。
2. **场景骨骼拾取单选 + 双击已站起角色进入游戏（原版 `CCharSelect::Process`）**
   - 参考源码：`MOUSE->LButtonDoubleClick()` → `GetSelectedObjectBoneCheck(x,y)`；`if (pPlayer == GetCurSelectedPlayer()) { m_pDoublcClickedPlayer = pPlayer; SetDisablePick(TRUE); }`；下一帧 `if (Motion_SelAfterstop == cur) SendMsgGetChannelInfo()`；`else if (MOUSE->LButtonDown())` → 命中任一 `m_pPlayer[i]` → `SelectPlayer(i)`；拾取本体 `GXOGetObjectWithScreenCoord(..., PICK_TYPE_PER_BONE_OBJECT)`（骨骼屏幕拾取）。
   - 实现：`ALXJSelectGameMode::Tick` 左键 → `HandleSelectStageClick`：`PickSelectSeat` 把每席全部骨骼投影屏幕，取最近且 ≤34px 的席位；单击 → `Panel->SelectStandpointFromScene(seat)`（=行点击：`Flow->SelectCharacter` + `NotifySelectRowClicked`，即参考 `SelectPlayer(i)`）；双击（同席 0.35s 内）仅当该席=当前 motion 选中且 `State==AfterStop` → `Flow->EnterWorld()`（离线=「连接」），否则忽略（同原版分支）。日志 `SELECT: bone pick single click seat N` / `double click seat N -> enter world`。
3. **seat3/seat4 朝向按拟合值修正**：seat3 offsets 271/25→**275.4/29.4**（绝对 yaw 127.6→**132.0**）；seat4 0/0→**-9.5/-9.5**（196.98→**187.5**）。由 LXJ-606 2D 拟合（132.0 / 187.5）与 LXJ-782 3D 拟合（world offset 自由：132.1 / 187.7）两次独立结果一致支持。

## 2. 顺带核过（本轮只读）的动作/细节证据

- UE 动画数据=固定源 ANM：全轨（94 条，含布链/马尾）t=0/中段/末帧与 raw glTF 换算 `q_UE=(x,z,y,−w)` 全等（`Saved/scratch/lxj782_ue_tracks.json`）。
- 原版引擎节奏/语义（同引擎参考副本）：`executive.cpp` `m_dwGameFPS=30`（`m_dwTicksPerFrame=1000/30`，schedule 每帧 `frame_inc` 步进动画帧 → 30fps，与 UE 播放一致）；`EngineObject::Animate` 非循环动作结束 → `ChangeMotion(基态)` 直接把帧号设为基态 `StartFrame`（硬切、无混合）。
- `man.chi`/`woman.chi`（引擎 `LoadInfoFile` 读取的运动区间表）仅对 71–76/101–106/131–136/161–166/191–196/221–226 设 Start/EndFrame；**SelN 290–305 / 37 / 42 / 2 / 40 无条目 → 引擎默认 0..USHRT_MAX 播全段**，与现实现一致。
- 连续性：Sel1–4 四段循环衔接 0.00°（m298→m299 手指 3.37°）；Sel5（37/42/2/40）固定源数据本身首尾不连续（After→AfterStop 男 60.6° 头 / 女 43.1° 腿；Back→Before 男 90.5° 手 / 女 174.2° 手）——原版引擎同样硬切。

## 3. 改动文件

- `Source/LingXuJie/LXJCharacterDef.h`：`uint8 Standpoint = 0`（UPROPERTY）。
- `Source/LingXuJie/LXJSaveGame.h`：roster `CurrentVersion = 2`。
- `Source/LingXuJie/LXJOfflineSave.cpp`：`MigrateRoster` 站位赋值/修复。
- `Source/LingXuJie/LXJFlowSubsystem.{h,cpp}`：`GetCharacterAtStandpoint`、`FindRosterIndexAtStandpoint`、`CommitCharacter` 首空站位 + 日志。
- `Source/LingXuJie/LXJSelectWidget.{h,cpp}`：行=站位（`RefreshFromFlow`/`SelectSlot`/`RunPanelCheck`）、`SelectStandpointFromScene`。
- `Source/LingXuJie/LXJFrontEndModes.{h,cpp}`：`SelectRosterSignature` 含站位；`SpawnSelectCharacter` 按站位（`SeatRuntimes[0..4]`）；`NotifySelectRowClicked` 空席守卫；`RunSelectCharCheck` 按站位；`PickSelectSeat`/`HandleSelectStageClick`/`LastPickClickTime`/`LastPickSeat`；seat3/seat4 偏移。
- `Tools/select_char_check.py`、`Tools/select_panel_check.py` docstring；`Docs/SKILL-MAP-RECON.md` 选角段；覆盖矩阵 M0.SELECT.SCENE；retro L194。
- 类布局变化 → 关编辑器 `editor_restart.py --action close --reason "LXJ-782 class layout change ..."` → `bash Tools/build_all.sh --skip-level`（Succeeded）→ `EditorGuard -Action restart`（pid 11992）+ `SetupLayout` + L_Character 默认视角。

## 4. 实测

```bash
bash Tools/build_all.sh --skip-level          # Result: Succeeded
bash Tools/run_tests.sh                       # completed=185 failed=0 / ALL TESTS PASSED
py Saved/scratch/lxj782_pie_slots.py
# arrival_char : SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=28/28
# arrival_panel: SELECT_PANEL: PASS failures=0 ... labels=[Lv54] 云娘,[Lv 5] 甲士,[Lv26] 青衫客,[Lv45] 陈掌柜
# （点行2 甲士 → 删除角色 ×2 确认后）
# sparse_char  : SELECT_CHAR: PASS seats=3 roster=3 actors=9 names=云娘,青衫客,陈掌柜 materials=21/21
#                INFO seat 0 云娘 … yaw=-176.5 clip=SeatedFemalew290
#                INFO seat 2 青衫客 … clip=SeatedMalem298
#                INFO seat 3 陈掌柜 … yaw=132.0 clip=SeatedMalem302      （站位 1 空：无 seat 1 行、无 actor）
# sparse_panel : SELECT_PANEL: PASS failures=0
# → Saved/Screenshots/LXJ782_pie_sparse3.png（行2 空白禁用、其余三行；场景中前席空、其余三席在座）
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj782_pie_pick.py
# 单击 seat2（青衫客，屏幕 989,628）→ log `SELECT: bone pick single click seat 2` → `seat 2 selected -> After SeatedMalem299 (1.73s)` → `row click seat 2 (motion-selected -1 -> 2)` → `-> base loop AfterStop SeatedMalem300`
#   check: after_single_0p6 seat2 clip=SeatedMalem299 expected=SeatedMalem300 ; after_single_done seat2 clip=SeatedMalem300
# 双击 seat2 → `seat 2 already motion-selected (click ignored)` → `SELECT: bone pick double click seat 2 -> enter world` → game world = /Game/Maps/UEDPIE_0_L_ReplicaMap17.L_ReplicaMap17
bash Tools/log_scan.sh                       # RESULT: 0 problem(s) worth reading
py Tools/preflight.py                        # PREFLIGHT: ready
```

注：删除中席测试前已备份工程存档 `Saved/scratch/lxj782/LXJCharacters*.sav.bak` 并在测试后还原（随后 PIE 拾取测试选中了青衫客，Flow 按 v2 保存了工程开发存档：4 人、站位 0..3）。

## 5. 归属与盲区

- **原版事实**：参考源码 `UserConn_CharacterList_Ack`（StandingArrayNum→m_pPlayer[standpoint]/按钮）、`Process()`（双击选中+AfterStop→SendMsgGetChannelInfo；LButtonDown→SelectPlayer）、`GetSelectedObjectBoneCheck`（PICK_TYPE_PER_BONE_OBJECT）；引擎 30fps/硬切/CHI 区间表；参考 05 空行 4；拟合值 132.0/187.5。
- **新客户端自定义**：拾取半径 34px 与双击窗口 0.35s（原版阈值在引擎内部，无源码数值）；离线双击=「连接」(EnterWorld)；v0/v1 存档按序迁移站位；FLXJCharacterDef.Standpoint 字段与 schema v2。
- **盲区**：座位世界坐标仍是家具推导（原版 `camera.cfg` 站位表在墨香包内未找到）；未改选角名册装备外观（各角色仍同穿默认红金甲）；原版截图中各角色 Height/Build 滑条值为真实角色数据，未强行烘焙；拾取手感（是否容易点中）需人手体验确认。
