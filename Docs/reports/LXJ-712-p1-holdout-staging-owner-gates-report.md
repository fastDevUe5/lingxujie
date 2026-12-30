# LXJ-712 P1-05 holdout / staging / owner gates 报告

- 卡：`Docs/tasks/LXJ-712-p1-holdout-staging-owner-gates.md`（P1-05）
- 日期：2026-12-30
- 结论：`P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0`；6 门共 173 条检查全部为真；负例自测 12/12 拒绝。

## 1. 官方机制与实现定位

本卡是**只读机器门禁**，不创建/导入/保存任何 UE 资产，也不启动 UnrealEditor-Cmd。官方机制就是 UE 无关的 Python 文件读写与 JSON Schema 校验（与 `Tools/original_import/audit_conversion.py`、`Tools/original_import/audit_native_readback.py` 同一形态）。无引擎类/函数依赖，因而没有「引擎源码位置」可引；唯一需要对齐的工程合同是 `Docs/recon/p1-entry-list.json` 与四本已入库账本。

## 2. 产出

| 文件 | 说明 |
| --- | --- |
| `Tools/original_import/gates_p1.py` | 只读门禁：读 11 个输入 → 重算 6 门 → 写 `p1-gate-ledger.json`（`--write`）或读回校验（`--check`） |
| `Tools/original_import/audit_p1_gates.py` | 负例自测：先用当前输入重算并 `validate_ledger` 正向通过，再对账本做 12 次深改副本并断言每条被对应诊断拒绝（`--all`） |
| `Assets/OriginalClient/manifests/p1-gate-ledger.json` | 机器账本：12 个顶层键（schema_version/ledger_id/phase/card/task/policy/inputs/gates/items/facts/counts/verdict），11 个输入 SHA-256 |
| `Assets/OriginalClient/manifests/p1-gate-ledger.schema.json` | 闭合 schema（2020-12），required + additionalProperties:false + 固定常量 |

## 3. 六个门与检查数（全部 pass）

| gate id | checks | 断言要点 |
| --- | --- | --- |
| `formal_allowed_set_fixed` | 9 | 正式语义集 == 9 项固定集；与 staging/holdout/excluded 两两不交；与 staging+holdout 构成 P0 26 项划分；B01..B10 在 holdout 内 |
| `holdout_fail_closed` | 28 | A09/A11/C04 均 disposition=blocked_with_explicit_holdout、非 verified 级 static_status、有剩余 holdout；HFL/UI/C04 合同 runtime_admitted=false；HFL 5 条 / UI 12 条 holdout 状态均为 hypothesis_only 或 blocked；C04 camera/height/scale blocked 且 raw_mesh_local_only |
| `staging_only_preserved` | 32 | C02/C03 合同 disposition 与 landing_scope 仍 staging；C03 claim_level=staging_only、ue_import_behavior_proven=false、route=decoded_rows_to_staging_json_only、forbidden_outputs 含 UDataTable；A12 static_only 且运行时绑定/输出均 false；A03 excluded_from_slice、corpus_plane_samples=0、sample_policy=excluded_no_fabrication；conversion/import/readback 三本账本均 staging_only、无 formal_import_admitted_job |
| `owner_b_needs_owner` | 69 | B 账本 status=needs_owner、runtime_permitted=false、owner_approval_required=true、observed_runtime_evidence=[]；10 条 entry 均 owner_decision=pending、runtime_observation_recorded/runtime_admitted=false、does_not_block 与 extension_card_rule 非空；readback runtime_claims=0 |
| `placeholder_or_self_made_not_formal` | 27 | source manifest fixed_source_only、samples=2、candidate_only_files=1、unresolved=0、batch_policy 禁止 placeholder/原客户端/联网；candidates_excluded=[boss_mob01.dds] 且 formal_identity_admitted=false；import/readback policy 禁 candidate-only、禁自产/占位、禁覆盖；三本账本 job 输入 0 次出现 boss_mob01；每个读回 job slot 绑定闭合、全部为 importer 默认占位材质且 original_material_binding_proven=false、not_proven 含 worldgrid_placeholder_material_binding_unproven |
| `zero_track_unproven_preserved` | 8 | conversion：boss01 仍有 animation_runtime_unproven 与 material_binding_unproven，m_donew 仍有 anim_zero_tracks_unproven；readback：m_donew gltf/UE 动画数均为 0、zero_animation_match=true、track_count_verified=false 且保留 zero-track 与占位材质 holdout；boss01 UE 动画 1 条、轨道数（52）为正且保留 animation_runtime_unproven |

## 4. 验收命令与实际输出

```text
> py Tools/original_import/gates_p1.py --write
P1_GATES: WRITE Assets/OriginalClient/manifests/p1-gate-ledger.json
P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0

> py Tools/original_import/gates_p1.py --check
P1_GATES: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0

> py Tools/original_import/audit_p1_gates.py --all
P1_GATES_AUDIT: SELF-TEST 12 false promotions rejected
P1_GATES_AUDIT: PASS gates=6 formal=9 staging=4 holdout=3 owner=10 runtime_claims=0 placeholder_or_self_made_formal=0
```

## 5. 12 个负例（audit_p1_gates.py `_negatives()`）

1. holdout A09 disposition 改 verified → `holdout A09 not fail-closed`
2. staging C03 claim_level 改 formal → `staging C03 not fail-closed`
3. items.formal 追加 A03 → `formal allowed set mismatch`
4. facts.owner.runtime_admitted=1 → `owner runtime_admitted not zero`
5. facts.owner.owner_decision_pending=9 → `owner decision not pending`
6. facts.owner.runtime_claims=1 且 counts.runtime_claims=1 → `runtime_claims not zero`
7. facts.placeholder.original_material_binding_proven_jobs=1 → `placeholder material binding counted as original`
8. facts.candidate_only.in_import_inputs=1 → `candidate-only source entered conversion/import/readback inputs`
9. facts.staging.formal_import_admitted_jobs=1 → `staging formal_import_admitted_jobs not zero`
10. inputs[0].sha256 改 64 个 0 → `input sha256 mismatch`
11. facts.zero_tracks.m_donew_base 改 not_applicable → `zero-track holdout missing`
12. gates[0].verdict 改 fail → `gate formal_allowed_set_fixed not pass`

## 6. 输入与证据覆盖范围 / 盲区

- 输入（11 项，全部入库文本）：`Docs/recon/p1-entry-list.json`、`p0-stage-acceptance.json`、`b-needs-owner.json`、`hfl-material-consumer-contracts.json`、`ui-tree-contracts.json`、`bin-staging-audio-contracts.json`、`geometry-skinning-contracts.json`、`Assets/OriginalClient/manifests/source-manifest.json`、`conversion-ledger.json`、`ue-import-ledger.json`、`ue-native-readback.json`。账本记录它们各自的 SHA-256。
- 覆盖：门禁断言**合同与账本的字段/集合/哈希**的当前状态，并重算与账本逐字段相等。
- 盲区：本门禁不重新打开 UE、不重跑导入/读回、不验证资产二进制字节（那是 LXJ-710/LXJ-711 与后续阶段总门的范围）；不验证被指针的 recon 文档正文语义，只验证其 JSON 字段；不判断版权/法律风险，只登记来源与禁用项；未使用 jsonschema 库做外部 schema 文件校验（schema 作为独立 JSON Schema 文件提供，门禁用代码内闭合校验与重算一致性保证）。

## 7. 硬约束核对

- 不联网：是（纯本地读文件）。
- 不运行原客户端/官方服、不绕过反作弊：是。
- 原版文件为唯一真源：门禁只读清单与账本，候选 DDS 保持 candidate-only、零次进入转换/导入/读回输入。
- 不删/迁移/覆盖工程验证资产：本次只新增工具、清单与账本 JSON，未触碰 Content/ 或 Assets/OriginalClient 下既有资产。
- B01–B10 保持 needs_owner 非阻塞：门禁验证 10 条均 pending 且记录 does_not_block。
- staging_only / formal_import_admitted=false 保留：三本账本均校验。
