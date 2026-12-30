# LXJ-697 报告：原始客户端复刻计划与消费端语义台账

日期：2026-12-30
定位：P0-01（连续复刻计划第一卡）

## 结论

已把“8 维差距 + 26 条消费端语义缺口”固化为人和机器共用的一份计划与 JSON 台账，并建立只读审计门禁。台账现在能机器检查阶段映射、静态 P0 顺序、B 类 `needs_owner` 隔离、P0 任务编号/依赖和逐卡状态。

## 输入与依据

- `Docs/reports/LXJ-694-original-client-replica-route.md`：8 维差距与 26 缺口来源。
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md`：A/C 静态证据状态与语义边界。
- `Docs/recon/` 与 `Tools/audit_recon_evidence.py`：16 份 A/C 证据 JSON 的只读审计。
- 用户当前目标与硬边界（原版 `.mod/.anm/.tga/.chx/.bin` 唯一真源；确定性导入 → UE 原生资产 → 运行时消费；不删/不迁移方块工程验证资产；不联网、不运行原客户端、不绕反作弊）。

## 产出

1. `Docs/plans/original-client-replica-plan.md`
   - P0→P1→P2→P3→P4 五阶段；每阶段包含范围、输入、产出、验收命令/证据、依赖、可自行补的细节、硬边界。
   - 8 维差距与 26 条缺口映射表。
   - “C 类 4 条 + A 类 12 条”的静态 P0 执行顺序：C01–C04 先统一门禁契约，再按 A01/A07/A08/A02/A03/A04/A05/A06/A10/A12/A09/A11 闭合/holdout。
   - B01–B10 全部标 `needs_owner`，只登记申请、不运行原客户端、不阻塞非 B 阶段门。
   - P0 的 11 张连续卡 `LXJ-697`…`LXJ-707`，首卡 `LXJ-697`；明确“每卡写报告、任务卡、current.json、NEXT-SESSION.md 后不要停，继续下一卡；只有阶段验收通过或真正 blocked 才停”，阶段 goal 轮次上限 150。
   - 硬边界：不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不删/不迁移方块工程验证资产；不自产资产替换原版；未证项只能 holdout。
2. `Docs/plans/original-client-replica-gaps.json`（schema_version 1）
   - `dimensions`：8 项，D1–D8 顺序为资产加载/角色/场景/动画/UI/操作/玩法/存档。
   - `gaps`：26 项 C01–C04、A01–A12、B01–B10；每项带阶段、静态状态、P0 处理与下游门禁。
   - `static_p0_order`：16 项固定顺序，不含任何 B 项。
   - `p0_tasks`：LXJ-697…LXJ-707，含序号、依赖、卡片/报告路径与逐卡状态。
   - `execution_protocol`：`phase_goal=P0`、`max_goal_rounds=150`、`first_card=LXJ-697`、`continue_after_card=true`、`stop_only_on=[phase_gate_pass,genuine_blocked]`。
3. `Tools/audit_original_client_plan.py`
   - 校验唯一 ID、计数、分类前缀、阶段合法性、8 维/16 静态顺序/10 个 B/A/C 状态、B `needs_owner`、不可自产替换、计划/来源基线存在、任务编号与依赖、gap→P0 任务映射、计划硬约束短语。
   - `--strict` 还要求全部 P0 任务为 `done` 且卡片/报告文件存在。

## 验收（实测）

```bash
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11

py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/preflight.py
# PREFLIGHT: ready
```

`py Tools/audit_original_client_plan.py --strict` 当前预期为 FAIL：P0-01 只完成第一卡，其余 10 卡尚未完成；该严格门仅作 P0-11 阶段门，不在本卡伪造通过。

## 覆盖范围

- 机器可证：台账与计划文本一致；8 维、26 缺口、5 阶段、16 静态项、10 个 B 项、11 个 P0 任务的数量与映射；A/C 静态状态与 LXJ-695 一致；B 未混入静态顺序且全部 `needs_owner`；任务依赖只指向更早卡；计划正文包含关键硬边界与连续执行协议。
- 同时保留 LXJ-695 原语义：C01–C04 仍 `partial`；A09/A11 仍 `hypothesis_only`，没有被本卡提升为已证。

## 盲区与限制

- 本卡只做“计划/台账/审计”，不证明任何原版运行时语义、不导入任何原版资产、不改变 UE Content。
- `audit_original_client_plan.py` 是文档/台账一致性门禁，不是语义证据本身；它不能替代后续 P0-02–P0-11 的契约与阶段验收。
- `--strict` 未通过是预期状态，因为 P0 尚未全部执行。
- 本轮未联网、未运行原客户端/官方服、未绕反作弊；未删除或迁移方块工程验证资产。

## 下一步

继续 P0-02 `LXJ-698`：来源身份、哈希/路径与引用闭包门禁契约（C01/C02）。本卡完成后不停顿，不等用户逐卡放行。
