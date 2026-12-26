# 任务卡：LXJ-564（launcher → client · 启动器「进入游戏」真正拉起打包客户端并落在 L_Login 服务器列表）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`launcher_chain`（owner 2026-12-26 直接指令）；基线提交：`e2626e6`（LXJ-563 交接指针，NEXT-SESSION §605）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。背景：`Docs/LAUNCHER.md` 目前写明「进入游戏 → toast，不启动游戏客户端」。

## 唯一目标

owner 2026-12-26：「我现在在登陆窗口点进入游戏还不能进入客户端，请把链路环节打通。然后继续」。
把 **启动器「进入游戏」→ 真正启动打包客户端 → 客户端首屏 = L_Login 服务器列表（不是直接进兰州世界）→
现有登录/二级密码/建角/选角/连接链路能走到 `LingXuJie` 世界** 这条链接通，并重打一份包含当前前端内容的 Shipping 包。

1. **`Launcher/LXJLauncher.cpp`**：点击 `进入游戏`（与 Enter 同一入口）→ `CreateProcessW` 启动打包客户端
   （优先 `..\Saved\Package\Shipping\Windows\LingXuJie.exe`，其次 Development；可用 `LXJ_CLIENT_EXE` 环境变量覆盖供测试）。
   - 参数用界面当前值：`gWindowed` → `-windowed`，否则 `-fullscreen`；分辨率选项 → `-ResX=w -ResY=h -ForceRes`；加 `-NoSplash`。
     （引擎源码：`GameEngine.cpp:291/296` 读 windowed/fullscreen，`:326-327` 读 ResX/ResY，`:414` 读 ForceRes。）
   - 成功 → toast「正在启动游戏客户端…」；找不到 exe / CreateProcess 失败 → toast + `MessageBoxW` 说明（不崩、不阻塞消息循环）。
     若同名客户端进程已在跑 → 不重复拉起（toast「客户端已在运行」）。
   - 追加一条纯文本 `..\Saved\Logs\launcher.log`：`launch ok pid=<pid> exe=<path> args=<...>`（失败 `launch failed ... reason=...`），供机器验证；
     **不改** 透明色键/控件坐标/三态/`关闭`/`最小化`/下拉；把三处「本地复刻预览，不启动/不改游戏设置」的 toast 文案改成现语义。
2. **`Config/DefaultEngine.ini`**：`GameDefaultMap=/Game/Maps/L_Login.L_Login`（EditorStartupMap 仍 L_Character）。
   依据：Shipping 的 `appGetStartupMap` 会清掉命令行（`UnrealEngine.cpp:14041-14045`），所以入口图必须走
   `GameDefaultMap`；`L_Login` 自己 WorldSettings 的 GameMode=LXJLoginGameMode 不变。
   **`Config/DefaultGame.ini`** `[/Script/UnrealEd.ProjectPackagingSettings]`：`+MapsToCook` 加 `L_Login`、`L_CharMake`、
   `L_CharSelect`、`LingXuJie`；`+DirectoriesToAlwaysCook` 加前端用 `LoadObject`/字符串路径取、cooker 看不见的目录：
   `/Game/UI`、`/Game/Input`、`/Game/Replica/Audio/Loose/interface`、`/Game/Replica/AudioEvent`、
   `/Game/Moxiang/Skeletal/CreationParts`、`.../CreationPartsW`、`.../CharMakeWeapons`、`.../Characters`、`/Game/Characters/Replica`。
3. **`Tools/audit_scene_isolation.py`**：把「GameDefaultMap 必须含 LingXuJie」的旧断言改成新入口 `L_Login`（并注明 LXJ-564 是 owner 指令的入口变更）；
   `Docs/SCENE-ARCHITECTURE.md`、`Docs/UE5-PROJECT-CONFIG.md` 同步。**不改 `Source/LingXuJie/`**（本轮没有 UCLASS 布局变）。
4. **重打 Shipping**（`Tools/Package.ps1 -Config Shipping`；合法 `editor_restart.py --action close --reason "...packaging..."`），
   然后 `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` → 恢复 `L_CharSelect` 62 actors camera 2624,-1853,156。
5. **实测**：启动 `Launcher\LXJLauncher.exe` → `PostMessage` 点 (980,530)（Enter 同入口，可再测）→ `launcher.log` 出现 `launch ok pid=…` →
   等打包客户端窗口 → 截图 `Saved/Screenshots/LXJ564_launcher_click_server_list.png`（应看到 103 天安楼 + 服务器列表 4 行，不是兰州世界）→
   log（带 `-log` 或 VerifyPackage）出现 `LOGIN: HUD up`。再走 **连接 → 登录 → 二级密码确认 → L_CharMake**（客户端/PIE 已有路径）与
   **建角提交 → L_CharSelect → 连接 → LingXuJie 世界**（若打包版缺资产/图，按卡修到走通并如实记）；
   关客户端后 `log_scan` 0、preflight ready、audit_tooling clean、audit_data matches、harvest_skill --check。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §605、`Docs/LAUNCHER.md`、`Launcher/README.md`、`Launcher/LXJLauncher.cpp`。
- `Config/DefaultEngine.ini`、`Config/DefaultGame.ini`、`Tools/Package.ps1`、`Tools/VerifyPackage.ps1`、`Tools/audit_scene_isolation.py`。
- `Source/LingXuJie/LXJFlowSubsystem.*`（BeginLogin/StartCharMake/CommitCharacter/EnterWorld）、`LXJSelectWidget.cpp:309-319`、
  `LXJGameMode.cpp`、`LXJLoginWidget.cpp`。
- 引擎：`Engine/Source/Runtime/Engine/Private/UnrealEngine.cpp:14033-14058`（appGetStartupMap / shipping 禁命令行图覆盖）、
  `GameEngine.cpp:291/296/326-327/414`（-windowed/-fullscreen/-ResX/-ResY/-ForceRes）。

## 允许修改

- `Launcher/LXJLauncher.cpp`、`Launcher/README.md`；`Launcher/LXJLauncher.exe` 由 `Launcher\build.ps1` 重建（二进制不入库）。
- `Config/DefaultEngine.ini`、`Config/DefaultGame.ini`。
- `Tools/audit_scene_isolation.py`、可选新增 `Tools/launcher_chain_check.py`（只读测试，可选）。
- `Docs/LAUNCHER.md`、`Docs/SCENE-ARCHITECTURE.md`、`Docs/UE5-PROJECT-CONFIG.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/LEARNING-INDEX.md`（可选一行）、`Docs/REPLICA-ASSETS.md`（cook 注记，可选）。
- `Saved/scratch/lxj564_*`、`Saved/Screenshots/LXJ564_*.png`、`Saved/Logs/launcher.log`；
  `Saved/Package/Shipping/**`（重打产物，不入库）、`Saved/Logs/package_*.log`。
- 合法 `editor_restart.py --action close`（理由：packaging）+ `Tools/build_all.sh`/`Package.ps1` 编译 + `EditorGuard restart` + `SetupLayout`。

## 禁止

- 不改 `Source/LingXuJie/**`（无 UCLASS 布局变；不再新增 C++ 类/成员）；不改地图/资产内容（只改 cook/入口配置）。
- 不改透明色键、控件坐标、三态、关闭/最小化、下拉行为；不加蓝底；不联网、不接官方服务器、不下载更新。
- 不把「进入游戏」变成只在编辑器 PIE 内有效；不 `taskkill`/`Stop-Process` 编辑器（只有 `editor_restart.py`）；
  不 `RunGame.ps1`；不写研究区；不提交 `Saved/`。
- 不把 `GameDefaultMap` 留在 LingXuJie 又宣称客户端会从 L_Login 起；不改 `EditorStartupMap`。
- 不跳过读回/截图 → 不把推测写成验证；止损同下。

## 执行步骤

1. 写本卡 → `current.json` `in_progress` + `next_task` → commit。
2. 改 `Launcher/LXJLauncher.cpp`（StartGameClient + CreateProcessW + 参数 + 单实例 + launcher.log + toast 文案）；
   `powershell -File Launcher\build.ps1` → BUILD_OK；先单独测启动（在打包前可测到 exe 路径/参数日志，客户端还是旧包）。
3. 改 config（GameDefaultMap=L_Login；MapsToCook 4 图；DirectoriesToAlwaysCook 目录）；更新 `audit_scene_isolation.py` 期望 + 文档。
   `py Tools/preflight.py` 仍 ready。
4. 等 `editor_restart.py --status` 的 60 分钟窗口够用（13:52 那条过期后只余 14:08 一次）→ `--action close --reason
   "LXJ-564 packaging: rebuild Shipping client with L_Login default map + front-end cook list"` → `powershell -ExecutionPolicy Bypass
   -File Tools\Package.ps1 -Config Shipping`（记录 Result/耗时/cook 关键行）→ `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` →
   `lxj540_restore_view.py` → `select_scene_check.py` PASS。
5. 驱动：写 `Saved/scratch/lxj564_drive.py`（Popen launcher → EnumWindows 找 `LXJLauncherWindow` → PrintWindow 截图 →
   PostMessage(980,530) 点击 → 等 `launcher.log` launch ok → 等 Unreal 窗口 → CopyFromScreen 截图）→ `read_image` 确认服务器列表。
   若打包版缺资源（比如 UI 贴图缺失/黑面）→ 读日志 `[LingXuJie]` 与 cook 日志 → 把对应目录加 always-cook → 重打（同卡）。
6. 链路继续：在客户端自然走 连接→登录→二级密码→确认→L_CharMake→建角提交→L_CharSelect→连接→世界（用截图/日志证据，不猜）；
   如果客户端交互驱动成本高，至少以打包客户端 `-log`/PIE 的日志证明各链接（`FLOW: travel -> …`）并如实标覆盖/盲区。
7. 收尾：停掉测试客户端（正常关窗，不杀 editor）→ `log_scan` 0 → preflight/audit_tooling/audit_data/harvest_skill --check →
   文档（LAUNCHER/SCENE-ARCHITECTURE/UE5-PROJECT-CONFIG、REPLICA-ASSETS 注记、NEXT-SESSION 新节、卡 done）→ commit → `handoff.py`。

## 验收命令与期望

```powershell
powershell -ExecutionPolicy Bypass -File Launcher\build.ps1
# 期望：BUILD_OK: ...\Launcher\LXJLauncher.exe (... bytes)
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 | level=L_CharSelect ... actors=62
# 驱动脚本（Saved/scratch/lxj564_drive.py）：
#   launcher window found → PostMessage click (980,530) → Saved/Logs/launcher.log 末行 `launch ok pid=<new> exe=... args=...`
#   → 新客户端窗口 → Saved/Screenshots/LXJ564_launcher_click_server_list.png（服务器列表首屏）
#   → 客户端日志含 `[LingXuJie] LOGIN: HUD up ...`（如果有日志；否则截图 + 进程/窗口名）
# 客户端链路：日志出现 `FLOW: travel -> /Game/Maps/L_CharMake` → `FLOW: travel -> /Game/Maps/L_CharSelect`
#   → `FLOW: enter world with ...` → `FLOW: travel -> /Game/Maps/LingXuJie`（若已驱动到这一步）
Get-Content Saved\Logs\launcher.log -Tail 3
# 期望：launch ok pid=... exe=...\Saved\Package\Shipping\Windows\LingXuJie.exe args="... -windowed -ResX=1440 -ResY=900 -ForceRes -NoSplash"
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：启动器按钮/Enter 真启动 exe（路径、参数、pid 日志）；默认入口 L_Login；四张图 + 前端 LoadObject 目录进 cook；
  Shipping 包可启动；截图确认服务器列表首屏；如走到：连接→登录→二级密码→建角→选角→连接→世界 的日志链；restart ledger/SetupLayout/恢复视口。
- 盲区：不连官方服务器/不下载/不做版本校验；真实账号验证、重名、多角色持久化仍不做；分辨率/窗口标志只验证传参（不验证每个 DPI 下的观感）；
  `-ForceRes` 在 Shipping 的实际窗口尺寸未逐一测；中文输入/IME 不涉及；页面内容仍为本地复刻数据。
  不把编辑器 PIE 的验证当作打包客户端验证；打包版若止步于某步，逐条如实记「未验证」。

## 止损

同一问题两轮没有新证据就停下写卡点报告（做了什么／证据／怀疑原因 A/B/C）。打包失败先读 `Saved/Logs/package_*.log`；
不做超时重试；不删检查/放宽断言来掩盖；不直接 taskkill 编辑器。生产级 `editor_restart.py` 限速被拒就等窗口或报告，不绕路。

## 交接

- 完成后：写 `Saved/scratch/lxj564_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj564.json`（带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、
  `py Tools/harvest_skill.py --check`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 完成：`Launcher/LXJLauncher.cpp` 的「进入游戏」/Enter 现在 `CreateProcessW` 启动 `Saved\Package\Shipping\Windows\LingXuJie.exe`，传 `-windowed|-fullscreen -ResX -ResY -ForceRes -NoSplash`，写 `Saved\Logs\launcher.log`，已有客户端不重复拉起；`GameDefaultMap=L_Login`，`MapsToCook` 4 图 + `DirectoriesToAlwaysCook` 前端 LoadObject 目录；`audit_scene_isolation` 断言同步。
- 修断点：首轮打包后登录/选角默认 `APlayerController` 无鼠标光标（GetCursorInfo flags=0，点「连接」无反应）；`LXJFrontEndModes.cpp` 的 `EnsureFrontEndUiInput(PC)`（FInputModeGameAndUI + SetShowMouseCursor(true)，同 CharMakeController）经 Live Coding 14:58:59 成功 → 重打 Shipping（15:01:16）。cook 0 error / 6 warning（3 个旧材质 SM6，见盲区）。
- 实测（打包 Shipping 1440×900）：launcher 15:02:15 `launch ok pid=6292` → 客户端 pid 6664 → 服务器列表截图 → 连接 → 登录 → 二级密码 1/2/3/4 → `****` → 确认 → L_CharMake → 名字 `tester` → 创建 → L_CharSelect（槽 tester）→ 连接 → LingXuJie 世界；截图 `Saved/Screenshots/LXJ564_*.png`。恢复 L_CharSelect 62 actors camera 2624,-1853,156；log_scan 0；preflight ready。
- 盲区：仍本地复刻，不联网；未逐一测其它分辨率/全屏；旧材质 3 个 cook warning→Default Material 未修；选角进世界后的玩家外观仍 blocked；Shipping 无 UE 日志，验证靠截图+launcher.log+光标探测。
- 完整证据：NEXT-SESSION §606 / Docs/LAUNCHER.md「LXJ-564」节。
