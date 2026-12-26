# 任务卡：LXJ-572（character · 重打 Shipping：启动器拉起的旧包 17:57 烤的，没有 LXJ-568/569/571/570 的 103 修复）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`d8a8fa9`（owner 2026-12-26 23:42：「怎么我启动后，灯笼还是乱的」+ 启动器拉起后截图）。

## 唯一目标

owner 从启动器「进入游戏」拉起的是 `Saved/Package/Shipping`（pak mtime 17:57），它比 LXJ-568（18:39）/LXJ-569（19:33）/LXJ-571（20:09）/LXJ-570（20:16）都早 →
打包客户端仍是旧 103 画面（灯笼成簇、门帖/匾额倒字、酒旗绿）。用当前 Content 重打 Shipping（官方 `Tools/Package.ps1 -Config Shipping`）并**实际启动打包客户端截图**证明：L_Login 首屏灯笼在左右柱+顶角、匾「天安樓」/门「酒店」正向、酒旗白色；之后把编辑器恢复 L_CharSelect 默认位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §612/§613
- `Tools/Package.ps1`、`Tools/VerifyPackage.ps1`、`Docs/LAUNCHER.md`、`Launcher/README.md`
- 证据：`Saved/Logs/launcher.log`（23:41:09/21/46 三次 launch ok → Shipping）、`Saved/Package/Shipping/Windows/LingXuJie/Content/Paks/*.ucas` mtime 17:57、`Saved/scratch/lxj572_user_launched.png`（用户截图：顶中/右下灯笼簇、酒旗绿）

## 允许修改

- `Docs/tasks/LXJ-572-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、lessons、`Saved/Screenshots/LXJ572_*`、`Saved/scratch/lxj572_*`
- 如需要：`Tools/check_package_freshness.py`（新增一条打包新鲜度门禁，防再犯）
- `Saved/Package/Shipping/**`（`Package.ps1` 重打产物，不入库）

## 禁止

- 不改 103 的艺术/UV/灯笼逻辑（LXJ-568..571 已定，重烤即可）；
- 不绕过 `editor_restart.py` 关/重启编辑器；不在 GUI 批量导入；
- 不改启动器代码/尺寸位置；不动用户文件；不把重打包说成已验除非真启动截图。

## 执行步骤

1. 认领（本卡 + current.json in_progress + commit）。
2. `py Tools/editor_restart.py --action close --reason "LXJ-572 packaging: re-cook Shipping after 103 visual fixes (door UV, lantern NODE_TM); launcher package is 17:57 stale"` → 确认编辑器已关（`EditorGuard check`）。
3. `powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping`（长任务，读 `Saved/Logs/package_cook.log` 判成功；archive 先删再建）。
4. `py Tools/editor_restart.py --reason "LXJ-572 packaging done: reopen editor after Shipping cook"` → 等 MCP → `Tools/SetupLayout.ps1` → 载 L_CharSelect + 复位相机 (2624,-1853,156) pitch -6.4 yaw 0.3；`select_scene_check` PASS。
5. 实际启动 Shipping 客户端（`Saved/Package/Shipping/Windows/LingXuJie/Binaries/Win64/LingXuJie-Win64-Shipping.exe -windowed -ResX=1440 -ResY=900 -ForceRes -NoSplash` 或经启动器），等 L_Login 首屏 → 截窗口图 `Saved/Screenshots/LXJ572_shipping_login_fixed.png` → 放大读「天安樓」「酒店」、灯笼左右柱+顶角、酒旗白 → 关客户端（PostMessage WM_CLOSE）；`log_scan` 0、`preflight` ready。
6. 教训（打包新鲜度/资产改动必须重烤）+ 文档 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                            # PREFLIGHT: ready
Get-Item Saved/Package/Shipping/Windows/LingXuJie/Content/Paks/LingXuJie-Windows.ucas | Select-Object LastWriteTime   # 今天 23:xx（晚于 20:16）
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py   # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：pak mtime、cook 日志 Success、实际 Shipping 窗口截图逐字读字/灯位、编辑器复位。
- 盲区：只验 L_Login 首屏；不重跑整条登录链（未改 C++）；不逐像素；未验其它图。上一次同因：改动只在编辑器 Content，未重烤 → 启动器读旧 pak。

## 止损

若 Package.ps1 失败：先读 `Saved/Logs/package_*.log`，修根因（不删检查）。同一失败两次无新证据就停。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj572/handoff_spec.json`；收尾 `log_scan` / `preflight` / `audit_tooling`。

## 结果（≤5 行）

- 提交：`<见 git log>`；验收：`PACKAGE FRESH`、三 check PASS、`log_scan RESULT: 0`、`PREFLIGHT: ready`。
- 根因：启动器拉起的是 17:57 旧 Shipping pak（早于 103 全部视觉修复）；用当前 Content 重烤 23:51:31（0 err 0 warn）；真启动 Shipping 截图 `LXJ572_shipping_login_fixed.png`：灯笼左右柱+顶角、酒旗白、匾「天安樓」/门「酒店」正向。
- 防再犯：新增 `Tools/check_package_freshness.py` 门禁 + `AGENTS.md` 0d（启动器验收前必须 FRESH，最后真启动截图）。
- 盲区：只验 L_Login 首屏；未重走登录链；mtime 门禁不证字节（这次用真启动图补）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 614 节 / `Saved/Screenshots/LXJ572_*`。
