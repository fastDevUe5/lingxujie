# 任务卡：LXJ-507（character · 创建界面 103 道具 ANM 循环动画）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`368ff98`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 `L_CharMake` 里固定客户端 103 有 `.anm` 的 11 个 login 道具（`login_flower00`×2、`login_flower01`×4、`login_flower02`×1、`login_tree00`×1、`login_light00`×1、`20_horse_01`×1、`20_horse_02`×1）从静态网格改成 **SkeletalMesh + AnimSequence 循环播放**（官方单节点动画）：纯 Python 导出器按 `.mod` 对象层级/世界绑定矩阵 + `.anm` (30 fps) 生成 7 个带 skin + animation 的 glTF（绑定姿态与现静态网格几何一致）→ Interchange 导入 → `build_creation_scene.py` 把这 11 个 placement 换成 `SkeletalMeshActor`（同一标签/位置/旋转/缩放/投影，`AnimationSingleNode` + `AnimationData` 存盘 looping/playing）→ 其余 25 个 `login_flower03` 保持 `StaticMeshActor`。验收：`PROP_ANIM: PASS models=7 animated=11 static=25`；`CHARMAKE_SCENE: PASS failures=0`；PIE 中 11 个动画时间推进且 looping；截图。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 545–547 节。
- `Tools/prepare_103_props.py`（36 placement / 8 MOD / 材质去重的既有约定）、`Tools/export_mod_anim_gltf.py`（ANM 解析、30 fps、四元数换轴）、`Tools/export_mod_gltf.py`（静态 MOD 坐标 `(-x*0.01,y*0.01,z*0.01)`、`1.0-v` UV、三角形绕序、`needs_chunk_transform`）。
- `Tools/build_creation_scene.py`（`build_props`、`make_gltf_override`、`bind_prop_slots`）、`Tools/build_creation_parts.py`（Interchange 骨架导入）、`Tools/charmake_scene_check.py`。
- `Docs/ANM-FORMAT-SOLVED.md`、`Docs/CREATION-SCENE-RESEARCH.md` 第 6 节。
- 引擎源码：`AnimSequenceBase.h`（`bLoop`）、`SkeletalMeshComponent.h/.cpp`（`AnimationData` / `FSingleAnimationPlayData` / `Play` / `SetAnimationMode`）、`SingleAnimationPlayData.h`。

## 允许修改

- 新增 `Tools/prepare_103_prop_anim.py`（纯 Python，无 unreal；输入哈希冻结：5 个 `.anm` + 7 个 `.mod`；输出 `Saved/CharMakePropAnim/gltf/<stem>.gltf`（7 个）与 `plan.json`/`ledger.json`；`--verify`）。
- `Tools/build_creation_scene.py`：道具段支持动画模型（导入 SkeletalMesh/Skeleton/AnimSequence；11 个 placement 用 `SkeletalMeshActor`；静态 `flower03` 不变）。
- `Tools/charmake_scene_check.py`：校验 11 个动画 actor（类/标签/位置/旋转/缩放/cast_shadow/SkeletalMesh/AnimSequence/AnimationSingleNode/AnimationData looping+playing）与 25 个静态 actor、材质槽绑定。
- 新增/改 `Saved/scratch/*`（pilot 导入、PIE 读回、截图脚本/参数）、`Saved/Screenshots/LXJ507_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 新资产（不入库）：`/Game/Moxiang/Skeletal/CharMakeProps/<stem>/...`（7 模型：SkeletalMesh/Skeleton/PhysicsAsset/AnimSequence，各模型复用既有 `M_LZ_103_PROP_*` MIC）。

## 禁止

- 不改 C++、不改 `L_CharMake` 的 20 组 arch / 地面 / 日光 / 预览角色 / 相机 / 面板；不改 `login_flower03` 的静态摆放及其静态网格；不删既有 `SM_LZ_103_PROP_*` 资产。
- 不改研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/`/`Saved/` 二进制。
- 不改静态网格导出器 / 角色导出器（`export_mod_gltf.py` / `export_mod_anim_gltf.py` 只读复用）；不把未验证的原作观感写成已验证。
- 批量资产（7 glTF → >12 资产）：先在 GUI 编辑器内 ≤12 条 pilot（`login_light00`、`login_flower00`），通过后全量用官方 `UnrealEditor-Cmd.exe -run=pythonscript`（GUI 关闭）执行，并再跑一次确认幂等。

## 执行步骤

1. `Tools/prepare_103_prop_anim.py`：按 `prepare_103_props.parse_mod_objects` + `material_metadata` 读 7 个 `.mod`（8 个静态模型里 `flower03` 无动画），按 `export_mod_anim_gltf.parse_anm` 读 `.anm`（`login_flower00/01/02` 共用 `login_flower00.anm`；tree/light/horse 各用自己的）；对象→joint（`Root` 恒等根 + 原骨骼 + 无骨骼模型里被 ANM 直接驱动的网格对象），绑定世界矩阵用 `.mod` `node_matrix`，刚性件每顶点权重 1.0 挂父骨骼/自身 joint，`20_horse_*` 的 `horse-01` 用 physique `bone_records`；顶点/法线/UV/绕序/材质索引沿用静态导出器（`needs_chunk_transform` + `(-x*0.01,y*0.01,z*0.01)` + `(u,1-v)` + 三顶点换序）；glTF 坐标换轴：平移 `(-x,y,z)*0.01`、四元数 `(-qx,qy,qz,qw)`（归一化）、缩放不变；时间 `(ticks-160)/4800`，时长 = `lastFrame/frameSpeed`；无 scale 轨但绑定 scale≠1 的 joint 补常量 scale 通道。自检：绑定姿态顶点与静态 glTF 顶点一致、首帧四元数≈绑定局部旋转、`PROP_ANIM: PASS models=7 animated=11 static=25`；`--verify` 字节一致。
2. Pilot（GUI 编辑器内，≤12 资产）：用 uepy 导入 `login_light00` 与 `login_flower00` 两个 glTF 到 `/Game/Moxiang/Skeletal/CharMakeProps/<stem>/`（Interchange，开 `import_skeletal_meshes`/`import_animations`）；读回 SkeletalMesh/Skeleton/AnimSequence 资产路径、骨骼数、动画长度（light 4.0 s / flower 4.9667 s）、材质槽；绑定 `M_LZ_103_PROP_*`。
3. 全量：`py Tools/editor_restart.py --action close --reason "..."` → `bash Tools/build_charmake_scene.sh`（commandlet 导入 7 个动画 glTF + 重建 `L_CharMake`，11 个 `SkeletalMeshActor` + 25 个 `StaticMeshActor`，第二遍幂等 0 新建）→ `Tools/EditorGuard.ps1 -Action restart` + `Tools/SetupLayout.ps1` + 打开 `L_CharMake`。
4. 读回与播放验证：`bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`；浮窗 PIE：11 个动画组件 `GetAnimationAsset()` = 对应 AnimSequence、`IsPlaying()`、`IsLooping()`、间隔 0.5 s 两次 `GetCurrentTime()` 推进（或 `GetPosition`），`charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`，`Screenshot` → `Saved/Screenshots/LXJ507_charmake_pie.png`；外景 `CaptureViewport(captureTransform)` 两张（间隔）或一张 → `Saved/Screenshots/LXJ507_exterior.png`；停 PIE。
5. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_103_prop_anim.py
# 期望：7 models ... PROP_ANIM: PASS models=7 animated=11 static=25
py Tools/prepare_103_prop_anim.py --verify
# 期望：PROP_ANIM: PASS models=7 animated=11 static=25
bash Tools/charmake_scene.sh   # 即 bash Tools/build_charmake_scene.sh（GUI 关闭）
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11 static=25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（含 anim=11/11 static=25/25）
bash Tools/uepy.sh Saved/scratch/lxj507_pie_anim_check.py   # 浮窗 PIE 中
# 期望：PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：5 个 `.anm` 与 7 个 `.mod` 的哈希冻结；7 个 skinned glTF 的确定性重建与 `--verify`；绑定姿态与静态网格顶点一致；30 fps 时间与循环时长；pilot 导入读回骨架/动画；commandlet 全量导入 + 幂等；`L_CharMake` 11 个 SkeletalMeshActor（标签/变换/投影/网格/动画/循环）与 25 个静态 actor、材质槽；PIE 播放推进；面板回归；日志/数据/工具/教训门禁。
- 盲区：未与固定客户端实际运行画面逐帧对照（循环相位/速度按 `.anm` 30 fps 推导）；客户端对无 scale 轨对象是否保持绑定 scale 属推断（按首帧=绑定姿态补齐）；`needs_chunk_transform` 沿用静态导出器启发式（未逐个核对被变换的树/灯子块）；非循环/一次性播放、`AnimatedMesh` 第四轨（morph/UV）未做；只在 L_CharMake 一个关卡验证。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 549 节；验收：PASS（`PROP_ANIM: PASS models=7 animated=11 static=25`；`CHARMAKE_SCENE: PASS failures=0` anim=11/11 static=25/25 skel_mesh_ok=7/7；`PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11`；`CHARMAKE_PANEL: PASS failures=0`）。
- 偏差与风险：未与客户端播放逐帧对照；花瓣循环首尾不闭合（数据本身）；无 scale 轨对象按"首帧=绑定姿态"补常量 scale；`needs_chunk_transform` 沿用静态导出器启发式；骨骼名被 GBK 解码成乱码（两侧一致可匹配，UE 轨道/骨骼名规范化后正常绑定）；PIE 读骨骼需瞬态设 `AlwaysTickPoseAndRefreshBones`（L082）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 549 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 8 节 / `Saved/Screenshots/LXJ507_*.png`
