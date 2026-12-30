# 任务卡：LXJ-718（p3_offline_frontend）

> owner：`DeepSeek Harness (lead)`；执行级别：`L2 核心`
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对；完成提交时卡可先改 `done`，指针提交随后把 `current.json` 改 `done`）。
> scope：`p3_offline_frontend`；基线提交：`91cb0e1e`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。卡正文控制在约 1 页，引用细节用「先读」指向。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

按 `Docs/plans/original-client-replica-plan.md` §7（P3-01）建立**离线前端状态机**（纯 C++ 状态/事件/事实/转换表，7 状态 17 事件 24 转换），接入 `ULXJFlowSubsystem` 作为门控、把登录/选角/创建三个 UMG 面板变成机器事件的触发者（移除旧的 Canvas HUD 与 Enter/Escape 轮询路由），用自动化测试验证全部 24 条转换与拒绝路径，并提供 `Tools/original_import/p3_frontend.py` 的计划/账本/schema/审计/负例自测，输出一条可复现的 PASS 行；B01–B10 与未证语义保持 needs_owner/deferred，不联网、不运行原客户端。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读，不通读历史）
- `Docs/plans/original-client-replica-plan.md` §7（行 300-355）与 `Docs/recon/b-needs-owner.json`
- `Docs/recon/ui-tree-contracts.json`（A11 holdout：H-UI-EVENTS/H-UI-LAYER/H-UI-CLIP 等保持未证）
- `Docs/tasks/TEMPLATE.md`、`Docs/tasks/LXJ-716-p2-ui-panel-sample.md`、`Docs/tasks/LXJ-717-p2-stage-gate.md`
- `Source/LingXuJie/LXJFlowSubsystem.h/.cpp`、`LXJFrontEndModes.cpp`、`LXJLoginWidget.cpp`、`LXJSelectWidget.cpp`、`LXJCreationWidget.cpp`、`LXJGameMode.cpp`
- `Tools/original_import/p2_character.py`（helpers：`read_json/validate_schema/sha256_file`）、`Tools/original_import/p2_ui.py`（`--assemble/--check/--self-test` 模式）
- `Assets/UI/login_ui/{login_ui,server_list,second_password}_layout.json`、`Assets/UI/char_select/char_select_layout.json`

## 允许修改

- `Source/LingXuJie/LXJOfflineFrontend.h`、`Source/LingXuJie/LXJOfflineFrontend.cpp`（新增，非反射纯 C++）
- `Source/LingXuJie/LXJFlowSubsystem.h`、`Source/LingXuJie/LXJFlowSubsystem.cpp`
- `Source/LingXuJie/LXJLoginWidget.cpp`、`LXJSelectWidget.cpp`、`LXJCreationWidget.cpp`、`LXJGameMode.cpp`、`LXJFrontEndModes.cpp`
- 删除 `Source/LingXuJie/LXJLoginHUD.h`、`Source/LingXuJie/LXJLoginHUD.cpp`（旧 Canvas HUD，仅被 `LXJFrontEndModes.cpp` include）
- `Source/LingXuJie/Private/Tests/LXJOfflineFrontendTests.cpp`（新增自动化测试）
- `Tools/original_import/p3_frontend.py`（新增）
- `Assets/OriginalClient/manifests/p3-frontend-plan.json`、`p3-frontend-plan.schema.json`、`p3-frontend-ledger.json`、`p3-frontend-ledger.schema.json`（新增）
- `Saved/OriginalClient/p3-01/*`（证据，不入库）、`Docs/reports/LXJ-718-p3-offline-frontend-report.md`、本卡、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（handoff.py 写入）

## 禁止

- 不修改 P1/P2 资产、账本、schema、地图、`Content/`、`Assets/`、既有子门（`Tools/original_import/p2_*.py`、`Tools/audit_original_replica.py`）；不导入/保存任何 `.uasset`。
- 不把 A11（UI 树/层级/裁剪/事件派发）或任何 holdout 升级为 verified；H-UI-EVENTS 等保持 holdout。证据等级只用 `offline_adaptation` 并绑定离线适配标识。
- B01–B10 保持 `needs_owner`/deferred、`runtime_admitted=false`；不联网、不运行原客户端/官方服、不加网络模块或 HTTP/socket 调用。
- 不自造字体/控件/美术替代；不改端口/窗口布局；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）；本次关编辑器的编译由 owner 明确批准（「可以，关编辑器跑 UBT 再重开」）。
- 不扩大任务；同一问题两轮没有新证据就停。
- 批量资产：本卡不做任何批量资产导入/保存。

## 执行步骤

1. `current.json` 改 `in_progress` + `next_task` 指向本卡、`phase=P3`。
2. 新增 `LXJOfflineFrontend.h/.cpp`：`ELXJOfflineFrontendState`（Boot/ServerList/LoginDialog/SecondPassword/CharacterCreation/CharacterSelect/World）、`ELXJOfflineFrontendEvent`（17 个）、`FLXJOfflineFrontendFacts`、转换表 `LXJOfflineFrontendTransitions()`（24 条，含守卫/规则/证据等级）与 `EvaluateLXJOfflineFrontend()`；非法转换不改状态并返回拒绝原因。纯 C++ 非 UCLASS/USTRUCT/UENUM，不需要 UHT 反射。
3. `ULXJFlowSubsystem` 增加非反射状态/版本与 `NotifyOfflineFrontend()`；`BeginLogin/StartCharMake/ContinueAfterLogin/CommitCharacter/EnterWorld/SelectCharacter/DeleteSelectedCharacter` 先过机器门控再执行原逻辑，拒绝时记 `[LingXuJie] FRONTEND:` 日志；事件/状态日志格式 `[LingXuJie] FRONTEND: state=<From> event=<Event> -> <To> accepted rule=<Rule> evidence=offline_adaptation caller=<Caller> revision=<N>`。
4. 三个 UMG 面板与 GameMode：按钮回调通知对应事件（`LoginSubmitted/ServerSelected/ServerConnectRequested/SecondPasswordConfirmed/SecondPasswordClosed/CreateRequested/CharacterSelected/DeleteRequested/DeleteConfirmed/WorldEnterRequested/LogoutRequested/CharacterCommitted/CreationCancelled`）；NativeConstruct 通知 `LoginSceneReady/SelectSceneReady/CharMakeSceneReady`；`ALXJGameMode::BeginPlay` 通知 `WorldSceneReady`。删除 `LXJLoginHUD.*` 与 `LXJFrontEndModes.cpp` 中 `GSelectEnterHeld/GSelectEscapeHeld/GLoginEnterHeld` 及 Tick 里的 Enter/Escape 轮询（官方路径：UMG 面板 + Enhanced Input；不改创建场景既有 Enhanced Input 绑定）。
5. 新增 `LXJOfflineFrontendTests.cpp`（Automation `LingXuJie.OfflineFrontend.*`）：覆盖 7 状态 × 24 转换的合法路径、守卫失败拒绝、非法事件拒绝、日志/版本不误增、FlowSubsystem 门控顺序（拒绝时原逻辑不执行）。
6. 按 owner 批准：`py Tools/editor_restart.py --action close --reason "LXJ-718 class layout change build" --owner-approved` → `bash Tools/build_all.sh --skip-level`（UBT）→ 重启编辑器（`py Tools/editor_restart.py --action restart --reason "LXJ-718 compile done reopen" --owner-approved`）→ `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1`；再跑 `powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1` 与 MCP 截图/PIE 验证（若能运行）。
7. 新增 `Tools/original_import/p3_frontend.py` → `--assemble` 写 plan/ledger（对 C++ 源码、widget 源码、UI layout JSON、`Docs/recon/b-needs-owner.json`、Build.cs、测试日志做磁盘核对）；`--check` 与 `--self-test`；证据写 `Saved/OriginalClient/p3-01/`。
8. 写报告与任务卡结果、handoff 提交。

## 验收命令与期望

```bash
py Tools/original_import/p3_frontend.py --assemble
# 期望：P3 FRONTEND ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p3-frontend-ledger.json states=7 events=17 transitions=24 ui_bindings=24
py Tools/original_import/p3_frontend.py --check
# 期望：ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/original_import/p3_frontend.py --self-test
# 期望：ORIGINAL_REPLICA_P3_FRONTEND: SELF-TEST 20 false promotions rejected
powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
# 期望：ALL TESTS PASSED（含 LingXuJie.OfflineFrontend.* 新增测试，通过数比基线多）
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/log_scan.sh
# 期望：RESULT: 0
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：`p3_frontend.py --check` 对磁盘上的 C++ 源码/控件源码/UI layout JSON/B 台账/Build.cs/测试日志做 fail-closed 核对；自动化测试在 `UnrealEditor-Cmd` 下真实执行状态机与 Flow 门控；`RunTests.ps1` 全量通过。
- 盲区：不证明 A11 运行时层级/事件派发/裁剪/字体映射（holdout 不变）；不证明原版网络协议或登录服务语义（离线适配，非原版）；不运行原客户端；P3 阶段总门（`audit_original_replica.py --phase P3 --gate static --strict`）与 P3-02/P3-03 目录/离线交互留给后续卡，本卡不修改总门；PIE/GUI 画面的鼠标交互只做 MCP 证据（若编辑器可用）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见工作提交（`git log` 中 `LXJ-718 P3-01`）；`py Tools/original_import/p3_frontend.py --check` 输出 `ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0`。
- 验收：`--assemble` OK、`--self-test` 20 条负例全拒；`Tools\RunTests.ps1` completed=176 failed=0 ALL TESTS PASSED（含 5 条新增 `LingXuJie.OfflineFrontend.*`）；preflight ready、log_scan RESULT: 0、audit_tooling RESULT: clean、audit_data skill doc matches（1 条既有历史哈希差异非本块）、harvest_skill up to date。
- 偏差与风险：卡片步骤 4 写 `ALXJGameMode::BeginPlay`，实际通知落在官方开始游玩入口 `ALXJGameMode::StartPlay`（绑定点钉在 StartPlay）；`LingXuJie.Build.cs` 未改（无需新增依赖，网络 token=0）；证据等级仅 `offline_adaptation`。
- 盲区：不证明 A11 运行时层级/事件派发/裁剪/字体映射（12 条 holdout 与 B01–B10 `needs_owner` 原样）；不证明原版网络/登录服/二密语义；未做 PIE 截图交互；P3 阶段总门与 P3-02/P3-03 留给后续卡。
- 完整证据：`Docs/NEXT-SESSION.md` 第 761 节 / `Docs/reports/LXJ-718-p3-offline-frontend-report.md`
