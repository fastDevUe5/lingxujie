# 任务卡：LXJ-679（零关键帧 `.anm` 只读逐文件核查）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`c1936440`。
> **本卡是合同**：只读核查 LXJ-678 发现的全部 8 个零关键帧 `.anm`（含 `fog_test2.anm`）；不写盘解包、不批量提取、不运行游戏/编辑器、不改研究区、不碰 `BLK-001`/`BLK-002`（不改 `Docs/blockers.md`）。

## 唯一目标

对 LXJ-678 清点出的 8 个零关键帧 `.anm` 做逐文件、逐块只读核查：记录外层头、全部块的 index/name/motion_flag/四轨计数与 size，验证 0 关键帧块布局与头部字段，并按可复核结构属性分类（块数、帧头区间、对象数、块名/标志）；产出 `Docs/recon/anm-zero-keyframe-files.md`，完成第 723 节交接后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 722 节（LXJ-678）
- `Docs/recon/anm-full-structure-scan.md`（8 个零关键帧文件全集）
- `Saved/scratch/lxj678_scan_result.json`（只读复核零关键帧集合）

## 允许修改

- `Docs/tasks/LXJ-679-anm-zero-keyframe-files.md`
- `Docs/recon/anm-zero-keyframe-files.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加第 723 节）
- `Saved/scratch/lxj679_*.py` / `*.json` / `*.md` / `*.txt`（仅脚本与有界元数据；不入库）

## 禁止

- 不提取/不写盘解包任何 payload；不把 `.anm` 载荷另存为文件；不运行原作 exe/dll/游戏；不启动编辑器。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`。
- 不把静态结构/文件名观察写成运行时播放、骨骼、蒙皮或“应当如何播放”的语义；不猜测 48 缺失/21 同名组（后续卡）；不扩大到批量提取或下一张卡。

## 样本集合（冻结自 LXJ-678）

8 个零关键帧文件（四轨 pos/rot/scale/animated 记录总数=0）：

| PAK | index | 文件名 | size B | object_num | first | last |
|---|---:|---|---:|---:|---:|---:|
| Character.pak | 6187 | `white_smoke_01.anm` | 1760 | 10 | 0 | 99 |
| Effect.pak | 473 | `fog_test2.anm` | 320 | 1 | 0 | 79 |
| Effect.pak | 1097 | `eff_ex_sword_missile.anm` | 480 | 2 | 0 | 19 |
| NPC.pak | 178 | `n026_1.anm` | 640 | 3 | 0 | 19 |
| monster.pak | 175 | `m_tree01.anm` | 480 | 2 | 0 | 1 |
| monster.pak | 3162 | `boss001_bomul1.anm` | 640 | 3 | 0 | 19 |
| monster.pak | 3212 | `209_gate_idle.anm` | 320 | 1 | 0 | 0 |
| monster.pak | 3223 | `209_campa_daed.anm` | 960 | 5 | 0 | 0 |

## 预注册假设（判定只用 verified / hypothesis_only / blocked）

- **H1（零关键帧=空块链布局）**：8 个文件的每个块都满足 `marker=0xF000`、四个关键帧计数全为 0（pos=rot=scale=animated=0）、声明 size=152，总字节数 `160 + 160×object_num`，精确 EOF；无任何非空关键帧记录。**可证伪预测**：8/8 通过、总块数 27（按上表 object_num 实际合计：1+10+2+3+2+3+1+5=27；若有误以实际为准，不修改样本集）。若全部成立 → `verified`，否则 `hypothesis_only` 并列出差异。
- **H2（头部字段一致性）**：8 个零关键帧文件的 `version=1`、`ticks=160`、`first=0`、`speed=30`、`key_step=1` 且 `last>=first`；header 名称与 pointer 字段逐文件如实记录（不预判其语义）。**可证伪预测**：8/8 字段一致；任一不成立 → `hypothesis_only`。
- **H3（并非单一结构类）**：按块数与 `last_frame` 两维分类，8 个文件至少覆盖单块/多块与 `last=0`/`last>0` 两类以上；预注册计数：单块 2（`fog_test2`、`209_gate_idle`）、多块 6；`last=0` 2（`209_gate_idle`、`209_campa_daed`）、`last>0` 6。并逐块记录 `index`、`name`、`motion_flag`、四轨计数、size；若块名/标志出现新分组，如实追加描述性分类，不改预注册计数。**可证伪预测**：块数 2/6 与 last 0/2、>0/6 成立；否则 `hypothesis_only`。

## 执行步骤

1. 写 `Saved/scratch/lxj679_zero_inspect.py`：仅取上述 8 个索引条目，经 `pfs.read_payload()` 校验并读入内存；独立逐块解析，记录外层头 8×u32 + header_name、每块 index/name/motion_flag/四轨计数/declared_size/observed_size、帧记录总数必须为 0；只写有界元数据 JSON/MD。
2. 运行脚本，核对 `ZERO_FILES_READ=8`、四轨总记录 `FRAMES_TOTAL=0`、每块 size=152、总块数、H1–H3；检查块名/标志/索引分布，形成只读结构分类。
3. 写 `Docs/recon/anm-zero-keyframe-files.md`：逐文件头表、块清单、H1–H3 判定、分类矩阵、覆盖/盲区、复现命令与期望；明确不推断运行时语义。
4. 卡改 `done`，工作提交（报告+卡）后 handoff 写第 723 节并提交指针；跑门禁；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj679_zero_inspect.py
# 期望关键行（exit 0；实际异常原样保留并解释）：
# ZERO_FILES_READ: 8
# ZERO_BLOCKS: 27
# FRAMES_TOTAL: 0
# EMPTY_BLOCKS_OK: 8/8
# H1_VERDICT: verified
# H2_VERDICT: verified
# H3_VERDICT: verified
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

## 覆盖范围与盲区

- 覆盖：LXJ-678 的 8 个零关键帧 `.anm` 全文件只读解析（外层头、全部块头/名称/标志/计数/size/EOF、帧记录数 0）、结构分类与块清单。
- 盲区：不证明运行时加载/播放、骨骼/蒙皮/时长与 0 关键帧原因；文件名/块名只是静态文本，不当作功能证据；不分析 `.chx` 48 缺失与 21 同名组；`BLK-001/002` 保持 open/不修。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删检查、改样本集或改假设迁就结果；不进入提取。

## 交接

- 完成后：卡改 `done`；工作提交先入库；`Saved/scratch/handoff.json` 指向 `LXJ-679`，`py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 723 节并提交指针（`current.json` status=done, next_task=null）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 提交：工作/报告提交 `961a6263`；验收：`py Saved\scratch\lxj679_zero_inspect.py` exit 0，`ZERO_FILES_READ: 8`、`ZERO_BLOCKS: 27`、`FRAMES_TOTAL: 0`、`H1/H2/H3_VERDICT: verified`、`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
- H1：27/27 块为空块布局（四轨计数全 0、size=152、0xF000、精确 EOF）；第二路径研究区解析器复核 `CROSSCHECK_RESULT: PASS`。
- H2：8/8 文件 version=1/ticks=160/first=0/speed=30/key_step=1/last>=first，header_name 均 `Unnamed M`；pointer 只记录不解释。
- H3：单块 2/多块 6；last=0 共 2/last>0 共 6；附加观察：27 块 index 全 0、motion_flag 全 0，块名文件内唯一；`NPC.pak#178 n026_1.anm` 与 `monster.pak#3162 boss001_bomul1.anm` payload SHA-256 相同（跨 PAK 字节同一，basename 不同）。
- 偏差与风险：仅静态结构/元数据，不解释无关键帧原因或运行时语义；未改研究区/BLK-001/BLK-002，未写盘提取。完整证据：`Docs/NEXT-SESSION.md` 第 723 节 / `Docs/recon/anm-zero-keyframe-files.md`。
