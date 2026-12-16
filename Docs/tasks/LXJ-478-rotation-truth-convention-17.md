# 任务卡：LXJ-478（map_rebuild · 摆件朝向真相：MOD X 取反 vs STM/scatter Z 取反，actor yaw = client axis+angle + 180）

> owner：`owner 2026-12-16 说“那你要把这个问题搞明白到底真相是什么”`；执行级别：`L2 核心`。
> 状态：`done`（2026-12-16 完成）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`9ae692f`（LXJ-477 交接指针）。
> 结论（先写在这里）：**客户端 actor 旋转确实是 axis+angle，不是四元数**（`(0,1,0,0)`=恒等；两行草 52.14°/56.72°）；
> 但我们的 **MOD 摆件导出用 X 取反**（`glTF=(-X,Y,Z)`），而 **STM/terrain/scatter 用 Z 取反**（`glTF=(X,Y,-Z)`）：
> 两者在 UE 里差 **180° yaw**（`UE=(x,z,y)` 导入后：MOD 局部 `(-X,Z,Y)` = yaw180 的 `(X,-Z,Y)`）。
> 所以正确换算是 **actor yaw = client axis+angle + 180°**。旧 `place_objects` 把字段当四元数算 `(0,1,0,0)→180°`，
> 对 119 个零角度行**巧合正确**，但那不是真相；两行非零角度草旧值 95.40°/90.58° 是错的，应为 232.14°/236.72°。
> 结果最多 5 行 + NEXT-SESSION 节号；完整推导/证据写 `Docs/MAP-OBJECTS-17.md`。

## 唯一目标

把 121 个摆件的 yaw 改成**唯一正确**的换算并写清真相：

- **正确公式**（保留现有 X 取反的 10 个 MOD 导出，不重导网格）：
  `UE actor yaw = degrees(client rotation_4[3]) + 180°`（mod 360）；119 个 `(0,1,0,0)` → 180°；
  两行 `Basic_Grass_02` line 30/31 → 232.1392° / 236.7228°。
- 研究区证据（只读）：
  1. `GX_OBJECT` loader 读 4 个 float 为 axis+angle，`GXOSetDirection`→`CoGXObject::SetDirection`
     （`GXObject.cpp:586`）用 `cosf(fRad)`/`sinf(fRad)` 建 Rodrigues；`(0,1,0,0)` 恒等。不是四元数。
  2. STM/terrain 坐标契约：`glTF=(clientX, clientHeight, -clientZ)`，UE 导入 `(x,z,y)` → UE `(clientX, -clientZ, clientHeight)`
     （`MAP-REBUILD-17.md`、`MAP-IMPORT-17.md`）。
  3. Scatter：`glTF=(clientX, clientY, -clientZ)`（`replica_map_scatter.py:570`、`MAP-SCATTER-17.md`）——与 STM/terrain 一致。
  4. MOD 摆件导出：`export_mod_gltf.convert_position` = `(-clientX, clientY-base, clientZ)`（`:325-331`），UE 导入后
     局部 `(-X, Z, Y)` = UE yaw180 作用于 `(X,-Z,Y)` → 必须给 actor 再 +180°。
- **旧“四元数 yaw 180”作废**：`place_objects._object_rotation` 把 `(0,1,0,0)` 当 quat 归一化得到 180，对 119 行数值巧合正确；
  `rotation_4=(0,1,0,0.91/0.99)` 当成非单位 quat 归一化得到 95.40/90.58，是错误口径。LXJ-477 的旧值要由本卡修正两行草，
  119 行竹/树/灌木/草保持 180°（视觉不变，owner 已经确认竹子翻 180 后正确）。
- 为什么不再改 exporter：把 MOD 导出也改成 Z 取反（与 STM/scatter 一致）时 actor yaw=client angle 即可；
  但那样要重导/重导 10 个 mesh（几何/法线/绕序/哈希全变）并重新验证，且与旧验收几何不再逐项相等。
  当前 X 取反 + actor yaw+180 与 Z 取反 + yaw 在同一坐标系下**数学等价**（见下证明），所以选最小改动。
- 实现：`replica_map_objects` 增加 `PROP_MIRROR_YAW_DEG=180.0`；`rotation yaw=(degrees(angle)+180)%360`；
  不再调用 `old_quaternion_yaw`（保留/删除都行，但 plan 不再出现“quaternion old accepted”）；`research_yaw_deg=degrees(angle)`；
  `mirror_compensation_deg=180`；`rotation_rule="client axis+angle + 180 (MOD X mirror vs STM/scatter Z negation)"`；
  `build_plan`/`mode_verify_inputs` 日志 `ROTATION_RULE / YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 /
  MIRROR_COMPENSATION_ROWS: 121`；`rotation_contract` 写清推导与代码行。
- 独立证明（数据/几何，不靠观感）：写一个临时脚本读一个 MOD 的 glTF 顶点：对同一顶点比较
  (a) 当前 X 取反导出 + actor yaw(θ+180) 与 (b) Z 取反约定 + actor yaw(θ) 的 UE 世界坐标，应逐点相等
  （`Saved/scratch/rotation_convention_proof.py`，输出 max error < 1e-5）；θ 取 0、0.91、0.99 都验证。
- 不改：z/offset/sink（LXJ-476）、cast_shadow（LXJ-475）、几何/材质/贴图/灯光/FX/scatter/106 mesh；不重导 glTF。
- 验收：plan SHA 新值；`OBJECTS_BUILD/VERIFY` PASS（两行草 rotation 读回 232.1392/236.7228；其余 119 行仍 180）；
  关卡 286；`LEVEL_MANIFEST_SHA256` 新值；lighting/fx/scatter PASS；截图默认/门楼/街道/空中 + line 125 同机位（119 行视觉不变）；
  门禁全绿；交接节 520。

## 先读

- `Docs/NEXT-SESSION.md` 第 519 节、`Docs/MAP-OBJECTS-17.md` §3/§8、`Docs/MAP-REBUILD-17.md` 坐标契约、
  `Docs/MAP-IMPORT-17.md` 导入轴矩阵、`Docs/MAP-SCATTER-17.md` glTF 契约。
- `Tools/replica_map_objects.py`（`parse_placements`、`old_quaternion_yaw`、`build_plan`、`mode_verify_inputs`）、
  `Tools/export_mod_gltf.py:325-331`（X 取反）、`Tools/replica_map_scatter.py:570`（Z 取反）。
- 客户端：`4DYUCHIGXEXECUTIVE__executive.cpp:688`（GXOSetDirection）、`4DYUCHIGXEXECUTIVE__GXObject.cpp:586-612`（SetDirection）。

## 允许修改

- `Tools/replica_map_objects.py`（仅 yaw 计算/字段/日志）。
- `Docs/MAP-OBJECTS-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`、
  `Docs/tasks/LXJ-478-rotation-truth-convention-17.md`。
- 本地不入 git：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/**`、`Saved/scratch/rotation_convention_proof.py`、
  `/Game/Maps/L_ReplicaMap17.umap`（只重摆 121 actor，其中仅两行草 rotation 变）。

## 禁止

- 不重导/不改 glTF 几何；不改 X 取反 exporter（本卡保留最小改动）；不改 z/cast_shadow/材质/灯光/FX/scatter。
- 不把“旧四元数 yaw 180”继续写成真相；不要在文档里保留“客户端用四元数”的错误结论。
- 不再用 `old_quaternion_yaw` 给两行草 95.40/90.58；不改研究区 `rotation_4` 原始值。
- 不做 collision/PlayerStart/PIE；不关/重启编辑器；不跑 RunGame。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 写 `Saved/scratch/rotation_convention_proof.py` 并跑：证明 (X 取反 + θ+180) ≡ (Z 取反 + θ)（三个 θ）。
3. 改 `replica_map_objects.py`：`rotation yaw=(degrees(angle)+180)%360`；字段/contract/日志；去掉 quaternion 规则。
4. 数据侧 `--verify-inputs`（`ROTATION_RULE: client axis+angle + 180`、`YAW_180_ROWS: 119`、`YAW_OTHER_ROWS: 2`）/
   `--convert`/`--verify`。
5. 编辑器 `{"mode":"build"}` 两次 → `{"mode":"verify"}` 两次；期望 `OBJECTS_VERIFY: PASS`、`RERUN_CHANGED: 0`。
6. 回归 level/lighting/fx/scatter；门禁 audit_data/harvest/retro/log_scan/audit_tooling/preflight。
7. 截图：默认/门楼/街道/空中重拍（对比 `*_before_yaw.png`；119 行视觉应不变）；line 125 同机位；最后默认机位。
8. 文档/lesson：MAP-OBJECTS §3 写真相公式与 4 条代码证据、§8 更新冲突已解、§9/§10；SKILL/DATA-MAP；
   L047 改写为“X 取反 vs Z 取反 + actor yaw θ+180”；交接节 520。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Saved\scratch\rotation_convention_proof.py
# ROTATION_CONVENTION_PROOF: PASS / max_error_cm < 1e-5 / theta=0,0.91,0.99
py Tools\replica_map_objects.py --verify-inputs
# ... ROTATION_RULE: client axis+angle + 180 (MOD X mirror vs STM/scatter Z negation) / YAW_180_ROWS: 119 / YAW_OTHER_ROWS: 2 / MIRROR_COMPENSATION_ROWS: 121 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# CONVERT: PASS（新 PLAN_SHA256 记录到文档）
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode build
# PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286 / OBJECTS_BUILD: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode verify
# OBJECTS_VERIFY: PASS / RERUN_CHANGED: 0
'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_PROPS: 121 / LEVEL_MANIFEST_SHA256: <新值> / LEVEL_REOPEN: PASS
py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools/harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：客户端 axis+angle 代码、STM/terrain/scatter Z 取反契约、MOD X 取反导出、UE 导入 (x,z,y) 规则；
  θ+180 的代数与数值证明；121 行 yaw（两行草修正、119 行不变）；build/verify/关卡/灯光/FX/scatter 回归；截图。
- 盲区：本卡不重导 MOD 网格、不修 exporter；若以后把 MOD 导出统一成 Z 取反，actor yaw 要改回 client axis+angle
  并重导/重验 10 个 mesh。旧验收的 119 行 180° 是巧合正确、两行草在旧验收里就是错的（本卡修正）。
  X 镜像的“客户端补偿”说法不再作为依据；2 个 smoke、self-illum/pick/zorder、collision/PIE 仍未做。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。

## 结果（≤5 行）

- 真相已证：客户端 actor 旋转是 **axis+angle**（`GXObject.cpp:586`；`(0,1,0,0)`=恒等）；**180° 不是四元数**，而是
  MOD 导出 `glTF=(-x,y,z)`（X 取反）与 STM/terrain/scatter `glTF=(x,y,-z)`（Z 取反）在 UE `(x,z,y)` 导入后差的 180°。
  `rotation_convention_proof.py`：48,594 顶点 × θ=0/0.91/0.99，`max_error=1.1e-13 cm`。
- 落地：actor yaw = client angle + 180；119 行保持 180°（竹林视觉不变）；两行 `Basic_Grass_02` 从旧四元数 95.40/90.58°
  改为 **232.1392°/236.7228°**；`research_yaw_deg`=client angle，`mirror_compensation_deg=180`；旧四元数解释作废并修正文档。
- 验证：plan SHA `8b07cdd79b453dc088c1c690ef0261c975ec2b690bc64209c6c7a73ae552f808`；`OBJECTS_BUILD/VERIFY: PASS`
  （RERUN 0，ledger `a95bd8b7…` / `1876277b…`）；`LEVEL_PROPS: 121 / LEVEL_MANIFEST_SHA256: 9ad402f6… / LEVEL_REOPEN: PASS`；
  lighting/fx/scatter PASS；门禁 audit_data/harvest/retro/log_scan/audit_tooling/preflight 全绿。
- 结论：**当前 X 取反导出 + actor yaw(client+180) 与 STM/scatter 的 Z 取反约定 + actor yaw(client) 数学等价**；若以后把 MOD
  exporter 统一为 Z 取反，需把 actor yaw 改回 client angle 并重导/重验 10 个 mesh（本卡未做，保留最小改动）。
  证据见 NEXT-SESSION 第 520 节；截图 `ReplicaMap17_scatter_{plaza,gate,aerial}.png`、`objects_street.png`、`bamboo_line125_after.png` 重拍。
