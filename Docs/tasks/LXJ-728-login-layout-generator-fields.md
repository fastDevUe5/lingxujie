# 任务卡：LXJ-728（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`917afdd7`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把 LXJ-727 手改进两份布局 JSON（`Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`）的字段回写进生成器，重建不再回退：

① `Tools/prepare_login_ui.py`（CN2025 固定源 `IDDlg.bin`）：
- 解析每个元素的 `#FONTIDX`（缺省 0）→ 按研究区 `cWindowManager.cpp` Init 的 FONT0 = lfHeight -11、FONT2 = lfHeight -14 换算 `font_px`；`font_pt = font_px * 72 / 96`（Slate `RenderDPI=96`，`FontCacheFreeType.cpp:119-135`）。
- 标题 `font:2 / font_px:14 / font_pt:10.5`；labels、editboxes、buttons 各 `font:0 / font_px:11 / font_pt:8.25`。
- 按钮解析 `#BTNTEXT` 全 9 数 → 现有 `text_color`（前 3 数）之外写 `text_color_three_state: [[normal],[over],[press]]`。
- 输出 JSON 键序与当前文件逐字节一致（`--check` 的字节比对要 PASS，不能只靠语义相等）。

② `Tools/prepare_login_ui_n3.py`（N3 参考源 `IDDlg_N3.bin`）：
- title / labels / editboxes / bottom_buttons / top_buttons / checkbox（`text_font` / `text_font_px` / `text_font_pt`）补齐 font 字段。
- 顶部两按钮三态色从 N3 脚本 `#BTNTEXT 1198/1199` 解析：normal (225,225,225) / over (255,255,255) / press (255,255,50)。
- 底部按钮（MT_OKBTN / MT_ENDBTN）三态色按 owner 裁决 LXJ-724 取 CN2025 固定值 [[225,225,225],[255,255,255],[255,255,255]]，并断言 N3 脚本里与之冲突的原始值（`225 225 225 255 255 150 255 255 0`）存在，防止静默漂移。
- 只改脚本；输出 JSON 必须与当前磁盘文件逐字节一致（sha256 不变），因此不改 `p4-ui-alignment.json`。

③ 验收：两份 `--check` 都 PASS；重新生成（不带 `--check`）后 `git diff` 为空；`p4_ui_alignment.py --check` PASS；`audit_tooling.sh` `RESULT: clean`；`log_scan.sh` `RESULT: 0`；`preflight.py` `PREFLIGHT: ready`。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 770 节（最新）
- `Docs/reports/LXJ-727-login-text-attributes.md`（字号/三态色/对齐的固定源结论与换算出处）
- `Tools/prepare_login_ui.py`、`Tools/prepare_login_ui_n3.py`
- `Assets/UI/char_login/IDDlg.decoded.txt`、`Assets/UI/login_ui/IDDlg_N3.decoded.txt`
- `Assets/UI/char_login/char_login_layout.json`、`Assets/UI/login_ui/login_ui_layout.json`

## 允许修改

- `Tools/prepare_login_ui.py`、`Tools/prepare_login_ui_n3.py`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/reports/LXJ-728-*.md`、本卡

## 禁止

- 不改 `Source/LingXuJie/LXJLoginWidget.cpp`、不改两份布局 JSON 的内容（字节必须一致）、不改 `p4-ui-alignment.json`。
- 不改坐标/atlas/文本基线；不处理 `#TEXTXY`/`#SHADOW`/字体族（LXJ-727 已申报盲区，另卡）。
- 不重启编辑器、不编译 C++、不开 PIE（本卡只动 Python 工具）。
- 不扩大任务；同一问题两轮没有新证据就停；不动人的文件。

## 执行步骤

1. `Tools/prepare_login_ui.py`：加 `FONT_PX = {0: 11, 2: 14}` 与 `font_fields(body)`（`#FONTIDX` 缺省 0；未登记的索引直接报错，不猜）；statics 在 `align` 后、editboxes 在 `text_color` 后（`secret` 前）、buttons 在 `text_color` 后写 font 字段；buttons 的 `#BTNTEXT` 要求 9 个数并写 `text_color_three_state`。
2. `Tools/prepare_login_ui_n3.py`：在 `build()` 里解析各按钮 `#BTNTEXT`；按当前 JSON 键序补 font 字段与三态色；断言 N3 底部按钮冲突原值存在；`checkbox` 补 `text_font/text_font_px/text_font_pt`。
3. 跑 `py Tools/prepare_login_ui.py --check` 与 `py Tools/prepare_login_ui_n3.py --check`；必要时带输出诊断逐字段对齐键序，直到 PASS。
4. 不带 `--check` 重跑两个生成器，确认 `git status` 只有两个工具脚本改动（JSON/TXT/PNG 无变化）。
5. 全量门禁 + 报告 `Docs/reports/LXJ-728-login-layout-generator-fields.md` + 卡末结果 + NEXT-SESSION 新节（第 771 节）+ `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_login_ui.py --check
# CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)
py Tools/prepare_login_ui_n3.py --check
# LOGIN_UI_N3_PREPARE: PASS (...)
py Tools/prepare_login_ui.py && py Tools/prepare_login_ui_n3.py
# 两个 PASS；随后 git status --porcelain 只剩 Tools/prepare_login_ui*.py
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 ... deviation_registered=3
bash Tools/audit_tooling.sh
# RESULT: clean
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：两份布局 JSON 的全部 font / font_px / font_pt / text_color_three_state（含 `text_font*`）字段由固定源脚本可复算；生成器 `--check` 字节比对通过；重跑不产生 diff。
- 盲区：生成器只覆盖这两份 JSON；`login_ui_layout.json` 的 `owner_shot_measurement` / `badge` / `files` 仍是脚本常量；`#TEXTXY`、`#SHADOW`、字体族 2002_EYA.ttf 不在本卡；脚本不校验 C++ 是否读取这些字段（LXJ-727 的 RunPanelCheck 已在 C++ 侧钉住）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删字段或改 JSON 迁就脚本掩盖漂移。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（未提交的交接不算完成）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 工作提交见 `Docs/workflow/current.json` 的 `last_completed.commit`；改动仅 `Tools/prepare_login_ui.py`、`Tools/prepare_login_ui_n3.py`（+报告/卡/指针），两份布局 JSON 字节不变。
- 验收：`CHAR_LOGIN_UI_PREPARE: PASS`、`LOGIN_UI_N3_PREPARE: PASS`；重跑两生成器后 `git status --porcelain` 只剩这两个 `M`；`ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS … deviation_registered=3`；`audit_tooling.sh` RESULT clean；`log_scan.sh` RESULT 0；`PREFLIGHT: ready`。
- 偏差与风险：N3 底部按钮三态取 CN2025 固定值（owner 裁决 LXJ-724），脚本仍断言 N3 原始冲突值存在；`#TEXTXY`/`#SHADOW`/字体族与 C++ 读取校验不在本卡。
- 证据与盲区详见 `Docs/reports/LXJ-728-login-layout-generator-fields.md`，NEXT-SESSION 第 771 节。
