# 任务卡：LXJ-720（p3_stage_gate）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`p3_stage_gate`；基线提交：`8488eea7`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写报告文件。

## 唯一目标

在 `Tools/audit_original_replica.py` 中新增 **P3 静态阶段总门**：`--phase P3 --gate static --strict` 输出
`ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0`，
汇总 P3 已闭合的离线子集（LXJ-718 前端状态机 + UI 绑定、LXJ-719 shape-only 目录浏览）与残余 holdout／B01–B10，
任何未批准 B 项或 holdout 被说成运行时/已验证，或 P2 子门回归，都必须 fail-closed（exit 1）；
并提供 `--self-test`（≥12 个负例变异全部被拒）。不改变 P2 总门的既有输出。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（第 762 节）
- `Docs/plans/original-client-replica-plan.md` §7.4（P3 验收与静态门要求）
- `Tools/audit_original_replica.py`（现有 P2 总门实现）、`Tools/original_import/p3_frontend.py`、`Tools/original_import/p3_catalog.py`
- `Assets/OriginalClient/manifests/p3-frontend-ledger.json`、`p3-catalog-ledger.json`、`Docs/recon/b-needs-owner.json`
- `Docs/reports/LXJ-717-p2-stage-gate-report.md`（同系列报告格式）

## 允许修改

- `Tools/audit_original_replica.py`（只扩展，不改 P2 既有账本/期望行/退出语义）
- `Docs/tasks/LXJ-720-p3-stage-gate.md`、`Docs/reports/LXJ-720-p3-stage-gate-report.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（经 `handoff.py`）
- `Saved/OriginalClient/p3-03/audit-output.json`（运行证据，`Saved/` 不入库）

## 禁止

- 不改 `Assets/OriginalClient/manifests/p3-*.json`、`Docs/recon/b-needs-owner.json`、P1/P2 冻结文件、`Content/`、`Source/`、`Config/`、`Tools/build_*.py`、其他工具脚本；
- 不新增反射类型、不编译 C++、不关闭/重启编辑器、不运行 UE/GUI、不联网；
- 不把离线适配（`evidence_grade=offline_adaptation` / `offline_shape_only`）表述为原版运行时证明；不升级 B01–B10、12 条 UI holdout、C03-H1..H4；不改阈值或删既有测试；
- 不扩大任务；同一问题两轮没有新证据就停并写卡点报告。

## 执行步骤

1. 读 `Tools/audit_original_replica.py` 与 P3 两个账本/B 台账，定下独立交叉校验字段（非仅转述子门 stdout）：P3 账本声明字段、子门期望行、B 台账 10 条 needs_owner、UI 追溯来源 `p2-ui-ledger.json` 的 sha256/byte_size 与磁盘一致、`ui_bindings` 24 条 `verified=true & evidence_grade=offline_adaptation`。
2. 扩展 `audit_original_replica.py`：`--phase` 增 `P3`；`--phase P3 --gate static` 才合法；子门子进程跑 `p3_frontend.py --check`、`p3_catalog.py --check`、`audit_original_replica.py --phase P2 --strict` 并比对精确 PASS 行；把独立校验发现的问题并入 issues；`--strict` 下任何问题 exit 1；成功写 `Saved/OriginalClient/p3-03/audit-output.json` 并打印期望行。
3. 实现 `--self-test`（≥12 负例，对内存副本变异：P2 子门缺失/FAIL、前端 verdict/network_refs/offline_adaptations/b_needs_owner/unapproved_b_claims/runtime_claims、目录 verdict/column_semantics/datatable_imports/shape-only、B 台账 status/runtime_admitted、UI 追溯 sha 不一致等），逐个断言被拒；输出 `ORIGINAL_REPLICA_P3_STATIC: SELF-TEST <N> false promotions rejected`。
4. 写报告 `Docs/reports/LXJ-720-p3-stage-gate-report.md`；跑全部验收命令；写 `Saved/AgentScratch/handoff.json` 后 `py Tools/handoff.py` 收尾。

## 验收命令与期望

```bash
py Tools/audit_original_replica.py --phase P3 --gate static --strict
# ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0

py Tools/audit_original_replica.py --phase P3 --gate static --self-test
# ORIGINAL_REPLICA_P3_STATIC: SELF-TEST <N> false promotions rejected   (N>=12)

py Tools/audit_original_replica.py --phase P2 --strict
# ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0

py Tools/original_import/p3_frontend.py --check
# ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0

py Tools/original_import/p3_catalog.py --check
# ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
```

（一个负例未被拒时 `--self-test` 必须打印真实 FAIL 并 exit 1；`--phase P3` 不带 `--gate static` 必须 exit 2 并说明用法。）

## 覆盖范围与盲区

- 覆盖：P3 静态总门对三个子门实时重跑并精确比对 PASS 行；独立（不依赖子门 stdout）校验 P3 前端/目录账本的关键声明字段、B01–B10 全部 needs_owner 且 `runtime_admitted=false`、UI 追溯来源 `p2-ui-ledger.json` 的 sha256/字节数与磁盘一致；汇总计数（offline_frontend/ui_from_original/catalog_refs/b_needs_owner/unapproved_b_claims）；`--self-test` 证明变异会被拒；证据落盘 `Saved/OriginalClient/p3-03/audit-output.json`。
- 盲区：这是**静态/离线**门——不证明原版客户端被执行、不产生原版运行时证据、不验证 UE 内 UMG 树的实际渲染或 PIE 可见性；不重新验证 P3 子门内部每一项的推导，只验证其账本声明与子门 PASS 行一致；`ui_from_original` 只表示 UI 绑定追溯的原版 UI 数据账本文件哈希与磁盘一致；子门内部负例覆盖由各自 `--self-test` 承担（本卡只要求调用）。不联网、不运行 UE。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见工作提交（`git log` 中 `LXJ-720 P3-03`）；`py Tools/audit_original_replica.py --phase P3 --gate static --strict` 输出 `ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0`。
- 验收：`--self-test` 输出 `ORIGINAL_REPLICA_P3_STATIC: SELF-TEST 44 false promotions rejected`（44 条负例全拒）；`--phase P2 --strict` 原 PASS 行不变；`--phase P3` 缺 `--gate` 与 P2 带 `--gate` 均 exit 2；`p3_frontend.py --check`、`p3_catalog.py --check` 原 PASS 行不变；preflight ready、log_scan RESULT: 0、audit_tooling RESULT: clean、skill doc matches FIXED_PAYLOAD_17、harvest_skill up to date；证据 `Saved/OriginalClient/p3-03/audit-output.json`（verdict pass、errors 0）。
- 偏差与风险：未改 P2 输出路径与任何账本/资产，未运行 UE、未改 C++、未重跑 `RunTests.ps1`；`--gate static` 只覆盖磁盘静态离线子集，不是原版运行时证明；`audit_data.py` 仍 1 条既有研究区输入哈希差异（非本块引入）。
- 盲区：B01–B10 仍全部 needs_owner、runtime_admitted=false；frontend 12 条 holdout 与 C03-H1..H4 保持未证；不验证 UE UMG 实际渲染/PIE 可见性、列语义、正式导入与任何运行时行为。
- 完整证据：`Docs/NEXT-SESSION.md` 第 763 节 / `Docs/reports/LXJ-720-p3-stage-gate-report.md`
