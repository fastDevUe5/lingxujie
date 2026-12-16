# 任务卡：LXJ-495（character · 世界玩家外观可行性 spike：隐藏原网格 + 创建部件 leader pose）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`efb78a3`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

在 `L_ReplicaMap17` PIE 里用调试命令验证：**保留玩家原 `SK_Man` 网格作为姿态 leader（隐藏渲染但继续 tick 姿态），把当前性别的创建 base + 指定发型/脸型的 follower 用 `SetLeaderPoseComponent` 挂到玩家网格上**，女外观能在世界玩家身上显示，同时玩家动画/剑/相机保持；`WorldAppearanceReset` 能恢复。**本块只做可行性证明，不把它接进 `ApplyCreationDef` 或正式角色行为**；若跨骨架 leader pose、尺寸或挂点不成立，记录证据后停止，不强行集成。

## 官方机制三问

1. **官方机制**：实际姿态 leader 仍是玩家 `ACharacter` 的 `USkeletalMeshComponent`（`GetMesh()`），它照常播放 `ALXJCharacter` 的 `SK_Man` 动画；创建部件 follower 用 `USkinnedMeshComponent::SetLeaderPoseComponent`（`Engine/Source/Runtime/Engine/Classes/Components/SkinnedMeshComponent.h:1884`）共享 leader 的骨骼姿态；follower 是 `ASkeletalMeshActor`，用 `AActor::AttachToComponent` + `FAttachmentTransformRules::KeepWorldTransform` 跟随玩家网格的世界变换；leader 隐藏渲染但设 `VisibilityBasedAnimTickOption=AlwaysTickPoseAndRefreshBones` 保证姿态继续 tick。
2. **官方名字**：`ASkeletalMeshActor`、`USkeletalMeshComponent::SetLeaderPoseComponent`、`AActor::AttachToComponent`、`FAttachmentTransformRules::KeepWorldTransform`、`USkinnedMeshComponent::VisibilityBasedAnimTickOption`、`AActor::SetActorHiddenInGame/SetVisibility`、`UWorld::SpawnActor`。
3. **与官方差**：现有 `ALXJCharacter::ApplyCreationDef` 只缩放玩家 `SK_Man`；创建复预览的 base/hair/face 是另一套骨架资产，世界玩家没有部件装配。本块先用**调试命令**在 PIE 世界做隐藏原网格 + follower 的实验，不改变现有创建/流程/默认角色；如果可行，下一块再决定正式接入、生命周期和性别/发/脸应用。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 535 节（LXJ-494 结果）。
- `Source/LingXuJie/LXJCharacter.{h,cpp}`（`GetMesh`、`ApplyCreationDef`、动画/脚底/剑挂点）、`LXJFrontEndModes.cpp` 的 `SpawnPart`（`SetLeaderPoseComponent`、follower 做法）与 `PART_BASE_MESHES/PART_HAIR_MESHES/PART_FACE_MESHES` 路径。
- `Saved/scratch/probe_appearance_meshes.py`（已测：player `SK_Man` bind heightY 168.9、base M 150.0、base W 149.3、skeleton 路径不同）、`probe_world_appearance_api.py`（PIE 里玩家 mesh 的 relative scale/rotation、`set_leader_pose_component`/`attach_to_component`/`set_absolute` 可用）、`probe_flow_world.py`。
- `Saved/scratch/charmake_panel_check.py`（现有调试命令/检查的写法）。

## 允许修改

- `Source/LingXuJie/LXJCreationWidget.cpp`：只加两个调试 console command——`LingXuJie.WorldAppearanceSpike [sex] [hair] [face]` 与 `LingXuJie.WorldAppearanceReset`；不改面板逻辑/类布局/现有检查。
- `Saved/scratch/` 的 PIE 探针/日志/`Saved/Screenshots/LXJ495_*.png`。
- 本卡、`Docs/CREATION-PLAN.md`（CREATE-005 外观边界）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/WORKFLOW-CORE.md`/`lessons.json`（如新增教训）。

## 禁止

- 不改 `ALXJCharacter::ApplyCreationDef`/`LXJCharacter.h`、`ALXJGameMode`、`ULXJFlowSubsystem::WorldMap`、L_CharMake/L_CharSelect/L_Login、103 场景、面板、相机、输入、内容/资产；不新增 UPROPERTY/类成员（走 Live Coding，不重启）。
- 不把 spike 命令当正式外观功能；不宣称跨场景外观已经应用；不把“能看到 follower”写成“外观功能完成”。
- 不在 GUI 批量改资产；不关闭编辑器（本块无类布局变化/无 commandlet）；每步结束恢复 `L_ReplicaMap17` 默认机位；不跑 RunGame。
- 如果跨骨架映射/对齐失败，记录日志/截图后停止，不通过改骨架/资产/硬编码偏移去掩盖；不删测试/改门禁。

## 执行步骤

1. 观察基线（已做）：玩家 mesh `SK_Man` 0.953357 scale、相对位置 `(0,0,-119.23)`、相对旋转 `(0,180,90)`；创建 base M/W 绑定高度 150.0/149.3，与玩家 168.9 不同；player/base skeleton 是不同资产。
2. 在 `LXJCreationWidget.cpp` 加 `LingXuJie.WorldAppearanceSpike`：取 PIE 玩家 `ALXJCharacter` 的 `GetMesh()`；按 `sex` 载入创建 base（M/W），按 `hair`/`face` 载入对应发型/脸型（沿用 `LXJFrontEndModes.cpp` 的资产路径规则）；在玩家网格的 `GetComponentTransform()` 处 `SpawnActor<ASkeletalMeshActor>` 三个 follower，设 `SetSkeletalMeshAsset`、`SetCollisionEnabled(NoCollision)`、`AttachToComponent(Leader, KeepWorldTransform)`、`SetLeaderPoseComponent(Leader, true)`；把 leader 的 `VisibilityBasedAnimTickOption` 设为 `AlwaysTickPoseAndRefreshBones`、隐藏 leader 渲染（不传播到子组件以免藏剑）；日志 `WORLD-APPEARANCE: spike ...`。`WorldAppearanceReset` 显示回 leader、销毁带 tag 的 follower、日志。
3. `powershell -File Tools/live_compile.ps1`；PIE `L_ReplicaMap17`；执行 `LingXuJie.WorldAppearanceSpike 1 0 0`（女 base + w_hair01 + w_face01）；检查日志/截图（`Saved/Screenshots/LXJ495_spike.png`）：女外观是否显示在玩家位置、原男网格是否隐藏、剑是否仍在、玩家是否仍在待机动画、有无 missing bone/leader pose 警告；再 `WorldAppearanceReset` 还原并截图/确认。
4. 若可行：记录资产/变换参数和下一步（正式接入 `ApplyCreationDef`、性别/发/脸选择、脚底/尺寸、生命周期/重复进入）；若失败：记录证据，停止，不改正式角色。
5. 收尾：停 PIE、恢复 `L_ReplicaMap17` + MCP `SetCameraTransform` 默认机位（若 `reset_view.py` 与 Status 有 2 cm 偏差）、`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill --check`/`retro check`、提交、handoff。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
# PIE L_ReplicaMap17 后：
# 世界控制台/uepy 执行 LingXuJie.WorldAppearanceSpike 1 0 0
# 日志期望：[LingXuJie] WORLD-APPEARANCE: spike sex=1 hair=0 face=0 ...
# 截图：Saved/Screenshots/LXJ495_spike.png（女外观、原网格隐藏、剑仍在/无明显错位）
# 再执行 LingXuJie.WorldAppearanceReset
# 日志期望：[LingXuJie] WORLD-APPEARANCE: reset ...
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：PIE `L_ReplicaMap17` 里隐藏玩家原网格 + base/hair/face follower 经 leader pose 跟随的可行性；玩家原始动画/剑可见性/待机画面；调试命令可还原；可复现日志/截图。
- 盲区：本块不接正式角色，不验证创建一个女角色的完整跨场景流程；不验证所有发型/脸型/性别的映射；不保证骨架比例/脚底/布料/阴影完美；不验证移动/战斗全程、联机、性能；不验证武器外观（剑仍是玩家原剑，创建武器的 6 种网格不在此）；世界图 `LingXuJie`/`L_ReplicaMap17` 的目标仍由 owner 决定；未做 Shipping cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（leader 网格/隐藏是否 tick、骨骼名/数量是否匹配、尺寸/挂点是否一致、截图证据）；不得改骨架/资产/角色状态或跳过截图来“看起来成功”。若 leader pose 无法跨骨架，记录“不可行原因 + 需要的替代方案”并停在 spike，不强行把它写进 `ApplyCreationDef`。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json --allow-dirty`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `8a97d7d`（handoff 指针 `9b8bab0`）；验收：PIE `L_ReplicaMap17` 执行 `LingXuJie.WorldAppearanceSpike 1 0 0` → `WORLD-APPEARANCE: spike ... base=ok hair=ok face=ok followers=3 leaderScale=(0.953,0.953,0.953) hidden=1`；`LXJ495_spike.png` 可见女性 base/hair、原男网格隐藏、剑/相机/HUD 保持；`WorldAppearanceReset` → `leader restored=1`，`LXJ495_reset.png` 恢复默认男；`log_scan RESULT: 0`、`preflight ready`。
- 偏差与风险：跨骨架 leader pose 的服装（尤其红色裙摆）明显拉伸/错位，**不是可交付外观**；只验证 `sex=1 hair=0 face=0` 的待机状态，正面/其他发型/移动未验证；只 Live Coding 编译（无类布局、未跑最终 UBT，模块只在内存）；未接 `ApplyCreationDef`；下一步需共享/重定向骨架或按玩家骨架重新导出部件，再决定世界外观。完整证据：`Docs/NEXT-SESSION.md` 第 536 节 / `Saved/scratch/`。
