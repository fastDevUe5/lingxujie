# 任务卡：LXJ-672（research_recon）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对；完成提交时卡可先改 `done`，随后 `handoff.py` 的指针提交把 `current.json` 改成 `done`）。
> scope：`research_recon`；基线提交：`2d90dede`。

## 唯一目标

对 17,752 条 PAK 索引中的 5,107 个 `.mod` 做只读全量筛查，定位 **version=1、physique>0、非 mesh 帧、plane** 四类未覆盖路径各 1–3 个样本（若某类样本不存在则明确写“样本不存在”），沿用 H1/H2/H3 的假设—预测—观察格式独立验证；输出 `Docs/recon/mod-format-coverage.md`，判定只允许 `verified` / `hypothesis_only` / `blocked`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读）
- `Docs/recon/mod-format-validation.md`、`Docs/blockers.md`
- `Saved/scratch/mod_format_hypotheses.py`

## 预注册假设与样本规则（运行前写定）

- H1：28 字节 7×u32 文件头 + `material_num` 个「marker `0x00F00000` + size 1444」材质块，首对象在 `28 + 1452×materials`。
- H2：对象帧由 marker/size 定界，数量等于 header[1]，末帧精确到 EOF。
- H3：mesh 尺寸 = 36 + 顶点/纹素/ext + Σ面组(28+6×faces+8×h5+8×h6) + physique(12+5×pv+stride×pb) + tail；tail 按 `(flag&0xF)==3` 取 `12+100×planes`，否则 `(flag&0xF0)!=0x30` 取 `12×vertex_count`，否则 0；version>=2 时 bone stride=44，**version=1 时预测 stride=32**（H4）。
- H5（physique>0）：pv 条顶点记录为 5 字节 `<BI>`（boneCount, firstBone），`firstBone+boneCount<=pb`；pb 条骨记录按 stride 解码 `<If>`（pBone, weight），weight 有限、在 [0,1]，每条非空 strip 权重和 = 1.0±0.001；pBone 必须是实际存在的 bone 对象 index。
- H6（非 mesh 帧）：payload = base(4+184+8+128+4×childCount) + 固定尾部：light 24、camera 4、camera_target 4、bone 264；帧总长等于 size 前缀且逐帧到 EOF。仅验证字节边界与固定尾长，不推断内部语义。
- H7（plane）：若 mesh flag 低 4 位为 3，则在 physique 之后读取 `u32 plane_count`，尾部字节数为 `12 + 100×plane_count`，且 mesh 精确结束于对象声明边界；不推断 100 字节内部字段语义。
- 样本规则：先全量只读扫描 5,107 个 `.mod` 统计每类候选数；每类按「最小文件优先 + 覆盖 version=1/2、空白对象、mesh-only、含骨骼/physique、不同非 mesh 类型」选 1–3 个。全量扫描为 0 的类别写“样本不存在”，不猜。样本选定后不再替换以拟合结果。

## 允许修改

- 新增 `Docs/tasks/LXJ-672-mod-format-coverage.md`、`Docs/recon/mod-format-coverage.md`
- 更新 `Docs/blockers.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- 仅写 `Saved/scratch/lxj672_*` 的只读脚本与有界元数据输出（不入库）

## 禁止

- 不批量提取、不写盘解包、不修改研究区 `client/Tools/Reports/Docs`、不修改 `Source/Content/Config/Tools/Assets`；不运行原作 exe/dll。
- 不进入 `.anm`、不修 `BLK-001`、不改期望哈希/账本；`blocked` 只用于样本无法读取；不把未验证语义写成 verified。
- 同一问题两轮无新证据即停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。

## 执行步骤

1. 写 `Saved/scratch/lxj672_scan.py`：从固定 PAK 与 `pak-entries.jsonl` 只读扫描全部 5,107 个 `.mod`（载荷仅入内存），核对记录头/名字/大小/偏移/sha256，统计 version、object 类型、physique、plane、errors，按预注册规则选样本。
2. 写 `Saved/scratch/lxj672_verify.py`：对冻结样本独立执行 H1/H2/H3 与 H4–H7（不 import 研究区 MOD 解析器），输出每类 verdict 与聚合观察；只写有界元数据 JSON/日志到 `Saved/scratch/`。
3. 写报告 `Docs/recon/mod-format-coverage.md`（全体计数、样本表、每假设预测/观察/判定、复现命令、盲区、失败与修正）；更新 `Docs/blockers.md`（无新阻塞则说明 BLK-001 未变）。
4. 将卡改 `done`、提交工作与卡；用 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写 `current.json` 与 `NEXT-SESSION.md` 新节（应为第 716 节），跑门禁后停止。

## 验收命令与期望

```powershell
py Saved\scratch\lxj672_scan.py
# PAK_INDEX: entries=17752 mods=5107 payload_bytes=274669124
# SCAN: readable=5107/5107 errors=0
# VERSIONS: version1=2680 version2=2427
# PLANE: mods=0 meshes=0 plane_count_positive_meshes=0 max_plane_count=0
# SAMPLES plane: NO_SAMPLE (样本不存在)
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Saved\scratch\lxj672_verify.py
# HYPOTHESIS H1: verified (7/7 exercised samples pass)
# HYPOTHESIS H2: verified (7/7 exercised samples pass)
# HYPOTHESIS H3: verified (6/6 exercised samples pass)
# HYPOTHESIS H4: verified (1/1 exercised samples pass)
# HYPOTHESIS H5: verified (4/4 exercised samples pass)
# HYPOTHESIS H6: verified (5/5 exercised samples pass)
# HYPOTHESIS H7_PLANE: 样本不存在 (plane_mods=0, plane_meshes=0, scanned_mods=5107, mesh_instances=27630)
# CATEGORY plane: 样本不存在
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
py Tools\preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：5,107 个 `.mod` 的文件头/对象边界/计数与全量类别计数；四类路径各 1–3 个样本的 H1–H7 结构验证；PAK 记录与 ledger 的完整性交叉核对。
- 盲区：样本只验证结构，不运行客户端；plane 内部 100 字节、非 mesh 尾部内部字段、physique 权重语义只测到预测的字节布局与自洽条件；`.anm` 与提取不在本卡。⚠️ 模板要求的可复现命令在脚本落盘后若输出行有偏差，会在卡结果中记录真实输出。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。若某类在全量扫描确为 0，按用户要求写“样本不存在”，不构造样本。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（未提交的交接不算完成）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`25e11b6d`（报告+blockers）、`075171de`（建卡）；验收：`H1–H6 verified；H7 plane 样本不存在；PAK 索引 5,107/5,107、错误 0；READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；偏差与风险：plane 无样本，H5/H6 为样本层验证，未外推全量。
- 完整证据：`Docs/recon/mod-format-coverage.md` / `Docs/NEXT-SESSION.md` 第 716 节。
