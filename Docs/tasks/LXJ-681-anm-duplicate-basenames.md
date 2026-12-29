# 任务卡：LXJ-681（`.anm` 同名 basename 21 组只读分类）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`cf249c46`。
> **本卡是合同**：只读分类 `.anm` 索引中按 casefold basename 归并后 >1 成员的 21 组同名文件及其 `.chx` 引用上下文；不写盘解包、不批量提取、不运行游戏/编辑器、不改研究区、不碰 `BLK-001`/`BLK-002`（不改 `Docs/blockers.md`）。

## 唯一目标

对 21 组同名 `.anm` basename 逐组建立只读台账：成员 PAK#index、原始文件名大小写、payload 大小、SHA-256 与读取校验；区分字节全同/全异/混合、组内大小分布、跨 PAK 分布；并用全量 `.chx` motion 引用映射记录每组被引用状态、occurrence 与来源 CHX/model，给出名字层冲突的只读分类；产出 `Docs/recon/anm-duplicate-basenames.md`，完成第 725 节交接后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 724 节（LXJ-680）
- `Docs/recon/anm-full-structure-scan.md`（全量 `.anm` 索引基线，同名 21 组）
- `Docs/recon/anm-zero-keyframe-files.md`（可核对 8 个零关键帧成员身份）
- `Docs/recon/chx-missing-anm-refs.md`（`.chx` 引用与 48 缺失基线）

## 允许修改

- `Docs/tasks/LXJ-681-anm-duplicate-basenames.md`
- `Docs/recon/anm-duplicate-basenames.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加第 725 节）
- `Saved/scratch/lxj681_*.py` / `*.json` / `*.md` / `*.txt`（仅脚本与有界元数据；不入库）

## 禁止

- 不提取/不写盘解包任何 payload；不把 `.anm`/`.chx` 载荷另存为文件；不运行原作 exe/dll/游戏；不启动编辑器。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`。
- 不猜测同名冲突/重复的成因；不把静态 SHA 相同/不同写成运行时等价或不等价；不重新分类 48 个缺失（LXJ-680）；不进入批量提取或 LXJ-682 汇总。

## 预注册假设（判定只用 verified / hypothesis_only / blocked）

- **H1（21 组基线与成员读取）**：固定索引 17,752 条、`.anm` 4,053 条；按 basename casefold 分组恰有 **21** 组 `len(members)>1`，无组外重复；所有组成员（总数按实际列出）经 `pfs.read_payload()` 只读读取并校验 ledger 身份/偏移/长度/payload SHA-256，`read_errors=0`。**可证伪预测**：组数=21 且组内成员读取/哈希 100% 通过 → `verified`；否则 `hypothesis_only`。
- **H2（内容身份分类完备）**：每组按成员 SHA-256 distinct 数 `k` 与成员数 `n` 分类为 `all_identical`（k=1）、`all_distinct`（k=n）、`mixed`（1<k<n）；同时记录组内/跨 PAK、成员大小是否一致、原始 basename 是否仅大小写不同。**可证伪预测**：21/21 每组落入且仅落入一个内容类别、组内成员大小/SHA 观测与索引一致、无混合记录 → `verified`；否则 `hypothesis_only`。
- **H3（引用上下文分类完备）**：用全量 `.chx` 的 `parse_chx_chr` motion 引用（casefold basename 映射，另用 regex 复扫 distinct 集合一致）为每组记录 occ 数、source CHX/model 数、raw token 大小写变体；按被引用状态（`referenced`/`unreferenced`）与 SHA 类别合成名字层歧义类别（字节相同碰撞 vs 内容不同冲突）。**可证伪预测**：21/21 组均被归类，occurrence 统计可追溯到来源，全量引用 distinct 集合与 LXJ-680 基线相等（token=22,020、distinct=3,722、missing=48、same_set=True）。若覆盖/追溯成立 → `verified`；否则 `hypothesis_only`。

## 执行步骤

1. 写 `Saved/scratch/lxj681_duplicates.py`：只读加载索引，按 basename casefold 分组；筛 `len>1`，逐成员经 `pfs.read_payload()` 读取校验（内存），记录 pak/index/name/size/sha、大小一致性，汇总每组的成员数、PAK 数、同/跨 PAK、原文件名大小写一致性、SHA 分组。
2. 只读解析全部 `.chx`（`pfs.read_payload` + `parse_chx_chr` + 独立 regex）构建 basename→occurrence/source 映射；对 21 组记录引用状态/occ/来源 PAK/CHX/model/raw token 变体，并做名字层歧义分类；输出有界 JSON 与汇总 Markdown。
3. 写 `Docs/recon/anm-duplicate-basenames.md`：21 组逐组台账（成员身份/PAK/大小/SHA 完全相同或不同）、分类汇总（内容类别/PAK 分布/大小写/引用状态）、H1–H3 判定、覆盖/盲区、复现命令与期望。
4. 卡改 `done`，工作提交（报告+卡）后 handoff 写第 725 节并提交指针；跑门禁；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj681_duplicates.py
# 期望关键行（exit 0；实际异常原样保留并解释）：
# INDEX: entries=17752 anm_files=4053 duplicate_groups=21 duplicate_members=<M>
# MEMBER_READ: files=<M> errors=0
# SHA_CLASSES: all_identical=<a> all_distinct=<b> mixed=<c>
# REF_CLASSES: referenced=<r> unreferenced=<u>
# CHX_REF: tokens=22020 distinct=3722 resolved=3674 missing=48 same_set=True
# H1_VERDICT: verified
# H2_VERDICT: verified
# H3_VERDICT: verified
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

## 覆盖范围与盲区

- 覆盖：固定索引全量 `.anm` 的 basename 重复清点与 21 组全成员只读身份/大小/SHA-256 台账；21 组内容类别、PAK/大小写分布；全量 1,207 `.chx` 的 motion basename 引用映射与每组引用上下文。
- 盲区：只证明索引内同名静态关系、payload 字节哈希相同/不同与 `.chx` 名字引用；不证明运行时加载器如何选成员、不证明哪个成员“应被使用”、不证明媒体内容用途/语义或重复成因；不重新做单文件结构解析（见 LXJ-678/679）；不处理 48 缺失逐项分类（LXJ-680）；`BLK-001/002` 保持 open/不修。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删检查、改分类口径或非官方绕路掩盖；不进入提取。

## 交接

- 完成后：卡改 `done`；工作提交先入库；`Saved/scratch/handoff.json` 指向 `LXJ-681`，`py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 725 节并提交指针（`current.json` status=done, next_task=null）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 完成：固定索引 4,053 `.anm` → 21 组同名、43 成员；全部成员只读读取/SHA-256 校验 0 错误；独立 `pak.scan_pak` 重扫与直读复算 `CROSSCHECK: PASS`。报告 `Docs/recon/anm-duplicate-basenames.md`。
- 内容分类：5 组全同、15 组全异、1 组混合（`titan_portal.anm`）；21/21 跨 PAK，组内 raw name 全同；同 size=5、size 变化=16。
- 引用分类：18 组被引用（47 occ / 36 CHX / 38 model；Character/Effect/NPC/monster）、3 组未引用；2 组被引用全同、16 组被引用内容多 SHA、3 组未引用全同。
- 判定：H1/H2/H3 全 `verified`（CHX baseline tokens=22020/distinct=3722/resolved=3674/missing=48/same_set=True；已知 issues=88 未改判）；只读 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；未触碰 BLK-001/002，未进入批量提取。
- 验收：主脚本 + 交叉脚本 exit 0；工作提交、handoff 第 725 节及门禁见交接记录；本卡完成即停止，LXJ-682 待下一 goal round。
