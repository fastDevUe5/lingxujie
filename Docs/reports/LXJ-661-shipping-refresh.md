# LXJ-661 报告：LXJ-659/660 之后重烤 Shipping 并真启动复验（2026-12-29）

## 目标

验证 LXJ-659 的权威怪物数值 C++（`ALXJMonster::ApplyAuthoritativeStats`）与 LXJ-660 的关卡重建结果（307 actor 的 `LingXuJie.umap`）有没有进入启动器包：Shipping 重烤 → `check_package_freshness.py` → `PACKAGE FRESH` → `VerifyPackage.ps1 -Config Shipping` 真启动打包客户端退出 0、截图非黑。

## 做了什么

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/editor_restart.py --status` → 60 分钟内 1 次（17:37:48 close），限流 3 次未触发。
2. `py Tools/check_package_freshness.py`（开工前）→ `PACKAGE STALE: an input is 68.4 min newer than the cooked paks`：包是 17:05:55，最新输入 `Content/Maps/LingXuJie.umap` 为 18:14:19（inputs scanned 23858）。
3. `py Tools/editor_restart.py --action close --reason "LXJ-661 re-cook Shipping after LXJ-659 authoritative monster stats C++ and LXJ-660 level rebuild"` → recorded close。首次等待 90 s 后编辑器仍运行（"a dialog is probably waiting"）：`Tools/Status.ps1` 卡住（后在后台完成），改用 CUA 读窗发现 `保存内容` 模态框（646×532，99 个未保存资产）。按 AGENTS 0d 用 CUA 在该对话框按 `Tab`、`Left` 把焦点移到 `不保存`，再 `Enter`；对话框关闭，`ed.getWindows()` 返回空，编辑器退出（不含保存）。
   - `useSystemInput: true` 尝试被拒（`FOREGROUND_DENIED`，Windows 拒绝前台），未发送任何系统输入；全程用窗口定向按键完成。
4. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（后台作业 `pwsh-0ee7bc39cfdd42c0`）：exit 0，`Packaged: Saved\Package\Shipping\Windows\LingXuJie\Binaries\Win64\LingXuJie-Win64-Shipping.exe`，165.1 MB，Bundled MSVC runtime VC145。
5. `py Tools/check_package_freshness.py`（烤后）→ `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 18.2 min)` + `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)` + `NOTE: mtime check only; does not prove the cooked bytes equal the sources.` 产物：`Content/Paks/LingXuJie-Windows.utoc` 2026-12-29 18:32:29 / 472358 B；exe 18:31:27 / 165.1 MB。
6. `Saved\Logs\package_cook.log`：`BUILD SUCCESSFUL`、`AutomationTool exiting with ExitCode=0 (Success)`、`Error:|Fatal error|LogCook: Error` 行数 0；IoStore 汇总 `Total 60` 容器（2132 modified / 0 added），文件汇总 `Total 3708` 条 / 462.09 MiB。
7. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `MCP server is listening on 127.0.0.1:8000`（18:32:59）→ `Tools\SetupLayout.ps1` → layout applied（editor 0,0 1494x864 / content 0,870 1494x516 / chat 1500,646 1040x740）。
8. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30`：launched pid=18980，window=14352404，W 3s + J 0.4s×2，`screenshot: True`，`alive_after_sequence=True`，`exit code: 0`，`DONE`；`WARNING: no packaged log found`（Shipping 不落日志文件）。
9. 截图：`Saved/Screenshots/Pkg_Run.png`（1296×759，2,028,161 B，sha256 `eca35b53…`）——启动器服务器列表画面，非黑屏（截图上另有一个非本工程窗口在左侧，属现有桌面窗口，未操作）。
10. `Tools\Status.ps1`：editor pid 16576 运行中、MCP listening、level L_Character、camera 8950,-6200,3900 yaw 0 pitch -2（default view: yes）、windows none、gate 后 dirty 2（只有本块文档）。
11. 收尾门禁：`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。

## 验收结论

- PASS：`PACKAGE FRESH`（18.2 min）+ `INTEGRITY ok`；`VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30` exit code 0 / screenshot True / alive_after_sequence=True / DONE；cook `BUILD SUCCESSFUL`、exit 0、错误行 0；编辑器已重启且布局/相机恢复默认。
- 偏差：`VerifyPackage.ps1` 报 `WARNING: no packaged log found`（Shipping 不写日志文件），"日志无 hard error"只能以 cook 日志 + 退出码/存活代替；第一次 close 被 `保存内容` 模态框挡住，用 CUA 选 `不保存` 后才退出。
- 未改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`（本卡只验证）。

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包 mtime 比全部扫描输入新（23858 个文件）、cook 成功无错误行、能启动并渲染非黑画面、进程按序列存活并在退出码 0 正常结束、编辑器环境已恢复。
- 盲区：① mtime 新鲜不等于字节级等同；② Shipping 默认不写运行日志，打包客户端内 75 张权威表逐表读取、`ApplyAuthoritativeStats` 的运行时行为、307 actor 关卡的实际加载结果均未在打包版逐项验证；③ 截图停在启动器服务器列表，W/J 输入未体现到该画面；④ 不跑 PIE，不重跑自动化测试（沿用 LXJ-659 编辑器内 163/163 的结果）。
