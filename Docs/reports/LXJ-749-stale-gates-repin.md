# LXJ-749 报告：三个漂移旧静态门重钉（p3_frontend / p3_catalog / p4_save）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-749.md`；原资产修改：`否`（只改工程内 ledger 与覆盖矩阵/文档；未改 C++/Content/Config/原版资产）。

## 1. 背景与诊断

LXJ-747 实测三个 P3/P4 静态门 FAIL，原因是 ledger 把源码 SHA-256 钉死在 `--assemble` 当时：

| 门 | 上次组装置信（git） | 当前失败 | 根因 |
| --- | --- | --- | --- |
| `p3_frontend` | LXJ-724（`3725da4f`） | `ledger sources differ from disk` | LXJ-725..739 改 `LXJLoginWidget.cpp`（+1426/−216 行）、`LXJFrontEndModes.cpp`（+19）后未重钉 |
| `p3_catalog` | LXJ-721（`f1aa555c`） | `frozen_sources` 6 项 sha/byte_size 不符 | 同上（`LXJCreationWidget.cpp` 98506→98560、`LXJFlowSubsystem.cpp` 12367→12818、`LXJFrontEndModes.cpp` 66444→67238、`LXJGameMode.cpp` 3411→3499、`LXJLoginWidget.cpp` 71774→140092 等） |
| `p4_save` | LXJ-721（`f1aa555c`） | 2 个源码 sha/size 不符 + `tests.log` 比扫描源码旧 | 同上 + 上次自动化测试 `Saved/Logs/tests.log` 是 2026-12-30 18:32（早于 LXJ-739 改源码） |

诊断还确认：`p3_frontend` 声明的 24 个 UI 绑定源码标记（`Flow->NotifyOfflineFrontend(... LoginSceneReady/ServerSelected/ServerConnectRequested/LoginSubmitted/SecondPasswordClosed)`、`Flow->ContinueAfterLogin()`）在改后的 `LXJLoginWidget.cpp` 中**仍在**（grep 6/6 命中），即失败是钉值过期而非语义漂移。

## 2. 做了什么（全部用工具自带流程，未手改 ledger）

1. **刷新测试证据**：`bash Tools/run_tests.sh`（官方 `UnrealEditor-Cmd.exe -ExecCmds="Automation RunTests LingXuJie" -unattended`，编辑器未运行）→ `completed=185 failed=0` / `ALL TESTS PASSED`；重写 `Saved/Logs/tests.log`。
2. **`p3_frontend`**：
   - `py Tools/original_import/p3_frontend.py --assemble` → `P3 FRONTEND ASSEMBLE: OK ledger=... states=7 events=17 transitions=24 ui_bindings=24`
   - `--check` → `ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0`
   - `--self-test` → `ORIGINAL_REPLICA_P3_FRONTEND: SELF-TEST 20 false promotions rejected`
3. **`p3_catalog`**（含官方 headless UE 两步，编辑器未起 GUI）：
   - `--assemble` → `P3 CATALOG ASSEMBLE: OK ledger=... tables=110 catalog_refs=110`
   - `--build`（`UnrealEditor-Cmd -run=pythonscript` 复用已有 `/Game/OriginalClient/P3/ui/WBP_P3Catalog`，`reused=True`）→ `P3 CATALOG BUILD: OK entries=110`
   - `--readback`（只读）→ `ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0`
   - `--check` → `ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0`
   - `--self-test` → `ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST 20 false promotions rejected`
4. **`p4_save`**：
   - `--assemble` → `ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 corrupt_fallback=1 b_needs_owner=10 unapproved_original_persistence_claims=0 offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0`（wrote ledger 17,698 B）
   - `--check` → 同一 PASS 行
   - `--self-test` → `SELF-TEST: PASS (45/45 mutants rejected; base accepted)`

工作区实际改动只有 3 个 ledger 文件（`git diff --stat`：`p3-catalog-ledger.json` 42 行、`p3-frontend-ledger.json` 12 行、`p4-save-ledger.json` 8 行）——内容是源文件/测试的钉值（sha256/byte_size、tests 结果映射），`p3-frontend-plan.json` / `p3-catalog-plan.json` / schema / staging 组装结果与原来字节一致（未变）。

## 3. 覆盖矩阵更新

| 单元 | 原状态 | 新状态 | verify / expect |
| --- | --- | --- | --- |
| `M0.FLOW.STATE_MACHINE` | implemented | **readback_verified** | `py Tools/original_import/p3_frontend.py --check` → `ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0` |
| `M0.SAVE.OFFLINE` | implemented | **readback_verified** | `py Tools/original_import/p4_save.py --check` → `ORIGINAL_REPLICA_P4_SAVE: PASS ... offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0` |
| `M2.CATALOG.TABLES` | implemented | **readback_verified** | `py Tools/original_import/p3_catalog.py --check` → `ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0` |

`Docs/REPLICA-COVERAGE.md` 已重生成：`STATUS: not_started=5 extracted=3 implemented=11 readback_verified=12 original_verified=0 blocked=2`（33 单元不变，readback_verified 9→12）。
`Docs/plans/replica-global-plan.md` §6/§7 同步：三个门已重钉并 PASS；它们仍钉源码 sha / tests.log，以后改相关源码或重跑测试后需按同一 `--assemble` 流程重钉（否则 `--check` 如实 FAIL）。

## 4. 怎么验证的

```bash
bash Tools/run_tests.sh
# -> completed=185 failed=0  log=.../Saved/Logs/tests.log   ALL TESTS PASSED
py Tools/original_import/p3_frontend.py --check
# -> ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/original_import/p3_frontend.py --self-test
# -> ORIGINAL_REPLICA_P3_FRONTEND: SELF-TEST 20 false promotions rejected
py Tools/original_import/p3_catalog.py --check
# -> ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/original_import/p3_catalog.py --self-test
# -> ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST 20 false promotions rejected
py Tools/original_import/p4_save.py --check
# -> ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 corrupt_fallback=1 b_needs_owner=10 unapproved_original_persistence_claims=0 offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0
py Tools/original_import/p4_save.py --self-test
# -> SELF-TEST: PASS (45/45 mutants rejected; base accepted)
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=33 m0=8 m1=10 m2=2 m3=7 x=6 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=11 readback_verified=12 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py   # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                    # PREFLIGHT: ready
bash Tools/audit_tooling.sh              # RESULT: clean
bash Tools/log_scan.sh                   # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                   # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/harvest_skill.py --check        # class register is up to date
py Tools/retro.py check                  # RESULT: OK
```

## 5. 覆盖范围与盲区

- 覆盖：三个门重钉后 `--check`、`--self-test`（20 / 20 / 45 个负例全拒）全 PASS；`p3_catalog` 的 headless UE `--build`/`--readback` 也重新跑通；覆矩阵三单元升级有可复现命令与期望行；测试 185/0 实跑。
- 盲区：重钉只证明「当前源码仍满足各工具声明的断言 + 测试通过 + ledger 与磁盘一致」；**不证明**与原版客户端语义一致（证据等级仍 `static_extract` / `offline_adaptation`）；不运行原客户端、不联网；B07/B10 仍 `needs_owner`。
- 注意：这三门继续钉源码 sha256 / tests.log —— 之后再改 `LXJLoginWidget.cpp` / `LXJFlowSubsystem.cpp` / `LXJFrontEndModes.cpp` 等或重跑测试，需按同一 `--assemble` 流程重钉（这是设计使然，非本卡问题）。

## 6. 下一步（候选）

1. **LXJ-750 m0_frontend_verify**：M0 剩余 `implemented` 单元（建角预览、进世界、离线存档已升级；前端状态机已升级）补 verify/expect 并重跑需编辑器的检查（`charmake_scene_check`、`login_scene_check`、`select_scene_check`）→ 更新矩阵日期。
2. **LXJ-751 login_shipping_repack_verify**：Shipping 重烤 + 真启动启动器截 UMG 登录画面（当前 `PACKAGE STALE`）。
3. **loose_files_diff_2026**：散文件 `Resource/Ini/Data/ServerSet` 2025 vs 2026 只读 diff。
4. **diff_entries_2026_triage**：543 条 2026 差异条目用途鉴定。
5. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
