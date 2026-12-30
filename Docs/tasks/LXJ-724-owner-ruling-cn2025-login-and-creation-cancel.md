# 任务卡：LXJ-724（owner 2026-12-30 裁决落地：登录按 CN2025 固定源 + 三条行为偏差按原版改）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`original_client_alignment`；基线提交：`b9897f56`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写报告与 NEXT-SESSION。

## 唯一目标

按 owner 2026-12-30 对 LXJ-723 账本的裁决执行（原文要点：**版本来源统一以研究区固定源 CN2025 为准；登录界面用 IDDlg.bin 的坐标（N3 y=32/60/31/59 → CN2025 y=42/74/41/73；宽 196 → 197）；2026 已装版仅作参考**；三条行为偏差全部按原版行为改；`ServerListDlg.bin` / `NumberPad.bin` 本轮保持未知/未验证，另开小卡解析）：

1. 登录面板 `Source/LingXuJie/LXJLoginWidget.cpp` 几何字面量改为 CN2025 `IDDlg.bin`（`Assets/UI/char_login/char_login_layout.json`）：对话框 197x150、标题条 197x19、plate 197x150（899）、labels y=42/74、editboxes y=41/73；顶部「游戏官网/账号注册」、保存账号复选框、16+ 徽章仍来自 owner 授权 2026 安装版参考（CN2025 脚本无这些元素），在账本注明来源。
2. 登录「取消」按钮：保持禁用（原版行为，owner 裁决）。账本 `button.end` 由 `deviation_registered` 改 `matched` 并写裁决备注。
3. 创建「检测」重名按钮：保持按无服务端场景禁用（owner 裁决），账本保留 `deviation_registered` 并改备注为 owner 裁决口径。
4. 创建「取消」：改为原版“直接关闭对话框”，不再 `ResetSelection()` 停留。实现：`ULXJFlowSubsystem::CancelCharMake()`（非反射方法，避免 UCLASS 布局变化；内部 `AcceptOfflineFrontendEvent(CreationCancelled, …)` 成功后 `TravelTo(SelectMap())`），`ULXJCreationWidget::OnCancelClicked()` 调用它；`p3_frontend.py` 状态机 `("CharacterCreation","CreationCancelled","None","CharacterSelect","Travel")`、RULE_COUNTS Stay 10/Travel 10、binding `creation.cancel` marker 改 `Flow->CancelCharMake();`；`LXJOfflineFrontendTests.cpp` 同步（Stay 10/Travel 10 断言、FirstRunPath 取消后回选角+可再次创建）；`Tools/char_cancel_prefill_evidence.py` 同步为裁决后口径。
5. 重新生成 P3 前端计划/账本与 P4 UI 对齐账本（`Saved/scratch/build_p4_ui_ledger.py` 更新绑定），门禁 PASS；新开小卡 LXJ-725 调研 `ServerListDlg.bin` / `NumberPad.bin`（能解就解，不能解标 `blocked` 并保留 34 行 `screenshot_derived`）。

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`、`LXJFlowSubsystem.h`、`LXJFlowSubsystem.cpp`、`LXJCreationWidget.cpp`、`Source/LingXuJie/Private/Tests/LXJOfflineFrontendTests.cpp`；
- `Tools/original_import/p3_frontend.py`、`Tools/original_import/p4_ui_alignment.py`、`Tools/char_cancel_prefill_evidence.py`；
- `Assets/OriginalClient/manifests/p3-frontend-*.json`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`（由工具重生）；
- `Docs/tasks/LXJ-724-*.md`、`Docs/tasks/LXJ-725-*.md`、`Docs/reports/LXJ-724-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`；
- `Saved/scratch/`、`Saved/AgentScratch/`、`Saved/Screenshots/`（临时脚本与证据，不入库）。

## 禁止

- 不改 `ServerListDlg.bin` / `NumberPad.bin` 相关的 34 行 `screenshot_derived` 为已验证；不宣称固定源已对齐。
- 不联网、不运行原客户端、不运行启动器、不接触原版安装目录/存档；不改美术/资产基线；不动 `Tools/audit_original_replica.py` 既有阈值/负例；不删既有测试。
- 不擅自关闭编辑器；C++ 走 Live Coding（`Tools/live_compile.ps1`），只有类布局变化才允许重启且走 `Tools/editor_restart.py`。
- 不把 `screenshot_derived` 写成 `matched`；不把未验证写成已验证。

## 执行步骤

1. 写本卡、`current.json` 改 `status: in_progress` + `next_task`；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. 改登录面板几何字面量与注释（CN2025 口径）；改创建取消（FlowSubsystem + CreationWidget）；改测试与 p3_frontend.py；改 char_cancel_prefill_evidence.py；改 p4_ui_alignment.py（登录面板源改为 CN2025 为基线 + 2026 参考仅补 extras）与账本生成器。
3. 编译：`powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` 期望 `Live coding succeeded`；跑 `Tools/RunTests.ps1` 全绿。
4. 重生 `py Tools/original_import/p3_frontend.py --assemble` → `--check` → `--self-test`；重生 P4 账本（`py Saved/scratch/build_p4_ui_ledger.py` 或 `py Tools/original_import/p4_ui_alignment.py --write`）→ `--check` → `--check --self-test`。
5. 新开 LXJ-725 小卡（研究区查 `ServerListDlg.bin`/`NumberPad.bin` 密钥/格式，能解就解，不能解写 blocked + 证据）；更新报告、NEXT-SESSION 新节、`py Tools/handoff.py --spec ...`。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# Live coding succeeded
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=63 reference_conflict=0 screenshot_derived=34 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested
py Tools/original_import/p4_ui_alignment.py --check --self-test
# SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
py Tools/original_import/p3_frontend.py --check
# ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/preflight.py
# PREFLIGHT: ready
```

说明：行状态期望：`login_dialog` = 全部 matched（5 条原 `reference_conflict` 改按 CN2025、`button.end` 按裁决改 matched）；`char_make` = 3 条 `deviation_registered`（检测按钮禁用按 owner 裁决、两个滑轨底图折入 Style）；34 条 `screenshot_derived` 不变。`--check --strict` 仍按设计 exit 1（37 行非 matched = 34 + 3）。`py Tools/preflight.py` 之外收尾还要 `bash Tools/log_scan.sh` 期望 `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`、`bash Tools/audit_tooling.sh` 期望 `RESULT: clean`。

## 覆盖范围与盲区

- 覆盖：登录面板 15 行逐元素值（CN2025）、`button.end`/`block.238`/`block.262` 状态与备注、创建取消的状态机行与绑定锚点、FirstRunPath 测试、P3/P4 两个门禁与自测、PIE 面板日志（若重新读取）。
- 盲区：不重跑全量 PIE 运行时读回（沿用 LXJ-722 证据并复跑 `login_panel_check` 可选）；不验证 `ServerListDlg.bin`/`NumberPad.bin`；不覆盖原版 CMID_CharCancel 的真实引擎实现（依据 owner 裁决与原版按钮契约记录）；不覆盖美术/字体渲染相似度。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值、不删测试、不把 `screenshot_derived` 写成已验证。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果

- 完成：登录面板几何按 CN2025 `IDDlg.bin` 对齐；创建取消改为 `ULXJFlowSubsystem::CancelCharMake()` → `CreationCancelled` Travel 回选角；测试 185 passed / 0 failed；P3/P4 账本重生。
- 验收：p4 `--check --self-test` → `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=63 ... screenshot_derived=34 ... deviation_registered=3` + `SELF-TEST: PASS (15 negative cases)`；p3 `--check` → `PASS states=7 events=17 transitions=24 ... ui_bindings=24`；`char_cancel_prefill_evidence` → `PASS ... verdict=owner_ruling_2026-12-30`；`PREFLIGHT: ready`；`log_scan`: 0；`audit_tooling`: clean。
- 偏差/风险：34 行 `ServerListDlg.bin`/`NumberPad.bin` 保持 `screenshot_derived`（未宣称固定源已对齐）；未重跑 PIE 运行时读回；`char_make` 3 行 `deviation_registered` 不变。
- 证据：报告 `Docs/reports/LXJ-724-owner-ruling-cn2025-login-and-creation-cancel.md`；NEXT-SESSION 第 767 节。
- 下一步：LXJ-725 小卡解析 `ServerListDlg.bin`/`NumberPad.bin`（研究区 `mhfile_codec` 已可解，初读值与现量测有差异）。
