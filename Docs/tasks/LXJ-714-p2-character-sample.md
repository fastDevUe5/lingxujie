# 任务卡：LXJ-714（P2-01 原版角色 boss01 + ≥3 动作样张）

> owner/agent：`lead`
> 等级：L2 核心（P2 样张）
> 状态：`done`
> scope：`p2_character_sample`

## 唯一目标

执行 `Docs/plans/original-client-replica-plan.md` §6 的 P2-01：用固定原始 `extracted/monster/boss_01.mod` 与 ≥3 个原版 ANM（首选 `boss01_stand` / `boss01_move` / `boss01_attack01` / `boss01_die`，以源 ANM 解析出的非零轨道与时长证据为准）经官方 headless 导入管线，在隔离目录 `/Game/OriginalClient/P2/boss01_sample` 建立一套 UE 原生 boss01 角色样张：1 SkeletalMesh（骨架 66 骨骼、蒙皮权重、41 个材质槽名与 P1 基线一致）、1 Skeleton、≥3 个 AnimSequence（每条的源时长、轨道数与首/末关键帧在容差内与源 ANM 一致），并把该 SkeletalMesh 放进独立样张地图 `L_OriginalClient_P2Character`（只读说明：材质绑定/贴图仍为未证 holdout，保持默认引擎材质，不冒充最终美术）；交付可复现读回工具 + `py Tools/original_import/p2_character.py --check` 输出 `ORIGINAL_REPLICA_P2_CHARACTER: PASS animations>=3 skeleton_bones=66 slots=41 animation_readback=N/N ...` 与 `Docs/reports/LXJ-714-p2-character-sample-report.md`。不改 P1 的 7 个已导入包，不导入 candidate DDS，不把任何未证项写成 formal。

## 先读

1. `Docs/workflow/current.json`（P1-06 已完成，next_candidates 第一项即本 scope）。
2. 本卡。
3. `Docs/plans/original-client-replica-plan.md` §6（§6.1-§6.7，尤其 §6.4 证据要求与 §6.5 依赖）。
4. `Docs/NEXT-SESSION.md` 最新一节（b1 摘要提示 P1 阶段总门节号 756，先 `Select-String '^## '` 定位）。
5. `Docs/reports/LXJ-713-p1-stage-report.md` 与 P1 账本：`Assets/OriginalClient/manifests/{source-manifest,conversion-plan,ue-import-plan,ue-import-ledger,ue-native-readback}.json`。
6. P1 工具：`Tools/original_import/convert.py`、`import_ue.py`、`ue_pilot_import.py`、`readback_native.py`、`ue_native_readback.py`；导出器 `Tools/export_mod_anim_gltf.py`（支持逗号分隔多个 ANM → 一个 glTF 多个 animations）。
7. 官方动画读回 API：`Engine/Source/Editor/AnimationBlueprintLibrary/Public/AnimationBlueprintLibrary.h`（`GetAnimationTrackNames` 已用于 P1；`GetRawTrackPositionData` / `GetRawTrackRotationData` / `GetRawTrackScaleData` / `GetRawTrackData` 可用于首末关键帧读回）。
8. boss01 源文件表：`Assets/OriginalClient/manifests/source-manifest.json` 中 `extracted/monster/boss_01.mod` 与 14 个 ANM（stand/move/attack01-05/bos01_cry/die/diestop/regen/step/summon/turn）。

## 允许修改

- `Assets/OriginalClient/manifests/` 下新增 P2 角色计划/转换/导入/读回/样张账本（如 `p2-character-plan.json`、`p2-character-ledger.json` 及其 `.schema.json`）。
- `Assets/OriginalClient/converted/p2/` 下新增转换产物（gltf/bin）；不覆盖 `Assets/OriginalClient/converted/` 下已有 P1 文件。
- `Tools/original_import/` 下新增 P2 角色脚本（如 `p2_character.py`、`ue_p2_import.py`、`ue_p2_readback.py`）或在既有 P1 脚本内**新增** P2 分支（不得改变 P1 既有默认行为与账本字段）。
- `Content/OriginalClient/P2/boss01_sample/`（UE 包）与 `Content/Maps/OriginalClient/L_OriginalClient_P2Character.umap`（或同隔离区的样张地图）。
- `Saved/OriginalClient/p2-01/` 运行输出与 `Saved/Screenshots/` 证据截图。
- `Docs/reports/LXJ-714-p2-character-sample-report.md`。
- `Docs/tasks/LXJ-714-p2-character-sample.md`（本卡）与收口用 `Saved/AgentScratch/`。
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅经 `py Tools/handoff.py --spec ...` 写指针提交）。

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊；不修改源文件（`C:\Users\tk\Desktop\moxiang-study` 只读）。
- 不导入 `boss_mob01.dds`（candidate-only）或任何 candidate-only 文件；不导入贴图/材质（保持 `import_materials=false` / `import_textures=false`，槽位绑定记为未证）。
- 不改/删/覆盖 P1 的 7 个已导入包（`/Game/OriginalClient/P1/...`）与 P1 账本既有字段值；不重写 `Content/OriginalClient/P1/` 与 `Content/OriginalClient/P2/` 之外任何已存在资产。
- 不导入自产美术/程序贴图/方块占位/自造字体控件替代；不归一化零权重、不删除 `BLK-002`、不把未证项写 verified/formal/runtime_claim。
- 不把方块工程验证资产移进样张；不删方块验证资产；不把诊断相机/raw bbox 写成原版相机/FOV/身高真值。
- 不开 GUI 编辑器做批量保存；不启动可见编辑器窗口（headless `UnrealEditor-Cmd.exe -unattended -nop4 -nosplash -nullrhi -NoSound` 可调用）；不擅自关闭正在运行的编辑器（当前 pid 16696，由人开着）。
- 不改编辑器和内容浏览器尺寸/位置；用完视口必须还原默认观察位（`Tools/reset_view.py`）。
- 不提前做玩法数值/AI/存档；不新增与 P2-01 无关的资产或包。

## 执行步骤

1. `py Tools/preflight.py` → 期望 `PREFLIGHT: ready`；`powershell -ExecutionPolicy Bypass -File Tools\Status.ps1` 记录编辑器状态。
2. 选动作并立账本：用 `Tools/export_mod_anim_gltf.py` 的 `parse_anm` 读取 boss01 的 stand/move/attack01-05/die 等 ANM 的轨道数、目标数、时长（`ticks/4800` 与首/末帧），选 ≥3 个非零轨道的动作（首选 stand/move/attack01/die，共 4 个），把每个动作的源文件路径+sha256（来自 `source-manifest.json` 的固定值）、时长、轨道数、首末关键帧摘要写入 `Assets/OriginalClient/manifests/p2-character-plan.json` + schema。
3. 确定性转换：两次独立运行导出器（`boss_01.mod` + 逗号分隔的选定 ANM → 一个 glTF，输出到 `Assets/OriginalClient/converted/p2/monster/boss01/`），比对 gltf/bin 字节一致，写 `p2-character-ledger.json` 的 conversion 段（含 gltf/bin sha256、byte_size、每动画时长/轨道/channel 契约）。不得覆盖 P1 转换产物。
4. 官方 headless 导入：按 P1 `import_ue.py` / `ue_pilot_import.py` 的官方路径（`UnrealEditor-Cmd.exe ... -run=pythonscript`，`AssetImportTask + InterchangePipelineStackOverride + InterchangeGenericAssetsPipeline`，`import_materials=false`、`import_textures=false`、`import_animations=true`、`replace_existing=false`）导入到 `/Game/OriginalClient/P2/boss01_sample`；导入前确认目标目录为空；导入后清点生成的包（预期 1 SkeletalMesh + 1 Skeleton + ≥3 AnimSequence + 1 PhysicsAsset，≤12 包），写 import 账本段（只读、staging/sample 语义、holdouts 列表）。
5. 原生读回：按 P1 读回模型（`readback_native.py` + `ue_native_readback.py` 的 `unreal.EditorAssetLibrary`/`Skeleton.get_reference_pose`/`SkeletalMeshEditorSubsystem` API），新增：对每个 AnimSequence 读 `unreal.AnimationLibrary.get_animation_track_names`、`get_num_frames`/序列长度/`rate`，并用 `get_raw_track_position_data` / `get_raw_track_rotation_data` / `get_raw_track_scale_data` 取每轨道首/末关键帧，与 glTF 动画 accessor 及源 ANM 首末帧在同坐标系/容差内比对；SkeletalMesh 比对骨架骨名、根骨、蒙皮顶点组/权重覆盖与 41 个槽名（与 P1 基线一致）；写 `p2-character-ledger.json` 的 readback 段与 `animation_readback=N/N`。
6. 样张地图：用官方编辑器 API 在隔离目录创建 `L_OriginalClient_P2Character`：放一个引用 P2 SkeletalMesh 的 SkeletalMeshActor（动画绑定至少一个 P2 AnimSequence 作为样张展示）、诊断相机、基础灯光；保存在 `Content/Maps/OriginalClient/` 下。优先 headless `UnrealEditor-Cmd.exe -ExecutePythonScript` + 官方 `EditorLevelLibrary`/`LevelEditorSubsystem`/`EditorLoadingAndSavingUtils` API；若 headless 无法创建/保存关卡，记录证据并改用运行中编辑器的 MCP `run_python` 单次创建（不批量保存、不动 `L_Character`，用完切回原关卡并跑 `Tools/reset_view.py`）。若需要可见画面截图，用 MCP `CaptureViewport`（带 annotations）截一张非黑样张图存 `Saved/Screenshots/`；结束后恢复编辑器原关卡与默认视角。
7. 审计与自检：`Tools/original_import/p2_character.py`（`--check` / `--self-test`）交叉校验 plan/conversion/import/readback/样张地图存在性与包哈希，期望输出：
   - `ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0`
   - `ORIGINAL_REPLICA_P2_CHARACTER: SELF-TEST <N> false promotions rejected`
   负例自检至少覆盖：动画少 1 条、时长/首末帧超出容差、槽数不符、holdout 被写成 formal、candidate DDS 被引用、P1 包被改动、样张地图缺失或引用了方块占位。
8. 写报告 `Docs/reports/LXJ-714-p2-character-sample-report.md`（官方机制与源码出处、逐项断言与计数、首末帧对比证据、样张地图/截图、负例表、输入与盲区、硬边界核对）。
9. 收口：卡结果改 `done`（≤5 行）、`git commit` 工作提交；`py Tools/preflight.py` 期望 ready、`bash Tools/log_scan.sh` 期望 `RESULT: 0`、`bash Tools/audit_tooling.sh` 期望 `RESULT: clean`；写 `Saved/AgentScratch/handoff.json`（status=done，next_task 指向 p2_scene_sample 或 p2_ui_panel_sample 的卡，next_candidates 保留其余 P2 候选）并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；timeline 标记 p2-01 done。

## 验收命令与期望

```
py Tools/preflight.py
# 期望：PREFLIGHT: ready

py Tools/original_import/p2_character.py --self-test
# 期望：ORIGINAL_REPLICA_P2_CHARACTER: SELF-TEST <N> false promotions rejected（N≥8）

py Tools/original_import/p2_character.py --check
# 期望：ORIGINAL_REPLICA_P2_CHARACTER: PASS animations>=3 skeleton_bones=66 slots=41 animation_readback=N/N runtime_claims=0 placeholder_refs=0
# 期望（可见时）：样张地图 /Game/Maps/OriginalClient/L_OriginalClient_P2Character 存在且含 1 个 P2 SkeletalMeshActor

bash Tools/log_scan.sh
# 期望：RESULT: 0

py Tools/audit_original_import.py --phase P1 --strict
# 期望仍为：ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0（P1 未回归）
```

## 覆盖范围与盲区

- 覆盖：boss01 角色（骨架/蒙皮/槽名）与 ≥3 个原版动作在 UE 中的确定性转换、headless 导入、原生读回（时长/轨道/首末关键帧）、样张地图存在性与可见性证据。
- 盲区：不覆盖材质/贴图绑定（未证 holdout，保持默认引擎材质）；不覆盖动作之间的状态机/玩法语义或运行时 AI（runtime_claims=0）；不覆盖除 boss01 之外的样本（m_donew 角色、场景、UI 属于后续 P2-02/P2-03）；不验证原客户端运行时；不验证动画压缩后的像素级外观；不覆盖 B01–B10 owner 决策。

## 止损

- 若官方 headless 导入/读回/关卡创建连续两次失败且原因无法定位：立即停手，不绕过、不伪造 PASS，不把未证写成已验证，写卡点报告（官方路径、命令、证据、2–3 个怀疑原因、建议 A/B），卡保持 `in_progress` 并在 `current.json` 记 `blocked` 字段与原因。
- 若发现需要改 P1 资产/P1 账本既有字段或导入 candidate/贴图才能继续：停手，不自行扩大范围。
- 若 `UnrealEditor-Cmd.exe` 需要可见窗口/关闭正在运行的编辑器：记录原因并停手，不擅自关编辑器。
- 单次导入 >12 包：必须按批量资产规则改走官方 headless 全量流程并记录，不得 GUI 批量保存；若仍超预算，缩小样本并记录。

## 交接

- 完成后写 `Saved/AgentScratch/handoff.json` 并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`，`status=done`，`next_task` 指向下一张 P2 卡（`p2_scene_sample` 或 `p2_ui_panel_sample`，按本卡结果与证据决定），`next_candidates` 保留剩余 P2 候选与 holdout 说明。

## 结果（≤5 行）

- 已完成：boss01 + 4 动作（stand/move/attack01/die）确定性 glTF×2（字节一致）→ 官方 headless 导入 7 包 → 只读读回 66 骨/41 槽/4/4 动画（16 采样，最大误差 7.05e-05 cm / 0.00134°）→ staging 地图 `L_OriginalClient_P2Character`（4 actor，1 个 P2 SkeletalMeshActor）。
- 门禁：`py Tools/original_import/p2_character.py --check` → `ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0`；`--self-test` → `SELF-TEST 20 false promotions rejected`；P1 回归 PASS。
- 7 条 holdout 保持未证（材质/贴图、运行时动画/蒙皮、诊断相机、网格保真、staging 非正式导入）；`staging_only=true`、`formal_import_admitted=false`。
- 证据与盲区：`Docs/reports/LXJ-714-p2-character-sample-report.md`、`Docs/NEXT-SESSION.md` 第 757 节；账本 `Assets/OriginalClient/manifests/p2-character-ledger.json`。
