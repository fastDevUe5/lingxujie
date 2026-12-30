# 任务卡：LXJ-698（P0-02 来源身份与引用闭包契约）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：`9277b292`
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

交付 P0-02 的机器契约 `Docs/recon/consumer-contracts.json`（先含 C01 来源身份、C02 引用闭包）、`Docs/recon/consumer-contracts.schema.json` 与 `Tools/audit_consumer_contracts.py`：任何无逐字节身份/来源/闭包证据的引用 fail-closed，不进入正式映射；`3.map`/`17.map` 与 65 个同 stem DDS 候选不得被记作已解析/完整闭包。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md` C01/C02 段
- `Docs/recon/c-c01.json`、`Docs/recon/c-c02.json`（只读真源证据）
- `Docs/recon/consumer-contracts.json`（本卡创建）

## 允许修改

- `Docs/recon/consumer-contracts.json`
- `Docs/recon/consumer-contracts.schema.json`
- `Tools/audit_consumer_contracts.py`
- `Docs/tasks/LXJ-698-p0-source-contracts.md`
- `Docs/reports/LXJ-698-p0-source-contracts.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等工程验证资产。
- 不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不改研究区固定源/原始字节。
- 不把 65 个 DDS 候选写成身份解析；不把 `3.map`/`17.map` 写成 complete；不把 identity resolution 写成 runtime binding；不把 `partial` 升级为 `verified`。
- 不扩大任务；同一问题两轮无新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 从 `c-c01.json` 提取 4 个根的身份/哈希/引用状态与全局闭包计数，从 `c-c02.json` 提取已证边界与 blocked 边界。
2. 写 `consumer-contracts.schema.json` 与 `consumer-contracts.json` 的 C01/C02 条目：provenance（pak/记录身份/源哈希/提取文件哈希）、解析规则、fail-closed 判定、正反样例、holdout 清单、证据路径。
3. 写只读审计 `Tools/audit_consumer_contracts.py`：校验 schema 形状、C01 根状态/计数/候选隔离、C02 边界、引用存在、禁止自产替换、未证项不得提升；并验证缺失引用样例会被 fail-closed 拒绝。
4. 跑审计与证据门禁，写报告与交接；完成后立即继续 P0-03。

## 验收命令与期望

```bash
py Tools/audit_consumer_contracts.py --gap C01
# CONSUMER_CONTRACT: PASS C01 (contract_only; roots verified=2 partial=2; dds_candidates=65 candidate_only)
py Tools/audit_consumer_contracts.py --gap C02
# CONSUMER_CONTRACT: PASS C02 (contract_only; verified_boundaries recorded; blocked holdouts kept)
py Tools/audit_consumer_contracts.py --all
# CONSUMER_CONTRACT: PASS (2 contracts; fail-closed negatives rejected)
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
```

## 覆盖范围与盲区

- 覆盖：契约 JSON/schema/审计一致；C01 四条根的哈希/闭包计数和 65 个同 stem DDS 候选的“候选非身份”状态被机器检查；缺失引用/歧义引用被拒绝的负例可复现；C02 只记录已证边界且未证 UI/宠物边界保留为 holdout。
- 盲区：不证明原客户端运行时绑定；不证明动画/材质槽语义；不导入或修改 UE 资产；不运行原客户端；C02 的 UI rect/锚点/文本 ID/完整宠物语料仍未证。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`a4797a59`（合同/schema/审计/报告）；验收 `CONSUMER_CONTRACT: PASS (2 contracts; fail-closed negatives rejected)`。
- 来源按 fail-closed 冻结：2 根 verified、2 根 partial、21 个必需文件 sha256、65 DDS 仅 candidate_only。
- 风险：合同只证静态来源与结构；运行绑定、UI 布局、宠物语料仍未证，未改 UE 或方块工程资产。
- 完整证据与盲区：`Docs/reports/LXJ-698-p0-source-contracts.md`。
