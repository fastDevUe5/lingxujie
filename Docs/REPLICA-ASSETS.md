# 复刻资产清单（贴图 7,135 + 音频 467）

> **一句话：两个可派工的复刻 scope 已落成 `UTexture2D` 7,135 个与 `USoundWave` 467 个，
> 都带可复核账本；`Content/` 不入库，换机器按本文件的命令重跑即可。**
> **本文件不声明任何绑定/事件/语义**——材质绑定、音频事件映射、循环/音量/空间化/SoundClass
> 都还**未**建立（研究区 `dispatch.blocked` 的 9 个 scope 管着这些）。
> 日期：2026-12-11 · UE 5.8.4 · 研究区 `C:\Users\tk\Desktop\moxiang-study`（只读）
> 资料包：`Docs/replica-manifest.json` sha256 `0f10a3b09ac5fa8358d7cc7592248843764f5c4ae488e64a90dd802b6e17a21b`，
> 其中 `dispatch.ready` 只有 `texture_import`（LXJ-454）与 `wav_pcm_import`（LXJ-455）两项。

---

## 1. 总表

| # | 资产树 | 数量 | 类 | 本地账本（不入库） | 账本 SHA-256 | 落盘 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `/Game/Replica/Textures/<Bucket>/...` | **7,135** | `Texture2D` | `Saved/ReplicaTexture/assets.jsonl` | `fb3d44660b583c19910db3561bd6edc9e96bf63d22031d4286e23f31defdc2ca` | 586.9 MB |
| 2 | `/Game/Replica/Audio/Loose/<dirs>/<stem>` | **467** | `SoundWave` | `Saved/ReplicaAudio/assets.jsonl` | `b343e2d548a2624c5c88bb9e5bd913c1e2520a8b84be7f63dd94daed35eac4cd` | 21.4 MB |

- 贴图桶：Map 3,331 / Character 2,349 / Loose 547 / monster 379 / Effect 208 / NPC 173 / Pet 101 / Titan 47。
- 音频目录：monster 259 / effect 64 / weapon 63 / character 45 / interface 31 / pet 4 / 根 1
  （`Sound/null.wav` 去掉 `Sound/` 前缀后目录为空，落在 `/Game/Replica/Audio/Loose/null`）。
- 中间物：`Saved/ReplicaTexture/**`（1,153.6 MB：PNG + 导出核验图 + 账本）、
  `Saved/ReplicaAudio/**`（27.7 MB：13 个归一化 WAV + 467 个导出核验 WAV + 账本）。
  按清理规则属于“到点算一次”，当前未删。

## 2. 贴图（LXJ-454）

- 来源：研究区 `Reports/image-census-records.jsonl` 的 7,135 条 base surface；容器 DDS/TGA/TIFF，
  profile DXT1/BGRA8888/BGR24/BGRA32/TIFF RGB(A)8。**只用 base（mip0）**，mip 链是证据不是资产。
- 流程：`Tools/replica_texture_png.py` 无损解码 → PNG（纯 stdlib，禁 Pillow/numpy）→
  `Tools/replica_texture_import.py` 用官方 `UAssetImportTask` + `UTextureFactory` 导入
  （`bCreateMaterial=False`、`TMGS_NO_MIPMAPS`、`TC_Default`）。
- 命名：pack-qualified 逻辑路径，`/Game/Replica/Textures/<Bucket>/<dirs>/<stem>__<ext>`；
  非 ASCII 用 `u<hex>`（韩文 2 条否则会撞名）。
- 核验：官方 `UTextureExporterPNG` 逐张导出 source mip0，RGBA8 哈希与 census 0 差异；
  重复导入/核验幂等（`RERUN_CHANGED: 0`）。细节见 `Docs/tasks/LXJ-454-texture-import.md` 结果节。

## 3. 音频（LXJ-455）

- 来源：研究区 `Reports/audio-records.jsonl` 的 469 条 WAV；**排除 2 条源异常**
  （`Sound/effect/eff_max2.wav`、`Sound/monster/M170_Hit.wav`：奇数 data 且无 pad），可导入 467 条。
- 构成：454 条 16-bit 直导 + **13 条 8-bit** 按声明公式 `sample16 = (sample_u8 - 128) << 8` 归一化后再导；
  468 条单声道 / **1 条立体声**（`character/ch_mob_respawn3.wav`，44.1 kHz/16-bit）；
  采样率 8,000 / 11,025 / 16,000 / 22,050 / 44,100 Hz；导入部分合计 **13,392,348 帧**。
- 导入：官方 `UAssetImportTask` + `USoundFactory`（`auto_create_cue=False`、不建 attenuation /
  looping / modulator 节点）→ `USoundWave`；**不生成 SoundCue**。
- 核验：官方 `USoundExporterWAV` 逐条导出、按实测投影
  `R(x) = clamp(lrintf(float(x)/32768.0f * 32767.0f))` 逐字节比对（0 mismatch），
  帧/采样率/声道另用导出 `fmt` 与资产属性核对。**为什么不是“导出 == 源”**：官方导出器即使没有
  cue/loop 也会把整段 PCM 读成 float 再写回（`EditorExporters.cpp:193` → `SoundWave.cpp:5045` →
  `SoundFileIO.cpp:530`），421/467 条源会 ±1；资产内 payload 本身精确（导出 = `R(源)` 而非
  `R(R(源))`，R 非幂等）。盲区：`|x| ∈ {16384,16385}` 两个幅度不可分辨。细节见
  `Docs/tasks/LXJ-455-wav-pcm-import.md` 结果节与教训 `L030`。

## 4. 一键复核（可复制）

```bash
# 便宜的那一条：只查资产树与账本（缺/多/改名/错类/重名），不导出载荷，约 1s
bash Tools/uepy.sh Tools/replica_assets_audit.py
# TEXTURES: 7135   REGISTRY: 7135   MISSING: 0   EXTRA: 0   WRONG_CLASS: 0   DUPLICATE_NAMES: 0
# TEXTURE_LEDGER_SHA256: fb3d44660b583c19910db3561bd6edc9e96bf63d22031d4286e23f31defdc2ca
# AUDIO: 467   REGISTRY: 467   MISSING: 0   EXTRA: 0   WRONG_CLASS: 0   DUPLICATE_NAMES: 0
# AUDIO_LEDGER_SHA256: b343e2d548a2624c5c88bb9e5bd913c1e2520a8b84be7f63dd94daed35eac4cd
# REPLICA_ASSETS: PASS

# 完整重核（会逐张/逐条导出，慢）：
#   Saved/ReplicaTexture/command.json = {"mode":"verify","limit":250}，循环到 ASSETS: 7135
bash Tools/uepy.sh Tools/replica_texture_verify.py
# ASSETS: 7135   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0 / SOURCE_RGBA_MISMATCH: 0 / TEXTURE_IMPORT: PASS
#   Saved/ReplicaAudio/command.json = {"mode":"verify","limit":60}，循环到 ASSETS: 467
bash Tools/uepy.sh Tools/replica_wav_verify.py
# ASSETS: 467   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0 / PCM_MISMATCH: 0 / WAV_IMPORT: PASS

# 运行时冒烟（LXJ-457；加载 + 静音播放，不声明可听或事件映射）
#   Saved/ReplicaSmoke/command.json = {"mode":"load","limit":250}，循环到 LOAD: PASS
bash Tools/uepy.sh Tools/replica_load_smoke.py
# LOAD_TEXTURES: 7135/7135   LOAD_SOUNDS: 467/467 / LOAD_FAILED: 0 / LOAD: PASS
#   PIE 开着时（MCP StartPIE）：
bash Tools/uepy.sh Tools/replica_play_smoke.py
# PLAY_SOUNDS: 467/467   PLAY_FAILED: 0 / PLAY_STATE_PLAYING: 467 / AFTER_STOP_STOPPED: 467 / PLAY: PASS

# cook 覆盖门禁（LXJ-458；只读，约 8 s，不跑 cook/打包）
bash Tools/uepy.sh Tools/replica_cook_gate.py
# COOK_INCLUSION: EXCLUDED   COOK_GATE: PASS

# Shipping 打包 + 包内核对（LXJ-459；要关编辑器，约 10–20 min）
powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealPak.exe" `
    "<abs>\Saved\Package\Shipping\Windows\LingXuJie\Content\Paks\LingXuJie-Windows.utoc" -List |
    Select-String -Pattern 'Content/Replica/'
# （无输出 = 复刻树 0 条；正向对照 `Characters/Replica/` 有 17 条）
powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30
```

前置：编辑器打开且 MCP 8000 可用；`Tools/uepy.sh` 不转发 argv，模式写在各自的 `command.json`。

## 5. 没有声明什么（研究区前置条件 + 派工门禁）

- 贴图：**没有**材质/贴图绑定（MTL/STM/HFL 直接引用仍 partial）；没有平台压缩（BC1/BC3/BC7）
  与 mip 链核对；sRGB/TextureGroup/LODGroup 未设置也未证明。
- 音频：LXJ-563 已把 SoundList.bin 1,675 行的 SNDIDX→文件/资产映射与 BEFF `#SOUNDNUM` 5,763 条引用落成
  `UDataTable`（`/Game/Replica/AudioEvent/DT_SoundList` / `DT_SoundEvents`，见 §8）；**没有**循环/音量/空间化/
  SoundClass 的运行时语义，**未**接入播放；**播放只做过 `volume=0` 的 ActiveSound 冒烟（LXJ-457）**，不声明可听、
  不声明事件；编辑器压缩（BINKAA）与 cook 后数据未核对；
  8-bit 的 16→8 映射是本项目声明的约定，不是原客户端行为。
- 两者都：`Content/` 不入库（重下/重跑可重建）；未接入关卡、角色、UI。
  **cook 覆盖已测量（LXJ-458）：默认 cook/打包不会包含这 7,602 个资产**——没有包引用它们、
  `bCookAll=False`、always-cook 只有 `/Game/Materials`；**Shipping 打包已真跑通（LXJ-459）**：
  IoStore 2,262 条里 `/LingXuJie/Content/Replica/` **0** 条（正向对照 `/Characters/Replica/` 17 条）。
  **Development 游戏 target 目前编不过**（`LXJUpperBodySkinningDiagnostic.cpp` 的 `Printf`），不影响 Shipping。

## 6. 回退

```bash
# 音频：先把 {"mode":"rollback","yes":true} 写进 Saved/ReplicaAudio/command.json
bash Tools/uepy.sh Tools/replica_wav_import.py
# ROLLBACK: assets_deleted=True local_removed=True
# 贴图：先把 {"mode":"rollback","yes":true} 写进 Saved/ReplicaTexture/command.json
bash Tools/uepy.sh Tools/replica_texture_import.py
# ROLLBACK: assets_deleted=True local_removed=True
```
删除后用 `bash Tools/uepy.sh Tools/replica_assets_audit.py` 应看到两棵树 `REGISTRY: 0`，
或直接 `unreal.EditorAssetLibrary.does_directory_exist` 为 False。**不要手删 `Content/` 下的
`.uasset`**：编辑器开着时文件被锁，且注册表会残留。

## 7. 已核实 / 待核

| 项 | 状态 | 证据（可复制） |
| --- | --- | --- |
| 贴图数量/类/命名唯一 | **已核实** | `replica_assets_audit.py` → `TEXTURES: 7135 ... MISSING: 0 EXTRA: 0` |
| 贴图 base RGBA8 逐字节 | **已核实** | `replica_texture_verify.py` → `SOURCE_RGBA_MISMATCH: 0`（7,135/7,135） |
| 音频数量/类/命名唯一 | **已核实** | `replica_assets_audit.py` → `AUDIO: 467 ... MISSING: 0 EXTRA: 0` |
| 音频 PCM 逐字节（R 模型） | **已核实** | `replica_wav_verify.py` → `PCM_MISMATCH: 0`，`LEDGER_SHA256 b343e2d5…` |
| 导入幂等 | **已核实** | 复跑 `--import` → `RUN_IMPORTED: 0 / SKIPPED_EXISTING: 467`；467 个 `.uasset` mtime+size 未变 |
| cook 覆盖（会不会进包） | **已核实** | `replica_cook_gate.py` → `COOK_INCLUSION: EXCLUDED` / `COOK_GATE: PASS`（无引用、无 always-cook） |
| Shipping 打包管线 | **已核实（2026-12-12）** | `Tools\Package.ps1 -Config Shipping` exit 0；`UnrealPak -List` → 2,262 条 IoStore、复刻树 0 条；`VerifyPackage.ps1` 截图正常 |
| Development 游戏 target | **编不过（待修）** | `LXJUpperBodySkinningDiagnostic.cpp:359/370` 的 `Printf` 报 C7595；Shipping 不含 automation tests 所以能过 |
| 平台压缩 / cook 后像素数据 | **待核** | cook 已跑（1,018 包），但未逐张核对压缩/像素；~~`M_Sky_HDRI` cook 时 SM6 shadermap 编译失败~~ → **2026-12-12 已删**（该材质 0 引用、必然编译失败，见 NEXT-SESSION 484） |
| 运行时绑定（材质/音频事件/关卡接入） | **未建立** | 研究区 `dispatch.blocked`；`audio_event_mapping` 已在 LXJ-563 落成数据表（只是数据，不是播放绑定） |
| 引擎内加载（反序列化） | **已核实** | `replica_load_smoke.py` → `LOAD_TEXTURES: 7135/7135 LOAD_SOUNDS: 467/467 LOAD_FAILED: 0` |
| PIE 播放（静音 ActiveSound） | **已核实（冒烟）** | `replica_play_smoke.py` → `PLAY_STATE_PLAYING: 467 AFTER_STOP_STOPPED: 467`；`volume=0`，**不听感、不声明可听** |
| 可听/音量/空间化/事件 | **未做** | `volume=0` 冒烟不覆盖听感与语义；见 §5 |

> 规矩（AGENTS.md 第 0 条）：每条都要有“命令 + 期望输出”。上表“已核实”的每一项都能用 §4 的命令重跑；
> “待核/未建立/未做”**不许**在别处写成已完成（gotcha #156：没报错 ≠ 验证过）。

## 8. 音频事件映射表（LXJ-563，2026-12-26）

资料表：[`Docs/AUDIO-EVENT-MAP.md`](AUDIO-EVENT-MAP.md)（研究区 4AD 的 SoundList / BEFF 数字 + 复核）。
两张 **`UDataTable`**（`/Game/Replica/AudioEvent/`，**不在** `/Game/Replica/Audio` 的 SoundWave 根里）：

| 资产 | 行数 | 行结构（`Source/LingXuJie/LXJSoundTable.h`） | 文本真源 |
| --- | ---: | --- | --- |
| `/Game/Replica/AudioEvent/DT_SoundList` | 1,675 | `FLXJSoundListRow`（SndIdx, File, Loop, Streaming, MinDistance, MaxDistance, Volume, Resolution, SourceIdentity, AssetPath, AssetState） | `Assets/Audio/SoundList.csv` |
| `/Game/Replica/AudioEvent/DT_SoundEvents` | 5,763 | `FLXJSoundEventRow`（Seq, Beff, SndIdx；`EV0000`..`EV5762`） | `Assets/Audio/SoundEvents.csv` |

```powershell
py Tools/build_audio_event_tables.py --check
# PASS soundlist=1675 refs=5763 unique_sndidx=399 | asset=488 source_excluded=2 missing_source=267 null_placeholder=918
bash Tools/uepy.sh Tools/build_audio_event_tables.py
# AUDIO_EVENT_TABLE_IMPORT: PASS soundlist=1675 events=5763 tables=2
bash Tools/uepy.sh Tools/audio_event_table_check.py
# AUDIO_EVENT_TABLES: PASS soundlist=1675 events=5763 refs=5763 unique_sndidx=399 assets=488 excluded=2 missing=267 null=918
```

- 488 条 `resolved*` 的 `AssetPath` 指向已导入的 `USoundWave`（474 Loose wav + 14 Mp3，distinct 448 个）；
  2 条（sndidx 191、403）是 LXJ-455 源异常排除项 → `source_excluded` 空路径；267 missing / 918 null 原样保留。
- 5,763 条 BEFF `#SOUNDNUM` 按 ledger 原序（含 76 条重复，`Seq` 0..5762，2,471 个 BEFF、399 个 SNDIDX），
  `SndIdx` 全部在 `DT_SoundList` 中；**不声明** loop/volume/spatial 运行时语义、事件触发时机或实际播放。
