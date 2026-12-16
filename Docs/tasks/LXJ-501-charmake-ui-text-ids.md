# 任务卡：LXJ-501（character · 创建界面文字按固定客户端 `image_msg.bin` 校正；字体身份调研）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`490021f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

用固定客户端 `Image/image_msg.bin` 核实并改正创建面板的文字 id：`38 名称`、`41 发型`、`42 脸型`、`53 体型`、`33 检测`（其余 `173 创建角色`、`50 创建`、`224 取消`、`51 性别`、`44 武器`、`52 身高` 不变），去掉名字框的占位提示（原作为空框）；并查清 `#FONTIDX 2` 的字体身份——**有证据才替换字体，查不到就写未查明，不猜系统字体**。验收：浮窗 PIE 的 SlateSnapshot 文本正确、真实点击发型箭头仍 `啡色短发→晴空长发`、`CHARMAKE_PANEL: PASS failures=0`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 541 节。
- `Docs/CREATION-UI-ATLAS.md`（图集/文本来源事实）、`Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（435 行 UI 脚本）。
- `Source/LingXuJie/LXJCreationWidget.cpp` 的 `MakeText`/`BuildTree`/`StepRow`。
- 研究区 `Tools/mhfile_codec.py`（只读调用）。

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.cpp`：只改文字字面量（名称/发型/脸型/体型/检测/错误提示）、去掉 `SetHintText`、去掉 BuildTree/StepRow 里函数内 `static const` 局部数组（Live Coding 不重新初始化它们，见教训 L078）。
- `Tools/prepare_ui_text.py`（新，只读客户端 + 研究区解码器，输出用到的 id 表）。
- `Assets/UI/char_make/ui_text_ids.tsv`（文本，入库）。
- `Docs/CREATION-UI-ATLAS.md`、`Docs/CREATION-UI-ORIGINAL.md`（更新文本 id/字体调研事实）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`。

## 禁止

- 未经 owner 同意不改字体（不导入 Windows/第三方字体）；不改布局、状态逻辑、数据表、选角/登录、世界外观、`WorldMap()`、103 场景。
- 不改研究区文件（只读客户端与研究区工具）；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不关编辑器（只改 .cpp、无类布局变化，走 Live Coding）；不把 Content/Assets 二进制提交。
- 不把未核查的选项中文（侠士/啡色短发…）写成已验证；不把未查明的字体写成“系统字体”。

## 执行步骤

1. 只读解码 `client/Image/image_msg.bin`（CMHFile，研究区 `mhfile_codec.decode_record`）：核对 `status=decoded`、`version=20270716 type=18468 payload=22117 base=20230131 aes-256-ecb`、GBK 文本表（`id<TAB>文本`）。
2. 新增 `Tools/prepare_ui_text.py`：解析表、打印/写出 `33 检测 / 38 名称 / 41 发型 / 42 脸型 / 44 武器 / 50 创建 / 51 性别 / 52 身高 / 53 体型 / 173 创建角色 / 224 取消` → `Assets/UI/char_make/ui_text_ids.tsv`。
3. 字体调研（只读）：固定客户端无 `.ttf/.otf/.fnt`；`MHCN.ini` 不透明；扫描散装 exe/dll 只找到启动器字体（`MHExecuter.exe` Arial、`MHAutoPatch.exe` 宋体/MS Shell Dlg），游戏内字体名没找到 → 记录“未查明”，不替换字体。
4. 改 `LXJCreationWidget.cpp` 文字；去掉名字框 hint；把 `RowLabelsText`/`GaugeLabels`（BuildTree 与 StepRow）改成非 static 局部（Live Coding 会保留函数内 static 初始化）。
5. `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（期望 `Live coding succeeded`）；浮窗 PIE + `SlateInspector` Snapshot 核对文本（名称/性别/发型/脸型/武器/身高/体型；检测/创建/取消）；真实点发型右箭头核对 `晴空长发`；截图 `Saved/Screenshots/LXJ501_charmake_labels.png`；`charmake_panel_check.py` → PASS。
6. 停 PIE；`log_scan`/`preflight`/`audit_tooling`；加教训（L078）；结果写 `Docs/NEXT-SESSION.md` 新节 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_ui_text.py
# 期望：decoded 22117 bytes as gbk ...；33 检测 / 38 名称 / 41 发型 / 42 脸型 / 44 武器 /
#       50 创建 / 51 性别 / 52 身高 / 53 体型 / 173 创建角色 / 224 取消；wrote Assets\UI\char_make\ui_text_ids.tsv
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0
# SlateInspector（浮窗 PIE）：
#   Snapshot -> text "名称 / 性别 / 发型 / 脸型 / 武器 / 身高 / 体型"、button "检测 / 创建 / 取消"
#   Click 发型右箭头 -> Snapshot text "晴空长发"
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：UI 文本 id 已从固定客户端表核实并改正；名字框占位去掉；字体调研结论（散装文件只查到启动器字体，游戏内未找到）；Live Coding 后真实控件文本核对；点击发型箭头仍在；面板状态检查；教训 L078 入库。
- 盲区：`#FONTIDX 2` 字体身份仍 **未查明**（未改字体）；选项中文（侠士/啡色短发/鹰眼/…）本块未重新核实；`MHCN.ini` 未解码；Themida 保护的 `MHClient-Connect.exe` 未静态读取；只测 1286×760 浮窗；只 Live Coding（磁盘模块仍是 22:22；下次 UBT/打包才落盘）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。字体查不到就记录未查明，不擅自导入系统字体。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 542 节；验收：PASS（文本已按 image_msg.bin 改正；Live Coding + 浮窗 PIE Snapshot + 点击 + CHARMAKE_PANEL PASS）；偏差与风险：字体未查明未改、选项中文未核实、磁盘模块未重链。
- 完整证据：`Docs/NEXT-SESSION.md` 第 542 节 / `Docs/CREATION-UI-ATLAS.md` / `Assets/UI/char_make/ui_text_ids.tsv` / `Saved/Screenshots/LXJ501_charmake_labels.png`
