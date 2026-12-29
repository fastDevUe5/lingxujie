# 任务卡：LXJ-687（逆向进度客观盘点 · Markdown 表格报告）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`1f12e58c`。
> **本卡是合同**：对当前逆向进度做一次只读、客观的盘点，写成 `Docs/recon/status-audit-2026-12-30.md` 表格报告，并更新 `current.json` 与 `NEXT-SESSION.md`。不给总体百分比，不用“基本完成”“已掌握”这类自评词；不改研究区、不改源数据、不关闭 `BLK-001`/`BLK-002`、不批量提取、不运行游戏/编辑器。

## 唯一目标

写出 `Docs/recon/status-audit-2026-12-30.md`：用 Markdown 表格列出基线层、统一格式分母（基础 census）、有效覆盖、行为域语义边界、引用闭包与原生证据、本工程 LXJ-678–686 判定矩阵、未决/开放项定性、阻断与派工门禁、复刻就绪目标核对、盲区/未运行项、复现命令；写本卡，handoff 写 `Docs/NEXT-SESSION.md` 新节并更新 `current.json`，然后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 730 节（及 727–729 节要点）
- `Docs/recon/reverse-678-682-summary.md`、`Docs/recon/replica-ready-686-final-verdicts.md`
- `Docs/blockers.md`
- 研究区只读：`Docs/coverage.json`（只读解析计数）、`Docs/capability-report.md`、`Docs/REPLICATION-PACKAGE.md`
- 研究区只读状态：`git -C C:\Users\tk\Desktop\moxiang-study status --porcelain`（期望为空）

## 允许修改

- `Docs/tasks/LXJ-687-status-audit.md`
- `Docs/recon/status-audit-2026-12-30.md`
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/status_audit_extract.py`、`Saved/AgentScratch/lxj687_*`（只读脚本，不入库）

## 禁止

- 不修改研究区任何文件；不改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`；不改源数据或既有判定。
- 不写盘解包原载荷；不运行原作 exe/dll/游戏；不启动编辑器；不进入批量提取。
- 不写总体百分比或自评词；不把未证语义写成 verified；不隐藏口径差异。

## 执行步骤

1. 只读重算：写 `Saved/AgentScratch/status_audit_extract.py`，解析研究区 `Docs/coverage.json` 的 `baseline`、`format_census.totals`、`effective_format_census.totals`、`payload_formats`、`behavior_domains`，并读取本工程 `Docs/recon` 报告数与 `Docs/tasks` 卡数（只打印，不写盘）。
2. 读研究区 `Docs/capability-report.md`（状态口径、格式分母、行为与依赖状态、可复核命令）与 `Docs/REPLICATION-PACKAGE.md`（域清单、派工门禁 ready/blocked），登记与 `coverage.json` 的口径差异（capability-report 第 53 行 AVI 基础状态）。
3. 写 `Docs/recon/status-audit-2026-12-30.md`（表格报告）；写本卡。
4. 重跑已有验证器取 `PASS`（MOD/TGA/ANM/LXJ-686）；跑 `preflight`、`log_scan`、`audit_tooling`。
5. 工作提交（报告+卡）后 handoff 写新节并提交指针；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\status_audit_extract.py
# 期望关键行（exit 0）：
# format_census.totals: {"decoded": 2373, "discovered": 22783, "parse_errors": 0, "partial": 13275, "payload_records_bytes": 4399769938, "unclassified": 7135}
# effective_format_census.totals: {"decoded": 22519, "discovered": 22783, "parse_errors": 0, "partial": 264, "payload_records_bytes": 4399769938}
# project_recon_md_count: 20（含本报告）
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py    # 期望 MOD_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj684_verify_tga.py    # 期望 TGA_VERIFY: PASS（exit 0）
node Saved\AgentScratch\lxj685_verify_anm.js     # 期望 ANM_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj686_recheck.py       # 期望 LXJ686_RECHECK: PASS（exit 0）
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py            # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh           # 期望 RESULT: 0
bash Tools/audit_tooling.sh      # 期望 RESULT: clean
git -C C:\Users\tk\Desktop\moxiang-study status --porcelain   # 期望为空
```

## 覆盖范围与盲区

- 覆盖：研究区 `coverage.json` 基线/基础 census/有效覆盖/域域有效计数；研究区能力矩阵与派工门禁的既有结论；本工程 LXJ-678–686 判定矩阵与三样本验证状态；`BLK-001`/`BLK-002` 与 4 个 blocked scope；复刻就绪五项条件核对。
- 盲区：本次未重新运行研究区全量验收器，历史 PASS 记录以各自报告为准；未运行原作/UE/编辑器；未做运行时、语义层、UE 导入层验证；三种样本各仅 1 个；研究区 `extracted/` 既有基线未在本盘点重算。

## 止损

同一事实两处来源冲突时，以可直接读取的机器台账（`coverage.json`）为准并登记差异；不靠猜测填补；未验证的内容不在报告里写成已验证。

## 交接

- 完成后：卡改 `done`；工作提交先入库（报告+卡）；`Saved/AgentScratch/lxj687_handoff.json` 指向 `LXJ-687`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj687_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null）。
- 只返回：提交、修改文件、验收 PASS/FAIL、报告要点、偏差与风险；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/status-audit-2026-12-30.md`（12 节，全部结论以表格呈现，无总体百分比、无自评词）。
- 盘点事实：基础 census 22,783 条（decoded 2,373 / partial 13,275 / unclassified 7,135，blocked/unsupported 0）；有效覆盖 22,519 decoded / 264 partial / 0/0/0；行为域中 network_protocol、effect_content、ui_layout_events、data_tables 为 blocked。
- 本工程矩阵：LXJ-678–682 聚合 10 verified / 2 hypothesis_only / 0 blocked；LXJ-683–685 三样本 MOD/TGA/ANM 验证 PASS；LXJ-686 两定性为 hypothesis_only（0xFFFFFFFF 哨兵）与 verified（CHX 88）。
- 阻断：`BLK-001`、`BLK-002` 保持 open，未修；已登记 capability-report 第 53 行 AVI 基础状态与 `coverage.json` 的口径差异。
- 完整证据：`Docs/recon/status-audit-2026-12-30.md` / `Docs/NEXT-SESSION.md` 新节 / `Docs/workflow/current.json`。
