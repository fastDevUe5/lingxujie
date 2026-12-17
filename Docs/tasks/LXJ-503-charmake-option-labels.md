# 任务卡：LXJ-503（character · 创建界面选项中文按固定客户端 `CharMake_SelectOption.bin` 核实）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`69cdf66`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

用固定客户端 `client/Resource/Client/CharMake_SelectOption.bin` 核实创建界面 8 组 42 项的标签与数值，把与固定客户端不一致的标签改正并同步到 `char_make_options.json` / `CharMakeOptions.csv` / `/Game/UI/DT_CharMakeOptions`；验收：解码输出与固定客户端逐项一致，数据表导入后浮窗 PIE 的 SlateSnapshot 显示固定客户端原标签（含发/脸名尾号），`CHARMAKE_PANEL: PASS failures=0`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 541–543 节。
- `Docs/CREATION-UI-ORIGINAL.md` 第 3 节（旧研究表 `char_make_options.csv` 已随研究区重建消失）、`Docs/CREATION-UI-ATLAS.md` 的“未重新核实”备注。
- `Tools/prepare_ui_text.py`（本项目只读客户端 + 研究区 `mhfile_codec` 的既有模式）、`Tools/creation_data.py`、`Tools/build_charmake_table.py`。
- 研究区 `Tools/mhfile_codec.py`（只读调用）；`Saved/scratch/research/CharMakeManager.cpp`（TW 源码副本：`LoadUserSelectOption` 逐字段读取 `strName/dwData/dwHelperData`，`SetStaticText(Value->strName)` 原样显示）。

## 允许修改

- 新增 `Tools/prepare_char_make_options.py`（只读固定客户端 + 研究区解码器，输出 `Assets/UI/char_make/char_make_options.tsv`）。
- `Tools/creation_data.py`（选项来源改为上面的 TSV；`MODS` 指向研究区重建后的 `extracted/Character`）、`Tools/character_options.py`（仅当需要保持标签来源一致时改路径/列名，不改解析逻辑）。
- `Assets/UI/char_make/char_make_options.tsv`（新）、`Assets/UI/char_make_options.json`、`Assets/UI/CharMakeOptions.csv`、`Assets/UI/character_creation.json`（仅当 `creation_data.py` 重新生成时内容不变）。
- `Source/LingXuJie/Private/Tests/LXJCreationStateTests.cpp`：只改选项标签断言（`双办甜甜` → 固定客户端原标签）。
- `Docs/CREATION-UI-ORIGINAL.md`、`Docs/CREATION-UI-ATLAS.md`、`Docs/CHARACTER-EXTRACTION-CHECKLIST.md`（选项来源/标签事实）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`。

## 禁止

- 不改面板布局/样式/文字 id/滑块/交互逻辑/字体；不改研究区文件（只读）；不关编辑器（数据与 .cpp 改动走编辑器内脚本/Live Coding；如需跑自动化测试 commandlet 才允许按 `editor_restart.py` 规则关闭）；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 Content/Assets 二进制。
- 不把 `dwHelperData`（武器 2/4/3/5/6/7，助手提示 id）写进数据表（表结构未变），只在文档记录；不把未核实的字体/资源路径写成已验证。

## 执行步骤

1. 只读解码 `client/Resource/Client/CharMake_SelectOption.bin`（研究区 `mhfile_codec.decode_record`）：核对 `status=decoded`、`version=20151167 type=42 payload_size=712 base=20150413 aes-256-ecb`、sha256 `9e81996a…`；GBK 文本；每行 `<count>\t<CMID_*>\t` + `<count>` 组 `<label>\t<value>\t<helper>`。
2. 新增 `Tools/prepare_char_make_options.py`：解析 8 组/42 项，打印并在 `Assets/UI/char_make/char_make_options.tsv` 写出 `group\tindex\tlabel\tvalue\thelper`；断言组数与项数（2/8/8/8/8/1/1/6）。
3. 改 `Tools/creation_data.py` 的选项来源为上述 TSV；`py Tools/creation_data.py`（期望 42 项/8 组）→ `py Tools/creation_data.py --check`（期望 `matches`）；`py Tools/build_charmake_table.py` 生成 CSV。
4. 核对 JSON/CSV 与 TSV 的标签逐项一致；只改与固定客户端不同的项。
5. `bash Tools/uepy.sh Tools/build_charmake_table.py` 导入 `/Game/UI/DT_CharMakeOptions`（42 行）。
6. 可选：改 `LXJCreationStateTests.cpp` 断言并用 `RunTests.ps1`（commandlet）确认全绿；若条件不满足，写明未跑。
7. 浮窗 PIE + `SlateInspector` Snapshot 核对默认标签（`侠士 / 啡色短发1 / 鹰眼1 / 剑` 等，发型右箭头 → `晴空长发2`）；截图 `Saved/Screenshots/LXJ503_charmake_option_labels.png`；`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → PASS；停 PIE。
8. 文档同步（ORIGINAL/ATLAS/CHECKLIST）；`log_scan`/`preflight`/`audit_tooling`/`audit_data.py`；结果写 `Docs/NEXT-SESSION.md` 新节 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_char_make_options.py
# 期望：status=decoded version=20151167 type=42 payload=712 base=20150413；
#       8 组 42 项，标签含 啡色短发1 / 晴空长发2 / 鹰眼1 / 双办甜甜1 …；wrote Assets\UI\char_make\char_make_options.tsv
py Tools/creation_data.py --check
# 期望：data matches the models (5 part categories, 8 named option groups)
py Tools/build_charmake_table.py --check
# 期望：table matches the JSON source: 42 row(s) in 8 group(s) (...)
bash Tools/uepy.sh Tools/build_charmake_table.py
# 期望：CHARMAKE: imported /Game/UI/DT_CharMakeOptions from ...\CharMakeOptions.csv (42 row(s), row struct CharMakeOptionRow)
# 浮窗 PIE + SlateInspector：Snapshot 标签 = 侠士 / 啡色短发1 / 鹰眼1 / 剑；点发型右箭头 -> 晴空长发2
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：固定客户端选项表逐项解码与 sha256；项目工具可重复生成 TSV/JSON/CSV；编辑器内 DataTable 导入；浮窗 PIE 真实控件文本核对；面板状态检查；日志与门禁。
- 盲区：TM 源码副本只证明“逐字段读 strName 并原样 SetStaticText”的显示语义（固定 CN2025 可执行受保护，未反汇编确认）；`dwHelperData` 仅记录不进表；字体仍未知；只测 1286×760 浮窗；磁盘模块仍为旧构建（只 Live Coding，除非跑测试 commandlet）；`character_options.py` 的 HairList/FaceList/ANM 源仍不在当前研究区包内（维持 SOURCE_UNAVAILABLE 状态？按实际记录）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（确认 `matches FIXED_PAYLOAD_17`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 544 节；验收：PASS（CharMake_SelectOption.bin 解码 8 组 42 项一致；DT 42 行已导入；浮窗 PIE 显示 `侠士 / 啡色短发1 / 鹰眼1 / 剑`，点发型右箭头 → `晴空长发2`；`CHARMAKE_PANEL: PASS failures=0`；RunTests 23/23 全绿）。
- 偏差与风险：发型/脸型标签按固定客户端带 1 基尾号（旧表擅自去掉）；`dwHelperData` 仅记 TSV；固定 CN2025 显示语义取自 TW 源码副本未反汇编；`character_options.py` 仍 SOURCE_UNAVAILABLE 未改。
- 完整证据：`Docs/NEXT-SESSION.md` 第 544 节 / `Saved/Screenshots/LXJ503_charmake_option_labels.png` / `Assets/UI/char_make/char_make_options.tsv`
