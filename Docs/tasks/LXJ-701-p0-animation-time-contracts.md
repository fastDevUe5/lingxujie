# 任务卡：LXJ-701（P0-05 动画采样/`first`/上界契约，A04/A05）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：`b77225e6`（P0-03 交接指针）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

把 A04（三采样器公式、无符号帧钳制、BST 重复键 tie-left、无 FPS/ticks/key_step 数值换算）与 A05（header `first=0xFFFFFFFF` 是惰性字段、消费者用 key 数组端点与 header `last` 上界、超界 hold last）落成机器可读契约、固定测试向量和只读审计，产出 `Docs/recon/animation-time-contracts.json`、`Docs/recon/animation-time-contracts.schema.json`、`Tools/audit_animation_time_contracts.py`。同时写“哨兵/循环/错误分支删除清单”和未证 timing 的 holdout 清单；不得把 FPS=30、ticks→frame、`key_step` 含义或 `first` 的用途写成已验证事实。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-05、A04/A05 行）
- `Docs/recon/a04.json`、`Docs/recon/a05.json`（只读证据）
- `Docs/recon/geometry-skinning-contracts.json`、`Docs/recon/geometry-skinning-contracts.schema.json`、`Tools/audit_geometry_skinning_contracts.py`（已冻结边界与审计风格）
- `Docs/tasks/LXJ-700-p0-geometry-skinning-contracts.md`、`Docs/reports/LXJ-700-p0-geometry-skinning-contracts.md`（前一卡）

## 允许修改

- `Docs/recon/animation-time-contracts.json`（新建）
- `Docs/recon/animation-time-contracts.schema.json`（新建）
- `Tools/audit_animation_time_contracts.py`（新建）
- `Docs/tasks/LXJ-701-p0-animation-time-contracts.md`
- `Docs/reports/LXJ-701-p0-animation-time-contracts.md`（新建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content/C++，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等工程验证资产。
- 不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不改研究区固定源/原始字节，不改 `a04.json`/`a05.json` 或已完成的 C01/C02/C04/A01/A02/A03/A06/A07/A08 合同。
- 不把 FPS=30、`frame=floor(elapsed*30)`、ticks→frame、`key_step=2/3/5` 的语义、header `first` 是循环/错误哨兵、或任何未定位的 reader/调用者写成已证；这些保持 `hypothesis_only`/holdout。
- 不写 sentinel 特判、不写循环/夹到 0 的下界分支、不把 `first` 当循环或错误处理；不把 `first` 从 header 中删除或改写原值（它不是错误，只是无已定位消费者）。
- 不把 time→frame 的假设硬编码成运行时行为；不改用非官方方式；不扩大任务；同一问题两轮无新证据就停；不擅自关闭编辑器。

## 执行步骤

1. 逐份读 `a04.json`、`a05.json`：A04 保留三采样器（A04 pos `FUN_63013a80`、rot `FUN_630140d0`、scale `FUN_63013ba0`）的 record 步长、`record+4` frame 字段、无符号钳制、BST tie-left、线性插值/Slerp/MatrixFromQuaternion 公式、`key_step` 在表索引/释放槽路径中的位置、Executive `FUN_63016480` 的两次无符号上钳制与无下钳制；A05 保留 `p_tigerbaby_07.anm` header 全字段、`first=0xFFFFFFFF` 惰性、key 数组端点 `[0,74]`、pos/rot/scale 记录数、重复键与未定位 reader 限制。
2. 写封闭的 `animation-time-contracts.schema.json` 与 `animation-time-contracts.json`：顶层含 `schema_version`、`scope: original_client_consumer_contracts`、`phase: P0-05`、`contracts`；A04/A05 各含 `gap`、`claim_level: static_only`、`source_status: verified`、`runtime_binding_executed: false`、证据路径与源文件 sha256、原始规则/公式、边界、holdout 和 `remove_sentinel_branches`/删除清单。A04 显式写 `frame_domain: uint32`、`unsigned_clamp_to_key_endpoints: true`、`unsigned_clamp_to_zero: false`、`loop_or_wrap: false`、`binary_search_duplicate_policy: left`、`key_step_numeric_role: none`、`fps_ticks_time_to_frame_consumer_proven: false`；A05 显式写 `header_first_value: 4294967295`、`header_first_ignored_by_located_consumers: true`、`header_first_runtime_role_proven: false`、`key_endpoint_bounds: [0,74]`、`header_last_upper_bound: 74`、`below_key_range_clamp_to_zero: true`、`above_header_last_hold_last: true`（仅按“无下钳制 + BST 末 key 夹持”证据表述，避免声称有显式下界判断）、`sentinel_special_case: false`、`loop: false`。JSON 用封闭字段，未知字段拒绝。
3. 在契约内固定至少 8 组可独立复算的测试向量（覆盖 A04：t 小于首帧、精确命中、区间中间、大于末帧、重复键 tie-left、负值/uint 边界、scale 与 pos 线性、rot slerp 的已知四元数；A05：t=0、0xFFFFFFFF、last=74、75、超过 75、header first 不参与）。向量只验证公式与边界，不声称运行了原客户端；未证 timing 不生成“官方 FPS”向量。
4. 写只读审计 `Tools/audit_animation_time_contracts.py`：校验 schema 形状、3 份证据/源文件 sha256、A04/A05 关键常量与 holdout、公式、测试向量数值（独立重新计算）、未证 timing 字段、删除清单；对内存副本执行至少 10 个负例并全部拒绝：A04 声称 FPS/ticks 换算已证、A04 改有符号 clamp/出错、A04 改 BST tie-right、A04 声称 key_step 参与插值、A05 声称 first 是循环/错误分支、A05 添加 sentinel 特判、A05 删掉 first 字段、A05 无上界/hold-last 错误、测试向量被篡改、holdout 改 verified。
5. 跑验收与门禁，写 `Docs/reports/LXJ-701-p0-animation-time-contracts.md`（证据等级、覆盖/盲区、偏差），然后交接并立即继续 P0-06（LXJ-702）；只有阶段验收通过或真正 blocked 才停。

## 验收命令与期望

```bash
py Tools/audit_animation_time_contracts.py --gap A04
# ANIMATION_TIME_CONTRACT: PASS A04 (static_only; unsigned_frames_no_fps_numeric_conversion; test vectors verified)
py Tools/audit_animation_time_contracts.py --gap A05
# ANIMATION_TIME_CONTRACT: PASS A05 (static_only; first_lazy_no_sentinel_branch; upper_bound_and_test_vectors_verified)
py Tools/audit_animation_time_contracts.py --all
# ANIMATION_TIME_CONTRACT: SELF-TEST 25 false promotions rejected
# ANIMATION_TIME_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
py Tools/audit_geometry_skinning_contracts.py --all
# GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/audit_material_texture_contracts.py --all
# MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)
py Tools/audit_original_client_plan.py
# ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
```

## 覆盖范围与盲区

- 覆盖：A04/A05 静态契约、公式、常量/边界、测试向量独立复算、禁止提升负例与只读门禁。
- 盲区：不执行原客户端，不验证 `FPS=30`/ticks→frame/time→frame producer、所有 `first` reader、未定位调用者、其他模块读取 `first` 的可能、`key_step` 的最终运行时语义；A05 的重复键动态命中未测，仅记录 BST tie-left 结构。未闭合项保持 `hypothesis_only`/holdout，只能由后续带新证据的独立任务关闭。
- 证据等级：`a04/a05` 静态证据（`verified`）+ 本次只读校验；运行时/timing 不升为已证。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、`py Tools/audit_animation_time_contracts.py --all`（期望 PASS）、`py Tools/audit_original_client_plan.py`（期望 PASS）；不改工具链可另跑 `bash Tools/log_scan.sh` 期望 `RESULT: 0`。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已冻结 A04/A05 封闭契约与 schema；A04 8 组、A05 7 组测试向量独立复算通过；`--gap A04/A05`、`--all` 全 PASS，25 个错误提升/篡改负例全部拒绝。
- 已验证：geometry `--all` PASS（14 负例）、material `--all` PASS（8 负例）、`audit_recon_evidence` RESULT: OK、`audit_original_client_plan` PASS、`preflight` ready、`git diff --check` 干净。
- 偏差/风险：`a04.json` 的 `block_layout` 摘要偏移与反编译代码冲突，契约以代码偏移为准；`FPS/ticks/time→frame`、`first` 运行时角色、`key_step` 释放槽语义、动态重复键仍为 holdout，未执行原客户端。
- 完整证据：`Docs/reports/LXJ-701-p0-animation-time-contracts.md`
