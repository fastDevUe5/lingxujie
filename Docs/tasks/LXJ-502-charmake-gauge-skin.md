# 任务卡：LXJ-502（character · 创建界面身高/体型数值条换原作图集）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`9b2651f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把创建面板里身高/体型两个 `USlider` 的白色/金色颜色样式换成图集：轨道 `(706,327)-(813,342)`、手柄 `(816,330)-(828,342)`（`FSliderStyle`），保留 0..1 范围、步长 0.05、两个 slider 的委托与名字；浮窗 PIE 截图确认外观，`CHARMAKE_PANEL: PASS failures=0` 不回归。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 542 节。
- `Docs/CREATION-UI-ATLAS.md`（GUAGEBAR 行）、`Assets/UI/char_make/CharMakeNewDlg.decoded.txt` 的 `$GUAGEBAR` 段。
- `Source/LingXuJie/LXJCreationWidget.cpp` 的 gauge 循环（HeightSlider/BuildSlider）。

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.cpp`：只改两个 gauge 的 `FSliderStyle`（用 `MakeAtlasBrush` 取轨道/手柄；`SetWidgetStyle`）；不改范围/步长/委托/名字/布局。
- `Docs/CREATION-UI-ATLAS.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`。

## 禁止

- 不改面板其它样式/文字/布局/逻辑/数据表/选角登录/世界外观/103 场景；不改研究区；不关编辑器（只改 .cpp，走 Live Coding）；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 Content/Assets 二进制。
- 不把未核实的“静态 107×15 轨道与 157×12 数值条的关系”写成已验证。

## 执行步骤

1. 在 gauge 循环里构造 `FSliderStyle GaugeStyle = FSliderStyle::GetDefault()`；若 Atlas 存在：`SetNormal/Hovered/DisabledBarImage` = 轨道 brush；`SetNormal/Hovered/DisabledThumbImage` = 手柄 brush；`SetBarThickness(12.f)`；`Bar->SetWidgetStyle(GaugeStyle)`；去掉 `SetSliderBarColor/SetSliderHandleColor`。
2. `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（期望 `Live coding succeeded`）。
3. 浮窗 PIE（`PlayMode_InEditorFloating`）→ `SlateInspector` Snapshot（slider 仍在）→ `Screenshot` 保存 `Saved/Screenshots/LXJ502_charmake_gauges.png`；`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；停 PIE。
4. `log_scan`/`preflight`/`audit_tooling`；结果写 `Docs/NEXT-SESSION.md` 新节 + `handoff.py`。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0
# SlateInspector（浮窗 PIE）：slider 两个仍在；Screenshot -> Saved/Screenshots/LXJ502_charmake_gauges.png
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：两个 `USlider` 已用图集轨道/手柄（`FSliderStyle`）；面板状态检查通过；PIE 截图；日志/门禁。
- 盲区：手柄实测是四向箭头图标（原样保留）；静态 107×15 轨道未单独绘制（与 157×12 数值条关系未核实）；只测 1286×760 浮窗；只 Live Coding（磁盘模块仍 22:22）；未做拖动的手工滑条验证（面板检查用 SetValue 驱动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 543 节；验收：PASS（Live Coding succeeded、PIE 截图、CHARMAKE_PANEL PASS）；偏差与风险：手柄为四向箭头原图、静态 107×15 轨道未画、磁盘模块未重链。
- 完整证据：`Docs/NEXT-SESSION.md` 第 543 节 / `Saved/Screenshots/LXJ502_charmake_gauges.png`
