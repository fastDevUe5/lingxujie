# LXJ-728 登录布局生成器回写 LXJ-727 字段（font / 三态色）

- 任务卡：`Docs/tasks/LXJ-728-login-layout-generator-fields.md`
- 基线提交：`917afdd7`（开卡）；工作提交与验收见文末 / `Docs/workflow/current.json`
- 结论：两份生成器（`Tools/prepare_login_ui.py`、`Tools/prepare_login_ui_n3.py`）现在从固定源脚本解析 `#FONTIDX` 与 `#BTNTEXT` 全 9 数，写出 `font` / `font_px` / `font_pt` / `text_color_three_state`（N3 的 checkbox 为 `text_font` / `text_font_px` / `text_font_pt`）；重新生成两份布局 JSON 与磁盘文件逐字节一致，LXJ-727 手改字段不再被重建冲掉。

## 1. CN2025 生成器（`Tools/prepare_login_ui.py`，固定源 `Assets/UI/char_login/IDDlg.decoded.txt`）

- 常量：`FONT_PX = {0: 11, 2: 14}`、`RENDER_DPI = 96`（`FONT0 lfHeight -11`、`FONT2 lfHeight -14`；换算 `pt = px * 72 / 96`，依据 `SlateFontInfo.h:15` `RenderDPI = 96` 与 `FontCacheFreeType.cpp:119-135` `ComputeFontPixelSize`：`((FixedFontSize * RenderDPI) + 36) / 72`）。
- `font_fields(body)`：用 `#FONTIDX\s+(\d+)` 解析，缺省 0（脚本未写 `#FONTIDX` 的元素 = 默认 FONT0）；未登记的索引直接 `SystemExit("unregistered #FONTIDX %d")`，不猜。
- `three_state_color(values)`：`#BTNTEXT` 要求 9 个数（normal RGB / over RGB / press RGB），否则 `SystemExit("#BTNTEXT expects 9 color values")`；现有 `text_color`（前 3 数）保留，新增 `text_color_three_state`。
- statics：在 `align` 之后写 `font`/`font_px`/`font_pt`；editboxes：在 `text_color` 之后、`secret` 之前写 font 三字段；buttons：`text_color` 后写 `text_color_three_state`，随后 font 三字段，再接 `normal`/`over`/`press`。
- 验收：`py Tools/prepare_login_ui.py --check` → `CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)`（字节一致）。

## 2. N3 生成器（`Tools/prepare_login_ui_n3.py`，参考源 `Assets/UI/login_ui/IDDlg_N3.decoded.txt`）

- 常量：`FONT_PX = {0: 11, 2: 14}`、`RENDER_DPI = 96`；`TOP_BUTTON_THREE_STATE = [[225,225,225],[255,255,255],[255,255,50]]`；`BOTTOM_BUTTON_CN2025_THREE_STATE = [[225,225,225],[255,255,255],[255,255,255]]`；`N3_BOTTOM_BUTTON_RAW_THREE_STATE = [[225,225,225],[255,255,150],[255,255,0]]`。
- `font_fields(index)`：同 CN 换算（未登记索引 `SystemExit("unregistered #FONTIDX %d")`）。
- `button_three_state(script_text, button_id)`：在 `$BTN { ... #ID <id> ... }` 块里取 `#BTNTEXT` 全 9 数并切成三态三组；缺块/缺 `#BTNTEXT`/不是 9 数都 `SystemExit`。
- `build()` 断言：顶部 `MT_BTN_SITE` / `MT_BTN_REGIST` 的三态必须等于 `TOP_BUTTON_THREE_STATE`（否则 `N3 top button #BTNTEXT changed`）；底部 `MT_OKBTN` / `MT_ENDBTN` 的原始三态必须等于 `N3_BOTTOM_BUTTON_RAW_THREE_STATE`（否则 `N3 bottom button #BTNTEXT changed`），而写进布局 JSON 的仍是 `BOTTOM_BUTTON_CN2025_THREE_STATE`——按 owner 裁决 LXJ-724，N3 与 CN2025 冲突时固定源 CN2025 优先，同时保留对 N3 原始冲突值的断言防静默漂移。
- 布局字典按磁盘 JSON 当前键序补字段：`title` → `point, text_id, font, font_px, font_pt`；`labels` → `point, text_id, font, font_px, font_pt`；`editboxes[0]` → `id, point, rect, font, font_px, font_pt`；`editboxes[1]` → `id, point, rect, secret, font, font_px, font_pt`；`bottom_buttons` → `…, press, font, font_px, font_pt, text_color_three_state`；`top_buttons` → `…, text_xy, text_color, font, font_px, font_pt, text_color_three_state`；`checkbox` 末尾加 `text_font: 0, text_font_px: 11, text_font_pt: 8.25`。
- 验收：`py Tools/prepare_login_ui_n3.py --check` → `LOGIN_UI_N3_PREPARE: PASS (IDDlg_N3 196x150 labels y32/60 edit y31/59 top-buttons 2 (游戏官网/账号注册) checkbox 16x16 @(24,86) text 1698 保存账号; T_LoginCheckbox 18x36; T_AgeBadge 94x119)`（控制台中文按 GBK 显示为乱码，仅终端编码，文件内容为 UTF-8 且字节一致）。

## 3. 验收证据

| 命令 | 期望 | 实测 |
| --- | --- | --- |
| `py Tools/prepare_login_ui.py --check` | `CHAR_LOGIN_UI_PREPARE: PASS (...)` | 19:38–19:39 运行：`PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)` |
| `py Tools/prepare_login_ui_n3.py --check` | `LOGIN_UI_N3_PREPARE: PASS (...)` | 19:38–19:39 运行：`PASS (...)` |
| `py Tools/prepare_login_ui.py && py Tools/prepare_login_ui_n3.py` 后 `git status --porcelain` | 只有两个工具脚本改动 | 重跑后 `git status --porcelain` 输出 ` M Tools/prepare_login_ui.py` 与 ` M Tools/prepare_login_ui_n3.py`；两份布局 JSON/TXT/PNG 无变化，随后 `--check` 仍 PASS |
| `py Tools/original_import/p4_ui_alignment.py --check` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS ...` | `PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3`；`login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean` |
| `bash Tools/log_scan.sh` | `RESULT: 0` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（19:39:04） |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready` |

## 4. 覆盖范围与盲区

- 覆盖：两份布局 JSON 的 `font` / `font_px` / `font_pt` / `text_color_three_state`（N3 checkbox 的 `text_font*`）现在全部可由固定源脚本复算，且 `--check` 字节比对 PASS；不带 `--check` 重跑不产生任何 JSON diff。
- 盲区：① 生成器只覆盖这两份 JSON，`login_ui_layout.json` 的 `owner_shot_measurement` / `badge` / `files` 仍是脚本常量；② `#TEXTXY` / `#SHADOW` / 字体族 `2002_EYA.ttf` 仍是 LXJ-727 申报的盲区，本卡未处理；③ 脚本不校验 C++ 是否读取这些字段——由 LXJ-727 的 `RunPanelCheck` 在 C++ 侧钉住；④ 本卡未改 C++、未编译、未开 PIE（卡边界）。
