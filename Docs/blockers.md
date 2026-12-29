# Blockers

## BLK-001 `Docs/replica-manifest.json` 哈希不匹配（LXJ-671 只定位，不修）

- 状态：**open**（本卡禁止修研究区文件，也禁止改 `Tools/` 的期望哈希；仅登记来源）。
- 首次记录：2026-12-29，LXJ-671。
- 位置：哈希期望写在本工程 `Tools/replica_map_convert.py` 的 `INPUTS["Docs/replica-manifest.json"]`；
  实际被校验的文件是研究区 `C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json`
  （`research_path()` 把工程侧相对路径拼到研究区根；本工程根目录没有这个文件）。

### 观测值

| 项 | SHA-256 |
| --- | --- |
| 期望值（本工程 `Tools/replica_map_convert.py`） | `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a` |
| 研究区当前工作区文件（CRLF 字节） | `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08` |
| 研究区 HEAD 的 git blob（LF 字节） | `cee0baebfb79e3db142ce2414ed74fb6d88e6fc03b598c76a9164ce9bf4ff7af` |

- 研究区 `core.autocrlf=true`；当前文件 81,603 字节、2,442 行全部是 CRLF、无 BOM。
- 研究区 `git status --short` 干净（文件与 HEAD 内容一致，差异只来自 CRLF 检出归一化）。

### 来源已确认：期望哈希锁定在 4AD，当前内容来自 4AF

对研究区 manifest 全部历史版本的 git blob 分别计算 raw / LF / CRLF 三种字节的 SHA-256：

| 研究区提交 | 时间 | 提交标题 | git blob (LF) | CRLF 字节 | 与期望/当前匹配 |
| --- | --- | --- | --- | --- | --- |
| `17779c263fdd38fba0bcec48ff9b8e1b92b49e60`（当前 HEAD） | 2026-12-29 22:08:39 +08:00 | research: recover 15042016 AES key from MoyoI runtime key table and decode all CMHFile payloads (block 4AF) | `cee0baeb…` | `883c4cfb…` | 匹配**当前**工作区（CRLF） |
| `607c9f45a430bf5a3d1977b1f5daead6f8896802` | 2026-12-15 20:20:34 +08:00 | 研究区 4AD：解码 CMHFile/MOD/ANM/场景语义并推进 dispatch | `84a780fa…` | `96bfea43…` | 匹配**期望**哈希（CRLF） |

- 没有任何一个历史版本在 raw/LF 形式下等于期望值；加 BOM 的 LF/CRLF 变体也不匹配。
- 期望哈希是在本工程提交 `f3399f2ec9a1311513d61f4515142735289e9e8b`
  （2026-12-15 23:34:48 +08:00，`feat(map): LXJ-465 17 fixed-payload data side - ledgers + 105 STM glTF buckets + terrain glTF`）
  引入的，时间落在研究区 4AD（20:20）之后、4AF（12-29 22:08）之前。
- 4AF 提交同时修改了研究区 `Docs/replica-manifest.json`（`git show --numstat`：47 insertions / 93 deletions）
  以及 `Tools/build_replica_package.py`；即 manifest 内容确实随 4AF 更新，而不是单纯换行或拷贝损坏。
- 结论：**这不是本工程侧文件损坏，也不是哈希算法/解析 bug**；本工程期望值仍固定在 4AD manifest 的
  CRLF 工作区字节，而研究区在 4AF 更新了 manifest 内容。由于 `core.autocrlf=true`，当前工作区文件
  的哈希又与 git blob（LF）不同，形成两个容易混淆的哈希。

### 影响

- 依赖该期望值的哈希门禁会失败/阻塞（例如 `Tools/replica_map_convert.py` 的输入校验）；
  `py Tools/audit_data.py` 本轮报告 `Docs/replica-manifest.json` 期望 `96bfea…`、实际 `883c4cfb…`。
- 本卡只跑只读采样，没有修改任何资产；研究区 `git status` 保持干净。

### 未修原因与留给 owner 的决策

- LXJ-671 明确要求“**不要在本卡修，只记录到 blockers.md**”。研究区是独立 git 仓库，本卡也禁止改。
- 需要 owner 决定后续口径（不要直接盲改期望值）：
  1. 审查研究区 4AF 对 manifest 的 47/93 行变更，确认可接受后，再把本工程
     `Tools/replica_map_convert.py` 及同引用的转换/导入工具的期望值更新到新版本；
  2. 或在两边统一换行策略（例如对工作区文件按 LF 归一后哈希），并同步更新期望值；
  3. 另外，本工程 `Tools/replica_texture_import.py:62`、`Tools/replica_wav_import.py:93`、
     `Tools/replica_model_gltf.py:89`、`Tools/next_task.py:31` 也引用该 manifest 或同一约定；
     修复时应一起检查，避免只改一处。

### 可复现命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\trace_replica_manifest.py
py Saved\scratch\trace_manifest_eol.py
```

关键期望输出：

```text
expected       : 96bfea43…39c6a4a
current_sha256 : 883c4cfb…f1e08
revision 607c9f4…: raw=84a780fa… lf=84a780fa… crlf=96bfea43… expected_match=['crlf'] current_match=[]
revision 17779c2…: raw=cee0baeb… lf=cee0baeb… crlf=883c4cfb… expected_match=[] current_match=['crlf']
worktree_crlf_lines=2442 lf_lines=0 has_bom=False
research core.autocrlf='true'
worktree==CRLF(HEAD_blob)=True
```

- 两个脚本均只读（不写文件）：`trace_replica_manifest.py` SHA-256
  `5afe5eb9d7e2c7e4a5b4134f0240ac6cc70132cd933298413eb004c1ad24316b`，
  `trace_manifest_eol.py` SHA-256
  `53f739f7ea5bfe6370ea8de1671837d9632e51a77ad98743206a558f33ad5d64`。
- 脚本与证据摘录位于 `Saved/scratch/`（工程约定不入库）；本文件登记结论与复现路径。

## LXJ-672 覆盖复核（2026-12-29，只读）

- **BLK-001 未变，仍为 open**：本卡没有改研究区、`Tools/` 或期望哈希；上面的 4AD/4AF 结论继续有效。
- **本卡无新阻塞**：`.mod` 索引 5,107/5,107 可读、扫描错误 0；`version=1`、`physique>0`、非 mesh 帧三类样本均找到并验证。
- **plane 样本不存在不是阻塞**：全量 5,107 个 `.mod`、27,630 个 mesh 实例中 `(mesh_flag & 0xF) == 3` 的条目为 0（`plane_mods=0`、`plane_meshes=0`、`max_plane_count=0`）。按任务要求写“样本不存在”，不猜测 `12 + 100×plane_count` 的布局；若以后要验证该分支，需要新的样本来源或外部手段，另开任务。

## LXJ-673 覆盖加厚（2026-12-29，只读）

- **BLK-001 未变，仍为 open**：本卡未改研究区、`Tools/` 或期望哈希；上述 4AD/4AF 哈希结论继续有效。
- **本卡无新阻塞**：全量 5,107 个 `.mod` 深扫可读 5,107/5,107、错误 0；version=1 冻结 12 个样本，physique>0 冻结 15 个文件 / 28 个 physique mesh（联合 25 个文件、29 个 physique mesh）；H1–H6 全部 `verified`，`hypothesis_only` 0、`blocked` 0。
- **覆盖缺口（不是阻塞）**：v1 样本中 camera/camera_target 与 bone-only（无 mesh）无新候选；联合样本非 mesh 对象只有 bone/light（camera/camera_target 未在本卡出现）；plane 分支仍全量 0 样本；H5 仅在 29 个 physique mesh 上验证。若后续需要补齐这些路径，另开任务（不把“无样本”写成猜测结论）。
- **只读证据**：脚本只在 `Saved/scratch/` 写元数据 JSON/文本，未写载荷字节；未提取、未解包、未运行原作 exe/dll；研究区 `git status` 保持干净。报告：`Docs/recon/mod-format-coverage-2.md`。

## BLK-002 `.mod` 全量 H5 权重和长尾例外（LXJ-674，只读）

- 状态：**open**（只登记，不修）。本卡没有修改研究区、`Tools/`、期望哈希或任何容差；BLK-001 未变，仍为 open。
- 位置/现象：全量 5,107 个 `.mod` 中，`Character.pak#1074:costume_wing_15.mod`（version=2，28 个对象，2 个材质）的 mesh 对象 `Costume_Wing_15`（object ordinal 27、index 0；mesh vertex_count=2,965、faces=2,676、mesh_flag=16；physique_vertex=2,965、physique_bones=4,127）有 **2 条**非空 vertex strip 的权重和为 `0.0`：
  - `vertex_index=1313`：`bone_count=2`、`first_bone=1942`、`p_bone=[22,15]`、`weights=[0.0,0.0]`、`weight_sum=0.0`、`delta_from_1=-1.0`；
  - `vertex_index=2582`：`bone_count=2`、`first_bone=3639`、`p_bone=[22,15]`、`weights=[0.0,0.0]`、`weight_sum=0.0`、`delta_from_1=-1.0`。
- 全量扫描其余指标均 0 问题：`.mod` 5,107/5,107 可读、parse_errors=0；含 physique 文件 1,876、physique mesh 3,281、strip 1,137,164、bone 记录 1,052,323；empty_strips=0、vertex_bind_issues=0、weight_range_issues=0、binding_failures=0；仅 `weight_sum_issues=2`、失败文件 1 个。样本级 H5（LXJ-674 冻结的 63 个 physique mesh）仍为 `verified`；全量“权重和=1 无长尾例外”只能判 `hypothesis_only`，不能改写为 verified。
- 影响：H5 全量普适性结论被这两条零权重 strips 阻断；不能把“没有长尾例外”写成已验证，也不能为了通过而放宽/删除 0.001 容差。需要外部输入：反汇编 `SS3D+ForMuk.dll` 的加载/蒙皮路径，或运行时观察，确认 `bone_count=2` 且 `weights=[0.0,0.0]` 是否合法的未绑定顶点；由 owner 决定后续口径。
- 复现命令（均只读，`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`）：

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj674_h5_full.py
py Saved\scratch\lxj674_weight_diag.py
```

  关键期望：`H5_FULL ... weight_sum_issues=2 ... binding_failures=0 ... failures_total=1`、`EXPECTED_MATCH: True`、`VERDICT: hypothesis_only`；诊断输出 `WEIGHT_SUM_FAILURES: 2`，两处 `weights=[0.0, 0.0]` / `weight_sum=0.0` / `vertex_index=1313, 2582` / `object_name=Costume_Wing_15`。
- 其他只读证据：camera / camera_target 各 8 行/8 实例存在；冻结 3 个文件（`Map.pak#1935:login_bgall.mod`、`Character.pak#6667:w_face08.mod`、`NPC.pak#295:n002.mod`）的 H1–H3/H7 均 `verified`、`frame_issues=0`；H8 累计 63 个 physique mesh（≥50、预注册 ≥60）`verified`。研究区 `git status --short` 为空；报告：`Docs/recon/mod-camera-h5-coverage.md`。

### LXJ-675 P0 追加观察（2026-12-29，只读）

- **状态**：BLK-002 保持 **open**；BLK-001 未变，仍 open。本卡没有修改研究区、期望哈希或权重容差。
- **面索引编码（结构层）**：全量 5,107 个 `.mod` / 27,630 mesh / 36,040 face group 的 `faces×6` 字节按小端 uint16×3 解释，7,228,032 个索引 `out_of_range=0`、`degenerate=0`；`max_index=9701`，与 `faces×3` 严格一致（`INDEX_ENCODING: uint16_triples_le ... out_of_range=0 degenerate=0`）。这是结构层支持，不是运行时证明。
- **目标两顶点**：`Character.pak#1074:costume_wing_15.mod` 的 `Costume_Wing_15`（2,965 顶点）中，vertex 1313 被面引用 **2** 次、vertex 2582 被面引用 **1** 次；两者仍是 `bone_count=2`、`p_bones=[22,15]`、`weights=[0.0,0.0]`、`weight_sum=0.0`。该 mesh 2,965 个顶点全部被面引用（未引用 0）。
- **全量相关性**：3,281 个 physique mesh / 1,137,164 strip 中，零权重 strip 共 **2** 条，均被面引用、0 条未引用（`FULL: ZERO_WEIGHT_STRIPS=2 REFERENCED=2 UNREFERENCED=0`，`CORRELATION: all_referenced`）；`weight_sum_issues=2` 与这两条完全重合。全量 physique mesh 另有 221 个未引用顶点，但零权重 strip 不在其中。
- **解释边界**：这否定了“零权重顶点 = 未被面引用的孤立顶点”的假设；但不能判定 `[0.0, 0.0]` 是否合法未绑定顶点或加载器/蒙皮如何处理，仍需反汇编 `SS3D+ForMuk.dll` 或运行时观察。H5 全量仍 `hypothesis_only`，0.001 容差未改。
- **复现**（只读）：`py Saved\scratch\lxj675_zero_weight_refs.py`（期望含上述 INDEX_ENCODING / TARGET / ZERO_WEIGHT_VERTEX_* / FULL / CORRELATION 行，`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`）；报告：`Docs/recon/mod-zero-weight-vertex-refs.md`。

## LXJ-676 camera/camera_target 全量实例复核（2026-12-29，只读）

- **状态**：本卡无新阻塞。BLK-001 未变（仍 open）；BLK-002 未变（仍 open），未修改研究区、期望哈希或任何容差。
- **覆盖盲区闭合**：LXJ-674 全量扫描记下的 camera 与 camera_target 各 8 行/8 实例，全部落在同一组 8 个 v2 文件（每文件各 1 个 camera + 1 个 camera_target）。本次对全部 16 个实例逐一复核：H1–H3 文件级 8/8 `verified`、H7 逐实例 16/16 通过（`frame_issues=0`）、`blocked=0`。新增覆盖 5 个文件 `w285`、`w_face07`、`w_mandoo`、`w_wb`、`l402`（LXJ-674 只冻结了 `login_bgall`、`w_face08`、`n002` 三个文件）。
- **仍存盲区（不是阻塞）**：8 个文件全部是 version=2，故 H4（v1 骨 stride=32）在本类别仍未触发；4B 尾部只是结构长度验证，语义未解释；运行时行为未验证。不把“未触发”写成已验证。
- **只读证据**：`py Saved\scratch\lxj676_camera_full_coverage.py` 只写有界元数据 JSON（`Saved/scratch/lxj676_camera_coverage_result.json`），`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；研究区 `git status --short` 为空。报告：`Docs/recon/mod-camera-full-coverage.md`。
