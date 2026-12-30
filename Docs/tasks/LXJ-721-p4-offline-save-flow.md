# 任务卡：LXJ-721（P4-01 离线存档与交互闭环）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词）。
> scope：`offline_save_ui_flow`；基线提交：`71fb9fbb`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号。

## 唯一目标

P4-01：把本地副本存档升级为版本化 `USaveGame`（角色名册 + 账号设置），实现 v0→v1 迁移、损坏/不可读时备份回退、旧纯文本账号文件迁移；登录「保存账号」、选角（选槽/删除确认/登出/进世界）、创建（取消/提交）全部读写这套存档并打 `[LingXuJie] OFFLINE_SAVE:` 日志；新增 `LingXuJie.OfflineSave.*` 自动化测试全绿，P4 静态门通过。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Source/LingXuJie/LXJSaveGame.h`、`LXJFlowSubsystem.h/.cpp`、`LXJLoginWidget.cpp`（保存账号段）、`LXJSelectWidget.cpp`、`LXJCreationWidget.cpp`
- `Docs/plans/original-client-replica-plan.md` §8（P4 验收行与硬边界）

## 允许修改

- `Source/LingXuJie/LXJSaveGame.h`（只追加 `UPROPERTY`，类布局变化按硬约束 2b 处理）
- `Source/LingXuJie/LXJOfflineSave.h/.cpp`（新增：纯函数迁移 + 槽位读写 + 备份/回退 + 设置/旧文本迁移）
- `Source/LingXuJie/LXJFlowSubsystem.h/.cpp`、`LXJLoginWidget.cpp`、`LXJSelectWidget.cpp/.h`、`LXJCreationWidget.cpp`（接线与日志）
- `Source/LingXuJie/Private/Tests/LXJOfflineSaveTests.cpp`（新增）
- `Tools/original_import/p4_save.py`、`Tools/audit_original_replica.py`（P4 静态门）、`Assets/OriginalClient/manifests/p4-save-*.json`
- `Docs/tasks/LXJ-721-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、`Docs/reports/*`

## 禁止

- 不联网、不运行原客户端、不回写原版/官方存档目录、不声称原版协议或存档时机。
- 不把 B01–B10 提升为 verified；B10 保持 `needs_owner`；`unapproved_original_persistence_claims=0`。
- 不改既有 P1/P2/P3 验收行与门禁阈值；不删测试；不扩大任务。
- 不擅自关闭编辑器；类布局变化（新增 UPROPERTY/UCLASS）走官方编译路径（硬约束 2b）。

## 执行步骤

1. `ULXJSaveGame` 加 `Version`（0 = 无版本旧档，1 = 当前）；新增 `ULXJSettingsSaveGame`（`Version`/`AccountName`/`bRememberAccount`）。
2. `LXJOfflineSave`：`MigrateRoster`（0→1：级别钳制、截断 >5、修正 SelectedIndex、写 Version；>当前版本拒绝）、`MigrateSettings`；`SaveRoster` 写主槽前先把旧主槽存为备份槽，`LoadRoster` 主槽损坏/版本过新→回退备份→`RecoveredFromBackup`，读成功但迁移→重写主槽；`LoadSettings` 无设置槽时迁移 `Saved/LXJLoginAccount.txt` 并删除旧文件。
3. `ULXJFlowSubsystem::LoadRoster/SaveRoster` 改调 `LXJOfflineSave` 并记录来源与回退日志；`LXJLoginWidget` 保存账号改走设置存档；选角/创建按钮保留原事件并补日志（删除确认两步、登出、进世界、创建取消）。
4. 测试 `LingXuJie.OfflineSave.*`：迁移、未来版本拒绝、测试槽往返、主槽损坏回退备份、设置往返、旧文本账号迁移、缺失返回 NotFound。
5. `Tools/original_import/p4_save.py` 账本（角色/设置/迁移/UI 流程接线引用/测试清单/旧文本迁移）+ `audit_original_replica.py --phase P4 --gate static --strict` 与 `--self-test`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready
bash Tools/run_tests.sh
# 测试日志 Saved/Logs/tests.log 中 LingXuJie.OfflineSave.* 全部成功，且无失败测试（exit 0）
py Tools/audit_original_replica.py --phase P4 --gate static --strict
# ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=<N> version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0（exit 0）
py Tools/audit_original_replica.py --phase P4 --gate static --self-test
# ORIGINAL_REPLICA_P4_STATIC: SELF-TEST <N> false promotions rejected（exit 0）
py Tools/audit_original_replica.py --phase P2 --strict
# 原 ORIGINAL_REPLICA_P2_STATIC: PASS 行不变（exit 0）
bash Tools/log_scan.sh
# RESULT: 0
bash Tools/audit_tooling.sh
# RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：自动测试证明存档结构、迁移、回退、设置/旧文本迁移和 UI 接线编译运行；P4 静态门证明源码引用与账本一致。
- 盲区：不证明原版存档二进制格式/路径/时机（研究区未证）；不证明真实玩家在 UMG 上的点击手感，需 PIE 界面验证；B01–B10 仍未决。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改阈值、删测试或走非官方绕路掩盖。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`（未提交的交接不算完成）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 提交：见工作提交（`git log` 中 `LXJ-721 P4-01`）；验收：`ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0`。
- 验收：`ORIGINAL_REPLICA_P4_SAVE: PASS … offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0`；`--self-test` 40 false promotions rejected；`p4_save.py --self-test` 45；run_tests 185/0；P3 子门重跑 PASS；preflight ready、log_scan RESULT: 0、audit_tooling RESULT: clean。
- 偏差与风险：因修改 `LXJFlowSubsystem.cpp`/`LXJLoginWidget.cpp`，P3-01/P3-02 账本源码哈希漂移，已按官方路径刷新（`p3_frontend --assemble`、`p3_catalog --build/--readback/--check`）后 P3 门重过；`p3_catalog --assemble` 会删证据并降级账本，避免单跑。
- 盲区：仅离线适配（offline_adaptation）；原版存档时机/协议/服务器持久化 B10 仍 needs_owner；未在 PIE 中实点 UMG 登录/选角/创建流程。
- 完整证据：`Docs/NEXT-SESSION.md` 第 764 节 / `Docs/reports/LXJ-721-p4-offline-save-flow-report.md`
