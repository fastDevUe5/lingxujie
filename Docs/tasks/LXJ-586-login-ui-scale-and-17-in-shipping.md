# 任务卡：LXJ-586（map_rebuild · 登录/服务器列表 UI 按参考 1:1 显示 + 17 图进 Shipping 并成为世界图）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`c808331`（owner 2026-12-27：「要，视口是否有点近，继续」→「我是说启动后那个服务器列表选择窗口」）。

## 唯一目标

两件都落在同一次 Shipping 重烤里：

1. **服务器列表窗口偏大/偏近**：参考 `Docs/reference/login_flow/01_server_list.png`（1441×921）里列表对话框是
   **249–251 × 387–389 px**（设计像素 1:1）；我们 Shipping 真启动截图是 **292 × 452 px**（= 1.17×），
   根因是 `Config/DefaultEngine.ini` 的 `UIScaleRule=ScaleToFit` + `DesignScreenSize=(1024,768)` 在 1440×900 给
   scale=min(1440/1024, 900/768)=1.171875。改成官方 `UUserInterfaceSettings` 的 `DesignScreenSize=(1440,900)` →
   1440×900 客户区 scale=1.0，登录列表窗口回到 251×388（16+ 徽标 94×119、上下边条同步回参考比例）。
   同一配置也作用于 CharMake（251×389）与 CharSelect（197×345）面板——参考 05/07 同样是 1:1，重烤后一并实拍对照。
2. **17 图进 Shipping 并真能走到**：`Config/DefaultGame.ini` `+MapsToCook` 加 `/Game/Maps/L_ReplicaMap17`；
   `ULXJFlowSubsystem::WorldMap()` 从 `/Game/Maps/LingXuJie`（P0 combat test）改为 `/Game/Maps/L_ReplicaMap17`
   （Shipping 的 `appGetStartupMap` 在 `UE_BUILD_SHIPPING` 清空命令行 `UnrealEngine.cpp:14042-14045`，
   命令行指定地图无效，唯一官方路径是改流的世界图；17 图无 WorldSettings GameMode override → 用项目默认
   `LXJGameMode`，1 个 `PlayerStart MX_PLAYERSTART (8950,-6200,3875)`）。

重烤 Shipping（`Success - 0 error(s), 0 warning(s)`、`BUILD SUCCESSFUL`、`PACKAGE FRESH`），**真启动启动器链路**
L_Login → L_CharMake → L_CharSelect → 连接 → **L_ReplicaMap17** 截图；编辑器最终停在 **L_ReplicaMap17 默认观察位**
`8950,-6200,3900 yaw 0 pitch -2`（顺带纠正上一轮停在 L_CharSelect 选角相机眼位导致编辑器视口偏近的问题）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §627、§606（LXJ-564 客户端链路 + `Saved/scratch/lxj564_drive.py` / `lxj564_client_click.py` / `lxj564_type.py` 与 1440×900 点击坐标）
- `Config/DefaultEngine.ini`（`GameDefaultMap=L_Login`、`UserInterfaceSettings`）、`Config/DefaultGame.ini`（`MapsToCook`）
- `Source/LingXuJie/LXJFlowSubsystem.h:77-80`、`Engine/Source/Runtime/Engine/Private/UnrealEngine.cpp:14033-14058`
- `Tools/audit_scene_isolation.py`、`Docs/SKILL-MAP-RECON.md`、`Docs/SCENE-ARCHITECTURE.md`、`Docs/LAUNCHER.md`、`Docs/CREATION-PLAN.md`
- `Docs/reference/login_flow/{01_server_list,05_char_select,07_charmake_male}.png`；测量脚本 `Saved/scratch/lxj585/measure_serverlist2.py`（参考 249–251×387–389 vs LXJ585 Shipping 292×452）
- `Saved/scratch/lxj585/probe_17_out.json`（L_ReplicaMap17 287 actors、game_mode=<none>、PlayerStart 8950,-6200,3875）

## 允许修改

- `Config/DefaultEngine.ini`（只改 `UserInterfaceSettings` 的 `DesignScreenSize`/说明）
- `Config/DefaultGame.ini`（只加 `+MapsToCook=(FilePath="/Game/Maps/L_ReplicaMap17")`）
- `Source/LingXuJie/LXJFlowSubsystem.h`（只改 `WorldMap()` 返回值）
- `Tools/audit_scene_isolation.py`（`WORLD` → `L_ReplicaMap17` 与说明同步）
- 文档：`Docs/tasks/LXJ-586-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/SCENE-ARCHITECTURE.md`、`Docs/LAUNCHER.md`、`Docs/CREATION-PLAN.md`、教训（如需）
- `Saved/Screenshots/LXJ586_*`、`Saved/scratch/lxj586/*`、`Saved/Package/Shipping/**`（重烤产物，不入库）

## 禁止

- 不改 17 图/前端三图/角色/材质/几何/贴图/资产内容；不改其它 Source；不改 `GameDefaultMap`（入口仍是 L_Login）；不改启动器/编辑器窗口尺寸。
- 不绕过 `editor_restart.py` 关/重启编辑器、不 `--force`、不手动关编辑器。
- 不把 17 未验证说成已验证；开工时 `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames` **不存在**（已核实），Shipping 链路验收会新建测试角色存档 → 验完删除本轮生成的存档恢复基线。

## 执行步骤

1. 认领（本卡 + `current.json` `in_progress` + commit）。
2. 改：`DefaultEngine.ini` `DesignScreenSize=(1440,900)`（注释写参考 249–251 vs 292×452 证据）；`DefaultGame.ini` `MapsToCook += L_ReplicaMap17`；`WorldMap()` → `/Game/Maps/L_ReplicaMap17`；`audit_scene_isolation.py` `WORLD → L_ReplicaMap17`。
3. 冷却到期后 `py Tools/editor_restart.py --action close --reason "LXJ-586 packaging: cook L_ReplicaMap17 into Shipping, switch flow world to it, and fix front-end UI scale to 1:1 at 1440x900"` → `Tools\Package.ps1 -Config Shipping`（exit 0；`package_cook.log` `Success - 0 error(s), 0 warning(s)` + `BUILD SUCCESSFUL`）→ `EditorGuard -Action restart` → `SetupLayout.ps1`。
4. 打包范围/新鲜度：`ReferencedSet.txt` 含 `l_replicamap17` 与 `17_objects`；`check_package_freshness.py` = FRESH。
5. 编辑器回归：`uepy.sh Tools/audit_scene_isolation.py`（RESULT 0，WORLD=L_ReplicaMap17）；select/login/charmake 三 check PASS；`uepy.sh Saved/scratch/lxj585/probe_17.py` 载回 L_ReplicaMap17 默认观察位（287 actors、cam 8950,-6200,3900 yaw 0 pitch -2）；CaptureViewport `Saved/Screenshots/LXJ586_editor_17_default_view.png`。
6. 真启动（启动器链路，Shipping，1440×900 -windowed）：`dependencies\python\python.exe Saved/scratch/lxj564_drive.py`（点「进入游戏」，`LXJ_CLIENT_EXTRA_ARGS=-log`）→ 新窗口截图（L_Login 服务器列表）→ 量对话框 = **约 251×388**（脚本 `lxj585/measure_serverlist2.py` 口径）→ SendInput 点击：连接 (665,611) → 登录 (681,472) → 二级密码 1/2/3/4 (781,412 / 723,383 / 781,383 / 664,383) → 确认 (764,511) → 名称 (1268,411) + type → 创建 (1226,762) → 连接 (1306,675) → **世界截图 `Saved/Screenshots/LXJ586_shipping_17_world.png`**（确认兰州广场/红牌坊/竹丛，不是 P0 combat test HUD）；截 CharMake/CharSelect 面板并量宽（参考 251 / 197 设计 px，1:1）；Shipping 日志 `FLOW: travel -> /Game/Maps/L_ReplicaMap17`、`Player ready at V(...)`；WM_CLOSE 关客户端；删除本轮生成的 `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames` 存档恢复基线；把 Launcher 也关掉。
7. 收尾：`bash Tools/log_scan.sh` 0、`py Tools/preflight.py` ready、`audit_data.py` matches、`bash Tools/audit_tooling.sh` clean、`retro.py check`；同步文档；任务卡结果 + NEXT-SESSION §628 + handoff（`--allow-dirty`，用户 `Assets.zip`/`Content.zip` 不动）。

## 验收命令与期望

```powershell
py Tools/preflight.py                                              # PREFLIGHT: ready
Select-String -Path Config/DefaultEngine.ini -Pattern 'DesignScreenSize'   # DesignScreenSize=(X=1440,Y=900)
Select-String -Path Config/DefaultGame.ini -Pattern 'L_ReplicaMap17'       # MapsToCook 行存在
Select-String -Path Source/LingXuJie/LXJFlowSubsystem.h -Pattern 'WorldMap' # /Game/Maps/L_ReplicaMap17
Select-String -Path Saved/Logs/package_cook.log -Pattern 'Success - 0 error|BUILD SUCCESSFUL' | Select-Object -Last 2
Select-String -Path Saved/Cooked/Windows/LingXuJie/Metadata/ReferencedSet.txt -Pattern 'l_replicamap17|17_objects' | Measure-Object   # >0
py Tools/check_package_freshness.py                                # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/audit_scene_isolation.py   # RESULT: 0 problem(s)
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Saved/scratch/lxj585/probe_17.py # world=L_ReplicaMap17 287 actors CAM 8950,-6200,3900 yaw 0.0 pitch -2.0
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved/scratch/lxj585/measure_serverlist2.py  # Shipping 新截图 server list ~251x388
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh             # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                                              # skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：参考 01/05/07 与 Shipping 截图的服务器列表/CharMake/CharSelect 面板像素尺寸测量（DPI 1:1）；`MapsToCook` + 新 cook `ReferencedSet` 的 17 图/17_Objects 打包证据；`WorldMap()` 源码；Shipping `0 error(s), 0 warning(s)` + `Package FRESH`；启动器真实鼠标/键盘链路走到 L_ReplicaMap17 的窗口截图 + Shipping `-log` 的 FLOW/Player ready；编辑器默认观察位截图与 `audit_scene_isolation`。
- 盲区：只在 1440×900 `-windowed` 测（其它分辨率/全屏按 ScaleToFit 比例缩放，未目测）；只验到进入 17 世界首屏，不跑战斗/移动/性能/逐像素；17 图仍是既有复刻质量；mtime 门禁不证 cooked 字节（靠真启动补）；Shipping 的 `-log` 日志在 `%LOCALAPPDATA%\LingXuJie\Saved\Logs`。

## 止损

同一问题两轮没有新证据就停并写卡点报告（做了什么／证据／怀疑原因 A/B/C）；改坏回滚 `c808331`；不靠删检查/改阈值/强关编辑器通过。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/lxj586/handoff_spec.json --allow-dirty`；未提交的交接不算完成。收尾 `log_scan` / `preflight` / `audit_tooling`。

## 结果（≤5 行）

- 提交：源码/配置工作提交 `11c6da3`（`DefaultEngine.ini` `DesignScreenSize=(1440,900)`、`DefaultGame.ini` `MapsToCook += L_ReplicaMap17`、`LXJFlowSubsystem.h` `WorldMap()`→`L_ReplicaMap17`、`audit_scene_isolation.py` WORLD）；卡结果/文档提交与指针见 handoff。
- 服务器列表窗口（owner「视口有点近」）：Shipping 实测 **249×386 px**（参考 01 249×388；修复前 292×452 = 1.17×），CharMake **249×388**、CharSelect **194×343**；对照图 `Saved/Screenshots/LXJ586_login_serverlist_before_after.png`。
- 17 图进 Shipping：重烤 `FULL COOK` **2147** 包、`Success - 0 error(s), 0 warning(s)`、`BUILD SUCCESSFUL`、paks **14:19:22**、`PACKAGE FRESH by 3.1 min`；`ReferencedSet` 含 `/game/maps/l_replicamap17` 与 42 条 `/game/replica/map/17_objects`。
- 真启动（启动器→Shipping pid 14872，1440×900）：服务器列表→连接→登录→二级密码 1234→建角 `tester`→选角→连接 → **L_ReplicaMap17** 世界截图 `Saved/Screenshots/LXJ586_shipping_17_world.png`（兰州广场/红牌坊/竹丛/角色/HUD，不是 P0 `LingXuJie`）；无测试存档生成、客户端与启动器已关。
- 验收/盲区：`audit_scene_isolation RESULT: 0`（WORLD=L_ReplicaMap17、287 actors），三 scene check PASS，`PREFLIGHT: ready`、`log_scan RESULT: 0`、`audit_data matches FIXED_PAYLOAD_17`、`audit_tooling clean`、lessons=149 (L149)；最终编辑器 L_ReplicaMap17 默认观察位 `8950,-6200,3900 yaw 0 pitch -2`；只验 1440×900 windowed 到 17 首屏；CharMake/CharSelect 面板锚定位置仍是既有差异（参考右上 vs 代码右下），本轮只改缩放。完整证据 `Docs/NEXT-SESSION.md` §628。
