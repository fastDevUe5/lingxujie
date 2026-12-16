# 任务卡：LXJ-494（character · CREATE-005 第一块：创建→选角→世界的跨场景闭环）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`874d758`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

在 PIE 里用**真实面板/按键**走通 `L_CharMake` 创建 → `L_CharSelect` Enter → 当前 `WorldMap()`，验证 `FLXJCharacterDef` 跨地图保留、`ALXJGameMode::ApplyCreationDefToPlayer` 对非默认身高/体格应用与日志一致；并在没有已提交角色时让 `L_CharSelect` 的 Enter **不进入世界**（记录拒绝日志、停在选角图）。保留当前 `WorldMap()` 值不改，只验证并记录它；性别/发型/脸型/武器在世界里的外观是否应用如实记录，不得冒充已生效；重名检查/持久化/服务端规则继续单列。

## 官方机制三问

1. **官方机制**：跨场景状态放在 `UGameInstanceSubsystem`（`ULXJFlowSubsystem`，GameInstance 跨 `OpenLevel` 存活，`Engine/Classes/Engine/GameInstance.h:440`）；选角 Enter 用 `APlayerController::InputKey/IsInputKeyDown`（选角图是占位 AHUD/无 Pawn 模式，独立于 L_CharMake 的 Enhanced Input）；世界 GameMode 的 `StartPlay` 读取子系统并应用到玩家 `ALXJCharacter`。本轮只在现有机制上验证/加失败守卫，不新增架构。
2. **官方名字**：`UGameInstanceSubsystem`、`ULXJFlowSubsystem::{CommitCharacter,EnterWorld,HasCharacterDef,WorldMap}`、`UGameplayStatics::OpenLevel`、`ALXJGameMode::ApplyCreationDefToPlayer`、`ALXJCharacter::ApplyCreationDef`、`ULXJCreationWidget::{SetName,SetHeight,SetBuild,TryCommit}`、`ALXJSelectGameMode::Tick`。
3. **与官方差**：现有选角图是裸图（`ALXJSelectGameMode` 只有 Enter 轮询，无选角 UI/角色预览）；登录图是占位 Canvas HUD（Enter 开始）；世界玩家是合并 `SK_Man` 网格 + 4 动画（骨架 `SK_Man_Skeleton`），创建部件是另一套骨架（`SK_CreationBase*_Skeleton`），因此世界只应用身高/体格缩放，性别/发型/脸型/武器只存在于创建预览。这是本块要核对并如实列出的边界，不冒充跨场景外观。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 534 节。
- `Docs/CREATION-PLAN.md` 的 CREATE-005、`Docs/CREATION-UI-ORIGINAL.md` 的取消/创建函数与块 D（取消→回默认）、`Docs/SCENE-ARCHITECTURE.md` 的流程/地图表。
- `Source/LingXuJie/LXJFlowSubsystem.{h,cpp}`、`LXJFrontEndModes.{h,cpp}`（Login/Select GameMode、`SpawnPreviewCharacter`/面板）、`LXJGameMode.cpp`、`LXJCharacter.cpp`（`ApplyCreationDef`）、`LXJCreationWidget.h`（公共 `SetName/SetHeight/SetBuild/SetSelection/TryCommit`）。
- 现有真实输入线索：`Saved/scratch/charmake_panel_check.py`（面板/C++ check）、`Saved/scratch/slate_click_*.json`、`Saved/scratch/slate_drag_{height,build}.json`、`Saved/scratch/pie_start_panel_float.json`；`Saved/scratch/probe_player_creation_skeletons.py`（已测：player/create base 的骨架是不同资产）。

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`：只改 `ALXJSelectGameMode::Tick` 的无已提交角色守卫（无 Def 时日志拒绝并 return，不调用 `EnterWorld`）；如需为本次验证加调试 console command，只加只读/模拟现有方法的 debug command，不改正常输入/UI。
- `Source/LingXuJie/LXJCreationWidget.cpp`：只允许为流程验证加 debug command（例如设置一份测试定义后调用现有 `TryCommit`）；不改面板布局/状态/UMG。
- `Content/Moxiang/Skeletal/Characters/m_character_stand/Materials/M_Char_gum2` 与 `M_Char_gum2_nospec`、`Assets/Map/log_allowlist.json`：世界 PIE 暴露玩家剑材质缺 Nanite usage flag；只给这两张 Material 置 `used_with_nanite=True` 并保存，并给一次性 LogMaterial 警告加带原因/日期的 allowlist；不改材质逻辑/其他资产。
- `Saved/scratch/` 的 PIE 验证脚本/输入序列/日志/`Saved/Screenshots/LXJ494_*.png`。
- 本卡、`Docs/CREATION-PLAN.md`（CREATE-005 证据边界/结果）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/WORKFLOW-CORE.md`/`lessons.json`（如新增教训）。

## 禁止

- 不改 `ULXJFlowSubsystem::WorldMap()` 的值（当前 `/Game/Maps/LingXuJie` 与当前默认工作图 `L_ReplicaMap17` 的不一致只记录，需 owner 决定）；不改 `L_CharMake`/103 场景、面板布局、创建预览部件、相机、输入映射、角色网格/骨架/动画；除允许修改里两张剑材质仅补 Nanite usage flag 并保存外，不改 `Content/**`/资产/其他地图。
- 不实现重名检查/持久化/服务端规则（继续单列，不本地假成功）；不改“取消”语义为返回登录（`CREATION-UI-ORIGINAL.md` 明写取消→回默认，当前 ResetSelection 与此一致；“返回登录”只作为未被原作证实的旧描述记录）。
- 不改 `run_tests`/门禁阈值；不擅自关闭编辑器；改 C++ 走 `Tools/live_compile.ps1`，只有新增/删除类成员、Live Coding 失败或 commandlet/测试时才按预算关闭后走 UBT；结束恢复 `L_ReplicaMap17` 默认机位。
- 不把直接调用 `EnterWorld()` 当作选角 Enter 路径的验证；选角 Enter 必须按 Enter 键后看 `SELECT: enter -> world` 日志（如用按键注入，必须走 `IsInputKeyDown` 读到的同一条路径）。

## 执行步骤

1. 记录基线：`Docs/CREATION-UI-ORIGINAL.md` 的取消→回默认；`probe_player_creation_skeletons.py` 的 player/create base 不同骨架证据；`WorldMap()` 现值。
2. PIE `L_CharMake`（浮窗）：真实 Slate 在面板输入名字（如 `流转校验`）、设置非默认选项（性别/发型/脸/武器之一以上）和非默认身高/体格（拖动滑块；如滑块用真实 Drag 不可行，才用允许的 debug command 设置同一个面板公共状态并记录为偏差），点 `创建`；读日志确认 `INPUT: confirm ...`、`FLOW: character committed: name=...`、`FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)`；截图 `LXJ494_charmake_after_create.png`（若地图切换后窗口内容变化可只留 pre-create 截图）。
3. 在 `L_CharSelect` 按真实 Enter：读 `SELECT: enter -> world`、`FLOW: travel -> /Game/Maps/LingXuJie (has character = yes)`、`FLOW: enter world with committed character: name=... sex=...`、`CHAR: applied ... -> mesh scale (...)`；确认实际到达世界图，截图 `LXJ494_world.png`；核对日志里的身高/体格与 `ApplyCreationDef` 计算一致（`CHAR: applied` 的 scale 应为 0.9/1.1 组合），并按实际结果记录世界外观（当前预期：仍为合并 `SK_Man` 男网格，性别/发型/脸型/武器未应用）。
4. 失败路径：先单独 PIE `L_CharSelect`（或从 L_Login 直接进选角前未提交），按 Enter；期望日志 `SELECT: enter ignored (no committed character)` 且停留 `L_CharSelect`（需要时在第 2 步用 `ALXJSelectGameMode::Tick` 加守卫，Live Coding 后复测）。可选：面板空白名点创建仍被拦、取消仍 ResetSelection。
5. 若改了 C++：Live Coding → 复测；预算允许时最终 `build_all.sh --skip-level` + `run_tests.sh`；收尾停 PIE、恢复 `L_ReplicaMap17` + `Tools/reset_view.py`、跑 `log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill --check`/`retro check`、写 NEXT-SESSION、handoff。

## 验收命令与期望

```bash
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 回归：CHARMAKE_PANEL: PASS failures=0（创建界面面板/预览不被本块影响）
bash Tools/run_tests.sh
# 若改 C++：completed=23 failed=0 / ALL TESTS PASSED
# PIE 日志（多地图）期望关键行：
#   FLOW: character committed: name=流转校验 sex=... hair=... face=... weapon=... height=... build=...
#   FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)
#   SELECT: enter -> world
#   FLOW: travel -> /Game/Maps/LingXuJie (has character = yes)
#   CHAR: applied ... -> mesh scale (...)
#   SELECT: enter ignored (no committed character)   （无 Def 时）
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：真实 Slate 面板创建→`L_CharSelect`→当前世界图的跨地图路径；`FLXJCharacterDef` 日志贯穿；`ALXJCharacter::ApplyCreationDef` 的非默认身高/体格缩放（`CHAR: applied` + 世界探针 `mesh=SK_Man scale=(1.003,0.858,1.003)`）；无已提交角色时的选角 Enter 拒绝；创建界面面板/预览回归；最终 UBT/23 条测试/日志/工作流门禁。
- 盲区（不得声称）：世界里的性别/发型/脸型/武器外观未应用（玩家是合并 `SK_Man`，创建部件骨架不同；本块只记录不实现）；`WorldMap()` 仍指 `/Game/Maps/LingXuJie`（HUD 为 P0 COMBAT TEST）而非 `L_ReplicaMap17`（未改，需 owner 决定）；选角图/登录图仍是裸图/占位 Canvas HUD，没有原作选角 UI、返回登录、注销或角色列表；重名检查/持久化/服务端规则未做；选角 Enter 用 `LingXuJie.SelectEnterKey` 调试命令经 `APlayerController::InputKey` 注入（PIE 窗口不是 OS 前台，Win32 按住 Enter 未送达），未验证真实硬件焦点；取消按 `CREATION-UI-ORIGINAL.md` 仍是 ResetSelection，不返回登录；返回再进/跨世界持久化未验（无用户路径）；未做 Shipping cook。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改 `WorldMap()`、改角色网格/骨架、删检查或改阈值来掩盖。若真实 Slate 输入不可用，可改用同一面板公共 API 的 debug command 验证状态/流程，但必须在卡里标出“输入路径未复测”。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json --allow-dirty`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `cfce015`（handoff 指针 `4d2be10`）；验收：真实 Slate 名称/选项/滑块 → `FLOW: travel -> /Game/Maps/L_CharSelect`；`LingXuJie.SelectEnterKey` 注入 Enter → `SELECT: enter -> world`、`FLOW: enter world with committed character`、`CHAR: applied ... -> mesh scale (1.003, 0.858, 1.003)`；世界探针 `map=LingXuJie, pawn=LXJCharacter, mesh=SK_Man, scale=(1.003, 0.858, 1.003)`；无 Def 选角 Enter → `SELECT: enter ignored (no committed character)`；最终 UBT `Result: Succeeded`、`run_tests` 23/0、面板检查 PASS。
- 偏差与风险：未改 `WorldMap()`（LingXuJie，非 L_ReplicaMap17，需 owner 决定）；世界外观只应用身高/体格，性别/发型/脸型/武器未应用；选角 Enter 为调试注入，未验证真实硬件焦点；取消仍 ResetSelection（原 UI 文档），无返回登录；重名/持久化/服务端、登录/选角 UI、返回再进未验证；世界进入暴露玩家剑材质 M_Char_gum2/_nospec 缺 Nanite flag，已置位保存并 allowlist 3 条一次性警告；完整证据：`Docs/NEXT-SESSION.md` 第 535 节 / `Saved/scratch/`。
