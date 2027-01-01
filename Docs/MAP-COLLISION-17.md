# 17 号图碰撞 / PlayerStart / 最小 PIE（LXJ-480）

> 卡片：[`Docs/tasks/LXJ-480-stm-collision-playerstart-pie-17.md`](tasks/LXJ-480-stm-collision-playerstart-pie-17.md)
> 工具：`Tools/replica_map_collision.py`；关卡：`L_ReplicaMap17`（最终 **287 actor**）。

## 1. 结论（2026-12-16）

- **STM collision blob 不是三角碰撞**：`17.stm` 末尾 212,708 B 是 1,564 个
  `COLLISION_MESH_OBJECT_DESC` 包围体（1 个 model + 1,563 个 object；每项 136 B = box 96 + sphere 16 +
  cylinder 20 + object index 4），没有三角面。固定载荷里也没有 `17.col`；客户端 `CoStaticModel` 会另外尝试加载
  `<stm>.col`（`4DyuchiGXGeometry__CoStaticModel.cpp:1206-1214`），它是独立的三角碰撞文件，但本载荷不存在。
- 因此 **walkable 碰撞不用 blob 的包围盒**，改用渲染三角（旧 main map 的已验收修法，见 NEXT-SESSION 1552–1590）：
  106 个 STM 桶 + terrain 的 BodySetup `collision_trace_flag = CTF_USE_COMPLEX_AS_SIMPLE`；组件保持
  `QUERY_AND_PHYSICS / BlockAll`。走包围盒会重演旧 main map 的 convex hull 把广场出生点判成阻挡的问题。
- `MX_PLAYERSTART` = `(8950, -6200, 3875)` yaw 0（旧 main map 已验收位置）。该处 HFL=3673.905 cm；
  角色胶囊 42/90，落到 z=3766.125、`MOVE_WALKING`、`IsFalling=False`；一次前进输入位移 0.1782 cm。
- 最终关卡 **287 actor** = 106 mesh + 23 lighting + 121 props + 32 FX + 4 scatter + 1 PlayerStart。
  `replica_map_verify` 最终 manifest SHA `f92677566763c7ccedba8293fc9d0ff094c533726919caec410363fb931dfdf8`。

## 2. STM collision blob 审计（数据侧）

工具数据模式读固定 `extracted/Map/17.stm`（SHA-256 `86b9a29a…`）；`replica_map_convert.parse_stm` 只新增
`collision_offset` 返回字段，不改变 converter 的输出/哈希（`replica_map_convert.py --verify` 仍 PASS；LXJ-483
全部 TIF UV 修复后 ledger 为 `1b03013c…`）。

```powershell
py Tools\replica_map_collision.py --verify-inputs
# STM_COLLISION_BLOB: 212708 / COLLISION_OBJECTS: 1563 / COLLISION_MODEL_DESC: 1
# COLLISION_DESCRIPTOR_BYTES: 136 / COLLISION_COUNT_FIELD: 1563 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BOX_VS_STM_BBOX_MAX_DIFF_CM: 5214.159
# COLLISION_BOX_VS_STM_BBOX_DIFF_OBJECTS: 218
# INPUTS: PASS
py Tools\replica_map_collision.py --convert
# COLLISION_JSON: <Saved>/ReplicaMapCollision/17/collision.json
# COLLISION_OBJECTS: 1563 / COLLISION_BYTES: 212708 / COLLISION_BLOB: bounding_volumes_only
py Tools\replica_map_collision.py --verify
# COLLISION_OBJECTS: 1563 / COLLISION_BYTES: 212708 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BLOB: bounding_volumes_only (no triangles in the STM blob)
# COLLISION_VERIFY: PASS
```

- blob SHA-256 `ab6591e3b66b7794b11a12492e039bc6858a32315b4346299cc961e844926176`；model box
  `(-113.35, 34.90, -970.11)..(51890.23, 11268.94, 46850.97)`、sphere radius 45036.42。
- 1,563 个 object index 全部唯一且对应 STM object 表（`OBJECT_INDEX_MISMATCH: 0`）。**218 个**对象的
  碰撞 box 与渲染 bbox 相差 >1 cm（最大 5214.16 cm；例如 Rock_* 的碰撞 box 比渲染 bbox 大，Object5911 的 STM
  bbox 从 0 起而碰撞 box 从 5214 起）——它是独立的包围代理，不是渲染顶点 bbox；这进一步支持“不能拿它当玩家碰撞”。
- `.col` 文件不存在于固定 17 载荷（研究区 `extracted` 也无 `.col`）；原客户端会尝试加载，失败时
  `m_pCollisionStaticModel` 为空。本卡的 UE 可行走碰撞不是对 `.col` 的逐三角复刻，而是对渲染三角的实用碰撞。

## 3. UE 碰撞与 PlayerStart

工具 UE 模式（在编辑器内）：

```powershell
'{"mode":"build"}' | Set-Content Saved\ReplicaMapCollision\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_collision.py
# COLLISION_ASSETS: 107 / COLLISION_CHANGED: 0 / COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE
# PLAYERSTART: MX_PLAYERSTART / PLAYERSTART_COUNT: 1 / PLAYERSTART_REMOVED: 0
# LEVEL_ACTORS: 287 / COLLISION_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapCollision\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_collision.py
# COLLISION_ASSETS: 107 / COLLISION_TRACE_BAD: 0 / COMPONENT_BAD: 0
# PLAYERSTART_COUNT: 1 / PLAYERSTART_PROBLEMS: 0 / LEVEL_ACTORS: 287
# COLLISION_VERIFY: PASS
```

- 107 = 106 STM 桶 + terrain（**LXJ-766 更正**：`Saved/ReplicaMapImport/17/import_plan.json` 实际是 105 STM 桶 +
  terrain = 106 项，旧 `collision_assets()` 把已在 plan 里的 terrain 又 append 了一次，所以计成 107 = 105 +
  terrain×2；重复项是同一资产、flag 已设不会再改，校验不受影响。LXJ-766 起 `collision_assets()` 只在缺失时
  append：19 = 29、17 重新跑会打印 `COLLISION_ASSETS: 106`（17 关卡/资产未重跑未改））；`CTF_USE_COMPLEX_AS_SIMPLE`
  让 capsule sweep 用渲染三角；不生成 convex 简单碰撞。
- 组件 106+terrain 全是 `QUERY_AND_PHYSICS / BlockAll`；`mx_playerstart` 唯一。
- 角色 `LXJCharacter.cpp:29` 胶囊 `InitCapsuleSize(42, 90)`；GameMode 为全局默认 `LXJGameMode`
  （`Config/DefaultEngine.ini`），默认 Pawn `ALXJCharacter`。
- 旧 main map 的 convex hull 坑与修法见 `NEXT-SESSION` 1552–1590；本卡沿用它的 `CTF_USE_COMPLEX_AS_SIMPLE`。

## 4. 最小 PIE 验收

SOP：`StartPIE` / `StopPIE` 都要带 `options`，用 MCP；不要用 `RunGame.ps1`。

```powershell
'{"options":{}}' | Set-Content Saved\scratch\pie_args.json -Encoding ASCII
py Tools\mcp.py --toolset "EditorToolset.EditorAppToolset" --tool "StartPIE" --args-file Saved\scratch\pie_args.json --out-file Saved\scratch\pie_start.json
# 日志：[LingXuJie] Player ready at V(X=8950.00, Y=-6200.00, Z=3875.00) (level 1)
# 等玩家落到地面后：
'{"mode":"pie-check"}' | Set-Content Saved\ReplicaMapCollision\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_collision.py
# PIE_PLAYER_LOC: 8950.000 -6200.000 3766.119 / PIE_GROUND: 3673.905 / PIE_EXPECTED_CAPSULE_Z: 3763.905
# PIE_IS_FALLING: False / PIE_MOVEMENT_MODE: <MovementMode.MOVE_WALKING: 1> / PIE_CAPSULE_HALF: 90.0
# PIE_CHECK: PASS
'{"mode":"pie-walk"}' | Set-Content Saved\ReplicaMapCollision\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_collision.py
# PIE_WALK_INPUT: forward / BEFORE: 8950.000 -6200.000 3766.119
# PIE_WALK: INPUT_ADDED
# 等一帧后 pie-check：
# PIE_PLAYER_LOC: 8950.178 -6200.000 3766.125
# PIE_WALK_MOVED_CM: 0.1782
# PIE_CHECK: PASS
# 然后 StopPIE + reset_view
```

- `PIE_CHECK` 判据：PIE 玩家存在、`IsFalling=False`、`MOVE_WALKING`、胶囊半高 90、
  z 与 HFL+90 的误差 <12 cm（实测 2.22 cm）；有 `PIE_WALK_BEFORE` 时还要求位移 >0.05 cm。
- 固定 PlayerStart 3875 比地面高约 201 cm，玩家按设计落到地面后站住；初始下落不是碰撞失败。
- PIE 画面 `Saved/Screenshots/pie_17_player.png` 只是编辑器视口机位，不能证明角色可见；决定性证据是上面的
  PIE world / player 读回和位移。停 PIE 后已 `reset_view`（相机 8950,-6200,3900 yaw 0 pitch -2）。
- 这一步只证明最小出生/站立/走动；没有验证长时间行走、跳跃、掉落边界、PvE、交互、性能基准。

## 5. 构建顺序与验证

当前 17 号图是分工具构建，`replica_map_import.mode_level` 会**清空整个关卡**后只重建 106 mesh + 3 scaffold；
之后按 17 号图既有顺序重建 lighting / objects / fx / scatter，**最后必须再跑 `replica_map_collision`**
（它补 PlayerStart + complex collision；`import` 之后它的 build 才保证 287）。最终 287 actor。

```powershell
# 关编辑器后的全量顺序（现有四步 + 本卡最后一步）
# replica_map_import.py mode level
# replica_map_lighting.py | replica_map_objects.py | replica_map_fx.py | replica_map_scatter.py  mode build
# replica_map_collision.py mode build        <- LXJ-480 新增，必须最后
# 然后各 verify（objects/fx/scatter 现在期望 287）
```

- `replica_map_objects` / `replica_map_fx` / `replica_map_scatter` 的 verify 契约已同步为 **287**；
  `replica_map_lighting` 接受 PlayerStart（存在时）并把它计入 class counts（不存在也允许，避免 lighting 在
  collision 之前 build 时失败）；`replica_map_verify` 最终要求 `LEVEL_PLAYERSTART: 1`、总 287。
- 最终验证：objects `0dee7544…`（287，RERUN 0）、fx `c86c1d92…`（287，RERUN 0）、scatter `f7872769…`
  （287，RERUN 0）、lighting `87de095e…`（RERUN 0）、level manifest `f9267756…`（287，LEVEL_PLAYERSTART 1，
  EXTRA 0）、collision verify PASS、`replica_map_convert --verify` PASS。
- 关/重开编辑器的全量重建不在本卡实测；本卡实测了 collision build 幂等（`COLLISION_CHANGED: 0`）和当前关卡验证。

## 6. 覆盖与盲区

- 覆盖：STM collision blob 结构/计数/包围体语义；固定 17 无 `.col`；106 STM+terrain complex-as-simple；
  PlayerStart 唯一/位置；PIE 出生、落地、站立、一次前进输入；287 actor 契约。
- 盲区：不是 `.col` 三角碰撞逐面复刻；未做长距离持续行走/跳跃/掉落边界；terrain 524,288 三角的 complex 碰撞
  未做性能基准；未做 Nanite/collision cooking；其余 71 张图/19 号图不在本卡；玩法/PvE/交互未做。
