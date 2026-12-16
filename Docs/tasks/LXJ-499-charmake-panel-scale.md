# 任务卡：LXJ-499（character · 创建界面面板按原作 1024×768 比例显示）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`8ec111d` + 纠偏工作提交。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

让 `Config/DefaultEngine.ini` 里已写入的官方 UMG DPI 设置（`UIScaleRule=ScaleToFit`、`DesignScreenSize=(X=1024,Y=768)`）在重启后的编辑器里生效，并在 `L_CharMake` 浮窗 PIE 实测：创建面板按原作 251×389 @1024×768 的比例显示（浮窗 1286×760，游戏客户区约 1286×731，scale=min(1286/1024,731/768)=0.952 → 约 239×370 px，高度占比 50.6%）；本卡不改创建界面的其它任何内容。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 539 节。
- `Docs/CREATION-UI-ORIGINAL.md` 第 2 节（原作 1024×768 设计格、面板 251×389）。
- `Config/DefaultEngine.ini` 的 `[/Script/Engine.UserInterfaceSettings]`。
- 引擎源码：`Engine/Source/Runtime/Engine/Classes/Engine/UserInterfaceSettings.h`（`UIScaleRule` / `DesignScreenSize`）、`Engine/Source/Runtime/Engine/Private/UserInterfaceSettings.cpp` `GetDPIScaleBasedOnSize`（ScaleToFit = min(X/1024,Y/768)）。

## 允许修改

- 只在必要时改 `Config/DefaultEngine.ini`（本卡目标设置）；不改 `Source/`（除非 DPI 设置不生效且有源码证据的官方原因，遇到即停并写卡点报告）。
- `Docs/tasks/LXJ-499-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- `Saved/scratch/`（截图 `LXJ499_*.png`、测量脚本）。

## 禁止

- 不改 `LXJCreationWidget.cpp` / `LXJFrontEndModes.cpp` 的布局、字体、美术、按钮行为；不改选角/登录/世界外观/世界图；不改 `Content/` 资产；不改窗口尺寸/位置；不跑 `RunGame.ps1`。
- 不擅自关闭编辑器：先问 owner 是否可重启（关编辑器前必须问一句）；重启只能用 `py Tools/editor_restart.py --reason "..."`，不用 `EditorGuard -Action restart`、不 `taskkill`。
- 不为清日志重启；不掩盖日志/门禁问题；一次只改这一样。

## 执行步骤

1. 先问 owner：现在是否可以重启编辑器以让 `DefaultEngine.ini` 的 UMG DPI 设置生效。
2. 同意后：停 PIE；`py Tools/editor_restart.py --reason "re-read DefaultEngine.ini UserInterfaceSettings ScaleToFit 1024x768 for the creation UI"`；等待 MCP 8000；`Tools/SetupLayout.ps1`。
3. 确认编辑器当前关卡并加载 `L_CharMake`；`EditorAppToolset.StartPIE`（`PlayMode_InEditorFloating`, `bSimulate=false`, `warmupSeconds=4`）；`SlateInspectorToolset.Windows` 选 PIE 窗口，`Snapshot` 核对 UMG 面板文本（期待仍为「创建角色 / 侠士 / 啡色短发 / 鹰眼 / 剑」）。
4. `SlateInspectorToolset.Screenshot(ref=<PIE 窗口>)` 保存 `Saved/Screenshots/LXJ499_panel_scale_after.png`；用 `Saved/scratch/measure_panel.py` 量面板像素。
5. 核对：面板尺寸/位置符合 `min(视口宽/1024, 视口高/768)` × (251×389)，高度占比与 50.6% 相符；若不符，记录实测值、引擎 `GetDPIScaleBasedOnSize` 证据与怀疑原因，停在卡点报告，不改源码硬凑。
6. 停 PIE；编辑器保留在 `L_CharMake`；`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`；写卡结果/handoff。

## 验收命令与期望

```bash
py Tools/editor_restart.py --status
# 期望：显示刚记录的重启与理由（在 1 小时 3 次预算内）
powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Toolset "EditorToolset.EditorAppToolset" -Tool "IsPIERunning" -ArgsFile Saved\scratch\empty.json -OutFile Saved\scratch\pie_state.json
# 期望：true（浮窗 PIE 已启动后）
py Saved/scratch/measure_panel.py Saved/Screenshots/LXJ499_panel_scale_after.png
# 期望：面板约 239x370 px（客户区 1286x731，scale 0.952；±3 px；高度占比约 0.50，与 389/768 相符）
bash Tools/log_scan.sh
# 期望：RESULT: 0
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

（`empty.json` = `{}`，ASCII。截图用 `SlateInspectorToolset.Screenshot` + `Tools/mcp_capture.py` 保存。）

## 覆盖范围与盲区

- 覆盖：DPI 设置在重启后实际生效；创建面板在浮窗 PIE 的像素尺寸/占比与官方 ScaleToFit 期望相符；面板文本不回归。
- 盲区：不改/不验面板美术、字体、登录条、取消行为、重名检查；不验其它 UMG 界面在 ScaleToFit 下的显示（只记录是否受影响）；不验 4K/其它分辨率；不验世界外观。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。若 owner 不同意重启：本卡标 `blocked`，写明“等待 owner 允许重启编辑器”，不绕过。

## 交接

- 完成后：结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 540 节；验收：PASS —— 重启后浮窗 PIE 面板 234×363 px @1286×760（修复前 166×258），ScaleToFit 生效；偏差与风险：实际 client 高约 717（非估算 731），scale 0.933，符合 1024×768 设计格；未改其它内容，未跑 UBT/测试（无 C++ 改动）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 540 节 / `Saved/Screenshots/LXJ499_panel_scale_after.png` / `Saved/scratch/pie_tree.txt`
