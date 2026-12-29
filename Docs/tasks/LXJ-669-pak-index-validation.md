# 任务卡：LXJ-669（research_recon）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`research_recon`；基线提交：`01f4f5e2`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

对原作客户端 7 个 PAK 做**容器索引全量只读校验**（每个 PAK：头部声明条数 == 实际扫描记录数、逐条记录边界/偏移/终止 NUL/保留字节/精确 EOF、文件名明文可解码），并选 3 个代表性 PAK（Character / Map / Effect）做**条目级只读抽样**（每包 12 条，含首 2、尾 2、等距 8），确认头部声明条数与实际记录一致、文件名明文可读、抽样条目首载荷魔数可判定（DDS/TIFF/CHX/ANM 等；TGA 无固定魔数时如实标注为结构启发式）。产出 `Docs/recon/pak-index-validation.md`。**不提取、不解压落盘、不运行游戏。**

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 712 节
- `Docs/recon/engine-report.md`（PAK 头表与首记录结论）
- 研究区 `C:\Users\tk\Desktop\moxiang-study\Tools\pak.py`、`Tools\validate_pak.py`（格式定义，只读引用，不修改）
- 研究区 `Reports\source-manifest.json`、`Reports\pak-entries.jsonl`（对照用，只读）

## 允许修改

- `Docs/tasks/LXJ-669-pak-index-validation.md`（本卡）
- `Docs/recon/pak-index-validation.md`（新建报告）
- `Saved/scratch/`（临时只读校验脚本，不入库）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（收尾）

## 禁止

- 不写/改研究区任何文件（`client/`、`Tools/`、`Reports/`）；不运行任何原作 exe/dll；不改工程 `Source/Content/Config/Tools/Assets`。
- 不提取/解压/复制任何 PAK 载荷到工作区或任何磁盘位置（只在内存中读取元数据与 ≤32 字节魔数）。
- 不猜加密状态、不对载荷语义/解码下结论；不进入提取阶段；不关/重启编辑器；同一问题两轮无新证据就停。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 本卡 `in_progress` + `current.json.next_task` 指到 LXJ-669，提交建卡。
2. 在 `Saved/scratch/` 写独立只读校验脚本：独立按 92 字节 pack 头 + 32 字节记录头解析 7 个 PAK（不把研究区 `pak.py` 当作唯一实现），逐条验证：
   - 文件大小、version==1、声明条数、逐条 `record_offset == 当前游标`、`record_size == 32 + name_length + 1 + payload_size`、名字终止 NUL 与无嵌入 NUL、记录头 16 保留字节/pack 头 84 保留字节全 0、循环结束后 `end == file_size`；
   - 名字严格按 ASCII 或 CP949 解码，统计编码分布；
   - 对照研究区 `Reports/source-manifest.json` 的 package 记录（entries、payload_bytes、end_offset、size、sha256）。
3. 抽样 3 个代表性 PAK（Character / Map / Effect，理由：覆盖模型动画贴图、世界地图资源、脚本/特效三大内容域且体积/条数跨度大），每包 12 条：首 2、尾 2、8 个等距索引；只读每条记录的 name/name_raw_hex/encoding/payload_size/payload_offset + 首 16/32 字节载荷 hex，做魔数判定（DDS `DDS `、TIFF `II*`/`MM*`、CHX 文本头、ANM 等；TGA 无固定魔数按结构/扩展名标为启发式）。
4. 写 `Docs/recon/pak-index-validation.md`（结论 + 7 PAK 全量校验表 + 3 PAK×12 条抽样表 + 魔数判定规则 + 盲区 + 下一步）。
5. 收尾：跑门禁；报告与卡改 `done`、提交；`Saved/scratch/handoff.json` → `py Tools/handoff.py --spec ...`。

## 验收命令与期望

```powershell
py Saved\scratch\pak_index_validate.py
# 期望（逐行，脚本实际输出）：
# PAKS: 7 | DECLARED_EQ_SCANNED: 7 / 7 | EOF: 7 / 7 | VERSION1: 7 / 7
# TOTAL_RECORDS: 17752 | TOTAL_PAYLOAD_BYTES: 1875977778 | FILE_BYTES: 1876814681
# NAME_ENCODING: {'ascii': 17748, 'cp949': 4} | NONPRINTABLE: 0 | EMPTY: 0 | NO_EXT: 0
# LEDGER_ROWS: 17752 | LEDGER_FIELD_MISMATCHES: 0 | CONTAINER_JSON_MISMATCHES: 0
# SAMPLES: 36 rows | {'heuristic': 2, 'magic': 21, 'none': 13}

py Tools\preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：7 个 PAK 容器层的完整索引重扫（声明条数、记录边界、偏移、NUL 终止、保留字节、精确 EOF、名字 ASCII/CP949 解码统计、载荷字节数）；3 个代表性 PAK 共 36 条记录的条目级元数据与首载荷魔数抽样；与研究区 `source-manifest.json` 的计数/大小/哈希对照。
- 盲区：⚠️ 不解包、不校验全量载荷哈希（仅对照 manifest 既有 sha256）；未对 17,752 条逐条读载荷；魔数只证明抽样条目的载荷起头形态，不代表载荷语义/可解码；未运行原程序；未复核 Themida/WinLicense 保护状态；未改研究区任何文件。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：`Docs/recon/pak-index-validation.md` 写正文；`Saved/scratch/handoff.json` → `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `Docs/NEXT-SESSION.md` 新节 + `current.json` + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`class register is up to date`）、`py Tools/retro.py check`（`RESULT: OK`）。

## 结果（≤5 行）

- 提交：work commit 见 `Docs/NEXT-SESSION.md` 第 713 节；验收：`py Saved\scratch\pak_index_validate.py` → `PAKS: 7 | DECLARED_EQ_SCANNED: 7 / 7 | EOF: 7 / 7 | VERSION1: 7 / 7`，`SAMPLES: 36 rows | {'heuristic': 2, 'magic': 21, 'none': 13}`。
- 结论：7/7 声明条数==实际记录（17,752）；名字 17,752/17,752 明文可解码（17,748 ASCII + 4 CP949）；首载荷魔数：Effect/CHX 固定魔数、Character/TGA 结构启发式、Map/.mod 无固定魔数；抽样 36 条中 21 强魔数 / 2 启发式 / 13 无固定魔数。
- 偏差与风险：无（未解包/未写任何载荷/未运行/未改研究区）；盲区：未重算 17,752 条载荷哈希、未对全量记录做魔数分类。
- 完整证据：`Docs/NEXT-SESSION.md` 第 713 节 / `Docs/recon/pak-index-validation.md`
