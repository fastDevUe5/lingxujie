# 任务卡：LXJ-473（map_rebuild · 17 号图植被叶卡颜色来源修正）

> owner：`DeepSeek（实现）；owner 2026-12-16 提出“摆件有些地方感觉没对，是不是漏掉法线/镜像处理”`；执行级别：`L2 核心`（材质槽/贴图读回 + 截图）。
> 状态：`done`（2026-12-16 完成：根因=叶卡颜色来源，非几何法线/镜像；7 新 MIC + 19 槽重绑 PASS，截图绿色层恢复绿色）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`20a0bc8`（LXJ-472 交接）。
> 现象由 owner 指出；本卡查清根因并修正 **叶卡颜色来源**：`pfefab_tree_leaves_*` 的 diffuse 是颜色（绿 6–9 / 红 1–4），
> `pfefab_grass_*` 同一模式（绿 4–6 / 橙 1–3）；opacity 贴图只有 alpha 有效；LXJ-470 的“opacity 非空就用 opacity 作
> BaseTex”把绿色层（greenbush/greentree、basic_tree_04/basic_bush_01、basic_grass_02 摆件）染成红色/橙色。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-SCATTER-17.md` / `Docs/MAP-OBJECTS-17.md` / NEXT-SESSION。

## 唯一目标

把 17 号图里“diffuse 是颜色、opacity 是另一套颜色变体（alpha 与 diffuse 完全相同）”的叶卡材质，从 **opacity 当 BaseTex**
改为 **diffuse 当 BaseTex（masked，alpha 取 diffuse 自己的 alpha）**，并让已有 121 摆件（basic_tree_04 ×2、basic_bush_01 ×11、
basic_grass_02 ×22）和 4 个 `Map_17_*` scatter mesh 的绿色叶槽绑到正确 MIC：

- 调查结论（先证明不是法线/镜像）：4 个 scatter MOD 导出的法线/绕序自洽（顶点法线·几何法线同向 **100%**，与 LXJ-468 同口径）；
  4 个 scatter MOD 与 LXJ-470 同模树（basic_tree_01/04、basic_bush_01/02）做 Kabsch 拟合：**proper（det=+1）rms=0.00**
  （Bark/Leaf 等精确对），顶点/旋转/缩放都一致，**没有漏镜像**；diffuse 与对应 opacity 贴图的 alpha 通道 **0/16384 像素**
  （差>8）不同 → alpha 可只取 diffuse；颜色差异是真实缺陷。
- 新 MIC（**7 个**，≤12，运行中 GUI 编辑器内官方 `MaterialInstanceConstant` API）：`/Game/Replica/Map/17_Objects/Materials/`
  `MI_pfefab_tree_leaves_{6,7,8,9}` + `MI_pfefab_grass_{4,5,6}`：parent `M_Map17_Masked`、BaseTex = 对应 diffuse 贴图
  `/Game/Replica/Textures/Map/pfefab_{tree_leaves_{6..9},grass_{4..6}}__tif`、masked；**不新建贴图**（7 张 diffuse 贴图都已存在）。
- 规则：`replica_map_objects.model_materials` 与 `replica_map_scatter.model_materials` 的叶卡颜色来源 = diffuse
  （pfefab_tree_leaves_*、pfefab_grass_*；bamboo Branch_* 保持旧的统一绿色，owner 2026-11-29 已确认，不改）；opacity 非空仍决定 masked。
- 重绑：`basic_tree_04` / `basic_bush_01` 的 8 个绿色叶槽 → `MI_pfefab_tree_leaves_{9,7,8,6}`；`basic_grass_02` 的 3 个叶槽 →
  `MI_pfefab_grass_{5,4,6}`；`map_17_greenbush` / `map_17_greentree` 的 8 个叶槽 → leaves_{9,7,8,6}；
  红树/红灌木（leaves_1–4）与 basic_grass_01 不动。槽名不变。
- 读回：MIC 7 个（parent/BaseTex）+ 19 个 props MIC（旧 12 + 新 7）+ scatter 9 个 MIC（旧 5 + 新 4）；所有 mesh 槽名/槽材质；
  `replica_map_objects` verify / `replica_map_scatter` verify 幂等；关卡/灯光/FX verify 回归；
  重拍 `ReplicaMap17_scatter_{plaza,gate,aerial}.png`（绿色层应显示绿色；旧图留 `_before`）；最后停默认机位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 514 节、`Docs/MAP-SCATTER-17.md` §5/§8、`Docs/MAP-OBJECTS-17.md` §4/§8。
- `Tools/replica_map_objects.py`（`model_materials` 的 opacity 规则、`ensure_mic`/`build_assets_for`/`verify_assets`）、
  `Tools/replica_map_scatter.py`（`model_materials`/`bind_slots`/`verify_assets`）、`Tools/combine_leaf_cards.py`（旧结论：
  diffuse 携色、opacity 取 alpha）。
- 贴图：`Saved/ReplicaTexture/png/Map/pfefab_tree_leaves_{1..4,6..9}__tif.png`；alpha 逐像素比较见任务卡结论。

## 允许修改

- `Tools/replica_map_objects.py`（`model_materials` 颜色来源规则 + 注释；不改几何/摆位/121 actor 逻辑）、
  `Tools/replica_map_scatter.py`（`model_materials` 颜色来源规则 + 注释；不改几何/坐标/4 actor 逻辑）。
- `Docs/MAP-SCATTER-17.md`、`Docs/MAP-OBJECTS-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`（retro）、`Docs/tasks/LXJ-473-leaf-color-source-17.md`。
- 本地（不入 git）：`Saved/ReplicaMapObjects/17/**`、`Saved/ReplicaMapScatter/17/**`、`Saved/Screenshots/**`、
  `/Game/Replica/Map/17_Objects/Materials/MI_pfefab_{tree_leaves_{6,7,8,9},grass_{4,5,6}}`（7 个新 MIC）、`/Game/Replica/Map/17_Objects/{Meshes,FX}`、
  `/Game/Replica/Map/17_Objects/Scatter/Meshes/*`（只改槽绑定）、`/Game/Maps/L_ReplicaMap17.umap`（槽绑定变化）。

## 禁止

- 不改固定载荷/贴图/几何：不重导/不改 4 个 scatter mesh 或 10 个 props mesh 的顶点/三角/UV/坐标；不新建贴图；不改 121 摆件与 4 scatter
  actor 的位置/旋转/缩放/标签；不改 32 FX、23 灯光/氛围、106 地图 mesh。
- 不改 bamboo 的材质（owner 已确认统一绿色）；不改红树 leaves_1–4 的 MIC；不改 `L_Character`、`/Game/Moxiang/**`、
  `/Game/Replica/Map/17_Materials/**`（只复用 M_Map17_Masked）。
- 不重建关卡、不关/重启 GUI 编辑器；7 个新 MIC 在运行中编辑器内经官方 API 创建（≤12，不走 commandlet）；不跑 `RunGame.ps1`；
  不改阈值/删检查；不做 collision/PlayerStart/可走性/PIE。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 调查记录：`Saved/scratch` 已跑（法线/绕序 100%、Kabsch proper rms 0、diffuse/opacity alpha 0/16384 差异、RGB 均值：
   leaves_6–9 绿、leaves_1–4 红）；把结论与命令写进 `Docs/MAP-SCATTER-17.md`。
3. 改 `replica_map_objects.py` 与 `replica_map_scatter.py` 的 `model_materials`：pfefab_tree_leaves_* 用 diffuse 作
   `texture_stem`/`texture_asset`（opacity 仍决定 `masked`）；bamboo 保持 opacity 规则；加断言（diff≠op 且非 bamboo 时必须是 pfefab leaves）。
4. 数据侧：`py Tools/replica_map_objects.py --verify-inputs` → `--convert` → `--verify`（MATERIALS 12→19，plan SHA 变，glTF 几何哈希应不变）；
   `py Tools/replica_map_scatter.py --verify-inputs` → `--convert` → `--verify`（MICS 5→9，plan SHA 变，glTF 哈希应不变）。
5. GUI 编辑器：`replica_map_objects` `{"mode":"build-assets"}` 建 7 个新 MIC + 重绑 3 个 props mesh 的 11 个槽 → `MIC_ASSETS: 19/19 /
   MESH_ASSETS: 10/10 / ASSETS_BUILD: PASS`（重跑 0/0/0）；`replica_map_scatter` `{"mode":"build"}` 重绑 8 个槽（不重导 mesh）→
   `SLOTS_BOUND: 8` / `SCATTER_BUILD: PASS`，重跑 `0` → `SCATTER_RERUN_CHANGED: 0`；两者 `verify` 两次 `RERUN_CHANGED: 0`。
6. 回归：`replica_map_verify.py --level`、`replica_map_lighting.py verify`、`replica_map_fx.py verify`（均 PASS）；`audit_data.py`、
   `preflight.py`、`log_scan.sh`（0）、`audit_tooling.sh`（clean）、`harvest_skill.py --check`。
7. 截图：先备份旧图为 `Saved/Screenshots/ReplicaMap17_scatter_{plaza,gate,aerial}_before.png`，再用同机位重拍
   `ReplicaMap17_scatter_{plaza,gate,aerial}.png`（绿树/绿灌木应为绿色；切图检查 alpha 镂空与红树仍红）；如需补一张绿色树近景。
   结束停默认机位；`Status.ps1`：`306`? 不——actor 仍 286、`default view: yes`、`windows: none`。
8. 文档：更新 `MAP-SCATTER-17.md` §5（颜色来源规则、新 MIC、alpha 证据）、§8 盲区（删去“绿/红差异未表达”，保留材质近似/几何沿用），
   `MAP-OBJECTS-17.md` §4（12→19 MIC、新规则）、`SKILL-MAP-RECON.md` §1b/§6（LeafColor 规则 + 新 token）、`DATA-MAP.md`（MIC 计数）；
   retro（叶卡颜色来源教训）；`handoff.py`。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / PLACED: 121 / MODELS: 10 / MATERIALS: 19 / TEXTURES_MISSING: 0 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# MODELS: 10 / GLTF_WRITTEN: 10 / CONVERT: PASS（几何/哈希不变）
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
py Tools\replica_map_scatter.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / MODELS: 4 / INSTANCES: 78 / SLOTS: 18 / MICS: 9 / INPUTS: PASS
py Tools\replica_map_scatter.py --convert
# GLTF_WRITTEN: 4 / SCATTER_PLAN_SHA256: <新值> / CONVERT: PASS（glTF 哈希不变）
py Tools\replica_map_scatter.py --verify
# RERUN_CHANGED: 0 / SCATTER_PLAN_VERIFY: PASS

'{"mode":"build-assets"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# MESHES_IMPORTED: 0 / MICS_CREATED: 7 / SLOTS_CHANGED: 11 / MESH_ASSETS: 10/10 / MIC_ASSETS: 19/19 / ASSETS_BUILD: PASS
# 再跑：ASSETS_RERUN_CHANGED: 0 / ASSETS_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapObjects\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py
# MESH_ASSETS: 10/10 / MIC_ASSETS: 19/19 / PROP_ACTORS: 121 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS
'{"mode":"build"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# MESHES_IMPORTED: 0 / SLOTS_BOUND: 8 / MESHES: 4/4 / MICS: 9/9 / SLOTS: 18/18 / LEVEL_TOTAL_ACTORS: 286 / SCATTER_BUILD: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapScatter\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py
# ASSETS: 4/4 / MICS: 9/9 / SLOTS: 18/18 / SCATTER_ACTORS: 4 / SCATTER_MISMATCH: 0 / RERUN_CHANGED: 0 / SCATTER_VERIFY: PASS

'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCATTER: 4 / LEVEL_REOPEN: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapLighting\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_lighting.py
# LIGHTING_VERIFY: PASS（LIGHT_ACTORS: 17 / ATMOSPHERE_ACTORS: 6）
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapFx\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_fx.py
# FX_VERIFY: PASS（LEVEL_TOTAL_ACTORS: 286）

py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools/harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：diffuse/opacity 贴图 alpha 逐像素相同（0/16384，差>8，覆盖 leaves_1–4↔6–9、grass_1–3↔4–6、bamboo）与 RGB 颜色统计；4 个 scatter MOD 法线/绕序自洽性（100%）；
  与 LXJ-470 同模树的 Kabsch proper 拟合（det=+1、rms=0）；MATERIALS 12→19、MICS 5→9 的计划/转换/读回；新 MIC（parent/BaseTex）；
  19 个 props 网格槽 + 18 个 scatter 槽（槽名/槽材质）读回；重绑幂等；关卡/灯光/FX 回归；截图前后对比（绿/红）。
- 盲区：**没有运行原客户端**；颜色按“diffuse 携色、opacity 取 alpha”的旧结论 + 像素统计 + 截图判断，未与客户端渲染逐像素比对；
  bamboo 统一绿色是 owner 已确认的工程选择，仍不是逐材质原色；`pfefab_tree_leaves_5` 贴图在固定载荷缺（本卡不用）；
  不改几何/法线/坐标（LXJ-472 的世界坐标与 proper 拟合结论保留）；不做 collision/PlayerStart/可走性/PIE；观测只靠截图。
  `pfefab_tree_leaves_5` 贴图在固定载荷缺（本卡不用）；绿树/绿草是否与原作逐像素一致未验证。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。
MIC 创建/绑定失败先看日志（父材质/参数/资产已存在）；不重启编辑器（规则 2b）。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 515 节（工作提交 + 指针提交）；验收：`MATERIALS: 19`、`MICS_CREATED: 7 / SLOTS_CHANGED: 11 /
  MIC_ASSETS: 19/19`、`MICS: 9/9 / SLOTS_BOUND: 8`、`OBJECTS_VERIFY: PASS`、`SCATTER_VERIFY: PASS`（RERUN_CHANGED 0）、
  `LEVEL_REOPEN: PASS`、灯光/FX 回归 PASS；截图绿色树/灌木/草恢复绿色（旧图 `_before`）。
- 偏差：根因不是法线/镜像（法线·绕序同向 100%、Kabsch proper det=+1 rms=0.00），而是 LXJ-470 把 opacity（红/橙色变体）
  当作 BaseTex；修正范围含 `basic_grass_02`（绿草，+3 MIC）；新建 7 个 MIC（不是 4 个），bamboo 统一绿色保持 owner 决定。
- 完整证据：`Docs/NEXT-SESSION.md` 新节 / `Docs/MAP-SCATTER-17.md` / `Docs/MAP-OBJECTS-17.md`。
