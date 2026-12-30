# 任务卡：LXJ-719（p3_offline_catalog）

> owner：`DeepSeek Harness (lead)`；执行级别：`L2 核心`
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对；完成提交时卡可先改 `done`，指针提交随后把 `current.json` 改 `done`）。
> scope：`p3_offline_catalog`；基线提交：`1472401b`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险、指向 NEXT-SESSION 节号），完整证据、日志、台账写 NEXT-SESSION 或报告文件。卡正文控制在约 1 页，引用细节用「先读」指向。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

按 `Docs/plans/original-client-replica-plan.md` §7（P3-02）实现**可见的原版目录浏览与离线交互入口**：以 `Docs/recon/c-c03.json` 的 110 张已解码原版表的形状/目录 census 为唯一目录真源，产出 shape-only staging JSON（`Assets/OriginalClient/staging/c03-shape-catalog.json`），做一个官方 UMG 可浏览目录（显示全部 110 条、仅 7 个已证字段、按 `logical_path` 子目录分组、可读回、不联网、无自造替代资产），并新增 `Tools/original_import/p3_catalog.py`（`--assemble / --build / --readback / --check / --self-test`：plan/ledger/schema、headless `UnrealEditor-Cmd` 官方 API 证据、负例自测），输出可复现 PASS 行。C03 列当前**无消费方证据**（`Docs/recon/consumer-contracts.json` 仅覆盖 C01/C02），因此 **0 列接入 UDataTable/玩法**，不得新增任何 C03 `UDataTable`/`UPrimaryDataAsset`，不得给列命名/推断语义/写玩法数值；C03-H1..H4 与 A11 holdout 保持；B01–B10 保持 `needs_owner`/`runtime_admitted=false`，B09 的 NPC 对话/商店/任务运行时状态机 deferred；不运行原客户端、不联网、不改 P1/P2 资产与 LXJ-718 冻结文件。**本卡只做「表形状目录」，不得把未证列/文件名冒充成游戏物品/技能/NPC 文本内容目录。**

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 最新节（先 grep `^## ` 标题再按行范围读，重点第 761 节 LXJ-718 与第 760 节 LXJ-717）
- `Docs/plans/original-client-replica-plan.md` §7（行 300–355）；`Docs/LEARNING-INDEX.md`
- `Docs/recon/c-c03.json`（110 表，每表键固定：`logical_path/type/version_base/rows/uniform_columns/profiled/status/encoding_heuristic`；`uniform_columns` 对 24 张变宽表为 `null`）
- `Docs/recon/bin-staging-audio-contracts.json` 的 `contracts.C03`：`route=decoded_rows_to_staging_json_only`、`forbidden_outputs=[UDataTable,UPrimaryDataAsset,named_columns,gameplay_values]`、`datatable_generation_allowed=false`、`primary_data_asset_generation_allowed=false`、holdout `C03-H1`（列身份/类型）/`C03-H2`（行键语义）/`C03-H3`（玩法解释）/`C03-H4`（UDataTable/UPrimaryDataAsset 导入行为）全部 `unproven`、`runtime_admitted=false`
- `Docs/recon/consumer-contracts.json`（只含 C01/C02 → C03 列消费方证据 = 0）；`Docs/recon/b-needs-owner.json`（B01–B10 共 10 条、`runtime_admitted=false`）；`Docs/recon/ui-tree-contracts.json`（A11 holdout 保持）
- `Docs/tasks/TEMPLATE.md`、`Docs/tasks/LXJ-716-p2-ui-panel-sample.md`、`Docs/tasks/LXJ-718-p3-offline-frontend.md`、`Docs/reports/LXJ-716-p2-ui-panel-sample-report.md`、`Docs/reports/LXJ-718-p3-offline-frontend-report.md`
- 模板实现：`Tools/original_import/p2_ui.py`（`--build/--readback/--assemble/--check/--self-test`；headless `UnrealEditor-Cmd.exe -run=pythonscript` + 官方 UMG/DataTable API + plan/ledger/schema）、`Tools/original_import/p3_frontend.py`、`Tools/original_import/p2_character.py`（helpers：`read_json/write_json/sha256_file/validate_schema`）
- `Docs/UE5-OFFICIAL-REFERENCE.md`（API 查法：Engine/Source → 官方文档 → 实测）；`Docs/SKILL-MAP-RECON.md`（仅当流程/判据变更时同步）

## 允许修改

- 新增 `Assets/OriginalClient/staging/c03-shape-catalog.json`：只放 `c-c03.json` 已证字段（`logical_path/type/version_base/rows/uniform_columns/status/encoding_heuristic`；`profiled` 仅可作源字段记录，不算展示字段），带 `source_sha256`（`Docs/recon/c-c03.json` 的 SHA-256）、`staging_only=true`、`column_identity_proven=false`、`holdout_ids=[C03-H1,C03-H2,C03-H3,C03-H4]`；`uniform_columns=null` 保持 `null`，不得改成 0 或推算列数
- 新增 `Assets/OriginalClient/manifests/p3-catalog-plan.json`、`p3-catalog-plan.schema.json`、`p3-catalog-ledger.json`、`p3-catalog-ledger.schema.json`
- 新增 `Tools/original_import/p3_catalog.py`（可加 `Tools/original_import/ue_p3_catalog_*.py` 子脚本）
- 新增 C++ 源文件（如需：`Source/LingXuJie/LXJCatalog*.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJCatalogTests.cpp`）与新增 UMG 资产（只放 `/Game/OriginalClient/` 下新子目录如 `/Game/OriginalClient/P3/`，`staging_only=true`，在账本登记路径；不得覆盖/修改 P2 资产）
- 仅在必要且不在 LXJ-718 冻结列表内时，最小改动已有非冻结源文件/资产来显示目录；**任何情况下不得改动 p3_frontend 账本哈希的文件**；改后必须复跑 `py Tools/original_import/p3_frontend.py --check` 仍输出原 PASS 行
- `Saved/OriginalClient/p3-02/*`（证据，不入库）；`Docs/reports/LXJ-719-p3-offline-catalog-report.md`；本卡；`Docs/workflow/current.json`；`Docs/NEXT-SESSION.md`（handoff.py 写入）
- 仅当流程/判据/白名单改变时同步 `Docs/SKILL-MAP-RECON.md` / 对应门禁并跑 `audit_data.py`（不改变则不动）

## 禁止

- 不改 LXJ-718 冻结/哈希文件：`Source/LingXuJie/LXJOfflineFrontend.h`、`LXJOfflineFrontend.cpp`、`LXJFlowSubsystem.h`、`LXJFlowSubsystem.cpp`、`LXJLoginWidget.cpp`、`LXJSelectWidget.cpp`、`LXJCreationWidget.cpp`、`LXJGameMode.cpp`、`LXJFrontEndModes.cpp`、`Private/Tests/LXJOfflineFrontendTests.cpp`、`LingXuJie.Build.cs`、`Tools/original_import/p3_frontend.py`、`Assets/OriginalClient/manifests/p3-frontend-plan.json`/`p3-frontend-plan.schema.json`/`p3-frontend-ledger.json`/`p3-frontend-ledger.schema.json`、`Assets/OriginalClient/manifests/p2-ui-ledger.json`、`Docs/recon/b-needs-owner.json`、`Docs/recon/ui-tree-contracts.json`、`Docs/recon/c-c03.json`、`Docs/recon/consumer-contracts.json`、`Docs/recon/bin-staging-audio-contracts.json`（及其 schema）；不改任何 P1/P2 的 plan/ledger/schema、P1/P2 已导入资产；**不复用/不改既有 `Content/Data/DT_*.uasset`**（历史原型数据、来源非本卡已证原版列，不得当原版证据）；不新增 C03 `UDataTable`/`UPrimaryDataAsset`；账本/UI 不得出现 `named_columns`、`gameplay_values` 字段或值
- 不给 C03 列命名、推断类型/语义/主键，不显示/写入玩法数值或公式；不把 `uniform_columns=null` 的 24 张变宽表写成 0 列或编造列数；不把文件名当物品/技能/NPC 文本内容
- 不运行原客户端/原服，不联网（无 HTTP/socket）；不新增网络模块；不自造字体/贴图/控件替代原版素材；不用 placeholder/程序材质顶替；不引用未闭合的 HFL/17.map 整图；不修改/关闭 GUI 编辑器（GUI 编辑器在跑；本卡**没有**关闭编辑器/新增反射类型的 owner 预授权）
- 若确需新增 `UCLASS/USTRUCT/UENUM/UPROPERTY/UFUNCTION` 或关编辑器编译：先记录 blocker 并等 owner 明确批准，不擅自关编辑器、不擅自重启
- 不把任何 holdout（C03-H1..H4、A11 等）升级为 verified/admitted；B01–B10 保持 `needs_owner`、`runtime_admitted=false`；不把离线适配说成原版运行证据
- 不把计划命令写成已验证；同一问题连续两轮无新证据就停；批量资产遵守 ≤12 pilot / headless 规则（本卡尽量避免批量）

## 执行步骤

1. `Docs/workflow/current.json` 置 `in_progress` + `next_task` 指向本卡（`phase=P3`）；跑 `py Tools/preflight.py`。
2. 生成 shape-only staging JSON：从 `Docs/recon/c-c03.json` 全量抽取 110 表 7 个已证字段；写 `source_sha256`、`staging_only=true`、`column_identity_proven=false`、holdout 列表；断言 `tables=110`、`blocked=0`、`decoded=110`、`rows=137413`、`profiled_columns=1073`、`uniform_width_tables=86`、`varying_width_tables=24` 与 `c-c03.json.checks` 一致；`uniform_columns=null` 原样保留。
3. 实现可见目录浏览（官方 UMG，官方 API 构建，参考 `p2_ui.py --build`/`ue_p2_ui_build.py` 的 `UnrealEditor-Cmd -run=pythonscript` headless 路径）：在 `/Game/OriginalClient/` 新子目录建 UMG 资产，显示全部 110 条、每条的 7 个已证字段、按 `logical_path` 子目录分组（根 / `Resource/Client` / `Resource/QuestScript` / `Resource/InsDungeonScript` / 其它）、固定只读提示（如「仅目录形状；列语义未证；未接入玩法数据」），离线可打开；UI 视觉只能引用已存在的 P2-03 原版派生 UI 资产或官方 UMG 默认控件，不新造字体/贴图。若无法在不改冻结文件的前提下挂进 PIE，账本必须如实记 `visible_in_pie=false` 及原因，不得声称 PIE 可见；`--readback` 必须证明 110 条全在 UMG 树内且与 staging 逐条相等。
4. 写 `Tools/original_import/p3_catalog.py`：`--assemble` 生成 plan/ledger/schema 并写证据到 `Saved/OriginalClient/p3-02/`；`--build` 用 headless 官方 API 建 UMG 资产并写证据 marker；`--readback` 只读读回（条目 110、字段集合 7、与 staging 逐条相等、无本卡新增 C03 DataTable 资产、P1/P2 资产哈希不变）；`--check` 重算并输出 PASS 行；`--self-test` 至少 20 个 false promotion 被拒（表数/字段/列名/玩法值/holdout 增删/B `runtime_admitted`/`column_semantics`/`datatable_imports`/重复 `logical_path`/改 `source_sha256`/把 `null` 改成 0/扩字段等），全部 fail-closed。
5. 新增自动化测试（如 `Source/LingXuJie/Private/Tests/LXJCatalogTests.cpp`，Automation `LingXuJie.OfflineCatalog.*`，官方测试框架），覆盖 staging 解析、110 表、7 字段、分组、只读约束、无网络；`powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1` 全绿（总数 ≥ 176）。
6. 写报告 `Docs/reports/LXJ-719-p3-offline-catalog-report.md`（证据分级、覆盖、盲区、复现命令、偏差），填本卡结果（≤5 行），写工作提交；再改卡为 `done`、`current.json` 写 done 形态（`next_task=null`、`next_candidates` 顺序 `p3_stage_gate → owner_b01_b10_decisions → residual_semantics_holdouts`），用 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 做指针提交；收尾跑 `preflight.py`、`log_scan.sh`、`audit_tooling.sh`、`p3_frontend.py --check`。

## 验收命令与期望

```bash
py Tools/original_import/p3_catalog.py --assemble
# 期望：P3 CATALOG ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p3-catalog-ledger.json tables=110 catalog_refs=110
py Tools/original_import/p3_catalog.py --build
# 期望：P3 CATALOG BUILD: OK entries=110（headless UnrealEditor-Cmd、官方 UMG API、staging_only）
py Tools/original_import/p3_catalog.py --readback
# 期望：ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0
py Tools/original_import/p3_catalog.py --check
# 期望：ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/original_import/p3_catalog.py --self-test
# 期望：ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST 20 false promotions rejected
powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
# 期望：ALL TESTS PASSED（completed ≥ 176，failed=0）
py Tools/original_import/p3_frontend.py --check
# 期望：ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/log_scan.sh
# 期望：RESULT: 0
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：`c-c03.json` 110 表形状目录 110/110；staging JSON 与 UMG 读回逐条一致；UMG 只显示 7 个已证字段（`uniform_columns=null` 原样显示为未探形）；负例自测 ≥20；LXJ-718 与 P1/P2 未回归。
- 盲区（报告/账本必须如实写）：C03 列语义/主键/类型/玩法值全未证（C03-H1..H4 保持 holdout）；24 张变宽表只能显示行数/未探形列数；0 列有消费方证据，故 0 列接入 UDataTable/玩法；**物品/技能/装备/NPC 文本/任务内容目录不在本卡覆盖内（列名未证，不可冒充）**；历史 `Content/Data/DT_*.uasset` 未触碰、不作证据；A11 UI 运行时 holdout 不变；B01–B10 未观察；若 PIE 未挂入则 `visible_in_pie=false` 如实登记；UMG 字体/贴图运行时语义未重新证明。

## 止损

- 同一问题两轮无新证据 → 停下写「卡点报告」（官方路径出处、做了什么、证据行/截图、2–3 个怀疑原因、下一步 A/B）。
- 若必须新增反射类型或关闭编辑器：记录 blocker，等 owner 明确批准；不擅自操作 GUI 编辑器（改动前先 `Tools/EditorGuard.ps1 -Action check`）。
- 若 UMG 构建/读回两次失败：先诊断（headless commandlet、资产锁、路径、官方 API 前提），仍不通过则停下如实报告；**不得**用程序材质/自造占位/伪造读回/改基线来“通过”。
- 无法完成时：卡改 `blocked`，`current.json` 写 `blocked.reason`，不留半成品资产声称完成。

## 交接

- 结束前：报告 + 卡结果（≤5 行）+ 工作提交 + `Docs/workflow/current.json` 完成形态 + `py Tools/handoff.py --spec Saved/scratch/handoff.json` 指针提交；NEXT-SESSION 新节写「做到哪 / 怎么验证 / 下一步」。
- 接续信息写在 `current.json`（唯一真源）；不要另写断点卡片。

## 结果（≤5 行）

- 提交：见工作提交（`git log` 中 `LXJ-719 P3-02`）；`py Tools/original_import/p3_catalog.py --check` 输出 `ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0`。
- 验收：`--assemble` OK（tables=110 catalog_refs=110）、`--build` OK（entries=110）、`--readback` PASS（entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0）、`--self-test` 20 条负例全拒；`Tools\RunTests.ps1` completed=181 failed=0 ALL TESTS PASSED（含 5 条新增 `LingXuJie.OfflineCatalog.*`）；`p3_frontend.py --check` 原 PASS 行不变；preflight ready、log_scan RESULT: 0、audit_tooling RESULT: clean。
- 偏差与风险：owner 明确批准后关编辑器走 UBT 编译并重开（卡原无预授权，`editor_restarts.json` 记 `owner_approved: true`）；`LXJCatalog.h/.cpp` 为纯 C++ 非反射，`LXJOriginalPanelWidget.cpp` 仅加 P3 分支，Build.cs 未改；`visible_in_pie=false`（未挂进 PIE/L_CharSelect，如实登记）；根目录 0 表故 4 个分组头；`audit_data.py` 仍 1 条既有 BLK-001 研究区输入哈希差异（`inputs 10/11`，非本块引入，skill doc matches）。
- 盲区：C03 列语义/主键/类型/玩法值全未证（C03-H1..H4 holdout）；24 张变宽表只显示 `uniform_columns=null`；0 列接入 DataTable/玩法；物品/技能/装备/NPC 文本/任务内容目录不在本卡覆盖内；A11 与 B01–B10 原样。
- 完整证据：`Docs/NEXT-SESSION.md` 第 762 节 / `Docs/reports/LXJ-719-p3-offline-catalog-report.md`
