# 任务卡：LXJ-550（character · UBT 复编后 PIE 复核 `LOGIN_PANEL: PASS` + 按 L123 把全局调试控制台命令改为命名静态函数 `CreateStatic`）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`cd7a441`（LXJ-549 完成，NEXT-SESSION §591）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

1. 按 L123：把 `Source/LingXuJie` 里全部 **file-scope lambda** 方式的全局调试控制台命令改为**命名静态函数 + `CreateStatic`** 绑定
   （同文件同位置、同命令名/帮助文本/行为；只改 `.cpp`，无 `.h`/类布局变化）。清单（14 条）：
   - `LXJCreationWidget.cpp` 7 条：`CharMakePanelCheck`、`CharMakeRotate`、`SelectEnterKey`、`SelectEscapeKey`、`WorldAppearanceSpike`、`WorldAppearanceReset`、`WorldAppearanceSpikeBase`；
   - `LXJLoginWidget.cpp` 1 条：`LoginPanelCheck`；
   - `LXJSelectWidget.cpp` 1 条：`SelectPanelCheck`；
   - `LXJFrontEndModes.cpp` 4 条：`CharMakeHair`、`CharMakeFace`、`CharMakeWeapon`、`SelectCharCheck`；
   - `Private/Tests/LXJUpperBodySkinningDiagnostic.cpp` 1 条：`DumpUpperBodySkinning`。
   静态函数名带文件前缀（避免 unity build 短名冲突），捕获列表为空的 lambda 直接换签名；`Timer`/局部 lambda 不动。
2. 编辑器关闭状态下 `bash Tools/build_all.sh --skip-level` 做一次 **UBT 编译**：把 LXJ-543 的改动（磁盘 DLL 时间 12-18 15:20 早于
   LXJ-543，Live Coding 只改内存不写 DLL）连同本次修改落到 `Binaries/Win64/UnrealEditor-LingXuJie.dll`。
3. 启动编辑器（`EditorGuard.ps1 -Action restart` → `SetupLayout.ps1`），浮窗 PIE（`PlayMode_InEditorFloating`）在 `L_CharSelect`：
   真实 Slate 点「注销」→ `L_Login`，`bash Tools/uepy.sh Tools/login_panel_check.py` 取得 **`LOGIN_PANEL: PASS failures=0`**
   （LXJ-543 登录音效断言首次可执行）；真实 Slate 点「登录」→ `L_CharMake`，`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py`
   得 `CHARMAKE_PANEL: PASS failures=0`（确认两个命令各自执行自己的代码、不再串线）；停止 PIE、恢复 `L_CharSelect` 默认视口并跑场景检查。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 591 节（LXJ-549）与第 585 节（LXJ-543：串线现象与偏差）。
- `Docs/WORKFLOW-CORE.md` L123；`Docs/tasks/LXJ-543-frontend-button-sounds.md`。
- 上述 5 个 `.cpp` 的控制台命令块；`Tools/login_panel_check.py`、`Saved/scratch/charmake_panel_check.py`、
  `Saved/scratch/lxj540_restore_view.py`；`Tools/build_all.sh`、`Tools/live_compile.ps1`、`Tools/EditorGuard.ps1`。

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.cpp`、`LXJLoginWidget.cpp`、`LXJSelectWidget.cpp`、`LXJFrontEndModes.cpp`、
  `Private/Tests/LXJUpperBodySkinningDiagnostic.cpp`（仅控制台命令绑定改写）。
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`（追加本节证据/结论）、
  `Docs/workflow/lessons.json`（仅更新 L123 的复核结果，如需要则 `py Tools/retro.py report` 重生成 `Docs/WORKFLOW-CORE.md`）、本卡。
- `Saved/scratch/lxj550_*`、`Saved/Screenshots/LXJ550_*.png`、`Saved/scratch/handoff_lxj550.json`。

## 禁止

- 不改命令名/帮助文本/行为/输出标记/报告文件路径；不改 UMG 布局/文本/音效逻辑；不改 `.h`、关卡、资产、材质、配置、`Assets/Map/log_allowlist.json`；
- 不改窗口尺寸/位置；不擅自关闭或重启已运行的编辑器；不跑 `RunGame.ps1`/commandlet；不写研究区；
- 不把「编译成功」写成「PIE 已验证」；`LOGIN_PANEL`/`CHARMAKE_PANEL` 只认报告文件里的真实 PASS 行。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（编辑器未运行、`L_CharSelect` 待恢复）。
2. 改写 5 个 `.cpp` 的 14 条控制台命令为命名静态函数 + `F...Delegate::CreateStatic(&Func)`；`git diff` 逐条核对只动绑定；
   `grep -rnE "FConsoleCommand[A-Za-z]*Delegate::CreateLambda" Source/LingXuJie --include=*.cpp` 应无输出。
3. `bash Tools/build_all.sh --skip-level` → 编译成功（退出码 0，记录日志判据）；核对 DLL 时间戳更新。
4. `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` 启动编辑器 → `Tools/SetupLayout.ps1` →
   `Tools/Status.ps1`（`L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none）。
5. 浮窗 PIE：`EditorAppToolset.StartPIE(PlayMode_InEditorFloating, warmup 3)` → `SlateInspectorToolset.Windows` 取 PIE 窗 →
   `Snapshot` 找「注销」→ `Click` → 日志 `SELECT: logout -> login` / `FLOW: travel -> /Game/Maps/L_Login` →
   `bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；`Snapshot` 找「登录」→ `Click` →
   `FLOW: travel -> /Game/Maps/L_CharMake` → `bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；
   截图 `Saved/Screenshots/LXJ550_login_pie.png`（可选 `LXJ550_charmake_pie.png`）。
6. `StopPIE` → `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `Status.ps1` 核对 → `charmake_scene_check.py`、
   `select_scene_check.py` 仍 PASS；`bash Tools/log_scan.sh` → `RESULT: 0`。
7. 文档（NEXT-SESSION 新节、CREATION-PLAN、CREATION-SCENE-RESEARCH、L123 复核结果）→ 门禁（`preflight.py`、`audit_tooling.sh`、
   `audit_data.py`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
grep -rnE "FConsoleCommand[A-Za-z]*Delegate::CreateLambda" Source/LingXuJie --include=*.cpp
# 期望：无输出（退出码 1；14 条控制台命令全部 CreateStatic）
bash Tools/build_all.sh --skip-level
# 期望：UBT 编译成功，退出码 0（记录 Result: Succeeded / 退出码）
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（PIE L_Login，真实 Slate 注销进入）：LOGIN_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望（PIE L_CharMake，真实 Slate 登录进入）：CHARMAKE_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 ... actors=62
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：14 条调试控制台命令改为命名静态函数 + `CreateStatic` 的源码事实（grep 可复现）；磁盘 DLL 由 UBT 重新编译（编辑器关闭）；
  新编辑器进程下浮窗 PIE 真实 Slate 路径 注销→登录→创建；`LOGIN_PANEL: PASS`（含 LXJ-543 登录按钮音效读回断言）与
  `CHARMAKE_PANEL: PASS` 来自各自报告文件（不再串线）；视口恢复与场景检查、日志门禁。
- 盲区：仍无听觉播放测量（只证明 `FButtonStyle::ClickedSlateSound` 绑定 = SoundWave）；`SelectPanelCheck`/`SelectCharCheck`/
  `WorldAppearance*`/`CharMakeHair/Face/Weapon` 等其余命令只验证「源码改写 + 编译通过」，不逐条在 PIE 执行（若顺带执行则记录）；
  不验证 Live Coding 下的长期行为（本卡按 L123 消除 file-scope lambda 只是降低串线风险，不宣称 Live Coding 符号匹配已修好）；
  其余角色创建 blocked 项（名称检测、取消语义、多角色槽等）本卡不涉及。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。
`LOGIN_PANEL` 若仍为 `FAIL`，保留真实输出并停下诊断，不改断言或删检查来凑 PASS。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff_lxj550.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：Source/LingXuJie 全部 14 条 `FAutoConsoleCommand*` file-scope lambda 改命名静态函数 + `CreateStatic`（CreationWidget 7 / Login 1 / Select 1 / FrontEndModes 4 / UpperBodySkinningDiagnostic 1），命令名/帮助/行为不变；编辑器关闭 `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（DLL 11:17:19 含 LXJ-543 改动）。
- 验收：`EditorGuard -Action restart` 启动（pid 8800）+ `SetupLayout` + `lxj540_restore_view.py` → 浮窗 PIE 真实 Slate 注销→L_Login：`LOGIN_PANEL: PASS failures=0`；登录→L_CharMake：`CHARMAKE_PANEL: PASS failures=0`（两份报告各自落盘、不再串线）；StopPIE 恢复 `L_CharSelect` 62 actors camera 2624,-1853,156；`charmake_scene_check`/`select_scene_check` PASS；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`retro OK`。
- 偏差与风险：其余 12 条命令未逐条 PIE 执行（仅源码改写 + 编译通过）；无听觉验证；L123 更新为 reproduced/documented（无机器门禁）；未改关卡/资产/allowlist/`.h`。
- 完整证据：`Docs/NEXT-SESSION.md` 第 592 节 / `Docs/CREATION-SCENE-RESEARCH.md` §47。
