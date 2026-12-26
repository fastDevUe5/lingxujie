# 任务卡：LXJ-566（character · 选角 5 槽本地名册 + 点选切换 + 删除 + 本地持久化）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`9120f6a`（LXJ-565 完成，NEXT-SESSION §607）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把选角面板从「只显示 1 个已提交 def」扩成**本地 5 槽角色名册**（`TArray<FLXJCharacterDef>` + 选中索引，最多 5 个）：
`ULXJFlowSubsystem` 用官方 `USaveGame` + `UGameplayStatics::SaveGameToSlot/LoadGameFromSlot/DoesSaveGameExist`
（slot `LXJCharacters`，文件 `Saved/SaveGames/LXJCharacters.sav`）存取；`ULXJSelectWidget` 的 5 个槽按名册填名字并可点选
（切换选中并让舞台角色刷新为选中角色）；删除按钮启用并需二次点击（第一次文本 = 固定消息 12「确定要删除该角色吗？」）；
名册满 5 时拒绝创建（固定消息 17「角色已满，不可再创建。」）；二级密码确认后名册非空去 `L_CharSelect`、空仍去 `L_CharMake`。
**这是本地复刻的存档，不是原客户端账号/服务端协议，不声称恢复了服务端语义。**

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §607、§583（LXJ-541 单 def 现状）、§584（LXJ-542 消息 17）。
- `Assets/UI/char_select/CharSelectDlg.decoded.txt`：5 个 `$PUSHUPBTN` 槽（65–114 行）、删除按钮 `CS_BtnFuncDeleteChar`（53–64 行）。
- `Docs/CREATION-SCENE-RESEARCH.md` §21（选角面板）、`image_msg.bin` 12=确定要删除该角色吗？/17=角色已满，不可再创建。
- 源码：`Source/LingXuJie/LXJFlowSubsystem.{h,cpp}`、`LXJSelectWidget.{h,cpp}`、`LXJFrontEndModes.{h,cpp}`（`SpawnSelectCharacter`）、
  `LXJCreationWidget.cpp:603-613`、`LXJLoginWidget.cpp:889-903`。
- 引擎：`Engine/Source/Runtime/Engine/Classes/GameFramework/SaveGame.h:23`（`USaveGame`）；
  `.../Kismet/GameplayStatics.h:1124/1167/1175/1211`（CreateSaveGameObject/SaveGameToSlot/DoesSaveGameExist/LoadGameFromSlot）。

## 允许修改

- `Source/LingXuJie/`：新增 `LXJSaveGame.h`（`ULXJSaveGame : USaveGame`）；改 `LXJFlowSubsystem.{h,cpp}`、`LXJSelectWidget.{h,cpp}`、
  `LXJFrontEndModes.{h,cpp}`（Tick 舞台刷新 + 销毁旧 SelectChar）、`LXJCreationWidget.cpp`（接 `CommitCharacter` 返回值）、
  `LXJLoginWidget.cpp`（二级密码确认走 `ContinueAfterLogin`）。
- `Docs/tasks/LXJ-566-multi-character-roster.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（handoff）、
  `Docs/CREATION-PLAN.md` / `Docs/CREATION-SCENE-RESEARCH.md` 追加本节结论、lessons（需要时用 `py Tools/retro.py add/report`）。
- `Saved/scratch/lxj566_*`、`Saved/Screenshots/LXJ566_*`、`Saved/SaveGames/LXJCharacters.sav`（运行时存档）、`Saved/Logs/*`。
- 允许用 `EditorGuard.ps1 -Action restart` / `SetupLayout.ps1` / `lxj540_restore_view.py` 走合法 UBT 重启链（本卡有 UCLASS 布局变化）。

## 禁止

- 不改 `Content/` 资产、`Assets/`、关卡、`Config/`、`Tools/*.py` 既有断言（不改阈值来掩盖失败）。
- 不改选角面板的几何/文案（除删除确认临时文案走固定消息 12）；不加新 UMG 资产；不改世界外观（骨架问题另卡）。
- 不做真实服务器/账号认证/跨机器同步；不声称客户端原协议；不写研究区。
- 不跑 `RunGame.ps1`；不擅自关闭编辑器（只按 UBT 重启链）；同一问题两轮没新证据就停、写卡点报告。
- 不把测试存档留下当用户数据：验完把 `Saved/SaveGames/LXJCharacters.sav` 还原到开工前状态（原样恢复或删除）。

## 执行步骤

1. `py Tools/preflight.py` → ready；记 `Status.ps1` 基线（editor pid 12372，L_CharSelect 62 actors，camera 2624,-1853,156，windows none）。
2. 记固定证据与官方 API 行号；备份/检查 `Saved/SaveGames/LXJCharacters.sav`（如存在）。
3. 改 C++：FlowSubsystem 名册 API（`GetCharacterCount/GetCharacterAt/GetSelectedCharacterIndex/GetRosterRevision/SelectCharacter/
   DeleteSelectedCharacter/ContinueAfterLogin`；`CommitCharacter` 返回 bool；`GetCharacterDef/HasCharacterDef` 仍保留）；
   `USaveGame` 槽；SelectWidget 5 槽绑定 + 删除二次确认 + 满槽禁用创建/提示；FrontEndModes Tick 按 `RosterRevision` 变了就
   `DestroySelectCharacter`（只带 `SelectChar` tag）→ `SpawnSelectCharacter`；CreationWidget 接返回值；Login 确认改走 `ContinueAfterLogin()`。
4. UCLASS 布局变化：`py Tools/editor_restart.py --action close --reason "LXJ-566 class layout change: roster + slot handlers"` →
   `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → MCP → `SetupLayout.ps1` →
   `uepy.sh Saved/scratch/lxj540_restore_view.py` → L_CharSelect 62 actors camera 2624,-1853,156 → `select_scene_check.py` PASS。
5. PIE 验收（浮窗，SlateInspector 真实 Click/Type）：
   空存档 → `SelectPanelCheck` PASS（全槽/删除禁用、创建可用）；
   创建 1 个角色（名字 甲测试）→ 选角槽 0 显示、`select_char_check` PASS、存档文件出现、日志 `roster save ok`；
   再创建第 2 个（乙测试）→ 两槽显示、槽 0 点选 → 选中/舞台切到甲测试 → 点槽 1 → 舞台切到乙测试；
   选中槽 1 点删除（第 1 次只提示 → Snapshot 文本「确定要删除该角色吗？」且仍在）→ 再点删除 → 剩 1 个、槽 0 甲测试、槽 1 空；
   StopPIE → StartPIE 同一图 → 日志 `roster loaded: count=1`，槽 0 有名字、角色 actor 在；点连接 → 世界日志 `CHAR: applied name=甲测试`；
   满 5 拒绝与登录路由（名册非空 → L_CharSelect，空 → L_CharMake）逐项实测（可扩测试名册，最后还原存档）。
6. `RunTests.ps1` 全绿；`log_scan.sh` 0；`preflight` ready；`audit_tooling` clean；`audit_data` matches；`harvest_skill --check`；
   `retro.py check`；`select_scene_check.py` / `charmake_scene_check.py` 回归 PASS；恢复 L_CharSelect 现场 + 截图 → 写文档 → `git commit` → `handoff.py`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望 PREFLIGHT: ready
bash Tools/log_scan.sh
# 期望 RESULT: 0 problem(s) worth reading
```

- PIE 实测证据（待实跑后填精确输出）：`Saved/scratch/lxj566_*.txt/json`、日志切片、`Saved/Screenshots/LXJ566_*.png`。
- `SelectPanelCheck` 期望 `SELECT_PANEL: PASS failures=0`；`select_char_check` 期望带 `name=甲测试`；`roster loaded: count=1`。
- 结束后存档恢复原状（开工前无该文件 → 删除测试存档）。

## 覆盖范围与盲区

- 覆盖：5 槽 name/启用态、点选切换、舞台 actor 刷新、删除二次确认、满 5 拒绝固定消息、本地 `USaveGame` 落盘与重启后加载、
  登录有/无名册的路由；C++ 自动化测试与场景回归。
- 盲区：原客户端账号/服务端的槽位规则与持久化格式未知 → 本地存档为自选设计（非复刻证据）；槽位的选中高亮/删除确认 UI 形态是自选；
  删除确认只实现「再点同一删除按钮」的本地交互；未验证世界外观（骨架问题仍 blocked）；
  不验证多账号隔离（单机一个槽位文件）；不解 `CS_BtnFuncDeleteChar` 原客户端真实行为。

## 止损

同一问题两轮没有新证据就停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）。编译失败先修编译再重启；首次重启前确保代码
静态检查通过。若 UBT 后行为不符合验收，不通过「改阈值/删断言」通过：回退该处改动，记录现状。

## 交接

- 完成后把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj566/handoff_spec.json`（带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、
  `py Tools/harvest_skill.py --check`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 完成：`ULXJFlowSubsystem` 5 槽本地名册（`Characters`/`SelectedCharacterIndex`/`RosterRevision`）+ 新 `ULXJSaveGame : USaveGame`（`Saved/SaveGames/LXJCharacters.sav`，slot `LXJCharacters`）；`CommitCharacter` 返回 bool，新增 `SelectCharacter/DeleteSelectedCharacter/ContinueAfterLogin`；`LXJSelectWidget` 5 槽 handler、删除二次确认（固定消息 12）、满 5 拒绝（固定消息 17）、`SelectGameMode::Tick` 按 revision 清旧后重生。
- 验收：空/1/2/5 槽 `SELECT_PANEL PASS` + `SELECT_CHAR PASS`；真实 Slate 建 5 角、切槽 `cleared 3 select character actor(s)`、删除第 1 次仅显示「确定要删除该角色吗？」第 2 次才删；Stop→Start PIE `roster loaded: count=1/5` 加载；满 5 进 L_CharMake 点创建 Snapshot 显示「角色已满，不可再创建。」并停留；登录有名册→L_CharSelect、空→L_CharMake；`RunTests.ps1` `completed=23 failed=0`，场景回归/门禁全绿。
- 证据：`Docs/NEXT-SESSION.md` §608、`Saved/scratch/lxj566_log_slice.txt`（90 行）、`lxj566_selpanel_*.txt`、`lxj566_selchar_*.txt`、`Saved/Screenshots/LXJ566_roster5.png` / `LXJ566_delete_confirm.png` / `LXJ566_after_delete.png`。
- 偏差/盲区：UCLASS 布局变走合法 UBT 重启（close 18:06:09，ledger 2/60min，`Result: Succeeded` 18:06:24，editor pid 9284）；测试存档已删回开工前状态；本地存档/黄字选中/二次点击确认是自选设计（非原客户端协议证据），未测多账号/损坏存档/世界外观。
