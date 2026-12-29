# 任务卡：LXJ-683（可验证的复刻就绪 · `.mod` 冻结样本只读导出与独立工具验证）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`f21ef1e5`。
> **本卡是合同**：只读解析 1 个已冻结 `.mod` 样本（`Character.pak#6628:w_face01.mod`），把派生文本（OBJ/MTL/manifest）导出到临时目录，并用仓库外的独立工具（trimesh）打开核对尺寸/计数/哈希与报告一致；不写盘解包原载荷、不进入批量提取、不运行游戏/编辑器、不修改研究区、不修改 `Docs/blockers.md`，`BLK-001`/`BLK-002` 保持 open。

## 唯一目标

在只读逆向已收口的基础上完成 `.mod` 一个冻结样本的“可验证的复刻就绪”证据：`Docs/recon/replica-ready-683-mod-export.md` 记录冻结样本（PAK/索引/大小/SHA-256）、只读解析器、导出物（OBJ/MTL/manifest）字节数与 SHA-256、计数、包围盒、独立工具安装/验证命令与期望、实际输出、覆盖与盲区；判定 `verified`（限本卡覆盖范围）；写本卡、hanoff 写 `Docs/NEXT-SESSION.md` 新节与 `current.json`，然后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 726 节
- `Docs/recon/mod-format-validation.md`（冻结样本 `w_face01.mod` 来源，第 34 行）
- `Docs/recon/payload-format-sampling.md`（只读 PAK 台账 helper 来源）
- `Docs/blockers.md`（仅只读核对 `BLK-001`/`BLK-002` 仍为 open）

## 允许修改

- `Docs/tasks/LXJ-683-mod-sample-export.md`
- `Docs/recon/replica-ready-683-mod-export.md`
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj683_*.py`（只读导出/验证脚本，不入库）
- 临时目录 `%TEMP%\lxg-replica-ready\lxg683\` 与 `%TEMP%\lxg-verify\site\`（导出物与独立工具 wheel，不入库）

## 禁止

- 不提取/不写盘解包任何原 payload（脚本只写派生文本）；不运行原作 exe/dll/游戏；不启动编辑器；不进入批量提取。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`；不修改 `Docs/recon/mod-format-validation.md`。
- 不把未导出字段（`NODE_TM` 变换、`v3Dir`、`ext_values`、`original_vertex=123` 差异、`mtl_index=0xFFFFFFFF` 语义）写成已验证；不把导出文本验证写成运行时/渲染验证；不把临时目录文件当入库产物。
- 不修改既有 LXJ-678–682 报告与研究区结论。

## 预注册核对项（判定只用 verified / hypothesis_only / blocked）

- **H1（样本冻结一致）**：以既有台账/报告重新核对样本 PAK/索引/名称/载荷大小/载荷 SHA-256，读取前后未变；只读 `read_payload` 不写原载荷。满足则 `verified`，否则 `blocked`。
- **H2（导出物可重现且计数/哈希自洽）**：只读解析器按既有 MOD 结构走完对象边界（字节 1488→7220，声明 5,732 B = 实走 5,732 B），导出 OBJ/MTL/manifest 到临时目录；报告期望块中的计数（127 顶点/202 面/127 UV/127 法线/2 面组）、canonical 哈希、包围盒与导出物 SHA-256 与 manifest 一致。满足则 `verified`，否则 `hypothesis_only`。
- **H3（独立工具核对一致）**：仓库外 `trimesh 5.2.6`（装入 `%TEMP%\lxg-verify\site`，不 import 项目解析器/导出器）能打开 OBJ，读出 127 顶点/202 面/127 UV/127 法线/2 面组，重算哈希与报告/导出器一致，且 OBJ 的 `mtllib`/MTL 引用自洽。满足则 `verified`，否则 `hypothesis_only`。

## 执行步骤

1. 读第 726 节、`mod-format-validation.md`、`payload-format-sampling.md` 与 `Docs/blockers.md` 边界段，不改写既有结论。
2. 写 `Saved/AgentScratch/lxj683_export_mod.py`（独立只读解析，只复用 PAK/台账 helper），运行并记录样本身份、MOD 头、mesh 头、面组、计数、canonical 哈希、包围盒、导出物字节数/SHA-256。
3. 写 `Docs/recon/replica-ready-683-mod-export.md`（含 `LXJ683-EXPECTED` 期望块与独立工具验证命令/期望）。
4. 写 `Saved/AgentScratch/lxj683_verify_mod.py`：从报告期望块取期望，重算文件 SHA-256、trimesh 打开/计数/包围盒/四类 canonical 哈希/MTL 引用；运行期望 `MOD_VERIFY: PASS`（exit 0），把实际输出写回报告。
5. 卡改 `done`，工作提交（报告+卡）后 handoff 写新节并提交指针；跑门禁；停止，不自动进入 `.tga`/`.anm`/批量提取/运行游戏。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py
# 期望关键行（exit 0）：
# MOD_VERIFY: tool=trimesh/5.2.6 numpy/2.3.5 report=replica-ready-683-mod-export.md
# MOD_VERIFY: opened=...\w_face01.mod.obj type=Trimesh geometry=w_face01 material=TextureVisuals
# MOD_VERIFY: counts vertices=127 faces=202 uvs=127 normals=127 groups=2 (obj_lines)
# MOD_VERIFY: sha256 obj_match=True mtl_match=True manifest_match=True
# MOD_VERIFY: hashes_match vertices=True uvs=True normals=True faces=True bounds_match=True
# MOD_VERIFY: PASS
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
bash Tools/log_scan.sh
# 期望：RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：`.mod` 冻结样本 `w_face01.mod` 的只读解析、OBJ/MTL/manifest 临时导出、字节数/SHA-256/计数/canonical 哈希/包围盒与报告对账、仓库外 trimesh 打开与核对、MTL 引用自洽。
- 盲区：不验证未导出字段（`NODE_TM` 变换、`v3Dir`、`ext_values`、`original_vertex=123` 语义、`mtl_index=0xFFFFFFFF` 含义）；不导出/不渲染 `w_face01.tif` 贴图；不证明游戏内坐标轴/法线归一化/RHI 路径；临时目录内容不入库，重建需重跑命令；只覆盖 1 个 `.mod` 样本，不代表其余 92 个 mesh 或 `.anm`/`.tga`/`.chx`；`BLK-001`/`BLK-002` 仍未决。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删断言或把未验证结论提升为 verified 以通过验收。

## 交接

- 完成后：卡改 `done`；工作提交先入库（报告+卡）；`Saved/AgentScratch/lxj683_handoff.json` 指向 `LXJ-683`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj683_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null，next_candidates 列出 `.tga`/`.anm`/最终定性后续卡与依据）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/replica-ready-683-mod-export.md` 记录 `w_face01.mod` 只读解析与导出物；H1/H2/H3 全部 `verified`（限本卡覆盖）。
- 导出：`w_face01.mod.obj` 19,678 B / `w_face01.mod.mtl` 119 B / `w_face01.mod.manifest.json` 3,417 B，均写入 `%TEMP%\lxg-replica-ready\lxg683\`；计数 127 顶点 / 202 面 / 127 UV / 127 法线 / 2 面组；`ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`。
- 独立验证：trimesh 5.2.6 打开 OBJ，计数/哈希/包围盒/MTL 引用全部一致，`MOD_VERIFY: PASS`（exit 0）。
- 边界：未进入批量提取、未运行游戏/编辑器、未改研究区与 `Docs/blockers.md`；`BLK-001`/`BLK-002` 保持 open 未修。
- 完整证据：`Docs/recon/replica-ready-683-mod-export.md` / `Docs/NEXT-SESSION.md` 第 727 节。
