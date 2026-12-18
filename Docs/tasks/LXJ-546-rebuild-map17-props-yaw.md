# 任务卡：LXJ-546（map_rebuild · 重摆 `L_ReplicaMap17` 121 摆件应用 LXJ-544 新 yaw plan）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`ac15833`（LXJ-545 完成，NEXT-SESSION §587）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 LXJ-544 数据侧修正后的 map17 摆件 yaw plan（`Saved/ReplicaMapObjects/17/objects_plan.json`，canonical sha `885f3a93…`；121 摆件中
2 行 `Basic_Grass_02` line 30/31 = 127.8608°/123.2772°，119 行 angle=0 仍 180°）落到 UE 关卡 `L_ReplicaMap17`：
在编辑器内用 `Tools/replica_map_objects.py`（`Saved/ReplicaMapObjects/17/command.json` `mode=build` ×2 → `mode=verify` ×2，
因旧 `build.json`/`verify.json` manifest 记录旧 yaw，首次 `RERUN_CHANGED: 1` 属预期、第二次须 `0`）重摆 121 个 `MX_OBJ_*` actor 并保存；
只读探针读回 121 actor 旋转且 `MX_OBJ_basic_grass_02_017/018` yaw = 127.8608/123.2772；`py Tools/replica_map_verify.py`（editor `mode=level`）
`LEVEL_REOPEN: PASS`（121 props/287 actors 等）；恢复编辑器到 `L_CharSelect`（62 actors、camera `2624,-1853,156`、windows none）。
不碰 `L_CharMake`/`L_CharSelect` 内容与 103 数据。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 586 节（LXJ-544）与第 587 节（LXJ-545，L125）。
- `Tools/replica_map_objects.py`（`mode_build`/`mode_verify_ue`/`prepare_ledger`、`Saved/ReplicaMapObjects/17/command.json`）、
  `Tools/replica_map_verify.py`（`mode_level`、`Saved/ReplicaMapImport/17/command.json`）、`Docs/MAP-OBJECTS-17.md` §3/§8/§10、
  `Docs/SKILL-MAP-RECON.md` 自检清单、`Saved/scratch/lxj540_restore_view.py`。

## 允许修改

- 编辑器内重建保存：`Content/Maps/L_ReplicaMap17.umap`（`Content/Maps/*` 在 .gitignore，磁盘保存不入库）。
- 非入库账本/数据：`Saved/ReplicaMapObjects/17/{command.json,build.json,verify.json,objects_plan.json,gltf/*,conversion.json,ledger.json}`、
  `Saved/ReplicaMapImport/17/{command.json,level.json}`。
- `Saved/scratch/lxj546_*`（只读读回探针/包装器/输出切片）、`Saved/Screenshots/LXJ546_*.png`。
- `Assets/Map/log_allowlist.json`：**仅允许** `Exporting collision geometry with too many triangles` 的会话重建 `count` 上调（如本轮保存新增
  该条警告；写清 count=会话总数）。
- 文档：`Docs/MAP-OBJECTS-17.md`（补 LXJ-546 记录/更新“L_ReplicaMap17 尚未重摆”注记）、`Docs/SKILL-MAP-RECON.md`（同步 pending 注记/自检）、
  `Docs/DATA-MAP.md`（更新重摆状态）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- 不改 `L_CharMake`/`L_CharSelect` 内容（最后只切换回该关卡并恢复视口）；不改 103 关卡/数据；不改 `Tools/replica_map_objects.py`/
  `replica_map_verify.py` 公式或代码（发现缺陷停并写卡点；仅可写 scratch 包装器 reload/argv）；不改 C++/UMG/面板；不改资产/材质/贴图/
  灯光/scatter/FX/碰撞/PlayerStart；不重导网格；不改编辑器窗口；不关/不重启编辑器；不跑 `RunGame.ps1`/commandlet；不写研究区；
  不改 allowlist 除上述 LogNavigation 计数外条目；不启动 PIE（编辑器读回 + 截图）。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（`L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none）；
   核对 `Saved/ReplicaMapObjects/17/objects_plan.json` 2 行草 yaw = 127.8608/123.2772、canonical sha `885f3a93…`；
   `py Tools/verify_prop_yaw_maps.py` → `PROP_YAW_MAPS: PASS ...`（数据侧现状）。
2. 写 scratch 包装器 `Saved/scratch/lxj546_run_map17_objects.py`（`importlib.reload` 已缓存的 `replica_map_objects`、保持 argv 干净/恢复，
   exec `Tools/replica_map_objects.py`，命名空间 `__name__="__mcp__"` 避免 SystemExit）。写 `{"mode":"build"}` 到
   `Saved/ReplicaMapObjects/17/command.json`，跑包装器 **两次**：第一次 `OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 /
   SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 287 / OBJECTS_RERUN_CHANGED: 1`（manifest 因 yaw 改变，预期）；第二次
   `OBJECTS_RERUN_CHANGED: 0 / OBJECTS_BUILD: PASS / LEVEL_SAVED: True`。
3. 写并跑只读探针 `Saved/scratch/lxj546_readback17.py`（当前关卡 `L_ReplicaMap17`，读 121 个 `MX_OBJ_*` actor rotation 对照 plan 121 行）
   → `LXJ546_READBACK17: PASS level=/Game/Maps/L_ReplicaMap17 actors=121 matched=121 grass17=127.8608 grass18=123.2772 non180=2 failures=0`。
4. 写 `{"mode":"verify"}` 到 `Saved/ReplicaMapObjects/17/command.json`，跑包装器 **两次**：预期第二次 `MESH_ASSETS: 10/10 /
   MIC_ASSETS: 21/21 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 287 /
   CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS / RESTORED_LEVEL: /Game/Maps/L_ReplicaMap17   CAMERA_RESTORED: yes`。
5. 恢复 `L_CharSelect`：`bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera
   2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`。写 `{"mode":"level"}` 到 `Saved/ReplicaMapImport/17/command.json`，跑
   `bash Tools/uepy.sh Tools/replica_map_verify.py`（注意其可能被 sys.modules 缓存；用 scratch 包装器 `lxj546_run_verify_level.py` 先 reload
   `replica_map_verify`）→ `LEVEL_ACTORS: 106   LEVEL_PROPS: 121   LEVEL_FX: 32   LEVEL_SCATTER: 4   LEVEL_SCAFFOLD_ACTORS: 23
   LEVEL_MESH_MISMATCH: 0`、`LEVEL_PLAYERSTART: 1`、`LEVEL_EXTRA_ACTORS: 0`、`RESTORED_LEVEL: /Game/Maps/L_CharSelect   CAMERA_RESTORED: yes`、
   `LEVEL_REOPEN: PASS`。
6. 截图（SlateInspector Screenshot `{"ref":"w1"}` 编辑器窗口）：`Saved/Screenshots/LXJ546_map17_rebuild.png`（恢复后的 L_CharSelect 62 actors 视口）；
   `Tools/Status.ps1`：level `/Game/Maps/L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none；`bash Tools/log_scan.sh` →
   `RESULT: 0`（如因本轮保存新增 LogNavigation 计数按允许规则上调 count 并记录；其它新警告不得掩盖）。
7. 文档 + 门禁（`preflight.py` ready、`audit_tooling.sh` clean、`audit_data.py` matches FIXED_PAYLOAD_17、`harvest_skill.py --check`、
   `retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/verify_prop_yaw_maps.py
# 期望：PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060 old_max_error_cm=575.910 zero_angle_rows_180=119+9 samples=792
bash Tools/uepy.sh Saved/scratch/lxj546_run_map17_objects.py
# 期望（mode=build 第二次）：OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 287 / OBJECTS_RERUN_CHANGED: 0 / LEVEL_SAVED: True / OBJECTS_BUILD: PASS
bash Tools/uepy.sh Saved/scratch/lxj546_readback17.py
# 期望：LXJ546_READBACK17: PASS level=/Game/Maps/L_ReplicaMap17 actors=121 matched=121 grass17=127.8608 grass18=123.2772 non180=2 failures=0
bash Tools/uepy.sh Saved/scratch/lxj546_run_map17_objects.py
# 期望（mode=verify 第二次）：OBJECTS_VERIFY: PASS（MESH_ASSETS 10/10、MIC_ASSETS 21/21、PROP_ACTORS 121、RERUN_CHANGED 0）
bash Tools/uepy.sh Saved/scratch/lxj546_run_verify_level.py
# 期望：LEVEL_REOPEN: PASS / LEVEL_PROPS: 121 / LEVEL_ACTORS: 106 ... / RESTORED_LEVEL: /Game/Maps/L_CharSelect   CAMERA_RESTORED: yes
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
powershell -ExecutionPolicy Bypass -File Tools/Status.ps1
# 期望：level /Game/Maps/L_CharSelect | actors 62；camera 2624, -1853, 156；windows none
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`L_ReplicaMap17` 121 个 `MX_OBJ_*` actor 按新 plan 重摆并保存（build/verify 二次幂等、manifest 新 sha、287 actors、网格/MIC/材质/
  投影回归），2 行非零角草 yaw 直接读回 127.8608/123.2772；`replica_map_verify.py` `level` 模式 106 mesh/121 props/32 FX/4 scatter/23 scaffold/
  1 PlayerStart 计数与 `LEVEL_REOPEN: PASS`；恢复 `L_CharSelect` 视口与相机；编辑器截图；log_scan/门禁。
- 盲区：**未做 PIE 运行时/逐像素视觉对照**（仅读回 + 编辑器视口截图；yaw 改变只影响 2 行 `Basic_Grass_02`，看不出地面渲染差异）；`audit_scene.py`
  依赖研究区旧路径 `moxiang-study/tables/map_objects.csv`（该文件已不存在，研究区重建后路径漂移）——本卡不跑也不修该工具，其检查由
  `replica_map_objects verify` + 读回替代（记录）；未动其它地图/资产/材质；未打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj546/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：`L_ReplicaMap17` 按新 plan（sha `885f3a93…`）重摆 121 `MX_OBJ_*`：build ×2（首次 `OBJECTS_RERUN_CHANGED: 1` 因旧 ledger manifest→新 yaw；二次 `OBJECTS_REMOVED: 121 / OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 287 / OBJECTS_RERUN_CHANGED: 0 / LEVEL_SAVED: True / OBJECTS_BUILD: PASS`）；verify ×2（二次 `MESH_ASSETS: 10/10 / MIC_ASSETS: 21/21 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / ASSET_PROBLEM: 0 / LEVEL_TOTAL_ACTORS: 287 / CLASS_MISMATCH: 0 / RERUN_CHANGED: 0 / OBJECTS_VERIFY: PASS`）。
- 读回：`LXJ546_READBACK17: PASS level=/Game/Maps/L_ReplicaMap17.L_ReplicaMap17 actors=121 matched=121 grass17=127.8608 grass18=123.2772 non180=2 failures=0`。
- `replica_map_verify --level`（scratch reload 包装器）：`LEVEL_ACTORS: 106   LEVEL_PROPS: 121   LEVEL_FX: 32   LEVEL_SCATTER: 4   LEVEL_SCAFFOLD_ACTORS: 23   LEVEL_MESH_MISMATCH: 0`、`LEVEL_PLAYERSTART: 1`、`LEVEL_EXTRA_ACTORS: 0`、`RESTORED_LEVEL: /Game/Maps/L_CharSelect   CAMERA_RESTORED: yes`、`LEVEL_REOPEN: PASS`。
- 收尾：截图 `Saved/Screenshots/LXJ546_map17_rebuild.png`（974,607 B，恢复后的 L_CharSelect 视口）；`Status.ps1` L_CharSelect 62 actors、camera 2624,-1853,156、windows none；`log_scan RESULT 0`（本轮未新增 LogNavigation，allowlist 未改）；门禁 `preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest up to date`、`retro OK`。
- 偏差/盲区：首次 build/verify `RERUN_CHANGED: 1` 属 manifest 从旧 yaw 变新（二次 0）；`audit_scene.py` 依赖已不存在的 `moxiang-study/tables/map_objects.csv`（研究区路径漂移，未跑未修，其检查由 replica_map_objects verify + 读回替代）；未做 PIE/逐像素视觉对照；`Content/Maps/L_ReplicaMap17.umap` 不入库。证据：`Docs/NEXT-SESSION.md` §588。
