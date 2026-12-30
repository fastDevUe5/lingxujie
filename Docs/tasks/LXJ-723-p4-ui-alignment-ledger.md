# 任务卡：LXJ-723（P4-03 原版客户端登录/选角/创建面板逐元素对齐账本与门禁）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`original_client_alignment`；基线提交：`4cc21da4`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写报告与 NEXT-SESSION。

## 唯一目标

按 owner 2026-12-30 校准（当前第一目标 = 复刻跟原作一样的客户端）与 `AGENTS.md` 硬规则 0e（全类清单 + 每项证据状态 + 机器门禁），为登录流程的 5 个面板建立**逐元素对齐账本**并跑通机器门禁：

1. `login_dialog`（当前基线：owner 授权的 2026 官方安装 `IDDlg_N3.bin` → `Assets/UI/login_ui/login_ui_layout.json`；同时登记与 CN2025 固定源 `IDDlg.bin` → `Assets/UI/char_login/char_login_layout.json` 的冲突，**不改当前基线**）；
2. `second_password`（截图推断源 `Assets/UI/login_ui/second_password_layout.json`，`NumberPad.bin` 未知加密阻塞）；
3. `server_list`（截图推断源 `Assets/UI/login_ui/server_list_layout.json`，`ServerListDlg.bin` 未知加密阻塞）；
4. `char_select`（CN2025 固定源 `Assets/UI/char_select/char_select_layout.json`）；
5. `char_make`（CN2025 固定源解码 `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`）。

每个源元素在账本里一行，带证据状态：`matched`（固定源矩形/文字 == 账本值，且账本 `impl.literal` 锚点字符串真实存在于当前 C++ 文件）、`reference_conflict`（两个源互相矛盾，待 owner 裁决）、`screenshot_derived`（参考源本身是截图量测）、`blocked_source`（脚本未知加密，只有截图）、`omitted_by_original`（源码里被注释/隐藏）、`deviation_registered`（实现不一致且已登记，必须写原因）。门禁：全覆盖、无误报（源值 ↔ 账本 ↔ 实现锚点）、无未登记偏差才 PASS。

## 允许修改

- 新增 `Tools/original_import/p4_ui_alignment.py`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`；
- 若对账发现**有固定源证据的实现偏差**：改 `Source/LingXuJie/LXJLoginWidget.cpp`、`LXJSelectWidget.cpp`、`LXJCreationWidget.cpp` 中对应字面量（按官方途径 Live Coding 编译，随后重跑既有 PIE 面板检查）；
- `Docs/tasks/LXJ-723-*.md`、`Docs/reports/LXJ-723-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、`Docs/sessions/`（若需分卷）；
- `Saved/scratch/`、`Saved/AgentScratch/`、`Saved/Screenshots/`（临时脚本与证据，不入库）。

## 禁止

- 不联网、不运行原客户端、不接触原版安装目录/存档。
- 不改当前 UI 布局/美术基线去“对齐”截图推断值；`reference_conflict` 只登记不改行为（要改先问 owner）。
- 不改 `Tools/audit_original_replica.py` 既有阈值/负例；不删既有测试；不批量保存资产；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 不把 `screenshot_derived` / `blocked_source` 写成已从固定源验证。
- 同一问题两轮没有新证据就停。

## 执行步骤

1. 写本卡、把 `Docs/workflow/current.json` 改成 `status: in_progress` + `next_task` 指向本卡；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. 写 `Tools/original_import/p4_ui_alignment.py`：自带源清单提取器（4 个 layout JSON 的逐键结构 + `CharMakeNewDlg.decoded.txt` 的块解析）、账本 schema/覆盖率校验、源值 ↔ 账本 ↔ C++ 锚点三层核对、sha256 钉住源文件；支持 `--check`、`--strict`、`--self-test`（负例：源漂移/缺行/锚点不在 C++/状态非法/未登记偏差），输出 `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: ...`。
3. 逐面板写账本 `Assets/OriginalClient/manifests/p4-ui-alignment.json`（每个源元素一行 + 状态 + 锚点 + 备注；`reference_conflict` 单列）。
4. 跑门禁；对 PASS 不了的项逐条查证：真偏差（有固定源证据）→ 改实现字面量并复验；源冲突/截图推断 → 登记不掩盖。给 `p4_ui_alignment.py` 建负例自测并跑 PASS。
5. 收尾：`py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`；报告 + NEXT-SESSION 新节 + 一条命令交接（`py Tools/handoff.py --spec ...`）。

## 验收命令与期望

```bash
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=56 reference_conflict=5 screenshot_derived=34 blocked_source=0 omitted_by_original=0 deviation_registered=5 strict=not-requested
py Tools/original_import/p4_ui_alignment.py --check --self-test
# SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
py Tools/preflight.py
# PREFLIGHT: ready
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh
# RESULT: clean
```

说明：`--check --strict` 当前按设计返回 exit 1（44 行非 matched = 5 `reference_conflict` + 34 `screenshot_derived` + 5 `deviation_registered`，即全部未从固定源对齐到实现的行）；等源冲突裁决/截图源可解码/偏差被裁决后才会转 PASS。`--check --self-test` 同时跑门禁与 15 个负例。

若改了 C++ 字面量，追加：

```bash
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# Live coding succeeded
```

## 覆盖范围与盲区

- 覆盖：5 个面板由源 JSON/解码脚本给出的矩形、文字/文案 id、按钮文案与选中色；账本 ↔ 源 ↔ C++ 放置字面量的静态闭环；源/账本文件 sha256 漂移检测；负例自测。
- 盲区：不新跑 PIE（运行时读回由 LXJ-722 的 `LOGIN_PANEL`/`SELECT_PANEL`/`CHARMAKE_PANEL` 覆盖，且只覆盖其断言项）；不覆盖截图量测类的视觉相似度（字体渲染、描边、半透明度）；不覆盖 `ServerListDlg.bin`/`NumberPad.bin` 未知密钥的解码；不覆盖鼠标/按键行为与流程；不判定选择哪一个冲突源对。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改阈值、删测试或走非官方绕路掩盖；不得把 `blocked_source`/`reference_conflict` 宣称为已验证。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果

- 提交：见 `git log --grep LXJ-723`（工作提交 = 门禁 + 账本 + 报告 + 本卡；指针提交 = `handoff.py` 写 NEXT-SESSION 766 与 `Docs/workflow/current.json`）。
- 门禁：`ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=56 reference_conflict=5 screenshot_derived=34 blocked_source=0 omitted_by_original=0 deviation_registered=5`；`--check --self-test` 15 负例全拒；`preflight` ready、`log_scan` RESULT: 0、`audit_tooling` clean、`audit_data` skill doc matches（1 条既有研究区输入哈希差异）。
- 偏差与风险：5 条 `deviation_registered`（登录取消按钮禁用、创建检测按钮禁用、创建取消 Stay+ResetSelection 按 LXJ-549、两个滑条轨道图折入 Slider Style）；5 条登录面板 `reference_conflict`（CN2025 与 owner 授权的 2026 安装 IDDlg_N3，当前采用 N3）；选服/二级密码 34 条为截图量测（ServerListDlg.bin/NumberPad.bin 未知加密）。
- 证据全文：`Docs/reports/LXJ-723-p4-ui-alignment-ledger.md`；NEXT-SESSION 第 766 节。
