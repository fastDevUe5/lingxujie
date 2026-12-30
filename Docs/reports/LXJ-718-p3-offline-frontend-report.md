# LXJ-718（P3-01 离线前端状态机）报告

日期：2026-12-30　phase：P3　scope：`p3_offline_frontend`　卡：`Docs/tasks/LXJ-718-p3-offline-frontend.md`

## 唯一目标与交付

交付一个**离线原型用**的显式前端状态机（不是原版运行时语义的证明）：纯 C++ 状态/事件/守卫/转换表 + `ULXJFlowSubsystem` 机器门控 + 三个 UMG 面板与 GameMode 事件绑定 + 自动化测试 + 可复跑的 fail-closed 审计工具。

### 新增 / 修改（本块）

| 路径 | 说明 |
| --- | --- |
| `Source/LingXuJie/LXJOfflineFrontend.h` | 非反射纯 C++：`ELXJOfflineFrontendState`（7 状态 + Count）、`ELXJOfflineFrontendEvent`（17 事件 + Count）、`ELXJOfflineFrontendGuard`（None + 5 守卫 + Count）、`ELXJOfflineFrontendRule`（Entry/Stay/Travel）、`FLXJOfflineFrontendFacts`、`FLXJOfflineFrontendTransition`、`FLXJOfflineFrontendEvaluation`、`LXJOfflineFrontendTransitions()`、`EvaluateLXJOfflineFrontend()`；不新增 UCLASS/USTRUCT/UENUM，不需要 UHT 反射。 |
| `Source/LingXuJie/LXJOfflineFrontend.cpp` | 24 行转换表 `GLXJOfflineFrontendTransitions[]`：Entry 4 / Stay 11 / Travel 9；`EvaluateLXJOfflineFrontend()` 不匹配返回 `no_transition`、守卫失败返回 `guard_failed`，拒绝时不改状态。 |
| `Source/LingXuJie/LXJFlowSubsystem.h/.cpp` | 新增非反射 `FrontendState` / `FrontendRevision`、`NotifyOfflineFrontend()`、`AcceptOfflineFrontendEvent()`、`MakeOfflineFrontendFacts()`；`BeginLogin / StartCharMake / ContinueAfterLogin / CommitCharacter / EnterWorld / SelectCharacter / DeleteSelectedCharacter` 先过机器门控再执行原逻辑；接受/拒绝都记 `FRONTEND:` 日志（接受行含 `evidence=offline_adaptation`、caller、revision），日志格式逐字写进账本并由工具对源码核对。 |
| `Source/LingXuJie/LXJLoginWidget.cpp` | NativeConstruct → `LoginSceneReady`；SelectServer → `ServerSelected`；OnServerConnectClicked → `ServerConnectRequested`；OnLoginClicked → `LoginSubmitted`；二密确认 → `ContinueAfterLogin()`（门控 `SecondPasswordConfirmed`）；二密关闭 → `SecondPasswordClosed`。 |
| `Source/LingXuJie/LXJSelectWidget.cpp` | NativeConstruct → `SelectSceneReady`；OnCreate → `StartCharMake()`；OnConnect → `EnterWorld()`；OnLogout → `BeginLogin()`；SelectSlot → `SelectCharacter(Index)`；OnDelete → `DeleteRequested` 与 `DeleteSelectedCharacter()`。 |
| `Source/LingXuJie/LXJCreationWidget.cpp` | NativeConstruct → `CharMakeSceneReady`；OnCancel → `CreationCancelled`；TryCommit → `CommitCharacter(Definition)`。 |
| `Source/LingXuJie/LXJGameMode.cpp` | `ALXJGameMode::StartPlay` → `WorldSceneReady`（**偏差见下**）。 |
| `Source/LingXuJie/LXJFrontEndModes.cpp` | 删除 `GSelectEnterHeld / GSelectEscapeHeld / GLoginEnterHeld` 与 Tick 里的 Enter/Escape 轮询逻辑；删 include `LXJLoginHUD.h`。 |
| `Source/LingXuJie/LXJLoginHUD.h/.cpp` | 删除（旧 Canvas 手绘登录 HUD 被 UMG 面板取代；官方路径 UMG + Enhanced Input，硬规则 0 表）。 |
| `Source/LingXuJie/Private/Tests/LXJOfflineFrontendTests.cpp` | 5 条 Automation：`LingXuJie.OfflineFrontend.TransitionTable / FirstRunPath / ReturnWithCharacterPath / GuardsAndRejections / NamesAndGuards`；覆盖状态机计数、Entry 规则、两条主路径、守卫拒绝、非法事件/版本不自增。 |
| `Tools/original_import/p3_frontend.py` | `--assemble` 写 plan/plan schema/ledger/ledger schema 并跨盘核对；`--check` 只读审计；`--self-test` 20 条负例全部被拒。 |
| `Assets/OriginalClient/manifests/p3-frontend-plan.json`、`p3-frontend-plan.schema.json`、`p3-frontend-ledger.json`、`p3-frontend-ledger.schema.json` | 新账本族（staging 原型用）。 |
| `Saved/OriginalClient/p3-01/`（不入库） | `tests-extract.txt`、`assemble.txt`、`check.txt`、`self-test.txt`。 |

### 状态机（来自 `LXJOfflineFrontend.cpp` 解析）

- 7 状态：`Boot / ServerList / LoginDialog / SecondPassword / CharacterCreation / CharacterSelect / World`；17 事件；5 个非 None 守卫：`NoCharacter / HasCharacter / RosterHasSpace / SlotOccupied / HasSelectedCharacter`。
- 24 条转换（Entry 4 / Stay 11 / Travel 9），按 7 状态全可达校验（`reachable_states` 存账本）。
- 两条主路径测试：
  - 首次：`Boot →(LoginSceneReady) ServerList →(ServerConnectRequested) LoginDialog →(LoginSubmitted) SecondPassword →(SecondPasswordConfirmed, NoCharacter) CharacterCreation →(CharacterCommitted, RosterHasSpace) CharacterSelect →(WorldEnterRequested, HasSelectedCharacter) World`。
  - 有角色：`SecondPassword` 上 `SecondPasswordConfirmed` + `HasCharacter` → `CharacterSelect`；返回再进世界/登出回 `ServerList`。
- 守卫失败与非法事件不改状态、版本不增（测试 `GuardsAndRejections` 与源码 `EvaluateLXJOfflineFrontend` 对齐）。

### 24 条 UI 绑定

`ui_bindings = 17 个 UI/GameMode 触发点 + 7 个 FlowSubsystem 门控调用点 = 24`。每条绑定 `marker` 必须是 `symbol` 函数体内（按 `^}` 前的函数跨度截取）的精确片段，逐条由 `--check` 对磁盘源码核对，证据等级仅 `offline_adaptation`。

## 验收命令与实测输出（2026-12-30）

```bash
$ py Tools/original_import/p3_frontend.py --assemble
P3 FRONTEND ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p3-frontend-ledger.json states=7 events=17 transitions=24 ui_bindings=24
$ py Tools/original_import/p3_frontend.py --check
ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
$ py Tools/original_import/p3_frontend.py --self-test
ORIGINAL_REPLICA_P3_FRONTEND: SELF-TEST 20 false promotions rejected
$ powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
completed=176 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
[15:54:31] ALL TESTS PASSED
$ py Tools/preflight.py
PREFLIGHT: ready
$ bash Tools/log_scan.sh
RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
$ bash Tools/audit_tooling.sh
RESULT: clean
$ py Tools/audit_data.py
skill doc       : matches FIXED_PAYLOAD_17   （exit 1：既有 1 条历史输入哈希差异，与 LXJ-717 记录一致，本块未改研究区数据）
$ py Tools/harvest_skill.py --check
class register is up to date
```

`p3_frontend.py --check` 的磁盘核对范围：`LXJOfflineFrontend.h/.cpp`（枚举 + 24 行转换表解析）、`LXJFlowSubsystem.h/.cpp`（日志格式 + 7 个门控调用点）、3 个面板 widget、`LXJGameMode.cpp`、`LXJFrontEndModes.cpp`（旧轮询/HUD token = 0）、`LXJLoginHUD.h/.cpp` 不存在、`Private/Tests/LXJOfflineFrontendTests.cpp`、`LingXuJie.Build.cs`（网络模块/网络 API token = 0）、`Assets/OriginalClient/manifests/p2-ui-ledger.json`（只读 UI layout 账本 SHA）、`Docs/recon/b-needs-owner.json`（10 条 `needs_owner`、`runtime_admitted=false`、`unapproved=0`）、`Docs/recon/ui-tree-contracts.json`（12 条 holdout 原样、`runtime_admitted=false`、`claim_level=static_only`）、`Saved/OriginalClient/p3-01/tests-extract.txt` 与其来源 `Saved/Logs/tests.log`。

20 条负例（`--self-test` 全拒）：verdict/phase/策略 staging/网络开关/9 项计数篡改/删转换行/改守卫/转证据等级为 verified/删绑定/改绑定 marker/改绑定等级/改源码 SHA/改 plan SHA/测试失败数改为 1/holdout `runtime_admitted=true`。

## 执行过程记录

- 开工先跑 `py Tools/preflight.py` → ready（硬约束 0c）。
- 纯 C++ 新增文件 + 删除旧 HUD 文件：按 owner 批准（m01631：`可以，关编辑器跑 UBT 再重开（推荐）`）走 `py Tools/editor_restart.py --action close --reason "LXJ-718 class layout change build" --owner-approved` → `bash Tools/build_all.sh --skip-level` → `py Tools/editor_restart.py --action restart --reason "LXJ-718 compile done reopen" --owner-approved` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1`。MCP 127.0.0.1:8000 就绪；布局脚本报告 editor 0,0 1494x864 / content 0,870 1494x516 / chat 1500,646 1040x740 已应用。重启计数在允许窗口内（60 分钟内 1 次，含 close 记录）。
- 首次测试 176 条中 1 条失败（`TransitionTable` 对 `(from,event)` 唯一性断言过严：`SecondPassword + SecondPasswordConfirmed` 按守卫分两行是设计如此，共 11 Stay / 9 Travel）；改为按 `(from,event,guard)` 唯一并核对 24 行后，重编重跑全绿。
- 旧调试命令（`SelectEnterKey/SelectEscapeKey`）随旧键盘轮询一并移除；`LXJCreationWidget.cpp` 仅注释里保留 `IsInputKeyDown` 一词，无轮询代码。

## 偏差

1. 卡执行步骤 4 写 `ALXJGameMode::BeginPlay` 通知 `WorldSceneReady`；实现落在 `ALXJGameMode::StartPlay`（调用 `Super::StartPlay()` 后先通知再 `ApplyCreationDefToPlayer`）。原因：`ALXJGameMode` 原本未重写 `BeginPlay`，`StartPlay` 是 UE 官方的 GameMode 开始游玩入口（`AGameModeBase::StartPlay`），且执行顺序在玩家应用创建定义之前。审计的 GameMode 绑定 marker 钉在 `StartPlay` 内。本偏差需 owner 知晓；若要求严格 `BeginPlay`，改动很小但需重新编译与重跑验收。
2. 卡里写 `AddModuleDependency` 无网络模块；实际 `LingXuJie.Build.cs` 未改动（无需新增依赖），审计仍以网络 token=0 为门禁。

## 覆盖与盲区

- **覆盖**：`p3_frontend.py --check` 对 C++/widget 源码/UI layout 账本/B 台账/Build.cs/测试日志/证据 extract 做 fail-closed 核对；自动化测试在 `UnrealEditor-Cmd` 下真实执行状态机与 Flow 门控（5 条新增，全量 176 通过、0 失败）；`--self-test` 20 条负例全拒。
- **盲区**：不证明 A11 运行时层级/事件派发/裁剪/字体映射（holdout 12 条不变）；不证明原版网络协议、登录服、二密校验的真实语义（离线适配，不是原版行为）；不运行原客户端；不证明 GUI 中鼠标点击路径的像素级呈现（本卡未做 PIE 截图交互证据）；P3 阶段总门（`audit_original_replica.py --phase P3 --gate static --strict`）与 P3-02/P3-03 目录/离线交互留给后续卡，总门脚本未改；`audit_data.py` 1 条既有历史哈希差异非本块引入。
- 未证项与 B 状态：`Docs/recon/b-needs-owner.json` 10 条保持 `needs_owner`/`runtime_admitted=false`，`unapproved_b_claims=0`；`Docs/recon/ui-tree-contracts.json` 12 条 holdout 全部 `runtime_admitted=false`。工具只登记不代替 owner 决策。

## 风险

- 离线状态机是原型用行为，不是原版运行时证明；证据等级统一 `offline_adaptation`，不得在后续文档写成 `verified`/`measured`（`--check` 会拒绝把等级改成 verified 的账本）。
- 旧 HUD 删除后，依赖 `LXJLoginHUD` 的旧截图或文档路径不再可用（仅在 git 历史里）；登录/选角界面的可见呈现改由既有 UMG 面板承担。
