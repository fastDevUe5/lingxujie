# 任务卡：LXJ-474（map_rebuild · 17 号图竹子摆件复刻修正）

> owner：`DeepSeek（实现）；owner 2026-12-16 说“检查下竹子摆件是否有存在复刻问题，反正现在不正确”`；执行级别：`L2 核心`。
> 状态：`done`（2026-12-16 完成）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`80760b1`（LXJ-473 交接）。
> 检查结论：竹子几何/法线/UV 与旧已验收导出一致；问题在 **Branch 叶卡颜色**（客户端只用 diffuse 贴图，
> 不是 opacity `bamboo_branch`；旧“统一绿色”来自误诊）+ **放置 z**（客户端按 flags 0x4 APPLY_HFIELD 决定是否用高度场）。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-OBJECTS-17.md` / `Docs/MAP-SCATTER-17.md` / NEXT-SESSION。

## 唯一目标

把竹子摆件的 Branch 叶卡从统一 `bamboo_branch`（橄榄绿）改回**客户端实际使用的 diffuse 贴图**
（`Bamboo_Branch_01/02/03` 亮绿/青/蓝三色，alpha 与 `bamboo_branch` 逐像素相同），并让道具放置按客户端 flags 执行：

- **叶子颜色（主修）**：客户端 `CMaterialManager` 只把 MOD 材质表的 `TEXTURE_MAP_TYPE_DIFFUSE`（槽 1）赋给
  `TextureDiffuse`（`4DYUCHIGX_RENDER__MaterialManager.cpp:278`；`4DyuchiGXGeometry__material.cpp:36`
  `header.szTexmapFileName[TEXTURE_MAP_TYPE_DIFFUSE]`），材质只用 Diffuse/Reflect/Bump 三张图；
  `TEXTURE_MAP_TYPE_OPACITY`（槽 6）在拆出的客户端代码里**没有任何采样/引用**（enum 之外 0 处）。
  bamboo 三个 Branch 的 diffuse = `Bamboo_Branch_03.tif`（蓝）/ `_01.tif`（亮绿）/ `_02.tif`（青），
  三者 alpha 与 `bamboo_branch.tif` 逐像素相同（0/65536 差>8）；所以客户端竹叶就是这三张 diffuse 的颜色+alpha。
  旧 `Tools/place_objects.py` 的“Branch diffuse 是蓝遮罩 → 统一用 opacity 绿”是误诊（当时资产名写错导致黑/蓝）。
  改 `replica_map_objects.model_materials`：**所有材质颜色来源 = diffuse**（`opacity` 仍决定 masked，alpha 相同）；
  新 MIC 3 个 `MI_bamboo_branch_01/02/03`（parent `M_Map17_Masked`、BaseTex = 对应 diffuse），重绑 4 个 baboo mesh 的
  12 个 Branch 槽；旧 `MI_bamboo_branch` 留作未引用资产（记录，不删）。
- **放置 z（客户端 flags）**：客户端 loader `GX_OBJECT` 第 13 个 token 以 `%x` 读入 `dwFlag`
  （`4DYUCHIGXEXECUTIVE__executive.cpp` LoadMapScript），`CoGXObject::SetPosition` 只在
  `m_dwPropertyFlag & GXOBJECT_CREATE_TYPE_APPLY_HFIELD (0x4)` 时调用 `ResetPosition`（`GetY(x,z)` 高度场）
  （`4DYUCHIGXEXECUTIVE__GXObject.cpp:390`；enum `4DyuchiGRX_common_typedef.h:452`）。
  121 行里 **112 行**有 0x4（当前用表格 y，与 HFL 最大差 3.2 cm），**9 行**没有 0x4（客户端保持表格 y；
  含 line 23/125 两丛竹，表格 y 比 HFL 低 309/2589 cm）。改 `replica_map_objects`：冻结 `17.hfl`（第 14 个输入），
  `z = HFL(x, client_z)` 若 `flags & 0x4` 否则 `z = row y`；不加旧管线的 -15/-20 cm 下沉（客户端没有），
  记录 `table_y/hfl_cm/apply_hfield`；**不移动** line 23/125 两丛（客户端同样埋地，作为数据怪点报告，等 owner 决定要不要抬高）。
- **几何/法线/UV 核对（不改）**：4 个 baboo 当前 glTF 与旧已验收 `Assets/Moxiang/ue_import/objects/baboo_*.gltf`
  顶点（1305/2616/865/1044）、三角索引表、primitive 数、法线、UV、材质名、包围盒**逐项相等** → 几何/法线没漏处理；
  法线/绕序仍自洽（LXJ-473 的 100% 口径）。**不改**几何、贴图、灯光、scatter。
- 验证：objects `MATERIALS: 21`（去掉 bamboo_branch、加 branch_01/02/03；MIC_ASSETS 21/21）、`MICS_CREATED: 3 /
  SLOTS_CHANGED: 12`、`OBJECTS_SPAWNED: 121`、`PROP_ACTORS: 121`、`OBJECTS_VERIFY: PASS`（RERUN_CHANGED 0）；
  关卡 286、灯光/FX/摆件/scatter 回归；截图竹子近景（前/后）与默认机位；最后停默认机位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 515 节、`Docs/MAP-OBJECTS-17.md` §4/§8。
- `Tools/replica_map_objects.py`（`model_materials`、`parse_placements`、`mode_verify_inputs`、`mode_build` 的 250 断言）。
- 客户端证据（研究区只读）：`.scratch/lunaref_utf8/4DYUCHIGX_RENDER__MaterialManager.cpp.txt:278`、
  `4DyuchiGXGeometry__material.cpp.txt:36`、`4DYUCHIGXEXECUTIVE__GXObject.cpp.txt:390`、
  `4DYUCHIGXEXECUTIVE__executive.cpp.txt`（LoadMapScript `%x` flags）、`4DyuchiGRX_common_typedef.h.txt:452` / `371`。
- 旧已验收导出：`Assets/Moxiang/ue_import/objects/baboo_01..04.{gltf,materials.json}`（只读对照）。

## 允许修改

- `Tools/replica_map_objects.py`（颜色来源规则、`17.hfl` 输入、flags→z、`mode_build` 关卡总数 250→286、日志字段）。
- `Docs/MAP-OBJECTS-17.md`、`Docs/MAP-SCATTER-17.md`（§5 材质规则去掉 bamboo 例外）、`Docs/SKILL-MAP-RECON.md`、
  `Docs/DATA-MAP.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json` +
  `Docs/WORKFLOW-CORE.md`（retro）、`Docs/tasks/LXJ-474-bamboo-color-placement-17.md`。
- 本地（不入 git）：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/**`、`/Game/Replica/Map/17_Objects/Materials/MI_bamboo_branch_01/02/03`
  （3 个新 MIC）、`/Game/Replica/Map/17_Objects/Meshes/baboo_*`（只改槽绑定）、`/Game/Maps/L_ReplicaMap17.umap`。

## 禁止

- 不改固定载荷/贴图/几何：不重导 baboo/其它 mesh，不改顶点/三角/法线/UV/坐标；不新建贴图；不改 scatter、FX、灯光、106 mesh。
- 不改旧 `Assets/Moxiang/ue_import/**` 对照文件；不删旧 `MI_bamboo_branch`（只留作未引用）；不改红树/绿树/草 MIC。
- 不重建关卡、不关/重启 GUI 编辑器；3 个新 MIC 在运行中编辑器内官方 API 创建（≤12）；不跑 `RunGame.ps1`；不做 collision/PIE。
- 不把 line 23/125 两丛竹强行抬到地表（客户端 flags=0 保持表格 y；单独报告，等 owner 决定）。
- 不改 EFFECT(0x2) 的客户端行为（self-illum/no-shadow/pick/zorder；116/121 行带该位；本卡只记录、不实现）。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 改 `replica_map_objects.py`：
   - `model_materials`：`chosen = diffuse or opacity`；去掉 bamboo opacity 特例；`masked = bool(opacity)`；注释写客户端证据。
   - `INPUTS` 加 `17.hfl`（`2cd9795b…`）；加 `load_heights`/`terrain_height`（bilinear，同 `replica_map_scatter`）。
   - `parse_placements(terrain)`：`flags = int(row.get("flags") or 0)`；`apply_hfield = bool(flags & 0x4)`；
     `z = terrain_height(terrain, x, client_z)` if apply_hfield else `row y`；缺 HFL 报错；placement 记录
     `table_y/hfl_cm/apply_hfield`；`coordinate_contract` 改为“UE=(x,−z,z_rule)”。
   - `mode_verify_inputs` 打印 `MATERIALS / APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9`；
     `mode_build` 的 `level_actors == 250` 改 286。
3. 数据侧：`--verify-inputs`（`MATERIALS: 21`）→ `--convert`（几何哈希不变）→ `--verify`（RERUN_CHANGED 0）。
4. GUI 编辑器：`{"mode":"build-assets"}` → `MICS_CREATED: 3 / SLOTS_CHANGED: 12 / MIC_ASSETS: 21/21 / ASSETS_BUILD: PASS`
   （再跑 0/0/0）；`{"mode":"build"}` → `OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECTS_BUILD: PASS`；
   `{"mode":"verify"}` 两次 → `OBJECTS_VERIFY: PASS`（`RERUN_CHANGED: 0`）。
5. 回归：`replica_map_verify.py --level`（286/106/121/32/4/23）、`replica_map_lighting.py verify`、
   `replica_map_fx.py verify`、`replica_map_scatter.py verify`（9/9 MIC），`audit_data.py`、`preflight.py`、`log_scan.sh`、
   `audit_tooling.sh`、`harvest_skill.py --check`。
6. 截图：先存 `bamboo_branch_before.png`（当前橄榄绿）；改后同机位 `bamboo_branch_after.png`
   （5000,-8300,3600 yaw 0 pitch 10）与默认机位 `ReplicaMap17_scatter_plaza.png`；检查三色叶卡、alpha 镂空；
   结束停默认机位、`Status.ps1` 默认视角 yes / windows none。
7. 文档/交接：`MAP-OBJECTS-17.md` §4（颜色规则=diffuse、21 MIC、bamboo_branch 未引用）、§8 盲区（EFFECT flags 未实现；
   2 丛 flags=0 竹在客户端同样埋地；HFL 仅 0x4 行）；SKILL-MAP-RECON / DATA-MAP；retro L044（覆盖 L043 的 bamboo 例外）；
   `handoff.py`。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / PLACED: 121 / MODELS: 10 / MATERIALS: 21 / APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# GLTF_WRITTEN: 10 / PLAN_SHA256: <新值> / CONVERT: PASS
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode build-assets
# MESHES_IMPORTED: 0 / MICS_CREATED: 3 / SLOTS_CHANGED: 12 / MESH_ASSETS: 10/10 / MIC_ASSETS: 21/21 / ASSETS_BUILD: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode build
# OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286 / OBJECTS_BUILD: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode verify
# MESH_ASSETS: 10/10 / MIC_ASSETS: 21/21 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCATTER: 4 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_REOPEN: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# ASSETS: 4/4 / MICS: 9/9 / SLOTS: 18/18 / SCATTER_ACTORS: 4 / RERUN_CHANGED: 0 / SCATTER_VERIFY: PASS
py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools/harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：客户端材质代码只用 diffuse/reflect/bump（opacity 槽 0 引用）；bamboo 4 个模型 diffuse 三色 + alpha 与透明度贴图逐像素
  相同（0/65536，差>8）；当前 glTF 与旧已验收导出逐项相等（顶点/三角索引/primitive/法线/UV/材质名/包围盒）；
  3 个新 MIC（parent/BaseTex）与 12 个 Branch 槽重绑读回；121 摆件 flags→z（112/9 行）与 HFL 记录；关卡/灯光/FX/scatter 回归；截图。
- 盲区：**EFFECT(0x2) 客户端行为未实现**（116/121 行带该位：EnableSelfIllumin / DisableSendShadow / DisablePick / zorder 9）——
  需要 owner 决定是否改材质发光/关投影/关拾取；本卡只记录。line 23/125 两丛竹 flags=0，客户端同样保持表格 y
  （比 HFL 低 309/2589 cm，一丛沉 3.1 m、一丛完全埋地）；本卡不抬高，等 owner 决定。旧管线的 -15/-20 cm 下沉未恢复。
  `pfefab_tree_leaves_5` 固定载荷缺（不用）；未与原客户端逐像素比对；不做 collision/PlayerStart/可走性/PIE。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。

## 结果（≤5 行）

- 输入：新增 `17.hfl`（第 14 个输入）；`MATERIALS: 21`（去掉 bamboo_branch、加 bamboo_branch_01/02/03）；
  `APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9`；plan SHA `9c2270f847e69da428932182d624b769de175da18e7528b2db9da9927390b66d`。
- 叶子：客户端材质只用 diffuse（opacity 槽 6 无引用）→ bamboo Branch 改 `Bamboo_Branch_01/02/03` 三色；
  新 MIC 3 个、重绑 4 个 baboo 的 12 槽；`MICS_CREATED: 3 / SLOTS_CHANGED: 12 / MIC_ASSETS: 21/21 / ASSETS_BUILD: PASS`。
- 几何核对：4 个 baboo glTF 与旧已验收导出顶点/三角索引/法线/UV/材质名/包围盒逐项相等（未改几何）。
- 验证：`OBJECTS_SPAWNED: 121 / OBJECTS_VERIFY: PASS / RERUN_CHANGED: 0`；`LEVEL_REOPEN / LIGHTING_VERIFY / FX_VERIFY /
  SCATTER_VERIFY` 全 PASS；关卡 286；截图 `bamboo_branch_{before,after}.png`、默认机位已还原。
- 盲区（待 owner 决定）：EFFECT(0x2) 客户端行为未实现（116/121 行：self-illum/no-shadow/pick/zorder）；line 23/125 两丛
  flags=0 竹按客户端保持表格 y（比 HFL 低 309/2589 cm，旧管线曾抬高）；旧 -15/-20 cm 下沉未恢复。
