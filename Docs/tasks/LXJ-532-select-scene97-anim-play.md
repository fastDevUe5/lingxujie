# 任务卡：LXJ-532（character · 97 动画导入与播放：2 个 `*_anim.gltf` → SkeletalMesh/AnimSequence，10 个 SkeletalMeshActor 循环，9 个静态不变）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`85a4cd4`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 LXJ-531 落盘的 2 个动画 glTF 真正导入 `L_CharSelect` 并循环播放（沿用 LXJ-507 已验收的官方 SkeletalMesh + AnimSequence 路径）：

- 扩展 `Tools/build_select_scene97.py`：
  - 按 `Assets/Map/scene97/97_anim_layout.json`（2 models `star_001`/`97_titan_mang`，10 animated placements，9 static）：
    - 官方 Interchange（`AssetImportTask`，同 `build_creation_scene.import_anim_prop`，源 `Assets/Moxiang/ue_import/select_scene97/<stem>_anim.gltf`）导入 2 个动画模型到 `/Game/Moxiang/Skeletal/SelectScene97/<stem>_anim/<stem>_anim/SkeletalMeshes/SK_LZ_97_OBJ_<GLTF_STEM>_ANIM`（即 `SK_LZ_97_OBJ_STAR_001_ANIM`、`SK_LZ_97_OBJ_97_TITAN_MANG_ANIM`）+ `_Anim`/`_Skeleton`/`_PhysicsAsset`；已存在则复用，不重建（约 10 个新资产 ≤12，编辑器内 `bash Tools/uepy.sh Tools/build_select_scene97.py` 完成，无需关编辑器/commandlet）。
    - 骨骼网格材质槽绑定到既有对象 MIC：`M_LZ_97_OBJ_STAR_001`（star）/ `M_LZ_97_OBJ_TITANA_V3_C`（titan），用 `USkeletalMesh.materials`（`unreal.SkeletalMaterial`）重写并在网格资产上保存（同 `build_creation_scene.bind_anim_slots`）；不删 Interchange 生成的 `Materials/<slot>` 占位资产。
    - `M_LZ_97_OBJ_STAR_001` 与 `M_LZ_97_OBJ_TITANA_V3_C` 两个 MIC 补 `MATUSAGE_SKELETAL_MESH` override（`MEL.has_material_usage` / `set_material_usage_override(mic, MATUSAGE_SKELETAL_MESH, True, True)` + 保存，L104 官方路径），其余 MIC/母材质不改。
    - 10 个 animated placements（line 13 `97_titan_mang`、line 22–30 `star_001`）由 `StaticMeshActor` 换成 `SkeletalMeshActor`：同 label `MX_LZ_97_OBJ_<MODEL>_L<line>`、location/yaw/scale/cast_shadow 取 `97_objects_layout.json` 的 `proposed`；`SkeletalMeshComponent`：`set_skeletal_mesh_asset`、`AnimationMode=ANIMATION_SINGLE_NODE`、`AnimationData`（`anim_to_play=<Anim>`、`saved_looping=True`、`saved_playing=True`、`saved_position=0.0`、`saved_play_rate=1.0` 持久化）+ `set_animation` + `play(True)`；9 个 static placements（fire 8 + wood_lamp01 1）保持 `StaticMeshActor` 与 LXJ-529/530 行为（含 fire 的 `M_LZ_97_OBJ_FIRE`）。`L_CharSelect` 仍 42 actors（18 arch + 19 objects + 4 灯 + 相机）；旧静态 `SM_LZ_97_OBJ_STAR_001`/`SM_LZ_97_OBJ_97_TITAN_MANG` 保留不删但不再放置；构建摘要行格式不变。
  - `Tools/select_scene97_check.py` 扩展：读 `97_anim_layout.json`；2 个骨骼网格/动画资产存在（`SkeletalMesh`/`AnimSequence`、`sequence_length` 对 `duration_s` ±0.01、`skeleton` 非空、材质槽读回=预期 MIC，含槽名含 `star_001_tga`/`titana_v3_c_tif` 的子串匹配）；两个 MIC 具有 `MATUSAGE_SKELETAL_MESH` 使用与 override；10 个 animated actor 为 `SkeletalMeshActor`（label/mesh/anim 资产路径/`ANIMATION_SINGLE_NODE`/`animation_data` 四项/时长/location/scale/yaw/cast_shadow）；9 个 static actor 原检查保留；42 actors；摘要行不变（`arch=18/18 objects=19/19 … actors=42`）。
- 浮窗 PIE 播放验证：新增 `Saved/scratch/lxj532_pie_anim_check.py`（同 LXJ-507 `lxj507_pie_anim_check.py` 两阶段采样，瞬态 `visibility_based_anim_tick_option=ALWAYS_TICK_POSE_AND_REFRESH_BONES` 只设 PIE 实例）：10 个 `SkeletalMeshActor` 的 mesh/anim 名、单节点、`is_playing`、`saved_looping/playing`、rate、`sequence_length`、时间 `get_position()` 推进与环绕、骨骼位姿变化（至少一根骨移动/转动）；两次调用隔约 1.2 s → `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`；`select_panel_check.py` PASS；截图 `Saved/Screenshots/LXJ532_select_scene97_anim.png`（+ 必要时第二张）目视 Titan 叠加姿态/星点正常、无默认灰材质。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 573 节（LXJ-531）、`Docs/CREATION-SCENE-RESEARCH.md` §8（LXJ-507 动画道具管线）、§31（LXJ-531 数据）。
- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Assets/Map/scene97/97_anim_layout.json`、`Assets/Map/scene97/97_objects_layout.json`。
- `Tools/build_creation_scene.py`（`import_anim_prop`/`anim_asset_paths`/`bind_anim_slots`/`place_animated_prop`/`ensure_skeletal_usage`）、`Tools/charmake_scene_check.py`、`Saved/scratch/lxj507_pie_anim_check.py`。

## 允许修改

- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、新增 `Saved/scratch/lxj532_pie_anim_check.py`（及 scratch 探针）。
- **范围调整（LXJ-532 实测发现，允许修数据）**：`Tools/prepare_select_scene97_anim.py` 与重新生成的 `Assets/Moxiang/ue_import/select_scene97/{star_001_anim,97_titan_mang_anim}.gltf`、`Assets/Map/scene97/97_anim_layout.json`——LXJ-531 复用的 `prepare_103_prop_anim.build_model` 输出的 `inverseBindMatrices` 相对 glTF 2.0 列主序是转置的（row-vector 逆矩阵原样写入），Interchange 按标准列主序读入后蒙皮顶点被错误变换（PIE 截图 titan 蓝色部件被拉成巨大翼状、星点错位；数学验证 `W*IBM_col≠I`、转置后 `W*IBM=I` 误差 1e-7；t=0 蒙皮 bbox 恢复到静态 bounds）。本卡只在本脚本导出后把 IBM 转置回标准列主序并加 `world_bind*IBM==I` 自检，**不改共享的 `prepare_103_prop_anim.py`**（其输出同病，记入发现与下一卡候选）。
- `Content/` 生成资产（不入库）：`/Game/Moxiang/Skeletal/SelectScene97/...`（2 glTF ≈10 资产：SkeletalMesh/Anim/Skeleton/PhysicsAsset/Materials 占位）、`M_LZ_97_OBJ_STAR_001`/`M_LZ_97_OBJ_TITANA_V3_C` 加 skeletal usage override、`L_CharSelect` 重存（42 actors：10 SkeletalMeshActor + 9 StaticMeshActor）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§32）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（`L_CharSelect` 行）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lesson/WORKFLOW-CORE（有新教训时）。
- `Saved/Screenshots/LXJ532_*.png`。

## 禁止

- 不改 C++；不改 18 arch / 4 灯 / `SelectScene97Camera` / 42 actor 数量；不改 9 个 static actor 的位置/材质/`M_LZ_97_OBJ_FireCard`；不改 `97_objects_layout.json`/`prepare_select_scene97_objects.py`（只读）；`97_anim_layout.json`/`*_anim.gltf` 仅允许上述 IBM 修正重生成，其它字段/几何/通道不变。
- 不修改已有母材质（`M_LZ_97_OBJ_Additive`/`M_LZ_97_OBJ_FireCard`/`M_Moxiang_Building*`）；不改 `Tools/prepare_103_prop_anim.py`/`export_mod_anim_gltf.py`/`build_creation_scene.py`（共享导出器的同类问题另卡处理）；不删旧静态 `SM_LZ_97_OBJ_*` 或 Interchange 占位资产（本轮错误导入的 `Skeletal/SelectScene97` 资产可删除重导）。
- 不导出/播放 fire/wood_lamp morph/UV 轨；不跑 `RunGame.ps1`；不改窗口尺寸位置；不提交 `Content/`；不碰研究区写操作。
- 资产导入 ≤12（2 glTF ×5 ≈10）：编辑器内 `bash Tools/uepy.sh Tools/build_select_scene97.py` 完成；若实际资产数 >12 或编辑器导入失败两次，停下写卡点报告再决定是否 commandlet（按 sanctioned close 流程，不擅自 taskkill/Stop-Process）。
- 同一问题两轮没有新证据就停；不擅自关闭编辑器。

## 执行步骤

1. 扩展 `Tools/build_select_scene97.py`（动画导入/槽绑定/MIC usage/animated placement 分支/日志）与 `Tools/select_scene97_check.py`；写 `Saved/scratch/lxj532_pie_anim_check.py`；`py -m py_compile`。
2. `bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (… objects=19/19 obj_textures=6/6 obj_materials=6/6 … actors=42 saved=True)` + 动画导入日志（首次 2 模型/10 actor animated）；`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`。
3. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）：`bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py` 两次（隔 ~1.2 s）→ phase1 记录 / phase2 `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`；`bash Tools/uepy.sh Tools/select_panel_check.py` → PASS；Snapshot 取本次 PIE ref（不猜旧 ref）→ `SlateInspectorToolset.Screenshot` → `Saved/Screenshots/LXJ532_select_scene97_anim.png`；目视 Titan 叠加姿态/星点/无默认灰材质；`StopPIE` → `Status.ps1`（level L_CharSelect 42 actors、camera 11500,-8400,1400 yaw -120 pitch -6.2、windows none）。
4. 文档 + 教训（有返工才加）+ 门禁 → commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/build_select_scene97.py
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 浮窗 PIE 第 1 次
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 隔 ~1.2 s 第 2 次
# 期望（第 2 次）：SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0
bash Tools/uepy.sh Tools/select_panel_check.py   # 浮窗 PIE L_CharSelect
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：2 个动画 glTF 经官方 Interchange 导入的 SkeletalMesh/AnimSequence（名称/时长 ±0.01/骨骼/材质槽绑定=`M_LZ_97_OBJ_STAR_001`/`M_LZ_97_OBJ_TITANA_V3_C`）；两个 MIC 的 SkeletalMesh usage + override 读回；10 个 `SkeletalMeshActor`（类别/label/mesh/anim/单节点/AnimationData 四项/变换/cast_shadow）；9 个静态 actor 回归（含 fire 材质）；42 actors；浮窗 PIE 播放/循环/时间推进/骨骼位姿变化 10/10；面板检查 + 截图目视；门禁。
- 盲区：动画播放时间/速度沿用 ANM 30 fps 推导（未与客户端画面逐帧对照）；`star_001` 19.93 s 循环内相对首帧最大位移 3.96–9.04 m、`97_titan_mang` 2.8 s 循环闭合差最大 6.23° 属数据原样；PIE 相位读回对 PIE 实例瞬态设 `ALWAYS_TICK_POSE_AND_REFRESH_BONES`（同 LXJ-507 L082，不改保存值）；导入占位 `Materials/` 资产未删；`fire.anm`/`wood_lamp01.anm` morph/UV 轨未做；灯光/机位仍推断；未打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 574 节；验收：`SELECT_SCENE97_BUILD: PASS (… objects=19/19 obj_textures=6/6 obj_materials=6/6 … actors=42 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`、`SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`、`SELECT_SCENE97_ANIM_SKIN_VERIFY: PASS (star bind_err=2.3e-07 max_move=9.04m; titan bind_err=9e-08 max_move=0.86m)`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Tools/prepare_select_scene97_anim.py`（IBM 转置回列主序 + 自检）、重新生成 `*_anim.gltf`/`97_anim_layout.json`、`Saved/scratch/lxj532_pie_anim_check.py`/`lxj532_verify_anim_skin.py`；`L_CharSelect` 10 `SkeletalMeshActor` + 9 静态（42 actors）；两个 MIC skeletal usage；allowlist +1（count 4 自删重导警告）；文档 §32 + §31 更正。
- 盲区：未逐帧对照原作；titan 循环闭合 6.23°、star 全帧位移 9.04 m 为数据原样；star 9 actor 同相位；占位 Materials 未删；fire/wood morph/UV 未做；**LXJ-507 共享导出器同病未修（下一卡）**；未打包。
- 完整证据：`Docs/NEXT-SESSION.md` 第 574 节；截图 `Saved/Screenshots/LXJ532_select_scene97_anim.png`、`LXJ532_select_scene97_anim_b.png`。
