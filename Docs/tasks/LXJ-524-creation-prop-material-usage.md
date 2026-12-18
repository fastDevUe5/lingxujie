# 任务卡：LXJ-524（character · `L_CharMake` 动画道具 7 个 `M_LZ_103_PROP_*` MIC 补 `used_with_skeletal_mesh` + `prop_material_for` 置位 + 删 LXJ-523 allowlist）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`a077c9c`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

清掉 LXJ-523 验证时查清的 `L_CharMake` 预存在资产缺口（`L_Login`→`L_CharMake` PIE 旅行首次加载时引擎报 15 条 `LogSkeletalMesh/LogMaterial missing usage flag` + 7 条 `The material instance will recompile every editor launch until resaved.`）：

- `Tools/build_creation_scene.py`：`prop_material_for(asset_entry, masters)` 对**已存在与新建**的 `M_LZ_103_PROP_*` MIC 调用 `ensure_skeletal_usage(material, name)`（`used_with_skeletal_mesh=True` → `MaterialEditingLibrary.recompile_material` → `EditorAssetLibrary.save_loaded_asset`，缺 flag 才改并打日志），以后重建不再丢 flag。
- 新增 `Tools/fix_creation_prop_material_usage.py`（可 `uepy.sh` 运行也可 commandlet 运行，只依赖 `prepare_103_props.build_plan()` 的 `material_assets`）与 `Tools/fix_creation_prop_material_usage.sh`（官方 `UnrealEditor-Cmd.exe -run=pythonscript` 包装，编辑器关闭运行）：只对 7 个 `M_LZ_103_PROP_*` MIC 置 `used_with_skeletal_mesh`、recompile、保存并读回；打印
  `CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=N changed=N problems=0`（首跑 `missing_before=7 changed=7`，二跑 `missing_before=0 changed=0`）。
- 修复并 PIE 复验无警告后，从 `Assets/Map/log_allowlist.json` **删除 LXJ-523 加的 15 条**（7 `LogSkeletalMesh` + 7 `LogMaterial` + 1 `material instance will recompile`）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 565 节（LXJ-523）。
- `Tools/build_creation_scene.py`（`prop_material_for`、`ensure_nanite_usage`、`build_props`）、`Tools/build_character.py` 的 `ensure_material` 用法置位模式、`Saved/scratch/repair_creation_material_usage.py`。
- `Tools/prepare_103_props.py`（`build_plan()` 返回 `material_assets` 7 项）、`Assets/Map/log_allowlist.json` 末尾 LXJ-523 的 15 条。

## 允许修改

- `Tools/build_creation_scene.py`（`prop_material_for` + 新增 `ensure_skeletal_usage`）。
- 新增 `Tools/fix_creation_prop_material_usage.py`、`Tools/fix_creation_prop_material_usage.sh`（ASCII-only `.sh`，`source Tools/env.sh`）。
- `Assets/Map/log_allowlist.json`（仅删除 LXJ-523 新增的 15 条；其它条目不动）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§24）、`Docs/CREATION-PLAN.md`、`Docs/CHARACTER-ASSETS.md`（usage 条目补 103 动画道具）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`。
- `Saved/scratch/*`（只读复验/日志）；`Saved/Screenshots/LXJ524_*.png`（可选）。

## 禁止

- 不改 C++/地图/关卡/`L_CharMake` 布局/网格/贴图/材质图；不改 `M_LZ_103_PROP_*` 的父材质、BaseTex、graph——只置 `used_with_skeletal_mesh`。
- 不跑 `build_creation_scene.py` 的整场景重建（`empty_level()` 会毁 actor）；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/`；不碰研究区（只读）。
- 不伪造/清空日志；不新增 allowlist 掩盖。修复后必须删掉 LXJ-523 的 15 条 allowlist 并靠新日志（commandlet 关闭编辑器后重开的新 `LingXuJie.log` 会话）验证无警告。
- 关闭编辑器只走 `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: repair 7 L_CharMake animated prop MIC usage flags (LXJ-524)"`（reason 不含 compile；等 13:57:32 条目老化后 ≤3 才允许）；重开用 `EditorGuard -Action restart` + `Tools\SetupLayout.ps1`。

## 执行步骤

1. 改 `Tools/build_creation_scene.py` 加 `ensure_skeletal_usage` 并在 `prop_material_for` 已存在/新建分支调用；新建 `Tools/fix_creation_prop_material_usage.py` 与 `Tools/fix_creation_prop_material_usage.sh`；`py -m py_compile` 语法检查。
2. 等重启账本 13:57:32 条目老化（约 14:57:35）→ `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: repair 7 L_CharMake animated prop MIC usage flags (LXJ-524)"` → `bash Tools/fix_creation_prop_material_usage.sh`（期望 `missing_before=7 changed=7 problems=0`）→ `EditorGuard -Action restart` → `SetupLayout.ps1`。
3. 编辑器内幂等/读回复验：`bash Tools/uepy.sh Tools/fix_creation_prop_material_usage.py` → `missing_before=0 changed=0 problems=0`。
4. 新日志会话验证：加载 `L_Login` → 浮窗 PIE → `SelectEnterKey`（`login_enter_check.py`）旅行到 `L_CharMake` → 等 3s → 检查 `Saved/Logs/LingXuJie.log` 无 `missing usage flag` / `material instance will recompile every editor launch` 行（`grep -c` 期望 0）。
5. 删除 `Assets/Map/log_allowlist.json` 中 LXJ-523 的 15 条 → `bash Tools/log_scan.sh` 期望 `RESULT: 0`；`StopPIE` → 加载 `L_CharMake` → `lxj516_set_creation_camera.py` → `charmake_scene_check.py` PASS → `Status.ps1`（L_CharMake 65 actors、camera 2624,-1853,156、windows none）。
6. 文档 + 教训（measured，check/repro/second_check）+ 门禁（`log_scan` 0、`preflight` ready、`audit_tooling` clean、`audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/fix_creation_prop_material_usage.py
# 期望：CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=0 changed=0 problems=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：7 个 `M_LZ_103_PROP_*` MIC `used_with_skeletal_mesh` 置位/保存/读回；`prop_material_for` 已存在与新建路径均置位（代码检查）；commandlet 修复日志标记；新编辑器日志会话 PIE 旅行 `L_Login→L_CharMake` 无 usage/recompile 警告；删除 15 条 allowlist 后 `log_scan RESULT 0`；`L_CharMake` 场景/机位回归；门禁。
- 盲区：`prop_material_for` 新建分支未通过整场景重建实跑（避免毁 actor，只做语法/代码核对）；未做道具外观逐像素对照（只验证引擎不再回退默认材质）；未跑 `run_tests.sh`（无 C++ 改动）；未做打包/cook；`#MOVEABLE 1` 拖动/97 场景仍待做。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 566 节；验收：PASS（commandlet `CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=7 changed=7 problems=0`（15:01:15）；编辑器 `bash Tools/uepy.sh Tools/fix_creation_prop_material_usage.py` → `PASS assets=7 missing_before=0 changed=0 problems=0`；新日志 PIE `L_Login→L_CharMake` 后 `missing usage flag` 行数 0；删 15 条 allowlist 后 `log_scan RESULT 0`；`CHARMAKE_SCENE: PASS failures=0`；`Status.ps1` L_CharMake 65 actors、camera 2624,-1853,156、windows none；`preflight ready`）。
- 修改：`Tools/build_creation_scene.py` 加 `ensure_skeletal_usage` 并在 `prop_material_for` 已存在/新建分支调用；新增 `Tools/fix_creation_prop_material_usage.py/.sh`（官方 `SetMaterialUsageOverride` MIC override API）；`Assets/Map/log_allowlist.json` 删 LXJ-523 的 15 条；文档 `CREATION-SCENE-RESEARCH` §24、`CREATION-PLAN`、`CHARACTER-ASSETS`、lessons L104 + WORKFLOW-CORE。
- 偏差/过程：首跑 commandlet（14:57:59）对 MIC 用 `set_editor_property("used_with_skeletal_mesh")` 抛 `Failed to find property`；查引擎 `MaterialEditingLibrary.h/.cpp` 改用 `SetMaterialUsageOverride(mic, MATUSAGE_SKELETAL_MESH, true, true)` + `save_loaded_asset`，读回 `HasMaterialUsage` + `HasMaterialUsageOverride`（L104 enforced measured）。
- 盲区：`prop_material_for` 新建分支未通过整场景重建实跑（避免 `empty_level()` 毁 actor）；无道具外观逐像素对照；未跑 `run_tests.sh`（无 C++ 改动）；未做打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 566 节 / `Saved/Logs/charmake_prop_material_usage.log` / `Docs/CREATION-SCENE-RESEARCH.md` §24。
