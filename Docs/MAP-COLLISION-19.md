# 19 号图碰撞 / PlayerStart / 最小 PIE（LXJ-766）

> 卡片：[`Docs/tasks/LXJ-766.md`](tasks/LXJ-766.md)；报告：[`Docs/reports/LXJ-766-map19-collision-pie.md`](reports/LXJ-766-map19-collision-pie.md)
> 工具：`Tools/replica_map_collision.py`（`--map 19`）/ `Tools/replica_map19_collision.py`（编辑器包装）；关卡：`L_ReplicaMap19`（最终 **53 actor**）。

## 1. 结论（2027-01-01）

- **STM collision blob 不是三角碰撞**：`19.stm` 末尾 80,380 B 是 591 个 `COLLISION_MESH_OBJECT_DESC`
  （1 model + 590 objects；每项 136 B = box 96 + sphere 16 + cylinder 20 + object index 4；count field 590），
  **没有三角面**。固定载荷与 2026 `Map.pak` 都没有 `19.col`（`19.*` 6 条里没有）。
- **2026 等价**：2026 已装版 `Map.pak` 的 `19.hfl/19.lm/19.map/19.stm/19.vch/19.vcl` 6 条 sha 与 2025 固定源输入
  （`replica_map_convert.MAP_INPUTS["19"]`）逐字节一致（`19.stm` sha `743b3cb1…` 2,684,138 B；`19.lm` 0 B）。
- **walkable 碰撞 = 渲染三角**：29 个 `/Game/Replica/Map/19/*` StaticMesh（28 STM 桶 + terrain）BodySetup
  `collision_trace_flag = CTF_USE_COMPLEX_AS_SIMPLE`；关卡里 29 个对应组件 `QUERY_AND_PHYSICS / BlockAll`。
  不用 blob 包围体（同 17 的 convex-hull 坑）。
- `MX_PLAYERSTART` = `(34938.2, -22914.9, 947.0)` yaw 0（**新客户端自定义**：4 个 `hwalo01` 火盆摆件中心；
  HFL(中心) 746.950 + 200；玩家高度带 z≤1300 最近 STM 顶点水平 999.4 cm，头顶上方 z=2603.6 处有顶点水平 71.6 cm；
  中心坡 5.12°）。角色胶囊 42/90，落到 `z=839.263`（HFL+90=836.950，差 2.31 cm）、`MOVE_WALKING`、`IsFalling=False`；
  一次前进输入位移 `0.3726 cm`。
- 最终关卡 **53 actor** = 29 mesh + 3 scaffold（Sun/SkyLight/SkyAtmosphere）+ 20 `MX_OBJ_*` + 1 PlayerStart；
  `LEVEL_MANIFEST_SHA256` `2ddbc90b436803508a5ec16d4d4eb51cce729a619e8938b5cf16da7734b75211`。

## 2. STM collision blob 审计（数据侧）

```powershell
py Tools\replica_map_collision.py --map 19 --verify-inputs
# STM_COLLISION_BLOB: 80380 / COLLISION_OBJECTS: 590 / COLLISION_MODEL_DESC: 1
# COLLISION_DESCRIPTOR_BYTES: 136 / COLLISION_COUNT_FIELD: 590 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BOX_VS_STM_BBOX_MAX_DIFF_CM: 1210.078
# COLLISION_BOX_VS_STM_BBOX_DIFF_OBJECTS: 376
# INPUTS: PASS
py Tools\replica_map_collision.py --map 19 --convert
# COLLISION_JSON: <Saved>\ReplicaMapCollision\19\collision.json
# COLLISION_OBJECTS: 590 / COLLISION_BYTES: 80380 / COLLISION_BLOB: bounding_volumes_only
# CONVERT: PASS
py Tools\replica_map_collision.py --map 19 --verify
# COLLISION_OBJECTS: 590 / COLLISION_BYTES: 80380 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BLOB: bounding_volumes_only (no triangles in the STM blob)
# COLLISION_VERIFY: PASS
```

- blob SHA-256 `32eb09ab4461b0f3c809bdcecd62fecfa0335208e7cfd7e3bfdc0fcdb2aaeea7`；model box
  `(-31.92, -53.14, 245.59)..(50222.60, 8793.38, 51334.54)`、sphere center
  `(25095.34, 4370.12, 25790.06)` r 44244.33。
- 590 个 object index 全部唯一且对应 STM 590 对象（`OBJECT_INDEX_MISMATCH: 0`）。**376/590** 个碰撞 box 与渲染
  bbox 相差 >1 cm（最大 1210.08 cm）——独立的包围代理，不是渲染顶点 bbox；这进一步支持“不能拿它当玩家碰撞”。
- `.col` 不存在于固定 19 载荷，也不在 2026 `Map.pak`（`py Tools\read_2026_pak.py --pak "C:/MoyoI/新墨香/Map.pak"
  --match "19.*"` → `matched=6`：hfl/lm/map/stm/vch/vcl）。原客户端会尝试加载 `<stm>.col`，失败时
  `m_pCollisionStaticModel` 为空。本卡的 UE 可行走碰撞是对渲染三角的实用碰撞，不是 `.col` 逐三角复刻。
- 17 默认回归：`py Tools\replica_map_collision.py --verify-inputs` 输出与 LXJ-480 一致
  （`212708 / 1563 / … 5214.159 / 218 / INPUTS: PASS`）；`--verify` → `COLLISION_VERIFY: PASS`。

## 3. UE 碰撞与 PlayerStart

- 29 = 28 STM 桶 + terrain（`/Game/Replica/Map/19/*`；`Saved/ReplicaMapImport/19/import_plan.json` 的 29 项**已含**
  terrain）。
- 批量资产规则：pilot（运行中编辑器 ≤12：11 个 pilot 槽 `(0,1,2,8,9,12,14,17,25,26,27)` + terrain，
  `Saved/scratch/lxj766_pilot.py`）12/12 `CTF_USE_DEFAULT → CTF_USE_COMPLEX_AS_SIMPLE` 保存 OK → owner 批准关
  GUI 编辑器（`py Tools/editor_restart.py --action close --owner-approved --reason "LXJ-766 map19 collision build
  commandlet needs the GUI editor closed (owner approved 2027-01-01)"`）→ 官方 commandlet：

```powershell
# command.json = {"mode":"build"}
LXJ_REPLICA_MAP=19 UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/replica_map_collision.py -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# COLLISION_ASSETS: 29 / COLLISION_CHANGED: 0 / COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE
# PLAYERSTART: MX_PLAYERSTART / PLAYERSTART_COUNT: 1 / PLAYERSTART_REMOVED: 0
# LEVEL_ACTORS: 53 / COLLISION_BUILD: PASS
```

- commandlet 首跑 `COLLISION_CHANGED: 17`（pilot 已改 12 个；含 terrain）。首跑发现 `collision_assets()` 把
  plan 里**已含**的 terrain 又 append 了一次（19 计 30）→ 改为只在缺失时 append（17 随之由 107 = 105 STM +
  terrain×2 修正为 106 唯一资产）→ 重跑 `COLLISION_ASSETS: 29 / COLLISION_CHANGED: 0`（幂等）。
- 编辑器 verify（重启后 pid 9244）：

```powershell
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapCollision\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_collision.py
# COLLISION_ASSETS: 29 / COLLISION_TRACE_BAD: 0 / COMPONENT_BAD: 0
# PLAYERSTART_COUNT: 1 / PLAYERSTART_PROBLEMS: 0 / LEVEL_ACTORS: 53
# RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes
# COLLISION_VERIFY: PASS
```

- `mode=verify` 若编辑器当前不在 `L_ReplicaMap19`，先载入该关卡、校验后还原原关卡与相机
  （`RESTORED_LEVEL ... CAMERA_RESTORED yes`）；`build_ledger.json`：`assets 29 / changed 0 / failures [] /
  player_start_location [34938.2,-22914.9,947.0] / level_actors 53 / saved true`。
- 角色胶囊 `InitCapsuleSize(42, 90)`（`Source/LingXuJie/LXJCharacter.cpp:29`）；GameMode 全局默认 `LXJGameMode`
  （`Config/DefaultEngine.ini`），默认 Pawn `ALXJCharacter`。
- PlayerStart 选址（新客户端自定义，不是原版出生点证据）：4 个 `hwalo01` 摆件中心（均值
  (34938.2002, -22914.9248)）；HFL 双线性 746.950 → z = +200；yaw 0（+X）。近处无 STM：玩家高度带
  z≤1300 最近顶点 999.4 cm、坡 5.12°；头顶上方 2,603.6 cm 高处有顶点（水平 71.6 cm，不影响胶囊）。

## 4. 最小 PIE 验收

SOP：`StartPIE` / `StopPIE` 都用 MCP；不要用 `RunGame.ps1`。先在编辑器里载入 `L_ReplicaMap19`
（`Saved/scratch/lxj766_pie.py` 驱动：StopPIE → load_level → StartPIE `{"options":{}}` → 读日志 → pie-check →
pie-walk → pie-check → CaptureViewport → StopPIE → 恢复 `L_Character` → `Tools/reset_view.py`）。

```powershell
# StartPIE 后日志：[LingXuJie] Player ready at V(X=34938.20, Y=-22914.90, Z=947.00) (level 1)
'{"mode":"pie-check"}' | Set-Content Saved\ReplicaMapCollision\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_collision.py
# PIE_PLAYER_LOC: 34938.200 -22914.900 839.263 / PIE_GROUND: 746.950 / PIE_EXPECTED_CAPSULE_Z: 836.950
# PIE_IS_FALLING: False / PIE_MOVEMENT_MODE: <MovementMode.MOVE_WALKING: 1> / PIE_CAPSULE_HALF: 90.0
# PIE_CHECK: PASS
'{"mode":"pie-walk"}' | Set-Content Saved\ReplicaMapCollision\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_collision.py
# PIE_WALK_INPUT: forward / BEFORE: 34938.200 -22914.900 839.263
# PIE_WALK: INPUT_ADDED
'{"mode":"pie-check"}' | Set-Content Saved\ReplicaMapCollision\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_collision.py
# PIE_PLAYER_LOC: 34938.572 -22914.900 839.242
# PIE_WALK_MOVED_CM: 0.3726
# PIE_CHECK: PASS
```

- `PIE_CHECK` 判据同 17：PIE 玩家存在、`IsFalling=False`、`MOVE_WALKING`、胶囊半高 90、z 与 HFL+90 误差
  <12 cm（实测 2.31 cm）；有 `PIE_WALK_BEFORE` 时位移 >0.05 cm（实测 0.3726 cm）。
- 固定 PlayerStart z=947 比地面高约 200 cm，玩家按设计落到地面后站住；初始下落不是碰撞失败。
- 截图 `Saved/Screenshots/ReplicaMap19_collision_pie.png`（PIE 中 MCP `CaptureViewport`，机位
  `(34300,-22915,1220)` yaw 0 pitch −14，只对这一张生效、不改编辑器相机）：地形 + 火盆 + 中心 PlayerStart 图标；
  与 17 一样，画面只作现场记录，决定性证据是上面的 PIE world/player 读回和位移。停 PIE 后已恢复 `L_Character`
  并 `reset_view`（相机 8950,-6200,3900 yaw 0 pitch −2）。
- 这一步只证明最小出生/站立/走动；没有验证长时间行走、跳跃、掉落边界、PvE、交互、性能基准。

## 5. 构建顺序与验证

19 号图是分工具构建，`replica_map_import.mode_level` 会**清空整个关卡**后只重建 29 mesh + 3 scaffold；之后按
19 图既有顺序重建 objects（20 `MX_OBJ_*`），**最后必须再跑 `replica_map_collision`**（补 complex collision +
`MX_PLAYERSTART`；import 之后它的 build 才保证 53 actor）。材质 `replica_map19_materials` 是资产级，不需随关卡重跑。

```powershell
# 19 顺序（import 会清空关卡）：import level → replica_map19_objects build → replica_map19_collision build → 各 verify
```

- `replica_map_verify.py` `MAP_CONFIGS["19"]["expected_level_player_start_actors"] 0→1`；
  `replica_map19_objects.py` `LEVEL_TOTAL_ACTORS 52→53` + `mode_verify_ue` `expected_counts` 加 `"PlayerStart": 1`。
- 回归（LXJ-766 实测，重启后编辑器）：
  - `bash Tools/uepy.sh Tools/replica_map19_verify.py`（mode=verify）→ `MAP_IMPORT_VERIFY: PASS`
    （`RERUN_CHANGED: 0`、verify LEDGER `7b8b066b…`）。
  - 同工具 mode=level → `LEVEL_ACTORS: 29 LEVEL_PROPS: 20 LEVEL_FX: 0 LEVEL_SCATTER: 0 LEVEL_SCAFFOLD_ACTORS: 3
    LEVEL_MESH_MISMATCH: 0 / LEVEL_PLAYERSTART: 1 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256 2ddbc90b…
    / RESTORED_LEVEL: /Game/Maps/L_Character CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS`。
  - `bash Tools/uepy.sh Tools/replica_map19_objects.py`（mode=verify ×2）→ 第 1 次 `RERUN_CHANGED: 1`（账变更：
    `class_counts` 增 `PlayerStart`、`level_actors` 52→53，新 ledger `60e49e17…`）/ 第 2 次 `RERUN_CHANGED: 0 /
    OBJECTS_VERIFY: PASS`（`PROP_ACTORS 20 / LEVEL_TOTAL_ACTORS 53 / CLASS_MISMATCH 0`）。
  - `bash Tools/uepy.sh Tools/replica_map19_materials.py`（mode=verify）→ `MATERIAL_BIND: PASS`
    （`RERUN_CHANGED: 0`、LEDGER `18544b52…`）。

## 6. 覆盖与盲区

- 覆盖：19.stm collision blob 结构/计数/包围体语义（80,380 B / 590 objects / index 全对）；2026 `Map.pak` `19.*` 6 条
  与 2025 逐字节一致；29 资产 complex-as-simple + 关卡 29 组件 BlockAll；`MX_PLAYERSTART` 唯一/位置/朝向；PIE 出生、
  落地、站立、`MOVE_WALKING`、一次前进输入位移；53 actor 契约与 level/objects/geometry/materials 回归。
- 盲区：不是 `.col` 三角碰撞逐面复刻（2025/2026 均无 `19.col`）；未做长距离持续行走/跳跃/掉落边界；terrain
  524,288 三角 complex 碰撞未做性能基准；未做 Nanite/collision cooking；未与客户端同机位参考帧对照；PlayerStart
  位置是**新客户端自定义**（火盆环中心），不是原版出生点证据；20 个 `MX_OBJ_*` 摆件（`collision=False` 导入、无
  simple shapes）的碰撞未验证（离出生点 >1,200 cm）；9 只怪/玩法/PvE/交互不在本卡。
