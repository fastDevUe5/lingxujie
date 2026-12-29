# 任务卡：LXJ-678（全量 .anm 块链与关键帧边界只读验证）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`39560c41`。
> **本卡是合同**：只读内存扫描全部 `.anm` 的静态结构；不写盘解包、不批量提取、不运行游戏/编辑器、不修改研究区、不碰 `BLK-001`/`BLK-002`（不改 `Docs/blockers.md`）。

## 唯一目标

把 LXJ-677 的 5 样本 `.anm` 静态结构验证扩到索引中全部 `.anm`：逐文件只读校验外层头、`0xF000` 块链、块大小与精确 EOF，逐条校验关键帧帧索引落在 `[first_frame,last_frame]`，并清点全部“0 关键帧”文件（含 `fog_test2.anm`）；产出 `Docs/recon/anm-full-structure-scan.md`，完成第 722 节交接后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 721 节（LXJ-677）
- `Docs/recon/anm-structure-sampling.md`
- `Saved/scratch/lxj677_verify.py`（只读解析器参考；本卡脚本独立统计全量）

## 允许修改

- `Docs/tasks/LXJ-678-anm-full-structure-scan.md`
- `Docs/recon/anm-full-structure-scan.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加第 722 节）
- `Saved/scratch/lxj678_*.py` / `*.json` / `*.md` / `*.txt`（仅脚本与有界元数据；不入库）

## 禁止

- 不提取/不写盘解包任何 payload；不把 `.anm` 载荷另存为文件；不运行原作 exe/dll/游戏；不启动编辑器。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`。
- 不把静态结构结论写成运行时播放/骨骼/蒙皮/时长语义；不猜测 `BLK-001`/`BLK-002`；不扩大到提取或下一张卡。

## 预注册假设（判定只用 verified / hypothesis_only / blocked）

- **H1（全量块链闭合）**：索引中全部 `.anm` 都满足：外层头 160 B；从 offset 160 起按 `object_num` 逐块读 `marker(u32)==0x0000F000` + `size(u32)`，随后 152 B 块头（5×u32 + 128 B 名称 + motion_flag）与 `pos×20 + rot×24 + scale×36` 关键帧及 `animated`（24 B 头 + `vertex×12+tex×8`）数据；每块观测字节数恰等于 `size`，块数等于 `object_num`，结束偏移精确等于 payload 长度且无尾随。**可证伪预测**：4,053/4,053 通过，无 marker/size/EOF 异常；任一失败即按实际差异判 `hypothesis_only` 并列出异常。
- **H2（头部常量 + 帧索引边界）**：H2a：全部 `.anm` 头部 `version=1`、`ticks=160`、`first_frame=0`、`frame_speed=30`、`key_frame_step=1` 且 `last>=first`；H2b：所有已解析关键帧记录（pos/rot/scale/animated）在记录 `+4` 的 int32 帧索引均落在 `[first_frame,last_frame]` 内。**可证伪预测**：H2a/H2b 均全量成立，`out_of_range=0`；0 条关键帧文件不提供边界样本，单独计入 H3。任一不成立判 `hypothesis_only` 并记录分布/异常，不改假设迁就结果。
- **H3（零关键帧文件仍是可解析结构）**：定义关键帧记录总数（pos+rot+scale+animated）为 0 的文件为“0 关键帧文件”；预测至少含 `Effect.pak#473 fog_test2.anm`，且全部此类文件仍通过 H1、`last_frame>=first_frame`。若不成立或集合为空，判 `hypothesis_only`；只清点与分类计数，不推断运行时语义。

## 执行步骤

1. 写 `Saved/scratch/lxj678_scan.py`：经现有只读 `pfs.load_ledger()`/`pfs.read_payload()` 读全部 `.anm`（内存，校验索引身份与 SHA-256）；独立解析器做 H1/H2 统计，输出有界元数据 JSON 与汇总 Markdown。
2. 运行扫描，核对期望关键行；如有异常/变体，原样记录文件身份、偏移与错误，不跳过、不修正数据。
3. 写 `Docs/recon/anm-full-structure-scan.md`（观察、H1–H3 判定、全部 0 关键帧文件清单、头部分布、异常明细、覆盖/盲区、复现命令与期望）。
4. 卡改 `done`，工作提交（报告+卡）后运行 handoff 写第 722 节并提交指针；跑门禁；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj678_scan.py
# 期望关键行（exit 0；实际异常原样保留并解释）：
# ANM_SCAN: files=4053 ok=4053 errors=0 blocks=<N> frames=<N>
# H1_VERDICT: verified
# H2_VERDICT: verified
# H3_VERDICT: verified
# ZERO_KEYFRAMES: <N> (含 Effect.pak#473 fog_test2.anm)
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

## 覆盖范围与盲区

- 覆盖：`.anm` 索引全部文件的外层头/块链/块大小/EOF、所有已解析关键帧记录的帧索引边界、头部字段分布、0 关键帧文件全集清点。
- 盲区：不证明运行时加载/播放、骨骼绑定、蒙皮、循环/时长语义；字段命名来自既有尺寸约定；不解释 0 关键帧文件原因；不解析 `.mod`/`.chx` 语义，不查 48 缺失与 21 同名组（留给后续卡）；`BLK-001/002` 保持原状。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删检查、改假设或非官方绕路掩盖；不进入提取。

## 交接

- 完成后：卡改 `done`；工作提交先入库；`Saved/scratch/handoff.json` 指向 `LXJ-678`，`py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 722 节并提交指针（`current.json` status=done, next_task=null）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 提交：工作/报告提交 `73e9c831`；验收：`py Saved\scratch\lxj678_scan.py` exit 0，`H1_VERDICT: verified`、`H2_VERDICT: hypothesis_only`、`H3_VERDICT: verified`、`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
- H1：4,053/4,053 文件、236,993 块、marker_bad=0、size_mismatch=0、trailing=0；第二路径研究区解析器 `CROSSCHECK_RESULT: PASS`。
- H2：预注册 `first=0`/`key_step=1` 常量被 86 文件证伪（first=1 共 64、first=0xFFFFFFFF 共 1；key_step=2/3/5 共 21）；u32 `[first,last]` 比较仅 `Pet.pak#23 p_tigerbaby_07.anm` 有 3,496 条越界（帧值 0..74，first=0xFFFFFFFF），其余 4,052 文件越界 0；哨兵语义未查明。
- H3：8 个 0 关键帧文件（含 `Effect.pak#473 fog_test2.anm`）全部通过 H1；只清点，不解释原因，留待 LXJ-679。
- 偏差与风险：仅静态结构层；未证明运行时语义；未改研究区/BLK-001/BLK-002，未写盘提取。完整证据：`Docs/NEXT-SESSION.md` 第 722 节 / `Docs/recon/anm-full-structure-scan.md`。
