# 任务卡：LXJ-481（map_rebuild · jp_light00 / n_grass_002 的 UV V 朝向修复）

> owner：`owner 2026-12-16 发了 stm_material_043 实例截图并说“还有 这个实例的贴图好像也有问题”`。
> 执行级别：`L1 定点修复`；scope：`map_rebuild`；工程基线：`cc4b67c`（LXJ-480）/ `6649290`（交接指针）。
> 状态：`done`（2026-12-16）
> **LXJ-483 修正（2026-12-16）**：本卡只按旧已验收修了 35/43，结论不完整；固定客户端 TIF loader 对所有
> `.tif` 翻行，旧主图另外 10 个 TIF 槽也反了。此外本卡把 35（新材质实际绑 DDS）也翻成 1-raw，造成草地回退。
> 完整证据/修正见 `Docs/MAP-TEXTURE-V-TRUTH-17.md` 与 `Docs/tasks/LXJ-483-tif-material-client-mapping-17.md`。
> 定位：`stm_material_043` 的槽是 `jp_light00_TIF`（材质 flag 257 = `TRANSP_TYPE_FILTER + 2SIDE`），
> `MI_jp_light00` 的 BaseTex 正确；**问题在 UV V**。旧已验收 UE 网格 `SM_LZ_JP_LIGHT00` 的 UV 与新材料同位置顶点比，
> **所有匹配顶点 V = 1 - 新 UV**；旧 `SM_LZ_N_GRASS_002` 同样 **V = 1 - 新 UV**。普通桶（`SM_LZ_JP_ROOF02`）
> 新 UV = 旧 UV（不翻转）。这两个旧 `NO_V_FLIP` 例外在新 glTF 链路里丢了最终 UE 的 V 朝向；用户看到的灯/草贴图错位即此。
> 修复：只对 STM 材质槽 **35（n_grass_002.tif）** 与 **43（jp_light00.TIF）** 的 glTF UV 做 V=1-v；其它槽不动。
> 结果：桶 35/43 的 UE UV 恢复为旧已验收 V；重导这两个 mesh 后视觉复原。最终仍 287 actor。

## 唯一目标

把新固定载荷链路中 `jp_light00` 与 `n_grass_002` 两个材质的 UV V 朝向恢复为旧已验收 UE 值，不扩大修改面。

- 数据侧：`replica_map_convert.build_outputs` 在汇总每个材质桶时，若 `slot in {35,43}`，把该桶全部 UV 的 `v` 改为 `1-v`；
  其它槽保持源 UV。新增常量 `LEGACY_UV_V_FLIP_SLOTS = frozenset({35, 43})`，注释写明依据：
  - 旧 `SM_LZ_JP_LIGHT00` / `SM_LZ_N_GRASS_002` 与新 `stm_material_043` / `stm_material_035` 同坐标顶点 UV 比：
    matched 2009/2009（light）、119/119（grass）均为 `old_v = 1 - new_v`；普通 `jp_roof02` 为 same=2899/vflip=0；
  - 旧 `NO_V_FLIP` 命名是针对旧 OBJ 导出，而最终旧 UE 资产净效果是这两个槽的 V 被翻；新 glTF 直接写源 UV，所以需显式翻回。
- 重新生成 106 glTF；`stm_material_035`/`043` 的 glTF SHA 改变；ledger SHA 改变；`replica_map_verify.EXPECTED_LEDGER_SHA256` 更新；
  `replica_map_import` 只重导改变的 2 个桶（`REIMPORT_DONE`/`RERUN` 记录；材质槽保留）。
- 验证：桶 35/43 的 UE UV 与旧已验收网格比对 `old = 1-new`（修复前 same=0/vflip=all；修复后 same=all）；
  桶 0 仍 same；`MAP_IMPORT_VERIFY`/材质/level/objects/fx/scatter/碰撞回归全部 PASS；最终 287 actor；
  默认机位/门楼/街道/灯近景截图（`*_uvfix_before`/`*_uvfix_after`）。
- 不改：其它 103 个桶的 UV；贴图/材质资产/alpha/masked 规则；Actor 位置/旋转/缩放/z；collision/PlayerStart；scatter/FX；
  不跑 RunGame，不关重启编辑器。

## 允许修改

- `Tools/replica_map_convert.py`（仅 UV 翻转槽集合；不改几何/法线/绕序/颜色）。
- `Tools/replica_map_verify.py`（`EXPECTED_LEDGER_SHA256` 更新为修复后值）。
- `Tools/replica_map_import.py` 如需仅更新 reimport 记录/预期哈希（不改导入逻辑）。
- `Docs/MAP-REBUILD-17.md`、`MAP-MATERIALS-17.md`、`MAP-IMPORT-17.md`、`SKILL-MAP-RECON.md`、`DATA-MAP.md`、
  `NEXT-SESSION.md`、`workflow/current.json`、`workflow/lessons.json` + `WORKFLOW-CORE.md`、`Docs/tasks/LXJ-481-*.md`。
- 本地不入 git：`Saved/ReplicaMap/17/**`、`Saved/ReplicaMapImport/17/**`、截图、关卡 `.umap`（UV 改，actor 不变）。

## 禁止

- 不改 `jp_light00`/`n_grass_002` 的贴图资产方向或材质 parent；不把 alpha 问题混进本修复（当前 flag/alpha 已对上）。
- 不把 35/43 以外的槽 V 翻转；不重导所有 106 mesh（除非 reimport 工具证明需要；优先只改 2 桶）。
- 不把旧 `NO_V_FLIP` 的名称当成“新 UV 不翻”的依据；以旧已验收 UE 同坐标 UV 对照为准。
- 不再动地图其它层/其它图；不跑 RunGame；不关/重启编辑器；不改窗口/相机默认。

## 执行步骤

1. 写卡 + current.json in_progress；preflight。
2. 复现：`stm_material_043`/`035` 与旧 `SM_LZ_JP_LIGHT00`/`SM_LZ_N_GRASS_002` 同坐标 UV：全部 `old=1-new`；普通桶 same。
3. 修改 `replica_map_convert.build_outputs` 槽 35/43 翻 V；`--convert`；记录新 ledger SHA/glTF SHAs；数据 verify。
4. `replica_map_import` reimport 改变的 2 个桶；材质槽保持；`replica_map_verify` verify（几何/UV/材质/关卡）。
5. 截图 before/after（灯近景、默认机位、门楼/街道）；确认只影响这两个材质。
6. 更新 expected ledger hash、文档/lesson；门禁；交接节 523。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_convert.py --verify-inputs
# INPUTS: PASS
py Tools\replica_map_convert.py --convert
# STM_OBJECTS: 1563 / STM_VERTICES: 89013 / STM_FACES: 64743 / STM_MATERIALS: 105 / STM_COLLISION_BYTES: 212708
# PLAN... / CONVERT: PASS；新 LEDGER_SHA256 记录到 MAP-REBUILD 与本卡
py Tools\replica_map_convert.py --verify
# MAP_CONVERT_VERIFY: PASS / LEDGER_SHA256: <新值>
# 数据侧 UV 语义：
#   tools\replica_map_verify.py --verify-inputs -> INPUTS: PASS（EXPECTED_LEDGER_SHA256 更新后）
# UE 重导（only 2 buckets）
'{"mode":"reimport"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_import.py
# REIMPORT... 2/106 changed / REIMPORT_VERIFY: PASS / SLOTS_OK: 105/105
# 同坐标旧/新 UV 对照：
#   stm_material_043: vflip=all (after fix -> same=all)
#   stm_material_035: vflip=all (after fix -> same=all)
#   stm_material_000: same (unchanged)
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# MAP_IMPORT_VERIFY: PASS / RERUN_CHANGED: 0
# level/lighting/objects/fx/scatter/collision verify PASS；LEVEL_ACTORS 287；LEVEL_PLAYERSTART 1
py Tools\audit_data.py        # matches FIXED_PAYLOAD_17
py Tools\harvest_skill.py --check   # up to date
py Tools\preflight.py         # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：17 号图槽 35/43 的 UV V 朝向（旧已验收对照）；其它槽 UV 不变；重新生成/重导/材质槽/关卡/碰撞回归；截图。
- 盲区：本卡只修这两个旧 NO_V_FLIP 材质的 V 朝向，不重新论证全部 105 槽的 V 约定；不分析旧 OBJ 导入器为何产生该净效果；
  不修改 alpha/masked（已按旧修复意图与材质 flag 保留）；不覆盖其它 71 图/19 号图、角色或玩法；用户看到的这一处若仍不对，
  需带具体 render/crop 继续。

## 止损

若只翻转 35/43 后仍看到同一处贴图错位，先确认：该对象是否确实用 35/43（材质槽）、旧/新同坐标 UV 是否已 same、是否只是 alpha/masked
或贴图资产方向；同一原因两轮无新证据就写卡点报告，不再扩大翻其它槽。

## 交接

- 完成后写 NEXT-SESSION 第 523 节，`py Tools/handoff.py --spec Saved/scratch/handoff.json`；门禁同上。

## 结果（≤5 行）

- 定位：`stm_material_043` = 槽 43 `jp_light00_TIF`；同坐标旧 `SM_LZ_JP_LIGHT00` UV 全部 = `1 - 新 UV`；同类槽 35
  `n_grass_002` 的旧 `SM_LZ_N_GRASS_002` 也全部 `old=1-new`；普通 `jp_roof02` 新=旧。旧 `NO_V_FLIP` 的最终 UE
  净效果在新 glTF 链路丢失，用户看到的是 V 翻了的灯笼/草贴图。
- 修复：`replica_map_convert.LEGACY_UV_V_FLIP_SLOTS={35,43}`，只把这两桶的 UV V 写成 `1-v`；重新生成 106 glTF；
  converter ledger `4ebf4a63…`；`replica_map_verify.EXPECTED_LEDGER_SHA256` 更新；reimport 只重导 2 桶
  （`REIMPORT_PENDING_BEFORE: 2` / `REIMPORT_VERIFY: PASS`）；材质绑定 `SLOTS_OK: 105/105 / MATERIAL_BIND: PASS`。
- 对照：修复后 `SM_LZ_N_GRASS_002` 119/119、`SM_LZ_JP_LIGHT00` 2009/2009 同坐标 UV `same`（vflip=0），桶 0 未变；
  import verify `UV_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS`（ledger `10e9290a…`），level manifest 仍 `f9267756…`、
  287 actor；collision PASS；截图 `ReplicaMap17_scatter_plaza.png` 等（`*_uvfix_before.png` 保留修复前）。
