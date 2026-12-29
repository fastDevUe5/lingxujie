# 任务卡：LXJ-686（可验证的复刻就绪 · 两项未决的最终定性：`0xFFFFFFFF` 哨兵记录 / CHX 88 条声明不一致）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`0785e736`。
> **本卡是合同**：在已冻结的只读逆向收口与 LXJ-683/684/685 三项样本导出验证的基础上，对（A）`p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 哨兵记录、（B）CHX 88 条声明不一致各给出 `verified`/`hypothesis_only`/`blocked` 最终定性并汇总；只读复核，不改研究区、不改源数据、不关闭 `BLK-001`/`BLK-002`，不进入批量提取、不运行游戏/编辑器。

## 唯一目标

写出 `Docs/recon/replica-ready-686-final-verdicts.md`：固定两项的判定口径、样本身份、本卡独立只读复核输出、固定客户端证据能做到/不能做到的边界、两项最终定性、三项冻结样本（`.mod`/`.tga`/`.anm`）只读导出与独立验证汇总表、阻断与盲区、可复制验收命令与期望；写本卡、handoff 写 `Docs/NEXT-SESSION.md` 新节与 `current.json`，然后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 729 节
- `Docs/recon/anm-full-structure-scan.md`（LXJ-678：`Pet.pak#23` 3,496 条 u32 越界、H2）
- `Docs/recon/chx-missing-anm-refs.md`（LXJ-680：88 条 issues 构成）
- `Docs/recon/reverse-678-682-summary.md`（第 8–9、28、37–38、74 行：两项未闭合点）
- `Docs/recon/replica-ready-683-mod-export.md`、`-684-tga-export.md`、`-685-anm-export.md`（三样本导出证据）
- `Docs/blockers.md`（仅只读核对 `BLK-001`/`BLK-002` 仍为 open）
- 研究区只读：`Reports/scene-native-evidence.json`（`anm_outer_reader` / `anm_loader_call_site`）、`Reports/capability-report.md`、`Reports/ghidra-anm-channels.json`

## 允许修改

- `Docs/tasks/LXJ-686-final-verdicts.md`
- `Docs/recon/replica-ready-686-final-verdicts.md`
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj686_*`（只读复核脚本与输出，不入库）

## 禁止

- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`；不改源数据、不改 LXJ-678/680 期望值或既有判定。
- 不写盘解包原载荷；不运行原作 exe/dll/游戏；不启动编辑器；不进入批量提取。
- 不把未证语义写成 `verified`；不把 `hypothesis_only` 提升；不把“固定客户端外层 loader/reader 片段没有哨兵分支”扩大成“运行时不存在 `-1` 语义”。

## 预注册核对项（判定只用 verified / hypothesis_only / blocked）

- **H1（对象 A：`0xFFFFFFFF` 哨兵记录）= `hypothesis_only`**：只有固定客户端消费端或运行时证据证明 `0xFFFFFFFF` 被当作 `-1` 哨兵、及其对播放/裁剪的语义，才可 `verified`；只有结构/外层 loader 范围内证据且 `-1` 解释与观测一致则 `hypothesis_only`；数据不可访问才 `blocked`。实际：结构 fact `verified`（3,496 条帧值 0..74、u32 越界 3,496 / s32 越界 0、全语料唯一）；`anm_outer_reader` 135 条指令内无边读/比较/哨兵特判（窄结论 `verified`）；无消费端/运行时证据 → 最终 **`hypothesis_only`**。
- **H2（对象 B：CHX 88 条声明不一致）= `verified`**：本卡只读重跑研究区权威 `parse_chx_chr` 覆盖 1,207 个 `.chx`，得到 88 文件各 1 条（87 `model_count_mismatch` + 1 `motions_count_mismatch`）、明细集与 LXJ-680 完全一致 → `verified`（仅存在性与构成）。若数目不符或明细集不一致则降为 `hypothesis_only`。实际：一致 → **`verified`**（不含成因/合法性/运行时影响）。
- **H3（三项样本导出汇总一致）= `verified`**：LXJ-683/684/685 三套临时导出物 7 个文件均在盘且字节数/SHA-256 与各自报告一致，三个独立验证器重跑均 `PASS`。实际：全部一致 → `verified`。
- **H4（阻断与只读边界）= `verified`**：`BLK-001`/`BLK-002` 在 `Docs/blockers.md` 中仍为 open 且文件未被本卡修改；研究区 `git status --short` 为空；复核脚本 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。实际：全部满足 → `verified`。

## 执行步骤

1. 读第 729 节与两份冻结报告/汇总，确认两项未决口径；核对 `BLK-001`/`BLK-002` 仍为 open。
2. 写 `Saved/AgentScratch/lxj686_recheck.py`：只读复核 `Pet.pak#23` 外层头/块链/记录/帧值（多算两种比较：u32 与 s32），重跑 `parse_chx_chr` 对 1,207 `.chx` 的 issues 并与 LXJ-680 明细集对比；输出 `LXJ686_RECHECK: PASS`、`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
3. 只读分析研究区 `Reports/scene-native-evidence.json` 的 `anm_outer_reader`/`anm_loader_call_site` 指令与 claims，明确其覆盖边界（不升级判定）。
4. 写报告与卡；汇总三项导出：核对 7 个临时文件字节数与 SHA-256、用 bundled Python/Node 重跑三个验证器取 `PASS`。
5. 卡改 `done`；工作提交（报告+卡）后 handoff 写新节并提交指针；跑门禁；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj686_recheck.py
# 期望关键行（exit 0）：
# ANM_SAMPLE: {"version": 1, "ticks": 160, "first": 4294967295, ..., "out_of_range_u32": 3496, "out_of_range_s32": 0, "parsed_bytes": 87008}
# ANM_CHECK_AGAINST_LXJ678: {..., "sha_matches_ledger": true, ...}
# CHX_RECHECK: {"chx_files": 1207, ..., "issues_total": 88, "detail_set_equal_680": true, ...}
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
# LXJ686_RECHECK: PASS
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py   # 期望 MOD_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj684_verify_tga.py   # 期望 TGA_VERIFY: PASS（exit 0）
node Saved\AgentScratch\lxj685_verify_anm.js    # 期望 ANM_VERIFY: PASS（exit 0）
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py           # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh          # 期望 RESULT: 0
bash Tools/audit_tooling.sh     # 期望 RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：对象 A 的结构事实与 u32/s32 两种比较、`anm_outer_reader`/`anm_loader_call_site` 已提交指令的窄结论、对象 B 的 1,207 `.chx` 重跑与 88 条明细集对账、三项样本导出 7 个文件哈希与三个验证器重跑、阻断 open 状态。
- 盲区：不做新 Ghidra 分析、不改研究区；不证明 `0xFFFFFFFF` 的运行时语义、`first_frame` 在消费端/播放路径的用途、`key_step` 语义；不证明 CHX 声明不一致的成因/合法性/运行时影响；样本导出各仅 1 个样本；临时目录内容不入库。

## 止损

同一问题两轮没有新证据就停止并写卡点报告；不得为了“收口好看”把未证语义升为 `verified`、删断言或改期望值。

## 交接

- 完成后：卡改 `done`；工作提交先入库（报告+卡）；`Saved/AgentScratch/lxj686_handoff.json` 指向 `LXJ-686`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj686_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null，next_candidates 可为空或仅列观察项并注明“非用户授权目标”）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、两项最终定性、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/replica-ready-686-final-verdicts.md`；H1 `hypothesis_only`、H2 `verified`、H3 `verified`、H4 `verified`。
- 对象 A：`p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 哨兵记录（结构 fact：45 块 / 3,496 条 / 帧 0..74 / u32 越界 3,496、s32 越界 0；全语料唯一），语义最终 **`hypothesis_only`**。
- 对象 B：CHX 88 条（87 model + 1 motions，1,207 `.chx` / 0 解析异常 / 1,416 models）存在性与构成最终 **`verified`**；`92 vs 88` 口径已澄清（CHX+CHR vs CHX-only）。
- 汇总：三项导出 7 个文件哈希一致，`MOD_VERIFY`/`TGA_VERIFY`/`ANM_VERIFY` 重跑均 `PASS`；`BLK-001`/`BLK-002` 保持 open，未批量提取、未运行游戏/编辑器。
- 完整证据：`Docs/recon/replica-ready-686-final-verdicts.md` / `Docs/NEXT-SESSION.md` 第 730 节。
