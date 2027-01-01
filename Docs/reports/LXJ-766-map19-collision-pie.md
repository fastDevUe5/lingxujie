# LXJ-766 报告：19 号图（玉门关）碰撞 / PlayerStart / 最小 PIE（replica_map_collision --map 19）

日期：2027-01-01；任务卡：`Docs/tasks/LXJ-766.md`；原资产修改：`否`（只读 2025 固定源 `extracted/Map/19.stm`、`19.hfl`
与 2026 已装版 `C:\MoyoI\新墨香\Map.pak` 的 `19.*` 条目；写工程 `Tools/`、`Docs/` 与 `Saved/` 本地产物、编辑器保存
`Content/Replica/Map/19/*.uasset` 的 `collision_trace_flag` 与 `Content/Maps/L_ReplicaMap19.umap` 的 `MX_PLAYERSTART`）。

## 1. 做了什么

- `Tools/replica_map_collision.py` 参数化 `--map <id>`（默认 `17`，LXJ-480 的 17 数据侧输出不变）：
  - 新增 `MAP_CONFIGS["17"]`（原 17 常量原样）与 `MAP_CONFIGS["19"]` + `select_map(map_id)`（重设
    `MAP_ID / STM_REL / STM_SHA256 / HFL_REL / EXPECTED_COLLISION_BYTES / EXPECTED_OBJECT_COUNT / LEVEL_PATH /
    TERRAIN_ASSET / PLAYER_START_LOCATION / PLAYER_START_YAW / EXPECTED_LEVEL_ACTORS / OUT_DIR / PLAN_PATH /
    COLLISION_JSON / LEDGER / BUILD_LEDGER / PIE_BEFORE / COMMAND_PATH`）+ `requested_map()`（`--map <id>` /
    `--map=<id>` / 环境变量 `LXJ_REPLICA_MAP`）；`cli()` 跳过 `--map` 与其值；`main()` 先 `select_map(requested_map())`；
    结尾改 `if __name__ in ("__main__", "__mcp__")`（可被包装 import）。19 契约：`stm_sha256 743b3cb1…`、
    collision 80,380 B / 590 objects、`level_path /Game/Maps/L_ReplicaMap19`、terrain `/Game/Replica/Map/19/terrain`、
    PlayerStart `(34938.2, -22914.9, 947.0)` yaw 0、`expected_level_actors 53`、`hfl_rel extracted/Map/19.hfl`。
  - `prepare_data()` 报错文案按图（`<stm_rel> SHA-256 mismatch`）；`mode_pie_check()` 的 HFL 改读 `HFL_REL`；
    `mode_verify_ue()` 的总 actor 数改 `EXPECTED_LEVEL_ACTORS`。
  - **`collision_assets()` 修正**：原实现无条件 `assets + [TERRAIN_ASSET]`，但 `import_plan.json` 已含 terrain
    （17：105 STM + terrain = 106 项；19：28 STM + terrain = 29 项）→ 旧 17 实际把 terrain 计了两次（107）；现只在
    terrain 缺失时才 append（19 = 29；17 重跑会打印 `COLLISION_ASSETS: 106`，17 关卡/资产未重跑未改；见
    `Docs/MAP-COLLISION-17.md` §3 更正注）。
  - `mode_verify_ue()` 若编辑器当前关卡不是 `LEVEL_PATH`，先 `LevelEditorSubsystem.load_level(LEVEL_PATH)`，校验后
    还原原关卡与相机（`RESTORED_LEVEL: ... CAMERA_RESTORED: yes/NO`，同 `replica_map_verify.mode_level` 口径）；
    已在目标关卡时行为不变（17 不受影响）。
- 新增 `Tools/replica_map19_collision.py`（编辑器包装，仿 `Tools/replica_map19_verify.py`）：
  `bash Tools/uepy.sh Tools/replica_map19_collision.py` 按 `Saved/ReplicaMapCollision/19/command.json` 的
  `build` / `verify` / `pie-check` / `pie-walk` / `status` 调 `select_map("19")` 下对应模式并恢复 17。
- 契约：`Tools/replica_map_verify.py` `MAP_CONFIGS["19"]["expected_level_player_start_actors"] 0→1`（注释同步）；
  `Tools/replica_map19_objects.py` `LEVEL_TOTAL_ACTORS 52→53`（+ `mode_verify_ue` `expected_counts` 加
  `"PlayerStart": 1`）。
- 文档：新增 `Docs/MAP-COLLISION-19.md`；`Docs/MAP-COLLISION-17.md` §3 更正 107 = 105 STM + terrain×2 的计数；
  覆盖矩阵 `M1.MAP19.SCENE` evidence/notes 追加（状态保持 `readback_verified`）；计划 §1/§3/§7 同步。
- 流程：数据侧（纯 Python）→ 运行中编辑器 pilot（≤12 资产：11 槽 + terrain）→ owner 批准关闭 GUI 编辑器 →
  官方 commandlet 全量 build + 幂等重跑 → 重启编辑器 + SetupLayout → verify ×2 + 回归 → PIE + 截图 + 恢复
  `L_Character` 默认视角。

## 2. 结果

### 2.1 数据侧（纯 Python；产物 `Saved/ReplicaMapCollision/19/`）

```powershell
py Tools\replica_map_collision.py --map 19 --verify-inputs
# STM_COLLISION_BLOB: 80380 / COLLISION_OBJECTS: 590 / COLLISION_MODEL_DESC: 1
# COLLISION_DESCRIPTOR_BYTES: 136 / COLLISION_COUNT_FIELD: 590 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BOX_VS_STM_BBOX_MAX_DIFF_CM: 1210.078
# COLLISION_BOX_VS_STM_BBOX_DIFF_OBJECTS: 376
# INPUTS: PASS
py Tools\replica_map_collision.py --map 19 --convert
# COLLISION_JSON: C:\Users\tk\Desktop\lingxujie\Saved\ReplicaMapCollision\19\collision.json
# COLLISION_OBJECTS: 590 / COLLISION_BYTES: 80380 / COLLISION_BLOB: bounding_volumes_only
# CONVERT: PASS
py Tools\replica_map_collision.py --map 19 --verify
# COLLISION_OBJECTS: 590 / COLLISION_BYTES: 80380 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BLOB: bounding_volumes_only (no triangles in the STM blob)
# COLLISION_VERIFY: PASS
```

- `19.stm` 2,684,138 B sha `743b3cb168f53521abbb1f5b682c8bd03b429a46f9080b2c072bcccd051b9334`；collision blob
  80,380 B sha `32eb09ab4461b0f3c809bdcecd62fecfa0335208e7cfd7e3bfdc0fcdb2aaeea7` = 1 model + 590 objects
  （136 B/项 + 4 B count；`(80380-140)/136 = 590` 整；count field 590）；model box
  `(-31.9249, -53.1375, 245.5865)..(50222.6016, 8793.377, 51334.5352)`、sphere center
  `(25095.3379, 4370.1196, 25790.0605)` r 44244.3281；590 个 object index 全唯一、全对上 STM 590 对象；
  376/590 个碰撞 box 与渲染 bbox 差 >1 cm（最大 1210.0781 cm）。
- **2026 基准**（只读）：`py Tools/read_2026_pak.py --pak "C:/MoyoI/新墨香/Map.pak" --match "19.*"
  --out Saved/scratch/lxj766_pak2026_19.json` → `READ-ONLY; PAK sha 58619891… size=676286092; ENTRIES:
  declared=4498 matched=6 matched_bytes=5233642`：

  | 条目 | 2026 大小 | 2026 sha256 | vs 2025 固定源输入 |
  | --- | ---: | --- | --- |
  | `19.hfl` | 1,188,942 | `ae440a0f…36bf28` | 同 `MAP_INPUTS["19"]` 逐字节一致 |
  | `19.lm` | 0 | `e3b0c442…`（空） | — |
  | `19.map` | 3,090 | `f73ae2ba…f3163` | 一致 |
  | `19.stm` | 2,684,138 | `743b3cb1…51b9334` | 一致 |
  | `19.vch` | 1,115,136 | `5073234e…a7d9d` | 一致 |
  | `19.vcl` | 242,336 | `3a14a024…857a` | 一致 |

  2026 `Map.pak` 没有 `19.col`（matched 6 条里无）→ 与 2025 一样“无 `.col` 三角碰撞文件”。
- 17 默认回归：`py Tools\replica_map_collision.py --verify-inputs` 与改前一致（`STM_COLLISION_BLOB: 212708 /
  COLLISION_OBJECTS: 1563 / COLLISION_MODEL_DESC: 1 / COLLISION_DESCRIPTOR_BYTES: 136 / COLLISION_COUNT_FIELD:
  1563 / OBJECT_INDEX_MISMATCH: 0 / COLLISION_BOX_VS_STM_BBOX_MAX_DIFF_CM: 5214.159 /
  COLLISION_BOX_VS_STM_BBOX_DIFF_OBJECTS: 218 / INPUTS: PASS`）；`--verify`（数据）→ `COLLISION_VERIFY: PASS`。

### 2.2 pilot（运行中编辑器 pid 22864；≤12 资产）

`Saved/scratch/lxj766_pilot.py`（bash Tools/uepy.sh）：11 个 pilot 槽 `(0,1,2,8,9,12,14,17,25,26,27)` 对应
`stm_material_000/001/002/008/009/012/014/017/025/026/027` + `terrain` 共 12 个资产：

```
PILOT_ASSET: /Game/Replica/Map/19/stm_material_000 before=<CollisionTraceFlag.CTF_USE_DEFAULT: 0> after=<CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE: 3> OK
…（12 条同形，terrain 收尾）…
LXJ766_PILOT: 12/12 saved, 0 failed
LXJ766_PILOT: PASS
```

### 2.3 全量 commandlet（owner 批准关 GUI 编辑器后）

- 批准：owner 2027-01-01 会话批准“关编辑器跑 commandlet”。关闭记录：
  `py Tools/editor_restart.py --action close --owner-approved --reason "LXJ-766 map19 collision build commandlet
  needs the GUI editor closed (owner approved 2027-01-01)"` → `sent WM_CLOSE to pid 22864 / closed / recorded close`。
- command.json `Saved/ReplicaMapCollision/19/command.json` = `{"mode":"build"}`；命令
  （日志 `Saved/scratch/lxj766_build19_{1,2}.log`）：

```bash
LXJ_REPLICA_MAP=19 UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/replica_map_collision.py -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
```

- 第 1 次：`COLLISION_ASSETS: 30 / COLLISION_CHANGED: 17 / COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE /
  PLAYERSTART: MX_PLAYERSTART / PLAYERSTART_COUNT: 1 / PLAYERSTART_REMOVED: 0 / LEVEL_ACTORS: 53 /
  COLLISION_BUILD: PASS` —— 17 = 29 资产减去 pilot 已改的 12 个；**30 = plan 已含 terrain 又被 append 一次**。
- 修 `collision_assets()`（只在缺失时 append terrain）→ 第 2 次：`COLLISION_ASSETS: 29 / COLLISION_CHANGED: 0 /
  COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE / PLAYERSTART: MX_PLAYERSTART / PLAYERSTART_COUNT: 1 /
  PLAYERSTART_REMOVED: 0 / LEVEL_ACTORS: 53 / COLLISION_BUILD: PASS`（幂等）。
- `Saved/ReplicaMapCollision/19/build_ledger.json`：`assets 29 / changed 0 / failures [] / level
  /Game/Maps/L_ReplicaMap19 / level_actors 53 / player_start MX_PLAYERSTART / player_start_location
  [34938.2,-22914.9,947.0] / player_start_removed 0 / saved true`。
- 重启编辑器：`EditorGuard.ps1 -Action restart` → pid 9244（MCP 127.0.0.1:8000 listening）；`SetupLayout.ps1`
  → `layout applied`；`Status.ps1`：`level /Game/Maps/L_Character actors 4 / camera 8950,-6200,3900 yaw 0 pitch
  -2.0 / default view: yes / windows: none / guard healthy`。

### 2.4 编辑器 verify 与回归（重启后 pid 9244）

```powershell
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapCollision\19\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map19_collision.py
# COLLISION_ASSETS: 29 / COLLISION_TRACE_BAD: 0 / COMPONENT_BAD: 0
# PLAYERSTART_COUNT: 1 / PLAYERSTART_PROBLEMS: 0 / LEVEL_ACTORS: 53
# RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes
# COLLISION_VERIFY: PASS
```

- 两次运行同输出（`REPLICA_MAP19_COLLISION_EXIT: 0`）；`Status.ps1` 复核回 `L_Character` + 默认相机。
  （首试时 `mode_verify_ue` 不载关卡 → 对着 `L_Character` 报 `PLAYERSTART_COUNT: 0 / LEVEL_ACTORS: 4 / FAIL`；
  已给 `mode_verify_ue` 加“非目标关卡则载入并校验后还原”，两次 PASS。）
- 几何 verify：`bash Tools/uepy.sh Tools/replica_map19_verify.py`（command.json mode=verify）→
  `ASSETS: STATICMESH=29 / MISSING: 0 EXTRA: 0 MATERIAL_ASSETS_CREATED: 0 / CLASS/TRIANGLE/VERTEX/BOUNDS/UV/
  WINDING/SLOT/COLOR_PRESENT/TERRAIN_UV/API 全 0 / RERUN_CHANGED: 0 / LEDGER_SHA256
  7b8b066be680b7ccdd9d75e1d8456fb9f46425a3f461d06564463d4e4eaa85a3 / VERIFY_SECONDS: 14.3 /
  MAP_IMPORT_VERIFY: PASS`。
- 关卡读回（mode=level）→ `LEVEL_ACTORS: 29 LEVEL_PROPS: 20 LEVEL_FX: 0 LEVEL_SCATTER: 0
  LEVEL_SCAFFOLD_ACTORS: 3 LEVEL_MESH_MISMATCH: 0 / LEVEL_PLAYERSTART: 1 / LEVEL_EXTRA_ACTORS: 0 /
  LEVEL_MANIFEST_SHA256: 2ddbc90b436803508a5ec16d4d4eb51cce729a619e8938b5cf16da7734b75211 /
  RESTORED_LEVEL: /Game/Maps/L_Character CAMERA_RESTORED: yes / LEVEL_REOPEN: PASS`（LXJ-758 的 `017aa317…`
  因多 1 个 `MX_PLAYERSTART` 变为 `2ddbc90b…`）。
- 摆件 verify：`bash Tools/uepy.sh Tools/replica_map19_objects.py`（mode=verify）两次：
  - 第 1 次 `MESH_ASSETS 4/4 / MIC_ASSETS 5/5 / FIRE_MATERIAL PASS / ANIM_TEXTURES 4/4 / ANIM_MASTERS 3/3 /
    UV1 PASS / REGISTRY 17/17 / PROP_ACTORS 20 / OBJECT_MISMATCH 0 / SHADOW_MISMATCH 0 / ASSET_PROBLEM 0 /
    LEVEL_TOTAL_ACTORS 53 / CLASS_MISMATCH 0 / RERUN_CHANGED: 1 / OBJECTS_LEDGER_SHA256 60e49e17… /
    OBJECTS_VERIFY: FAIL`（账变更：`class_counts` 增 `PlayerStart`、`level_actors` 52→53；预期）。
  - 第 2 次 `RERUN_CHANGED: 0 / OBJECTS_LEDGER_SHA256: 60e49e17a83304b60aa5035ee57de2f15e4078e7c086bd2123c6cce9e95036c2
    / OBJECTS_VERIFY: PASS`。
- 材质 verify：`bash Tools/uepy.sh Tools/replica_map19_materials.py`（mode=verify）→ `MESHES: 28 / SLOTS_OK:
  28/28 / WORLDGRID: 0 / MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0 / MASTER_PROBLEMS: 0 / GROUND_PROBLEMS: 0 /
  TERRAIN_MATERIAL: PASS / ASSETS expected=30 registry=30 missing=0 extra=0 / RERUN_CHANGED: 0 /
  LEDGER_SHA256: 18544b52661359ada95e9df58710c5ab2a7bdc5aeeb666bfe74d0610b08ef58a / MATERIAL_BIND: PASS`。

### 2.5 最小 PIE（`Saved/scratch/lxj766_pie.py`）

- `StopPIE` → load `/Game/Maps/L_ReplicaMap19` → `LXJ766 LOAD_MAP True world=/Game/Maps/L_ReplicaMap19.L_ReplicaMap19
  actors=53 playerstarts=MX_PLAYERSTART(34938.20,-22914.90,947.00)yaw0.00` → MCP `StartPIE` `{"options":{}}`；
- 日志 `[2027.01.01-04.33.13:889][494]LogTemp: [LingXuJie] Player ready at V(X=34938.20, Y=-22914.90, Z=947.00)
  (level 1)`；
- `pie-check`：`PIE_PLAYER: /Game/Maps/UEDPIE_0_L_ReplicaMap19.L_ReplicaMap19:PersistentLevel.LXJCharacter_0 /
  PIE_PLAYER_LOC: 34938.200 -22914.900 839.263 / PIE_GROUND: 746.950 / PIE_EXPECTED_CAPSULE_Z: 836.950 /
  PIE_IS_FALLING: False / PIE_MOVEMENT_MODE: <MovementMode.MOVE_WALKING: 1> / PIE_CAPSULE_HALF: 90.0 /
  PIE_CHECK: PASS`（z 差 2.313 cm < 12）；
- `pie-walk`：`PIE_WALK_INPUT: forward / BEFORE: 34938.200 -22914.900 839.263 / PIE_WALK: INPUT_ADDED` → 0.8 s →
  `pie-check`：`PIE_PLAYER_LOC: 34938.572 -22914.900 839.242 … PIE_WALK_MOVED_CM: 0.3726 / PIE_CHECK: PASS`；
- PIE 中 MCP `CaptureViewport`（机位 `(34300,-22915,1220)` yaw 0 pitch −14，只对这一张生效）→
  `Saved/Screenshots/ReplicaMap19_collision_pie.png`（1,136,388 B；画面：沙地地形 + 两侧火盆 + 背景石柱/泉 +
  中心 `MX_PLAYERSTART` 图标；与 17 的 `pie_17_player.png` 一样只作现场记录，决定性证据是 PIE 读回与位移）；
- `StopPIE` → 恢复 `L_Character`（`LXJ766 RESTORE True world=/Game/Maps/L_Character.L_Character`）→
  `Tools/reset_view.py` → 状态：`world=/Game/Maps/L_Character.L_Character / camera loc=(8950.0,-6200.0,3900.0)
  yaw=0.00 pitch=-2.00 / game_world=None`；`Status.ps1`：default view yes / windows none。

### 2.6 PlayerStart 选址（新客户端自定义）

- 4 个 `hwalo01` 摆件（`Saved/ReplicaMapObjects/19/objects_plan.json`）中心：x 均值 34938.2002、y −22914.9248；
  yaw 0（+X，面向火盆环前方）；HFL 双线性 746.948（`extracted/Map/19.hfl`）→ z = 746.95 + 200 = 947.0（同 17 的
  “高于地面 ~200 cm 落下”做法）。坡 5.12°。
- 几何净空（glTF 坐标是米/Y-up，UE = (x·100, z·100, y·100)）：玩家高度带 z≤1300 最近 STM 顶点水平 999.4 cm
  （`stm_material_009` (33938.8, -22906.6, 819.6)）；全图最近顶点 71.6 cm 但在 z=2603.6（地面以上
  1,856.6 cm，头顶）；最近的 `MX_OBJ_*` 摆件约 1,208 cm。

## 3. 覆盖矩阵与计划

- `M1.MAP19.SCENE`：evidence/notes 追加 LXJ-766（碰撞 blob 审计、2026 等价、29 资产 complex-as-simple、
  `MX_PLAYERSTART`、53 actor、PIE 站立 + 前进 0.3726 cm、回归 `MAP_IMPORT_VERIFY` / `LEVEL_REOPEN` /
  `OBJECTS_VERIFY` / `MATERIAL_BIND`）；状态保持 `readback_verified`，`verify` 命令仍为
  `bash Tools/uepy.sh Tools/replica_map19_verify.py` → `MAP_IMPORT_VERIFY: PASS`（碰撞验证命令写在 notes/报告）。
- `py Tools/replica_coverage.py --write && --check` → `REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13
  unverified_claims=0`（`STATUS: not_started=4 extracted=3 implemented=8 readback_verified=23 original_verified=0
  blocked=2`）。
- 计划 §1（新增 LXJ-766 条目）、§3 M1 当前、§7 第 19 条（owner 批次→20、之后→21）同步。

## 4. 怎么验证的

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_collision.py --map 19 --verify-inputs
# STM_COLLISION_BLOB: 80380 / COLLISION_OBJECTS: 590 / COLLISION_MODEL_DESC: 1
# COLLISION_DESCRIPTOR_BYTES: 136 / COLLISION_COUNT_FIELD: 590 / OBJECT_INDEX_MISMATCH: 0
# COLLISION_BOX_VS_STM_BBOX_MAX_DIFF_CM: 1210.078 / COLLISION_BOX_VS_STM_BBOX_DIFF_OBJECTS: 376 / INPUTS: PASS
py Tools\replica_map_collision.py --map 19 --convert
# COLLISION_OBJECTS: 590 / COLLISION_BYTES: 80380 / COLLISION_BLOB: bounding_volumes_only / CONVERT: PASS
py Tools\replica_map_collision.py --map 19 --verify
# COLLISION_VERIFY: PASS
py Tools\replica_map_collision.py --verify-inputs
# 17 默认回归：STM_COLLISION_BLOB: 212708 / COLLISION_OBJECTS: 1563 / OBJECT_INDEX_MISMATCH: 0 / INPUTS: PASS
# commandlet（owner 批准关编辑器后，command.json {"mode":"build"}，LXJ_REPLICA_MAP=19）：
# COLLISION_ASSETS: 29 / COLLISION_CHANGED: 0 / COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE
# PLAYERSTART: MX_PLAYERSTART / PLAYERSTART_COUNT: 1 / PLAYERSTART_REMOVED: 0 / LEVEL_ACTORS: 53 / COLLISION_BUILD: PASS
# 编辑器 verify（command.json {"mode":"verify"}，bash Tools/uepy.sh Tools/replica_map19_collision.py，两次）：
# COLLISION_ASSETS: 29 / COLLISION_TRACE_BAD: 0 / COMPONENT_BAD: 0
# PLAYERSTART_COUNT: 1 / PLAYERSTART_PROBLEMS: 0 / LEVEL_ACTORS: 53
# RESTORED_LEVEL: /Game/Maps/L_Character   CAMERA_RESTORED: yes / COLLISION_VERIFY: PASS
bash Tools/uepy.sh Tools/replica_map19_verify.py
# MAP_IMPORT_VERIFY: PASS（RERUN_CHANGED: 0、LEDGER 7b8b066b…）；mode=level：LEVEL_PLAYERSTART: 1 /
# LEVEL_ACTORS: 29 / LEVEL_PROPS: 20 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: 2ddbc90b… / LEVEL_REOPEN: PASS
bash Tools/uepy.sh Tools/replica_map19_objects.py
# 次跑：RERUN_CHANGED: 0 / OBJECTS_LEDGER_SHA256: 60e49e17… / LEVEL_TOTAL_ACTORS: 53 / OBJECTS_VERIFY: PASS
bash Tools/uepy.sh Tools/replica_map19_materials.py
# RERUN_CHANGED: 0 / LEDGER_SHA256: 18544b52… / MATERIAL_BIND: PASS
py Tools\replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0
py Tools\audit_data.py
# 末行：skill doc : matches FIXED_PAYLOAD_17（inputs 10/11 = 既有 BLK-001）
bash Tools\audit_tooling.sh
# RESULT: clean
bash Tools\log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools\retro.py check
# RESULT: OK
py Tools\preflight.py
# PREFLIGHT: ready
```

- PIE 证据文本：`Saved/scratch/lxj766_pie_check1.txt`、`lxj766_pie_walk.txt`、`lxj766_pie_check2.txt`；
  commandlet 日志：`Saved/scratch/lxj766_build19_1.log`、`lxj766_build19_2.log`；2026 pak 探针：
  `Saved/scratch/lxj766_pak2026_19.json`（均在 `Saved/`，不入库）。

## 5. 覆盖范围与盲区

- 覆盖：19.stm collision blob 结构/计数/包围体语义（80,380 B / 590 objects / index 全对 / 无三角）；2026 `Map.pak`
  `19.*` 6 条与 2025 逐字节一致（含无 `19.col`）；29 资产（28 STM 桶 + terrain）complex-as-simple 与关卡 29 组件
  `QUERY_AND_PHYSICS / BlockAll`；`MX_PLAYERSTART` 唯一/位置/朝向；PIE 出生、落地、站立（`MOVE_WALKING`、
  `IsFalling=False`、胶囊 90、z=HFL+90+2.31 cm）、一次前进输入位移 0.3726 cm；53 actor 契约与
  geometry/level/objects/materials 回归；17 数据侧输出回归。
- 盲区：不是 `.col` 三角碰撞逐面复刻（2025/2026 均无 `19.col`）；未做长距离持续行走/跳跃/掉落边界；terrain
  524,288 三角 complex 碰撞未做性能基准；未做 Nanite/collision cooking；未与客户端同机位参考帧对照；PlayerStart
  位置是**新客户端自定义**（火盆环中心），不是原版出生点证据；20 个 `MX_OBJ_*` 摆件（`collision=False` 导入、无
  simple shapes、离出生点 >1,200 cm）的碰撞未验证；9 只怪/玩法/PvE/交互不在本卡；17 UE build/verify 未重跑（只
  改了 `collision_assets()` 去重，未改 17 关卡/资产/台账）。
- 过程事件：按 owner 2027-01-01 批准关闭 GUI 编辑器一次（`editor_restart.py --action close --owner-approved`），
  commandlet 后 `EditorGuard.ps1 -Action restart`（pid 9244）+ `SetupLayout.ps1`；PIE 后已恢复 `L_Character`
  默认视角。

## 6. 下一步（候选）

1. **c03_catalog_2026_wire**：WBP_P3Catalog 默认路径切换读 2026 staging（改 C++ 源/测试常量 86/24→87/23 + 关编辑器
   重跑 headless `p3_catalog.py --assemble/--build/--readback` + `run_tests.sh`）——需 owner 批准关编辑器。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **17 原型单元升级**：`differs` / `pending_diff` 单元（UI 脚本/文字表、18 tif、5 个 M1 原型单元）——依赖
   B02/B03/B04/B05 与 U-* 候选。
4. 研究区若接 U-EFF-1 / U-UI-1 / U-TAB-1 并更新 dispatch 再开对应 M2/M3 卡。
