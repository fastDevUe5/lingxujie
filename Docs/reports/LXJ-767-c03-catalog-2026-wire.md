# LXJ-767 报告：C03 目录 2026 接线（WBP_P3Catalog 切到 2026 staging + 证据链重接）

日期：2027-01-01；任务卡：`Docs/tasks/LXJ-767.md`；原资产修改：`否`（只读 2026 已装版派生源/台账；写工程 `Tools/`、`Source/`、
`Assets/OriginalClient/{staging,manifests}/`、`Docs/` 与 `Saved/` 本地产物；不改原版资产/原包/研究区）。

## 1. 做了什么

- **C++ 切换（`WBP_P3Catalog` 默认路径）**：
  - `Source/LingXuJie/LXJCatalog.h`：`StagingRelPath` `Assets/OriginalClient/staging/c03-shape-catalog.json` →
    `Assets/OriginalClient/staging/c03-shape-catalog-2026.json`（`LXJCatalog::LoadProjectStaging` 读 2026 staging）；
    头注释改为 2026 源；`LXJCatalog.cpp` 头注释同步。
  - `Source/LingXuJie/Private/Tests/LXJCatalogTests.cpp`：2026 常量——`uniform width tables 86→87`、`varying width
    tables 24→23`、`null columns count 24→23`；首条表 `Resource/AbilityBaseInfo_N.bin`（type 9630 / rows 68）、分组
    66/32/6/6、889 widgets、class counts 2026 与 2025 相同，不改。
- **`Tools/original_import/p3_catalog.py` 按 2026 源重建（证据链）**：
  - `SOURCE_REL` → `Assets/OriginalClient/manifests/c03-shape-source-2026.json`（LXJ-765 派生源 sha `7ead3fc2…`）；
    `STAGING_REL` → `Assets/OriginalClient/staging/c03-shape-catalog-2026.json`；`CATALOG_ID` →
    `p3-c03-shape-catalog-2026-v1`（`STAGING_SCHEMA` const 同步）；
  - `EXPECTED_UNIFORM 87` / `EXPECTED_VARYING 23`；`EXPECTED_SOURCE_CHECKS` = 2026（profiled_rows 142,228 /
    profiled_columns 1,080 / decoded_bytes 12,558,476 / uniform 87 / varying 23 / version_bases
    {15042016:29, 20040308:42, 20150413:12, 20230131:27} / decoded 110 / blocked 0 / encoding {binary:20,cp949:31,utf-8:59}）；
  - `compute_baseline` 的 `recon_frozen` 保留冻结的 `Docs/recon/c-c03.json` 并含 2026 派生源（7 项）；`CARD`/`ledger_id`/
    `plan_id` 保持 LXJ-719 lineage（`audit_original_replica` P3 门要求 `card == "LXJ-719"`）；`--assemble/--build/--readback`
    生成物：`p3-catalog-plan.json`、`p3-catalog-{plan,ledger}.schema.json`、`p3-catalog-ledger.json`、staging（内容不变）。
- **门禁/台账同步**：
  - `Tools/audit_original_replica.py` P3：`P3_CATALOG_COUNTS` 与 `source_checks` 期望 `uniform 86→87`、`varying 24→23`。
  - `Tools/c03_tables_2026_downstream.py` `downstream.catalog`：`wired: false→true`、`widget_reads` →
    `c03-shape-catalog-2026.json`、note 更新；PIN 不变（2025 staging `c03-shape-catalog.json` 原样冻结，sha
    `d08edfed…`）；`--write` 重写 `c03-catalog-2026-apply.json`（sha `4d290bc6…`）。
  - `Tools/original_import/ue_p3_catalog_build.py` docstring 注释同步 2026 staging 路径。
- 流程：纯 Python（`p3_catalog --assemble`；`c03_tables_2026_downstream --write/--check`）→ owner 2027-01-01 批准关
  GUI 编辑器一次（`editor_restart.py --action close --owner-approved --reason "LXJ-767 C++ compile + run_tests + headless
  p3_catalog build/readback need the GUI editor closed (owner approved 2027-01-01)"`）→ `build_all.sh --skip-level` →
  `run_tests.sh` → `p3_catalog --build/--readback/--check/--self-test` → `p3_frontend --check` → P3 静态门 + self-test →
  `EditorGuard -Action restart` + `SetupLayout.ps1`。

## 2. 结果

### 2.1 数据侧（纯 Python）

```powershell
py Tools\original_import\p3_catalog.py --assemble
# P3 CATALOG ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p3-catalog-ledger.json tables=110 catalog_refs=110
py Tools\c03_tables_2026_downstream.py --write
# C03_DOWNSTREAM_2026: WROTE Assets/OriginalClient/manifests/c03-shape-source-2026.json
# C03_DOWNSTREAM_2026: WROTE Assets/OriginalClient/staging/c03-shape-catalog-2026.json
# C03_DOWNSTREAM_2026: WROTE Assets/OriginalClient/manifests/c03-catalog-2026-apply.json
# C03_DOWNSTREAM_2026: PASS tables=110 unchanged=88 changed=22 rows_2025=160374 rows_2026=165493 uniform=87 varying=23 decoded_bytes_2026=12558476 catalog_sha=2ebbe17163d3 dt_affected=16 dt_retaken=0
```

- `p3-catalog-plan.json`（sha `2368e44e…`，3,348 B）：`source` = `c03-shape-source-2026.json`（`7ead3fc2…`，30,609 B）、
  `staging` = `c03-shape-catalog-2026.json`（本机 CRLF 盘面 raw sha `e0957dd3…`，27,628 B；LF 归一内容 sha
  `2ebbe17163d3e801d619f8195ed9cf5722e13b8bb61c47f0447e896962214444`，26,574 B == LXJ-765 的 2026 staging；git 提交内容
  以 LF 存，`git diff` 无内容差异）。
- `p3-catalog-ledger.schema.json`：`uniform_width_tables const 87`、`varying_width_tables const 23`。
- `c03-catalog-2026-apply.json`（sha `4d290bc6…`）：`downstream.catalog.wired=true`、`widget_reads =
  Assets/OriginalClient/staging/c03-shape-catalog-2026.json`、`p3_02_staging_2025.sha256 d08edfed…` 不变、
  `staging_2026.sha256 2ebbe171…`。
- 2025 staging `Assets/OriginalClient/staging/c03-shape-catalog.json` 未动（raw sha `d08edfed…`，同 LXJ-765 PIN）。
- `py Tools\c03_tables_2026_downstream.py --check`（p3 assemble 之后复跑）→ `C03_DOWNSTREAM_2026: PASS … catalog_sha=2ebbe17163d3 …`。

### 2.2 编译 / 测试（owner 批准关 GUI 编辑器后）

- 关编辑器：`py Tools/editor_restart.py --action close --owner-approved --reason "LXJ-767 …"` → `sent WM_CLOSE to pid
  9244 / closed / recorded close`；`EditorGuard -Action check` → `editor is not running`。
- `bash Tools/build_all.sh --skip-level`（日志 `Saved/scratch/lxj767_build.log`）→ `1/2 building LingXuJieEditor /
  Result: Succeeded / build exit code: 0 / 2/2 skipped (--skip-level): the level is untouched / Done`。
- `bash Tools/run_tests.sh`（`Saved/scratch/lxj767_tests.out`）→ `completed=185 failed=0 log=…/Saved/Logs/tests.log /
  ALL TESTS PASSED`；`Saved/Logs/tests.log` 里 `LingXuJie.OfflineCatalog.{StagingShapeOnly,GroupingAndNullColumns,
  ReadOnlyOfflineConstraints,UmgTreeMatchesStaging}` 4 条全 `Result={Success}`（185 条 Success 总数）。

### 2.3 目录证据链（headless `UnrealEditor-Cmd -run=pythonscript`；GUI 编辑器关闭）

```powershell
py Tools\original_import\p3_catalog.py --build
# P3 CATALOG BUILD: OK entries=110
py Tools\original_import\p3_catalog.py --readback
# ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0
py Tools\original_import\p3_catalog.py --check
# ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
py Tools\original_import\p3_catalog.py --self-test
# ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST 20 false promotions rejected
```

- 引擎日志 marker：`[LingXuJie] P3_CATALOG_BUILD_RUN: OK entries=110 widgets=889 reused=True seconds=0.045`（WBP 资产复用，
  不覆盖）；`[LingXuJie] P3_CATALOG_READBACK_RUN: OK widgets=889 root=P3Root tables=0`（只读，无 save/build API）。
- 重建后 ledger：`verdict pass`；`counts {tables 110, catalog_refs 110, shown_fields 7, column_semantics 0,
  datatable_imports 0, datatable_assets 0, b_needs_owner 10, unapproved_b_claims 0, uniform_width_tables 87,
  varying_width_tables 23, groups 4}`；`source_checks` 2026（见 §1）；`readback.entries 110 / source_match 110 /
  shown_fields 7 / widget_count 889`；`readback.static_tree_sha256`
  `133f6240246101a67c389765a49de53dc6ea599dafae80a3aafbe9e414d36e2f`（== LXJ-765 临时换入 2026 staging 后的官方读回
  2026 树；与 2025 staging 树差 39 格 = rows 20 + type 11 + version_base 6 + uniform 2）；`baseline.recon_frozen` 7 项
  （`c03-shape-source-2026.json` + `Docs/recon/c-c03.json` + b-needs-owner/contracts/ui-tree ×5）。
- 本地证据（不入库）：`Saved/OriginalClient/p3-02/build/{run-spec,import-output,build-evidence}.json`、`ue-build.log`；
  `Saved/OriginalClient/p3-02/readback/{readback-input,readback-output,readback-evidence}.json`、`ue-readback.log`。

### 2.4 门禁与回归

- `py Tools/audit_original_replica.py --phase P3 --gate static --strict` →
  `ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0`
- 同命令 `--self-test` → `ORIGINAL_REPLICA_P3_STATIC: SELF-TEST 44 false promotions rejected`
- `py Tools/original_import/p3_frontend.py --check` → `ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24
  guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0`
- `py Tools/original_import/p4_save.py --check` → `ORIGINAL_REPLICA_P4_SAVE: PASS … tests_total=185 tests_failed=0 …`
- `py Tools/triage_diff_2026.py --check` → `DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0`
- `py Tools/c03_tables_2026_downstream.py --check` → PASS（见 §2.1）。
- 重启编辑器：`EditorGuard.ps1 -Action restart` → pid 23328（MCP listening）+ `SetupLayout.ps1`；`Status.ps1`：
  `L_Character / actors 4 / camera 8950,-6200,3900 yaw 0 pitch -2.0 / default view: yes / windows: none / guard
  healthy`；`log_scan.sh` → `RESULT: 0 problem(s) worth reading`。

## 3. 覆盖矩阵与计划

- `M2.CATALOG.TABLES`：evidence/notes 追加 LXJ-767（默认路径已读 2026 staging、证据链 2026 重建、C++ 测试 87/23、
  `static_tree_sha256 133f6240…`、2025 staging 冻结）；状态保持 `readback_verified`，`baseline_2026` 保持 `differs`
  （22 表原版文件确实不同）；verify 不变 `py Tools/original_import/p3_catalog.py --check`。
- `X.APPLY.CATALOG_2026`：notes 追加（`wired=true`、`widget_reads=c03-shape-catalog-2026.json`、`--write/--check` PASS、
  玩法 DT 仍 `not_retaken`）；verify 不变 `py Tools/c03_tables_2026_downstream.py --check`。
- `py Tools/replica_coverage.py --write && --check` → `REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13
  unverified_claims=0`（`STATUS: not_started=4 extracted=3 implemented=8 readback_verified=23 original_verified=0 blocked=2`）。
- 计划 §1（新增 LXJ-767 条目）、§3 M2 当前、§7 第 20 条（owner 批次→21、之后→22）、§10 依据索引；`Docs/AUTHORITATIVE-TABLES.md`
  §2026 已装版下游状态第 3 条（WBP 现读 2026 staging）。

## 4. 怎么验证的

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\original_import\p3_catalog.py --assemble
# P3 CATALOG ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p3-catalog-ledger.json tables=110 catalog_refs=110
py Tools\original_import\p3_catalog.py --build
# P3 CATALOG BUILD: OK entries=110
py Tools\original_import\p3_catalog.py --readback
# ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0
py Tools\original_import\p3_catalog.py --check
# ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
py Tools\original_import\p3_catalog.py --self-test
# ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST 20 false promotions rejected
bash Tools/run_tests.sh
# completed=185 failed=0 / ALL TESTS PASSED（LingXuJie.OfflineCatalog.* 4 条 Success）
py Tools\audit_original_replica.py --phase P3 --gate static --strict
# ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0
py Tools\audit_original_replica.py --phase P3 --gate static --self-test
# ORIGINAL_REPLICA_P3_STATIC: SELF-TEST 44 false promotions rejected
py Tools\c03_tables_2026_downstream.py --check
# C03_DOWNSTREAM_2026: PASS tables=110 unchanged=88 changed=22 rows_2025=160374 rows_2026=165493 uniform=87 varying=23 decoded_bytes_2026=12558476 catalog_sha=2ebbe17163d3 dt_affected=16 dt_retaken=0
py Tools\original_import\p3_frontend.py --check
# ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
py Tools\original_import\p4_save.py --check
# ORIGINAL_REPLICA_P4_SAVE: PASS ... tests_total=185 tests_failed=0 ...
py Tools\triage_diff_2026.py --check
# DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0
py Tools\replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0
py Tools\audit_data.py
# 末行：skill doc : matches FIXED_PAYLOAD_17（inputs 10/11 = 既有 BLK-001）
bash Tools\audit_tooling.sh
# RESULT: clean
bash Tools\log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools\preflight.py
# PREFLIGHT: ready
```

## 5. 覆盖范围与盲区

- 覆盖：`WBP_P3Catalog` 默认路径改读 2026 staging（`LXJCatalog::StagingRelPath`）；C++ 契约与 2026 数值（uniform 87 /
  varying 23 / null 23，110 表 × 7 字段，889 widgets，分组 66/32/6/6）；`p3_catalog.py` 以 2026 派生源重建
  staging/plan/ledger 与 headless `--build`/`--readback` 证据（2026 staging 逐条 == UMG 树，树 sha `133f6240…` ==
  LXJ-765 临时换入 2026 staging 的读回树）；`--check`/`--self-test 20`；P3 静态门 + `--self-test 44`；`run_tests.sh`
  completed=185 failed=0；`c03_tables_2026_downstream --check`（`wired=true`）；`p3_frontend` / `p4_save` /
  `triage_diff_2026` / coverage 回归。
- 盲区：只切 shape-only 目录（7 个已证字段），**不写列名/列语义/玩法值**；玩法 DataTable 2026 重接不在本卡（`Assets/Data/*`
  仍 2025；`B02/B03/B04/B05` `needs_owner`）；`M2.CATALOG.TABLES` `baseline_2026` 保持 `differs`（22 表原版文件确实
  不同）但 WBP 已按 2026 显示；WBP 仍未挂进 PIE（`visible_in_pie=false`，同 LXJ-719）；未与客户端运行时同屏对照；未重烤
  Shipping（`PACKAGE STALE` 预期）；staging 在 Windows `core.write_json` 下盘面是 CRLF（raw sha `e0957dd3…` 记在
  p3 ledger；LF 归一内容 sha `2ebbe171…` 记在 LXJ-765 台账；两者内容一致，git 提交以 LF 存）。
- 过程事件：按 owner 2027-01-01 批准关闭 GUI 编辑器一次（记录在 `Saved/editor_restarts.json`），完成后
  `EditorGuard.ps1 -Action restart`（pid 23328）+ `SetupLayout.ps1`；恢复 `L_Character` 默认视角、windows none。

## 6. 下一步（候选）

1. **runtime_observation_owner_review**（需 owner）：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图；
   直接证据还影响 `research-unblock-plan.md` 的 owner_* 候选（U-EFF-2 / U-UI-2 / U-TAB-2）。
2. **research_unblock_static**（研究区离线只读候选，不需 owner）：U-EFF-1 / U-UI-1 / U-TAB-1（见 `Docs/plans/research-unblock-plan.md`）。
3. **17 原型单元升级**（`differs` / `pending_diff` 单元）——依赖 B02/B03/B04/B05 与 U-* 候选。
4. 玩法 DataTable 2026 重接（16 张受影响 DT_*）——待 owner 对 B02/B03/B04/B05 决策后的单独卡。
