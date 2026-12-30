# 任务卡：LXJ-713（P1-06 boss01 回归／批处理协议／P1 阶段总门）

> owner/agent：`lead`
> 等级：L2 核心（阶段验收门）
> 状态：`done`
> scope：`original_client_p1_stage_gate_boss01_regression`

## 唯一目标

执行 `Docs/plans/original-client-replica-plan.md` §5 的 P1-06：在 P1-05 门禁之上补齐 boss01 样本回归、批处理协议证据与 P1 阶段总门，使 `py Tools/audit_original_import.py --phase P1 --strict` 输出 `ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0`，并写 `Docs/reports/LXJ-713-p1-stage-report.md`；严格保留 holdout 与 staging_only，不把未证项写成正式，不导入 candidate DDS，不自产替代资产。

## 先读

1. `Docs/workflow/current.json`（LXJ-712 完成后 next_task 指向本卡）。
2. 本卡。
3. `Docs/NEXT-SESSION.md` 最新一节（定位 `^## 7`），上一卡报告 `Docs/reports/LXJ-712-p1-holdout-staging-owner-gates-report.md`。
4. `Docs/plans/original-client-replica-plan.md` §5（尤其 §5.4 证据要求、§5.7 硬边界）。
5. `Tools/audit_original_import.py`（LXJ-708 写，`--phase P1` 现为桩实现）、`Tools/original_import/gates_p1.py`、`Assets/OriginalClient/manifests/p1-gate-ledger.json`。
6. `Docs/recon/p1-entry-list.json`（P1-06 条目 + 正式语义 9 / staging_only 4 / holdout 13 列表）。
7. `Docs/reports/LXJ-696-original-client-boss01-sample.md` 与 `Tools/lxj696_convert.py` 头部（boss01 回归基线与验收行）。

## 允许修改

- `Tools/audit_original_import.py`（扩展 `--phase P1` 与 `--strict`；保留 `--manifest-only` 行为与 15 个负例）。
- `Tools/original_import/` 下新增/调整 P1 回归与批处理协议辅助脚本（如 `batch_protocol_p1.py`）。
- `Assets/OriginalClient/manifests/p1-stage-gate.json` 与 `p1-stage-gate.schema.json`（或并入既有 ledger，但不得改写既有 ledger 的既有字段值）。
- `Docs/reports/LXJ-713-p1-stage-report.md`。
- `Docs/tasks/LXJ-713-p1-stage-gate.md`（本卡）与收口所需 `Saved/AgentScratch/`、`Saved/AgentScratch/handoff.json`。
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅经 `py Tools/handoff.py --spec ...` 写指针提交）。

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊。
- 不改固定源（`Assets/OriginalClient/manifests/source-manifest.json` 固定 21 源/2 根）、不导入 `boss_mob01.dds`（candidate-only）。
- 不删除/迁移/覆盖方块工程验证资产；不改 `Content/` 下既有资产；不重新导入或重写 `/Game/OriginalClient/P1` 的 7 个已导入包（仅只读校验）。
- 不自产替代资产、不归一化零权重、不删除 `BLK-002`。
- 不把 staging_only/holdout 写成 verified/formal；不把 staging 写成已验证 UDataTable 玩法字段。
- 不开 GUI 编辑器做批量保存；不启动可见编辑器窗口（headless `UnrealEditor-Cmd.exe -unattended -nop4 -nosplash -nullrhi -NoSound` 可只读调用）。
- 不导入任何额外资产（P1 总导入 7 包 ≤12）。

## 执行步骤

1. `py Tools/preflight.py` → 期望 `PREFLIGHT: ready`。
2. 回归基线：跑 `py Tools/lxj696_convert.py` 确认 `LXJ696_CONVERT: PASS ... deterministic=True`（boss01 样本转换未退化）；对照 `Assets/Moxiang/ue_import/LXJ696/` 输出与 LXJ-696 基线 SHA（写入 stage gate 账本 `boss01_regression` 字段：convert pass、deterministic、sha 或复用既有证据时给出对照）。
3. 批处理协议：按 §5.4 记录规则与本次实测：P1 实际 2 job / 7 包 ≤12 → 未触发 >12 全量批处理，记录 `batch_protocol{threshold:12, pilot_packages:7, full_run_triggered:false, editor_gui_batch_save:false, headless_cmd:true}` 及依据；若发现 >12 需要，则按卡止损走 headless 官方 commandlet 并记录（不得 GUI 批量保存）。
4. 扩展 `Tools/audit_original_import.py --phase P1 [--strict]`：
   - 读取并交叉校验：source-manifest（21 源/2 根/candidate-only 1/unresolved 0）、conversion-ledger（deterministic 2/2 各 job）、ue-import-ledger（7 包 ≤12、staging_only=true、formal_import_admitted=false、candidate 未导入）、ue-native-readback-ledger（identity 7/7、provenance 7/7、slot/skeleton/animation mapping、skeleton_mapping、anim_zero_tracks_unproven 保留）、p1-gate-ledger（6 门 PASS + 计数）、boss01 回归结果、batch protocol；
   - 输出 `ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0`；`--strict` 下任一 holdout 被升级、占位被计正式、candidate 被导入、包数 >12、provenance/identity 不符即 FAIL exit 1；
   - 内置 ≥12 条假通过负例自检并打印 `ORIGINAL_IMPORT_P1: SELF-TEST <N> false promotions rejected`。
5. 写 `Docs/reports/LXJ-713-p1-stage-report.md`（官方机制与源码出处、逐门断言与计数、boss01 回归证据、批处理协议、负例表、输入与盲区、硬约束核对）。
6. 收口：本卡结果改 `done`（≤5 行）、`git commit` 工作提交；跑 `py Tools/preflight.py` 与 `bash Tools/log_scan.sh`（`RESULT: 0`）；写 `Saved/AgentScratch/handoff.json`（status=done，next_task 空，next_candidates 指向 P2 候选 scope，依据为本阶段报告）并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；更新 timeline `p1-06 done`；`update_goal action complete` 结束 P1 goal。

## 验收命令与期望

```
py Tools/preflight.py
# 期望：PREFLIGHT: ready

py Tools/audit_original_import.py --manifest-only
# 期望：ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0
# 期望：ORIGINAL_IMPORT_P1: SELF-TEST 15 false promotions rejected

py Tools/lxj696_convert.py
# 期望：LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 animation=boss01_stand channels=52 targets=45 duration=2.000s
# 期望：LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.000s deterministic=True png=512x512

py Tools/audit_original_import.py --phase P1 --strict
# 期望：ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0

py Tools/original_import/import_ue.py --verify-existing
# 期望：P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0
# 期望：ledger=Assets/OriginalClient/manifests/ue-import-ledger.json assets=7

py Tools/original_import/readback_native.py --verify-existing
# 期望：P1_NATIVE_READBACK: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0
# 期望：ledger=Assets/OriginalClient/manifests/ue-native-readback.json read_only=true packages_unchanged=true anim_track_counts=boss01_stand:52,m_donew_base:n/a

py Tools/original_import/gates_p1.py --check
# 期望：P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0

py Tools/original_import/audit_p1_gates.py --all
# 期望：P1_GATES_AUDIT: SELF-TEST 12 false promotions rejected
# 期望：P1_GATES_AUDIT: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0
```

## 覆盖范围与盲区

- 覆盖：P1 阶段总门的文件账本交叉校验、boss01 转换回归、批处理协议记录、≥12 负例自检。
- 盲区：不验证运行时玩法语义（`runtime_claims=0` 保留）；不验证 UE 之外的客户端行为；不验证 21 源中未转换的其余 19 源；不覆盖 B01–B10 owner 决策（needs_owner 非阻塞）；不验证 staging 资产的玩法可用性。

## 止损

- 若 `audit_original_import.py --phase P1 --strict` 发现任一既有 ledger 与固定源/计划不符、或 boss01 回归退化、或需要新增导入/改资产才能通过：立即停手，不绕过、不伪造 PASS，写卡点报告（官方路径、命令、证据、2–3 个怀疑原因、建议 A/B），卡保持 in_progress 并说明 blocker。
- 若 `UnrealEditor-Cmd.exe` 只读验证失败或需要 GUI：记录原因，不重试可见编辑器。

## 交接

- 完成后写 `Saved/AgentScratch/handoff.json` 并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`，当前 `status=done`，`next_candidates` 指向 P2 范围的候选研究任务（依据本卡报告），以便 P1 阶段验收后由人选定下一阶段。

## 结果（≤5 行）

- 通过：`audit_original_import.py --phase P1 --strict` → `ORIGINAL_IMPORT_P1: SELF-TEST 33 false promotions rejected` + `PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0`（exit 0）。
- 六门逐一验收 PASS：manifest 21/2/1/0、conversion 2/2、UE import 7 包≤12、native readback identity 7/7、gates_p1 6 门 PASS（formal=9 staging=4 holdout=3 owner=10 runtime_claims=0）、LXJ696 回归 PASS deterministic=True（gltf 105662B / bin 165784B SHA 与 P1-02 一致）。
- 新增 `Assets/OriginalClient/manifests/p1-stage-gate.json` + schema 与 `Tools/original_import/stage_gate_p1.py`（33 负例），接入 `Tools/audit_original_import.py --phase P1`；报告 `Docs/reports/LXJ-713-p1-stage-report.md`。
- 硬边界保持：staging_only / formal_import_admitted=false / holdout / B01–B10 needs_owner 非阻塞，未联网、未运行原客户端、未改 Content 既有资产、未导入 candidate、未自产资产，批处理协议记录 2 job/7 包≤12 未触发全量。
- 证据详情见 `Docs/reports/LXJ-713-p1-stage-report.md` 与 NEXT-SESSION 第 756 节；P1 阶段总门通过。
