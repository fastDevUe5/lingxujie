# LXJ-721（P4-01）离线存档与交互闭环报告

日期：2026-12-30
任务卡：`Docs/tasks/LXJ-721-p4-offline-save-flow.md`
计划：`Docs/plans/original-client-replica-plan.md` §8
证据等级：`offline_adaptation`（离线适配；未运行原客户端、未联网、未回写原版存档/配置目录）

## 1. 唯一目标与结论

把本地副本存档升级为版本化 `USaveGame`（角色名册 + 账号设置），实现 v0→v1 迁移、损坏/不可读时备份回退、旧纯文本账号文件迁移；登录「保存账号」、选角（选槽/删除确认/登出/进世界）、创建（取消/提交）全部读写这套存档并打 `[LingXuJie] OFFLINE_SAVE:` 日志；新增 `LingXuJie.OfflineSave.*` 自动化测试，P4 静态门通过。

验收实测（2026-12-30）：

```text
ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0
ORIGINAL_REPLICA_P4_STATIC: SELF-TEST 40 false promotions rejected
ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 corrupt_fallback=1 b_needs_owner=10 unapproved_original_persistence_claims=0 offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0
```

结论：**P4-01 离线适配子集通过**——本地存档/设置/名册读写、v0→v1 迁移、损坏回退备份、旧文本账号迁移、登录/选角/创建 UI 接线与 185 条自动化测试全绿（含 4 条 `LingXuJie.OfflineSave.*`）。**不是原版持久化/保存时机证明**：B10 仍 `needs_owner`，`original_persistence_claimed=false`、`network_enabled=false`、`unapproved_original_persistence_claims=0`。

## 2. 实现摘要（本块改动）

| 路径 | 说明 |
| --- | --- |
| `Source/LingXuJie/LXJSaveGame.h` | 追加 `UPROPERTY`：`ULXJSaveGame.Version`（0=无版本旧档，1=当前）；新增 `ULXJSettingsSaveGame`（`Version`/`AccountName`/`bRememberAccount`）。类布局变化，按硬约束 2b 用官方 UBT（`Tools/run_tests.sh` 路径重建 Editor 模块）编译，未重启编辑器。 |
| `Source/LingXuJie/LXJOfflineSave.h/.cpp` | 新增非反射离线存档层：`ELXJOfflineSaveStatus`（`NotFound / Ok / Migrated / RecoveredFromBackup / FutureVersion / Corrupt / SaveFailed`）、`FLXJOfflineSaveResult`；`MigrateRoster`（0→1：级别钳制、截断 >5、修正 SelectedIndex、写 Version；>当前版本拒绝）、`MigrateSettings`；`SaveRoster`（写主槽前把旧主槽存为备份槽 `LXJCharactersBackup`）、`LoadRoster`（主槽损坏/版本过新 → 回退备份 → `RecoveredFromBackup`；读成功但迁移 → 重写主槽）、`SaveSettings/LoadSettings/ClearSettings`（无设置槽时迁移 `Saved/LXJLoginAccount.txt` 并删旧文件）。槽位：`LXJCharacters`、`LXJCharactersBackup`、`LXJOfflineSettings`（官方 `USaveGame` 槽，经 `UGameplayStatics`）。 |
| `Source/LingXuJie/LXJFlowSubsystem.cpp` | `LoadRoster/SaveRoster` 改调 `LXJOfflineSave`，并记录来源与回退日志（`OFFLINE_SAVE: roster load status=` / `roster save status=ok`）。 |
| `Source/LingXuJie/LXJLoginWidget.cpp` | 登录「保存账号」改走 `LXJOfflineSave::LoadSettings/SaveSettings/ClearSettings`，并输出 `OFFLINE_SAVE: settings load status=` / `settings save account status=` / `settings cleared` 日志。 |
| `Source/LingXuJie/Private/Tests/LXJOfflineSaveTests.cpp` | 新增 4 条 Automation：`LingXuJie.OfflineSave.RosterMigration / RosterRoundTripAndBackup / SettingsMigration / SettingsRoundTripAndLegacyMigrate`（迁移、未来版本拒绝、测试槽往返、主槽损坏回退备份、设置往返、旧文本账号迁移、缺失返回 NotFound）。 |
| `Tools/original_import/p4_save.py` | 新账本工具：`--assemble`（写 `Assets/OriginalClient/manifests/p4-save-ledger.json` 并跨盘核对）、`--check`（只读审计：账本字段/来源 sha256 与字节数/10 条 UI 流程引用逐条对源码切片核对/`Saved/Logs/tests.log` 185 条结果核对/网络引用 0/B 台账 B01–B10）、`--self-test`（45 条负例全部被拒）。 |
| `Assets/OriginalClient/manifests/p4-save-ledger.json` | 新账本：`verdict=pass`、`evidence_grade=offline_adaptation`、`original_client_executed=false`、`original_persistence_claimed=false`、`network_enabled=false`；schema（roster/settings 两存档类、版本 0/1、字段）、slots、statuses 7 项、10 条 `ui_flow_refs_list`（6 条 settings 接线 + 4 条 roster 接线，均 `original_persistence_claimed=false`）、`claims`（2 条 offline_adaptation + 原版保存时机 `needs_owner`）。 |
| `Tools/audit_original_replica.py` | 扩展 `--phase P4 --gate static --strict`：子进程重跑 `p4_save.py --check` 与 `--phase P3 --gate static --strict` 并精确比对 PASS 行；独立校验 P4 账本（头字段/flag、10 条 UI 流程引用字段与计数、tests 三项一致、严格阈值 tests_total≥185、offline_save_tests≥4、network_refs=0、tests_failed=0）、复用 P3 B 台账校验并核对 `b_needs_owner=10`、`claims` 必须含 `original_save_timing(needs_owner)` 且 `unapproved_original_persistence_claims=0`；`--self-test` 40 条变异全拒；缺 `--gate static` 打印 usage 并 exit 2；写 `Saved/OriginalClient/p4-01/audit-output.json`。 |
| `Assets/OriginalClient/manifests/p3-frontend-ledger.json`、`p3-catalog-ledger.json` | 因本块修改了 `LXJFlowSubsystem.cpp`、`LXJLoginWidget.cpp`，P3 账本记录的源码 sha256/字节数漂移；按工具官方路径刷新：`p3_frontend.py --assemble`；`p3_catalog.py --build` → `--readback` → `--check`（⚠️ `p3_catalog.py --assemble` 会 unlink build/readback 证据并降级账本为 `assembled`，不要单跑；证据重生成后恢复 `pass`，`source_match=110`）。P3 门禁输出不变。 |

## 3. 验收命令与实测输出（2026-12-30）

```text
py Tools/preflight.py
PREFLIGHT: ready

bash Tools/run_tests.sh
Saved/Logs/tests.log：185 条 Test Completed，0 条失败；含
  LingXuJie.OfflineSave.RosterMigration            {Success}
  LingXuJie.OfflineSave.RosterRoundTripAndBackup   {Success}
  LingXuJie.OfflineSave.SettingsMigration          {Success}
  LingXuJie.OfflineSave.SettingsRoundTripAndLegacyMigrate {Success}

py Tools/audit_original_replica.py --phase P4 --gate static --strict
ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0

py Tools/audit_original_replica.py --phase P4 --gate static --strict --self-test
ORIGINAL_REPLICA_P4_STATIC: SELF-TEST 40 false promotions rejected

py Tools/audit_original_replica.py --phase P4                      # 缺 --gate static
usage: --phase P4 requires --gate static (py Tools/audit_original_replica.py --phase P4 --gate static --strict)   [exit 2]

py Tools/audit_original_replica.py --phase P3 --gate static --strict
ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0

py Tools/original_import/p3_catalog.py --check
ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0

py Tools/original_import/p4_save.py --check
ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 corrupt_fallback=1 b_needs_owner=10 unapproved_original_persistence_claims=0 offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0

py Tools/original_import/p4_save.py --self-test
SELF-TEST 45 false promotions rejected

bash Tools/log_scan.sh
RESULT: 0

bash Tools/audit_tooling.sh
RESULT: clean

py Tools/audit_data.py
skill doc       : matches FIXED_PAYLOAD_17   （仍 1 条既有研究区输入哈希差异，非本块引入）

py Tools/harvest_skill.py --check
class register is up to date
```

证据文件：`Saved/OriginalClient/p4-01/audit-output.json`（`verdict=pass`、`strict=true`、`errors=[]`、`facts={offline_save:1, roster:1, settings:1, ui_flow_refs:10, version_migration:1, b_needs_owner:10, unapproved_original_persistence_claims:0, corrupt_fallback:1}`；子门 `save` rc=0 line_found=true、`p3` rc=0 line_found=true）。

## 4. 覆盖范围与盲区

- 覆盖：`LingXuJie.OfflineSave.*` 4 条自动化测试证明存档结构、v0→v1 迁移、损坏回退备份、设置往返、旧文本账号迁移、缺失/未来版本处理；P4 静态门证明 10 条 UI 流程接线与 6 个源文件哈希与磁盘一致、B 台账 10 项 `needs_owner`、网络引用 0、无未批准原版持久化声明。P3 子门与 P3 账本在刷新后重新通过。
- 盲区：**不证明**原版存档二进制格式/路径/保存时机/账号协议/服务器持久化（B10 `needs_owner`，研究区未证）；**不证明**真实玩家在 UMG 面板上点击（登录保存账号、选角删除确认、登出、进世界、创建取消/提交）的运行时行为与手感——本次未在 PIE 中实点验证；**不验证** PIE 渲染/UMG 可见性；B01–B10 全部保持 `needs_owner`、`runtime_admitted=false`。
- 目标校准：owner 2026-12-30 校准——当前第一目标 = 复刻与原作一样的客户端；本块的离线存档层仍是 `offline_adaptation`，不冒充原版持久化；后续需要固定源对照推进原版一致。

## 5. 偏差与风险

- 因修改 `LXJFlowSubsystem.cpp` / `LXJLoginWidget.cpp`，P3-01/P3-02 账本源码哈希漂移，必须按上述官方命令刷新账本与 P3-02 证据（`--build` + `--readback`）后 P3 门禁才重新通过（`p3_catalog.py --assemble` 会删证据并降级账本，已避免）。
- 未关闭/重启编辑器；类布局变化由 `Tools/run_tests.sh` 的官方 UBT/编辑器 commandlet 路径编译验证。
- 未运行原客户端、未联网、未回写原版存档/配置原件。

## 6. 下一步候选

1. P4 运行时闭环验证：在 PIE 中真实操作登录/选角/创建/删除/登出/进世界，读 `[LingXuJie] OFFLINE_SAVE:` 日志与 UMG 行为，补上本块盲区。
2. 原版固定源对照推进（owner 校准第一目标）：用研究区固定源逐面板对照登录/选角/创建界面与流程，把能证的部分登记为证据，B 类仍需 owner 批准。
3. B10/B01–B10 观察申请：需 owner 批准才能记录原版运行时保存时机/协议；未批保持 `needs_owner`。

完整证据：`Docs/NEXT-SESSION.md` 第 764 节 / 本报告。
