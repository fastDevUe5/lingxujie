# 任务卡：LXJ-506（character · 创建界面顶部/底部登录条 UI）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`cdcd178`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

按 `CCharMake::AfterRender` 把固定客户端创建/登录界面的顶部/底部登录条画进 `ULXJCreationWidget`：`Image/2D/login_bar_tm_1024.tif`（顶，opaque rows 0..75）与 `login_bar_bm_1024.tif`（底，opaque rows 52..127），1024×128 RGBA → `Tools/prepare_login_bars.py` → `Assets/UI/char_make/T_LoginBarTop/Bottom.png` → `/Game/UI/CharMake/T_LoginBarTop/Bottom`（UI 纹理组/无 mip/TC_EDITOR_ICON/sRGB）→ C++ `UImage` 顶 (0,0) / 底 (0,640) 1024×768 设计格、拉满视口宽、在对话框之下。验收：`LOGIN_BARS: PASS bars=2`；浮窗 PIE SlateInspector 见两条 1362×128 image；截图 `LXJ506_login_bars.png`；`CHARMAKE_PANEL: PASS failures=0`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 545–546 节。
- `Saved/scratch/research/CharMake.cpp` `Init`（58-59 行 LoadSprite）与 `AfterRender`（212-233 行 顶部 (0,0)、底部 (0,640)）。
- `Source/LingXuJie/LXJCreationWidget.cpp` 的 `MakeAtlasImage`/`BuildTree` 与 `LingXuJie.CharMakePanelCheck` 的 Required。
- `Tools/prepare_charmake_atlas.py`（TIFF 4 通道读取器）。

## 允许修改

- 新增 `Tools/prepare_login_bars.py`（纯标准库；哈希冻结 tm/bm TIF 与 PNG 输出；输出 `Assets/UI/char_make/T_LoginBarTop.png`、`T_LoginBarBottom.png`，PNG 二进制不入库）。
- `Source/LingXuJie/LXJCreationWidget.cpp`：新增 `MakeFullTextureImage`；`BuildTree()` 加 `LoginBarTop`/`LoginBarBottom` 两个 `UImage`（在对话框 `Box` 之前加入 Root Canvas）；panel check `Required[]` 加这两个名字；不改其它控件/逻辑/布局。
- `Content/UI/CharMake/T_LoginBarTop`、`T_LoginBarBottom`（新资产，不入库）。
- 文档：`Docs/CREATION-UI-ORIGINAL.md`（第 2/6 节登录条）、`Docs/CREATION-UI-ATLAS.md`（登录条资产）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`、`Saved/Screenshots/LXJ506_*.png`。

## 禁止

- 不改面板其它样式/文字/布局/委托/数据表/选项；不改 `L_CharMake` 场景/地面/道具/相机；不改研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 Content/Assets 二进制。
- 不用带厂牌的 `login_bar_bm_logo_1024.tif`（本卡用无厂牌 tm/bm；在盲区写明）；不把未核实的创建界面原作对照写成已验证。

## 执行步骤

1. `Tools/prepare_login_bars.py`：读固定客户端 `client/Image/2D/login_bar_tm_1024.tif` 与 `login_bar_bm_1024.tif`，校验 1024×128/4 样本/未压缩/单条带与 opaque rows（0..75 / 52..127），写 RGBA PNG，打印 sha256；`LOGIN_BARS: PASS bars=2`。
2. 官方 `TextureTools.import_file` 导入两张 PNG 到 `/Game/UI/CharMake/T_LoginBarTop`、`T_LoginBarBottom`；设 `TEXTUREGROUP_UI`/`TMGS_NO_MIPMAPS`/`TC_EDITOR_ICON`/`srgb=True` 并保存。
3. `LXJCreationWidget.cpp`：`MakeFullTextureImage`（整纹理 FSlateBrush，ImageSize 1024×128，`SelfHitTestInvisible`）；`BuildTree()` 在 `Box` 之前加两条 `UImage`：Top anchors (0,0)-(1,0) offsets (0,0,0,128)，Bottom anchors (0,1)-(1,1) offsets (0,-128,0,128)；panel check Required 加 `LoginBarTop`/`LoginBarBottom`。
4. `Tools/live_compile.ps1`（期望 `Live coding succeeded`）。
5. 浮窗 PIE + `SlateInspector` Snapshot：两条 1362×128 image（顶/底），面板文本不变；`Screenshot` → `Saved/Screenshots/LXJ506_login_bars.png`；`charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；停 PIE。
6. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_login_bars.py
# 期望：LOGIN_BARS: PASS bars=2（tm sha256 00c25ddf… / bm 3271c6c3…；PNG ba618cb9… / 4e615796…）
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0（Required 含 LoginBarTop/LoginBarBottom）
# SlateInspector（浮窗 PIE）：image pos 643,371 size 1362,128 与 pos 643,973 size 1362,128；Screenshot -> Saved/Screenshots/LXJ506_login_bars.png
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：两张固定客户端登录条 TIF 的布局/alpha 行段/哈希 + PNG 输出；官方纹理导入和 UI 设置读回；UMG UImage 顶/底条（锚点拉伸/绘制顺序/不拦鼠标）；panel check Required；SlateInspector 读数 + PIE 截图；日志/工作流/数据门禁。
- 盲区：未与 owner 的原作完整创建界面截图逐项比对；用无厂牌 tm/bm（logo 版未用）；宽屏仅横向拉伸；只测 1286×760 浮窗；只 Live Coding（磁盘模块 11:08）；纹理 PNG/资产不入库，可由 `py Tools/prepare_login_bars.py` 重建。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（确认 `matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 547 节；验收：PASS（`LOGIN_BARS: PASS bars=2`；Live Coding succeeded 两次；浮窗 PIE Snapshot 两条 1362×128 image；`CHARMAKE_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ506_login_bars.png`）。
- 偏差与风险：`login_bar_bm_logo_1024.tif`（带厂牌）未用，按源码 `login_bar00/02` 用无厂牌 tm/bm 顶底条（对应关系未逐字节核实）；底条锚点 offsets 实测需 `(0,−128,0,128)`（非拉伸轴 Offsets.Bottom 才是尺寸，第一次 0 高）；宽屏仅横向拉伸；只 Live Coding（磁盘模块仍 11:08）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 547 节 / `Docs/CREATION-UI-ATLAS.md` 第 3d 节 / `Saved/Screenshots/LXJ506_login_bars.png`
