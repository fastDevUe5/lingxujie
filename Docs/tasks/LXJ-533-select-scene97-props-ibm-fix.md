# 任务卡：LXJ-533（character · 修正 LXJ-507 103 动画道具 glTF IBM 转置并重导 `L_CharMake` 7 个动画模型）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`5f6ddac`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

修正 LXJ-532 实测发现的共享缺陷（`Tools/prepare_103_prop_anim.py::build_model` 把 glTF `inverseBindMatrices` 写成 row-vector 转置，标准列主序 `world_bind*IBM != I`，UE 蒙皮变形），重新生成 7 个 103 动画道具 glTF 并重导 `L_CharMake` 的骨骼资产：

- 改 `Tools/prepare_103_prop_anim.py`：
  - `column_major = [inv[r * 4 + c] for c in range(4) for r in range(4)]`（标准 glTF 列主序；原为 `inv[c*4+r]` 转置）。
  - 新增 `skin_bind_max_error(gltf)`（标准列向量 `world_bind(node TRS) * IBM == I` 误差），在 `build_model` 内校验 ≤1e-3 并写入 `stats["skin_bind_max_error"]`（随 plan/ledger 落盘 `Saved/CharMakePropAnim/`，不进 git）；docstring 记录 LXJ-532 发现与修正。`verify_bind_geometry`/几何/通道/时间约定保持不变。
  - 不改 `export_mod_anim_gltf.py`/`export_mod_gltf.py`/`build_creation_scene.py`（如 commandlet 因其它原因报错再评估，不擅自扩大）。
- 重新生成：`py Tools/prepare_103_prop_anim.py` → 7 个 glTF 写到 `Saved/CharMakePropAnim/gltf/<stem>.gltf`、plan/ledger；`py Tools/prepare_103_prop_anim.py --verify` → `PROP_ANIM: PASS models=7 animated=11 static=25`；新增独立探针 `Saved/scratch/lxj533_verify_prop_anim_skin.py`（不导入导出器）：解析 7 个 glTF 验证 `world_bind*IBM==I` ≤1e-3（全部 joint）、t=0 LBS 蒙皮 bbox 与绑定顶点 bbox 误差在容差内（记录实测值，flower 允许首帧漂移），以及 plan placements 计数 11 animated/25 static。
- 重导 `L_CharMake`（7 模型 × 每模型约 5 资产 = 35 资产 >12，**官方 commandlet，GUI 编辑器关闭**）：
  1. `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: rebuild L_CharMake 7 animated prop skeletal assets after IBM fix (LXJ-533)"`（当前账本 1 条在 60 分钟内；关闭后 2 条 ≤3，reason 不含 compile）。
  2. 编辑器关闭状态下删除旧的 7 模型骨骼资产目录 `Content/Moxiang/Skeletal/CharMakeProps/{login_flower00,login_flower01,login_flower02,login_tree00,login_light00,20_horse_01,20_horse_02}`（38 个 uasset，全部为本工程 commandlet 可重生成产物；记录删除文件数；不删 `/Game/Moxiang/SM_LZ_103_PROP_*`、`M_LZ_103_PROP_*` 或任何手工资产）。
  3. `bash Tools/build_charmake_scene.sh` → `CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)`（日志 `Saved/Logs/charmake_scene.log` 检查无 Error/Warning 行/或已理解）。
  4. `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` + `Tools/SetupLayout.ps1`。
- 验证（重启后）：
  - `bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`（`actors=62 … anim=11/11 static=25/25 … skel_mesh_ok=7/7`）。
  - 浮窗 PIE `L_CharMake`：`StartPIE` floating warmup 3；`bash Tools/uepy.sh Saved/scratch/lxj507_pie_anim_check.py` 两次（隔约 1.2 s）→ `PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11 problems=0`；`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；用 `EditorToolset.EditorAppToolset.CaptureViewport`（args `Saved/scratch/lxj507_exterior_args.json`，`CaptureViewport` 输出 JSON → `Tools/mcp_capture.py` 解 PNG）在 PIE 中抓外景两帧（间隔约 1–2 s，类似 LXJ-507 `LXJ507_exterior_t2/t3.png`）→ `Saved/Screenshots/LXJ533_exterior_a.png`、`LXJ533_exterior_b.png`；`py Saved/scratch/lxj507_png_diff.py` 对比两帧（确认树/花/灯区在动）；目视对比旧 `Saved/Screenshots/LXJ507_exterior_t2.png`（旧图使用错误 IBM 导入）与新 `LXJ533_exterior_a.png`（花瓣/树冠/灯/马形态应更合理、无畸形拉伸；记录可观察差异）。`StopPIE`。
  - 恢复编辑器到 `L_CharSelect`（`load_level`）并把视口机位设回场景机位 `(11500,-8400,1400)` 目标 `(9200,-12400,900)`（`set_level_viewport_camera_info`），`Status.ps1`：level L_CharSelect 42 actors、camera 11500,-8400,1400 yaw -120 pitch -6.2、windows none。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md` §8 加 LXJ-533 更正 + 新 §33；`Docs/CREATION-PLAN.md` 段落；`Docs/SCENE-ARCHITECTURE.md` 若需更新；本卡结果；有返工才加 lesson。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 574 节（LXJ-532）、`Docs/CREATION-SCENE-RESEARCH.md` §8（LXJ-507）。
- `Tools/prepare_103_prop_anim.py`（`build_model` IBM 写入 ~429–435 行、stats 537–556 行、`verify`/`main`）、`Tools/build_creation_scene.py`（`build_props`/`import_anim_prop`）、`Tools/charmake_scene_check.py`、`Saved/scratch/lxj507_pie_anim_check.py`、`Saved/scratch/lxj507_exterior_args.json`。
- `py Tools/editor_restart.py --status`（账本）。

## 允许修改

- `Tools/prepare_103_prop_anim.py`（仅 IBM 列主序修正 + `skin_bind_max_error` 自检/stats/docstring）；新增 `Saved/scratch/lxj533_verify_prop_anim_skin.py` 与恢复 L_CharSelect 机位的 scratch 脚本。
- `Saved/CharMakePropAnim/{gltf/*.gltf,plan.json,ledger.json}`（`Saved/` 不入库，重新生成）。
- `Content/` 生成资产（不入库）：删除并重导 `/Game/Moxiang/Skeletal/CharMakeProps` 下 7 个模型前骨架相关目录（38 文件）；commandlet 重建 `L_CharMake`（65/62 actors，见既有 builder）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§8 更正值 + §33）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（如涉及）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE`（有新教训时）。
- `Saved/Screenshots/LXJ533_*.png`。

## 禁止

- 不改 C++；不改 `L_CharSelect`/`L_CharMake` 的已验收布局/相机/灯光/act 数量/变换（commandlet 只按既有 builder 重建 L_CharMake）；不改 `export_mod_anim_gltf.py`/`export_mod_gltf.py`/`build_creation_scene.py`/`prepare_select_scene97*.py`/`build_select_scene97.py`。
- 不改手工资产/旧静态 `SM_LZ_103_PROP_*`/`M_LZ_103_PROP_*`/`Content/Maps/L_CharSelect.umap`；不删 `Assets/`（跟踪文本）。
- 编辑器的关闭/重启只走 sanctioned 入口（`editor_restart.py --action close --reason ...`，随后 `EditorGuard.ps1 -Action restart` + `SetupLayout.ps1`）；不直接 taskkill/Stop-Process；不为了清日志重启；不在 GUI 编辑器批量导入 >12 资产（35 资产用官方 commandlet）。
- 不跑 `RunGame.ps1`；不改窗口；不碰研究区写操作；同一问题两轮没新证据就停并写卡点报告。

## 执行步骤

1. 改 `Tools/prepare_103_prop_anim.py` 并跑 `py Tools/prepare_103_prop_anim.py` + `--verify`；写并跑 `Saved/scratch/lxj533_verify_prop_anim_skin.py`（期望 PASS 行含 7 模型 bind 误差与 t0 bbox 误差）。
2. sanctioned close → 删旧 7 模型骨骼资产目录（记录数）→ `bash Tools/build_charmake_scene.sh` → `EditorGuard -Action restart` + `SetupLayout.ps1`。
3. 验证：`charmake_scene_check.py` PASS；浮窗 PIE：`lxj507_pie_anim_check.py` 两次 PASS、`charmake_panel_check.py` PASS、CaptureViewport 外景两帧（`LXJ533_exterior_a/b.png`）+ png diff + 对比旧 `LXJ507_exterior_t2.png`；`StopPIE`；恢复 `L_CharSelect` 场景机位；`Status.ps1`。
4. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill`/`retro check`）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_103_prop_anim.py --verify
# 期望：PROP_ANIM: PASS models=7 animated=11 static=25
py Saved/scratch/lxj533_verify_prop_anim_skin.py
# 期望：PROP_ANIM_SKIN_VERIFY: PASS (7 models: bind_err<=1e-3; t0 bbox <= tol)
bash Tools/build_charmake_scene.sh
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=62 prop_ok=36 anim=11/11 static=25/25 … skel_mesh_ok=7/7）
bash Tools/uepy.sh Saved/scratch/lxj507_pie_anim_check.py   # 浮窗 PIE 第 1 次
bash Tools/uepy.sh Saved/scratch/lxj507_pie_anim_check.py   # 隔 ~1.2 s 第 2 次
# 期望（第 2 次）：PROP_ANIM_PIE: PASS animated=11 playing=11 looping=11 advancing=11 moved=11 problems=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：7 个 103 动画道具 glTF 重新生成的 `world_bind*IBM==I`（导出器内置 + 独立探针）、t=0 LBS bbox 与绑定顶点一致性、plan/ledger 重写与 `--verify`；7 模型 35 资产经官方 commandlet 重导（`L_CharMake` 重建 PASS）；`CHARMAKE_SCENE` 读回（11 动画 + 25 静态 actor、7 骨骼网格材质槽、动画时长/单节点/AnimationData）；浮窗 PIE 11/11 播放/循环/推进/骨骼位姿变化；创建面板 PASS；外景两帧 CaptureViewport 目视与像素 diff、与旧图对比；恢复 `L_CharSelect` 场景机位；门禁。
- 盲区：外景两帧目视只能定性确认形态合理（无原作同机位截图逐像素对照）；动画相位/速度仍为 ANM 30 fps 推导；花瓣循环首尾不闭合（数据自身）；占位 `Materials/` 仍生成未删；ANM 第四轨 morph/UV 未做；灯光/机位未变；未打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 575 节；验收：`PROP_ANIM: PASS models=7 animated=11 static=25`、`PROP_ANIM_SKIN_VERIFY: PASS (7 models: bind_err<=8.9e-07; bind_bbox_err<=1e-06 m; old_bind_err 1.92..424)`、`CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)`、`CHARMAKE_SCENE: PASS failures=0`、`PROP_ANIM_PIE: PASS animated=11 … moved=11 problems=0`、`CHARMAKE_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/prepare_103_prop_anim.py`（IBM 按 glTF 节点 TRS 层级求逆 + 列主序 + `skin_bind_max_error` 自检/stats）、`Saved/CharMakePropAnim/*`（重生成 7 glTF）、删并重导 `Content/Moxiang/Skeletal/CharMakeProps` 7 模型 38 文件（`L_CharMake` 重建 65 actors）；探针 `lxj533_verify_prop_anim_skin.py`、恢复脚本、截图 `LXJ533_exterior_a/b.png`；文档 §33 + §8 更正。
- 盲区：外景仅定性对比旧图（新图树/花/灯笼归位合理）；相位/速度沿用 ANM 推导；占位 Materials 未删；morph/UV 未做；未打包。
- 完整证据：`Docs/NEXT-SESSION.md` 第 575 节。
