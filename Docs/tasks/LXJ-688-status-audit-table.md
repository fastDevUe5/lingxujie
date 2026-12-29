# 任务卡：LXJ-688（status-audit 12 节配套逐行表 · 只读）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`3767e955`。
> **本卡是合同**：在只读、不改研究区的前提下，为 `Docs/recon/status-audit-2026-12-30.md` 的 12 节补一张固定四列的逐行表（报告开头或单独文件），写报告/任务卡/handoff 交接后停止。

## 唯一目标

新增 `Docs/recon/status-audit-table-2026-12-30.md`：列固定为 `逆向对象 | 当前档位 | 证据（命令/报告/哈希） | 未覆盖或残余风险`，档位只用 `verified` / `hypothesis_only` / `blocked` / `not_started`。至少覆盖 19 个指定对象（容器层、.tga、.chx、.mod v2 网格、.mod v1 网格、.mod physique、.mod camera/camera_target、.mod 非 mesh、.mod plane、.anm 块链、.anm 全量、.anm 哨兵、.chx 缺失/声明不一致、同名 basename、BLK-001、BLK-002、最小提取、消费端打开、运行/原版对照）。主报告顶部与第 12 节加指针；写本卡；handoff 写 `Docs/NEXT-SESSION.md` 新节并更新 `current.json`；然后停止。

## 先读

- `Docs/recon/status-audit-2026-12-30.md`（12 节）
- `Docs/recon/mod-format-validation.md`、`mod-format-coverage.md`、`mod-format-coverage-2.md`、`mod-camera-full-coverage.md`
- `Docs/recon/replica-ready-683-mod-export.md`、`replica-ready-684-tga-export.md`、`replica-ready-685-anm-export.md`、`replica-ready-686-final-verdicts.md`
- `Docs/recon/anm-full-structure-scan.md`、`chx-missing-anm-refs.md`、`anm-duplicate-basenames.md`、`pak-index-validation.md`
- `Docs/blockers.md`；`Docs/workflow/current.json`

## 允许修改

- `Docs/recon/status-audit-table-2026-12-30.md`（新增）
- `Docs/recon/status-audit-2026-12-30.md`（仅加逐行表指针）
- `Docs/tasks/LXJ-688-status-audit-table.md`（新增）
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj688_*`（只读脚本/交接草稿，不入库）

## 禁止

- 不修改研究区任何文件；不改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`；不改源数据或既有判定。
- 不写盘解包原载荷；不运行原作 exe/dll/游戏；不启动编辑器；不进入批量提取或 UE 导入。
- 不写总体百分比或自评词；不把未证语义写成 verified；不把档位列写成四词之外的修饰形式。

## 执行步骤

1. 读主报告与各卡报告，抽取每个对象的证据/哈希/计数与边界。
2. 写 `Docs/recon/status-audit-table-2026-12-30.md`（固定四列、20 行、四词档位、档位分布、复现命令、边界）。
3. 在主报告顶部与第 12 节加指向逐行表的行；写本卡。
4. 校验表格（每行 4 列、档位只含允许词、必需对象齐全、无总体百分比）；跑 `preflight`、`log_scan`、`audit_tooling`。
5. 工作提交（逐行表 + 主报告指针 + 卡）后 handoff 写新节并提交指针；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
# 表格结构核对（只读）：每行 4 个数据列、档位列为四词之一、必需对象 19 个均出现
Select-String -Path Docs\recon\status-audit-table-2026-12-30.md -Pattern '^\| ([^|]+) \| (verified|hypothesis_only|blocked|not_started) \|' | Measure-Object | ForEach-Object { "TABLE_ROWS: $($_.Count)" }
# 期望 TABLE_ROWS: 20（19 个必需对象 + 1 个区分行「原作引擎消费端打开」）
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py            # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh           # 期望 RESULT: 0
bash Tools/audit_tooling.sh      # 期望 RESULT: clean
git -C C:\Users\tk\Desktop\moxiang-study status --porcelain   # 期望为空
```

## 覆盖范围与盲区

- 覆盖：主报告 12 节的事实逐对象落到固定四列；三样本导出的字节数/SHA-256 与独立工具 PASS；v1/v2、physique、camera/camera_target、非 mesh、plane、anm 块链/全量/哨兵、CHX 声明/缺失、同名 basename、BLK-001/002、最小提取/消费端打开/运行对照。
- 盲区：本卡只读既有报告与台账，未新增逆向分析、未重跑研究区全量验收器、未运行原作/UE/编辑器；未验证的语义层/运行时层保留在各行残余风险列；「消费端打开」的 verified 只指独立第三方工具，另设一行 `not_started` 标明原作引擎消费端未开始。

## 止损

同一事实在报告与台账冲突时，以机器台账/主报告为准并在证据列写明来源；档位拿不准时按四词定义取最保守的一档（无数据 → `blocked`；无消费端/运行时证据 → `hypothesis_only`；工作未开始 → `not_started`），不提升。

## 交接

- 完成后：卡改 `done`；工作提交先入库（逐行表 + 主报告指针 + 卡）；`Saved/AgentScratch/lxj688_handoff.json` 指向 `LXJ-688`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj688_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null）。
- 只返回：提交、修改文件、验收 PASS/FAIL、表格要点、偏差与风险；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/status-audit-table-2026-12-30.md`（固定四列，20 行：19 个必需对象 + 「原作引擎消费端打开」区分行），主报告顶部与第 12 节已加指针。
- 档位分布：verified 14 行 · hypothesis_only 1 行（.anm 哨兵）· blocked 3 行（.mod plane、BLK-001、BLK-002）· not_started 2 行（原作引擎消费端打开、运行/原版对照）。
- 三样本导出哈希/字节与各验证器 PASS 已引到相应行；`BLK-001`/`BLK-002` 保持 open；未改研究区、未运行游戏/编辑器、未批量提取。
- 完整证据：`Docs/recon/status-audit-table-2026-12-30.md` / `Docs/NEXT-SESSION.md` 新节 / `Docs/workflow/current.json`。
