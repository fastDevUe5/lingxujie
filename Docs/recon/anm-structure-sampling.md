# LXJ-677 `.anm` 只读结构采样

## 结论

- 只读采样 5 个 `.anm`（320 B ~ 8,799,776 B，覆盖分辨率 q0/q25/q50/q75/q100 与 CHX 已引用/未引用两种状态），未写盘解包、未提取二进制载荷。
- 独立解析结果：**H1 = verified**（5/5 文件的外层头部、`0xF000` 块链、块大小与精确 EOF 全部通过，共 576 块）；**H2 = verified**（5/5 头部常量符合、318,255 条关键帧记录的 int32 帧索引全部落在 `[first_frame, last_frame]` 内，越界 0；其中 `fog_test2.anm` 无关键帧记录）；**H3 = verified**（全量 1,207 个 `.chx` 的 22,020 个 `.anm` 引用 token 归并为 3,722 个不同 basename，3,674 个在 `.anm` 索引中有对应文件、48 个缺失；5/5 样本的引用状态与全量扫描一致）。
- 以上为**结构层**验证：只证明文件布局、块边界与名称引用关系，不证明动画播放/骨骼/蒙皮语义；未触及 `BLK-001`/`BLK-002`，未进入提取。

## 1. 范围与只读约束

- 数据源：研究区客户端 PAK 索引 `C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl`（17,752 条，LXJ-669 已校验）；只读内存读取，不把 `.pak` 载荷写到磁盘。
- 本卡仅处理 `.anm` 的结构采样、`.chx` 中 `.anm` 文件名引用统计、样本关系核对；不读取 `.mod` 语义、不改研究区、不改期望哈希/容差、不碰 `Docs/blockers.md` 的 `BLK-001`/`BLK-002`。
- 输出：`Saved/scratch/lxj677_verify_result.json`、`Saved/scratch/lxj677_samples.md` 与本报告；脚本 `Saved/scratch/lxj677_verify.py`。`Saved/scratch` 不入库，报告记录可复现证据。
- 只读证据：脚本运行末行 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；未写任何载荷二进制文件（仅把本卡要求的 128 字节 hexdump 以文本写入元数据文件/报告）；未运行游戏或编辑器。

## 2. 全量索引与 `.chx` → `.anm` 引用

索引统计（`Reports/pak-entries.jsonl`）：

- `.anm` 共 **4,053** 条，载荷合计 **448,418,500 B**；最小 **320 B**，最大 **8,799,776 B**；basename 大小写不敏感重复共 **21** 组（同名映射存在歧义）。
- `.chx` 共 **1,207** 条全部读取并解析（研究区 `parse_chx_chr`，错误 0；解析出 1,416 个 model；声明的 motion/material 数量与引用列表不一致 0 处）。
- `.anm` 引用 token（`.anm` 后缀匹配、casefold）：**22,020** 个 token，**3,722** 个不同 basename；在 `.anm` 索引中可解析 **3,674** 个，缺失 **48** 个。独立正则按同一规则重扫 `.chx` 得到相同 token 集合（`token_sets_equal=True`）。
- 反查：4,053 个 `.anm` 中 **3,693** 个被至少一个 `.chx` 引用，**360** 个未被引用。
- 48 个缺失引用（在 `.anm` 索引中找不到同名文件；原因未查明，不猜测）：

```text
ef_kwongold.anm, l290_03.anm, l290_04.anm, l290_05.anm, l290_06.anm, l290_07.anm,
l291_03.anm, l291_04.anm, l291_05.anm, l291_06.anm, l291_07.anm, l631_03.anm,
l631_04.anm, l631_05.anm, l631_06.anm, l631_07.anm, l631_08.anm, l631_11.anm,
m311.anm, m_amki_v3_general_l.anm, m_amki_v3_general_r.anm, m_chang_v3_general.anm,
m_do_v3_general.anm, m_gum_v3_general.anm, m_gung_v3_general.anm,
m_kwon_v3_general_l.anm, m_kwon_v3_general_r.anm, n001_03.anm, n002_03.anm,
n004_03.anm, n005_03.anm, n006_03.anm, n008_03.anm, n009_02.anm, n009_03.anm,
n011_03.anm, n012_03.anm, n026_01.anm, p028_c_04.anm, w311.anm,
w_amki_v3_general_l.anm, w_amki_v3_general_r.anm, w_chang_v3_general.anm,
w_do_v3_general.anm, w_gum_v3_general.anm, w_gung_v3_general.anm,
w_kwon_v3_general_l.anm, w_kwon_v3_general_r.anm
```

## 3. 样本（5 个，冻结）

| PAK#index | 名称 | 载荷字节 | CHX 引用 | 引用来源（CHX PAK#index） |
|---|---|---:|---|---|
| Effect.pak#473 | `fog_test2.anm` | 320 | True (1) | Effect.pak#472 |
| monster.pak#247 | `l807_07.anm` | 25,120 | False (0) | — |
| monster.pak#444 | `l424_02.anm` | 48,416 | True (1) | monster.pak#448 |
| NPC.pak#155 | `n042_01.anm` | 99,488 | True (1) | NPC.pak#157 |
| Character.pak#4067 | `nature_light_01.anm` | 8,799,776 | False (0) | — |

选择规则：按全量 `.anm` 载荷大小的 0/25/50/75/100 分位各取 1 个，并覆盖“被 CHX 引用”与“未被引用”两种状态；每个样本的 PAK、index、名称、大小均与索引锁定，读取时重新校验记录头与 payload SHA-256。

### 3.1 头部汇总

| 样本 | version | ticks | first | last | speed | objects | step | pointer | frame_span | duration_s（推导） | 关键帧记录数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `fog_test2.anm` | 1 | 160 | 0 | 79 | 30 | 1 | 1 | 0x3200 | 80 | 2.633333 | 0 |
| `l807_07.anm` | 1 | 160 | 0 | 20 | 30 | 51 | 1 | 0xd20 | 21 | 0.666667 | 735 |
| `l424_02.anm` | 1 | 160 | 0 | 30 | 30 | 66 | 1 | 0x77cfb89b | 31 | 1.000000 | 1,612 |
| `n042_01.anm` | 1 | 160 | 0 | 75 | 30 | 66 | 1 | 0x2f80 | 76 | 2.500000 | 3,876 |
| `nature_light_01.anm` | 1 | 160 | 0 | 397 | 30 | 392 | 1 | 0xf8c0 | 398 | 13.233333 | 312,032 |

- `speed=30` 下的 `duration_s=(last-first)/speed` 是**推导值**，未证明就是运行时播放时长。
- 5 个样本偏移 32 处的 header 名称均为 `Unnamed M`（ASCII 串 `Unnamed M`，NUL 终止），均不等于文件名 stem；前 5 个块名分别为 `Sphere01`、`Bone03`/`Bone02`/...、`Bone13`/`Bone12`/...、`Bone10`/`Bone09`/...、`effect_star_sky_flow_384`/...。块名与文件名也不同。
- 注意：`fog_test2.anm` 头部声明了 `last_frame=79`，但块内**没有**任何关键帧记录；H2 只说明头部常量与“已出现的帧索引”不越界，不证明该文件包含关键帧动画数据。

### 3.2 Effect.pak#473 `fog_test2.anm`（320 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 4f 00 00 00  |............O...|
0010  1e 00 00 00 01 00 00 00 01 00 00 00 00 32 00 00  |.............2..|
0020  55 6e 6e 61 6d 65 64 20 4d 00 3b 12 90 38 2b 14  |Unnamed M.;..8+.|
0030  b0 59 2b 14 e0 3e 2b 14 40 00 98 10 00 00 00 00  |.Y+..>+.@.......|
0040  00 00 00 00 00 00 00 00 cb b7 48 00 11 01 00 00  |..........H.....|
0050  d2 35 74 0b 84 00 3b 12 f4 95 12 00 11 01 00 00  |.5t...;.........|
0060  ae 0d 83 00 b8 49 1a 01 ae 0d 83 00 b8 49 1a 01  |.....I.......I..|
0070  11 01 00 00 ae 0d 83 00 b8 49 1a 01 18 d0 19 01  |.........I......|
```

u32[0..31]（小端）：`1, 160, 0, 79, 30, 1, 1, 0x3200, 0x616e6e55, 0x2064656d, 0x123b004d, 0x142b3890, 0x142b59b0, 0x142b3ee0, 0x10980040, 0, 0, 0, 0x48b7cb, 0x111, 0x0b7435d2, 0x123b0084, 0x1295f4, 0x111, 0x830dae, 0x11a49b8, 0x830dae, 0x11a49b8, 0x111, 0x830dae, 0x11a49b8, 0x119d018`

ASCII runs：offset 32 `Unnamed M`。H1：1 个块，精确 EOF；H2：header_ok，0 条帧记录，越界 0。

### 3.3 monster.pak#247 `l807_07.anm`（25,120 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 14 00 00 00  |................|
0010  1e 00 00 00 33 00 00 00 01 00 00 00 20 0d 00 00  |....3....... ...|
0020  55 6e 6e 61 6d 65 64 20 4d 00 98 0f 00 00 00 00  |Unnamed M.......|
0030  90 6f fa 0d 00 00 00 00 c4 00 de 0d 00 00 00 00  |.o..............|
0040  01 00 00 00 01 00 00 00 cb b7 48 00 24 d0 12 00  |..........H.$...|
0050  d2 35 74 0b 84 00 98 0f c4 8f 12 00 24 d0 12 00  |.5t.........8..$...|
0060  ee 12 74 0b 00 00 00 00 ee 12 74 0b 00 00 00 00  |..t.......t.....|
0070  24 d0 12 00 ee 12 74 0b 00 00 00 00 10 be 1e 01  |$.....t.........|
```

u32[0..31]：`1, 160, 0, 20, 30, 51, 1, 0xd20, 0x616e6e55, 0x2064656d, 0x0f98004d, 0, 0x0dfa6f90, 0, 0x0dde00c4, 0, 1, 1, 0x48b7cb, 0x12d024, 0x0b7435d2, 0x0f980084, 0x128fc4, 0x12d024, 0x0b7412ee, 0, 0x0b7412ee, 0, 0x12d024, 0x0b7412ee, 0, 0x11ebe10`

ASCII runs：offset 32 `Unnamed M`。H1：51 块，精确 EOF；H2：735 条帧记录，min=0、max=20、越界 0。

### 3.4 monster.pak#444 `l424_02.anm`（48,416 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 1e 00 00 00  |................|
0010  1e 00 00 00 42 00 00 00 01 00 00 00 9b b8 cf 77  |....B..........w|
0020  55 6e 6e 61 6d 65 64 20 4d 00 9d 0a 00 00 00 00  |Unnamed M.......|
0030  00 d9 70 0e 00 00 00 00 c4 00 7c 0e 00 00 00 00  |..p.......|.....|
0040  01 00 00 00 01 00 00 00 1b 47 a8 66 c0 c9 12 00  |.........G.f....|
0050  52 29 74 0b 04 47 9d 0a 60 89 12 00 c0 c9 12 00  |R)t..G..`.......|
0060  d0 20 74 0b 00 00 00 00 d0 20 74 0b 00 00 00 00  |. t...... t.....|
0070  c0 c9 12 00 d0 20 74 0b 00 00 00 00 98 73 41 02  |..... t......sA.|
```

u32[0..31]：`1, 160, 0, 30, 30, 66, 1, 0x77cfb89b, 0x616e6e55, 0x2064656d, 0x0a9d004d, 0, 0x0e70d900, 0, 0x0e7c00c4, 0, 1, 1, 0x66a8471b, 0x12c9c0, 0x0b742952, 0x0a9d4704, 0x128960, 0x12c9c0, 0x0b7420d0, 0, 0x0b7420d0, 0, 0x12c9c0, 0x0b7420d0, 0, 0x2417398`

ASCII runs：offset 31 起 `wUnnamed M`（其中 `w` 是块/头边界前一个字节，头部名称从 offset 32 开始）。H1：66 块，精确 EOF；H2：1,612 条帧记录，min=0、max=30、越界 0。

### 3.5 NPC.pak#155 `n042_01.anm`（99,488 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 4b 00 00 00  |............K...|
0010  1e 00 00 00 42 00 00 00 01 00 00 00 80 2f 00 00  |....B......../..|
0020  55 6e 6e 61 6d 65 64 20 4d 00 89 06 00 00 00 00  |Unnamed M.......|
0030  20 ce 6f 09 00 00 00 00 48 01 02 0b 00 00 00 00  | .o.....H.......|
0040  01 00 00 00 01 00 00 00 cb b7 48 00 f0 d3 12 00  |..........H.....|
0050  d2 35 74 0b 9c 3b 89 06 9c 93 12 00 f0 d3 12 00  |.5t..;..........|
0060  ee 12 74 0b 00 00 00 00 ee 12 74 0b 00 00 00 00  |..t.......t.....|
0070  f0 d3 12 00 ee 12 74 0b 00 00 00 00 a0 f5 1d 01  |......t.........|
```

u32[0..31]：`1, 160, 0, 75, 30, 66, 1, 0x2f80, 0x616e6e55, 0x2064656d, 0x0689004d, 0, 0x096fce20, 0, 0x0b020148, 0, 1, 1, 0x48b7cb, 0x12d3f0, 0x0b7435d2, 0x06893b9c, 0x12939c, 0x12d3f0, 0x0b7412ee, 0, 0x0b7412ee, 0, 0x12d3f0, 0x0b7412ee, 0, 0x11df5a0`

ASCII runs：offset 32 `Unnamed M`。H1：66 块，精确 EOF；H2：3,876 条帧记录，min=0、max=75、越界 0。

### 3.6 Character.pak#4067 `nature_light_01.anm`（8,799,776 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 8d 01 00 00  |................|
0010  1e 00 00 00 88 01 00 00 01 00 00 00 c0 f8 00 00  |................|
0020  55 6e 6e 61 6d 65 64 20 4d 00 a2 19 80 01 10 16  |Unnamed M.......|
0030  b0 02 10 16 20 06 10 16 dc c9 be 18 01 00 00 00  |.... ...........|
0040  00 00 00 00 01 00 00 00 cb b7 48 00 11 01 00 00  |..........H.....|
0050  e2 35 74 0b c4 3a c9 09 e0 95 12 00 11 01 00 00  |.5t..:..........|
0060  9e 06 1e 00 f8 dc 1f 01 9e 06 1e 00 f8 dc 1f 01  |................|
0070  11 01 00 00 9e 06 1e 00 f8 dc 1f 01 40 84 23 01  |...........@.#.|
```

u32[0..31]：`1, 160, 0, 397, 30, 392, 1, 0xf8c0, 0x616e6e55, 0x2064656d, 0x19a2004d, 0x16100180, 0x161002b0, 0x16100620, 0x18bec9dc, 1, 0, 1, 0x48b7cb, 0x111, 0x0b7435e2, 0x9c93ac4, 0x1295e0, 0x111, 0x1e069e, 0x11fdcf8, 0x1e069e, 0x11fdcf8, 0x111, 0x1e069e, 0x11fdcf8, 0x1238440`

ASCII runs：offset 32 `Unnamed M`。H1：392 块，精确 EOF；H2：312,032 条帧记录，min=0、max=397、越界 0。

## 4. 可证伪假设、观察与判定

### H1：外层 160 B 头部 + `0xF000` 块链（结构布局）

**预测**：若假设成立，则每个样本从 offset 160 起、按 `header.object_num` 逐块走：每块先读 `marker(u32)==0x0000F000`、`size(u32)`，再读 152 B 块头（5 个 u32 + 128 B 名称 + 1 个 u32），随后是该块的帧/关键帧数据，消费字节必须恰等于 `size`；走完后块数等于 `object_num` 且偏移恰等于文件长度（无尾部字节）。

**观察**：5/5 通过；共 576 块（1 + 51 + 66 + 66 + 392）；`marker_bad=0`、`size_mismatch=0`、`trailing=0`、块数全部等于各自 `object_num`。

**判定：verified（结构层）**。只证明块边界与大小链闭合，不证明块内每个字段的语义。

### H2：头部帧参数常量 + 关键帧 int32 帧索引不越界

**预测**：若假设成立，则 5 个样本均满足 `version=1`、`ticks_per_frame=160`、`first_frame=0`、`frame_speed=30`、`key_frame_step=1`，且每个位置/旋转/缩放/动画关键帧记录在 `record+4` 的 int32 帧索引都落在 `[first_frame, last_frame]` 内。

**观察**：5/5 头部常量成立；四条 key 轨道（pos 20 B、rot 24 B、scale 36 B、animated 24 B + 顶点/UV 数据）累计 **318,255** 条帧记录；`out_of_range=0`；各样本观测 min/max 均为 `0/last`。`fog_test2.anm` 帧记录数为 **0**，本身不提供关键帧越界证据。

**判定：verified（头部字段与已出现帧索引的范围一致性）**。不证明 `speed=30` 即运行时 FPS、不证明 `last_frame` 与播放时长/循环语义；`fog_test2.anm` 的 0 条关键帧是明确的例外观察，不作“含动画数据”的推断。

### H3：`.chx` 中的 `.anm` 引用按 basename（大小写不敏感）对应，且不是全覆盖

**预测**：若假设成立，则把 `.chx` 中所有 `.anm` 文件名按 basename、大小写不敏感匹配到 `.anm` 索引后：能解析出多数但不是全部（预期存在 missing）；且 5 个样本的“被引用/未被引用”状态应与全量扫描一致。

**观察**：1,207 个 `.chx`（解析错误 0、模型 1,416）共 22,020 个 token、3,722 个不同 basename；可解析 3,674、缺失 48；独立 regex 复核得到同一集合；`.anm` 侧 3,693/4,053 被引用、360 未被引用；5/5 样本状态与冻结预期一致（3 个有引用来源、2 个为 0）；21 组同名 basename 使纯名称映射存在歧义。

**判定：verified（静态名称引用层）**。仅证明文件名字符串指向关系；不证明某个 `.chx` 的 model/motion 在运行时实际加载或播放，也不能解释 48 个缺失引用的来源。

## 5. 复现命令与期望输出

```powershell
py Saved\scratch\lxj677_verify.py
```

期望（exit 0）：

```text
INDEX: entries=17752 anm_files=4053 payload_bytes=448418500
CHX_AUTH: files=1207 errors=0 models=1416 token_total=22020 distinct=3722 resolved=3674 missing=48
CHX_REGEX: token_total=22020 distinct=3722 missing=48 same_set=True
ANM_REF: referenced_files=3693 unreferenced_files=360
H1_VERDICT: verified
H1_DETAIL: files=5 ok=5 blocks=576 marker_bad=0 size_mismatch=0 trailing=0
H2_VERDICT: verified
H2_DETAIL: files=5 ok=5 header_ok=5 frames_total=318255 out_of_range=0
H3_VERDICT: verified
H3_DETAIL: missing_tokens=48 sample_flags_match=5/5 token_sets_equal=True
SAMPLES: 5
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

逐样本 `SAMPLE ...` 行与完整 u32/hexdump 明细见 `Saved/scratch/lxj677_samples.md` 和 `Saved/scratch/lxj677_verify_result.json`；本轮已在上文 §3 记录完整首 128 B hexdump 与 u32[0..31]。

研究区只读核对（期望无输出）：

```powershell
git -C C:\Users\tk\Desktop\moxiang-study status --short
```

## 6. 覆盖范围与盲区

- **覆盖**：5 个冻结样本的首 128 B 与关键结构边界；`.anm` 4,053 条全量索引基线；全部 1,207 个 `.chx` 的 `.anm` 文件名引用及 5 个样本的引用状态。
- **盲区**：
  - 仅静态结构采样，未验证运行时加载/播放、骨骼绑定、蒙皮、循环/时长语义；H1/H2/H3 不外推到未抽样 `.anm` 的全部字段语义。
  - 块头中的 `rot/pos/scale/animated` 计数等字段命名来自尺寸和位置约定，未由消费端代码确认；H1 不证明这些字段含义。
  - `fog_test2.anm` 无关键帧记录；H2 的越界证据来自其余 4 个样本。
  - `.chx` 名称映射存在 21 组重复 basename、48 个缺失引用；未查原因，未猜测。
  - 未触碰 `BLK-001`（manifest 期望值/EOL 口径）与 `BLK-002`（零权重顶点运行时语义）；未写盘解包、未提取、未运行游戏。
- **下一步**：由 owner 另开卡；可考虑全量 `.anm` 头部/块链一致性扫描、块名与 CHX motion 列表的对应、运行时/反汇编语义确认。本卡不自动进入这些步骤。

## 7. 交付物

- 任务卡：`Docs/tasks/LXJ-677-anm-structure-sampling.md`
- 本报告：`Docs/recon/anm-structure-sampling.md`
- 复现脚本：`Saved/scratch/lxj677_verify.py`（发现阶段脚本 `Saved/scratch/lxj677_discovery.py`）
- 过程元数据：`Saved/scratch/lxj677_verify_result.json`、`Saved/scratch/lxj677_samples.md`、`Saved/scratch/lxj677_discovery.json`
