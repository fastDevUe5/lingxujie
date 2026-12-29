# LXJ-663 报告：LXJ-662 新增权威表之后重烤 Shipping 并真启动复验（2026-12-29）

## 目标

验证 LXJ-662 新增的 `Content/Data/DT_GameDesc`、`DT_ServerList`、`DT_LightCfg` 与 3 组只读 C++ 层（`LXJGameDesc` / `LXJServerList` / `LXJLightCfg`）进入启动器包：Shipping 重烤 → `check_package_freshness.py` → `PACKAGE FRESH` → `VerifyPackage.ps1 -Config Shipping` 真启动打包客户端退出 0、截图非黑。

## 做了什么

1. 开工门禁：`py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/editor_restart.py --status` → 60 分钟内 2 次 close（18:27:23 LXJ-661、19:04:12 LXJ-662），限流 3 次；`EditorGuard.ps1 -Action check` → editor=running pid 11704 mcp=True healthy；工作区干净（HEAD `53367c6c`）。
2. 开工前新鲜度：`py Tools/check_package_freshness.py` → `PACKAGE STALE: an input is 33.5 min newer than the cooked paks`（包 18:32:29，最新输入 `Content/Data/DT_PhysiqueHairList.uasset` 19:06:00，inputs scanned 23871）。
3. 建卡 `Docs/tasks/LXJ-663-shipping-refresh.md` + `Docs/workflow/current.json`（status `in_progress`、next_task LXJ-663）→ 开始提交 `fd232e21`；`preflight` ready。
4. `py Tools/editor_restart.py --action close --reason "LXJ-663 re-cook Shipping after LXJ-662 new DataTables and C++ readers"` → `sent WM_CLOSE to pid 11704 (posted=True)` → `editor: closed`，recorded close（无模态框阻塞）。
5. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（后台作业 `pwsh-ca55c0561cd84744`）：exit 0，`Packaged: Saved\Package\Shipping\Windows\LingXuJie\Binaries\Win64\LingXuJie-Win64-Shipping.exe`，exe `173148672` B（165.1 MB，19:15:21 前后），Bundled MSVC runtime VC145。
6. 烤后新鲜度：`py Tools/check_package_freshness.py` → `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 9.3 min)` + `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)` + `NOTE: mtime check only`。utoc `Saved\Package\Shipping\Windows\LingXuJie\Content\Paks\LingXuJie-Windows.utoc` 19:15:21。
7. cook 日志 `Saved\Logs\package_cook.log`：`BUILD SUCCESSFUL`、`AutomationTool exiting with ExitCode=0 (Success)`，`Error:|Fatal error|LogCook: Error` 行数 **0**。
8. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `MCP server is listening on 127.0.0.1:8000`（19:15:53）→ `Tools\SetupLayout.ps1` → layout applied（editor 0,0 1494×864 / content 0,870 1494×516 / chat 1500,646 1040×740）。
9. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30`：launched pid=14852，window=6882020，W 3 s + J 0.4 s ×2，`screenshot: True`，`alive_after_sequence=True`，`exit code: 0`，`DONE`；`WARNING: no packaged log found`（Shipping 不落运行日志）。
10. 截图：`Saved/Screenshots/Pkg_Run.png`（1296×759，2,103,651 B，sha256 `1d531cb4f68575a21d3cb8e0d01f1c0138e29ccc168aa0574e0c14633d9ea95b`）——启动器服务器列表画面（背景牌坊/店铺/樱花 + 服务器列表），非黑屏。
11. 收尾门禁（Git bash 用完整路径 `C:\Program Files\Git\bin\bash.exe`，本会话 PATH 无 bash）：`log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`audit_tooling.sh` → `RESULT: clean`；`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` → `class register is up to date`；`retro.py check` → `RESULT: OK`；`preflight.py` → `PREFLIGHT: ready`；`EditorGuard.ps1 -Action check` → `CHECK: healthy`。

## 验收结论

- PASS：`PACKAGE FRESH`（9.3 min）+ `INTEGRITY ok`；`VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` exit code 0 / screenshot True / alive_after_sequence=True / DONE；cook `BUILD SUCCESSFUL`、exit 0、错误行 0；编辑器已重启且布局恢复。
- 偏差：`VerifyPackage.ps1` 报 `WARNING: no packaged log found`（Shipping 不写日志文件），运行时日志以 cook 日志 + 退出码/存活代替。
- 未改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`（本卡只验证）。

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包 mtime 比全部扫描输入新（23871 个文件）、cook 成功无错误行、能启动并渲染非黑画面、进程按序列存活并在退出码 0 正常结束。
- 盲区：① mtime 新鲜不等于字节级等同；② Shipping 默认不写运行日志，打包客户端内三张新表逐表读取与 C++ 只读层运行行为未在打包版验证；③ 截图停在启动器服务器列表，W/J 输入未体现到该画面；④ 不跑 PIE，不重跑自动化测试（沿用 LXJ-662 的 169/169）。
