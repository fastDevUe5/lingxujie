# 17 号图灯光/氛围（LXJ-469）

> 工具：`Tools/replica_map_lighting.py`；卡：`Docs/tasks/LXJ-469-map-lighting-17.md`。
> 研究区基线：`607c9f4`；工程基线：`768ac6e`（LXJ-468 交接）；UE 5.8.4；日期：2026-12-16。
> 本文是灯光/氛围的**资料表 + 复现命令 + 覆盖/盲区**。前一卡（几何/材质）见 `MAP-IMPORT-17.md`、`MAP-MATERIALS-17.md`。
> **LXJ-481 历史更新（2026-12-16，已由 LXJ-483 取代）**：地图 mesh 槽 35/43 的 UV V 已修复；灯光数据/17 lamp 未改；converter ledger
> `4ebf4a63…`（本文引用的 `0c179932…` 是 LXJ-468/481 前值）。
> **LXJ-483 更新（2026-12-16）**：全部 14 个客户端 `.tif` 材质槽统一 TIF + `1-v`（含 35/69 材质改回 TIF），
> converter ledger `1b03013c…`；`LIGHTING_PLAN_SHA256: 76fafc27…`（随输入 ledger 变化）；
> `LIGHTING_VERIFY: PASS`（ledger `87de095e…` 不变）。灯光数据/17 lamp、碰撞、287 actor 未改。

## 1. 结论

- owner 2026-12-16 指示：**灯光等小细节不刻意复刻客户端，天空/环境优先 UE 自带（更省事）**。本卡因此只用
  `Tools/build_level.py` 已验证的 UE 原生 golden-hour 配方（Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog），
  不复制客户端天空/雾/云数值。
- **17 盏 `GX_LIGHT` 点光**（标签 `MX_LIGHT_0000..0016`）：颜色和世界 x/z 来自固定载荷 `17.map`（经 `Saved/ReplicaMap/17/lights.jsonl`
  逐字段对账），世界 y = `-client_z`、世界 z = `terrain_z(x,z) + 420 cm`（HFL 513×513 高度场按 100 cm 格采样，与旧已验收
  `build_moxiang_map.py` 同约定）；颜色 RGB 来自 ARGB（7 盏 `FF96FF96` = 150,255,150；10 盏 `FFC8FFC8` = 200,255,200）；
  强度 **25**、衰减半径 **420**、不投影（D25 已验收观感，覆盖表里的 1000/3000 与 1000/1000）。
- **UE 原生氛围**：`Sun`（7.5, 255/243/230, pitch -42 yaw 35, source angle 1.4, 投影+体积阴影）、`SkyLight`（1.25, 165/190/235,
  real_time_capture）、`SkyAtmosphere`、`RimLight`（0.9, 110/165/255, pitch -22 yaw 215, 不投影, forward_shading_priority -1）、
  `PostProcess`（unbound：bloom 0.9/1.05, vignette 0.10, AO 0.8, white temp 5600, saturation 1.05, contrast 1.04, gain 1.03/1.00/0.97，
  全部带 override 位）、`HeightFog`（density 0.004, falloff 0.05, inscattering 0.55/0.66/0.85, volumetric on, extinction 1.2,
  scattering 0.6, albedo 200/215/245）。
- 编辑器图标（灯泡/箭头）已在本工具 build 里隐藏：`LIGHT_ICONS_HIDDEN: 26`；读回 23 个灯光/氛围 actor 全参数 PASS，
  重复 build/verify 幂等（`LIGHTING_RERUN_CHANGED: 0`、`RERUN_CHANGED: 0`）；本卡后关卡 129 actor = 106 mesh + 23 lighting
  （LXJ-470 后为 250 = 106 mesh + 23 lighting + 121 摆件，见 `MAP-OBJECTS-17.md`；LXJ-471 后为 282 = + 32 FX，见
  `MAP-FX-17.md`；LXJ-472 后为 286 = + 4 scatter，见 `MAP-SCATTER-17.md`）。
- 截图：默认机位 `Saved/Screenshots/ReplicaMap17_lighting_plaza.png`；灯区（旧相机 `05_lights`：12932,-14100,4200 yaw 90 pitch -12）
  `ReplicaMap17_lighting_lights.png`。结束后编辑器停在 `L_ReplicaMap17`、真实视口相机 = 默认位 (8950,-6200,3900) yaw 0 pitch -2，
  `Status.ps1`：`level /Game/Maps/L_ReplicaMap17 | actors 129`（LXJ-470 后 250，LXJ-471 后 282，LXJ-472 后 286）、`default view: yes`、`windows: none`。
- 门禁：`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`preflight.py` → `PREFLIGHT: ready`；`log_scan.sh` → `RESULT: 0`；
  `audit_tooling.sh` → `RESULT: clean`；`harvest_skill.py --check` → up to date。

## 2. 固定输入（只读；逐项 SHA-256 冻结在工具里）

| 输入 | SHA-256 | 用途 |
| --- | --- | --- |
| 研究区 `extracted/Map/17.map` | `2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe` | GX_LIGHT 17 行（ARGB x y z radius intensity） |
| 研究区 `extracted/Map/17.hfl` | `2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8` | 513×513 float32 高度场（offset 112） |
| `Saved/ReplicaMap/17/lights.jsonl` | `52064a5efd514b61b75a106580ebf11518092b24d976c46dcb06e0d1e04b26ec` | LXJ-465 解析的 17 行灯；与 17.map 逐字段对账 |
| `Saved/ReplicaMap/17/map_meta.json` | `55248c08f9b05bb1bba0f87eba8644e4a072d3a45e77de987dc944ed7bcb1185` | 地图边界/声明计数 |
| `Saved/ReplicaMap/17/ledger.json` | `1b03013cd66770fcdb8ee59b224b53333be8d52c7bb2312ab760c87769a6297b` | LXJ-483 几何/TIF UV 账（灯光建于其上；旧 `0c179932…` 为历史） |

## 3. 17 盏 GX_LIGHT 资料表（由 `--verify-inputs` 复算；本表为四舍五入展示）

| # | 标签 | 17.map 行 | ARGB / RGB | 客户端 (x, y, z) | 地面 z | UE 世界位置 (x, y, z) cm | 强度 / 半径 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | MX_LIGHT_0000 | 153 | FF96FF96 / 150,255,150 | 12932.2, 1500, 12915.8 | 3484.2 | 12932.2, -12915.8, 3904.2 | 25 / 420 |
| 1 | MX_LIGHT_0001 | 154 | FF96FF96 / 150,255,150 | 14027.8, 2000, 13178.0 | 3484.2 | 14027.8, -13178.0, 3904.2 | 25 / 420 |
| 2 | MX_LIGHT_0002 | 155 | FF96FF96 / 150,255,150 | 11858.9, 2000, 12679.4 | 3484.2 | 11858.9, -12679.4, 3904.2 | 25 / 420 |
| 3 | MX_LIGHT_0003 | 156 | FF96FF96 / 150,255,150 | 12713.3, 1500, 14847.0 | 3484.2 | 12713.3, -14847.0, 3904.2 | 25 / 420 |
| 4 | MX_LIGHT_0004 | 157 | FF96FF96 / 150,255,150 | 12605.4, 1500, 16505.8 | 3149.6 | 12605.4, -16505.8, 3569.6 | 25 / 420 |
| 5 | MX_LIGHT_0005 | 158 | FF96FF96 / 150,255,150 | 14345.8, 2000, 14828.7 | 3461.0 | 14345.8, -14828.7, 3881.0 | 25 / 420 |
| 6 | MX_LIGHT_0006 | 159 | FF96FF96 / 150,255,150 | 10826.2, 2000, 14940.7 | 3484.2 | 10826.2, -14940.7, 3904.2 | 25 / 420 |
| 7 | MX_LIGHT_0007 | 160 | FFC8FFC8 / 200,255,200 | 12224.0, 500, 12992.2 | 3484.2 | 12224.0, -12992.2, 3904.2 | 25 / 420 |
| 8 | MX_LIGHT_0008 | 161 | FFC8FFC8 / 200,255,200 | 12377.3, 500, 13440.6 | 3484.2 | 12377.3, -13440.6, 3904.2 | 25 / 420 |
| 9 | MX_LIGHT_0009 | 162 | FFC8FFC8 / 200,255,200 | 12204.9, 500, 12418.2 | 3484.2 | 12204.9, -12418.2, 3904.2 | 25 / 420 |
| 10 | MX_LIGHT_0010 | 163 | FFC8FFC8 / 200,255,200 | 12069.3, 500, 11987.0 | 3484.2 | 12069.3, -11987.0, 3904.2 | 25 / 420 |
| 11 | MX_LIGHT_0011 | 164 | FFC8FFC8 / 200,255,200 | 13744.7, 500, 13354.4 | 3484.2 | 13744.7, -13354.4, 3904.2 | 25 / 420 |
| 12 | MX_LIGHT_0012 | 165 | FFC8FFC8 / 200,255,200 | 13498.3, 500, 13674.7 | 3484.2 | 13498.3, -13674.7, 3904.2 | 25 / 420 |
| 13 | MX_LIGHT_0013 | 166 | FFC8FFC8 / 200,255,200 | 13954.1, 500, 12824.7 | 3484.2 | 13954.1, -12824.7, 3904.2 | 25 / 420 |
| 14 | MX_LIGHT_0014 | 167 | FFC8FFC8 / 200,255,200 | 12947.5, 500, 13001.2 | 3484.2 | 12947.5, -13001.2, 3904.2 | 25 / 420 |
| 15 | MX_LIGHT_0015 | 168 | FFC8FFC8 / 200,255,200 | 12935.1, 500, 13654.0 | 3484.2 | 12935.1, -13654.0, 3904.2 | 25 / 420 |
| 16 | MX_LIGHT_0016 | 169 | FFC8FFC8 / 200,255,200 | 13107.6, 500, 12188.1 | 3484.2 | 13107.6, -12188.1, 3904.2 | 25 / 420 |

说明：

- `17.map` 的 17 行与 `lights.jsonl` 的 17 行逐字段对账（argb / argb_hex / line / position / radius / intensity），`LIGHT_MISMATCH: 0`。
- 客户端存的三元组是 `(x, y, z)`；`y` 为 500/1500/2000，旧已验收管线按“离地高度”使用（若当世界 Z 会埋到地下），本卡沿用
  `world z = terrain_z(x,z) + 420`，不把它当世界高度（客户端真实语义未证明，见盲区）。
- 颜色取 ARGB 的低 24 位 RGB，alpha 忽略；`FF96FF96` 7 盏、`FFC8FFC8` 10 盏。
- 表里的 radius/intensity 是**本卡观感值**（25/420，D25），不是表里的 3000/1000、1000/1000。
- `terrain_z(x, z)`：`17.hfl` 头（offset 4：left/top/right/bottom/face_size；offset 56：yf_num_x/yf_num_z=513×513；
  offset 112 起 263,169 个 float32），`col = round((x-left)/face_size)`、`row = round((z-top)/face_size)`、index = `col + row*513`，
  clamp 到网格内；`world = (client_x, -client_z, terrain_z + 420)`。

## 4. UE 原生氛围配方（`Tools/build_level.py:435-537` 的已验证值）

| actor | 类 | 位置 / 旋转 | 参数 |
| --- | --- | --- | --- |
| `Sun` | DirectionalLight | (0,0,1200) / roll 0 pitch -42 yaw 35 | intensity 7.5；color 255,243,230；atmosphere_sun_light true；light_source_angle 1.4；cast_shadows true；cast_volumetric_shadow true；mobility movable |
| `SkyLight` | SkyLight | (0,0,400) | intensity 1.25；color 165,190,235；real_time_capture true；mobility movable |
| `SkyAtmosphere` | SkyAtmosphere | (0,0,0) | 默认 UE 天空 |
| `RimLight` | DirectionalLight | (0,0,1200) / roll 0 pitch -22 yaw 215 | intensity 0.9；color 110,165,255；cast_shadows false；atmosphere_sun_light false；forward_shading_priority -1；mobility movable |
| `PostProcess` | PostProcessVolume | (0,0,0)，unbound true | bloom 0.9 / threshold 1.05；vignette 0.10；AO 0.8；white_temp 5600；color_saturation (1.05,1.05,1.05,1.0)；color_contrast (1.04,1.04,1.04,1.0)；color_gain (1.03,1.00,0.97,1.0)；每个都写 `override_*` |
| `HeightFog` | ExponentialHeightFog | (0,0,0) | fog_density 0.004；fog_height_falloff 0.05；inscattering 0.55,0.66,0.85,1.0；enable_volumetric_fog true；extinction 1.2；scattering 0.6；albedo 200,215,245,255 |

- 规则来源：`Tools/build_level.py` 的 `build_lighting()`、`set_grade()`（每个 grade 值必须同时写 `override_*`，gotcha #55）。
- **没有**复刻客户端 `map_environment` 雾（旧 `build_moxiang_map.py` 的 108/242/249、33000 cm 雾）、云、天空贴图或任何客户端雾/曝光参数；
  owner 明确说灯光小细节和天空用 UE 自带即可。
- 后处理 volume 是 unbound 的；全局自动曝光关闭在 `Config/DefaultEngine.ini`（旧配方注释，见 `build_level.py:502-504`）。

## 5. 复现命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready

py Tools\replica_map_lighting.py --verify-inputs
# INPUT_HASH_MISMATCH: 0
# LIGHTS: 17
# LIGHT_COLOR_FF96FF96: 7
# LIGHT_COLOR_FFC8FFC8: 10
# TERRAIN_GRID: 513x513
# LIGHT_MISMATCH: 0
# INPUTS: PASS

py Tools\replica_map_lighting.py --plan
# LIGHTS: 17
# WORLD_POSITIONS: 17
# HEIGHT_ABOVE_GROUND: 420
# INTENSITY: 25
# RADIUS: 420
# COLORS: FF96FF96=7, FFC8FFC8=10
# ATMOSPHERE: UE_NATIVE_DAYLIGHT
# LIGHTING_PLAN_SHA256: 727b651ecaf2deb748b8a295e04813a1dd451d2e8f1e15e6886039a0ebaab613
# LIGHTING_PLAN: PASS

py Tools\replica_map_lighting.py --verify
# RERUN_CHANGED: 0 / LIGHTING_PLAN_SHA256: 727b651ecaf2deb748b8a295e04813a1dd451d2e8f1e15e6886039a0ebaab613
# LIGHTING_PLAN_VERIFY: PASS

# 编辑器内（GUI 编辑器运行、L_ReplicaMap17 已加载；只改一个关卡的 actor 并保存一次 level，不新建 asset）
'{"mode":"build"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# LEVEL_PATH: /Game/Maps/L_ReplicaMap17
# LIGHTING_REMOVED: 23          （首次为 3 = LXJ-466 的 Sun/SkyLight/SkyAtmosphere）
# LIGHTS_SPAWNED: 17
# ATMOSPHERE_SPAWNED: 6
# LIGHT_ICONS_HIDDEN: 26
# MESH_ACTORS: 106
# LIGHT_VERIFY: PASS
# ATMOSPHERE_VERIFY: PASS
# POSTPROCESS_VERIFY: PASS
# FOG_VERIFY: PASS
# EXTRA_ACTORS: 0   CLASS_MISMATCH: 0
# LEVEL_SAVED: True
# LIGHTING_RERUN_CHANGED: 0   LIGHTING_LEDGER_SHA256: 7e3f013e44f1ab06b04aac6b4cff2675b0d8b1d4da04b2f03aa1ec6e2e4d5007
# BUILD_FAILURES: 0
# LIGHTING_BUILD: PASS

'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# LEVEL: /Game/Maps/L_ReplicaMap17
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6
# LIGHT_MISMATCH: 0 / ATMOSPHERE_MISMATCH: 0 / POSTPROCESS_MISMATCH: 0 / FOG_MISMATCH: 0
# EXTRA_ACTORS: 0   CLASS_MISMATCH: 0
# RERUN_CHANGED: 0   LIGHTING_LEDGER_SHA256: 7e3f013e44f1ab06b04aac6b4cff2675b0d8b1d4da04b2f03aa1ec6e2e4d5007
# RESTORED_LEVEL: /Game/Maps/L_ReplicaMap17   CAMERA_RESTORED: yes
# LIGHTING_VERIFY: PASS（LXJ-470 后允许 121 个 MX_OBJ_* 摆件；该卡第一次 verify RERUN_CHANGED: 1、第二次 0）

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106   LEVEL_PROPS: 121（LXJ-470 后）   LEVEL_SCAFFOLD_ACTORS: 23   LEVEL_MESH_MISMATCH: 0
# LEVEL_EXTRA_ACTORS: 0   LEVEL_MANIFEST_SHA256: 5c454266ebf028086c769d41fc2dd57bc723e24fd21795235accf2eaa0f2f007
# RESTORED_LEVEL: /Game/Maps/L_ReplicaMap17   CAMERA_RESTORED: yes
# LEVEL_REOPEN: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

截图命令（MCP；`annotations` 六字段全填、`maxLabelDistance: 0` 关标签，gotcha #118）：

```powershell
# 默认机位 (8950,-6200,3900) yaw 0 pitch -2 → Saved/Screenshots/ReplicaMap17_lighting_plaza.png
# 灯区 (12932,-14100,4200) yaw 90 pitch -12 → Saved/Screenshots/ReplicaMap17_lighting_lights.png
powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Toolset "EditorToolset.EditorAppToolset" -Tool "CaptureViewport" `
  -ArgsFile "Saved\scratch\capture_lighting_plaza_args.json" -OutFile "Saved\scratch\capture_lighting_plaza.json"
py Tools\mcp_capture.py Saved\scratch\capture_lighting_plaza.json Saved\Screenshots\ReplicaMap17_lighting_plaza.png
```

## 6. 覆盖范围与盲区

- **覆盖**：5 个固定输入哈希；`17.map` GX_LIGHT 17 行与 `lights.jsonl` 逐字段对账；颜色计数 7/10；HFL 513×513 高度场与世界坐标；
  灯光计划 sha 与重跑确定性；关卡 17 点光（标签/位置/颜色/强度/半径/不投影）与 6 个氛围 actor（Sun/SkyLight/SkyAtmosphere/RimLight/
  PostProcess/HeightFog）逐参数读回；106+23 actor 计数与无多余 actor/类；重复 build/verify 幂等；默认机位与灯区两张截图；现场恢复。
- **盲区**：
  - 不是客户端光照/雾/天空的逐值复刻（owner 2026-12-16 明确不需要）；太阳/天光/雾/后处理是 `build_level.py` 的已验证 UE 配方；
  - `GX_LIGHT` 的 stored Y 按旧约定当离地高度，不是已证明的客户端语义；强度 25/半径 420/离地 420 是观感值（D25），不是原表值；
  - 点光颜色取 RGB、忽略 alpha；阴影/体积雾/后处理只有截图观感，没有像素阈值量化；
  - 未做摆件/特效/collision/PlayerStart/玩法；未做其余 71 图/19 号图；
  - `L_ReplicaMap17.umap` 与截图在本地（Content/Screenshots 不入 git）；重跑 `Tools/replica_map_import.py` 的 `mode_level` 会清零
    actor 并只重建 106 mesh + 3 scaffold，**之后必须再跑** `Tools/replica_map_lighting.py` 的 `{"mode":"build"}`（关卡灯光重建的唯一入口）；
  - 灯光图标隐藏是屏幕像素层面的效果（`LIGHT_ICONS_HIDDEN: 26`），不改变 PIE/游戏渲染。

## 7. 改动文件

- 新增：`Tools/replica_map_lighting.py`、`Docs/MAP-LIGHTING-17.md`、`Docs/tasks/LXJ-469-map-lighting-17.md`。
- 修改：`Tools/replica_map_verify.py`（关卡灯光契约 106+23）、`Tools/audit_data.py`（SKILL token）、
  `Docs/SKILL-MAP-RECON.md`（§1b/§6）、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/MAP-REBUILD-17.md`、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`（如有新教训）。
- 本地（不入 git）：`Saved/ReplicaMapLighting/17/**`、`Saved/Screenshots/ReplicaMap17_lighting_{plaza,lights}.png`、
  `/Game/Maps/L_ReplicaMap17.umap`（本卡后 129 actor；LXJ-470 后 250、LXJ-471 后 282 actor 的关卡内容）。

## 8. 下一步

- Map 域 MOD/CHR 摆件/特效（137 GX_OBJECT：121 摆件 + 10 火 + 2 烟 + 4 个 `Map_17_*`）、STM collision blob、PlayerStart/可走性/PIE；
- 其余 71 张图 / 19 号图按固定载荷管线铺开。
