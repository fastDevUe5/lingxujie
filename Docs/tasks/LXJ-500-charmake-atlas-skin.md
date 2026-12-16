# 任务卡：LXJ-500（character · 创建界面按原作图集换皮：UI 脚本解码 + 1.tif 矩形）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`01f88a1`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

用固定客户端 `CharMakeNewDlg.bin` 解码得到的 `#BASICIMAGE` 矩形，把 `L_CharMake` 创建面板从代码样式换成原作图集：对话框底图 `(253,0)-(504,389)`、值框 `(882,174)-(983,195)`、名字框 `(852,195)-(972,216)`、按钮三态 `(791,152)-(847,209)`、箭头三态 `(604/627,612)-(649,669)`；标题/标签/值白字 + `(1,1)` 黑阴影（标题在 `(15,3)`）。导入 1 个贴图 `/Game/UI/CharMake/T_CharMakeAtlas`；Live Coding + 浮窗 PIE + `SlateInspectorToolset` 验证：外观、真实点击发型右箭头仍 `啡色短发→晴空长发`、`CHARMAKE_PANEL: PASS failures=0`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 540 节。
- `Docs/CREATION-UI-ORIGINAL.md`、`Docs/CREATION-UI-ATLAS.md`（新建的来源事实表）。
- `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（解码后的 435 行脚本）。
- `Source/LingXuJie/LXJCreationWidget.cpp` 的 `MakeText`/`MakePanelButton`/`BuildTree`。

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.cpp`：只改面板的构造/样式（图集 brush、白字阴影、透明名字框、按钮/箭头贴图、值框底图）；不改布局坐标、状态逻辑、数据表、回调。
- `Source/LingXuJie/LXJSelectWidget.cpp`：只改 `Back` 局部变量名（Unity 编译 C4459 与 `LXJHUD.cpp` 匿名命名空间的 `Back` 冲突；改名 `BackBorder`）。
- `Tools/prepare_charmake_atlas.py`（新，纯标准库，TIF 四通道→RGBA PNG）。
- `Assets/UI/char_make/T_CharMakeAtlas.png`（导入源，二进制不入库）、`Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（文本入库）。
- `Content/UI/CharMake/T_CharMakeAtlas.uasset`（导入资产，Content 不入库）。
- `Docs/CREATION-UI-ATLAS.md`、`Docs/CREATION-UI-ORIGINAL.md`（只更新图集页归属/矩形事实）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`。

## 禁止

- 不做 Widget Blueprint 迁移；不改创建界面布局坐标、状态机、选项数据、控制器/输入、选角/登录、世界外观、`WorldMap()`、103 场景、字体（字体身份未查明）。
- 不改研究区文件（只读客户端与研究区工具）；不导入 >1 个资产；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不关编辑器（本次只改 .cpp、无类布局变化，按硬规则走 Live Coding）；不把 Content/Assets 二进制提交。
- 不把没测的字体/文字 id/数值条/其它分辨率写成已验证。

## 执行步骤

1. 只读解码：`py Saved/scratch/decode_charmake_script.py`（调用研究区 `Tools/mhfile_codec.py`）→ 核对 sha256 `291c0e67…`；从脚本确认 `#BASICIMAGE (page x1 y1 x2 y2)`、page 0 = `Image/2D/1.tif`、矩形表（写进 `Docs/CREATION-UI-ATLAS.md`）。
2. `py Tools/prepare_charmake_atlas.py` 生成 RGBA 导入源（Pillow 会丢第 4 通道；实测对话框主体 alpha 179、箭头外侧 0）。
3. MCP `editor_toolset.toolsets.texture.TextureTools.import_file` 导入 `/Game/UI/CharMake/T_CharMakeAtlas`；`Saved/scratch/setup_charmake_atlas.py` 设 `TEXTUREGROUP_UI` / `TMGS_NO_MIPMAPS` / `TC_EDITOR_ICON` / sRGB，回读 1024×1024。
4. 改 `LXJCreationWidget.cpp`：`MakeAtlasBrush`（UVRegion）/`MakeAtlasImage`/`MakeAtlasButtonStyle`/`MakeArrowButton`；对话框用 `UImage(253,0,504,389)` 作 Canvas 第一层；标题/标签/值改白字 + 阴影；名字框加 `(852,195,972,216)` 底图并把 `UEditableTextBox` 样式设透明；值框加 `(882,174,983,195)` 底图；箭头用三态叶形贴图；创建/取消/重名按钮用三态按钮贴图。保留旧深色兜底（资产缺失时不崩）。
5. `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（期望 `Live coding succeeded`）。若因 C4459 失败，只改名局部变量（`Back`→`BackBorder`/`FallbackBack`）后重试。
6. 浮窗 PIE（`PlayMode_InEditorFloating`）→ `SlateInspector` Snapshot/Click：截图 `Saved/Screenshots/LXJ500_charmake_atlas.png`；真实点发型右箭头，文本 `啡色短发→晴空长发`；`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；停 PIE，编辑器留 `L_CharMake`。
7. 门禁与收尾：`log_scan`、`preflight`、`audit_tooling`；结果写 `Docs/NEXT-SESSION.md` 新节，`handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_charmake_atlas.py
# 期望：TIFF 1024x1024 samples=4 extra=0
#       wrote Assets\UI\char_make\T_CharMakeAtlas.png ... sha256=d6d21c8f2a923460748ef7406c3f3097e537ea9a18e43460d47c8319350930fa
#       alpha sample: dialog body=179 titlebar=255
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0
# SlateInspector（浮窗 PIE，窗口 ref 取当次 Snapshot）：Click 发型右箭头 -> Snapshot text "晴空长发"
# 截图：Saved/Screenshots/LXJ500_charmake_atlas.png
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定客户端 UI 脚本已解码（CMHFile decoded / sha256 对上）；`#BASICIMAGE` 页/矩形语义已用画面核实；图集第 4 通道按 alpha 提取并有像素实测；面板外观换皮；真实点击发型箭头与面板状态检查；Live Coding 编译；日志/门禁。
- 盲区：字体（`#FONTIDX 2` 身份未解，仍是引擎默认字体）；文字 id→中文未重新核对；`GUAGEBAR` 仍是 `USlider` 颜色样式（未换数值条/手柄贴图）；标题/按钮文字颜色语义近似；只测 1286×760 浮窗；只做 Live Coding（按硬规则不关编辑器；磁盘模块仍是 22:22 的旧构建，下次真实 UBT/打包才落盘）；未做 Widget Blueprint 迁移。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。Live Coding 失败只按真实编译错误修（本次 C4459：局部 `Back` 与 Unity 里 `LXJHUD.cpp` 匿名命名空间 `Back` 重名）；不重启编辑器绕过。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 541 节；验收：PASS（Live Coding + 浮窗 PIE 截图 + 真实点击 + CHARMAKE_PANEL PASS）；偏差与风险：字体/数值条/文字 id 未做，磁盘模块未重链，WBP 未迁。
- 完整证据：`Docs/NEXT-SESSION.md` 第 541 节 / `Docs/CREATION-UI-ATLAS.md` / `Saved/Screenshots/LXJ500_charmake_atlas.png`
