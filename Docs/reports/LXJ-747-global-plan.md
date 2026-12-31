# LXJ-747 报告：全局规划改版——2026 已装版验收基准 + 覆盖矩阵 v0 + 运行时观察清单

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-747.md`；原资产修改：`否`。

## 1. owner 决策与基准（D41）

- owner 2026-12-31 会话原话：「要，基准选2026已装版」（针对问题「针对我们的目标复刻我本地安装的《新墨香》客户端是否有更好的全局规划方案替代或改进」）。
- 落盘 `Docs/DECISIONS.md` **D41**：验收基准 = 本机已装 2026 版 `C:\MoyoI\新墨香`（`MHVerInfo.ver` = `CNMX26122301 15090101`）；CN2025 固定源降为「等价解码证据源」——已证逐字节相同的条目沿用其解码/提取证据；2026 独有条目单列「2026 差异条目」；`pending_diff` 未逐条比对不得写「2026 一致」；原资产只读、运行原客户端/联网仍需 owner 批准。
- 已证差异（只读引用既有报告，未新读原包）：
  - `Map.pak` 4,381 共享条目 SHA-256 全一致 + 117 条 `xmas*` 新增（LXJ-743 §9 / NEXT-SESSION §799）
  - `Effect.pak` 1,729/1,729、`NPC.pak` 422/422、`Titan.pak` 264/264 零差异（LXJ-744）
  - `Character.pak` +386、`monster.pak` +23、`Pet.pak` +17：仅计数级，未逐条鉴定（→ 候选卡 LXJ-748）
- `AGENTS.md` 顶部「原作资产唯一真源与归因约束」首段改为 D41 口径，并在「接续入口」加第 5 条（覆盖矩阵入口）。

## 2. 改了什么

| 文件 | 内容 |
| --- | --- |
| `Docs/plans/replica-global-plan.md`（新） | 全局计划：D41 基准、覆盖矩阵真源、M0–M3 里程碑与退出条件、证据三级（L1 静态 / L2 推导 / L3 owner 批准运行时观察）、批量供给、执行协议、首批卡、与旧 P0–P4 的关系 |
| `Docs/plans/replica-coverage.json`（新） | 覆盖矩阵 v0：33 个功能单元，字段 `status / evidence_level / baseline_2026 / source / implementation / verify / expect / evidence / notes` |
| `Docs/REPLICA-COVERAGE.md`（新，生成） | 覆盖矩阵人看视图（由 `Tools/replica_coverage.py --write` 生成，勿手改） |
| `Tools/replica_coverage.py`（新） | 门禁 + 生成器：`--write` 渲染、`--check` 校验 schema/状态规则/命令必填/`original_verified` 需 `runtime_observed`/MD 与 JSON 一致 |
| `Docs/plans/runtime-observation-checklist.md`（新） | 给 owner 的运行时观察批次清单（A 前端 / B 世界与操作 / C 界面与系统；B01–B10 与散落「查不到」合并，全部待批准） |
| `Docs/plans/original-client-replica-plan.md` | 顶部加提示：已被新计划取代为全局进度真源，正文/P0–P4 台账保留为历史证据 |
| `Docs/DECISIONS.md` | 追加 §11 + D41 |
| `AGENTS.md` | 顶部基准段 + 接续入口第 5 条 |
| `Docs/LEARNING-INDEX.md` | 总览表加「要知道复刻做到哪了」入口行 |

未改：任何 Content 资产、C++、旧 P0–P4 台账 JSON、白名单/阈值。

## 3. 覆盖矩阵 v0 现状（33 单元）

| 里程碑 | 单元 | not_started | extracted | implemented | readback_verified | blocked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 启动链路与前端 | 8 | 0 | 0 | 4 | 4 | 0 |
| M1 17/19 图可玩闭环 | 10 | 1 | 0 | 8 | 1 | 0 |
| M2 主流程界面 UI | 2 | 1 | 0 | 1 | 0 | 0 |
| M3 全量内容 | 7 | 3 | 2 | 0 | 0 | 2 |
| X 横向底座 | 6 | 0 | 2 | 1 | 3 | 0 |
| **合计** | **33** | **5** | **4** | **14** | **8** | **2** |

要点：
- `readback_verified` 8 项：登录场景（LXJ-746）、前端 5 块 UMG 面板（p4_ui_alignment 本卡复跑 matched=97）、选角场景（LXJ-746 回归）、建角场景（LXJ-595）、17 图场景（LXJ-465..486/553）、贴图导入 7,135（LXJ-454）、音频导入 467+12（LXJ-455/462）、P1 导入管线（本卡复跑 PASS）。
- `implemented` 14 项里 8 项是**旧原型**（操作/战斗/怪物/掉落/背包/成长/HUD/世界玩家等），notes 写明不是原版；不得当原版验收通过。
- **旧静态门漂移（如实登记，未掩盖）**：`py Tools/original_import/p3_frontend.py --check`、`p3_catalog.py --check`、`p4_save.py --check` 当前都 FAIL——它们把 `LXJLoginWidget.cpp` / `LXJFlowSubsystem.cpp` 等源码 sha256 钉死在 ledger 里，LXJ-72x/746 改过源码后钉死了。矩阵对应单元保持 `implemented`，候选卡 LXJ-749 处理（重钉或迁移为矩阵验收命令）。
- `py Tools/check_package_freshness.py` 实测 `PACKAGE STALE`（LXJ-746 改 L_Login 后未重烤）→ `X.PACKAGING.SHIPPING` 记 `implemented`。

## 4. 怎么验证的（本卡实跑）

```bash
py Tools/replica_coverage.py --write
py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=33 m0=8 m1=10 m2=2 m3=7 x=6 unverified_claims=0
#    STATUS: not_started=5 extracted=4 implemented=14 readback_verified=8 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py
# -> ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/audit_b_needs_owner.py
# -> B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)
py Tools/audit_recon_evidence.py
# -> RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/original_import/p4_ui_alignment.py --check
# -> ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 ... deviation_registered=3 strict=not-requested
py Tools/audit_original_import.py --phase P1
# -> ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0
bash Tools/audit_tooling.sh        # -> RESULT: clean
bash Tools/log_scan.sh             # -> RESULT: 0 problem(s) worth reading
py Tools/retro.py check            # -> RESULT: OK
py Tools/harvest_skill.py --check  # -> class register is up to date
py Tools/audit_data.py             # -> skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 研究区输入 hash 漂移仍在，非本卡引入）
py Tools/preflight.py              # -> PREFLIGHT: ready
```

另：`py Tools/audit_original_replica.py --phase P3/P4` 实测 FAIL（`p3_frontend` / `p3_catalog` / `p4_save` 源钉过期）；`--phase P2` PASS、`audit_original_import.py --phase P1` PASS；`py Tools/next_task.py`（只读）`RESEARCH_DISPATCH: ready=7 blocked=4`。

## 5. 覆盖范围与盲区

- **覆盖**：D41 决策链与 AGENTS 一致；新计划/矩阵/观察清单落盘；矩阵状态规则由 `Tools/replica_coverage.py` 机器校验（verified 状态必须有命令+期望+证据；`original_verified` 必须有 `runtime_observed`；MD 与 JSON 一致）；矩阵 v0 每单元证据带卡号/日期。
- **盲区**：v0 状态来自既有卡/报告/检查输出（imported），本卡**未重跑**需要编辑器的检查（login/select/charmake scene check、audit_scene、replica_assets_audit）；不证明任何原版运行时行为；2026 逐条差异仅 Map.pak 已证（Effect/NPC/Titan 计数级零差异，Character/monster/Pet 仅计数）；UI 数据源与 2026 已装目录未 diff。
- 覆盖矩阵合计 33 单元是 v0 顶层单元，**不是**客户端全部功能项的穷尽清单（窗口系统按 253 窗口细分、其他地图按图细分等留待后续回填）。

## 6. 下一步（候选）

1. **LXJ-748 baseline_diff_2026**：2026 vs CN2025 全 7 包只读逐条 diff（补 Character +386 / monster +23 / Pet +17 条目清单与 SHA-256；产出 `baseline-diff` 台账 + 审计），把矩阵 `pending_diff` 依据补齐。
2. **LXJ-749 coverage_repin_stale_gates**：处理 3 个漂移旧静态门（p3_frontend / p3_catalog / p4_save）：重钉或迁为矩阵验收命令。
3. **LXJ-750 m0_frontend_verify**：给 M0 的 `implemented` 单元补 verify+expect；需编辑器的检查重跑并更新矩阵日期。
4. **LXJ-751 login_shipping_repack_verify**：Shipping 重烤 + 启动器真启动截图（当前 PACKAGE STALE）。
5. owner 审阅 `Docs/plans/runtime-observation-checklist.md`，批准批次 A（前端运行时观察）。
