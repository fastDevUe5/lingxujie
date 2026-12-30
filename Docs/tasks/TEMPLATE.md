# 任务卡：<TASK-ID>（<scope>）

> owner：`<模型/人>`；执行级别：`L1 稳定执行 | L2 核心`（可选，多模型分工时填写）。
> 状态：`ready`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对；完成提交时卡可先改 `done`，指针提交随后把 `current.json` 改 `done`）。
> scope：`<研究区 dispatch scope 名，如 map_rebuild>`；基线提交：`<commit>`。
> 原资产修改：`否`（必填；若为 `是`，同一行必须附 `owner 批准：<批准出处>`，否则 `preflight` 失败。原版资产 = .mod/.anm/.tga/.chx/.bin/.pak/地图/材质/贴图，只读消费，禁止修改/替换/造假；详见 `AGENTS.md`《原作资产唯一真源与归因约束》）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。卡正文控制在约 1 页，引用细节用「先读」指向。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

<一个可观察、可验收的结果；不写“优化”“完善”“再看看”。>

## 先读

- `AGENTS.md`《原作资产唯一真源与归因约束》（2026-12-31 owner）
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题，再按行范围读，不通读历史）
- `<指定源码／文档>`

## 允许修改

- <精确文件或目录>

## 禁止

- <不得修改的系统、资产、阈值和范围>
- 原版资产（.mod/.anm/.tga/.chx/.bin/.pak/地图/材质/贴图）只读消费，禁止修改/替换/造替身/用新版资产冒充固定源；不一致先归因导入器/消费端/坐标系/相机/光照/材质绑定/色彩空间/版本差异；固定源没有的几何如实记录，不造替身；共享 master/全地图材质/全局配置默认不改；原版载荷访问遇 `PermissionError` 标 `blocked`，不绕过、不提权、不改原包。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b）。
- 批量资产：超过 pilot 规模的全量导入/保存不得在 GUI 编辑器里做（见 `Docs/NEXT-SESSION.md` 504 / L034），走官方 commandlet。

## 执行步骤

1. <步骤、涉及接口／文件>
2. <步骤>
3. <步骤>

批量或长任务（>12 条资产、整域导入、批量保存）：先在编辑器内跑 ≤12 条 pilot 验收；通过后全量用官方
`UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<工具> -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput`
在关闭 GUI 编辑器时执行，并再跑一次确认幂等。禁止在 GUI 编辑器里批量保存（LXJ-464 实测 164 条处 GPUCrash）。

## 验收命令与期望

```bash
<可复制命令>
# <精确的期望输出；失败时保留真实 FAIL>
```

（`preflight` 要求本节有至少一个 fenced code block；命令必须可原样复制。）

## 覆盖范围与盲区

- 覆盖：<这些检查实际能证明什么>
- 盲区：<不能证明什么；没运行就写 ⚠️ 未验证>

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`<short>`；验收：`<PASS 行>`；偏差与风险：<…>
- 完整证据：`Docs/NEXT-SESSION.md` 第 <N> 节 / <报告文件路径>
