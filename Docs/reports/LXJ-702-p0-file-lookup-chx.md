# LXJ-702（P0-06）报告：文件查找 / 缺失回退 / CHX 槽装配契约

- 日期：2026-12-30
- 范围：`original_client_consumer_contracts`（只读静态契约）
- 结论：A06 / A10 已冻结为封闭机器契约；A06 6 组规则向量与 A10 4 组规则向量由只读审计独立复算通过；18 个错误提升/篡改负例全部被拒绝。未运行原客户端，所有运行时语义保持未证。

## 交付

| 产物 | 内容 |
| --- | --- |
| `Docs/recon/file-lookup-chx-contracts.json` | A06/A10 契约；顶层 `schema_version=1`、`scope=original_client_consumer_contracts`、`phase=P0-06`；sha256 `cd3fa35f1593d92f20af130287c5e59472bca9591f47bf4e9f36205d3dc14484` |
| `Docs/recon/file-lookup-chx-contracts.schema.json` | 手写封闭 JSON Schema 子集；sha256 `59a4e27b63be752ac53105d29ea8749a92f965b09995bda1c6d905d9d07b470e` |
| `Tools/audit_file_lookup_chx_contracts.py` | 只读审计：schema、证据/源 DLL sha256、A06/A10 关键常量/顺序、向量复算、holdout、18 个负例 |
| `Docs/reports/LXJ-702-p0-file-lookup-chx.md` | 本报告 |
| `Docs/tasks/LXJ-703-*.md` | 下一卡 P0-07（交接后创建） |

## 冻结的语义

### A06：lookup 归一化、缺失回退与首切片条件

- 两者均为 `claim_level=static_only`、`source_status=verified`、`runtime_binding_executed=false`、`runtime_output_observed=false`、`ue_import_behavior_proven=false`。
- 归一化 `FUN_67002a10`：去路径、ASCII 小写、保留扩展名；无候选扩展名回退，不把 `.mod` 顶替 `.anm`。
- FileStorage `FUN_670017b0`：单一 VBH 表 `this+0xc`；模式 `this+0x2c` 2=直接磁盘、1=表后磁盘回退、其他=仅查表；运行时实际模式未证。
- ANM 缓存 `FUN_63009080`：命中复用 vtable+4；miss 构造 `0xb8` 字节对象经 `FUN_63013750`/`FUN_63013770` 并 `FUN_630144e0` 入表；动作注册链 `FUN_63015b70→FUN_63009ab0→FUN_63009080`，缓存项 vtable+0x34。
- Executive `FUN_65007e80`：缺失 ANM 返回 0 后继续解析，不中止、无候选重试；OpenFile 缺失返回 0、`File Not Found : %s`、无候选/扩展名回退。
- 跨 PAK 同名（A06-C8）：只作为“后注册覆盖”模型，保持 `hypothesis_only`；`registration_order_proven=false`、`runtime_actual_winners_proven=false`，不声称实际 PAK 装载顺序或运行时胜者。
- 首切片条件：621 组跨 PAK 同名、57 个缺失 ANM、22160 次查表、22217 次调用、12194 次 NULL.ANM 字面量引用；去重、排除缺失引用、不使用替身资产；NULL.ANM 按字面量 `null.anm` 查表，哨兵语义未证。
- 证据与源 DLL sha256 已固定：`a06.json` `34567d3c0b0eb11ecaea6465b14da91bc96a33718c52d34fc6ac3c5bfad30545`；SS3DExecutiveForMuk.dll `520b3752…`、SS3DGeometryForMuk.dll `8d97819b…`、SS3DFileStorage.dll `2e5b9214…`。

### A10：扩展名分派与 CHX 槽装配

- 扩展名分派 `FUN_6500aa00`：MOD/mod→单模型记录，CHR/chr→token 扫描 `*MOD_FILE_NAME` 块，CHX/chx→读 header+count 后逐 `*MOD_FILE_NAME` 块；CHX-only gate `FUN_6500f390` 只接受 CHX/chx，拒绝集 `reject_others=true`。
- CHX 解析：header `0x6501a54c`、count `0x6501a57c`、块解析 `FUN_65007e80`；每模型按文件 token 顺序、不按类别重排；模型 vtable +0x10、object id +0x18、motion count +0x28、material count +0x2c、名称 +0x34/+0x38。
- 槽容器：数组 `this+0x3c`、stride 8、count `this+0x7c`；替换 `FUN_6500f390` 做 `index < count` 边界检查，仅 CHX/chx，旧记录 teardown 顺序 `+0xa4,+0xa8,+0x1c,+8`，覆盖 `+0x3c,+0x40`，new init `+0x14`，重算 `FUN_6500ec30`，解绑 `FUN_6500ee60`；冲突规则为 last-write-wins。
- 装配 `FUN_6500ec30`：槽 index 从 0 到 count-1 升序，bounding `+0x10`（0x18 dwords），consume `+0x14`；仅静态模型，`runtime_claims=false`。
- 盲区保持 holdout：`A10-H1..H4`（vtable 实际目标、每帧几何/变换合并、count 运行时行为、88/48 数值异常）状态均 `unproven`；`A06-H1..H4` 分别为 hypothesis_only/unproven/hypothesis_only/unproven。证据 `a10.json` sha256 `875615a6…`，另固定 SS3DRendererForMuk.dll `75d65e76…`。

### 规则向量

- A06 6 组：`A06-V1 normalize_lookup`（`NPC\Boss/Attack.ANM`→`attack.anm`，扩展名保留）、`A06-V2 cache_hit`（V1 缓存，不重建）、`A06-V3 missing_anm_continues`（缺失继续，后续 `idle.anm` 仍解析）、`A06-V4 openfile_missing_table_only`（缺失返回 0，无候选重试）、`A06-V5 cross_pak_single_key`（算法模型：被覆盖键 `a.anm`→`pak2`，不是实际 PAK 胜者）、`A06-V6 null_literal_lookup`（`NULL.ANM`→`null.anm` 字面量）。
- A10 4 组：`A10-V1 slot_last_write_wins`（同 index 后写覆盖）、`A10-V2 assembly_ascending`（升序 0,1,…）、`A10-V3 chx_gate`（非 CHX 拒绝）、`A10-V4 slot_teardown_order`（旧 teardown 顺序）。
- 这些向量只验证规则与边界，不代表执行了原客户端或 UE 导入。

## 验收实测（2026-12-30）

```text
py Tools/audit_file_lookup_chx_contracts.py --gap A06
FILE_LOOKUP_CHX_CONTRACT: PASS A06 (static_only; normalized_basename_lookup_no_extension_fallback; missing_anm_nonfatal)
exit=0

py Tools/audit_file_lookup_chx_contracts.py --gap A10
FILE_LOOKUP_CHX_CONTRACT: PASS A10 (static_only; slot_last_write_wins_ascending_assembly; holdouts_kept)
exit=0

py Tools/audit_file_lookup_chx_contracts.py --all
FILE_LOOKUP_CHX_CONTRACT: SELF-TEST 18 false promotions rejected
FILE_LOOKUP_CHX_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_animation_time_contracts.py --all
ANIMATION_TIME_CONTRACT: SELF-TEST 25 false promotions rejected
ANIMATION_TIME_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_geometry_skinning_contracts.py --all
GEOMETRY_SKINNING_CONTRACT: SELF-TEST 14 false promotions rejected
GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_material_texture_contracts.py --all
MATERIAL_TEXTURE_CONTRACT: SELF-TEST 8 false promotions rejected
MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
exit=0

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
exit=0

py Tools/preflight.py
PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
exit=0
```

## 18 个负例（全部被 schema 或语义审计拒绝）

1. 顶层 phase 漂移到 P0-05
2. A06 提升 `runtime_binding_executed=true`
3. A06 提升 `ue_import_behavior_proven=true`
4. A06 归一化删除去路径步骤
5. A06 归一化加入扩展名回退
6. A06 缺失 ANM 加入候选名回退
7. A06 缺失 ANM 改为中止解析
8. A06 提升跨 PAK 实际胜出者已证
9. A06 首切片同名组数改为 622
10. A06 holdout 改为 verified
11. A10 把 MOD 分派成 CHX header/count 路径
12. A10 每模型解析按类别重排
13. A10 槽冲突规则改为 first-wins
14. A10 装配改为降序
15. A10 旧 teardown 顺序篡改
16. A10 移除 CHX-only gate
17. A10 提升运行时声明为 true
18. A10 holdout 改为 verified

## 覆盖范围与盲区

- 覆盖：A06/A10 契约的封闭形状与必需字段；`a06.json`/`a10.json` 与 4 个源 DLL 的 sha256；已定位函数偏移、槽布局、替换/装配顺序与首切片条件；A06 6 向量 + A10 4 向量独立复算；18 个负例拒绝；只读门禁与回归审计。
- 盲区：不执行原客户端；不验证跨 PAK 实际注册顺序/胜出者、FileStorage `this+0x2c` 实际模式与磁盘回退、PAK loader 调用方、ANM `null.anm` 运行时语义；A10 不证明 loader/model/slot vtable 实际目标、每帧 +0x14 实际几何/变换合并、count token 运行时行为、88/48 数值异常。`A06-H1..H4`、`A10-H1..H4` 均未关闭，运行时证据为零。
- 证据等级：`measured`（本次实跑审计、向量复算、18 负例与门禁）；来源是既有静态分析 JSON（`verified`/`hypothesis_only`），不是运行观察；未把静态证据提升为运行时事实。

## 偏差与风险

- 审计 schema 沿用前一卡的手写 JSON Schema 子集（`$ref/type/const/enum/required/additionalProperties/items/minItems/maxItems/minLength/pattern/minimum`），不是通用 JSON Schema 引擎；当前契约未使用 `uniqueItems`/`oneOf`/`format`。
- A06-C8 与 V5 明确是“后注册覆盖”算法模型；实际 PAK 装载顺序与运行时胜者仍未知，不能用于导入决策中的冲突消解。
- 首切片 621/57/12194 仅是静态条件统计；本次未读取/扫描原版资产做新的导入，也未生成任何资产或替身。
