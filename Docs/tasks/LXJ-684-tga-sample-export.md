# 任务卡：LXJ-684（可验证的复刻就绪 · `.tga` 冻结样本只读导出与独立工具验证）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`e749c4d5`。
> **本卡是合同**：只读解析 1 个已冻结 `.tga` 样本（`Character.pak#1001:fx02.tga`），把派生图像（PNG）与 manifest JSON 导出到临时目录，并用仓库外的独立工具（Pillow，DSH 捆绑 Python 自带）打开核对尺寸/帧数/哈希与报告一致；不写盘解包原载荷（不导出 `.tga` 原字节）、不进入批量提取、不运行游戏/编辑器、不修改研究区、不修改 `Docs/blockers.md`，`BLK-001`/`BLK-002` 保持 open。

## 唯一目标

在只读逆向已收口的基础上完成 `.tga` 一个冻结样本的“可验证的复刻就绪”证据：`Docs/recon/replica-ready-684-tga-export.md` 记录冻结样本（PAK/索引/大小/SHA-256）、只读解析器、导出物（PNG/manifest）字节数与 SHA-256、尺寸/像素哈希、独立工具安装/验证命令与期望、实际输出、覆盖与盲区；判定 `verified`（限本卡覆盖范围）；写本卡、handoff 写 `Docs/NEXT-SESSION.md` 新节与 `current.json`，然后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 727 节
- `Docs/recon/payload-format-sampling.md`（冻结样本 `fx02.tga` 来源，第 131 行；`image-census-records.jsonl` 同条）
- `Docs/recon/replica-ready-683-mod-export.md`（上一卡报告格式）
- `Docs/blockers.md`（仅只读核对 `BLK-001`/`BLK-002` 仍为 open）

## 允许修改

- `Docs/tasks/LXJ-684-tga-sample-export.md`
- `Docs/recon/replica-ready-684-tga-export.md`
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj684_*.py`（只读导出/验证脚本，不入库）
- 临时目录 `%TEMP%\lxg-replica-ready\lxg684\`（导出物，不入库）

## 禁止

- 不提取/不写盘解包任何原 payload（脚本只写派生 PNG/manifest）；不运行原作 exe/dll/游戏；不启动编辑器；不进入批量提取。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`；不修改既有 LXJ-678–683 报告与研究区结论。
- 不把未覆盖的 TGA 分支（32 位深、RLE、颜色表、TGA 2.0 扩展区、其他样本）写成已验证；不把导出 PNG 验证写成游戏内贴图绑定/渲染验证；不把临时目录文件当入库产物。

## 预注册核对项（判定只用 verified / hypothesis_only / blocked）

- **H1（样本冻结一致）**：以研究区只读台账重新核对样本 PAK/索引/名称/载荷大小/载荷 SHA-256，读取前后未变；只读读取不写原载荷。满足则 `verified`，否则 `blocked`。
- **H2（导出物可重现且尺寸/哈希自洽）**：本卡独立实现的 TGA 解析器与 PNG 编码器走完 32×64、24 位 BGR24 样本，导出 PNG/manifest 到临时目录；报告期望块中的宽高、深度、pixel_offset/pixel_size、footer 偏移、RGBA 字节数与 SHA-256、导出物 SHA-256 与 manifest/导出物一致；RGBA 哈希与冻结 census 记录一致。满足则 `verified`，否则 `hypothesis_only`。
- **H3（独立工具核对一致）**：仓库外 `Pillow 12.3.0` 能打开导出 PNG（PNG/RGBA/32×64/单帧、`verify()` 通过），RGBA 哈希与报告一致；并能独立解码内存中的原始 TGA（`format=TGA`、32×64），RGBA 字节与导出 PNG 完全相同；验证脚本不 import 导出器、不 import 研究区解析器。满足则 `verified`，否则 `hypothesis_only`。

## 执行步骤

1. 读第 727 节、`payload-format-sampling.md` 第 3 节与 `Docs/blockers.md` 边界段，不改写既有结论。
2. 写 `Saved/AgentScratch/lxj684_export_tga.py`（自带只读 PAK 读取 + 独立 TGA 解析 + PNG 编码，不 import 研究区模块），运行并记录样本身份、TGA 头/footer、容器对账、解码 RGBA 哈希、导出物字节数/SHA-256。
3. 写 `Docs/recon/replica-ready-684-tga-export.md`（含 `LXJ684-EXPECTED` 期望块与独立工具验证命令/期望）。
4. 写 `Saved/AgentScratch/lxj684_verify_tga.py`：从报告期望块取期望，重算文件 SHA-256/字节数、Pillow 打开 PNG（尺寸/模式/帧数/哈希/CRC）、Pillow 内存解码原始 TGA 并比对 RGBA；运行期望 `TGA_VERIFY: PASS`（exit 0），把实际输出写回报告。
5. 卡改 `done`，工作提交（报告+卡）后 handoff 写新节并提交指针；跑门禁；停止，不自动进入 `.anm`/最终定性/批量提取/运行游戏。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj684_verify_tga.py
# 期望关键行（exit 0）：
# TGA_VERIFY: tool=Pillow/12.3.0 python=3.12.14 report=replica-ready-684-tga-export.md
# TGA_VERIFY: opened=...\fx02.png format=PNG mode=RGBA size=32x64 frames=1
# TGA_VERIFY: original_tga_in_memory format=TGA mode=RGB size=32x64
# TGA_VERIFY: png sha256_match=True bytes_match=True manifest sha256_match=True bytes_match=True
# TGA_VERIFY: rgba bytes_match=True sha256_match=True original_tga_in_memory_match=True
# TGA_VERIFY: source sha256_match=True bytes_match=True manifest fields_match=True
# TGA_VERIFY: PASS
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

- 覆盖：`.tga` 冻结样本 `fx02.tga`（32×64、24 位 BGR24、`image_type=2`、`descriptor=0`）的只读解析、PNG/manifest 临时导出、字节数/SHA-256/尺寸/RGBA 哈希与报告对账、Pillow 打开导出 PNG 与独立解码内存中原始 TGA、manifest 字段交叉核对。
- 盲区：只覆盖 1 个样本，不代表其余 PAK `.tga` 或 loose `.tga`；不验证 32 位深、RLE、颜色表、TGA 2.0 扩展/开发区；不验证显示观感/色彩空间/gamma；不验证游戏内贴图绑定；临时目录内容不入库，重建需重跑命令；`BLK-001`/`BLK-002` 仍未决。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删断言或把未验证结论提升为 verified 以通过验收。

## 交接

- 完成后：卡改 `done`；工作提交先入库（报告+卡）；`Saved/AgentScratch/lxj684_handoff.json` 指向 `LXJ-684`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj684_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null，next_candidates 列出 `.anm`/最终定性后续卡与依据）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/replica-ready-684-tga-export.md` 记录 `fx02.tga` 只读解析与导出物；H1/H2/H3 全部 `verified`（限本卡覆盖）。
- 导出：`fx02.png` 1,840 B / `fx02.manifest.json` 1,177 B，写入 `%TEMP%\lxg-replica-ready\lxg684\`；解码 32×64 / 1 帧 / RGBA 8,192 B，RGBA SHA-256 `24f5d56f…`（与冻结 census 一致）；`ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`。
- 独立验证：Pillow 12.3.0 打开 PNG 并内存解码原始 TGA，尺寸/帧数/哈希全部一致，`TGA_VERIFY: PASS`（exit 0）。
- 边界：未进入批量提取、未运行游戏/编辑器、未改研究区与 `Docs/blockers.md`；`BLK-001`/`BLK-002` 保持 open 未修。
- 完整证据：`Docs/recon/replica-ready-684-tga-export.md` / `Docs/NEXT-SESSION.md` 第 728 节。
