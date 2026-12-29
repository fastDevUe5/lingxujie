# LXJ-681 `.anm` 同名 basename 21 组只读分类报告

> 状态：`done`；基线提交：`cf249c46`；性质：**只读静态逆向**。
> 结论范围：固定索引 + 客户端 7 个 PAK；只读验证，不写盘解包，不进入批量提取。

## 结论摘要

- 全量 **4,053** 条 `.anm` 按 basename `casefold` 归并，得到 **21** 组同名且成员数 >1，共 **43** 个成员（20 组 ×2 人 + 1 组 ×3 人）；全部成员经两条读取路径验证，读取错误 **0**。
- 内容身份（按 size + SHA-256）：**5 组全同**（`all_identical`）、**15 组全异**（`all_distinct`）、**1 组混合**（`mixed`，`titan_portal.anm`：2 个同 SHA + 1 个不同 SHA）。
- 21/21 组均**跨 PAK**，没有组内同 PAK 重名；组内原始文件名 21/21 完全相同（不存在仅大小写不同的组内成员名）。
- `.chx` 引用：**18 组被引用**（18 组、47 次 occurrence、36 个不同 CHX、38 个不同 model、源 PAK Character.pak, Effect.pak, NPC.pak, monster.pak），**3 组未被 motion 引用**（`cave_light_01.anm`、`cave_star_01.anm`、`cave_star_02.anm`）。
- 名字层分类：**2 组**为被引用但成员 SHA 全同（`item_sale.anm`、`l145_01.anm`，共 5 次 occurrence）；**16 组**为被引用且存在不同 SHA 成员（共 42 次 occurrence）；**3 组**未被引用且成员 SHA 全同。
- 只读边界：`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；没有修改研究区、`Docs/blockers.md` 或 `BLK-001`/`BLK-002`。

## 1. 口径与身份

- 数据源：研究区固定索引 `Reports/pak-entries.jsonl`（17,752 条）与客户端 7 个 PAK。主路径用 `payload_format_sampling.load_ledger()` + `read_payload()`（按 ledger 偏移/长度/名称/记录头校验且仅内存读取）；第二路径用研究区 `Tools/pak.py` 的 `scan_pak(hash_payloads=False)` 重新扫原始 PAK，再按扫描得到的 offset 直接读取，不读取 ledger。
- 分组键：`Path(name).name.casefold()`；只保留 `.anm`；组 = `len(members) > 1`。
- 内容类别：`k` = 组内不同 SHA-256 数，`n` = 成员数。`all_identical` = k=1；`all_distinct` = k=n；`mixed` = 1<k<n。这里的“全同”是 **SHA-256 与大小一致**（未做跨成员原始字节逐位 diff）；SHA-256 相同不等同于已证明运行时语义等价。
- 成员身份写作 `<PAK>#<index>`（PAK 内 0-based 条目号）；SHA-256 是该条目 payload 的摘要。
- `.chx` 引用：主路径只读解析全部 1,207 个 `.chx` 的 `parse_chx_chr` motion references，按 token 的 `casefold` basename 建映射；独立 regex 复扫 distinct 集合；按 `<CHX 身份>/model ordinal/motion reference ordinal` 记录 context。引用是 CHX 中的静态名字，不是运行时加载结果。

## 2. 预注册假设与判定

| 假设 | 判定 | 证据 |
|---|---|---|
| H1：21 组基线、成员读取/哈希全通过 | **verified** | 索引 entries=17,752、`.anm`=4,053、重复组=21、重复成员=43；成员 `read_errors=0`；组大小分布 2 人组 20 个、3 人组 1 个。 |
| H2：内容身份分类完备 | **verified** | 21/21 组分入且只入一个类别：all_identical=5、all_distinct=15、mixed=1；同 size=5 组、size 变化=16 组；每个成员的 size/SHA 与索引一致。 |
| H3：`.chx` 引用上下文分类完备 | **verified** | 全量 `.chx` 1,207 个、models 1416、issues 88（与 LXJ-680 已知 88 同类）；tokens=22,020、distinct=3,722、resolved=3,674、missing=48、`same_set=True`；21/21 组均有引用分类；独立 regex distinct 集合=3,722。 |

H1–H3 的主判定由同一次只读采样得出；独立第二路径见第 6 节，结果同样 PASS。

## 3. 21 组分类总览

图例：`内容类` = 上节定义；`occ/CHX/model` = 引用次数/不同 CHX 数/不同 model 数；`名字层类`：A=`unreferenced_duplicate_set`（未被引用、SHA 全同），B=`referenced_byte_identical_set`（被引用、成员 SHA 全同），C=`referenced_content_divergent_set`（被引用、存在多 SHA）。

| # | basename | 成员数 | 成员 PAK#index | 大小（B） | 组内不同 SHA | 内容类 | 同/跨 PAK | `.chx` occ/CHX/model | 引用源 PAK | 名字层类 |
|---:|---|---:|---|---|---:|---|---|---:|---|---|
| 1 | `cave_light_01.anm` | 2 | Character.pak#2582, Map.pak#1552 | 240,320 | 1 | 全同 | 跨 PAK | 0/0/0 | — | A 未引用全同 |
| 2 | `cave_star_01.anm` | 2 | Character.pak#2587, Map.pak#1555 | 60,860 | 1 | 全同 | 跨 PAK | 0/0/0 | — | A 未引用全同 |
| 3 | `cave_star_02.anm` | 2 | Character.pak#2591, Map.pak#1559 | 60,860 | 1 | 全同 | 跨 PAK | 0/0/0 | — | A 未引用全同 |
| 4 | `flower.anm` | 2 | Effect.pak#478, NPC.pak#359 | 215,040, 2,908,320 | 2 | 全异 | 跨 PAK | 1/1/1 | Effect.pak | C 引用·内容多SHA |
| 5 | `item_sale.anm` | 2 | Map.pak#1769, NPC.pak#342 | 95,520 | 1 | 全同 | 跨 PAK | 2/2/2 | NPC.pak | B 引用·SHA全同 |
| 6 | `l145_01.anm` | 2 | NPC.pak#330, monster.pak#1251 | 107,840 | 1 | 全同 | 跨 PAK | 3/3/3 | NPC.pak, monster.pak | B 引用·SHA全同 |
| 7 | `m_amki+10.anm` | 2 | Character.pak#939, Effect.pak#212 | 36,976, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 8 | `m_chang+10.anm` | 2 | Character.pak#907, Effect.pak#209 | 36,656, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 9 | `m_do+10.anm` | 2 | Character.pak#687, Effect.pak#206 | 36,656, 84,480 | 2 | 全异 | 跨 PAK | 4/3/4 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 10 | `m_gum+10.anm` | 2 | Character.pak#646, Effect.pak#203 | 38,304, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 11 | `m_gung+10.anm` | 2 | Character.pak#628, Effect.pak#200 | 46,560, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 12 | `m_kwon+10.anm` | 2 | Character.pak#604, Effect.pak#197 | 36,976, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 13 | `n017_01.anm` | 2 | NPC.pak#205, monster.pak#163 | 33,972, 84,576 | 2 | 全异 | 跨 PAK | 2/2/2 | monster.pak | C 引用·内容多SHA |
| 14 | `n017_02.anm` | 2 | NPC.pak#204, monster.pak#162 | 22,036, 112,460 | 2 | 全异 | 跨 PAK | 2/2/2 | monster.pak | C 引用·内容多SHA |
| 15 | `titan_portal.anm` | 3 | Map.pak#4157, NPC.pak#33, monster.pak#99 | 846,480, 849,040 | 2 | 混合 | 跨 PAK | 9/2/2 | NPC.pak, monster.pak | C 引用·内容多SHA |
| 16 | `w_amki+10.anm` | 2 | Character.pak#349, Effect.pak#94 | 36,976, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 17 | `w_chang+10.anm` | 2 | Character.pak#319, Effect.pak#91 | 36,656, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 18 | `w_do+10.anm` | 2 | Character.pak#148, Effect.pak#88 | 38,304, 84,480 | 2 | 全异 | 跨 PAK | 4/3/4 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 19 | `w_gum+10.anm` | 2 | Character.pak#126, Effect.pak#85 | 38,304, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 20 | `w_gung+10.anm` | 2 | Character.pak#115, Effect.pak#82 | 46,560, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |
| 21 | `w_kwon+10.anm` | 2 | Character.pak#102, Effect.pak#79 | 36,976, 84,480 | 2 | 全异 | 跨 PAK | 2/2/2 | Character.pak, Effect.pak | C 引用·内容多SHA |

### 3.1 分类族的读法

- **5 组 SHA 全同**：`item_sale.anm`（Map#1769/NPC#342，95,520 B，2 occ）；`l145_01.anm`（NPC#330/monster#1251，107,840 B，3 occ）；`cave_light_01.anm`（Character#2582/Map#1552，240,320 B，0 occ）；`cave_star_01.anm`（Character#2587/Map#1555，60,860 B，0 occ）；`cave_star_02.anm`（Character#2591/Map#1559，60,860 B，0 occ）。这 5 组也正好是 `same_size=5` 的组。
- **2 个被引用的全同名字组**：`item_sale.anm` 的 2 个成员跨 Map/NPC 但 payload SHA 相同；引用在 NPC 的两个 CHX 中。`l145_01.anm` 的 2 个成员跨 NPC/monster 且 SHA 相同；3 个 CHX 引用分布于 NPC 与 monster。它们在**名字层**仍有两个同名成员；但在本次观测的 SHA 身份层，该组只有一个内容摘要。
- **15 个全异组**：`flower.anm`、6 个 `m_*+10.anm`、`n017_01.anm`、`n017_02.anm` 与 6 个 `w_*+10.anm`；每组恰 2 个成员、2 个不同 SHA、2 个不同大小。
- **1 个混合组 `titan_portal.anm`**：3 个成员跨 Map/NPC/monster；其中 Map#4157 与 NPC#33 同为 846,480 B、SHA `01fa8bfd…7c3b`；monster#99 为 849,040 B、SHA `3f119a4b…e80b`。因此它是唯一 3 人组、唯一 `mixed`，也是结构上同时含“完全同 SHA 子对 + 不同 SHA 成员”的同名组。
- **跨 PAK 但重复源并不均匀**：`m_*+10`/`w_*+10` 的 12 组全部为 Character + Effect；`n017_*` 为 NPC + monster；`flower.anm` 为 Effect + NPC；`titan_portal.anm` 为 Map + NPC + monster；`item_sale.anm` 为 Map + NPC；`l145_01.anm` 为 NPC + monster；3 个 `cave_*` 为 Character + Map。
- **引用源 PAK 分布**：18 个被引用组的 47 次 occurrence 来自 Character/Effect/NPC/monster 四个 PAK；Map 没有作为引用源出现（它仍是 5 个成员所在源）。

## 4. `.chx` 引用上下文与名字层分类

### 4.1 汇总

| 名字层类 | 组数 | 组名 | occurrence |
|---|---:|---|---:|
| B 引用·成员 SHA 全同 | 2 | `item_sale.anm`, `l145_01.anm` | 5 |
| C 引用·存在多 SHA | 16 | `flower.anm`, `m_amki+10.anm`, `m_chang+10.anm`, `m_do+10.anm`, `m_gum+10.anm`, `m_gung+10.anm`, `m_kwon+10.anm`, `n017_01.anm`, `n017_02.anm`, `titan_portal.anm`, `w_amki+10.anm`, `w_chang+10.anm`, `w_do+10.anm`, `w_gum+10.anm`, `w_gung+10.anm`, `w_kwon+10.anm` | 42 |
| A 未引用·成员 SHA 全同 | 3 | `cave_light_01.anm`, `cave_star_01.anm`, `cave_star_02.anm` | 0 |

- 引用上下文规模：被引用组 18 个；不同 occurrence **47**；不同 CHX **36**；不同 `(CHX, model ordinal)` **38**；引用源 PAK Character.pak, Effect.pak, NPC.pak, monster.pak。
- `m_do+10.anm` 与 `w_do+10.anm` 各有 4 次 occurrence / 3 个不同 CHX / 4 个不同 model：Character#3055 `m65166.chx` 的 model[0] 与 model[1] 各引用一次 `m_do+10.anm`；Character#6174 `w65166.chx` 同样两个 model 各引用一次 `w_do+10.anm`。这是 occurrence 数大于 CHX 数的来源。
- `titan_portal.anm` 有 9 次 occurrence、2 个不同 CHX、2 个不同 model：NPC#102 `n081.chx` 1 次，monster#433 `l426.chx` 的 8 个 motion reference 索引各 1 次，token 均为 `Titan_portal.ANM`。
- 所有组内成员原始文件名完全相同，且每组至少 2 个同名成员；因此**只看 basename（即使 raw token 大小写恰好等于组内原名）不能在同组成员之间做成员级区分**。是否以及如何由运行时 PAK 搜索顺序选择不在本卡证明范围。
- 大小写观察：引用 token 存在若干与成员原名不同大小写的写法（例如 `flower.ANM`、`L145_01.anm`、`n017_01.ANM`、`Titan_portal.ANM`）；映射按 `casefold` 建键。该大小写差异不消除同组重复，因为组内成员的原始名彼此相同。

### 4.2 每个被引用组（成员、引用源 CHX/model）

| basename | 成员身份 | 内容类 | 引用源（CHX 身份 → model[ordinal] 名称；出现次数） | raw token（次数） | 名字层类 |
|---|---|---|---|---|---|
| `flower.anm` | Effect.pak#478, NPC.pak#359 | 全异 | Effect.pak#477 model[0] flower.MOD (1次) | `flower.ANM` ×1 | C 引用·内容多SHA |
| `item_sale.anm` | Map.pak#1769, NPC.pak#342 | 全同 | NPC.pak#338 model[0] item_saleB.MOD (1次); NPC.pak#341 model[0] item_saleA.MOD (1次) | `item_sale.ANM` ×2 | B 引用·SHA全同 |
| `l145_01.anm` | NPC.pak#330, monster.pak#1251 | 全同 | NPC.pak#158 model[0] L145.MOD (1次); monster.pak#1139 model[0] L145.MOD (1次); monster.pak#1254 model[0] L145.MOD (1次) | `L145_01.anm` ×3 | B 引用·SHA全同 |
| `m_amki+10.anm` | Character.pak#939, Effect.pak#212 | 全异 | Character.pak#938 model[0] m_amki+10.MOD (1次); Effect.pak#211 model[0] m_amki+10.MOD (1次) | `m_amki+10.anm` ×2 | C 引用·内容多SHA |
| `m_chang+10.anm` | Character.pak#907, Effect.pak#209 | 全异 | Character.pak#906 model[0] m_chang+10.MOD (1次); Effect.pak#208 model[0] m_chang+10.MOD (1次) | `m_chang+10.anm` ×2 | C 引用·内容多SHA |
| `m_do+10.anm` | Character.pak#687, Effect.pak#206 | 全异 | Character.pak#686 model[0] m_do+10.MOD (1次); Character.pak#3055 model[0] 65166.MOD (1次); Character.pak#3055 model[1] m_do+10.MOD (1次); Effect.pak#205 model[0] m_do+10.MOD (1次) | `m_do+10.anm` ×4 | C 引用·内容多SHA |
| `m_gum+10.anm` | Character.pak#646, Effect.pak#203 | 全异 | Character.pak#645 model[0] m_gum+10.mod (1次); Effect.pak#202 model[0] m_gum+10.MOD (1次) | `m_gum+10.anm` ×2 | C 引用·内容多SHA |
| `m_gung+10.anm` | Character.pak#628, Effect.pak#200 | 全异 | Character.pak#627 model[0] m_gung+10.MOD (1次); Effect.pak#199 model[0] m_gung+10.MOD (1次) | `m_gung+10.anm` ×2 | C 引用·内容多SHA |
| `m_kwon+10.anm` | Character.pak#604, Effect.pak#197 | 全异 | Character.pak#603 model[0] m_kwon+10.MOD (1次); Effect.pak#196 model[0] m_kwon+10.MOD (1次) | `m_kwon+10.anm` ×2 | C 引用·内容多SHA |
| `n017_01.anm` | NPC.pak#205, monster.pak#163 | 全异 | monster.pak#1105 model[0] N017A_01.MOD (1次); monster.pak#1106 model[0] N017A.MOD (1次) | `n017_01.ANM` ×2 | C 引用·内容多SHA |
| `n017_02.anm` | NPC.pak#204, monster.pak#162 | 全异 | monster.pak#1105 model[0] N017A_01.MOD (1次); monster.pak#1106 model[0] N017A.MOD (1次) | `n017_02.ANM` ×2 | C 引用·内容多SHA |
| `titan_portal.anm` | Map.pak#4157, NPC.pak#33, monster.pak#99 | 混合 | NPC.pak#102 model[0] Titan_portal.MOD (1次); monster.pak#433 model[0] Titan_portal.MOD (8次) | `Titan_portal.ANM` ×9 | C 引用·内容多SHA |
| `w_amki+10.anm` | Character.pak#349, Effect.pak#94 | 全异 | Character.pak#348 model[0] w_amki+10.MOD (1次); Effect.pak#93 model[0] w_amki+10.MOD (1次) | `w_amki+10.anm` ×2 | C 引用·内容多SHA |
| `w_chang+10.anm` | Character.pak#319, Effect.pak#91 | 全异 | Character.pak#318 model[0] w_chang+10.MOD (1次); Effect.pak#90 model[0] w_chang+10.MOD (1次) | `w_chang+10.anm` ×2 | C 引用·内容多SHA |
| `w_do+10.anm` | Character.pak#148, Effect.pak#88 | 全异 | Character.pak#147 model[0] w_do+10.MOD (1次); Character.pak#6174 model[0] w65166.MOD (1次); Character.pak#6174 model[1] w_do+10.MOD (1次); Effect.pak#87 model[0] w_do+10.MOD (1次) | `w_do+10.anm` ×4 | C 引用·内容多SHA |
| `w_gum+10.anm` | Character.pak#126, Effect.pak#85 | 全异 | Character.pak#125 model[0] w_gum+10.mod (1次); Effect.pak#84 model[0] w_gum+10.MOD (1次) | `w_gum+10.anm` ×2 | C 引用·内容多SHA |
| `w_gung+10.anm` | Character.pak#115, Effect.pak#82 | 全异 | Character.pak#114 model[0] w_gung+10.MOD (1次); Effect.pak#81 model[0] w_gung+10.MOD (1次) | `w_gung+10.anm` ×2 | C 引用·内容多SHA |
| `w_kwon+10.anm` | Character.pak#102, Effect.pak#79 | 全异 | Character.pak#101 model[0] w_kwon+10.MOD (1次); Effect.pak#78 model[0] w_kwon+10.MOD (1次) | `w_kwon+10.anm` ×2 | C 引用·内容多SHA |

### 4.3 47 条 occurrence 的完整静态来源

`motion_idx` 是该 model 的 motion references 在解析结果中的 0-based 顺序号；下表逐条可回溯到 CHX 条目的身份与原始 token。

| # | basename | CHX 身份（PAK#index） | CHX 名 | model[ordinal] 名称 | motion_idx | raw token |
|---:|---|---|---|---|---:|---|
| 1 | `flower.anm` | Effect.pak#477 | `flower.chx` | model[0] `flower.MOD` | 0 | `flower.ANM` |
| 2 | `item_sale.anm` | NPC.pak#338 | `item_saleb.chx` | model[0] `item_saleB.MOD` | 0 | `item_sale.ANM` |
| 3 | `item_sale.anm` | NPC.pak#341 | `item_salea.chx` | model[0] `item_saleA.MOD` | 0 | `item_sale.ANM` |
| 4 | `l145_01.anm` | NPC.pak#158 | `n041.chx` | model[0] `L145.MOD` | 0 | `L145_01.anm` |
| 5 | `l145_01.anm` | monster.pak#1139 | `l160.chx` | model[0] `L145.MOD` | 0 | `L145_01.anm` |
| 6 | `l145_01.anm` | monster.pak#1254 | `l145.chx` | model[0] `L145.MOD` | 0 | `L145_01.anm` |
| 7 | `m_amki+10.anm` | Character.pak#938 | `m_amki+10.chx` | model[0] `m_amki+10.MOD` | 0 | `m_amki+10.anm` |
| 8 | `m_amki+10.anm` | Effect.pak#211 | `m_amki+10.chx` | model[0] `m_amki+10.MOD` | 0 | `m_amki+10.anm` |
| 9 | `m_chang+10.anm` | Character.pak#906 | `m_chang+10.chx` | model[0] `m_chang+10.MOD` | 0 | `m_chang+10.anm` |
| 10 | `m_chang+10.anm` | Effect.pak#208 | `m_chang+10.chx` | model[0] `m_chang+10.MOD` | 0 | `m_chang+10.anm` |
| 11 | `m_do+10.anm` | Character.pak#686 | `m_do+10.chx` | model[0] `m_do+10.MOD` | 0 | `m_do+10.anm` |
| 12 | `m_do+10.anm` | Character.pak#3055 | `m65166.chx` | model[0] `65166.MOD` | 0 | `m_do+10.anm` |
| 13 | `m_do+10.anm` | Character.pak#3055 | `m65166.chx` | model[1] `m_do+10.MOD` | 0 | `m_do+10.anm` |
| 14 | `m_do+10.anm` | Effect.pak#205 | `m_do+10.chx` | model[0] `m_do+10.MOD` | 0 | `m_do+10.anm` |
| 15 | `m_gum+10.anm` | Character.pak#645 | `m_gum+10.chx` | model[0] `m_gum+10.mod` | 0 | `m_gum+10.anm` |
| 16 | `m_gum+10.anm` | Effect.pak#202 | `m_gum+10.chx` | model[0] `m_gum+10.MOD` | 0 | `m_gum+10.anm` |
| 17 | `m_gung+10.anm` | Character.pak#627 | `m_gung+10.chx` | model[0] `m_gung+10.MOD` | 0 | `m_gung+10.anm` |
| 18 | `m_gung+10.anm` | Effect.pak#199 | `m_gung+10.chx` | model[0] `m_gung+10.MOD` | 0 | `m_gung+10.anm` |
| 19 | `m_kwon+10.anm` | Character.pak#603 | `m_kwon+10.chx` | model[0] `m_kwon+10.MOD` | 0 | `m_kwon+10.anm` |
| 20 | `m_kwon+10.anm` | Effect.pak#196 | `m_kwon+10.chx` | model[0] `m_kwon+10.MOD` | 0 | `m_kwon+10.anm` |
| 21 | `n017_01.anm` | monster.pak#1105 | `l167.chx` | model[0] `N017A_01.MOD` | 0 | `n017_01.ANM` |
| 22 | `n017_01.anm` | monster.pak#1106 | `l166.chx` | model[0] `N017A.MOD` | 0 | `n017_01.ANM` |
| 23 | `n017_02.anm` | monster.pak#1105 | `l167.chx` | model[0] `N017A_01.MOD` | 1 | `n017_02.ANM` |
| 24 | `n017_02.anm` | monster.pak#1106 | `l166.chx` | model[0] `N017A.MOD` | 1 | `n017_02.ANM` |
| 25 | `titan_portal.anm` | NPC.pak#102 | `n081.chx` | model[0] `Titan_portal.MOD` | 0 | `Titan_portal.ANM` |
| 26 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 0 | `Titan_portal.ANM` |
| 27 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 1 | `Titan_portal.ANM` |
| 28 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 2 | `Titan_portal.ANM` |
| 29 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 3 | `Titan_portal.ANM` |
| 30 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 4 | `Titan_portal.ANM` |
| 31 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 5 | `Titan_portal.ANM` |
| 32 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 6 | `Titan_portal.ANM` |
| 33 | `titan_portal.anm` | monster.pak#433 | `l426.chx` | model[0] `Titan_portal.MOD` | 7 | `Titan_portal.ANM` |
| 34 | `w_amki+10.anm` | Character.pak#348 | `w_amki+10.chx` | model[0] `w_amki+10.MOD` | 0 | `w_amki+10.anm` |
| 35 | `w_amki+10.anm` | Effect.pak#93 | `w_amki+10.chx` | model[0] `w_amki+10.MOD` | 0 | `w_amki+10.anm` |
| 36 | `w_chang+10.anm` | Character.pak#318 | `w_chang+10.chx` | model[0] `w_chang+10.MOD` | 0 | `w_chang+10.anm` |
| 37 | `w_chang+10.anm` | Effect.pak#90 | `w_chang+10.chx` | model[0] `w_chang+10.MOD` | 0 | `w_chang+10.anm` |
| 38 | `w_do+10.anm` | Character.pak#147 | `w_do+10.chx` | model[0] `w_do+10.MOD` | 0 | `w_do+10.anm` |
| 39 | `w_do+10.anm` | Character.pak#6174 | `w65166.chx` | model[0] `w65166.MOD` | 0 | `w_do+10.anm` |
| 40 | `w_do+10.anm` | Character.pak#6174 | `w65166.chx` | model[1] `w_do+10.MOD` | 0 | `w_do+10.anm` |
| 41 | `w_do+10.anm` | Effect.pak#87 | `w_do+10.chx` | model[0] `w_do+10.MOD` | 0 | `w_do+10.anm` |
| 42 | `w_gum+10.anm` | Character.pak#125 | `w_gum+10.chx` | model[0] `w_gum+10.mod` | 0 | `w_gum+10.anm` |
| 43 | `w_gum+10.anm` | Effect.pak#84 | `w_gum+10.chx` | model[0] `w_gum+10.MOD` | 0 | `w_gum+10.anm` |
| 44 | `w_gung+10.anm` | Character.pak#114 | `w_gung+10.chx` | model[0] `w_gung+10.MOD` | 0 | `w_gung+10.anm` |
| 45 | `w_gung+10.anm` | Effect.pak#81 | `w_gung+10.chx` | model[0] `w_gung+10.MOD` | 0 | `w_gung+10.anm` |
| 46 | `w_kwon+10.anm` | Character.pak#101 | `w_kwon+10.chx` | model[0] `w_kwon+10.MOD` | 0 | `w_kwon+10.anm` |
| 47 | `w_kwon+10.anm` | Effect.pak#78 | `w_kwon+10.chx` | model[0] `w_kwon+10.MOD` | 0 | `w_kwon+10.anm` |

## 5. 只读与验证边界

- **已查/可覆盖**：固定索引的全量 `.anm` 条目（4,053 条）按 basename 的重复分组；21 组 43 个成员全部读入内存并验证大小与 SHA-256（主路径读每个成员一次，第二路径重新扫描 PAK 后按新 offset 再读一次并计算 SHA）；全量 1,207 `.chx` 的解析引用及 regex distinct 集合；47 条 occurrence 的来源字段。
- **不能从本卡推出**：运行时 PAK 搜索顺序/覆盖规则与最终加载哪一个同名 `.anm`；玩家实际看到/听到的结果是否不同；SHA-256 相同是否在业务语义上“等价”；重复产生的历史原因；名字是否被其他非 `.chx` 文件引用；非 `.anm`/`.chx` 资产内容。
- **范围外保持不动**：LXJ-680 的 48 个缺失 `.anm` 引用不再分类/不修改；`BLK-001`、`BLK-002` 保持 open、不修、不改 `Docs/blockers.md`；未进入任何批量提取。
- `.chx` 解析已知 issues=88（issues 基线与 LXJ-680 相同，不因本卡重新判定/修复）；本卡仍以解析出的 motion references 做引用分类，并用独立 regex distinct 集合核对 token 集合一致。

## 6. 独立第二路径复核

第二路径 `lxj681_crosscheck.py` 不加载 `pak-entries.jsonl`、不调用 `pfs.read_payload`；它用研究区 `pak.scan_pak(hash_payloads=False)` 重新扫 7 个客户端 PAK，按原始记录重新发现重复组，再仅对 43 个重复成员以扫描 offset 直接 `file.seek/read` 并计算 SHA-256；之后按独立 PAK 扫描结果重新读取并解析全部 `.chx`，逐组比对本报告 JSON 的引用计数/raw token/来源 CHX/model。

```text
PAK_RESCAN: paks=7 entries=17752 anm_files=4053 chx_files=1207 duplicate_groups=21
GROUP_KEYS_EQUAL: True
INDEPENDENT_MEMBERS: validated=43 all_ok=True sha_counts_match=True
CHX_INDEPENDENT: models=1416 issues=88 parse_errors=0 tokens=22020 distinct=3722
REF_CONTEXT_MATCH: True
CROSSCHECK: PASS
```

第二路径首次运行因 `scan_pak(hash_payloads=False)` 不填 SHA，校验代码误与 None 比较而报错；已改为用独立直读结果计算 SHA 后再比较，复跑 PASS（这是校验脚本实现修正，不是数据/索引异常）。

## 7. 复现命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj681_duplicates.py
# 期望（实际运行输出；exit 0）
```

```text
INDEX: entries=17752 anm_files=4053 duplicate_groups=21 duplicate_members=43
MEMBER_READ: files=43 errors=0
SHA_CLASSES: all_identical=5 all_distinct=15 mixed=1
REF_CLASSES: referenced=18 unreferenced=3
NAME_LAYER_CLASSES: {'referenced_byte_identical_set': 2, 'referenced_content_divergent_set': 16, 'unreferenced_duplicate_set': 3}
CHX_REF: tokens=22020 distinct=3722 resolved=3674 missing=48 same_set=True
PAK_CLASSES: same_pak=0 cross_pak=21
SIZE_CLASSES: same_size=5 size_varies=16
RAW_NAME_CLASSES: identical=21 vary=0
GROUP_SIZES: {2: 20, 3: 1} DISTINCT_SHA_COUNTS: {1: 5, 2: 16}
DUP_REFS: referenced_tokens=18 occurrences=47
H1_VERDICT: verified
H2_VERDICT: verified
H3_VERDICT: verified
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

```powershell
py Saved\scratch\lxj681_crosscheck.py
# 期望 exit 0，最后一行：CROSSCHECK: PASS
```

## 附录 A：43 个成员的完整身份与 SHA-256

按组名排序；同组内按 PAK 名、条目 index 排序。所有 payload 仅内存读取，未写出文件。`record_offset` 是该成员条目记录头起点的十进制偏移，可用于在原始 PAK 中复核。

| basename | PAK#index | raw name | size (B) | SHA-256 | record_offset |
|---|---|---|---:|---|---:|
| `cave_light_01.anm` | Character.pak#2582 | `cave_light_01.anm` | 240,320 | `1f3b795f2ea8c07e44b7778913948fbb97cdffd4d5d3118f26fa805cc2cbe771` | 372782790 |
| `cave_light_01.anm` | Map.pak#1552 | `cave_light_01.anm` | 240,320 | `1f3b795f2ea8c07e44b7778913948fbb97cdffd4d5d3118f26fa805cc2cbe771` | 469006568 |
| `cave_star_01.anm` | Character.pak#2587 | `cave_star_01.anm` | 60,860 | `43c2ce650041af9fd69531334d012b07bd605c0ec671d67fc7c68e36a43bcc86` | 373270213 |
| `cave_star_01.anm` | Map.pak#1555 | `cave_star_01.anm` | 60,860 | `43c2ce650041af9fd69531334d012b07bd605c0ec671d67fc7c68e36a43bcc86` | 469250347 |
| `cave_star_02.anm` | Character.pak#2591 | `cave_star_02.anm` | 60,860 | `d53fbc689180584987d11a57ec485b0ccb57e4ae508bbee9dae1e5e2e8c6a2a0` | 373352264 |
| `cave_star_02.anm` | Map.pak#1559 | `cave_star_02.anm` | 60,860 | `d53fbc689180584987d11a57ec485b0ccb57e4ae508bbee9dae1e5e2e8c6a2a0` | 469332382 |
| `flower.anm` | Effect.pak#478 | `flower.anm` | 215,040 | `dae60facbf12d679724c7f13232f35a6e5b237aaa705e21511bc4119bcfeed8f` | 56858207 |
| `flower.anm` | NPC.pak#359 | `flower.anm` | 2,908,320 | `dc07cce2af2c8b853cb628bacce226a45fedcc8231bd925b26be903730820bab` | 33721851 |
| `item_sale.anm` | Map.pak#1769 | `item_sale.anm` | 95,520 | `a4d25deafbce132a31cd8a5e1751f4b8d57cd8f69525d54ba18e3f192a0786d3` | 485800595 |
| `item_sale.anm` | NPC.pak#342 | `item_sale.anm` | 95,520 | `a4d25deafbce132a31cd8a5e1751f4b8d57cd8f69525d54ba18e3f192a0786d3` | 32381535 |
| `l145_01.anm` | NPC.pak#330 | `l145_01.anm` | 107,840 | `e7e2d606d16dcfc810deddde9d9665fbf7d789e3a7dc31aa8b0ee127ee723aff` | 28949375 |
| `l145_01.anm` | monster.pak#1251 | `l145_01.anm` | 107,840 | `e7e2d606d16dcfc810deddde9d9665fbf7d789e3a7dc31aa8b0ee127ee723aff` | 100304944 |
| `m_amki+10.anm` | Character.pak#939 | `m_amki+10.anm` | 36,976 | `97de19640a463330e4cba568370a73082d656db5cf07328098a440aa4991669b` | 248195793 |
| `m_amki+10.anm` | Effect.pak#212 | `m_amki+10.anm` | 84,480 | `df9ab33be3487558ca22f79bb4cd3d17ee6ea6b290bf249c8d8bc4bf72108fd3` | 19101184 |
| `m_chang+10.anm` | Character.pak#907 | `m_chang+10.anm` | 36,656 | `69961678dda82e96da146e52f81840330c520c61646f0ac661737579618e3b52` | 244974631 |
| `m_chang+10.anm` | Effect.pak#209 | `m_chang+10.anm` | 84,480 | `0b8fca80fbac4e47fa8c7feb357f81b778bb095ea3dd3f8221f7da07d41f5e39` | 19011752 |
| `m_do+10.anm` | Character.pak#687 | `m_do+10.anm` | 36,656 | `fe1a184d2509122b647d0d28d56bbe15ee7e678157e3b2f69b713ff6f123b7d2` | 150525208 |
| `m_do+10.anm` | Effect.pak#206 | `m_do+10.anm` | 84,480 | `7fd8a244bd88ea2dfc2da2d77e03981ef5572bd63bcf33bb9e6d41fe6f9edd0b` | 18922319 |
| `m_gum+10.anm` | Character.pak#646 | `m_gum+10.anm` | 38,304 | `d33ac51320a86c348ef88d028759d842cd875c26817e77361bf9a0c7c9d2ca7c` | 145886584 |
| `m_gum+10.anm` | Effect.pak#203 | `m_gum+10.anm` | 84,480 | `9d4a970bf894b9eaace76aea22ac005d0d0458af7bd154277afa87ad3a6ed174` | 18832897 |
| `m_gung+10.anm` | Character.pak#628 | `m_gung+10.anm` | 46,560 | `35239c826e4de36708467138581ed80c9ec047b7144d489efd6d308b0635ec69` | 145310702 |
| `m_gung+10.anm` | Effect.pak#200 | `m_gung+10.anm` | 84,480 | `b51d098164827fae7e56342e57395660721824b354ae8dc6f07a08077445bd9b` | 18743470 |
| `m_kwon+10.anm` | Character.pak#604 | `m_kwon+10.anm` | 36,976 | `97de19640a463330e4cba568370a73082d656db5cf07328098a440aa4991669b` | 144023597 |
| `m_kwon+10.anm` | Effect.pak#197 | `m_kwon+10.anm` | 84,480 | `819ae26854d77babd8d1877c766cd288362d3faaabfeffa949bd8d18fd6a805c` | 18654039 |
| `n017_01.anm` | NPC.pak#205 | `n017_01.anm` | 84,576 | `15c09f79c8c2d39ac59e6d353dfc439436e658f44307cffe8721d6d3b52d0f5e` | 19006862 |
| `n017_01.anm` | monster.pak#163 | `n017_01.anm` | 33,972 | `7a74e940000bc33adf8ebf48c5c4a5c4a968d122c0b496468c57cdc39077e917` | 23778129 |
| `n017_02.anm` | NPC.pak#204 | `n017_02.anm` | 112,460 | `3a15e31db4bcabec23468f2f0861d557ca1b3e2ae3f7567bb059efde4773b922` | 18894358 |
| `n017_02.anm` | monster.pak#162 | `n017_02.anm` | 22,036 | `f286cec9783a69a1a6922ee7298a572207f721e73cc773baded851505a1b697f` | 23756049 |
| `titan_portal.anm` | Map.pak#4157 | `titan_portal.anm` | 846,480 | `01fa8bfd20a67e09540a3412b8d5cdcf399589f404d236898da4f4e72f2b7c3b` | 619404660 |
| `titan_portal.anm` | NPC.pak#33 | `titan_portal.anm` | 846,480 | `01fa8bfd20a67e09540a3412b8d5cdcf399589f404d236898da4f4e72f2b7c3b` | 2148982 |
| `titan_portal.anm` | monster.pak#99 | `titan_portal.anm` | 849,040 | `3f119a4bf1dd01a4cc8fbc78d8af4f1d69ea4adec8e8643cee91221cccc8e80b` | 16318877 |
| `w_amki+10.anm` | Character.pak#349 | `w_amki+10.anm` | 36,976 | `97de19640a463330e4cba568370a73082d656db5cf07328098a440aa4991669b` | 100806774 |
| `w_amki+10.anm` | Effect.pak#94 | `w_amki+10.anm` | 84,480 | `28687dbee636ab6afeae1512da7f1a2d206f792b037b31d03d8ae86ba29d7842` | 8142140 |
| `w_chang+10.anm` | Character.pak#319 | `w_chang+10.anm` | 36,656 | `69961678dda82e96da146e52f81840330c520c61646f0ac661737579618e3b52` | 97590490 |
| `w_chang+10.anm` | Effect.pak#91 | `w_chang+10.anm` | 84,480 | `510cb6d3659a22957bb7eb6f2973aa690b78bf14ae43917b618388dcda859541` | 8052708 |
| `w_do+10.anm` | Character.pak#148 | `w_do+10.anm` | 38,304 | `d33ac51320a86c348ef88d028759d842cd875c26817e77361bf9a0c7c9d2ca7c` | 15714142 |
| `w_do+10.anm` | Effect.pak#88 | `w_do+10.anm` | 84,480 | `d8b49be6c1f6d65719e6e8f5b20cb7c4827935ea65d525959ff9e17e009d2bc3` | 7963275 |
| `w_gum+10.anm` | Character.pak#126 | `w_gum+10.anm` | 38,304 | `d33ac51320a86c348ef88d028759d842cd875c26817e77361bf9a0c7c9d2ca7c` | 13786940 |
| `w_gum+10.anm` | Effect.pak#85 | `w_gum+10.anm` | 84,480 | `fddf42a97be760be4dd55f81e581df8b5e51708d74bc5afb650fc726107ffee8` | 7873853 |
| `w_gung+10.anm` | Character.pak#115 | `w_gung+10.anm` | 46,560 | `35239c826e4de36708467138581ed80c9ec047b7144d489efd6d308b0635ec69` | 13495353 |
| `w_gung+10.anm` | Effect.pak#82 | `w_gung+10.anm` | 84,480 | `7e2e6c47c9ded93134b506220c9fd91e1ca3e58a2c34589fc6a955953e12337c` | 7784426 |
| `w_kwon+10.anm` | Character.pak#102 | `w_kwon+10.anm` | 36,976 | `97de19640a463330e4cba568370a73082d656db5cf07328098a440aa4991669b` | 13040896 |
| `w_kwon+10.anm` | Effect.pak#79 | `w_kwon+10.anm` | 84,480 | `a38f3a880755333b30a8908a07d63db6ab821225e749acd4a2a162ff7359dc5b` | 7694995 |

## 8. 判定与后续

- H1/H2/H3 均为 **verified**（口径见第 2 节；只读与静态边界见第 5 节）。
- 本卡完成后按用户范围停止，不开始 LXJ-682 汇总；48 缺失分类沿用 LXJ-680，`BLK-001`/`BLK-002` 保持 open、不修。

