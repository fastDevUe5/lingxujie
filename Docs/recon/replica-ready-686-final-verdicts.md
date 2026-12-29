# LXJ-686：两项未决的最终定性 · 可验证的复刻就绪汇总

> 日期：2026-12-30；scope：`research_recon`；基线提交：`0785e736`；只读。依据：已冻结的只读逆向收口（研究区报告与已提交的指令级证据）＋本卡只读复核。

## 1. 最终定性（结论先行）

| 未决对象 | 最终定性 | 已 `verified` 的事实 | 仍未证 / 盲区 |
| --- | --- | --- | --- |
| `p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 哨兵记录 | **`hypothesis_only`** | 头字段值 `first=0xFFFFFFFF`、`last=74`；45 块闭合到 87,008 B；3,496 条记录、帧值 0..74；u32 `[first,last]` 下 3,496/3,496 越界、s32 `[-1,74]` 下 0 越界；全语料（4,053 个 `.anm`）仅此一例 | `0xFFFFFFFF` 是否被固定客户端当作 `-1` 哨兵、`-1` 对播放区间/裁剪的实际语义；运行时行为 |
| CHX 88 条声明不一致 | **`verified`** | 以研究区权威解析器重跑 1,207 个 `.chx`：0 解析异常、1,416 models；88 个文件各 1 条、共 88 条（87 `model_count_mismatch` + 1 `motions_count_mismatch`）；明细集与 LXJ-680 完全一致 | 哪一侧“正确”、成因、是否合法、运行时影响、修复方案——均未证，且不主张 |

判定口径（只用 `verified` / `hypothesis_only` / `blocked`）：

- `verified`：能用已冻结数据/证据直接复现并经独立路径交叉核对，或由固定客户端已提交的指令级证据直接支持（限声明范围）。
- `hypothesis_only`：解释与观测一致，但缺少消费端/运行时证据；按纪律不得提升。
- `blocked`：缺少完成任务所需的数据或访问，无法形成可检验结论。

## 2. 对象 A：`p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 记录 → `hypothesis_only`

### 2.1 样本身份与原始头

- 样本：研究区 `Pet.pak#23:p_tigerbaby_07.anm`，载荷 **87,008 B**，SHA-256 `03e751c1c7a37253a21dc8772dc08b642e0b6d3ae1d70c266576c596d7f8fe2a`（与冻结台账一致）。
- 外层头 8 个小端 u32（偏移 0..31）：`[0]=1`（version）、`[1]=160`（ticks）、`[2]=0xFFFFFFFF`（first_frame）、`[3]=74`（last_frame）、`[4]=30`（speed）、`[5]=45`（object_num）、`[6]=1`（key_step）、`[7]=528307248`（pointer）。

### 2.2 独立只读复核（本卡）

- 脚本：`Saved/AgentScratch/lxj686_recheck.py` —— 只读 PAK 记录 + 自带 ANM 外层头/块链读取（不 import 研究区 ANM 解析器），并调用研究区权威 `parse_chx_chr` 复核 CHX；全程只读入内存，结束时打印 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
- 运行：`& $py Saved\AgentScratch\lxj686_recheck.py`（exit 0），关键输出：

```
ANM_SAMPLE: {"version": 1, "ticks": 160, "first": 4294967295, "first_s32": -1, "last": 74, "speed": 30, "object_num": 45, "key_step": 1, "pointer": 528307248, "blocks_walked": 45, "records": 3496, "per_kind": {"position": 1064, "rotation": 2432, "scale": 0, "animated": 0}, "frame_min": 0, "frame_max": 74, "tick_min": 0, "tick_max": 12000, "out_of_range_u32": 3496, "out_of_range_s32": 0, "parsed_bytes": 87008}
ANM_CHECK_AGAINST_LXJ678: {"name": "p_tigerbaby_07.anm", "payload_size": 87008, "sha256": "03e751c1c7a37253a21dc8772dc08b642e0b6d3ae1d70c266576c596d7f8fe2a", "sha_matches_ledger": true, "u32_out_matches_680": true, "records_match_680": true, "minmax_match_680": true, "blocks_match_680": true, "per_kind_match_680": true}
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
LXJ686_RECHECK: PASS
```

- `verified` 的事实：45 块、3,496 条记录（position 1,064 / rotation 2,432 / scale 0 / animated 0）、记录帧字段 min 0 max 74、tick 0..12000、消费字节 87,008（块链闭合，即解析覆盖整份载荷）。按无符号 `[first,last]=[4294967295,74]` 比较 3,496/3,496 越界；按有符号 `[-1,74]` 比较 0 越界。**两种读法的差别只是算术，不构成语义证明。**
- 自查留痕：复核脚本初版把 u32 越界条件写成 `0 <= f <= last`（恒真）而输出 FAIL；改为 `first <= (f & 0xFFFFFFFF) <= last` 后得到上述 PASS。记录在案，不改变判定。

### 2.3 与既有冻结结论一致

- 研究区 LXJ-678 全量扫描（`Docs/recon/reverse-678-682-summary.md`）：4,053 个 `.anm`、236,993 块、四轨记录 10,640,560 条；`first` 分布 `0:3988 / 1:64 / 4294967295:1`；`key_step` 分布 `1:4032 / 2:15 / 3:2 / 5:4`；全部帧值 0..9999；u32 越界 3,496 条 **全部**在该文件，其余 4,052 个文件 0 越界。它是全语料唯一 `first=0xFFFFFFFF` 的文件。
- 研究区 `Docs/recon/anm-full-structure-scan.md` 的 H2 与 `reverse-678-682-summary.md` 第 74 行已把本项列为 `hypothesis_only`（未决语义）。若把 `first=0xFFFFFFFF` 解释为 `-1`，帧值 0..74 落在 `[-1,74]`——这只是事后观察，不提升、不写成 verified。

### 2.4 固定客户端证据能做到什么、不能做到什么

- 已提交的指令级证据：研究区 `Reports/scene-native-evidence.json`（证据对象绑定 `module_sha256` `8d97819b1a5380ee40c534e9ea4c859576dbee65f82943a249b5e6a78a10579f`；`anm_loader_call_site` 见第 427–460 行，`anm_outer_reader` 见第 471–587 行、反汇编自第 4811 行起）：
  - `anm_loader_call_site`：`0x63009102` push 0xb8（对象分配）→ `0x63009124` call `0x63013750`（构造）→ `0x63009141` call `0x63013770`（外层 reader）。
  - `anm_outer_reader`（`0x63013770` 起 135 条指令，区间到 `0x630138f1` 不含）：`anm_outer_header_is_160_bytes`（push `0xa0`）、`anm_outer_block_count_is_header5`（`mov edx,[esp+0x30]` → `[esi+0x14]`）、每块 marker 4 字节读（`anm_block_marker_is_separate_four_byte_read`）、块工厂 `call 0x630136a0`、块大小 4 字节读、载荷 reader `call 0x63014260`。读取 45 块循环 45 次（= 头字段 `object_num`）。
- 在这 135 条指令的范围内，**未见**对 `header[2]`（first_frame）的比较、符号判定或哨兵特判；该字段在读头后被原样搬运。这只支持一个窄结论：「在被分析的外层 loader/reader 片段中，`first_frame` 没有哨兵分支」。它**不能证明**后续播放/区间裁剪/调用点如何使用该字段（不在已收口证据范围内），因此“`0xFFFFFFFF` 被当作 -1 哨兵并有特定合法语义”仍是未证解释。
- 消费端已闭合的证据（研究区 `capability-report.md`、`Reports/ghidra-anm-channels.json`）只覆盖通道数组消费（rotation/translation/scale 轨道按 stride 读取）与记录 `+4` 的 int32 帧字段等，没有就 `first_frame` 的哨兵语义下结论。
- 辅助开源参考（Luna，研究区 `.scratch/lunaref_utf8`，**非**固定客户端证据）：`m_dwFirstFrame` 以 DWORD 存储/导出，所读到的播放裁剪片段（`model.cpp` 1313–1330 附近）只使用 `LastFrame`；仅作旁证，不用于定性升级。
- **为何不是 `blocked`**：数据可读、结构可完整复算、且已有一个与观测一致的候选解释；`blocked` 留给缺数据/缺访问。**为何不是 `verified`**：没有消费端/运行时证据证明 `-1` 哨兵语义；且 u32 测量本身否定了「`0xFFFFFFFF` 是无符号区间下限」的读法。

### 2.5 最终定性

**`p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 哨兵记录 → `hypothesis_only`**（结构异常本身为 `verified` 事实；哨兵/符号语义与播放影响未证，不提升）。

## 3. 对象 B：CHX 88 条声明不一致 → `verified`

### 3.1 复核结果（本卡重跑，与 LXJ-680 精确一致）

同一脚本（`Saved/AgentScratch/lxj686_recheck.py`，exit 0）：

```
CHX_RECHECK: {"chx_files": 1207, "parse_errors": 0, "models_total": 1416, "files_with_issue": 88, "issues_total": 88, "issues_match_680": true, "models_match_680": true, "detail_set_equal_680": true, "issues_by_code": {"motions_count_mismatch": 1, "model_count_mismatch": 87}, "issues_by_message": {"motions_count_mismatch: L094_chang.MOD: declared 1, parsed 0": 1, "model_count_mismatch: declared 5, parsed 6": 2, "model_count_mismatch: declared 1, parsed 3": 85}, "issues_by_pak": {"Effect.pak": 1, "Titan.pak": 2, "monster.pak": 85}}
```

- 构成（88 文件各 1 条，共 88 条）：

| 代码 | 条数 | 明细 |
| --- | ---: | --- |
| `model_count_mismatch` | 87 | 85 条 declared 1 / parsed 3（monster.pak）＋ 2 条 declared 5 / parsed 6（`Titan.pak#140`、`Titan.pak#141`） |
| `motions_count_mismatch` | 1 | `Effect.pak#1610` `L094_chang.MOD`: declared 1, parsed 0 |

- 对照：`Docs/recon/chx-missing-anm-refs.md` 的 LXJ-680 结果（87 model + 1 motions = 88）；`lxj680_missing_refs_result.json` 的 `baseline.issues_detail` 含完整 88 条（前 3 条：`Effect.pak#1610` motions line 6；`Titan.pak#140`、`Titan.pak#141` line 0 declared 5 parsed 6）。本卡复核的明细集与之相等（`detail_set_equal_680: true`）。

### 3.2 旧口径「92 条」的澄清

研究区 `capability-report.md` 的 92 条语法/声明问题是 **CHX+CHR 合并**口径：87 条 CHX `model_count_mismatch` + 3 条 `motions_count_mismatch`（`chang.chx`、`58event_flag00.chr`、`jp03_dht00.chr`）+ `m_gumnew.chr` 的不可识别 `z` + 空 `118_stone.chr` = 92。CHX-only 恰为 87 + 1 = 88。两个数字互不矛盾，无口径冲突。

### 3.3 `verified` 的范围边界

`verified` 的声明是：「以研究区权威解析器 `parse_chx_chr` 对 1,207 个 `.chx` 复核，存在 88 个文件各 1 条声明数量不一致（87 model + 1 motions），可复现且明细集与 LXJ-680 一致」。**不**包括：哪一侧（声明字段或解析列表）“正确”、成因为何、运行时是否有影响、是否需要修改。这些仍是未证/盲区。`BLK-001`/`BLK-002` 不因此关闭，源数据不修、期望值不改。

### 3.4 最终定性

**CHX 88 条声明不一致 → `verified`**（存在性与构成；不含成因/运行时影响）。

## 4. 汇总：三项冻结样本的只读导出与独立验证

| 类型 | 冻结样本（来源） | 载荷大小 / SHA-256 | 临时导出物（`%TEMP%\lxg-replica-ready\…`） | 独立工具 | 独立验证 |
| --- | --- | --- | --- | --- | --- |
| `.mod`（LXJ-683） | `Character.pak#6628:w_face01.mod` | 7,220 B / `a8d7d180…c2eead` | `lxg683\w_face01.mod.obj` 19,678 `0f117e98…`；`.mtl` 119 `2d3004b9…`；`.manifest.json` 3,417 `c728a714…` | trimesh 5.2.6 + numpy 2.3.5 | `MOD_VERIFY: PASS`（exit 0）；127 v / 202 f / 127 uv / 127 n / 2 groups |
| `.tga`（LXJ-684） | `Character.pak#1001:fx02.tga` | 6,188 B / `cfc09830…1321e5` | `lxg684\fx02.png` 1,840 `3d0800f0…`；`fx02.manifest.json` 1,177 `b4e0490c…` | Pillow 12.3.0（Python 3.12.14） | `TGA_VERIFY: PASS`（exit 0）；PNG RGBA 32×64 单帧；RGBA sha256 `24f5d56f…` |
| `.anm`（LXJ-685） | `monster.pak#247:l807_07.anm` | 25,120 B / `f5ce2ed7…c9f0bac` | `lxg685\l807_07.anm.gltf` 32,715 `03d07a9a…8ab5167`；`l807_07.anm.manifest.json` 14,487 `0cc5bd9e…2a8b3ae` | Khronos glTF Validator 2.0.0-dev.3.10 + Node.js v26.13.1 | `ANM_VERIFY: PASS`（exit 0）；errors=0 warnings=0 infos=51（NODE_EMPTY）hints=0；51 节点 / 1 动画 / 35 通道 / 735 关键帧 / 21 帧 |

- 2026-12-30 汇总时点复核：三套导出的 7 个文件均在盘，字节数与 SHA-256 与各自报告逐项一致；用 bundled Python / Node 重新执行三个验证器再次全部 `PASS`（exit 0）。
- 原载荷只读：三张卡均不写盘解包原字节（`ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`）；导出物只写入 `%TEMP%\lxg-replica-ready\`，不入库。
- 三张卡各自的完整证据与盲区见：`Docs/recon/replica-ready-683-mod-export.md`、`replica-ready-684-tga-export.md`、`replica-ready-685-anm-export.md`。

## 5. 阻断与只读边界

- `BLK-001`、`BLK-002` 均保持 **open**，未修、未改 `Docs/blockers.md`；研究区 `C:\Users\tk\Desktop\moxiang-study` 未改动（只读读取；`git status --short` 为空）。
- 未进入批量提取，未运行游戏/原作 exe/dll，未启动编辑器；本卡只写 `Docs/recon/replica-ready-686-final-verdicts.md`、`Docs/tasks/LXJ-686-final-verdicts.md` 与 `Saved/AgentScratch/lxj686_*`。
- 盲区：两项定性均基于「已冻结的只读逆向收口」，不对运行时播放行为、成因、修复方案下结论；样本导出各仅覆盖 1 个样本。

## 6. 复现命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj686_recheck.py
# 期望关键行（exit 0）：
# ANM_SAMPLE: {"version": 1, "ticks": 160, "first": 4294967295, ..., "out_of_range_u32": 3496, "out_of_range_s32": 0, "parsed_bytes": 87008}
# CHX_RECHECK: {"chx_files": 1207, ..., "issues_total": 88, "detail_set_equal_680": true, ...}
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
# LXJ686_RECHECK: PASS
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py   # 期望 MOD_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj684_verify_tga.py   # 期望 TGA_VERIFY: PASS（exit 0）
node Saved\AgentScratch\lxj685_verify_anm.js    # 期望 ANM_VERIFY: PASS（exit 0）
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py           # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh          # 期望 RESULT: 0
bash Tools/audit_tooling.sh     # 期望 RESULT: clean
```

（注：`.mod`/`.tga` 验证器依赖 numpy / Pillow，须用上面带 numpy/Pillow 的 bundled Python；`py` 启动器指向的 Python 没有这两个包，直接跑会 `ModuleNotFoundError`。）
