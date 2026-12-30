# 任务卡：LXJ-705（P0-09 UI 树/锚点/层级/事件边界闭合，A11 + C02 残余）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：P0-08 工作提交（`Docs/tasks/LXJ-704-p0-hfl-material-consumer.md`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

只做只读静态分析与既有解码语料复核，尽可能闭合 A11（InterfaceScript 解码、控件矩形/锚点/层级/Z 序/裁剪/九宫格/字体/事件）与 C02 残余（UI 控件/文本 ID/锚点、pet 盲区、地图放置的 UI/运行时边界）的消费端语义；把有直接证据的结论写入 `Docs/recon/ui-tree-contracts.json`，无证据部分保持 `hypothesis_only`/`blocked` 与 holdout，不得用属性名、命名候选或推断补洞。若同一残余问题连续两轮无新证据，记录具体卡点并按止损，继续 P0-10；**不得宣称 UMG/原版 UI 已完成**。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-09 行、§4.5 消费端语义、§4.6 依赖、§4.8 硬边界）
- `Docs/recon/a11.json`、`Docs/recon/c-c02.json`、`Docs/recon/a-ui-terrain.md`、`Docs/recon/consumer-contracts.json`（只读证据，不改原件）
- `Docs/recon/hfl-material-consumer-contracts.json`、`.schema.json`、`Tools/audit_hfl_material_consumer_contracts.py`（上一卡风格，不重做已证结论）
- 研究区 `C:\Users\tk\Desktop\moxiang-study\AGENTS.md`、既有 UI 解码语料/静态产物（只读；先定位再引用，不重跑原客户端）

## 允许修改

- `Docs/recon/ui-tree-contracts.json`（新建）
- `Docs/recon/ui-tree-contracts.schema.json`（新建）
- `Tools/audit_ui_tree_contracts.py`（新建）
- `Docs/tasks/LXJ-705-p0-ui-tree-boundaries.md`
- `Docs/reports/LXJ-705-p0-ui-tree-boundaries.md`（新建）
- `Saved/AgentScratch/` 下的静态分析临时脚本/日志（不入库）
- 下一卡 `Docs/tasks/LXJ-706-*.md`（交接后创建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序；只允许只读研究区文件与无窗口静态分析，不修改研究区固定源/原始字节。
- 不改 `Docs/recon/a11.json`、`c-c02.json` 或任何既有证据/合同；不删除或改写既有 holdout。
- 不自产资产替换原版，不修改 UE Content/C++/Python，不删/迁移方块验证资产，不把方块场景当交付；不创建 UMG 资产或字体/控件替代原版。
- 不得把属性名候选（`#POINT`/`#SCREENBASE`/`#WINDOWBASE` 等）当已证语义；不得把 `#FONTIDX` 值集合当字体文件映射；无直接证据的层级/Z 序/裁剪/锚点/九宫格/事件派发保持 holdout。
- 不添加候选回退/best-fit；同一残余问题两轮无新证据即停，写卡点报告；不擅自关闭编辑器。

## 执行步骤

1. 记录 A11 七条（verified 4 / hypothesis_only 2 / blocked 1）与 C02 顶层 `partial`、`ui_widget_semantics.status=blocked`、pet `blocked` 的原始状态和输入 sha256；列出待闭合残余：`#POINT` 矩形/父坐标、`#SCREENBASE/#WINDOWBASE` 锚点/层级、九宫格来源、字体现格/格式映射、Z 序/裁剪/焦点/事件派发、UI 控件/文本 ID 与 pet 语料。
2. 只读复核既有 UI 解码语料（220/220 InterfaceScript、9405 blocks、225 props、1459 text-ID-like tokens、font 计数）与已定位的反编译函数；需要时用无窗口 Ghidra 只读补查交叉引用/调用者。每项记录 DLL、sha256、VA/RVA、函数、xref、关键摘录、正反样本；找不到证据就记 blocked/next_probe，不以命名候选代替。
3. 写 `Docs/recon/ui-tree-contracts.json` 与封闭 schema：每条 claim 至少含 `id/gap/status`（仅 `verified`/`hypothesis_only`/`blocked`）、`evidence`、`limits`、`holdout`；A11-C1..C7 与 C02 UI/pet 残余逐项对齐源状态，证据摘要与 `a11.json`/`c-c02.json`/DLL 实际哈希一致；未闭合项保留原状态/原因/next_probe，全部 `runtime_admitted:false`。
4. 写只读审计 `Tools/audit_ui_tree_contracts.py`：校验封闭 schema、源文件/DLL sha、状态与 `a11.json`/`c-c02.json` 对齐（仅允许基于直接新证据升格，且带证据引用）、holdout 覆盖、递归禁止 `runtime_admitted=true`；至少 6 个假通过/篡改负例（把未证布局层级/锚点/事件/字体映射直接写 verified、篡改哈希、删除 holdout、加额外字段、假 runtime=true），全部拒绝并输出固定 PASS 文本。
5. 跑验收命令 + 既有合同/证据/计划/preflight 门禁；写 `Docs/reports/LXJ-705-p0-ui-tree-boundaries.md`（闭合项、holdout/blocked、证据范围/盲区、两轮无新证据结论、偏差/风险），卡改 `done` 或按止损改 `blocked`。
6. 提交工作；创建下一卡 `LXJ-706`（P0-10 B01–B10 needs_owner 申请/观察表）；更新 timeline（P0-09 完成后 P0-10 active）；用 `Saved/AgentScratch/handoff.json` 运行 `py Tools/handoff.py --spec ...` 写 NEXT-SESSION/当前指针并提交指针；完成后继续 P0-10，不要等逐卡放行。若本卡 blocked，记录具体阻塞点并把 next_task 指向 P0-10（P0 阶段门仍不得宣称通过）。

## 验收命令与期望

```bash
py Tools/audit_ui_tree_contracts.py --all
# UI_TREE_CONTRACT: SELF-TEST <n> false promotions rejected
# UI_TREE_CONTRACT: PASS (A11+C02 residual; closed_or_explicit_holdout; runtime_admitted_false)
py Tools/audit_hfl_material_consumer_contracts.py --all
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

静态证据必须给出可复核命令/日志路径（临时产物放 `Saved/AgentScratch/`）并保存关键摘录；仅“未报错”不算闭合。

## 覆盖范围与盲区

- 覆盖：A11 七条与 C02 UI/pet 残余的既有静态/解码证据复核；本轮直接证据；合同/schema/审计负例；源文件与 DLL 哈希；门禁输出。
- 盲区：不运行原客户端、不观察运行时 UI、不做 GPU/输入注入；控件矩形/锚点/父坐标/Z 序/裁剪/九宫格/字体映射/事件派发若只有属性名或计数，不得升格；pet 语料必须如实写 blind spot；不证明 UE UMG/UMG 资产/运行时布局结果。
- 证据等级：`measured`（静态分析/哈希/负例/门禁）+ 既有 `verified` 证据；`hypothesis_only`/`blocked` 一律 holdout，不进 P1/P2 正式 UI 资产。

## 止损

同一残余问题连续两轮没有新证据就停止，写卡点报告（官方静态路径/我做了什么/证据/怀疑原因 A/B/C）；不要用命名候选、改阈值或删 holdout 掩盖。卡点只限制本卡残余，不阻塞 P0-10/P0-11 其他工作；P0 阶段门在 A11 未判定前不得宣称通过。

## 交接

- 完成后：工作提交；用 `Saved/AgentScratch/handoff.json` 跑 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 NEXT-SESSION、current.json 并提交指针；`Saved/scratch/` 本环境不可写）。
- 收尾再跑本卡审计、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、`py Tools/audit_original_client_plan.py`（期望 PASS）。
- 只返回：提交、修改文件、验收 PASS/FAIL、闭合/未闭合（holdout）与风险（≤15 行）。

## 结果（≤5 行）

- 闭合：A11 语料解码/语法/字体设备路径与 C02 UI/pet/map 冻结状态逐项对齐；10 claims（verified 4 / hypothesis_only 2 / blocked 4）、12 holdouts、UI staging 6 allowed + 11 not_admitted，全部 `runtime_admitted=false`。
- 验收：`UI_TREE_CONTRACT: SELF-TEST 12...; PASS (A11+C02 residual; closed_or_explicit_holdout; runtime_admitted_false)`；HFL/MATERIAL/BIN 合同、`audit_recon_evidence`（RESULT OK）、`audit_original_client_plan`（PASS）、`preflight`（ready）全绿。
- 偏差/风险：负例 12 > 卡要求 6；本轮未新增反汇编，未证布局/锚点/九宫格/字体与文本映射/层叠/事件/pet/map 运行时均保持 holdout；不宣称 UMG 或原版 UI 完成。详见 `Docs/reports/LXJ-705-p0-ui-tree-boundaries.md`。
