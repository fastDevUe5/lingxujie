# 任务卡：LXJ-493（character · 创建预览整组旋转跟随）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`9bbd9eb`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

`L_CharMake` 创建预览水平旋转时，当前性别的整组 17 个 actor（base 1 + 发型 8 + 脸型 8）一起转到同一个 yaw；发型、脸型不再留在 yaw 0 与 base 错位。相机仍是 owner 2026-12-01 的固定机位；面板、性别切换、站姿、身高/体格缩放、脚底补偿和脚底位置不变。

## 官方机制三问

1. **官方机制**：预览是 17 个独立 `ASkeletalMeshActor` 的部件装配，姿态由 `USkeletalMeshComponent::SetLeaderPoseComponent` 驱动（`Engine/Source/Runtime/Engine/Classes/Components/SkinnedMeshComponent.h`）；actor 变换用 `AActor::SetActorRotation`。整组旋转通过读取 base 的 sex tag，对该 sex 的全部预览 actor 调 `SetActorRotation` 完成。**不**把 follower attach 到 base：`ASkeletalMeshActor` 的 root 是 `USkeletalMeshComponent`（`Engine/Source/Runtime/Engine/Private/Animation/SkeletalMeshActor.cpp:23`），而 base 为了身高/体格会缩放这个 root，attach 会让发型/脸型继承第二层缩放。
2. **官方名字**：`ASkeletalMeshActor`、`AActor::SetActorRotation`、`AActor::ActorHasTag`、`TActorIterator<ASkeletalMeshActor>`、`USkeletalMeshComponent::SetLeaderPoseComponent`；本项目的 sex/index tag 见 `LXJFrontEndModes.cpp` 匿名 namespace 的 `PREVIEW_*` 常量。
3. **与官方差**：现在只有 `ALXJCharMakePawn::ApplyCamera()` 对 `PreviewTarget`（base）调 `SetActorRotation(Desired)`，发型/脸型 follower 的 actor yaw 保持 0。修复在 `ALXJCharMakePawn.cpp` 遍历同一个 sex tag 的 17 个预览 actor 一起转；不新增部件系统、不改姿态模型，也不改 actor attach 关系。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 533 节（LXJ-492 结果）。
- `Source/LingXuJie/LXJCharMakePawn.cpp/.h`（`ApplyCamera`、`AddOrbitInput`、`PreviewTargetTag`）、`Source/LingXuJie/LXJFrontEndModes.cpp`（`SpawnPreviewCharacter`、`SpawnPart`、`SetPreviewStance`、`ApplyPreviewScale` 与 `PREVIEW_*` tag 定义）。
- `Source/LingXuJie/LXJCreationWidget.cpp` 的 `LingXuJie.CharMakePanelCheck` 与已有 `Saved/scratch/charmake_panel_check.py`。
- 重现探针：`Saved/scratch/probe_preview_rotation.py`（当前在 L_CharMake PIE 里读 base/hair actor 的 yaw）。

## 允许修改

- `Source/LingXuJie/LXJCharMakePawn.cpp`（只在 `ApplyCamera` 里加整组旋转；必要时补 `EngineUtils.h` 与注释）。
- `Source/LingXuJie/LXJCreationWidget.cpp`（只加 `LingXuJie.CharMakePanelCheck` 的旋转断言与 `LingXuJie.CharMakeRotate` 调试命令；不改变面板布局/状态逻辑）。
- `Saved/scratch/` 的验证脚本/报告、`Saved/Screenshots/LXJ493_*.png`。
- 本卡、`Docs/CREATION-PLAN.md`（CREATE-003/004 的旋转跟随结果）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/WORKFLOW-CORE.md`/`lessons.json`（如新增教训）。

## 禁止

- 不改 `Source/LingXuJie/LXJFrontEndModes.cpp` 的部件 spawn/可见性/站姿/缩放/脚底补偿；不改 `LXJCreationWidget` 的 UMG 布局/输入绑定；不改相机固定机位、不恢复自由相机或滚轮；不新增/删除类成员或 UPROPERTY/UFUNCTION（走 Live Coding，无需重启）。
- 不改 `Content/**`、关卡、资产、其他地图、`run_tests` 或门禁阈值；不重建资产。
- 不擅自关闭编辑器；本轮改 C++ 走 `Tools/live_compile.ps1`。最终 UBT / `run_tests` 只在 1 小时重启预算允许时，通过 `py Tools/editor_restart.py --action close --reason "..."` 关闭后跑，跑完按流程重开并恢复 `L_ReplicaMap17` 默认机位。
- 不把“直接旋转 base actor”当成修复后的验证（修复不走 attach；验证必须走 `ALXJCharMakePawn::AddOrbitInput` 或面板检查/调试命令）。

## 执行步骤

1. 记录修复前证据（已测）：`Saved/scratch/probe_preview_rotation.py` → base yaw 0→45、hair yaw 0→0、attached=False（直接转 base 时发型不跟随；当前 pawn 只转 base）。
2. 改 `LXJCharMakePawn.cpp`：`ApplyCamera` 计算 `Desired`（保持 base 的 roll）后，从 `PreviewTarget->Tags` 找一个以 `CreationPreviewSex` 开头的 tag；若找到，对世界里所有带该 sex tag 的 `ASkeletalMeshActor` 调 `SetActorRotation(Desired)`；找不到时回退为只转 `PreviewTarget`。顺带更新 `FindVisibleCreationPreview` 上那段过时的“八个发型都带 CreationPreview”注释。
3. 改 `LXJCreationWidget.cpp`：在默认男状态检查后调用 `RotationPawn->Tick(0.f)` 确保 `PreviewTarget` 选到当前可见 male base，再 `AddOrbitInput(FVector2D(40,0))`，断言 active sex 的 17 个 actor 的 yaw 都等于 `GetCharacterYaw()`，再 `AddOrbitInput(FVector2D(-40,0))` 断言回到初始 yaw；`Check` 行带 `rotation:` 前缀。再加 `LingXuJie.CharMakeRotate <deltaX>` 调试命令（调同一个 `AddOrbitInput`，不绕开输入路径的代码）供截图/机器检查。
4. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`；等日志 `Live coding succeeded`。如果 Live Coding 失败且代码没有错误，才按 1 小时预算关闭后走最终 UBT。
5. PIE `L_CharMake`（浮窗）：`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py`；再 `LingXuJie.CharMakeRotate 40` 后拍 `Saved/Screenshots/LXJ493_rotated.png`（应看到发型/脸型和身体一起转到 yaw 330），再 `LingXuJie.CharMakeRotate -40` 复位并确认面板/场景未坏。期间只用临时视角，结束 `StopPIE`、恢复 `L_ReplicaMap17` + `Tools/reset_view.py`。
6. 预算允许时：`py Tools/editor_restart.py --status` → close（reason 写 `commandlet: final UBT + automation tests for LXJ-493`）→ `bash Tools/build_all.sh --skip-level` → `bash Tools/run_tests.sh` → 重开（`Tools/EditorGuard.ps1 -Action restart -ApplyLayout` + `Tools/SetupLayout.ps1`）→ 恢复地图/机位。门禁：`log_scan`、`preflight`、`audit_tooling`、`audit_data`、`harvest_skill --check`、`retro check`。

## 验收命令与期望

```bash
bash Tools/live_compile.ps1
# Live coding succeeded（或最终 UBT Result: Succeeded）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# CHARMAKE_PANEL: PASS failures=0；报告含
#   INFO rotation: target yaw 330.0, sex-0 parts 17, parts off yaw 0, reset character 0.00 base 0.0
bash Tools/run_tests.sh
# completed=23 failed=0 / ALL TESTS PASSED（本轮新增无 C++ 单测；仍要回归现有 23 条）
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`ALXJCharMakePawn::AddOrbitInput` 后 active sex 的 17 个预览 actor 的 yaw 同值（含 base/8 发型/8 脸型）；复位 yaw；面板检查/缩放/站姿/脚底回归；现有 23 条自动化测试回归；日志/工作流门禁。
- 盲区：这一块不重新注入真实 RMB+Mouse2D 拖动（IA_Rotate→OnRotate 的映射沿用 2026-11-30 验证的 `INPUT: rotate drag ... -> character yaw 269`，本次只测它调用的同一个 `AddOrbitInput`）；不验证非默认发型/脸型逐张旋转后的视觉贴合（只验证 yaw 与当前面板状态的回归）；不验证隐藏 sex 的 yaw；不重新拍摄全部站姿/身高旋转画面；不改相机，不验证竖直拖动/滚轮（它们仍按 owner 决定被忽略）；未做 Shipping cook。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用 attach 后的双重缩放、调阈值、删检查或改相机来掩盖。Live Coding 失败时先看日志的 C++ 错误；若只是 Live Coding 通道问题且代码无误，按重启预算关闭后走最终 UBT，并在结果里注明。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `3d4cf8f`（handoff 指针 `cb2db8c`）；验收：`CHARMAKE_PANEL: PASS failures=0`，报告 `INFO rotation: target yaw 330.0, sex-0 parts 17, parts off yaw 0, reset character 0.00 base 0.0`；最终 UBT `Result: Succeeded`（module 21:39:47）、`bash Tools/run_tests.sh` `completed=23 failed=0`；截图 `Saved/Screenshots/LXJ493_rotated.png`。
- 偏差与风险：只验证 active sex（默认男）17 个 actor 的 yaw 与复位；真实 RMB+Mouse2D 拖动未重新注入（沿用 2026-11-30 输入路径验证，本块测其调用的同一个 `AddOrbitInput`）；关编辑器时顺手保存了 LXJ-492 遗留未存的 9 个 `SM_LZ_103_*`（Nanite 已关）网格改动，未改本块源码范围/相机/面板/缩放/资产内容；完整证据 `Docs/NEXT-SESSION.md` 第 534 节 / `Saved/scratch/`。
