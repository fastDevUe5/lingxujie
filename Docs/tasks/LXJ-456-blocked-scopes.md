# 任务卡：LXJ-456（blocked scope 缺口卡，不可执行）

> 状态：`blocked`——**本文件不是实现卡**。它只记录 `dispatch.blocked` 的 4 个 scope 缺什么，
> 防止把“资料不足”改写成“实现任务”。
> 机器真源：研究区 `Docs/replica-manifest.json` 的 `dispatch.blocked` 与各域 `gaps`；
> 人工入口：`Docs/REPLICATION-PACKAGE.md`。基线：研究区 `607c9f4`（`replica-manifest.json`
> `96BFEA43…39C6A4A`）。

## 门禁规则

> A scope may be dispatched only when every input it needs is decoded and no blocking gap in its
> owning domains applies to that scope. Candidates are never promoted to identity or runtime binding
> by this gate.

- 当前可派工 7 个（研究区块 4AD 后）：`texture_import`（LXJ-454，已完成）、`wav_pcm_import`（LXJ-455，已完成）、
  `mp3_playback`（LXJ-462，已完成）、`video_playback`（LXJ-463，探针完成；owner 12-15 决定搁置）、
  `character_model_animation`（LXJ-464，模型半边 ready；ANM 半边待绑定证据）、
  `map_rebuild`（新解锁，尚无任务卡）、`audio_event_mapping`（新解锁，尚无任务卡）。
- 下面 4 个 scope **不得**拆成“先做一部分”的实现卡：没有原生 reader、解壳或解码工具的新证据，
  任何“占位导入/近似转换/按名字猜绑定”都属于伪造资料，必须拒绝。
- 缺口解除的唯一方式：把新证据写进研究区报告（逐条可复核的命令 + 输出 + 哈希），
  重跑 `Tools/build_replica_package.py` 与 `Tools/validate_replica_package.py`，
  让 `dispatch.blocked` 自己消失。**不得手改 `replica-manifest.json`。**
  本表只随 `dispatch.blocked` 重算同步（块 4U/4V 已把 `mp3_playback`、`video_playback` 移出；
  块 4AD 已把 `character_model_animation`、`map_rebuild`、`audio_event_mapping` 移出，剩 4 个）。

## 缺口卡（4 个 scope）

| scope | 域 | blocking gap id | 缺口（研究区原话 / `replica-manifest.json`） |
| --- | --- | --- | --- |
| `effect_content` | effect | `beff_payload_codec` | CMHFile payload codec decodes 3,229/3,264 BEFF (and all 3 BEFL); 35 BEFF records use unknown AES key version base 15042016 and remain blocked. |
| 同上 | effect | `effect_semantics` | Known-key BEFF scripts are decoded text ([EFFECTUNIT]/[TRIGGER] and # directives), but effect timeline/particle/mesh/material semantics are not yet fully mapped. |
| `ui_layout_events` | ui | `ui_bin_payload_codec` | CMHFile payload codec decodes 155 of 220 InterfaceScript .bin files (and the de-duplicated packed BIN subset); the remaining UI BIN records use unknown AES key version base 15042016. |
| 同上 | ui | `ui_layout_events_fonts` | Window hierarchy, event model and font rendering are unknown; the fixed client has no font asset. |
| `data_tables` | data | `bin_payload_codec` | CMHFile payload codec decodes 314/424 BIN files; 110 BIN records use unknown AES key version base 15042016. |
| 同上 | data | `table_schema` | Decoded BIN tables expose TSV/text and indexed records, but per-file table schemas are still partial; CHI/CHT/UVW/TMP semantics remain partial. |
| `network_protocol` | modules | `main_client_absent` | No plain main client executable is present. The only client candidate, MHClient-Connect.exe (VC7.1/MSVC 2003, imports lstrcpy/InitCommonControls), is identified by Detect It Easy 4.0.0 as protected by Themida/WinLicense (1.XX-2.XX); whether it is the full client is unproven and its code is not readable statically. A surface triage of all 37 fixed PEs (11 game/engine modules) finds no zlib decompressor, no general compression import and none of the SoundList/.beff/BEFF/BEFL/.bin/BSAD tokens in any game module; the only zlib signatures are FreeImage.dll and MHAutoPatch.exe (image codec, patch downloader). |
| 同上 | modules | `wire_format` | Only static host/import/string candidates exist; no opcode or message schema. |

## 每个 scope 的“已证明边界”与“解缺口所需新证据”

- **effect_content**：已证明 BEFF/BEFL 固定容器与对齐/尾部；研究块 4AD 的 CMHFile codec
  解出 3,229/3,264 BEFF 与全部 3 个 BEFL（已知密钥层），已知密钥 BEFF 是解码文本
  （`[EFFECTUNIT]`/`[TRIGGER]` 与 `#` 指令），5,763 个 `#SOUNDNUM` 全部命中 SoundList ID。
  **35 个 BEFF 的密钥版本 `base 15042016` 未知**（静态清单无密钥，不得猜），
  且 effect 时间轴/粒子/网格/材质语义仍未完全映射。解缺口需要：`15042016` 的 AES 密钥
  （或原原生 reader 的新证据）、effect 语义可复核证据、运行时证据。
- **ui_layout_events**：已证明 311 个 `.bin` 的 packed 容器；研究块 4AD 的 CMHFile codec
  解出 155/220 个 InterfaceScript `.bin`（及去重后的 packed BIN 子集），其余 UI BIN
  是未知密钥 `base 15042016`；窗口层级/事件模型/字体渲染仍未证明，固定客户端无字体资产。
  解缺口需要：未知密钥 BIN 的载荷证据、窗口层级/事件模型证据、字体来源证据。
- **data_tables**：已证明 BIN 的 packed 容器与部分小格式；研究块 4AD 的 CMHFile codec
  解出 314/424 个 BIN，110 个 BIN 是未知密钥 `base 15042016`；已解码 BIN 暴露
  TSV/文本与索引记录，但逐文件表 schema 仍为 partial，CHI/CHT/UVW/TMP 语义仍 partial。
  解缺口需要：未知密钥 BIN 的载荷证据与表字段/行 schema 证据。
- **network_protocol**：已证明静态字符串/导入（`MHAutoPatch`、WS2_32 IOCP 框架）；
  没有明文主客户端 exe：唯一候选 `MHClient-Connect.exe`（VC7.1/MSVC 2003，导入仅
  `lstrcpy`/`InitCommonControls`）被 DIE 4.0.0 识别为 **Themida/WinLicense (1.XX-2.XX)** 保护，
  是否完整客户端未证明、代码不可静态读；`GameGuard.des` 被识别为 **UPX (3.08) [NRV, brute]**
  （UPX 5.3.1 拒绝解包）。研究块 4Z 已把 11 个固定游戏/引擎模块逐模块排查：无 zlib/通用压缩导入
  与签名、无 `SoundList`/`.beff`/`BEFF`/`BEFL`/`.bin`/`BSAD` token，即**载荷 reader 不在固定模块里**。
  解缺口需要未加壳的主客户端、解 Themida 保护或动态抓包/协议验证（需要隔离 VM 动态环境，owner 决策）；
  静态字符串不构成 wire format。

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
