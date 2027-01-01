# LXJ-770 · 选角五席姿势/动画按逆向证据复刻：Sel Before/After/AfterStop/Back 状态机

> 原资产修改：`否`（只读固定源 `Character.pak` 的 `.anm`，与 2026 已装版共享条目逐字节一致，D41/LXJ-748；写工程 Source/Tools/Docs 与 Content 导入资产）
> 日期：2027-01-01　任务卡：`Docs/tasks/LXJ-770.md`　触发：owner 2027-01-01「一共最多可以创建5个角色，但5个角色的姿势和动画好像还是有问题，不要靠猜，要有实际逆向信息依据复刻精准」

## 1. 结论

当前五席只有 `SelNBefore` 坐姿循环（LXJ-602..606 都在调 clip/朝向/站位），**缺少原版「选中/取消选中」的动作状态机**：
点选列表某行只触发 roster 重建（同一个 clip）。原版语义（同引擎参考源码 luna-plus `CharSelect.cpp` +
`Motion.h` + 墨香本包 `.anm` + 原作截图 06）是：

- 列表到达：每位角色循环 `SelNBefore`（坐姿）。
- 选中某角色：`PlaySelectedMotion` → 播一次性 `SelNAfter` → 进入基态循环 `SelNAfterStop`（**站姿**）。
- 取消/换选：`PlayDeselectedMotion` → 播一次性 `SelNBack` → 回到 `SelNBefore`。
- 双击「当前 motion 已是 SelAfterStop」的角色才请求进游戏（离线副本用 UI「连接」按钮，不变）。

原作截图 06（`Docs/reference/login_flow/06_char_select_selected.png`，选中第 5 行「出棋不意」）对比 05：
05 里中央盘腿坐地的蓝衣人，在 06 站起来了 —— 正是 Sel5 `Before = m037`（盘腿）→ `After = m042` → `AfterStop = m002`（站）。实测吻合。

## 2. 逆向证据（只读）

### 2.1 同引擎参考源码（`Saved/AgentScratch/lunaref_full/luna-plus-master/[Client]LUNA/`）

- `CharSelect.cpp::UserConn_CharacterList_Ack`：`pPlayer->ChangeBaseMotion(Motion_SelBefore); pPlayer->ChangeMotion(Motion_SelBefore, 0);`（L634–635）
- `PlaySelectedMotion`（L495）：`ChangeMotion(Motion_SelAfter, 0); ChangeBaseMotion(Motion_SelAfterstop);`
- `PlayDeselectedMotion`（L512）：`ChangeMotion(Motion_SelBack, 0); ChangeBaseMotion(Motion_SelBefore);`
- `Process`（L199）：`Motion_SelAfterstop == curMotion` 时双击者 `SendMsgGetChannelInfo()`。
- `Motion.h` 旧编号（注释块）：`Sel1Before=290`（290–293 四连号）、`Sel2=294–297`、`Sel3=298–301`、`Sel4=302–305`、
  `Sel5=37/42/2/40`（2003-05-15 PJS 的 Sel1..Sel5 家族；2006 试验把 Sel1/Sel5 都改成 37；2008 后 LUNA 全并成 121/122/123/124）。
- standpoint = 服务器 `StandingArrayNum[i]`，列表行按钮 `MT_FIRSTCHOSEBTN + standpoint`（行号 == standpoint == 座位号）。

### 2.2 墨香本包数据（固定 CN2025 `Character.pak`，2026 已装版共享条目逐字节一致）

- `man.chx` / `woman.chx`：`*MOTION_NUM 466`，槽 i → `mNNN.anm` / `wNNN.anm`；**槽 121 = `null.anm`**（LUNA 后来的共享 121 不可用），
  290–305 与 37/42/2/40 男女子同号成对（`Saved/scratch/chx_motions.txt`）。
- 原生 ANM 解码（研究区 `Tools/validate_anm_native.decode_anm`，`Saved/scratch/anm_names.txt` / `sel_clip_bounds.txt`）：
  30 fps；Before = 150 帧（5.03 s）循环（Sel5 = 60 帧 2.0 s）；After 1.0–1.9 s；AfterStop 1.7 s（Sel5 0.8 s）；Back 0.83–1.57 s。
- 蒙皮包围盒（`sel_clip_bounds.txt`，glTF 世界 +z 向下）证明段间姿态首尾相接、AfterStop 全是站姿：
  - seat0（m290 底 0.939 → m291 末 0.426 → m292 0.426 = 站上凳面 50.85−42.6≈50.45 ✓ → m293 回 0.939）
  - seat1（m294 0.941 → m295 末 0.935 → m296 0.935 = 站在地面 → m297 回 0.939）
  - seat2（m298 0.939 → m299 末 0.434 → m300 0.434 = 站上凳面 → m301 回 0.939）
  - seat3（m302 0.941 → m303 0.941 → m304 0.941 = 站地面 → m305 0.947→0.941）
  - seat4（m037 1.046 → m042 末 1.007 → m002 1.003 = 站地面 → m040 0.987→1.028）
  - 女 `w290..w305 / w037→w042→w002→w040` 同型（w292 0.45 / w296 0.953 / w300 0.455 / w304 0.961 / w002 1.031）。
- 离线渲染（`Saved/scratch/lxj603_frames/male_m292/m296/m300/m304/m002.png`，本轮补渲）：
  m292 单腿踩凳站、m296 直立、m300 手扶头站、m304 手托下巴站、m002 站立待机 —— 全是站姿。
- 原版每段动作的语义属于「导入器推断/原版事实」：文件名/编号/帧数/首尾姿态为 measured；「先 After 再 AfterStop」的时序来自
  同引擎源码 + 截图 06 的可见结果（选中即站起），不能证明原版逐帧混合时长。

> 另一发现：m295/m296/w294 等 ANM 的块名里带 103 场景对象（Box66680/66677…）但全部 0 key（作者在 103 场景里做动作时的静态件），
> 不影响动作语义。

## 3. 改动

- `Tools/prepare_seated_anims.py`：MALE_CLIPS 22 / FEMALE_CLIPS 21（43 clip：原 13 + Sel 过渡 30 个：291–293 / 295–297 / 299–301 /
  303–305 / 042 / 002 / 040 男女各一套）；docstring 记 SelN 语义与实测帧数。
- `Tools/build_seated_anims.py`：EXPECTED 13 → 43（`SeatedMalem290..305`、`SeatedMalem037/042/002/040` 与 `SeatedFemalew…`）。
- 新增 `Tools/build_seated_anims.sh`：关 GUI 编辑器后官方 `UnrealEditor-Cmd.exe -run=pythonscript -script=Tools/build_seated_anims.py`
  全量导入（>12 资产规则）；输出 `Saved/Logs/seated_anims.log`。运行中 GUI 编辑器内 ≤12 pilot 走
  `Saved/scratch/lxj770_pilot_import.py`（2 clip：SeatedMalem291/292）已先 PASS。
- `Source/LingXuJie/LXJFrontEndModes.h`：`ELXJSelectSeatAnim {Before,After,AfterStop,Back}`、`FLXJSelectSeatRuntime`；
  `ALXJSelectGameMode` 新成员 `ShownRosterSignature / ShownSelectedIndex / bSelectStageSpawned / SeatRuntimes`（移除 `ShownRosterRevision`）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：
  - `FSelectSeatSpec` 改存 `BeforeMotion/AfterMotion/AfterStopMotion/BackMotion`（290/291/292/293 … 037/042/002/040），
    新增 `SelectSeatClipPath(Sex, Motion)`。
  - `PlaySelectSeatClip` / `SelectRosterSignature` / `ApplySelectSeatTransition` / `AdvanceSelectSeatTransitions`。
  - `SpawnSelectCharacter(World, SelectedIndex, OutSeats)`：选中席初始 `AfterStop` 循环，其余 `Before` 循环（副本离线存档会恢复
    SelectedIndex，进场时 UI 已高亮一行，与状态机一致）。
  - `ALXJSelectGameMode::Tick`：roster 内容签名变化（建/删/提交/载入）才重建 actor；仅选中索引变化 → 旧选中 Back（一次性）→Before、
    新选中 After（一次性）→AfterStop；Tick 倒计时（= `Clip->GetPlayLength()`）结束后切基态循环。
  - `RunSelectCharCheck`：期望 clip 按选中状态取 Before/After 或 AfterStop/Back（不再只认 Before），INFO 行打印 `clip=`（实际播放）
    与 `expected=`（基态循环）。
- `Tools/select_char_check.py` docstring 同步；`Docs/SKILL-MAP-RECON.md` 选角段更新；`Docs/plans/replica-coverage.json` M0.SELECT.SCENE evidence 追加并重生成
  `Docs/REPLICA-COVERAGE.md`。

## 4. 验证（命令 + 实测）

```bash
py Tools/prepare_seated_anims.py
# SEATED_ANIMS extracted 43 clip(s) ... SEATED_ANIMS: PASS
bash Tools/uepy.sh Saved/scratch/lxj770_pilot_import.py     # 运行中编辑器 pilot（2 clip）
# PILOT SeatedMalem291 ok=True length=1.90 / PILOT SeatedMalem292 ok=True length=1.70 / PILOT_IMPORT: PASS
py Tools/editor_restart.py --action close --reason "LXJ-770 class layout change build + seated anim commandlet import"
bash Tools/build_all.sh --skip-level          # Result: Succeeded (15:06:14)
bash Tools/build_seated_anims.sh              # 官方 commandlet 全量（GUI 关闭）
# SEATED_IMPORT SeatedFemalew292 skeleton=SK_CreationBaseW_Skeleton length=2.00 ... SEATED_IMPORT: PASS expected=43 missing=[] wrong_skeleton=[]
powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart   # MCP ready 15:06:45
powershell -ExecutionPolicy Bypass -File Tools/SetupLayout.ps1                   # layout applied
```

PIE（`Saved/scratch/lxj770_pie_driver.py`；流程：清空仓库存档 → L_CharSelect PIE → 通过 flow `start_char_make`/`commit_character`
提交 5 人混合名册 女甲(女,12)/男乙(男,5)/男丙(男,26)/男丁(男,45)/女戊(女,33)；SlateInspector 真点列表按钮；HighResShot 1440×900）：

- 初始（提交结束时 selected=4 女戊）`select_char_check`：`SELECT_CHAR: PASS seats=5 roster=5 actors=15 ... materials=40/40`；
  seat0 `SeatedFemalew290` / seat1 `SeatedMalem294` / seat2 `SeatedMalem298` / seat3 `SeatedMalem302`（Before），
  seat4 `SeatedFemalew002`（AfterStop）；截图 `Saved/Screenshots/LXJ770_pie_initial.png`（女戊在中央过道站立，其余 4 席坐/站原位）。
- 点列表「[Lv 5] 男乙」：日志 `SELECT: seat 1 selected -> After .../SeatedMalem295 (1.77s)`、
  `SELECT: seat 4 deselected -> Back .../SeatedFemalew040 (2.00s)` → 之后 `seat 1 -> base loop AfterStop .../SeatedMalem296`、
  `seat 4 -> base loop Before .../SeatedFemalew037`；0.7 s 时 mid check：seat1 `clip=SeatedMalem295`、seat4 `clip=SeatedFemalew040`；
  done check：seat1 `SeatedMalem296`、seat4 `SeatedFemalew037`；截图 `LXJ770_pie_row1_selected.png`（男乙站起、女戊回盘腿坐地）。
- 点列表「[Lv12] 女甲」：`seat 0 selected -> After .../SeatedFemalew291 (2.33s)`、`seat 1 deselected -> Back .../SeatedMalem297 (1.17s)` →
  `seat 1 -> base loop Before .../SeatedMalem294`、`seat 0 -> base loop AfterStop .../SeatedFemalew292`；截图 `LXJ770_pie_row0_selected.png`
  （女甲单腿踩凳站、男乙回坐、其余不动）。

收尾还原：StopPIE → `load L_Character` + `Tools/reset_view.py` → `Tools/Status.ps1`：level `/Game/Maps/L_Character`、camera
`8950,-6200,3900 yaw 0 pitch -2.0 default view: yes`、windows none；仓库 `Saved/SaveGames/LXJCharacters*.sav` 还原为备份
（sha256 `b4f06544…`）。owner `%LOCALAPPDATA%` 存档未改（mtime 仍 14:51）。

Shipping：

```bash
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0, 15:13:52
py Tools/check_package_freshness.py
# PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 7.4 min)
# INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)
```

真启动 Shipping（`Saved/scratch/lxj770_ship_step.py`，1440×900：连接(670,566)→登录(687,469)→二级密码 1/2/3/4→确认(755,501)）：
`Saved/Screenshots/LXJ770_ship_2_dialog.png`（登录框）、`LXJ770_ship_3_pw.png`（二级密码）、`LXJ770_ship_4_select.png`
（用户 4 人名册：选中行 `[Lv 1] test4` → 对应 seat3 以 `m304` AfterStop 站姿出现在柱前；其余 3 席 Before 坐姿）。随后关闭客户端。

其它门禁：`bash Tools/run_tests.sh` → `completed=185 failed=0 / ALL TESTS PASSED`；`bash Tools/log_scan.sh` → `RESULT: 0`；
`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/replica_coverage.py --check` →
`REPLICA_COVERAGE: PASS units=40 ...`；`py Tools/audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；
`py Tools/harvest_skill.py --check` → up to date。

## 5. 覆盖范围与盲区

- 覆盖：SelN 五族 Before/After/AfterStop/Back clip 从固定源提取→导入（43/43 骨架正确）→C++ 状态机（roster 内容重建、选中 After→AfterStop、
  取消 Back→Before）→PIE 5 人真点按钮读回（clip 名 + 日志 + 截图）→Shipping 真启动读回（当前选中席 AfterStop 站姿）。
- 盲区：原版 exe 受 Themida 保护，无法直接读出它的状态机；语义依据是同引擎源码 + 墨香本包 ANM 实测 + 原作截图 06 的可见结果；
  不证明原版动画混合时长/逐帧相位（我们的过渡按 clip 长度精确切换，没有 blend）；座位坐标/yaw 仍沿用 LXJ-602..606（本轮未改）；
  离线副本的 SelectedIndex 会随存档恢复、进场即高亮一行（原版进场是无选中），因此进场时该席直接以 AfterStop 站姿出现（与 UI 一致，
  但与「进场全坐」的原版首帧可能不同）；真 Shipping 只验证了「初始选中席站姿」，未在 Shipping 里点行（避免写 owner 存档）——
  选中切换的真点验证在 PIE 完成。
