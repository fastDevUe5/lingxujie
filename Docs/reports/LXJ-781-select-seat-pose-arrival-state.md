# LXJ-781 · 选角五席姿势/动画状态机对齐原版：到达态全员 SelNBefore + 仅行点击驱动 After/AfterStop/Back

> 原资产修改：`否`（只读同引擎参考源码 luna-plus `CharSelect.cpp`（工程 `Saved/AgentScratch/lunaref_full` 副本）、只读固定源 `man.chx`/`woman.chx` 槽位与 `.anm`/`Seated*` AnimSequence；只改工程 C++/工具/文档）
> 日期：2027-01-01　触发：owner：「然后就是创建后的五个角色的姿势动画相关的好像明显还不够精准」
> 任务卡：`Docs/tasks/LXJ-781.md`；基线提交：`862e17da`。

## 1. 结论

1. **到达选角画面时五席全部播 `SelNBefore` 循环，没有任何席直接站起**。原版同引擎参考源码 `CCharSelect::UserConn_CharacterList_Ack`（luna-plus `CharSelect.cpp` L600–640）：对每个角色 `pPlayer->ChangeBaseMotion(Motion_SelBefore); pPlayer->ChangeMotion(Motion_SelBefore, 0);`，且进入时 `m_CurSelectedPlayer = UINT_MAX`（L44/L130），选中只发生在行按钮点击 `SelectPlayer(num)`（L401–437：`num == m_CurSelectedPlayer` 直接 return；否则 `PlayDeselectedMotion(m_CurSelectedPlayer); PlaySelectedMotion(num);`）。`PlaySelectedMotion`（L495：`ChangeMotion(Motion_SelAfter,0); ChangeBaseMotion(Motion_SelAfterstop)`）与 `PlayDeselectedMotion`（L512：`SelBack`→基态 `SelBefore`）**只在 SelectPlayer 里被调用**。
   参考截图互证：参考 05（4 人，行1 令狐冲#1 黄字高亮）seat0 仍坐姿 `m290`（Before，不是 AfterStop `m292` 单脚踩凳站）；owner 原版五角色图 `Saved/Screenshots/LXJ604_orig5_full.png`（行5 出其不意 高亮）五席全 Before（中央席 `m037` 盘腿坐、柱前席 `m302` 抱胸站）；参考 06（点击行5 之后）中央席才站起（`Sel5AfterStop = m002`）。
2. **LXJ-770 实现的两处偏差（已修）**：
   - `SpawnSelectCharacter` 把存档选中索引（`Flow->GetSelectedCharacterIndex()`）那席直接 spawn 成 `SelNAfterStop` 循环 → 到达画面中央席（行5/测试存档 SelectedIndex=4）直接站着（应为盘腿坐 `m037` Before）。即 owner 看到的“五个角色的姿势/动画不对”。
   - 文本 `ULXJSelectWidget::SelectSlot` 先调 `Flow->SelectCharacter(Index)`；当点的行就是存档高亮行时 Flow 早退（`SelectedCharacterIndex == Index` 不改 revision），Tick 里的 `SelectedIndex != ShownSelectedIndex` 分支不会触发 → 点高亮行角色不会站起（原版 SelectPlayer 在到达态 `m_CurSelectedPlayer=UINT_MAX` 时点任一行都会播 After→AfterStop）。
3. **动画数据本身没问题（实测）**：用 `unreal.AnimationLibrary.get_bone_pose_for_time` 采样 UE `SeatedMalem290/294/302` 的 13 根骨（bip01/spine/spine3/head/upperarm/forearm/thigh）t=0 局部四元数，与固定源 ANM 直接导出的 `Saved/scratch/seat_anim/all_male.gltf` 对应通道按 UE glTF 导入换算 `q_UE = (x, z, y, −w)` 逐项相等（例 m294 head UE (0.1515,0.1622,−0.0533,0.9736) = 换算值；spine3/thigh 等全部一致）。play length 5.033 s = 151 帧 @30fps。故“姿势不像”不是动画被导坏，而是到达态错席 + 原版数据如此（如 m290 男版本身前倾低头、w290 女版更直立）。
4. **修复后行为**（PIE 机器读回 + 截图）：
   - 到达：全体 `Before`（seat0 w290 / seat1 m294 / seat2 m298 / seat3 m302），`motion_selected=none`；
   - 点「云娘」（行1）：0.35 s 时 seat0 `w291`（After 一次性，expected base=w292）→ 3 s 后 `w292`（AfterStop 循环），其余席不变；
   - 再点「云娘」：no-op（仍 w292）；
   - 点「甲士」（行2）：0.5 s 时 seat0 `w293`（Back，base=w290）+ seat1 `m295`（After，base=m296）→ 3 s 后 seat0 回 `w290`（Before）、seat1 `m296`（AfterStop）；
   - `SELECT_CHAR: PASS` 六步全过。

## 2. 改动

- `Source/LingXuJie/LXJFrontEndModes.h`：`ALXJSelectGameMode` 新增公有非虚 `NotifySelectRowClicked(int32 Index)` 与内联 `GetMotionSelectedIndex()`（无新数据成员/无 UPROPERTY → 类布局不变，Live Coding 可编）；`ShownSelectedIndex` 注释改为“动作状态机当前选中席（INDEX_NONE=到达未选，全员 Before）”。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：
  - `SpawnSelectCharacter(World, OutSeats)`（去掉 SelectedIndex 参数）：全部席 `SelectSeatClipPath(Sex, Spec.BeforeMotion)`、`Runtime.State = Before`、日志 `state=Before` / `motion_selected=none`；
  - `ALXJSelectGameMode::Tick`：仅当 roster 内容签名变化时重建（重置 `ShownSelectedIndex = INDEX_NONE`）；删除 `SelectedIndex != ShownSelectedIndex` 的 Flow 驱动分支；保留 `AdvanceSelectSeatTransitions`；
  - `ALXJSelectGameMode::NotifySelectRowClicked(Index)`：越界/空席忽略；`Index == ShownSelectedIndex` 记日志 no-op（参考 SelectPlayer 对当前选中直接 return）；否则 `ApplySelectSeatTransition(SeatRuntimes, Old, Index)` 并把 `ShownSelectedIndex = Index`，日志 `SELECT: row click seat N (motion-selected old -> new)`；
  - `RunSelectCharCheck`：期望 clip 改按 `GetMotionSelectedIndex()`（到达 INDEX_NONE → 全席期望 Before；行点击后选中席 AfterStop/After、其余 Before/Back），新增 `select game mode missing` 与 motion-selected 越界断言。
- `Source/LingXuJie/LXJSelectWidget.cpp`：`SelectSlot(Index)` 在 `Flow->SelectCharacter(Index)` 之后（无论 Flow 是否早退）调 `ALXJSelectGameMode::NotifySelectRowClicked(Index)`。
- `Tools/select_char_check.py`：docstring 改为 LXJ-770/781 语义（到达全 Before、点击后 AfterStop/After/Back）。
- 文档：`Docs/SKILL-MAP-RECON.md`（选角段改为到达全 Before + 行点击驱动 + `NotifySelectRowClicked`）、`Docs/plans/replica-coverage.json`（M0.SELECT.SCENE evidence）+ 重生成 `Docs/REPLICA-COVERAGE.md`、retro L193、本报告、任务卡。

## 3. 实测

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
py Saved/scratch/lxj781_pie_state.py
# CHECK arrival:            SELECT_CHAR: PASS seats=4 roster=4 actors=12 materials=28/28
#   seat0 云娘 w290 | seat1 甲士 m294 | seat2 青衫客 m298 | seat3 陈掌柜 m302   （全部 Before）
# CHECK after_click_row1_mid:   seat0 clip=SeatedFemalew291 base=SeatedFemalew292 ; others unchanged
# CHECK after_click_row1_done:  seat0 clip=SeatedFemalew292 base=SeatedFemalew292
# CHECK reclick_same:           seat0 clip=SeatedFemalew292（no-op）
# CHECK after_click_row2_mid:   seat0 clip=SeatedFemalew293 base=SeatedFemalew290 ; seat1 clip=SeatedMalem295 base=SeatedMalem296
# CHECK after_click_row2_done:  seat0 clip=SeatedFemalew290 ; seat1 clip=SeatedMalem296 ; seat2 m298 ; seat3 m302
py Saved/scratch/lxj780_ui_shot.py
# SELECT_PANEL: PASS failures=0 ; CHARMAKE_PANEL: PASS failures=0
bash Tools/run_tests.sh        # completed=185 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh         # RESULT: 0 problem(s) worth reading
py Tools/preflight.py          # PREFLIGHT: ready
py Tools/replica_coverage.py --check   # REPLICA_COVERAGE: PASS units=40
bash Tools/audit_tooling.sh    # RESULT: clean
```

- 截图：`Saved/Screenshots/LXJ781_pie_select_arrival.png`（到达：四席全 Before，柱前陈掌柜抱胸站 m302，无站起席）、`LXJ781_pie_select_row1.png`（点云娘后 w292）、`LXJ781_pie_select_row2.png`（点甲士后 m296）。
- 参考对照：到达态＝参考 05 的坐姿/站位行为（座席号差异见盲区）；点行后的站起＝参考 06 / 原版 `SelectPlayer`。
- 动画数据核对：`Saved/scratch/lxj781_anim_samples.txt`（UE 采样）× `Saved/scratch/seat_anim/all_male.gltf`（raw），13 骨 t=0 全部一致。

## 4. 归属与盲区

- **原版事实**：参考源码 `UserConn_CharacterList_Ack` / `SelectPlayer` / `PlaySelectedMotion` / `PlayDeselectedMotion` / `Process`；固定源 `man.chx`/`woman.chx` 槽位 290–305 + 37/42/2/40；参考 05/06 与 owner 原版五角色图 `LXJ604_orig5_full.png`。
- **导入器推断**：`q_UE=(x,z,y,−w)` 换算核对；过渡切基态用 `AnimSequence::GetPlayLength()`。
- **新客户端自定义**：离线流程把 Flow 持久选中索引保留作 UI 高亮与「连接」目标（不驱动动作）；行点击经 `NotifySelectRowClicked` 驱动动作；检查改按 motion 选中态。
- **盲区**：
  - 名册 compact 索引 vs 原版 standpoint 槽位（`StandingArrayNum[i]` 稀疏站位）：参考 05 行4 空、席3 柱位空、席4 中央有人；本工程 4 人名册占席 0..3（席3 柱位有人、中央席空）。5 人名册时二者一致（owner 当前存档 5 人），4 人/删人留洞时不同 → 候选 `select_roster_standpoint_slots`。
  - 未逐席重拟合 yaw/站位（沿用 LXJ-606 拟合值：seat0 183.5/seat1 −175.0/seat2 192.0/seat3 127.6/seat4 197.0；fit RMS 6.6–20 px）；未改选角名册装备（各角色仍同穿默认红金甲）。
  - 原版点击选中时若旧选中仍在 After 未到 AfterStop 时的混合细节（`ChangeMotion` 叠层）无法从静态截图验证；本实现为直接切 clip。
  - Shipping 重烤真启动验证见追加节。


## 5. Shipping 重烤与真启动验证（2027-01-01 追加）

- C++ 改动后 Shipping 包 STALE → `py Tools/editor_restart.py --action close --reason "package Shipping after LXJ-781 select seat state machine rebuild"` → `powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping`（exit 0，Executable 165.3 MB）→ `py Tools/check_package_freshness.py` → `PACKAGE FRESH ... (by 5.8 min)` + `INTEGRITY ... ok` → `Tools/EditorGuard.ps1 -Action restart`（编辑器 pid 15036）+ `SetupLayout.ps1` + `lxj745_restore.py` + `reset_view.py`（L_Character 默认视角 8950,-6200,3900）。
- 真启动打包客户端（`py Saved/scratch/lxj781_ship_drive.py`，1440×900；脚本在每次点击前校验 `GetForegroundWindow()==hwnd`，失败即中止不点击）：登录→服务器列表「连接」(673,566)→「登录」(688,470)→二级密码 1234→「确认」(755,501) → 5 人名册选角（存档 test2,test2,test3,test4,test5；行5 黄字高亮=存档选中索引）：
  - `Saved/Screenshots/LXJ781_ship_select_arrival.png`：**五席全 Before** —— 左后/中前/右侧三席坐姿（m290/m294/m298）、柱前席抱胸站（m302 Before）、**中央席盘腿坐地（m037 Before，不再直接站起）**；与 owner 原版五角色图 `LXJ604_orig5_full.png` 的席位-姿态对应一致（差异只剩角色外观数据）。
  - `LXJ781_ship_select_row1_done.png`：点行1 test2 → 行1 高亮，左后席站上凳（m292 AfterStop：单脚踩凳站）。
  - `LXJ781_ship_select_row5_done.png`：点行5 test5 → 左后席回坐（m290 Before），中央席站起（m002 AfterStop）；`_mid` 两张为过渡中捕获（m291/m042）。
- 结论：启动器里到达选角=五席全 Before（与原版一致），点行才站起/回坐；文案/门禁同 §3。
