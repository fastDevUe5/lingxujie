# LXJ-675：`.mod` 零权重顶点是否被面引用（只读 P0 验证）

日期：2026-12-29
范围：`Character.pak#1074:costume_wing_15.mod` 的目标 mesh + 全量 5,107 个 `.mod` 的结构层相关性扫描。
性质：**只读**。没有解包/提取到磁盘、没有运行原作 exe/dll、没有修改研究区，也没有改权重和容差。

## 1. 结论摘要

| 项 | 结果 |
| --- | --- |
| 面索引编码 | **支持假设**：face group 的 `faces×6` 字节按 **uint16 小端 × 3** 解释为三角形列表；全量 5,107 `.mod` / 27,630 mesh / 36,040 face group / 2,409,344 face / 7,228,032 index 中 `out_of_range=0`、`degenerate=0`。这是结构层判定，不是运行时证明。 |
| 目标顶点 1313 | **被面引用**：引用次数 **2**；权重 `[0.0, 0.0]`，`bone_count=2`、`p_bone=[22, 15]`、`sum=0.0`。 |
| 目标顶点 2582 | **被面引用**：引用次数 **1**；权重 `[0.0, 0.0]`，`bone_count=2`、`p_bone=[22, 15]`、`sum=0.0`。 |
| 目标 mesh 顶点覆盖 | `Costume_Wing_15`：`vertex_count=2,965`，被面引用顶点 **2,965**，未引用顶点 **0**。 |
| 全量零权重 strip | **2 条**（就是上述两条）；被面引用 **2**，未被引用 **0** → `CORRELATION: all_referenced`。 |
| 全量 weight_sum 异常 | 2 条，均被面引用；与零权重 strip 完全重合。 |
| 全量未引用顶点 | 3,281 个 physique mesh 中合计 **221** 个未引用顶点；它们**不包含**这两条零权重 strip 的顶点。 |
| H5 全量判定 | 不变：仍为 `hypothesis_only`；`0.001` 权重和容差没有修改。 |
| P0 结论 | “零权重 = 孤立/未被面引用的顶点”这个假设被否定；两个零权重顶点确实参与了三角形。零权重是否合法、加载/蒙皮时如何处理，仍需反汇编或运行时证据（BLK-002 保持 open）。 |

## 2. 面索引编码（H9，结构层）

**假设**：每条 face group 在 28 字节头之后，先放置 `faces×6` 字节的索引数据，按小端 `uint16×3`（每面 3 个顶点索引）解释；随后才是 `uv1`/`uv2` 数据（各 `count×8` 字节，本批样本这两个计数均为 0）。

**可证伪预测**：如果编码正确，全量每个 mesh 的每个面组都应满足：

1. 每个索引 `< vertex_count`（不出现越界顶点号）；
2. 每个三角形 3 个索引，`index 总数 = 3 × faces`；
3. 没有退化三角形（三点中有重复索引）的话，退化计数应为 0（非编码必要条件，但强烈支持三角形语义）。

**观察值**（`py Saved\scratch\lxj675_zero_weight_refs.py`）：

```text
INDEX_ENCODING: uint16_triples_le meshes=27630 groups=36040 faces=2409344 indices=7228032 max_index=9701 out_of_range=0 degenerate=0
EXPECTED_MATCH: True details={"faces": true, "meshes": true, "mods": true, "physique_meshes": true}
INDEX_OK: True parse_errors=0
```

- 2,409,344 face 与 7,228,032 index 满足严格 3 倍关系；`max_index=9701`；全量 0 越界、0 退化三角形。
- 编码假设只到“结构层成立”；没有反汇编验证加载器如何消费这些索引。

## 3. 目标 mesh：`Costume_Wing_15`

- 记录：`Character.pak#1074:costume_wing_15.mod`，PAK 条目 `payload_offset=262298042`，`payload_size=327209`，`payload_sha256=d28139aa27060c315eb6d5d2052ca951b9a30e19b48c31919c280a3f313578a5`。
- mesh：object ordinal 27、index 0、`Costume_Wing_15`；`vertex_count=2965`、`faces=2676`、`mesh_flag=16`、`physique_vertex=2965`、`physique_bones=4127`、bone stride 44。
- face group：
  - group 0：头 `(material=1,index=1,faces=1382,max_faces=1382,vertex_index_num=0,uv1=0,uv2=0)`；`faces×6=8292` 字节，索引范围 `1096..2964`，不同索引 1,656 个。
  - group 1：头 `(material=0,index=0,faces=1294,max_faces=1294,vertex_index_num=0,uv1=0,uv2=0)`；`faces×6=7764` 字节，索引范围 `0..2949`，不同索引 1,309 个。
- 合计：2,676 面 / 8,028 个 uint16 索引；**被引用顶点 2,965**（等于 `vertex_count`），未引用顶点 0；`out_of_range=0`、`degenerate=0`。
- 零权重顶点：

| vertex_index | 面引用次数 | bone_count | first_bone | p_bones | weights | weight_sum |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| 1313 | 2 | 2 | 1942 | `[22, 15]` | `[0.0, 0.0]` | 0.0 |
| 2582 | 1 | 2 | 3639 | `[22, 15]` | `[0.0, 0.0]` | 0.0 |

**判定**：`ZERO_WEIGHT_VERTEX_1313_REFERENCED=True (ref_count=2)`，`ZERO_WEIGHT_VERTEX_2582_REFERENCED=True (ref_count=1)`。两者都不是孤立顶点。

## 4. 全量零权重 strip ↔ 未引用顶点相关性

扫描全部 5,107 个 `.mod`（5,107/5,107 可读、0 parse errors、ledger 记录 sha256 校验通过）得到：

```text
FULL: ZERO_WEIGHT_STRIPS=2 REFERENCED=2 UNREFERENCED=0 (N=M+K)
CORRELATION: all_referenced
FULL_WEIGHT_SUM_ISSUES: 2 referenced=2 unreferenced=0
FULL_PHYSIQUE: meshes=3281 physique_vertices=1137164 unreferenced_vertices=221
```

- 3,281 个 physique mesh、1,137,164 个 strip 中，只有 **2** 条 strip 的全部权重为 `0.0`；两者都被面引用。全量 `weight_sum` 异常（`|sum-1| > 1e-3`）也只有这 2 条，且均 referenced。
- 全量 physique mesh 中另有 **221** 个未被任何面引用的顶点；但零权重 strip 不落在这些顶点上（`UNREFERENCED=0`）。
- **可证伪假设 H10**：“零权重 strip 是孤立/未引用顶点的副产物” → 预测零权重顶点应未被面引用或 `CORRELATION: all_unreferenced/mixed`。观察值否定该假设（`all_referenced`，目标顶点 1313/2582 分别被引用 2/1 次）。
- 该结果解释了 `weight_sum_issues=2` 的位置，但不证明零权重是合法蒙皮状态；BLK-002 保持 open，H5 全量仍为 `hypothesis_only`。

## 5. 复现

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj675_zero_weight_refs.py
```

期望关键输出：

```text
INDEX_ENCODING: uint16_triples_le meshes=27630 groups=36040 faces=2409344 indices=7228032 max_index=9701 out_of_range=0 degenerate=0
TARGET: Character.pak#1074:costume_wing_15.mod mesh=Costume_Wing_15 vertices=2965 faces=2676 indices=8028 referenced_vertices=2965 unreferenced_vertices=0 out_of_range=0 degenerate=0
ZERO_WEIGHT_VERTEX_1313_REFERENCED: True (ref_count=2)
ZERO_WEIGHT_VERTEX_2582_REFERENCED: True (ref_count=1)
FULL: ZERO_WEIGHT_STRIPS=2 REFERENCED=2 UNREFERENCED=0 (N=M+K)
CORRELATION: all_referenced
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

辅助诊断（同一 payload 的 face group 原始头/十六进制前缀与权重）：`py Saved\scratch\lxj675_inspect.py`。

## 6. 覆盖与盲区

- **覆盖**：全量 27,630 mesh 的 uint16 三元组索引范围与退化计数；目标 mesh 的 face group 头、索引引用计数、两个零权重顶点权重；全量 3,281 physique mesh 的零权重 strip 与未引用顶点相关性；PAK 记录与 ledger 的 sha256 一致性。
- **盲区**：不能证明运行时蒙皮/骨骼矩阵使用规则，不能证明 `[0.0, 0.0]` 是否是合法未绑定状态，也不能证明加载器是否会将它们跳过/报错（需反汇编 `SS3D+ForMuk.dll` 或运行时观察）；不覆盖 `.anm`、不验证 plane 分支、不修 BLK-001（manifest 期望哈希口径）。
- **只读证据**：`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；脚本只在 `Saved/scratch/` 写元数据 JSON（`lxj675_zero_weight_refs_result.json`）；研究区 git 状态保持干净。脚本未导入研究区解析器，复用本工程冻结独立解析器 `lxj673_verify.parse_mod_full`。

## 7. 登记与下一步

- `Docs/blockers.md` 的 **BLK-002 保持 open**，追加本次结构层证据：零权重 strip 不是未引用顶点；仍需外部输入（反汇编/运行时）确认语义。
- BLK-001（manifest 期望哈希/EOL 口径）不受影响，仍 open。
- 不进入 `.anm`；下一步由 owner 决定是否开 P1（BLK-001 口径）或外部反汇编卡。
