# 任务卡：LXJ-601（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`0c59786`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

在真实 Shipping 启动器中登录后创建多个角色：每个角色提交后写入 `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames\LXJCharacters.sav`，退出重启后仍在选角名册；并让启动器包包含 LXJ-598/599/600 的最新源码与内容（此前 20:25 的旧包使这几轮改动在启动器里不可见）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 642 节（LXJ-600）
- `Source/LingXuJie/LXJFlowSubsystem.cpp`（`CommitCharacter` / `SaveRoster` / `LoadRoster`）
- `Tools/check_package_freshness.py`、`Tools/Package.ps1`、`Docs/UE5-Gotchas.md`

## 允许修改

- `Tools/check_package_freshness.py`（新增 Low 完整性标签门禁）
- `Docs/UE5-Gotchas.md`、`Docs/WORKFLOW-CORE.md`/`Docs/workflow/lessons.json`（retro 自动写入）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡
- 重建 `Saved/Package/Shipping`（不入库）；`Saved/scratch/`、`Saved/AgentScratch/` 临时脚本与证据（不入库）

## 禁止

- 不改角色创建/选角玩法逻辑、不新增存档槽；不改资产/关卡/相机/窗口布局。
- 不擅自关闭编辑器；打包/commandlet 属合法关闭理由，必须走 `py Tools/editor_restart.py` 记录。
- 不得用 `Tools\RunGame.ps1` 做日常验证；收尾不得留下测试名册改动（备份后还原）。

## 执行步骤

1. 根因（实测）：工作区根目录曾带 `Mandatory Label\Low Mandatory Level:(OI)(CI)(NW)`（DSH 沙箱遗留）→ 派生的启动器 exe/游戏 exe 继承 Low 标签 → Windows 以 Low Integrity(0x1000) 启动游戏 → 写 `%LOCALAPPDATA%` 被拒 `err=5 (ACCESS_DENIED)` → `SaveGameToSlot` 失败、名册不落盘（Shipping 日志被编译掉，静默）。修复：`icacls "C:\Users\tk\Desktop\lingxujie" /setintegritylevel "(OI)(CI)M"`（只改完整性标签，保留既有 ACL）。
2. `check_package_freshness.py` 增加 `low_integrity_paths()`：检查工作区根、`Launcher\LXJLauncher.exe`、Shipping 的 bootstrap 与内层 exe 的 Mandatory Label；发现 Low 打印 `LOW INTEGRITY:` / `PACKAGE UNUSABLE:` 并 exit 2。
3. 关闭编辑器（`py Tools/editor_restart.py --action close --reason ...`）→ `powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping` → 用 `Tools\EditorGuard.ps1 -Action restart` 重开编辑器 → `Tools\SetupLayout.ps1` → 复位视口。
4. 真实 Shipping：经启动器登录 → 创建 2 个角色（创建后自动回选角）→ 验证 `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames\LXJCharacters.sav` 生成 → 退出重启再登录 → 两个角色仍在名册并同屏显示 → 进世界确认选中角色。
5. 收尾：`Docs/UE5-Gotchas.md` 追加本次教训、`py Tools/retro.py add ...`、写 NEXT-SESSION 新节、`py Tools/handoff.py --spec Saved/AgentScratch/lxj601_handoff.json`；清理 `%LOCALAPPDATA%\LingXuJie\Saved` 探针文件、还原 `Saved/SaveGames/LXJCharacters.sav` 备份。

## 验收命令与期望

```bash
py Tools/check_package_freshness.py
# PACKAGE FRESH ... ; INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)

icacls "C:\Users\tk\Desktop\lingxujie\Saved\Package\Shipping\Windows\LingXuJie.exe"
# 输出含 Mandatory Label\Medium Mandatory Level
```

真实 Shipping 端到端结果与截图见 `Docs/NEXT-SESSION.md` 对应节。

## 覆盖范围与盲区

- 覆盖：真实 Shipping 进程完整性级别（Low→Medium）、`%LOCALAPPDATA%` 写入探针（err 5→ok）、名册落盘与重启恢复、多角色选角同屏；PIE 已证实创建 2 个角色的 UI 流程与存档写入。
- 盲区：不验证 5 角色满员/删除/所有性别发型组合；不验证其它机器；Shipping 无日志（UE_LOG 编译掉），E2E 结论来自截图 + 存档文件。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不放宽判据、不用非官方绕路掩盖。

## 交接

- 完成后写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj601_handoff.json`；未提交不算完成。

## 结果（≤5 行）

- 提交：工作提交见 `git log`（本卡所在提交）；根因=工作区根目录 `Low Mandatory Level:(OI)(CI)(NW)` → 启动器/游戏 exe 继承 Low → 游戏以 Low Integrity 运行写 `%LOCALAPPDATA%` 被拒（探针 err=5），`icacls ... /setintegritylevel "(OI)(CI)M"` 后探针 ok=1、SaveStringToFile=1、进程 Medium。
- 验收：`py Tools/check_package_freshness.py` → `PACKAGE FRESH` + `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)`；重烤 Shipping（bootstrap 23:51:20 / 内层 exe 23:50:58 / paks 23:51:59，探针字符串不在 exe）真实经启动器登录创建 测试甲、测试乙：`%LOCALAPPDATA%\LingXuJie\Saved\SaveGames\LXJCharacters.sav` 2432→2754B，退出重启重新登录选角仍显示 `[Lv 1] 测试甲`、`[Lv 1] 测试乙` 并进世界成功（LXJ601_e2e_*.png）。
- 门禁与教训：`Tools/check_package_freshness.py` 增加 Low 标签检查（exit 2）；`Docs/UE5-Gotchas.md` #168；retro L161 enforced measured；`log_scan` RESULT: 0、`preflight` PREFLIGHT: ready、`audit_tooling` clean、`audit_data` matches、`harvest_skill` up to date、`retro check` OK。
- 偏差与风险：未改游戏流程 C++（Shipping 无日志，若存档再失败仍静默）；测试用 Shipping 名册已删除、PIE 存档从备份还原（sha256 1EE285D5…）；编辑器在 L_ReplicaMap17 默认相机。
- 完整证据：`Docs/NEXT-SESSION.md` 第 643 节 / `Saved/Screenshots/LXJ601_e2e_*.png` / `Saved/AgentScratch/lxj601_*`。
