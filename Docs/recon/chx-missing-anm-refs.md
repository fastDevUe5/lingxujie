# LXJ-680 `.chx` 的 48 个缺失 `.anm` 引用只读分类

## 结论

- 只读复核全量 **1,207** 个 `.chx`：无解析异常，解析出 **1,416** 个 model；motion `.anm` 引用 **22,020** 个 token、casefold 后 **3,722** 个 distinct；在 4,053 条 `.anm` 索引中可解析 **3,674**、缺失 **48**；独立 regex 得到同一 distinct 集合（`regex_sets_equal=True`）；与 LXJ-677 的缺失集合逐项相同。
- **H1 = hypothesis_only（预注册 `issues=0` 未成立）**：token/model/文件总量均符合预测，但研究区权威 `parse_chx_chr` 对 88 个 `.chx` 各报告 1 条声明数量不一致 issue（共 **88**：87 条 `model_count_mismatch` + 1 条 `motions_count_mismatch`），并非解析异常；故按合同保留真实判定，不改假设迁就结果。所有 token 总数与 regex 复核仍与 LXJ-677 一致。
- **H2 = verified**：48/48 个缺失 token 都有权威解析来源，合计 **57** 条 occurrence，来自 **34** 个 `.chx`、**42** 个 model、**4** 个源 PAK；每个 token 的原始大小写/重复次数已记录，48 个 token 各只有一种原始写法。
- **H3 = verified**：48/48 分类覆盖、family 计数全部符合预注册；词法族：`ef_*` 1、`l<digits>_*` 17、`m311/w311` 2、`w_*` 8、`m_*` 8、`n<digits>_*` 11、`p<digits>_*` 1。索引关系：32 个 token 的同 stem 在索引中无任何扩展名项；16 个存在同 stem `.chx`（且就是引用它的源 `.chx` 自身），无同 stem `.mod` 项；29 个带数字后缀的 token 全部能在索引中找到同数字前缀的现有 `.anm` 邻居。
- 以上仅证明 `.chx` 静态字符串引用与固定索引的匹配/形态关系；不证明运行时加载/回退，不解释缺失原因。未写盘解包、未提取、未改研究区、未碰 `BLK-001`/`BLK-002`。

## 1. 范围、数据源与只读证据

- 数据源：研究区固定索引 `Reports/pak-entries.jsonl`（17,752 条；`.chx` 1,207 条、`.anm` 4,053 条）与研究区 `client\*.pak`（只读打开）。
- 每个 `.chx` 经既有 `pfs.read_payload()` 读取到内存并校验 record header、名称、偏移/长度、payload SHA-256；1,207/1,207 读取/哈希通过（`parse_errors=0`）。
- 权威解析：研究区只读 `Tools/legacy_containers.py::parse_chx_chr` 解析 `*MOD_FILE_NUM`/`*MOD_FILE_NAME`/`*MOTION_NUM`/内容列表；独立 regex `[^\s\x00]+?\.anm`（IGNORECASE）对同一 `.chx` 正文复扫。
- 只读证据：脚本 `Saved/scratch/lxj680_missing_refs.py` 末行 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；只写有界元数据 `Saved/scratch/lxj680_missing_refs_result.json`、`lxj680_missing_refs_summary.md`（不入库），未把任何 payload 另存为文件；研究区 `git status --short` 为空。

## 2. H1：基线闭合复现（hypothesis_only，仅因 issues）

| 指标 | 预注册预期 | 实际 |
|---|---:|---:|
| `.chx` 文件 | 1,207 | 1,207 |
| 读取/解析异常 | 0 | 0 |
| `parse_chx_chr` issues | 0 | **88**（88 个文件各 1 条） |
| models | 1,416 | 1,416 |
| authoritative motion tokens | 22,020 | 22,020 |
| distinct `.anm` token（casefold） | 3,722 | 3,722 |
| resolved | 3,674 | 3,674 |
| missing | 48 | 48 |
| regex tokens / distinct / missing | — | 22,020 / 3,722 / 48 |
| regex 与权威 distinct 集合相等 | True | True |

**88 条 issue 的构成**（只读 JSON 中完整保留）：

- `model_count_mismatch` 87 条：85 条 `declared 1, parsed 3`；2 条 `declared 5, parsed 6`（`Titan.pak#140`、`Titan.pak#141`）。
- `motions_count_mismatch` 1 条：`Effect.pak#1610`，`L094_chang.MOD: declared 1, parsed 0`。
- 这些是 CHX 声明数量与解析出的列表数量不一致，不是 `parse_chx_chr` 抛异常/未知指令/ misplaced value；不改动源数据。H1 预注册明确要求 `issues=0`，因此判 **hypothesis_only**；token 集合与 LXJ-677 的闭合数据仍成立。models 中 1,246 个有 motion section、170 个无 motion section，仅记录口径，不推断原因。
- 第二路径对照：`lxj677_verify_result.json` 的 `authoritative_missing_names` 与本卡 48 个缺失集合完全相等（`MISSING_SET_EQUAL: True`，`ONLY_OLD`/`ONLY_NEW` 均为空）。

## 3. H2：48 缺失引用的来源追溯（verified）

- 共 **57** 条缺失 token occurrence（权威解析），对应 48 distinct；每条 occurrence 记录源 `.chx` PAK#index/名称、model 名与 ordinal、motion 顺序位置、原始 token 字符串。
- 来源规模：**34** 个 `.chx` 文件、**42** 个 model、**4** 个 PAK（Character.pak、monster.pak、NPC.pak、Pet.pak）。每个 token 只出现在 **1** 个源 PAK；按 PAK 的 occurrence / distinct token：

| 源 PAK | occurrence | distinct token |
|---|---:|---:|
| Character.pak | 27 | 19 |
| monster.pak | 17 | 17 |
| NPC.pak | 11 | 11 |
| Pet.pak | 2 | 1 |
| **合计** | **57** | **48** |

- 原始写法：48 个 token 各只有一种 raw spelling；45 个与 casefold 形式不同（44 个混合大小写、1 个全大写 `P028_C_04.ANM`），3 个本身全小写（`ef_kwongold.anm`、`m311.anm`、`w311.anm`）。大小写不敏感匹配后全部仍缺失（无对应 `.anm`）。
- 多 occurrence / 多来源 token（其余 45 个均 1 occurrence、1 CHX、1 model）：
  - `m311.anm`：5 occurrence，全部在 `Character.pak#3059` 的 5 个模型（`M_HAIR01.MOD`、`M_face01.MOD`、`M_Body01.MOD`、`M_hand01.MOD`、`M_shoes01.MOD`），各为 motion 顺序位置 310。
  - `w311.anm`：5 occurrence，全部在 `Character.pak#6194` 的 5 个模型（`W_HAIR01.MOD`、`W_face01.MOD`、`W_BODY01.MOD`、`W_hand01.MOD`、`W_shoes01.MOD`），各为 motion 顺序位置 310。
  - `p028_c_04.anm`：2 occurrence，分别在 `Pet.pak#92` 的 `P028_C.MOD` 与 `Pet.pak#94` 的 `P028_B.MOD`（各为 motion 顺序位置 3）。
- 来源 `.chx` 中贡献最多缺失 occurrence 的文件：`monster.pak#277` 7 条（L631 的 7 个缺失 token）、`monster.pak#704` 5 条（L291）、`monster.pak#708` 5 条（L290）、`Character.pak#3059` 5 条（m311）、`Character.pak#6194` 5 条（w311）、`NPC.pak#254` 2 条（N009 的 2 个）；其余 28 个源 `.chx` 各 1 条。共 34 个源文件，合计 57 条。
- incidence 汇总（按 token）：occurrence 次数 `{1:45, 2:1, 5:2}`；distinct CHX 数 `{1:47, 2:1}`；distinct model 数 `{1:45, 2:1, 5:2}`；distinct PAK 数 `{1:48}`。

## 4. H3：只读分类与完备性（verified）

### 4.1 词法族（预注册计数全部一致）

| 词法族 | distinct token | occurrence | 索引中同词法族现有 `.anm` 数（描述性） |
|---|---:|---:|---:|
| `ef_*` | 1 | 1 | 10 |
| `l<digits>_*` | 17 | 17 | 1,944 |
| `m311/w311` | 2 | 10 | 0 |
| `m_*` | 8 | 8 | 131 |
| `n<digits>_*` | 11 | 11 | 66 |
| `p<digits>_*` | 1 | 2 | 372 |
| `w_*` | 8 | 8 | 107 |
| **合计 / 未分类** | **48 / 0** | **57** | — |

### 4.2 索引关系与命名形态（静态事实，不作成因推断）

- **同 stem 其他扩展名**：仅 16 个 token 命中，全部为同 stem 的 `.chx` 索引项；在这 16 个案例中，该 `.chx` 正是引用它的源 `.chx` 自身（`Character.pak#3471/#3472/#3555/#3622/#3705/#3728/#3873/#3874/#6467/#6468/#6555/#6621/#6707/#6730/#6892/#6893`，对应 `m_*` 8 个与 `w_*` 8 个）。没有观察到同 stem 的 `.mod` 或其他扩展名索引项。
- **无同 stem 项**：其余 32 个 token 在索引中任何扩展名都没有相同 casefold stem。
- **同数字前缀现有 `.anm` 兄弟**：29 个带结尾 `_<数字>` 的 token 中 **29/29** 至少有 1 个同前缀的现有 `.anm`（例：`l290_*` 有 `l290_01/02`；`l631_*` 有 `l631_01/02/09/10/12`；`n009_02/_03` 只有 `n009_01`；`n026_01` 有 `n026_1`；`p028_c_04` 有 `p028_c_01/02/03/09`）。19 个不带数字后缀的 token 为 `ef_*`(1)、`m311/w311`(2)、`m_*`(8)、`w_*`(8)。
- 这些只是索引中的同名/同前缀静态邻居统计，不能据此断言缺失是删除、改名或漏导。

### 4.3 48 个 token 的完整分组表

表中“出现/CHX/模型”为 occurrence / distinct 源 CHX / distinct 源 model；索引关系逐项给出；同数字前缀兄弟列出索引中现有 `.anm` 名。原始写法保留源文件大小写与重复次数。

| # | token（casefold） | 原始写法 | 词法族 | 出现/CHX/模型 | 来源 CHX#model | 索引关系 | 同数字前缀现有 .anm |
|---:|---|---|---|---:|---|---|---|
| 1 | `ef_kwongold.anm` | `ef_kwongold.anm`×1 | ef_* | 1/1/1 | Character.pak#595 `ef_kwongold.MOD` | 索引无同 stem 项 | — |
| 2 | `l290_03.anm` | `L290_03.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#708 `L290.MOD` | 索引无同 stem 项 | l290_01.anm, l290_02.anm |
| 3 | `l290_04.anm` | `L290_04.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#708 `L290.MOD` | 索引无同 stem 项 | l290_01.anm, l290_02.anm |
| 4 | `l290_05.anm` | `L290_05.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#708 `L290.MOD` | 索引无同 stem 项 | l290_01.anm, l290_02.anm |
| 5 | `l290_06.anm` | `L290_06.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#708 `L290.MOD` | 索引无同 stem 项 | l290_01.anm, l290_02.anm |
| 6 | `l290_07.anm` | `L290_07.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#708 `L290.MOD` | 索引无同 stem 项 | l290_01.anm, l290_02.anm |
| 7 | `l291_03.anm` | `L291_03.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#704 `L291.MOD` | 索引无同 stem 项 | l291_01.anm, l291_02.anm |
| 8 | `l291_04.anm` | `L291_04.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#704 `L291.MOD` | 索引无同 stem 项 | l291_01.anm, l291_02.anm |
| 9 | `l291_05.anm` | `L291_05.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#704 `L291.MOD` | 索引无同 stem 项 | l291_01.anm, l291_02.anm |
| 10 | `l291_06.anm` | `L291_06.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#704 `L291.MOD` | 索引无同 stem 项 | l291_01.anm, l291_02.anm |
| 11 | `l291_07.anm` | `L291_07.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#704 `L291.MOD` | 索引无同 stem 项 | l291_01.anm, l291_02.anm |
| 12 | `l631_03.anm` | `L631_03.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 13 | `l631_04.anm` | `L631_04.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 14 | `l631_05.anm` | `L631_05.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 15 | `l631_06.anm` | `L631_06.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 16 | `l631_07.anm` | `L631_07.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 17 | `l631_08.anm` | `L631_08.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 18 | `l631_11.anm` | `L631_11.anm`×1 | l<digits>_* | 1/1/1 | monster.pak#277 `L631.MOD` | 索引无同 stem 项 | l631_01.anm, l631_02.anm, l631_09.anm, l631_10.anm, l631_12.anm |
| 19 | `m311.anm` | `m311.anm`×5 | m311/w311 | 5/1/5 | Character.pak#3059 单 CHX 内 5 个模型（M_HAIR01.MOD, M_face01.MOD, M_Body01.MOD, M_hand01.MOD, M_shoes01.MOD） | 索引无同 stem 项 | — |
| 20 | `m_amki_v3_general_l.anm` | `m_amki_v3_general_L.ANM`×1 | m_* | 1/1/1 | Character.pak#3471 `m_amki_v3_general_L.MOD` | 同 stem `.chx` 存在（m_amki_v3_general_l.chx） | — |
| 21 | `m_amki_v3_general_r.anm` | `m_amki_v3_general_R.ANM`×1 | m_* | 1/1/1 | Character.pak#3472 `m_amki_v3_general_R.MOD` | 同 stem `.chx` 存在（m_amki_v3_general_r.chx） | — |
| 22 | `m_chang_v3_general.anm` | `m_chang_v3_general.ANM`×1 | m_* | 1/1/1 | Character.pak#3555 `m_chang_v3_general.MOD` | 同 stem `.chx` 存在（m_chang_v3_general.chx） | — |
| 23 | `m_do_v3_general.anm` | `m_do_v3_general.ANM`×1 | m_* | 1/1/1 | Character.pak#3622 `m_do_v3_general.MOD` | 同 stem `.chx` 存在（m_do_v3_general.chx） | — |
| 24 | `m_gum_v3_general.anm` | `m_gum_v3_general.ANM`×1 | m_* | 1/1/1 | Character.pak#3705 `m_gum_v3_general.MOD` | 同 stem `.chx` 存在（m_gum_v3_general.chx） | — |
| 25 | `m_gung_v3_general.anm` | `m_gung_v3_general.ANM`×1 | m_* | 1/1/1 | Character.pak#3728 `m_gung_v3_general.MOD` | 同 stem `.chx` 存在（m_gung_v3_general.chx） | — |
| 26 | `m_kwon_v3_general_l.anm` | `m_kwon_v3_general_L.ANM`×1 | m_* | 1/1/1 | Character.pak#3873 `m_kwon_v3_general_L.MOD` | 同 stem `.chx` 存在（m_kwon_v3_general_l.chx） | — |
| 27 | `m_kwon_v3_general_r.anm` | `m_kwon_v3_general_R.ANM`×1 | m_* | 1/1/1 | Character.pak#3874 `m_kwon_v3_general_R.MOD` | 同 stem `.chx` 存在（m_kwon_v3_general_r.chx） | — |
| 28 | `n001_03.anm` | `N001_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#303 `N001.MOD` | 索引无同 stem 项 | n001_01.anm, n001_02.anm |
| 29 | `n002_03.anm` | `N002_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#297 `N002.MOD` | 索引无同 stem 项 | n002_01.anm, n002_02.anm |
| 30 | `n004_03.anm` | `N004_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#284 `N004.MOD` | 索引无同 stem 项 | n004_01.anm, n004_02.anm |
| 31 | `n005_03.anm` | `N005_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#280 `N005.MOD` | 索引无同 stem 项 | n005_01.anm, n005_02.anm |
| 32 | `n006_03.anm` | `N006_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#274 `N006.MOD` | 索引无同 stem 项 | n006_01.anm, n006_02.anm |
| 33 | `n008_03.anm` | `N008_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#261 `N008.MOD` | 索引无同 stem 项 | n008_01.anm, n008_02.anm |
| 34 | `n009_02.anm` | `N009_02.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#254 `N009.MOD` | 索引无同 stem 项 | n009_01.anm |
| 35 | `n009_03.anm` | `N009_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#254 `N009.MOD` | 索引无同 stem 项 | n009_01.anm |
| 36 | `n011_03.anm` | `N011_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#240 `N011.MOD` | 索引无同 stem 项 | n011_01.anm, n011_02.anm |
| 37 | `n012_03.anm` | `N012_03.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#234 `N012.MOD` | 索引无同 stem 项 | n012_01.anm, n012_02.anm |
| 38 | `n026_01.anm` | `N026_01.anm`×1 | n<digits>_* | 1/1/1 | NPC.pak#180 `N026.MOD` | 索引无同 stem 项 | n026_1.anm |
| 39 | `p028_c_04.anm` | `P028_C_04.ANM`×2 | p<digits>_* | 2/2/2 | Pet.pak#92 `P028_C.MOD`；Pet.pak#94 `P028_B.MOD` | 索引无同 stem 项 | p028_c_01.anm, p028_c_02.anm, p028_c_03.anm, p028_c_09.anm |
| 40 | `w311.anm` | `w311.anm`×5 | m311/w311 | 5/1/5 | Character.pak#6194 单 CHX 内 5 个模型（W_HAIR01.MOD, W_face01.MOD, W_BODY01.MOD, W_hand01.MOD, W_shoes01.MOD） | 索引无同 stem 项 | — |
| 41 | `w_amki_v3_general_l.anm` | `w_amki_v3_general_L.ANM`×1 | w_* | 1/1/1 | Character.pak#6467 `w_amki_v3_general_L.MOD` | 同 stem `.chx` 存在（w_amki_v3_general_l.chx） | — |
| 42 | `w_amki_v3_general_r.anm` | `w_amki_v3_general_R.ANM`×1 | w_* | 1/1/1 | Character.pak#6468 `w_amki_v3_general_R.MOD` | 同 stem `.chx` 存在（w_amki_v3_general_r.chx） | — |
| 43 | `w_chang_v3_general.anm` | `w_chang_v3_general.ANM`×1 | w_* | 1/1/1 | Character.pak#6555 `w_chang_v3_general.MOD` | 同 stem `.chx` 存在（w_chang_v3_general.chx） | — |
| 44 | `w_do_v3_general.anm` | `w_do_v3_general.ANM`×1 | w_* | 1/1/1 | Character.pak#6621 `w_do_v3_general.MOD` | 同 stem `.chx` 存在（w_do_v3_general.chx） | — |
| 45 | `w_gum_v3_general.anm` | `w_gum_v3_general.ANM`×1 | w_* | 1/1/1 | Character.pak#6707 `w_gum_v3_general.MOD` | 同 stem `.chx` 存在（w_gum_v3_general.chx） | — |
| 46 | `w_gung_v3_general.anm` | `w_gung_v3_general.ANM`×1 | w_* | 1/1/1 | Character.pak#6730 `w_gung_v3_general.MOD` | 同 stem `.chx` 存在（w_gung_v3_general.chx） | — |
| 47 | `w_kwon_v3_general_l.anm` | `w_kwon_v3_general_L.ANM`×1 | w_* | 1/1/1 | Character.pak#6892 `w_kwon_v3_general_L.MOD` | 同 stem `.chx` 存在（w_kwon_v3_general_l.chx） | — |
| 48 | `w_kwon_v3_general_r.anm` | `w_kwon_v3_general_R.ANM`×1 | w_* | 1/1/1 | Character.pak#6893 `w_kwon_v3_general_R.MOD` | 同 stem `.chx` 存在（w_kwon_v3_general_r.chx） | — |

## 5. 预注册假设、观察与判定汇总

| 假设 | 判定 | 依据 |
|---|---|---|
| H1 基线闭合复现 | **hypothesis_only** | 文件/model/token/distinct/resolved/missing/regex 全部符合；但预注册 issues=0 不成立：88 个 `.chx` 各 1 条声明数量不一致 issue（87 model_count_mismatch + 1 motions_count_mismatch）。 |
| H2 48 缺失可追溯 | **verified** | 48/48 有权威解析来源；57 occurrence、34 CHX、42 model、4 PAK；48 个 token 原始写法各一种；缺失集合与 LXJ-677 相等。 |
| H3 只读分类完备 | **verified** | 词法族计数与预注册完全一致、未分类 0、覆盖 48/48、互斥桶计数合计 48；incidence/索引关系/数字前缀兄弟逐项记录。 |

## 6. 复现命令与期望输出

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj680_missing_refs.py
```

实际关键输出（exit 0）：

```text
CHX_BASELINE: files=1207 parse_errors=0 issues=88 models=1416 tokens=22020 distinct=3722
CHX_REGEX: tokens=22020 distinct=3722 missing=48 same_set=True
MISSING: distinct=48 occurrences=57 sources_chx=34 sources_pak=4 models=42
REGEX_EQUAL: True
CLASS_COVERED: 48/48
FAMILIES: {'ef_*': 1, 'l<digits>_*': 17, 'm311/w311': 2, 'm_*': 8, 'n<digits>_*': 11, 'p<digits>_*': 1, 'w_*': 8} expected_match=True
H1_VERDICT: hypothesis_only
H2_VERDICT: verified
H3_VERDICT: verified
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

第二路径对照：

```powershell
py Saved\scratch\lxj680_crosscheck.py
# 期望：
# LXJ677_BASELINE: 48 LXJ680_MISSING: 48
# MISSING_SET_EQUAL: True
# RESULT: PASS
```

明细查询（只读元数据）：`py Saved\scratch\lxj680_inspect.py`（48 行分类及来源 occurrence；完整 occurrence_details 在 `Saved/scratch/lxj680_missing_refs_result.json`）。

## 7. 覆盖范围与盲区

- **覆盖**：全部 1,207 个 `.chx` 的只读读取/哈希校验、权威列表解析与独立 regex 复扫；48 个缺失 token 的全部 57 条 occurrence 来源上下文（CHX/model/顺序/raw token）；词法族、incidence、源 PAK/CHX、索引同 stem 其他扩展名、同词法族现有 `.anm` 数、同数字前缀邻居的只读分类。
- **盲区**：
  - 只证明静态字符串引用与当前固定索引的匹配/形态关系；不证明运行时加载/回退/报错，不证明 `.anm` 缺失由删除、改名、漏打包或其他原因造成，不查外部来源/其他客户端版本。
  - H1 的 88 条声明数不一致如实保留，不修正 `.chx`、不改期望；仅说明 token 解析闭合仍复现，不推断声明冲突的运行时影响。
  - 不解析 `.mod`/`.mtl` 语义；不进行 21 组同名 basename 的逐组详情（LXJ-681）；不写盘解包/不批量提取。
  - 未修改研究区与 `Docs/blockers.md`；`BLK-001` 仍待 owner 定口径、`BLK-002` 保持 open 不修。
- **下一步**：按 owner 范围进入 LXJ-681（21 组同名 basename 只读分类）；本卡完成后停止。

## 8. 交付物

- 任务卡：`Docs/tasks/LXJ-680-chx-missing-anm-refs.md`
- 本报告：`Docs/recon/chx-missing-anm-refs.md`
- 复现脚本（不入库）：`Saved/scratch/lxj680_missing_refs.py`、`Saved/scratch/lxj680_inspect.py`、`Saved/scratch/lxj680_crosscheck.py`、`Saved/scratch/lxj680_make_table.py`
- 有界元数据（不入库）：`Saved/scratch/lxj680_missing_refs_result.json`、`lxj680_missing_refs_summary.md`、`lxj680_table.md`
