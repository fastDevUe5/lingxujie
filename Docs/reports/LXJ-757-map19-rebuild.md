# LXJ-757 报告：19 号图（玉门关）数据侧（replica_map_convert --map 19）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-757.md`；原资产修改：`否`（只读研究区 `extracted/Map/19.*` 与 `Reports/*`；写工程 `Tools/` 与 `Saved/ReplicaMap/19/`）。

## 1. 做了什么

- `Tools/replica_map_convert.py` 参数化 `--map <id>`（默认 `17`，对应 LXJ-465 行为与 17 账不变）：
  - `MAP_INPUTS` / `MAP_EXPECTED_COUNTS` 按图分表；`select_map()` 切换 `MAP_ID / OUT_DIR / INPUTS / EXPECTED_COUNTS`；`MAP_RESEARCH_BASELINE`（17=`607c9f4`，19=`17779c2`）；`MAP_NOTES`（仅 19 的两条注记）。
  - 19 配置 = 5 个 payload + 5 个 `Reports/*`（哈希与 17 冻结值相同，实测一致）+ `Docs/replica-manifest.json` 当前哈希 `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`（与 LXJ-465 pin `96bfea43…` 不同 = 研究区 manifest 漂移，既有 BLK-001，非本卡引入）。
  - `parse_map_text`：`METADATA / MAP / OBJECT / LIGHT / TRIGGER` 必需；**`ZONE` 可选**（缺段 = 0 行、`zones=[]`、`declared` 不含 ZONE）；`GX_TRIGGER` 非空仍报错（消息带 map id）；`decode_all` 校验 `GX_MAP` 引用 = `<map>.stm` / `<map>.hfl`。
  - `decode_all` / `compare_research`（按 `<map>.stm` / `<map>.hfl` 取研究行，缺行 `ConvertError`）/ `build_outputs`（`terrain_<map>`、`extras.source=<map>.hfl`、`vcl.bin`/`vch.bin` 读 `<map>.vcl/.vch`）/ `build_ledger`（`research_baseline` 按图、`notes` 追加 `MAP_NOTES`）去 17 硬编码。
- 产出 `Saved/ReplicaMap/19/`：38 个输出 + `ledger.json`，共 39 个文件、18,642,577 B（其中 29 个 glTF：28 个材质桶 `stm/stm_material_000..027.gltf` + `terrain.gltf`；`hfl.json / materials.json / objects.jsonl / map_meta.json / map_objects.jsonl / lights.jsonl / zones.jsonl / vcl.bin / vch.bin`）。

## 2. 结果

### 2.1 输入哈希（`--map 19 --verify-inputs` → `INPUT_HASH_MISMATCH: 0 / INPUTS: PASS`）

| 文件（相对研究区） | SHA-256 |
| --- | --- |
| `extracted/Map/19.stm` | `743b3cb168f53521abbb1f5b682c8bd03b429a46f9080b2c072bcccd051b9334` |
| `extracted/Map/19.hfl` | `ae440a0f22faa63d612e0046b645477e54fa5f78ee5d008c1dd6ef3fe536bf28` |
| `extracted/Map/19.vch` | `5073234ec007fb387cc839505c2f0fb54361df1fa9af60b9173b1ec0c30a7d9d` |
| `extracted/Map/19.vcl` | `3a14a024b644c2062762ed570f2561768462ed38c24934da4ee67c8b3815857a` |
| `extracted/Map/19.map` | `f73ae2ba44f09afc97e646313bbb103cb69f9faf328db3877bcbe641f5bf3163` |
| `Reports/scene-semantics.json` | `df570fa716638c024296bc08268d33407adbbd1edc92523f925ed7eb7e12e3d4`（= 17 冻结值） |
| `Reports/scene-semantics-records.jsonl` | `d4aecf6840beb71d33fae23f997b6a9139e85e4b79f457e2bbd58760c10d980c`（=） |
| `Reports/map-transform.json` | `3adbf962bf29f3a56a656f19880cd28c71e251606b85ddf8b9491fded9f93581`（=） |
| `Reports/map-transform-objects.jsonl` | `3e33f0cb26648291e5dc34fbb37f7328e678bf6dee5a48e3e7a1b1af4ef3097f`（=） |
| `Reports/ghidra-scene-semantics.json` | `dc20bda2082d5fd487fc2250d11e022c6c7bb63e1bbb6db36062c5fbfe7723d8`（=） |
| `Docs/replica-manifest.json` | `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`（当前值；LXJ-465 pin `96bfea43…`/83,294 B → 现 81,603 B；既有 BLK-001） |

### 2.2 计数（`--map 19 --convert` → `CONVERT: PASS`）

| 项 | 值（与 `Reports/scene-semantics-records.jsonl` 19.stm/19.hfl 行一致） |
| --- | --- |
| STM_OBJECTS / STM_VERTICES / STM_FACES | 590 / 60,584 / 58,567 |
| STM_MATERIALS / STM_COLLISION_BYTES | 28（槽 0..27 全部使用）/ 80,380 |
| HFL_SAMPLES / HFL_FACES / HFL_CELLS / HFL_TEXTURES | 513×513 / 512×512 / 65,536 / 39（`tile_9_1.tga` … `tile_19_17.tga`） |
| VCL_COLORS / VCH_COLORS | 60,584 / 278,784（alpha 全 0xFF） |
| GX_OBJECTS / GX_LIGHTS / GX_TRIGGERS / GX_ZONES | 20 / 0 / 0 / **0（`19.map` 无 `GX_ZONE` 段）** |
| TERRAIN_TRIANGLES | 524,288 |

- `19.map`：`GX_METADATA` BOX_MAX `51200, 8793.376953, 51334.535156` / BOX_MIN `-31.924927, -137.347168, 0`；`GX_MAP` `STATIC_MODEL 19.stm` / `HEIGHT_FIELD 19.hfl`；`GX_OBJECT` 20 行 = `hwalo01.chr`×4、`19_water.chr`×3、`b_grass_01.chr`×1、`bandi.chr`×12（id 全 `4294967280`，flags 0/1000002/1000006），与 `map-transform-objects.jsonl` 的 `…:19.map` 20 行逐字段（line/source_name/id/scale/translation/rotation）一致；`GX_LIGHT 0`、`GX_TRIGGER 0`。
- STM：590 对象全部 `vertex_normals`、无零顶点对象；28 个材质桶，其中 11 个材质名以 `.tif/.TIF` 结尾（槽 0/3/5/12/13/14/15/16/18/20/25 → 按 LXJ-482/483 规则 V=1−v），最大桶 `n_tree_004.tga`（slot 1：21,341 顶点 / 15,607 三角 / 107 对象）。
- HFL 高度范围 −137.347 … 7,185.760；cell 方向 `0:50448 / 1:5023 / 2:5065 / 3:5000`（与研究对象账一致）；`hfl.json` `tail_bytes 0`。
- 材质/贴图只记录字符串（不解析身份、不绑定同 stem DDS）。

### 2.3 读回与确定性（`--map 19 --verify` → `MAP_CONVERT_VERIFY: PASS`）

```
STM_FACES_INDEX_OOB: 0 / VCL_ALPHA_NOT_FF: 0 / STM_VERTEX_COLOR_MISMATCH: 0
STM_WINDING_NORMAL_AGREE: 172173/175701 (97.99%)
OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 3b7e04d49d756866f3afb2f5cc4b947bd499398b478b39c3a41121e1f2ba8ce3
MAP_CONVERT_VERIFY: PASS
```

- `RERUN_CHANGED: 0` = 同命令再生成 `Saved/ReplicaMap/19/**` 逐文件 SHA-256 不变。
- 绕向-法线一致 97.99%（与 17 同一翻转规则：源三角顺时针 → glTF 逆时针，全部 `c,b,a` 发射；阈值 ≥95%）。

## 3. 17 回归（默认 `--map 17` 未退化）

- `py Tools/replica_map_convert.py --verify-inputs`（默认 17）输出与改动前一致：`HASH MISMATCH: Docs/replica-manifest.json expected 96bfea43… got 883c4cfb…` / `INPUT_HASH_MISMATCH: 1 / INPUTS: FAIL`（既有 BLK-001）。
- 只读内存对照（`Saved/scratch/lxj757_diff17.py`，不写 17 目录）：`select_map("17")` 后 `decode_all` + `compare_research` → problems 0；`build_outputs` 115 输出 / 105 桶；`build_ledger` 与 `Saved/ReplicaMap/17/ledger.json` 仅 `inputs.Docs/replica-manifest.json` 一项不同（内存按当前文件算得 `883c4cfb…/81603 B`，磁盘是 LXJ-465 冻结的 `96bfea43…/83294 B`），其余 keys（counts/outputs/stm_buckets/notes/research_baseline/coordinate_contract）全部逐字节相同。**17 产物未重写。**
- 未运行 17 的 `--convert` / `--verify`（不改 `Saved/ReplicaMap/17/`）。

## 4. 覆盖矩阵更新

- `M1.MAP19.SCENE`：`not_started → extracted`，`evidence_level: none → static_extract`，`baseline_2026: identical` 不变；verify `py Tools/replica_map_convert.py --map 19 --verify` → expect `MAP_CONVERT_VERIFY: PASS`；notes 记数据侧完成、未 UE 导入/关卡重建、`GX_OBJECT` 组成、无 `GX_ZONE` 段、manifest 冻结说明。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0` / `STATUS: not_started=4 extracted=4 implemented=8 readback_verified=20 original_verified=0 blocked=2`。
- 计划 §1（新增 LXJ-757 条目）、§3 M1 当前、§7 第 10 条、§9 期望行（`units=33 … x=6` → 当前 `units=38 … x=11`，旧值自 LXJ-748..756 起未同步）同步。

## 5. 怎么验证的

```bash
py Tools/replica_map_convert.py --map 19 --verify-inputs
# -> INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
py Tools/replica_map_convert.py --map 19 --convert
# -> STM_OBJECTS: 590 / STM_VERTICES: 60584 / STM_FACES: 58567 / STM_MATERIALS: 28 / STM_COLLISION_BYTES: 80380
#    HFL_SAMPLES: 513x513 / HFL_FACES: 512x512 / HFL_CELLS: 65536 / HFL_TEXTURES: 39
#    VCL_COLORS: 60584 / VCH_COLORS: 278784
#    GX_OBJECTS: 20 / GX_LIGHTS: 0 / GX_TRIGGERS: 0 / GX_ZONES: 0
#    TERRAIN_TRIANGLES: 524288
#    CONVERT: PASS
py Tools/replica_map_convert.py --map 19 --verify
# -> STM_FACES_INDEX_OOB: 0 / VCL_ALPHA_NOT_FF: 0 / STM_VERTEX_COLOR_MISMATCH: 0
#    STM_WINDING_NORMAL_AGREE: 172173/175701 (97.99%)
#    OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 3b7e04d49d756866f3afb2f5cc4b947bd499398b478b39c3a41121e1f2ba8ce3
#    MAP_CONVERT_VERIFY: PASS
py Tools/replica_map_convert.py --verify-inputs
# -> INPUT_HASH_MISMATCH: 1 / INPUTS: FAIL（默认 17 回归；仅 Docs/replica-manifest.json 既有漂移，与改动前相同）
py Tools/replica_map_convert.py --map 99 --verify-inputs
# -> PROBLEM: unsupported map id '99' (supported: 17, 19)
py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0
#    STATUS: not_started=4 extracted=4 implemented=8 readback_verified=20 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py     # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                      # PREFLIGHT: ready
bash Tools/audit_tooling.sh                # RESULT: clean
bash Tools/log_scan.sh                     # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                     # 末行 skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，17 账未动）
py Tools/retro.py check                    # RESULT: OK
py Tools/harvest_skill.py --check          # class register is up to date
```

## 6. 覆盖范围与盲区

- 覆盖：19 号图 11 个输入哈希；STM/HFL/VCH/VCL/MAP 解码计数与研究对象账一致（含 map-transform 20 行逐字段）；`Saved/ReplicaMap/19/` 38 输出读回（索引范围 / 顶点色 alpha / 包围盒 / 三角数 / 绕向-法线一致 / 两次运行字节相同）；`--map 19` 与默认 17 配置互不影响（17 账未重写，内存账逐项对照仅 manifest 哈希一项差异）。
- 盲区：
  - 不覆盖 UE 导入结果、关卡搭建、画面/运行时/碰撞（下一卡）；
  - 不覆盖材质/贴图身份绑定（材质名、HFL 纹理槽只记录）；
  - `GX_OBJECT` 20 个 `.chr` 摆放模型（`hwalo01.chr` / `19_water.chr` / `b_grass_01.chr` / `bandi.chr`）与「9 只怪」未转换/未导入（`.chr`/mon 模型不在本卡）；
  - `19.lm` 为 0 B、`19.am2` 未在 `extracted/Map/` 出现；aux（LM/AM2/TTB/BMHM/LFG/OFG/PAL/TST）不消费；
  - `GX_ZONE` 缺失只记录「文件无该段 → 0 行」，不推断是否有等价数据；
  - 研究区 `Docs/replica-manifest.json` 漂移（BLK-001）未修，19 台账按当前哈希冻结。

## 7. 下一步（候选）

1. **map19_ue_import**（新）：把 `Saved/ReplicaMap/19/` 的 29 个 glTF 经官方 Interchange 导入并搭建 `L_ReplicaMap19`（参照 LXJ-466..486 的 17 图导入/材质/灯光/物件/散布/碰撞链路；19 无灯、无区、材质 28 槽、GX_OBJECT 20 个 .chr）。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
4. **ui_atlas_2026_reextract_apply**：决定并执行 1.tif / 6.tif / 文本是否按 2026 重取。
5. **c03_tables_2026_downstream**：22 张 2026 表接入下游目录/玩法。
