# 任务卡：LXJ-717（P2-04 P2 阶段总门）

> owner/agent：`lead`
> 等级：L2 核心（P2 阶段门）
> 状态：`done`
> scope：`p2_stage_gate`

## 唯一目标

交付 `Docs/plans/original-client-replica-plan.md` §6.4 的计划命令 `Tools/audit_original_replica.py --phase P2 --strict`：只读交叉校验 P1 阶段门（`Tools/audit_original_import.py --phase P1 --strict`）与 P2-01/P2-02/P2-03 三个子门（`p2_character.py --check`、`p2_scene.py --check`、`p2_ui.py --check`），并独立加载三份 P2 账本核对策略/计数/隔离根/占位/未证项不变式；全部满足时输出 `ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0`，任一子门 FAIL、策略越权（staging_only≠true、formal_import_admitted≠false、runtime_claims≠0、semantic_claims≠0、placeholder refs>0、holdout/未证项被写成 formal）或计数不足一律 fail-closed 打印 FAIL 并 exit 1。提供 `--self-test`（≥12 条负例全部被拒）并写 `Docs/reports/LXJ-717-p2-stage-gate-report.md` 与证据 JSON。按 §6.5，A09/A11 等未闭合项保持 holdout 并在报告中如实汇总，**不得**把 staging 子集说成完整 P2 通过。

## 先读

- `Docs/workflow/current.json`（LXJ-716 done，next_task=LXJ-717）
- 本卡
- `Docs/plans/original-client-replica-plan.md` §6（§6.4 验收命令与期望行、§6.5 依赖/holdout 规则、§6.7 硬边界）
- `Docs/NEXT-SESSION.md` 最新节（`Select-String '^## '` 定位）
- 三份 P2 账本：`Assets/OriginalClient/manifests/p2-character-ledger.json`、`p2-scene-ledger.json`、`p2-ui-ledger.json` 及其 `.schema.json` / `-plan.json`
- `Tools/original_import/p2_character.py`、`p2_scene.py`、`p2_ui.py` 的 `--check` 输出契约与 `audit_ledger`
- `Tools/audit_original_import.py`（P1 总门模式）与 `Tools/original_import/stage_gate_p1.py`（P1-06 阶段总门模式）
- 参考报告：`Docs/reports/LXJ-714-p2-character-sample-report.md`、`LXJ-715-p2-scene-sample-report.md`、`LXJ-716-p2-ui-panel-sample-report.md`

## 允许修改

- 新增 `Tools/audit_original_replica.py`。
- 新增 `Docs/reports/LXJ-717-p2-stage-gate-report.md`。
- 可选新增证据快照 `Assets/OriginalClient/manifests/p2-stage-gate.json`（只读汇总，不替代子门账本）。
- `Saved/OriginalClient/p2-04/` 运行输出；`Saved/AgentScratch/` 临时脚本。
- 本卡；`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅经 `py Tools/handoff.py --spec ...` 写指针提交）。

## 禁止

- 不修改 P1、P2-01、P2-02、P2-03 的资产、地图、账本、schema、计划、证据与门禁输出；不改子门阈值/白名单。
- 不把 holdout/未证项（材质/贴图绑定、A09 HFL、A11 布局语义等）写成 verified/formal；不把 staging 子集说成完整 P2 通过。
- 不联网、不运行原客户端、不改固定源与研究区、不删除/迁移方块验证资产。
- 不打开 GUI 编辑器、不擅自关闭正在运行的编辑器、不改窗口布局。
- 不靠改阈值、删测试或非官方绕路掩盖 FAIL；同一问题两轮没有新证据就停止并写卡点报告。

## 执行步骤

1. 核对三个子门 `--check` 的 PASS 行与三份账本字段（`character=1` 样张、`animations=readback.animation_readback>=3`、`scene=1`（8 mesh/36 摆件读回 8/8）、`ui=1`（220/220 解码、1 面板、StaticTree 读回）、`placeholder_delivery_refs`、`unproven_formal`），确认现有测试全部 PASS。
2. 写 `Tools/audit_original_replica.py`：`--phase {P2}`、`--strict`、`--self-test`。通过 `sys.executable` 子进程运行 P2-01/P2-02/P2-03 `--check` 与 `Tools/audit_original_import.py --phase P1 --strict`，检查退出码与期望 PASS 行；独立读取三份账本做跨门不变式校验（card/phase/scope/verdict、staging_only、formal_import_admitted、runtime_claims、semantic_claims、placeholder refs、holdout 不得 formal/imported、计数与隔离根）；写 `Saved/OriginalClient/p2-04/audit-output.json`；失败打印原因并 exit 1，绝不打印 PASS。
3. `--self-test`：内存构造 ≥12 条负例（子门 FAIL、PASS 行缺失、animations<3、scene mesh 或摆件少、ui 面板/解码少、placeholder refs>0、formal_import_admitted=true、staging_only=false、runtime/semantic_claims>0、holdout 标 formal、card/scope/verdict 篡改、P1 门禁 FAIL 等），断言全部被拒并打印 `ORIGINAL_REPLICA_P2: SELF-TEST <N> false promotions rejected`。
4. 实测验收命令、记录真实输出、写报告；更新本卡结果；经 `py Tools/handoff.py --spec ...` 写 NEXT-SESSION 新节与 `current.json`，提交工作与指针提交。
5. 收尾：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（skill doc matches）并确认 git 干净。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/audit_original_replica.py --phase P2 --strict
# 期望：ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0
py Tools/audit_original_replica.py --phase P2 --strict --self-test
# 期望：ORIGINAL_REPLICA_P2: SELF-TEST <N> false promotions rejected（N≥12）
py Tools/original_import/p2_character.py --check
# 期望：ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0
py Tools/original_import/p2_scene.py --check
# 期望：ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0
py Tools/original_import/p2_ui.py --check
# 期望：ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0
py Tools/audit_original_import.py --phase P1 --strict
# 期望：ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0（SELF-TEST 33）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：P1 门 + 三个 P2 子门实际重跑的结果；三份账本的策略、计数、holdout 未证状态、隔离根与占位引用交叉一致性；总门在任一项 FAIL 时不会输出 PASS。
- 盲区：总门只读，不重新执行 UE 转换/导入/读回/建图（依赖子门账本与既有证据）；不验证运行时/PIE 玩法或视觉像素；A09/A11 等 holdout 仍显式未闭合，PASS 仅代表 §6.4 的已闭合 P2 子集；`RunTests.ps1` 自动化测试不是本卡验收命令，需单独运行并如实记录（本卡不新增/不修改 C++ 测试）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见工作提交；`py Tools/audit_original_replica.py --phase P2 --strict` 输出 `ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0`；`--self-test` 输出 `ORIGINAL_REPLICA_P2: SELF-TEST 36 false promotions rejected`。
- 验收：preflight ready、log_scan RESULT: 0、audit_tooling RESULT: clean、audit_data skill doc matches、harvest_skill up to date；三个子门与 P1 strict 均 PASS。
- 偏差与风险：21 条 holdout 仍保持未证（A09/A11 等不在 PASS 声明内）；总门只读不重跑 UE；`Tools/RunTests.ps1` 未在本卡重跑（盲区已写入报告）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 760 节 / `Docs/reports/LXJ-717-p2-stage-gate-report.md` / `Saved/OriginalClient/p2-04/audit-output.json`
