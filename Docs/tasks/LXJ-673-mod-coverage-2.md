# 任务卡：LXJ-673（research_recon）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对；完成提交时卡可先改 `done`，随后 `handoff.py` 的指针提交把 `current.json` 改成 `done`）。
> scope：`research_recon`；基线提交：`1dd6d77a`。

## 唯一目标

只读加厚 `.mod` 的 `version=1` 与 `physique>0` 覆盖：`version=1` 至少取 10 个样本、`physique>0` 至少取 10 个 physique mesh（从全量 1,876 个含 physique 的 `.mod` 中选），沿用 H1–H6 假设—预测—观察格式独立验证；若某字段出现与 v2 不同的布局，明确记录差异并标 `hypothesis_only`，不强行套 v2 规则。不写盘解包，不修改研究区或游戏资产。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读）
- `Docs/tasks/LXJ-672-mod-format-coverage.md`、`Docs/recon/mod-format-coverage.md`、`Docs/blockers.md`
- `Saved/scratch/lxj672_scan.py`、`Saved/scratch/lxj672_verify.py`

## 预注册假设与样本规则（运行前写定）

- H1：文件头 28 字节（7×u32）；随后恰好 `material_num` 个材质块，每个为 marker `0x00F00000` + size `1444`（块长 1,452）；当 `object_num>0` 时首对象从 `28 + 1452×material_num` 开始且 marker 在已知集合。
- H2：从首对象起按每帧 `marker,size` 走 `object_num` 帧；每帧声明 size 与内部解析长度一致，末帧精确到 EOF。
- H3：mesh 尺寸 = 48 字节 mesh 头 + `12×vertex_count + 8×tex_count + 4×ext_count` + 每个面组 `28 + 6×faces + 8×h5 + 8×h6` + physique 头 12 字节 + `5×pv + stride×pb` + 尾块；尾块由 `(flag&0xF)==3`→`12+100×plane_count`、否则 `(flag&0xF0)!=0x30`→`12×vertex_count`、否则 0 决定。`version>=2` 骨记录 stride=44；`version=1` 由 H4 预测 stride=32。
- H4：`version=1` 的 physique 骨记录 stride 为 32 字节（与 v2 的 44 不同）；若按 44 读取每条多 12 字节并导致帧尾错位。
- H5：physique mesh 中 `pv` 条顶点记录为 `<BI>`（boneCount, firstBone），`firstBone+boneCount<=pb`；`pb` 条骨记录前 8 字节为 `<If>`（pBone, weight），weight 有限且 [0,1]、非空 strip 权重和 1±0.001；每个 pBone 解析到对象 index 表中的 bone 对象。
- H6：非 mesh 帧在对象 base 后固定尾长：light 24、camera 4、camera_target 4、bone 264，尾后精确到声明帧尾。
- **样本规则（验证前冻结）**：
  - `version=1`：从全量 2,680 个中取 **12 个**，优先排除 LXJ-672 已用 7 个样本。先按层各取 1（层内按 size、identity 最小）：① v1 physique>0 且含非 mesh；② v1 physique>0；③ v1 含 light；④ v1 含 camera/camera_target；⑤ v1 material_num>=2；⑥ v1 material_num==0；⑦ v1 mesh-only（含 mesh 且无任何非 mesh）；⑧ v1 bone-only（含 bone 且无 mesh）。再按 size 升序在剩余未用新样本的 0%、25%、50%、75%、100% 分位点补足 12；若仍有空缺，用剩余未用 v1 按 size、identity 升序补足。
  - `physique>0`：从全量 1,876 个含 physique 的 `.mod` 中取 **12 个文件**（优先排除 LXJ-672 已用样本）。层各取 1（层内按 size、identity 最小）：① v1 physique>0；② v2 physique>0；③ v1 physique>0 且含非 mesh；④ v2 physique>0 且含非 mesh；⑤ v1 material_num==0；⑥ v2 material_num==0；⑦ v1 physique_bones 最大；⑧ v2 physique_bones 最大；⑨ v1 pv>0 且 pb>0；⑩ v2 pv>0 且 pb>0；⑪ v1 size 最小；⑫ v2 size 最小。去重后按 size 升序在剩余新样本的 0%、25%、50%、75%、100% 分位点补足 12。每个 physique>0 文件至少含 1 个 physique mesh；若实际 physique mesh 总数 <10，追加剩余未用 physique 文件（按 size、identity）直到 ≥10 个 mesh，并记录。
  - 两类样本可重叠；对去重后的联合样本验证。样本选定后不因结果替换。
  - 若某字段出现与 v2 规则不同的布局：记录 observed 与 v2 规则的差异，涉及该字段的结论标 `hypothesis_only`，不得按 v2 规则硬判通过；H4 已预注册的 v1 32-byte stride 是预期差异，按 H4 自身验证。若样本不可读或无法解析，则该样本相关结论标 `blocked`。

## 允许修改

- 新增 `Docs/tasks/LXJ-673-mod-coverage-2.md`、`Docs/recon/mod-format-coverage-2.md`
- 更新 `Docs/blockers.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- 仅写 `Saved/scratch/lxj673_*` 的只读脚本与有界元数据输出（不入库）

## 禁止

- 不批量提取、不写盘解包、不修改研究区 `client/Tools/Reports/Docs`、不修改 `Source/Content/Config/Tools/Assets`；不运行原作 exe/dll。
- 不进入 `.anm`、不修 `BLK-001`、不改期望哈希/账本；不把未验证语义写成 verified；不构造/替换样本。
- 同一问题两轮无新证据即停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 写 `Saved/scratch/lxj673_scan_select.py`：只读全量重扫 5,107 个 `.mod`（载荷仅入内存），核对 PAK 记录头/名/偏移/大小/载荷 SHA-256 与台账，复核 version1=2,680、physique>0=1,876；按预注册规则冻结 v1 12 个 + physique 12 个文件，写入 `lxj673_samples.json`。
2. 写 `Saved/scratch/lxj673_verify.py`：读取冻结样本，独立解析器验证 H1–H6（不 import 研究区解析器）；逐样本/逐假设/分类别输出 verdict；捕获解析失败与 v1/v2 布局差异，按规则标 `hypothesis_only`/`blocked`；只写元数据 JSON。
3. 写报告 `Docs/recon/mod-format-coverage-2.md`（全量计数、冻结样本表、H1–H6 预测/观察/判定、v1 vs v2 差异、复现命令、盲区）；更新 `Docs/blockers.md`（BLK-001 未变；无新阻塞或记录新阻塞）。
4. 将卡改 `done`，提交报告/blockers/卡；用 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写 `current.json` 与 `NEXT-SESSION.md` 第 717 节；跑门禁后停止，不进入 `.anm`。

## 验收命令与期望

```powershell
py Saved\scratch\lxj673_scan_select.py
# 期望：PAK_INDEX: entries=17752 mods=5107 payload_bytes=274669124
# SCAN: readable=5107/5107 errors=0
# VERSIONS: version1=2680 version2=2427
# PHYSIQUE_POSITIVE_MODS: 1876
# RESEARCH_CLAIMS_MATCH: True
# SELECTED version1: files=12 fresh=11 ...
# SELECTED physique: files=15 physique_meshes=28 fresh=15 ...
# SELECTED union_unique: 25
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj673_verify.py
# 期望：SAMPLES: union=25 blocked=0
# CATEGORY version1: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified samples=12 physique_meshes=3 blocked=0
# CATEGORY physique: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified samples=15 physique_meshes=28 blocked=0
# GLOBAL: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified samples=25 blocked=0
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Tools\preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：全量 `.mod` 索引重新扫描的 version/physique 计数；v1 至少 12 个新样本、physique 至少 12 个文件的 physique mesh 的 H1–H6 结构验证；v1 与 v2 在 H4 stride 及其他实测字段上的差异记录。
- 盲区：样本仍非全量逐条 H5 权重/绑定验证；解析器语义（physique_alloc、骨变换、材质字段）与渲染未验证；`.anm`、提取不在本卡。若某字段布局与 v2 不同，只记录观测并标 `hypothesis_only`，不推断实际引擎语义。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。若出现无法用现有规则解析的样本，记录为 `hypothesis_only`/`blocked` 并保留真实输出，不强行套 v2 规则或伪造通过。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（未提交的交接不算完成）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`3696f749`；验收：`lxj673_scan_select.py` / `lxj673_verify.py` / `lxj673_exercise_counts.py` exit 0，scan readable=5107/5107、v1=2680、physique>0=1876；verify `SAMPLES: union=25 blocked=0`，H1–H6 全 `verified`（H1 25/25、H2 25/25、H3 24/24、H4 8/8、H5 16/16、H6 18/18）；卡内 `preflight` 期望 `PREFLIGHT: ready`（见第 717 节门禁）。
- 偏差与风险：v1 层 ④/⑧ 无新候选，层 ⑥ 复用 LXJ-672 `jansang.mod`；无新阻塞，BLK-001 仍 open；plane 全量 0 样本、本卡非 mesh 样本无 camera/camera_target、H5 仅 29 个 physique mesh 样本层。
- 完整证据：`Docs/NEXT-SESSION.md` 第 717 节 / `Docs/recon/mod-format-coverage-2.md`。
