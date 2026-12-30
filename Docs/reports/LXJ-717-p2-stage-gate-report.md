# LXJ-717（P2-04）P2 阶段总门报告

日期：2026-12-30
任务卡：`Docs/tasks/LXJ-717-p2-stage-gate.md`
计划：`Docs/plans/original-client-replica-plan.md` §6.4 / §6.5
工具：`Tools/audit_original_replica.py`

## 1. 唯一目标与结论

实现计划 §6.4 的计划命令 `py Tools/audit_original_replica.py --phase P2 --strict`，对 P1 阶段门与 P2-01/P2-02/P2-03 三个子门做只读交叉验收，并按 §6.5 显式保留未闭合 holdout。

验收实测（2026-12-30）：

```text
ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0
ORIGINAL_REPLICA_P2: SELF-TEST 36 false promotions rejected
```

结论：**P2-04/P2-01..03 的已闭合子集通过**；这不是「完整 P2 通过」——A09（HFL/建筑 UV 等）、A11（布局/字体/事件等语义）、材质/贴图绑定、运行时等 21 条 holdout 全部保持未证（见 §5），`staging_only=true`、`formal_import_admitted=false` 不变。

## 2. 工具实现（`Tools/audit_original_replica.py`）

- 只读；不运行 UE、不写资产、不改任何账本/子门。
- **子门重跑**：以 `sys.executable` 子进程执行并检查退出码与期望 PASS 行（`--strict` 要求完整行）：
  - `Tools/original_import/p2_character.py --check`（P2-01）
  - `Tools/original_import/p2_scene.py --check`（P2-02）
  - `Tools/original_import/p2_ui.py --check`（P2-03）
  - `Tools/audit_original_import.py --phase P1 --strict`（P1 阶段门）
- **独立账本交叉校验**（不只看子门 PASS 行）：加载
  `Assets/OriginalClient/manifests/p2-character-ledger.json`、`p2-scene-ledger.json`、`p2-ui-ledger.json`，核对：
  - 身份/范围/verdict：`LXJ-714/p2_character_sample`、`LXJ-715/p2_scene_sample`、`LXJ-716/p2_ui_panel_sample`，`phase=P2`、`verdict=pass`；
  - 策略：`staging_only=true`、`formal_import_admitted=false`、`runtime_claims=0`、UI `semantic_claims=0`、`headless=true`、`visible_window=false`、不导材质/贴图、不覆盖既有资产、`require_real_umg/build_with_official_umg/no_self_made_widgets=true`；UI `allow_candidate_only=false`；包数上限 ≤12；
  - 闭合计数：角色 `animation_readback=animation_expected>=3`（实为 4）、`skeleton.bone_count=66`、`mesh.slot_count=41`、地图 `skeletal_mesh_actor_count=1`；场景 8 个 StaticMesh 包、`asset_count=8`、`readback_ok_count=8/8`、`static_mesh_actor_count=36`、`placements_ok=36`、地图创建+保存；UI `source.corpus.files=decoded=220`、`candidates_passing=1`、`import.counts` 2 包（DataTable+WidgetBlueprint）、`readback.checks` 6 项全 true、`static_tree.has_widget_tree=true`、widget_count≥1、exported_rows 非空、`evidence_grade.layout_font_events_runtime=hypothesis_only`；
  - 隔离根：包 `object_path` 必须在 `/Game/OriginalClient/P2/boss01_sample/`、`/Game/OriginalClient/P2/scene103/`、`/Game/OriginalClient/P2/ui/`，地图在 `/Game/Maps/OriginalClient/`；
  - holdouts：每份非空且条目有 `id/detail`，不得 `formal/imported/admitted/verified=true`，不得出现 formal/verified 状态；
  - 占位：各账本 `placeholder_refs` 必须为 0（场景地图 `placeholder_refs=[]` 空列表）；对 import 包与地图 actor/网格/动画路径扫描 `/Engine/BasicShapes/`、`/Game/LingXuJie/Placeholder` 前缀，命中即失败；
  - 未证项：`unproven_formal` 统计各账本 `formal_import_admitted=true` 与 holdout 被标 formal/imported/verified 的次数，必须为 0。
- **fail-closed**：任一子门非 0/缺 PASS 行、账本缺失或字段不符，打印 `ORIGINAL_REPLICA_P2: FAIL (N issues)` 与逐条原因并 exit 1；PASS 行只在全部检查通过后打印。
- **证据**：每次（非 self-test）写 `Saved/OriginalClient/p2-04/audit-output.json`（verdict、facts、holdout_ids、四个子门命令/rc/line_found/stdout_tail、errors、账本与工具 sha256/字节数）。本次实测：`verdict=pass`、`errors=[]`、四个子门 `rc=0, line_found=true`。
- **负例自测**（`--self-test`）：在内存深拷贝上做 36 条变异（子门 rc=1/缺行/篡改行；角色动画<3、骨骼数、槽数、formal/staging/runtime、holdout imported、占位、card、越界包；场景读回/摆件数、staging/runtime/verdict、占位、holdout 状态、占位 mesh、地图占位列表非空；UI semantic/formal/staging、解码数、static_tree 失败、panel_id 空、布局语义被提升、holdout formal、占位资产、card 篡改），全部必须被拒；实测 `36 false promotions rejected`。

## 3. 验收命令与实测输出

```text
py Tools/audit_original_replica.py --phase P2 --strict
ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0

py Tools/audit_original_replica.py --phase P2 --strict --self-test
ORIGINAL_REPLICA_P2: SELF-TEST 36 false promotions rejected

py Tools/original_import/p2_character.py --check
ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0

py Tools/original_import/p2_scene.py --check
ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0

py Tools/original_import/p2_ui.py --check
ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0

py Tools/audit_original_import.py --phase P1 --strict
ORIGINAL_IMPORT_P1: SELF-TEST 33 false promotions rejected
ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0

py Tools/preflight.py
PREFLIGHT: ready
```

## 4. 覆盖范围与盲区

- 覆盖：P1 门 + P2-01/02/03 子门在本机当前磁盘状态下的真实执行结果（退出码与期望行）；三份 P2 账本的策略、计数、隔离根、占位引用、holdout 未证状态与证据文件的交叉一致性；负例变异全部被拒。
- 盲区（如实声明）：
  - 总门不重新执行 UE 转换/导入/读回/建图，不重新渲染 PIE/截图；它依赖子门账本、子门自己的证据文件与既有 UE 运行记录（各子卡报告）；
  - 不验证运行时玩法、皮肤变形、材质/贴图绑定、A09 HFL/建筑 UV 与 A11 布局/字体/事件语义；
  - `Tools/RunTests.ps1`（计划 §6.4 的既有回归项）未在本卡重跑；本卡不改 C++ 测试，之前 P2 子卡报告也未运行它——如需全量自动化回归须另行执行并记录；
  - `Tools/audit_original_replica.py` 未改动 `Docs/plans/original-client-replica-gaps.json` 中 P2 状态字段（本卡只作阶段门，不重写研究区/计划缺口账本）；A09/A11 等仍为 `hypothesis_only`/显式 holdout。

## 5. 未闭合 holdout 汇总（21 条，均保持 holdout，未写成正式）

- P2-01（7）：`P2_01_material_binding_unproven`、`P2_01_texture_binding_unproven_candidate_excluded`、`P2_01_animation_runtime_unproven`、`P2_01_skin_weights_runtime_unproven`、`P2_01_diagnostic_camera_not_original_camera`、`P2_01_mesh_fidelity_not_pixel_verified`、`P2_01_staging_only_not_formal_import`。
- P2-02（8）：`P2_02_material_binding_unproven`、`P2_02_texture_binding_unproven`、`P2_02_arch_stm_excluded`、`P2_02_terrain_hfl_excluded`、`P2_02_diagnostic_camera_not_original_camera`、`P2_02_runtime_unproven`、`P2_02_mesh_fidelity_not_pixel_verified`、`P2_02_staging_only_not_formal_import`。
- P2-03（6）：`P2_03_layout_semantics_unproven`、`P2_03_rendering_unproven`、`P2_03_events_unproven`、`P2_03_display_text_is_token`、`P2_03_widget_mapping_is_presentation`、`P2_03_other_219_files_not_converted`。
- 更上层 P0 缺口：A09（HFL/建筑 UV）、A11（UI 布局/字体/事件等）仍 `hypothesis_only`/holdout；B01–B10 仍 `needs_owner`；不进入 P2 验收声明。

## 6. 改动文件

- 新增 `Tools/audit_original_replica.py`（P2 阶段总门）。
- 新增 `Docs/reports/LXJ-717-p2-stage-gate-report.md`（本报告）。
- 新增运行证据 `Saved/OriginalClient/p2-04/audit-output.json`（Saved 不入库）。
- 更新 `Docs/tasks/LXJ-717-p2-stage-gate.md`（卡结果）。
- 更新 `Docs/NEXT-SESSION.md` 新节与 `Docs/workflow/current.json`（经 `py Tools/handoff.py --spec Saved/scratch/handoff.json`）。
- 未修改 P1/P2-01/P2-02/P2-03 的资产、地图、账本、schema、计划与证据。
