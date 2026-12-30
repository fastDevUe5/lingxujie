# 任务卡：LXJ-697（P0-01 原始客户端复刻计划与 8 维/26 缺口台账）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_replica_plan`；基线提交：`9277b292`
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

落盘 `Docs/plans/original-client-replica-plan.md` 与机器台账 `Docs/plans/original-client-replica-gaps.json`，并交付 `Tools/audit_original_client_plan.py`，使 8 维、26 缺口、5 阶段、16 个 C/A 静态 P0 顺序、10 个 B `needs_owner` 与 11 张 P0 卡可机器审计。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节
- `Docs/reports/LXJ-694-original-client-replica-route.md`
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md`
- `Docs/plans/original-client-replica-plan.md`

## 允许修改

- `Docs/plans/original-client-replica-plan.md`
- `Docs/plans/original-client-replica-gaps.json`
- `Tools/audit_original_client_plan.py`
- `Docs/tasks/LXJ-697-p0-semantics-ledger.md`
- `Docs/reports/LXJ-697-p0-semantics-ledger.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等工程验证资产。
- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序。
- 不把 `hypothesis_only`/`partial`/`blocked` 写成 `verified`；B 类只登记 `needs_owner`，不混入静态 P0 顺序。
- 不扩大任务；同一问题两轮无新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 按 8 维 + 26 缺口形成 P0–P4 阶段计划，写清每阶段范围/输入/产出/验收/依赖/可补细节/硬边界。
2. 建统一 JSON 台账：阶段、8 维、C01–C04/A01–A12/B01–B10、静态执行顺序、11 张 P0 卡、连续执行与 150 轮 goal 协议。
3. 写只读审计脚本并对 8/26/5/16/10/11 计数、状态、依赖与硬边界做机器检查。
4. 写报告与交接；完成后继续 P0-02，不停等逐卡放行。

## 验收命令与期望

```bash
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：计划/台账/脚本三者一致；计数与静态状态正确；B 不阻塞非 B 阶段；硬边界写入计划；P0 任务顺序/依赖/映射可查。
- 盲区：不是运行时语义证明；不验证原版资产内容；`--strict` 要等 11 张 P0 卡全完成才应通过；未导入/修改任何 UE 资产。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 + 指针提交（见 git log）；验收：`ORIGINAL_CLIENT_PLAN: PASS ...`、`audit_recon_evidence RESULT: OK`、`PREFLIGHT: ready`；偏差与风险：`--strict` 预期未过，待全部 P0 卡完成。
- 完整证据：`Docs/reports/LXJ-697-p0-semantics-ledger.md` / `Docs/NEXT-SESSION.md` 交接节
