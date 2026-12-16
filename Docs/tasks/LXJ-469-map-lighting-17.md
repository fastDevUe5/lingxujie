# 任务卡：LXJ-469（map_rebuild · 17 号图灯光/氛围）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（固定载荷灯光计划 + 官方关卡 actor/组件 API 建灯光 + 读回）。
> 状态：`done`（2026-12-16 完成：数据计划/建灯/参数读回/幂等/截图 PASS；偏差见「结果」）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`768ac6e`（LXJ-468 交接）。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-468；做 17 号图**灯光/氛围**。owner 2026-12-16 指示：**灯光等小细节不用刻意复刻客户端，天空/环境优先用 UE 自带（SkyAtmosphere/SkyLight/雾/后处理）更省事**。
> 不含摆件/特效/碰撞/玩法、其余 71 图/19 号图。结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-LIGHTING-17.md` / NEXT-SESSION。

## 唯一目标

在 `/Game/Maps/L_ReplicaMap17` 上建立可幂等重建、可读回的灯光/氛围：

- **17 盏 `GX_LIGHT` 点光**：数量/颜色/世界 x,z 来自固定载荷 `17.map`（经 `Saved/ReplicaMap/17/lights.jsonl`），world = `(x, -z, terrain_z(x,z) + 420)`（`terrain_z` 由固定载荷 `17.hfl` 高度场按 100 cm 格采样，与旧已验收管线 `build_moxiang_map.py` 同约定）；
  颜色 = ARGB 里 `(R,G,B)`（7 盏 `FF96FF96` = 150,255,150；10 盏 `FFC8FFC8` = 200,255,200）；强度 **25**、衰减半径 **420**、不投影
  （D25 已验收观感，覆盖表里的 1000/3000、1000/1000；离地表 420 cm 同理）。标签 `MX_LIGHT_0000..0016`。
- **UE 原生日光/氛围配方**（照 `Tools/build_level.py` 已验证的 golden-hour 配方，不刻意复刻客户端雾/天空数值）：
  `Sun`（DirectionalLight, 7.5, 255/243/230, pitch -42 yaw 35, source angle 1.4, 投影+体积阴影, atmosphere_sun_light=True）、
  `SkyLight`（1.25, 165/190/235, real_time_capture=True）、`SkyAtmosphere`、`RimLight`（DirectionalLight, 0.9, 110/165/255, pitch -22 yaw 215,
  不投影、forward_shading_priority -1）、`PostProcess`（unbound，bloom 0.9/阈值 1.05、vignette 0.10、AO 0.8、white_temp 5600、
  saturation 1.05、contrast 1.04、gain 1.03/1.00/0.97，全部带 override 位）、`HeightFog`（density 0.004、falloff 0.05、
  inscattering 0.55/0.66/0.85、volumetric fog on、extinction 1.2、scattering 0.6、albedo 200/215/245）。
- 新建 `Tools/replica_map_lighting.py`（数据侧 `--verify-inputs/--plan/--verify`；UE 侧 `command.json` `build/verify`）；
  `replica_map_verify.py` 的关卡契约更新为 LXJ-469 后的 actor 集（106 mesh + 23 lighting）；默认机位截图；数据计划表 `Docs/MAP-LIGHTING-17.md`。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 510 节。
- `Docs/MAP-IMPORT-17.md` §1/§7/§10、`Docs/MAP-MATERIALS-17.md` §6/§7、`Docs/MAP-REBUILD-17.md`、`Docs/SKILL-MAP-RECON.md` §1b/§6、`Docs/DATA-MAP.md`。
- 固定载荷只读：研究区 `extracted/Map/17.map`（GX_LIGHT 17 行：ARGB x y z radius intensity）与 `extracted/Map/17.hfl`（头部+513×513 float32 高度场）；
  工程 `Saved/ReplicaMap/17/{lights.jsonl,map_meta.json,hfl.json}`、`Saved/ReplicaMap/17/ledger.json`。
- 旧已验收配方（只作参照，不改）：`Tools/build_moxiang_map.py` 的 `build_lights`/`LIGHT_HEIGHT=420`/`LIGHT_INTENSITY=25`/`LIGHT_RADIUS=420`/`terrain_height`、
  `Tools/build_level.py` 的 `build_lighting()`（Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog 数值与 `set_grade` 覆盖位规则）。
- 引擎官方机制：`ULevelEditorSubsystem`/`UEditorActorSubsystem.spawn_actor_from_class`、`UPointLightComponent`、
  `UDirectionalLightComponent`、`USkyLightComponent`、`UExponentialHeightFogComponent`、`UPostProcessVolume`/`FPostProcessSettings`（`override_*` 位）、
  `LevelEditorSubsystem.save_current_level()`；`Source/Engine/Classes/Engine/PointLight.h`/`DirectionalLight.h`/`SkyLight.h`/`ExponentialHeightFog.h`/`PostProcessVolume.h`。

## 官方 UE 机制三问

1. **官方机制**：关卡灯光用官方 Actor/Component 类，通过编辑器子系统 spawn、`set_editor_property` 写参数、`LevelEditorSubsystem.save_current_level()` 保存；读回同 API。
2. **官方叫什么 / 源码位置**：`APointLight`/`UPointLightComponent`（`light_color`/`intensity`/`attenuation_radius`/`cast_shadows`）、
   `ADirectionalLight`/`UDirectionalLightComponent`、`ASkyLight`/`USkyLightComponent`（`real_time_capture`）、
   `ASkyAtmosphere`、`APostProcessVolume`（`unbound`/`settings`）、`AExponentialHeightFog`/`UExponentialHeightFogComponent`；
   位置见引擎 `Engine/Classes/Engine/*.h`，数值配方见 `build_level.py:435-537`。
3. **与现在差在哪**：`L_ReplicaMap17` 只有 LXJ-466 的 3 个验证脚手架（Sun/SkyLight/SkyAtmosphere），无 17 盏数据点光、无边缘光/后处理/雾；
   本卡把它们写进新工具 `replica_map_lighting.py`（幂等 build + verify），并把关卡契约更新到新 actor 集；不复制客户端天空/雾参数。

## 允许修改

- 新增 `Tools/replica_map_lighting.py`、`Docs/MAP-LIGHTING-17.md`、`Docs/tasks/LXJ-469-map-lighting-17.md`。
- `Tools/replica_map_verify.py`（关卡 actor 契约改成 106 mesh + LXJ-469 灯光集；`_actor_manifest`/`mode_level` 的期望计数）。
- `Tools/audit_data.py`（只加 `replica_map_lighting.py` SKILL 漂移 token 与期望文本；保持最后一行 `skill doc : matches FIXED_PAYLOAD_17`）。
- `Docs/SKILL-MAP-RECON.md`（§1b 灯/氛围入口 + §6 自检）、`Docs/DATA-MAP.md`（工具行/说明）、`Docs/MAP-IMPORT-17.md`/`Docs/MAP-MATERIALS-17.md`/`Docs/MAP-REBUILD-17.md`（下一步/契约同步）、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`（retro，若出现新错误）。
- 本地（不入 git）：`Saved/ReplicaMapLighting/17/**`、`Saved/Screenshots/**`、`/Game/Maps/L_ReplicaMap17.umap`（关卡内容，Content 不入库）。

## 禁止

- 不改固定载荷 17 个输入（`17.map`/`17.hfl`/`lights.jsonl` 等只读）；不改 `Saved/ReplicaMap/17/**`、`Saved/ReplicaTexture/**`、研究区。
- 不建/不改网格、材质、贴图、地形；不重建关卡（`replica_map_import.py mode_level` 不在本卡）；不改 `L_Character`、`/Game/Moxiang/**`、`/Game/Replica/Map/17_Materials/**`。
- 不建摆件/特效/collision/PlayerStart/玩法；不做其余 71 图/19 号图；不刻意复刻客户端天空/雾/云细节（owner 已明确，UE 原生配方优先）。
- 不在 GUI 编辑器里批量创建/保存资产（本卡只改一个关卡的 actor + 一次 level save，不新建 asset）；不关闭 GUI 编辑器。
- 不用改材质的办法伪造灯光；不改阈值/删检查；不跑 `Tools/RunGame.ps1`；同一问题两轮无新证据即停写卡点报告。

## 执行步骤

1. 门禁 `py Tools/preflight.py` 非 blocked；先读上面的资料与旧配方。
2. 数据侧（纯 Python）：`replica_map_lighting.py --verify-inputs` 冻结 `17.map`/`17.hfl`/`lights.jsonl`/`map_meta.json` 哈希，
   从 `17.map` 重解析 `GX_LIGHT` 17 行与 `lights.jsonl` 对账，按 HFL 高度场算 17 个世界坐标（离地 420），
   写 `Saved/ReplicaMapLighting/17/lighting_plan.json`；`--plan` 输出灯/氛围计划与 sha；`--verify` 重跑对账（`RERUN_CHANGED: 0`）。
3. 新工具 UE 侧（`command.json` 选 `build`/`verify`）：`build` 在当前关卡（先确认/加载 `L_ReplicaMap17`）删除本工具标签的旧灯光 actor，
   重建 17 点光 + 6 个氛围 actor（Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog），读回逐参数验证，保存关卡，
   `LIGHTING_BUILD: PASS`；再跑一次 `LIGHTING_REMOVED: 23 / LIGHTING_RERUN_CHANGED: 0 / LIGHTING_BUILD: PASS`。
   只做一次关卡 save（无新 asset），直接在运行中的 GUI 编辑器通过 `uepy.sh` 执行（不关编辑器、不跑 commandlet）。
4. `replica_map_verify.py` 关卡契约更新：期望 106 mesh + DirectionalLight 2 + SkyLight 1 + SkyAtmosphere 1 + PointLight 17 +
   PostProcessVolume 1 + ExponentialHeightFog 1（共 129 actor）；`{"mode":"level"}` 在 GUI 编辑器读回 `LEVEL_REOPEN: PASS`，
   并恢复之前的关卡/相机。
5. `{"mode":"verify"}` 独立读回：`MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / LIGHT_MISMATCH: 0 / ATMOSPHERE_MISMATCH: 0 /
   POSTPROCESS_MISMATCH: 0 / FOG_MISMATCH: 0 / LIGHTING_VERIFY: PASS`，两次 `RERUN_CHANGED: 0`。
6. 截图：默认机位 (8950,-6200,3900) yaw 0 pitch -2（MCP `CaptureViewport` + `mcp_capture.py`）→
   `Saved/Screenshots/ReplicaMap17_lighting_plaza.png`，与 `ReplicaMap17_winding_fix_plaza.png` 对照（光照应为日光/暖色，17 盏青绿点光只做局部光池）；
   另拍一张灯区（如灯 0 附近）确认点光可见。结束后停在 `L_ReplicaMap17` + 默认机位（`reset_view.py`），`Status.ps1` windows none。
7. 写 `Docs/MAP-LIGHTING-17.md`（资料表：17 行 GX_LIGHT 解析/世界坐标/颜色/强度半径、UE 原生氛围配方、复现命令+期望、覆盖与盲区）；
   同步 `SKILL-MAP-RECON.md` §1b/§6、`DATA-MAP.md`、`MAP-IMPORT-17.md`/`MAP-MATERIALS-17.md`/`MAP-REBUILD-17.md` 下一步；`audit_data.py` 加 SKILL token。
8. 收尾门禁：`py Tools/audit_data.py`（skill matches）、`py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`、
   `py Tools/harvest_skill.py --check`；写 NEXT-SESSION 新节 + `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_lighting.py --verify-inputs
# INPUT_HASH_MISMATCH: 0
# LIGHTS: 17 / LIGHT_COLOR_FF96FF96: 7 / LIGHT_COLOR_FFC8FFC8: 10 / TERRAIN_GRID: 513x513 / LIGHT_MISMATCH: 0
# INPUTS: PASS
py Tools\replica_map_lighting.py --plan
# LIGHTS: 17 / WORLD_POSITIONS: 17 / HEIGHT_ABOVE_GROUND: 420 / INTENSITY: 25 / RADIUS: 420
# COLORS: FF96FF96=7, FFC8FFC8=10 / ATMOSPHERE: UE_NATIVE_DAYLIGHT
# LIGHTING_PLAN_SHA256: 727b651ecaf2deb748b8a295e04813a1dd451d2e8f1e15e6886039a0ebaab613 / LIGHTING_PLAN: PASS
py Tools\replica_map_lighting.py --verify
# RERUN_CHANGED: 0 / LIGHTING_PLAN_SHA256: 727b651ecaf2deb748b8a295e04813a1dd451d2e8f1e15e6886039a0ebaab613
# LIGHTING_PLAN_VERIFY: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# LEVEL_PATH: /Game/Maps/L_ReplicaMap17 / LIGHTS_SPAWNED: 17 / ATMOSPHERE_SPAWNED: 6 / LIGHT_ICONS_HIDDEN: 26 / MESH_ACTORS: 106
# LIGHT_VERIFY: PASS / ATMOSPHERE_VERIFY: PASS / POSTPROCESS_VERIFY: PASS / FOG_VERIFY: PASS / LIGHTING_BUILD: PASS
# LEVEL_SAVED: True / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_LEDGER_SHA256: 7e3f013e44f1ab06b04aac6b4cff2675b0d8b1d4da04b2f03aa1ec6e2e4d5007
# 再跑一次：LIGHTING_REMOVED: 23 / LIGHTING_RERUN_CHANGED: 0 / LIGHTING_BUILD: PASS

'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / LIGHT_MISMATCH: 0 / ATMOSPHERE_MISMATCH: 0
# POSTPROCESS_MISMATCH: 0 / FOG_MISMATCH: 0 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / LIGHTING_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
# LEVEL_MANIFEST_SHA256: 5c454266ebf028086c769d41fc2dd57bc723e24fd21795235accf2eaa0f2f007

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：5 个输入哈希；`17.map` GX_LIGHT 17 行与 `lights.jsonl` 逐字段对账；颜色计数（7/10）；HFL 高度采样与世界坐标；计划 sha/重跑确定性；
  关卡 17 点光（标签/位置/颜色/强度/半径/不投影）与 6 个 UE 氛围 actor（Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog）
  参数逐项读回；关卡 actor 计数 106+23；重复 build/verify 幂等；默认机位截图与现场恢复。
- 盲区：**不是客户端光照/雾/天空的逐值复刻**（owner 2026-12-16 指示：灯光小细节与天空用 UE 自带配方即可）；
  `GX_LIGHT` 的 stored Y 按旧已验收约定当“离地高度”而非世界 Z，客户端真实语义未证明；强度 25/半径 420/离地 420 是观感值（D25），
  不是原表 1000/3000、1000/1000；点光颜色取 ARGB 的 RGB，alpha 忽略；阴影/体积雾/后处理只由截图证观感、不量像素阈值；
  不建摆件/特效/碰撞/玩法；`L_ReplicaMap17.umap` 与截图不入 git，可由本卡工具重建；重跑 `replica_map_import.py mode_level` 会清零灯光，
  需再跑 `replica_map_lighting.py build`。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改材质/删检查/改期望值或非官方绕路掩盖。
build 失败保留现场并给出读回差异；不为了清日志重启编辑器（规则 2b）。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 511 节（工作提交 + 指针提交）；验收：`INPUTS: PASS` / `LIGHTS: 17`（7×FF96FF96 + 10×FFC8FFC8）、
  `LIGHTING_PLAN: PASS`（sha `727b651e…`）、`LIGHT_VERIFY/ATMOSPHERE_VERIFY/POSTPROCESS_VERIFY/FOG_VERIFY: PASS`、
  `LIGHTING_RERUN_CHANGED: 0`、`LIGHTING_BUILD: PASS`、`LIGHTING_VERIFY: PASS`（`RERUN_CHANGED: 0`）、`LEVEL_REOPEN: PASS`（106+23）。
- 偏差：① 首次 build 因 RimLight yaw 215 读回为 -145（等价 mod 360）判 `ATMOSPHERE_VERIFY: FAIL`，已改角度按 mod 360 比较后 PASS；
  ② 首次灯区截图 MCP `annotations` 传了不存在的 `showLabels:false`，标签混入画面；按 gotcha #118 六字段（`maxLabelDistance:0`）重拍；
  ③ 编辑器图标已隐藏（`LIGHT_ICONS_HIDDEN: 26`，进入 build 重建管线）；④ 灯光/天空按 owner 指示用 UE 原生配方，不复刻客户端。
- 完整证据：`Docs/NEXT-SESSION.md` 第 511 节 / `Docs/MAP-LIGHTING-17.md`（截图 `ReplicaMap17_lighting_plaza.png`、
  `ReplicaMap17_lighting_lights.png`）
