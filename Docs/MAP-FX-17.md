# 17 号图 Map 域 CHR 特效与 `Map_17_*` 调研（LXJ-471）

> 工具：`Tools/replica_map_fx.py`；卡：`Docs/tasks/LXJ-471-map-fx-17.md`。
> 研究区基线：`607c9f4`；工程基线：`ffc6d4c`（LXJ-470 交接）；UE 5.8.4；日期：2026-12-16。
> 前置卡：`MAP-IMPORT-17.md`（几何）、`MAP-MATERIALS-17.md`（材质）、`MAP-LIGHTING-17.md`（灯光）、`MAP-OBJECTS-17.md`（摆件）。
> **LXJ-480 更新（2026-12-16）**：`L_ReplicaMap17` 最终 **287 actor**（含 LXJ-480 的 `MX_PLAYERSTART`）；106 STM+terrain
> 已启用 complex-as-simple 碰撞；见 [`MAP-COLLISION-17.md`](MAP-COLLISION-17.md)。本文“碰撞/可走性/PIE 未做”是 LXJ-471 当时状态。

## 1. 结论

- **12 条 CHR 特效**：10 `fire.chr` + 2 `titan_smoke.chr`（`GX_OBJECT` 行 131–140 与 130、141）。
  CHR 是文本引用：`fire.chr` → `fire.MOD` + `fire.ANM`（`*MOTION_NUM 1`、`*MATERIAL_NUM 0`）；
  `titan_smoke.chr` → `Titan_smoke.MOD` + `Titan_smoke.ANM`（同结构）。
- **7 个新资产**（全部在 `/Game/Replica/Map/17_Objects/FX/`，≤12，在运行中的 GUI 编辑器内经官方 API 创建，不关编辑器/不走 commandlet）：
  - `M_Map17_Fire`（Additive / Unlit / TwoSided，`Phase` 标量参数，4×2 帧图 30 fps，emissive 1.6，底边 6% 淡出，`disable_depth_test`）；
  - `M_Map17_Smoke`（Translucent / Unlit / TwoSided，8×4 帧图 6 fps，opacity = RGB·(0.30,0.60,0.10)×6.0，emissive 0.5）；
  - `MI_Map17_Fire_Card{0,1,2}`（父 `M_Map17_Fire`，`Phase` = 0.0 / 0.37 / 0.71）；
  - `SM_Map17_FireCard`（79.69×227.17 cm 卡片，2 三角，pivot 在底边）、`SM_Map17_SmokeCard`（209.58×592.79 cm，2 三角，pivot 在底边）。
  - 贴图用已有的 `/Game/Replica/Textures/Map/skull_flame01__dds` 与 `smoke__dds`（MOD 取名 `skull_flame01.tga`/`smoke.tga`，
    固定载荷 Map 桶只有同 stem 的 `.dds` 候选；本卡不新建贴图）。
- **32 个 actor**：10 个 fire 点 × 3 张交叉卡（yaw 0/60/120、scale 1.0/1.06/1.12、位置 `(x,-z,y-18)`、槽材质为
  `MI_Map17_Fire_Card{0,1,2}`，标签 `MX_FLAME_<row>_<card>`）= **30**；2 个 smoke 点各 1 张（scale 1.3、底边 =
  `HFL(x,z)` + 100 cm − 卡片高×0.26、槽材质 `M_Map17_Smoke`，标签 `MX_SMOKE_<row>`）= **2**。
- 关卡 `L_ReplicaMap17` 现为 **282 actor** = 106 地图网格 + 23 灯光/氛围（LXJ-469）+ 121 摆件（LXJ-470）+ **32 FX**；
  `replica_map_verify.py --level` → `LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCAFFOLD_ACTORS: 23 /
  LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS`。
- **`Map_17_*` 4 条：不摆**。实测 MOD 是已经烘焙到世界坐标的植被块：chunk 19/64/20/92、顶点 36,404/57,568/38,216/76,590、
  三角 18,202/30,304/19,108/40,480，原始包围盒 x 2.86k–46.45k cm、y 1.08k–8.83k、z 0.63k–47.32k，`NODE_TM` 局部缩放
  0.91–3.77；`map_objects.jsonl` 4 行 translation 全 0、flags 1000002/1000006 语义未解码；研究区没有 scatter 字段/触发规则。
  旧已验证管线因尺寸/覆盖明确排除。本卡只记录数据（`fx_plan.json` 的 `scatter_research`），留给下一卡先证明 scatter 语义。
  后续 **LXJ-472** 已证明它们是世界坐标烘焙植被并摆成 4 mesh + 4 actor（关卡 286，见 [`MAP-SCATTER-17.md`](MAP-SCATTER-17.md)）。
- **门禁**：`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`preflight.py` → `PREFLIGHT: ready`；`log_scan.sh` → `RESULT: 0`；
  `audit_tooling.sh` → `RESULT: clean`；`harvest_skill.py --check` → up to date；retro L041（卡片 UV 的 V 方向）。
- **截图**：火（旧相机 `08_fire`：10665,-9363,3590 yaw 180 pitch -3）`Saved/Screenshots/ReplicaMap17_fx_fire.png`；
  烟（旧 `09_smoke`：10395,-5174,3960 yaw 90 pitch -2）`…_fx_smoke.png`；默认机位复拍 `…_fx_plaza.png`。
  编辑器停在 `L_ReplicaMap17` 默认机位 `(8950,-6200,3900) yaw 0 pitch -2`，`Status.ps1`：`actors 282`、`default view: yes`、`windows: none`。

## 2. 固定输入（只读；哈希冻结在工具里）

| 输入 | SHA-256 |
| --- | --- |
| `extracted/Map/fire.chr` | `fb371102d009a6d585b34f6705e61b9669ef915977c82a1b6b50e6664635f3fd` |
| `extracted/Map/fire.mod` | `1f49b1726f2c6f7e48fa651f502814698c240993b3f32b006ca4a80bbc973063` |
| `extracted/Map/fire.anm` | `ba02223b39f099cb771afd93489c776a6c514fe30f823dad5965e715b7665b8c` |
| `extracted/Map/titan_smoke.chr` | `64674a5e3a1254be9453ea6d20dabea1e5efc5f6d4e802e5e9cc1e484ac8d8ac` |
| `extracted/Map/titan_smoke.mod` | `78ea847bdbdf34d24d6bee79c1e46e983cc5d22296cc545e73de11ae4711ff1c` |
| `extracted/Map/titan_smoke.anm` | `ccbafd526306828c36c02e27fd59f3e6f5bd19f3e32500c5a48a15fcca9f9cab` |
| `extracted/Map/17.hfl` | `2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8` |
| `Saved/ReplicaMap/17/map_objects.jsonl` | `ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9` |
| `Saved/ReplicaTexture/assets.jsonl` | `d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd` |
| `extracted/Map/map_17_greenbush.mod` | `7cc12f3f644d5622bf18d3e670042a5f8451c847302acb0a265f4d6214929aca` |
| `extracted/Map/map_17_greentree.mod` | `4a9b9c61f6675ac967c26af5e6715cb16aae3611d57f665977c74b3a14d3f63f` |
| `extracted/Map/map_17_redbush.mod` | `9d88eb116dba150e640dff2d050f39a7299fdcc1ea0fb7d1bb4944458a57dae0` |
| `extracted/Map/map_17_redtree.mod` | `cadf0296317382e0eb4be05d9cabf9ac06c0842b6e5912506b584d1056419583` |

## 3. CHR / MOD 资料

| 文件 | 内容 |
| --- | --- |
| `fire.chr` | `*MOD_FILE_NAME fire.MOD`；`*MOTION_NUM 1`；`fire.ANM`；`*MATERIAL_NUM 0` |
| `titan_smoke.chr` | `*MOD_FILE_NAME Titan_smoke.MOD`；`*MOTION_NUM 1`；`Titan_smoke.ANM`；`*MATERIAL_NUM 0` |
| `fire.mod` | 1 网格对象（`pf00`）、4 顶点 / 2 三角、包围盒 79.69×227.17×0 cm；材质 1 个，贴图 `skull_flame01.tga` → `/Game/Replica/Textures/Map/skull_flame01__dds` |
| `titan_smoke.mod` | 1 网格对象（`tail`）、8 顶点 / 4 三角、包围盒 209.58×592.79×209.58 cm；材质 1 个，贴图 `smoke.tga` → `/Game/Replica/Textures/Map/smoke__dds` |

- `fire.anm`（1,216 B）/ `titan_smoke.anm`（2,872 B）只作为输入冻结与 CHR 引用核对；**ANM 没有解码**，火/烟的帧图动画
  （4×2@30fps、8×4@6fps 等）沿用旧已验收 `Tools/build_fx.py` 的视觉值（见盲区）。
- MOD 的原始 UV 是单帧小区域（fire u 0.004–0.244 / v 0.505–0.997；smoke u 0–0.125 / v 0.75–1.0），本卡不直接用它：
  卡片 glTF 重新生成 0..1 UV 的全卡片（底边 V=0、顶边 V=1），材质按帧图分格。
- 4 个 `Map_17_*` 都是 `GX_OBJECT` 的 MOD 行（不是 CHR）；它们也出现在 `Reports/model-semantics-records.jsonl` 的 `Map.pak` 行里。

## 4. 材质 / 卡片参数

| 项 | 火 | 烟 |
| --- | --- | --- |
| 材料 | `M_Map17_Fire` + MI `MI_Map17_Fire_Card{0,1,2}` | `M_Map17_Smoke` |
| 帧图 | 4×2（8 帧），30 fps | 8×4（32 帧），6 fps |
| 颜色 | `TextureSample.RGB × 1.6` | 0.5 常量 emissive |
| 透明/混合 | Additive、Unlit、TwoSided、`disable_depth_test` | Translucent、Unlit、TwoSided；opacity = `dot(RGB,(0.30,0.60,0.10)) × 6.0` |
| 卡片网格 | `SM_Map17_FireCard` 79.69×227.17 cm，2 三角，UV 底 V=0/顶 V=1 | `SM_Map17_SmokeCard` 209.58×592.79 cm，2 三角 |
| 淡出/位置 | 底边 6% 淡出；yaw 0/60/120；scale 1.0/1.06/1.12；位置 `(x,-z,y-18)` | 无底边淡出；scale 1.3；底边 `HFL(x,z)+100−h×0.26` |

- 公式来源：`Tools/build_fx.py`（旧已验收；`sheet_uv`、`FIRE_*`、`SMOKE_*`、`place_fire`、`place_smoke`）。
- 卡片 glTF：四顶点（底边 y=0、宽 `w`、高 `h`，米），法线 (0,0,1)，索引 (0,1,2)(0,2,3)，`doubleSided`，含 POSITION/NORMAL/TEXCOORD_0；
  通过官方 `UAssetImportTask` + Interchange（`import_materials=False`、`recompute_normals=False`、Nanite/自动碰撞关）导入。
- 网格槽：`SM_Map17_FireCard` 槽 0 = `M_Map17_Fire`；`SM_Map17_SmokeCard` 槽 0 = `M_Map17_Smoke`；
  每个 fire actor 的组件槽 0 覆盖为对应的 `MI_Map17_Fire_CardN`；smoke actor 用 `M_Map17_Smoke`。

## 5. 32 个 actor（计划由 `--verify-inputs` 生成，`fx_plan.json`）

- 火（10 点，行 131–140）：每点 3 张；第一张示例 `MX_FLAME_00_0`：位置 `(10514.8, -9362.72, 3518.33)`、yaw 0、scale 1.0、
  材质 `MI_Map17_Fire_Card0`；其余点同理（`MX_FLAME_01_*` … `MX_FLAME_09_*`）。
- 烟（2 点，行 130/141）：`MX_SMOKE_00` 位置 `(10395.4, -4573.9, 3645.15)`（地面 3745.51）、scale 1.3、材质 `M_Map17_Smoke`；
  `MX_SMOKE_01` 位置 `(11535.9, -5376.21, 3645.15)`。
- 行数据的 `scale_3`（0.7/1.0）**不乘到卡片**（与旧 `build_fx.py` 一致；见盲区）。
- 位置约定：`(client x, -client z, client y)`；fire 的 y 是世界高度（3536–3884），smoke 用 HFL 地面+100 cm 再减卡片高×0.26
  （行 y 3918.85/3856.79 与地面 3745.51 差 111–173 cm，旧管线同样按地面锚定）。

## 6. `Map_17_*` 调研记录（本卡不摆）

| MOD | chunk | 顶点 | 三角 | 原始包围盒 min (cm) | 原始包围盒 max (cm) | NODE_TM scale 范围 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `map_17_greenbush` | 19 | 36,404 | 18,202 | 3424.9, 2619.5, 6340.2 | 46447.8, 7368.7, 46165.6 | 1.0–1.0 |
| `map_17_greentree` | 64 | 57,568 | 30,304 | 2972.5, 1122.8, 1954.6 | 30357.4, 7664.7, 46485.7 | 1.0–(3.719, 2.975, 3.719) |
| `map_17_redbush` | 20 | 38,216 | 19,108 | 3295.1, 1899.3, 8796.2 | 44982.7, 6775.2, 46520.3 | 1.0–1.0 |
| `map_17_redtree` | 92 | 76,590 | 40,480 | 2864.9, 1080.6, 1473.3 | 44234.3, 8825.1, 47318.1 | (0.907,0.907,0.907)–(3.197,3.773,3.197) |

- 4 行的 `translation_3` 全为 `[0,0,0]`；flags `Map_17_GreenBush`=1000006，另 3 个=1000002（研究区未解码其语义）。
- 几何本身就是散布后的世界坐标（chunk 覆盖整张图 0.03–0.47 km 范围），但 chunk 大小 9–57 m、`NODE_TM` 缩放 0.91–3.77
  的运行时语义没有证明；旧管线因“巨大树盖过门楼”明确排除。本卡**不摆、不导入**，只记录，留给 LXJ-472 先证明 scatter 规则。

## 7. 复现命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_fx.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / FIRE_ROWS: 10 / SMOKE_ROWS: 2 / FX_ROWS: 12 / SCATTER_ROWS: 4
# MAP17_SCATTER_NOT_PLACED: 4 / FIRE_CARDS: 30 / SMOKE_CARDS: 2 / FX_ACTORS: 32 / INPUTS: PASS
py Tools\replica_map_fx.py --convert
# GLTF_WRITTEN: 2 / FX_PLAN_SHA256: 3ed57255e66c55e5d3d13bf74ae292964d8f7f9bffd537eb6589ddb1d4d4ce2a / CONVERT: PASS
py Tools\replica_map_fx.py --verify
# RERUN_CHANGED: 0 / FX_PLAN_SHA256: 3ed57255… / FX_PLAN_VERIFY: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# MATERIALS_CREATED: 2 / MICS_CREATED: 3 / MESHES_IMPORTED: 2 / ACTORS_SPAWNED: 32 / ASSETS: 7/7
# FIRE_ACTORS: 30 / SMOKE_ACTORS: 2 / FX_ACTORS: 32 / FX_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 282 / FX_BUILD: PASS
# 再跑一次（材质重建/网格哈希不变）：FX_ACTORS_REMOVED: 32 / MATERIALS_CREATED: 0 / MICS_CREATED: 0 / MESHES_IMPORTED: 0
# FX_RERUN_CHANGED: 0 / FX_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# ASSETS: 7/7 / FIRE_ACTORS: 30 / SMOKE_ACTORS: 2 / FX_ACTORS: 32 / FX_MISMATCH: 0 / PROBLEMS: 0
# LEVEL_TOTAL_ACTORS: 282 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / FX_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0
# LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: 9bd3385ce35a0eb026296c0d15a45001e18f0a736254e5e52c12afda57ebc709 / LEVEL_REOPEN: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS
# （LXJ-471 后第一次因 class 总数 259 变化 RERUN_CHANGED: 1，第二次 0；LIGHTING_LEDGER_SHA256: 3df1c0ff…）

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

截图（MCP `CaptureViewport`；`annotations` 六字段全填、`maxLabelDistance: 0`）：

```powershell
# 火：10665,-9363,3590 yaw 180 pitch -3 → Saved/Screenshots/ReplicaMap17_fx_fire.png
# 烟：10395,-5174,3960 yaw 90 pitch -2 → Saved/Screenshots/ReplicaMap17_fx_smoke.png
# 默认：8950,-6200,3900 yaw 0 pitch -2 → Saved/Screenshots/ReplicaMap17_fx_plaza.png
```

## 8. 覆盖范围与盲区

- **覆盖**：13 个输入哈希；CHR 文本解析（MOD/ANM/MATERIAL_NUM）；fire/titan_smoke MOD 尺寸/顶点/三角/贴图名；12 行摆位与 32 actor 计划；
  2 卡片 glTF 重跑确定性；2 材质（blend/shading/two_sided/贴图表达式/Phase 参数）+ 3 MIC（parent/Phase）+ 2 网格槽 + 32 actor
  （标签/位置/旋转/缩放/网格/槽材质）的 UE 读回；关卡 106+23+121+32=282 与 class counts；build/verify 幂等；截图与现场恢复；
  4 个 `Map_17_*` 的 chunk/顶点/三角/包围盒/scale 实测记录。
- **盲区**：
  - CHR 引用的 **ANM 未解码**；火/烟帧图数字、emissive/opacity、底边淡出、三卡交叉与 Phase 都是旧已验收 `build_fx.py` 的视觉值，
    不是从 ANM 反解；`fire.chr`/`titan_smoke.chr` 的“玩家可见行为”未运行验证。
  - 卡片贴图用同 stem 的 `.dds`（`skull_flame01__dds`/`smoke__dds`），MOD 名是 `.tga`；固定载荷 Map 桶只有 `.dds` 候选，不是直接身份解析；
  - 材质图是简化版（没有旧 `build_fx.py` 的 wobble / 横向边缘淡出）；火/烟的观感只由两张截图证明，不做像素阈值；
  - 行数据的 `scale_3` 0.7/1.0 未乘到卡片；碰撞/可走性/PIE/玩法未做；
  - `Map_17_*` 4 个**未摆**（语义/尺寸未证明），只记录数据；`Content` 7 资产与截图不入 git，可按本卡命令重建；
  - 重跑 `replica_map_import.py mode_level` 会清空 lighting/props/FX；需重跑 `replica_map_lighting.py build`、
    `replica_map_objects.py build`、`replica_map_fx.py build`。

## 9. 改动文件

- 新增：`Tools/replica_map_fx.py`、`Docs/MAP-FX-17.md`、`Docs/tasks/LXJ-471-map-fx-17.md`。
- 修改：`Tools/replica_map_verify.py`（关卡 106+23+121+32=282，`LEVEL_FX: 32`）、`Tools/replica_map_lighting.py`
  （verify 动态允许 `MX_FLAME_*`/`MX_SMOKE_*` 与 259 StaticMeshActor）、`Tools/audit_data.py`（SKILL token `replica_map_fx.py`）、
  `Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/MAP-LIGHTING-17.md`、
  `Docs/MAP-OBJECTS-17.md`、`Docs/MAP-REBUILD-17.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`。
- 本地（不入 git）：`Saved/ReplicaMapFx/17/**`、`Saved/Screenshots/ReplicaMap17_fx_{fire,smoke,plaza}.png`、
  `/Game/Replica/Map/17_Objects/FX/**`（7 资产：2 材质 + 3 MIC + 2 网格）、`/Game/Maps/L_ReplicaMap17.umap`（282 actor）。

## 10. 下一步

- `LXJ-472` 已完成 4 个 `Map_17_*` 世界烘焙植被（4 mesh + 4 actor，关卡 286，见 `MAP-SCATTER-17.md`）；
- 建议下一卡：STM collision blob / PlayerStart / 可走性 / PIE；
- 其余 71 张图 / 19 号图按固定载荷管线铺开。
