# 任务卡：LXJ-468（map_rebuild · 17 号图 STM 绕序修正与重导回绑）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（固定载荷导出 + 官方 Interchange commandlet 重导 105 桶 + 材质回绑 + 读回）。
> 状态：`done`（2026-12-16 完成：绕序反写/账本更新/commandlet 重导 105 桶/材质回绑读回/截图 PASS；偏差见「结果」）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`6dee10d`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡接 LXJ-467；修默认机位正面偏暗的根因：STM 绕序与顶点法线相反（数据实测 99.9% 顶点法线·几何法线 <0；
> 旧 OBJ 管线 `build_map_obj.py:281-283` 是反写面的，新 glTF 管线没反写）。不含 17 灯/雾/后处理（LXJ-469）、摆件/特效、碰撞/玩法、19 号图/其余 71 图。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION / `Docs/MAP-IMPORT-17.md`。

## 唯一目标

把 `Saved/ReplicaMap/17/stm/*.gltf` 105 个桶的三角绕序改成与源顶点法线一致（源 D3D 左手法则 CW 前面 → 每三角反序 `a,b,c→c,b,a`；位置/法线/UV/颜色/材质名不变），重新生成并冻结账本，用官方 Interchange 重导 `/Game/Replica/Map/17` 下 105 个 STM 资产，随后重跑 LXJ-467 材质绑定并读回；同一默认机位（8950,-6200,3900 yaw 0 pitch -2）截图证明正面不再偏暗；把绕序-法线一致性加入 `replica_map_convert.py --verify` 机器门禁。

## 先读

- `Docs/workflow/current.json`、本卡。
- `Docs/MAP-IMPORT-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/MAP-REBUILD-17.md`、`Docs/SKILL-MAP-RECON.md` §1b/§2/§6。
- `Docs/tasks/LXJ-466-map-ue-import.md`、`Docs/tasks/LXJ-467-map-materials-17.md`。
- 只读输入：`Saved/ReplicaMap/17/{ledger.json,stm/*.gltf}`、`Saved/ReplicaMapMaterials/17/**`。
- 旧管线依据：`Tools/build_map_obj.py:281-283`（CW 面反写）、`Tools/build_arch_all_models.py:111-112`、`Tools/export_mod_gltf.py:463`、`Tools/verify_mesh.py`（法线·绕序判定）。
- 引擎源码/实测：glTF 2.0 面为 CCW 前面；LXJ-466 已实测 UE 三角角序 = glTF 索引顺序（`InterchangeGltfPrivate.h:24`；`UAssetImportTask`+Interchange）。

## 官方 UE 机制三问

1. **官方机制**：glTF 2.0 规范面为逆时针（CCW）前面；源客户端是 Direct3D 左手法则顺时针前面（上述旧管线源码），导出 glTF 必须反转三角绕序（本卡只反绕序，保留源法线）。
2. **官方叫什么 / 源码位置**：glTF 网格 `POSITION`/`NORMAL`/indices（glTF 2.0）；UE 官方导入 `UAssetImportTask` + Interchange（`recompute_normals=False` 已在 `make_override`），三角角序保持（`GLTFMeshFactory.cpp`）。
3. **与现在差在哪**：`replica_map_convert.py:718` 按源索引直接写，注释声称 CCW 却未反写；导致 105 桶 99.9% 顶点法线与绕序法线相反，two_sided 材质下 exterior 被当背面翻法线 → 正面暗（翻法线探针 observed 只是症状）。修法：转换端反写三角 → 重导 → 回绑；验收端加机器门禁；不用材质翻法线掩盖。

## 允许修改

- `Tools/replica_map_convert.py`（STM 三角反序；`--verify` 增 `STM_WINDING_NORMAL_AGREE` 比例门禁；输入哈希/输出计数/其他语义不变）。
- `Tools/replica_map_import.py`（加 `reimport` 模式：只处理 `gltf_sha256` 变化的资产，`replace_existing=True`，逐资产 `verify_asset` 读回，更新 `imports.jsonl`）。
- `Tools/replica_map_verify.py`（更新冻结 `EXPECTED_LEDGER_SHA256`；注释/契约文字如需）。
- `Docs/MAP-IMPORT-17.md`、`Docs/MAP-REBUILD-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Assets/Map/log_allowlist.json`（只加查清的新警告并带数量上限）、`Docs/tasks/LXJ-468-map-winding-17.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`（retro）。
- `Tools/audit_data.py`（仅在 SKILL token/期望文本需同步时）。
- 本地（不入 git）：`Saved/ReplicaMap/17/**`（重生成）、`Saved/ReplicaMapImport/17/**`、`Saved/ReplicaMapMaterials/17/**`、`Saved/Screenshots/**`、`/Game/Replica/Map/17/**`（重导后的资产数据）。

## 禁止

- 不改研究区与任何固定载荷输入；不改位置/法线/UV/颜色/材质名/材质计划；不改 terrain（524,288 面全朝上，不重写不重导）；不改 `L_ReplicaMap17.umap` 的 actor 集（只更新被引用的网格资产数据，不重建关卡）。
- 不建 17 灯/雾/后处理/摆件/特效/碰撞/PlayerStart；不动 `L_Character`、`/Game/Moxiang/**`、`/Game/Replica/Map/17_Materials/**` 的材质/贴图定义（只允许现有工具重跑绑定）。
- 不用材质翻法线/负缩放/双面开关等绕法掩盖绕序错误；不改阈值/删检查；不手改 `.uasset/.umap`。
- 批量资产规则：105 桶重导只走官方 `UnrealEditor-Cmd.exe -run=pythonscript`；先 ≤12 条 pilot 验收再全量；不在 GUI 编辑器里批量导入/保存；GUI 编辑器当前未运行，若运行中需 owner 批准才关闭。
- 不跑 `Tools/RunGame.ps1`；同一问题两轮无新证据就停并写卡点报告。

## 执行步骤

1. 门禁 `py Tools/preflight.py` 非 blocked。
2. 证据（已测）：105 桶 194,236 个顶点法线采样中 **194,062 与绕序法线点积 <0（99.91%，均值 -0.944）**；
   terrain 524,288 面全部朝上。改 `replica_map_convert.py`：STM 每三角索引反序（等于旧 `reversed(face)`）；
   `--verify` 输出 `STM_WINDING_NORMAL_AGREE: <pos>/<total> (<pct>%)`，要求比例 ≥0.95。跑
   `--verify-inputs/--convert/--verify`，记录新 `LEDGER_SHA256`。
3. 更新冻结：`replica_map_verify.py EXPECTED_LEDGER_SHA256` 改新值；文档旧 sha 全改新值。
4. 重导：`replica_map_import.py` 加 `reimport` 模式（只改哈希变化的桶；`replace_existing=True`；读回逐资产核对）。
   commandlet 先 `{"mode":"reimport","limit":12}` pilot，再全量到 `REIMPORT_DONE: 105/105`、
   `REIMPORT_PENDING: 0`、`REIMPORT_VERIFY: PASS`；再跑一次 `REIMPORT_RUN: 0` 幂等。
5. 材质回绑：`Saved/ReplicaMapMaterials/17/command.json` `{"mode":"build"}`，commandlet 跑 `Tools\replica_map_materials.py`，
   期望 `MESHES_OK: 105/105 / TERRAIN_OK: 1 / MATERIAL_BIND_BUILD: PASS`；再跑一次 `MESHES_SLOT_SET: 0` 幂等。
6. 启动 GUI 编辑器（未运行时 `EditorGuard -Action restart` + `SetupLayout`），uepy 读回：
   `replica_map_verify.py` verify（`STATICMESH=106`、`WINDING_MISMATCH: 0`、`TRIANGLE_MISMATCH: 0`、`MAP_IMPORT_VERIFY: PASS`，
   第二次 `RERUN_CHANGED: 0`）；`replica_map_materials.py` verify（`SLOTS_OK: 105/105 / MATERIAL_BIND: PASS`）；
   `replica_map_verify.py --level`（106 + 3、`LEVEL_REOPEN: PASS`）。
7. 截图：加载 `L_ReplicaMap17` → 真实视口相机用 `Tools/reset_view.py` 设默认位 (8950,-6200,3900) yaw 0 pitch -2（硬规则 3b）→
   MCP `CaptureViewport` → `Saved/Screenshots/ReplicaMap17_winding_fix_plaza.png`（对照旧 `ReplicaMap17_materials_plaza.png`）；
   结束停在该关卡/默认机位，`Tools/Status.ps1` 复验 level/camera/windows none。
8. 文档/门禁：更新 `MAP-IMPORT-17.md`（§2/§4/§6/§7）、`MAP-REBUILD-17.md`、`MAP-MATERIALS-17.md`、`SKILL-MAP-RECON.md`、`DATA-MAP.md`；
   retro 一条（绕序根因与检查）；`py Tools/audit_data.py`、`preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`、
   `py Tools/harvest_skill.py --check`；写 NEXT-SESSION 新节 + `py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_convert.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
py Tools\replica_map_convert.py --verify
# STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)（实测值，≥95%）
# STM_FACES_INDEX_OOB: 0 / VCL_ALPHA_NOT_FF: 0 / STM_VERTEX_COLOR_MISMATCH: 0
# OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081
# MAP_CONVERT_VERIFY: PASS

'{"mode":"reimport","limit":12}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_import.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# REIMPORT_RUN: 12 / REIMPORT_VERIFY: PASS
'{"mode":"reimport","limit":200}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
# （同上命令，直到）REIMPORT_DONE: 106/106 / REIMPORT_PENDING: 0 / REIMPORT_VERIFY: PASS
# 再跑一次：REIMPORT_RUN: 0 / REIMPORT_PENDING: 0 / REIMPORT_VERIFY: PASS

'{"mode":"build"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_materials.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# MESHES_OK: 105/105 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS
# 再跑一次：MESHES_SLOT_SET: 0 / MATERIAL_BIND_BUILD: PASS

'{"mode":"verify"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# ASSETS: STATICMESH=106 / MISSING: 0 / EXTRA: 0 / MATERIAL_ASSETS_CREATED: 0
# CLASS_MISMATCH: 0 / TRIANGLE_MISMATCH: 0 / VERTEX_MISMATCH: 0 / BOUNDS_MISMATCH: 0
# UV_MISMATCH: 0 / WINDING_MISMATCH: 0 / SLOT_MISMATCH: 0
# COLOR_PRESENT_MISMATCH: 0 / TERRAIN_UV_MISMATCH: 0 / API_PROBLEM: 0 / MAP_IMPORT_VERIFY: PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_materials.py
# MESHES: 105 / SLOTS_OK: 105/105 / WORLDGRID: 0 / ASSETS: expected=104 registry=104 missing=0 extra=0 / MATERIAL_BIND: PASS

py Tools\audit_data.py      # inputs 11/11 / outputs 115/115 / skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：数据侧 11 输入/115 输出哈希、三角反序后的绕序-法线一致性比例、计数不变；105 桶重导后 UE 逐顶点/逐三角/逐角 UV/包围盒/绕序读回；
  材质槽 105/105 与 104 个资产读回；重导/回绑/verify 幂等；默认机位截图与现场恢复。
- 盲区：源法线本身是 STM 存储值（未证明客户端运行时法线处理）；只反绕序不重算法线；地形不重导；UE 渲染前后亮度只由同一机位截图证明，
  不量像素阈值；不做法线贴图/切线重算验证；17 灯/雾/后处理/摆件/碰撞/玩法不在本卡；Content 资产不入库，可按本卡重建。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用材质翻法线、改阈值、删检查或非官方绕路掩盖。
commandlet 失败先查日志（崩溃报告/ensure/导入返回），pilot 失败就不全量；重导失败时保留现有 106 资产不删，先定位再动。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 510 节（工作提交 + 指针提交）；验收：`STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)`、
  `MAP_CONVERT_VERIFY: PASS`、`REIMPORT_DONE: 106/106`（重跑 `REIMPORT_RUN: 0`）、`MATERIAL_BIND_BUILD: PASS`、
  `WINDING_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS`、`SLOTS_OK: 105/105 / MATERIAL_BIND: PASS`、`LEVEL_REOPEN: PASS`。
- 偏差：① commandlet 里 `StaticMeshEditorSubsystem` 不可用，`verify_asset` 增加 `editor_api=False`（commandlet 读回跳过顶点色/UV 通道，GUI verify 覆盖）；
  ② 首次 pilot 失败两次（细节见 `MAP-IMPORT-17.md` §10），修正后通过；③ 反绕序后无需改材质槽（重导保留绑定）；④ 结束时编辑器停在 `L_ReplicaMap17` 默认机位（规则 3b），
  未回 `L_Character`。
- 完整证据：`Docs/NEXT-SESSION.md` 第 510 节 / `Docs/MAP-IMPORT-17.md` §10（截图 `Saved/Screenshots/ReplicaMap17_winding_fix_plaza.png`、
  `ReplicaMap17_winding_fix_overview.png` vs 旧 `ReplicaMap17_materials_plaza.png`）
