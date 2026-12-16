# 任务卡：LXJ-483（map_rebuild · 全部客户端 TIF 材质的贴图身份 + UV V 统一修正）

> owner：`owner 2026-12-16 “ok, 请继续彻底了解”`（LXJ-482 查出的 TIF 真相后，完成同一类材质的修正）。
> 执行级别：`L1 定点修复`；scope：`map_rebuild`；工程基线：`2632bb0`（LXJ-481）/ `f8fc92c`（交接指针）。
> 状态：`done`（2026-12-16）
> 结论来源：`Docs/MAP-TEXTURE-V-TRUTH-17.md`（LXJ-482）。固定客户端 `SS3DRendererForMuk.dll`
> 的 `CTextureManager::AddTexture` 对 `.tif/.TIF` 走 TIF 分支（无 DDS 回退），`0x6400ba70` 把 TIF 行序翻转；
> 固定 STM 有 **14 个 `.tif` 材质槽**（25/28/35/40/43/44/46/69/89/92/96/101/103/104；1 个 `test4` 未解析）。
> 新管线此前按 `dds > tif > tga` 选贴图，且只把 LXJ-481 的 35/43 翻 V：10 个 TIF+raw 仍错；35 因实际绑 DDS 被
> 翻错；69 绑 DDS+raw 当前对。修正：**客户端 `.tif` 材质必须绑 TIF，并对这 14 个槽（13 个有贴图）统一 V=1-raw。**

## 唯一目标

让所有 STM 材质名以 `.tif` 结尾的槽，在 UE 里用**客户端同一条 TIF 贴图**、**V=1-raw**，以匹配固定 CN2025 客户端；
不改其它 91 个 `.tga` 槽的贴图/UV，不改几何/碰撞/灯光/角色。

- `Tools/replica_map_materials.py`：`resolve_texture` 对 STM 材质名扩展 `.tif` 时只能选 TIF 资产（无 TIF 则 unresolved）；
  `.tga` 等仍按既有候选规则。更新 plan 的 rule 文案；不改变 95 个 MIC、13 个 TIF resolved、1 unresolved 的计数。
- `Tools/replica_map_convert.py`：不再用旧的 `{35,43}` 列表，改为**客户端材质名 `.tif` 的全部槽**（14 个）对 glTF UV
  写 `V=1-v`；其它 91 个槽保持 raw。ledger 契约文案更新。
- 重新生成 glTF：当前 35/43 已翻，新增 25/28/40/44/46/69/89/92/96/101/103/104 共 12 个桶变化；更新
  `replica_map_verify.EXPECTED_LEDGER_SHA256`。
- 重新导入变化的 12 个桶；重建材质 MIC：35 `n_grass_002`、69 `store_11` 的 BaseTex 从 DDS 改回 TIF（若 masked 变化同步 parent）；
  其它材质不改。重导后网格材质槽重绑并 verify。
- 验证：
  - 14 个 `.tif` 槽的材质 BaseTex = `/Game/Replica/Textures/Map/<stem>__tif`（96 为 `MI_unresolved`）；
  - 14 个 `.tif` 槽的 UE UV = 1-raw（`replica_map_verify` 对 glTF 全 0；对照旧已验收网格：25/28/40/44/46/89/92/101/103/104
    从 same 变为 vflip；35/43 仍 same；69 从 same 变 vflip；这些变化在代码证据下是**客户端正确**，不是回退）；
  - material/import/level/collision 全 PASS；最终仍 287 actor；level manifest 不变；旧验收对照的 10 个 TIF 槽由
    same 变 vflip、35/43 same、69/96 变 vflip（按固定客户端正确，不是回归）。
  - 截图/模型证据：默认机位、灯近景、草地；客户端的 TIF 翻转与 TIF 绑定是决定性证据。

## 允许修改

- `Tools/replica_map_materials.py`、`Tools/replica_map_convert.py`、`Tools/replica_map_verify.py`（只改上述规则/expected ledger）。
- `Docs/MAP-TEXTURE-V-TRUTH-17.md`（新报告）、`MAP-MATERIALS-17.md`、`MAP-REBUILD-17.md`、`MAP-IMPORT-17.md`、
  `MAP-LIGHTING-17.md`、`MAP-COLLISION-17.md`、`SKILL-MAP-RECON.md`、`DATA-MAP.md`、`NEXT-SESSION.md`、`workflow/current.json`、
  `workflow/lessons.json`/`WORKFLOW-CORE.md`、任务卡（LXJ-481 注记、LXJ-482/483）。
- 本地不入 git：`Saved/ReplicaMap/17/**`、`Saved/ReplicaMapImport/17/**`、`Saved/ReplicaMapMaterials/17/**`、截图、`.umap`。

## 禁止

- 不翻 91 个 `.tga` 槽的 UV；不改材质 parent 之外的其它属性/alpha 规则（除 35/69 因 TIF 贴图身份变化必须更新）。
- 不用旧已验收主图当客户端真相；不再只修 `jp_light00` 一槽；不改角色/碰撞/灯光/PlayerStart/其它图。
- 不跑 RunGame；不关/重启编辑器；不改窗口/相机默认；材质只更新 2 个 MIC。

## 执行步骤

1. 写卡 + current in_progress + preflight；读/保留 LXJ-482 的固定 DLL 证据。
2. 改 material 解析 + converter TIF 全槽规则；`--verify-inputs`/`--plan`/`--bake`；记录 plan 计数与 35/69 新 BaseTex。
3. `replica_map_convert --convert/--verify`；更新 expected ledger；记录新 SHA。
4. `replica_map_import` reimport 12 个变化桶；second verify。
5. 材质 `{"mode":"build"}`（in-editor，仅 2 个 MIC 变化）→ `{"mode":"verify"}`；确认 14 个 TIF 槽 BaseTex/UV。
6. collision build/verify、level verify（287）、截图（默认、灯、草）；reset_view。
7. 文档/lesson；门禁；交接节 524。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_materials.py --verify-inputs
# 14 TIF slots ... (13 resolved TIF, test4 unresolved) / 95 resolved unique / 1 missing
py Tools\replica_map_materials.py --plan
# 35 n_grass_002 -> n_grass_002__tif; 69 store_11 -> store_11__tif
py Tools\replica_map_convert.py --convert
# STM_* same counters / CONVERT: PASS; new ledger SHA
py Tools\replica_map_convert.py --verify
# MAP_CONVERT_VERIFY: PASS
# update replica_map_verify.EXPECTED_LEDGER_SHA256 and data verify
'{"mode":"reimport","limit":12}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_import.py
# REIMPORT_PENDING_BEFORE: 12 / RUN: 12 / PASS
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# second: RERUN_CHANGED: 0 / UV_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS
'{"mode":"build"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_materials.py
# MATERIAL_BIND_BUILD: PASS (MIC updates 2)
'{"mode":"verify"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_materials.py
# MESHES: 105 / SLOTS_OK: 105/105 / MIC_TEX_MISMATCH: 0 / MATERIAL_BIND: PASS
# Level/collision:
#   uepy Tools/replica_map_collision.py -> COLLISION_ASSETS: 107 / LEVEL_ACTORS: 287 / COLLISION_BUILD: PASS
#   verify level -> LEVEL_ACTORS: 287 / LEVEL_PLAYERSTART: 1 / LEVEL_REOPEN: PASS
py Tools\audit_data.py; py Tools\harvest_skill.py --check; py Tools\retro.py check
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：固定客户端 TIF 分支（客户端 TIF 材质身份 + V 翻转）；14 个 TIF 槽的材质/UV；35/69 贴图身份；回归。
- 盲区：固定客户端 `CreateTexture` 之后的 D3D 上传未逐行反编译（TIF 行翻转后是否有二次翻转未直接证明；旧已验收/客户端
  行为与翻转代码一致）；alpha `TEX_FLAG_ALPHA_OPASITY` 的渲染状态未完全重证；其它 91 个 `.tga` 槽的客户端 DDS/TGA 身份
  和 V 方向未逐槽验证；没有客户端同机位参考帧。上述写入报告，不冒充已验证。

## 止损

若 material build 或 reimport 后 14 个 TIF 槽仍不能全部 BaseTex=TIF / UV=1-raw，或 MIC 资产数/287 actor 变化，立即停下写卡点；
同一路径连续两次无新证据就报告，不扩大翻其它槽。

## 交接

- 写 `NEXT-SESSION` 第 524 节；`py Tools/handoff.py --spec Saved/scratch/handoff.json`；门禁同上。

## 结果（≤5 行）

- 真相：固定 CN2025 `SS3DRendererForMuk.dll` `AddTexture` 对 `.tif` 走 TIF 分支（无 DDS 回退），`0x6400ba70`
  翻行；UE 未翻转 TIF 必须 `V=1-raw`。固定图 14 个 TIF 槽（13 resolved + `test4` 96 unresolved）。
- 修正：`replica_map_materials` 对 STM `.tif` 强制 TIF（`.tga` 仍 dds>tga）；`replica_map_convert` 对全部
  `.tif` 槽写 1-raw；35/69 的 MIC BaseTex 由 DDS 改回 TIF；其它 91 个 `.tga` 槽 UV/贴图未动。
- 验证：material plan `RESOLVED: 104 / MISSING: 1 / MASKED: 10`、plan SHA `fcb5fb7d…`、`MATERIAL_PLAN_VERIFY: PASS`；
  converter ledger `1b03013c…`；reimport 12/106（`REIMPORT_RUN: 12 / PASS`）；import verify `UV_MISMATCH: 0` /
  `MAP_IMPORT_VERIFY: PASS`（ledger `d50548bd…`）；仅修 2 MIC、`MATERIAL_BIND: PASS`；collision `107`、`287 actor`、
  level manifest `f9267756…`、`LEVEL_REOPEN: PASS`；相机已还原默认。
- 证据/盲区：客户端代码见 `Docs/MAP-TEXTURE-V-TRUTH-17.md`（`75d65e76…`）；alpha `TEX_FLAG_ALPHA_OPASITY` 的
  固定渲染状态、TIF 后 D3D 上传二次翻转、其它 91 个 `.tga` 槽/无客户端参考帧仍是未证盲区，不冒充“全 105 槽彻底”。
