# 任务卡：LXJ-699（P0-03 材质/贴图状态与两阶段查找契约）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：`a4797a59`
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

把 A01（材质槽/旗标/阶段）、A07（贴图格式/alpha/采样状态）、A08（Renderer→FileStorage 两阶段查找及调用点残余）落成机器可读契约：`Docs/recon/material-texture-contracts.json`、`Docs/recon/material-texture-contracts.schema.json`、只读审计 `Tools/audit_material_texture_contracts.py`；只写已有静态证据与 holdout，不宣称运行时绑定，不使用未证候选替代原版资产。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-03、A01/A07/A08 行）
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md` 与 `Docs/recon/a-material.md`
- `Docs/recon/a01.json`、`Docs/recon/a07.json`、`Docs/recon/a08.json`（只读证据）
- `Docs/recon/consumer-contracts.json`、`Docs/recon/consumer-contracts.schema.json`（C01/C02 已冻结边界）
- `Docs/tasks/LXJ-698-p0-source-contracts.md`、`Docs/reports/LXJ-698-p0-source-contracts.md`（已完成的前置契约）

## 允许修改

- `Docs/recon/material-texture-contracts.json`（新建）
- `Docs/recon/material-texture-contracts.schema.json`（新建）
- `Tools/audit_material_texture_contracts.py`（新建）
- `Docs/tasks/LXJ-699-p0-material-texture-contracts.md`
- `Docs/reports/LXJ-699-p0-material-texture-contracts.md`（新建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等工程验证资产。
- 不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不改研究区固定源/原始字节，不改 `a01.json`/`a07.json`/`a08.json` 或已完成的 C01/C02 合同。
- 不把 A01 写成材质运行绑定或 D3D vtable 名称已证；不把 A07 的 TGA 扩展说成支持 32-bit/RLE/调色板，不把 DDS mip/cube 或 TGA 上传终局写成已验证；不把 A08 的 HFL/MTL/STM 调用点、缺失贴图终局或 65 条同 stem DDS 候选写成已解析。
- 不扩大任务；同一问题两轮无新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 逐份读 `a01.json`、`a07.json`、`a08.json` 与 `a-material.md`，只提取带原文出处/证据的静态结论；将未闭合的槽/阶段、上传终局/格式、HFL/MTL/STM 调用点与名字链明确登记为 holdout/blocked。
2. 写 `material-texture-contracts.schema.json` 与 `material-texture-contracts.json`：每项含 `gap`、`claim_level: static_only`、`runtime_binding_executed: false`、证据路径与 sha256、已确定的规则/枚举/边界、holdout/blocked 清单、禁止提升的 runtime claims；JSON 用封闭字段，实例不写 schema 专用键。
3. 写只读审计 `Tools/audit_material_texture_contracts.py`：校验 schema 形状、证据存在且 sha256 一致、A01/A07/A08 关键规则与 holdout 状态、C01/C02 未被提升；对副本执行至少 4 个负例（A01 提升为运行绑定、A07 提升 TGA alpha/上传终局、A08 提升 HFL/MTL/STM 或 DDS 候选、holdout 被删除/改写成 verified），要求全部拒绝。
4. 跑下面验收与证据门禁，写报告（含证据等级、覆盖与盲区），交接后立即继续 P0-04（LXJ-700）；只有阶段验收通过或真正 blocked 才停。

## 验收命令与期望

```bash
py Tools/audit_material_texture_contracts.py --gap A01
# MATERIAL_TEXTURE_CONTRACT: PASS A01 (static_only; slot_flags_stages recorded; runtime_not_asserted)
py Tools/audit_material_texture_contracts.py --gap A07
# MATERIAL_TEXTURE_CONTRACT: PASS A07 (static_only; formats_alpha_state recorded; unproven_terminal_holdouts kept)
py Tools/audit_material_texture_contracts.py --gap A08
# MATERIAL_TEXTURE_CONTRACT: PASS A08 (static_only; two_stage_lookup recorded; caller_gaps_kept)
py Tools/audit_material_texture_contracts.py --all
# MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
```

## 覆盖范围与盲区

- 覆盖：契约与证据 JSON 的机器一致性、关键规则与 holdout 的 fail-closed 记录、禁止提升负例；只读核对已有静态证据，不产生运行时结论。
- 盲区：不证明运行时的材质/贴图/名字链绑定；不闭合 slot1→stage0、S SetMaterial、TGA 上传格式、TIF param_2、DDS mip/cube、未分析格式、HFL/MTL/STM 调用点或缺失贴图终局。这些只能由后续 P0-08 或带新证据的独立任务关闭，不能在本卡提升。
- 证据等级：已有 `a01/a07/a08` 静态证据 + 本次只读校验；任何未证项保持 `hypothesis`/`blocked`/`holdout`。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、`py Tools/audit_original_client_plan.py`（期望 `ORIGINAL_CLIENT_PLAN: PASS`）；本卡不改工具链，可另跑 `bash Tools/log_scan.sh` 期望 `RESULT: 0`。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- A01/A07/A08 契约、schema、fail-closed 审计落盘；四项验收与证据/计划/预检门禁全部 PASS。
- 只冻结静态证据与 holdout；不宣称运行绑定、上传终局、HFL/MTL/STM 调用点或 65 条 DDS 候选已解析。
- 完整证据：`Docs/reports/LXJ-699-p0-material-texture-contracts.md`
