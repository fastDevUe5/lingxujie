# 任务卡：LXJ-682（LXJ-678–681 只读逆向汇总与边界收口）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`449a7363`。
> **本卡是合同**：只读汇总 LXJ-678–681 已提交的结论、证据等级和未决边界；不重新解释载荷语义，不进入批量提取，不修改研究区，不修改 `Docs/blockers.md`，`BLK-001`/`BLK-002` 保持 open。

## 唯一目标

产出 `Docs/recon/reverse-678-682-summary.md`：把 LXJ-678 的全量 `.anm` 块链/关键帧边界、LXJ-679 的 8 个零关键帧样本、LXJ-680 的 `.chx` 48 个缺失引用、LXJ-681 的 21 组同名 basename 汇总为一张结论与判定矩阵，核对跨卡基线一致性和口径隔离，列明未决问题与 `BLK-001`/`BLK-002` 边界；完成第 726 节交接后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 722–725 节
- `Docs/recon/anm-full-structure-scan.md`
- `Docs/recon/anm-zero-keyframe-files.md`
- `Docs/recon/chx-missing-anm-refs.md`
- `Docs/recon/anm-duplicate-basenames.md`
- `Docs/blockers.md`（仅只读核对 BLK-001/BLK-002 仍为 open）

## 允许修改

- `Docs/tasks/LXJ-682-recon-summary-boundary.md`
- `Docs/recon/reverse-678-682-summary.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加第 726 节）
- `Saved/scratch/lxj682_*.py` / `*.json` / `*.md`（脚本、交接正文和 ABI 元数据；不入库）

## 禁止

- 不提取/不写盘解包任何 payload；不重新输出媒体文件；不运行原作 exe/dll/游戏；不启动编辑器。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`。
- 不把 `hypothesis_only` 改写成 `verified`；不把静态 SHA 相同写成运行时等价；不推断同名冲突成因、PAK 选择顺序、缺失成因或运行时回退；不进入批量提取。
- 本卡不新增逆向 payload 解析：只核对既有报告、既有只读 JSON 元数据和仓库边界状态。

## 预注册核对项（判定只用 verified / hypothesis_only / blocked）

- **C1（四卡结论与判定矩阵）**：四张报告存在；12 个预注册假设的判定与各自 JSON/报告完全一致，聚合为 **10 verified + 2 hypothesis_only + 0 blocked**；不得抹去 LXJ-678 H2 与 LXJ-680 H1 的 `hypothesis_only`。满足则 `verified`，否则 `hypothesis_only`。
- **C2（跨卡基线一致）**：固定索引 `entries=17752`、`.anm=4053` 在 LXJ-678/680/681 中一致；`.chx=1207`、models=1416、tokens=22020、distinct=3722、resolved=3674、missing=48 在 LXJ-680/681 中一致；LXJ-678 的 8 个零关键帧身份与 LXJ-679 冻结集逐项一致。满足则 `verified`，否则 `hypothesis_only`。
- **C3（边界与只读收口）**：四卡 `read_only_payload_files_written=0`；研究区 `git status --short` 为空；`Docs/blockers.md` 相对 HEAD 无改动且 BLK-001/BLK-002 标题仍在；报告列明未决边界且不把它们写成已解决。满足则 `verified`，否则 `blocked`。

## 执行步骤

1. 读取第 722–725 节、四张报告及 `Docs/blockers.md` 的边界段，不改写既有结论。
2. 写 `Saved/scratch/lxj682_consolidate.py`：只读加载 `Saved/scratch/lxj678_scan_result.json`、`lxj679_zero_result.json`、`lxj680_missing_refs_result.json`、`lxj681_duplicates_result.json` 与汇总报告，执行 C1–C3 断言并打印固定结果行；不访问/不解析 PAK payload，不写文件。
3. 写 `Docs/recon/reverse-678-682-summary.md`：四卡结论矩阵、全量块链与关键帧边界、零关键帧分类、48 缺失分类、21 同名组分类、跨卡一致性、未决边界台账与可复现命令。
4. 卡改 `done`，工作提交（报告+卡）后 handoff 写第 726 节并提交指针；跑门禁；停止。

## 验收命令与期望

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

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：四卡判定/数值/身份集的只读一致性；跨卡基线、零关键帧冻结集、`BLK-001`/`BLK-002` 文件与工作区边界状态的收口核对；未决边界的显式登记。
- 盲区：本卡不重新读取/解析 PAK payload，数值依赖前四卡已生成且随报告提交的只读元数据；不新增运行时证据、不证明哨兵语义、CHX 声明冲突成因、零关键帧成因、缺失成因、同名运行时选择或 SHA 相同语义等价；`BLK-001`/`BLK-002` 仍未决。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删断言或把未验证结论提升为 verified 以通过验收。

## 交接

- 完成后：卡改 `done`；工作提交先入库；`Saved/scratch/lxj682_handoff.json` 指向 `LXJ-682`，`py Tools/handoff.py --spec Saved/scratch/lxj682_handoff.json` 写第 726 节并提交指针（`current.json` status=done, next_task=null）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/reverse-678-682-summary.md` 汇总四卡结论；C1–C3 全部通过，12 个假设聚合 `verified=10 / hypothesis_only=2 / blocked=0`，不把两处 `hypothesis_only` 提升为 verified。
- 一致性：固定基线 `entries=17752 / .anm=4053 / .chx=1207` 跨卡一致；8 个零关键帧身份集与 SHA 一致；680/681 的 CHX token/distinct/resolved/missing 与 issues=88 一致。
- 边界：`BLK-001`/`BLK-002` 在 `Docs/blockers.md` 中保持 open、相对 HEAD 无改动；研究区 clean；四卡 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；未进入批量提取。
- 验收：`py Saved\scratch\lxj682_consolidate.py` → `VERDICT: PASS`；工作提交、handoff 第 726 节与门禁见交接记录。
- 完整证据：`Docs/NEXT-SESSION.md` 第 726 节 / `Docs/recon/reverse-678-682-summary.md`。
