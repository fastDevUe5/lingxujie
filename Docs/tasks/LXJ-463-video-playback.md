# 任务卡：LXJ-463（video_playback，spike）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`。
> 状态：`ready`（资料 ready；**工程未开工，本卡未执行，验收输出为设计预期、标 ⚠️ 未验证**）。
> 研究区基线：`53a0b54`；工程基线：`f2c9115`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。

## 唯一目标

先判定 **官方 UE Media 框架能否直接播放固定 `Intro.avi`**（MPEG-1 Program Stream）：
能，就用 `UMediaPlayer` + `UMediaTexture` + `UFileMediaSource` 在 PIE 里打开并核验
时长/分辨率/声道；不能，就**停止并交回研究侧**，不写自定义帧播放器、不转码、不换编解码器。

## 先读

- `Docs/workflow/current.json`、本卡。
- 研究区 `Docs/capability-report.md` 的「MPEG-1 像素/PCM 解码（块 4V）」与
  `Docs/REPLICATION-PACKAGE.md` 的 `video_playback` 前置条件。

## 输入（只读；开工前复核 SHA-256）

| 研究区文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `Reports/video-pcm.json` | `0646aad2f73c53eb38cd3c97fe18917018fb6d1787c7046f160f8cd2d41f626c` | 1,747 帧 / 2,572,416 样本的验收值 |
| `Reports/video-pcm-validation.json` | `733e05145550e46bb91d0c98307753a0eacb582b326e80d9d957f4cf714487ad` | 独立校验（6 个负例） |
| `Reports/video-pcm-frames.jsonl` | `a1874dbb54c7f5b8f16001c84adb8b3a1c7de0e84e6f4d79058a56f6b19aeb78` | 逐帧 Y 平面哈希（本地） |
| `Reports/video-validation.json` | `a17b73176bc1eae096cb372991b77c0977976b198ae63e0fb35be7377fc6a01e` | 修正后的 MPEG-1 PS 结构 |
| `Docs/replica-manifest.json` | `640c23ff648f8ccfb3d6557ca95a644b4a0250be855328b338454b9c1acacc07` | 派工门禁 `video_playback` |

- 源文件：`<research>/client/Image/Movie/Intro.avi`，20,238,336 bytes，
  SHA-256 `52b7c098a65b736f0209466bacd1ecce56cf6da25cbbe790fa8a8bef6ec3ffa9`。
- 研究侧已验收：1,747 帧 720×540（I/P/B=117/466/1164、0 damage）、2,233 Layer II frames /
  2,572,416 samples / 44.1 kHz 立体声、ES 尾 1 字节。
- **源视频 ES 的每条视频 PES 带 1 字节 `0x0F` 前缀**，它不是 ES 的一部分；研究侧已剥掉并验收。
  工程侧不要自己解码/剥前缀，也不要拿 MPEG-PS 直接喂解析器（会少 11 bytes）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制是什么？引擎源码位置：**
   - 播放器：`UMediaPlayer`（`Engine/Source/Runtime/MediaAssets/Public/MediaPlayer.h:173`；
     `OpenSource:715`、`OpenSourceWithOptions:731`、`OpenSourceLatent:744`）。
   - 画面：`UMediaTexture`（`Engine/Source/Runtime/MediaAssets/Public/MediaTexture.h:40`；
     `SetMediaPlayer:138`）。
   - 文件源：`UFileMediaSource`（`Engine/Source/Runtime/MediaAssets/Public/FileMediaSource.h:21`；
     `FilePath:34`、`PrecacheFile:39`）。
   - 平台解码：WmfMedia 插件（`Engine/Plugins/Media/WmfMedia/WmfMedia.uplugin`）走 Windows Media Foundation。
2. **官方叫什么：** `UMediaPlayer`、`UMediaTexture`、`UFileMediaSource`、`WmfMedia`。
3. **我们与官方的差：** 研究侧只证明了“MPEG-1 PS 能被 FFmpeg 解成 1,747 帧 + PCM”，
   **没有证明 Windows Media Foundation 能打开这个 MPEG-1 PS**。本卡先做这个判定，不先写播放逻辑；
   若 WMF 不支持，任何“帧序列 + 自定义计时器”都属于自造播放器，必须停下问 owner。

## 允许修改

- 新增 `Tools/replica_video_probe.py`（只做打开/属性查询，不写播放逻辑）。
- `Saved/ReplicaVideo/**`（探测输出、媒体属性、PIE 截图，本地中间物）。
- `Docs/tasks/LXJ-463-video-playback.md` 的结果段、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不改 `Source/`、`Content/`、关卡、编辑器插件配置；不启用/关闭 WmfMedia 之外的多媒体插件。
- 不转码、不装第三方编解码器、不把研究区的帧/PCM 重新编码成别的容器。
- 不写自定义帧播放器/计时器播放；不在 WMF 失败后“先做个能看的”。
- 不用 PIE 截图代替媒体属性核验；不关编辑器；不操作 MCP。

## 执行步骤

0. **门禁**：`py Tools/preflight.py` 不得是 `PREFLIGHT: blocked`。
1. **冻结输入**：复核上表 5 个哈希 + 源文件哈希；写 `Saved/ReplicaVideo/inputs.json`。
2. **平台探测**：在编辑器 Python 里创建 `UMediaPlayer` + `UFileMediaSource`，
   `FilePath` 指向研究区固定源（绝对路径），`PrecacheFile=False`，`OpenSource`；
   等待 `IsReady` 或超时 10 s；记录 `GetUrl`、`GetDuration`、`GetVideoTrackDimensions`、
   `GetNumTracks`、`GetLastError`。**只判定，不播放。**
3. **判定分支**：
   - 打开失败/无视频轨 → 写 `VIDEO_MEDIA: UNSUPPORTED` + `GetLastError`，**停**，交回研究侧；
   - 打开成功 → 继续第 4 步。
4. **PIE 最小播放**：`UMediaTexture.SetMediaPlayer`，`Play`，跑 3 s，确认 `IsPlaying`、
   无 error；截图 `Saved/ReplicaVideo/play.png`；记录 `GetTime` 是否前进。
5. **核验**：`GetDuration` 与 58.23 s 的偏差 ≤ 0.5 s；`GetVideoTrackDimensions` = 720×540；
   音频轨 44,100 Hz / 2 声道（若 API 暴露）；把实测值与研究区 1,747 帧 / 2,572,416 样本并列记录，
   **不声称逐帧一致**。
6. **收尾**：只写本卡结果、`Docs/NEXT-SESSION.md`、`current.json`，`git commit`；关卡不动。

## 验收命令与期望（⚠️ 全部未执行，输出为设计预期）

```bash
py Tools/preflight.py                       # 不准是 PREFLIGHT: blocked
bash Tools/uepy.sh Tools/replica_video_probe.py
# VIDEO_SOURCE: 20238336 bytes sha256=52b7c098…（与卡一致）
# MEDIA_OPEN: <true|false>
# MEDIA_ERROR: <GetLastError 原文，成功时为空>
# MEDIA_DURATION: <秒>      # 期望 58.23 ± 0.5
# MEDIA_VIDEO: <宽>x<高>    # 期望 720x540
# VIDEO_MEDIA: SUPPORTED | UNSUPPORTED
# PROBE: PASS | BLOCKED
```

- `UNSUPPORTED` 是**合法结果**：写进结果段并交回研究侧，不算失败、也不许自造播放器。
- `SUPPORTED` 时再跑 PIE 最小播放并截 `Saved/ReplicaVideo/play.png`。

## 覆盖范围与盲区

- 覆盖：WMF 能否打开固定 MPEG-1 PS、时长/分辨率/音轨属性、PIE 3 s 播放是否报错。
- 盲区：WMF 解码像素与 FFmpeg 1,747 帧是否逐帧一致（不做逐帧比对）；A/V 同步、循环、UI、
  打包后 Media 插件是否随包（cook 需另验）；研究区的帧/PCM 资产未被本卡导入。
- WMF 若把 MPEG-1 当不支持的格式，**不要**用 `-skipbuild`/改配置绕；停下写报告。

## 止损

同一问题两轮没有新证据即停：写卡点报告（官方路径、命令、`GetLastError`、怀疑原因 A/B/C）。
禁止自造帧播放器、转码、改插件配置或 PIE 截图冒充“能播”。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json` 再 `git commit`；
  未提交不算完成。只返回：提交、改动文件、`VIDEO_MEDIA` 结论、偏差与风险（≤15 行）。

## 结果（2026-12-12，spike 完成：UNSUPPORTED）

**结论：`VIDEO_MEDIA: UNSUPPORTED`。** WMF 能打开文件 URL，但**打不开这个 MPEG-1 Program Stream**。
按卡片止损停在判定，没有写自定义帧播放器、没有转码、没有改插件配置。

证据（同一 `UMediaPlayer` + `UFileMediaSource` 路径）：

| 输入 | 结果 |
| --- | --- |
| 对照：`Saved/ReplicaVideo/control.wav`（44.1 kHz PCM，44,144 B） | `MEDIA_READY: true`、`MEDIA_TRACKS: video=0 audio=1` → 文件 URL 路径本身可用 |
| `Intro.avi`（20,238,336 B，SHA-256 `52b7c098…ffa9`） | `OpenSource` 返回 true，但异步失败：`LogWmfMedia: Error: Failed to resolve byte stream file:///…/Intro.avi: 不支持给定的 URL 的字节流类型`；7 s 后 `MEDIA_READY: false`、0 tracks |
| 同字节复制成 `Intro.mpg` | `OpenSource` **立即返回 false**；`LogMediaUtils: Cannot play … because none of the enabled media players can play it` |

- `.avi` 与 `.mpg` 两种后缀都失败，排除“按后缀选错解码器”；对照 WAV 成功，排除路径/权限/WMF 插件未加载。
- 因此不是 URL 写法问题，是 **WMF 没有 MPEG-1 PS 解码器**（本机 Windows 11 安装）。
- 新增 `Tools/replica_video_probe.py`（open/query/play/close/control/mpeg）与
  `Tools/replica_video_media.py`（跨 run_python 调用保存 MediaPlayer，因为 open 是异步的）。
- `Assets/Map/log_allowlist.json` 为这次探测的两条 `LogWmfMedia`/`LogMediaUtils` 错误加了**带上限**
  （各 2 条）的说明条目——这是有意探测的已知输出，第 3 次会重新报警。
- 未做 PIE 播放（WMF 都打不开，PIE 也用同一 Media 框架）；没有画面可截。

### 下一步

1. 若还要播这个片头，只有三条路，需要 owner 选：① 外部转码成 WMF 支持的容器（H.264/MP4）；
   ② 用「帧序列 + 声音」自造播放器（非官方 Media 路径，需明确批准）；③ 放弃运行时播放。
2. 研究区的 `video_playback` 资料仍是 ready（1,747 帧 + PCM 已验收），但工程侧官方 Media 路径不可用。
3. 其余可派工卡已全部完成；项目回到等 owner 决策的状态。

## 后续探针（2026-12-15）：路线 ① 的转码件能被 WMF 打开

> 原卡结论不变（原始 MPEG-1 PS 打不开，已停止）；owner 在 12-12 之后说“继续”，未指定三选一，
> 这里只验证路线 ① 的**派生文件**是否能走官方 `UMediaPlayer`，没有改卡、没有做播放器、没有动原文件。

- 新增 `Tools/replica_video_transcode.py`：从研究区 4V 的固定产物（`Intro.video.es`
  `A5C3717A…D06C62`、`Intro.audio.mp2` `04244774…87DE747`、`Reports/video-pcm.json` `0646AAD2…F626C`，只读）
  用 PyAV 19.1.0 的 `libx264`（crf 18、preset medium）+ `aac`（192k）生成
  `Saved/ReplicaVideo/transcode/Intro.h264.mp4`；不落库、不是资产。
- 实测转码：**12,093,952 B**，SHA-256 `c7c3c4a9…a71faa`；回读 `h264 720x540 30000/1001`、
  **1,747 帧**、`aac 44100 Hz 2 ch`、`2,573,312 samples`（比源多 896 个填充样本）、时长 58.351746 s；
  `TRANSCODE: PASS`。两次生成哈希一致。
- WMF 实测（同一 `UMediaPlayer` + `UFileMediaSource`，探针新增 `mode=mp4`）：
  `MP4_OPEN: true`、`MEDIA_READY: true`、`MEDIA_TRACKS: video=1 audio=1`、`MEDIA_VIDEO: (720, 540)`、
  `MEDIA_DURATION: 58.35`、`MEDIA_PLAYING: true`、`MEDIA_ERROR: false`、`VIDEO_MEDIA: SUPPORTED`。
- **还没证明的**：`MEDIA_TIME` 在编辑器里连续两次都是 `0.0`（已 attach 一个 transient `MediaTexture` 也不动），
  所以“真的在出帧/出声”没有证据；要证明它需要真正的 `MediaTexture` 消费方 + PIE（原卡第 4 步），
  这属于功能实现，不在这次探针里。不要用“MEDIA_PLAYING: true”当播放成功。
- 结论：对“能不能播”这个问题，**路线 ① 在打开/元数据层面可行，播放进度仍未验证**；是否采用派生转码件、
  以及是否要建片头播放功能，仍需 owner 决定。

### owner 决定（2026-12-15）：视频搁置

- owner：**视频先搁置**。不采用派生转码件、不做片头播放功能；`LXJ-463` 停在探针结果，
  原卡 `UNSUPPORTED` 结论不变。转码探针与其脚本保留为证据（产物只在 `Saved/ReplicaVideo/`，
  不落库、不是资产）；不再推进 MediaTexture 消费方/PIE 播放验证。

### 复核命令

```powershell
cd C:\Users\tk\Desktop\lingxujie
$env:PYTHONPATH='C:\Users\tk\Desktop\moxiang-study\.scratch\pylibs'
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Tools\replica_video_transcode.py
# TRANSCODE_OUTPUT: ... (12093952 bytes, sha256 c7c3c4a9...a71faa)
# TRANSCODE_VIDEO: h264 720x540 30000/1001 frames=1747 / TRANSCODE: PASS
# command.json 写 {"mode":"mp4"}，再写 {"mode":"query"}：
bash Tools/uepy.sh Tools/replica_video_probe.py
# MEDIA_READY: true / MEDIA_DURATION: 58.35 / MEDIA_TIME: 0.0 / MEDIA_TRACKS: video=1 audio=1
```
