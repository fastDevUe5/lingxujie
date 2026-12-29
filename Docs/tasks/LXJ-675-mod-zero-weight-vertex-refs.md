# 任务卡：LXJ-675（research_recon）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`research_recon`；基线提交：`6b9b31fa`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行** + 指向 NEXT-SESSION 节号；完整证据写报告文件。

## 唯一目标

只读完成 P0：先证明 `.mod` 面索引编码（`uint16×3` 小端三角形列表）在 5,107 个 `.mod` / 27,630 个 mesh 上成立；再判定 `Character.pak#1074:costume_wing_15.mod` 的 `Costume_Wing_15` 两个零权重顶点（1313、2582）是否被面索引引用；并对全量 physique mesh 统计“零权重 strip ↔ 未被任何面引用顶点”的相关性。输出报告并更新 blockers；不解包、不提取、不运行游戏、不修改研究区。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，当前第 718 节）
- `Docs/recon/mod-camera-h5-coverage.md`
- `Docs/blockers.md`（BLK-002）
- `Saved/scratch/lxj673_verify.py`、`Saved/scratch/lxj674_h5_full.py`（冻结独立解析器 / PAK 只读读取器）

## 允许修改

- `Docs/tasks/LXJ-675-mod-zero-weight-vertex-refs.md`
- `Docs/recon/mod-zero-weight-vertex-refs.md`
- `Docs/blockers.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（交接时由 `handoff.py` 追加）
- `Saved/scratch/lxj675*.py` / `lxj675*.json`（只写元数据，不入库）

## 禁止

- 不写盘解包/提取任何载荷；不运行原作 exe/dll；不修改研究区 `C:\Users\tk\Desktop\moxiang-study`。
- 不放宽/删除 0.001 权重和容差；不改期望哈希（BLK-001）；不进入 `.anm`；不猜 plane/camera 语义。
- 同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 复用本工程冻结独立解析器 `lxj673_verify.parse_mod_full` 和 PAK 只读读取器；对 `costume_wing_15.mod` 逐 face group 将 `faces×6` 字节按 uint16 LE×3 解释，统计索引范围/退化三角形/引用计数，定位顶点 1313、2582，并复核权重。
2. 写 `Saved\scratch\lxj675_zero_weight_refs.py`：全量扫描 5,107 个 `.mod`（校验 ledger 记录 sha256），对全部 27,630 mesh 校验 uint16 三元组索引 `index < vertex_count`；对全部 3,281 physique mesh 构造被面引用顶点集合，枚举 `bone_count>0` 且所有 weight=0.0 的零权重 strip，统计 referenced/unreferenced 与 weight_sum 异常，检查与未引用顶点的相关性。
3. 写报告 `Docs/recon/mod-zero-weight-vertex-refs.md`：编码判定证据与边界、目标顶点结果、全量计数/例外清单、与 BLK-002 关系、盲区（仅结构层，未证明运行时语义）。
4. 更新 `Docs/blockers.md` BLK-002（记录新观察，状态保持 open，除非有运行时证据）；填卡结果、提交、handoff。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj675_zero_weight_refs.py
# 期望：
# INDEX_ENCODING: uint16_triples_le ... meshes=27630 ... out_of_range=0
# TARGET: Character.pak#1074:costume_wing_15.mod mesh=Costume_Wing_15 ... referenced_vertices=2965 unreferenced_vertices=0
# ZERO_WEIGHT_VERTEX_1313_REFERENCED: True (ref_count=2)
# ZERO_WEIGHT_VERTEX_2582_REFERENCED: True (ref_count=1)
# FULL: ZERO_WEIGHT_STRIPS=2 REFERENCED=2 UNREFERENCED=0 (N=M+K)
# CORRELATION: all_referenced
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

## 覆盖范围与盲区

- 覆盖：结构层证明 face group 的 `faces×6` 字节按 uint16 LE×3 解释时全部索引落在 `[0, vertex_count)`；目标两个零权重顶点是否有面引用；全量 physique mesh 的零权重 strip 与未引用顶点关系；PAK 记录 sha256 与 ledger 一致。
- 盲区：不能证明运行时蒙皮/骨骼矩阵使用规则、零权重是否为合法未绑定顶点或加载器将如何处理（需反汇编/运行时）；不覆盖 `.anm`/plane；不修 BLK-001。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：`py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `0916a855`；验收：`py Saved\scratch\lxj675_zero_weight_refs.py` → exit 0，`INDEX_ENCODING: uint16_triples_le meshes=27630 ... out_of_range=0 degenerate=0`；`1313/2582` 均 referenced（ref_count=2/1）；`FULL 2/2/0`、`CORRELATION: all_referenced`、`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
- 偏差与风险：面索引编码结论仅结构层；零权重运行时语义未证明，BLK-002 保持 open、H5 全量仍 hypothesis_only；BLK-001 仍 open。
- 完整证据：`Docs/NEXT-SESSION.md` 第 719 节 / `Docs/recon/mod-zero-weight-vertex-refs.md`
