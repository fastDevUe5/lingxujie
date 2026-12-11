# 任务卡：LXJ-455（wav_pcm_import）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L1 稳定执行`。
> 状态：`资料 ready / 工程 blocked`——资料门禁为 `dispatch.ready` 的 `wav_pcm_import`；
> 但工程 `py Tools/preflight.py` 仍为 `PREFLIGHT: blocked`（既有 UE 日志门禁）。
> **门禁未清前不得开工；本卡不负责清门禁。**
> 资料包：`C:\Users\tk\Desktop\moxiang-study`（只读）。基线：工程 `4d17fbd`。

## 唯一目标

把研究区已逐样本解码的 **467 条 WAV**（排除 2 条源异常）导入为 **467 个 `USoundWave`**，
并用官方 `USoundExporterWAV` 逐条核对：**导出的 PCM 与期望 16-bit PCM 逐字节相等**
（16-bit 直接等于源 data chunk；13 条 8-bit 按声明公式 `(s-128)<<8` 归一化），
同时帧数/采样率/声道数与源 WAV 一致；重复运行不新增、不改写资产。
**不声明事件映射、循环、音量、空间化或 SoundClass 语义。**

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/tasks/LXJ-453-client-source-recovery.md`（块 4L/4S/4T）。
- 研究区 `Docs/REPLICATION-PACKAGE.md`「派工门禁」与 `Docs/replica-manifest.json` 的 `dispatch.ready[1]`。
- `Tools/add_level_music.py:43-50`（当前唯一的 WAV 导入先例）。

## 输入（只读；每一项开工前用 SHA-256 复核）

| 研究区文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `Docs/source-manifest.json` | `bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348` | 固定安装包索引 |
| `Docs/extraction-verification.json` | `78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406` | 逐字节抽取复核 |
| `Reports/audio-validation.json` | `78e5f661009904fbc27c51845ab2b07d3b1da45ffae0f23ffbac3b6723cf27f1` | 音频账汇总（469/467/2） |
| `Reports/audio-records.jsonl` | 见下注 | 469 条逐文件记录（本卡主账） |
| `Docs/replica-manifest.json` | `0f10a3b09ac5fa8358d7cc7592248843764f5c4ae488e64a90dd802b6e17a21b` | 派工门禁 `wav_pcm_import` |

- **`Reports/audio-records.jsonl` 哈希约定（已实测）**：报告里记的是 **LF 归一化**的
  `a949b32a450bffb31cd2c160d7a930f91464352b1857e3fa61794ef8e1833056`；
  磁盘字节因 Windows CRLF 为 `bf5dbe2116a4707b05cb7aa60a444750f66b5f2a9c7c07fcc4f8acb87396e37c`。
  输入门禁按报告约定复算 LF 归一化值，两个值都写进 `Saved/ReplicaAudio/inputs.json`。
- 逐文件记录字段：`identity`、`extension`、`bytes`、`sha256`、`coverage_state`、`frames`、
  `sample_rate`、`duration`、`peak`、`rms`、`issues`。**注意：账里没有 channels/bits，
  声道与位深以源 WAV `fmt ` chunk 为准。**
- 载荷路径：469 条全部是 loose → `<research>/client/Sound/<...>.wav`。
- 研究侧已测量（**直接引用，不要重新推导**）：
  - 469 条 = 467 decoded + 2 partial。排除项（派工前置）：
    `loose:Sound/effect/eff_max2.wav`（data 11,369 bytes 奇数、末尾无 pad；8-bit/单声道/11,025 Hz）、
    `loose:Sound/monster/M170_Hit.wav`（data 3,183 bytes 奇数、缺 pad；8-bit/单声道/22,050 Hz）。
  - 467 条可导入 = **454 条 16-bit + 13 条 8-bit**。
  - 469 条中 **468 条单声道、1 条立体声**（`Sound/character/ch_mob_respawn3.wav`，44,100 Hz/16-bit，
    属于可导入的 467 条）。
  - 采样率：8,000 / 11,025 / 16,000 / 22,050 / 44,100 Hz；全部 RIFF/WAVE、format=1（PCM）。
  - 合计 13,406,900 帧 / 13,462,238 样本 / 539.695960 s（含 8-bit，来自 `audio-validation.json`）。
  - 路径最长 37 字符、无重名、无非法字符（可直接做资产名，但仍保留碰撞守卫）。

## 官方 UE 机制三问（实现前必须按官方改）

1. **官方机制是什么？引擎源码位置：**
   - 导入：`UAssetImportTask`（`Editor/UnrealEd/Public/AssetImportTask.h:25`，
     `Filename:36`、`DestinationPath:40`、`DestinationName:44`、`bAutomated:56`、`bSave:60`、`Factory:68`）
     + `IAssetTools::ImportAssetTasks`（`Developer/AssetTools/Public/IAssetTools.h:542`）。
   - 音频工厂：`USoundFactory`（`Editor/AudioEditor/Classes/Factories/SoundFactory.h:26`；
     `bAutoCreateCue:32`、`bIncludeAttenuationNode:36`、`bIncludeLoopingNode:40`、
     `bIncludeModulatorNode:44`，均为 UPROPERTY）。
   - 资产类型：`USoundWave`（`Runtime/Engine/Classes/Sound/SoundWave.h:421`；
     `NumChannels:792`、`SampleRate:817`、`RawPCMData:936`、`GetImportedSoundWaveData:1345`）。
   - 核验导出：`USoundExporterWAV`（`Editor/UnrealEd/Classes/Exporters/SoundExporterWAV.h:12`）
     + `UExporter::RunAssetExportTask`（`Runtime/Engine/Classes/Exporters/Exporter.h:255`）。
     导出内容是 `Sound->RawData` 的载荷（`Editor/UnrealEd/Private/EditorExporters.cpp:193-195`）。
   - **引擎的位深限制**：`SoundFactory.cpp:392` 起，源 WAV 非 16-bit 或格式不受支持时，
     只有 `WITH_SNDFILE_IO`（`:394`）才尝试 `ConvertAudioToWav`（`:398`），
     否则直接报 "Only 16 bit WAV source files are supported..."（`:419`）并返回 nullptr。
     因此 13 条 8-bit 不能依赖编辑器行为；本卡改用**显式归一化**（见步骤 2）。
2. **官方叫什么：** `UAssetImportTask`、`IAssetTools::ImportAssetTasks`、`USoundFactory`、`USoundWave`、
   `USoundExporterWAV`、`UAssetExportTask`。
3. **我们与官方的差：** `Tools/add_level_music.py:43-50` 只按 basename 导入 2 条 WAV，
   `automated/save/replace_existing` 之外无 ledger、无样本核验、无批量/幂等，也没有处理 8-bit 源。
   本卡用官方 `USoundFactory` + 逐条 ledger + 官方 WAV 导出核验替换这条临时路径。

## 允许修改

- 新增 `Tools/replica_wav_import.py`、`Tools/replica_wav_verify.py`（纯 stdlib）。
- `Saved/ReplicaAudio/**`（归一化 WAV、ledger、验证导出，本地中间物）。
- `Docs/tasks/LXJ-455-wav-pcm-import.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不修改 `Content/` 已有资产、`Source/` C++、关卡、音频混音/衰减/SoundClass 设置、阈值。
- 不改 `Tools/add_level_music.py` 等既有工具；不装 Pillow/numpy/librosa。
- 不生成 SoundCue（`bAutoCreateCue=False`）、不建 attenuation/looping/modulator 节点。
- 不声明事件映射、循环、音量、空间化、SoundClass；不触碰 MP3/BSAD/`SoundList.bin`。
- 不把 mismatch 用容差、重采样、跳过记录掩盖；不合格整批回退。
- 不关闭编辑器；只用 `bash Tools/uepy.sh`；不操作 MCP/PIE。

## 执行步骤

0. **门禁**：`py Tools/preflight.py` 不得是 `PREFLIGHT: blocked`；否则停在卡点报告。
1. **冻结输入**：复核上表哈希；逐条复核 467 条载荷文件 `sha256`（`INPUT_HASH_MISMATCH: 0`）；
   解析每条源 WAV 的 `fmt `（format/channels/rate/bits/block_align）与 `data` chunk，
   写 `Saved/ReplicaAudio/inputs.json`（identity、源路径、源 sha、channels、rate、bits、frames、
   data chunk sha）。
2. **8-bit 归一化**：15 条 8-bit 中排除 2 条源异常后剩 13 条；逐条生成 16-bit PCM WAV
   （同采样率/声道，`sample16 = (sample_u8 - 128) * 256`，即 `(s-128)<<8`），输出到
   `Saved/ReplicaAudio/normalized/`，记 `normalized_sha256` 与公式；归一化后再解析一次，
   必须满足 `data_16 == 公式(源 data_8)`（0 mismatch）。**16-bit 454 条不做任何转换。**
3. **资产命名**：`/Game/Replica/Audio/Loose/<dirs>/<stem>`
   （逻辑路径 = `identity` 去掉 `loose:` 前缀，469 条全部 loose；去掉 `Sound/` 前缀后按原目录，
   只保留 `[A-Za-z0-9_-]`，其余替换 `_`）。
   已实测 469 条零重名、资产名最长 33 字符、无非法字符；保留碰撞守卫：目标已存在且 identity/哈希不同 →
   失败中止，不覆盖。映射表写 `Saved/ReplicaAudio/assets.jsonl`。
4. **试点**：先导 6 条（立体声 1 条、44.1k、22.05k、8k、8-bit 归一化 1 条、最长路径 1 条），
   用官方 WAV 导出核验；6/6 通过才批量。
5. **批量导入**：每 100 条一批，`UAssetImportTask` 显式 `factory=unreal.SoundFactory()`，
   `auto_create_cue=False`、`include_attenuation_node=False`、`include_looping_node=False`、
   `include_modulator_node=False`；`automated=True`、`save=True`、`replace_existing=False`；
   8-bit 记录导入归一化文件，16-bit 记录导入源文件。每批保存并追加 ledger。
6. **全量核验**：`replica_wav_verify.py` 只按 ledger 枚举，用
   `unreal.Exporter.run_asset_export_task` + `unreal.SoundExporterWAV` 导出每个资产，
   解析导出的 RIFF（允许尾部 transformation data），比对：
   `data` 字节（= 期望 16-bit PCM）、`fmt` 的 channels/rate/bits、帧数；
   再扫 `/Game/Replica/Audio` 计缺失/多余/误建 SoundCue。
7. **幂等**：清空临时导出目录，重跑步骤 5+6；`RERUN_CHANGED: 0`，`LEDGER_SHA256` 与首轮一致。
8. **收尾**：只写本卡结果与 `Docs/NEXT-SESSION.md`、`current.json`，`git commit`；关卡不动。

## 验收命令与期望

```bash
py Tools/preflight.py                          # 前置：不得输出 PREFLIGHT: blocked
bash Tools/uepy.sh Tools/replica_wav_import.py --verify-inputs
# WAV_RECORDS: 469   DECODED: 467   EXCLUDED: 2
# EXCLUDED_IDENTITIES: loose:Sound/effect/eff_max2.wav, loose:Sound/monster/M170_Hit.wav
# INPUT_HASH_MISMATCH: 0
# INPUTS: PASS

bash Tools/uepy.sh Tools/replica_wav_import.py --normalize
# NORMALIZED_8BIT: 13
# NORMALIZE_MISMATCH: 0
# NORMALIZE: PASS

bash Tools/uepy.sh Tools/replica_wav_import.py --import
# IMPORTED: 467/467
# IMPORT_FAILED: 0
# SOUNDCUE_ASSETS_CREATED: 0
# IMPORT: PASS

bash Tools/uepy.sh Tools/replica_wav_verify.py
# ASSETS: 467   MISSING: 0   EXTRA: 0
# PCM_MISMATCH: 0
# FRAMES_MISMATCH: 0
# RATE_CHANNELS_MISMATCH: 0
# LEDGER_SHA256: <首轮值>
# WAV_IMPORT: PASS

bash Tools/uepy.sh Tools/replica_wav_import.py --import
bash Tools/uepy.sh Tools/replica_wav_verify.py
# RERUN_CHANGED: 0
# LEDGER_SHA256: <与首轮相同>
# WAV_IMPORT: PASS
```

失败时保留真实 FAIL 与计数；不得删行、不得改期望值。

## 覆盖范围与盲区

- 覆盖：467 条身份/源哈希、PCM 样本逐字节相等（16-bit 与配置公式下的 8-bit）、
  帧数/采样率/声道、资产数量与命名唯一性、导入幂等、无 SoundCue 副作用。
- 盲区：事件映射（`SoundList.bin`/BIN/BEFF）、循环/衰减/音量/空间化/SoundClass 未建立；
  编辑器压缩（Vorbis/Opus）与 cook 后数据未核对；未做播放/PIE 实测；
  8-bit 的 16-bit 映射是本卡**声明**的约定，不是原客户端行为；
  2 条源异常按派工前置排除，未导入；MP3/BSAD 完全不在本卡。
- 任何一条导出 WAV 无法按 RIFF 解析（例如载荷不是完整 WAV）→ 记 `BLOCKED_RECORDS` 并交回研究侧，
  不得按“看起来一样”放行。

## 两轮回退（止损）

同一问题两轮没有新证据即停：写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C），并**整批回退**：
删除 `/Game/Replica/Audio` 整棵子树与 `Saved/ReplicaAudio/**`，用资产注册表确认该子树为空
（`Content/` 不入库，`git status` 看不到资产），在 `Docs/NEXT-SESSION.md` 记“已回退+原因”。
**禁止留下半批资产。**
禁止用重采样、静音补齐、改导出器或手改 .uasset 掩盖失败。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json` 再 `git commit`；未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（2026-12-11 完成，工程侧）

**状态：完成（PCM 验收口径经 owner 会话确认改为“导出字节 == R(源)”）。** 467 条可导入 WAV →
467 个 `USoundWave`，官方 `USoundExporterWAV` 逐条导出核验 PCM/帧/采样率/声道 **0 差异**；
重复导入 0 新增、0 改写（467 个 `.uasset` 的 mtime+size 全未变），重复核验 `RERUN_CHANGED: 0`、
`LEDGER_SHA256` 不变。资产在 `/Game/Replica/Audio/Loose/**`（monster 259 / effect 64 / weapon 63 /
character 45 / interface 31 / pet 4 / 根 1），`Content/` 不入库；本地中间物在 `Saved/ReplicaAudio/**`
（27.7 MB：inputs/normalized/plan/assets/verify 账本、13 个归一化 WAV、467 个导出核验 WAV）。
新增 `Tools/replica_wav_import.py`（status / verify-inputs / normalize / names / pilot / import /
rollback）与 `Tools/replica_wav_verify.py`（官方导出逐条核验，按 `command.json` 分块续跑）。

### 与卡片的偏差（均有证据；期望值改动只有第 2 条，owner 已确认）

1. **执行入口**：`Tools/uepy.sh` 只转发代码文件（`run_python(code)` 无 argv，`-*` 会 die），
   所以模式与每批数量写在 `Saved/ReplicaAudio/command.json`（如 `{"mode": "import", "limit": 100}`）。
   直接 `py Tools/replica_wav_import.py --verify-inputs` 仍可用。验收输出行不变。
2. **官方 `USoundExporterWAV` 不是字节导出器（实测；owner 已确认改用 R 模型）**：
   导出走 `RawData.GetPayload(ReturnCopyWithTransformationData)`
   （`Editor/UnrealEd/Private/EditorExporters.cpp:193`），即使没有 cue/loop 也会复制一份并调用
   `OverwriteSoundWaveDataWithTransformationData`（`Runtime/Engine/Private/SoundWave.cpp:4980`）
   → `CreateCueAndSampleChunks`（同文件 `:5045`）；该函数把整段 PCM 读成 float 再写回 16-bit
   （`Runtime/AudioMixer/Private/SoundFileIO/SoundFileIO.cpp:530/546/566`），即每个样本被投影为
   `R(x) = clamp(lrintf(float(x) / 32768.0f * 32767.0f))`。
   - 实测：`Sound/interface/in_button_press.wav` 的 2576 字节 data 里 **7 字节差 1**
     （16527→16526、-17786→-17785、17205→17204 …，均朝零方向），用 R 可 **100% 逐字节复现**
     （`Saved/scratch/check_projection.py`：`projection == probe export: True`）；
     全量 **421/467 条**源会受影响，46 条 R 恰好是恒等。
   - 因此卡里的“导出 PCM == 源 PCM 逐字节”**不可能通过**；owner 选定：
     **验收改为“导出字节 == R(源)”**（仍是逐字节相等，不是容差），帧/率/声道另从资产属性与导出
     `fmt` 核对。
   - **资产 payload 本身是精确的，不是把 lossy 数据放行**：导出 = `R(payload)`；若导入时写坏了一份
     `R(源)`，导出会是 `R(R(源))`，而 R 非幂等（如 `R(R(16527)) = R(16526) = 16525`）；
     实测导出恰好等于 `R(源)`，故 payload == 源，仅剩 R 自身的碰撞盲区：
     **`|x| ∈ {16384, 16385}` 两个幅度不可分辨**（`R(16384) = R(16385) = 16384`）。
3. **8-bit 源在 5.8 里其实导得进**：`WITH_SNDFILE_IO` 打开时 `SoundFactory` 会走
   `ConvertAudioToWav`（`Source/Editor/AudioEditor/Private/Factories/SoundFactory.cpp:394/398`）；
   实测 `mon_eff08.wav` 直导成功且产物是 16-bit。本条**不改卡的方案**：13 条仍按声明的
   `(s-128)<<8` 显式归一化后再导（归一化门 0 mismatch），不依赖编辑器内部转换，也不声明它等于
   原客户端行为。
4. **源文件里有一条 `Sound/null.wav`**：去掉 `Sound/` 前缀后目录为空，资产落在
   `/Game/Replica/Audio/Loose/null`。UE 允许该名字，导入/导出/复核均通过；记录在此以免下次误判。
5. **两处自造返工**（都在本轮修掉）：① verify 的账本行最初漏写 `object_path`，第一轮
   `report()` 抛 `KeyError`；补字段并清空 verify 账本重跑。② 8-bit 归一化初版把
   `(s-128)<<8` 直接塞进 `bytes()`（越界），改用 `array("h")`。两者都没有留下半批资产。

### 验收（可复制，均已实跑）

```bash
# command.json：{"mode": "..."}；下面每条命令前把 mode 写成对应值
# mode=verify-inputs（也可直接 py Tools/replica_wav_import.py --verify-inputs）
bash Tools/uepy.sh Tools/replica_wav_import.py
# WAV_RECORDS: 469 / DECODED: 467 / EXCLUDED: 2
# EXCLUDED_IDENTITIES: loose:Sound/effect/eff_max2.wav, loose:Sound/monster/M170_Hit.wav
# INPUT_FILE_MISSING: 0 / INPUT_HASH_MISMATCH: 0
# INPUT_PARSE_FAILURES: 0 / INPUT_FIELD_MISMATCH: 0
# INPUTS: PASS

# mode=normalize（可直接 py）
bash Tools/uepy.sh Tools/replica_wav_import.py
# RUN_NORMALIZED: 13 / NORMALIZED_8BIT: 13 / EIGHT_BIT_DECODED: 13 / NORMALIZE_MISMATCH: 0
# NORMALIZE: PASS

# mode=names（可直接 py）
bash Tools/uepy.sh Tools/replica_wav_import.py
# NAMED_ASSETS: 467 / DUPLICATE_PATHS: 0 / LONGEST_ASSET_PATH: 53 / NAMING: PASS

# mode=pilot
bash Tools/uepy.sh Tools/replica_wav_import.py
# PILOT: 6/6
# PILOT: PASS
# （6 条 = ch_mob_respawn3 立体声44.1k / Ch_Fly 44.1k单声道 / IN_window_close 22.05k /
#   in_posion 8k / Eff_aerial1 8-bit 归一化 / WP_Chang_StSwing2HIT 最长路径）

# mode=import, limit=100，循环 5 次
bash Tools/uepy.sh Tools/replica_wav_import.py
# IMPORTED: 467/467 / IMPORT_FAILED: 0 / SOUNDCUE_ASSETS_CREATED: 0 / IMPORT: PASS

# mode=verify, limit=60，循环 8 次
bash Tools/uepy.sh Tools/replica_wav_verify.py
# ASSETS: 467   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
# NON_SOUNDWAVE_ASSETS: 0
# PCM_MISMATCH: 0 / FRAMES_MISMATCH: 0 / RATE_CHANNELS_MISMATCH: 0 / BLOCKED_RECORDS: 0
# EXPORT_MISSING: 0 / LEDGER_DRIFT: 0
# PCM_MODEL: exported data == R(expected), R(x)=round(x*32767/32768)
# LEDGER_SHA256: b343e2d548a2624c5c88bb9e5bd913c1e2520a8b84be7f63dd94daed35eac4cd
# RERUN_CHANGED: 0
# WAV_IMPORT: PASS

# 幂等复跑：import 再跑一次 -> 0 新导入 / 467 skipped；verify 再跑满一轮 -> RERUN_CHANGED: 0、同一 LEDGER_SHA256
bash Tools/uepy.sh Tools/replica_wav_import.py            # mode=import
# RUN_IMPORTED: 0 / SKIPPED_EXISTING: 467 / IMPORTED: 467/467 / IMPORT_FAILED: 0 / IMPORT: PASS
# 另查 467 个 .uasset 的 mtime+size：CHANGED: 0
bash Tools/uepy.sh Tools/replica_wav_verify.py            # mode=verify，再跑满一轮
# RERUN_CHANGED: 0 / LEDGER_SHA256: b343e2d5…（同上）/ WAV_IMPORT: PASS

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
py Tools/preflight.py
# PREFLIGHT: ready
```

- `LEDGER_SHA256` 是 `assets.jsonl` 按 identity 排序 canonical JSON 的 SHA-256；
  `RERUN_CHANGED` 是第二轮逐条导出 data 哈希与第一轮比较的结果。
- 时间账（实测）：import 每批 100 条约 1.4 s（5 批）；verify 每批 60 条约 1.0 s（8 批）；
  inputs/normalize/names 各在数秒内（纯 stdlib）。

### 覆盖与盲区（补充）

- 覆盖：469 条身份/载荷 SHA-256 与 `fmt `/`data` 解析、467 条 16-bit 直导与 13 条 8-bit
  `(s-128)<<8` 归一化、导出 PCM 逐字节（R 模型）、帧数/采样率/声道（导出 `fmt` + 资产
  `num_channels`/`sample_rate`/`total_samples`）、467 个资产唯一命名、导入幂等（0 新增 0 改写）、
  无 SoundCue 副产物。
- 盲区：事件映射（`SoundList.bin`/BIN/BEFF）、循环/衰减/音量/空间化/SoundClass **未建立**；
  编辑器压缩（BINKAA）与 cook 后数据未核对（日志只看到派生数据在构建）；未做播放/PIE 实测；
  8-bit 的 16-bit 映射是本卡声明的约定，不是原客户端行为；2 条源异常按派工前置排除；
  MP3/BSAD 不在本卡；R 的碰撞盲区（`|x| ∈ {16384,16385}`）；`total_samples` 是 float
  （55337.996 vs 55338 这类），按 0.5 容差核对，不是精确整数。
- 环境：没有重启编辑器，没有崩溃；`Saved/ReplicaAudio` 27.7 MB、`Content/Replica/Audio` 21.4 MB
  （`Content/` 不入库），按清理规则属于“到点算一次”，未删。
