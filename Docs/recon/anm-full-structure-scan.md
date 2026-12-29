# LXJ-678 全量 `.anm` 块链与关键帧边界只读扫描

## 结论

- **H1 = verified**：索引中 **4,053/4,053** 个 `.anm` 通过独立只读结构解析——外层 160 B 头、`0xF000` 块链、块大小、块数、精确 EOF 全部成立；共 **236,993** 块，`marker_bad=0`、`size_mismatch=0`、`trailing=0`、`read_errors=0`。研究区既有 ANM 解析器的第二路径复核 `PASS`（4,053 文件、同块数、同关键帧记录数、同头部字段）。
- **H2 = hypothesis_only（预注册全量常量假设未成立）**：4,053 个文件的 `version=1`、`ticks=160`、`speed=30` 均为常量，但 **86/4,053** 个文件不满足预注册的 `first_frame=0` 或 `key_step=1` 常量（64 个 `first=1`；1 个 `first=0xFFFFFFFF`；15 个 `key_step=2`、2 个 `key_step=3`、4 个 `key_step=5`；两组无交叠）。按预注册的无符号 `[first,last]` 比较，**Pet.pak#23 `p_tigerbaby_07.anm`** 的 3,496 条记录（帧值 0..74）全部越界；其余 **4,052/4,053** 文件越界为 0。作为事后观察：若把该文件的 `first=0xFFFFFFFF` 当作 `-1` 解释，则其帧值 0..74 落在 `[-1,74]`，但这是事后解释，不改变预注册 H2 判定，也未证明该字段的运行时语义。
- **H3 = verified**：共 **8** 个“0 关键帧文件”（pos/rot/scale/animated 记录总数均为 0），包含 `Effect.pak#473 fog_test2.anm`；8/8 仍通过 H1 且 `last>=first`。这些文件不提供关键帧越界样本，留待 LXJ-679 单独核查。
- 全量关键帧记录（四轨合计）**10,640,560** 条，观测帧值 min=0、max=9,999；其中 position 2,455,338、rotation 5,890,336、scale 1,598,660、animated 696,226。静态结构层结论不证明运行时加载、播放、骨骼/蒙皮或时长语义；未写盘解包、未提取、未改研究区、未碰 `BLK-001`/`BLK-002`。

## 1. 范围、数据源与只读证据

- 数据源：研究区 `C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl`（固定索引，只读）与研究区 `client\*.pak`（只读打开）。
- 索引复核：**17,752** 条总索引、`.anm` **4,053** 条、payload 合计 **448,418,500 B**，与 LXJ-677 基线一致（`INDEX ... consistent=True`）。
- 每个 `.anm` 经既有只读 helper `pfs.read_payload()` 按索引校验 record header、名字/偏移/大小并重算 payload SHA-256；全部 **4,053** 个读取/哈希校验通过（`read_errors=0`）。
- 本卡解析器 `Saved/scratch/lxj678_scan.py::scan_anm()` 不调用研究区 ANM 解析器；逐块读取 marker/size、152 B 块头、pos/rot/scale/animated 记录并检查边界/大小/EOF，同时逐条读帧索引。
- 研究区只读操作：`git -C C:\Users\tk\Desktop\moxiang-study status --short` 为空（未改研究区）。
- 只读证据：脚本末行 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；只写有界元数据 `Saved/scratch/lxj678_scan_result.json`、`lxj678_scan_summary.md`（均不入库），未把任何 payload 另存为文件。

## 2. H1：全量块链闭合（verified）

**预注册预测**：全部 `.anm` 的外层头为 160 B；从 offset 160 起按 `object_num` 逐块 `marker(u32)==0x0000F000` + `size(u32)` + 152 B 块头 + 各轨数据；每块观测字节数恰等于 `size`，块数等于 `object_num`，消费偏移精确到 payload 末尾且无尾随。

**观察**：

| 指标 | 全量结果 |
|---|---:|
| `.anm` 文件 | 4,053 |
| H1 通过文件 | 4,053 |
| 读取/身份/SHA-256 失败 | 0 |
| 总块数 | 236,993 |
| `marker != 0xF000` | 0 |
| 块大小不一致 | 0 |
| 有尾随字节的文件 | 0 |
| 截断/越界读取 | 0 |
| `object_num` 范围 | 1..473（为 0 的文件 0 个） |

**判定：verified（静态结构边界层）**。仅证明块链/大小/EOF 闭合，不证明块内各字段的运行时语义。

**第二路径交叉复核**（`Saved/scratch/lxj678_crosscheck.py`，调用研究区 `Tools/model_animation_semantics.py::parse_anm`，只做结构/计数，不看帧边界）：`CROSSCHECK: files=4053 parsed=4053 errors=0 blocks=236993 frames=10640560`、`CROSSCHECK_RESULT: PASS`；每文件块数、四轨计数之和、version/ticks/first/last/speed/key_step/object_num 与第一路径逐项一致。

## 3. H2：头部常量 + 关键帧边界（hypothesis_only）

**预注册预测**：H2a 全量 `.anm` 满足 `version=1`、`ticks=160`、`first=0`、`speed=30`、`key_step=1` 且 `last>=first`；H2b 全部 pos/rot/scale/animated 记录 `+4` 的 int32 帧索引在 `[first,last]` 内，越界 0。

### 3.1 头部字段分布（全量 4,053）

| 字段 | 分布 |
|---|---|
| `version` | `{1: 4053}` |
| `ticks` | `{160: 4053}` |
| `speed` | `{30: 4053}` |
| `first`（按 u32 读取） | `{0: 3988, 1: 64, 4294967295: 1}` |
| `key_step` | `{1: 4032, 2: 15, 3: 2, 5: 4}` |
| `last` 范围 | 0..9,999 |
| `object_num` 范围 | 1..473 |

- H2a 失败文件共 **86**：`first!=0` 共 **65**（64 个 `first=1` + 1 个 `first=0xFFFFFFFF`）；`key_step!=1` 共 **21**（2→15 个、3→2 个、5→4 个）；两组无交叠，65+21=86。全部失败文件完整身份清单见 `lxj678_scan_result.json` 的 `h2_header_fail`。
- `first=1` 的 64 个文件按 PAK：Character.pak 14、Map.pak 4、NPC.pak 1、Pet.pak 18、Titan.pak 4、monster.pak 23；代表性文件名 `Character.pak#1061 costume_wing_19.anm`、`Map.pak#1948 login_mang.anm`、`monster.pak#2875 l012_12.anm`、`Titan.pak#205 run_chang.anm`。
- `key_step=2`（15）：Effect.pak 13（`Effect.pak#79 w_kwon+10.anm` 等 12 个 `*+10` 双轨文件 + `Effect.pak#1694 bok.anm`）、Map.pak 2（`#439 108_birda.anm`、`#441 108_birdb.anm`）。`key_step=3`（2）：`Map.pak#896 20_horse_01.anm`、`Map.pak#1014 25_g_light01.anm`。`key_step=5`（4）：`Character.pak#1018 ef_sword001.anm`、`Character.pak#1032 ef_broadsword001.anm`、`Pet.pak#576 p001_b_01.anm`、`Pet.pak#585 p001_a_06.anm`。
- 逐文件头部值可在 `lxj678_scan_result.json` 的 `files[]` 复核；`last<first` 仅 `Pet.pak#23`（因 `first=0xFFFFFFFF` 按 u32 大于 `last=74`）。

### 3.2 关键帧边界观察

| 轨道 | 记录数 |
|---|---:|
| position | 2,455,338 |
| rotation | 5,890,336 |
| scale | 1,598,660 |
| animated | 696,226 |
| **合计** | **10,640,560** |

- 观测帧值 min=**0**、max=**9,999**；`out_of_range`（按预注册 u32 `first` 比较）合计 **3,496**，全部集中在**唯一文件** `Pet.pak#23 p_tigerbaby_07.anm`（45 块、3,496 条记录：position 1,064 + rotation 2,432；帧值 0..74），其 `first=0xFFFFFFFF`、`last=74`。其 H1 结构闭合正常。
- 其余 **4,052/4,053** 个文件的 `out_of_range=0`；4,053 文件中 **4,052** 个的全部已出现帧值均在各自 `[first,last]` 内（u32 比较）。8 个 0 关键帧文件没有任何记录，不参与越界计数。
- 64 个 `first=1` 文件的帧值 min=1、max=各自 `last`，在 `[1,last]` 内（out_of_range=0），说明 `first` 并非全量固定在 0；`key_step` 也确有 2/3/5 变体。除 `Pet.pak#23` 外，其余不满足预注册常量的文件也均在其声明区间内。

**判定：H2 = hypothesis_only**。预注册的“全量 `first=0`、`key_step=1`”常量被 86 个文件证伪；预注册边界比较在 `Pet.pak#23` 产生 3,496 条越界记录。**事后诊断（不改变判定）**：该文件记录的帧值为 0..74（无负值）；若将 `first=0xFFFFFFFF` 解释为 `-1` 哨兵，则 10,640,560 条记录的帧值均落在其声明区间内，但该哨兵/有符号解释未经运行时或消费端证明，不作 verified 依据。不对 `key_step` 的播放语义作推断。

## 4. H3：全量 0 关键帧文件（verified）

**定义**：四轨关键帧记录总数（position+rotation+scale+animated）= 0。**预测**：至少含 `Effect.pak#473 fog_test2.anm`，且全部此类文件通过 H1、`last>=first`。

**观察**：共 **8** 个文件，分布于 4 个 PAK；8/8 `H1=True`、`first=0`、`last>=0`；payload 320..1,760 B、`object_num` 1..10，全部块链闭合。完整清单：

| PAK | index | 文件名 | payload B | first | last | object_num / blocks | H1 |
|---|---:|---|---:|---:|---:|---:|---|
| Character.pak | 6187 | `white_smoke_01.anm` | 1,760 | 0 | 99 | 10 / 10 | True |
| Effect.pak | 473 | `fog_test2.anm` | 320 | 0 | 79 | 1 / 1 | True |
| Effect.pak | 1097 | `eff_ex_sword_missile.anm` | 480 | 0 | 19 | 2 / 2 | True |
| NPC.pak | 178 | `n026_1.anm` | 640 | 0 | 19 | 3 / 3 | True |
| monster.pak | 175 | `m_tree01.anm` | 480 | 0 | 1 | 2 / 2 | True |
| monster.pak | 3162 | `boss001_bomul1.anm` | 640 | 0 | 19 | 3 / 3 | True |
| monster.pak | 3212 | `209_gate_idle.anm` | 320 | 0 | 0 | 1 / 1 | True |
| monster.pak | 3223 | `209_campa_daed.anm` | 960 | 0 | 0 | 5 / 5 | True |

**判定：H3 = verified（集合非空 + 全量 H1 通过）**。仅清点并确认为结构可解析的 0 关键帧文件；不解释它们为何无关键帧、不推断它们应如何播放，也不把 `last_frame` 当成实际运动数据。

## 5. 复现命令与期望输出

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj678_scan.py
```

实际输出（exit 0；耗时随机器变化；异常原样保留）：

```text
INDEX: entries=17752 anm_files=4053 payload_bytes=448418500 consistent=True
ANM_SCAN: files=4053 ok=4053 errors=0 blocks=236993 frames=10640560
H1_VERDICT: verified
H1_DETAIL: files=4053 ok=4053 blocks=236993 marker_bad=0 size_mismatch=0 trailing=0 read_errors=0
H2_VERDICT: hypothesis_only
H2_DETAIL: header_ok=3967/4053 frames_total=10640560 out_of_range=3496 frame_min=0 frame_max=9999 bounds_fail_files=1
HEADERS: version={'1': 4053} ticks={'160': 4053} first={'0': 3988, '1': 64, '4294967295': 1} speed={'30': 4053} key_step={'1': 4032, '2': 15, '3': 2, '5': 4} last_range=0..9999
H3_VERDICT: verified
ZERO_KEYFRAMES: 8 fog_test2_present=True all_h1_ok=True
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

第二路径只读复核：

```powershell
py Saved\scratch\lxj678_crosscheck.py
# 期望：
# CROSSCHECK: files=4053 parsed=4053 errors=0 blocks=236993 frames=10640560
# CROSSCHECK_RESULT: PASS
```

异常明细查询：`py Saved\scratch\lxj678_inspect.py`（只读 `lxj678_scan_result.json`，不读 payload）。

## 6. 覆盖范围与盲区

- **覆盖**：全部 4,053 个 `.anm` 的逐文件读取/身份与 SHA-256 校验、外层头/块链/块大小/精确 EOF、10,640,560 条四轨关键帧记录的帧值上下界、头部字段全量分布、8 个 0 关键帧文件的全集清点；第二独立解析器交叉验证 H1 相关结构与计数。
- **盲区**：
  - 仅静态结构层，不证明运行时加载/播放、骨骼绑定、蒙皮、循环/时长；块头字段名沿用尺寸约定，未由消费端确认。
  - `H2` 的预注册常量假设已按实际判 `hypothesis_only`；`Pet.pak#23` 的 `first=0xFFFFFFFF` 哨兵/符号语义未查明，不写成已验证；`first=1`、`key_step=2/3/5` 仅记录分布，不推断运行时行为。
  - 0 关键帧文件的原因/分类留待 LXJ-679；不分析 `.chx` 的 48 个缺失引用与 21 组同名 basename（留待后续卡）；不解析 `.mod`。
  - 未修改 `Docs/blockers.md`；`BLK-001`（manifest 期望值/EOL 口径）与 `BLK-002`（零权重顶点运行时语义）保持 open/不修；未进入批量提取。
- **下一步**：按 owner 范围进入 LXJ-679（对 8 个 0 关键帧文件做只读核查），本卡完成后停止。

## 7. 交付物

- 任务卡：`Docs/tasks/LXJ-678-anm-full-structure-scan.md`
- 本报告：`Docs/recon/anm-full-structure-scan.md`
- 复现脚本（不入库）：`Saved/scratch/lxj678_scan.py`、`Saved/scratch/lxj678_crosscheck.py`、`Saved/scratch/lxj678_inspect.py`
- 有界元数据（不入库）：`Saved/scratch/lxj678_scan_result.json`、`Saved/scratch/lxj678_scan_summary.md`
