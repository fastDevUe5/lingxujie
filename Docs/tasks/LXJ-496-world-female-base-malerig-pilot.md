# 任务卡：LXJ-496（character · 世界外观骨架试点：女性 base 按玩家/男性骨架重导）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`20cc3b0`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

做一个**女性创建 base 的骨架试点**：用既有 `export_mod_anim_gltf.py` 的 `--rig` 把女性 base（`w_body01/w_hand01/w_shoes01/w23250/w27250`）重索引到**玩家同源男性骨架 `m_body01`**，导出一个独立 pilot glTF；导入为 `/Game/Moxiang/Skeletal/CreationWorldPilot/...` 的单个 SkeletalMesh；在 `L_ReplicaMap17` PIE 用新的 base-only 调试命令把 pilot base 作为 follower 挂到隐藏的玩家 `SK_Man` leader 上，验证之前 `LXJ495_spike.png` 的红色裙摆大拉伸是否消失。**只做 pilot**：不改现有创建库/清单/`ApplyCreationDef`/玩家默认外观，不做女性 hair/face、17 件全套或集成。

## 官方机制三问

1. **官方机制**：按现有导出管线的官方做法，用 `export_mod_anim_gltf.py --rig <m_body01.mod>` 借用男性骨架并按骨骼名重索引女性 base 的蒙皮权重（`Tools/export_mod_anim_gltf.py:1316` 的 `--rig` 分支；未知骨骼回退到 `Bip01 Head`）；用 UE 的 Interchange/`AssetImportTask` 导入 glTF；显示仍用 `SetLeaderPoseComponent` 把 pilot base follower 的骨骼姿态交给玩家 `SK_Man` leader。核心是**让 follower 的 bind pose/骨架与玩家同源**，不新增运行时变形系统。
2. **官方名字**：`export_mod_anim_gltf.py --rig`、`export_creation_parts.py` 的 `body_centre`/`export`、`GLTFImportOptions`/`AssetImportTask`、`ASkeletalMeshActor`、`USkeletalMeshComponent::SetLeaderPoseComponent`、`AActor::AttachToComponent`、`LingXuJie.WorldAppearanceSpikeBase`（新增 debug command，复用 LXJ-495 的 leader 隐藏/恢复/清理机制）。
3. **与官方差**：女性 base 现在用 `w_hair01` 女性 rig；玩家 `SK_Man` 用 `SK_Man_Skeleton`（男性 man.chx 五部件同源）。LXJ-495 的 spike 把女性 rig 的 follower 直接 leader-pose 到玩家男性骨架，出现裙摆大拉伸；本卡先验证“重导到男性骨架”能否解决，不直接改现有女性库（创建预览仍需要女性 rig 的 7 个站姿 clip）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 536 节（LXJ-495 spike 结果）。
- `Tools/export_mod_anim_gltf.py` 的 `--rig` 注释/分支（约 1316–1405 行）、`Tools/export_creation_parts.py` 的 `library_jobs`/`body_centre`/`export`/`STANCE_CLIPS`、`Tools/build_creation_parts.py` 的 glTF 导入和材质槽逻辑、`Assets/UI/character_creation_parts.json` 的 male/female profiles。
- `Source/LingXuJie/LXJCreationWidget.cpp` 末尾的 `WorldAppearanceSpike`/`WorldAppearanceReset` 与 `SpawnWorldSpikeFollower`/`GWorldSpike*` 状态（LXJ-495）。
- `Saved/scratch/probe_appearance_meshes.py`（player 168.9 / base M 150.0 / W 149.3；骨架不同）、`Saved/Screenshots/LXJ495_spike.png`（女性 rig 的裙摆拉伸）。

## 允许修改

- `Saved/scratch/`：pilot 导出脚本、pilot Interchange 导入脚本（关闭动画导入；如可，材质槽从现有 `SK_CreationBaseW` 复制，尽量不新建材质/贴图）、PIE 脚本、截图 `LXJ496_*.png`。
- `Content/Moxiang/Skeletal/CreationWorldPilot/creation_base_w_malerig/**`：只新增这个 pilot SkeletalMesh（及导入器自动产生的必要 skeleton/asset）；不覆盖/删除现有资产；若资产数 >12 或需 commandlet，先看 `py Tools/editor_restart.py --status` 并按流程处理。
- `Source/LingXuJie/LXJCreationWidget.cpp`：只加一个 base-only 调试命令 `LingXuJie.WorldAppearanceSpikeBase <meshPath>`（复用 LXJ-495 的静态状态/`SpawnWorldSpikeFollower`/reset；不改现有命令/面板/类布局）。
- `Assets/Map/log_allowlist.json`：为 pilot 第一次去材质导入产生的 1 条 Interchange 警告（“网格体拥有未指定材质的图元：w_body01”）加入带原因/日期/count=1 的条目；最终 pilot 导入保留材质并复制现有材质，警告来自已丢弃的中间文件。
- 本卡、`Docs/CREATION-PLAN.md`（世界外观骨架试点结果）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/WORKFLOW-CORE.md`/`lessons.json`（如新增教训）。

## 禁止

- 不改 `Assets/UI/character_creation_parts.json`、`Tools/export_creation_parts.py`/`export_mod_anim_gltf.py`/`build_creation_parts.py` 的生产库或现有 `/Game/.../CreationParts*` 资产；不改 `ALXJCharacter::ApplyCreationDef`/`LXJCharacter.h`、`WorldMap`、场景/面板/相机/输入；不做 hair/face 或 17 件全套，不接正式世界外观。
- 不在 GUI 里批量导入 >12 资产；不关闭编辑器除非 pilot 资产/commandlet 必需（先看 1 小时预算）；Live Coding 不重启。每步结束恢复 `L_ReplicaMap17` 默认机位；不跑 RunGame。
- 如果 pilot base 仍然严重变形（或 `--rig` 把大量权重回退到 head），记录日志/截图后停止，不继续导入其他部件/不强行接 `ApplyCreationDef`；不得改现有资产或骨架来掩盖。

## 执行步骤

1. 写 scratch **导出**脚本：读取 manifest 的 female profile，取 `base_parts`、`STANCE_CLIPS`、`body_centre(w_body01)`；构造 job `{"stem":"creation_base_w_malerig","parts":..., "clips":STANCE_CLIPS, "bones":None, "rig":"m_body01"}`；调用 `export_creation_parts.export` 到 `Saved/scratch/world_pilot/`。记录 `rig from m_body01: N bones (remapped X, fell back Y)` 和 glTF/bin 大小；若 fallback 很大，先记录再判断。
2. 写 scratch **导入**脚本：用 `GLTFImportOptions` 关闭 `import_animations`（如可再关 `import_materials`/`import_textures`，避免生成多余资产），`AssetImportTask` 导入到 `/Game/Moxiang/Skeletal/CreationWorldPilot/creation_base_w_malerig`；读回 SkeletalMesh 路径、skeleton、material slot 数；如材质槽是默认/空，尝试从现有 `SK_CreationBaseW` 按槽复制材质（不新建材质）；保存并报告资产数（>12 则走 commandlet/预算）。
3. 在 `LXJCreationWidget.cpp` 加 `LingXuJie.WorldAppearanceSpikeBase <meshPath>`：与 LXJ-495 的 `WorldAppearanceSpike` 相同的玩家/leader 检查、`GWorldSpike*` 保存、隐藏 leader（`AlwaysTickPoseAndRefreshBones`/`SetVisibility(false,false)`/`SetCastShadow(false)`）；用 `SpawnWorldSpikeFollower` 只 spawn 一个 pilot base follower；日志 `WORLD-APPEARANCE: base spike mesh=... base=ok followers=1 hidden=1`；`WorldAppearanceReset` 复用。Live Coding 编译。
4. PIE `L_ReplicaMap17`（浮窗）：先截图 baseline；调用 `bash Tools/uepy.sh Saved/scratch/world_appearance_spike_base.py`（执行 `LingXuJie.WorldAppearanceSpikeBase <pilotMeshPath>`）；截图 `Saved/Screenshots/LXJ496_pilot_base.png`，与 `LXJ495_spike.png`（女性 rig 旧 spike）对比裙摆/身体是否仍有大拉伸；`WorldAppearanceReset` 后截图/日志确认恢复。必要时重复一次确认可重现。
5. 如果 pilot 通过：记录“重导到男性骨架可解决/不解决”的结论、fallback 数量、材质槽/资产路径、后续完整 world 部件库（female 8 hair/8 face/base）与接入 `ApplyCreationDef` 的工作量；如果失败：记录原因/证据，停止，不导入其余部件。
6. 收尾：停 PIE、恢复 `L_ReplicaMap17` 默认机位（`reset_view.py` 后 `MCP SetCameraTransform` 若 Status 差 2 cm）、`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill --check`/`retro check`、提交、handoff。本块只 Live Coding，不跑最终 UBT；如资产导入产生 >12 资产，按官方 commandlet 并记录。

## 验收命令与期望

```bash
py Saved/scratch/export_female_base_malerig.py
# 日志含 rig from m_body01: <N> bones (remapped <X>, fell back <Y>)；输出 glTF/bin 存在
bash Tools/uepy.sh Saved/scratch/import_female_base_malerig.py
# 报告 imported SkeletalMesh 路径、skeleton、slot 数、资产数
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
# PIE L_ReplicaMap17 后：
bash Tools/uepy.sh Saved/scratch/world_appearance_spike_base.py
# 日志期望 [LingXuJie] WORLD-APPEARANCE: base spike mesh=... base=ok followers=1 hidden=1
# 截图 Saved/Screenshots/LXJ496_pilot_base.png；WorldAppearanceReset -> leader restored=1
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：女性 base 在男性 rig 上的一次试导（权重重索引、glTF→SkeletalMesh 资产、leader pose 显示）、与旧 spike 的裙摆对比、reset；资产路径/fallback/材质槽读回；日志/门禁。
- 盲区：只做 base，不含 female hair/face、不含其他 base/全部 17 件；只验证 `L_ReplicaMap17` 待机；不验证移动/战斗/其他动画、脚底精确、阴影/布料性能；不接 `ApplyCreationDef`、不改 WorldMap、不改创建库；材质可能只能先复制/默认；未跑最终 UBT；如果 pilot 外形可接受也不代表完整世界外观完成。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（导出 fallback 数/骨架/bind pose、导入资产/材质、PIE 截图）；不得改现有资产/骨架/权重来掩盖，不得把“能显示”写成“世界外观完成”。如果 `--rig` 到 m_body01 产生大量 head fallback 或裙摆仍拉伸，直接记录并停止。

## 交接

- 完成后：将结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json --allow-dirty`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `aee60d3`（handoff 指针 `be50c20`）；验收：`export_female_base_malerig.py` → `rig from m_body01.mod: 96 bones (remapped 395 weight records, 0 fell back to head)`；pilot 导入 11 个资产、8 个材质槽、从现有 `SK_CreationBaseW` 复制材质；PIE `WORLD-APPEARANCE: base spike ... base=ok followers=1 leaderScale=(0.953,0.953,0.953) hidden=1`；`LXJ496_pilot_base.png`；`WorldAppearanceReset` → leader restored=1；`log_scan RESULT: 0`、`preflight ready`。
- 偏差与风险：**pilot 失败**——仅把女性 base 权重按名字重索引到男性 rig（0 fallback）仍导致身体严重扭曲/比例错误，不是可交付外观；pilot 资产留在 `/Game/Moxiang/Skeletal/CreationWorldPilot/...`（未引用、未接生产）；未做 female hair/face/全套；只 Live Coding，未跑最终 UBT；下一步需女性骨架+女性动画或真正的 retarget/bind pose 转换，或由 owner 决定世界外观是否不做。完整证据：`Docs/NEXT-SESSION.md` 第 537 节 / `Saved/scratch/`。
