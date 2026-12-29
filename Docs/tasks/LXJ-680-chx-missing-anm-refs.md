# 任务卡：LXJ-680（`.chx` 的 48 个缺失 `.anm` 引用只读分类）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`7933c52f`。
> **本卡是合同**：只读分类 `.chx` 中在 `.anm` 索引里找不到同名文件的 48 个 `.anm` 引用；不写盘解包、不批量提取、不运行游戏/编辑器、不改研究区、不碰 `BLK-001`/`BLK-002`（不改 `Docs/blockers.md`）。

## 唯一目标

对全量 `.chx` 权威解析得到的 48 个未解析 `.anm` 引用，逐 token 记录所有来源 `.chx`/model/motion 位置与原始大小写，并按词法族、引用频次、来源 `.chx`/PAK、索引中同 stem 其他扩展名存在性做只读分类；产出 `Docs/recon/chx-missing-anm-refs.md`，完成第 724 节交接后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 723 节（LXJ-679）
- `Docs/recon/anm-structure-sampling.md` §2（48 个缺失名单与基线统计）
- `Docs/recon/anm-full-structure-scan.md`
- 研究区 `Tools/legacy_containers.py::parse_chx_chr`（只读解析参考；本卡直接调用其权威解析）

## 允许修改

- `Docs/tasks/LXJ-680-chx-missing-anm-refs.md`
- `Docs/recon/chx-missing-anm-refs.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加第 724 节）
- `Saved/scratch/lxj680_*.py` / `*.json` / `*.md` / `*.txt`（仅脚本与有界元数据；不入库）

## 禁止

- 不提取/不写盘解包任何 payload；不把 `.chx`/`.anm` 载荷另存为文件；不运行原作 exe/dll/游戏；不启动编辑器。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`。
- 不猜测 48 缺失的成因、不把静态字符串观察写成“文件被删除/改名/漏导”；不处理 21 组同名 basename 的详尽分类（LXJ-681）；不进入批量提取或下一张卡。

## 预注册假设（判定只用 verified / hypothesis_only / blocked）

- **H1（基线闭合复现）**：全量 1,207 个 `.chx` 可严格 ASCII 解析、0 个 `issues`、1,416 个 model；motion 引用共 22,020 个 token、casefold 后 3,722 个 distinct，其中 3,674 个在 `.anm` 索引可解析、**48 个缺失**；独立 regex 对同一 `.chx` 正文扫描得到相同 distinct 集合。**可证伪预测**：全部成立 → `verified`；任一偏离按实际差异判 `hypothesis_only`/`blocked`。
- **H2（48 缺失引用可追溯到来源上下文）**：每个缺失 token（大小写不敏感）至少有 1 条来自 `parse_chx_chr` 的 `models[].motions.references` 记录，可记录到 PAK#index、model 名、motion 顺序位置；原始 token 的大小写/重复次数如实保留；无缺失 token 仅由 regex 发现而权威解析未引用。**可证伪预测**：48/48 有权威来源记录且总 occurrence=权威 token 命中总数；否则 `hypothesis_only`。
- **H3（只读分类完备且互斥）**：按预注册词法族把 48 个 distinct 缺失 token 分类：`ef_*`、`l<数字>_*`、`m311/w311`、`w_*`、`m_*`、`n<数字>_*`、`p<数字>_*`；预测计数分别为 ef=1、l=17、m311/w311=2、w_*=8、m_*=8、n=11、p=1（合计 48）。同时每个 token 按来源 incidence（单/多 `.chx`、单/多 model、总出现次数）、PAK 分布、以及索引是否存在同 stem 其他扩展名/同族现有 `.anm` 兄弟逐项归类，所有 48 个必须被覆盖且互斥桶计数之和=48。若词法族计数或覆盖不成立 → `hypothesis_only` 并如实列出未分类/差异。

## 执行步骤

1. 写 `Saved/scratch/lxj680_missing_refs.py`：只读加载索引与全部 `.chx`，调用 `pfs.read_payload`（校验/SHA-256）与 `parse_chx_chr`；同时做独立 regex 复扫；对缺失 token 汇总每个 occurrence 的来源/PAK/model/顺序、原始 token 大小写、出现次数、来源 `.chx`/model 去重数。
2. 对 48 token 做索引关系只读统计：按 stem 精确匹配其他扩展名、按词法前缀找同族现有 `.anm` 数量/名字（仅统计事实，不猜测缺失原因）；输出有界 JSON 与表片段。
3. 写 `Docs/recon/chx-missing-anm-refs.md`：48 全名单与分类表、按来源/词法族/incidence 汇总、H1–H3 判定、覆盖/盲区、复现命令与期望。
4. 卡改 `done`，工作提交（报告+卡）后 handoff 写第 724 节并提交指针；跑门禁；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj680_missing_refs.py
# 期望关键行（exit 0；实际异常原样保留并解释）：
# CHX_BASELINE: files=1207 parse_errors=0 issues=0 models=1416 tokens=22020 distinct=3722
# MISSING: distinct=48 occurrences=<N> sources_chx=<N> sources_pak=<N>
# REGEX_EQUAL: True
# CLASS_COVERED: 48/48
# H1_VERDICT: verified
# H2_VERDICT: verified
# H3_VERDICT: verified
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

## 覆盖范围与盲区

- 覆盖：全量 1,207 个 `.chx` 的 motion `.anm` 引用（权威解析 + regex 复核）、48 个缺失 distinct token 的全部 occurrence 来源与只读分类、索引 stem/同族静态关系。
- 盲区：只证明 `.chx` 字符串引用与当前固定索引的匹配关系；不证明运行时加载/回退、不证明缺失由删除/改名/打包造成、不查外部来源；不解析 `.mod`/`.mtl` 语义；不处理 21 组同名 basename 的逐组详情（LXJ-681）；`BLK-001/002` 保持 open/不修。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删检查、改分类口径或非官方绕路掩盖；不进入提取。

## 交接

- 完成后：卡改 `done`；工作提交先入库；`Saved/scratch/handoff.json` 指向 `LXJ-680`，`py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 724 节并提交指针（`current.json` status=done, next_task=null）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 提交：工作/报告提交 `49003695`；验收：`py Saved\scratch\lxj680_missing_refs.py` exit 0，`CHX_BASELINE: files=1207 parse_errors=0 issues=88 models=1416 tokens=22020 distinct=3722`、`MISSING: distinct=48 occurrences=57 sources_chx=34 sources_pak=4 models=42`、`CLASS_COVERED: 48/48`、`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
- H1：**hypothesis_only**（预注册 issues=0 不成立；88 个 `.chx` 各 1 条声明数量不一致：87 model_count_mismatch + 1 motions_count_mismatch；非解析异常，其余 token/model/regex 基线全部复现）。
- H2 verified：48/48 有权威来源（57 occurrence、34 CHX、42 model、4 PAK；45 个 token 单一 occurrence，m311/w311 各 5 occurrence，p028_c_04 2 occurrence）；与 LXJ-677 缺失集合 `MISSING_SET_EQUAL: True`。
- H3 verified：48/48 覆盖；词法族 `ef_*`1/`l<digits>_*`17/`m311 w311`2/`m_*`8/`n<digits>_*`11/`p<digits>_*`1/`w_*`8；16 个同 stem `.chx` 存在且即源 CHX、32 个无同 stem 项；29/29 数字后缀 token 有现有 `.anm` 同前缀邻居。
- 偏差与风险：仅静态字符串/索引形态，不解释缺失原因或运行时语义；未改研究区/BLK-001/BLK-002，未写盘提取。完整证据：`Docs/NEXT-SESSION.md` 第 724 节 / `Docs/recon/chx-missing-anm-refs.md`。
