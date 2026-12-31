# LXJ-759 报告：19 号图（玉门关）材质/贴图绑定（replica_map_materials --map 19）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-759.md`；原资产修改：`否`（只读 `Saved/ReplicaMap/19/{materials.json,hfl.json,vch.bin}`、`Saved/ReplicaTexture/assets.jsonl`、研究区 `Reports/image-census-records.jsonl` 与 tile 载荷；写工程 `Tools/`、`Saved/ReplicaMapMaterials/19/`、`Content/Replica/Map/19_Materials/`）。

## 1. 做了什么

- `Tools/replica_map_materials.py` 参数化 `--map <id>`（默认 `17`，LXJ-467..486 的常量/账/输出不变）：
  - 新增 `MAP_CONFIGS["17"]`（原 17 常量原样）与 `MAP_CONFIGS["19"]` + `select_map(map_id)`（重设 `DATA_ROOT / LOCAL_ROOT / ASSET_ROOT / MATERIAL_ROOT / MASTER_* / GROUND_TEXTURE_NAMES / EXPECTED_* / PILOT_STM_SLOTS / FROZEN_*`）；`requested_map()` 认 `--map <id>` / `--map=<id>` / 环境变量 `LXJ_REPLICA_MAP`；`cli()` 跳过 `--map` 与其值；`main()` 先 `select_map(requested_map())`。
  - `build_plan` 的 4 张地面 PNG 路径与 `ground_coordinates` 规则文案改按图生成（17 输出逐字节不变）；其余 17 规则/节点图/读回口径原样复用（LXJ-482/483 贴图身份、LXJ-486 TIF masked、HFL cell 低 14 位槽/高 2 位方向、地面 4 图规则、世界坐标地面材质）。
  - 19 契约：`expected_materials 28 / expected_material_missing 0 / expected_stm_stems 21 / expected_hfl_slots 39 / expected_hfl_used 36 / expected_hfl_missing_used 0 / expected_atlas_tiles 36 / pilot_stm_slots (0, 9)`。
- 新增 `Tools/replica_map19_materials.py`（编辑器包装，仿 `Tools/replica_map19_verify.py`）：`bash Tools/uepy.sh Tools/replica_map19_materials.py` 按 `Saved/ReplicaMapMaterials/19/command.json` 的 `pilot`/`verify`/`status`/`rollback` 模式调用 `select_map("19")` 下对应模式并恢复 17；`build` 仅 commandlet（拒绝在 GUI 编辑器里跑）。
- **2026 基准**：19 用到的 28 STM + 39 HFL 贴图 identity 全部为 `pak:Map.pak#…`（Map.pak 2025/2026 共享 4,381 条且 `shared_equal 4381`，2026 独有仅 117 条 `xmas*`）→ 与 2026 已装版逐字节相同，无需 2026 补充项；19.stm/hfl/vcl/vch 已由 LXJ-748 探针证共享一致。
- 流程：纯 Python 数据侧 → 运行中编辑器 pilot（≤12 资产）→ owner 批准关闭 GUI 编辑器 → 官方 commandlet 全量 build + 幂等重跑 → 重启编辑器 → 编辑器 verify 两次 + 几何 verify 回归 → 截图 + 恢复 `L_Character` 默认视角。

## 2. 结果

### 2.1 输入哈希（`py Tools/replica_map_materials.py --verify-inputs --map 19` → `INPUT_HASH_MISMATCH: 0 / INPUTS: PASS`）

| 文件 | SHA-256 |
| --- | --- |
| `Saved/ReplicaMap/19/materials.json` | `3e955d0e84a6724ff6d6e19e793e6557eac08fce608faaf14c2dbd1f5be645ea` |
| `Saved/ReplicaMap/19/hfl.json` | `5d9e61ca762d2b4cc5c36fa5758fa26e7c0effd698a2a28de6b022964596b32d` |
| `Saved/ReplicaMap/19/vch.bin` | `5073234ec007fb387cc839505c2f0fb54361df1fa9af60b9173b1ec0c30a7d9d` |
| `Saved/ReplicaTexture/assets.jsonl` | `d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd`（= 17 冻结值） |
| 研究区 `Reports/image-census-records.jsonl` | `97dbb9a76479bfbf258d4ca8fe6cb6dcd8424d0b8cd8ef99b819a7f9e82fbf0e`（= 17 冻结值） |

### 2.2 材质计划（`--plan --map 19` → `PLAN: PASS`）

- `STM_SLOTS: 28 / UNIQUE_STEMS: 21 / RESOLVED_UNIQUE: 21 / MISSING_UNIQUE: 0 / MASKED: 7`；`HFL_SLOTS: 39 / HFL_USED: 36 / HFL_MISSING: 0 / HFL_MISSING_CELLS: 0 / MIC_COUNT: 21`。
- STM 解析（规则同 17：STM `.tif/.TIF` 只取 `__tif` 且 masked；`.tga/.TGA` 走 `dds > tga` 且 base）：
  - 11 个 `.tif/.TIF` 槽（0/3/5/12/13/14/15/16/18/20/25）→ 7 个唯一 TIF stem：`n_tree_002`、`n_tree_003`、`default_tree00`、`default_tree01`、`default_tree02`、`n_tree_001`、`skel` → `__tif` + `M_Map19_Masked`（`MI_n_tree_002` / `MI_n_tree_003` / `MI_default_tree00/01/02` / `MI_n_tree_001` / `MI_skel`）。
  - 17 个 `.tga/.TGA` 槽 → 14 个唯一 stem 全部 `__dds` + `M_Map19_Base`：`n_tree_004`、`70_sorim_stone02`、`70_sorim_stone03`、`73_quest_eff`、`19_gate`、`19_stone00`、`19_stone`、`n_stone_001`、`ok_king01`、`ok_king02`、`ok_buddha01`、`ok_buddha02`、`gea_pill_001`、`gea_pill_002`。
  - 28/28 槽解析成功（0 未解析）；`MI_unresolved` 仍建但无槽引用（`unresolved.stems = []`）。21 个 MIC（7 masked + 14 base）+ `MI_unresolved`。
  - 贴图尺寸（ledger）：`n_tree_002/003/001` 512×512 TIF、`default_tree00/01/02` 256×256 TIF、`skel` 128×128 TIF；DDS 256×256（`70_sorim_stone03` 128×128、`n_stone_001` 256×512、`gea_pill_001` 32×128、`gea_pill_002` 64×128、`73_quest_eff` 512×512）。
- HFL：39 槽（`tile_9_1..22` 槽 0..21 + `tile_19_01..17` 槽 22..38）全部为 64×64 `__dds`；36 个被 cell 表用到（0..8、11..20、22..38），缺失槽 0、缺失格 0；fallback = 最常用槽 0 `tile_9_1.tga`（17,333 格）；方向分布 0:50,448 / 1:5,023 / 2:5,065 / 3:5,000。

### 2.3 地面烘焙（`--bake --map 19` → `BAKE: PASS`）

| 图 | 尺寸 | SHA-256 |
| --- | --- | --- |
| `Saved/ReplicaMapMaterials/19/ground/ground_19_index.png` | 256×256 | `1167293a2516e0707fcda139de0af0f59aac814d8dce5d8aed41f094553d5ec4` |
| `Saved/ReplicaMapMaterials/19/ground/ground_19_atlas.png` | 512×512（8×8 槽，36 tile） | `7f53398d283c9c788922cd530138cdd826a7afc1d035a217c66974e6e64595d3` |
| `Saved/ReplicaMapMaterials/19/ground/ground_19_macro.png` | 256×256 | `23b8ffd01e2137c0f70e0bdd2a9d51ca714e854670d67735f437c0a0cbba2537` |
| `Saved/ReplicaMapMaterials/19/ground/ground_19_shade.png` | 513×513（vch 16×16 对象块 33×33） | `82eac9b665cf953a4cf5727a4987265057d4018f1ccd0f08bfa84f76dae3cab7` |

`GROUND_ATLAS_TILES: 36/64 / GROUND_FALLBACK_CELLS: 0 / GROUND_MISSING_SLOTS: 0`；`--verify --map 19` → `RERUN_CHANGED: 0 / PLAN_SHA256: 6aea1082258919af7ddacafb29ff39b9c9e73cd600082db7c98c5ff9f6a15345 / MATERIAL_PLAN_VERIFY: PASS`（两次相同）。

### 2.4 pilot（运行中编辑器 pid 19556；`command.json` = `{"mode":"pilot"}`）

```
CREATED_MASTER M_Map19_Base masked=False
CREATED_MASTER M_Map19_Masked masked=True
CREATED_TEXTURE T_Map19_GroundIndex / T_Map19_GroundAtlas / T_Map19_GroundMacro / T_Map19_GroundShade
CREATED_GROUND_MATERIAL M_Map19_Ground
CREATED_MIC MI_n_tree_002
CREATED_MIC MI_19_gate
PILOT_CREATED: 9
PILOT_SLOT_CHANGED: 3
PILOT: 12/12 saved, 0 failed
PILOT: PASS
```

- 12 targets = 2 母材质 + 4 地面贴图 + 1 地面材质 + 2 MIC（槽 0 `n_tree_002.tif` masked TIF；槽 9 `19_gate.tga` opaque DDS）+ 2 桶槽（0/9）+ terrain。产物 9 个 `.uasset` 落在 `/Game/Replica/Map/19_Materials/`。
- pilot 后几何 verify 回归：`MAP_IMPORT_VERIFY: PASS`（`SLOT_MISMATCH: 0`、`MATERIAL_ASSETS_CREATED: 0`、`RERUN_CHANGED: 0`）。

### 2.5 全量 commandlet（owner 批准关闭 GUI 编辑器后；`LXJ_REPLICA_MAP=19`）

| 步骤 | 结果 |
| --- | --- |
| build 第 1 次 | `MATERIALS_CREATED: 21 / MATERIALS_EXPECTED: 30 / MATERIALS_REGISTRY: 30 / MESHES_SLOT_SET: 26 / MESHES_OK: 28/28 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS` |
| build 第 2 次（幂等） | `MATERIALS_CREATED: 0 / MATERIALS_EXPECTED: 30 / MATERIALS_REGISTRY: 30 / MESHES_SLOT_SET: 0 / MESHES_OK: 28/28 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS` |

- 产物：`Content/Replica/Map/19_Materials/` 30 个 `.uasset`（4 母材质 `M_Map19_{Base,Masked,Flat,Ground}` + 4 地面贴图 `Ground/T_Map19_Ground{Atlas,Index,Macro,Shade}` + 21 MIC `Instances/MI_<stem>` + `Instances/MI_unresolved`）；`Saved/ReplicaMapMaterials/19/` 台账（`materials_plan.json / ground_plan.json / ground/ground_19_*.png / pilot.json / build.json / verify.json / command.json`）；`Content/Replica/Map/19/` 下无材质资产。

### 2.6 编辑器读回（重启后 pid 6272；`bash Tools/uepy.sh Tools/replica_map19_materials.py`，`command.json` = `{"mode":"verify"}`）

第 1 次：
```
MESHES: 28
SLOTS_OK: 28/28
WORLDGRID: 0
MIC_PARENT_MISMATCH: 0
MIC_TEX_MISMATCH: 0
MASTER_PROBLEMS: 0
GROUND_PROBLEMS: 0
TERRAIN_MATERIAL: PASS
ASSETS: expected=30 registry=30 missing=0 extra=0
RERUN_CHANGED: N/A (first verify)   LEDGER_SHA256: 18544b52661359ada95e9df58710c5ab2a7bdc5aeeb666bfe74d0610b08ef58a
MATERIAL_BIND: PASS
```
第 2 次：同一组计数 + `RERUN_CHANGED: 0 / LEDGER_SHA256: 18544b52… / MATERIAL_BIND: PASS`。`verify.json`：29 行（28 桶 + terrain），`problems=[]`，`material_under_mesh_root=[]`。

### 2.7 几何 verify 回归（`bash Tools/uepy.sh Tools/replica_map19_verify.py`）

`ASSETS: STATICMESH=29 / MISSING: 0 EXTRA: 0 MATERIAL_ASSETS_CREATED: 0`、CLASS/TRIANGLE/VERTEX/BOUNDS/UV/WINDING/SLOT/COLOR_PRESENT/TERRAIN_UV/API 全 0、`RERUN_CHANGED: 0`、`LEDGER_SHA256: 7b8b066b…`（与 LXJ-758 相同）、`MAP_IMPORT_VERIFY: PASS`。

### 2.8 截图与现场恢复

- `Saved/Screenshots/ReplicaMap19_materials.png`（MCP `CaptureViewport`，机位 (26000,-62000,13000) pitch −14 yaw 82，与 LXJ-758 几何截图同机位）：地形沙地/戈壁贴图、岩柱、建筑、树木（masked 树叶透明生效）全部可见。
- `Saved/Screenshots/ReplicaMap19_materials_close.png`（近景机位 (34000,-31500,4200) pitch −8 yaw 90）：岩石/拱门/棕榈树贴图与 masked 树叶。
- 截后恢复 `/Game/Maps/L_Character` + `Tools/reset_view.py`；`Tools/Status.ps1`：`editor running pid 6272 / mcp listening / guard healthy / level /Game/Maps/L_Character / camera 8950,-6200,3900 yaw 0 pitch -2.0 / default view: yes / windows: none`。

### 2.9 17 回归（默认 `--map 17` 未变）

- `py Tools/replica_map_materials.py --verify-inputs / --plan / --verify`（默认 17）输出与改前逐行一致：`INPUT_HASH_MISMATCH: 0 / MATERIALS: 105 / RESOLVED: 104 / MISSING: 1`（`MISSING_SLOT: 96 test4.TIF`）；`STM_SLOTS: 105 / UNIQUE_STEMS: 96 / RESOLVED_UNIQUE: 95 / MISSING_UNIQUE: 1 / MASKED: 13 / HFL_SLOTS: 70 / HFL_USED: 55 / HFL_MISSING: 22 / HFL_MISSING_CELLS: 2069 / MIC_COUNT: 95 / PLAN: PASS`；`RERUN_CHANGED: 0 / PLAN_SHA256: 35a57c835edffb1d9a7b048213dcbd6d8c31fd608828c877e6c0cd13dd55d9af / MATERIAL_PLAN_VERIFY: PASS`。
- `Saved/ReplicaMapMaterials/17/**` 文件 SHA-256 与改前逐一相同；17 数据账未动；17 的 UE build/verify/pilot 未重跑。

## 3. 覆盖矩阵与计划

- `M1.MAP19.SCENE`：implementation/evidence/notes 追加 LXJ-759（28 STM 桶 + terrain 材质绑定 → `/Game/Replica/Map/19_Materials/` 30 资产；`MATERIAL_BIND: PASS`（`verify` 命令 `bash Tools/uepy.sh Tools/replica_map19_materials.py`）、几何 verify 回归 `MAP_IMPORT_VERIFY: PASS`）；verify 命令保持 `bash Tools/uepy.sh Tools/replica_map19_verify.py` → `MAP_IMPORT_VERIFY: PASS`。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0`（`STATUS: not_started=4 extracted=3 implemented=8 readback_verified=21 original_verified=0 blocked=2`）。
- 计划 §1（新增 LXJ-759 条目）、§3 M1 当前、§7 第 12 条同步。

## 4. 怎么验证的

```bash
py Tools/replica_map_materials.py --verify-inputs --map 19
# -> INPUT_HASH_MISMATCH: 0 / MATERIALS: 28 / RESOLVED: 28 / MISSING: 0 / INPUTS: PASS
py Tools/replica_map_materials.py --plan --map 19
# -> STM_SLOTS: 28 / UNIQUE_STEMS: 21 / RESOLVED_UNIQUE: 21 / MISSING_UNIQUE: 0 / MASKED: 7
#    HFL_SLOTS: 39 / HFL_USED: 36 / HFL_MISSING: 0 / HFL_MISSING_CELLS: 0 / MIC_COUNT: 21 / PLAN: PASS
py Tools/replica_map_materials.py --bake --map 19
# -> GROUND_INDEX 1167293a… / GROUND_ATLAS 7f53398d… / GROUND_MACRO 23b8ffd0… / GROUND_SHADE 82eac9b6…
#    GROUND_ATLAS_TILES: 36/64 / GROUND_FALLBACK_CELLS: 0 / GROUND_MISSING_SLOTS: 0 / BAKE: PASS
py Tools/replica_map_materials.py --verify --map 19
# -> RERUN_CHANGED: 0 / PLAN_SHA256: 6aea1082… / MATERIAL_PLAN_VERIFY: PASS
py Tools/replica_map_materials.py --verify-inputs   # 17：INPUT_HASH_MISMATCH: 0 / MATERIALS: 105 / RESOLVED: 104 / MISSING: 1 / INPUTS: PASS
py Tools/replica_map_materials.py --plan            # 17：STM_SLOTS: 105 … HFL_USED: 55 / HFL_MISSING: 22 / HFL_MISSING_CELLS: 2069 / MIC_COUNT: 95 / PLAN: PASS
py Tools/replica_map_materials.py --verify          # 17：RERUN_CHANGED: 0 / PLAN_SHA256: 35a57c83…55d9af / MATERIAL_PLAN_VERIFY: PASS
# pilot（command.json {"mode":"pilot"}，运行中编辑器）
bash Tools/uepy.sh Tools/replica_map19_materials.py
# -> PILOT_CREATED: 9 / PILOT_SLOT_CHANGED: 3 / PILOT: 12/12 saved, 0 failed / PILOT: PASS
# 全量（owner 批准关 GUI 编辑器；command.json {"mode":"build"}）
LXJ_REPLICA_MAP=19 UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/replica_map_materials.py -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# -> MATERIALS_CREATED: 21 / MATERIALS_EXPECTED: 30 / MATERIALS_REGISTRY: 30 / MESHES_SLOT_SET: 26 / MESHES_OK: 28/28 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS
# 重跑：MATERIALS_CREATED: 0 / MESHES_SLOT_SET: 0 / MATERIAL_BIND_BUILD: PASS
# 编辑器 verify（command.json {"mode":"verify"}，重启后）
bash Tools/uepy.sh Tools/replica_map19_materials.py
# -> MESHES: 28 / SLOTS_OK: 28/28 / WORLDGRID: 0 / MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0
#    MASTER_PROBLEMS: 0 / GROUND_PROBLEMS: 0 / TERRAIN_MATERIAL: PASS / ASSETS: expected=30 registry=30 missing=0 extra=0
#    RERUN_CHANGED: 0（第 2 次）/ LEDGER_SHA256: 18544b52… / MATERIAL_BIND: PASS
bash Tools/uepy.sh Tools/replica_map19_verify.py
# -> MAP_IMPORT_VERIFY: PASS（MISSING: 0 EXTRA: 0 MATERIAL_ASSETS_CREATED: 0、RERUN_CHANGED: 0）
py Tools/replica_coverage.py --check       # REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0
py Tools/audit_data.py                     # 末行 skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在）
bash Tools/audit_tooling.sh                # RESULT: clean
bash Tools/log_scan.sh                     # RESULT: 0 problem(s) worth reading
py Tools/retro.py check                    # RESULT: OK
py Tools/preflight.py                      # PREFLIGHT: ready
```

## 5. 覆盖范围与盲区

- 覆盖：19 数据侧 4 个输入哈希冻结（materials/hfl/vch/assets.jsonl/census）；28 STM 槽 / 21 唯一 stem 的贴图解析（`.tif` 强制 TIF、`.tga` dds>tga）、masked 判定（7 个 TIF 唯一 stem）；39 HFL 槽 / 36 用到槽全部解析、缺失 0；4 张地面 PNG 的计数与确定性；30 个新 UE 资产的创建/槽位绑定读回（材质 = 计划 MIC、MIC 父材质与 BaseTex 参数、Mesh 槽、无 WorldGrid、terrain 材质引用 4 张贴图、`/Game/Replica/Map/19` 下无材质资产）；重复 build/verify 幂等；19 几何 verify 回归；截图与现场恢复；17 默认行为回归。
- 盲区：不做 19 灯光/雾/后处理/PlayerStart/碰撞/可走性/PIE/玩法；不做 19 `GX_OBJECT` 20 个 `.chr` 与 9 只怪；材质是 base color+roughness 近似（`M_Map19_Base/Masked` 节点图同 17），不声称客户端光照/透明混合/法线/高光/双面语义；`masked` 依据固定客户端 TIF flag（同 17），UE Masked 只匹配 alpha test 阈值（200/255）不复刻额外 blend；地面 UV 由 `WorldPosition` 推出（地形 mesh UV0 为零）、UV 朝向/接缝只由截图证明；截图为 19 验证关卡 3 脚手架光照（Sun/SkyLight/SkyAtmosphere）下的两个机位，未与客户端同机位参考帧对照；`MI_unresolved` 仍建但 19 无缺失槽引用它；17 回归只验证纯 Python 数据侧输出与 17 台账哈希不变（未重跑 17 的 UE build/verify）。
- 过程事件：应 owner 批准关闭 GUI 编辑器一次（`py Tools/editor_restart.py --action close --owner-approved --reason "LXJ-759 map19 materials full build commandlet needs the GUI editor closed (owner approved 2026-12-31)"`），完成后 `EditorGuard.ps1 -Action restart` 重启（pid 6272）+ `SetupLayout.ps1`；截图后已恢复 `L_Character` 默认视角。

## 6. 下一步（候选）

1. **map19_objects**：19 `GX_OBJECT` 20 个 `.chr`（`hwalo01.chr`×4、`19_water.chr`×3、`b_grass_01.chr`×1、`bandi.chr`×12）与「9 只怪」的转换/导入/摆放（参照 LXJ-470/471/472 与 Map 域 MOD/CHR 管线）。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
4. **ui_atlas_2026_reextract_apply**：决定并执行 1.tif / 6.tif / 文本是否按 2026 重取。
5. **c03_tables_2026_downstream**：22 张 2026 表接入下游目录/玩法。
