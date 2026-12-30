# 任务卡：LXJ-710（P1-03 官方 headless UE 隔离导入 pilot 与 provenance）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_p1_import`；基线提交：P1-02（`559e3ddf`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

用官方 **headless `UnrealEditor-Cmd.exe -run=pythonscript`**（`-unattended -nop4 -nosplash -nullrhi -NoSound`，窗口必须隐藏）对 P1-02 账本中的 2 个 staging 转换 job（`boss01_stand`、`m_donew_base`）执行受控 pilot 导入：以官方 Interchange/AssetImportTask 导入到隔离的 `/Game/OriginalClient/P1/<job>/` 路径，读回实际生成的 UE 原生资产（类、数量、包路径、骨骼/槽/动画等已可读事实），并把源路径/哈希、转换账本哈希、导入器版本、UE 映射和未证 holdout 写入 provenance 账本。**pilot 上限 12 个生成的资产包**；本卡不宣称 P1 阶段完成、不宣称运行时动画/蒙皮语义或正式资产交付。

## 先读

- `Docs/plans/original-client-replica-plan.md` §5（尤其 5.1/5.3/5.4/5.7）与 §10。
- `Assets/OriginalClient/manifests/conversion-plan.json`、`conversion-ledger.json` 及 schema；`Docs/reports/LXJ-709-p1-deterministic-conversion-report.md`。
- `Tools/lxj696_import.py`、`Tools/lxj696_verify.py`（只作官方 headless AssetImportTask/读回写法参照，不复用其硬编码路径与源码 PNG）；`Docs/reports/LXJ-696-original-client-boss01-sample.md`。
- `Docs/WORKFLOW-CORE.md`、`Docs/tasks/TEMPLATE.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节。
- 本机引擎 `Engine/Source` 官方 API 位置：`AssetImportTask` / `AssetTools.import_asset_tasks` / Interchange glTF 导入路径；先查源码再动手。

## 允许修改

- `Assets/OriginalClient/manifests/` 下新建导入计划/schema/ledger（例如 `ue-import-plan.json`、`ue-import-ledger.json`、schema；不改 P1-01/P1-02 既有 manifest 语义）。
- `Tools/original_import/` 下新建 pilot 导入、读回、审计脚本（建议 `import_ue.py`、`audit_ue_import.py`）。
- 仅在隔离目标 `/Game/OriginalClient/P1/` 下由官方导入器生成原生资产（`.uasset` 与 sidecar 是新产物；先 backing up/不覆盖既有资产）。
- `Saved/OriginalClient/p1-03/`、`Saved/Logs/` 的 headless 运行/读回证据。
- `Docs/reports/LXJ-710-p1-ue-import-pilot-report.md`（新建）、本任务卡、`Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json`（仅交接）。

## 禁止

- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序、不改固定源或研究区原始字节。
- 不启动可见编辑器、不手动操作 GUI、不在编辑器 GUI 中批量保存；不覆盖/删除/迁移方块工程验证资产（`/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等）。
- 不自产网格/贴图/动画/材质替换原版；不生成替代资产/占位材质来掩盖缺槽；不把 `candidate_only`（`boss_mob01.dds`）导入；不把 P1 样本设为默认启动/交付地图。
- 不把 `m_donew_base` 的 0 tracks 写成动画已验证；不把未证蒙皮/BLK-002、UE 骨骼槽映射提升为 `verified`；不把 pilot 的 `staging_only` 改成正式导入完成或跳过 holdout。
- 不修改 P1-01/P1-02 的固定源、转换输出或账本；如官方导入需要额外转换/参数，记录为真实差异并停在阻断点，不静默改转换器。
- 不把导入器/引擎版本、源哈希、读回事实只写进日志而不写进机器可读账本；不把“命令返回 0”当作读回通过。

## 执行步骤

1. 先做官方 API 调研：读本机 `Engine/Source` 与已有 `lxj696_import.py` 中 AssetImportTask/Interchange 用法；确认 headless 命令行、无窗口进程、pilot 目标目录与读回 API。把“官方机制/名称/源码位置/现状差距”写进报告。
2. 建立 `ue-import-plan.json` + 闭集 schema：仅纳入 P1-02 账本 `staging_only=true` 的 2 个 job，列出转换 glTF 路径/哈希、固定源 MOD/ANM 哈希链、目标 `/Game/OriginalClient/P1/<job>`、pilot 资产包上限 12、输入不包含纹理/自产资产、holdout 原样保留。计划不得把 m_donew 的 0 tracks 提升。
3. 实现 `Tools/original_import/import_ue.py --pilot`：先校验 P1-02 账本（固定源/转换输出/wrapper 哈希一致）。用 `subprocess` 隐藏启动 `UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=<pilot_script> -unattended -nop4 -nosplash -nullrhi -NoSound`，只让官方脚本对 2 个隔离目标执行官方 AssetImportTask/Interchange 导入并保存；捕获 stdout/stderr/日志路径/退出码。导入前确认目标包不存在或先备份；若生成资产包超过 12、出现目标路径冲突、或任何 job 失败，停止并报告，不继续扩大导入。
4. 实现只读读回脚本（可同一入口 `--readback` 或单独 `readback_ue.py`）：headless 加载 `/Game/OriginalClient/P1/<job>/` 生成物与 AssetRegistry，记录每个实际生成包的类、对象路径、字节/保存状态，以及可读回事实（例如骨骼/槽/动画数；仅记录 API 实际返回的字段）。没有任何纹理/自产资产被导入；若实际导入器额外生成包，如实记录并检查是否 ≤12，超过则按止损报告。
5. 写 `ue-import-ledger.json`：plan / conversion ledger / conversion plan / source manifest / 工具哈希、引擎版本、导入器类与路径、每个 job 的输入哈希、目标路径、实际生成包清单、读回事实、staging/holdout/formal_import_admitted=false、pilot 上限计数、日志路径与退出码。失败不得写 PASS 账本。
6. 实现 `Tools/original_import/audit_ue_import.py --all`：独立复算哈希与 provenance、目标路径越界/candidate/自产资产注入、包数上限、失败 job 伪造 PASS、m_donew 0 tracks 被写成动画已验证、staging/formal 篡改、读回失败/缺账本、旧资产覆盖等至少 12 个负例；负例全部拒绝。
7. 实跑全部验收命令并把实际输出、生成包清单、读回 JSON 摘要、日志与未证边界写入 `Docs/reports/LXJ-710-p1-ue-import-pilot-report.md`；更新本卡结果。
8. 提交工作；创建 P1-04（LXJ-711）卡并置 `in_progress`（P1-04 范围由本卡实际读回结果决定：在 pilot 稳定和 provenance 完整后扩展到剩余已选 clean 源/读回门禁，未证项留 holdout/staging）；更新 timeline `p1-03` done、`p1-04` active；写 `Saved/AgentScratch/handoff.json` 并运行 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。不等待逐卡放行。

## 验收命令与期望

```bash
py Tools/original_import/audit_conversion.py --all
# P1_CONVERSION_AUDIT: SELF-TEST 12 false claims rejected
# P1_CONVERSION_AUDIT: PASS jobs=2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0

py Tools/original_import/import_ue.py --verify-existing
# P1_UE_IMPORT: VERIFY existing official headless output (no re-import)
# P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0

py Tools/original_import/audit_ue_import.py --all
# P1_UE_IMPORT_AUDIT: SELF-TEST 12 false claims rejected
# P1_UE_IMPORT_AUDIT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0

py Tools/lxj696_convert.py
# 期望：LXJ696_CONVERT: PASS ... deterministic=True ...

py Tools/preflight.py
# PREFLIGHT: ready
```

> 首次真实导入已由 `py Tools/original_import/import_ue.py --pilot` 执行一次（官方 `UnrealEditor-Cmd.exe` 隐藏运行，日志 `P1_UE_IMPORT_RUN: OK jobs=2 assets=7`、`exit=0`）；为不覆盖已生成的 7 个包，收口验收改用只读复算入口 `--verify-existing`（重建 provenance 账本、不重新导入）。实际输出见报告。若实际生成包数 >12 或官方 headless API 在当前工程不可用，按“止损”停在真实阻断并报告补丁/前置条件，不绕过官方路径。

## 覆盖范围与盲区

- 覆盖：2 个 P1-02 job 的官方 headless Interchange 导入、隔离路径、实际生成资产包清单与读回、来源哈希链/工具/引擎版本 provenance、pilot ≤12 上限、staging/holdout 保留与负例审计；`lxj696` 既有样本回归与 `preflight`。
- 盲区：不覆盖其余固定源（贴图/MOD 全量/CHX/UI/场景等），不证明运行时动画播放、蒙皮权重 BLK-002 语义、全部材质槽在引擎中的最终外观，也不证明 P1 阶段总门或 P2 复刻；不宣称 `formal_import_admitted=true`。
- 证据等级：官方 headless 导入与读回为 `measured`（以真实日志/JSON/资产包为准）；转换哈希为 `reproduced`；任何无法从 UE API 读回的语义保持未知，不推断为已证。

## 止损

若任一官方导入 job 非零退出、读回缺资产或字段不符预期、目标生成包 >12、目标路径冲突/可能覆盖既有资产、账本源/转换哈希不一致、或 `candidate_only`/自产资产/替代物进入目标目录：立即停在本卡；保存日志、stdout/stderr、失败包状态与差异，不得改写预期、删除已有资产或绕过官方导入路径。若同一官方路径连续两次失败且日志无结论，写卡点报告（官方 API 出处、命令、证据、2–3 个假设、A/B 下一步）等人一起判断；不得把“没跑通”写成“官方不好使”。

## 交接

- 工作提交后写 `Saved/AgentScratch/handoff.json` 并运行 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；写清本卡完成/阻断、下一卡 P1-04（LXJ-711）的唯一目标与恢复命令。
- 报告路径：`Docs/reports/LXJ-710-p1-ue-import-pilot-report.md`。

## 结果（≤5 行）

- 结果：`P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0`；`P1_UE_IMPORT_AUDIT: PASS jobs=2 imported_assets=7<=12 readback=2/2 provenance_ok=2/2 staging_only=2/2 formal_import_admitted=0`。
- 偏差与风险：验收改为 `--verify-existing`（首次 `--pilot` 已导入 7 包，避免覆盖）；仅 staging、导入/读回为 measured，运行时语义未证；完整证据见 `Docs/reports/LXJ-710-p1-ue-import-pilot-report.md` 与交接 `NEXT-SESSION.md`。
