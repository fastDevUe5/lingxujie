# LXJ-703（P0-07）报告：BIN staging 约束与音频循环/距离契约

- 日期：2026-12-30
- 范围：`original_client_consumer_contracts`（只读静态契约）
- 结论：C03 冻结为**仅 staging**的 110 表 shape 契约，明确禁止命名列、`UDataTable`/`UPrimaryDataAsset` 玩法字段与 gameplay 推断；A12 冻结 SoundLib 的循环/音量/3D 距离静态语义，事件映射保持 `blocked`、事件时机保持 `hypothesis_only`。4 组 C03 向量 + 7 组 A12 向量由只读审计独立复算通过，18 个假通过/篡改负例全部被拒绝。未运行原客户端、未联网、未观察运行时音频。

## 交付

| 产物 | 内容 |
| --- | --- |
| `Docs/recon/bin-staging-audio-contracts.json` | C03/A12 契约；sha256 `dd53f11e05ba0bcae917ff7a1f8c1cb510c0226fbe0bf8f54c2abed6c32b5020` |
| `Docs/recon/bin-staging-audio-contracts.schema.json` | 封闭 JSON Schema 子集；sha256 `1ed26b5608200f0d93ec9f20788eb742c9e9c9d8423115f5cd9f45354129845f` |
| `Tools/audit_bin_staging_audio_contracts.py` | 只读审计：schema、证据/DLL sha256、冻结常量、110 表摘要、独立向量复算、holdout、18 负例 |
| `Docs/reports/LXJ-703-p0-bin-staging-audio.md` | 本报告 |
| `Docs/tasks/LXJ-704-*.md` | 下一卡 P0-08（交接时创建） |

## 冻结的语义

### C03：110 张 BIN 表仅作 staging

- 证据 `Docs/recon/c-c03.json` sha256 `67870c20a961dead2f0e60a6960e3e64645b5b3dc439de784ae3bdfa2483a4da`，`status=partial`。
- 契约 `claim_level=staging_only`、`source_status=partial`、`runtime_binding_executed=false`、`runtime_output_observed=false`、`ue_import_behavior_proven=false`。
- 计数：110 表全部 `decoded`（blocked=0），decoded_bytes=12112047；profiled_columns=1073、profiled_rows=137413；uniform_width 86、varying_width 24；encoding_heuristic 为 binary=20 / cp949=31 / utf-8=59；version_bases 15042016=35 / 20040308=42 / 20150413=12 / 20230131=21。
- 110 条 `tables` 仅复制证据的 `logical_path/type/version_base/rows/uniform_columns/profiled/status/encoding_heuristic`，不新增列名、不改名、不推断列类型或行键。
- `ue_import_policy.route=decoded_rows_to_staging_json_only`；`forbidden_outputs=[UDataTable,UPrimaryDataAsset,named_columns,gameplay_values]`；`datatable_generation_allowed=false`、`primary_data_asset_generation_allowed=false`、`column_identity_proven=false`、`column_names_proven=false`、`row_key_semantics_proven=false`、`gameplay_semantics_proven=false`；`blocked_until` 保留证据三项。
- holdout：C03-H1 列身份/类型、C03-H2 行键语义、C03-H3 玩法解释、C03-H4 UE 导入行为，全部 `unproven`、`runtime_admitted=false`。

### C03 向量

- C03-V1 `shape_census`：由证据全表重算计数/编码分布。
- C03-V2 `version_census`：对 110 表重算 `version_base` 直方图。
- C03-V3 `shape_digest`：对全部 shape 记录做规范化 JSON 后计算 sha256 `461c5acacda9db95456e9ed60536800ef04060400b0eef3a931ab6fe86786d26`（单一摘要覆盖所有表路径/类型/版本/行数/列数/状态/编码启发式）。
- C03-V4 `staging_role`：从证据 `ue_import_spec.route` 重算 staging-only 策略、禁止项与未证标记。

### A12：SoundLib 参数静态语义

- 证据 `Docs/recon/a12.json` sha256 `c75c5bab3969ef5f3808183e64943567ccfee18800da7609724e1d575b81a494`；`status=verified` 仅指 SoundLib 参数层，子任务 event-id binding 为 `blocked`、event timing 为 `hypothesis_only`。
- 契约 `claim_level=static_only`、`source_status=verified`、`runtime_binding_executed=false`、`runtime_output_observed=false`、`ue_import_behavior_proven=false`、`runtime_audio_observed=false`、`soundlist_event_import_allowed=false`。
- 源 DLL 摘要（审计同时核对磁盘实际文件）：SoundLib.dll `067770704c83d27fe71a555b365da4c38989887db04a131deb78cc4002009555`；SS3DAudio_muk.dll `e8bb93f99a4f4c1adf8c918c2ec41777caa6a4944f93a93ab4d582fd853cf927`；mss32.dll `7855b8fbae917cb8449f2d4361ab61b5ecec4df0a11130d797cb0aa99b4260ea`。
- 布局：对象 `0xb4`（180 字节）、vtable `+0x00`、3D 位置 `+0x04/+0x08/+0x0c`、`+0x10 volume_3d`、`+0x18 sample_handle`、`+0x24 max_distance`、`+0x28 min_distance`、`+0x2c loop_flag`、`+0x60 digital_driver`、`+0x64 stream_handle`、`+0x68 bgm_volume`（默认 0.5）、singleton `_DAT_10025fc0`。
- 循环：`FUN_100039e0` 的 3D `loopFlag!=0 → AIL_set_3D_sample_loop_count(handle,0)`（无限），`0 → 1`（一次），随后 `AIL_start_3D_sample`；`FUN_10002270` 的 PlayBGM 永远 `AIL_set_stream_loop_count(stream,0)`（无限），成功返回 0、打开失败返回 7。
- 音量：`FUN_10002400` BGM 要求 `[0,1]`，越界不存储但仍写调试字符串；`FUN_10003d60` 的 3D 音量要求 `[0,1]`，越界触发 assert。
- 距离：`FUN_10003b70` 要求 `0 <= min <= max`，存 `+0x24 max`/`+0x28 min`，按 `(handle, max, min)` 调用 `AIL_set_3D_sample_distances`。
- 事件映射：`status=blocked`、`static_call_chain_found=false`、`routing=hypothesis_only`、`soundlist_event_import_allowed=false`；SoundList 研究区统计仅转引（1675 SNDIDX、5844 #SOUNDNUM、399 unique IDs、267 missing、490 resolved=476 wav/14 mp3），未重跑解析器。
- 时机：`status=hypothesis_only`，`runtime_observed=false`、A/V sync、事件合并、fade 均未证；`runtime_audio.observed=false`。
- holdout：A12-H1 事件 ID 派发到 SoundLib 调用、A12-H2 CoAudio→SoundLib 路由、A12-H3 事件时机/合并/fade/A-V 同步，全部 `runtime_admitted=false`，状态分别 blocked/hypothesis_only/hypothesis_only。

### A12 向量

- A12-V1/V2 `loop_3d_flag`：`true→0/infinite`、`false→1/once`，均在 loop count 后 start。
- A12-V3 `bgm_stream`：流循环恒 0、无限、成功返回 0、打开失败返回 7、无 once 模式。
- A12-V4 `bgm_volume_gate`：`[-0.1,0,0.5,1,1.1]` 只接受 `[0,0.5,1]`，越界仍置调试输出。
- A12-V5 `volume_3d_gate`：`[-0.1,0,1,1.1]` 只接受 `[0,1]`，越界 assert 条件 `v < 0.0 or v > 1.0`。
- A12-V6 `distance_gate`：测试对 `(max,min)` 要求 `0 <= min <= max`，存 `+0x24/+0x28`，参数顺序 `(handle,max,min)`。
- A12-V7 `event_binding_status`：静态调用链 false、路由 hypothesis_only、事件映射 blocked、时机 hypothesis_only、SoundList 事件导入 false。

## 验收实测（2026-12-30）

```text
py Tools/audit_bin_staging_audio_contracts.py --gap C03
BIN_STAGING_AUDIO_CONTRACT: PASS C03 (staging_only; 110_table_shapes; no_column_identity_or_gameplay_import)
exit=0

py Tools/audit_bin_staging_audio_contracts.py --gap A12
BIN_STAGING_AUDIO_CONTRACT: PASS A12 (static_only; soundlib_loop_volume_distance; event_mapping_blocked_and_timing_hypothesis_only)
exit=0

py Tools/audit_bin_staging_audio_contracts.py --all
BIN_STAGING_AUDIO_CONTRACT: SELF-TEST 18 false promotions rejected
BIN_STAGING_AUDIO_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
exit=0

py Tools/audit_file_lookup_chx_contracts.py --all
FILE_LOOKUP_CHX_CONTRACT: SELF-TEST 18 false promotions rejected
FILE_LOOKUP_CHX_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)

py Tools/audit_animation_time_contracts.py --all
ANIMATION_TIME_CONTRACT: SELF-TEST 25 false promotions rejected
ANIMATION_TIME_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)

py Tools/audit_geometry_skinning_contracts.py --all
GEOMETRY_SKINNING_CONTRACT: SELF-TEST 14 false promotions rejected
GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)

py Tools/audit_material_texture_contracts.py --all
MATERIAL_TEXTURE_CONTRACT: SELF-TEST 8 false promotions rejected
MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11

py Tools/preflight.py
PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 18 个负例（全部被 schema/证据摘要/语义审计拒绝）

1. 顶层 phase 漂移
2. C03 提升 field names（`column_identity_proven=true`）
3. C03 允许 `UDataTable`/`UPrimaryDataAsset`
4. C03 `column_names_proven=true`
5. C03 改为命名玩法表
6. C03 声称已绑定 consumer
7. C03 holdout 改为 verified
8. C03 证据 sha256 篡改
9. A12 loop true 改成 once
10. A12 BGM 改成 once
11. A12 越界音量仍存储
12. A12 距离 `min>max` 被接受
13. A12 event-id 映射改 verified
14. A12 timing 改 verified
15. A12 runtime/UE import 提升
16. A12 SoundList 允许导入事件表
17. A12 holdout verified
18. A12 证据 sha256 篡改

## 覆盖范围与盲区

- 覆盖：C03 110 表 shape/计数/版本/编码分布与 staging 禁止项；A12 布局、函数/常量、循环/音量/距离；证据 JSON 与 3 个 DLL 的实际 sha256；4+7 向量独立复算；18 个假通过/证据篡改负例拒绝；既有合同/计划/证据与 preflight 门禁。
- 盲区：不执行原客户端；C03 不证明列名、列类型、行键、consumer path、玩法含义或任何 UE 导入行为；A12 不证明 SoundList/BEFF 事件 ID 派发、CoAudio SEH 函数体/Delphi 路由、SoundLib 调用点、事件时序、混音、A/V 同步、fade、mss32 实现或 wav/mp3 解码。A12 的 SoundList 统计为研究区转引，未在本次重跑。C03 与 A12 的未决项保持 holdout。
- 证据等级：`measured`（本次审计实跑、向量复算、18 负例、DLL/证据哈希、门禁）+ 既有静态证据（C03 partial、A12 verified/blocked/hypothesis_only）；不提升为运行时事实。

## 偏差与风险

- 任务卡步骤 1 写 `table_count=3`，但实际证据 `Docs/recon/c-c03.json` 中 `table_count=110`（`checks.tables=110`、`tables` 长度 110）。本卡按证据实际 110 冻结并校验，未修改证据；此处记录偏差。
- 卡中 18 负例与本卡执行列表一一对应；C03/A12 证据 sha 篡改负例通过 `verify_sources` 拒绝（不在冻结语义常量中硬编码）。
- A12 的 `status=verified` 只是来源 JSON 的顶层字段，仅覆盖 SoundLib 参数层；事件 ID 绑定和时机仍分别为 blocked/hypothesis_only，不能据此生成 SoundList 事件表或宣称可导入音频资产。
- C03 的 `shape_digest` 是全部 110 条 shape 记录的唯一摘要，但只覆盖形状统计，不覆盖数据行内容、字段名或语义；任何后续列命名/导入仍需先关闭 holdout。
