# 任务卡：LXJ-658（verification）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`data_tables`；基线提交：`7dc9153d`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

重烤 Shipping 包并真启动打包客户端，证明最新只读数据层（75 张权威表，含 LXJ-657 的 DT_Monster 67 列）在启动器包里生效：`check_package_freshness.py` → `PACKAGE FRESH`、`VerifyPackage.ps1 -Config Shipping` 截图正常且日志无 hard error。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新一节（第 699 节 LXJ-657）
- `AGENTS.md` 硬约束 0d（打包新鲜度门禁）/ 1 / 2b

## 允许修改

- `Docs/tasks/LXJ-658-shipping-reverify.md`、`Docs/reports/LXJ-658-shipping-reverify.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- 打包产物 `Saved/Package/Shipping/`、`Saved/Logs/`、`Saved/Screenshots/`（不入库）

## 禁止

- 不改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`（本卡只验证，不引入新改动）。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（先查 `py Tools/editor_restart.py --status`，60 分钟限流 3 次）。
- 不重跑权威表导入/不重编 C++（工作区已 162/162、log_scan 0、preflight ready）。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 记录 `py Tools/check_package_freshness.py`（当前应 `PACKAGE STALE`）。
2. `py Tools/editor_restart.py --action close --reason "LXJ-658 re-cook Shipping (75 tables incl. LXJ-657 DT_Monster 67 cols)"`。
3. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（关编辑器时）。
4. `py Tools/check_package_freshness.py` → `PACKAGE FRESH`（含 INTEGRITY）。
5. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`。
6. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` → 截图 + 日志。
7. 证据：截图路径、日志关键行（DT_Monster/DT_* 加载行、hard error 数）、退出码；写报告 + 卡结果 + handoff。

## 验收命令与期望

```bash
py Tools/check_package_freshness.py
# 期望最后一行：PACKAGE FRESH ...（含 INTEGRITY: ... OK）

powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30
# 期望：exit 0，截图非黑，日志无 hard error
```

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包是否新鲜、能启动、渲染出画面、日志无 hard error。
- 盲区：不证明 75 张表在打包客户端被逐表读取（无视觉/玩法改动，桌面场景不依赖这些表）；不跑 PIE。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/reports/LXJ-658-shipping-reverify.md`、`Docs/NEXT-SESSION.md` 新节（`Saved/AgentScratch/` 正文 + `py Tools/handoff.py --spec Saved/AgentScratch/lxj658_handoff.json`），卡改 `done`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 提交：工作提交（见 `git log -1`）；验收：`check_package_freshness.py` → `PACKAGE FRESH ... (by 28.7 min)` / `INTEGRITY ... (ok)`、`VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` exit 0 / screenshot True / alive_after_sequence=True / exit code 0、cook 2167 包成功无错误行、`preflight.py` ready。
- 偏差与风险：`VerifyPackage.ps1` 报 `WARNING: no packaged log found`（Shipping 不落日志），"日志无 hard error"未用打包客户端运行日志验证，以 cook 日志 + 退出码/存活代替；截图停在服务器列表。
- 完整证据：`Docs/NEXT-SESSION.md` 第 700 节 / `Docs/reports/LXJ-658-shipping-reverify.md`
