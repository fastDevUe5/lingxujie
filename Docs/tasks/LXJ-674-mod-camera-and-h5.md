# 任务卡：LXJ-674（research_recon）

> 状态：`done`
> scope：`research_recon`；基线提交：`48ea7bd0`；前置：LXJ-673（`.mod` H1–H6 / v1 与 physique 覆盖）。

## 唯一目标

只读从 5,107 个 `.mod` 中找出 camera / camera_target 样本（有则各取 1–3 个，无则写“样本不存在”），验证其对象头/帧边界沿用 H1–H3 适用规则；同时把 H5 的 physique mesh 覆盖从 29 扩到至少 50（预注册目标累计 ≥60），确认骨骼/权重规则没有长尾例外；不写盘解包、不提取、不进入 `.anm`。

## 先读

- `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md` 第 717 节
- `Docs/recon/mod-format-coverage-2.md`、`Docs/recon/mod-format-coverage.md`
- `Saved/scratch/lxj673_scan_select.py`、`Saved/scratch/lxj673_verify.py`（沿用独立解析器口径，不替研究区补丁）
- `Docs/blockers.md`（BLK-001 只记录，不修）

## 允许修改

- `Docs/tasks/LXJ-674-mod-camera-and-h5.md`
- `Docs/recon/mod-camera-h5-coverage.md`
- `Docs/blockers.md`
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（由 handoff 写入新节）
- `Saved/scratch/lxj674_*.py`、`Saved/scratch/lxj674_*.json`（仅脚本与有界元数据）

## 禁止

- 不修改研究区 `client/`、`Reports/` 或任何期望哈希；不提取、不写盘解包、不运行游戏/编辑器、不进入 `.anm`。
- 不修改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`；不扩大任务、不猜字段语义。
- 判定只用 `verified` / `hypothesis_only` / `blocked`；无样本写“样本不存在”，不写成已验证。
- 同一问题两轮无新证据就停；BLK-001 保持 open。

## 执行步骤

1. **预注册选样（验证前冻结）**：
   - 全量只读深扫 5,107 个 `.mod`，统计 camera / camera_target 的文件行数与实例数；某类 0 样本则报告明确“样本不存在”。
   - camera / camera_target 各自从含该类对象的文件中按 `(payload_size, identity)` 排序，取分位 0% / 50% / 100% 的最多 3 个不同 identity（不足 3 个取全部）；允许与 H5 样本重叠。
   - H5：已有 LXJ-673 的 25 个 union 文件（29 个 physique mesh）。从 LXJ-673 未用的 `physique>0` 文件中，v1、v2 各自按 `(size, identity)` 排序取 0/25/50/75/100% 分位（每版最多 5 个、去重）；再对全体未用 `physique>0` 文件按同样的 size 分位依次补 5 个；若累计 physique mesh 仍 <60，则按 `identity` 顺序从未用 `physique>0` 文件补足至累计 ≥60。目标累计 ≥50（实际预注册 ≥60）。验证时将旧 25 个文件与本次新增去重合并，用本工程独立解析器复验，不 import 研究区解析器。
2. **写脚本并运行**：
   - `Saved/scratch/lxj674_scan_select.py`：全量深扫 + 冻结选样（只写元数据 JSON，不写载荷）。
   - `Saved/scratch/lxj674_verify.py`：独立解析器验证合并样本的 H1–H6 + H7（camera/camera_target 对象 base 后的 4B 尾长与对象帧精确到声明 size；H1/H2 必须通过，H3 仅在样本含 mesh 时 exercised，无 mesh 记 n/a）。
   - H8：累计 physique mesh ≥50（目标 ≥60）上 H5 绑定/权重规则全部通过；若发现例外，如实降级并记录具体 identity/对象。
3. **额外全量 H5 复核**：可行时用独立解析器对全部 5,107 个 `.mod` 做只读 H5 扫描（逐文件流式汇总，不保存载荷）；记录完成/失败与盲区，不把未完成写成通过。
4. **报告**：`Docs/recon/mod-camera-h5-coverage.md` 写全量计数、冻结样本表、H1–H3/H7/H8 预测—观察—判定、复现命令、只读证据与盲区；`Docs/blockers.md` 只追加本卡事实（BLK-001 不修）；卡末结果 ≤5 行并改 `done`。
5. **交接**：提交报告/blockers → 提交卡 → `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 718 节与 `current.json`（done）→ 收尾门禁。完成后停止，不进入 `.anm`。

## 验收命令与期望

```powershell
py Saved\scratch\lxj674_scan_select.py
# 期望：FULL_SCAN entries=17752 mods=5107 payload_bytes=274669124 readable=5107/5107 errors=0；
# CAMERA_ROWS: 8 CAMERA_INSTANCES: 8；CAMERA_TARGET_ROWS: 8 CAMERA_TARGET_INSTANCES: 8；
# H5_TARGET old_physique_meshes=29 new_files=14 new_physique_meshes=32 h5_cumulative_physique_meshes=61 target=60；
# UNION files=42 UNION_PHYSIQUE_MESHES=63；READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj674_verify.py
# 期望：SAMPLES union=42 blocked=0；CATEGORY camera 与 camera_target 的 H1/H2/H3/H5/H6/H7=verified、H4=not_exercised；
# H7 camera_objects=3 camera_target_objects=3 tail_bytes_expected=4 frame_issues=0；
# H8 prior=29 ... cumulative_physique_meshes=63 minimum=50 target_met=True verdict=verified；
# GLOBAL H1–H7 全 verified；READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj674_h5_full.py
# 期望（本卡实际发现长尾例外，未改阈值）：H5_FULL mods=5107 readable=5107 parse_errors=0
# files_with_physique=1876 physique_meshes=3281 physique_vertices=1137164 physique_bones=1052323；
# H5_FULL_CHECKS ... weight_sum_issues=2 binding_failures=0 failures_total=1；
# EXPECTED_MATCH: True；VERDICT: hypothesis_only；READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj674_weight_diag.py
# 期望：WEIGHT_SUM_FAILURES: 2；两处 weights [0.0,0.0]、sum 0.0、delta -1.0，
# vertex_index 1313/2582、object_name Costume_Wing_15；READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Tools\preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：全量 5,107 个 `.mod` 的索引/对象类型存在性；camera/camera_target 最多各 3 个样本的 H1/H2/H3(如适用)/H7；累计 ≥50（目标 ≥60）个 physique mesh 的 H5；可行时全量 physique H5 扫描。
- 盲区：只读、不验证运行时语义/渲染/材质语义/骨变换；若全量 H5 不执行，则长尾结论只覆盖样本；plane 仍 0 样本；不进入 `.anm`；不改研究区、不修 BLK-001。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么 / 证据 / 怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。若选样脚本显示某类全量 0 样本，直接写“样本不存在”，不造样本。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节，再用 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（字段见 `Tools/handoff.py` 头注释；工作区必须先干净）完成指针提交。
- 收尾门禁：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`待填（工作提交）`；验收：camera/target 各 3 文件 H1–H3/H7 verified、H5 样本 63 mesh H8 verified、全量 H5 为 `hypothesis_only`。
- camera/camera_target 各 8 行/8 实例；冻结的 3 个文件（均 v2，同一组）H1/H2/H3/H7 verified、frame_issues=0。
- H5 覆盖从 29 扩到 63 physique mesh（31 文件，union 42；≥50 且预注册 ≥60）；全量 3,281 mesh / 1,137,164 strip 中 `costume_wing_15.mod` 有 2 条 `[0.0,0.0]` 零权重条 → 全量普适 `hypothesis_only`，已登记 BLK-002，未改阈值。
- 只读 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；研究区干净；BLK-001 保持 open。
- 完整证据：`Docs/recon/mod-camera-h5-coverage.md` / `Docs/NEXT-SESSION.md` 第 718 节
