# 任务卡：LXJ-702（P0-06 文件查找/缺失与 CHX 槽装配契约，A06/A10）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：P0-05 交接指针（`Docs/workflow/current.json`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

把 A06（去路径+ASCII 小写 basename 查表、同 basename 缓存复用、缺失 ANM 非致命且无候选回退、FileStorage OpenFile 缺失返回 0、首切片无冲突条件）与 A10（MOD/CHR/CHX 扩展名分派、CHX 读 header+count 后逐 `*MOD_FILE_NAME` 块、`*MOTION_NUM`/`*MATERIAL_NUM` 按 token 顺序追加、槽替换按 index last-write-wins、每帧按槽 index 升序装配）落成机器可读契约、封闭 schema 和只读审计，产出 `Docs/recon/file-lookup-chx-contracts.json`、`Docs/recon/file-lookup-chx-contracts.schema.json`、`Tools/audit_file_lookup_chx_contracts.py`。同时写首切片去重/缺失引用排除规则（621 组跨 PAK 同名、57 个缺失 ANM、12,194 次 NULL.ANM 字面量引用）和未证项 holdout；不得把跨 PAK 实际胜出者、FileStorage `this+0x2c` 实际模式、PAK 装载顺序、vtable 目标实现或运行时槽行为写成已证。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-06、A06/A10 行）
- `Docs/recon/a06.json`、`Docs/recon/a10.json`（只读证据）
- `Docs/recon/animation-time-contracts.json`、`Docs/recon/animation-time-contracts.schema.json`、`Tools/audit_animation_time_contracts.py`（前一卡 P0-05 风格）
- `Docs/tasks/LXJ-701-p0-animation-time-contracts.md`、`Docs/reports/LXJ-701-p0-animation-time-contracts.md`

## 允许修改

- `Docs/recon/file-lookup-chx-contracts.json`（新建）
- `Docs/recon/file-lookup-chx-contracts.schema.json`（新建）
- `Tools/audit_file_lookup_chx_contracts.py`（新建）
- `Docs/tasks/LXJ-702-p0-file-lookup-chx.md`
- `Docs/reports/LXJ-702-p0-file-lookup-chx.md`（新建）
- 下一卡 `Docs/tasks/LXJ-703-*.md`（仅交接后创建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content/C++，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 或任何方块工程验证资产。
- 不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不改研究区固定源/原始字节，不改 `a06.json`/`a10.json` 或已完成的 C01/C02/C04/A01/A02/A03/A04/A05/A07/A08 合同。
- 不把 A06-C8（跨 PAK 后注册者覆盖）、A06-C9（FileStorage 模式 `this+0x2c` 实际取值）或 PAK 实际装载顺序写成已验证事实；它们保持 `hypothesis_only`/未证/holdout。
- 不把 A10 的 loader/model/slot vtable 目标实现、每帧 +0x14 的实际几何/变换合并结果、count token 的运行时行为或 88/48 数值异常写成已验证；不把槽装配顺序写成已运行观察。
- 不添加候选文件名/扩展名回退、不把 `.mod` 顶替 `.anm`、不删除 `first` 字段、不伪造缺失文件默认值或 `null.anm` 哨兵语义；不把静态首切片条件冒充已执行导入。
- 同一问题两轮无新证据就停并写卡点报告；不擅自关闭编辑器，不扩大任务。

## 执行步骤

1. 逐份读 `a06.json`、`a10.json`：A06 保留归一化键 `FUN_67002a10`（去路径 + ASCII 小写，不改扩展名）、OpenFile `FUN_670017b0`（单一 VBH 表 `this+0xc`；模式 2 直接磁盘、1 表+磁盘回退、其他仅查表，运行时实际值未证）、ANM 缓存 `FUN_63009080`（命中复用 vtable+4、miss 0xb8 对象经 `FUN_63013750`/`FUN_63013770`、入表 `FUN_630144e0`）、动作注册链 `FUN_63015b70`→`FUN_63009ab0`→`FUN_63009080`、缺失返回与 Executive 忽略（`FUN_65007e80` 继续）、OpenFile 缺失返回 0 / `File Not Found : %s` / 无候选重试、首切片 621/57/12194 条件；A10 保留扩展名分派、CHX count 块迭代、每模型解析顺序、容器 `this+0x3c` stride 8 / count `this+0x7c`、替换 `FUN_6500f390`（边界检查、仅 CHX/chx、旧 teardown `+0xa4/+0xa8/+0x1c/+8`、覆盖、`+0x14`、`FUN_6500ec30`、`FUN_6500ee60`、last-write-wins）、每帧升序 `FUN_6500ec30` 与所有 holdout。
2. 写封闭的 `file-lookup-chx-contracts.schema.json` 与契约 JSON：顶层 `schema_version=1`、`scope=original_client_consumer_contracts`、`phase=P0-06`、`contracts` 仅 A06/A10；两者含 `gap`、`claim_level: static_only`、`source_status: verified`、`runtime_binding_executed: false`、`runtime_output_observed: false`、`ue_import_behavior_proven: false`、`evidence{path,sha256}`、源 DLL sha 固定项、holdout（全部 `runtime_admitted: false`、不写 `verified`）。A06 显式写 `normalization`、`openfile`、`anm_cache`、`motion_registration`、`missing_anm`、`file_not_found`、`cross_pak`（claim_level `hypothesis_only`、`registration_order_proven: false`、`runtime_actual_winners_proven: false`）、`first_slice_conditions`、`holdout`；A10 显式写 `format_dispatch`、`chx`、`per_model_order`、`slot_layout`、`slot_replacement`、`assembly`、`runtime_claims: false`、`holdout`。JSON 用封闭字段，未知字段拒绝。
3. 在契约内固定至少 6 组可独立复算的规则向量/判定样例：A06 归一化（路径/大小写/扩展名保留）、同 basename 命中复用、缺失 ANM 继续解析、FileStorage 缺失返回 0、跨 PAK 同名在“后注册覆盖”模型下的单键替换（只作为算法模型，不声称 PAK 顺序）、`NULL.ANM` 按字面量 `null.anm` 查找；A10 槽 index 覆盖后只保留最后一次、升序装配顺序、CHX-only gate 拒绝非 CHX、旧 teardown 顺序。向量只验证规则与边界，不声称运行原客户端。
4. 写只读审计 `Tools/audit_file_lookup_chx_contracts.py`：校验封闭 schema、`a06.json`/`a10.json` 与源 DLL sha256、A06/A10 关键字段/常量/顺序、首切片条件与 holdout、规则向量复算；对内存副本执行 18 个负例并全部拒绝：phase 漂移、A06 提升 runtime/UE import、归一化掉去路径或加扩展名替换、缺失 ANM 候选回退、缺失 ANM 中止解析、跨 PAK 实际顺序/胜出者提升、首切片计数篡改、A06 holdout verified、A10 把 MOD 分派成 CHX、每模型顺序按类别重排、last-write-wins 改 first-wins、装配降序、旧 teardown 顺序篡改、CHX gate 移除、A10 运行时提升、A10 holdout verified。输出固定 PASS 文本。
5. 跑验收与门禁，写 `Docs/reports/LXJ-702-p0-file-lookup-chx.md`（证据等级、覆盖/盲区、偏差），更新本卡 done 与结果，交接并立即继续 P0-07（LXJ-703）；只有阶段验收通过或真正 blocked 才停。

## 验收命令与期望

```bash
py Tools/audit_file_lookup_chx_contracts.py --gap A06
# FILE_LOOKUP_CHX_CONTRACT: PASS A06 (static_only; normalized_basename_lookup_no_extension_fallback; missing_anm_nonfatal)
py Tools/audit_file_lookup_chx_contracts.py --gap A10
# FILE_LOOKUP_CHX_CONTRACT: PASS A10 (static_only; slot_last_write_wins_ascending_assembly; holdouts_kept)
py Tools/audit_file_lookup_chx_contracts.py --all
# FILE_LOOKUP_CHX_CONTRACT: SELF-TEST 18 false promotions rejected
# FILE_LOOKUP_CHX_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
py Tools/audit_animation_time_contracts.py --all
# ANIMATION_TIME_CONTRACT: SELF-TEST 25 false promotions rejected
# ANIMATION_TIME_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
py Tools/audit_geometry_skinning_contracts.py --all
# GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_material_texture_contracts.py --all
# MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py
# PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 覆盖范围与盲区

- 覆盖：A06/A10 静态契约、封闭 schema、证据/源 DLL sha 链、关键常量/顺序/首切片条件、至少 6 组规则向量独立复算、18 个错误提升/篡改负例、只读门禁。
- 盲区：不执行原客户端，不验证跨 PAK 实际注册顺序与胜出者、FileStorage 模式 `this+0x2c` 实际值/磁盘回退、PAK loader 调用方、ANM `null.anm` 运行时语义；A10 未解析 loader/model/slot vtable 实际目标、每帧几何/变换合并结果、count 运行时行为、88/48 数值异常。`A06-H1..H4`、`A10-H1..H4` 保持未证/假设，只能由后续带新证据任务关闭。
- 证据等级：`measured`（本次只读审计、向量复算、负例与门禁）+ `a06/a10` 静态证据（`verified`/`hypothesis_only`，非运行观察）；不提升为运行时事实。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：`py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、`py Tools/audit_file_lookup_chx_contracts.py --all`（期望 PASS）、`py Tools/audit_original_client_plan.py`（期望 PASS）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：`Docs/recon/file-lookup-chx-contracts.json`、`Docs/recon/file-lookup-chx-contracts.schema.json`、`Tools/audit_file_lookup_chx_contracts.py`；报告 `Docs/reports/LXJ-702-p0-file-lookup-chx.md`。
- `audit_file_lookup_chx_contracts.py` A06/A10 单卡与 `--all` 全 PASS，拒绝 18 个错误提升/篡改负例；16 份证据与 4 个源 DLL sha256、A06 6 向量 + A10 4 向量复算通过。
- 回归门禁全 PASS：动画契约（25 负例）、几何蒙皮契约（14 负例）、材质贴图契约（8 负例）、证据审计 `RESULT: OK`、计划审计 PASS、`preflight.py` `PREFLIGHT: ready`。
- 偏差/风险：A06 跨 PAK 实际顺序与胜出者、FileStorage `this+0x2c` 实际模式、`null.anm` 运行时语义及 A10 vtable/每帧合并等盲区保持 holdout；未运行原客户端，未改资产。
