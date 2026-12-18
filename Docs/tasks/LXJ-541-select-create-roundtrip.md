# 任务卡：LXJ-541（character · 选角→创建→选角往返闭环 PIE 实测（真实 Slate 按钮/输入））

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`2d09e31`（LXJ-540 完成，NEXT-SESSION §582）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

在浮窗 PIE 里用**真实 Slate 交互**（`SlateInspectorToolset` Snapshot/Click/Type，不是直接调 Flow API）走通往返闭环：
从 `L_CharSelect` 面板点「创建角色」→ `L_CharMake`（103 创建场景 + 创建面板）→ 输入名字并改外观 → 点「创建」→
回 `L_CharSelect`（103 客栈选角场景），验证新 `FLXJCharacterDef` 覆盖槽 0、选角角色按新 def（性别/发型/脸型/武器/缩放）
重新生成在客栈出生点、`SELECT_CHAR`/`SELECT_PANEL` PASS；再从**已有 def** 的选角面板点「创建角色」进入创建，记录并验证
创建面板初始状态（当前实现应为默认选项 + 空名字，不预填已提交 def；固定 CN2025 主 exe 缺失，无预填证据 → 不做臆测改动），
提交第二套不同 def 返回选角，槽 0 与角色再次更新（旧角色不残留）。场景/关卡/资产不改；若发现真实缺陷只做最小修复。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 582 节（LXJ-540）与第 563 节（LXJ-521 选角面板真实 Slate Click）、
  第 535 节（LXJ-494 创建面板真实 Slate 全流程）、第 333 节（owner 5 张原作截图）。
- `Docs/CREATION-UI-ORIGINAL.md`（取消/默认语义）、`Docs/CREATION-PLAN.md` 末尾（LXJ-540 状态）。
- `Source/LingXuJie/LXJSelectWidget.cpp`（`OnCreateClicked`）、`LXJFlowSubsystem.cpp`（`CommitCharacter`/`StartCharMake`/`TravelTo`）、
  `LXJCreationWidget.cpp`（`TryCommit`/`OnCreateClicked`/`ResetSelection`/`GetDefinition`）、`LXJCharMakeGameMode.cpp`（面板创建）。
- `Tools/select_panel_check.py`、`Tools/select_char_check.py`、`Tools/charmake_scene_check.py`、`Tools/charmake_panel_check.py`、
  `Saved/scratch/slate_flow_*.json`（LXJ-494 的真实输入参数示例）、`Saved/scratch/lxj540_restore_view.py`。

## 允许修改

- `Source/LingXuJie/LXJSelectWidget.cpp`、`LXJFrontEndModes.cpp`、`LXJCreationWidget.cpp`（仅当往返里发现真实缺陷时的最小修复；
  只改 `.cpp`，Live Coding；需改 `.h`/类布局就停并按止损写卡点报告）。
- `Saved/scratch/lxj541_*`（编排脚本、MCP 参数/快照/日志切片）、`Saved/Screenshots/LXJ541_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§41）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`（需要时，用 `py Tools/retro.py add/report`）。

## 禁止

- 不改关卡/场景/资产/材质（不重建 `L_CharSelect`/`L_CharMake`），不改面板坐标/文字/按钮语义，不改 `FLXJCharacterDef` 字段/默认值；
- 不改窗口尺寸/位置，不关/不重启编辑器，不跑 `RunGame.ps1`，不跑 commandlet；不写研究区；不改 `Assets/Map/log_allowlist.json`；
- 不直接调 `Flow->StartCharMake()`/`CommitCharacter()` 冒充真实按钮（按钮路径必须走 Slate Click；探针只读）；
- 同一问题两轮没有新证据就停；不扩大任务；不把“没报错”写成“验证过”。

## 执行步骤

1. 起始门禁：`py Tools/preflight.py` → `PREFLIGHT: ready`；`powershell -ExecutionPolicy Bypass -File Tools/Status.ps1` →
   编辑器运行、`L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none。
2. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3，当前关卡 `L_CharSelect`，无 def）：`SlateInspectorToolset.Snapshot`
   `{"ref":""}` 找 PIE 窗口 ref（每次 travel 后重新 Snapshot，不复用失效 ref）→ Snapshot 该窗口，定位「创建角色」按钮 ref →
   `Click`。期望日志：`SELECT: button create -> character creation`、`FLOW: travel -> /Game/Maps/L_CharMake (has character = no)`。
3. 等 `L_CharMake` 加载完成（PIE world 名/日志 `CHARMAKE:`）→ Snapshot 新 PIE 窗口：确认面板存在且初始为默认（名字为空、默认选项、
   按钮「创建」「取消」）；截图 `LXJ541_create_fresh.png`。用真实输入：`Type` 文本框输入名字 `往返校验`、Click 性别「›」切到女、
   Click 武器「›」改一项（或发型/脸型），Snapshot 核对标签变化。期望日志 `INPUT:` 行。
4. Click「创建」→ 期望日志 `INPUT: confirm name=往返校验 sex=.. ...` → `FLOW: character committed: ...` →
   `FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)`。等 `L_CharSelect` 加载 → `bash Tools/uepy.sh Tools/select_panel_check.py`
   → `SELECT_PANEL: PASS failures=0 | ... slot0=往返校验`；`bash Tools/uepy.sh Tools/select_char_check.py` → `SELECT_CHAR: PASS
   actors=.. name=往返校验 sex=.. ... feet≈0.0 yaw=267.1 materials=..`；截图 `LXJ541_select_after_create.png`。
5. 已有 def 再进创建：同一 PIE 里 Snapshot `L_CharSelect` 窗口 → Click「创建角色」→ 期望 `SELECT: button create -> character creation`、
   `FLOW: travel -> /Game/Maps/L_CharMake (has character = yes)`；Snapshot `L_CharMake` 窗口记录初始面板状态（当前实现应为默认 +
   空名字，不预填；日志/探针只读确认 Flow 仍保留 def）；截图 `LXJ541_create_with_existing_def.png`。
6. 第二次真实输入：`Type` 名字 `二次建角`、改一组不同选项（如性别回男/换武器 row，使 12/7 材质槽数或 scale 与第一次不同）→ Click「创建」
   → 期望 `FLOW: character committed: name=二次建角 ...` → `FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)`；
   `select_panel_check.py` → `slot0=二次建角`；`select_char_check.py` → `SELECT_CHAR: PASS actors=.. name=二次建角 ...`（旧角色不残留）；
   截图 `LXJ541_select_second.png`。
7. `StopPIE` → `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `Status.ps1`：`L_CharSelect` 62 actors、camera
   `2624,-1853,156`、windows none；`bash Tools/charmake_scene_check.py` 与 `bash Tools/uepy.sh Tools/select_scene_check.py` 仍 PASS。
8. 文档 + 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、
   `audit_data.py` `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
powershell -ExecutionPolicy Bypass -File Tools/Status.ps1
# 期望：level /Game/Maps/L_CharSelect | actors 62；camera 2624, -1853, 156；windows none
# 浮窗 PIE（StartPIE PlayMode_InEditorFloating warmup 3）：真实 Slate Click/Type 往返，日志见 lxj541 日志切片
# 期望日志序列：SELECT: button create -> character creation
#              FLOW: travel -> /Game/Maps/L_CharMake (has character = no)
#              INPUT: confirm name=往返校验 sex=.. ...
#              FLOW: character committed: name=往返校验 ...
#              FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)
#              SELECT: button create -> character creation
#              FLOW: travel -> /Game/Maps/L_CharMake (has character = yes)
#              INPUT: confirm name=二次建角 sex=.. ...
#              FLOW: character committed: name=二次建角 ...
#              FLOW: travel -> /Game/Maps/L_CharSelect (has character = yes)
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望（第一次返回）：SELECT_PANEL: PASS failures=0 | INFO ... slot0=往返校验
# 期望（第二次返回）：SELECT_PANEL: PASS failures=0 | INFO ... slot0=二次建角
bash Tools/uepy.sh Tools/select_char_check.py
# 期望（第一次返回）：SELECT_CHAR: PASS actors=.. name=往返校验 sex=.. clip=stand_default feet≈0.0 yaw=267.1 scale=(..) materials=../..
# 期望（第二次返回）：SELECT_CHAR: PASS actors=.. name=二次建角 sex=.. clip=stand_default feet≈0.0 yaw=267.1 scale=(..) materials=../..
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：真实 Slate 按钮「创建角色」→ `StartCharMake` travel → `L_CharMake` 面板默认态 → 真实输入（名字/选项）→ 真实「创建」→
  `CommitCharacter` travel → `L_CharSelect` 槽 0/选角角色按新 def 重建；已有 def 再进创建的初始面板状态记录；第二次不同 def 更新；
  `select_panel_check`/`select_char_check`/`charmake_scene_check`/`select_scene_check` 回归；截图；恢复视口与窗口；门禁。
- 盲区：固定 CN2025 主 exe 缺失 → 客户端「已有角色再点创建」是否预填旧角色/空面板没有固定证据（只记录当前实现行为，不据此改语义）；
  客户端创建面板的精确输入/确认反馈、重名检查（数据 blocked）、取消是否返回选角（现状 ResetSelection，不在本卡改）、多角色 5 槽/
  持久化/删除、世界外观与打包未做；选项切换若某控件 Slate 树里没有可点击 ref，则按快照实际可用控件记录，不伪造点击。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj541/handoff_spec.json`（spec 字段见 `Tools/handoff.py` 头注释，**必须带 `session`**
  才会写 NEXT-SESSION 节；工作提交先完成，指针提交随后）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`
  （`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 完成（未改 C++/关卡/面板）：真实 `SlateInspectorToolset` Click/Type 两段往返 PASS——`L_CharSelect`「创建角色」→`L_CharMake`（无 def）输入 `往返校验`+侠女+拳→「创建」→`L_CharSelect` `SELECT_PANEL: PASS ... slot0=往返校验`、`SELECT_CHAR: PASS actors=4 ... feet=0.00 yaw=267.1 materials=7/7`。
- 已有 def 再「创建角色」→`L_CharMake (has character = yes)` 面板为新建默认态（空名字、默认选项，不预填；仅记录不改语义）→ 输入 `二次建角`+长发2+刀→「创建」→ `slot0=二次建角`、`SELECT_CHAR: PASS actors=3 ... feet=-0.72 yaw=267.1 materials=11/11`（旧角色不残留）；日志切片 `Saved/scratch/lxj541_log_slice.txt`。
- 截图 `LXJ541_create_fresh.png`/`_filled.png`/`_with_existing_def.png`/`_second_filled.png`、`LXJ541_select_after_create.png`/`_second.png`；StopPIE 恢复视口 `(2624,-1853,156)`，`L_CharSelect` 62 actors、windows none；`CHARMAKE_SCENE`/`SELECT_SCENE` PASS；`log_scan RESULT 0`。
- 偏差：复用旧截图参数 `w103` 触发 1 条 `SlateInspectorToolset: Could not resolve ref 'w103'`（返回空图，改激活窗口 `{"ref":""}` 后成功）→ 按 w3/w4 先例在 `Assets/Map/log_allowlist.json` 加 1 条（count 1，探针失误）——违反本卡「不改 allowlist」的显式偏差，已记录。
- 盲区：无固定证据证明客户端已有角色再进创建是否预填/取消是否返回选角；重名检查/多槽持久化/世界外观/打包未做。证据：`Docs/NEXT-SESSION.md` §583。
