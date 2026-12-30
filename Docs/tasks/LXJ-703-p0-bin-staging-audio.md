# 任务卡：LXJ-703（P0-07 BIN staging 约束与音频循环/距离契约，C03/A12）

> owner：agent；执行级别：`L2 核心`
> 状态：`done`
> scope：`original_client_consumer_contracts`；基线提交：P0-06 交接指针（`Docs/workflow/current.json`）
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果是 ≤5 行并指向报告。

## 唯一目标

将 C03（110 张 BIN 表形状/列数/行数）冻结为**仅 staging** 的机器契约，禁止命名列、禁止生成 `UDataTable`/`UPrimaryDataAsset` 玩法字段；将 A12 的 SoundLib 循环、音量、3D 距离参数语义冻结为静态契约，同时把 SoundList→事件 ID→SS3DAudio 调用链和事件触发时机保持 `blocked`/`hypothesis_only`。产出 `Docs/recon/bin-staging-audio-contracts.json`、对应封闭 schema、只读审计 `Tools/audit_bin_staging_audio_contracts.py` 与本卡报告。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 最新节
- `Docs/plans/original-client-replica-plan.md` §4（P0-07 行）
- `Docs/recon/c-c03.json`、`Docs/recon/a12.json`（只读证据，不改原件）
- `Docs/recon/a-chx-audio.md`（研究区音频结论摘要）
- `Docs/tasks/LXJ-702-p0-file-lookup-chx.md`、`Docs/reports/LXJ-702-p0-file-lookup-chx.md`（上一卡风格）

## 允许修改

- `Docs/recon/bin-staging-audio-contracts.json`（新建）
- `Docs/recon/bin-staging-audio-contracts.schema.json`（新建）
- `Tools/audit_bin_staging_audio_contracts.py`（新建）
- `Docs/tasks/LXJ-703-p0-bin-staging-audio.md`
- `Docs/reports/LXJ-703-p0-bin-staging-audio.md`（新建）
- 下一卡 `Docs/tasks/LXJ-704-*.md`（仅交接后创建）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅交接）

## 禁止

- 不自产资产替换原版资产，不把方块验证场景当交付；不改 UE Content/C++/Python 导入器，不删/不迁移 `/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 或任何方块工程验证资产。
- 不联网、不运行原客户端/官方服、不绕反作弊、不逆向受保护主程序；不改研究区固定源/原始字节与任何既有 `a*.json`/`c-c*.json`/合同。
- 不把 C03 的 110 表写成“已可导入 DataTable/玩法表”，不给列命名、不推断列类型/行键/玩法含义、不输出任何游戏数值结论；不声称 C03 为玩法平衡提供证据。
- 不把 A12 的 SoundList/BEFF 事件映射、SS3DAudio→SoundLib 路由、事件触发时机、混音/A/V 同步、`mss32.dll` 实现或 mp3/wav 解码写成已验证；不据此生成事件表或宣称可导入音频资产。
- 不添加候选回退、不修改证据 JSON/原稿 sha、不删除 holdout；同一问题两轮无新证据就停并写卡点报告；不擅自关闭编辑器。

## 执行步骤

1. 逐份读 `c-c03.json`、`a12.json`：记录证据 sha、DLL sha、UTC/来源；C03 冻结 `status=partial`、`table_count=3` 顶层事实但 `tables` 110 条、`checks`（decoded=110、blocked=0、decoded_bytes=12112047、uniform_width_tables=86、varying_width_tables=24、profiled_columns=1073、profiled_rows=137413、encoding_heuristic binary=20/cp949=31/utf-8=59、version_bases 15042016=35/20040308=42/20150413=12/20230131=21）；A12 冻结 `status=verified`（仅 SoundLib 参数处理）、`subtasks` 中 event-id 映射 blocked、事件时机 hypothesis_only、SoundList 研究区统计为转引事实（1675/5844/399/267/490），不重跑解析器/不生成数据。
2. 写封闭的 `bin-staging-audio-contracts.schema.json` 与契约 JSON：顶层 `schema_version=1`、`scope=original_client_consumer_contracts`、`phase=P0-07`、`contracts` 仅 C03/A12；两者含 `gap`、`claim_level`、`source_status`、`runtime_binding_executed:false`、`runtime_output_observed:false`、`ue_import_behavior_proven:false`、`evidence{path,sha256}`、源 DLL sha 固定项（A12 至少 SoundLib/SS3DAudio，C03 的证据哈希）与 holdout（全部 `runtime_admitted:false`，不得 `verified`）。
3. C03 冻结 staging 策略：`route=decoded_rows_to_staging_json_only`；`column_identity_proven:false`；`row_key_semantics_proven:false`；`gameplay_semantics_proven:false`；`datatable_generation_allowed:false`；`primary_data_asset_generation_allowed:false`；`forbidden_outputs` 包含 `UDataTable`、`UPrimaryDataAsset`、`named_columns`、`gameplay_values`；`blocked_until` 三项（列身份/类型证明、行键语义证明、consumer path 证明）；`tables` 仅保留 evidence 的 110 条 shape 记录摘要（不新增/改名/不推断列），至少独立复算计数和版本分布。
4. A12 冻结 SoundLib 语义：对象 `0xb4`、vtable `0x1001f3d0`、布局 `+0x10 volume_3d`/`+0x24 max_distance`/`+0x28 min_distance`/`+0x2c loop_flag`/`+0x68 bgm_volume`（默认 `0.5f`）；3D `loopFlag!=0 → AIL_set_3D_sample_loop_count(handle,0)` 无限、`0 → 1` 一次；PlayBGM 永远无限循环、成功返回 0/打开失败返回 7；BGM 音量要求 `[0,1]`、越界不存储但仍写调试字符串；3D 音量要求 `[0,1]`；距离要求 `0 <= min <= max`，参数顺序 `(handle, max, min)`；事件映射与事件时机保持 blocked/hypothesis_only；`runtime_audio_observed:false`；`soundlist_event_import_allowed:false`。
5. 写只读审计 `Tools/audit_bin_staging_audio_contracts.py`：校验封闭 schema、证据/DLL sha256、C03 计数/版本分布/110 条 shape 摘要/禁止项/under-proven 标记；校验 A12 布局/常量/循环/音量/距离与 holdout/blocked；独立复算规则向量输出；对内存副本执行 18 个负例并全部拒绝：phase 漂移、C03 提升 field names、C03 允许 DataTable/UPDA、C03 `column_names_proven=true`、C03 改成命名玩法表、C03 声称已绑定 consumer、C03 holdout verified、C03 evidence sha 篡改、A12 loop flag true 改成 once、A12 BGM 改成 once、A12 越界音量仍存储、A12 距离 `min>max` 被接受、A12 event-id 映射改 verified、A12 timing 改 verified、A12 runtime/UE import 提升、A12 SoundList 允许导入事件表、A12 holdout verified、A12 evidence sha 篡改（共 18）。输出固定 PASS 文本。
6. 跑验收/门禁，写 `Docs/reports/LXJ-703-p0-bin-staging-audio.md`（证据等级、覆盖/盲区、偏差/风险），把本卡改 `done`，创建工作提交，新建 `LXJ-704` 下一卡，交接并记录 `Saved/AgentScratch/` spec；交接后立即继续 P0-08，不要停在等逐卡放行。

## 验收命令与期望

```bash
py Tools/audit_bin_staging_audio_contracts.py --gap C03
# BIN_STAGING_AUDIO_CONTRACT: PASS C03 (staging_only; 110_table_shapes; no_column_identity_or_gameplay_import)
py Tools/audit_bin_staging_audio_contracts.py --gap A12
# BIN_STAGING_AUDIO_CONTRACT: PASS A12 (static_only; soundlib_loop_volume_distance; event_mapping_blocked_and_timing_hypothesis_only)
py Tools/audit_bin_staging_audio_contracts.py --all
# BIN_STAGING_AUDIO_CONTRACT: SELF-TEST 18 false promotions rejected
# BIN_STAGING_AUDIO_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)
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

- 覆盖：C03 的 110 表 shape 统计、版本分布、禁止导入/禁止命名列策略、staging 路由；A12 的 SoundLib 已证参数行为、布局/常量、18 负例拒绝与只读门禁。
- 盲区：不执行原客户端；不验证 C03 列名/列类型/行键/游戏语义，不证明任何 BIN 可导入 UE；不验证 A12 的 SoundList/BEFF 事件 ID 派发、CoAudio SEH 函数体、SoundLib 调用路由、事件时序、混音、mss32 实现或音频解码；研究区计数仅转引，未重跑。C03 的所有列与 A12 的事件映射/时序保持 holdout。
- 证据等级：`measured`（本次审计、向量/计数复算、18 负例、门禁）+ 既有静态证据（C03 partial、A12 verified/blocked）；不提升为运行时事实。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（spec 字段见 `Tools/handoff.py` 头注释；注意 `Saved/scratch/` 在本环境不可写，统一用 `Saved/AgentScratch/`）。未提交的交接不算完成。
- 收尾还要：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`py Tools/audit_recon_evidence.py`（期望 `RESULT: OK`）、`py Tools/audit_bin_staging_audio_contracts.py --all`（期望 PASS）、`py Tools/audit_original_client_plan.py`（期望 PASS）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已完成：C03（110 表 staging-only、禁止列命名/UE 玩法导入）与 A12（SoundLib 循环/音量/距离静态语义；事件映射 blocked、时机 hypothesis_only）契约/schema/只读审计。
- 验收：`py Tools/audit_bin_staging_audio_contracts.py --all` → `SELF-TEST 18 false promotions rejected` + `PASS (2 contracts; false-promotion negatives rejected)`；`--gap C03`/`--gap A12` 各自 PASS；其余合同、证据、计划与 `preflight.py` 全 PASS。
- 偏差：卡步骤 1 写 `table_count=3`，实际 `c-c03.json` 为 `table_count=110`（`checks.tables=110`），按证据 110 冻结并在报告记录，未改证据。
- 风险/盲区：未运行原客户端，不证明 C03 列名/行键/玩法语义/UE 导入，不证明 A12 事件 ID 派发、CoAudio 路由或事件时序；全部 holdout 保持 `runtime_admitted=false`。
- 完整证据、18 负例与覆盖/盲区见 `Docs/reports/LXJ-703-p0-bin-staging-audio.md`。
