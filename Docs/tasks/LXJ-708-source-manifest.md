# 任务卡：LXJ-708（P1-01 固定首批样张源清单、身份与哈希闭包）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_p1_import`；基线提交：P0 阶段门通过（`50a6b7f5`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

从 P0 已验收的 C01 clean 身份闭包冻结首批样张 `boss01`、`m_donew` 的 21 个原始源文件：记录源路径、字节数、逐字节 SHA-256、格式、角色、证据等级、CHX 引用闭包与候选排除；建立闭集 schema、只读 manifest 审计（`--manifest-only`）和 15 个错误提升负例。本卡不转换、不导入、不改 UE 资产。

## 先读

- `Docs/plans/original-client-replica-plan.md` §5（P1 输入/产出/验收/边界）、§10（连续执行）。
- `Docs/recon/consumer-contracts.json` 的 C01 clean 根与 `verified_identity_sets`；`Docs/recon/p1-entry-list.json`。
- `Docs/reports/LXJ-696-original-client-boss01-sample.md`；`Tools/lxj696_convert.py`、`Tools/lxj696_import.py`、`Tools/lxj696_verify.py`（仅作下阶段参照）。
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节。

## 允许修改

- `Assets/OriginalClient/manifests/source-manifest.schema.json`（新建）
- `Assets/OriginalClient/manifests/source-manifest.json`（新建）
- `Tools/audit_original_import.py`（新建）
- `Docs/reports/LXJ-708-p1-source-manifest-report.md`（新建）
- `Docs/tasks/LXJ-708-source-manifest.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不改固定源/研究区原始字节。
- 不转换、不导入、不生成/替换任何 UE 资产；不修改 Content/C++/Python；不删除/迁移方块验证资产；不开始 P1-02 之后的工作。
- 不把 `candidate_only`（`boss_mob01.dds`）写入正式身份；不删 `unresolved_references`；不把 held-out/staging 样本提升为正式；不编造哈希或审计输出。

## 执行步骤

1. 运行 `Saved/AgentScratch/p1_manifest_probe.py` 从固定源与 C01 契约实算 21 个文件的字节数和 SHA-256，并尝试复算 `boss_mob01.dds`（候选排除）。
2. 写闭集 `source-manifest.schema.json` 与 `source-manifest.json`：2 个 clean 样张、21 个正式源文件、1 个 `candidates_excluded`、`unresolved_references=0`；每个 sample 保留 CHX 声明顺序与闭包；写 `proposed_ue_root`（仅声明，不创建资产）。
3. 写只读审计 `Tools/audit_original_import.py --manifest-only`：校验 schema 闭集、契约 hash、C01 clean 根、文件哈希/字节数/角色/格式、CHX 声明闭包、candidate 提防、路径唯一与 counts；内置 15 个错误提升负例。`--phase P1 --strict` 暂明确返回 exit 2（由 P1-06 实现），不得伪造通过。
4. 写本报告与卡状态/结果；运行验收命令、`py Tools/preflight.py`、`git status` 留证。
5. 提交工作；创建 P1-02（LXJ-709）卡并启动；用 `Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec ...`；更新 timeline p1-01 done、p1-02 active。不等待逐卡放行，继续下一卡。

## 验收命令与期望

```bash
py Tools/audit_original_import.py --manifest-only
# ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0
# ORIGINAL_IMPORT_P1: SELF-TEST 15 false promotions rejected
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：首批两样张 21 个固定源文件的来源身份、字节数、SHA-256、格式/角色与 CHX 声明闭包；candidate 排除；15 个错误提升负例。
- 盲区：不覆盖未选样本/跨 PAK 胜出；不证明 MOD/ANM 解析、转换、官方 UE 导入、读回或运行时行为；不接入 P1 阶段总门。
- 证据等级：`static_identity_verified`（哈希复算 + 契约引用 + 负例），不是运行时 `measured`。

## 止损

若固定源任何文件哈希/字节数与 C01 不一致、CHX 声明引用无法闭包、或 schema/审计无法以闭集形式通过，停在本卡并报告真实 file/声明/差异；不得跳过文件、删除候选/未解引用或升级证据等级伪造 PASS。

## 交接

- 工作提交后写 `Saved/AgentScratch/handoff.json`，运行 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json`。
- 下一卡 P1-02（LXJ-709）：契约子集确定性转换 2/2 哈希复现 + staging/holdout/provenance 映射。

## 结果（≤5 行）

- `MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0`；15 个错误提升负例被拒绝。
- 新增 manifest/schema 与 `audit_original_import.py`；`boss_mob01.dds` 仅候选排除；未转换/未导入。
- 实跑：manifest 审计 PASS；`PREFLIGHT: ready`。完整证据见 `Docs/reports/LXJ-708-p1-source-manifest-report.md` §2–§4。
- 下一步：P1-02 确定性转换与 2/2 可重复性证明。
