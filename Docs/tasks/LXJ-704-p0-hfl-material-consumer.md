# 任务卡：LXJ-704（P0-08 HFL/MTL/STM 残余消费点静态闭合，A09 + A08 残余）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：P0-07 工作提交（`Docs/tasks/LXJ-703-p0-bin-staging-audio.md`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

只做只读静态分析，尽可能闭合 A09（HFL tile→地面绘制/UV/混合/层数/朝向）与 A08 残余（HFL/MTL/STM 贴图名→Renderer 加载调用点、缺失贴图终局）的消费端语义；把有直接反汇编证据的结论写入 `Docs/recon/hfl-material-consumer-contracts.json`，无证据的部分原样保留 `hypothesis_only`/`blocked` 与 holdout，不得用命名候选或推断补洞。若两轮无新证据，记录具体阻塞点与本卡 blocked 结论，继续 P0-09。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-08 行、§4.6 依赖、§4.8 硬边界）
- `Docs/recon/a09.json`、`Docs/recon/a08.json`、`Docs/recon/a-material.md`、`Docs/recon/a01.json`、`Docs/recon/a07.json`（只读证据，不改原件）
- `Docs/recon/material-texture-contracts.json`、`Docs/recon/material-texture-contracts.schema.json`、`Tools/audit_material_texture_contracts.py`（上一卡风格，不重做既有已证结论）
- 研究区 `C:\Users\tk\Desktop\moxiang-study\AGENTS.md` 与固定 DLL（只读）

## 允许修改

- `Docs/recon/hfl-material-consumer-contracts.json`（新建）
- `Docs/recon/hfl-material-consumer-contracts.schema.json`（新建）
- `Tools/audit_hfl_material_consumer_contracts.py`（新建）
- `Docs/tasks/LXJ-704-p0-hfl-material-consumer.md`
- `Docs/reports/LXJ-704-p0-hfl-material-consumer.md`（新建）
- `Saved/AgentScratch/` 下的静态分析临时脚本/日志（不入库）
- 下一卡 `Docs/tasks/LXJ-705-*.md`（交接后创建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序；只允许只读研究区文件与无窗口 Ghidra 静态分析，不修改研究区固定源/原始字节。
- 不改 `Docs/recon/a09.json`、`a08.json` 或任何既有证据/合同；不删除或改写既有 holdout。
- 不自产资产替换原版，不修改 UE Content/C++/Python，不删/迁移方块验证资产，不把方块场景当交付。
- 不得把命名候选（同 stem DDS、材质名字符串重叠）当身份证明；不得把通用 draw helper 当 HFL ground 调用点；不得把推测写成 `verified`；无直接证据的 UV/混合/层数/朝向保持 holdout。
- 不添加候选回退/best-fit；同一残余问题两轮无新证据即停，写卡点报告；不擅自关闭编辑器。

## 执行步骤

1. 记录 A09/A08 及将使用的 4 个 DLL（Geometry/Renderer/Executive/FileStorage）的现有 sha256 与状态；全部输入只读。建立残余问题清单：A09 地面绘制提交函数、`FUN_630127e0` 的顶点/UV 输出、`FUN_6400f6e0` 的 FVF/UV 来源、第二纹理 stage/混合/层数、方向位到 UV 旋转/世界朝向；A08 的 HFL/MTL/STM 名字到 `FUN_64013aa0`/`FUN_64013670` 调用点与缺失贴图终局。
2. 用无窗口 Ghidra 12.2 headless（研究区同样只读 DLL）补查交叉引用/反编译：优先 Geometry `FUN_63013630`、`FUN_630108d0`、`FUN_63012ff0`、`FUN_63012c80`、`FUN_63011c60`、`FUN_630127e0` 与 Renderer `FUN_64008130`、`FUN_6400f6e0`、`FUN_64013670`/`FUN_64013aa0`；再查 Executive/Geometry 的 MTL/STM 解析（`.mtl/.stm` 字符串/引用或已有解析函数）与 HFL texture name 传递。每次保存 DLL sha、VA/RVA、调用者/被调者、关键反编译片段、是否命中反例。
3. 将结论写入新契约与封闭 schema：每条 claim 至少含 `id/gap/status`（仅 `verified`/`hypothesis_only`/`blocked`）、`evidence`（DLL、sha256、VA/RVA、函数、xref、关键摘录或正向样本）、`limits`、`holdout`；证据摘要须与 `a09.json`/`a08.json`/DLL 实际哈希一致；未闭合项继续原状态并写 `blocked_reason`/`next_probe`，`runtime_admitted:false`。
4. 写只读审计 `Tools/audit_hfl_material_consumer_contracts.py`：校验封闭 schema、证据与 DLL sha、契约状态与 `a09/a08` 原始状态一致（只允许基于新证据升格，且必须带直接反汇编引用）、反例/正例样本、所有 `runtime_admitted:false`；输出固定 PASS 文本。至少包含 6 个假通过/篡改负例（把 held-out UV/混合/层数/MTL-STM 调用点/缺失终局写 verified、篡改 DLL sha 等），全部拒绝。
5. 跑本卡验收命令 + 既有合同/证据/计划/preflight 门禁；写 `Docs/reports/LXJ-704-p0-hfl-material-consumer.md`（闭合项、仍 holdout/blocked 项、证据范围/盲区、两轮无新证据的结论、偏差/风险），把本卡改 `done` 或按止损改 `blocked` 并写明理由。
6. 提交工作；创建下一卡 `LXJ-705`（P0-09 UI 树/锚点/层级/事件边界，A11+C02 残余）；更新 timeline（P0-08 完成后 P0-09 active）；用 `Saved/AgentScratch/handoff.json` 运行 `py Tools/handoff.py --spec ...` 写 NEXT-SESSION/当前指针并提交指针；完成后继续 P0-09，不要等逐卡放行。若本卡 blocked，记录具体阻塞原因并把 next_task 指向 P0-09（P0 阶段门仍不得宣称通过）。

## 验收命令与期望

```bash
py Tools/audit_hfl_material_consumer_contracts.py --all
# HFL_MATERIAL_CONSUMER_CONTRACT: SELF-TEST <n> false promotions rejected
# HFL_MATERIAL_CONSUMER_CONTRACT: PASS (A09+A08 residual; closed_or_explicit_holdout; runtime_admitted_false)
py Tools/audit_material_texture_contracts.py --all
# MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_bin_staging_audio_contracts.py --all
# BIN_STAGING_AUDIO_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py
# PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

静态证据必须给出可复核命令或日志路径（Ghidra 脚本/输出放 `Saved/AgentScratch/`），并截图/引用关键反编译片段；仅“未报错”不算闭合。

## 覆盖范围与盲区

- 覆盖：A09/A08 既有静态结论、本次直接反汇编/xref 证据、契约/审计负例、DLL/证据哈希与门禁。
- 盲区：不运行原客户端/GPU/音频；不证明 HFL 地面 UV/混合/层数/方向与世界的最终运行时语义，除非有直接反汇编证据；不证明 MTL/STM 字段的运行时消费，除非追到调用链；不证明 UE 导入/渲染结果；`hypothesis_only`/`blocked` 一律不进 P1/P2 正式导入，只能 holdout。
- 证据等级：`measured`（Ghidra 实跑、哈希、负例、门禁）+ 既有静态证据；不提升为运行时事实。

## 止损

同一残余问题连续两轮没有新证据就停止，写卡点报告（官方静态路径/我做了什么/证据/怀疑原因 A/B/C）；不要用命名候选、改阈值或删 holdout 掩盖。

## 交接

- 完成后：工作提交；用 `Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 NEXT-SESSION、current.json 并提交指针；`Saved/scratch/` 本环境不可写）。
- 收尾再跑 `py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、本卡审计（期望 PASS）、`py Tools/audit_original_client_plan.py`（期望 PASS）。
- 只返回：提交、修改文件、验收 PASS/FAIL、闭合/未闭合（holdout）与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：A08-C6（HFL 贴图名→Renderer `64013aa0`/`64013670` 加载链）与 A08-C7 已到达路径的缺失终局按直接反汇编升格；A08-C8（MTL/STM）仍 blocked，A09-C6 hypothesis_only、A09-C7 blocked，5 个 holdout `runtime_admitted=false`。
- 验收：`py Tools/audit_hfl_material_consumer_contracts.py --all` → `SELF-TEST 9 false promotions rejected` + `PASS (A09+A08 residual; closed_or_explicit_holdout; runtime_admitted_false)`；既有合同、证据、计划和 `preflight.py` 全 PASS。
- 偏差：卡要求至少 6 个负例，实际 9 个；专用封闭 schema 审计未复用 P0-05 大 schema 验证器，已记录。
- 风险/盲区：未运行原客户端，不证明 HFL UV/混合/层数/朝向、通用 palette draw 用途或 MTL/STM 贴图字段消费；本卡 done 不等于 P0 阶段门通过。
- 完整证据、哈希、holdout 与覆盖/盲区见 `Docs/reports/LXJ-704-p0-hfl-material-consumer.md`。
