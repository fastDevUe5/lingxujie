# LXJ-723（P4-03）原版客户端 UI 逐元素对齐账本与门禁 — 报告

> 任务卡：`Docs/tasks/LXJ-723-p4-ui-alignment-ledger.md`（状态 `done`）
> 日期：2026-12-30 ｜ 执行：`lead` ｜ 基线：`4cc21da4`（LXJ-722）
> 依据：owner 2026-12-30 校准（当前第一目标 = 复刻跟原作一样的客户端）＋ `AGENTS.md` 硬规则 0e（全类清单 + 每项证据状态 + 机器门禁）。

## 1. 唯一目标复述

为登录流程 5 个面板建立**逐元素对齐账本**（每个源元素一行，带证据状态）并跑通机器门禁：全覆盖、无漏报、源值 ↔ 账本 ↔ C++ 锚点三层闭环、未登记偏差不可 PASS。源冲突与截图推断源**如实登记、不掩盖**。

## 2. 修改 / 新增文件

| 文件 | 性质 | 说明 |
| --- | --- | --- |
| `Tools/original_import/p4_ui_alignment.py` | 新增 | 门禁：自带源清单提取（4 个 layout JSON + `CharMakeNewDlg.decoded.txt` 块解析）、账本覆盖率/状态/锚点校验、源文件与 C++ 文件 sha256 钉住；`--check` / `--strict` / `--self-test` / `--inventory` |
| `Assets/OriginalClient/manifests/p4-ui-alignment.json` | 新增 | 账本：5 面板 100 行；`sources` 每面板钉住源 + C++ 文件 sha256；`status_rules` / `blind_spots` / `summary` |
| `Docs/tasks/LXJ-723-p4-ui-alignment-ledger.md` | 更新 | 状态 `done`、验收块期望输出改为真实格式、新增「结果」节 |
| `Docs/reports/LXJ-723-p4-ui-alignment-ledger.md` | 新增 | 本报告 |
| `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json` | 指针提交 | 由 `Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj723.json` 写入并提交（节号 766） |

**未改**：`Source/**`（无固定源证据的实现偏差，不改行为）、`Tools/audit_original_replica.py`、既有测试、任何 Content 资产。

## 3. 账本与门禁的三层闭环

- **源 → 账本**：`fixed` / `compare` / `text` 必须等于门禁自己从源文件解析出的清单（`build_inventory()`）；`sources[panel]` 钉住该面板源文件与实现 C++ 文件的 sha256，任一文件改动即报 `sha256 mismatch` / `does not pin` / `pins an unexpected file`。
- **账本 → 实现**：几何行必须带 `impl_rect`。`compare=full` 时 4 个数逐项与 `fixed` 一致（容差 1e-6）；`compare=xy` 只比较前两数（x,y）并要求宽高为正——仅允许源文字标签盒（glyph-tight）对实现文本框时使用，且必须写 `size_note` 说明两边尺寸。`anchor.literals` 每条字面量必须真实存在于当前 C++ 文件（归一化空白后子串匹配）；若字面量是带 4+ 个数字参数的调用（`LoginWidgetPlace` / `SelectPlace` / `Place` …），其最后 4 个数字必须等于 `impl_rect`。实现文案 `impl_text` 必须存在于锚点 C++ 文件。
- **状态规则**：`matched` / `reference_conflict` / `screenshot_derived` / `blocked_source` / `omitted_by_original` 的 5 类几何状态都要求 `impl_rect` 存在并与源值一致（`xy` 按上述规则）；`deviation_registered` 例外——可以矩形一致而行为不同，或没有独立放置（如滑条轨道折入 Style），但**必须**同时写 `note` 与 `registered_in`（NEXT-SESSION 节号/裁决号）。`--strict` 额外要求全部 `matched`。
- **面板状态**由行状态按优先级推导：`deviation_registered > blocked_source > reference_conflict > screenshot_derived > omitted_by_original > matched`；账本声明的 `panel.status` 与推导不一致即报错。

## 4. 全类清单（100 行 = 源里每一个元素）

| 面板 | 源类型（证据等级） | 行数 | matched | reference_conflict | screenshot_derived | deviation_registered | 面板状态 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `login_dialog` 登录连接框 | 2026 官方安装 `IDDlg_N3.bin` 解码（owner 授权）→ `Assets/UI/login_ui/login_ui_layout.json`；**同时**存在 CN2025 固定源 `IDDlg.bin` → `Assets/UI/char_login/char_login_layout.json` 冲突 | 15 | 9 | 5 | 0 | 1 | `deviation_registered` |
| `server_list` 服务器列表 | 截图量测 `Assets/UI/login_ui/server_list_layout.json`（`ServerListDlg.bin` 未知加密阻塞） | 14 | 0 | 0 | 14 | 0 | `screenshot_derived` |
| `second_password` 二级密码 | 截图量测 `Assets/UI/login_ui/second_password_layout.json`（`NumberPad.bin` 未知加密阻塞） | 20 | 0 | 0 | 20 | 0 | `screenshot_derived` |
| `char_select` 选择角色 | CN2025 固定源 `Assets/UI/char_select/char_select_layout.json` | 15 | 15 | 0 | 0 | 0 | `matched` |
| `char_make` 创建角色 | CN2025 固定源解码 `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`（+`ui_text_ids.tsv`） | 36 | 32 | 0 | 0 | 4 | `deviation_registered` |
| **合计** | | **100** | **56** | **5** | **34** | **5** | |

面板推导优先级说明：`login_dialog` 同时含 `reference_conflict` 与 `deviation_registered`，取最高级 → `deviation_registered`；`char_make` 4 条偏差 → `deviation_registered`。

源文件 sha256（由账本 `sources` 钉住、门禁每次复核）：

| 面板 | 文件 | sha256 |
| --- | --- | --- |
| login_dialog | `Assets/UI/login_ui/login_ui_layout.json` | `90afdc36aa1ba4814cc43c9f8b8640a5cb73d6c6398e4a1b41ddd10c7c895727` |
| login_dialog / server_list / second_password | `Source/LingXuJie/LXJLoginWidget.cpp` | `37fb4f759c032978e9dea133bc2cd8c1829c93f9815458b3d49385a9ad280c0a` |
| server_list | `Assets/UI/login_ui/server_list_layout.json` | `aef2f019965b358ba69cfe721ffc4ff3e6a036fdafb93b697d75f1193579d6bf` |
| second_password | `Assets/UI/login_ui/second_password_layout.json` | `b94de8e9fff82f59d3dbb6d787524c5b17e0c7d858dfe490ff11715e9a160337` |
| char_select | `Assets/UI/char_select/char_select_layout.json` | `bb92035cc7851d0c916a32a88ddc9ef4eb1ad2c72230d774408d25de3a9f0c92` |
| char_select | `Source/LingXuJie/LXJSelectWidget.cpp` | `e5c70ab86583be39e63cbe6fe8b54b590da622e101820f98ae938ab0e86d9aac` |
| char_make | `Assets/UI/char_make/CharMakeNewDlg.decoded.txt` | `5bee0b5ecc0d68094e9859e6a0222e631a830db36494487b17b94480dc6ef8ea` |
| char_make | `Assets/UI/char_make/ui_text_ids.tsv` | `f6e94a1d228c9dcd27476327ba2a3d25443e2c43f0458356828a6f5d018fb809` |
| char_make | `Source/LingXuJie/LXJCreationWidget.cpp` | `85d8eff3f6b09ba4ab0ba630ca96593baee34b958ad15cecfbba9e59b9fa5a1c` |

## 5. `reference_conflict`（5 行，只登记不改行为，待 owner 裁决）

login_dialog 当前实现采用 owner 授权的 2026 官方安装 `IDDlg_N3.bin` 基线（`Assets/UI/login_ui/login_ui_layout.json`）。CN2025 固定源 `IDDlg.bin`（`Assets/UI/char_login/char_login_layout.json`）给出不同的纵向坐标：

| 元素 | source fixed（N3 / 实现） | CN2025 IDDlg.bin | 备注 |
| --- | --- | --- | --- |
| `dialog.size` | `196,150` | width 197, height 150 | 当前采用 N3 196x150 |
| `label.0`（账号） | `20,32,30,18` | y=42 | N3 y=32 |
| `label.1`（密码） | `20,60,30,18` | y=74 | N3 y=60 |
| `editbox.0` | `58,31,120,21` | y=41 | N3 y=31 |
| `editbox.1` | `58,59,120,21` | y=73 | N3 y=59 |

处置：按任务卡「`reference_conflict` 只登记不改行为（要改先问 owner）」；账本 `fixed` 记录当前基线（N3）值，`note` 写明 CN2025 值。门禁对这类行只核对「账本 `fixed` == 当前基线源」与「实现 == 账本」，不宣称已从 CN2025 固定源对齐。

## 6. `deviation_registered`（5 行，实现与源不一致或不同放置，已登记）

| 面板/元素 | fixed | impl_rect | 偏差说明 | 登记处 |
| --- | --- | --- | --- | --- |
| `login_dialog/button.end`（取消） | `107,114,56,19` | `107,114,56,19` | 几何一致；原版 `MT_ENDBTN` 调 `MT_ExitBtnFunc` 可点击。实现禁用 Cancel（`LXJLoginWidget.cpp` 约 618-620 行）且 `OnCancelClicked` 只记日志。待 owner 裁决（照服务器列表退出 `QuitGame`，或保留） | NEXT-SESSION 766 / LXJ-723 |
| `char_make/block.238`（检测重名） | `185,52,56,19` | `185,52,56,19` | 几何一致；原版 `CMID_OverlapCheck` 是可点击 BTN（`CM_OverlapCheckBtnFunc`）。实现因无服务端重名服务而禁用（`LXJCreationWidget.cpp` 约 942 行） | NEXT-SESSION 766 / LXJ-723 |
| `char_make/block.262`（创建面板取消） | `143,350,56,19` | `143,350,56,19` | 几何一致；原版 `CMID_CharCancel` 关闭对话框。实现按 LXJ-549 既有裁决：留在创建界面 + `ResetSelection()`（`LXJCreationWidget.cpp` 约 687-696 行） | NEXT-SESSION 765 / LXJ-549 |
| `char_make/block.273`（身高滑条底图） | `85,271,107,15` | （无独立放置） | 原版 STATIC 轨道图 `85,271 107x15`；实现把轨道折进 `USlider` 的 Style，用 `GUAGEBAR 95,275 157x12` 放置，不再单独放图 | NEXT-SESSION 766 / LXJ-723 |
| `char_make/block.294`（体型滑条底图） | `85,301,107,15` | （无独立放置） | 同 block.273 | NEXT-SESSION 766 / LXJ-723 |

实现没有第 6 处偏差：除上述 5 行外，所有固定源元素都由 C++ 放置字面量对上（`matched` 56 + `screenshot_derived` 34 的 impl 与参考量测一致）。

## 7. `screenshot_derived`（34 行）与阻塞源

- `server_list`（14 行）：来源 `Assets/UI/login_ui/server_list_layout.json`（从 owner 参考截图 01 像素量测：对话框、标题、表头、4 行服务器、连接/退出按钮）。原版脚本 `ServerListDlg.bin` 未知加密（`unknown_aes_key_version_15042016`，sha `44707b1e…`）未解码——**不能**声称已从固定源验证。
- `second_password`（20 行）：来源 `Assets/UI/login_ui/second_password_layout.json`（从参考截图 04 像素量测：对话框、提示文案、输入框、数字键盘布局）。原版脚本 `NumberPad.bin` 未知加密（sha `2c7f0323…`）。文案「请输入二级密码。」仅来自截图。
- 这两面板的行 `impl_rect` 都已与量测 JSON 一致，但证据等级停留在「截图量测对齐」；门禁状态字段如实写 `screenshot_derived`，`--strict` 会因此拒绝。
- 盲区还包括：截图量测的字体渲染、描边、半透明度、抗锯齿等视觉相似度不在本门禁范围；鼠标/按键行为与流程不在本门禁范围（由 LXJ-722 的 PIE 读回覆盖其断言项）。

## 8. 验收命令与实测输出（2026-12-30 18:19）

```bash
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=56 reference_conflict=5 screenshot_derived=34 blocked_source=0 omitted_by_original=0 deviation_registered=5 strict=not-requested
# PANELS: login_dialog=deviation_registered server_list=screenshot_derived second_password=screenshot_derived char_select=matched char_make=deviation_registered
# rc=0
py Tools/original_import/p4_ui_alignment.py --check --self-test
# 同上两行 + SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
# rc=0
py Tools/original_import/p4_ui_alignment.py --check --strict
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: FAIL errors=44   （44 = 5 reference_conflict + 34 screenshot_derived + 5 deviation_registered，按设计 exit 1）
py Tools/original_import/p4_ui_alignment.py --inventory Saved/scratch/p4_ui_inventory_final.json
# INVENTORY: 100 elements -> Saved/scratch/p4_ui_inventory_final.json
py Tools/preflight.py            # PREFLIGHT: ready
bash Tools/log_scan.sh           # RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh      # RESULT: clean
py Tools/audit_data.py           # skill doc : matches FIXED_PAYLOAD_17；仍 1 条既有研究区输入哈希差异（非本块引入）
py Tools/harvest_skill.py --check # class register is up to date
```

`--self-test` 的 15 个负例（全部被门禁拒绝，退出码 0 仅在全部拒绝时）：`dropped-row`、`extra-row`、`duplicate-row`、`fixed-tamper`、`impl-rect-tamper`、`xy-zero-size`、`missing-literal`、`numeric-anchor-mismatch`、`bad-status`、`deviation-without-note`、`missing-impl-text`、`wrong-text`、`bad-source-sha`、`compare-flag-tamper`、`panel-status-tamper`；另验证 `--strict` 拒绝当前含非 matched 行的真实账本。

## 9. 门禁自身修过的问题（不影响结论，如实记录）

写门禁时自测暴露了三个自身 bug，均已修并复测：

1. `_numeric_call_rect` 的正则原为 `(-?\d+(?:\.\d+)?)f?`，匹配不了 C++ 里的 `15.f` 写法 → `numeric` 锚点一致性检查静默跳过；改为 `(-?\d+(?:\.\d*)?)f?`。
2. relaxed 文本行（源为字形紧贴标签盒、实现为文本框，`compare=xy` + `size_note`）在几何核对时误用了源 `compare=full`，导致 7 条合法行报 `impl_rect != fixed`；改为用有效 compare（`check_compare`）。
3. `--check --self-test` 同时给出时只跑了自测不跑门禁；改为两者都跑、任一失败即非零。

## 10. 盲区与遗留风险

- 不新跑 PIE：运行时读回由 LXJ-722 的 `LOGIN_PANEL` / `SELECT_PANEL` / `CHARMAKE_PANEL` 覆盖，且只覆盖其断言项；本块是静态账本 + 门禁。
- 不判定 CN2025 与 2026 安装两个登录源哪个才是「原版」；`reference_conflict` 5 行待 owner 裁决。
- `ServerListDlg.bin` / `NumberPad.bin` 的未知加密未破解，34 行停留在截图量测；未破前不得宣称为固定源已验证。
- 5 条 `deviation_registered` 中 3 条涉及行为（登录取消按钮、创建检测重名按钮、创建取消 Stay+ResetSelection）与 2 条涉及滑条底图样式折入；都需 owner 裁决或原版固定证据后才能改实现。
- 门禁只核对数字/文案/选中色等账本字段；字体、描边、透明度、悬停/悬停高亮等视觉与交互细节不在内。

## 11. 下一步（next_candidates）

1. `original_client_alignment`：由 owner 裁决 5 条 `reference_conflict`（选 CN2025 还是 2026 安装 IDDlg）与 3 条行为偏差；若研究区能解码 `ServerListDlg.bin` / `NumberPad.bin` 则把 34 行从 `screenshot_derived` 升级为固定源 `matched`；补齐 server_list / second_password 的运行时读回。
2. `p4_runtime_extras`：ESC 键、鼠标悬停等未用 SlateInspector 触发的交互路径与打包 Shipping 副本的运行时读回。
3. `b_needs_owner_observations`：B01–B10 原版运行时观察需 owner 批准，未批准保持 `needs_owner`。
