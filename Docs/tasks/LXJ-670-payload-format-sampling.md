# 任务卡：LXJ-670（research_recon）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`research_recon`；基线提交：`f65f9a62`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

只读采样固定 PAK 的载荷格式（不批量提取、不写盘解包）：`.chx` 5 个样本做结构解析并确认是否为脚本/配置文本；`.tga` 6 个样本用研究区现有 TGA 头解析验证尺寸/位深一致性；`.mod`、`.anm` 各 3 个样本输出十六进制头 128 字节与结构假设（**不作结论性判断**）。产出 `Docs/recon/payload-format-sampling.md`。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 713 节
- `Docs/recon/pak-index-validation.md`（第 714 节前置；PAK 索引已 7/7 一致）
- 研究区 `Tools/legacy_containers.py`（`parse_chx_chr`、MOD/ANM 容器参考）、`Tools/legacy_images.py`（`parse_tga`）、`Reports/pak-entries.jsonl`、`Reports/image-census-records.jsonl`、`Reports/image-census.json`（只读引用，不修改）

## 允许修改

- `Docs/tasks/LXJ-670-payload-format-sampling.md`（本卡）
- `Docs/recon/payload-format-sampling.md`（新建报告）
- `Saved/scratch/`（临时只读采样脚本与元数据，不入库）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（收尾）

## 禁止

- 不写/改研究区任何文件（`client/`、`Tools/`、`Reports/`）；不运行任何原作 exe/dll；不改工程 `Source/Content/Config/Tools/Assets`。
- **不批量提取、不写盘解包**：不把任何载荷另存为文件；只在内存读取并校验。报告/scratch 只保留结构化元数据、短文本证据片段，以及本卡明确要求的 `.mod/.anm` 128 字节头。
- `.mod/.anm` 只记录观察与显式标注的假设，**不下结论性判断**；不进入提取阶段；不关/重启编辑器；同一问题两轮无新证据就停。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 本卡 `in_progress` + `current.json.next_task` 指向 LXJ-670，提交建卡。
2. 选样（按 `Reports/pak-entries.jsonl` 元数据，`payload_size` 排序）：`.chx` 取全局分位 q0/25/50/75/100 共 5 条；`.tga` 取全局分位 q0/25/50/75/100 + Map 128×92 共 6 条；`.mod` 取 q25/50/100 共 3 条（均 ≥128 字节）；`.anm` 取 q0/50/100 共 3 条。
3. 写 `Saved/scratch/payload_format_sampling.py`：
   - 逐条按 PAK 记录头重读并校验记录边界/名字原始 hex；全量读取的 `.chx/.tga` 校验 `payload_sha256` 与台账一致；`.mod/.anm` 只读首 128 字节。
   - `.chx`：用研究区 `legacy_containers.parse_chx_chr` 解析；统计严格 ASCII、NUL、行数、指令标签、声明/解析模型数与 motions/materials 引用数，摘录文本结构。
   - `.tga`：用研究区 `legacy_images.parse_tga` 解析；验证 `image_type/cmap/width/height/depth/attribute_bits/descriptor/pixel_offset/pixel_size`、载荷长度（含 26 字节 footer）与既有 `image-census-records.jsonl` 逐字段一致。
   - `.mod/.anm`：输出 128 字节 hexdump、32 个小端 u32 观察值、ASCII 可见串，并列待验证假设（不判定语义）。
4. 写报告 `Docs/recon/payload-format-sampling.md`（结论 + 方法 + 四类样本表/hex + 假设 + 复现命令 + 盲区）。
5. 收尾：卡改 `done`、提交工作；`Saved/scratch/handoff.json` → `py Tools/handoff.py --spec ...`；跑门禁。

## 验收命令与期望

```powershell
py Saved\scratch\payload_format_sampling.py
# 期望（逐行，脚本实际输出）：
# CHX: samples=5 ascii=5 parse_ok=5 issues_total=0
# TGA: samples=6 parse_ok=6 size_depth_consistent=6 census_match=6
# MOD: samples=3 head128=3
# ANM: samples=3 head128=3
# PAYLOAD_FILES_WRITTEN: 0

py Tools\preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`.chx` 5 个样本全文结构解析（纯文本/指令/引用计数）；`.tga` 6 个样本用研究区现有 `parse_tga` 验证尺寸/位深/像素字节/footer 与既有 census 台账逐字段一致；`.mod/.anm` 各 3 个样本的首 128 字节 hex 与 u32 观察、待验证假设；仅内存读取，无载荷文件落盘。
- 盲区：⚠️ 不批量提取；未对全部载荷做解析；`.tga` 只验证 6 个样本的头部/长度（不重跑像素解码）；PAK 内 `.tga` 在研究区既有 census 中全部为 24bpp，32bpp 一致性未在本卡复核；`.mod/.anm` 只看首 128 字节、**语义与后续结构不作结论**；`.chx` 只证明文本语法与计数，不证明运行时引用闭合；未运行原程序；未改研究区。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：`Docs/recon/payload-format-sampling.md` 写正文；`Saved/scratch/handoff.json` → `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `Docs/NEXT-SESSION.md` 新节 + `current.json` + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`class register is up to date`）、`py Tools/retro.py check`（`RESULT: OK`）。

## 结果（≤5 行）

- 提交：`62d93004`（报告）；验收：PASS — `CHX: samples=5 ascii=5 parse_ok=5 issues_total=0`、`TGA: samples=6 parse_ok=6 size_depth_consistent=6 census_match=6`、`MOD: samples=3 head128=3`、`ANM: samples=3 head128=3`、`PAYLOAD_FILES_WRITTEN: 0`。
- 只读：0 个载荷文件落盘；研究区 `client/Tools/Reports` 无改动；未运行原程序；`.chx` 确认脚本/配置文本（5/5），`.tga` 6/6 头/尺寸/位深一致。
- 偏差与风险：`PAYLOAD_FILES_WRITTEN: 0` 为脚本自检声明，另用源码两次 `write_text`、scratch 文件清单与研究区 git status 复核；`.mod/.anm` 仅首 128B、无格式/语义结论。
- 完整证据：`Docs/NEXT-SESSION.md` 第 714 节 / `Docs/recon/payload-format-sampling.md`
