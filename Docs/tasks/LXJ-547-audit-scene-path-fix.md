# 任务卡：LXJ-547（map_rebuild · 修 `Tools/audit_scene.py` 研究区路径漂移并在 `L_ReplicaMap17` 回归）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`43bd9aa`（LXJ-546 完成，NEXT-SESSION §588）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

修复 `Tools/audit_scene.py` 的两处研究区旧路径漂移（研究区 2026-12-10 重建后 `moxiang-study/tables/map_objects.csv` 与
`terrain/17.hfl.csv` 已不存在）：
1. `_props_expected()` 改读项目内冻结的 `Saved/ReplicaMap/17/map_objects.jsonl`（`replica_map_objects.py` 的输入账本，
   sha256 `ceb0d997…` 冻结，逐行顺序/字段 `source_name` 与原 CSV 规则一致；已验证其按原规则产出的 121 个标签与
   `Saved/ReplicaMapObjects/17/objects_plan.json` 完全相同）；
2. `_ground_at()` 改用 `replica_map_objects.load_heights()`/`terrain_height()` 读固定 `moxiang-study/extracted/Map/17.hfl`
   （原 `place_objects/moxiang_coords/build_moxiang_map` 链读已不存在的 `terrain/17.hfl.csv`，会静默返回 0.0 使“被埋”检查失真）；
去掉 `import place_objects` 依赖。然后在编辑器加载 `L_ReplicaMap17` 跑 `audit_scene.py`（只读），期望
`actors: 287`、`props vs table: expected 121 actual 121 missing 0 extra 0`、`WorldGrid/empty material slots: 0`、
`hidden actors: 0`、`masked-needed-but-opaque buckets: 0`、`NO_V_FLIP buckets on the verified texture: … wrong []`、
`props below ground: 0`、`RESULT: PASS`；之后恢复 `L_CharSelect`（62 actors、camera `2624,-1853,156`、windows none）。
不改变任何关卡内容/资产/其它工具。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 588 节（LXJ-546）。
- `Tools/audit_scene.py`、`Tools/replica_map_objects.py`（`INPUTS["17.hfl"]`、`load_heights`、`terrain_height`）、
  `Tools/replica_map_verify.py`（`level` 计数契约）、`Docs/SKILL-MAP-RECON.md`（自检清单第 425 行 audit_scene 项）、
  `Docs/DATA-MAP.md`（`audit_scene.py` 用法/输出说明）、`Saved/scratch/run_audit_scene.py`。

## 允许修改

- `Tools/audit_scene.py`（仅 `TABLE`→`map_objects.jsonl` 读取、`_ground_at` 改 HFL 来源、去 `place_objects` 依赖、docstring 注记；
  不改检查项/阈值/输出格式语义）。
- `Saved/scratch/lxj547_*`（加载 `L_ReplicaMap17` → 运行 audit → 恢复 `L_CharSelect` 视口/相机的只读包装器）、
  `Saved/Screenshots/LXJ547_*.png`（如需）。
- 文档：`Docs/SKILL-MAP-RECON.md`（同步 audit_scene 数据源与期望输出）、`Docs/DATA-MAP.md`（同步 audit_scene 用法/输出注记）、
  本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- 不改 `L_ReplicaMap17`/`L_CharMake`/`L_CharSelect` 内容（只切换/恢复视口相机）；不改 `Tools/replica_map_objects.py`/
  `replica_map_verify.py`/`place_objects.py`/`build_moxiang_map.py`；不改 C++/UMG/面板/资产/材质/灯光；不改编辑器窗口；
  不关/不重启编辑器；不跑 `RunGame.ps1`/commandlet；不写研究区；不改 `Assets/Map/log_allowlist.json`；不启动 PIE；
  `audit_scene.py` 必须保持只读。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（`L_CharSelect` 62 actors、camera `2624,-1853,156`、
   windows none）；`py Tools/prepare_103_props.py --verify`/`py Tools/replica_map_objects.py --verify-inputs` 记录数据侧现状可选。
2. 改 `Tools/audit_scene.py`：`PROPS = r"C:/Users/tk/Desktop/lingxujie/Saved/ReplicaMap/17/map_objects.jsonl"`，`_props_expected()`
   逐行 `json.loads` 取 `source_name`（保持 enumerate 索引/EXCLUDED/.chr 过滤规则）；`_ground_at(x, y, z)` 用
   `replica_map_objects.load_heights()`（懒加载缓存）+ `terrain_height(terrain, x, -y)`；移除 `import csv` 与 `main()` 里
   `import place_objects`；更新 docstring。
3. 写 scratch 包装器 `Saved/scratch/lxj547_audit_map17.py`：记录当前关卡/相机 → `LevelEditorSubsystem.load_level("/Game/Maps/L_ReplicaMap17")`
   → 以 `__name__="audit_scene"` exec `Tools/audit_scene.py` 并调用 `main()` → 恢复原先关卡（`L_CharSelect`）与相机 → 打印
   `LXJ547_AUDIT_WRAP: ... RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes`。
4. 运行 `bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → 期望 `actors: 287`、`props vs table: expected 121 actual 121
   missing 0 extra 0`、`WorldGrid/empty material slots: 0 []`、`hidden actors: 0 []`、`masked-needed-but-opaque buckets: 0 []`、
   `NO_V_FLIP buckets on the verified texture: 0 wrong []`、`props below ground: 0 []`、`RESULT: PASS`；
   `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；
   `Tools/Status.ps1` 62 actors/camera/windows none；截图（SlateInspector `{"ref":"w1"}`）→ `Saved/Screenshots/LXJ547_after_audit.png`。
5. 文档同步（SKILL-MAP-RECON 425 行 audit_scene 期望（若实际 actors 计数与旧文不同按实测更新）、DATA-MAP audit_scene 段）+
   门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py`
   `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py
# 期望：actors: 287；props vs table: expected 121 actual 121 missing 0 extra 0；WorldGrid/empty material slots: 0 []；hidden actors: 0 []；
#       masked-needed-but-opaque buckets: 0 []；NO_V_FLIP buckets on the verified texture: 0 wrong []；props below ground: 0 []；RESULT: PASS；
#       RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
powershell -ExecutionPolicy Bypass -File Tools/Status.ps1
# 期望：level /Game/Maps/L_CharSelect | actors 62；camera 2624, -1853, 156；windows none
py Tools/verify_prop_yaw_maps.py
# 期望：PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 ...（数据侧回归不变）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：audit_scene 对 `L_ReplicaMap17` 的实际运行读回（props 121 对冻结 ledger、空槽/WorldGrid、隐藏、masked 桶、NO_V_FLIP 贴图、
  被埋检查，地面高度来自固定 17.hfl 而非 0.0）；包装器自动恢复 L_CharSelect 关卡与相机；数据侧 `verify_prop_yaw_maps` 回归；
  文档同步与门禁。
- 盲区：audit_scene 仍只读当前关卡 actor/材质，不验证 yaw 朝向数值/材质贴图像素/光照质量；被埋阈值仍是既有 `(origin.z+extent.z)-ground<=0`；
  研究区 `moxiang-study/tables/map_objects.csv` 已不可恢复（只改读项目内冻结 ledger，不改研究区）；未做 PIE/打包。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj547/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 修复：`Tools/audit_scene.py` `_props_expected()` 改读 `Saved/ReplicaMap/17/map_objects.jsonl`（`source_name` + 同 enumerate/EXCLUDED/.chr 规则，产出 121 标签与 `objects_plan.json` 完全一致）；`_ground_at()` 改用 `replica_map_objects.load_heights()`/`terrain_height(17.hfl)`（UE y=-client z）；移除 `import csv` 与 `place_objects` 依赖。
- 回归：`bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → `actors: 287`、`MX_LZ_ 0 | MX_OBJ_ 121`、`props vs table: expected 121 actual 121 missing 0 extra 0`、`WorldGrid/empty material slots: 0 []`、`hidden actors: 0 []`、`masked-needed-but-opaque buckets: 0 []`、`NO_V_FLIP buckets on the verified texture: 0 wrong []`、`props below ground: 0 []`、`RESULT: PASS`、`LXJ547_AUDIT_WRAP: failures=0 RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes`。
- 收尾：`lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；Status 62 actors/camera 2624,-1853,156/windows none；截图 `Saved/Screenshots/LXJ547_after_audit.png`（978,115 B）；`verify_prop_yaw_maps.py` 仍 PASS；`log_scan RESULT 0`；门禁 `preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest up to date`、`retro OK`。
- 文档：SKILL-MAP-RECON 自检清单 audit_scene 项与 DATA-MAP §7/工具表同步（期望 `actors: 287`、数据源改为冻结 jsonl + 固定 17.hfl）；未改关卡/资产/其它工具/allowlist。
- 盲区：`MX_LZ_ 0` 因 `L_ReplicaMap17` 桶标签为 `stm_material_###`（105）+ terrain（1）而非旧主图 `MX_LZ_*`；`masked-needed-but-opaque` 与 `NO_V_FLIP` 两项仍按旧 `17_arch.json` 标签匹配（本关卡 0 匹配 → 输出 0 为空转动/不能证明桶材质，未在本卡修，真实桶材质由 `replica_map_materials.py verify` 覆盖）；研究区旧 CSV/HFL CSV 不可恢复；未做 PIE。证据：`Docs/NEXT-SESSION.md` §589。
