# LXJ-665 报告：LXJ-664 之后重烤 Shipping 并真启动复验（2026-12-29）

## 目标

验证 LXJ-664 修改的 `Source/LingXuJie`（`LXJItems`/`LXJInventoryComponent` 装备加成改读 `DT_Item`）与重导入的 `Content/Data/DT_Item`（18075 行）进入启动器包：Shipping 重烤 → `check_package_freshness.py` → `PACKAGE FRESH` → `VerifyPackage.ps1 -Config Shipping` 真启动打包客户端退出 0、截图非黑。

## 做了什么

1. 开工门禁：`py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/editor_restart.py --status` → 60 分钟内 1 次 close（20:20:20 run_tests commandlet after DT_Item re-import），限流 3 次；`EditorGuard.ps1 -Action check` → editor=not running（LXJ-664 收尾已关闭，无需关闭）；工作区干净（HEAD `a6cc1c5e`）。
2. 开工前新鲜度：`py Tools/check_package_freshness.py` → `PACKAGE STALE: an input is 65.9 min newer than the cooked paks`（包 19:15:21，最新输入 `Source/LingXuJie/Private/Tests/LXJInventoryTests.cpp` 20:21:17，inputs scanned 23871）。
3. 建卡 `Docs/tasks/LXJ-665-shipping-refresh.md` + `Docs/workflow/current.json`（status `in_progress`、next_task LXJ-665）→ 开始提交 `0226b94a`；`preflight` ready。
4. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（后台作业 `pwsh-311d1a44a6894fff`，编辑器未运行）：exit 0，`Packaged: Saved\Package\Shipping\Windows\LingXuJie\Binaries\Win64\LingXuJie-Win64-Shipping.exe`，exe 165.1 MB，Bundled MSVC runtime VC145。
5. 烤后新鲜度：`py Tools/check_package_freshness.py` → `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 7.1 min)` + `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)` + `NOTE: mtime check only`；utoc `Saved\Package\Shipping\Windows\LingXuJie\Content\Paks\LingXuJie-Windows.utoc` 20:28:22（472382 B）。
6. cook 日志 `Saved\Logs\package_cook.log`：`BUILD SUCCESSFUL`、`AutomationTool exiting with ExitCode=0 (Success)`，`Error:|Fatal error|LogCook: Error` 行数 **0**。
7. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `MCP server is listening on 127.0.0.1:8000`（20:28:43）→ `Tools\SetupLayout.ps1` → layout applied（editor 0,0 1494×864 / content 0,870 1494×516 / chat 1500,646 1040×740）。
8. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30`：launched pid=8948，window=34408122，W 3 s + J 0.4 s ×2，`screenshot: True`，`alive_after_sequence=True`，`exit code: 0`，`DONE`；`WARNING: no packaged log found`（Shipping 不落运行日志）。
9. 截图：`Saved/Screenshots/Pkg_Run.png`（1296×759，2,104,439 B，sha256 `d8aec5372ab0ab3f3c31f190d4433b14bad6d9f9a9267765e4448120ef5dfa77`）——启动器服务器列表画面（牌坊/店铺/樱花 + 服务器列表），非黑屏。
10. 收尾门禁：`log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`audit_tooling.sh` → `RESULT: clean`；`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` → `class register is up to date`；`retro.py check` → `RESULT: OK`；`preflight.py` → `PREFLIGHT: ready`；`EditorGuard.ps1 -Action check` → `CHECK: healthy`。

## 验收结论

- PASS：`PACKAGE FRESH`（7.1 min）+ `INTEGRITY ok`；`VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` exit code 0 / screenshot True / alive_after_sequence=True / DONE；cook `BUILD SUCCESSFUL`、exit 0、错误行 0；编辑器已重启且布局恢复。
- 偏差：`VerifyPackage.ps1` 报 `WARNING: no packaged log found`（Shipping 不写日志文件），运行时日志以 cook 日志 + 退出码/存活代替。
- 未改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`（本卡只验证）。

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包 mtime 比全部扫描输入新（23871 个文件）、cook 成功无错误行、能启动并渲染非黑画面、进程按序列存活并在退出码 0 正常结束。
- 盲区：① mtime 新鲜不等于字节级等同；② Shipping 默认不写运行日志，打包客户端内 DT_Item 装备加成与 18075 行表的逐行读取未在打包版验证；③ 截图停在启动器服务器列表，W/J 输入未体现到该画面；④ 不跑 PIE，不重跑自动化测试（沿用 LXJ-664 的 170/170）。
