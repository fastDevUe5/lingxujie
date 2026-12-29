# LXJ-685：`.anm` 冻结样本只读导出与独立工具验证

## 1. 只读解析与导出物

- **冻结样本**：`monster.pak#247:l807_07.anm`，载荷 **25,120 B**，载荷 SHA-256 `f5ce2ed7a069b2d6c1fa867ea86ec3cee99d4cdfeaf25d2bedc85a752c9f0bac`。冻结出处：`Docs/recon/anm-structure-sampling.md`（LXJ-677 的 5 个只读样本之一，monster.pak#247 `l807_07.anm` 25,120 B，被 CHX 引用状态 False）；台账行来自研究区 `Reports/pak-entries.jsonl`，载荷只读自研究区 `client/monster.pak`。
- **只读入口**：`Saved/AgentScratch/lxj685_export_anm.py`。自带只读 PAK 记录读取（重读 32 字节记录头、名字长度/原始字节、记录头 `record_size/payload_size/record_offset`、`payload_offset`、载荷大小与 SHA-256 与台账一致），ANM 解析与 glTF 写出为本卡独立实现；不 import 研究区 `.anm` 解析器或任何研究区模块。原载荷只在内存中读取，不写盘：`ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`。
- **导出目录（临时）**：`C:\Users\tk\AppData\Local\Temp\lxg-replica-ready\lxg685\`

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `l807_07.anm.gltf` | 32,715 | `03d07a9a8cb8af91941725a24aa72a1dcafb6dd3c099d5b01b1d8e9f88ab5167` |
| `l807_07.anm.manifest.json` | 14,487 | `0cc5bd9e3ae0fecea71214004af301f4bec1b3bec288f62a4192be05f2a8b3ae` |

- **外层头**：`version=1`、`ticks=160`、`first_frame=0`、`last_frame=20`、`speed=30`、`object_num=51`、`key_step=1`、`pointer=0x0d20`（3,360）、`name="Unnamed M"`。
- **块链**：51 块，起点 offset 160，逐块 `marker=0xF000` + `size` + 152 B 块头（`index, rotation_num, position_num, scale_num, animated_num`、128 B 名字、`motion_flag`）+ 各轨记录；51/51 块观测字节数 == 声明 `size`，51 == `object_num`，消费偏移精确到 25,120 B，`marker_bad=0`、`declared_size_mismatches=0`、`trailing_bytes=0`。头字段、块链与 LXJ-677/LXJ-678 冻结结论一致（51 块、帧 0..20、speed 30、key_step 1）。
- **关键帧记录**：共 **735** 条 —— `position` 210（10 个带轨道对象 × 21 条）、`rotation` 525（25 个带轨道对象 × 21 条）、`scale` 0、`animated` 0。帧 span `0..20` → **21 帧**（`last-first+1` ÷ `key_step`），tick span `160..3360`；同一轨道 tick 严格递增、帧索引全部落在 `[0,20]`。带关键帧对象 25 个；带 `position` 的 10 个对象全部同时带 `rotation`；其余 26 个对象只有空轨道或不带轨道。记录布局（本样本实读）：`position` 记录 20 B = `ticks u32 + frame i32 + 3×float32`；`rotation` 记录 24 B = `ticks u32 + frame i32 + 4×float32`（四元数分量，样本首条模长≈1，仅作观察、不据此断言语义）。
- **导出物**：`l807_07.anm.gltf` 是自包含 glTF 2.0（`asset.version="2.0"`，缓冲区以内嵌 `data:application/octet-stream;base64,...` 编码，无外部资源依赖）。51 个 node（按块顺序，node 名取块名；空名/重名时追加 `#<块序号>`）、1 个 animation（名 `l807_07`）、35 个 channel / 35 个 sampler、35 个 accessor 对。投影规则（**结构投影，不代表已证明的运行时语义**）：`position` 的 3×float32 原样写入 VEC3 `translation`，`rotation` 的 4×float32 原样写入 VEC4 `rotation`；每通道 `interpolation="LINEAR"`；时间轴为每关键帧的原始 `ticks` 转 float32（**不声称其单位为秒**）。每个 sampler 的输入序列严格递增（该样本 tick 序列为 160,320,…,3360）；每条通道 21 个关键帧。`scale`/`animated` 轨本样本不存在（均为 0），导出器在遇到非零时会显式失败（不静默丢弃）。
- **canonical 哈希**（导出轨道顺序 = 块顺序、每块先 translation 后 rotation；time 为每关键帧 float32 tick 字节，value 为原 float32 小端字节）：
  - `times_sha256` = `6041dfbfe0c969c22481ff51f6df7ef0be21cf73342ab89656e65aa80a87bac3`
  - `pos_values_sha256` = `18bdf75e6d28808afa54de95d1be6deb018b1bcb917a3d9555fa8b0df688a5ef`
  - `rot_values_sha256` = `cf924962560ec6378f3c1612959251337a171416ced695b66494987d066d9d0b`

## 2. 报告期望值（机器可读）

<!-- LXJ685-EXPECTED
ANM_SOURCE_SHA256=f5ce2ed7a069b2d6c1fa867ea86ec3cee99d4cdfeaf25d2bedc85a752c9f0bac
ANM_PAYLOAD_BYTES=25120
ANM_HEADER_VERSION=1
ANM_HEADER_FIRST=0
ANM_HEADER_LAST=20
ANM_HEADER_SPEED=30
ANM_HEADER_OBJECTS=51
ANM_HEADER_KEY_STEP=1
ANM_BLOCKS=51
ANM_FRAME_COUNT=21
ANM_OBJECTS_WITH_KEYS=25
ANM_CHANNELS=35
ANM_SAMPLERS=35
ANM_KEYS_POSITION=210
ANM_KEYS_ROTATION=525
ANM_KEYFRAMES_TOTAL=735
ANM_EXPORT_GLTF_SHA256=03d07a9a8cb8af91941725a24aa72a1dcafb6dd3c099d5b01b1d8e9f88ab5167
ANM_EXPORT_GLTF_BYTES=32715
ANM_EXPORT_MANIFEST_SHA256=0cc5bd9e3ae0fecea71214004af301f4bec1b3bec288f62a4192be05f2a8b3ae
ANM_EXPORT_MANIFEST_BYTES=14487
ANM_HASH_TIMES=6041dfbfe0c969c22481ff51f6df7ef0be21cf73342ab89656e65aa80a87bac3
ANM_HASH_POS_VALUES=18bdf75e6d28808afa54de95d1be6deb018b1bcb917a3d9555fa8b0df688a5ef
ANM_HASH_ROT_VALUES=cf924962560ec6378f3c1612959251337a171416ced695b66494987d066d9d0b
LXJ685-EXPECTED -->

## 3. 独立工具验证（Khronos glTF Validator 2.0.0-dev.3.10 + Node.js v26.13.1）

- 安装（临时目录，不进仓库/系统）：`npm install --prefix "%TEMP%\lxg-verify" --no-audit --no-fund --loglevel=error gltf-validator@2.0.0-dev.3.10`。本机 PowerShell 禁止运行 `npm.ps1`，用 `npm.cmd`；安装到 `%TEMP%\lxg-verify\node_modules\gltf-validator`。
- 验证器：`Saved/AgentScratch/lxj685_verify_anm.js`（Node.js 编写，独立于 Python 导出器；不 require 导出器）。它：
  1. 只从本报告 `LXJ685-EXPECTED` 块取期望值；
  2. 用自带的只读 PAK 读取逻辑重读冻结记录、校验记录头/名字/偏移并重算载荷 SHA-256，与报告一致；
  3. 用**自己独立的 ANM 解析**（JS 实现）遍历源载荷块链、逐轨读取原始记录字节并重算计数与 canonical 哈希；
  4. 用 Khronos 官方 `gltf-validator` 的 `validateBytes` 打开并校验导出 `.gltf`（报告 `issues` 与 `info`）；
  5. 直接解析 `.gltf` JSON + 内嵌 buffer：统计 `nodes/animations/channels/samplers`，逐通道解码 accessor 的原始 float32 字节与时间数组，重算 `times/pos/rot` 三个哈希与关键帧总数，与报告期望对比；同时核对导出 glTF 重算值与源载荷独立解析值相等；
  6. 核对 manifest 字节数/SHA-256 与期望，以及 manifest 中 source/header/结构计数与期望一致。

- 运行命令（Git Bash 或 PowerShell 均可，需 Node.js 在 PATH）：
  ```powershell
  node Saved\AgentScratch\lxj685_verify_anm.js
  ```
- 期望（exit 0）：
  ```text
  ANM_VERIFY: tool=gltf-validator/2.0.0-dev.3.10 node=v26.13.1 report=replica-ready-685-anm-export.md
  ANM_VERIFY: source monster.pak#247 name=l807_07.anm payload_bytes=25120 sha256_match=true bytes_match=true
  ANM_VERIFY: source_parse blocks=51 objects_with_keys=25 tracks=35 keys=735 (position=210 rotation=525) frames=21 ticks=160..3360 parsed_bytes=25120 hashes_match_report=true
  ANM_VERIFY: export gltf bytes=32715 sha256_match=true bytes_match=true manifest bytes=14487 sha256_match=true bytes_match=true
  ANM_VERIFY: manifest schema=lxj685-anm-export-v1 fields_match=true blocks_in_manifest=51
  ANM_VERIFY: validator result errors=0 warnings=0 infos=51 hints=0 truncated=false info={"version":"2.0","generator":"lxg685-anm-export (read-only structural projection)","resources":[{"pointer":"/buffers/0","mimeType":"application/gltf-buffer","storage":"data-uri","byteLength":13860}],"animationCount":1,"materialCount":0,"hasMorphTargets":false,"hasSkins":false,"hasTextures":false,"hasDefaultScene":true,"drawCallCount":0,"totalVertexCount":0,"totalTriangleCount":0,"maxUVs":0,"maxInfluences":0,"maxAttributes":0}
  ANM_VERIFY: gltf nodes=51 animations=1 channels=35 (translation=10 rotation=25) samplers=35 media="2.0" generator="lxg685-anm-export (read-only structural projection)"
  ANM_VERIFY: keyframes total=735 translation=210 rotation=525 per_channel=21 frames_reported=21 ticks=160..3360
  ANM_VERIFY: hashes times=6041dfbfe0c969c22481ff51f6df7ef0be21cf73342ab89656e65aa80a87bac3:report=true:source=true pos=18bdf75e6d28808afa54de95d1be6deb018b1bcb917a3d9555fa8b0df688a5ef:report=true:source=true rot=cf924962560ec6378f3c1612959251337a171416ced695b66494987d066d9d0b:report=true:source=true
  ANM_VERIFY: PASS
  ```
- 验证器给出 `errors=0 warnings=0 hints=0`；51 条 `infos` 全部是 `NODE_EMPTY`（导出 node 是纯动画目标节点、无 mesh/children，属结构投影的预期信息级提示，不是错误/警告）。首次运行的一次 `source_parse ... times` 哈希不一致是验证器自身把 times 按原始 u32 字节哈希、未按导出规则（float32 ticks）哈希所致；改为 float32 后与导出/报告一致，导出器未改。

## 4. 复现命令与期望

```powershell
# 导出（只读源载荷，只写 TEMP 派生文件）
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved\AgentScratch\lxj685_export_anm.py
# 期望关键行：
# ANM_SOURCE: monster.pak#247 name=l807_07.anm payload_bytes=25120 payload_sha256=f5ce2ed7...
# ANM_HEADER: version=1 ticks=160 first=0 last=20 speed=30 object_num=51 key_step=1 pointer=3360 name='Unnamed M'
# ANM_CHAIN: blocks=51 parsed_bytes=25120 marker_bad=0 declared_size_mismatches=0 trailing_bytes=0
# ANM_KEYS: position=210 rotation=525 scale=0 animated=0 total=735 objects_with_keys=25 frames=21 (0..20) ticks=160..3360
# ANM_EXPORT_GLTF: path=...\l807_07.anm.gltf bytes=32715 sha256=03d07a9a...
# ANM_EXPORT_MANIFEST: path=...\l807_07.anm.manifest.json bytes=14487 sha256=0cc5bd9e...
# ORIGINAL_PAYLOAD_FILES_WRITTEN: 0

# 独立验证（Khronos glTF Validator + Node.js）
node Saved\AgentScratch\lxj685_verify_anm.js
# 期望：ANM_VERIFY: PASS（exit 0）
```

## 5. 收口说明

- **H1（样本冻结一致）= `verified`**：报告/台账/导出器三处载荷大小与 SHA-256 一致，导出物字节数/SHA-256 与报告一致。
- **H2（导出可重现且计数/哈希自洽）= `verified`**：同一命令重跑导出物字节数与 SHA-256 稳定；块链、计数、canonical 哈希自洽（本卡实测）。
- **H3（独立工具打开且尺寸/帧数/哈希一致）= `verified`**：Khronos glTF Validator 打开导出 `.gltf` 无错误；Node.js 独立解码 glTF 得到 nodes/channels/samplers/关键帧总数/帧数（span）与 canonical 哈希与报告一致，并与源载荷的 Node 独立解析一致。覆盖范围仅本 `.anm` 样本与本导出物。
- **盲区**：不证明 ANM 在游戏中的实际加载/播放/骨骼权重/循环/时长语义；不证明 `ticks` 与秒的换算关系、`speed` 的运行时含义；不把 `position/rotation` 数值映射到 glTF 的 T/R 以外的语义当作结论；`scale`/`animated` 轨在本样本中均为 0，未在本卡导出；不覆盖其余 4,052 个 `.anm`，不进入批量提取。
- **只读边界**：原载荷只读入内存，`ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`；未写盘解包任何载荷；未运行游戏/编辑器；未改研究区 `C:\Users\tk\Desktop\moxiang-study`；未改 `Docs/blockers.md`，`BLK-001`/`BLK-002` 保持 open、未修。
- **下一步**：`LXJ-686` —— 对 `p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 哨兵记录、CHX 88 条声明不一致各给出最终定性并汇总；本卡完成后停止。
