# 任务卡：LXJ-716（P2-03 原版 UI 面板 UMG 样张）

> owner/agent：`lead`
> 等级：L2 核心（P2 样张）
> 状态：`done`
> scope：`p2_ui_panel_sample`

## 唯一目标

执行 `Docs/plans/original-client-replica-plan.md` §6 的 P2-03：取固定原始源 `C:/Users/tk/Desktop/moxiang-study/client/Image/InterfaceScript/*.bin`（220 个已证可解码的 `InterfaceScript` 面板数据，见 `Docs/recon/a11.json`：220/220 明文解码 + 语法解析 310 顶层对话框 / 196 名字 / 9405 块实例 / 227 块类型 / 225 属性名 / 1459 文本 ID token，**均为静态语料统计**）中的一个由**数据证据**选出的面板（不得凭名字/猜测用途），在隔离目录 `/Game/OriginalClient/P2/ui` 内用 **UE5 官方 UMG（`UUserWidget` / `WidgetBlueprint` / `WidgetTree`，需要数据资产时用官方 `UDataTable` + `FTableRowBase` 或 `UPrimaryDataAsset`）** 建立一个**静态 UI 面板样张**：①冻结 220 文件 sha256 与解码统计（read-only 复用研究区 `moxiang-study/Tools/mhfile_codec.py`，不改研究区）；②从已证解码数据生成可复现的源契约（选中面板的 dialog/块/属性/文本 ID，逐字段标注 `verified_by_decode` 与 `hypothesis_only`）；③用官方 headless 路径（`UnrealEditor-Cmd.exe -run=pythonscript`）创建 UMG 资产或官方可读回的等价 UMG 静态树，不用 Canvas HUD 手绘、不自造字体/控件、不导贴图/材质/原版二进制；④官方只读读回 UMG 资产（可打开/读回、widget 计数/类型/文本/源契约逐项对账）；⑤`Tools/original_import/p2_ui.py --check` 输出 `ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0` + `--self-test`（≥12 条负例）+ 账本/schema/报告。**A11 对 widget 语义（rect/anchor/九宫格/层级/事件/视觉样式/字体/文本 ID→显示串）仍为 `hypothesis_only` / 显式 holdout**：本卡只在「已证解码结构 + 官方 UMG 可读回静态树」的闭合子集验收，**不得声称完整 UMG/原版面板还原**，也不得把 `#POINT`/`#SCREENBASE`/`#TEXT` 语义写成已验证；未闭合部分记 holdout。

## 先读

- `Docs/workflow/current.json`（LXJ-715 done，next_task=LXJ-716）
- 本卡
- `Docs/plans/original-client-replica-plan.md` §6（§6.1–§6.7，尤其 §6.1 不允许自造字体/控件、§6.5 A11 holdout 规则）
- `Docs/recon/a11.json`（`status=hypothesis_only`、`ui_decode_statistics`、`ui_corpus_repro`、`consumer_semantics`、`next_step`；A11-C1 已证 220/220 解码，widget 语义未证）
- `Docs/NEXT-SESSION.md` 最新一节（`Select-String '^## '` 定位）
- `Docs/reports/LXJ-715-p2-scene-sample-report.md` 与 P2-02 账本/门禁（`Assets/OriginalClient/manifests/p2-scene-ledger.json`、`Tools/original_import/p2_scene.py`）——同一账本/门禁/自测/证据模式
- 官方 API 顺序：本机 `Engine/Source` → 官方文档 → 实测；UMG 参考 `Engine/Source/Runtime/UMG/Public/UserWidget.h`、`Blueprint/WidgetTree.h`、`Blueprint/WidgetBlueprint.h`；DataTable 参考 `Engine/Classes/Engine/DataTable.h`；先查 `Docs/UE5-OFFICIAL-REFERENCE.md` / `Docs/UE5-KNOWLEDGE`，不要重复造已存在的工具
- 研究区 UI 语料参考：`moxiang-study/client/Image/InterfaceScript/*.bin`（220 文件，只读）；`Docs/recon/a11.json` 的 `ui_corpus_repro` 记录旧探针脚本目录与期望输出（`Saved/AgentScratch/` 下可能已不在，需自检）

## 允许修改

- `Assets/OriginalClient/manifests/` 下新增 `p2-ui-plan.json`、`p2-ui-ledger.json` 及各自 `.schema.json`（以及可选的 `p2-ui-source.json` 冻结源契约）。
- `Assets/OriginalClient/converted/p2/ui/` 下新增由解码数据生成的文本/JSON 中间产物（若需要）；不覆盖 P1、P2-01、P2-02 转换产物。
- `Tools/original_import/` 下新增 P2 UI 脚本（`p2_ui.py`、必要时的 headless UE 脚本 `ue_p2_ui_*.py`）；不改变 P1/P2-01/P2-02 既有默认行为。
- **（2026-12-30 owner 选择 A 放行）** 新增最小 C++ UMG 支撑：`Source/LingXuJie/LXJOriginalPanelWidget.h`、`Source/LingXuJie/LXJOriginalPanelWidget.cpp`（官方 `UUserWidget` 子类 + `FTableRowBase` 行结构 + 只读树读回函数；`RebuildWidget()` 内用 `WidgetTree->ConstructWidget` 建树），以及 `Source/LingXuJie/LingXuJie.Build.cs` 增加 `Json` 模块依赖（如需）。不改动其他既有 Source 文件，不改玩法/关卡/输入/存档；新增 UCLASS/USTRUCT 属类布局变化，按 AGENTS 硬约束 2b 必须走 `py Tools/editor_restart.py --action close` + UBT（关编辑器前先问 owner / 记录在案），不得用 Live Coding 新建 UCLASS。
- `Content/OriginalClient/P2/ui/`（隔离的 UMG/DataTable/相关官方资产包，≤12 包）；不改动 P1、P2-01、P2-02 资产与地图。
- `Saved/OriginalClient/p2-03/` 运行输出；`Saved/AgentScratch/` 收口用临时脚本。
- `Docs/reports/LXJ-716-p2-ui-panel-sample-report.md`；本卡；`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（仅经 `py Tools/handoff.py --spec ...` 写指针提交）。

## 禁止

- 不联网、不运行原客户端/官方服、不修改固定源与研究区（研究区只读；不把研究区任何文件移入工程，只引用并记录 sha/输出）。
- 不导入贴图/材质原版二进制/自造美术/自造字体/方块占位/程序贴图替代原版；不把未证的 `#POINT`/`#SCREENBASE`/`#TEXT` 语义、视觉样式、事件绑定写成已验证或原版真值；`placeholder_refs=0`、`semantic_claims=0`（本卡语义声明计数为 0）。
- 不改/删/覆盖 P1（7 包）、P2-01（7 包 + 地图）、P2-02（8 包 + 地图）既有资产与账本字段；不覆盖 `Content/Maps/LingXuJie.umap` 与方块验证资产。
- 不用 Canvas HUD 手绘或自造控件替代 UMG（AGENTS 硬规则 0）；UMG 资产必须走官方机制，若官方 headless 路径不成立：先诊断（源码→文档→实测），连续两次失败且无法定位就停下写卡点报告，保持 `in_progress`/记 `blocked`，不伪造 PASS。
- 不打开 GUI 编辑器做批量保存；不擅自关闭正在运行的编辑器（pid 16696）；不改窗口布局；若用 MCP 截图必须还原默认视角。
- 不新增与 P2-03 无关的资产；不删除/迁移任何方块验证资产或研究区原件。
- 不把 A11 未闭合语义提升为 verified；B01–B10 保持 `needs_owner`，不进入本卡验收。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；读 `Docs/workflow/current.json` 与本卡确认 scope。
2. 资料调研（写进报告）：`Docs/recon/a11.json` 的 A11-C1 解码结论与统计；研究区 `InterfaceScript/*.bin` 220 文件 sha/size 清单；`moxiang-study/Tools/mhfile_codec.py` 的 `decode_record` 用法与 4 个 version base 规则（15042016×65、20040308×13、20150413×130、20230131×12）；用只读解码脚本重算 220/220 解码 + 语法解析统计（期望与 a11.json 一致：`files 220 ok 220`、`blocknames 227`、`top blocks 310 distinct dialog tops 196`、`text ids 1459 2 1444 distinct 665`），输出存 `Saved/OriginalClient/p2-03/`。
3. 冻结输入与选面板：写 `Assets/OriginalClient/manifests/p2-ui-plan.json`（scope/sample_id/policy/inputs/exporter 或 decoder sha/panel/ue_import/readback/holdouts；必须 `staging_only=true`、`formal_import_admitted=false`、`runtime_claims=0`/`semantic_claims=0`）；用**数据证据**选 1 个顶层 dialog（记录选型规则与逐一排除理由：例如块类型集合/属性集合/文本 ID 在源码中可直接读出，且不依赖未证 widget 语义来解释；不能只凭 dialog 名字选）；源契约写到 `Assets/OriginalClient/converted/p2/ui/source-contract.json`（或 manifests 允许清单内的等价文件），字段逐项带 `evidence_grade`。
4. 生成 UMG 样张：优先查引擎源码/项目现行官方管线，确定官方 headless 创建/读回 UMG（`WidgetBlueprint`/`UserWidget`/`WidgetTree`）或官方允许的静态树方式；目标 `/Game/OriginalClient/P2/ui`，包数 ≤12；面板只放源契约中**已证可读出的内容**（block 类型/文本 token 等），对语义未证部分用 holdout 说明而不是伪造原版外观；任何占位/自造字体/自造控件都不允许出现在样张里（宁可不放，或记 blocked）。
5. 官方只读读回：headless `UnrealEditor-Cmd.exe` 读回 UMG 资产（可打开/加载、widget 树节点数/类型、文本内容、路径），与源契约对账；断言 `load_ok`、widget 计数/类型集合、源文本 token 覆盖、无占位资源引用、无自造字体/控件（按资产类/路径可核）。
6. 账本/门禁/自测：`py Tools/original_import/p2_ui.py --assemble` 生成 `p2-ui-ledger.json`（schema + 源冻结 sha + 解码统计 + 源契约 + 导入读回证据 + P1/P2-01/P2-02 基线 sha 未变 + holdouts）；`--check` 打印 `ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0`；`--self-test` 构造 ≥12 条负例（少 panel/UI 节点数被改/widget 类型被改/文本被改/源二分统计被改/源文件 sha 被改/契约字段被误标 verified/`semantic_claims>0`/`runtime_claims>0`/`formal_import_admitted=true`/占位或自造字体引用/候选或未证资产被引用/账本 verdict 被改/plan sha 不符/P1 或 P2-01 或 P2-02 基线包被改/地图或资产被换成占位）全部必须被拒，打印 `ORIGINAL_REPLICA_P2_UI: SELF-TEST <N> false promotions rejected`。
7. 写报告 `Docs/reports/LXJ-716-p2-ui-panel-sample-report.md`：官方机制与源码出处、A11 已证/未证边界、选面板证据、UMG 资产与读回逐项断言、负例表、holdout/盲区/硬边界；如官方 headless UMG 路径失败，如实写「卡点报告」（官方路径、命令、证据、2–3 个怀疑原因、A/B 建议），卡保持 `in_progress` 并记 `blocked`。
8. 收口：卡结果改 `done`（≤5 行，指向报告与账本）；工作提交 `git commit`；`py Tools/preflight.py` → ready、`bash Tools/log_scan.sh` → `RESULT: 0`、`bash Tools/audit_tooling.sh` → `RESULT: clean`、`py Tools/harvest_skill.py --check` → up to date、`py Tools/audit_data.py` 如实记录既有漂移（若唯一不符仍是研究区 `Docs/replica-manifest.json`，写进报告）；写 `Saved/AgentScratch/handoff.json`（status=ready，next_task 指向 `Docs/tasks/LXJ-717-p2-stage-gate.md` 或下一张已建卡；若 P2 阶段总门卡尚未建，则在收口前按同样模式建卡）并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；timeline 标记 `p2-03-ui` done、下一任务 active。

## 验收命令与期望

```
py Tools/original_import/p2_ui.py --check
# 期望：ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0

py Tools/original_import/p2_ui.py --self-test
# 期望：ORIGINAL_REPLICA_P2_UI: SELF-TEST <N> false promotions rejected（N≥12）

py Tools/preflight.py
# 期望：PREFLIGHT: ready

bash Tools/log_scan.sh
# 期望：RESULT: 0

py Tools/original_import/p2_character.py --check
# 期望仍为：ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0

py Tools/original_import/p2_scene.py --check
# 期望仍为：ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0

py Tools/audit_original_import.py --phase P1 --strict
# 期望仍包含：ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0
```

## 覆盖范围与盲区

- 覆盖（计划）：220 个 `InterfaceScript` 文件只读解码与冻结（已证 A11-C1）；由数据证据选出 1 个面板；其已证解码结构（块类型/属性名/文本 ID token）转成隔离 UMG 样张并官方只读读回对账；账本+schema+负例+基线回归。
- 盲区：不证明 `#POINT`/`#SCREENBASE`/`#WINDOWBASE` 的布局/锚点/层级语义（`hypothesis_only`）；不证明九宫格/拉伸/还原样式/字体与字形渲染/文本 ID→显示串映射/事件/交互/运行时状态（A11 holdout + B 类）；不导入原版贴图/材质；不覆盖其他面板（只 1 个样本）；不声称完整 P2 通过（由 LXJ-717 阶段总门判断）；不验证原客户端运行时、不覆盖 B01–B10。

## 止损

- 官方 headless UMG/读回路径连续两次失败且原因无法定位：停手，写卡点报告（官方路径、命令、证据、2–3 个怀疑原因、A/B 建议），卡保持 `in_progress` 并记 `blocked`。
- 若发现必须依赖未证 widget 语义、自造字体/控件或导入原版贴图/材质才能过关：停手，不扩大范围，不伪造 PASS，只做闭合子集或记 blocked。
- 若需要打开 GUI 编辑器/GUI 批量保存：记录并停手（不擅自关编辑器、不改布局）。
- 若选不出满足「数据证据可读 + 与未证语义解耦」的面板：写选型报告并记 blocked，不用自造内容填充。

## 交接

- 完成后写 `Saved/AgentScratch/handoff.json` 并 `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`；`status=ready`（或下一卡状态），`next_task` 指向下一张已建卡（建议先建 `Docs/tasks/LXJ-717-p2-stage-gate.md` 并指向它）；`next_candidates` 保留剩余 holdout/owner 候选；报告写清 P2 已闭合子集与未闭合 holdout，不得宣称完整 P2 通过。

## 结果（≤5 行）

- 完成：220/220 源文件只读解码 + 1 个面板 gmopentalk（`GMOT_OPENTALKDLG` + STATIC/TEXTAREA 2 子块）做成官方 UMG 样张：`DT_P2UIPanel`（行结构 `FLXJOriginalPanelRow`，3 行）+ `WBP_P2UIPanel`（父类 `ULXJOriginalPanelWidget`，官方 `WidgetTree` 只读读回 1 根 CanvasPanel + TextBlock + MultiLineEditableText）。
- 验收：`py Tools/original_import/p2_ui.py --check` → `ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0`；`--self-test` → `SELF-TEST 47 false promotions rejected`；P1/P2-01/P2-02 回归全 PASS。
- 边界：staging_only、formal_import_admitted=false、semantic_claims=0；布局/字体/渲染/事件/文本映射/控件类映射全部保持 holdout（6 条），不声称完整 P2 通过（交 LXJ-717）。
- 证据：`Docs/reports/LXJ-716-p2-ui-panel-sample-report.md`；账本 `Assets/OriginalClient/manifests/p2-ui-ledger.json`。
