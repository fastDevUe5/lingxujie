# 任务卡：LXJ-498（character · 纠偏：世界外观暂停，回到角色创建界面）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`8ec111d`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

按 owner 2026-12-16 指令：撤销 LXJ-498（世界外观）未提交改动，不再做“把创建角色放进地图/世界玩家”的工作；编辑器默认打开并停在角色创建关卡 `L_CharMake`；用 UE 官方 MCP `SlateInspectorToolset` 在浮窗 PIE 里驱动真实 UMG 面板（点击发型 `›` 后文本变 `晴空长发`），证明此后界面验收走真实控件而不是调试注入命令。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 538 节。
- `Docs/CREATION-UI-ORIGINAL.md`（原作 1024×768 设计格、251×389 面板）、`Docs/CREATION-UI-OFFICIAL.md`。
- `Source/LingXuJie/LXJCreationWidget.cpp` 的 `BuildTree`；`Tools/set_charmake_view.py`。

## 允许修改

- 撤销 `Source/LingXuJie/LXJCreationWidget.cpp`、`Source/LingXuJie/LXJSelectWidget.cpp`、`Docs/workflow/current.json` 的未提交改动（回到 `8ec111d`）。
- 删除未入库的 `Docs/tasks/LXJ-498-male-world-appearance-chain.md`（替换为本卡）。
- `Config/DefaultEngine.ini`：只加 `[/Script/Engine.UserInterfaceSettings]` 的 `UIScaleRule=ScaleToFit` 与 `DesignScreenSize=(X=1024,Y=768)`（下一卡验证）。
- `Docs/tasks/LXJ-498-*.md`、`Docs/tasks/LXJ-499-*.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- `Saved/scratch/`（临时脚本与截图 `LXJ499_*.png`）。

## 禁止

- 不改世界外观 / 玩家网格 / `ApplyCreationDef` / `WorldMap()` / 选角 / 登录；不改 `Content/` 资产；不导入资产；不改 103 场景演员。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）；不为清日志重启；不跑 `RunGame.ps1`；不改窗口尺寸/位置（`SetupLayout.ps1` 除外）。

## 执行步骤

1. `git checkout -- Source/LingXuJie/LXJCreationWidget.cpp Source/LingXuJie/LXJSelectWidget.cpp Docs/workflow/current.json`；删除未入库的旧 LXJ-498 卡；`git status` 确认。
2. MCP `SceneTools.load_level("/Game/Maps/L_CharMake")` 把编辑器切到角色创建关卡（替代停在 `L_ReplicaMap17`）。
3. `EditorAppToolset.StartPIE`：`playMode=PlayMode_InEditorFloating`、`bSimulate=false`、`warmupSeconds=4`；`SlateInspectorToolset.Snapshot` 取 PIE 窗口（ref `w9`）的 UMG 树。
4. `SlateInspectorToolset.Click` 真实点击发型行 `›`（ref `b86`）；重新 Snapshot 核对文本 `啡色短发`→`晴空长发`；用 `Tools/mcp_capture.py` 保存 `Screenshot(ref=w9)` 为 `Saved/Screenshots/LXJ499_charmake_pie_window.png`。
5. 量面板像素比例（脚本 `Saved/scratch/measure_panel.py`，Pillow）对照原作 251×389 / 1024×768；把官方 DPI 设置写入 `Config/DefaultEngine.ini`（⚠️ 待重启验证）。

## 验收命令与期望

```bash
git status --short
# 期望：只剩 Config/DefaultEngine.ini、Docs/tasks/LXJ-498/499 卡、Docs/NEXT-SESSION.md、Docs/workflow/current.json
git diff -- Config/DefaultEngine.ini
# 期望：新增 [/Script/Engine.UserInterfaceSettings] UIScaleRule=ScaleToFit DesignScreenSize=(X=1024,Y=768)
# SlateInspector（浮窗 PIE）：
#   Snapshot(ref=w9) -> text "啡色短发"
#   Click(ref=b86)   -> text "晴空长发"
# 期望：Snapshot 复核为 "晴空长发"（本次实测通过）
py Saved/scratch/measure_panel.py Saved/Screenshots/LXJ499_charmake_pie_window.png
# 期望（修复前实测）：panel 166x258 px @1286x760（0.129W/0.339H），原作 0.245W/0.507H
```

## 覆盖范围与盲区

- 覆盖：世界外观未提交改动已撤销；编辑器停在 `L_CharMake`；浮窗 PIE 的 UMG 树与真实点击可用；面板比例已测量；官方 DPI 设置已写入配置。
- 盲区：DPI 设置 ⚠️ 未验证（配置启动时读取，需重启编辑器）；未改界面美术/字体/登录条/取消行为；世界外观全部回退（未做）；“in-viewport PIE 的 UMG 不进 SlateInspector”只基于本机本次观察。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 539 节；验收：SlateInspector 真实点击通过、DPI 设置待重启验证；偏差与风险：DPI ⚠️ 未验证；世界外观回退。
- 完整证据：`Docs/NEXT-SESSION.md` 第 539 节 / `Saved/Screenshots/LXJ499_charmake_pie_window.png` / `Saved/scratch/`。
