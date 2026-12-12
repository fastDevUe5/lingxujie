# 任务卡：LXJ-462（mp3_playback）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L1 稳定执行`。
> 状态：`ready`（研究侧 4U 已产出 canonical 16-bit PCM WAV；**工程未开工，本卡未执行**）。
> 研究侧基线：`ef84709`；工程基线：`c45a3e3`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡验收输出为**设计预期**，未实跑，标 ⚠️ 未验证；实际执行时以真实输出为准，失败保留 FAIL。

## 唯一目标

把研究区由 MP3 解出并按声明公式量化好的 **12 条 canonical 16-bit PCM WAV**
导入为 **12 个 `USoundWave`**，再用官方 `USoundExporterWAV` 逐条核对：
**导出 PCM 逐字节等于 `R(canonical 16-bit PCM)`**（`R` 见 LXJ-455 结果第 2 条，
`R(x)=lrintf(float(x)/32768.0f*32767.0f)`），帧数/采样率/声道与 WAV 一致；
重复运行 0 新增、0 改写。**不声明事件映射、循环、音量、空间化或 SoundClass 语义。**

## 先读

- `Docs/workflow/current.json`、本卡。
- `Docs/tasks/LXJ-455-wav-pcm-import.md`（已完成的 WAV 导入；本卡复用它的官方机制与 `R` 模型）。
- 研究区 `Docs/REPLICATION-PACKAGE.md`「派工门禁」与 `Docs/replica-manifest.json` 的
  `dispatch.ready` 中 `mp3_playback`；研究区 `Docs/capability-report.md` 的「MP3 PCM 解码（块 4U）」。

## 输入（只读；开工前逐项复核 SHA-256）

| 研究区文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `Docs/source-manifest.json` | `bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348` | 固定安装包索引 |
| `Docs/extraction-verification.json` | `78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406` | 逐字节抽取复核 |
| `Reports/audio-pcm.json` | `4bff5d6966feef7a114e07a5acc0090ed155f6f934b7ce1337de4bf4501dcb52` | 12 条 PCM/WAV 汇总（含 quantization） |
| `Reports/audio-pcm-records.jsonl` | `8f69208d93d264ff7098e56f0d62975a40aca440a1aa24dd8d0a97d80efe9988` | 逐文件 ledger（本卡主账，本地文件） |
| `Reports/audio-pcm-validation.json` | `bc08b8540107e17221c1da15ee6e727a42bebbc9fb5af893fc8ec6a6341decfd` | 独立 mpg123 校验（6 个负例） |
| `Docs/replica-manifest.json` | `0cef763af550807796bba83c7b82b2752ba6c7396dc004117cb089350729b92f` | 派工门禁 `mp3_playback` |

- **导入物路径**：`<research>/extracted/audio-pcm/Sound__bgm__<stem>.mp3.wav`
  （12 个文件，合计 **276,650,628 bytes**；`extracted/` 不入库，本机存在）。
  逐文件 `canonical_wav.sha256` / `bytes` / `clamped_samples` 都在 ledger 里，导入前必须比对；
  文件缺失或哈希不符 → `INPUT_HASH_MISMATCH`，停。
- **量化公式（研究侧声明，不是原作行为）**：
  `int16 = clip(rint(f32 * 32768.0), -32768, 32767)`（round-half-to-even）。
  工程侧**不要重新解码 MP3**、不要改量化公式、不要归一化。
- 研究侧已应用的裁剪（不得再动）：
  - 2 条带 LAME 标签（`BG_Battle.mp3` 576+1,449、`BG_Titan01.mp3` 576+2,106），共裁 4,707 samples；
    它们首帧是 Info 标签帧，不是音频；
  - `BG_Town3.mp3` 末帧源缺字节，解码器补出的 1,152 samples 已排除；
  - `BG_Titan01.mp3` 解码峰值 1.00914669，量化时 **16 个样本被 clamp**（ledger `clamped_samples`）。
- 12 条全部 loose、双声道、44,100/48,000 Hz；basename 唯一（`BG_Battle`、`BG_Dungeon1`、
  `BG_Titan01`、`BG_TitanIntro`、`BG_Town1`、`BG_Town2`、`BG_Town3`、`bg_field`、`bg_geabong`、
  `bg_jinshi`、`bg_login`、`jangan`）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制是什么？引擎源码位置：**
   - 导入任务：`UAssetImportTask`（`Editor/UnrealEd/Public/AssetImportTask.h:25`，
     `Filename:36`、`DestinationPath:40`、`DestinationName:44`、`bAutomated:56`、`bSave:60`、`Factory:68`）
     + `IAssetTools::ImportAssetTasks`（`Developer/AssetTools/Public/IAssetTools.h:542`）。
   - 音频工厂：`USoundFactory`（`Editor/AudioEditor/Classes/Factories/SoundFactory.h:26`；
     `bAutoCreateCue:32`、`bIncludeAttenuationNode:36`、`bIncludeLoopingNode:40`、
     `bIncludeModulatorNode:44`）。
   - 资产类型：`USoundWave`（`Runtime/Engine/Classes/Sound/SoundWave.h:421`；
     `NumChannels:792`、`SampleRate:817`、`RawPCMData:936`、`GetImportedSoundWaveData:1345`）。
   - 核验导出：`USoundExporterWAV`（`Editor/UnrealEd/Classes/Exporters/SoundExporterWAV.h:12`）
     + `UExporter::RunAssetExportTask`（`Runtime/Engine/Classes/Exporters/Exporter.h:255`），
     导出内容为 `Sound->RawData` 载荷（`Editor/UnrealEd/Private/EditorExporters.cpp:193-195`）。
   - **位深门**：`SoundFactory.cpp:392` 起只接受 16-bit WAV（非 16-bit 只有 `WITH_SNDFILE_IO`
     才走 `ConvertAudioToWav`，见 `:394`/`:398`/`:419`）。因此本卡只喂 16-bit PCM WAV。
2. **官方叫什么：** `UAssetImportTask`、`IAssetTools::ImportAssetTasks`、`USoundFactory`、
   `USoundWave`、`USoundExporterWAV`、`UAssetExportTask`。
3. **我们与官方的差：** 研究区交付的是 canonical f32 PCM 与量化后的 16-bit WAV，不是原始客户端
   可直接播放的资源；UE **不提供** MP3→`USoundWave` 的导入路径（`USoundFactory` 的输入是 WAV）。
   所以本卡把“MP3→f32→16-bit WAV”作为研究侧已验收的**前置转换**，UE 侧只走官方 WAV 导入/导出。
   现有 `Tools/replica_wav_import.py` 只服务 467 条 WAV 的目录布局，不覆盖 MP3 账；本卡新增独立工具，
   不改旧工具。

## 允许修改

- 新增 `Tools/replica_mp3_import.py`、`Tools/replica_mp3_verify.py`（纯 stdlib）。
- `Saved/ReplicaAudioMp3/**`（输入清单、命名表、导出核验、ledger，本地中间物）。
- `Docs/tasks/LXJ-462-mp3-pcm-import.md` 的结果段、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不修改 `Content/` 已有资产、`Source/` C++、关卡、混音/衰减/SoundClass 设置。
- 不重新解码 MP3、不装第三方解码器/音频库、不改研究区任何文件与哈希。
- 不改 `Tools/replica_wav_import.py` / `replica_wav_verify.py`。
- 不生成 SoundCue（`auto_create_cue=False`）、不建 attenuation/looping/modulator 节点。
- 不声明事件映射、循环、音量、空间化、SoundClass；不触碰 BSAD/`SoundList.bin`。
- 不把 mismatch 用容差、重采样、跳过记录掩盖；不合格整批回退。
- 不关闭编辑器；只用 `bash Tools/uepy.sh`；不操作 PIE/MCP。

## 执行步骤

0. **门禁**：`py Tools/preflight.py` 不得是 `PREFLIGHT: blocked`；否则停在卡点报告。
1. **冻结输入**：复核上表 6 个哈希；读 `Reports/audio-pcm-records.jsonl` 的 12 行；
   逐条复核 `canonical_wav.path` 存在、字节数/`sha256` 与 ledger 一致，并解析 WAV：
   `channels=2`、`sampwidth=2`、`sample_rate`、`frames == canonical_samples`；
   写 `Saved/ReplicaAudioMp3/inputs.json`。期望 `MP3_RECORDS: 12`、`INPUT_HASH_MISMATCH: 0`。
2. **资产命名**：`/Game/Replica/Audio/Mp3/<stem>`（stem 取 `.mp3.wav` 前的 basename，保留大小写）。
   已实测 12 条 basename 唯一；仍保留碰撞守卫：目标存在且 identity/哈希不同 → 失败中止，不覆盖。
   映射表写 `Saved/ReplicaAudioMp3/assets.jsonl`。
3. **试点 3 条**：`BG_Battle`（LAME gapless 44.1k）、`BG_Town3`（截断源、已排除填充帧）、
   `BG_Dungeon1`（48k，最长时长之一）。用官方 WAV 导出核验 3/3 后才批量。
4. **批量导入**：12 条一次或分 2 批；`UAssetImportTask` 显式 `factory=unreal.SoundFactory()`，
   `auto_create_cue=False`、`include_attenuation_node=False`、`include_looping_node=False`、
   `include_modulator_node=False`；`automated=True`、`save=True`、`replace_existing=False`。
5. **全量核验**：`replica_mp3_verify.py` 按 ledger 枚举，用
   `unreal.Exporter.run_asset_export_task` + `unreal.SoundExporterWAV` 导出每个资产，解析 RIFF
   （允许尾部 transformation data），比对：`data == R(expected 16-bit PCM)`、`fmt` 的
   channels/rate/bits、帧数；扫 `/Game/Replica/Audio/Mp3` 计缺失/多余/误建 SoundCue。
6. **幂等**：清空导出目录，重跑步骤 4+5；`RERUN_CHANGED: 0`、`LEDGER_SHA256` 与首轮一致。
7. **收尾**：只写本卡结果与 `Docs/NEXT-SESSION.md`、`current.json`，`git commit`；关卡不动。

## 验收命令与期望（⚠️ 全部未执行，输出为设计预期）

```bash
py Tools/preflight.py                          # 前置：不得输出 PREFLIGHT: blocked

bash Tools/uepy.sh Tools/replica_mp3_import.py            # mode=verify-inputs
# MP3_RECORDS: 12
# WAV_FILES: 12   WAV_BYTES: 276650628
# INPUT_HASH_MISMATCH: 0   INPUT_PARSE_FAILURES: 0
# INPUTS: PASS

bash Tools/uepy.sh Tools/replica_mp3_import.py            # mode=names
# NAMED_ASSETS: 12   DUPLICATE_PATHS: 0   NAMING: PASS

bash Tools/uepy.sh Tools/replica_mp3_import.py            # mode=pilot
# PILOT: 3/3
# PILOT: PASS

bash Tools/uepy.sh Tools/replica_mp3_import.py            # mode=import
# IMPORTED: 12/12   IMPORT_FAILED: 0   SOUNDCUE_ASSETS_CREATED: 0
# IMPORT: PASS

bash Tools/uepy.sh Tools/replica_mp3_verify.py            # mode=verify
# ASSETS: 12   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
# NON_SOUNDWAVE_ASSETS: 0
# PCM_MISMATCH: 0   FRAMES_MISMATCH: 0   RATE_CHANNELS_MISMATCH: 0   BLOCKED_RECORDS: 0
# PCM_MODEL: exported data == R(expected), R(x)=round(x*32767/32768)
# LEDGER_SHA256: <首轮值>
# MP3_IMPORT: PASS

# 幂等：import 再跑一次 -> 0 新导入 / 12 skipped；verify 再跑满一轮
# RUN_IMPORTED: 0   SKIPPED_EXISTING: 12   RERUN_CHANGED: 0
# LEDGER_SHA256: <与首轮相同>   MP3_IMPORT: PASS
```

执行入口说明：`Tools/uepy.sh` 只转发代码文件（无 argv），模式写在
`Saved/ReplicaAudioMp3/command.json`（如 `{"mode": "import"}`）；直接
`py Tools/replica_mp3_import.py --verify-inputs` 仍可用。

## 覆盖范围与盲区

- 覆盖：12 条身份/源 MP3 哈希、WAV 文件哈希与 WAV 结构、`R` 模型下导出 PCM 逐字节相等、
  帧数/采样率/声道、12 个资产唯一命名、导入幂等、无 SoundCue 副作用。
- 盲区：事件映射（`SoundList.bin`/BIN/BEFF）、循环/衰减/音量/空间化/SoundClass 未建立；
  编辑器压缩（BINKAA）与 cook 后数据未核对；未做播放/PIE 实测；
  量化 clamp（16 samples）与 gapless 裁剪是研究侧声明，不是原客户端播放行为；
  canonical PCM 绑定研究区解码器版本（PyAV 19.1.0 / libavcodec 63.24.100），换版本要重跑研究验收。
- 任何导出 WAV 无法按 RIFF 解析（载荷不是完整 WAV）→ 记 `BLOCKED_RECORDS` 并交回研究侧，
  不得按“看起来一样”放行。

## 止损

同一问题两轮没有新证据即停：写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C），并**整批回退**：
删除 `/Game/Replica/Audio/Mp3` 整棵子树与 `Saved/ReplicaAudioMp3/**`，用资产注册表确认子树为空，
在 `Docs/NEXT-SESSION.md` 记“已回退+原因”。**禁止留下半批资产**；
禁止用重采样、静音补齐、改导出器或手改 `.uasset` 掩盖失败。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json` 再 `git commit`；未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（2026-12-12 完成，工程侧）

**状态：完成。** 12 条 canonical 16-bit PCM WAV → 12 个 `USoundWave`，官方 `USoundExporterWAV`
逐条导出核验 **data == R(source)**（0 mismatch）、帧/采样率/声道 0 差异；重复 import 0 新增、
12 skipped；重复 verify `RERUN_CHANGED: 0`、`LEDGER_SHA256` 不变。资产在
`/Game/Replica/Audio/Mp3/**`（12 个，0 SoundCue），本地中间物在 `Saved/ReplicaAudioMp3/**`。

新增 `Tools/replica_mp3_import.py`（status / verify-inputs / names / pilot / import / verify /
rollback）与 `Tools/replica_mp3_verify.py`（官方导出全量核验，委托 `mode_verify`）。

### 验收（可复制，均已实跑）

```bash
# command.json 写 {"mode": "..."}；下面每条前先写对应 mode
bash Tools/uepy.sh Tools/replica_mp3_import.py      # mode=verify-inputs
# MP3_RECORDS: 12 / WAV_FILES: 12   WAV_BYTES: 276650628
# INPUT_HASH_MISMATCH: 0 / INPUT_PARSE_FAILURES: 0 / INPUTS: PASS

bash Tools/uepy.sh Tools/replica_mp3_import.py      # mode=names
# NAMED_ASSETS: 12   DUPLICATE_PATHS: 0   LONGEST_ASSET_PATH: 37 / NAMING: PASS

bash Tools/uepy.sh Tools/replica_mp3_import.py      # mode=pilot
# PILOT BG_Battle OK / BG_Dungeon1 OK / BG_Town3 OK / PILOT: 3/3 / PILOT: PASS

bash Tools/uepy.sh Tools/replica_mp3_import.py      # mode=import, limit=12
# RUN_IMPORTED: 9   SKIPPED_EXISTING: 3 / IMPORTED: 12/12 / IMPORT_FAILED: 0
# SOUNDCUE_ASSETS_CREATED: 0 / IMPORT: PASS
# 再跑一次：RUN_IMPORTED: 0   SKIPPED_EXISTING: 12 / IMPORT: PASS

bash Tools/uepy.sh Tools/replica_mp3_verify.py
# ASSETS: 12   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
# NON_SOUNDWAVE_ASSETS: 0
# PCM_MISMATCH: 0 / FRAMES_MISMATCH: 0 / RATE_CHANNELS_MISMATCH: 0 / BLOCKED_RECORDS: 0
# EXPORT_MISSING: 0
# PCM_MODEL: exported data == R(source), R(x)=round(x*32767/32768)
# LEDGER_SHA256: 89cdb5391a192886509cc3d6b7c3fdefcdaa41ba787b205f8af1c0b256e0249b
# RERUN_CHANGED: 0 / MP3_IMPORT: PASS

bash Tools/log_scan.sh        # RESULT: 0 problem(s) worth reading
py Tools/preflight.py         # PREFLIGHT: ready
```

### 与卡片的偏差 / 过程中修掉的问题

1. **日志门禁被 Home Screen 卡住（已修，owner 批准）**：`preflight` 一度 blocked——UE 5.8
   `SHomeScreen.cpp:956` 每 ~30 s 重试 `https://www.google.com/generate_204`，本机网络不可达，
   `LogHttp` 刷了 109 条（允许 100）。按官方 CVar `HomeScreen.EnableHomeScreen`（`MainFrameModule.cpp:54`，
   ECVF_ReadOnly，帮助文本写明可在配置里设）在 `Config/DefaultEngine.ini` 写 `=0`，owner 批准后
   经 `editor_restart.py --action close --owner-approved` + `EditorGuard -Action restart -ApplyLayout`
   重启；日志轮换、Home Screen 不再创建，`preflight: ready`。
2. **pilot 第一次跑崩了**：`import_rows` 返回的行没带 `stem`，`mode_pilot` 打日志时 `KeyError`；
   补 `stem` 并让 pilot 幂等（已在 ledger 的资产不重复导入），重跑 3/3。
3. **导入物不入库**：`Content/` 与 `Saved/ReplicaAudioMp3/**` 都不提交；验收只依赖上面的输出与
   `assets.jsonl` 的 canonical SHA。
4. **`BG_Titan01.mp3` 的 16 个 clamp 样本原样保留**，没有归一化；事件映射/循环/音量/空间规则未声明。
