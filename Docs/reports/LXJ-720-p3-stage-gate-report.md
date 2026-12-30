# LXJ-720（P3-03）P3 静态阶段总门报告

日期：2026-12-30
任务卡：`Docs/tasks/LXJ-720-p3-stage-gate.md`
计划：`Docs/plans/original-client-replica-plan.md` §7.4
工具：`Tools/audit_original_replica.py`

## 1. 唯一目标与结论

在既有 `Tools/audit_original_replica.py`（P2 总门）上扩展 `--phase P3 --gate static --strict`，对 P3 已闭合的离线子集做只读交叉验收：重跑 P3-01/P3-02 子门与 P2 总门，独立校验 P3 前端账本、catalog 账本、B 台账与 UI 追溯来源哈希，并显式保留未闭合 holdout；不把离线适配写成原版运行时证明。

验收实测（2026-12-30）：

```text
ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0
ORIGINAL_REPLICA_P3_STATIC: SELF-TEST 44 false promotions rejected
ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0
```

结论：**P3 离线静态子集通过**；这不是「完整 P3 通过」——B01–B10 全部 `needs_owner`（10 条未决）、frontend 12 条 holdout 与 catalog 4 条 holdout（C03-H1..H4）全部保持未证（§5），`staging_only=true`、`column_identity_proven=false`、`formal_import_admitted=false`、`runtime_claims=0` 不变。

## 2. 工具实现（`Tools/audit_original_replica.py`）

- 只读；不运行 UE、不写资产、不改任何账本/子门；P2 既有路径与输出不变。
- **子门重跑**（`sys.executable` 子进程，检查退出码与 `--strict` 精确 PASS 行）：
  - `Tools/original_import/p3_frontend.py --check`
  - `Tools/original_import/p3_catalog.py --check`
  - `Tools/audit_original_replica.py --phase P2 --strict`（复核 P2 总门）
- **独立账本交叉校验**（不只看子门 PASS 行）：加载 `Assets/OriginalClient/manifests/p3-frontend-ledger.json`、`Assets/OriginalClient/manifests/p3-catalog-ledger.json`、`Docs/recon/b-needs-owner.json`，核对：
  - 身份/范围/verdict：`LXJ-718/p3_offline_frontend`、`LXJ-719/p3_offline_catalog`，`phase=P3`、`verdict=pass`；
  - 前端策略：`evidence_grade=offline_adaptation`、`runtime_claims=0`、不导正式、未执行原客户端、`legacy_polling_refs=0`、10 条 policy 键；计数 `states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0`；状态机核长度；24 条 ui_bindings 字段齐全、panels={creation,flow,gamemode,login,select}、kinds={button,flow_gate,scene_ready}、`verified=offline`；flow_runtime accept 且 reject_log_present；evidence.tests `total_failed=0`、`total_completed>=176`、expected5/offline_frontend_completed5/failed0；holdouts≥12；`b_needs_owner=10`、`unapproved_b_claims=0`；
  - catalog 策略：`staging_only=true`、`column_identity_proven=false`、`formal_import_admitted=false`、`runtime_claims=0`、未执行原客户端、`network_enabled=false`、`evidence_grade=offline_shape_only`、display_fields 恰为 7 个已证字段、holdout_ids 恰为 C03-H1..H4；source_checks tables110/decoded110/blocked0/uniform86/varying24；110 条 catalog_refs 的 logical_path 非空唯一且 shape_sha256 为 64 hex；UMG `/Game/OriginalClient/P3/ui/WBP_P3Catalog`、`visible_in_pie=false`；build ok/verdict pass/entry_rows110/marker `P3_CATALOG_BUILD_RUN`；readback ok/verdict pass/read_only true/save_api_called false/build_api_called false/datatable_assets []/shown_fields7/column_semantics0/entries110/source_match110；
  - B 台账：`Docs/recon/b-needs-owner.json` status needs_owner、`runtime_permitted=false`、`owner_approval_required=true`、observed_runtime_evidence 空；B01–B10 每条 needs_owner、`runtime_admitted=false`、`runtime_observation_recorded=false`、owner_decision pending；`runtime_admitted=true` 计入 `unapproved_b_claims` 必须为 0；
  - UI 追溯来源：frontend 账本 sources 中 `Assets/OriginalClient/manifests/p2-ui-ledger.json` 恰 1 条且 sha256/byte_size 与磁盘一致（实测 sha 前缀 `9af890e99a0b`、22880 字节）；
  - holdout 条目不得 `formal/imported/admitted/verified=true`，不得出现 formal/verified 状态；P3 holdout 无 detail 字段。
- **fail-closed**：任一子门非 0/缺 PASS 行、账本缺失或字段不符，打印 `ORIGINAL_REPLICA_P3_STATIC: FAIL (N issues)` 与逐条原因并 exit 1；PASS 行只在全部检查通过后打印。`--phase P3` 不带 `--gate static` 或 P2 带 `--gate` 打印 usage 并 exit 2。
- **证据**：每次（非 self-test）写 `Saved/OriginalClient/p3-03/audit-output.json`（verdict、strict、card、gate、line、facts、holdout_ids、三个子门命令/rc/line_found/stdout_tail、errors、账本/UI 来源/工具 sha256/字节数、policy_note 声明 static 离线子集非运行时证明）。本次实测：`verdict=pass`、`errors=[]`、三个子门 `rc=0, line_found=true`、facts={offline_frontend:1, ui_from_original:1, catalog_refs:110, b_needs_owner:10, unapproved_b_claims:0, holdouts:{frontend:12, catalog:4}}。
- **负例自测**（`--self-test`）：先断言基准 0 错，再在内存深拷贝上做 44 条变异——子门 rc/行缺失 6、frontend 账本 14、catalog 账本 13、B 台账 7、UI 追溯哈希 4——全部必须被拒；实测 `44 false promotions rejected`。

## 3. 验收命令与实测输出

```text
py Tools/audit_original_replica.py --phase P3 --gate static --strict
ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0

py Tools/audit_original_replica.py --phase P3 --gate static --self-test
ORIGINAL_REPLICA_P3_STATIC: SELF-TEST 44 false promotions rejected

py Tools/audit_original_replica.py --phase P2 --strict
ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0

py Tools/original_import/p3_frontend.py --check
ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0

py Tools/original_import/p3_catalog.py --check
ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0

py Tools/audit_original_replica.py --phase P3 --strict        # 缺 --gate
[exit 2] usage: --phase P3 requires --gate static

py Tools/audit_original_replica.py --phase P2 --gate static --strict
[exit 2] usage: --gate is only valid with --phase P3

py Tools/preflight.py
PREFLIGHT: ready

bash Tools/log_scan.sh
RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)

bash Tools/audit_tooling.sh
RESULT: clean

py Tools/audit_data.py
skill doc       : matches FIXED_PAYLOAD_17      # 另有 1 条既有历史输入哈希差异，非本块引入

py Tools/harvest_skill.py --check
class register is up to date
```

## 4. 覆盖范围与盲区

- 覆盖：P3 三个子门在本机当前磁盘状态下的真实执行结果（退出码与精确 PASS 行）；P3 两份账本与 B 台账的策略/计数/隔离/追溯哈希/holdout 未证状态与证据文件的交叉一致性；P2 总门回归；44 条负例变异全部被拒；P3 参数错用 exit 2。
- 盲区（如实声明）：
  - 总门不重新执行 UE 转换/导入/读回/建图，不重新渲染 PIE/截图，不启动编辑器；它依赖子门账本、子门自身证据文件与既有 UE 运行记录（LXJ-718/719 报告）；
  - 不验证原客户端运行时、B01–B10 运行时观察、A09 HFL、A11 UI 语义、C03 列语义/列身份与任何正式导入；
  - 不重跑 C++ 自动化测试（`Tools/RunTests.ps1` 需打开编辑器；本卡只改纯 Python，LXJ-719 已记录 completed=181 failed=0）；
  - `--gate static` 明确只覆盖静态离线子集，`policy_note` 已声明不等于原版运行时证明；未改动研究区/计划缺口账本中的 P3 状态字段。

## 5. 未闭合 holdout 与 owner 待决

- P3 前端 holdout：12 条，全部保持 holdout 未标 formal/verified。
- P3 catalog holdout：4 条，`C03-H1`..`C03-H4`（列语义/列身份未证，0 列接入 DataTable/玩法）。
- B 台账：`B01`..`B10` 全部 `needs_owner`，`runtime_admitted=false`、`runtime_observation_recorded=false`、`owner_decision=pending`，不进入 P3 验收声明。
- 下一候选（未开工）：`owner_b01_b10_decisions`、`residual_semantics_holdouts`，见 `Docs/workflow/current.json`。

## 6. 与卡片的偏差

- 验收命令中缺 `--gate` 的负用法实测输出为 `usage: --phase P3 requires --gate static`（exit 2），与卡一致。
