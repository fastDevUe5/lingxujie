# 任务卡：LXJ-475（map_rebuild · 17 号图 EFFECT 标志：关闭摆件/散布植被投影）

> owner：`owner 2026-12-16 看完阴影临时对比后说“有改吗？改了我再看是否还有问题”`；执行级别：`L2 核心`。
> 状态：`done`（2026-12-16 完成）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`245c9f0`（LXJ-474 交接指针）。
> 结论：客户端 `GXOBJECT_CREATE_TYPE_EFFECT (0x2)` → `EnableAsEffect()` → `DisableSendShadow()`；116/121 摆件 + 4/4 散布
> 都带 0x2，当前 UE 里全部投影（门楼一带有大片树影）。本卡只改 `CastShadow`，不改几何/贴图/灯光/材质。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-OBJECTS-17.md` / `Docs/MAP-SCATTER-17.md` / NEXT-SESSION。

## 唯一目标

把客户端 flags 的 `EFFECT (0x2)` 的**已证可见部分**在 UE 里做出来：这些对象**不发送投影**（`CastShadow=false`），仍保留接收投影。

- 客户端证据：`GX_OBJECT` 第 13 token 以 `%x` 读入 `dwFlag`（`4DYUCHIGXEXECUTIVE__executive.cpp` LoadMapScript），
  `CoGXObject::Init` 在 `dwFlag & GXOBJECT_CREATE_TYPE_EFFECT (0x2)` 时调 `EnableAsEffect()`
  （`4DYUCHIGXEXECUTIVE__GXObject.cpp:342`）；`EnableAsEffect()` = `EnableSelfIllumin(); DisablePick(); DisableSendShadow(); SetZOrder(9)`
  （`GXObject.cpp:340-348`）。`RENDER_TYPE_SEND_SHADOW` 是发送投影；`RECV_SHADOW` 仍保留。
- 统计：121 摆件里 **116 行**带 0x2（112×`1000006` + 4×`1000002`）→ 不投影；**5 行 flags=0**（line 23/55 竹、line 105/106 草、
  line 125 竹）不带 0x2 → 保留投影。4/4 个 `Map_17_*` 散布行都带 0x2 → 不投影。
- `EnableSelfIllumin`：代码只把 `d3dmtl.Emissive = d3dmtl.Diffuse`；主渲染路径 `PLMeshObject.cpp:384` 的 `SetMaterial` 是注释掉的，
  主路径没有上传 `d3dmtl` → 自发光没有可验证的画面效果，本卡**不改** shading/emissive；`DisablePick`/`SetZOrder(9)` 对静态画面无影响，
  也不在本卡（记录为盲区）。`RENDER_TYPE_RECV_SHADOW` 不变，所以保留 receive shadow。
- 实现：
  - `replica_map_objects.parse_placements` 记录字段 `cast_shadow = not bool(flags & 0x2)`；
    `plan.counts` 加 `cast_shadow_off_rows`/`cast_shadow_on_rows`；`mode_verify_inputs` 打印
    `SHADOW_OFF_ROWS: 116 / SHADOW_ON_ROWS: 5`。
  - `replica_map_objects.mode_build` 对每个 actor 的 `StaticMeshComponent.set_editor_property("cast_shadow", row["cast_shadow"])`；
    `verify_placements` 读回并比对（`SHADOW_MISMATCH: 0`），actor manifest 行加 `cast_shadow`（ledger SHA 会变）。
  - `replica_map_scatter` 的 4 个 actor 全带 0x2：actor 计划加 `cast_shadow: false`，build 设 `cast_shadow=false`，verify 读回；
    日志 `SCATTER_SHADOW_OFF: 4 / SHADOW_MISMATCH: 0`；plan/ledger SHA 会变。
  - 不做：2 个 smoke CHR（flags `1000002`，带 0x2）本卡不改（FX 卡是半透明材质，另有 FX 卡；需要时另开卡）；
    不改 5 个非 EFFECT 摆件；不改 self-illum/pick/zorder；不改 106 mesh、灯光、FX、scatter 几何/材质。
- 验收：objects/scatter 的 plan 新 SHA、build/verify PASS；`LEVEL_MANIFEST_SHA256` 预计仍为 `8e343a2d…`（cast_shadow 不在
  level manifest 里，LXJ-474 后的临时测试已证明：关/开 125 个 actor 后 level verify 仍 `8e343a2d…`）；关卡仍 286；
  `LIGHTING_VERIFY / FX_VERIFY / LEVEL_REOPEN` 全 PASS；截图（关投影后的 plaza/gate/street/aerial）与默认机位还原。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 516 节、`Docs/MAP-OBJECTS-17.md` §3/§8、`Docs/MAP-SCATTER-17.md` §8。
- `Tools/replica_map_objects.py`（`parse_placements`、`build_plan`、`verify_placements`、`mode_build`、`mode_verify`）、
  `Tools/replica_map_scatter.py`（`analyze_model`、`build_plan`、`verify_placements`、`mode_build`、`mode_verify_ue`）。
- 客户端只读：`4DYUCHIGXEXECUTIVE__GXObject.cpp.txt:340-348` 与 `:390`（APPLY_HFIELD）、
  `4DYUCHIGX_RENDER__PLMeshObject.cpp.txt:352/384`。

## 允许修改

- `Tools/replica_map_objects.py`、`Tools/replica_map_scatter.py`。
- `Docs/MAP-OBJECTS-17.md`、`Docs/MAP-SCATTER-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`、
  `Docs/tasks/LXJ-475-effect-shadow-17.md`。
- 本地不入 git：`Saved/ReplicaMapObjects/17/**`、`Saved/ReplicaMapScatter/17/**`、`Saved/Screenshots/**`、
  `/Game/Maps/L_ReplicaMap17.umap`（只改 121+4 个 actor 的 CastShadow 属性；不新增资产）。

## 禁止

- 不改几何/顶点/UV/法线/材质/贴图/灯光/FX/106 mesh；不新建资产；不重建关卡；不关/重启 GUI 编辑器。
- 不把 5 个 `flags=0` 摆件的投影关掉；不把 self-illum/pick/zorder 当成已实现；不处理 2 个 smoke（另记）。
- 不强行抬高 line 23/125 两丛竹（LXJ-474 已定按客户端保持沉没，等 owner 决定）；不恢复旧 -15/-20 cm 下沉。
- 不使用 `RunGame.ps1`；不做 collision/PlayerStart/PIE。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 改 `replica_map_objects.py`：`cast_shadow = not bool(flags & 0x2)`；plan/counts/日志；build 设置；
   verify_placements 读回（`component.get_editor_property("cast_shadow")`），actor manifest 行与问题计数。
3. 改 `replica_map_scatter.py`：actor 计划 `cast_shadow`（从 4 行 flags 算，全 False）；build 设置；verify 读回。
4. 数据侧：objects `--verify-inputs`（`SHADOW_OFF_ROWS: 116 / SHADOW_ON_ROWS: 5`）→ `--convert` → `--verify`；
   scatter `--verify-inputs/--convert/--verify`（`SHADOW_OFF: 4`）。
5. 编辑器：objects `{"mode":"build"}`（重摆 121 个 actor，CastShadow 按计划）→ `{"mode":"verify"}` 两次；
   scatter `{"mode":"build"}`（重摆 4 个）→ `{"mode":"verify"}` 两次。期望 `OBJECTS_VERIFY: PASS` / `SCATTER_VERIFY: PASS`、
   `RERUN_CHANGED: 0`、`SHADOW_MISMATCH: 0`、关卡 286。
6. 回归：`replica_map_verify.py level`（`LEVEL_MANIFEST_SHA256` 应仍 `8e343a2d…`、`LEVEL_REOPEN: PASS`）、lighting、fx、
   `audit_data.py`、`preflight.py`、`log_scan.sh`、`audit_tooling.sh`、`harvest_skill.py --check`。
7. 截图：先复制当前（有投影）`ReplicaMap17_scatter_{plaza,gate,aerial}.png` 与 `ReplicaMap17_objects_street.png` 为
   `*_before_effect.png`；改后同机位重拍；确认门楼/街道的大片树影消失而建筑/墙影保留；结束停默认机位。
8. 文档/retro/交接：更新 MAP-OBJECTS §3/§8、MAP-SCATTER §8、SKILL、DATA-MAP；L044 补 EFFECT 0x2 与 shadow 判定；
   `handoff.py`（新节 517）。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# ... MATERIALS: 21 / APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9 / SHADOW_OFF_ROWS: 116 / SHADOW_ON_ROWS: 5 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# CONVERT: PASS（新 PLAN_SHA256 记录到文档）
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode build
# OBJECTS_REMOVED: 121 / OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286 / OBJECTS_BUILD: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode verify
# SHADOW_MISMATCH: 0 / OBJECT_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS
py Tools\replica_map_scatter.py --verify-inputs
# SHADOW_OFF: 4 / INPUTS: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py   # mode build
# SCATTER_SHADOW_OFF: 4 / SHADOW_MISMATCH: 0 / SCATTER_ACTORS: 4 / LEVEL_TOTAL_ACTORS: 286 / SCATTER_BUILD: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_scatter.py   # mode verify
# SHADOW_MISMATCH: 0 / SCATTER_VERIFY: PASS
'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_PROPS: 121 / LEVEL_SCATTER: 4 / LEVEL_MANIFEST_SHA256: 8e343a2d… / LEVEL_REOPEN: PASS
py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools/harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：客户端 flags 0x2→EFFECT→DisableSendShadow 的代码证据；121 摆件中 116 个 / 4 个散布 actor 的 CastShadow 写入/读回；
  5 个 flags=0 摆件保留投影；关投影前后同机位截图；关卡/灯光/FX/level verify 回归。
- 盲区：`EnableSelfIllumin` 的 Emissive 在主渲染路径未上传（SetMaterial 注释），未能验证是否真的无画面效果；`zorder 9`/pick 未实现；
  2 个 smoke CHR（带 0x2）不在本卡；line 23/125 两丛竹仍沉没、旧 -15/-20 下沉未恢复；树皮单面/双面与 TIF 边缘差异仍未处理；
  未与原客户端逐像素/逐帧对比，不做 collision/PIE。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。

## 结果（≤5 行）

- 实现：`cast_shadow = not bool(flags & 0x2)` 写进 props/scatter plan；116/121 摆件关投影、5 个 flags=0 摆件保留；4/4 散布关投影；
  build 设置 + verify 读回 `SHADOW_MISMATCH: 0`；`SHADOW_OFF_ROWS: 116 / SHADOW_ON_ROWS: 5`、`SHADOW_OFF: 4 / SHADOW_ON: 0`。
- 验证：`OBJECTS_VERIFY: PASS`（plan SHA `9e263ab0…`、ledger `c4b23971…`、RERUN_CHANGED 0）；
  `SCATTER_VERIFY: PASS`（plan SHA `1ad0e385…`、ledger `9333ae12…`、RERUN_CHANGED 0）；`LEVEL_REOPEN / LIGHTING_VERIFY / FX_VERIFY` PASS；
  `LEVEL_MANIFEST_SHA256` 仍 `8e343a2d…`；关卡 286。
- 截图：`ReplicaMap17_scatter_{plaza,gate,aerial}.png` 与 `ReplicaMap17_objects_street.png` 重拍，`*_before_effect.png` 保留有投影版本；
  门楼/街道大片树影消失（建筑/墙影保留）；相机已还原。
- 盲区：EFFECT 的 self-illum（主渲染路径 `SetMaterial` 注释、Emissive 未上传）/pick/zorder 9 未实现；2 个 smoke（带 0x2）未改；
  line 23/125 两丛竹仍沉没、旧 -15/-20 下沉未恢复；未与原客户端逐帧对比投影。完整证据见 NEXT-SESSION 第 517 节。
