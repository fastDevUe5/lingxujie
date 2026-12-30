# LXJ-740 启动器 Shipping 重烤与真实启动器验证（2026-12-30）

## 触发

- owner 问「为什么没更新 `Launcher` 目录下的启动文件了？」（m01000）。查明 `Launcher\LXJLauncher.exe` 本身源码/可执行文件未变，它点击「进入游戏」拉起的是 `Saved\Package\Shipping\Windows\LingXuJie.exe`；该包 paks 停留在 2026-12-29 20:51，而 `Source\LingXuJie\LXJLoginWidget.cpp` 在 2026-12-30 22:45 已改 → `py Tools/check_package_freshness.py` 报 `PACKAGE STALE`。LXJ-739 当时只在编辑器 PIE 验证，没有重烤 Shipping，所以启动器里看到的是旧登录界面。
- owner 追问「为什么一定要关编辑器？官方推荐方式应该不是这样的吧」（m01032）——查明官方 UAT **不要求**关闭编辑器，关闭需求来自旧 `Tools/Package.ps1` 自己先编 Editor 目标（运行中的 UnrealEditor 持有 `UnrealEditor-LingXuJie.dll`，且 Live Coding 互斥体会让 UBT 拒绝编译，见 `Engine/Source/Programs/UnrealBuildTool/System/HotReload.cs:270-277`）。

## 修复

1. **官方 UAT 路径**：`RunUAT.bat BuildCookRun -project=... -noP4 -platform=Win64 -clientconfig=Shipping -build -nocompileeditor -cook -stage -pak -archive -nodebuginfo -archivedirectory=... -utf8output`（编辑器 PID 5652 保持运行）→ `BUILD SUCCESSFUL`，46.57s；新包 paks 2026-12-30 22:57:44–49，Shipping exe 173,299,712 B。日志 `Saved/Logs/package_lxj739_buildcookrun.log`、测试 `Saved/Logs/uat_build_test.log`。
2. **Shipping 编译修复**：`Source/LXJNewClient/NXJGameMode.h` 在 `class UStaticMesh;` 后补 `class AStaticMeshActor;`（原 `NXJGameMode.h:26` 使用 `AStaticMeshActor*` 成员但无 include/前置声明，编辑器构建靠 PCH 掩盖，Shipping 首次报 C2143/C4430/C2238/C2039/C3861）。用 `Build.bat LingXuJie Win64 Shipping -Project=... -WaitMutex -NoHotReloadFromIDE` 编译成功（日志 `Saved/Logs/package_build_game_open_editor.log`）。
3. **`Tools/Package.ps1`**（ASCII）：新增 `-NoEditorBuild`；检测到运行中的 `UnrealEditor` 或 `-NoEditorBuild` 时跳过 Editor 目标（打印 `Skipping LingXuJieEditor build: ...`）；UAT 加 `-build -nocompileeditor`；旧包改名为 `<Archive>.prev`（不直接删）；Shipping CRT 从 VS 14.52.37025 x64 拷入包内 `LingXuJie/Binaries/Win64`。
4. **备份**：旧包 `Saved/Package/Shipping` → `Saved/Package/Shipping.old_lxj739`（22:56:55）。

## 验证

- `py Tools/check_package_freshness.py`（2026-12-30 22:59 后）：
  - `package   : 2026-12-30 22:57:49  Saved/Package/Shipping/Windows/LingXuJie/Content/Paks/global.utoc`
  - `newest in : 2026-12-30 22:56:09  Source/LXJNewClient/NXJGameMode.h`
  - `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 1.7 min)`（含 `inputs scanned: 24006 files`）
  - `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)`
  - exit `0`；工具自带 NOTE：`mtime check only; does not prove the cooked bytes equal the sources.`
- 真实启动器：`python Saved/scratch/lxj564_drive.py --no-extra-log --shot LXJ740_launcher_click_server_list.png` 输出 `2026-12-30 22:58:41 launch ok pid=7180 exe=C:\Users\tk\Desktop\lingxujie\Saved\Package\Shipping\Windows\LingXuJie.exe args="... -windowed -ResX=1440 -ResY=900 -ForceRes -NoSplash"`，UnrealWindow pid 7896。截图 `Saved/Screenshots/LXJ740_launcher_click_server_list.png`（服务器列表 4 行，右下半被 DSH 窗口遮挡）。
- 客户区截图（`Saved/AgentScratch/lxj740_drive_login.py`，系统鼠标 SetCursorPos + mouse_event，点击后恢复 NOTOPMOST）：
  - `Saved/Screenshots/LXJ740_packaged_server_list.png`（1440×900）：标题「服务器列表」、4 行服务器（剑啸苍穹（新服）选中行黄色、群雄逐鹿、金戈铁马、卧虎藏龙）、连接/退出按钮。
  - `Saved/Screenshots/LXJ740_packaged_connect_dialog.png`：点击「连接」（客户区 669,567）后出现新登录对话框——标题「连接」、顶钮「游戏官网 / 账号注册」、标签「账号 / 密码」、保存账号勾选框 + 文字、底部「登录 / 取消」，即 LXJ-739 按已装客户端 N3 几何落地后的界面。

## 证据覆盖范围与盲区

- 覆盖：真实启动器拉起新 Shipping 包（launch ok 日志）、新包登录界面两屏截图、mtime 新鲜度与完整性门禁、Shipping 目标编译通过。
- 盲区：① 仅 mtime 扫描不能证明 cook 字节与源码等价；② Shipping 包内未截 NumberPad 二级密码面板（仅编辑器 PIE 的 LXJ-739 `LOGIN_PANEL: PASS`）；③ `Package.ps1` 的 `-NoEditorBuild` 在编辑器未运行时的分支未实测。
- 门禁异常（不是本卡改动引起）：`py Tools/audit_data.py` exit 1，`PROBLEM : 1 input file hashes differ from the ledger`，末行仍是 `skill doc : matches FIXED_PAYLOAD_17`。探针 `Saved/AgentScratch/lxj740_data_probe.py` 定位唯一 mismatch = `Docs/replica-manifest.json` → 研究区 `C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json`：ledger 记 bytes 83294 / sha `96bfea43…`，实际 bytes 81603 / sha `883c4cfb…`；该文件 mtime 2026-12-29 22:02:57、研究区提交 `17779c2`（2026-12-29 22:08:39「research: recover 15042016 AES key…」）。本工程未改研究区、未动 ledger；原因未查明，待 owner/研究区同步 ledger 或确认。其余门禁 `preflight` ready、`audit_tooling` clean、`harvest_skill --check` up to date、`log_scan` RESULT: 0 均通过。
- 约束遵守：编辑器 PID 5652 全程未关；未启动原客户端、未联网、未做 B01–B10；未改窗口尺寸/位置（截屏时临时 TOPMOST，之后恢复）。
