# LXJ-722（P4-02）PIE 运行时 UI 读回验证报告

日期：2026-12-30
任务卡：`Docs/tasks/LXJ-722-p4-pie-runtime-ui-readback.md`
计划：`Docs/plans/original-client-replica-plan.md` §8（P4-02）
证据等级：`offline_adaptation`（真实 PIE UMG 点击/输入驱动；未运行原客户端、未联网、未回写原版存档目录；B10 原版保存时机保持 `needs_owner`）。

## 1. 唯一目标与结论

在编辑器真实 PIE 的 UMG 界面上，用 SlateInspector Snapshot/Click/Type 真实操作登录、选角、创建面板，读回 P4-01 接入的离线存档读写日志与存档文件变化，回归既有面板检查，并在结束后逐字节还原用户存档与编辑器现场。

结论：**P4-02 的 PIE 运行时读回通过**（登录保存账号/重启恢复/取消勾选、选槽、删除二次确认、注销、进世界、创建提交/取消），`LoginPanelCheck` / `SelectPanelCheck` / `CharMakePanelCheck` 三条面板检查全部 `PASS failures=0`；用户存档已按 SHA256 还原，PIE 已停止，编辑器载回 `L_ReplicaMap17`、默认视角、`windows: none`。**1 条偏差**：创建面板取消按 LXJ-719/LXJ-549 既有裁决为 Stay（留在创建界面）+ ResetSelection，不回选角；任务卡步骤 4 的「且回选角」与既有裁决/测试相反，本块未改行为，按偏差记录。

## 2. 现场与备份

- 编辑器由 `Tools\EditorGuard.ps1 -Action restart` 拉起 → `Tools\SetupLayout.ps1` 布局；MCP 端口 8000 就绪；PIE 用 `EditorToolset.EditorAppToolset` 的 `StartPIE`（PlayMode_InEditorFloating）启动；未关闭编辑器 GUI。
- 用户存档备份（操作前）：`Saved/AgentScratch/lxj722_backup/LXJCharacters.sav`，3454 字节，SHA256 `1EE285D5F9CA3D5DCB425393A9800F5FD38F61AC5361195EF76FA1D93493510F`（`SHA256SUMS.txt`）。**备份时 `Saved/SaveGames/` 只有这一个文件**：没有 `LXJSettings.sav`、没有 `LXJCharactersBackup.sav`、没有 `LXJOfflineSettings.sav`（任务卡步骤 1 列的另两个文件当时不存在，故备份清单只登记实际存在的文件）。
- 结束时还原：`LXJCharacters.sav` 逐字节覆盖回原文件并删除测试期新生成的 `LXJCharactersBackup.sav`、`LXJOfflineSettings.sav`；校验 `Saved/SaveGames/LXJCharacters.sav` 长度 3454、mtime 2026/12/27 21:39:19、SHA256 与备份一致。

## 3. 实测步骤与证据

### 3.1 登录「保存账号」（P4-01 设置存档）

日志（`Saved/Logs/LingXuJie.log`）：

- 取消勾选：`[2026.12.30-09.51.08:667] ... OFFLINE_SAVE: settings cleared (checkbox unchecked) removed=1`（行 2538）
- 重启/重载后恢复：`[2026.12.30-09.52.31:625] ... OFFLINE_SAVE: settings load status=ok slot=LXJOfflineSettings remember=1 len=8`（行 3001）；再次进登录场景 `[2026.12.30-09.56.29:285] ... settings load status=ok ... remember=1 len=8`（行 3790）+ `LOGIN: saved account restored (len=8)`
- 勾选保存：`[2026.12.30-09.53.08:917] ... OFFLINE_SAVE: settings save account status=ok slot=LXJOfflineSettings remember=1 len=8`（行 3021）；重建后再次 `[2026.12.30-09.56.41:519] ... settings save account status=ok ... remember=1 len=8`（行 3805）
- 面板检查：`LOGIN_PANEL: PASS failures=0`（`Saved/AgentScratch/lxj722_login_save_account.txt` 与 `lxj722_login_restored.txt`，各首行 PASS；副本落在验收 grep 指向的 `Saved/AgentScratch/lxj722_login_panel.txt`）
- 快照证实输入框恢复：`Saved/scratch/lxj566_snap_r1.txt`（登录框显示 lxj722qa、密码框隐藏、保存账号 cb5 checked）。

### 3.2 选择角色 / 删除二次确认 / 注销 / 进世界

- 进 `L_CharSelect` 后快照 sel0（3 个原有角色：甲士 Lv5、青衫客 Lv26、陈掌柜 Lv45；`Saved/scratch/lxj566_snap_sel0.txt`）。
- 选中/切槽：`SelectCharacter` 写入 `roster save status=ok version=1 count=5 selected=3 slot=LXJCharacters backup_slot=LXJCharactersBackup`（09.55.18.381）；切到第 5 个角色（lxj722乙）`count=5 selected=4`（09.54.37.713）；删除后选中 lxj722甲 `count=5 selected=3`（09.55.18.381）；最终选甲士 `count=5 selected=0`（09.56.54.793）。
- 删除二次确认：
  1. 首次点击「删除角色」→ 日志 `DeleteRequested -> CharacterSelect accepted Stay guard=HasSelectedCharacter revision=18`（09.55.25.367）+ `SELECT: delete confirm requested slot=3 name=lxj722甲`；**未写 roster save**（相邻无 OFFLINE_SAVE 行）。
  2. 再次点击确认 → `DeleteConfirmed -> CharacterSelect ... revision=19`（09.55.31.552）+ `roster save status=ok version=1 count=4 selected=3`（09.55.31.553）；快照 del1 显示 4 角色、创建按钮恢复可用、删除按钮恢复可用。
- 创建提交：`CommitCharacter` → `CharacterCommitted -> CharacterSelect accepted rule=Travel guard=RosterHasSpace revision=27`（09.56.21.920）；`roster save status=ok version=1 count=5 selected=4`（09.56.21.921）；`SELECT_PROMPT: has_def=1 name=﻿lxj722丙 count=5 selected=4 level=1`（测试名带 BOM，因 PowerShell `Set-Content -Encoding UTF8` 写入测试名文件；仅测试数据，已随存档还原删除；不是产品缺陷，记录以免误读日志）。
- 注销：点击「注销」→ `SELECT: logout -> login`、`LogoutRequested -> ServerList accepted rule=Travel guard=None caller=BeginLogin revision=29`（09.56.29.208）；LoadMap `L_Login`；无 roster save；`LoginSceneReady -> ServerList accepted Stay ... caller=ULXJLoginWidget::NativeConstruct revision=30`（09.56.29.285）。
- 重新登录 → 选角 → 选中甲士 → 点「连接」进世界：`roster save ... count=5 selected=0`（09.56.54.793，选槽写入）；`SELECT: connect -> world`（09.56.56.550）；`WorldEnterRequested -> World accepted rule=Travel guard=HasSelectedCharacter ... caller=EnterWorld revision=36`；`FLOW: enter world with selected character: name=甲士 sex=0 hair=2 face=4 weapon=1 height=0.55 build=0.55 level=5`；LoadMap `L_ReplicaMap17`；`Player ready at V(X=8950.00, Y=-6200.00, Z=3875.00) (level 1)`；`WorldSceneReady -> World accepted Stay ... caller=ALXJGameMode::StartPlay revision=37`（09.56.56.631）。09.56.56–58 日志**无 OFFLINE_SAVE/roster save** ⇒ 进世界无意外存档写入。
- `Tools/select_panel_check.py` 在 `L_CharSelect` PIE 内运行：`SELECT_PANEL: PASS failures=0`（INFO dialog 197x345、slots 5 count=5 selected=4、labels 含 lxj722甲/lxj722乙）。存 `Saved/AgentScratch/lxj722_select_panel.txt`。

### 3.3 创建面板（L_CharMake PIE）

- 快照 make0/make7（`Saved/scratch/lxj566_snap_make0.txt` / `lxj566_snap_make7.txt`）：textbox、检测 disabled、性别/发型/脸型/武器箭头、身高/体型 slider、创建、取消。
- 输入名字 `lxj722甲` → 点「创建」→ 回到 `L_CharSelect` 且新角色出现：`CharacterCommitted ... revision=9`、`roster save status=ok version=1 count=4 selected=3`（09.53.50.092）。再创建 `lxj722乙` → `roster save ... count=5 selected=4`（09.54.37.713）、`SELECT_PROMPT name=lxj722乙 count=5 selected=4 level=1`。
- **取消**：输入 `lxj722乙` 后点「取消」→ `FLOW: FRONTEND: state=CharacterCreation event=CreationCancelled -> CharacterCreation accepted rule=Stay guard=None caller=ULXJCreationWidget::OnCancelClicked revision=14`（09.54.05.825）、`INPUT: cancel -> name= ...`；快照 make5 仍为创建界面、名字清空；**无 roster save**。源码 `Source/LingXuJie/LXJCreationWidget.cpp:687-696`（`OnCancelClicked` 通知 `CreationCancelled` 后 `ResetSelection()`）；`LXJOfflineFrontend.cpp` 规则表 `CreationCancelled -> CharacterCreation Stay`；`LXJ-549` 既有裁决：取消=ResetSelection、不返回选角（无原版固定证据，不改行为）。
- `Tools` 下无 `charmake_panel_check.py`（检查由编辑器控制台命令 `LingXuJie.CharMakePanelCheck` 输出，脚本在 `Saved/scratch/charmake_panel_check.py`）→ `CHARMAKE_PANEL: PASS failures=0 | INFO dialog 251x389 ... INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes | INFO rotation ... | INFO weapon ... | INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5`；存 `Saved/AgentScratch/lxj722_charmake_panel.txt`。

## 4. 收尾状态与验证

- `StopPIE`（`EditorToolset.EditorAppToolset.StopPIE`，返回 `{"returnValue":null}`）→ 存档还原并校验 SHA256 → `Tools/uepy.sh Saved/scratch/lxj722_load_replica.py` 载回 `/Game/Maps/L_ReplicaMap17`（返回 `LXJ722 LOAD_REPLICA True`）→ `Tools\RebuildInEditor.ps1 -Script Tools\reset_view.py ... -WaitPattern 'VIEW: camera now'`（日志 `VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`）。
- `Tools\Status.ps1`：editor running (pid 21616)、mcp 8000 listening、guard healthy、level `/Game/Maps/L_ReplicaMap17`（actors 287）、camera `8950, -6200, 3900 yaw 0 pitch -2.0 default view: yes`、windows: none。
- 门禁（全部本块收尾复跑）：
  - `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`
  - `py Tools/preflight.py` → `PREFLIGHT: ready`
  - `bash Tools/audit_tooling.sh` → `RESULT: clean`
  - `py Tools/audit_data.py` → skill doc 行 `matches FIXED_PAYLOAD_17`；另有既存 `1 input file hashes differ from the ledger`（P3-01/P3-02 源文件 sha 漂移，P4-01 已记录，P4 不属本块范围；`harvest_skill --check` up to date）
  - `py Tools/original_import/p4_save.py --check` → `ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 corrupt_fallback=1 b_needs_owner=10 unapproved_original_persistence_claims=0 offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0`
  - `py Tools/audit_original_replica.py --phase P4 --gate static --strict` → `ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0`
  - `... --phase P4 --gate static --self-test` → `SELF-TEST 40 false promotions rejected`
  - `... --phase P3 --gate static --strict` → `ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0`
- 未修改任何 `Source/`、`Tools/` 或账本文件（本次只做验证）；工作提交只含本报告与任务卡结果。

## 5. 覆盖范围与盲区

- 覆盖：真实 PIE 下 UMG 点击/输入驱动的设置/名册离线读写、PIE 重建后的账号恢复、取消勾选清除、名册选槽/删除二次确认/注销/进世界/创建提交与取消；三条既有面板检查回归；日志与存档文件证据；用户存档与现场还原。
- 盲区：不证明原版客户端存档协议或保存时机（B10 仍 `needs_owner`）；不覆盖联网/官方服务器；不覆盖启动器 Shipping 打包副本；不覆盖 `ESC` 键或鼠标悬停等未用 SlateInspector 触发的交互路径；创建界面取消「是否应回选角」按 LXJ-549 保持既有裁决，等待原版固定证据。
