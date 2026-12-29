# 任务卡：LXJ-689（运行时验证方案与前置条件 · 不运行游戏）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`9e8ba919`。
> **本卡是合同**：只读调研，产出「运行时验证方案 + 所需前置条件」文档；**不自动运行游戏、不启动编辑器、不修改研究区、不改源数据、不关闭 BLK-001/BLK-002**。

## 唯一目标

新增 `Docs/recon/runtime-validation-plan-2026-12-30.md`：写清验证范围、只读核对到的现状事实（含本机已装原版客户端 `C:\MoyoI\新墨香` 与固定源的版本漂移）、需要 owner 决定的前置条件 D1–D6、环境/工具/版本基线/访问可达性/记录规范、验证阶段 R0–R3、测试清单 T1–T6（假设、方法、判据）、执行顺序与停止条件、验收与交付。写本卡；handoff 写 `Docs/NEXT-SESSION.md` 新节并更新 `current.json`；然后停止。

## 先读

- `Docs/recon/status-audit-2026-12-30.md`、`Docs/recon/status-audit-table-2026-12-30.md`
- `Docs/recon/anm-full-structure-scan.md`、`replica-ready-686-final-verdicts.md`、`chx-missing-anm-refs.md`、`anm-duplicate-basenames.md`
- `Docs/recon/mod-zero-weight-vertex-refs.md`、`Docs/blockers.md`
- 研究区 `Docs/REPLICATION-PACKAGE.md`、`AGENTS.md`（只读）；`Docs/workflow/current.json`

## 允许修改

- `Docs/recon/runtime-validation-plan-2026-12-30.md`（新增）
- `Docs/tasks/LXJ-689-runtime-validation-plan.md`（新增）
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj689_*`（交接草稿，不入库）

## 禁止

- 不运行任何游戏/启动器/原作 exe；不启动编辑器；不联网；不登录。
- 不修改研究区任何文件；不改源数据；不关闭 `BLK-001`/`BLK-002`；不改既有档位。
- 不读取或打印 `Ini/account.opt` 等凭据文件；不写总体百分比。
- 不在本块实际执行任何运行时测试。

## 执行步骤

1. 只读核对研究区/固定源/本机客户端版本与已装状态、工具可用性、既有未决对象。
2. 写 `Docs/recon/runtime-validation-plan-2026-12-30.md`（阶段、测试清单、前置条件 D1–D6、停止条件）。
3. 写本卡。
4. 跑 `py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`。
5. 工作提交后 `py Tools/handoff.py --spec Saved/AgentScratch/lxj689_handoff.json` 写新节并提交指针；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
Test-Path Docs\recon\runtime-validation-plan-2026-12-30.md   # 期望 True
Select-String -Path Docs\recon\runtime-validation-plan-2026-12-30.md -Pattern '^## ' | ForEach-Object { $_.Line }
# 期望含：前置条件清单 / 验证阶段 / 测试清单 / 停止条件
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py            # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh           # 期望 RESULT: 0
bash Tools/audit_tooling.sh      # 期望 RESULT: clean
Get-Process | Where-Object { $_.ProcessName -match 'MHClient|MHAutoPatch|MHExecuter|GameGuard' } | Measure-Object | ForEach-Object { "GAME_PROCS: $($_.Count)" }   # 期望 0
git -C C:\Users\tk\Desktop\moxiang-study status --porcelain   # 期望为空
```

## 覆盖范围与盲区

- 覆盖：既有档位/未决对象的只读汇总；本机客户端存在性与版本漂移哈希对照；工具可用性检查（PATH 只有 tasklist，其余未确认，非管理员）；前置条件 D1–D6/C1–C11；R0–R3 阶段与 T1–T6 测试设计；停止条件。
- 盲区：未运行任何客户端，未验证游戏能否登录/哪些内容可达；未做 API 层实测；未对已装版 pak 内 O1/O2 条目做只读核对（列为 C10 待办）；工具未安装未实测；固定源 CN2024-10-28 的可运行路径尚未查明；未做 UE 复刻侧运行时对照。

## 止损

只读核对与既有台账冲突时以机器台账/报告为准并在文中注明来源；无法确认的工具或路径写「未确认/待确认」，不写成「不好使」；版本漂移事实写进所有相关结论的限定条件。

## 交接

- 完成后：卡改 `done`；工作提交先入库（方案文档 + 卡）；`Saved/AgentScratch/lxj689_handoff.json` 指向 `LXJ-689`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj689_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null，`next_candidates` 列运行时验证待 owner 解阻项）。
- 只返回：提交、修改文件、验收 PASS/FAIL、要点、偏差与风险；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/runtime-validation-plan-2026-12-30.md`，含现状事实、前置条件 D1–D6/C1–C11、阶段 R0–R3、测试 T1–T6、停止条件。
- 关键发现：本机已装 `C:\MoyoI\新墨香`（新墨香 v3.4.24102801，5,262 文件/3,010,046,013 B）与固定源版本漂移（6 个文件哈希前 12 位不同），运行时结论只能标注版本。
- 未运行游戏/编辑器、未改研究区；前置条件 C1–C6 待 owner 答复，采集工具 C7 未确认，C10 已装版条目核对待办。
- 完整证据：`Docs/recon/runtime-validation-plan-2026-12-30.md` / `Docs/NEXT-SESSION.md` 新节 / `Docs/workflow/current.json`。
