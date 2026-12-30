# LXJ-701（P0-05）报告：动画采样 / `first` / 上界契约

- 日期：2026-12-30
- 范围：`original_client_consumer_contracts`（只读静态契约）
- 结论：A04 / A05 已冻结为封闭机器契约；A04 8 组测试向量与 A05 7 组测试向量由独立纯 Python 参考实现复算通过；25 个错误提升/篡改负例全部被拒绝。

## 交付

| 产物 | 内容 |
| --- | --- |
| `Docs/recon/animation-time-contracts.json` | A04/A05 契约；顶层 `schema_version=1`、`scope=original_client_consumer_contracts`、`phase=P0-05` |
| `Docs/recon/animation-time-contracts.schema.json` | 封闭 schema 子集；枚举/常量/必填项/额外字段拒绝 |
| `Tools/audit_animation_time_contracts.py` | 只读审计：schema、证据/源文件 sha256、采样器/公式、向量复算、holdout、25 个负例 |
| `Docs/reports/LXJ-701-p0-animation-time-contracts.md` | 本报告 |
| `Docs/tasks/LXJ-702-p0-file-lookup-chx.md` | 下一卡 P0-06 |

## 冻结的语义

### A04：三采样器 / 无符号帧 / BST / `key_step`

- `claim_level=static_only`、`source_status=verified`、`runtime_binding_executed=false`、`runtime_output_observed=false`、`ue_import_behavior_proven=false`。
- 采样数据来自 `this` 的动画块：pos count=`block+0x08`/array=`block+0x9c`/stride `0x14`；rot count=`block+0x04`/array=`block+0x98`/stride `0x18`；scale count=`block+0x0c`/array=`block+0xa0`/stride `0x24`。三者 key frame 在 `record+0x04`，value 在 `record+0x08`。
- `frame_domain=uint32`；`unsigned_clamp_to_key_endpoints=true`；`unsigned_clamp_to_zero=false`；`loop_or_wrap=false`；`binary_search_duplicate_policy=left`；`key_step_numeric_role=none`；`fps_ticks_time_to_frame_consumer_proven=false`。
- `r = float((t - flo) mod 2^32 corrected by adding 4294967296.0 when the signed 32-bit difference is negative) / float((fhi - flo) mod 2^32 corrected the same way)`，仅用于采样区间；pos/scale 为线性插值，rot 为 slerp 后 `MatrixFromQuaternion`。
- 已定位 BST 比较为无符号，等键插入走左；精确命中的动态重复键结果未测，`A04-H6` 保持未证。
- `key_step` 已定位路径只见表索引乘 `0x10` 与释放槽，2/3/5 数值语义相同（`interpretation_as_release_proven=false`）；未把它解释为采样步长或帧选择。
- Executive `FUN_63016480`：两次无符号上钳制（slot cap 1、header last），不读 header first、不读 ticks/speed、无下钳制、无 loop、无 error return；虚拟调用目标未追（`A04-H4`）。
- 删除清单 4 条：不设 header.first_frame 下界/哨兵/循环起点；不做 ticks/speed 时间换算；不让 key_step 参与采样步长/跳帧；不将无符号比较改成有符号下界、回绕或错误返回。

### A05：header `first=0xFFFFFFFF` 惰性字段 / key 端点与 header 上界

- 样本 `p_tigerbaby_07.anm`：sha256 `03e751c1c7a37253a21dc8772dc08b642e0b6d3ae1d70c266576c596d7f8fe2a`；header `version=1,ticks=160,first=0xFFFFFFFF,last=74,speed=30,object_num=45,key_step=1`。
- `header_first_value=4294967295`；`header_first_ignored_by_located_consumers=true`；`header_first_runtime_role_proven=false`；`key_endpoint_bounds=[0,74]`；`header_last_upper_bound=74`；`below_key_range_clamp_to_zero=true`（仅记录“无显式下钳制 + uint32”的有效边界）；`above_header_last_hold_last=true`；`sentinel_special_case=false`；`loop=false`。
- 有效采样域：pos `[0,74]`、rot `[0,74]`、scale 通道缺失；记录数 pos 1064（75 个不同帧）、rot 2432（75 个不同帧）、scale 0。
- 已定位消费者：Executive `FUN_63016480`、pos/rot/scale 采样器、BST search `FUN_630060d0`、BST insert `FUN_63006060`、loader `FUN_63013770`；它们均未比较 `0xFFFFFFFF` 为动画哨兵。
- 删除清单 5 条：不把 `first==0xFFFFFFFF` 当未初始化/错误哨兵并错误返回；不把 first 当循环起点/回绕/首帧下界；不归一化/写回/剔除 first；不超过 last 时回绕或缺失记录，保持末帧 hold；不假设 `t<first` 触发有符号下界/underflow。

### 测试向量

- A04 共 8 组：`A04-V1-pos-below-first`（t=0 → clamp 首 key 1）、`A04-V2-pos-bracket`（r=0.5 线性）、`A04-V3-pos-above-last`（t=99 → 钳到末 key 3）、`A04-V4-pos-uint-max`（t=0xFFFFFFFF → 末 key 4，不是哨兵）、`A04-V5-scale-linear`、`A04-V6-rot-exact`、`A04-V7-rot-slerp-midpoint`、`A04-V8-bst-tie-left`（模型：重复键插入走左，精确查询返回首个相等根）。
- A05 共 7 组：`A05-V1-t0`、`A05-V2-t37`、`A05-V3-t74`、`A05-V4-t75-hold-last`、`A05-V5-t100-hold-last`、`A05-V6-t-uint-max-hold-last`、`A05-V7-header-first-lazy`（first=0xFFFFFFFF 不参与，有效下/上界来自 key 端点/header last）。
- 这些向量仅验证公式与静态边界，未运行原客户端，也不生成“官方 FPS”向量。

## 验收实测（2026-12-30）

```text
py Tools/audit_animation_time_contracts.py --gap A04
ANIMATION_TIME_CONTRACT: PASS A04 (static_only; unsigned_frames_no_fps_numeric_conversion; test vectors verified)
exit=0

py Tools/audit_animation_time_contracts.py --gap A05
ANIMATION_TIME_CONTRACT: PASS A05 (static_only; first_lazy_no_sentinel_branch; upper_bound_and_test_vectors_verified)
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

## 25 个负例（全部被 schema 或语义审计拒绝；`--all` 仅在全部拒绝时为 0）

1. 顶层 phase 改成 P0-04
2. A04 提升 `runtime_output_observed`
3. A04 提升 `ue_import_behavior_proven`
4. A04 `frame_domain` 改有符号 int32
5. A04 捏造 clamp-to-zero
6. A04 pos 采样器 count 偏移改成 block+0x04
7. A04 BST tie-right 提升
8. A04 `key_step` 改成秒
9. A04 提升 `fps_ticks_time_to_frame_consumer_proven`
10. A04 Executive 捏造 error return
11. A04 holdout 改成 verified
12. A04 BST 向量输出篡改
13. A04 源 DLL sha256 篡改
14. A05 header first 值改成 0
15. A05 捏造 sentinel 特判
16. A05 删除 below-range clamp 语义
17. A05 `header_first_ignored_by_located_consumers` 改 false
18. A05 删除 header.first 字段
19. A05 删除 above-header-last hold-last
20. A05 捏造 loop
21. A05 hold-last 向量篡改
22. A05 header-first-lazy 向量捏造 sentinel branch
23. A05 证据 sha256 篡改
24. A05 源 ANM sha256 篡改
25. A05 删除一个测试向量

## 覆盖范围与盲区

- 覆盖：A04/A05 契约的封闭形状与必需字段；`a04.json`/`a05.json` 与 A05 样本 ANM 的 sha256；已定位函数偏移/公式/常量；A04 8 向量与 A05 7 向量独立复算；holdout 状态与负例拒绝。
- 盲区：不执行原客户端；不验证 `FPS=30`/`frame=floor(elapsed*30)`、ticks→frame、time→frame producer；不证明 header `first` 在其他模块/线程的用途；不证明 `FUN_63016480` 的 `0x63009b20` 虚拟调用目标与时间单位；不观察动态重复键命中；不穷尽全模块的 `0xFFFFFFFF` 扫描或播放循环调度。`A04-H1..H6`、`A05-H1..H5` 均保持未证/假设状态，运行时证据为零。
- 证据等级：`measured`（本次实跑审计/向量复算/25 负例/门禁）；来源为既有静态分析 JSON（`verified`，不是运行观察）。未将静态证据提升为运行时事实。

## 偏差与风险

- 摘要与代码偏移差异已记录：`a04.json` 的 `consumer_semantics.block_layout` 摘要写成 rot+0x00/pos+0x04/scale+0x08，但反编译代码直接证实 pos count=`*(this+8)`、rot=`*(this+4)`、scale=`*(this+0xc)`；契约与审计以代码偏移为准，没有修改证据 JSON，也不据此声称 UE 导入已执行。
- 审计 schema 使用与 LXJ-700 相同的手写 JSON Schema 子集（含 `$ref/type/const/enum/required/additionalProperties/items/minItems/minLength/pattern/minimum`），不是通用 JSON Schema 引擎；当前契约未使用 `uniqueItems`/`oneOf`/`format`。
- 本卡没有修改研究区、固定源、UE Content/C++ 或方块工程验证资产；没有联网、运行原客户端或绕过反作弊。
- 下一卡 P0-06（LXJ-702）按计划继续：A06 文件查找/缺失回退与 A10 CHX 槽装配契约。
