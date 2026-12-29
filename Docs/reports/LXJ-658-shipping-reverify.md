# LXJ-658 报告：重烤 Shipping 并真启动打包客户端复验（2026-12-29）

## 目标

验证最新只读数据层（75 张权威表，含 LXJ-657 的 DT_Monster 67 列）在启动器包里生效：Shipping 重烤 → `check_package_freshness.py` → `PACKAGE FRESH` → `VerifyPackage.ps1 -Config Shipping` 真启动打包客户端截图正常。

## 做了什么

1. `py Tools/check_package_freshness.py`（开工前）：`PACKAGE STALE`——包是 2026-12-28 13:27:46，最新输入 `Content/Data/DT_PhysiqueHairList.uasset` 为 2026-12-29 16:37:13（1629.5 min 新）。
2. `py Tools/editor_restart.py --action close --reason "LXJ-658 re-cook Shipping (75 tables incl. LXJ-657 DT_Monster 67 cols)"`（记录 1 条，16:22 那条仍在 60 分钟窗口内，限流 3 次未触发）。
3. `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping`（后台作业 `pwsh-beacc5ab6d6a4f96`）：exit 0；产物 `Saved/Package/Shipping/Windows/LingXuJie/Binaries/Win64/LingXuJie-Win64-Shipping.exe` 165.1 MB；Bundled MSVC runtime VC145 CRT。
4. `py Tools/check_package_freshness.py`（烤后）：`PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 28.7 min)`；`INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)`。
5. `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`（MCP 8000 listening 17:06:34）→ `Tools\SetupLayout.ps1`（layout applied）。
6. `powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30`：launched pid=14124，window=36111938，W 3s + J 0.4s×2，`screenshot: True`，`alive_after_sequence=True`，`exit code: 0`，`DONE`；输出 `WARNING: no packaged log found`（Shipping 不落日志文件，VerifyPackage 的日志检查被跳过）。
7. 截图：`Saved/Screenshots/Pkg_Run.png`（1296×759，2,102,014 B）——启动器画面（服务器列表 UI，非黑屏）。
8. 取证补充：`Saved/Logs/package_cook.log` 为 FULL COOK，`Cooked packages 2167 Total 2167`，`BUILD SUCCESSFUL`，`ExitCode=0`，无 `Error: / Fatal error / LogCook: Error` 行。
9. `powershell -File Tools\Status.ps1`：editor pid 12720 运行中、MCP listening、level L_Character、camera 8950,-6200,3900 yaw 0 pitch -2（default view: yes）、windows none、git dirty 0。

## 验收结论

- PASS：`PACKAGE FRESH` + `INTEGRITY ok`；VerifyPackage 真启动打包客户端 exit 0、截图非黑、运行中未退出；cook 全量 2167 包成功无错误行。
- 偏差：`VerifyPackage.ps1` 日志检查 `WARNING: no packaged log found`（Shipping 默认不写日志文件），因此"日志无 hard error"这一条以 cook 日志 + VerifyPackage 退出码/存活代替，**未用打包客户端运行日志验证**（盲区）。
- 未改任何 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/` 文件。

## 覆盖范围与盲区

- 覆盖：重烤后的 Shipping 包新鲜（mtime）、全量 cook 2167 包成功、能启动并渲染出非黑画面、客户端进程正常退出。
- 盲区：① mtime 新鲜不等于字节级等同（`check_package_freshness.py` 自述）；② 截图停在服务器列表，W/J 输入未必体现在该前端画面；③ 不证明 75 张表在打包客户端被逐表读取；④ Shipping 无日志文件，日志错误行未验证。
