# 17 号图 Map 域 MOD 摆件（LXJ-470）

> 工具：`Tools/replica_map_objects.py`；卡：`Docs/tasks/LXJ-470-map-objects-17.md`。
> 研究区基线：`607c9f4`；工程基线：`9176e75`（LXJ-469 交接）；UE 5.8.4；日期：2026-12-16。
> 本文是 Map 摆件的**资料表 + 复现命令 + 覆盖/盲区**。前置卡见 `MAP-IMPORT-17.md`（几何）、`MAP-MATERIALS-17.md`（材质）、`MAP-LIGHTING-17.md`（灯光）。

## 1. 结论

- 137 条 `GX_OBJECT` 分成三类：**121 条有摆放的 MOD 摆件**（10 个唯一模型，本卡）+
  **4 条 `Map_17_*`**（`translation_3` 全为 0，运行时散布，不放置）+ **12 条 CHR 特效**（10 `fire.chr` + 2 `titan_smoke.chr`，另卡 LXJ-471）。
- 10 个 MOD → 10 个 glTF（`Saved/ReplicaMapObjects/17/gltf/<stem>.gltf`，纯数据层转换沿用已验证 MOD 布局）；
  10 个 `StaticMesh` 在 `/Game/Replica/Map/17_Objects/Meshes/<stem>`，**12 个 MIC** 在
  `/Game/Replica/Map/17_Objects/Materials/MI_<texture-stem>`（贴图来自 `/Game/Replica/Textures/Map/*`，母材质复用
  `M_Map17_Base`/`M_Map17_Masked`，参数 `BaseTex`）；**121 个 `MX_OBJ_<stem>_<row>` StaticMeshActor** 在 `L_ReplicaMap17`。
- 关卡 `L_ReplicaMap17` 现为 **250 actor** = 106 地图网格 + 23 灯光/氛围（LXJ-469）+ 121 摆件；默认机位截图
  `Saved/Screenshots/ReplicaMap17_objects_plaza.png`，街道/道路机位 `…_street.png` / `…_road.png`（竹、树、灌木、草丛可见，绿色竹叶与橙红草叶/灌木均来自固定载荷贴图）。
- 数据侧：`--verify-inputs` → `OBJECT_ROWS: 137 / PLACED: 121 / SKIPPED_MAP17_SCATTER: 4 / SKIPPED_CHR_FX: 12 / MODELS: 10 / MATERIALS: 12 /
  TEXTURES_MISSING: 0 / INPUTS: PASS`；`--convert` → `GLTF_WRITTEN: 10 / GLTF_VERTICES: 48594 / GLTF_TRIANGLES: 7475 / CONVERT: PASS`；
  `--verify` → `RERUN_CHANGED: 0 / PLAN_SHA256: e2f1a7cc21002e85bef3e8a65a165a403afa98f82d405155195ae9ba77534afa / OBJECTS_PLAN_VERIFY: PASS`。
- UE 侧：GUI pilot（`basic_grass_01/02`）`PILOT_ASSETS: 5 (MESH=2 MIC=3) / PILOT: PASS`；owner 2026-12-16 批准后关闭 GUI 编辑器，
  commandlet `{"mode":"build-assets"}` 两次：`MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 /
  MIC_ASSETS: 12/12 / ASSETS_BUILD: PASS`（第二次 `0/0/0 / ASSETS_RERUN_CHANGED: 0`，`ASSETS_LEDGER_SHA256: 6a8ae906…`）；
  重开编辑器后 `{"mode":"build"}` 两次：`OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 /
  OBJECTS_BUILD: PASS`（第二次 `OBJECTS_REMOVED: 121 / OBJECTS_RERUN_CHANGED: 0`，`OBJECTS_LEDGER_SHA256: e05e0e3c…`）；
  `{"mode":"verify"}` 两次：`MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 /
  LEVEL_TOTAL_ACTORS: 250 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS`（`OBJECTS_LEDGER_SHA256: 98ecf97b…`）。
- 关卡读回：`replica_map_verify.py --level` → `LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_SCAFFOLD_ACTORS: 23 /
  LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_MANIFEST_SHA256: 0a6d37c5e4335bca598a080200be75e7bb3c4931f9c7c542faba952879cbfa13 /
  LEVEL_REOPEN: PASS`。灯光/几何/材质 verify 仍 PASS（灯光第一次因 class 总数变化 `RERUN_CHANGED: 1`，第二次 0；几何/材质 0）。
- 门禁：`audit_data.py` → `skill doc : matches FIXED_PAYLOAD_17`；`preflight.py` → `PREFLIGHT: ready`；`log_scan.sh` → `RESULT: 0`；
  `audit_tooling.sh` → `RESULT: clean`；`harvest_skill.py --check` → up to date；retro L040（UE 按 primitive 重复计共享 accessor 顶点）。
- 编辑器停在 `L_ReplicaMap17`、真实视口相机 = 默认位 (8950,-6200,3900) yaw 0 pitch -2（`reset_view.py`）；`Status.ps1`：`actors 250`、
  `default view: yes`、`windows: none`。

## 2. 固定输入（只读；逐项 SHA-256 冻结在工具里）

| 输入 | SHA-256 |
| --- | --- |
| `extracted/Map/baboo_01..04.mod` | `4dd2d727…` / `14a4cb33…` / `eb2032fb…` / `6cc18815…` |
| `extracted/Map/basic_bush_01/02.mod` | `49847bfe…` / `9b8bf126…` |
| `extracted/Map/basic_grass_01/02.mod` | `6e5ea0d7…` / `cd00fcad…` |
| `extracted/Map/basic_tree_01/04.mod` | `0757299d…` / `949196ad…` |
| `extracted/Map/17.map` | `2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe` |
| `Saved/ReplicaMap/17/map_objects.jsonl` | `ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9` |
| `Saved/ReplicaTexture/assets.jsonl` | `d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd` |

（完整 64 位哈希在 `replica_map_objects.py` 的 `INPUTS`；`--verify-inputs` 逐项复核。）

## 3. 137 条 `GX_OBJECT` 与 121 条摆放

- 分类：121 MOD 摆件 / 4 `Map_17_*`（translation 全 0，行 20、21、22、56） / 12 CHR（10 `fire.chr` 行 131–140、2 `titan_smoke.chr` 行 130、
  141）。所有 137 行的 `rotation_4` 轴都是 `(0,1,0)`；只有 2 行角非零（`Basic_Grass_02` 行 30/31，角 0.91 / 0.99 rad）。
- 变换约定（数据侧）：`UE location = (client x, -client z, client y)`（`GX_OBJECT` 的 y 为世界高度，与 `map_objects.jsonl` 一致）；
  `scale = scale_3`；`rotation_4 = axis (0,1,0) + 弧度` → `UE yaw = degrees(angle)`（研究区 `map-transform.json` 未证明手性，见盲区）。
- 标签：`MX_OBJ_<stem>_<row_index>`（row_index 为 `map_objects.jsonl` 的 0 基行号）；摆件共 121 个，按模型分布：

| 模型 | 摆件数 | 网格顶点（UE 读回）/ 三角 | 源 material 数 |
| --- | ---: | --- | ---: |
| `baboo_01` | 5 | 1,305 / 369 | 6 |
| `baboo_02` | 26 | 2,616 / 759 | 6 |
| `baboo_03` | 27 | 865 / 267 | 4 |
| `baboo_04` | 10 | 1,044 / 318 | 6 |
| `basic_bush_01` | 11 | 7,664 / 958 | 4 |
| `basic_bush_02` | 10 | 7,664 / 958 | 4 |
| `basic_grass_01` | 5 | 576 / 96 | 3 |
| `basic_grass_02` | 22 | 576 / 96 | 3 |
| `basic_tree_01` | 3 | 12,606 / 1,760 | 5 |
| `basic_tree_04` | 2 | 13,678 / 1,894 | 5 |
| **合计** | **121** | **48,594 / 7,475** | 10 网格 |

顶点数是 UE 读回口径（`StaticMeshDescription.get_vertex_count`；glTF 里多个 primitive 共享 POSITION accessor 时，UE 每个 primitive
各复制一份，故为 per-primitive 求和；pilot 实测 576 而非唯一 accessor 的 192，见 L040）。

## 4. 材质：19 个 MIC（LXJ-473 起 Pfefab 叶/草用 diffuse 着色；`opacity` 只取 alpha）

| 贴图 stem | mask | 贴图资产 |
| --- | --- | --- |
| `bamboo_bark_01` / `_02` / `_03` | opaque | `/Game/Replica/Textures/Map/bamboo_bark_0{1,2,3}__dds` |
| `bamboo_branch` | masked | `…/bamboo_branch__tif` |
| `basic_tree_bark_01` | masked | `…/basic_tree_bark_01__tif` |
| `pfefab_grass_01` / `_02` / `_03` | masked | `…/pfefab_grass_0{1,2,3}__tif` |
| `pfefab_grass_04` / `_05` / `_06` | masked | `…/pfefab_grass_0{4,5,6}__tif`（LXJ-473 新增，basic_grass_02 绿色草） |
| `pfefab_tree_leaves_1` / `_2` / `_3` / `_4` | masked | `…/pfefab_tree_leaves_{1,2,3,4}__tif` |
| `pfefab_tree_leaves_6` / `_7` / `_8` / `_9` | masked | `…/pfefab_tree_leaves_{6,7,8,9}__tif`（LXJ-473 新增，绿色树/灌木） |

- 每个 material 的规则（LXJ-473 修正）：`opacity` 字段非空 → masked，否则 opaque；masked 时 **BaseTex 的颜色来源**：
  - `pfefab_tree_leaves_*` / `pfefab_grass_*` 且 diffuse 与 opacity 不同：**diffuse**（画面颜色在 diffuse；opacity 只有
    alpha/镂空有效，二者 alpha 逐像素相同：leaves/grass/bamboo 对 0/16384 像素差>8）；
  - `bamboo_branch_*`：opacity `bamboo_branch`（owner 2026-11-29 已确认统一绿色，`Branch_*` diffuse 是蓝/青色变体，不改）；
  - 其余（diffuse==opacity 或没有 opacity，如红树 leaves_1–4、草 01、树皮）：用 diffuse（或唯一存在的那张）。
  LXJ-470 初版一律“opacity 作 BaseTex”，把 `basic_tree_04`/`basic_bush_01`（绿树/绿灌木，diffuse leaves_6–9、opacity leaves_1–4）
  和 `basic_grass_02`（绿草，diffuse grass_4–6、opacity grass_1–3）染成红/橙色；LXJ-473 新建 7 个 MIC 并重绑这 3 个 mesh 的
  11 个槽（plan SHA `dbeb9378083869e21ba34d27c818f4991eea19705aa6fa70224489407f04ff07`，`MIC_ASSETS: 19/19`）。
  `M_Map17_Masked` 的 clip=200/255 来自 LXJ-467。贴图解析同 stem 候选 `dds>tif>tga`，全部在 `Saved/ReplicaTexture/assets.jsonl`
  已验证存在（`TEXTURES_MISSING: 0`）。
- MIC 资产 `/Game/Replica/Map/17_Objects/Materials/MI_<stem>`，父材质为 `M_Map17_Base` / `M_Map17_Masked`（`BaseTex` 参数）。
- 槽名 = Interchange `SanitizeName(glTF material name)`（glTF material name = 源 material 的 diffuse 名）；按槽名绑定到计划 MIC。
- `19` 个 MIC 与 10 个 mesh 资产合计 29 个新资产（LXJ-470 建 22 个，LXJ-473 新增 7 个 MIC）；pilot 只建 2 mesh + 3 MIC = 5（≤12），
  全量走官方 commandlet（owner 批准后关闭 GUI 编辑器）；LXJ-473 的 7 个 MIC 是补充资产，在运行中 GUI 编辑器内官方 API 创建（≤12）。

## 5. 官方 UE 机制三问

1. **官方机制**：glTF 用 `UAssetImportTask` + Interchange（`IAssetTools::ImportAssetTasks`）导入为 `StaticMesh`；材质实例用
   `UMaterialInstanceConstant` + `UMaterialEditingLibrary`（`SetMaterialInstanceParent`/`SetMaterialInstanceTextureParameterValue`）；
   槽位 `UStaticMesh::SetMaterial`；关卡 actor `EditorActorSubsystem.spawn_actor_from_class` + `LevelEditorSubsystem.save_current_level`；
   读回 `StaticMeshDescription`、`static_materials`。
2. **官方叫什么 / 源码位置**：`UAssetImportTask`（`Editor/UnrealEd/Public/AssetImportTask.h:25`）、`IAssetTools::ImportAssetTasks`
   （`Developer/AssetTools/Public/IAssetTools.h:542`）、`UStaticMesh::SetMaterial`（`Engine/Classes/Engine/StaticMesh.h:2367`）、
   `UMaterialEditingLibrary`（`MaterialEditingLibrary.h:408/430`）、`StaticMeshDescription`（`StaticMesh.h:1627`）。
3. **与现在差在哪**：关卡只有 106 地图网格 + 23 灯光/氛围，无任何 `GX_OBJECT`；UE 没有官方 MOD 导入器，数据转换沿用已验证 MOD 布局
   （`Tools/export_mod_gltf.py` 的 `parse`/`build_gltf`）；新工具把 10 模型 → 10 glTF → 10 网格 + 12 MIC + 121 actor 写进
   `Tools/replica_map_objects.py`，关卡 verify 契约扩到 250 actor。

## 6. 执行记录

1. 资料/数据侧：10 MOD 用 `replica_model_gltf`/`export_mod_gltf` 探针可解析（顶点/三角/材质名/包围盒），
   `replica_map_objects.py --verify-inputs/--convert/--verify` 全 PASS；`GLTF_VERTICES` 初次按唯一 POSITION accessor 记为 13,172，
   pilot 读回 UE 顶点 576 vs 预期 192 → 改为 per-primitive 求和（48,594），`--convert/--verify` 重跑 `RERUN_CHANGED: 0`。
2. GUI pilot：`Saved/ReplicaMapObjects/17/command.json` `{"mode":"pilot"}`，`basic_grass_01/02` → 3 MIC + 2 mesh + 槽绑定 + 几何读回
   `PILOT_ASSETS: 5 (MESH=2 MIC=3) / PILOT: PASS`；第二次 `PILOT_CREATED: 0 / PILOT_IMPORTED: 0 / PILOT_SLOTS_CHANGED: 0 / PASS`。
3. owner 2026-12-16 在会话中批准关闭 GUI 编辑器（`py Tools/editor_restart.py --action close --owner-approved --reason
   "LXJ-470 owner approved in chat 2026-12-16: close GUI editor to run official commandlet for 10 prop meshes + 12 MICs"`）。
4. commandlet `{"mode":"build-assets"}` 两次（日志 `Saved/ReplicaMapObjects/17/commandlet_assets_{1,2}.log`）：
   第 1 次 `MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 /
   ASSETS_RERUN_CHANGED: N/A (first build) / ASSETS_BUILD: PASS`；第 2 次 `MESHES_IMPORTED: 0 / MICS_CREATED: 0 / SLOTS_CHANGED: 0 /
   ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS`（`ASSETS_LEDGER_SHA256: 6a8ae906ca91358abba6ad08c2d336000aa71c05a308e4ff2571bfd0e6ae4440`）。
5. 重开编辑器（`EditorGuard -Action restart -ApplyLayout` + `SetupLayout`），GUI `{"mode":"build"}`（日志见
   `Saved/ReplicaMapObjects/17/commandlet_assets_*.log` 与编辑器日志）：第 1 次 `OBJECTS_REMOVED: 0 / OBJECTS_SPAWNED: 121 /
   PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 / OBJECTS_RERUN_CHANGED: N/A (first build) / OBJECTS_BUILD: PASS`，
   `OBJECTS_LEDGER_SHA256: e05e0e3c86dd326f387789da7fad632feecbf01ba36513b8f4f0f00d09fcc949`；第 2 次 `OBJECTS_REMOVED: 121 /
   OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS`。
6. `{"mode":"verify"}` 两次：`MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 /
   LEVEL_TOTAL_ACTORS: 250 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS`（`OBJECTS_LEDGER_SHA256: 98ecf97b…`）。
7. 关卡契约：`replica_map_verify.py` 改为 106 map mesh + 23 lighting + 121 props = 250（`LEVEL_PROPS` 新增日志）；`replica_map_lighting.py`
   的 verify 允许 `MX_OBJ_*` 摆件（按摆件计划动态加 121 个 StaticMeshActor 期望）；几何/材质/灯光 verify 复跑 PASS
   （灯光第一次 `RERUN_CHANGED: 1` 因 class 总数变为 227，第二次 0）。
8. 截图：`Saved/Screenshots/ReplicaMap17_objects_plaza.png`（默认机位）、`…_street.png`（10500,-6200,3950 yaw 0 pitch -2）、
   `…_road.png`（9100,-6900,3950 yaw 45 pitch -6）；`annotations` 六字段全填、`maxLabelDistance: 0`；结束停在 `L_ReplicaMap17` 默认机位。
9. 门禁与文档：`audit_data.py`、`preflight.py`、`log_scan.sh`、`audit_tooling.sh`、`harvest_skill.py --check`；retro L040。

## 7. 复现命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / OBJECT_ROWS: 137 / PLACED: 121 / SKIPPED_MAP17_SCATTER: 4 / SKIPPED_CHR_FX: 12
# MODELS: 10 / MATERIALS: 12 / TEXTURES_MISSING: 0 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# MODELS: 10 / GLTF_WRITTEN: 10 / GLTF_VERTICES: 48594 / GLTF_TRIANGLES: 7475 / CONVERT: PASS
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / PLAN_SHA256: e2f1a7cc21002e85bef3e8a65a165a403afa98f82d405155195ae9ba77534afa / OBJECTS_PLAN_VERIFY: PASS

'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# PILOT_ASSETS: 5 (MESH=2 MIC=3) / PILOT: PASS

# 全量（owner 批准关闭 GUI 编辑器后；commandlet）：
'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_objects.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / ASSETS_BUILD: PASS
# 再跑：MESHES_IMPORTED: 0 / MICS_CREATED: 0 / SLOTS_CHANGED: 0 / ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS

# 重开编辑器后（uepy）：
'{"mode":"build"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 / OBJECTS_BUILD: PASS
# 再跑：OBJECTS_REMOVED: 121 / OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 250
# CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 8. 覆盖范围与盲区

- **覆盖**：13 个输入哈希；137 行对象分类（121/4/12）与 121 行逐字段计划（位置/旋转/缩放/标签/模型）；10 个 MOD→glTF 的计数/哈希/重跑确定性；
  10 网格（顶点/三角/槽名/材质绑定）、19 MIC（父材质/BaseTex）、121 actor（标签/位置/旋转/缩放/网格）；关卡 106+23+121=250；
  重复 build/verify 与 commandlet 资产构建幂等；几何/材质/灯光 verify 回归；截图与现场恢复。
- **盲区**：
  - `rotation_4` 手性未证明（研究只证明 axis+弧度；按 UE yaw=+angle 写，只有 2 行非零角的草无法用截图判定符号）；
  - 数据转换沿用旧已验证 MOD 导出器（`parse`/`build_gltf`）的 chunk transform/镜像 X/反绕序/UV `1-v`/pivot 基数规则；未对新卡做逐顶点独立对照；
    旧管线已验收但这是**数据层**规则，不是 UE 官方 MOD 导入（引擎没有）；
  - 贴图颜色来源按“diffuse 携色、opacity 取 alpha”的旧结论 + alpha 逐像素统计（0/16384，差>8）+ 截图判断，未与原客户端逐像素比对；
    bamboo 统一绿色是 owner 2026-11-29 已确认的工程选择，不是逐材质原色；`pfefab_tree_leaves_5` 固定载荷缺（未使用）；
  - 模型只有静态网格；不验证 `k` 动画/骨骼（这些 MAP MOD 带 Bone 对象但按静态导出，绑定姿势/顶点已用 UE 读回计数核对）；
  - `Map_17_*` 4 条（坐标 0）与 12 个 CHR 特效不在本卡；不做 collision/PlayerStart/可走性/PIE/玩法；其余 71 图/19 号图不在本卡；
  - `Content`（10 mesh + 19 MIC）与截图不入 git，可按本卡命令重建；重跑 `replica_map_import.py mode_level` 会清空 lighting 与摆件，
    之后需重跑 `replica_map_lighting.py {"mode":"build"}` + `replica_map_objects.py {"mode":"build"}`。

## 9. 改动文件

- 新增：`Tools/replica_map_objects.py`、`Docs/MAP-OBJECTS-17.md`、`Docs/tasks/LXJ-470-map-objects-17.md`。
- 修改：`Tools/replica_map_verify.py`（关卡 106+23+121=250，`LEVEL_PROPS`）、`Tools/replica_map_lighting.py`（verify 允许 `MX_OBJ_*`）、
  `Tools/replica_map_import.py`（`mode_level` scaffold 判定按三基础类，兼容 6 类 scaffold dict）、`Tools/audit_data.py`（SKILL token）、
  `Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/MAP-LIGHTING-17.md`、`Docs/MAP-REBUILD-17.md`、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`。
- 本地（不入 git）：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/ReplicaMap17_objects_{plaza,street,road}.png`、
  `/Game/Replica/Map/17_Objects/**`（22 个资产）、`/Game/Maps/L_ReplicaMap17.umap`（250 actor）。
- **LXJ-473 修补（2026-12-16）**：`model_materials` 颜色来源规则改为 Pfefab leaves/grass 用 diffuse（见 §4）；
  新增 `MI_pfefab_tree_leaves_{6,7,8,9}` + `MI_pfefab_grass_{4,5,6}`（7 个 MIC），重绑 `basic_tree_04`/`basic_bush_01`/
  `basic_grass_02` 的 11 个槽；验证 `MESH_ASSETS: 10/10 / MIC_ASSETS: 19/19 / OBJECTS_VERIFY: PASS`。

## 10. 下一步

- `LXJ-471` 已完成 CHR 特效（10 火 + 2 烟，32 actor，见 `MAP-FX-17.md`）；`LXJ-472` 已完成 4 个 `Map_17_*` 世界烘焙植被
  （4 mesh + 4 actor，关卡 286，见 `MAP-SCATTER-17.md`）；`LXJ-473` 已修正叶卡颜色来源（绿树/绿草恢复绿色，19 MIC）；
- 或 STM collision blob / PlayerStart / 可走性 / PIE；其余 71 张图 / 19 号图按固定载荷管线铺开。
