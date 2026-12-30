# 任务卡：LXJ-707（P0-11 P0 集成验收、缺口清单、阶段报告与门禁）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：P0-10 工作提交（`Docs/tasks/LXJ-706-p0-b-needs-owner.md`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

做 P0 阶段的只读集成验收：汇总 P0-01..P0-10 的 11 张卡与 16 个 C/A 项、8 维映射、10 个 B `needs_owner` 项，逐项写清静态状态、P0 处理、落点阶段、显式 holdout/闭合结论；创建机器可读的 `Docs/recon/p0-stage-acceptance.json`、P1 入口清单 `Docs/recon/p1-entry-list.json`、只读门禁 `Tools/audit_p0_stage.py` 和阶段报告 `Docs/reports/LXJ-707-p0-stage-report.md`。验收通过只表示 **P0 阶段门通过**（不表示 P1/P2 已完成、不表示任何 holdout 已闭合、不表示 B 已获批），之后按计划停止并向 owner 交付。

## 先读

- `Docs/plans/original-client-replica-plan.md` §1（8 维）、§2（16 项 C/A 映射）、§3（静态执行顺序）、§4（P0 行、门禁证据、硬边界）、§5（P1 输入/产出/验收/依赖）、§9（B needs_owner）、§10（连续执行/goal）。
- `Docs/plans/original-client-replica-gaps.json`（26 项 + 8 维的机器台账）。
- 8 个 consumer contract JSON 与 schema：`consumer-contracts.json`、`material-texture-contracts.json`、`geometry-skinning-contracts.json`、`animation-time-contracts.json`、`file-lookup-chx-contracts.json`、`bin-staging-audio-contracts.json`、`hfl-material-consumer-contracts.json`、`ui-tree-contracts.json`；`Docs/recon/b-needs-owner.json`。
- `Docs/reports/LXJ-697`…`LXJ-706` 的报告与任务卡；`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节。

## 允许修改

- `Docs/recon/p0-stage-acceptance.json`（新建）
- `Docs/recon/p1-entry-list.json`（新建）
- `Tools/audit_p0_stage.py`（新建）
- `Docs/reports/LXJ-707-p0-stage-report.md`（新建）
- `Docs/tasks/LXJ-707-p0-stage-acceptance.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序、不采集任何运行时样本/证据。
- 不改 `Docs/plans/original-client-replica-plan.md` 与既有 16 个 A/C 证据 JSON、已有契约/契约 schema、已有 holdout/结论；不删/迁移方块验证资产；不改 UE Content/C++/Python；不导入任何正式资产、不开始 P1/P2 工作。
- 不把 `hypothesis_only`/`blocked`/`partial`/`needs_owner` 改写成 `verified`/`closed`；不把 holdout 隐藏为通过；不把 B 未批写成已批准/已观察；不把 P0 门通过写成原版行为保真或 UMG/场景已完成。
- 不编造 commit 哈希、报告路径、审计输出、P1 入口或证据；所有计数从机器台账/实际文件读取。

## 执行步骤

1. 写 `Docs/recon/p0-stage-acceptance.json`（闭集）：
   - 顶层：`schema_version=1`、`stage="P0"`、`title="消费端语义补全"`、`plan`、`gate_status="pass"`、`gate_basis`（说明 residual 显式 holdout 不阻塞 P0 门但限制 P1 正式资产）、`runtime_permitted=false`、`runtime_observations=0`、`card_count=11`、`item_counts{static:16,needs_owner:10}`、`cards[11]`、`items[26]`、`dimensions[8]`、`b_policy`、`holdout_policy`、`p1_entry_list="Docs/recon/p1-entry-list.json"`、`restrictions`、`next_phase_goal`。
   - `cards` 恰为 LXJ-697..707（P0-01..P0-11）：`id/p0/card/report/status="done"/commits`（已存在卡可读回真实提交哈希）；P0-11 自身 commit 在收口时回填或写 `pending_handoff`（不得编造）；报告路径必须存在。
   - `items` 恰为 C01–C04 + A01–A12 + B01–B10：每项 `id/category/static_status/p0_card/p0_followup/landing_phase/landing_scope/disposition/remaining_holdouts[]/evidence[]`。`disposition` 只用 `contract_closed`、`contract_closed_with_holdout`、`blocked_with_explicit_holdout`、`needs_owner`；任何带 holdout/blocked 的项 `remaining_holdouts` 非空且写明具体未证语义；B 全部 `needs_owner`、`landing_phase="P0"`（仅登记）、`needs_owner=true`、`runtime_admitted=false`。A09、A11、C04 相机/比例等只能 `blocked_with_explicit_holdout` 或 `contract_closed_with_holdout`，不得写成全闭合；A03 保持排除/不伪造样本。
   - `dimensions` 恰为 D1–D8：`id/name/primary_phase/supporting_phases/p0_evidence/p1_entry_ref` 或等价字段；全部引用现有 P0 证据与 P1 入口。
   - `restrictions` 至少列：HFL 正式地形需 A09 闭合；UI 正式资产需 A11 闭合；C02/C03 只 staging；C04 相机/比例仅诊断；A12 事件 ID→播放调用 blocked；B 未批不得进入正式资产/玩法声明；不自产替换；不删方块验证资产。
2. 写 `Docs/recon/p1-entry-list.json`：`stage="P1"`、`status="ready_not_started"`、`entry_gate="P0_STAGE: PASS"`、`required_inputs[]`（plan、gaps ledger、stage acceptance、8 个契约+对应 schema、b-needs-owner、LXJ-697..707 报告、LXJ-696 工具/报告）、`first_tasks[]`（来源清单冻结、确定性转换 2/2、headless 官方导入+读回、provenance 门禁、holdout/staging、批量 pilot≤12）、`allowed_formal_semantics[]`、`staging_only[]`、`holdout_not_formal[]`、`owner_required[]`（B01–B10）、`constraints[]`。所有 `required_inputs` 路径必须存在；`status=ready_not_started` 不得宣称 P1 已开始/完成。
3. 写 `Tools/audit_p0_stage.py`（只读，`--all`）：加载 stage ledger、P1 entry、gaps ledger、计划表/B 台账与文件系统，检查闭集、计数、卡片/报告存在、disposition 合法、holdout 非空、B 全 needs_owner/无 runtime、A09/A11/C04 未升级、P1 入口路径存在且未提前声明正式 HFL/UI、无 runtime 证据/未编造。实现至少 14 个假通过负例（gate 失败、卡未 done、卡报告缺失、删项、重复项、A09 改 closed、A11 改 verified、C04 相机改 closed、B status approved、B runtime true、holdout 为空、landing 非法、P1 入口缺文件、P1 把 A09/HFL 进正式、注入运行证据、P0 报告缺失等）。输出固定：
   - `P0_STAGE: SELF-TEST 14 false gates rejected`
   - `P0_STAGE: PASS cards=11 items=26 static=16 needs_owner=10 gate=pass p1_ready=true`
4. 跑全部验收命令；写 `Docs/reports/LXJ-707-p0-stage-report.md`：范围、11 卡证据矩阵、26 项结论表（静态状态/P0 处理/落点/显式 holdout）、8 维映射、B 10 项 needs_owner、P1 入口清单（输入/首任务/禁止项）、门禁输出、盲区/证据等级、未闭合项与后续（A09 HFL、A11 UI、C04 相机/比例、A12 事件映射、C02/C03 staging、B deferred）、P0 门明确结论与停止/交接。明确不是 P1 开始、不是保真通过。
5. 更新卡状态 done + ≤5 行结果；本卡作为阶段末卡，用 `Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 NEXT-SESSION/current.json 指针提交）；将 timeline P0-11 标 done、更新 goal 状态（仅 P0 阶段验收完整通过后 `complete`）；停止并报告阶段结果，不继续 P1/P2，不等待逐卡放行。若 P0 阶段门确实无法通过（证据缺失/残余未判定），按真正 blocked 写清卡点并停，不把 gate 写成 pass。

## 验收命令与期望

```bash
py Tools/audit_p0_stage.py --all
# P0_STAGE: SELF-TEST 14 false gates rejected
# P0_STAGE: PASS cards=11 items=26 static=16 needs_owner=10 gate=pass p1_ready=true
py Tools/audit_b_needs_owner.py --all
# B_NEEDS_OWNER: SELF-TEST 12 false claims rejected
# B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/preflight.py
# PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 覆盖范围与盲区

- 覆盖：P0 阶段台账/卡/报告/契约的存在与闭集；26 项与 8 维映射完整性；C/A 状态与显式 holdout 结论；B 10 项 needs_owner 且无运行证据；P1 入口输入/首任务/禁止项完整性；14 个假通过负例。
- 盲区：不重新执行静态反汇编或重新证明 A/C 结论（引用已有证据与审计）；不验证 UE 资产/导入/运行时行为；不证明任何 B 行为；不开始 P1；P0 门通过不代表 P1/P2/P3/P4 完成。
- 证据等级：集成验收/台账审计（`documented` + 可复现审计门禁），不是运行时 `measured`；不把 holdout 当闭合，不把 B 当批准。

## 止损

若 11 张卡中存在未完成报告/契约/审计，或 26 项任一无法给出静态状态/P0 处理/落点/holdout 结论，或 P1 入口缺文件，应停在本卡并报真实 blocked，不得删项/改计数/升级状态伪造 PASS；B 未批本身不是 P0 阻塞。

## 交接

- 本卡为 P0 阶段门所在卡：完成后工作提交；`Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec ...`；更新 timeline 与 goal；报告只给 P0 结论/证据/剩余项/B 未决/下一步（≤15 行）。
- 阶段报告必须写“P0 阶段门通过（条件与残留见报告）”，不得写“原版复刻完成/UMG 完成/运行时保真通过”。

## 结果（≤5 行）

- **P0 阶段门通过（带显式 holdout/限制）**：`P0_STAGE: PASS cards=11 items=26 static=16 needs_owner=10 gate=pass p1_ready=true`，14 个假通过负例全部拒绝。
- 11 卡 done；26 项全部有静态状态/P0 处理/落点/显式 holdout（C/A 16：12 带 holdout 闭合 + 4 显式 blocked；B 10 needs_owner）；8 维映射完整；P1 入口 50 个输入存在、6 个首任务、`ready_not_started`。
- B01–B10 全部 `needs_owner`/无运行证据/不阻塞；A09 HFL、A11 UI、C04 相机比例、A12 事件映射仍显式 blocked/holdout，不宣称闭合。
- 实跑：`B_NEEDS_OWNER` PASS；`ORIGINAL_CLIENT_PLAN` PASS；`audit_recon_evidence` OK；`PREFLIGHT: ready`。证据与盲区见 `Docs/reports/LXJ-707-p0-stage-report.md` §3、§7、§8；本卡工作提交与交接提交在收口后补记。
- 下一步：按计划 §10 停止，不启动 P1/P2；P1 需 owner 另建阶段 goal，从 `Docs/recon/p1-entry-list.json` 的 P1-01 开始。卡末不编造 LXJ-707 工作提交/交接提交哈希，见后续 git log / current.json。
