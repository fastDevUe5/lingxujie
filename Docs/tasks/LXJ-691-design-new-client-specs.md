# 任务卡：LXJ-691（新客户端规范与最小原型设计）

> 状态：`done`
> scope：`design_new_client`；基线提交：`36490a4d`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行，完整证据在 NEXT-SESSION。

## 唯一目标

按 owner 2026-12-30 决定，交付三份设计文档（不实现、不运行）：`Docs/FORMAT-BEHAVIOR-REFERENCE.md`（格式与行为参考规范）、`Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`（新客户端最小原型设计）、`Docs/NEW-ASSET-PIPELINE.md`（全新资产管线设计），并在 `Docs/recon/runtime-validation-plan-2026-12-30.md` 记录本次决定（只走复刻客户端路线 A；D3–D5 未批准；不启动任何运行时测试）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Docs/DECISIONS.md`、`Docs/PLAN.md`、`Docs/recon/runtime-validation-plan-2026-12-30.md`
- `Docs/MOD-FORMAT-SOLVED.md`、`Docs/ANM-FORMAT-SOLVED.md`、`Docs/MOD-TO-UE-PIPELINE.md`、`Docs/REPLICA-ASSETS.md`、`Docs/recon/status-audit-2026-12-30.md`

## 允许修改

- `Docs/FORMAT-BEHAVIOR-REFERENCE.md`、`Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`、`Docs/NEW-ASSET-PIPELINE.md`（新建）
- `Docs/recon/runtime-validation-plan-2026-12-30.md`（补记决定与恢复条件）
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）
- `Docs/tasks/LXJ-691-design-new-client-specs.md`

## 禁止

- 本卡期间不启动/关闭编辑器、不编译、不运行任何游戏/PIE/测试/打包；不启动任何运行时验证。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study`；不修改任何资产/内容/C++/工具脚本/配置。
- 不执行 D3–D5（协议桩/沙箱副本/副本内标记替换/原客户端行为观察）；它们未获批准。
- 不扩大任务；不把推断写成实测；「像不像原作」不作验收。

## 执行步骤

1. 写 `Docs/FORMAT-BEHAVIOR-REFERENCE.md`：两层参考、证据口径、已证结构事实（MOD/ANM 等）、行为语义规则、新客户端不消费旧格式、未决项不影响新客户端。
2. 写 `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`：目标/边界、官方优先技术基线、模块与命名空间隔离、最小内容集与 9 个类、里程碑 M0–M4、静态验收与待放行的运行时门。
3. 写 `Docs/NEW-ASSET-PIPELINE.md`：源格式、目录命名、manifest schema、官方导入流程、G1–G5 门禁、版权与来源、与旧资产关系、里程碑与风险。
4. 在运行时验证方案补记 owner 决定与恢复条件；跑工作流门禁；提交并 handoff。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready（写入本卡并 handoff 后）
bash Tools/log_scan.sh
# 期望：RESULT: 0
bash Tools/audit_tooling.sh
# 期望：最后一行为 RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：三份设计文档的结构、边界与未验证标注；工作流门禁（日志、工具、交接指针、教训文件、知识库状态）。
- 盲区：新模块能否编译、Interchange 导入行为、运行时闭环与包门均**未验证**（本卡明确禁止运行）。设计文档中的 `py Tools/newclient/*` 脚本本轮未实装。

## 止损

同一问题两轮无新证据即停，写卡点报告（做了什么/证据/怀疑原因）；不得自行启动编辑器或运行游戏来「验证」设计。

## 交接

- 经 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写 NEXT-SESSION + `current.json`；owner 决定与恢复条件见运行时验证方案 §8。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 新节；验收：PREFLIGHT ready / log_scan 0 / audit_tooling clean（交接提交后记录）；偏差：无运行时验证（按 owner 指示）。
- 完整证据：`Docs/NEXT-SESSION.md` 对应新节 / 三份设计文档。
