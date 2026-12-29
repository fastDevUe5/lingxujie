# LXJ-667 报告：LXJ-666 之后重烤 Shipping 并真启动复验（2026-12-29）

## 目标

验证 LXJ-666 新增/修改的 `Source/LingXuJie/LXJCombatFormula.h/.cpp` 及 4 条伤害路径接线进入启动器包：Shipping 重烤 → `check_package_freshness.py` → `PACKAGE FRESH` → `VerifyPackage.ps1 -Config Shipping` 真启动打包客户端退出 0、截图非黑。

## 做了什么

1. 开工门禁：`py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/editor_restart.py --status` → 60 分钟内 2 次 close（20:20:20 run_tests commandlet after DT_Item re-import、20:43:33 UBT link blocked by editor），限流 3 次；`EditorGuard.ps1 -Action check` → editor=running (pid 13316)、mcp=True、CHECK: healthy；工作区干净（HEAD `c6683c07`）。
2. 开工前新鲜度：`py Tools/check_package_freshness.py` → `PACKAGE STALE: an input is 16.0 min newer than the cooked paks`（包 20:28:22，最新输入 `Source/LingXuJie/Private/Tests/LXJCombatFormulaTests.cpp` 20:44:19，inputs scanned 23874）。
3. 建卡 `Docs/tasks/LXJ-667-shipping-refresh.md` + `Docs/workflow/current.json`（status `in_progress`、next_task LXJ-667）→ 开始提交 `660da27e`；`preflight` ready。
4. `py Tools/editor_restart.py --action close --reason "LXJ-667 re-cook Shipping after LXJ-666 combat formula"` → `editor: closed`，recorded close；`EditorGuard.ps1 -Action check` → editor=not running。
5. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（后台作业 `pwsh-b8b558128d424968`，编辑器未运行）：exit 0，`Packaged: Saved\Package\Shipping\Windows\LingXuJie\Binaries\Win64\LingXuJie-Win64-Shipping.exe`，exe 173,152,768 B（20:50:16）。
6. 烤后新鲜度：`py Tools/check_package_freshness.py` → `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 7.0 min)` + `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)` + `NOTE: mtime check only`；utoc `LingXuJie-Windows.utoc` 20:51:18（472382 B），`global.utoc` 818 B。
7. cook 日志 `Saved\Logs\package_cook.log`：`BUILD SUCCESSFUL`、`AutomationTool exiting with ExitCode=0 (Success)`，`Error:|Fatal error|LogCook: Error` 行数 **0**。
8. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `MCP server is listening on 127.0.0.1:8000`（20:51:40）→ `Tools\SetupLayout.ps1` → layout applied（editor 0,0 1494×864 / content 0,870 1494×516 / chat 1500,646 1040×740）→ `Tools\RebuildInEditor.ps1 -Script Tools\reset_view.py` → `VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`。
9. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30`：launched pid=13136，window=13894074，W 3 s + J 0.4 s ×2，`screenshot: True`，`alive_after_sequence=True`，`exit code: 0`，`DONE`；`WARNING: no packaged log found`（Shipping 不落运行日志）。
10. 截图：`Saved/Screenshots/Pkg_Run.png`（1296×759，2,104,858 B，sha256 `f6a1d1f22cdd23226e7dd86bcc3c5f7720ec8df6867e9e5fff316531bb6e8b46`）——启动器服务器列表画面（牌坊/店铺/樱花 + 服务器列表），非黑屏。
11. 收尾门禁：`log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`audit_tooling.sh` → `RESULT: clean`；`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` → `class register is up to date`；`retro.py check` → `RESULT: OK`；`preflight.py` → `PREFLIGHT: ready`；`EditorGuard.ps1 -Action check` → editor=running (pid 7732)、mcp=True、`CHECK: healthy`。

## 验收结论

- PASS：`PACKAGE FRESH`（7.0 min）+ `INTEGRITY ok`；`VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` exit code 0 / screenshot True / alive_after_sequence=True / DONE；cook `BUILD SUCCESSFUL`、exit 0、错误行 0；编辑器已重启、布局恢复、相机复位。
- 偏差：`VerifyPackage.ps1` 报 `WARNING: no packaged log found`（Shipping 不写日志文件），运行时日志以 cook 日志 + 退出码/存活代替。
- 未改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`（本卡只验证）。

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包 mtime 比全部扫描输入新（23874 个文件）、cook 成功无错误行、能启动并渲染非黑画面、进程按序列存活并在退出码 0 正常结束。
- 盲区：① mtime 新鲜不等于字节级等同；② Shipping 默认不写运行日志，打包客户端内战斗公式（命中/闪避/暴击/防御）未在打包版逐击验证；③ 截图停在启动器服务器列表，W/J 输入未体现到该画面；④ 不跑 PIE，不重跑自动化测试（沿用 LXJ-666 的 171/171）。
