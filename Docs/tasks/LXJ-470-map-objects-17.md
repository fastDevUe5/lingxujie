# 任务卡：LXJ-470（map_rebuild · 17 号图 Map 域 MOD 摆件）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（固定载荷 MOD→glTF + 官方 Interchange commandlet 10 网格 + 12 MIC + 官方关卡 actor/材质 API 摆 121 个 actor）。
> 状态：`done`（2026-12-16 完成：数据计划/转换、pilot 5 资产、owner 批准后的 commandlet 全量资产、121 摆位/读回/截图 PASS；偏差见「结果」）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`9176e75`（LXJ-469 交接）。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-469；做 17 号图 **Map 域 MOD 摆件**。owner 2026-12-16 说“按建议继续”，并在会话中批准为本次 commandlet 关闭 GUI 编辑器（记录见 `Saved/editor_restarts.json`）。
> **范围拆分（写卡时实测）**：137 条 `GX_OBJECT` = 121 条有摆放的 MOD 摆件（10 个唯一模型）+ 4 条 `Map_17_*`（translation 0,0,0 的运行时散布，不放置）+ 12 条 CHR 特效（10 `fire.chr` + 2 `titan_smoke.chr`）。
> 本卡只做 **121 摆件**；4 个 `Map_17_*` 与 12 特效留给下一卡 LXJ-471。结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-OBJECTS-17.md` / NEXT-SESSION。

## 唯一目标

把 17 号图 10 个有摆放的 MOD 模型按固定载荷转成 glTF 并用官方路径导入/摆好，使 `L_ReplicaMap17` 可重复重建：

- 数据侧：冻结 10 个 MOD + `17.map` + `Saved/ReplicaMap/17/map_objects.jsonl` + `Saved/ReplicaTexture/assets.jsonl`（13 个输入哈希）；
  121 条摆放的模型/位置/旋转/缩放从 `map_objects.jsonl` 逐行读到计划；转换用已验证的 MOD 布局（`Tools/export_mod_gltf.py` 的
  `parse`/`build_gltf`，纯 Python 数据转换；UE 没有官方 MOD 导入器）输出 `Saved/ReplicaMapObjects/17/gltf/<stem>.gltf`（10 个）。
- 材质：每个模型 material 的贴图按「opacity 非空用 opacity 作 BaseTex 且 masked，否则用 diffuse 且 opaque」解析到
  `/Game/Replica/Textures/Map/*`（dds>tif>tga 同 stem 候选）；建 12 个 `MaterialInstanceConstant` 到
  `/Game/Replica/Map/17_Objects/Materials/MI_<stem>`（母材质复用 `M_Map17_Base`/`M_Map17_Masked`，参数 `BaseTex`）。
- 资产：10 个 `StaticMesh` 到 `/Game/Replica/Map/17_Objects/Meshes/<stem>`（官方 `UAssetImportTask`+Interchange，
  `import_materials=False`、`recompute_normals=False`、Nanite/自动碰撞关）；每个网格槽按槽名绑到计划 MIC（`UStaticMesh::SetMaterial`）。
- 摆放：在 `/Game/Maps/L_ReplicaMap17` 生成 121 个 `StaticMeshActor`，标签 `MX_OBJ_<stem>_<row>`；位置 = `(client x, -client z, client y)`、
  缩放 = `scale_3`、旋转 = `rotation_4` 轴 `(0,1,0)` + 弧度 → UE yaw = `degrees(angle)`（17 号图 137 行轴全是 (0,1,0)）。
  4 个 `Map_17_*` 与 12 个 CHR 特效不生成 actor。
- 读回：10 网格（顶点/三角/槽名/材质绑定）+ 12 MIC（父材质/BaseTex）+ 121 actor（标签/位置/旋转/缩放/网格）+ 关卡总账
  （106 mesh + 23 lighting + 121 props = 250）；重复 build/verify 幂等；默认机位 + 摆件机位截图；更新关卡 verify 契约。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 511 节。
- `Docs/MAP-IMPORT-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/MAP-LIGHTING-17.md`、`Docs/SKILL-MAP-RECON.md` §1b/§6、`Docs/DATA-MAP.md`。
- 固定载荷：研究区 `extracted/Map/{baboo_01..04, basic_bush_01/02, basic_grass_01/02, basic_tree_01/04}.mod`、`17.map`；
  工程 `Saved/ReplicaMap/17/{map_objects.jsonl,ledger.json}`、`Saved/ReplicaTexture/assets.jsonl`。
- 旧已验收参照（只改数据，不改文件）：`Tools/export_mod_gltf.py`（MOD 布局、chunk transform、镜像/绕序/UV、材质名=diffuse）、
  `Tools/place_objects.py`（位置约定 `(x,-z,y)`、标签 `MX_OBJ_*`、`Map_17_*` 不摆）；研究区 `Reports/map-transform.json`
  （`rotation_4` = axis+弧度；手性未证明，本卡按 UE yaw = +angle 写，记入盲区）。
- 引擎官方：`UAssetImportTask`（`AssetImportTask.h`）、`IAssetTools::ImportAssetTasks`、`UStaticMesh::SetMaterial`、
  `UMaterialEditingLibrary::SetMaterialInstanceParent/SetMaterialInstanceTextureParameterValue`、
  `UEditorActorSubsystem.spawn_actor_from_class`、`ULevelEditorSubsystem.load_level/save_current_level`、
  `StaticMeshDescription` 读回（`get_vertex_count/get_triangle_count`）。

## 官方 UE 机制三问

1. **官方机制**：glTF 用 `UAssetImportTask` + Interchange 导入成 `StaticMesh`；材质实例用 `UMaterialInstanceConstant` +
   `UMaterialEditingLibrary`；槽位用 `UStaticMesh::SetMaterial`；关卡 actor 用 `EditorActorSubsystem` spawn、`LevelEditorSubsystem` 保存；
   读回用 `StaticMeshDescription` 与 `static_materials`。MOD 没有官方 UE 导入器，数据转换沿用已验证的 MOD 解码器（纯数据层）。
2. **官方叫什么 / 源码位置**：`UAssetImportTask`（`Editor/UnrealEd/Public/AssetImportTask.h:25`）、`IAssetTools::ImportAssetTasks`
   （`Developer/AssetTools/Public/IAssetTools.h:542`）、`UStaticMesh::SetMaterial`（`Engine/Classes/Engine/StaticMesh.h:2367`）、
   `UMaterialEditingLibrary`（`MaterialEditingLibrary.h:408/430`）、`StaticMeshDescription`（`StaticMesh.h:1627`）。
3. **与现在差在哪**：`L_ReplicaMap17` 只有 106 地图网格 + 23 灯光/氛围，没有任何 `GX_OBJECT` 摆件；本卡把 10 个模型 → 10 网格 +
   12 MIC + 121 actor 写进新工具 `Tools/replica_map_objects.py`，并把关卡 verify 契约扩到 250 actor。

## 允许修改

- 新增 `Tools/replica_map_objects.py`、`Docs/MAP-OBJECTS-17.md`、`Docs/tasks/LXJ-470-map-objects-17.md`。
- `Tools/replica_map_verify.py`（关卡契约：106 map mesh + 23 lighting + 121 `MX_OBJ_*` props = 250；map mesh 的 identity/expected 判定不变）。
- `Tools/replica_map_lighting.py`（校验允许 `MX_OBJ_*` 摆件 actor：Dynamic 期望的 StaticMeshActor 数 = 106 + 摆件数，不再把摆件当多余/缺类）。
- `Tools/audit_data.py`（加 `replica_map_objects.py` SKILL token）、`Docs/SKILL-MAP-RECON.md`（§1b/§6 摆件入口）、`Docs/DATA-MAP.md`（工具行/说明）、
  `Docs/MAP-IMPORT-17.md`/`Docs/MAP-MATERIALS-17.md`/`Docs/MAP-LIGHTING-17.md`/`Docs/MAP-REBUILD-17.md`（下一步/契约同步）、
  `Assets/Map/log_allowlist.json`（只加查清的警告并记上限）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`（retro）。
- 本地（不入 git）：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/**`、`/Game/Replica/Map/17_Objects/**`、`/Game/Maps/L_ReplicaMap17.umap`。

## 禁止

- 不改固定载荷（10 MOD / 17.map / `Saved/ReplicaMap/17/**` / `Saved/ReplicaTexture/**` / 研究区）；不改 106 地图网格/材质/贴图/地形/23 灯光；
  不改 `L_Character`、`/Game/Moxiang/**`、`/Game/Replica/Map/17_Materials/**`。
- 不摆 4 个 `Map_17_*`（坐标全 0，运行时散布）与 12 个 CHR 特效；不建 collision/PlayerStart/玩法；不做其余 71 图/19 号图。
- 不重建关卡（`replica_map_import.py mode_level` 不在本卡）；重跑它之后需重跑 lighting build 与 objects build（文档写明）。
- 批量资产规则：22 个新资产（10 mesh + 12 MIC）**先 GUI pilot ≤12 条**（本卡 pilot = `basic_grass_01/02` 2 mesh + 3 MIC = 5），
  全量只走官方 `UnrealEditor-Cmd.exe -run=pythonscript`；owner 已批准关闭 GUI 编辑器（`editor_restart.py --action close --owner-approved --reason ...`）。
  不在 GUI 编辑器里批量导入/保存资产；不用坐标/镜像/临时材质绕路；不改阈值/删检查；不跑 `Tools/RunGame.ps1`。

## 执行步骤

1. `py Tools/preflight.py` 非 blocked；写卡 + `current.json` in_progress。
2. 数据侧：`replica_map_objects.py --verify-inputs` → 13 输入哈希、137 行分类（121/4/12）、10 模型、12 MIC、`PLAN_SHA256: e2f1a7cc…`；
   `--convert` → 10 glTF（顶点 48594 / 三角 7475）；`--verify` → `RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS`。
3. GUI pilot（≤12 资产）：`Saved/ReplicaMapObjects/17/command.json` `{"mode":"pilot"}` → 3 MIC + 2 mesh + 槽绑定 + 几何读回 PASS。
4. 批准后关闭 GUI 编辑器（`py Tools/editor_restart.py --action close --owner-approved --reason "LXJ-470 owner approved in chat: ..."`）；
   commandlet `{"mode":"build-assets"}` 两次：建 12 MIC + 导入 10 mesh + 绑槽，期望 `MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 /
   ASSETS_BUILD: PASS`，重跑 `ASSETS_RERUN_CHANGED: 0`。日志 `Saved/ReplicaMapObjects/17/commandlet_assets_{1,2}.log`。
5. 重开编辑器（EditorGuard restart + SetupLayout）；GUI `{"mode":"build"}`：清旧 `MX_OBJ_*` 后摆 121 actor 并保存关卡，
   `OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 / OBJECTS_BUILD: PASS`；
   再跑一次 `OBJECTS_REMOVED: 121 / OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS`。
6. `{"mode":"verify"}` 两次：`MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 /
   LEVEL_TOTAL_ACTORS: 250 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS`。
   更新 `replica_map_verify.py` 关卡契约并跑 `{"mode":"level"}`：106 + 23 + 121、`LEVEL_REOPEN: PASS`；`replica_map_lighting.py` verify 仍 PASS
   （允许 121 摆件）；几何/材质 verify 仍 PASS。
7. 截图：默认机位 `(8950,-6200,3900) yaw 0 pitch -2` → `Saved/Screenshots/ReplicaMap17_objects_plaza.png`；摆件机位
   （旧 03_street `(10500,-6200,3950) yaw 0 pitch -2` 或实测更清楚的一处）→ `ReplicaMap17_objects_street.png`；MCP `annotations` 六字段全填、
   `maxLabelDistance: 0`（gotcha #118、#157）。结束停在 `L_ReplicaMap17` + 默认机位（`reset_view.py`），`Status.ps1` windows none。
8. 写 `Docs/MAP-OBJECTS-17.md`；同步 SKILL/DATA-MAP/MAP-* 文档；`audit_data.py` SKILL token；retro（如有新错误）；
   门禁 `audit_data.py`、`preflight.py`、`log_scan.sh`、`audit_tooling.sh`、`harvest_skill.py --check`；写 NEXT-SESSION 新节 + handoff。

## 验收命令与期望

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

# （owner 已批准关闭 GUI 编辑器后）
'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_objects.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# MESHES_IMPORTED: 8 / MICS_CREATED: 9 / SLOTS_CHANGED: 40 / MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / ASSETS_BUILD: PASS
# 再跑一次：MESHES_IMPORTED: 0 / MICS_CREATED: 0 / SLOTS_CHANGED: 0 / ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 250 / OBJECTS_BUILD: PASS
# 再跑一次：OBJECTS_REMOVED: 121 / OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# MESH_ASSETS: 10/10 / MIC_ASSETS: 12/12 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 250
# CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_LEDGER_SHA256: 98ecf97be3bbb9d3e712dd41f5a57a0fd5a210c4c083d2b5bc0523546bb0ddf0 / OBJECTS_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MESH_MISMATCH: 0 / LEVEL_EXTRA_ACTORS: 0 / LEVEL_REOPEN: PASS
# LEVEL_MANIFEST_SHA256: 0a6d37c5e4335bca598a080200be75e7bb3c4931f9c7c542faba952879cbfa13
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# MESH_ACTORS: 106 / LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6 / EXTRA_ACTORS: 0 / CLASS_MISMATCH: 0 / LIGHTING_VERIFY: PASS（允许 121 摆件）

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：13 个输入哈希；137 行对象分类（121 摆件 / 4 scatter / 12 FX）与 121 行逐字段计划；10 个 MOD→glTF 转换的计数/哈希/重跑确定性；
  10 网格资产（顶点/三角/槽名/材质绑定）、12 MIC（父材质/BaseTex）、121 actor（标签/位置/旋转/缩放/网格）；关卡 106+23+121=250；
  重复 build/verify 与 commandlet 资产构建幂等；截图与现场恢复。
- 盲区：`rotation_4` 手性未证明（研究说 axis+radians，按 UE yaw=+angle 写；仅 2 行非零角，截图验证不了符号）；MOD→glTF 沿用旧已验证
  导出器的镜像/绕序/UV/pivot 规则（数据层，不是 UE 官方；旧管线已验收，但没有新卡的逐顶点独立对照）；贴图是 opacity 优先 /
  masked 的数据规则（未按 PNG alpha 逐张统计）；模型用 2 侧遮挡只为间接证据；`Map_17_*` 与 CHR 特效不在本卡；
  **不做客户端运行时/碰撞/可走性/PIE**；`Content` 与截图不入 git，可按本卡工具重建；重跑 `replica_map_import.py mode_level`
  会清空照明与摆件（之后需重跑 lighting build + objects build）。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改材质/删检查/改期望值或非官方绕路掩盖。
commandlet 失败先查日志（崩溃报告/ensure/导入返回）；pilot 失败就不全量；不删除已有资产当作失败恢复手段。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 512 节（工作提交 + 指针提交）；验收：`INPUTS: PASS`（137 行 → 121/4/12；10 模型、12 MIC）、
  `CONVERT: PASS`（10 glTF，48,594 顶点 / 7,475 三角，`PLAN_SHA256: e2f1a7cc…`）、`PILOT: PASS`（5 资产）、`ASSETS_BUILD: PASS`
  （10 mesh / 12 MIC，重跑幂等 0）、`OBJECTS_BUILD: PASS`（121 actor / 250 total，重跑 `OBJECTS_RERUN_CHANGED: 0`）、
  `OBJECTS_VERIFY: PASS`（`RERUN_CHANGED: 0`）、`LEVEL_REOPEN: PASS`（106/121/23）、灯光/几何/材质 verify 仍 PASS。
- 偏差：① 写卡实测后把 137 行拆成 121 摆件（本卡）+ 4 `Map_17_*` + 12 CHR（LXJ-471）；② 材质按 opacity 规则只得到 12 MIC（不是预估 19）；
  ③ pilot 发现 UE 顶点数按 primitive 复制共享 accessor（192→576）→ `GLTF_VERTICES` 改 48,594 并重跑转换（L040）；
  ④ 灯光 verify 因 class 总数变为 227 第一次 `RERUN_CHANGED: 1`，第二次 0（工具已允许动态摆件数）；⑤ `replica_map_import.py mode_level`
  scaffold 判定改为三基础类，兼容 6 类 scaffold dict。
- 完整证据：`Docs/NEXT-SESSION.md` 第 512 节 / `Docs/MAP-OBJECTS-17.md`（截图 `ReplicaMap17_objects_{plaza,street,road}.png`）
