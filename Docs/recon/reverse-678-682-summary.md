# LXJ-678–682 只读逆向汇总与边界收口

> 状态：`done`；性质：**只读静态汇总**；冻结基线提交：`449a7363`。
> 范围：固定索引 17,752 条的客户端动画/模型引用四卡（LXJ-678–681）与边界收口（LXJ-682）。不写盘解包、不批量提取、不运行游戏/编辑器、不修改研究区；`BLK-001`/`BLK-002` 保持 open、不修。

## 1. 收口结论

- **共 4 张卡、12 个预注册假设：10 个 `verified`，2 个 `hypothesis_only`，0 个 `blocked`。** 两处未闭合点如实保留：LXJ-678 H2（全量头部常量/无符号帧边界假设不成立）与 LXJ-680 H1（88 条 CHX 声明数量不一致）。
- **全量 `.anm` 块链闭合**：4,053/4,053 个文件、236,993 块、四轨关键帧记录 10,640,560 条；marker、块大小、截断/尾随、读取错误均为 0。边界检查仅 `Pet.pak#23 p_tigerbaby_07.anm` 100% 集中在 3,496 条记录上，其 `first=0xFFFFFFFF` 的语义仍未查明。
- **零关键帧全集**：8 个文件（含 `Effect.pak#473 fog_test2.anm`）、27 个空块、0 条关键帧记录；全部通过空块布局与头部一致性核对，不是单一结构类。
- **`.chx` 的 48 个缺失 `.anm` 引用**：48/48 已追溯并完成互斥词法分类；57 次 occurrence、34 个源 CHX、42 个 model、4 个源 PAK。88 条声明数量不一致保持原样、未修正。
- **21 组同名 `.anm` basename**：43 个成员全部只读校验通过；5 组 SHA 全同、15 组全异、1 组混合（`titan_portal.anm`）；18 组被引用、3 组未被引用。
- **本卡只做汇总与边界收口**：不新增载荷解析，不把静态结构/SHA/名字关系提升为运行时语义，不进入批量提取。

## 2. 基线与证据口径

- 固定索引：`17,752` 条；`.anm` `4,053` 条（payload 合计 `448,418,500 B`）；`.chx` `1,207` 条；只读打开研究区 `client\*.pak`（7 个 PAK）。
- 四张报告分别记录主路径与会话内存读取、SHA-256 校验及独立第二路径复核（解析器/PAK 重扫/正则/直读）。四张只读产物均有 `read_only_payload_files_written: 0`。
- 本卡的机器核对只读取 `Saved/scratch/lxj678_scan_result.json`、`lxj679_zero_result.json`、`lxj680_missing_refs_result.json`、`lxj681_duplicates_result.json` 与本文，不读取/不重新解析任何 payload；脚本 `Saved/scratch/lxj682_consolidate.py`。
- 数值来自前四卡已生成的只读元数据；本卡通过跨卡基线、身份集、判定与 `git` 边界状态复核其一致性。**覆盖的是既有静态结论的一致性，不覆盖运行时行为。**

## 3. 四卡判定矩阵

| 卡 | 唯一问题 | H1 | H2 | H3 | 汇总口径 |
|---|---|---|---|---|---|
| LXJ-678 | 全量 `.anm` 块链与关键帧边界 | `verified` | `hypothesis_only` | `verified` | 4,053 文件 / 236,993 块 / 10,640,560 帧记录；86 个头部常量变体、`Pet.pak#23` 3,496 条 u32 越界 |
| LXJ-679 | 8 个零关键帧 `.anm` | `verified` | `verified` | `verified` | 8 文件 / 27 空块 / 0 帧记录；单块 2、多块 6；last=0 2、last>0 6 |
| LXJ-680 | `.chx` 的 48 个缺失 `.anm` 引用 | `hypothesis_only` | `verified` | `verified` | 基线闭合；48/48 有来源；48/48 词法分类；88 条 issues 保留 |
| LXJ-681 | 21 组同名 basename | `verified` | `verified` | `verified` | 21 组 / 43 成员；5 全同 / 15 全异 / 1 混合；18 被引用 / 3 未引用 |

聚合：`verified=10`、`hypothesis_only=2`、`blocked=0`。两张 `hypothesis_only` 是预注册条件被数据证伪或未成立，不是解析失败；其可闭合部分仍按各自报告记录，不提升等级。

## 4. LXJ-678：全量 `.anm` 块链与关键帧边界

- **H1（块链闭合）= verified**：`4,053/4,053` 文件通过外层 160 B 头、`0xF000` 块链、152 B 块头、各轨数据、块数/大小/精确 EOF；`marker_bad=0`、`size_mismatch=0`、`trailing=0`、`truncated=0`、`read_errors=0`。第二解析器独立复核：4,053 文件、236,993 块、10,640,560 帧记录、0 错误，`CROSSCHECK_RESULT: PASS`。
- **H2（全量头部常量 + u32 帧边界）= hypothesis_only**：`version=1`、`ticks=160`、`speed=30` 全量成立；但 `first` 分布为 `0:3988, 1:64, 4294967295:1`，`key_step` 为 `1:4032, 2:15, 3:2, 5:4`，共 **86** 个文件不满足预注册常量（64 + 1 + 15 + 2 + 4；两组无交叠）。
- 帧值范围 `0..9999`；四轨记录：position `2,455,338`、rotation `5,890,336`、scale `1,598,660`、animated `696,226`，合计 `10,640,560`。按预注册无符号 `[first,last]`，`out_of_range=3,496` 全在 `Pet.pak#23 p_tigerbaby_07.anm`（45 块；position 1,064 + rotation 2,432；帧值 `0..74`，`first=0xFFFFFFFF,last=74`）；其余 4,052 个文件越界 0。
- **事后解释仅作观察，不改变判定**：若把 `first=0xFFFFFFFF` 解释为 `-1` 哨兵，帧值 `0..74` 落在 `[-1,74]`；该解释未经消费端/运行时证明，**不得写成已验证**，也不推断 `first=1` 与 `key_step=2/3/5` 的播放语义。
- **H3（零关键帧全集）= verified**：四轨记录总数为 0 的文件全集为 **8** 个，含 `Effect.pak#473 fog_test2.anm`；8/8 通过 H1 且 `last>=first`。

## 5. LXJ-679：8 个零关键帧 `.anm`

- 冻结集 8/8 只读读取/SHA 校验通过；全部外层头 `version=1,ticks=160,first=0,speed=30,key_step=1`，`header_name=Unnamed M`；共 **27 块**、四轨记录 **0**。
- **H1（空块布局）= verified**：8/8 文件、27/27 块均 `marker=0xF000`、四轨计数 0、声明 size=观测 size=152；文件长度均为 `160 + 160×object_num`（payload `320/480/640/960/1760 B`），精确 EOF。`index=0` 与 `motion_flag=0` 为 27/27；块名全部非空且文件内唯一。
- **H2（头部一致）= verified**：8/8 符合上述常量；`last` 取值 `{0×2,1×1,19×3,79×1,99×1}`；pointer 原值只记录，不解释为地址/偏移。
- **H3（结构分类）= verified**：单块 2（`fog_test2.anm`、`209_gate_idle.anm`）/多块 6；`last=0` 2（`209_gate_idle.anm`、`209_campa_daed.anm`）/正 `last` 6；分布非单一结构类。
- 描述性观察：`NPC.pak#178 n026_1.anm` 与 `monster.pak#3162 boss001_bomul1.anm` 是不同 basename、不同 PAK 但同为 640 B、相同 payload SHA-256（`0779d75a…e09950`）的一对；不改变结构分类，也不推断运行时用途或“为何无关键帧”。

## 6. LXJ-680：`.chx` 的 48 个缺失 `.anm` 引用

- **H1（基线闭合复现）= hypothesis_only（仅因 issues）**：1,207 `.chx`、0 解析异常、1,416 models；motion token 22,020、distinct 3,722、resolved 3,674、missing **48**；独立 regex 得到同一 distinct 集（`sets_equal=True`）。但权威 `parse_chx_chr` 报告 **88** 条声明数量不一致：87 条 `model_count_mismatch`（85 条 declared 1/parsed 3；2 条 declared 5/parsed 6：Titan#140/#141）+ 1 条 `motions_count_mismatch`（Effect#1610，declared 1/parsed 0）。不是解析异常，源数据未改；预注册 `issues=0` 未成立，保留真实判定。
- **H2（48 缺失来源追溯）= verified**：48/48 缺失 token 都有来源，共 **57** 次 occurrence、**34** 个 CHX、**42** 个 model、**4** 个源 PAK。按源 PAK：Character `27 occ / 19 token`、monster `17 / 17`、NPC `11 / 11`、Pet `2 / 1`。48 个 token 各只有一种 raw spelling；`m311`、`w311` 各 5 occurrence，`p028_c_04` 2 occurrence，其余 45 个各 1。
- **H3（只读分类完备）= verified**：词法族 `ef_*:1`、`l<digits>_*:17`、`m311/w311:2`、`w_*:8`、`m_*:8`、`n<digits>_*:11`、`p<digits>_*:1`，合计 48；索引关系：32 个同 stem 无索引项，16 个存在同 stem `.chx`（且就是引用源自身），无同 stem `.mod`；29 个带数字后缀的 token 都有同数字前缀的现有 `.anm` 邻居。
- 仅证明静态字符串匹配/命名形态；**不证明缺失由删除、改名、漏打包或任何候选原因造成，不证明运行时加载/回退/报错**。

## 7. LXJ-681：21 组同名 basename

- **H1–H3 全 verified**：固定索引 4,053 `.anm`，按 basename `casefold` 得 21 组、43 成员（20 组×2 + 1 组×3）；43/43 成员只读读取/SHA-256 校验 0 错误。独立第二路径不读 ledger、重扫 7 PAK，重新发现同 21 组、复核 43 成员 SHA 与全量 CHX 引用上下文，`CROSSCHECK: PASS`。
- 21/21 组均跨 PAK，无组内同 PAK 重名；21/21 组组内原始文件名完全相同，不存在仅大小写差异。内容身份：**5 组 SHA 全同**（`item_sale.anm`、`l145_01.anm`、`cave_light_01.anm`、`cave_star_01.anm`、`cave_star_02.anm`，也正好是同 size 的 5 组）；**15 组全异**（`flower.anm`、6 个 `m_*+10`、`n017_01/02`、6 个 `w_*+10`）；**1 组混合** `titan_portal.anm`（Map#4157 与 NPC#33 同 846,480 B/SHA，monster#99 849,040 B/不同 SHA）。
- CHX 引用：**18 组被引用**，共 47 occurrence / 36 个不同 CHX / 38 个不同 model，引用源 PAK 为 Character、Effect、NPC、monster；**3 组未引用**：`cave_light_01.anm`、`cave_star_01.anm`、`cave_star_02.anm`。
- 名字层分类：**A** 未引用且成员 SHA 全同 = 3 组（0 occ）；**B** 被引用且成员 SHA 全同 = 2 组（`item_sale`、`l145_01`，5 occ）；**C** 被引用且存在多 SHA = 16 组（42 occ）。`5+42=47`。
- `m_do+10`/`w_do+10` 各 4 occ / 3 CHX / 4 model；`titan_portal` 9 occ / 2 CHX / 2 model。只看名字无法在同名成员间做成员级区分；**运行时 PAK 搜索顺序/最终选择、SHA 相同是否语义等价、重复成因均未证明**。

## 8. 跨卡一致性与口径隔离

- 固定基线一致：`entries=17,752`、`.anm=4,053` 在 LXJ-678/680/681 中相同；`chx_files=1,207`、`models=1,416`、`tokens=22,020`、`distinct=3,722`、`resolved=3,674`、`missing=48`、`issues=88` 在 LXJ-680/681 中相同；LXJ-678 的 8 个零关键帧身份集与 LXJ-679 冻结集逐项相同（其中跨 PAK 一对的 SHA 相同）。
- **两个问题不能互相抵扣**：`48 个缺失`是 `.chx` 名字引用在固定 `.anm` 索引中找不到对应项；`21 组同名`是索引中确实存在多个同名 `.anm` 条目。前者是“引用未解析”，后者是“名字重复且已存在”；均只做静态分类，不能据此推断谁替代谁、运行时选择/回退或损失原因。
- LXJ-680 与 LXJ-681 使用的是同一个固定 `.chx` 解析基线；88 条声明数量不一致是两卡共同已知事实，未在本轮修正、删除、重判或掩盖。LXJ-681 仍以解析出的 motion references 做引用分类，并用独立 regex distinct 集核对 token 集一致。

## 9. 边界台账（收口后仍 open，不修）

| 项目 | 当前状态 | 已证明到哪 | 仍不能推出 / 未决项 | 处置 |
|---|---|---|---|---|
| LXJ-678 H2 / `Pet.pak#23` | `hypothesis_only`（未决语义） | H1 块链闭合；u32 比较下 3,496 条越界均在该文件 | `first=0xFFFFFFFF` 是否 -1 哨兵；`-1` 解释仅事后观察 | 保留 open；不改判定、不修数据 |
| LXJ-680 H1 / `.chx` 声明数 | `hypothesis_only`（已知 88 issues） | 1,207 文件/1,416 models/token 集合同 LXJ-677 闭合 | 声明数量不一致的运行时影响/成因 | 保留 88 issues；不改 `.chx`、不改期望 |
| 零关键帧“为何为空” | 未知（只完成结构分类） | 27 块均为空块、size=152、精确 EOF | 来源/生成原因、是否应播放、`last`/pointer 语义 | 不外推、不改文件 |
| 跨 PAK 同 SHA 对 `n026_1` / `boss001_bomul1` | 描述性观察 | 640 B payload SHA-256 相同、3 块结构同 | SHA 相同不等于运行时等价；用途未知 | 仅登记，不据此合并资产 |
| 48 个缺失引用原因 | 未决 | 48/48 来源、词法族、索引关系与邻名已分类 | 删除/改名/漏打包等成因、运行时回退/报错 | 不猜成因、不补文件、不提取 |
| 21 组同名选择与语义 | 未决 | 21 组/43 成员 SHA、跨 PAK、引用上下文与 occurrence 已分类 | 运行时选哪个成员、是否可见/可听差异、重复成因 | 不推断 PAK 顺序或运行时行为 |
| `BLK-001` | **open，未修** | manifest 期望哈希/EOL 口径待 owner 决策 | 不属本卡修复范围 | `Docs/blockers.md` 未改动 |
| `BLK-002` | **open，未修** | `.mod` 全量 H5 权重和长尾例外已记录 | 未修、未收口为已解决 | `Docs/blockers.md` 未改动 |
| 批量提取/写盘解包 | 未进入 | 四卡 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；研究区 clean | 本卡同样不提取、不写 payload | 范围外禁止 |

## 10. 复现命令与交付物

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj682_consolidate.py
# 期望关键行（exit 0）：
# BASELINE: entries=17752 anm=4053 chx=1207
# LXJ678: H1=verified H2=hypothesis_only H3=verified files=4053 blocks=236993 frames=10640560 zero_files=8 header_fail=86 bounds_fail=3496 payload_writes=0
# LXJ679: H1=verified H2=verified H3=verified files=8 blocks=27 frames=0 empty_ok=8 payload_writes=0
# LXJ680: H1=hypothesis_only H2=verified H3=verified missing=48 occurrences=57 source_chx=34 models=42 paks=4 issues=88 payload_writes=0
# LXJ681: H1=verified H2=verified H3=verified groups=21 members=43 identical=5 distinct=15 mixed=1 referenced=18 unreferenced=3 occurrences=47 payload_writes=0
# VERDICTS: verified=10 hypothesis_only=2 blocked=0
# BOUNDARY: BLK-001=open-unchanged BLK-002=open-unchanged RESEARCH_CLEAN=True
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
# VERDICT: PASS
```

- 前四卡原始报告：`Docs/recon/anm-full-structure-scan.md`、`Docs/recon/anm-zero-keyframe-files.md`、`Docs/recon/chx-missing-anm-refs.md`、`Docs/recon/anm-duplicate-basenames.md`。
- 本卡报告：`Docs/recon/reverse-678-682-summary.md`；任务卡：`Docs/tasks/LXJ-682-recon-summary-boundary.md`；确认脚本（不入库）：`Saved/scratch/lxj682_consolidate.py`；交接：`Docs/NEXT-SESSION.md` 第 726 节 / `Docs/workflow/current.json`。
- 本卡只读边界：不写 payload、不批量提取、不运行游戏/编辑器、不修改研究区、不修改 `Docs/blockers.md`；`BLK-001`/`BLK-002` 保持 open。
