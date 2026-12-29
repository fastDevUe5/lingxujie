# 任务卡：LXJ-690（运行时验证方案范围修订：纯客户端复刻、不做服务端/联网验证）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`c92ceb50`。
> **本卡是合同**：按 owner 2026-12-30 明确「我的目标只是复刻客户端，不做服务端/联网行为验证」，修订 `Docs/recon/runtime-validation-plan-2026-12-30.md`：删除联网登录/账号/官方服务器可达性等前置条件与测试项，把运行时验证收窄为**纯客户端、离线**。本轮只改文档，**不运行游戏/编辑器**。

## 唯一目标

修订 `Docs/recon/runtime-validation-plan-2026-12-30.md` 为客户端复刻专用方案：范围与硬边界（无服务端/联网/登录/协议/热更新）、现状事实、修订后的前置条件 D1–D5 / C1–C11（移除旧 D2/D3/C2/C3）、离线阶段 R0–R3、测试 T1–T6（明确被测对象是复刻客户端还是原客户端离线副本）、执行顺序与停止条件。写本卡；handoff 写 `Docs/NEXT-SESSION.md` 新节并更新 `current.json`；然后停止。

## 先读

- `Docs/recon/runtime-validation-plan-2026-12-30.md`（上一版）
- `Docs/tasks/LXJ-689-runtime-validation-plan.md`、`Docs/recon/status-audit-2026-12-30.md`、`Docs/workflow/current.json`

## 允许修改

- `Docs/recon/runtime-validation-plan-2026-12-30.md`
- `Docs/tasks/LXJ-690-runtime-plan-client-only.md`（新增）
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj690_*`（交接草稿，不入库）

## 禁止

- 不运行任何游戏/启动器/原作 exe/编辑器；不联网；不登录；不读取凭据文件。
- 不改研究区、不改源数据、不关闭 `BLK-001`/`BLK-002`、不改既有档位。
- 不分析/验证服务端与网络协议行为。

## 执行步骤

1. 按 owner 范围修订方案文档（纯客户端、离线；移除旧 D2/D3/C2/C3）。
2. 写本卡。
3. 跑 `py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`。
4. 工作提交后 `py Tools/handoff.py --spec Saved/AgentScratch/lxj690_handoff.json` 写新节并提交指针；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
Select-String -Path Docs\recon\runtime-validation-plan-2026-12-30.md -Pattern '联网|服务端|账号' | Measure-Object | ForEach-Object { "NET_MENTIONS: $($_.Count)" }
# 期望 >0 且均为「不做/移除/不适用」表述；无「需要 owner 明确同意联网」「需要可登录测试账号」之类前置条件
Select-String -Path Docs\recon\runtime-validation-plan-2026-12-30.md -Pattern '^## ' | ForEach-Object { $_.Line }
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py            # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh           # 期望 RESULT: 0
bash Tools/audit_tooling.sh      # 期望 RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：方案文档范围收窄为纯客户端离线验证；删除联网登录、账号、官方服务器可达性等前置条件与测试；前置条件改为 D1–D5/C1–C11；阶段与测试按离线口径重写。
- 盲区：未运行任何客户端（复刻或原作），未确认复刻客户端是否已有可离线检查的入口（现状 `not_started`）；原客户端能否纯离线运行未查明（列为可选路径 B）；采集工具未确认。

## 止损

范围冲突时以 owner 本轮明确表述为准；任何必须在联网/登录下才能完成的路径直接排除出范围，不记为阻塞；复刻侧入口不存在时记 `not_started`，不临时改工程去凑运行。

## 交接

- 完成后：卡改 `done`；工作提交先入库（方案修订 + 卡）；`Saved/AgentScratch/lxj690_handoff.json` 指向 `LXJ-690`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj690_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null）。
- 只返回：提交、修改文件、验收 PASS/FAIL、要点、偏差与风险；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/runtime-validation-plan-2026-12-30.md` 修订为纯客户端离线方案；移除旧 D2/D3/C2/C3（联网、账号、服务器可达性）。
- 新前置条件：D1 固定源基准、D2 离线验证入口（复刻客户端 A / 可选原客户端纯离线 B）、D3 沙箱副本、D4 离线风险、D5 副本内标记替换。
- 阶段与测试按离线口径重写（R0–R3、T1–T6），明确被测对象与范围边界；未运行游戏/编辑器、未改研究区。
- 完整证据：`Docs/recon/runtime-validation-plan-2026-12-30.md` / `Docs/NEXT-SESSION.md` 新节 / `Docs/workflow/current.json`。
