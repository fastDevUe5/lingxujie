# 任务卡：LXJ-709（P1-02 确定性转换与 2/2 可重复性证明）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_p1_import`；基线提交：P1-01（`e122039b`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

从 P1-01 固定源清单选择契约覆盖的转换子集，用现有已验证的 `Tools/export_mod_anim_gltf.py` 把 `boss01_stand`（MOD+ANM）和 `m_donew`（MOD+ANM）转换为 glTF/bin 中间件；在相互隔离的两次独立运行中使用相同输出 basename，逐字节比较 glTF 与 bin 的 SHA-256，全部一致后写入 staging 目录与确定性账本。保留每个 job 的源哈希、工具哈希、staging/holdout 标记与语义限制；不导入 UE、不生成替代资产。

## 先读

- `Docs/plans/original-client-replica-plan.md` §5.1–§5.7、§10。
- `Assets/OriginalClient/manifests/source-manifest.json` 与 schema；`Docs/reports/LXJ-708-p1-source-manifest-report.md`。
- `Tools/export_mod_anim_gltf.py`（已有已验证 MOD/ANM → glTF 转换逻辑）；`Tools/lxj696_convert.py`（仅参照其隔离/哈希/证明风格）。
- `Docs/reports/LXJ-696-original-client-boss01-sample.md` 的已验基线；`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节。

## 允许修改

- `Assets/OriginalClient/manifests/conversion-plan.json`、`conversion-plan.schema.json`（新建）
- `Assets/OriginalClient/manifests/conversion-ledger.json`（新建）
- `Tools/original_import/convert.py`、`Tools/original_import/audit_conversion.py`（新建）
- `Assets/OriginalClient/converted/`（转换中间件；`.bin` 不进 git，`.gltf` 为文本）
- `Docs/reports/LXJ-709-p1-deterministic-conversion-report.md`（新建）
- `Docs/tasks/LXJ-709-p1-deterministic-conversion.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不改固定源/研究区原始字节。
- 不调用 UE 导入器、不写 Content/UE 资产、不生成替代资产或自产贴图；不删除/迁移方块验证资产。
- 不把 `candidate_only`（`boss_mob01.dds`）当源输入；不修改 P1-01 的 manifest/schema/审计语义；不删除 holdout/staging 标记；不把 staging 中间件宣称为已导入/已读回/已验证运行时动画。
- 不把 `m_donew` 的 0 条动画轨道写成动画已验证；不把不同 basename 的哈希差异伪造成“确定性通过”。

## 执行步骤

1. 写闭集 `conversion-plan.json` 与 schema：2 个 job：
   - `boss01_stand`：sample `boss01`，输入 `extracted/monster/boss_01.mod` + `boss01_stand.anm`；预期 joints=66、meshes=1、primitives=41、verts=4205、tris=1710、materials=41、animations=1、channels=52。
   - `m_donew_base`：sample `m_donew`，输入 `extracted/Character/m_donew.mod` + `m_donew.anm`；预期 joints=2、meshes=1、primitives=7、verts=280、tris=384、materials=4、animations=0、channels=0；显式标记 `anim_zero_tracks_unproven`、`staging_only`、`formal_import_admitted=false`。
   两个 job 均 `staging_only=true`、`formal_import_admitted=false`，列出与 MOD/ANM/材质相关的未闭合 holdout。
2. 实现 `Tools/original_import/convert.py`：加载并校验 P1-01 manifest 哈希/来源，再按 plan 校验每个输入是 manifest 正式文件且非 candidate；对每 job 分别启动两次独立子进程，输出到隔离临时目录 `Saved/OriginalClient/p1-02/jobs/<job>/run1|run2/<basename>.gltf`；两次使用同一输出 basename，比对 glTF 与 bin 的 SHA-256 逐字节一致后，复制到 `Assets/OriginalClient/converted/<domain>/<sample>/<job>/`；写 `conversion-ledger.json`（plan/source manifest/exporter/wrapper 哈希、输入哈希、两次运行哈希、输出哈希/字节数、glTF 统计、staging/holdout/flags）。任一不一致或违规即非零退出且不写“通过”账本。
3. 实现只读 `Tools/original_import/audit_conversion.py --all`：复算 plan/source manifest/exporter/wrapper 哈希；校验每个 formal 输入属于 manifest 且哈希一致；核对 ledger 的两次运行哈希、输出文件哈希/字节数、统计与预期；校验 staging/formal=false/holdout 非空；验证 `m_donew_base` 的零动画轨道不被提升；至少 12 个假通过负例（输入哈希改、加入 candidate、缺 manifest 文件、两遍哈希不同、输出 glTF/bin 被改、统计不符、formal=true、staging=false、holdout 为空、jobs 少/多/重复、路径越界、wrapper 哈希改、零动画被宣称为已证等）。
4. 实际运行转换两次证明（converter 内部独立两次 + 审计重算）与全部验收命令，记录实际输出到报告；写清 `m_donew` 的 0 tracks 是静态网格/未证动画语义的真实边界。
5. 写报告与卡结果；提交工作；创建 P1-03（LXJ-710）卡并启动；`Saved/AgentScratch/handoff.json` 运行 `py Tools/handoff.py --spec ...`；更新 timeline p1-02 done、p1-03 active。不等待逐卡放行。

## 验收命令与期望

```bash
py Tools/original_import/convert.py
# P1_CONVERSION: PASS jobs=2 runs=2/2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0
py Tools/original_import/audit_conversion.py --all
# P1_CONVERSION_AUDIT: SELF-TEST 12 false claims rejected
# P1_CONVERSION_AUDIT: PASS jobs=2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0
py Tools/audit_original_import.py --manifest-only
# ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：两个契约子集 MOD/ANM 的确定性 glTF/bin 转换与两次隔离运行逐字节一致性；源/工具/清单/输出哈希与统计；staging/holdout/formal=false 的 fail-closed 审计与负例。
- 盲区：不证明 UE Interchange 导入/读回、骨骼与材质槽在 UE 的映射、运行时动画播放、蒙皮权重 BLK-002 在 UE 中的影响；`m_donew` 零动画轨道仅证明转换输出边界，不证明其动画语义；不覆盖其他 19 个固定源文件或 P1 阶段总门。
- 证据等级：可复现的确定性文件转换与哈希对账（`reproduced`），不是运行时 `measured`。

## 止损

若任一正式输入与 manifest 哈希不一致、任一 job 两次运行 glTF/bin 哈希不一致、转换器报错或统计与预期不符，停在本卡并报告真实 job/文件/差异；不得改预期统计、换输出 basename 掩盖差异、删 holdout 或跳过 job 伪造 PASS。

## 交接

- 工作提交后写 `Saved/AgentScratch/handoff.json` 并运行 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json`。
- 下一卡 P1-03（LXJ-710）：官方 UE headless 隔离导入与 provenance，先 ≤12 pilot；保留本账本的 staging/holdout 标记。

## 结果（≤5 行）

- 转换与审计实跑通过：2 jobs / 4 outputs，两次隔离运行 glTF/bin 逐字节一致，仅 staging；wrapper 哈希回填账本。
- 复跑账本与 4 个输出共 5 文件 SHA 完全一致；manifest-only 与 `PREFLIGHT: ready` 通过。
- `boss01_stand` 保留 1 个动画（52 channels）；`m_donew_base` 0 tracks 保留 `anim_zero_tracks_unproven`，未宣称动画已证。
- 盲区：未做 UE 导入/读回、运行时动画、UE 材质/骨骼映射；未导入 Content，不生成替代资产。
- 完整证据与哈希：`Docs/reports/LXJ-709-p1-deterministic-conversion-report.md`。
