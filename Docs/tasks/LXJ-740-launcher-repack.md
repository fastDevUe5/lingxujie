# 任务卡：LXJ-740（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`10a62c71`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行** + 指向 NEXT-SESSION 节号与报告文件；完整证据写报告 `Docs/reports/LXJ-740-launcher-repack.md`。

## 唯一目标

owner 发现 Launcher 启动的 Shipping 客户端没有 LXJ-739 的登录 UI 改动（`check_package_freshness.py` 报 `PACKAGE STALE`）：在**不关闭编辑器**的前提下用官方 UAT 路径重烤 Shipping，修正 Shipping 第一次编译暴露的 `NXJGameMode.h` 缺 `AStaticMeshActor` 前置声明，改 `Tools/Package.ps1` 使其不再强制编 Editor 目标，并用真实启动器点击「进入游戏」截图验证新包显示 LXJ-739 登录界面。

## 允许修改

- `Source/LXJNewClient/NXJGameMode.h`、`Tools/Package.ps1`、`Docs/DECISIONS.md`、`Docs/UE5-Gotchas.md`、`Docs/reports/LXJ-740-launcher-repack.md`、`Docs/tasks/LXJ-740-launcher-repack.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 临时驱动脚本和 handoff spec 放 `Saved/AgentScratch/`；输出放 `Saved/Package/Shipping`（不入库）、`Saved/Screenshots/`、`Saved/Logs/`。

## 禁止

- 不关闭/重启编辑器；不启动原客户端、不联网、不做 B01–B10；不改窗口尺寸/位置（只为截屏临时置顶后恢复 `NOTOPMOST`）；不删除旧包（改名 `Shipping.old_lxj739` / `*.prev` 保留）；不篡改 `check_package_freshness.py` 的判据来「通过」。

## 执行步骤

1. 备份 `Saved/Package/Shipping` → `Saved/Package/Shipping.old_lxj739`；确认编辑器 PID 5652 仍运行。
2. 实测官方 UAT：`-build -nocompileeditor` 跳过 Editor 目标（编辑器占有 DLL 时仍可编译游戏目标）；Shipping 首次编译报 `NXJGameMode.h` `AStaticMeshActor` 未声明 → 加前置声明 → `Build.bat LingXuJie Win64 Shipping -NoHotReloadFromIDE` 成功。
3. `Tools/Package.ps1`：运行中的 UnrealEditor 或 `-NoEditorBuild` 跳过 Editor 目标；UAT 加 `-build -nocompileeditor`；旧包改名 `.prev`；补 Shipping CRT 到包内。
4. `BuildCookRun -build -nocompileeditor -cook -stage -pak -archive`（编辑器开着）→ Shipping 新包；`check_package_freshness.py` 期望 `PACKAGE FRESH` + `INTEGRITY ... ok`。
5. 复用 `Saved/scratch/lxj564_drive.py` 真实启动器点击 → `LXJ740_launcher_click_server_list.png`；`Saved/AgentScratch/lxj740_drive_login.py` 客户区截图 → `LXJ740_packaged_server_list.png`、点击「连接」→ `LXJ740_packaged_connect_dialog.png`。

## 验收命令与期望

```bash
cd /c/Users/tk/Desktop/lingxujie
py Tools/check_package_freshness.py
# 期望：PACKAGE FRESH ... ; INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok) ; exit 0
py Tools/preflight.py
# 期望：PREFLIGHT: ready（handoff 后为 done 指针仍须无 PROBLEM）
py Tools/audit_data.py
# 期望：最后一行 skill doc : matches FIXED_PAYLOAD_17
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
bash Tools/log_scan.sh
# 期望：RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：新 Shipping 包经真实启动器（`Launcher\LXJLauncher.exe` 点击「进入游戏」）启动成功的日志行 `launch ok pid=... exe=Saved\Package\Shipping\Windows\LingXuJie.exe`；1440×900 客户区截图 `LXJ740_packaged_server_list.png`（4 行服务器列表、选中行 1 黄色）与 `LXJ740_packaged_connect_dialog.png`（连接对话框：标题「连接」、游戏官网/账号注册顶钮、账号 y32/密码 y60 标签、编辑框 y31/59、保存账号勾选框与文字 y86/84、登录/取消钮）；`check_package_freshness.py` `PACKAGE FRESH`。
- 盲区：① 新鲜度判据是 mtime 扫描（24006 文件），不是逐字节证明 cook 产物等价源码；② Shipping 包内未在本次截取 NumberPad 二级密码面板，只验了编辑器 PIE 的 LXJ-739 `LOGIN_PANEL: PASS`；③ 启动器驱动脚本沿用旧 `Saved/scratch/` 临时脚本（未入库）；④ `Package.ps1` 的 `-NoEditorBuild` 分支只在编辑器运行时实际走了「跳过」路径，编辑器未开时行为未实测；⑤ `audit_data.py` exit 1 是既有研究区漂移（研究区 `Docs/replica-manifest.json` 只读实际 sha `883c4cfb…` vs ledger `96bfea43…`），非本卡造成，详见报告。

## 止损

- Shipping 编译错误按日志最小修复（只补缺失前置声明，不改逻辑）；同一失败重试不超过两次；不关编辑器、不重启编辑器；UAT 失败先读 `Saved/Logs/package_lxj739_buildcookrun.log` 再判断。

## 交接

- 报告 `Docs/reports/LXJ-740-launcher-repack.md`；`Docs/DECISIONS.md` D36；`Docs/UE5-Gotchas.md` #171；`Saved/AgentScratch/lxj740_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj740_handoff.json`（写 NEXT-SESSION 第 784 节，`status=done` + `next_candidates`）。

## 结果（≤5 行）

- 官方路径确认：不需要关编辑器；UAT `-build -nocompileeditor` 跳过 Editor 目标、编辑器 PID 5652 全程未关；工作提交与报告见 NEXT-SESSION 第 784 节 / `Docs/reports/LXJ-740-launcher-repack.md`。
- Shipping 首次编译暴露 `NXJGameMode.h` 缺 `AStaticMeshActor` 前置声明（编辑器构建靠 PCH 掩盖），已补并编译成功。
- `Tools/Package.ps1` 改为编辑器运行时可跳过 Editor 目标、UAT 加 `-build -nocompileeditor`、旧包改名 `.prev`。
- 新包 22:57:49 生成，`check_package_freshness.py` → `PACKAGE FRESH` + `INTEGRITY ... ok`；真实启动器 `launch ok pid=7180`，客户区截图 `LXJ740_packaged_server_list.png` / `LXJ740_packaged_connect_dialog.png` 显示 LXJ-739 登录界面。
- 盲区：仅 mtime 判据；Shipping 包未截 NumberPad；`-NoEditorBuild` 在编辑器未开时未实测。
