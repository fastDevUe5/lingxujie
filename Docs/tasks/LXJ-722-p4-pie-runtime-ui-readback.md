# 任务卡：LXJ-722（P4-02 PIE 运行时 UI 读回验证）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`p4_ui_runtime_verification`；基线提交：`44f83cd2`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写报告与 NEXT-SESSION。

## 唯一目标

在编辑器真实 PIE 的 UMG 界面上读回 P4-01 接入的离线存档交互：登录「保存账号」（PIE 重启恢复 + 取消勾选）、选槽、删除二次确认、登出、进世界、创建提交与取消，每步读到对应 `[LingXuJie] OFFLINE_SAVE:` / FRONTEND 日志与存档文件变化；既有 `LoginPanelCheck` / `SelectPanelCheck` / 创建面板检查回归 PASS；用户存档与编辑器现场恢复原状。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 764 节
- `Docs/reports/LXJ-721-p4-offline-save-flow-report.md`、`Docs/tasks/LXJ-721-p4-offline-save-flow.md`
- `Source/LingXuJie/LXJLoginWidget.cpp`（保存账号段约 402–413、814–900、`RunPanelCheck` 969+）、`LXJFlowSubsystem.cpp`（36/93/132/156/230/256/274/294/318）、`LXJSelectWidget.cpp`、`LXJCreationWidget.cpp`
- `Tools/login_panel_check.py`、`Tools/select_panel_check.py`、`Saved/scratch/lxj566_slate.py`、`Saved/scratch/lxj566_autocreate.py`

## 允许修改

- 仅在 PIE 验证暴露缺陷时改：`Source/LingXuJie/LXJLoginWidget.cpp`、`LXJSelectWidget.cpp/.h`、`LXJCreationWidget.cpp`、`LXJFlowSubsystem.cpp/.h`、`LXJOfflineSave.h/.cpp`；改后按官方途径编译（Live Coding / 类布局变化走 UBT）并重跑相关测试与账本
- `Docs/tasks/LXJ-722-*.md`、`Docs/reports/LXJ-722-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、`Docs/workflow/lessons.json`
- `Saved/scratch/`、`Saved/AgentScratch/`、`Saved/Screenshots/`（临时脚本与证据，不入库）

## 禁止

- 不联网、不运行原客户端、不回写原版/官方存档目录、不声称原版协议或原版保存时机（B10 保持 `needs_owner`）。
- 不覆盖用户真实存档：操作前必须备份并记 SHA256，结束后逐字节还原校验。
- 不改 UI 布局/美术/门禁阈值；不删测试；不批量保存资产；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 不扩大任务；同一问题两轮没有新证据就停。

## 执行步骤

1. 备份 `Saved/SaveGames/` 下的 `LXJCharacters.sav`、`LXJSettings.sav` 及备份槽到 `Saved/AgentScratch/lxj722_backup/`，记录 SHA256 与文件大小。
2. 启动编辑器（`Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`）；载入 `L_Login`、`StartPIE`；用 SlateInspector Snapshot/Type/Click 真实操作 UMG：服务器列表→连接→输入账号→勾选「保存账号」，读 `OFFLINE_SAVE: settings save account status=ok ... remember=1` 日志与设置槽文件；`StopPIE`→`StartPIE` 读到 `settings load status=ok ... remember=1` 且输入框恢复；取消勾选读到 `settings cleared (checkbox unchecked) removed=1`；再用登录按钮路径复读一次；每步跑 `Tools/login_panel_check.py`（`LOGIN_PANEL: PASS failures=0`）。
3. `L_CharSelect` PIE：点槽位→读 `OFFLINE_SAVE: roster save status=ok`；删除二次确认（第一次不写、第二次写且 count 减一）；注销→服务器列表；进世界→`ENTER_WORLD`/进世界日志且无意外存档写入；`Tools/select_panel_check.py` 回归 PASS。
4. `L_CharMake` PIE：创建提交→读 `OFFLINE_SAVE: roster save status=ok ... count=N+1`；取消→无 `roster save` 写入且回选角；创建面板检查回归。
5. 还原用户存档并校验 SHA256；`StopPIE`；载回 `L_ReplicaMap17`；`Tools/reset_view.py` 复位相机；`Tools/Status.ps1` 确认无 PIE、默认视角、`windows: none`；跑 `bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh
# RESULT: clean
```
```bash
grep -n 'OFFLINE_SAVE: settings save account status=ok' Saved/Logs/LingXuJie.log | tail -3
# 至少 1 条匹配
grep -n 'OFFLINE_SAVE: settings load status=ok' Saved/Logs/LingXuJie.log | tail -3
# 至少 1 条匹配（重启后恢复）
grep -n 'OFFLINE_SAVE: settings cleared (checkbox unchecked) removed=1' Saved/Logs/LingXuJie.log | tail -3
# 至少 1 条匹配
grep -n 'OFFLINE_SAVE: roster save status=ok' Saved/Logs/LingXuJie.log | tail -5
# 选槽/删除/创建提交各至少 1 条
grep -n 'LOGIN_PANEL: PASS failures=0' Saved/AgentScratch/lxj722_login_panel.txt
# 每步 PASS
grep -n 'SELECT_PANEL: PASS failures=0' Saved/AgentScratch/lxj722_select_panel.txt
# 回归 PASS
```

## 覆盖范围与盲区

- 覆盖：真实 PIE UMG 点击/输入驱动的离线存档读写、设置槽重启恢复、名册选槽/删除/创建写入、日志与文件证据、既有面板检查回归。
- 盲区：不证明原版存档协议/保存时机（B10 `needs_owner`）；不覆盖联网/官方服；不覆盖打包 Shipping 客户端。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改阈值、删测试或走非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：本卡收尾提交（报告 `Docs/reports/LXJ-722-p4-pie-runtime-ui-readback.md` + 本卡结果）+ `handoff.py` 指针提交；无 `Source/`/`Tools/` 改动。完整证据见 NEXT-SESSION 第 765 节。
- 验收：`LoginPanelCheck` / `SelectPanelCheck` / `CharMakePanelCheck` 均 `PASS failures=0`；`log_scan RESULT: 0`、`preflight PREFLIGHT: ready`、`audit_tooling RESULT: clean`、P4/P3 静态门 PASS、`p4_save.py --check` PASS（185 测试 0 失败）；`Saved/SaveGames/LXJCharacters.sav` 还原 SHA256 `1EE285D5…3510F`、PIE 停止、载回 `L_ReplicaMap17` 默认视角。
- 偏差：创建面板「取消」按 LXJ-549 既有裁决为 Stay + ResetSelection（留在创建界面、无 roster save 写入），不回选角；卡步骤 4 的「且回选角」与既有裁决/测试相反，本块未改行为，待原版固定证据。
