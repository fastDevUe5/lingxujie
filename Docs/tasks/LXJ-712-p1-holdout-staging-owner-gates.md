# 任务卡：LXJ-712（P1-05 holdout／staging／owner 门禁机器化）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_p1_holdout_staging_owner_gates`；基线提交：P1-04（`7881c889`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

把 P1-05「Enforce holdout/staging/owner gates」变成可重跑的**只读机器门禁**：从 `Docs/recon/p1-entry-list.json`、`Docs/recon/p0-stage-acceptance.json`、`Docs/recon/b-needs-owner.json`、各 `Docs/recon/*-contracts.json` 与 `Assets/OriginalClient/manifests/{source-manifest,conversion-ledger,ue-import-ledger,ue-native-readback}.json` 出发，逐项核对 A09 HFL formal terrain、A11 formal UI、C04 camera/scale、C02/C03 staging fields、A12 event mapping、A03 排除项与 B01–B10 运行时声明**全部保持 fail-closed**；核对**没有任何占位（引擎默认 `WorldGridMaterial`）、自产或候选源（`boss_mob01.dds`）被算作原版正式资产**；产出闭合 schema 的 `p1-gate-ledger.json`、独立审计（≥12 个假通过负例必须被拒）与报告。**本卡只读输入、不导入、不保存、不改任何 Content 资产。**

## 先读

- `Docs/recon/p1-entry-list.json`（`allowed_formal_semantics` / `staging_only` / `holdout_not_formal` / `excluded_semantics` / `owner_required` / `constraints`）。
- `Docs/recon/p0-stage-acceptance.json` 的 `items[]`（A/C/B 各项 disposition）与 `Docs/recon/b-needs-owner.json`。
- `Docs/recon/consumer-contracts.json`、`hfl-material-consumer-contracts.json`、`ui-tree-contracts.json`、`bin-staging-audio-contracts.json`、`geometry-skinning-contracts.json`。
- `Assets/OriginalClient/manifests/source-manifest.json`、`conversion-ledger.json`、`ue-import-ledger.json`、`ue-native-readback.json` 与对应 schema。
- `Tools/original_import/audit_native_readback.py`、`Tools/original_import/readback_native.py`（只作文档风格与只读口径参照）。
- `Docs/tasks/LXJ-711-p1-native-readback.md`、`Docs/reports/LXJ-711-p1-native-readback-report.md`。

## 允许修改

- 新建 `Tools/original_import/gates_p1.py`（只读生成/校验门禁账本）、`Tools/original_import/audit_p1_gates.py`（闭合 schema + 哈希 + 负例自测）。
- 新建 `Assets/OriginalClient/manifests/p1-gate-ledger.json` 与 `p1-gate-ledger.schema.json`。
- 新建 `Docs/reports/LXJ-712-p1-holdout-staging-owner-gates-report.md`、本卡、必要的 `Saved/AgentScratch/` 草稿。
- 更新 `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不导入、不保存、不覆盖、不删除任何 `Content/OriginalClient/P1/*` 资产；不跑 UE 编辑器/commandlet（本卡不需要）。
- 不修改 `Docs/recon/*.json` 与既有 ledger/schema（只读输入）；不改 P1-01..P1-04 的证据与哈希。
- 不把 holdout/staging/needs_owner 升级成 formal/verified/runtime_admitted；不修改候选源 `boss_mob01.dds` 的排除状态。
- 不联网、不运行原客户端、不绕反作弊、不生成自产/替代资产。

## 执行步骤

1. `py Tools/preflight.py`（期望 `PREFLIGHT: ready`）后，读各输入并固化门禁口径：把 P1-05 的 6 组门（formal 允许集固定、A09/A11/C04 holdout 仍 fail-closed、C02/C03/A03/A12 staging-only、B01–B10 needs_owner 非阻塞、占位/自产/候选源不计原版正式资产、零轨道/staging 保留）逐条写成可判定断言。
2. 实现 `Tools/original_import/gates_p1.py`：只读加载上述输入；对每个输入记录路径与 SHA-256；输出 `p1-gate-ledger.json`（确定性：无时间戳、键排序、换行统一），内容含 `schema_version/phase/card/inputs{path,sha256}/policy/gates[]/items{formal,staging,holdout,owner}/counts/verdict`。
3. 实现 `Tools/original_import/audit_p1_gates.py --all`：闭合 schema 校验 + 输入/账本哈希复算 + ≥12 个假通过负例（每个必须报对应错误子串）：把 holdout 提升为 formal、把 staging 标正式、把 B 项标 runtime_admitted、清空 observer 证据、把占位材质标成已证明原版材质、把 boss_mob01.dds 列进导入输入、把 staging ledger 改成 formal_import_admitted=true、改输入哈希、删 holdout 清单、把 A03 列入 formal、把 needs_owner 改成 approved、把 runtime_claims 改为非 0、把 m_donew 零轨道说成已证执行。
4. 跑验收命令并记录真实输出；写 `Docs/reports/LXJ-712-p1-holdout-staging-owner-gates-report.md`（输入表+哈希、门禁逐项判定与证据行、负例清单、覆盖与盲区）。
5. 收口：更新本卡结果与状态 `done`、timeline（p1-05 done / p1-06 active）、提交工作；创建 `Docs/tasks/LXJ-713-p1-stage-gate.md`（P1-06，in_progress）；写 `Saved/AgentScratch/handoff.json` 并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；随后进入 P1-06。

## 验收命令与期望

```bash
py Tools/original_import/gates_p1.py --write
# P1_GATES: WRITE Assets/OriginalClient/manifests/p1-gate-ledger.json
py Tools/original_import/gates_p1.py --check
# P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0
py Tools/original_import/audit_p1_gates.py --all
# P1_GATES_AUDIT: SELF-TEST 12 false promotions rejected
# P1_GATES_AUDIT: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：P1 入口合同与 4 份 P1 账本之间关于 holdout/staging/owner/占位/候选源/零轨道的**静态一致性**与哈希绑定（measured：文件内容+复算哈希）；负例自测证明审计对 12 类假通过会拒绝。
- 盲区：不证明运行时语义（蒙皮/播放/材质绑定/输入/镜头）；不重新运行 UE 导入或读回；不覆盖本卡未读的协议细节；B01–B10 仍需 owner 批准才可能有运行时证据；A/C 项静态合同本身不在本卡重证（由既有审计工具负责）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删负例、放宽闭合 schema 或伪造 PASS 掩盖；若输入间真实冲突，记录冲突并按 fail-closed 输出 FAIL。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写 `Saved/AgentScratch/section-p1-05.md`），再 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`gates_p1.py --write/--check` 输出 `P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0`，6 门共 173 条断言全为真。
- 审计：`audit_p1_gates.py --all` 输出 `P1_GATES_AUDIT: SELF-TEST 12 false promotions rejected` 与 `P1_GATES_AUDIT: PASS ...`。
- 产出：`Tools/original_import/gates_p1.py`、`audit_p1_gates.py`、`Assets/OriginalClient/manifests/p1-gate-ledger.json`、`p1-gate-ledger.schema.json`、`Docs/reports/LXJ-712-p1-holdout-staging-owner-gates-report.md`。
- 未启动 UE，未写 Content，未改动任何既有资产；完整证据见报告（NEXT-SESSION 下一节）。
