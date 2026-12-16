# 任务卡：LXJ-471（map_rebuild · 17 号图 Map 域 CHR 特效）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（固定载荷 CHR/MOD/ANM 资料 + 官方 Material/MIC/StaticMesh 卡片 + 官方关卡 actor API）。
> 状态：`done`（2026-12-16 完成：数据计划/CHR 解析、7 资产 + 32 actor、读回/幂等/截图 PASS；偏差见「结果」）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`ffc6d4c`（LXJ-470 交接）。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-470；做 17 号图 **12 条 CHR 特效**（10 `fire.chr` + 2 `titan_smoke.chr`）+ **4 个 `Map_17_*` 的调研记录（本卡不摆）**。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-FX-17.md` / NEXT-SESSION。

## 唯一目标

把 17 号图 12 条 CHR 特效按固定载荷做成可在 `L_ReplicaMap17` 幂等重建的 UE 特效卡片，并把 4 个 `Map_17_*` 的语义现状写成数据记录：

- 数据侧：冻结 13 个输入（`fire.chr/.mod/.anm`、`titan_smoke.chr/.mod/.anm`、`17.hfl`、`Saved/ReplicaMap/17/map_objects.jsonl`、
  `Saved/ReplicaTexture/assets.jsonl`、4 个 `Map_17_*.mod`）；解析 CHR（`*MOD_FILE_NAME`/`*MOTION_NUM`/ANM/`*MATERIAL_NUM`）与 MOD
  （`replica_model_gltf.parse_mod`）确认：fire.mod 1 对象/4 顶点/2 三角/贴图 `skull_flame01.tga`、titan_smoke.mod 1 对象/8 顶点/4 三角/贴图 `smoke.tga`；
  12 行摆放来自 `map_objects.jsonl`（10 fire + 2 smoke，scale 0.7/1.0、旋转 0）；贴图解析到
  `/Game/Replica/Textures/Map/skull_flame01__dds` 与 `smoke__dds`。
- 资产（7 个，≤12，GUI 编辑器内官方路径，无需 commandlet/关编辑器）：
  - 2 个卡片 `StaticMesh`：`/Game/Replica/Map/17_Objects/FX/SM_Map17_FireCard`（79.69×227.17 cm，pivot 在底边）、
    `.../SM_Map17_SmokeCard`（209.58×592.79 cm，pivot 在底边），由 glTF 四顶点卡片经官方 `UAssetImportTask`+Interchange 导入；
  - 2 个 `UMaterial`：`M_Map17_Fire`（Additive/Unlit/TwoSided，4×2 帧图 30 fps、`Phase` 标量参数、emissive 1.6、底边 6% 淡出）、
    `M_Map17_Smoke`（Translucent/Unlit/TwoSided，8×4 帧图 6 fps、opacity=RGB·(0.30,0.60,0.10)×6.0、emissive 0.5）；
  - 3 个 `MaterialInstanceConstant`：`MI_Map17_Fire_Card{0,1,2}`，`Phase` = 0.0 / 0.37 / 0.71（三张交叉卡不同步）。
- 摆位：10 个 fire 点各 3 张交叉卡片（yaw 0/60/120、scale 1.0/1.06/1.12、位置 `(x,-z,y-18)`、标签 `MX_FLAME_<row>_<card>`）= **30 actor**；
  2 个 smoke 点各 1 张（scale 1.3、底边 = 地面 `HFL(x,z)` + 100 cm − 卡片高×0.26、标签 `MX_SMOKE_<row>`）= **2 actor**；共 **32 actor**。
  行数据 scale 0.7/1.0 不乘到卡片（与旧已验收 `build_fx.py` 一致，记入盲区）。
- `Map_17_*` 4 条：**不摆**；记录实测（chunk 数 19/64/20/92、原始包围盒 x 2.9k–46k cm、`NODE_TM` scale 1.0–3.72、translation 全 0、
  research 无 scatter 字段/触发规则）；旧管线因尺寸/覆盖明确排除。作为 LXJ-472 候选（需先证明 scatter 语义）。
- 读回：7 个资产（类/材质参数/父材质/Phase/MIC 引用/网格槽）、32 actor（标签/位置/旋转/缩放/网格/槽材质）；关卡
  106 mesh + 23 lighting + 121 props + 32 FX = **282 actor**；幂等 build/verify；火与烟截图；更新关卡 verify 契约（`LEVEL_FX: 32`）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 512 节。
- 固定载荷：`extracted/Map/{fire,titan_smoke}.{chr,mod,anm}`、`17.hfl`、`Saved/ReplicaMap/17/map_objects.jsonl`、`Saved/ReplicaTexture/assets.jsonl`。
- 旧已验收参照（只作数值/行为参照，不改文件）：`Tools/build_fx.py`（`FIRE_*`/`SMOKE_*` 常量、`sheet_uv`、火/烟材质图、`place_fire`/`place_smoke`、
  三张交叉卡 Phase 0/0.37/0.71、smoke 底边公式）；`Tools/replica_map_objects.py`（本工程固定载荷模式）；
  `Docs/MAP-OBJECTS-17.md`；研究区 `Reports/model-semantics-records.jsonl`（Map.pak 的 fire/titan_smoke/map_17_* 行）。
- 官方 UE 机制：`UAssetImportTask` + Interchange、`UMaterial` + `UMaterialEditingLibrary`（`create_material_expression`/`connect_material_expressions`/
  `connect_material_property`/`recompile_material`）、`UMaterialInstanceConstant`（`set_material_instance_parent`/`set_material_instance_scalar_parameter_value`）、
  `UStaticMesh::SetMaterial`、`UStaticMeshComponent::set_material`、`EditorActorSubsystem.spawn_actor_from_class`、
  `LevelEditorSubsystem.save_current_level()`。

## 官方 UE 机制三问

1. **官方机制**：客户端特效是单个四顶点面片 + 精灵表（fire.mod 4 顶点/2 三角、titan_smoke 8 顶点/4 三角）。UE 官方等价做法是
   `UMaterial`（Time 驱动的 UV 帧动画 + TextureSample）贴在 `StaticMesh` 卡片上；Niagara 是另一条官方路径，但源数据没有粒子/发射器，
   旧管线也按 owner 要求移除了 Niagara（`build_fx.py` 注释），本卡按“卡片 + 材质帧动画”的官方路径做；资产导入/材质/实例/槽位都用官方 API。
2. **官方叫什么 / 源码位置**：`UMaterialEditingLibrary`（`MaterialEditingLibrary.h`）、`UMaterial`/`UMaterialInstanceConstant`、
   `UAssetImportTask`（`AssetImportTask.h:25`）、`IAssetTools::ImportAssetTasks`（`IAssetTools.h:542`）、`UStaticMesh::SetMaterial`（`StaticMesh.h:2367`）、
   `LevelEditorSubsystem`（`LevelEditorSubsystem.h`）、`EditorActorSubsystem`。
3. **与现在差在哪**：`L_ReplicaMap17` 有 121 摆件 + 23 灯光，无任何特效 actor/材质/卡片；本卡新建 7 个 FX 资产与 32 actor，并把关卡契约扩到 282。

## 允许修改

- 新增 `Tools/replica_map_fx.py`、`Docs/MAP-FX-17.md`、`Docs/tasks/LXJ-471-map-fx-17.md`。
- `Tools/replica_map_verify.py`（关卡契约加 FX：32 `MX_FLAME_*`/`MX_SMOKE_*`，共 282，日志 `LEVEL_FX`）、`Tools/replica_map_lighting.py`
  （verify 允许 FX actor/动态 StaticMeshActor 数）、`Tools/audit_data.py`（SKILL token `replica_map_fx.py`）。
- `Docs/SKILL-MAP-RECON.md`（§1b/§6 FX 入口与契约）、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`/`MAP-MATERIALS-17.md`/`MAP-LIGHTING-17.md`/
  `MAP-OBJECTS-17.md`/`MAP-REBUILD-17.md`（下一步/契约同步）、`Assets/Map/log_allowlist.json`（只加查清警告并记上限）、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`（retro）。
- 本地（不入 git）：`Saved/ReplicaMapFx/17/**`、`Saved/Screenshots/**`、`/Game/Replica/Map/17_Objects/FX/**`（7 资产）、`/Game/Maps/L_ReplicaMap17.umap`。

## 禁止

- 不改固定载荷（`fire.*`/`titan_smoke.*`/`map_17_*`/`17.hfl`/`map_objects.jsonl`/`Saved/ReplicaTexture/**`/研究区）；不改 106 地图网格、121 摆件、23 灯光/氛围；
  不改 `L_Character`、`/Game/Moxiang/**`、`/Game/Replica/Map/17_Materials/**`、已有 `/Game/Replica/Map/17_Objects/{Meshes,Materials}`。
- 不摆 4 个 `Map_17_*`（本卡只写调研记录）；不建 collision/PlayerStart/玩法；不做其余 71 图/19 号图。
- 不重建关卡；不关闭/重启 GUI 编辑器；本卡 7 个新资产 ≤12，按 pilot 规模在运行中的 GUI 编辑器内经 `uepy.sh` 用官方 API 创建（无需 commandlet）。
- 不新增贴图（用已有 `/Game/Replica/Textures/Map/{skull_flame01,smoke}__dds`）；不复制客户端/旧 `build_fx.py` 的 Niagara；不改阈值/删检查；
  不跑 `Tools/RunGame.ps1`。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` in_progress。
2. 数据侧：`replica_map_fx.py --verify-inputs`（13 输入哈希、CHR 解析、MOD 尺寸/贴图、12 行、4 scatter 调研）→ 写 `Saved/ReplicaMapFx/17/fx_plan.json`
   与 `ledger.json`；`--convert` 写 2 个卡片 glTF（pivot 底边/UV 底=1）；`--verify` 重跑确定性。
3. GUI 编辑器中 `{"mode":"build"}`：确保 2 材质（清空旧表达式后按官方 MaterialEditingLibrary 重建图）→ 3 MIC → 导入 2 卡片 glTF →
   网格槽绑材质 → 清旧 `MX_FLAME_*`/`MX_SMOKE_*` → 摆 32 actor（卡片槽用 MIC/材质）→ 保存关卡 → 读回；`FX_BUILD: PASS`；重跑 `FX_RERUN_CHANGED: 0`。
4. `{"mode":"verify"}` 两次：资产/材质参数（blend/shading/two_sided/TextureSample 贴图/MIC parent+Phase）/32 actor/关卡 282/class counts →
   `FX_VERIFY: PASS`、第二次 `RERUN_CHANGED: 0`。
5. 关卡契约：`replica_map_verify.py` 加 `LEVEL_FX: 32` 与 250+32=282；`{"mode":"level"}` → `LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 /
   LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_REOPEN: PASS`；`replica_map_lighting.py` verify 允许 FX 仍 PASS。
6. 截图：火（旧相机 `08_fire`：10665,-9363,3590 yaw 180 pitch -3）→ `Saved/Screenshots/ReplicaMap17_fx_fire.png`；烟（旧 `09_smoke`：10395,-5174,3960
   yaw 90 pitch -2）→ `ReplicaMap17_fx_smoke.png`；默认机位复拍确认无破坏。结束停 `L_ReplicaMap17` 默认机位（`reset_view.py`），`Status.ps1` windows none。
7. 写 `Docs/MAP-FX-17.md`（CHR/MOD/ANM 资料表、火/烟卡片/材质参数表、32 actor 表、4 scatter 调研记录、复现命令+期望、覆盖/盲区）；
   同步 SKILL/DATA-MAP/MAP-*；`audit_data.py` 加 token；retro（如有新错误）；门禁 + NEXT-SESSION + handoff。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_fx.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / FIRE_ROWS: 10 / SMOKE_ROWS: 2 / FX_ROWS: 12 / SCATTER_ROWS: 4 / MAP17_SCATTER_NOT_PLACED: 4 / INPUTS: PASS
py Tools\replica_map_fx.py --convert
# GLTF_WRITTEN: 2 / FX_PLAN_SHA256: 3ed57255e66c55e5d3d13bf74ae292964d8f7f9bffd537eb6589ddb1d4d4ce2a / CONVERT: PASS
py Tools\replica_map_fx.py --verify
# RERUN_CHANGED: 0 / FX_PLAN_SHA256: 3ed57255e66c55e5d3d13bf74ae292964d8f7f9bffd537eb6589ddb1d4d4ce2a / FX_PLAN_VERIFY: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# MATERIALS_CREATED: 2 / MICS_CREATED: 3 / MESHES_IMPORTED: 2 / ACTORS_SPAWNED: 32 / FX_ACTORS: 32 / LEVEL_TOTAL_ACTORS: 282 / FX_BUILD: PASS
# 再跑：FX_ACTORS_REMOVED: 32 / MATERIALS_CREATED: 0 / MICS_CREATED: 0 / MESHES_IMPORTED: 0 / FX_RERUN_CHANGED: 0 / FX_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# ASSETS: 7/7 / FIRE_ACTORS: 30 / SMOKE_ACTORS: 2 / FX_ACTORS: 32 / FX_MISMATCH: 0 / PROBLEMS: 0 / LEVEL_TOTAL_ACTORS: 282 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / FX_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
# LEVEL_MANIFEST_SHA256: 9bd3385ce35a0eb026296c0d15a45001e18f0a736254e5e52c12afda57ebc709
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：13 输入哈希；CHR 文本解析（MOD/ANM/MATERIAL_NUM）；fire/titan_smoke MOD 尺寸/贴图名；12 行摆位与 32 actor 计划；2 卡片 glTF 重跑确定性；
  2 材质（blend/shading/two_sided/贴图表达式/Phase 参数）+ 3 MIC（parent/Phase）+ 2 网格槽 + 32 actor（标签/位置/旋转/缩放/网格/槽材质）读回；
  关卡 106+23+121+32=282 与 class counts；build/verify 幂等；截图与现场恢复；4 个 `Map_17_*` 的实测 chunk/包围盒/scale 记录。
- 盲区：CHR 引用的 ANM 没有解码（容器语义 research 未证明）；火/烟帧图数字（4×2@30fps、8×4@6fps、emissive/opacity、底边淡出、
  三卡交叉与 Phase）沿用旧已验收 `build_fx.py` 的视觉值，不是从 ANM 反解；行 scale 0.7/1.0 不乘到卡片；材质为规则图近似
  （无 wobble、无横向边缘淡出，旧版有）；只有截图证观感，不做像素阈值；`Map_17_*` 未摆（语义/尺寸未证明，见 `MAP-FX-17.md`）；
  不做 collision/可走性/PIE/玩法；Content（7 资产）与截图不入 git，可按本卡命令重建；重跑 `replica_map_import.py mode_level` 会清空
  lighting/props/FX，需重跑三个 build。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改材质/删检查/改期望值或非官方绕路掩盖。
材质图/导入失败先看日志（材质编译错误、表达式连接返回 False），不重启编辑器（规则 2b）。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 513 节（工作提交 + 指针提交）；验收：`INPUTS: PASS`（10 fire + 2 smoke + 4 scatter 调研）、
  `FX_PLAN: PASS`（`FX_PLAN_SHA256: 3ed57255…`）、`FX_BUILD: PASS`（2 材质 + 3 MIC + 2 卡片 + 32 actor，重跑 `FX_RERUN_CHANGED: 0`）、
  `FX_VERIFY: PASS`（`RERUN_CHANGED: 0`）、`LEVEL_REOPEN: PASS`（106/121/32/23 = 282）、灯光 verify 回归 PASS。
- 偏差：① 第一版截图火卡像悬空大柱/烟卡偏暗，因卡片 glTF UV 的 V 方向与旧 OBJ 卡片相反；改为底边 V=0、顶边 V=1、底边淡出按 V 后重拍
  （重新导入 2 网格，`mesh_imports.json` 记录哈希；L041）；② 7 个 FX 资产 ≤12，在 GUI 编辑器内官方 API 完成，未关编辑器/未走 commandlet；
  ③ 4 个 `Map_17_*` 只记录数据（chunk/包围盒/scale），语义未证明不摆；ANM 未解码、材质图是旧 `build_fx.py` 的简化版。
- 完整证据：`Docs/NEXT-SESSION.md` 第 513 节 / `Docs/MAP-FX-17.md`（截图 `ReplicaMap17_fx_{fire,smoke,plaza}.png`）
