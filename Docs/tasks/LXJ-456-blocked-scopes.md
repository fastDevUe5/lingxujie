# 任务卡：LXJ-456（blocked scope 缺口卡，不可执行）

> 状态：`blocked`——**本文件不是实现卡**。它只记录 `dispatch.blocked` 的 7 个 scope 缺什么，
> 防止把“资料不足”改写成“实现任务”。
> 机器真源：研究区 `Docs/replica-manifest.json` 的 `dispatch.blocked` 与各域 `gaps`；
> 人工入口：`Docs/REPLICATION-PACKAGE.md`。基线：研究区 `9449e1c`（`replica-manifest.json`
> `E4DB1E1E…8F3F735B`）。

## 门禁规则

> A scope may be dispatched only when every input it needs is decoded and no blocking gap in its
> owning domains applies to that scope. Candidates are never promoted to identity or runtime binding
> by this gate.

- 当前可派工 4 个：`texture_import`（LXJ-454，已完成）、`wav_pcm_import`（LXJ-455，已完成）、
  `mp3_playback`（LXJ-462，未开工）、`video_playback`（LXJ-463，未开工）。
- 下面 7 个 scope **不得**拆成“先做一部分”的实现卡：没有原生 reader、解壳或解码工具的新证据，
  任何“占位导入/近似转换/按名字猜绑定”都属于伪造资料，必须拒绝。
- 缺口解除的唯一方式：把新证据写进研究区报告（逐条可复核的命令 + 输出 + 哈希），
  重跑 `Tools/build_replica_package.py` 与 `Tools/validate_replica_package.py`，
  让 `dispatch.blocked` 自己消失。**不得手改 `replica-manifest.json`。**
  本表只随 `dispatch.blocked` 重算同步（块 4U/4V 已把 `mp3_playback`、`video_playback` 移出，剩 7 个）。

## 缺口卡（7 个 scope）

| scope | 域 | blocking gap id | 缺口（研究区原话） |
| --- | --- | --- | --- |
| `character_model_animation` | character, monster, npc, pet, titan | `mod_payload_semantics` | MOD F4 payload layout is mapped (4AC): a 0x30-byte field block at +0x170, 12/8/4-byte arrays at 0x1a0/0x1a8/0x1c8, 0x2c-byte records at 0x1c0 (count +0x188) and a flag byte at +0x18c; element types, F1/F2/F3/F5 array semantics and mesh/bone binding are unproven. |
| 同上 | 同上 | `anm_numeric_semantics` | ANM channel consumers are now identified (4AB): rotation array 0x98 (stride 24, int32 time at +4, quaternion at +8; FUN_630140d0 slerps and calls _MatrixFromQuaternion@8), translation array 0x9c (stride 20, vec3 at +8; FUN_63013a80 lerps and calls _TranslateMatrix@8), scale array 0xa0 (stride 36, vec3 at +8; FUN_63013ba0 lerps and calls _SetScaleMatrix@8). Remaining unknown: the fourth array 0xa4 (stride 24, two counted sub-arrays of 12/8 bytes), record +0 field, the 16 unread tail bytes of 0x24 records, time units and the caller's matrix composition/runtime binding. |
| 同上 | 同上 | `runtime_binding` | No client execution, skeleton/weight binding or runtime loader evidence exists. |
| `effect_content` | effect | `beff_payload_codec` | BEFF/BEFL payload codec is unknown (high entropy; deflate/LZSS/fixed XOR produced nothing). |
| 同上 | effect | `effect_semantics` | Effect timeline, particle/mesh and material semantics are undecoded. |
| `map_rebuild` | map | `map_transform_semantics` | MAP rotation_4 is axis-angle (3,072/3,091 unit axis; 779 objects are not quaternions), but handedness, T*R*S order and runtime application remain unproven. |
| 同上 | map | `stm_sequential_grammar` | A candidate-chain test over all 72 STMs (46,014 pairs) fits the simplest body layout 4,238 times, so the candidate chain is not a sequential node grammar; a native reader or validated body layout is required. |
| 同上 | map | `hfl_world_scale_cell_binding` | HFL world scale is proven from the header (cell 100.0, extent 51200/25600, extent/(width-1)=100 in 64/64, tile 1600/800). The texture table layout is mapped (4AC): count at object+0x44, pointer +0x40, entries 0x82 bytes (2-byte prefix + 128-byte path name written with _GetNameRemovePath@8). cell->material binding is still unproven (texture/material name overlap is only 1). |
| 同上 | map | `vch_vcl_channel_semantics` | VCH/VCL 4-byte records are a raw layout only; channel/color semantics are unknown. |
| `ui_layout_events` | ui | `ui_bin_payload_codec` | 311 UI `.bin` files stop at the packed container; payload layout/event semantics are undecoded. |
| 同上 | ui | `ui_layout_events_fonts` | Window hierarchy, event model and font rendering are unknown; the fixed client has no font asset. |
| `audio_event_mapping` | audio | `audio_event_mapping` | No `.wav`/`.mp3` reference token exists in decoded text; event mapping would have to come from BIN/BEFF or executables. |
| `data_tables` | data | `bin_payload_codec` | 424 BIN files pass the packed container only; payload codec/schema is unknown. |
| 同上 | data | `table_schema` | CHI/CHT/UVW/TMP and `SoundList.bin` field semantics are partial or unknown. |
| `network_protocol` | modules | `main_client_absent` | No plain main client executable is present. The only client candidate, `MHClient-Connect.exe` (VC7.1/MSVC 2003), is identified by Detect It Easy 4.0.0 as protected by Themida/WinLicense (1.XX-2.XX); whether it is the full client is unproven and its code is not readable statically. A 4Z surface triage of the 11 fixed game/engine modules finds no zlib decompressor, no general compression import and none of the SoundList/.beff/BEFF/BEFL/.bin/BSAD tokens; only FreeImage.dll and MHAutoPatch.exe carry zlib (image / patch), so the payload readers are not in the fixed modules. |
| 同上 | modules | `wire_format` | Only static host/import/string candidates exist; no opcode or message schema. |

## 每个 scope 的“已证明边界”与“解缺口所需新证据”

- **character_model_animation**：已证明 MOD/ANM 的容器边界与字节消耗、CHX/CHR 名称引用闭包；
  研究块 4AB 用 Ghidra 反编译原生 consumer，把 ANM 三张通道数组绑定为
  **rotation（0x98/24，四元数+slerp→MatrixFromQuaternion）、translation（0x9c/20，vec3 lerp→TranslateMatrix）、
  scale（0xa0/36，vec3 lerp→SetScaleMatrix）**；第四轨道 0xa4、记录 +0 字段、时间单位、
  矩阵组合顺序仍未证明。研究块 4AC 映射了 MOD F4 的字段块/数组/记录结构（未命名元素类型）；
  未证明 F1/F2/F3/F5 数组语义、mesh/bone 绑定与运行时。解缺口需要：F1/F2/F3/F5
  数组字段语义 + F4 元素类型的原生 consumer、ANM 第四轨道/组合、以及骨架/权重绑定证据。
  **在那之前不得导入模型、骨骼、动画或 Montage。**
- **effect_content**：已证明 BEFF/BEFL 固定容器与对齐/尾部；未证明载荷 codec。
  解缺口需要能解出载荷的原生 reader/解压器（不能是“试了几种压缩都不像”）。
- **map_rebuild**：已证明 MAP 文本语法、`rotation_4` 为 axis-angle（3,072/3,091 单位轴；19 个异常）、
  HFL 世界缩放（cell 100.0、extent 51200/25600、tile 1600/800）、STM 固定头/材料表、
  HFL float32→Y、VCH/VCL 记录布局；研究块 4AC 映射了 HFL 纹理表条目（0x82 字节 = 2 字节前缀 +
  128 字节路径名，count +0x44 / ptr +0x40，helper 用 `_GetNameRemovePath@8`）；
  未证明变换手性/`T*R*S` 顺序/运行时应用、STM 顺序文法（候选链已测，9.2% 命中，停止猜 body 布局）、
  HFL cell→材质、VCH/VCL 通道语义。
  解缺口需要分别给出这四项的可复核证据；**不得用现有 `hand_tweaks` 或截图补齐。**
- **ui_layout_events**：已证明 311 个 `.bin` 的 packed 容器；未证明窗口层级/事件/字体，
  且固定客户端无字体资产。解缺口需要 `.bin` 载荷布局与事件模型证据、字体来源证据。
- **audio_event_mapping**：已证明 467 条 WAV 的 PCM；未证明任何 WAV/MP3 到事件/状态的引用。
  解缺口需要 BIN/BEFF/可执行体中的具体引用证据；**不得按文件名相似绑定。**
  （MP3 的 PCM 缺口已由研究区块 4U 解除，`audio_event_mapping` 与 `audio_runtime_rules` 仍 blocked。）
- **data_tables**：已证明 BIN 的 packed 容器与部分小格式；未证明载荷 codec 与表 schema。
  解缺口需要 BIN 载荷解码与字段/行 schema 证据。
- **network_protocol**：已证明静态字符串/导入（`MHAutoPatch`、WS2_32 IOCP 框架）；
  没有明文主客户端 exe：唯一候选 `MHClient-Connect.exe`（VC7.1/MSVC 2003，导入仅
  `lstrcpy`/`InitCommonControls`）被 DIE 4.0.0 识别为 **Themida/WinLicense (1.XX-2.XX)** 保护，
  是否完整客户端未证明、代码不可静态读；`GameGuard.des` 被识别为 **UPX (3.08) [NRV, brute]**
  （UPX 5.3.1 拒绝解包）。研究块 4Z 已把 11 个固定游戏/引擎模块逐模块排查：无 zlib/通用压缩导入
  与签名、无 `SoundList`/`.beff`/`BEFF`/`BEFL`/`.bin`/`BSAD` token，即**载荷 reader 不在固定模块里**。
  解缺口需要未加壳的主客户端、解 Themida 保护或动态抓包/协议验证；静态字符串不构成 wire format。

## 禁止

- 不把本文件的任何一行改写成“执行步骤 / 允许修改 / 验收命令”。
- 不为 blocked scope 导入占位资产、临时材质、空 Animation/Montage/SoundCue/DataTable。
- 不用“先按一个猜测做，之后再改”推进；不把候选贴图（同 stem DDS）升级为绑定。
- 不修改研究区 census/manifest 的数字，不手改 `dispatch.blocked`。

## 交接

- blocked 状态变化只能由研究区新证据 + 重新生成/校验资料包触发；工程侧只消费结果。
- 如认为某个 scope 已具备条件：先写研究区报告并跑
  `py Tools/build_replica_package.py --check` 与 `py Tools/validate_replica_package.py --check`，
  再把新 scope 交回研究侧评审；**不要直接开工。**
