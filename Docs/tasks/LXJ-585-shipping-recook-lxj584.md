# 任务卡：LXJ-585（map_rebuild · 重烤 Shipping 收口 LXJ-584：PACKAGE FRESH + 真启动 + 17 内容是否进包）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`cb095be`（LXJ-584 后 `current.json` 最高优先候选：14:04 冷却到期收口 Shipping）。

## 唯一目标

LXJ-584 修了 17 图 `baboo_01..04` 的 MOD UV（Content 13:38 更新）后，`check_package_freshness` 为
**PACKAGE STALE**（Shipping paks 13:22:57）。用官方 `Tools/Package.ps1 -Config Shipping` 按当前
Content 重烤 Shipping（`package_cook.log` = `Success - 0 error(s), 0 warning(s)` / `BUILD SUCCESSFUL`），
`PACKAGE FRESH`；**真启动打包客户端并截窗口图**确认 L_Login 首屏无回归；查清并记录
`L_ReplicaMap17` 是否被 cook 进 Shipping（`Config/DefaultGame.ini` 的 `MapsToCook` 只列 4 张图），
不擅自改打包配置。结束后编辑器回 `L_CharSelect`（62 actors，cam 2624,−1853,156 yaw 0.3 pitch −6.4），Shipping 已关。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §626
- `Tools/Package.ps1`、`Tools/VerifyPackage.ps1`、`Tools/check_package_freshness.py`、`Tools/editor_restart.py`
- `Config/DefaultGame.ini` 的 `MapsToCook` / `DirectoriesToAlwaysCook`
- `Saved/scratch/lxj580/launch_ship.py`（上一轮真启动 helper 模板）

## 允许修改

- `Docs/tasks/LXJ-585-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、教训（如需）
- `Saved/Screenshots/LXJ585_*`、`Saved/scratch/lxj585/*`
- `Saved/Package/Shipping/**`（重烤产物，不入库）
- 编辑器里只做：加载 `L_CharSelect`、复位相机（不改资产内容）

## 禁止

- 不改 `Content/`、`Config/`、`Source/`、`Tools/`；不把 `L_ReplicaMap17` 加进 `MapsToCook`（若需要先问 owner）
- 不绕过 `editor_restart.py` 关/重启编辑器；不 `--force`；不手动 taskkill/Stop-Process
- 不改启动器、编辑器和内容浏览器尺寸位置
- 不在 14:04 前尝试 close；不把「17 不在 Shipping 包里」说成「17 Shipping 已验证」

## 执行步骤

1. 认领：本卡 + `current.json` `in_progress` + commit。
2. 预检：`py Tools/preflight.py` ready；`py Tools/check_package_freshness.py` = PACKAGE STALE（预期）；
   等到 14:04 冷却过后 `py Tools/editor_restart.py --action close --reason "LXJ-585 packaging: recook Shipping after LXJ-584 17 bamboo content update"`；
   若出现「保存内容」模态框，用 CUA 截图 → Tab 聚焦「不保存」→ Enter，确认编辑器退出。
3. `powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping`：exit 0；
   读 `Saved/Logs/package_cook.log` 末行 `Success - 0 error(s), 0 warning(s)` + `BUILD SUCCESSFUL`；记录 pak utoc/ucas mtime。
4. 重启编辑器（`EditorGuard.ps1 -Action restart`，等 MCP 就绪）→ `Tools\SetupLayout.ps1` →
   加载 `L_CharSelect` 并复位相机 → `select_scene_check` / `login_scene_check` / `charmake_scene_check` 三 check PASS。
5. `check_package_freshness.py` = `PACKAGE FRESH`。
6. 真启动 Shipping（bundled Python `Popen` DETACHED，`LingXuJie-Win64-Shipping.exe -windowed -ResX=1440 -ResY=900 -ForceRes -NoSplash`）→
   CUA 截窗口图 `Saved/Screenshots/LXJ585_shipping_login.png`，与 `LXJ583_shipping_login_final.png` 对照首屏无回归 →
   `PostMessage WM_CLOSE` 关客户端并确认已退出。
7. 打包范围证据：查 `Saved/Package/Shipping/.../Content/Paks` / 打包清单或 cook 日志，确认 `L_ReplicaMap17` 是否在包内；
   结论写进 NEXT-SESSION（盲区与依据）。
8. 收尾：`bash Tools/log_scan.sh` 0、`py Tools/preflight.py` ready、`audit_data.py` matches、`bash Tools/audit_tooling.sh` clean；
   写任务卡结果 + NEXT-SESSION 新节 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                              # PREFLIGHT: ready
py Tools/check_package_freshness.py                                # PACKAGE FRESH: (重烤后)
Select-String -Path Saved/Logs/package_cook.log -Pattern 'Success - 0 error|BUILD SUCCESSFUL' | Select-Object -Last 2   # 两条都在
Get-Item Saved/Package/Shipping/Windows/LingXuJie/Content/Paks/LingXuJie-Windows.utoc | Select-Object LastWriteTime   # 今天 14:xx 之后
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py    # SELECT_SCENE: PASS failures=0 actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py     # LOGIN_SCENE: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py  # CHARMAKE_SCENE: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh            # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                                             # skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：cook 0 error/0 warning、包文件 mtime 与输入新鲜度对账、L_Login 首屏真启动窗口图、三张前端图 check、
  编辑器复位、`L_ReplicaMap17` 是否在 `MapsToCook`/cook 输出里的数据侧证据。
- 盲区：`MapsToCook` 只有 `L_Login/L_CharMake/L_CharSelect/LingXuJie`，`L_ReplicaMap17` 预计不在 Shipping 包内
  （本轮不改配置、不声称 17 map 的 Shipping 画面已验证）；只验 L_Login 首屏，不重走整条登录链；不做逐像素；
  mtime 门禁不证明 cooked 字节等于源（靠真启动截图补）。

## 止损

同一问题两轮没有新证据就停并写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值/删检查/强关编辑器绕过。
`editor_restart.py` 被限流就等冷却，不 `--force`。`Package.ps1` 失败先读 `Saved/Logs/package_build_*.log` / `package_cook.log` 根因。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj585/handoff_spec.json`；
  未提交的交接不算完成。收尾 `log_scan` / `preflight` / `audit_tooling`。

## 结果（≤5 行）

- 提交：本块只改任务卡/指针（重烤产物不入库）；工作提交即卡结果提交，指针见 handoff 提交。
- 验收：`Package.ps1 -Config Shipping` exit 0，`package_cook.log` FULL COOK 1776 包 + `Success - 0 error(s), 0 warning(s)` + `BUILD SUCCESSFUL`，paks **14:05:23**，`PACKAGE FRESH (by 26.9 min)`。
- 真启动：pid 7856 @14:06:33，窗口 1442×932 → `Saved/Screenshots/LXJ585_shipping_login.png`（L_Login 首屏服务器列表+牌坊/灯笼/花树/竹马，无回归），WM_CLOSE 退出；编辑器回 L_CharSelect（62 actors，cam 2624,−1853,156 yaw 0.3 pitch −6.4），三 check PASS。
- 偏差：14:04 冷却到期后 close 直接退出（无保存框）。**17 不在 Shipping 包内**：`MapsToCook` 只列 `L_Login/L_CharMake/L_CharSelect/LingXuJie`，新 cook `ReferencedSet.txt` 无 `L_ReplicaMap17`/`17_Objects`；LXJ-584 修的是未被 cook 的资产，门禁已 FRESH 但 17 仍无 Shipping 验证（要进包需另开卡改 `MapsToCook`）。
- 盲区与完整证据：`Docs/NEXT-SESSION.md` §627；`Saved/scratch/lxj585/`、`Saved/Logs/lxj585_package_stdout.log`、`package_cook.log`。
