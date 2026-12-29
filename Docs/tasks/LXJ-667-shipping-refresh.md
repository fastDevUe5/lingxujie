# 任务卡：LXJ-667（verification）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`verification`；基线提交：`c6683c07`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

重烤 Shipping 包并真启动打包客户端，证明 LXJ-666 新增/修改的 `Source/LingXuJie/LXJCombatFormula.h/.cpp` 及 4 条伤害路径接线已进入启动器包：`check_package_freshness.py` → `PACKAGE FRESH`、`VerifyPackage.ps1 -Config Shipping` 退出 0 且截图非黑。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新一节（第 708 节 LXJ-666）
- `AGENTS.md` 硬约束 0d（打包新鲜度门禁）/ 1 / 2b
- `Docs/reports/LXJ-665-shipping-refresh.md`（同流程上一次执行记录）

## 允许修改

- `Docs/tasks/LXJ-667-shipping-refresh.md`、`Docs/reports/LXJ-667-shipping-refresh.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- 打包产物 `Saved/Package/Shipping/`、`Saved/Logs/`、`Saved/Screenshots/`（不入库）

## 禁止

- 不改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`（本卡只验证，不引入新改动）。
- 不跑权威表导入、不重编 C++、不重建关卡（上一块已 171/171、log_scan 0、preflight ready）。
- 不扩大任务；同一问题两轮没有新证据就停；关编辑器只能走 `py Tools/editor_restart.py --action close --reason "..."`，先查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次；当前 2 次 close）。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 记录 `py Tools/check_package_freshness.py`（当前 `PACKAGE STALE`，最新输入是 LXJ-666 的源码）与 `py Tools/editor_restart.py --status`（60 分钟 2 次 close）与编辑器状态（当前运行 pid 13316）。
2. `py Tools/editor_restart.py --action close --reason "LXJ-667 re-cook Shipping after LXJ-666 combat formula"`；出现 `保存内容` 模态框时用 CUA 读窗截图 + 窗口定向按键选 `不保存`。
3. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（长操作放后台作业）。
4. `py Tools/check_package_freshness.py` → `PACKAGE FRESH`（含 INTEGRITY）。
5. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`。
6. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` → 截图 + 退出码。
7. 证据：截图路径、cook 日志关键行（Cooked packages / BUILD SUCCESSFUL / Error 行数）、退出码；写报告 + 卡结果 + handoff。

## 验收命令与期望

```bash
py Tools/check_package_freshness.py
# 期望最后一行：PACKAGE FRESH ...（含 INTEGRITY: ... OK）

powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30
# 期望：exit code: 0，screenshot: True，alive_after_sequence=True，DONE
```

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包比所有输入新、能启动、渲染出非黑画面、进程正常存活/退出；cook 日志无错误行。
- 盲区：① mtime 新鲜不等于字节级等同；② Shipping 默认不写日志文件（`WARNING: no packaged log found`），打包客户端内战斗公式在打包版未逐击验证；③ 截图停在启动器服务器列表，不代表游戏内逻辑。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/reports/LXJ-667-shipping-refresh.md`、`Saved/AgentScratch/lxj667_handoff.json`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj667_handoff.json`；卡改 `done`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 提交：工作提交（见 `git log -1`）；验收：`PACKAGE FRESH ... (by 7.0 min)` + `INTEGRITY ... (ok)`；`VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` exit code 0 / screenshot True / alive_after_sequence=True / DONE；cook `BUILD SUCCESSFUL`、exit 0、错误行 0；`preflight.py` ready、`log_scan` RESULT: 0、gates clean。
- 偏差与风险：`VerifyPackage.ps1` 报 `WARNING: no packaged log found`（Shipping 不落日志，运行日志未验证）；无 `Source/Content/Config/Tools/Assets` 改动；截图停在启动器服务器列表。
- 完整证据：`Docs/NEXT-SESSION.md` 第 709 节 / `Docs/reports/LXJ-667-shipping-refresh.md`
