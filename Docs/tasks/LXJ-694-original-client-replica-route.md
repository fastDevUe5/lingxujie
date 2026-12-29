# 任务卡：LXJ-694（original-client-replica-route）

> owner：lead；执行级别：L2 核心。
> 状态：`done`（与 `current.json.status` 一致）。
> scope：`original_client_replica_route`；基线提交：`cea5c056`（前序 LXJ-693 手动演示/保存键修正已由 `c566052e` 单独提交）。
> 本卡是合同：只交付规划与证据分类，不导入/删除原版资产、不继续做占位几何。

## 唯一目标

按 owner 最新口径纠正复刻路线：定稿“原版文件直接消费、无自产资产替换”的路线；交付当前方块占位原型 vs 原作客户端的 8 维差距清单；交付消费端语义 A/B/C 分类（静态反汇编 SS3D*ForMuk / 运行时观察 / 静态数据推断）及每项最小验证方案；更新报告、任务卡、current.json 与 NEXT-SESSION。

## 先读

- `Docs/workflow/current.json`
- `Docs/reports/LXJ-694-original-client-replica-route.md`
- `Docs/recon/status-audit-2026-12-30.md`
- `Docs/recon/engine-report.md`、`Docs/blockers.md`（BLK-002）
- 任务卡首段与 `AGENTS.md` 硬规则/收尾流程

## 允许修改

- `Docs/reports/LXJ-694-original-client-replica-route.md`
- `Docs/tasks/LXJ-694-original-client-replica-route.md`
- `Docs/DECISIONS.md`（新增 D32/D33）
- `Docs/workflow/current.json`（经 `Tools/handoff.py`）
- `Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）
- 交接规范文件：`Saved/scratch/handoff.json`、`Saved/scratch/section.md`

## 禁止

- 不导入/删除/覆盖原版或旧 Replica 资产；不改 `Source/`、`Content/`、`Tools/`、旧原型关卡。
- 不继续生成方块占位几何/自产贴图/自产 UI。
- 不联网、不运行官方服务器、不运行原客户端、不绕过反作弊；如需要运行时观察只写申请。
- 不修改研究区；不声称原版资产可公开发行；不把静态推断写成运行时已验证。
- 不扩大任务；本轮完成文档后停止，清理与实现留给后续任务卡。

## 执行步骤

1. 对照最新 owner 口径，明确 D32/D33 与方块场景退场边界（退场为 P0 执行项，本轮不删除资产）。
2. 写 `/Docs/reports/LXJ-694-original-client-replica-route.md`：8 维差距与替换计划；26 条消费端语义缺口表及 A/B/C 分类；每项最小验证方案；P0–P5 路线。
3. 写任务卡、DECISIONS D32/D33；前序 LXJ-693 窗口演示/保存键改动已在 `c566052e` 提交，不回退、不改动。
4. 一条命令交接（先提交工作区，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`），最后运行门禁并停止。

## 验收命令与期望

```bash
grep -c '^### 3\.[1-8] ' Docs/reports/LXJ-694-original-client-replica-route.md
# 8
grep -E '^\| (A0[1-9]|A1[0-2]|B0[1-9]|B10|C0[1-4]) ' Docs/reports/LXJ-694-original-client-replica-route.md | wc -l
# 26
```

```bash
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：8 维差距逐项对应当前占位事实与固定源证据；26 个消费端语义缺口逐项给 A/B/C 主分类、备选和最小验证/通过判据；路线、禁止项、版权/服务器边界与 P0 退场条件写清。
- 盲区：本轮不运行原客户端、不反汇编任何 DLL、不导入任何原版资产，因此未新增运行时/反汇编证据；A/B/C 分类和验证方案是后续工作合同，不是已验证结果；实际清理（删除/迁移方块）未执行，列为 P0 后续。
- 证据级别：当前原型事实与固定源计数来自既有代码/报告（规划核对）；路线与用户口径来自 owner 消息（不以旧 AGENTS/D28-D31 自产路线覆盖新指令）。

## 止损

若后续执行中同一语义两轮无新证据，停在该缺口写卡点报告；不放宽容差、不改源数据、不拿自产资产/木桩冒充原版。运行原客户端或反汇编受保护主程序超范围时停止并申请。

## 交接

- 完成后已写结果，经 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写 NEXT-SESSION 与 `current.json` 并做指针提交；`status=done`，`next_task=null`，后续候选见 `next_candidates`。
- 收尾检查：`bash Tools/log_scan.sh` 期望 `RESULT: 0`；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`；`bash Tools/audit_tooling.sh` 期望 `RESULT: clean`。

## 结果（≤5 行）

- 工作提交：见 `Docs/NEXT-SESSION.md` 下一节；验收：报告 8 维/26 项分类检查、`PREFLIGHT: ready`、`log_scan RESULT: 0`、`audit_tooling RESULT: clean`。
- 偏差与风险：仅规划与文档，未清理/导入/运行；原版资产用于公开发行需另做授权与法律评审。
- 完整证据：`Docs/NEXT-SESSION.md` 新节 / `Docs/reports/LXJ-694-original-client-replica-route.md`。
