# 任务卡：LXJ-715（P2-02 原版 103 外景摆件局部场景样张）

> owner/agent：`lead`
> 等级：L2 核心（P2 样张）
> 状态：`done`
> scope：`p2_scene_sample`

## 唯一目标

执行 `Docs/plans/original-client-replica-plan.md` §6 的 P2-02：取固定原始 `extracted/Map/103.map` 的 36 个 `GX_OBJECT` 摆件行与 8 个原版 MOD（`login_flower00..03` / `login_tree00` / `login_light00` / `20_horse_01` / `20_horse_02`，sha256 冻结自 `Saved/CharMakeProps/plan.json` 并经本卡第一步复核），经官方 headless 管线：①确定性转 8 个 glTF×2 次（字节一致）→ ②官方 `AssetImportTask + InterchangeGenericAssetsPipeline`（`import_materials=false`、`import_textures=false`、不导入动画、`replace_existing=false`）导入到隔离目录 `/Game/OriginalClient/P2/scene103`（预期 8 个 StaticMesh，≤12 包）→ ③官方只读读回（`StaticMesh.get_static_mesh_description(0)` 顶点/三角形/UV/槽/包围盒与 glTF 对账）→ ④官方编辑器 API 建隔离样张地图 `/Game/Maps/OriginalClient/L_OriginalClient_P2Scene`（36 个 StaticMeshActor 按 103.map 原位置/旋转/缩放放置 + 诊断相机 + 灯光；`skeletal` 角色样张属 LXJ-714 不混入）→ ⑤`Tools/original_import/p2_scene.py --check` 输出 `ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0` + 自测负例 + 账本/schema/报告。材质/贴图（未证）、103.stm 建筑（UV 朝向 11 组 holdout）、103.hfl 地面（A09 holdout）**不在画面里冒充**，记为 holdout；不改 P1/P2-01 资产。

## 先读

- `Docs/workflow/current.json`（LXJ-714 done，next_candidates[0]=p2_scene_sample）
- 本卡
- `Docs/plans/original-client-replica-plan.md` §6（§6.1-§6.7）
- `Docs/NEXT-SESSION.md` 最新一节（`Select-String '^## '` 定位）
- `Docs/reports/LXJ-714-p2-character-sample-report.md` 与 P2-01 账本 `Assets/OriginalClient/manifests/p2-character-ledger.json`（同一门禁/账本/自测模式）
- `Saved/CharMakeProps/plan.json`（旧 103 摆件数据侧：input_hashes / models / placements；本卡只读参照）
- 官方读回用法：`Tools/replica_map_verify.py`（`get_static_mesh_description`、顶点/三角形/UV/槽/包围盒）；旧 103 摆件导入：`Tools/build_creation_scene.py:722-754`

## 允许修改

- `Assets/OriginalClient/manifests/` 下新增 `p2-scene-plan.json`、`p2-scene-ledger.json` 及各自 `.schema.json`。
- `Assets/OriginalClient/converted/p2/scene103/` 下新增 8 个 glTF；不覆盖 P1 与 P2-01 转换产物。
- `Tools/original_import/` 下新增 P2 场景脚本（`p2_scene.py`、`export_p2_scene_gltf.py`、`ue_p2_scene_import.py`、`ue_p2_scene_readback.py`、`ue_p2_scene_map.py`）；不改变 P1/P2-01 既有默认行为。
- `Content/OriginalClient/P2/scene103/`（8 个 UE 包）与 `Content/Maps/OriginalClient/L_OriginalClient_P2Scene.umap`（隔离区）。
- `Saved/OriginalClient/p2-02/` 运行输出；`Saved/Screenshots/` 可选证据截图。
- `Docs/reports/LXJ-715-p2-scene-sample-report.md`；本卡；`Saved/AgentScratch/` 收口用。
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅经 `py Tools/handoff.py --spec ...` 写指针提交）。

## 禁止

- 不联网、不运行原客户端/官方服、不修改固定源（研究区只读）。
- 不导入贴图/材质/hfl/103.stm/其他地图；不把 candidate-only 文件、方块占位、自造美术/程序材质/自造字体控件替代原版；`placeholder_refs=0`。
- 不改/删/覆盖 P1（7 包）与 P2-01（7 包 + 地图）既有资产与账本字段；不覆盖 `Content/Map/LingXuJie.umap` 与方块验证资产。
- 不把诊断相机、raw bbox、摆件坐标写成原版运行时相机/FOV/身高/玩法真值（`runtime_claims=0`）。
- 不打开 GUI 编辑器做批量保存；headless `UnrealEditor-Cmd.exe -unattended -nop4 -nosplash -nullrhi -NoSound` 可调用；不擅自关闭正在运行的编辑器（pid 16696）。
- 不改窗口布局；若用 MCP 截图必须还原默认视角；不新增与 P2-02 无关的资产。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`。
2. 冻结输入：复核 9 个源文件 sha256（`103.map` + 8 MOD）与旧 plan `input_hashes` 一致；写 `Assets/OriginalClient/manifests/p2-scene-plan.json`（scope/sample/policy/conversion/ue_import/readback/map/holdouts）与 schema。
3. 确定性转换：`py Tools/original_import/p2_scene.py --convert` 调 `export_p2_scene_gltf.py`（复用 `Tools/prepare_103_props.py` 的 `material_metadata`/`needs_tif_v_flip`/`parse_mod_objects` 与 `Tools/export_mod_gltf.py` 的 `build_gltf`，`bake_base=False`，按 TIF 模型 flip_v / DDS-TGA raw，材质按 texture stem 去重）两次独立子进程到 `run1`/`run2`，字节一致后复制 run1 到 `Assets/OriginalClient/converted/p2/scene103/<stem>.gltf`；记录每模型 sha/bytes/vertices/triangles/primitives/material_names/bounds。
4. 官方 headless 导入：`py Tools/original_import/p2_scene.py --import` 写 run-spec 并运行 `ue_p2_scene_import.py`（目标 `/Game/OriginalClient/P2/scene103`，`destination_name` 用文件 stem，`import_materials=false`、`import_textures=false`、`import_animations=false`、`import_skeletal_meshes=false`、`replace_existing=false`）；断言 Registry 8 个包全为 StaticMesh 且名字/类/根路径符合、包数 ≤12、Content 目录生成 8 个 uasset、无多余 Material/Texture 包。
5. 官方只读读回：`py Tools/original_import/p2_scene.py --readback` 构建读回输入（每模型 glTF 解析出的位置/UV/三角形/材质槽/包围盒期望 + 容差）并运行 `ue_p2_scene_readback.py`：对每包 `get_static_mesh_description(0)` 读 `get_vertex_count/get_triangle_count/get_vertex_instance_count`、逐顶点 `get_vertex_position` 与期望位置（glTF→UE=(x,y,z)*100 轴重排 (x,z,y)）比对、逐三角形顶点 ID/绕序与期望顶点 ID 序比对、逐角 UV 与 glTF UV 比对、`get_num_uv_channels(mesh,0)==1`、`static_materials` 槽名逐一比对、`get_bounds()` 中心/半长与期望包围盒比对、材质绑定全部为默认占位（无真实材质资产）；输出 readback-output 与 evidence。
6. 样张地图：`py Tools/original_import/p2_scene.py --map` 运行 `ue_p2_scene_map.py`：官方 `LevelEditorSubsystem.new_level` → `EditorActorSubsystem.spawn_actor_from_class(unreal.StaticMeshActor, ...)` 36 次（label=`MX_LZ_103_PROP_<STEM>_<line>`，location=(x,-z,y) cm，rotation yaw=`(180-deg(angle))%360`，scale=(sx,sz,sy)；`set_static_mesh`；阴影按 flags&0x2 设 `cast_shadow=false`）+ 诊断相机 `P2_SceneDiagCamera` + `P2_SceneDiagSun`/`P2_SceneDiagSky` → `save_current_level` → 保存到 `Content/Maps/OriginalClient/L_OriginalClient_P2Scene.umap`；输出 map-output 记录 39 actor 与每 actor 的 mesh/location/rotation/scale。
7. 账本/门禁/自测：`--assemble` 生成 `p2-scene-ledger.json`（staging_only=true、formal_import_admitted=false、runtime_claims=0、placeholder_refs=0、全部 holdouts 未证、verdict=pass、P1/P2-01 基线 sha 不变）；`--check` 打印 `ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0`；`--self-test` 构造 ≥12 条负例（少 1 mesh/少 1 摆件/摆件坐标或旋转或缩放被改/槽数被改/readback 顶点或 UV 超差/包围盒超差/formal_import_admitted=true/runtime_claims>0/引用方块占位/候选文件被引用/map 缺 actor/缺失 P2 mesh 包/地图被换成占位/账本 verdict 被改/plan sha 不符/P1 包被改）全部必须被拒，打印 `ORIGINAL_REPLICA_P2_SCENE: SELF-TEST <N> false promotions rejected`。
8. 写报告 `Docs/reports/LXJ-715-p2-scene-sample-report.md`（官方机制与源码出处、逐项断言/计数/误差、地图与 actor 表、负例表、holdout/盲区/硬边界）。
9. 收口：卡结果改 `done`（≤5 行），工作提交 `git commit`；`py Tools/preflight.py` → ready、`bash Tools/log_scan.sh` → `RESULT: 0`、`bash Tools/audit_tooling.sh` → `RESULT: clean`；写 `Saved/AgentScratch/handoff.json`（status=done，next_task 指向 p2_ui_panel_sample 卡）并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；timeline 标记 p2-02-scene done、p2-03-ui active。

## 验收命令与期望

```
py Tools/original_import/p2_scene.py --check
# 期望：ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0

py Tools/original_import/p2_scene.py --self-test
# 期望：ORIGINAL_REPLICA_P2_SCENE: SELF-TEST <N> false promotions rejected（N≥12）

py Tools/preflight.py
# 期望：PREFLIGHT: ready

bash Tools/log_scan.sh
# 期望：RESULT: 0

py Tools/original_import/p2_character.py --check
# 期望仍为：ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0

py Tools/audit_original_import.py --phase P1 --strict
# 期望仍为：ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0
```

## 覆盖范围与盲区

- 覆盖：8 个 103 原版 MOD 的确定性 glTF 转换、官方 headless Interchange 导入为 StaticMesh、几何/UV/槽名/包围盒的官方只读读回对账、36 个摆件按 103.map 原变换放进隔离样张地图。
- 盲区：不覆盖材质/贴图绑定（holdout，默认引擎材质）；不覆盖 103.stm 建筑（UV 朝向 11 组 default_unverified holdout）、103.hfl 地面（A09 holdout）、Lumen/光照/后处理像素级外观；不验证运行时性能/碰撞/导航/玩法（runtime_claims=0）；不覆盖其他地图（17 等）与角色样张（LXJ-714 已独立验收）；不验证原客户端运行时；不覆盖 B 类 owner 决策。

## 止损

- 官方 headless 导入/读回/关卡创建连续两次失败且原因无法定位：停手，写卡点报告（官方路径、命令、证据、2–3 个怀疑原因、A/B 建议），卡保持 `in_progress` 并记 `blocked`。
- 若发现必须导贴图/材质、改 P1/P2-01 资产或把未证项（103.stm/hfl）放进画面才能过门禁：停手，不扩大范围，不伪造 PASS。
- 需要关闭正在运行的编辑器/可见窗口：记录并停手。
- 单次导入超过 12 包或需要 GUI 批量保存：缩小样本或走官方 headless 并记录。

## 交接

- 完成后写 `Saved/AgentScratch/handoff.json` 并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`，`status=done`，`next_task` 指向 `p2_ui_panel_sample` 卡，`next_candidates` 保留 p2_stage_gate 与剩余 holdout/owner 候选。

## 结果（≤5 行）

- 完成：8 个原版 MOD 确定性转换（run1==run2）→ 官方 headless Interchange 导入 8 个 StaticMesh → 官方只读读回 8/8 → 隔离样张地图 `L_OriginalClient_P2Scene` 放 36 个摆件 + 诊断相机/灯光；staging_only，正式导入未开放。
- 验收：`--check` → `ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0`；`--self-test` → `SELF-TEST 24 false promotions rejected`；preflight ready、log_scan RESULT: 0、audit_tooling clean、P2-01 与 P1 回归仍 PASS。
- 完整证据、误差与盲区见 `Docs/reports/LXJ-715-p2-scene-sample-report.md`；账本 `Assets/OriginalClient/manifests/p2-scene-ledger.json`；NEXT-SESSION 第 758 节。
