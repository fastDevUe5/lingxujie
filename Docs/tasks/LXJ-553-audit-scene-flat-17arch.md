# 任务卡：LXJ-553（map_rebuild · `audit_scene.py` 补 `stm_material_096` 未解析 flat 显式断言 + 实测旧主图 17_arch 分支）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`9821f02`（LXJ-552 交接指针，NEXT-SESSION §594）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

LXJ-548 盲区：`L_ReplicaMap17` 的 `stm_material_096`（`test4.TIF` 固定载荷无贴图 → `master: flat` / `MI_unresolved`）不在 masked 13 桶内，也没有任何断言；旧主图 `17_arch` 分支（2 masked + 2 NO_V_FLIP）从未在关卡上实测。本卡：
1. `Tools/audit_scene.py` 在 `L_ReplicaMap17`（`materials_plan`）口径下新增一行显式断言：从
   `Saved/ReplicaMapMaterials/17/materials_plan.json` 的 `stm.rows` 取 `master == "flat"` 的行（期望恰好 1 条：`stm_material_096`，
   `problem=missing_texture`，`material_asset=…/MI_unresolved`），断言（a）该 actor 在关卡里；（b）槽 0 材质的资产路径 == 该行
   `material_asset`；（c）沿父链根材质 == `materials.masters.flat`（`M_Map17_Flat`）且 `blend_mode == BLEND_OPAQUE`；
   （d）该材质没有 `BaseTex` 绑定（`_base_tex()` 为 None，flat 是常量色不是贴图）。输出新行
   `unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan)`；有失败并入 `RESULT: FAIL ...`。
   masked 13 桶 / NO_V_FLIP 2 桶 / 其它检查项与阈值不动。
2. 编辑器内实测旧主图 17_arch 分支：加载 `/Game/Maps/LingXuJie` 跑 `audit_scene.py`（只读）→ 记录真实输出
   （`masked_expected` / `source=17_arch`、`checked` / `source=17_arch`、是否 PASS）。若旧主图 FAIL 或载入失败，只记录真实输出与原因分类，
   不改阈值、不修旧图（另开候选）；跑完恢复进入前的关卡与相机。
3. `L_ReplicaMap17` 回归仍 PASS（新增行出现）；恢复 `L_CharSelect` + 相机；截图；门禁与文档。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §594（最新）、§590（LXJ-548）。
- `Tools/audit_scene.py`（现有 masked / NO_V_FLIP 块与 `_base_tex`）。
- `Saved/ReplicaMapMaterials/17/materials_plan.json`（`stm.rows`：slot 96 `master=flat`、`problem=missing_texture`、
  `material_asset=…/MI_unresolved`；`materials.masters.flat`、`materials.unresolved`）。
- `Tools/replica_map_materials.py`（`flat_ok`、`ensure_mic(unresolved["asset"], masters["flat"], None)`）。
- `Saved/scratch/lxj547_audit_map17.py`（加载 `L_ReplicaMap17` → audit → 恢复关卡/相机的包装器）。

## 允许修改

- `Tools/audit_scene.py`（仅新增 unresolved-flat 断言/输出/失败项；不动既有 masked / NO_V_FLIP / props / 空槽 / 隐藏 / 被埋检查与阈值）。
- 新增 `Saved/scratch/lxj553_*`；`Saved/Screenshots/LXJ553_*.png`。
- 文档：`Docs/SKILL-MAP-RECON.md`（audit_scene 自检项同步新行）、`Docs/DATA-MAP.md`（audit_scene 期望输出与读取来源）、本卡、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）。

## 禁止

- 不改 `L_ReplicaMap17`/`LingXuJie`/`L_CharSelect` 内容或保存它们；不改资产/材质/贴图；不改
  `replica_map_materials.py`/`replica_map_objects.py`/`replica_map_verify.py`/`place_objects.py`；不改 C++/UMG；不改窗口；
  不走非 `editor_restart.py` 的关闭/重启路径（本卡从「编辑器未运行」启动：`EditorGuard -Action restart` 启动 + `SetupLayout.ps1`）；
  不写研究区；不改 `Assets/Map/log_allowlist.json`；不启动 PIE。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1`（编辑器未运行）；`powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
   启动 → `Tools/SetupLayout.ps1` → `Tools/Status.ps1`：`L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none。
2. 基线 `bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → `actors: 287 … RESULT: PASS`（尚无 unresolved flat 行）。
3. 改 `Tools/audit_scene.py` 加 unresolved flat 断言（见唯一目标）；`py -m py_compile Tools/audit_scene.py`。
4. 回归 `bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → `actors: 287`、`masked … masked_expected=13 source=materials_plan`、
   `NO_V_FLIP … checked=2 source=import_plan`、`unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan)`、
   `RESULT: PASS`、`RESTORED_LEVEL=/Game/Maps/L_CharSelect CAMERA_RESTORED=yes`。
5. 新增 `Saved/scratch/lxj553_audit_legacy.py`：记录进入前关卡/相机 → `load_level("/Game/Maps/LingXuJie")` → exec `audit_scene.py` 调 `main()` →
   恢复进入前关卡/相机；`bash Tools/uepy.sh Saved/scratch/lxj553_audit_legacy.py`，记录真实输出（`source=17_arch` 两行与 RESULT）。
   若 `LingXuJie` 载入失败/旧图与账本不一致，保留真实输出并按实测记录（不改旧图）。
6. 恢复 `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；
   SlateInspector 截图 → `Saved/Screenshots/LXJ553_after_audit.png`；`Tools/Status.ps1` 62 actors / camera / windows none。
7. 文档同步 + 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py`
   `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py
# 期望：actors: 287 / masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan) /
#       NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan) /
#       unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan) / RESULT: PASS /
#       RESTORED_LEVEL=<进入前关卡，本会话=L_Character> CAMERA_RESTORED=yes（收尾另跑 lxj540_restore_view.py 到 L_CharSelect）
py -m py_compile Tools/audit_scene.py
# 期望：退出码 0
bash Tools/uepy.sh Saved/scratch/lxj553_audit_legacy.py
# 期望：loaded LingXuJie=True；masked-needed-but-opaque buckets … source=17_arch；NO_V_FLIP … source=17_arch；记录真实 RESULT
#       （若旧图与账本不一致则保留真实 FAIL，不改阈值/不修旧图）；恢复进入前关卡/相机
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

- 覆盖：`L_ReplicaMap17` 上 unresolved flat 桶（`stm_material_096`）actor 存在 + 槽 0 = `MI_unresolved` + 根材质 = `M_Map17_Flat` 且
  `BLEND_OPAQUE` + 无 `BaseTex` 的真实读回；原有 masked 13 / NO_V_FLIP 2 / props 121 / 空槽 / 隐藏 / 被埋回归；旧主图 `LingXuJie`
  `17_arch` 分支一次真实运行记录（masked 期望 2 / NO_V_FLIP 2）；关卡/相机恢复与门禁。
- 盲区：`test4.TIF` 仍无固定载荷，`MI_unresolved` 是明确回退不是原貌；只读关卡 actor/材质，不验证贴图像素/光照质量；
  `materials_plan.json`/`import_plan.json` 为 Saved 本地派生账本（缺失会报 failure/0 检查）；旧主图分支仅记录一次实测，不覆盖
  其后续重建回归；未做 PIE/打包。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff_lxj553.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。

## 结果（≤5 行）

- 完成：`Tools/audit_scene.py` 在 `L_ReplicaMap17`（`materials_plan`）口径新增 unresolved flat 断言——取 `stm.rows master=flat`（`stm_material_096`，`test4.TIF` 缺图 → `MI_unresolved`）：actor 存在 + 槽 0 资产路径 == plan `material_asset` + 根材质 == `materials.masters.flat`（`M_Map17_Flat`）且 `BLEND_OPAQUE` + `_base_tex()` 为 None；新输出 `unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan)`，失败并入 `RESULT: FAIL unresolved flat bucket`（负向：只改坏 plan 副本该行 → `1 bad ['stm_material_096:…MI_unresolved (want …MI_LXJ553_SENTINEL)']`、`RESULT: FAIL unresolved flat bucket`，仅此一项）。
- 回归：`bash Tools/uepy.sh Saved/scratch/lxj547_audit_map17.py` → `actors: 287`、`MX_LZ_ 0 | MX_OBJ_ 121`、`props vs table: expected 121 actual 121 missing 0 extra 0`、`masked-needed-but-opaque buckets: 0 [] (masked_expected=13 source=materials_plan)`、`NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=import_plan)`、`unresolved flat buckets: 0 bad [] (flat_expected=1 [stm_material_096] source=materials_plan)`、`RESULT: PASS`、`RESTORED_LEVEL=/Game/Maps/L_Character CAMERA_RESTORED=yes`（进入前=启动后的 `L_Character`；之后另跑 `lxj540_restore_view.py` 到 `L_CharSelect`）。
- 旧主图：`bash Tools/uepy.sh Saved/scratch/lxj553_audit_legacy.py` → `actors: 307`、`MX_LZ_ 96 | MX_OBJ_ 121`、`masked-needed-but-opaque buckets: 0 [] (masked_expected=2 source=17_arch)`、`NO_V_FLIP buckets on the verified texture: 0 wrong [] (checked=2 source=17_arch)`、`RESULT: PASS`，恢复 `L_Character`/相机 yes；旧 17_arch 分支不再未测。
- 收尾：`lxj540_restore_view.py` → `L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4`；`Status.ps1` editor pid 14896、`/Game/Maps/L_CharSelect` 62 actors、camera `2624,-1853,156`、windows none；截图 `Saved/Screenshots/LXJ553_after_audit.png`（1,031,324 B）；`log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest up to date`、`retro OK (126 lessons)`。
- 文档：`Docs/SKILL-MAP-RECON.md` 自检清单 + `Docs/DATA-MAP.md` §7/工具表同步新行与来源；未改关卡/资产/其它工具/allowlist；盲区：`test4.TIF` 仍无固定载荷（`MI_unresolved` 是回退非原貌）、旧主图分支仅一次实测、未做 PIE/打包。完整证据：`Docs/NEXT-SESSION.md` §595。
