# 任务卡：LXJ-706（P0-10 B01–B10 needs_owner 申请/观察表）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：P0-09 工作提交（`Docs/tasks/LXJ-705-p0-ui-tree-boundaries.md`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

只做静态与既有证据整理：为 B01–B10 全部 10 项建立 `needs_owner` 申请与观察表，明确每项“需要 owner 批准的最小观察条件、当前不可运行、阻塞范围与不阻塞的范围”；不运行原客户端、不联网、不申请绕过反作弊、不把 B 项写成已验证的运行时事实。产出 `Docs/recon/b-needs-owner.json`、可读表 `Docs/recon/b-runtime-observations.md`、只读审计 `Tools/audit_b_needs_owner.py`、报告 `Docs/reports/LXJ-706-p0-b-needs-owner.md`。本卡完成不表示任何 B 项获批或 P0 阶段门通过。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-10 行、§4.5 的 B 映射、§4.6 依赖、§4.8 B 类矩阵、§4.11 硬边界）
- `Docs/recon/a11.json`、`Docs/recon/ui-tree-contracts.json`（只用于说明 B 项与已有静态证据边界，不改原件）
- 研究区 `C:\Users\tk\Desktop\moxiang-study\AGENTS.md`（只读；本卡不运行原客户端/不联网）

## 允许修改

- `Docs/recon/b-needs-owner.json`（新建）
- `Docs/recon/b-runtime-observations.md`（新建）
- `Tools/audit_b_needs_owner.py`（新建）
- `Docs/tasks/LXJ-706-p0-b-needs-owner.md`
- `Docs/reports/LXJ-706-p0-b-needs-owner.md`（新建）
- `Docs/tasks/LXJ-707-*.md`（交接后创建下一卡）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序、不采集或记录任何运行时数据；只可读既有文档/固定源证据。
- 不改 `Docs/recon/a11.json`、`c-c02.json`、已有合同与 holdout；不删/迁移方块验证资产；不改 UE Content/C++/Python。
- 不把 B01–B10 写成 `verified`/`approved`/`observed`；不得把“未运行”写成“已采用默认行为”；不得因 B 未批阻塞 P0-11 或其他阶段。
- 不编造 owner 批准、时间戳、设备参数、版本号、测试样本或原版行为结论；只写申请与待观察条件。

## 执行步骤

1. 读取计划 §4 与既有 A11/C02 证据，列出 B01–B10 的唯一 ID、中文主题、`status=needs_owner`、最小观察条件、当前静态已知/未知、阻塞声明与非阻塞范围、批准后扩展卡边界；所有项 `runtime_observation_recorded=false`、`owner_decision=pending`、`runtime_admitted=false`。
2. 写 `Docs/recon/b-needs-owner.json`：顶层 `schema_version`、`classification="B"`、`status="needs_owner"`、`runtime_permitted=false`、`owner_approval_required=true`、`entries[10]`；每项至少 `id`、`title`、`status="needs_owner"`、`owner_decision="pending"`、`runtime_observation_recorded=false`、`minimum_observation_request`、`currently_known_static`、`not_admitted`、`blocks`、`does_not_block`、`extension_card_rule`。不添加运行时证据字段。
3. 写 `Docs/recon/b-runtime-observations.md`：B01–B10 表格 + 每项“申请什么/现在不做什么/不阻塞什么”；明确“未运行、未联网、无样本、待 owner 决策”，并注明 B 不进入 P0–P4 非 B 子集门禁。
4. 写 `Tools/audit_b_needs_owner.py`（只读，`--all`）：校验 JSON 是闭集 10 项且 ID 恰为 B01–B10、每项 `status/owner_decision/runtime_observation_recorded/runtime_admitted` 正确、无 runtime/observation 证据字段、无 approved/verified、MD 表含 10 项、计划审计的 needs_owner 计数仍为 10、无 B 项阻塞声明缺失；至少 8 个假通过负例（把某项改 approved、改 runtime_observation_recorded=true、删一项、重复 ID、加 runtime 证据字段、把 runtime_admitted=true、改 owner_decision=approved、删非阻塞字段或篡改 MD 行）。输出固定 PASS 文本。
5. 跑验收命令（含 `audit_original_client_plan.py`、`audit_recon_evidence.py`、`preflight.py`）；写 `Docs/reports/LXJ-706-p0-b-needs-owner.md`，说明范围、10 项摘要、无运行证据、盲区、偏差、下一步 P0-11。
6. 提交工作；创建下一卡 `LXJ-707`（P0-11 集成验收/缺口/阶段报告与门禁）；更新 timeline（P0-10 完成后 P0-11 active）；用 `Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；完成后继续 P0-11，不等用户逐卡放行。

## 验收命令与期望

```bash
py Tools/audit_b_needs_owner.py --all
# B_NEEDS_OWNER: SELF-TEST <n> false claims rejected
# B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/preflight.py
# PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 覆盖范围与盲区

- 覆盖：B01–B10 申请/观察表静态内容；10 项 `needs_owner`、待 owner 决策、零运行时观察；非阻塞范围；只读审计负例与既有门禁。
- 盲区：没有任何运行时观察、原客户端启动、联网、账号/服务器交互或 owner 决策；不证明键位、镜头、战斗节奏、AI、数值、经济、创建选项绑定、转移流程、宠物/NPC 行为或原版存档时机；不创建任何 UE 资产，不宣称 UMG/原版 UI 完成。
- 证据等级：设计/台账记录（`documented`），不是 `measured` 或运行时事实；不进入任何保真验收结论。

## 止损

无运行、无联网、无 owner 批准时不得推进到任何 B 项运行时观察或实现；只完成台账。若台账/审计无法在静态范围内闭合，记录具体卡点并按止损继续 P0-11（B 不阻塞）。

## 交接

- 完成后：工作提交；用 `Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（`Saved/scratch/` 本环境不可写）；收尾再跑本卡审计、`py Tools/preflight.py`（期望 ready）、`py Tools/audit_recon_evidence.py`（期望 RESULT OK）、`py Tools/audit_original_client_plan.py`（期望 PASS）。
- 只返回：提交、修改文件、验收 PASS/FAIL、B 项仍全为 needs_owner 的证据、风险（≤15 行）。

## 结果（≤5 行）

- `Docs/recon/b-needs-owner.json` + `b-runtime-observations.md` + `Tools/audit_b_needs_owner.py` + 报告 `Docs/reports/LXJ-706-p0-b-needs-owner.md` 完成。
- 审计实跑：`B_NEEDS_OWNER: SELF-TEST 12 false claims rejected`；`PASS (B01-B10 needs_owner; no runtime observation; non_blocking)`；计划审计 needs_owner=10，recon RESULT OK，preflight ready。
- 10 项全部 `status=needs_owner`、`owner_decision=pending`、`runtime_observation_recorded=false`、`runtime_admitted=false`、`runtime_permitted=false`；无运行时证据，未运行原客户端/未联网/未获批。
- 偏差：负例 8→12，未新增 schema（在审计内闭集校验）；卡未改 B 输入原件/计划/UE 资产。P0-11 交接路径：`Docs/reports/LXJ-706-p0-b-needs-owner.md` §6。
