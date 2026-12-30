# LXJ-719（P3-02 原版表形状目录）报告

日期：2026-12-30　phase：P3　scope：`p3_offline_catalog`　卡：`Docs/tasks/LXJ-719-p3-offline-catalog.md`　基线提交：`1472401b`（前序卡提交 `650c3506`）

## 唯一目标与交付

以 `Docs/recon/c-c03.json`（110 张已解码原版表的形状/目录 census）为**唯一目录真源**，产出一个 **shape-only staging JSON** 与一个**官方 UMG 只读目录浏览**（`/Game/OriginalClient/P3/ui/WBP_P3Catalog`），并新增 `Tools/original_import/p3_catalog.py` 做 plan/ledger/schema、headless `UnrealEditor-Cmd` 官方 API 构建/只读读回、静态审计与 20 条负例自测。本卡只做「表形状目录」：C03 列**没有消费方证据**（`Docs/recon/consumer-contracts.json` 仅含 C01/C02），所以 **0 列接入 UDataTable/玩法**、0 个 C03 `UDataTable`/`UPrimaryDataAsset`，不给列命名、不推断类型/语义/主键、不写玩法数值。

### 新增 / 修改（本块）

| 路径 | 说明 |
| --- | --- |
| `Assets/OriginalClient/staging/c03-shape-catalog.json`（27,579 B） | 110 表 × 7 个已证字段，`staging_only=true`、`column_identity_proven=false`、`source_sha256`、`holdout_ids=[C03-H1,C03-H2,C03-H3,C03-H4]`、`display_fields`、`groups`、`source_checks`；24 张变宽表 `uniform_columns=null` 原样保留；每表**只**写 7 个展示字段（未把源字段 `profiled` 写进 staging）。 |
| `Assets/OriginalClient/manifests/p3-catalog-plan.json`、`p3-catalog-plan.schema.json`、`p3-catalog-ledger.json`、`p3-catalog-ledger.schema.json` | 新账本族：plan 3,306 B；ledger 含 baseline 哈希、build/readback 证据引用与静态树摘要、visibility 记录。 |
| `Tools/original_import/p3_catalog.py` | `--assemble/--build/--readback/--check/--self-test`；staging/plan/ledger schema、fail-closed 审计、headless UE 驱动、20 条 false-promotion 负例。 |
| `Tools/original_import/ue_p3_catalog_build.py`、`ue_p3_catalog_readback.py` | headless `UnrealEditor-Cmd -run=pythonscript` 子脚本：官方 `WidgetBlueprintFactory` + `AssetTools.create_asset` + `BlueprintEditorLibrary.compile_blueprint` + `EditorAssetLibrary.save_loaded_asset` 建 UMG 资产；只读读回用 `AssetRegistry` + `unreal.load_asset`，不保存、不调用构建/保存 API。 |
| `Source/LingXuJie/LXJCatalog.h/.cpp` | **纯 C++ 非反射**（无 UCLASS/USTRUCT/UENUM/UPROPERTY/UFUNCTION）：`LoadProjectStaging`、`GroupOf`、`FormatField`、`HintText/TitleText`、`BuildWidgetTree`；用官方 `UWidgetTree::ConstructWidget<T>()` 构造 `UCanvasPanel/UScrollBox/UVerticalBox/UHorizontalBox/UTextBlock`。 |
| `Source/LingXuJie/LXJOriginalPanelWidget.cpp`（最小改动） | 仅加 `#include "LXJCatalog.h"` 与一个分支：当 widget 类路径在 `/Game/OriginalClient/P3/` 下时，从 staging JSON 构建目录树并 return；其余原 P2 路径逐字不变。 |
| `Source/LingXuJie/Private/Tests/LXJCatalogTests.cpp` | 5 条 Automation：`LingXuJie.OfflineCatalog.StagingShapeOnly / GroupingAndNullColumns / ReadOnlyOfflineConstraints / NoC03DataTableAndHoldouts / UmgTreeMatchesStaging`。 |
| `Content/OriginalClient/P3/ui/WBP_P3Catalog.uasset`（21,410 B，Content 目录不入 git） | 本卡唯一新增 UMG 资产；ledger 登记路径/证据；不覆盖 P1/P2 资产。 |
| `Saved/OriginalClient/p3-02/build/`、`readback/`（不入库） | 构建/读回日志、run-spec、import-output/readback-output、`build-evidence.json` / `readback-evidence.json`。 |

### 目录真源与形状统计（全部来自 `c-c03.json.checks` 并逐项核对）

- 源：`Docs/recon/c-c03.json`（31,134 B，sha256 `67870c20a961dead2f0e60a6960e3e64645b5b3dc439de784ae3bdfa2483a4da`）。
- staging sha256：`d08edfed8e7e8b1b7ac73de5a9640b1971aecf3485ac1455f36b6d42fe365699`。
- `tables=110`、`blocked=0`、`decoded=110`、`decoded_bytes=12,112,047`、`profiled_rows=137,413`、`profiled_columns=1,073`、`uniform_width_tables=86`、`varying_width_tables=24`。
- 7 个展示字段（顺序）：`logical_path`、`type`、`version_base`、`rows`、`uniform_columns`、`status`、`encoding_heuristic`。24 张变宽表 `uniform_columns=null` 原样显示为 `uniform_columns=null`（不改 0、不推算列数）。
- 分组（按 `logical_path` 目录部分）：`Resource` 66、`Resource/Client` 32、`Resource/InsDungeonScript` 6、`Resource/QuestScript` 6（4 组 110 表；根目录 0 表，无根分组头）。
- 编码启发式计数：`binary` 20、`cp949` 31、`utf-8` 59；`version_base`：15042016 35 / 20040308 42 / 20150413 12 / 20230131 21。
- holdout 保持 4 条（C03-H1..H4，全部未证）；B01–B10 在 ledger 中为 `needs_owner`、`runtime_admitted=false`，`b_needs_owner=10`、`unapproved_b_claims=0`。

### UMG 可见目录（官方 API）

- 资产：`/Game/OriginalClient/P3/ui/WBP_P3Catalog`（对象 `/Game/OriginalClient/P3/ui/WBP_P3Catalog.WBP_P3Catalog`，生成类 `WBP_P3Catalog_C`，父类既有原生 `LXJOriginalPanelWidget`）。
- 静态树 889 个 widget：`CanvasPanel` 1（`P3Root`）→ `ScrollBox` 1（`P3Scroll`）→ `VerticalBox` 1（`P3List`）→ 4 个分组 `TextBlock` 头（`P3G00..P3G03`，文本 `group=<目录>; tables=<n>`）+ 110 行 `HorizontalBox`（`P3R000..P3R109`，每行 7 个 `TextBlock` 单元格 `P3E###_F0..F6`，文本 `field=value`）+ 标题 `P3Title` + 只读提示 `P3Hint`。固定提示文本：`仅目录形状；列语义未证；未接入玩法数据；离线只读（无网络）`。无字体/贴图/程序材质资产新增（只用官方默认 `TextBlock`）。
- 构建走 headless `UnrealEditor-Cmd.exe -run=pythonscript`（`-unattended -nop4 -nosplash -nullrhi -NoSound`），官方 `WidgetBlueprintFactory` + `AssetTools.create_asset` + `compile_blueprint` + `save_loaded_asset`；**未新增反射类型**，`LingXuJie.Build.cs` 未改。
- **可见性**：`visible_in_pie=false`。原因：WBP 资产与其 UMG 树已由原生 C++ 构造并可读回，但本卡未把它挂进 PIE / `L_CharSelect`（挂载需要改 LXJ-718 冻结的 GameMode/前端模式文件，且本卡没有该授权）；不声称 PIE 可见。资产存在且静态树完整可读回（见下）。
- 读回为纯只读：`read_only=true`、`save_api_called=false`、`build_api_called=false`；110 行逐条与 staging 相等（`entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0`），P3 目录下 1 个资产且仅 `WBP_P3Catalog:WidgetBlueprint`，无任何新增 C03 `DataTable` 资产；P2 UI 资产（`DT_P2UIPanel`、`WBP_P2UIPanel`）仍在。

## 验收命令与实测输出（2026-12-30）

```bash
$ py Tools/original_import/p3_catalog.py --assemble
P3 CATALOG ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p3-catalog-ledger.json tables=110 catalog_refs=110
$ py Tools/original_import/p3_catalog.py --build
P3 CATALOG BUILD: OK entries=110
$ py Tools/original_import/p3_catalog.py --readback
ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0
$ py Tools/original_import/p3_catalog.py --check
ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0
$ py Tools/original_import/p3_catalog.py --self-test
ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST 20 false promotions rejected
$ powershell -ExecutionPolicy Bypass -File Tools/RunTests.ps1
completed=181 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
ALL TESTS PASSED
$ py Tools/original_import/p3_frontend.py --check
ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
$ py Tools/preflight.py
PREFLIGHT: ready
$ bash Tools/log_scan.sh
RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
$ bash Tools/audit_tooling.sh
RESULT: clean
$ py Tools/audit_data.py
inputs          : 10/11 match
outputs         : 115/115 hashes match
PROBLEM         : 1 input file hashes differ from the ledger
skill doc       : matches FIXED_PAYLOAD_17
（exit 1：既有 BLK-001 历史输入哈希差异，见下；非本块引入）
```

（注：本会话 PowerShell 中 `bash` 不在 PATH，实际用 `C:\Program Files\Git\bin\bash.exe Tools/log_scan.sh` 与 `.../audit_tooling.sh` 执行，输出与期望相同。）

### 证据分级与实测结果

| 项 | 级别 | 证据 |
| --- | --- | --- |
| staging 110 表与 `c-c03.json.checks` 相等、字段仅 7 个、24 个 null、4 个 holdout | `measured`（重跑 `--assemble`/`--check` 得到相同哈希与计数） | `Saved/OriginalClient/p3-02/`（assemble 输出）；`p3-catalog-ledger.json`；`LXJCatalogTests.cpp` 的 `StagingShapeOnly` |
| UMG 资产由官方 API 构建、889 widget 静态树、110 行×7 字段与 staging 逐条一致 | `measured`（headless 引擎内执行 + 读回 JSON 逐项比对） | `Saved/OriginalClient/p3-02/build/build-evidence.json`（2,100 B，sha256 `51eeea5681292f725efa52e23fe5f3a29405965a49a85c2525f0208a59260b4c`，exit 0，engine `5.8.4-58902052+++UE5+Release-5.8`）；`readback/readback-evidence.json`（132,066 B，sha256 `917f4b10b5323bdf35b0512dbc9ac4ecd85770bf834638156c3f895c8e337b78`）；`p3-catalog-ledger.json` 的 `readback` 摘要 |
| 0 列接入 DataTable/玩法、无新增 C03 DataTable、P1/P2 未回归 | `measured` | `--check` 的 `column_semantics=0 datatable_imports=0`；`--readback` 的 `datatable_assets=0`；`NoC03DataTableAndHoldouts` 测试；`p3_frontend.py --check` PASS；`p3-catalog-ledger.json.baseline` 中冻结源/资产哈希 |
| 20 条 false promotion 全部被拒 | `measured` | `--self-test` 输出；`p3_catalog.py` `_self_test_mutations()` 20 条 |
| 离线、不联网、无原客户端运行 | `measured`（静态 token 扫描 + 无网络模块） | `ReadOnlyOfflineConstraints` 测试扫描 `p3_catalog.py`/子脚本/C++ 源码中网络 token（0）；ledger `network_enabled=false`、`original_client_executed=false` |
| PIE 中可见 | **未验证**（`visible_in_pie=false`，observed） | ledger `visibility` 记录；未挂载到任何运行关卡 |
| A11 运行时层级/字体/贴图语义 | 仍为 holdout（`observed` 未证） | `Docs/recon/ui-tree-contracts.json` 未改，12 条 holdout 原样 |

### 20 条负例（`--self-test` 全拒）

`table_count_109`、`catalog_refs_109`（删 1 条 ref）、`duplicate_logical_path`、`row_shape_hash_tamper`、`named_columns_injected`、`gameplay_values_injected`、`source_sha_tamper`、`staging_only_false`、`column_identity_true`、`holdout_dropped`、`b_runtime_admitted`、`column_semantics_one`、`datatable_imports_one`、`readback_datatables_one`、`shown_fields_eight`、`source_match_109`、`verdict_failed`、`registry_datatable_added`、`tree_hash_tamper`、`group_count_65`。

### 自动化测试（`Source/LingXuJie/Private/Tests/LXJCatalogTests.cpp`）

新增 5 条，全量 **181 条、failed=0、181 条 `Result={Success}`**：

1. `LingXuJie.OfflineCatalog.StagingShapeOnly`：staging 载入、`staging_only=true`、`source_sha256` 64 位、4 holdout、7 字段、110 表、86/24 宽表、4 组计数、首表形状。
2. `LingXuJie.OfflineCatalog.GroupingAndNullColumns`：分组=目录部分、24 个 `uniform_columns=null` 显示为 `uniform_columns=null`、86 个数值列、字段格式、分组排序与组和=110。
3. `LingXuJie.OfflineCatalog.ReadOnlyOfflineConstraints`：固定提示 4 个关键短语、源码/工具无网络模块/网络 API token、无 C03 DataTable 资产声明。
4. `LingXuJie.OfflineCatalog.NoC03DataTableAndHoldouts`：P3 资产仅 1 个 WBP、0 DataTable；P2 两资产仍在；b-needs-owner 10 条 `needs_owner`/`runtime_admitted=false`/unapproved=0；consumer-contracts 仅 C01/C02（C03 列消费方=0）。
5. `LingXuJie.OfflineCatalog.UmgTreeMatchesStaging`：读回静态树 889 widget、根 `P3Root:CanvasPanel`、`P3Scroll`/`P3List` 父子关系、4 个分组头、110 行×7 单元格文本与 `FormatField` 逐条相等。

## 执行过程记录

- 开工跑 `py Tools/preflight.py` → `PREFLIGHT: ready`；读 `current.json`、本卡、NEXT-SESSION 第 761 节、`p2_ui.py`/`p3_frontend.py`/`p2_character.py` 模板与 `ue_p2_ui_build.py`。
- 写 `p3_catalog.py` 与 staging/plan/schema；`--assemble` 通过。
- 写 `LXJCatalog.h/.cpp`、`LXJOriginalPanelWidget.cpp` P3 分支、`LXJCatalogTests.cpp`、`ue_p3_catalog_build.py`/`ue_p3_catalog_readback.py`。
- 本卡原无关闭编辑器/UBT 的 owner 预授权：**停下请求 owner，owner 明确批准「关编辑器 → UBT 编译 → 重开」**（`Saved/editor_restarts.json` 记录 `2026-12-30T16:19:46` close，`owner_approved: true`，理由「LXJ-719 P3-02 new C++ ... requires on-disk UBT build; owner approved close」）。
- 执行 `py Tools/editor_restart.py --action close --owner-approved --reason ...` → headless build/readback（`UnrealEditor-Cmd.exe -run=pythonscript`，GUI 编辑器关闭状态）→ `bash Tools/build_all.sh --skip-level`（UBT 编译）→ 跑 `Tools/RunTests.ps1`（181 全绿）。
- 首次 UBT 编译失败 1 次：`Source\LingXuJie\LXJCatalog.cpp(246,12): error C2039: "IsNull": 不是 "FJsonObject" 的成员`（把 `FJsonObject` 当 `FJsonValue` 调 `IsNull`）；改为 `Obj->TryGetField(TEXT("uniform_columns"))` 后重编译通过；headless build/readback 一次通过。
- 关闭/编译/测试完成后用 `Tools/EditorGuard.ps1 -Action restart` 拉起 GUI 编辑器（16:22:35 `MCP server is listening on 127.0.0.1:8000`），随后 `Tools/SetupLayout.ps1` 应用布局（editor 0,0 1494x864 / content 0,870 1494x516 / chat 1500,646 1040x740）。此前尝试 `editor_restart.py --action restart` 时编辑器尚未在跑，返回 `editor is not running - nothing to restart`（该脚本不负责冷启动，故改用 EditorGuard 启动）。
- `--assemble` 在 build/readback 证据就绪后再次运行并合入 ledger；`--check`/`--self-test` 通过。

## 偏差

1. **关闭编辑器 / UBT 编译**：卡正文写「本卡没有关闭编辑器/新增反射类型的 owner 预授权」；实际在 owner 明确批准后执行了一次 close + UBT 编译 + 重开，并记录为 `owner_approved: true`。未新增任何反射类型（`LXJCatalog.h` 是纯 C++ 结构/命名空间；`LXJOriginalPanelWidget.cpp` 未改 UCLASS/UPROPERTY/UFUNCTION 布局；`LingXuJie.Build.cs` 未改）。需要 owner 知晓该偏差。
2. **`visible_in_pie=false`**：未把目录挂进 PIE/`L_CharSelect`（需改冻结的 GameMode/前端模式文件，本卡无授权），如实登记；UMG 资产存在、静态树与 staging 逐条读回相等，但未做 PIE/截图级可见性证据。
3. **根分组为空**：按目录分组后根目录 0 表，故 UMG 只有 4 个分组头（`Resource` 66、`Resource/Client` 32、`Resource/InsDungeonScript` 6、`Resource/QuestScript` 6），无空根组头。
4. **`profiled` 未写入 staging**：每表只写 7 个展示字段；`c-c03.json` 的 `profiled` 只作为源字段留在源 JSON，不进入 staging/UI（符合「仅可作源字段记录，不算展示字段」）。
5. **`audit_data.py` exit 1（既有 BLK-001，非本卡引入）**：`inputs 10/11 match`，差异文件是研究区 `C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json`（size 81,603 B，ledger 记 83,294 B；mtime 2026-12-29 22:02:57；实际 sha256 `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`，ledger 期望 `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a`）。`outputs 115/115 hashes match`、`skill doc : matches FIXED_PAYLOAD_17`。该差异在 LXJ-714/715/716/717/718 各节已登记为历史遗留（研究区重建），本卡未改研究区或地图数据、未修、不记为通过。建议在 P3 阶段总门前由 owner 决定 BLK-001 的处置口径。

## 覆盖与盲区

- **覆盖**：`c-c03.json` 110 表形状目录 110/110 进入 staging 与 UMG 静态树；7 个已证字段逐条读回相等；`uniform_columns=null` 24 处原样；分组 4 组和 110；`--check` fail-closed 核验 staging/plan/schema/ledger、frozen 源与 P1/P2 资产哈希、B 台账、holdout、读回与静态树哈希；headless UMG 构建/读回在真实 UE 5.8.4 引擎内执行；自动化测试 181 条全成功（新增 5 条）；20 条负例全拒。
- **盲区**：C03 列语义/主键/类型/玩法值全未证（C03-H1..H4 仍为 holdout）；24 张变宽表只能显示行数/`uniform_columns=null`；0 列有消费方证据，故 0 列接入 UDataTable/玩法；**物品/技能/装备/NPC 文本/任务内容目录不在本卡覆盖内**（列名未证，不可冒充）；历史 `Content/Data/DT_*.uasset` 未触碰、不作证据；A11 UI 运行时 holdout 不变；B01–B10 仍 `needs_owner`/`runtime_admitted=false`（未观察）；`visible_in_pie=false`，未验证运行时呈现/鼠标点击/字体渲染；`Content/OriginalClient/P3/ui/WBP_P3Catalog.uasset` 为 Content 二进制（按项目规则不入库、靠重建/账本登记），非本仓库文本提交内容；`audit_data.py` 的 BLK-001 既有历史输入哈希差异未处理。
- **证据覆盖范围说明**：`p3_catalog.py --check` 看的是仓库内文本（staging/plan/ledger/schema、源码哈希、证据文件引用）与已落盘证据 JSON；`--readback` 看的是引擎 Asset Registry + UMG 静态树；两者都不证明运行时渲染、PIE 交互或 C03 列语义。

## 风险

- 该目录是离线原型形状浏览，不是原版运行时语义证明；账本 `evidence_grade=offline_shape_only`、`formal_import_admitted=false`、`runtime_claims=0`；后续文档不得写成 `verified` 或「已接入玩法」。
- 若后续卡要把目录挂进 PIE 或加字体/贴图，需要新卡与 owner 对冻结文件/资产范围的授权，并重新验证 `p3_frontend.py --check` 与 P2 资产哈希。
- 研究区 `Docs/replica-manifest.json` 与固定载荷 ledger 的哈希差异（BLK-001）仍是历史未决项；本卡未扩大其影响范围，但 `audit_data.py` 仍会 exit 1。

## 复现命令（证据路径）

```bash
py Tools/original_import/p3_catalog.py --assemble
py Tools/original_import/p3_catalog.py --build
py Tools/original_import/p3_catalog.py --readback
py Tools/original_import/p3_catalog.py --check
py Tools/original_import/p3_catalog.py --self-test
py Tools/original_import/p3_frontend.py --check
powershell -ExecutionPolicy Bypass -File Tools/RunTests.ps1
py Tools/preflight.py
```

证据目录：`Saved/OriginalClient/p3-02/`（不入库，随本机保留）；账本：`Assets/OriginalClient/manifests/p3-catalog-ledger.json`；报告：本文件；NEXT-SESSION 新节由 `Tools/handoff.py` 写入。
