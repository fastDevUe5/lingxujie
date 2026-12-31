# LXJ-763 报告：研究区 dispatch 阻塞域排解阻计划（research_unblock_supply）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-763.md`；原资产修改：`否`（只读研究区 `Docs/replica-manifest.json`、`Docs/REPLICATION-PACKAGE.md`、`Docs/capability-report.md`、`Reports/*.json/jsonl`、`Tools/mhfile_codec.py`；不写研究区；写工程 `Docs/plans/`、`Tools/`、`Docs/plans/replica-coverage.json`）。
起点：`current.json.next_candidates` 首位 `runtime_observation_owner_review` 需 owner 本人操作；owner 2026-12-31 在 AskUserQuestion 选「跳过，先做 research_unblock_supply」。

## 1. 做了什么

- 新增 `Docs/plans/research-unblock-plan.json`（closed shape 机器账本）：4 个 blocked scope，每项 `domain / blockers / gated_units / decoded_evidence / candidates / verdict / verdict_note`；7 个候选（`static_research` 3、`owner_runtime_observation` 3、`owner_dynamic_capture` 1）。
- 新增 `Tools/audit_research_unblock_plan.py`：只读审计（研究区 manifest + 工程覆盖矩阵交叉校验）+ `--self-test` 10 条负例。检查：scope 集合 == `dispatch.blocked`；每 scope 的 blockers == manifest；blocker 是所属 domain 的 gap 且 `severity == blocking`；每个 blocker 被 ≥1 候选认领；candidate kind ∈ 三值；`static_research` 至少一条 `research:` 输入、不得带 `owner_decision`；`owner_*` 必须带 `owner_decision`；输入路径（`research:` / `engineering:` 前缀）必须存在；`verdict` 与候选种类一致；`decoded_evidence` ≥2 条且路径存在；`gated_units` 必须在 `Docs/plans/replica-coverage.json` 存在；`X.RESEARCH.SUPPLY` 的 `verify`/`expect` 必须接线本门禁。
- 新增 `Docs/plans/research-unblock-plan.md`：可读版（规则与边界、逐域现状/阻塞/候选/判定、M2/M3 供给映射、明确不做、门禁命令、维护规则）。
- `Docs/plans/replica-coverage.json` → `X.RESEARCH.SUPPLY`：implementation / verify（→ `py Tools/audit_research_unblock_plan.py --self-test`）/ expect / evidence / notes 更新；status 保持 `extracted`（仍是计划、未解阻）；重生成 `Docs/REPLICA-COVERAGE.md`。
- `Docs/plans/replica-global-plan.md`：头部索引、§1 LXJ-763 条目、§3 M2/M3 行（指向解阻计划）、§7（LXJ-763 记为 16；owner 批次→17；之后→18）、§10 索引。
- 研究区未改任何文件（其 git 工作树不动；dispatch 仍 ready=7 / blocked=4）。

## 2. 结果

### 2.1 数据（研究区实测，2026-12-31）

- `Docs/replica-manifest.json` sha256 `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`；`dispatch.ready` 7 / `dispatch.blocked` 4。
- blocked 与 blockers（gap severity 全为 `blocking`）：
  - `effect_content`（effect）：`effect_semantics`、`runtime_binding`；另 partial gap `effect_reference_binding`。
  - `ui_layout_events`（ui）：`ui_layout_events_fonts`；另 partial gap `mhcn_ini_opaque`。
  - `data_tables`（data）：`table_schema`、`runtime_binding`。
  - `network_protocol`（modules）：`main_client_absent`、`wire_format`；另 blocking gap `packed_payloads`（不属 dispatch blockers 列表）。
- 已解证据（计划账本 `decoded_evidence` 引用，路径由审计逐条验证存在）：
  - `Reports/mhfile-codec.json`：3,702/3,702 decoded（BEFF 3,264 + BEFL 3 + BIN 424 + BSAD 11）。
  - `Reports/mhfile-records.jsonl`：InterfaceScript 220（cp949 191 / utf-8 29；版本基 20150413×130、15042016×65、20040308×13、20230131×12）。
  - `Reports/audio-event-map.json`：#SOUNDNUM 5,844 / 399 唯一 SNDIDX 全命中 SoundList（1,675 条）。
  - `Reports/table-column-census.json`：110 表 decoded；86 等宽表 1,073 列 / 137,413 行；24 变宽表。
  - `Reports/ui-validation.json`：UI 877 条（547 图 / 2,148 表面、311 .bin 容器、10 CUR、1 ICO、启动器 8/8 引用闭合；无字体资产）。
  - `Reports/module-surface.json`：11 游戏/引擎模块无 BEFF/.bin/SoundList token、无 zlib/压缩导入；`Reports/protector-survey.json`：`MHClient-Connect.exe` → Themida/Winlicense (1.XX-2.XX)、`GameGuard.des` → UPX (3.08) [NRV, brute]；`Reports/protocol-candidates.json`：`mx.down.moyoi.cn`、INetwork WS2_32 IOCP 无 opcode、wire_format unclassified / dynamic_validation not_run。
  - 工程：`Docs/reports/LXJ-705-p0-ui-tree-boundaries.md`（220 脚本 225 属性名；H-UI-* holdout）、`Tools/prepare_login_ui.py`（已用脚本字段生成前端面板）、`Docs/reports/LXJ-755-c03-tables-2026-diff.md` + `Assets/OriginalClient/manifests/c03-tables-2026-diff.json`（2026 22 表 shape 对照）。

### 2.2 计划（4 scope / 6 blockers / 7 candidates / verdict）

| scope | blockers | verdict | gated_units | candidates |
| --- | --- | --- | --- | --- |
| `effect_content` | effect_semantics, runtime_binding | `static_partial_possible` | M3.EFFECTS | U-EFF-1 static_research（BEFF/BEFL 语法·指令字典·资源引用闭合）→ effect_semantics；U-EFF-2 owner_runtime_observation（C6）→ runtime_binding |
| `ui_layout_events` | ui_layout_events_fonts | `static_partial_possible` | M2.UI.WINDOWS, M3.NPC.SHOPS | U-UI-1 static_research（220 InterfaceScript 窗口/控件树/属性/引用模型 + D23 253 窗口对账）→ ui_layout_events_fonts；U-UI-2 owner_runtime_observation（C1/A6）→ ui_layout_events_fonts |
| `data_tables` | table_schema, runtime_binding | `static_partial_possible` | M2.CATALOG.TABLES, M3.NPC.SHOPS, M3.PET.TITAN | U-TAB-1 static_research（110 表候选列语义/跨表引用，hypothesis 级，用 LXJ-755 2026 值差）→ table_schema；U-TAB-2 owner_runtime_observation（B4/B5）→ runtime_binding |
| `network_protocol` | main_client_absent, wire_format | `owner_required` | （无） | U-NET-1 owner_dynamic_capture（动态抓包或解壳；默认不批准、不执行）→ 两个 blocker |

- 去重 gated units 5：`M3.EFFECTS`（blocked）、`M2.UI.WINDOWS`、`M3.NPC.SHOPS`、`M2.CATALOG.TABLES`（只到 shape-only）、`M3.PET.TITAN`。
- `network_protocol` 无静态可推进路径、不阻塞离线复刻（前端用本地状态机 `M0.FLOW.STATE_MACHINE` readback_verified；服务端不在安装包覆盖内）。

### 2.3 门禁输出

```
py Tools/audit_research_unblock_plan.py --self-test
  effect_content       domain=effect   blockers=2 verdict=static_partial_possible candidates=2 gated_units=1
  ui_layout_events     domain=ui       blockers=1 verdict=static_partial_possible candidates=2 gated_units=2
  data_tables          domain=data     blockers=2 verdict=static_partial_possible candidates=2 gated_units=3
  network_protocol     domain=modules  blockers=2 verdict=owner_required candidates=1 gated_units=0
  research manifest: C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json sha256=883c4cfb… at_write=883c4cfb…
RESEARCH_UNBLOCK_PLAN_SELF_TEST: PASS 10/10
RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5
```

- 负例 10 条全部被拒：删 scope / 删 blocker / 改 blocker 名 / 删掉认领 runtime_binding 的候选 / 非法 kind / owner 候选缺 owner_decision / 静态候选缺输入文件 / 假 gated unit / verdict 与候选种类矛盾 / 静态候选带 owner_decision。
- 其他门禁：`py Tools/next_task.py` → `RESEARCH_DISPATCH: ready=7 blocked=4`；`py Tools/replica_coverage.py --write && --check` → `REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0`；`py Tools/audit_original_client_plan.py` → `ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11`；`py Tools/audit_data.py` → 末行 `skill doc : matches FIXED_PAYLOAD_17`（inputs 10/11 = 既有 BLK-001）；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading`；`py Tools/retro.py check` → `RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。

## 3. 覆盖与盲区

- 覆盖：计划账本 vs 实时研究区 manifest 的 scope/blockers/domain gap severity 一致性；blocker 认领完整；候选输入文件存在；gated unit 存在；`X.RESEARCH.SUPPLY` verify/expect 接线；负例 10 条；覆盖矩阵 38 单元不变（`X.RESEARCH.SUPPLY` 仍 `extracted`）。
- 盲区：本计划**不产生新证据、不解阻**；static 候选可行性是据现有报告面的判断、未执行任何研究区候选块；owner_* 候选未获批准未执行；研究区日后若改 manifest（blocked 集合/blockers 变化）本门禁会 FAIL 提示更新；`research_manifest_sha256_at_write` 仅快照记录（不参与判定，避免 ready 变动误报）；不写列名/wire format/特效语义。

## 4. 产物

- `Docs/tasks/LXJ-763.md`、本报告、`Docs/plans/research-unblock-plan.md`、`Docs/plans/research-unblock-plan.json`、`Tools/audit_research_unblock_plan.py`、`Docs/plans/replica-coverage.json`（+`Docs/REPLICA-COVERAGE.md`）、`Docs/plans/replica-global-plan.md`、`Docs/NEXT-SESSION.md`（第 819 节）。
