# 任务卡：LXJ-671（research_recon）

> owner：`lead`；执行级别：`L2 核心`（只读侦察）。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对；完成提交时卡可先改 `done`，指针提交随后把 `current.json` 改 `done`）。
> scope：`research_recon`；基线提交：`405a599f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。卡正文控制在约 1 页，引用细节用「先读」指向。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

基于 LXJ-670 的 3 个 `.mod` 样本（`Character.pak` #6628/#3403、`Map.pak` #24），对 2–3 个可证伪的结构假设做只读验证，逐项给出 `verified` / `hypothesis_only` / `blocked` 判定与可复现命令/输出摘要；同时确认 `Docs/replica-manifest.json` 哈希不匹配的来源并只记录到 `Docs/blockers.md`。不提取、不写盘解包、不修 manifest、不进入 `.anm`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读，不通读历史）
- `Docs/recon/payload-format-sampling.md` §4.1（3 个 `.mod` 首 128 字节与未验证假设 H-MOD-1..4）
- 研究区只读参考：`C:\Users\tk\Desktop\moxiang-study\Tools\model_animation_semantics.py` 与 `Docs/NEXT-SESSION.md` 第 32 节（4AD）。研究区仅作为参照，本卡验证脚本独立实现，不调用其 MOD 解析器作为“真值”。

## 允许修改

- `Docs/tasks/LXJ-671-mod-p0-hypotheses.md`
- `Docs/recon/mod-format-validation.md`（本卡报告）
- `Docs/blockers.md`（新建或追加，仅记录 manifest 哈希不匹配来源）
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（只通过 `Tools/handoff.py` 写交接）
- `Saved/scratch/` 下的只读采样脚本与元数据输出（不入库）

## 禁止

- 不批量提取、不写盘解包、不运行原程序、不修改研究区 `client/`、`Tools/`、`Reports/`、`Docs/` 任何文件。
- 不修 `Docs/replica-manifest.json`，不改 `Tools/replica_map_convert.py` 的期望哈希，不扩大任务。
- 不进入 `.anm` 格式；不对运行时/渲染/动画播放作结论；不将“字段结构”写成“运行时语义已验证”。
- 同一假设连续 3 次实验无新可验证信息就停，标 `needs_external_input` 并写清所需外部手段（如反汇编 `SS3D+ForMuk.dll` 加载函数）。
- 不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）；批量资产规则不适用（本卡不碰 UE 资产）。

## 执行步骤

1. 写卡并把 `Docs/workflow/current.json` 置为 `in_progress`；提交建卡提交后再开始测量。
2. 写 `Saved/scratch/mod_format_hypotheses.py`：只读 3 个样本的完整载荷到内存（逐条校验 PAK 记录头/名字/偏移与 `payload_sha256`），不写任何载荷文件；独立检查 H1/H2/H3，输出逐样本观察和判定，只写 `Saved/scratch/` 元数据 JSON。
3. 运行脚本，记录可复现命令与 stdout 摘要；如假设失败，保留真实结果，不调整假设去迎合结果。
4. 写 `Saved/scratch/trace_replica_manifest.py`（或等价只读命令）追踪 `C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json` 在 git 历史中的 SHA-256 变化、`build_replica_package.py` 生成来源与 expect 值 `96bf…` 的引入时间；结论只写入 `Docs/blockers.md`。
5. 写 `Docs/recon/mod-format-validation.md`（假设、预测、命令、观察、判定、盲区、下一步），跑验收与门禁，卡改 `done`，工作提交后用 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 715 节交接。

## 验收命令与期望

```powershell
py Saved\scratch\mod_format_hypotheses.py
# H1_HEADER_MATERIAL: verified (3/3 samples)
# H2_OBJECT_BLOCKS_EOF: verified (3/3 samples)
# H3_MESH_COUNTS_SIZE: verified (3/3 samples)
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\trace_replica_manifest.py
# expected 96bfea… / current 883c4cfb… / matching_expected_revisions: none
py Saved\scratch\trace_manifest_eol.py
# 607c9f4… expected_match=['crlf']; 17779c2… current_match=['crlf']; worktree==CRLF(HEAD_blob)=True
py Tools\replica_map_convert.py --verify-inputs
# HASH MISMATCH: Docs/replica-manifest.json expected 96bfea… got 883c4cfb…（EXIT=1；本卡不修）
```

（`preflight` 要求本节有至少一个 fenced code block；命令必须可原样复制。以实际脚本输出为准更新本卡。）

## 覆盖范围与盲区

- 覆盖：3 个 LXJ-670 `.mod` 样本的完整内存解析、块边界/计数/字段偏移的可证伪预测检验；哈希不匹配的研究区 git 事实来源。
- 盲区：仅 3 个样本的判定不等于全量 5,107 `.mod` 的独立验证；字段的运行时加载/渲染/动画语义未验证；哈希来源只定位到文件与提交，不改研究区或工程台账；`.anm` 不在本卡。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖；连续 3 次实验没有产生新可验证信息则标 `needs_external_input`，写明所需外部手段。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`65b1c4ec`（报告+blockers）；验收：`py Saved\scratch\mod_format_hypotheses.py` → H1/H2/H3 均 `verified (3/3 samples)`、96/96 mesh、EXIT=0；`trace_manifest_eol.py` → expected `96bfea…` = 4AD CRLF、current `883c4cfb…` = 4AF HEAD CRLF，EXIT=0。
- 偏差与风险：仅 3 样本/96 mesh（均 version=2、physique=0；非 mesh/plane/zero-material 未覆盖）；`needs_external_input` 未触发；`replica_map_convert.py --verify-inputs` 仍 `HASH MISMATCH` EXIT=1（既存 BLK-001，未修，待 owner）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 715 节 / `Docs/recon/mod-format-validation.md` / `Docs/blockers.md`。
