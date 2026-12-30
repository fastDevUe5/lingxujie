# LXJ-716 报告：P2-03 原版 UI 面板 UMG 样张（staging）

## 结论

- 本卡完成了 `Docs/plans/original-client-replica-plan.md` §6 的 P2-03（子集）：只读重跑原客户 `InterfaceScript` 220 个 `.bin` 解码并冻结（220/220 解码）；按「数据证据可读 + 与未证语义解耦」选型规则选出唯一候选 `gmopentalk.bin`（`$GMOPENTALKDLG`，`#ID GMOT_OPENTALKDLG`，3 个子块：STATIC `GMOT_STC_TITLE` / TEXTAREA `GMOT_TA_CONTEXT`）；把这份**已证解码子集**做成隔离 UMG 样张：官方 `DataTable`（`DT_P2UIPanel`，行结构 `FLXJOriginalPanelRow`，3 行）+ 官方 `WidgetBlueprint`（`WBP_P2UIPanel`，父类 `ULXJOriginalPanelWidget`，官方 UMG 静态 `WidgetTree` 读回 1 根 `UCanvasPanel` + `TextBlock` + `MultiLineEditableText`）。
- 门禁：`--check` → `ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0`；`--self-test` → `SELF-TEST 47 false promotions rejected`。
- 边界：`staging_only=true`、`formal_import_admitted=false`、`semantic_claims=0`、`runtime_claims=0`、`placeholder_refs=0`；布局/锚点/字体渲染/九宫格/文本映射/事件/运行时全部保持 holdout（6 条）；不导入原版贴图/材质；只 1 个样本；不声称完整 P2 通过（留给 LXJ-717 阶段总门）。P1、P2-01、P2-02 基线 sha 不变。

## 验收命令与实测

```bash
py Tools/original_import/p2_ui.py --check
# ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 semantic_claims=0 placeholder_refs=0   (exit 0)

py Tools/original_import/p2_ui.py --self-test
# ORIGINAL_REPLICA_P2_UI: SELF-TEST 47 false promotions rejected   (exit 0)

py Tools/original_import/p2_character.py --check
# ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0   (exit 0，P2-01 未回归)

py Tools/original_import/p2_scene.py --check
# ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 scene_readback=8/8 runtime_claims=0 placeholder_refs=0   (exit 0，P2-02 未回归)

py Tools/audit_original_import.py --phase P1 --strict
# ORIGINAL_IMPORT_P1: SELF-TEST 33 false promotions rejected
# ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0   (exit 0，P1 未回归)

py Tools/preflight.py
# PREFLIGHT: ready   (log/workflow/retro/handoff/kb 全 0)
```

其它实测（本块收尾时跑过）：

```bash
bash Tools/log_scan.sh      # RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh # RESULT: clean
py Tools/audit_data.py      # skill doc : matches FIXED_PAYLOAD_17（另有 1 条既有研究区输入 hash 差异，非本块引入）
py Tools/harvest_skill.py --check  # class register is up to date
```

## 做了什么（四段官方 headless 管线 + 账本）

1. **转换/解码**（`p2_ui.py --convert`）：`research moxiang-study/Tools/mhfile_codec.py` 解码器钉住 sha；读 `C:/Users/tk/Desktop/moxiang-study/client/Image/InterfaceScript/*.bin` 220 个文件（raw 1,369,677 B，payload 1,365,117 B）：`aes-256-ecb` 207 / `simple` 13，`version_base` 15042016×65、20040308×13、20150413×130、20230131×12，文本 `cp949` 191 / `utf-8` 29，解码成功 220/220；按规则筛出候选 1 个 `gmopentalk.bin`（payload 590 B）。输出 `Assets/OriginalClient/converted/p2/ui/gmopentalk.dec`（sha `fedd4821eac754ae…`）与冻结的 `source_contract.json`（220/220 清单 + 选定 token 树）；不写**任何布局/字体/九宫格/事件语义结论**，属性值只原样记为 token 并归 `hypothesis_only`。
   - 命令：`py Tools/original_import/p2_ui.py --convert` → `UI CONVERT: OK files=220 decoded=220 candidates=1 selected=gmopentalk.bin block=GMOPENTALKDLG id=GMOT_OPENTALKDLG tokens=3 payload_bytes=590 sha=fedd4821eac754ae`。
2. **官方 UMG 资产构建**（`p2_ui.py --build` / `ue_p2_ui_build.py`，`UnrealEditor-Cmd.exe -run=pythonscript` headless）：`AssetTools.create_asset(DataTableFactory, struct=unreal.LXJOriginalPanelRow.static_struct())` → `DataTableFunctionLibrary.fill_data_table_from_json_string(dt, json, row_struct)`（3 行：`GMOT_OPENTALKDLG` / `GMOT_STC_TITLE` / `GMOT_TA_CONTEXT`）；`AssetTools.create_asset(WidgetBlueprintFactory, parent_class=unreal.LXJOriginalPanelWidget)` → 编译 → `BlueprintEditorLibrary.generated_class(wbp)` = `WBP_P2UIPanel_C` → `save_loaded_asset`。目标根 `/Game/OriginalClient/P2/ui` 空目录前置检查、只允许该根、`<=12` 包（实际 2 包）。
   - 命令：`py Tools/original_import/p2_ui.py --build` → `UI BUILD: OK packages=2 rows=3 generated_class=WBP_P2UIPanel_C seconds=11.7`。
   - 产出：`Content/OriginalClient/P2/ui/DT_P2UIPanel.uasset`、`WBP_P2UIPanel.uasset`。
3. **官方只读读回**（`p2_ui.py --readback` / `ue_p2_ui_readback.py`，headless）：`DataTable` 行结构/行名/`export_data_table_to_json_string`；`WidgetBlueprint.get_blueprint_parent_class()`；`BP_GetGeneratedClass`；`LXJOriginalPanelLibrary.read_panel_static_tree(generated_class)` 非破坏性地把该蓝图类默认对象实例化后读出官方 `WidgetTree` 静态树：`root=GMOT_OPENTALKDLG (CanvasPanel)`，`class_counts={CanvasPanel:1, TextBlock:1, MultiLineEditableText:1}`，widgets 名称/类/父子关系/文本与 plan 预期一致；读回脚本只加载/实例化/读取，不调用任何保存或构建 API（`read_only=true`、`save_api_called=false`、`build_api_called=false`）。
   - 命令：`py Tools/original_import/p2_ui.py --readback` → `UI READBACK: OK rows=3 widgets=3 root=GMOT_OPENTALKDLG class=CanvasPanel exported_rows_match=True generated_class=WBP_P2UIPanel_C`。
4. **账本 + 门禁 + 负例**：`py Tools/original_import/p2_ui.py --assemble` → `UI ASSEMBLE: OK ledger=Assets/OriginalClient/manifests/p2-ui-ledger.json verdict=pass packages=2 rows=3 widgets=3`。账本与 schema（`p2-ui-ledger.json` / `p2-ui-ledger.schema.json`，plan `p2-ui-plan.json` / `p2-ui-plan.schema.json`）固定了 plan/工具/证据文件 sha、220 文件源盘清单、令牌三角（source_contract→decoded→tokens）、UMG 包 sha 与产物、读回 checks、P1/P2-01/P2-02/P2-02 map 基线 sha；`--self-test` 47 条负例（改账本/去掉图元/换类/改文本/伪造 verdict/放宽 holdout/删基线/伪造证据等）全部被拒。

## 官方 API 依据

- `DataTable` / `DataTableFactory` / `DataTableFunctionLibrary.FillDataTableFromJSONString`（官方 CSVImportFactory JSON 路径，`Engine/Source/Runtime/Engine/Private/DataTableFunctionLibrary.cpp`、`Editor/CSVImportFactory.cpp` 的 JSON 分支）。
- `WidgetBlueprintFactory`（`Editor/UMGEditor/Private/WidgetBlueprintFactory.cpp`，`ParentClass` 属性）；`UUserWidget` 官方扩展点 `Initialize()`（`UserWidget.cpp:135` 构建 transient `WidgetTree`）与 `RebuildWidget()`（`WidgetBlueprintGeneratedClass::InitializeWidget` 在构造时克隆模版树）；本卡新增的 C++ 只做 `WidgetTree->ConstructWidget<UCanvasPanel/UTextBlock/UMultiLineEditableText>` 最小静态树与只读反射读回，数据来自 `UDataTable`（`FLXJOriginalPanelRow : public FTableRowBase`），未修改任何既有类布局，经 `Tools/build_all.sh --skip-level`（UBT）编译通过。
- 读回使用官方反射/UMG API：`unreal.WidgetBlueprint.get_blueprint_parent_class`、`unreal.BlueprintEditorLibrary.generated_class`、`unreal.WidgetBlueprintGeneratedClass`、`UUserWidget` 子类的 `ReadPanelStaticTree`。

## 覆盖范围与盲区

- 覆盖：220/220 源文件只读解码 + 冻结（`verified_by_reproduction`）；1 个面板（gmopentalk）的解码 token 子集到 UMG 静态树的可复现构建与官方只读读回（`verified_by_asset_readback`）；负例 47 条；P1/P2-01/P2-02 基线未变。
- 盲区（holdout，全部未证）：`#POINT/#OFFSET/#CAPTIONRECT/#TEXTRECT/#TEXTALIGN/#FGCOLOR/#FONTIDX` 的布局/锚点/颜色/字体语义只是 token 记录，无像素位置/字体/颜色/对齐/运行时布局结论；无 Slate 渲染/DPI/九宫格/图集查找实测；`#FUNC/#HYPERLINK/#DIALOGUE` 事件与玩法绑定未实现（`@#FUNC GMOT_DlgFunc` 仅作为注释记录）；`DisplayText` 是解码出的文本 ID token 不是原显示字符串（无文本表准入）；`GMOPENTALKDLG→CanvasPanel`、`STATIC→TextBlock`、`TEXTAREA→MultiLineEditableText` 是文档化的展示映射而非原客户端控件类证据（`presentation_mapping_hypothesis_only`）；其余 219 个文件只在 source contract 计数不转换；不覆盖 B 类/Owner 决策；不跑原客户端。
- 证据分级（账本 `evidence_grade`）：`decode=verified_by_reproduction`、`umg_static_tree=verified_by_asset_readback`、`layout_font_events_runtime=hypothesis_only`。
- Holdout 清单（6 条）：`P2_03_layout_semantics_unproven`、`P2_03_rendering_unproven`、`P2_03_events_unproven`、`P2_03_display_text_is_token`、`P2_03_widget_mapping_is_presentation`、`P2_03_other_219_files_not_converted`。

## 实现备注（失败与修复，供后续对照）

- 解码器解析 `@` 开头注释与空 token 时首跑抛 `IndexError`，解析器按行/括号栈容错后通过；不改变冻结原文。
- headless `DataTableFactory.set_editor_property("struct", "LXJOriginalPanelRow")` 报 ObjectProperty 转换错误；改用 `getattr(unreal, "LXJOriginalPanelRow").static_struct()`（`ScriptStruct` 对象）后成功。
- `WidgetBlueprint` 的 `parent_class` 在 Python 反射中没有直接属性，`get_editor_property("parent_class")` 报错；官方读法是 `get_blueprint_parent_class()`，读回脚本改用它后通过。
- 计划文件里的 `ue_import.marker` / `readback.marker` 初写带了 `: OK` 后缀而证据/账本使用裸 marker 名（`P2_UI_BUILD_RUN` / `P2_UI_READBACK_RUN`），`--assemble` 首跑报 2 条 mismatch；把 plan 的 marker 归一为裸名（与证据/UE 输出一致）后通过。
