# 任务卡：LXJ-477（map_rebuild · 摆件朝向恢复旧已验收：rotation_4 按四元数，yaw 180）

> owner：`owner 2026-12-16 说“还有这组竹子的朝向不对，感觉反的”`；执行级别：`L2 核心`。
> 状态：`done`（2026-12-16 完成）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`4a7a1fc`（LXJ-476 交接指针）。
> 线索/原因：旧已验收 `place_objects._object_rotation()` 把 `rotation_4` 当**四元数**（第 259 节表：朝向 yaw 180°，
> `(0,1,0,0)` = 180° about Y），人工已确认；新管线 LXJ-470 按研究区“axis+radians”改成 `yaw=degrees(angle)` → 119 行 yaw 0
> （所有竹子 rotation_4=(0,1,0,0) → 0°），owner 看到竹子“反的”。这与 LXJ-476 的 z 情况同类：**旧验收/人眼观感优先，
> 研究字段保留可切回**。结果最多 5 行 + NEXT-SESSION 节号；完整证据写 `Docs/MAP-OBJECTS-17.md`。

## 唯一目标

把 121 个摆件的 actor yaw 恢复为**旧已验收四元数规则**：

- `_object_rotation`（旧 `Tools/place_objects.py:517`）：`rotation_4` 按客户端四元数 `(x,y,z,w)` 归一化 → basis 转换
  `Qx * q * Qx⁻¹`（Qx = +90° about X）→ UE rotator 的 yaw；结果：`(0,1,0,0)` → **yaw 180°**（119 行），
  两行 `Basic_Grass_02` line 30/31 `(0,1,0,0.91/0.99)` → 归一化后 yaw **95.40° / 90.58°**。
- 现状（LXJ-476）：`rotation = [0,0,degrees(angle)]` → 119 行 yaw 0、两行草 52.14°/56.72°；所有竹子 0°，owner 说反了。
- 研究区固定 Executive 的 `GXOSetDirection` 反编译结论是 axis+angle（角度=第 4 个 float，0 → 恒等）；与旧验收冲突。
  本卡按 owner 观感/旧验收恢复四元数规则；plan 保留 `rotation_4` 与新增 `research_yaw_deg` 作为研究字段，若以后要严格按
  客户端源码可切回（但那会让竹子再次变成 0°）。
- 实现：`replica_map_objects.parse_placements` 增加 `old_quaternion_yaw(rotation_4)`（完整 basis 转换，输出 UE yaw）；
  `rotation` 用旧 yaw；`rotation_rule`/`research_yaw_deg` 记录；`build_plan` 的 `rotation_contract` 改为旧验收规则；
  `mode_verify_inputs` 打印 `ROTATION_RULE: quaternion old accepted / YAW_180_ROWS: 119 / RESEARCH_YAW_DIFF_ROWS: 121`。
- 不改：z 规则（LXJ-476）、cast_shadow（LXJ-475）、材质/贴图/几何/x/y 位置；不重导 glTF；不新建资产。
- 验收：props `--verify-inputs`/`--convert`/`--verify`；`{"mode":"build"}` 两次 + `verify` 两次（actor rotation 读回按 mod 360 比对）；
  关卡仍 286；`LEVEL_MANIFEST_SHA256` 新值；lighting/fx/scatter verify PASS；line 125 竹同机位截图（翻 180 前后）+ 默认机位；
  相机还原；门禁全绿；交接节 519。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 518 节；`Docs/MAP-OBJECTS-17.md` §3/§8。
- `Tools/replica_map_objects.py`（`parse_placements`、`build_plan`、`mode_verify_inputs`、`verify_placements`）。
- 旧：`Tools/place_objects.py:517-547`（`_object_rotation`）、`:70-80`（PROP_YAW_FLIP=0）、`Docs/NEXT-SESSION.md` 第 259 节
  （朝向 yaw 180° 表）；研究：`Reports/map-transforms.json` / `ghidra_scene_semantics.py`（axis+angle 结论，记录为冲突）。

## 允许修改

- `Tools/replica_map_objects.py`（仅 rotation 计算/字段/日志）。
- `Docs/MAP-OBJECTS-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`、
  `Docs/tasks/LXJ-477-prop-yaw-old-quaternion-17.md`。
- 本地不入 git：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/**`、`/Game/Maps/L_ReplicaMap17.umap`（121 actor 的 rotation）。

## 禁止

- 不改 z/cast_shadow/材质/贴图/几何；不改两行草的 research angle 字段；不重做 X 镜像（旧验收 `MIRROR_VEGETATION_X=False`，
  除非 owner 在 yaw 后仍指出镜像）；不重导 glTF/不新建资产/不关重启编辑器/不重建关卡/不跑 RunGame。
- 不用“客户端 flags/axis+angle”覆盖 owner 这次的朝向反馈；不把研究结论写成旧验收已同意；不做 collision/PIE。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 改 `replica_map_objects.py`：`old_quaternion_yaw`、rotation 字段、rotation_contract、日志。
3. 数据侧：`--verify-inputs`（`ROTATION_RULE`、`YAW_180_ROWS: 119`）→ `--convert` → `--verify`。
4. 编辑器：`{"mode":"build"}` 两次 → `{"mode":"verify"}` 两次；期望 `OBJECTS_VERIFY: PASS`、`RERUN_CHANGED: 0`。
5. 回归：level/lighting/fx/scatter；门禁 audit_data/harvest/retro/log_scan/audit_tooling/preflight。
6. 截图：line 125 同一机位（`Saved/scratch/cam_b125a.json`）翻 180 前后；默认广场/门楼/街道/空中重拍；
   确认竹子朝向与旧验收一致；结束默认机位。
7. 文档/lesson/交接：MAP-OBJECTS §3/§8/§9/§10、SKILL、DATA-MAP；新增 L047（rotation 旧验收 vs 研究冲突，documented）；
   `handoff.py` 新节 519。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# ... PLACED: 121 / MODELS: 10 / MATERIALS: 21 / APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9 / Z_RULE: ... / ROTATION_RULE: quaternion old accepted / YAW_180_ROWS: 119 / YAW_NON_180_ROWS: 2 / INPUTS: PASS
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

- 覆盖：旧四元数 yaw 规则与 121 行新 yaw；119 行 (0,1,0,0) → 180°，2 行草 95.40°/90.58°；actor rotation 读回；
  关卡/灯光/FX/scatter 回归；line 125 与默认机位截图。
- 盲区：研究区反编译结论是 axis+angle（0°），与旧验收/owner 观感相反；本卡按旧验收，plan 保留 `research_yaw_deg`。
  X 镜像仍按旧验收（`MIRROR_VEGETATION_X=False`）；若 yaw 180 后 owner 仍说“反/镜像”，再单查 X 镜像。
  未与原客户端逐帧对比；self-illum/pick/zorder/2 smoke/collision/PIE 仍未做。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。

## 结果（≤5 行）

- 根因：旧验收 `place_objects._object_rotation` 把 `rotation_4` 当四元数（`(0,1,0,0)`→yaw 180；第 259 节人工确认）；
  新管线按研究区 axis+angle 给竹子 yaw 0 → owner 看到“朝向不对，感觉反的”。已恢复旧四元数 yaw：119 行 180°（含全部竹子），
  两行草 95.40/90.58°；研究值保留在 `research_yaw_deg`。`ROTATION_RULE / YAW_180_ROWS: 119 / RESEARCH_YAW_DIFF_ROWS: 121`。
- 验证：plan SHA `8e6c60732e4a6a01a775ef5318bff34588661f93cb2b6c2c01e53d94e0cc4257`；`OBJECTS_BUILD/VERIFY: PASS`、RERUN 0、
  ledger `1f4ec567…`；关卡 `LEVEL_PROPS: 121 / LEVEL_MANIFEST_SHA256: 00ca8c7b… / LEVEL_REOPEN: PASS`；lighting/fx/scatter PASS；
  audit_data/harvest/retro/log_scan/audit_tooling/preflight 全绿。
- 截图：line 125 同机位翻 180 前后 `yaw_compare_line125.png`（`bamboo_line125_before_yaw.png` / `bamboo_line125_after.png`）；
  默认广场/门楼/街道/空中重拍（`*_before_yaw.png` 保留旧版）；相机已还原。
- 盲区：研究区 axis+angle 0° 与旧验收/owner 观感相反（本卡按 owner 选旧验收；plan 可切回）；X 镜像未动
  （`MIRROR_VEGETATION_X=False`；若 yaw 后仍镜像需另查）；self-illum/pick/zorder、2 个 smoke、collision/PIE 未做。证据见第 519 节。
