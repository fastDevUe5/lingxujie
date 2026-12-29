# 任务卡：LXJ-676（research_recon）

> 状态：`done`
> scope：`research_recon`；基线提交：`9f89cbb0`；前置：LXJ-674（camera/camera_target 各 8 行/8 实例，只验证了其中 3 个文件）、LXJ-675（BLK-002 P0，已完成）。
> 目标边界：只做只读结构复核，不进入 `.anm`、不提取/写盘解包、不运行游戏、不改研究区。

## 唯一目标

对全量 5,107 个 `.mod` 中出现的**全部** camera 与 camera_target 实例（已由 LXJ-674 全量扫描确认为各 8 行/8 实例）逐一做独立解析复核：对象头、对象帧边界、32B 非 mesh base、4B 尾部长度与声明 size/exact EOF；同时检查这些文件中的 mesh 帧沿用 H1–H3 的适用规则，闭合 LXJ-674 只冻结 3 个文件的覆盖盲区。不抽样、不扩展语义判断。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 719 节
- `Docs/tasks/LXJ-674-mod-camera-and-h5.md`、`Docs/recon/mod-camera-h5-coverage.md`
- `Saved/scratch/lxj674_samples.json`（`camera_files` / `camera_target_files` 已冻结全量文件元数据）
- `Saved/scratch/lxj673_verify.py`、`Saved/scratch/lxj674_verify.py`（本工程独立解析器；不 import 研究区解析器）
- `Docs/blockers.md`（BLK-001 只记录不修；BLK-002 保持 open）

## 允许修改

- `Docs/tasks/LXJ-676-camera-full-instance-coverage.md`
- `Docs/recon/mod-camera-full-coverage.md`
- `Docs/blockers.md`
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（由 handoff 写新节）
- `Saved/scratch/lxj676_*.py`、`Saved/scratch/lxj676_*.json`（只写有界元数据）

## 禁止

- 不修改研究区 `client/`、`Reports/`、任何期望哈希或容差；不提取、不写盘解包、不运行游戏/编辑器；不进入 `.anm`。
- 不修改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`；不扩大任务、不猜未证明的运行时语义。
- 判定只用 `verified` / `hypothesis_only` / `blocked`；无样本写“样本不存在”，不把“未验证”写成已验证。
- 不修改 H1–H3/H7 已冻结的规则来迁就结果；同一问题两轮无新证据就停止。

## 执行步骤

1. **冻结总体**：读取 `lxj674_samples.json` 的 `camera_files` / `camera_target_files`（LXJ-674 全量扫描输出），校验其中 camera 行数=实例数=8、camera_target 行数=实例数=8；把 union 文件视为本次总体，不抽样、不偏移。
2. **写独立校验脚本**：`Saved/scratch/lxj676_camera_full_coverage.py` 复用 `lxj673_verify.py` 的 `record_checksum` / `parse_mod_full`（不 import 研究区解析器）：
   - 对 union 中每个文件校验 PAK record/name/payload sha256 与冻结元数据（version/object_num/material_num/object_types 等）；
   - 对每个 `camera` / `camera_target` 对象记录 ordinal、index、name、marker、base_size、child_count、declared_payload_size、tail_bytes、frame_end、size_ok、4B 尾部原始十六进制；
   - 检查每个对象 `base_nonchildren + tail(4) == declared_payload_size` 且 `frame_end == 8 字节对象头起点 + 8 + size`；文件 exact EOF；
   - 同时复用文件级 H1–H6 结果（仅记录，不新判语义）；只写 `Saved/scratch/lxj676_camera_coverage_result.json` 与摘要输出。
3. **运行与判定**：逐实例通过数必须为 8/8（camera）与 8/8（camera_target）；H7 `frame_issues=0`；总体判定 `verified` 仅在全部实例通过时成立；任一失败或解析错误则如实 `blocked` 并记录具体 identity。
4. **报告与 blockers**：`Docs/recon/mod-camera-full-coverage.md` 写冻结总体表、全部实例明细、H1–H3 文件级结果、H7 逐实例结果、复现命令、只读证据与盲区；`Docs/blockers.md` 只追加“camera 覆盖盲区已闭合/未闭合”与 BLK-001/002 状态，不修任何哈希。
5. **交接**：卡置 `done`、提交报告/blockers、提交卡、handoff 写第 720 节与 `current.json`（done），跑收尾门禁；完成后停止，不进入 `.anm`。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj676_camera_full_coverage.py
# 期望 exit 0，含：
# CAMERA_ROWS: 8 CAMERA_INSTANCES: 8；CAMERA_TARGET_ROWS: 8 CAMERA_TARGET_INSTANCES: 8
# FILES: union=... blocked=0
# H7: camera_objects=8 camera_target_objects=8 tail_bytes_expected=4 frame_issues=0
# CAMERA_FULL_VERDICT: verified；CAMERA_TARGET_FULL_VERDICT: verified
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Tools\preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：LXJ-674 全量扫描确认存在的全部 8 个 camera + 8 个 camera_target 实例；其所在文件的对象头、帧边界、4B 尾部、声明 size、exact EOF，以及这些文件内的 mesh 帧规则。
- 盲区：只验证结构/字节布局，不验证相机行为、投影矩阵、运行时绑定或渲染语义；不验证未出现在全量索引中的对象类型；不开 `.anm`、不触碰研究区或 BLK-001/002 的修复。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么 / 证据 / 怀疑原因 A/B/C）；不得改阈值、删检查或改期望来掩盖失败。若某个实例解析失败，报告精确 identity 并标 `blocked`，不猜。

## 交接

- 完成后：结果写入 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再运行 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写新节与 `current.json` 并做指针提交。
- 收尾门禁：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`fc03d1ee`（报告 + blockers）、本卡提交随后；验收：`py Saved\scratch\lxj676_camera_full_coverage.py` exit 0，`FILES: union=8 blocked=0`、`H7: camera_objects=8 camera_target_objects=8 tail_bytes_expected=4 frame_issues=0`、`CAMERA_FULL_VERDICT: verified` / `CAMERA_TARGET_FULL_VERDICT: verified`。
- 偏差与风险：8 个文件全为 v2，H4（v1 骨 stride）在该类别未触发，标 `not_exercised`；4B 尾部语义未解释；只做结构验证。BLK-001/BLK-002 未变，仍 open；未进入 `.anm`。
- 完整证据：`Docs/NEXT-SESSION.md` 第 720 节 / `Docs/recon/mod-camera-full-coverage.md`。
