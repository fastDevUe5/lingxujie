# 任务卡：LXJ-711（P1-04 UE 原生资产只读读回与映射验证）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_p1_readback`；基线提交：P1-03（`a9c2962a`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

在 P1-03 已生成的 7 个隔离 UE 原生包（`boss01_stand` 4 包、`m_donew_base` 3 包）上，用**官方 headless `UnrealEditor-Cmd.exe -run=pythonscript`**（`-unattended -nop4 -nosplash -nullrhi -NoSound`，隐藏窗口）执行**只重新打开、不重新导入**的只读读回：逐包确认对象路径/类/资产身份、输入 provenance 与账本哈希一致；对合同覆盖范围确认 Skeleton 骨骼数/骨骼名抽样、SkeletalMesh→Skeleton 引用、material slot 名及绑定、AnimSequence 绑定与长度/轨道事实，并与 P1-02 中间件（glTF）的合同字段逐项对账；把无法从 API/合同证明的运行时语义显式记为 `runtime_claims=0` / holdout。**不导入、不修改、不保存任何 Content 资产，不生成替代资产。**

## 先读

- `Docs/plans/original-client-replica-plan.md` §5.1/5.4/5.7 与 §10。
- `Docs/recon/p1-entry-list.json`（P1-04 要求、holdout/staging 边界）。
- `Docs/recon/consumer-contracts.json`、`material-texture-contracts.json`、`geometry-skinning-contracts.json`、`animation-time-contracts.json` 与 `Assets/OriginalClient/manifests/ue-import-ledger.json`、`conversion-ledger.json`、`source-manifest.json`。
- `Tools/original_import/ue_pilot_import.py` 的 `asset_info` 读回字段；`Tools/original_import/audit_ue_import.py`；`Tools/original_import/import_ue.py`。
- `Docs/tasks/LXJ-710-p1-ue-import-pilot.md` 与 `Docs/reports/LXJ-710-p1-ue-import-pilot-report.md`。

## 允许修改

- 新建 `Tools/original_import/readback_native.py`、`Tools/original_import/ue_native_readback.py`、`Tools/original_import/audit_native_readback.py`。
- 新建 `Assets/OriginalClient/manifests/ue-native-readback.json` 与 `*.schema.json`。
- 新建 `Docs/reports/LXJ-711-p1-native-readback-report.md`、本卡、必要的 `Saved/AgentScratch/` 只读探针/日志草稿。
- 更新 `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/plans/original-client-replica-plan.md` 仅限本卡执行证据/状态；不改 P1-03 的 7 个包、不覆盖导入账本。
- 若 log_scan 出现只由本次官方 headless 进程产生、已查明的 `LogUObjectGlobals` 非致命 legacy warning，按 AGENTS 白名单规则只加查明的条目并带上限；否则不加入白名单。

## 禁止

- 不重新导入、不覆盖、不保存任何 `Content/OriginalClient/P1/*` 资产；不执行 `import_ue.py --pilot`。
- 不导入贴图/材质、不生成自产/占位/替换资产、不改已有 7 包、不删/迁移方块工程验证资产。
- 不联网、不运行原客户端、不绕反作弊、不打开可见编辑器。
- 不把 `WorldGridMaterial` 默认绑定说成原版材质语义；不把 `m_donew` 的 0 轨道或 `AnimSequence` 的 2.0 秒长度推广为未证运行时行为；不把 staging 标为正式/可交付。
- 不在读回中调用任何会修改对象/保存包的 API（如 save_loaded_asset / import_asset_tasks）。

## 执行步骤

1. 先跑 `py Tools/preflight.py` 与 `py Tools/original_import/import_ue.py --verify-existing`，确认 P1-03 账本/7 包哈希未漂移。
2. 实现只读读回 headless 脚本：`unreal.AssetRegistryHelpers.get_asset_registry()` 枚举 `/Game/OriginalClient/P1/<job>`，逐包 `load_asset` 读回；**禁止调用导入/保存 API**。记录每包 SHA-256（与 ue-import-ledger 比对）、对象路径、类、资产名；Skeleton 的 bone tree 名称/数量；SkeletalMesh 的 skeleton 引用、material slot 名/绑定/数量；AnimSequence 的 length、骨架绑定、track 数（API 实际返回的字段；拿不到的写 null/未证）。同时读回对应的 P1-02 glTF 合同字段（JSON 解析，不导入 glTF）。
3. 写 `ue-native-readback.json`（闭合 schema）：`schema_version/phases/jobs[]`；每个 job 记录 `source_job`、`imported_package_hashes`（与 ledger 对账）、`asset_identity`、`skeleton_mapping`、`slot_mapping`、`animation_mapping`、`provenance_checked`、`runtime_claims: 0`、`not_proven[]`、`holdout[]`、`verdict`。明确区分 measured（读回 API 实际值）与 unproven/holdout；`material_binding` 的 `WorldGridMaterial` 记为导入器默认占位，不算原版材质映射。
4. 实现审计 `audit_native_readback.py --all`：闭合 schema 校验、文件/账本哈希核对、包数与 7 包一致、2 job 全过、Skeleton/slot/animation 的实测字段与 glTF 源合同一致（boss01_stand 66 bones/41 slots/AnimSequence length 2.0；m_donew_base 2 bones/4 slots/无动画；以实际读回与 glTF 字段为准）；至少 12 个**假通过**负例（缺包、改哈希、把 WorldGridMaterial 声称原版材质、把 0 track 声称已验证、把未绑定 skeleton 声称通过、staging 提升正式、超 12 包等）必须被拒绝。
5. 运行：`py Tools/original_import/readback_native.py --pilot`（真实官方 headless 只读读回，日志保存在 `Saved/OriginalClient/p1-04/ue/`）、`py Tools/original_import/audit_native_readback.py --all`；再跑 `py Tools/original_import/import_ue.py --verify-existing` 与 `py Tools/original_import/audit_ue_import.py --all` 证明导入账本/7 包未被本卡改动（哈希相同、只读读回 2/2）。
6. 写报告 `Docs/reports/LXJ-711-p1-native-readback-report.md`：列出 7 包的读回身份、provenance 对账、skeleton/slot/animation 映射结果、未证/盲区、日志行、假通过拒绝清单、限制。
7. 跑 `py Tools/preflight.py`（必须 `PREFLIGHT: ready`）；工作提交；创建并置 P1-05/LXJ-712 卡 `in_progress`；更新 timeline `p1-04` done、`p1-05` active；写 `Saved/AgentScratch/handoff.json` 并运行 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。不等待逐卡放行。

## 验收命令与期望

```powershell
py Tools/original_import/readback_native.py --pilot
# P1_NATIVE_READBACK: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0
py Tools/original_import/audit_native_readback.py --all
# SELF-TEST 12 false claims rejected
# P1_NATIVE_READBACK_AUDIT: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0
py Tools/original_import/import_ue.py --verify-existing
# P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0
py Tools/original_import/audit_ue_import.py --all
# SELF-TEST 12 false claims rejected
# P1_UE_IMPORT_AUDIT: PASS jobs=2 imported_assets=7<=12 readback=2/2 provenance_ok=2/2 staging_only=2/2 formal_import_admitted=0
py Tools/preflight.py
# PREFLIGHT: ready
```

验收以实际读回与审计输出为准；若脚本字段名/断言需要微调，必须同步更新本卡与报告的真实输出和可复制命令，不得只写“已验证”。

## 覆盖范围与盲区

- 覆盖：7 包身份/类/对象路径、账本/源 provenance 哈希、Skeleton 骨骼数/名称抽样、SkeletalMesh→Skeleton 绑定、material slot 名/数量/绑定状态、AnimSequence length/骨架绑定/轨道事实、glTF 合同字段对账。
- 盲区：不证明运行时蒙皮/动画播放/碰撞/材质观感；`WorldGridMaterial` 是默认占位而非原版材质；m_donew 0 track 来源未证；不导入新资产；不验证 A09 HFL、A11 UI、C02/C03 staging、A12 事件、C04 相机和 B 类运行时语义；不证明原客户端消费公式。

## 止损

- 若 P1-03 的 7 包哈希已漂移或任一包缺失/无法以官方 headless API 只读加载，停止并记录包路径/哈希/日志，不重新导入覆盖。
- 若官方 headless 读回需要写包/保存才能成功，视为阻断，不绕过；保留日志和失败前后哈希。
- 若 glTF 合同字段与 UE 读回冲突，以实测为准但不得静默改判；记录冲突行，标 holdout，等待 owner 决策。

## 交接

- 工作提交后写 `Saved/AgentScratch/handoff.json` 并运行 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；说明本卡完成/阻断、下一卡 P1-05（LXJ-712）唯一目标与恢复命令。
- 报告写入 `Docs/reports/LXJ-711-p1-native-readback-report.md`；结果 ≤5 行，详见 NEXT-SESSION 新一节。

## 结果（≤5 行）

- 结果：官方 headless 只读读回 2 job / 7 包全部通过：`P1_NATIVE_READBACK: PASS jobs=2 packages=7 identity=7/7 provenance=2/2 slot_mappings=2/2 skeleton_mappings=2/2 animation_mappings=1/1 runtime_claims=0`；`audit_native_readback.py --all` 12 假通过负例全拒并 PASS。
- 读回事实：boss01_stand 66 bones / 41 slots（全部 WorldGridMaterial 占位，原版材质绑定未证）/ AnimSequence 2.0s / 52 tracks（get_animation_track_names 长度）；m_donew_base 2 bones / 4 slots / 无 AnimSequence（0 track 未证）；未导入、未保存、7 包哈希前后一致；re-run 证据哈希一致。
- 偏差与盲区：`ue_track_count` 只是编辑器侧元数据长度；WorldGridMaterial 为默认占位非原版材质；运行时蒙皮/播放/材质观感未证；A09/A11/C02/C03/A12/C04/B01-B10 仍 fail-closed。完整证据见 `Docs/reports/LXJ-711-p1-native-readback-report.md` 与 `NEXT-SESSION.md` 最新节。
