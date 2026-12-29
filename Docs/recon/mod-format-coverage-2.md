# LXJ-673：`.mod` version=1 / physique>0 覆盖加厚（只读）

- 任务：LXJ-673（`.mod` version=1 与 physique>0 覆盖加厚 / `mod-format-coverage-2`）
- 日期：2026-12-29
- 范围：固定来源研究区客户端的全部 5,107 个 `.mod`（PAK 索引共 17,752 条）；只读、载荷仅在内存中读取；**未写盘解包、未批量提取、未修改研究区、未运行游戏**；本卡不进入 `.anm`。
- 输入索引台账：`C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl`；客户端只读目录：`C:\Users\tk\Desktop\moxiang-study\client`。
- 本卡脚本（全部只在 `Saved/scratch/` 写有界元数据 JSON / 文本，不写载荷字节）：
  - `Saved/scratch/lxj673_scan_select.py`：全量重扫 + 预注册选样冻结；
  - `Saved/scratch/lxj673_verify.py`：独立解析器验证（不 import 研究区解析器）；
  - `Saved/scratch/lxj673_exercise_counts.py`：按假设统计 exercised/pass 样本数。
- 任务卡：`Docs/tasks/LXJ-673-mod-coverage-2.md`；前置：`Docs/recon/mod-format-coverage.md`、`Docs/recon/mod-format-validation.md`。

## 1. 结论（先看）

1. **全量复核通过**：17,752 条索引中的 5,107 个 `.mod` 全部可读；记录头/名/偏移/大小/载荷 SHA-256 与索引台账一致，扫描错误 **0**；version=1 **2,680**、version=2 **2,427**；`physique>0` 的 `.mod` **1,876**。研究区 4AD 的 MOD 总量逐项一致：对象 175,492、材质 24,817、顶点 2,253,434、面 2,409,344、physique 顶点记录 1,137,164、physique 骨记录 1,052,323；`RESEARCH_CLAIMS_MATCH: True`。
2. **version=1 覆盖加厚**：按预注册规则冻结 **12 个** v1 样本（11 个新样本 + 1 个按规则回退复用的 LXJ-672 样本 `jansang.mod`；具体层与回退原因见 §3）；其中 3 个 v1 样本含 physique mesh（共 3 个 v1 physique mesh），2 个 v1 样本含 light 对象。**H1–H6 在该类别全部 `verified`**；没有出现需要标 `hypothesis_only` 或 `blocked` 的样本。
3. **physique>0 覆盖加厚**：从全量 1,876 个含 physique 的 `.mod` 中冻结 **15 个文件**（v1 7 个 + v2 8 个；层选 10 + 分位补 5），共 **28 个 physique mesh**（要求 ≥10，满足）。**H1–H6 在该类别全部 `verified`**。
4. **独立验证**：去重后的联合样本 **25 个文件**（v1 17 个 + v2 8 个）；H1/H2 **25/25**、H3 **24/24** 个含 mesh 文件（**1,172 个 mesh**）、H4 **8/8** 个 v1 含 physique 文件（8 个 v1 physique mesh、4,531 条骨记录）、H5 **16/16** 个含 physique 文件（**29 个 physique mesh**、17,443 条顶点 strip、18,043 条骨记录）、H6 **18/18** 个含非 mesh 文件（**553 个非 mesh 对象**）。联合汇总的 `blocked=0`，`hypothesis_only` 无。
5. **v1 与 v2 的布局差异**：实测唯一差异是 H4 预注册的 **骨记录 stride：v1=32 字节、v2=44 字节**（`verified`）。按 44 字节读取 v1 会每条多 12 字节，8 个 v1 含 physique 文件共多 54,372 字节并越过声明帧尾。材质块（marker `0x00F00000`、size 1444、块长 1452）、对象 base（扣除 child indices 后 324）、mesh header 48、mesh 尾块判定字段与尾块种类在本次样本中未见版本差异；`unexpected={}`、`downgraded_hypotheses=[]`。
6. **只读边界**：`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；研究区未改；BLK-001 仍 open，本卡不修。plane 分支在全量 27,630 个 mesh 中为 0（LXJ-672 已记“样本不存在”），本卡 25 个样本的 `mesh_flag` 低 nibble 也全为 0，未对 plane 做猜测。

## 2. 全量索引覆盖（本次只读深扫）

| 项 | 值 |
| --- | ---: |
| PAK 索引总条目 | 17,752 |
| `.mod` 条目 | 5,107 |
| `.mod` 载荷字节合计 | 274,669,124 |
| 实际深扫 / 记录与载荷校验可读 | 5,107 / 5,107 |
| 扫描错误 | 0 |
| version=1 / version=2 | 2,680 / 2,427 |
| `physique>0` 的 `.mod`（pv>0 或 pb>0） | 1,876 |
| 全量 physique mesh 实例数 | 3,281 |
| 含任意非 mesh 对象的 `.mod` | 2,015 |
| 含 bone / light / camera / camera_target 的 `.mod` | 2,008 / 5 / 8 / 8 |
| 对象实例：mesh / bone / light / camera / camera_target | 27,630 / 147,825 / 21 / 8 / 8 |
| 材质数 / 对象总数 | 24,817 / 175,492 |
| mesh 顶点数 / 面数 | 2,253,434 / 2,409,344 |
| physique 顶点记录 / 骨记录 | 1,137,164 / 1,052,323 |
| plane 分支 mesh 数 / 含 plane 的 `.mod` 数 | 0 / 0 |

- 扫描脚本逐条重读 PAK 记录头（`<4I`：record_size、payload_size、name_len、record_offset）、保留字节、名称原始字节、名称终止符、payload 偏移、payload 大小与 payload SHA-256，全部与 `pak-entries.jsonl` 一致后才计入可读。
- 全量对象类型、材质、顶点、面、physique 计数与研究区 4AD 声明逐项一致；本卡只将研究区数值作为对照，未运行其解析器来替代独立验证。

## 3. 冻结样本（全量扫描后、验证前写定）

选样规则在任务卡中预注册；本卡未在验证后替换样本。`lx673_scan_select.py` 排除 LXJ-672 已用的 7 个 identity，仅在无新候选时按规则回退复用（下表标注“reuse”）。两类样本允许重叠。

### 3.1 `version=1` 样本（12 个文件）

| identity | v | bytes | mats | objects | types | verts/faces | physique meshes | pv/pb | 选择依据 |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `Map.pak#1150:58event_flag01.mod` | 1 | 9,510 | 3 | 6 | bone:4, mesh:2 | 32/27 | 1 | 12/18 | v1 physique>0 + non-mesh |
| `Map.pak#1632:flag_younmu02.mod` | 1 | 9,510 | 3 | 6 | bone:4, mesh:2 | 32/27 | 1 | 12/18 | v1 physique>0 |
| `Character.pak#2579:cave_02.mod` | 1 | 1,549,834 | 569 | 553 | light:3, mesh:550 | 12,711/11,195 | 0 | 0/0 | v1 contains light |
| `Character.pak#2173:25070_lod0.mod` | 1 | 3,948 | 2 | 1 | mesh:1 | 14/20 | 0 | 0/0 | v1 material_num>=2 |
| `Character.pak#2776:jansang.mod` | 1 | 28 | 0 | 0 | 无对象 | 0/0 | 0 | 0/0 | v1 material_num==0（reuse LXJ-672；无新候选） |
| `Effect.pak#1242:eff_ex_finish_01_b.mod` | 1 | 1,992 | 1 | 1 | mesh:1 | 4/2 | 0 | 0/0 | v1 mesh-only |
| `Effect.pak#1445:eff_boss01_attack05_fire.mod` | 1 | 1,992 | 1 | 1 | mesh:1 | 4/2 | 0 | 0/0 | v1 fresh 分位 0% |
| `Character.pak#4978:w11120_lod2.mod` | 1 | 6,252 | 1 | 1 | mesh:1 | 103/176 | 0 | 0/0 | v1 fresh 分位 25% |
| `Map.pak#1793:jinsi_lamp_01.mod` | 1 | 10,304 | 3 | 2 | mesh:2 | 136/58 | 0 | 0/0 | v1 fresh 分位 50% |
| `monster.pak#18:l833_lod1.mod` | 1 | 71,235 | 3 | 46 | bone:44, mesh:2 | 537/554 | 1 | 499/498 | v1 fresh 分位 75% |
| `Character.pak#2575:cave_01.mod` | 1 | 1,636,898 | 583 | 564 | light:3, mesh:561 | 14,355/11,871 | 0 | 0/0 | v1 fresh 分位 100% |
| `Effect.pak#1545:effc014.mod` | 1 | 1,992 | 1 | 1 | mesh:1 | 4/2 | 0 | 0/0 | v1 size/identity 补足 |

选样记录的两条空层（没有符合的新样本）：`v1 contains camera/camera_target: no candidate`、`v1 bone-only (no mesh): no candidate`。`v1 material_num==0` 层无新的未用候选，按卡规则回退复用 `jansang.mod` 并记录；其余 11 个为未在 LXJ-672 出现的新样本。

### 3.2 `physique>0` 样本（15 个文件 / 28 个 physique mesh）

| identity | v | bytes | mats | objects | types | verts/faces | physique meshes | pv/pb | 选择依据 |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `Map.pak#1150:58event_flag01.mod` | 1 | 9,510 | 3 | 6 | bone:4, mesh:2 | 32/27 | 1 | 12/18 | v1 physique>0 |
| `Map.pak#1840:jp03_dir.mod` | 2 | 10,772 | 2 | 5 | bone:2, mesh:3 | 92/44 | 2 | 72/36 | v2 physique>0 |
| `Map.pak#1632:flag_younmu02.mod` | 1 | 9,510 | 3 | 6 | bone:4, mesh:2 | 32/27 | 1 | 12/18 | v1 physique>0 + non-mesh |
| `Map.pak#1843:jp03_dus.mod` | 2 | 10,772 | 2 | 5 | bone:2, mesh:3 | 92/44 | 2 | 72/36 | v2 physique>0 + non-mesh |
| `NPC.pak#121:n069.mod` | 1 | 208,045 | 3 | 84 | bone:82, mesh:2 | 1,071/1,406 | 1 | 1,025/3,269 | v1 physique max pb |
| `Character.pak#827:m_costume_body_mh_004.mod` | 2 | 820,400 | 1 | 97 | bone:96, mesh:1 | 9,702/13,761 | 1 | 9,702/7,014 | v2 physique max pb |
| `NPC.pak#313:map60_tablet.mod` | 1 | 11,563 | 3 | 7 | bone:5, mesh:2 | 49/47 | 1 | 25/40 | v1 physique pv>0 and pb>0 |
| `Map.pak#420:107_crow.mod` | 2 | 13,038 | 1 | 9 | bone:8, mesh:1 | 78/82 | 1 | 78/65 | v2 physique pv>0 and pb>0 |
| `NPC.pak#314:map40_tablet.mod` | 1 | 11,563 | 3 | 7 | bone:5, mesh:2 | 49/47 | 1 | 25/40 | v1 physique smallest |
| `Map.pak#1846:jp03_rhks.mod` | 2 | 13,232 | 4 | 8 | bone:4, mesh:4 | 56/30 | 2 | 20/24 | v2 physique smallest |
| `NPC.pak#315:map20_tablet.mod` | 1 | 11,563 | 3 | 7 | bone:5, mesh:2 | 49/47 | 1 | 25/40 | physique fresh 分位 0% |
| `Character.pak#3504:m_bobu_kwon.mod` | 2 | 71,896 | 1 | 98 | bone:96, mesh:2 | 152/212 | 2 | 152/112 | physique fresh 分位 25% |
| `monster.pak#2570:l032.mod` | 1 | 87,599 | 6 | 34 | bone:32, mesh:2 | 855/1,195 | 1 | 773/608 | physique fresh 分位 50% |
| `Titan.pak#105:t_v1_a_lod2.mod` | 2 | 118,124 | 1 | 80 | bone:72, mesh:8 | 840/1,158 | 8 | 840/717 | physique fresh 分位 75% |
| `monster.pak#983:l184.mod` | 2 | 514,667 | 7 | 102 | bone:86, mesh:16 | 4,858/4,664 | 3 | 4,111/5,508 | physique fresh 分位 100% |

- physique 层无可选新样本的两层：`v1 physique + material_num==0`、`v2 physique + material_num==0`；均已记录，不影响 28 个 physique mesh 覆盖。
- 联合去重：25 个文件 = `version1` 12 个 + `physique` 15 个 − 重叠 2 个（`58event_flag01.mod`、`flag_younmu02.mod`）；另外 `version1` 独有的 `l833_lod1.mod` 也含 physique mesh，因此联合含 physique 文件为 16 个、physique mesh 共 29 个（`version1` 类别 3 个 + `physique` 类别 28 个 − 重叠 2 个）。

## 4. H1–H6 假设、预测、观察与判定

> 判定只用 `verified` / `hypothesis_only` / `blocked` 三档；无结构可测只记 `n/a`，不用于替代假设判定。样本全部可读、可解析，本卡没有 `blocked` 样本；未出现与 v2 不同的未预注册布局，故没有 `hypothesis_only`。

| 假设 | 预测（摘要） | exercised / pass | 判定 |
| --- | --- | --- | --- |
| H1 头部与材质块 | 28B 头；`material_num` 个 marker `0x00F00000` + size 1444（块长 1452）；首对象位于 `28+1452×material_num`，marker 已知 | 25 / 25 文件 | **verified** |
| H2 对象帧与 EOF | 每帧 `marker,size` 走 `object_num` 帧；帧内解析长度=声明 size；末帧精确到 EOF | 25 / 25 文件（1,725 帧） | **verified** |
| H3 mesh 尺寸公式 | header 48B + 顶点/UV/额外数据 + face groups + physique 头 12B + `5×pv + stride×pb` + 尾块；尾块由 flag 决定 | 24 / 24 个含 mesh 文件（1,172 mesh） | **verified** |
| H4 v1 骨 stride=32 | v1 physique 骨记录 32B，与 v2 的 44B 不同；按 44 读取会错位 | 8 / 8 个 v1 含 physique 文件（8 个 v1 physique mesh、4,531 条骨记录） | **verified** |
| H5 physique 绑定/权重 | `<BI>`（boneCount,firstBone）合法；`<If>`（pBone,weight），weight ∈ [0,1] 且非空 strip 和 1±0.001；pBone 指向 bone 对象 | 16 / 16 个含 physique 文件（29 mesh、17,443 strip、18,043 骨记录） | **verified** |
| H6 非 mesh 固定尾长 | light 24、camera 4、camera_target 4、bone 264；尾后精确到声明帧尾 | 18 / 18 个含非 mesh 文件（553 个对象：bone 547、light 6） | **verified** |

### 4.1 H1 — 头部与材质块：verified（25/25）

**预测**：文件头 28 字节（7×u32：version、object_num、material_num、max_mesh、max_light、max_camera、max_bone）；随后恰好 `material_num` 个材质块，每个为 marker `0x00F00000` + size `1444`（块长 1,452）；`object_num>0` 时首对象从 `28 + 1452×material_num` 开始且 marker 在已知集合；`material_num=0` 时对象偏移为 28。

**观察**：25 个文件的材质块 marker/size 全部精确为 `0x00F00000` / 1444；首对象偏移与预测相等；`jansang.mod`（material_num=0, object_num=0）解析结束于 28 = 文件长度；其余 24 个文件的首个 object marker 均属于 `{0xF1000000, 0xF2000000, 0xF3000000, 0xF4000000, 0xF5000000}`。对全量 5,107 个 `.mod` 的同规则结构扫描也未触发任何材质越界/不匹配错误。

**判定**：`verified`（25/25 样本；材质块、首对象偏移和 0 材质边界均通过）。

### 4.2 H2 — 对象帧数与 EOF：verified（25/25）

**预测**：从首对象偏移起，每帧由 `marker,size` 定界，按内部结构走完 `object_num` 帧；每帧解析结束位置等于声明帧尾；全部走完后位置等于文件字节长度，无尾随字节。

**观察**：25 个样本逐帧解析长度与声明 size 全部一致；帧数总和 = `object_num` 总和 = **1,725**（1,172 个 mesh 对象 + 553 个非 mesh 对象）；24 个非空文件的解析末位均等于各自 `file_size`，`jansang.mod` 解析末位 28 = 文件长度；0 个尾随字节、0 个错误。独立验证脚本同时核对记录边界与载荷 SHA-256，`all_record_checksum_ok=true`。

**判定**：`verified`（25/25）。

### 4.3 H3 — mesh 尺寸公式与尾块：verified（24/24 个含 mesh 文件，1,172/1,172 个 mesh）

**预测**（按版本只改变 H4 的 stride）：mesh 帧在对象 base 之后开始，长度为 48B mesh 头 + `12×vertex_count + 8×tex_count + 4×ext_count` + 每个 face group 的 `28 + 6×faces + 8×h5 + 8×h6` + physique 头 12B + （若 pv>0）`5×pv + stride×pb` + 尾块；尾块规则为 `(flag & 0xF)==3` → `12+100×plane_count`、否则 `(flag & 0xF0)!=0x30` → `12×vertex_count`、否则 0。

**观察**：24 个含 mesh 文件共 **1,172 个 mesh**，全部解析到声明帧尾；合计 **45,875 个顶点、46,671 个面**；`jansang.mod` 无 mesh（n/a，不影响 H3 在其余 24 个文件的验证）。样本中网格尾块种类只有 `none` 与 `vertex_normals`，两版均出现；`mesh_flag` 低 nibble 观察值均为 0（无 plane 分支），高 nibble 观察值均为 `{0,16,48}`。没有触发 `(flag&0xF)==3` 的样本；全量 27,630 个 mesh 的 plane 分支仍为 0，本卡不对 plane 做布局推断。

**判定**：`verified`（24/24 个含 mesh 文件、1,172/1,172 个 mesh；尾块仅 two 种在样本中出现，plane 仍无样本）。

### 4.4 H4 — v1 骨 stride=32：verified（8/8 个 v1 含 physique 文件）

**预测**：`version=1` 的 physique 骨记录每条 32 字节；`version=2` 为 44 字节；若对 v1 误用 44 字节，每条会多读 12 字节并导致帧尾错位。

**观察**：联合样本中 `version=1` 且含 physique 的文件 **8 个**（`58event_flag01.mod`、`flag_younmu02.mod`、`l833_lod1.mod`、`n069.mod`、`map60_tablet.mod`、`map40_tablet.mod`、`map20_tablet.mod`、`l032.mod`），共 **8 个 v1 physique mesh、4,531 条 v1 骨记录**；按 32B stride 全部精确对齐帧尾。同一脚本按 44B 试算得到 **+54,372 字节**（12×4,531）的末端偏移差，全部越出声明帧尾，因此 v1=32 得到实际验证而不是仅靠“能跑”。所有 v2 含 physique 样本（8 个文件）的观察 stride 为 44。

**判定**：`verified`（H4 预注册差异；8/8 个 v1 文件、4,531 条记录）。

### 4.5 H5 — physique 绑定与权重：verified（16/16 个含 physique 文件，29 个 mesh）

**预测**：physique mesh 内 `pv` 条顶点记录为 `<BI>`（boneCount、firstBone），`firstBone + boneCount <= pb`；`pb` 条骨记录前 8 字节为 `<If>`（pBone、weight），weight 有限且 ∈ [0,1]，非空 strip 的权重和满足 1±0.001；每个 pBone 能在该文件对象 index 表中解析到 bone 对象。

**观察**：16 个文件（15 个 physique 类样本 + `l833_lod1.mod`）共 **29 个 physique mesh**、**17,443 条顶点 strip**、**18,043 条骨记录**。`all_nonempty_strips=17,443`、`all_empty_strips=0`；`all_vertex_bind_issues=0`；`all_weight_range_issues=0`；`all_weight_sum_issues=0`；`all_binding_refs=18,043`、`all_binding_failures=0`。每个 physique mesh 的 `pv`、`pb` 均被独立解析器从对象字段读取，没有用 LXJ-672 的样本结果代替。

**判定**：`verified`（16/16 个文件、29/29 个 physique mesh；仅覆盖本卡冻结样本，不是全量 5,107 个 `.mod` 的 H5 验证）。

### 4.6 H6 — 非 mesh 固定尾长：verified（18/18 个含非 mesh 文件）

**预测**：非 mesh 对象在对象 base 后的固定尾长为：light 24、camera 4、camera_target 4、bone 264；尾后精确到声明帧尾。

**观察**：联合样本中有非 mesh 对象的文件 **18 个**，非 mesh 对象总数 **553**：bone **547**、light **6**；没有出现 camera/camera_target 对象（属本卡样本覆盖情况，不推断其不存在）。所有非 mesh 帧均以对应尾长后精确对齐声明帧尾：bone 对象使用 264B，light 对象使用 24B。

**判定**：`verified`（18/18 个文件、553 个对象；camera/camera_target 在本次样本中未实测，历史 LXJ-672 样本曾覆盖）。

### 4.7 v1 vs v2 布局对照（只列实测字段）

| 字段 | v1 观察 | v2 观察 | 结论 |
| --- | --- | --- | --- |
| 文件头 | 28B | 28B | 无差异 |
| 材质 marker / size / 块长 | `0x00F00000` / 1444 / 1452 | 同左 | 无差异 |
| mesh header | 48B | 48B | 无差异 |
| 对象 base（扣除 child indices） | 324B | 324B | 无差异；含 child 的完整 index 数据部分随对象 child 数变化，不是版本差异 |
| bone stride（pb>0） | **32B** | **44B** | **H4 预注册差异，verified** |
| mesh_flag 低 nibble | [0] | [0] | 本卡样本无 plane 分支；不推断全量其他值 |
| mesh_flag 高 nibble | {0,16,48} | {0,16,48} | 样本中相同集合 |
| mesh 尾块种类 | {none, vertex_normals} | {none, vertex_normals} | 无版本差异 |
| 非 mesh 尾长 | bone 264、light 24 | bone 264（样本无 light） | 观察值符合 H6；light 的 v2 未在本卡样本出现 |
| 对象 marker 集合 | bone/light/mesh | bone/mesh | 样本对象类型不同，不是布局差异 |

独立验证脚本对版本差异的结构化输出：`registered.bone_stride` 为 v1 `[32]`、v2 `[44]`；`unexpected={}`；`downgraded_hypotheses=[]`。

## 5. 复现命令与期望输出

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj673_scan_select.py
# PAK_INDEX: entries=17752 mods=5107 payload_bytes=274669124
# SCAN: readable=5107/5107 errors=0
# VERSIONS: version1=2680 version2=2427
# PHYSIQUE_POSITIVE_MODS: 1876
# RESEARCH_CLAIMS_MATCH: True
# SELECTED version1: files=12 fresh=11 ...
# SELECTED physique: files=15 physique_meshes=28 fresh=15 ...
# SELECTED union_unique: 25
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj673_verify.py
# SAMPLES: union=25 blocked=0
# CATEGORY version1: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified samples=12 physique_meshes=3 blocked=0
# CATEGORY physique: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified samples=15 physique_meshes=28 blocked=0
# GLOBAL: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified samples=25 blocked=0
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj673_exercise_counts.py
# H1 exercised 25 pass 25
# H2 exercised 25 pass 25
# H3 exercised 24 pass 24
# H4 exercised 8 pass 8
# H5 exercised 16 pass 16
# H6 exercised 18 pass 18
# mesh_files 24 / nonmesh_files 18 / physique_files 16 / physique_mesh_total 29
py Tools\preflight.py
# PREFLIGHT: ready
```

- 三个只读脚本退出码均为 0；只写 `Saved/scratch/lxj673_samples.json`、`Saved/scratch/lxj673_verify_result.json` 及文本汇总，不写载荷文件。
- 研究区只读核对：`git -C C:\Users\tk\Desktop\moxiang-study status --short` 期望为空（本卡未改研究区）。

## 6. 只读证据与盲区

- **只读证据**：`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；扫描/验证脚本只把载荷读入内存并计算 SHA-256，没有把任何载荷字节写入工作区；没有调用提取/解包命令；未运行原作 exe/dll；研究区文件未修改。
- **覆盖**：全量 5,107 个 `.mod` 的 header/record 边界、版本/physique 计数与总量复核；25 个冻结样本的 H1–H6 结构级独立验证；v1/v2 骨骼 stride 及其他实测字段的差异记录；25 样本 × 6 条假设 = 150 个判定槽中 exercised/pass 为 25+25+24+8+16+18 = 116，0 个 blocked。
- **盲区**：
  1. H5 仅在 29 个 physique mesh 上验证（全量 physique mesh 为 3,281 个），权重/绑定数值正确性还没有全量逐条验证；本次只验证结构合法性与样本层数值约束。
  2. `physique_alloc`、骨变换语义、权重对实际蒙皮的影响、材质字段和渲染效果未在本卡验证；文件名/结构验证不等于运行时语义验证。
  3. 本卡联合样本的非 mesh 对象只有 bone/light（camera/camera_target 未出现）；H6 的 camera/camera_target 尾长来自历史 LXJ-672 样本，不是本卡 25 个样本重新验证的。
  4. plane 分支在全量 27,630 个 mesh 中仍为 0；没有样本，不做假设或猜测。
  5. 本卡未进入 `.anm`，未做批量提取/写盘解包，也未修 BLK-001（仍 open：期望哈希停在研究区 4AD，当前是 4AF + CRLF；仅登记，不改期望值）。
- **状态**：H1–H6 全部 `verified`（按各自 exercised 范围）；`hypothesis_only` 0、`blocked` 0；没有“看起来像”但未附复现命令/输出摘要的结论。
