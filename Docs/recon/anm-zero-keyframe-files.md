# LXJ-679 零关键帧 `.anm` 只读逐文件核查

## 结论

- 对 LXJ-678 冻结的 **8 个零关键帧文件**（含 `Effect.pak#473 fog_test2.anm`）逐文件、逐块只读检查：读取 **8/8**，共 **27 个块**，四轨关键帧记录总数 **0**。
- **H1 = verified**：27/27 块全部为空块布局——`marker=0x0000F000`、pos/rot/scale/animated 计数均为 0、声明 size=152、观测 size=152；每个文件长度恰为 `160 + 160×object_num`，精确 EOF、无尾随/截断；8/8 通过。
- **H2 = verified**：8/8 文件均为 `version=1`、`ticks=160`、`first=0`、`speed=30`、`key_step=1`、`last>=first`；8/8 外头名称（offset 32 起 cp949 字符串）均为 `Unnamed M`；pointer 逐文件记录于下表（不推断其语义）。
- **H3 = verified**：按块数：单块 **2**（`fog_test2.anm`、`209_gate_idle.anm`）/多块 **6**；按 `last_frame`：0 值 **2**（`209_gate_idle.anm`、`209_campa_daed.anm`）/正值 **6**；不是单一结构类。附加观察（描述性，不是预注册判定项）：27/27 块 `index=0`、`motion_flag=0`；所有块名非空且文件内互不相同；跨 PAK 有一对字节完全相同的 payload（`NPC.pak#178 n026_1.anm` 与 `monster.pak#3162 boss001_bomul1.anm`）。
- 以上仅为**静态结构与元数据**；不解释这些文件为何没有关键帧，不推断运行时加载/播放、骨骼/蒙皮、时长或循环语义。未写盘解包、未提取、未改研究区、未碰 `BLK-001`/`BLK-002`。

## 1. 范围、数据源与只读证据

- 样本集合冻结自 LXJ-678 的全量扫描（`Docs/recon/anm-full-structure-scan.md`）：全部四轨记录总数为 0 的 8 个 `.anm`。本卡未增删样本。
- 索引与载荷只读：从研究区固定索引 `Reports/pak-entries.jsonl` 取上述 8 条，经既有 `pfs.read_payload()` 校验 record header、名称、偏移、长度并重新校验 payload SHA-256；8/8 读取/哈希通过，`read_errors=0`。
- 解析：`Saved/scratch/lxj679_zero_inspect.py` 在内存中读全文件并逐块解析，记录外头 8×u32、header_name、每块的 index/name/motion_flag/四轨计数/声明与观测 size。未写任何 payload 二进制文件；输出仅 `Saved/scratch/lxj679_zero_result.json`、`lxj679_zero_summary.md`（不入库）。
- 只读证据：脚本末行 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；`git -C C:\Users\tk\Desktop\moxiang-study status --short` 为空。

## 2. 逐文件外层头与结构概览

所有文件共同：`version=1, ticks=160, first=0, speed=30, key_step=1`；header_name=`Unnamed M`；四轨记录总数=0；每块 size=152、marker=0xF000；精确 EOF。pointer 为头部 `u32@28` 的原值，仅记录不解释。

| PAK#index | 文件名 | payload B | object_num / blocks | last_frame | pointer | header_name | H1 / H2 |
|---|---|---:|---:|---:|---|---|---|
| Character.pak#6187 | `white_smoke_01.anm` | 1,760 | 10 / 10 | 99 | `0x3e80` | `Unnamed M` | verified / verified |
| Effect.pak#473 | `fog_test2.anm` | 320 | 1 / 1 | 79 | `0x3200` | `Unnamed M` | verified / verified |
| Effect.pak#1097 | `eff_ex_sword_missile.anm` | 480 | 2 / 2 | 19 | `0xc80` | `Unnamed M` | verified / verified |
| NPC.pak#178 | `n026_1.anm` | 640 | 3 / 3 | 19 | `0xc80` | `Unnamed M` | verified / verified |
| monster.pak#175 | `m_tree01.anm` | 480 | 2 / 2 | 1 | `0x2a0a98` | `Unnamed M` | verified / verified |
| monster.pak#3162 | `boss001_bomul1.anm` | 640 | 3 / 3 | 19 | `0xc80` | `Unnamed M` | verified / verified |
| monster.pak#3212 | `209_gate_idle.anm` | 320 | 1 / 1 | 0 | `0x77cf94be` | `Unnamed M` | verified / verified |
| monster.pak#3223 | `209_campa_daed.anm` | 960 | 5 / 5 | 0 | `0x77cfb89b` | `Unnamed M` | verified / verified |

## 3. 全部 27 个块清单

列 `pos/rot/scale/anim` 是四轨记录计数；`size` 是块头声明的 payload 字节数（不含前置 8 B marker/size）。所有块观测 size 同为 152、marker 同为 `0xF000`、motion_flag 同为 0；下表不再重复共同列。

| PAK#index | 文件 | ord | index | 块名（cp949） | pos/rot/scale/anim | size |
|---|---|---:|---:|---|---|---:|
| Character.pak#6187 | `white_smoke_01.anm` | 0 | 0 | `18_smoke_10` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 1 | 0 | `18_smoke_09` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 2 | 0 | `18_smoke_08` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 3 | 0 | `18_smoke_07` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 4 | 0 | `18_smoke_06` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 5 | 0 | `18_smoke_05` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 6 | 0 | `18_smoke_04` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 7 | 0 | `18_smoke_03` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 8 | 0 | `18_smoke_02` | 0/0/0/0 | 152 |
| Character.pak#6187 | `white_smoke_01.anm` | 9 | 0 | `18_smoke_01` | 0/0/0/0 | 152 |
| Effect.pak#473 | `fog_test2.anm` | 0 | 0 | `Sphere01` | 0/0/0/0 | 152 |
| Effect.pak#1097 | `eff_ex_sword_missile.anm` | 0 | 0 | `F_eff_ex_sword_missile_body02` | 0/0/0/0 | 152 |
| Effect.pak#1097 | `eff_ex_sword_missile.anm` | 1 | 0 | `F_eff_ex_sword_missile_body01` | 0/0/0/0 | 152 |
| NPC.pak#178 | `n026_1.anm` | 0 | 0 | `boss001_bomul` | 0/0/0/0 | 152 |
| NPC.pak#178 | `n026_1.anm` | 1 | 0 | `boss001_box_2` | 0/0/0/0 | 152 |
| NPC.pak#178 | `n026_1.anm` | 2 | 0 | `boss001_box_1` | 0/0/0/0 | 152 |
| monster.pak#175 | `m_tree01.anm` | 0 | 0 | `N_Tree` | 0/0/0/0 | 152 |
| monster.pak#175 | `m_tree01.anm` | 1 | 0 | `Bone01` | 0/0/0/0 | 152 |
| monster.pak#3162 | `boss001_bomul1.anm` | 0 | 0 | `boss001_bomul` | 0/0/0/0 | 152 |
| monster.pak#3162 | `boss001_bomul1.anm` | 1 | 0 | `boss001_box_2` | 0/0/0/0 | 152 |
| monster.pak#3162 | `boss001_bomul1.anm` | 2 | 0 | `boss001_box_1` | 0/0/0/0 | 152 |
| monster.pak#3212 | `209_gate_idle.anm` | 0 | 0 | `Object6151` | 0/0/0/0 | 152 |
| monster.pak#3223 | `209_campa_daed.anm` | 0 | 0 | `등애니` | 0/0/0/0 | 152 |
| monster.pak#3223 | `209_campa_daed.anm` | 1 | 0 | `209_campA_01` | 0/0/0/0 | 152 |
| monster.pak#3223 | `209_campa_daed.anm` | 2 | 0 | `209_campA_02` | 0/0/0/0 | 152 |
| monster.pak#3223 | `209_campa_daed.anm` | 3 | 0 | `209_campA_drum01` | 0/0/0/0 | 152 |
| monster.pak#3223 | `209_campa_daed.anm` | 4 | 0 | `209_campA_box01` | 0/0/0/0 | 152 |

- 块名：27/27 非空；每个文件内块名互不相同（各文件 distinct 数等于 object_num：10/1/2/3/2/3/1/5）；没有块名等于外层 header_name `Unnamed M`。
- `index`：27/27 为 0；因此仅两个单块文件的 index 唯一/呈 `[0]`，6 个多块文件的 index 全部重复为 0（不按 ordinal 递增）。这是观测到的静态字段，不推断含义。
- `motion_flag`：27/27 为 0（按 PAK 分布亦然）。

## 4. 预注册假设、观察与判定

### H1：零关键帧 = 空块链布局

**预测**：8 个文件每块 `marker=0xF000`、四轨计数全 0、声明 size=152，长度 `160+160×object_num`，精确 EOF；总块数按冻结表 object_num 合计为 **27**。

**观察**：8/8 通过、27/27 块为空块（四轨全 0、size 152/观测152、marker 正确），各文件字节数 1760、320、480、640、480、640、320、960，均等于 `160+160×object_num`（对应 object_num 10/1/2/3/2/3/1/5）；无尾随/截断、总帧记录 0。

**判定：verified（静态空块布局）**。

### H2：头部字段一致性

**预测**：8/8 `version=1`、`ticks=160`、`first=0`、`speed=30`、`key_step=1`、`last>=first`。

**观察**：8/8 全部满足；`last_frame` 取值 `{0×2, 1×1, 19×3, 79×1, 99×1}`；header_name 8/8=`Unnamed M`；pointer 取值见 §2（`0x3200`、`0x3e80`、`0xc80`×3、`0x2a0a98`、`0x77cf94be`、`0x77cfb89b`）。

**判定：verified（头部字段一致）**。不证明 pointer 是文件内偏移/外部地址或任何运行时指针。

### H3：结构分类（块数 × last_frame）

**预测**：单块 2、多块 6；`last=0` 2、`last>0` 6。

**观察**：

| 分类 | 数量 | 文件 |
|---|---:|---|
| 单块（object_num=1） | 2 | `Effect.pak#473 fog_test2.anm`、`monster.pak#3212 209_gate_idle.anm` |
| 多块（object_num 2..10） | 6 | 其余 6 个：`Character.pak#6187`、`Effect.pak#1097`、`NPC.pak#178`、`monster.pak#175`、`monster.pak#3162`、`monster.pak#3223` |
| `last=0` | 2 | `monster.pak#3212 209_gate_idle.anm`（1 块）、`monster.pak#3223 209_campa_daed.anm`（5 块） |
| `last>0` | 6 | `white_smoke_01`(99)、`fog_test2`(79)、`eff_ex_sword_missile`(19)、`n026_1`(19)、`m_tree01`(1)、`boss001_bomul1`(19) |

二维交叉计数：单块且 `last=0` 为 1（`209_gate_idle.anm`）；单块且 `last>0` 为 1（`fog_test2.anm`）；多块且 `last=0` 为 1（`209_campa_daed.anm`）；多块且 `last>0` 为 5。按 object_num 分布：1→2、2→2、3→2、5→1、10→1。按 PAK：Character 1、Effect 2、NPC 1、monster 4。

**判定：verified（预注册计数成立）**。这些只是结构/元数据维度的分类，不是运行时类别；文件名与块名仅作标识，不据此推断用途或播放行为。

### 4.1 跨文件字节身份（描述性观察）

8 个文件按 payload SHA-256 分组得到 **1 组重复**：

- `NPC.pak#178 n026_1.anm` 与 `monster.pak#3162 boss001_bomul1.anm`：均 640 B，payload SHA-256 同为 `0779d75a9e005e7f4e8503b3042f25584302ebc22379b25531aee41156e09950`，外层头关键字段、3 个块名/顺序/index/flag/计数/size 相同。两者 basename 不同（不属于 21 组同名 basename 卡），这里只记录字节身份相同。
- 其余 6 个 payload SHA-256 互不相同；该重复组不改变上述结构分类。

## 5. 第二路径复核与复现命令

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj679_zero_inspect.py
```

实际输出关键行（exit 0）：

```text
ZERO_FILES_READ: 8
ZERO_BLOCKS: 27
FRAMES_TOTAL: 0
EMPTY_BLOCKS_OK: 8/8
H1_VERDICT: verified
H2_VERDICT: verified
H3_VERDICT: verified
CLASS_COUNTS: single_block=2 multi_block=6 last_zero=2 last_positive=6
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

第二路径（研究区 `Tools/model_animation_semantics.py::parse_anm`，只读复核 8 个 payload 的头、块数、块名与四轨计数是否为零）：

```powershell
py Saved\scratch\lxj679_crosscheck.py
# 期望关键行：
# CROSSCHECK: files=8 errors=0 blocks=27 frames=0
# CROSSCHECK_RESULT: PASS
# SHA_DUPLICATE_GROUPS: 1
# SHA_DUP NPC.pak#178 n026_1.anm | monster.pak#3162 boss001_bomul1.anm
```

完整逐块结构化元数据在每个文件表与 `Saved/scratch/lxj679_zero_result.json`（不入库）。

## 6. 覆盖范围与盲区

- **覆盖**：LXJ-678 全集中的 8/8 零关键帧 `.anm` 的全部外层头、全部 27 个块头（index/name/motion_flag/四轨计数/size/EOF）、payload SHA-256 身份；块数/帧头/对象数的分类与跨 PAK 字节重复观察。
- **盲区**：
  - 只覆盖这 8 个零关键帧文件；不外推到非零关键帧 `.anm`（全量结构见 LXJ-678）。
  - 纯静态结构：不证明运行时加载、播放、骨骼/蒙皮、循环/时长；不回答“为何无关键帧”；不把块名/文件名/pointer 原值当作功能或运行时地址证据。
  - 未分析 `.chx` 的 48 个缺失引用与 21 组同名 basename（后续卡）；不解析 `.mod`。
  - 未修改研究区与 `Docs/blockers.md`；`BLK-001` 仍待 owner 定口径、`BLK-002` 保持 open 不修；未进入批量提取。
- **下一步**：按 owner 范围进入 LXJ-680（`.chx` 48 个缺失 `.anm` 引用的只读分类）；本卡完成后停止。

## 7. 交付物

- 任务卡：`Docs/tasks/LXJ-679-anm-zero-keyframe-files.md`
- 本报告：`Docs/recon/anm-zero-keyframe-files.md`
- 复现脚本（不入库）：`Saved/scratch/lxj679_zero_inspect.py`、`Saved/scratch/lxj679_crosscheck.py`
- 有界元数据（不入库）：`Saved/scratch/lxj679_zero_result.json`、`Saved/scratch/lxj679_zero_summary.md`
