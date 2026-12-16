# 任务卡：LXJ-480（map_rebuild · STM collision blob 审计 + 三角碰撞 / PlayerStart / 可走性 / 最小 PIE）

> owner：`owner 2026-12-16 说“ok, 继续”`（接 previous 已同意的 next_candidate：STM collision blob / PlayerStart / 可走性 / 最小 PIE）。
> 执行级别：`L2 核心`；scope：`map_rebuild`；工程基线：`d7baf34`（LXJ-479）/ `d46e974`（交接指针）。
> 状态：`done`（2026-12-16 完成）
> 结论（已按 pilot 实测）：**STM collision blob 是 1,564 个包围体**（model + 1,563 objects，每项 136 B；
> box 96 + sphere 16 + cylinder 20 + objIndex 4），**不是三角碰撞**；fixed 17 没有 `.col`（客户端另加载的三角碰撞文件）。
> 1,563 个 object index 全部对上 STM object 表；218 个碰撞 box 与渲染 bbox 差 >1 cm（最大 5214.159 cm），是独立包围代理。
> 因此 walkable 碰撞按旧 main-map 的已验收做法：对 106 个 STM 桶 + terrain 设 **CTF_USE_COMPLEX_AS_SIMPLE**（用渲染三角），
> 不用包围盒做玩家碰撞（旧 main-map 的 convex hull 曾把出生点判成阻挡）。PlayerStart 用旧 main-map 已验收
> `(8950,-6200,3875)` yaw 0；实测玩家落到 HFL 上、`MOVE_WALKING`、`IsFalling=False`，一次前进输入位移 0.1782 cm。
> 最终关卡 287 actor（106 mesh + 23 lighting + 121 props + 32 FX + 4 scatter + 1 PlayerStart）。

## 唯一目标

把 17 号图从“能看”推进到“能站、能走、最小 PIE 可验证”：

1. **STM collision blob 审计**：从固定 `17.stm` 末尾解析 `COLLISION_MODEL_DESC`，证明其结构/计数/包围体语义，
   写 `Saved/ReplicaMapCollision/17/collision.json`；记录它**不含三角面**，不是 walkable 碰撞来源。
2. **可走碰撞**：106 个 STM 桶 + terrain 的 StaticMesh BodySetup `collision_trace_flag = CTF_USE_COMPLEX_AS_SIMPLE`
   （旧 main-map 经验，NEXT-SESSION 1552–1590；避免 auto convex 把广场判阻挡）；关卡里 106+terrain 组件保持
   `QUERY_AND_PHYSICS / BlockAll`。
3. **PlayerStart**：`MX_PLAYERSTART` 一个，`(8950,-6200,3875)` yaw 0（旧 main-map 已验收位置；其下 HFL≈3673.9，
   胶囊半高 90；pilot 玩家落到 3766.1、walking）。不改变关卡视觉布局。
4. **最小 PIE**：`StartPIE` 后读 `[LingXuJie] Player ready at V(...)`；PIE 中玩家的 `IsFalling=False`、`MOVE_WALKING`；
   再注入一次前进输入，位置变化 >0（pilot +0.198 cm），证明不是只站在一个静态点；停 PIE 并还原相机。
5. 工具/契约：新 `Tools/replica_map_collision.py`（data build/verify + UE build/verify + PIE check/walk）；
   `replica_map_convert.parse_stm` 补 `collision_offset`（不改变其它输出）；把最终 actor 契约同步成 287
   （objects/fx/scatter/lighting/verify）；`Docs/MAP-COLLISION-17.md` + SKILL/DATA-MAP/NEXT-SESSION。

## 先读

- `Docs/NEXT-SESSION.md` 第 1552–1590 节（旧 main-map 碰撞真因与 `CTF_USE_COMPLEX_AS_SIMPLE` 修复）、
  第 1225 节（旧 PlayerStart）、第 512–521 节（17 号图当前 map 层状态）。
- `Docs/MAP-RECONSTRUCTION-SOP.md`（StartPIE/StopPIE/日志/相机）。
- `Docs/MAP-IMPORT-17.md`（106 STM+terrain 导入、collision=False 理由、未做 collision/PlayerStart）、
  `Docs/MAP-SCATTER-17.md`（最终 286 actor 契约与四步 rebuild 顺序）。
- 研究区：`Reports/scene-semantics.json`（STM collision blob 212,708 B）、`extracted/Map/17.stm`；
  client `4DyuchiGXGeometry__CoStaticModel.cpp:1046 ReadCollisionMesh`、`CoStaticModel.cpp:1206 .col`、
  `4DyuchiGRX_common_typedef.h:827/1016`（COLLISION_* 结构）。
- 代码：`Tools/replica_map_convert.py:parse_stm`、`Tools/replica_map_import.py:mode_level`、
  `Tools/replica_map_verify.py:_actor_manifest/mode_level`、`Tools/replica_map_objects/fx/scatter/lighting` 的
  `LEVEL_TOTAL_ACTORS`/expected classes、`Tools/build_moxiang_map.py:use_triangle_collision`（旧 main-map）、
  `Source/LingXuJie/LXJCharacter.cpp:29`（胶囊 42/90）、`Config/DefaultEngine.ini` GlobalDefaultGameMode=LXJGameMode。

## 允许修改

- 新增 `Tools/replica_map_collision.py`（data parser/UE build/verify/PIE check）。
- `Tools/replica_map_convert.py`（`parse_stm` 增加 `collision_offset`；不改其它输出/哈希契约）。
- `Tools/replica_map_objects.py`、`replica_map_fx.py`、`replica_map_scatter.py`、`replica_map_lighting.py`、
  `replica_map_verify.py`（最终 287 actor/PlayerStart 契约；不改其视觉效果）。
- `Docs/MAP-COLLISION-17.md`（新）、`MAP-IMPORT-17.md`、`SKILL-MAP-RECON.md`、`DATA-MAP.md`、`NEXT-SESSION.md`、
  `workflow/current.json`、`lessons.json` + `WORKFLOW-CORE.md`、任务卡。
- 本地不入 git：`Saved/ReplicaMapCollision/17/**`、`Saved/ReplicaMap*/17/**`、关卡 `.umap`（287 actors）、截图。

## 禁止

- 不用 STM collision blob 的包围盒直接生成玩家碰撞（会重演旧 main-map convex hull 阻挡/出生下坠）。
- 不改 STM/terrain 的视觉几何、材质、灯光、摆件、FX/scatter 位置；不改 MOD/Rotation/z 口径。
- 不把 287 契约只改成“多 1 个”而跳过 PlayerStart 位置/唯一性校验；不把 PIE 失败写成“工具不好使”。
- 不关/重启编辑器；不跑 RunGame.ps1；不改窗口尺寸/位置；不在重建前忘 StopPIE；不把相机留在临时位置。

## 执行步骤

1. 写新 card + `current.json` in_progress；`preflight`。
2. 数据：解析 STM collision blob（box/sphere/cylinder/objectIndex），核对 1,563 objects/212,708 B、与 object bbox；
   写 `collision.json`；`--verify-inputs/--convert/--verify`。
3. UE pilot（已做并保留）：106+terrain complex trace；`MX_PLAYERSTART`；StartPIE → 玩家落到 3766.1/WALKING；
   一次前进输入 +0.198 cm；StopPIE + reset_view。
4. 正式工具：`replica_map_collision.py` data + build/verify + PIE check/walk；幂等。
5. 契约：objects/fx/scatter/lighting/verify + `_actor_manifest` 的 PlayerStart/287；重新跑 verify；关卡 manifest。
6. 可复现最小 PIE：StartPIE（options `{}`）→ 日志 `Player ready at V(8950.00,-6200.00,3875.00)` → PIE check
   → 前进输入 → PIE check（位置变化）→ StopPIE → reset_view。保留截图/输出。
7. 文档/lesson；门禁；交接节 522。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_collision.py --verify-inputs
# STM_COLLISION_BLOB: 212708 / COLLISION_OBJECTS: 1563 / COLLISION_MODEL_DESC: 1 / INPUTS: PASS
py Tools\replica_map_collision.py --convert
# COLLISION_JSON: Saved/ReplicaMapCollision/17/collision.json / CONVERT: PASS
py Tools\replica_map_collision.py --verify
# COLLISION_OBJECTS: 1563 / OBJECT_INDEX_MISMATCH: 0 / COLLISION_VERIFY: PASS
'{"mode":"build"}' | Set-Content Saved\ReplicaMapCollision\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_collision.py
# COLLISION_ASSETS: 107 / COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE / PLAYERSTART: MX_PLAYERSTART / COLLISION_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapCollision\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_collision.py
# COLLISION_VERIFY: PASS / PLAYERSTART_COUNT: 1 / COLLISION_TRACE_BAD: 0
# StartPIE then:
# [LingXuJie] Player ready at V(X=8950.00, Y=-6200.00, Z=3875.00)
# PIE_CHECK: walking / IsFalling=False / capsule=90 / location ~3766
# PIE_WALK: +0.198 cm forward (or more) / PIE_CHECK: PASS
py Tools\replica_map_verify.py --verify-inputs   # INPUTS: PASS / PLAN_ASSETS: 106
# level/lighting/objects/fx/scatter verify all PASS with 287
py Tools\audit_data.py        # skill doc : matches FIXED_PAYLOAD_17
py Tools\harvest_skill.py --check   # up to date
py Tools\preflight.py         # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：STM collision blob 结构/计数/包围体语义；106 STM + terrain complex-as-simple；PlayerStart 位置/唯一性；
  PIE 出生、站立、MOVE_WALKING、一次前进输入位移；SM 最终 287 actor；level/lighting/objects/fx/scatter 回归。
- 盲区：没有 `.col` 三角碰撞文件；玩家碰撞用 UE 渲染三角而不是原客户端 `.col`；未做逐帧长时间行走、跳跃/掉落边界、
  PvE/交互/可破坏物；未做 Nanite/collision cooking 优化；terrain 524k 三角的 complex 碰撞只在最小 PIE 验证，未做性能基准；
  其它 71 图/19 号图不在本卡。

## 止损

PIE 若玩家下坠/卡住，先按旧 main-map 的检查顺序：组件 collision/BlockAll → trace flag → 出生点与 HFL → 是否有
overlap；同因连续两次不成立就写卡点报告（官方路径/证据/怀疑 A/B/C），不靠换起点/缩胶囊掩盖。

## 交接

- 完成后写 NEXT-SESSION 第 522 节，`py Tools\handoff.py --spec Saved\scratch\handoff.json`；门禁 log_scan/audit_tooling/
  preflight/harvest/audit_data。

## 结果（≤5 行）

- 审计：`17.stm` collision blob 212,708 B = 1,564 个 136 B 包围体（model+1,563 objects），无三角；固定 17 无 `.col`；
  218 个 box 与渲染 bbox 差>1 cm（最大 5214.159 cm），不能当玩家碰撞。walkable 用 106 STM+terrain 的
  `CTF_USE_COMPLEX_AS_SIMPLE`；`MX_PLAYERSTART` (8950,-6200,3875) yaw0。
- 最小 PIE：玩家 ready at (8950,-6200,3875) → 落到 3766.125、`MOVE_WALKING`、`IsFalling=False`、capsule 90；
  forward input 位移 **0.1782 cm**；StopPIE + reset_view。
- 最终 **287 actor**（106+23+121+32+4+1）；objects `0dee7544…`、fx `c86c1d92…`、scatter `f7872769…`、
  lighting `87de095e…`、level manifest `f9267756…` 全 PASS；collision `COLLISION_VERIFY: PASS`；
  `replica_map_convert --verify` PASS；工具 `Tools/replica_map_collision.py`（data/UE/PIE modes）。
