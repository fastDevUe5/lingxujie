# LXJ-705（P0-09）UI 树/锚点/层级/事件边界闭合报告

日期：2026-12-30
状态：`done`（A11/C02 残余已逐项对齐并显式 holdout；**不是 P0 阶段门通过，也不代表 UMG/原版 UI 已完成**）
输出契约：`Docs/recon/ui-tree-contracts.json`
封闭 schema：`Docs/recon/ui-tree-contracts.schema.json`
只读审计：`Tools/audit_ui_tree_contracts.py`

## 1. 范围、输入与硬边界

- 只做只读静态语料复核、证据对齐与合同/审计落盘；输入是研究区既有 UI 解码统计与静态字体路径证据，未重跑原客户端 GUI/原版 UI。
- 输入 sha256（审计实时重算，JSON 记录小写）：
  - `Docs/recon/a11.json`：`dd6003ab5dc6116d9f2d22e78d172686f22e43d1b6e3706c56ad594b99f0be43`
  - `Docs/recon/c-c02.json`：`3336f9b726bfec6795246db7ecc340c54f21b4e821da48cda6cf1ccc8b9961db`
  - `Docs/recon/a-ui-terrain.md`：`3e33cfc478e0a10ab836141ad0504127339cd655c42e0231acc76255f49cf177`
  - `Docs/recon/consumer-contracts.json`：`640b57bad477b8d1cc10f9eca37d212b7090d8af661d44bd1f4416b49bf8c4f4`
- DLL sha256（审计实时重算）：Renderer `75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70`；Geometry `8d97819b1a5380ee40c534e9ea4c859576dbee65f82943a249b5e6a78a10579f`。Geometry 只作为 surveyed，不是 UI renderer。
- 未联网、未运行原客户端/官方服、未绕过反作弊、未修改研究区固定源/原始字节；未改 UE Content/C++/Python、未删/迁移方块工程验证资产；未创建 UMG 资产或字体/控件替代原版。

## 2. 本轮闭合项（有直接静态/解码证据）

### 2.1 语料解码与语法覆盖（A11-C1/C2/C3）

- 在 `Saved/AgentScratch/a-ui-terrain/` 复跑既有只读解码/解析脚本（临时产物不入库），输出与冻结 A11 统计一致：
  - `files 220 ok 220`；解码失败 0；版本 base：15042016 x65、20040308 x13、20150413 x130、20230131 x12。
  - 编码分布 `cp949 191 / utf-8 29`；`blocknames 227`；`top blocks 310 distinct dialog tops 196`；`text ids 1459 2 1444 distinct 665`。
  - 属性名 225 个：#POINT 6069、#BASICIMAGE 3342、#ID 2913、#HYPERLINK 2810、#PAGEINFO 2767、#DIALOGUE 2561；#FONTIDX 1576 值为 0:1390、1:2、2:173、3:11，另有 1 个 `#FONTINDEX` 拼写变体。
- 证据边界：`files 220 problems 31` 是解析器对 12 个文件的结构诊断（如 17、barInfo、CharChange、CharMakeNewDlg、CharSelectDlg 等），**不是解码失败**；它限制后续自动化抽取必须显式列出未解析行，不改变 payload 解码完整性。
- 这些结论只支撑“语料可解码、语法与属性频次已观察”，不支撑控件布局语义。

### 2.2 Renderer 字体设备路径（A11-C5 verified，原来源升格已在 A11 完成）

- 冻结 A11 给出 Renderer `FUN_6400dc50` → `FUN_64002f00`（CreateDC、CreateFontCache）→ `FUN_64010a40`（LOGFONTA 键字体缓存）→ `FUN_64019ffc`/`FUN_64003a20`（CreateFontIndirectA）→ `FUN_640259a5`（SelectObject、DrawTextA/W、CreateDIBSection、上传纹理）的静态函数链。
- 这是函数/API 级证据：不证明精确光栅化 flag、DIB 像素格式、上传函数完整体或最终显示外观；也不建立 `#FONTIDX` 到具体 LOGFONTA/face 的映射。

### 2.3 C02 冻结状态对齐

- C02 顶层 `status=partial`；`ui_widget_semantics.status=blocked`，记录 877 个 UI 相关记录（decoded 565 / partial 312）；其 pack 内 InterfaceScript payload 没有已解控件矩形/锚点/文本 ID。A11 的 220/220 语法解码是补充证据，但不等于 C02 语义升格。
- `pet_components.status=blocked`：55 个 pet CHX 仅是语料计数，无 per-pet 组件/动作/动画/UI 绑定。
- `map_placements`：仅记录 selected rows（3.map 26 行、9 个 distinct source name；旋转字段原样保留）；运行时应用到 CHX/STM、frame/unit scale、minimap/UI 消费、UE import 均未建立，因此合同以 blocked 处理 UI/运行态准入。

## 3. 未闭合项（显式 holdout，runtime_admitted=false）

| holdout | 来源 | 状态 | 未证内容 |
| --- | --- | --- | --- |
| H-UI-RECT | A11-C4 | hypothesis_only | #POINT 元组是父相对像素矩形 |
| H-UI-ANCHOR | A11-C4 | hypothesis_only | #SCREENBASE/#WINDOWBASE 是锚点/层选择器 |
| H-UI-NINESLICE | A11-C4 | hypothesis_only | 图像属性元组定义九宫格布局 |
| H-UI-TEXT-MAP | A11-C3 | hypothesis_only | 整数 token 到文本资源/显示字符串的映射 |
| H-UI-FONT-MAP | A11-C3 | hypothesis_only | #FONTIDX 到 LOGFONTA/face 的映射 |
| H-UI-PIXFMT | A11-C6 | hypothesis_only | 格式 id 0x15/其他到 ARGB32/RGB565/A4R4G4B4 通道布局 |
| H-UI-LAYER | A11-C7 | blocked | 窗口层叠/Z 序规则 |
| H-UI-CLIP | A11-C7 | blocked | 模态/子控件裁剪行为 |
| H-UI-EVENTS | A11-C7 | blocked | 输入/鼠标事件派发与 UI 脚本 VM 执行 |
| H-C02-UI-WIDGET | C02-UI-WIDGETS | blocked | C02 控件矩形/锚点/文本 ID 与 minimap UI 语义 |
| H-C02-PET | C02-PET-BINDING | blocked | 每个 pet 的组件/动作/动画/UI 绑定 |
| H-C02-MAP-UI | C02-MAP-UI | blocked | 地图放置的运行态应用与 minimap/UI 消费 |

### 3.1 为何不升格 A11-C4/C6/C7 与 C02 残余

- A11-C4 的 #POINT/#SCREENBASE/#WINDOWBASE/九宫格解释明确是 property-name candidate，来源自述未定位布局引擎函数。
- A11-C6 只证明 0x15 时 4 bytes/pixel、否则 2 bytes/pixel；通道顺序/位布局是候选。
- A11-C7 的层叠、裁剪、事件派发、脚本 VM、运行态状态在已审静态函数中未定位；本轮没有运行原客户端 UI 观察。
- 地图与 pet 盲区来自 C02 的 blocked/partial 事实；本轮没有新增 per-pet 或 placement runtime 证据。
- 本轮未新增直接反汇编证据（只复跑既有解码脚本并审计合同），因此所有未证项保持原状态；若下一轮仍无新证据，按卡止损保留 blocked/hypothesis_only，不阻塞 P0-10/P0-11。

## 4. UI staging 边界

- 允许作为静态 staging 字段（仅文档/数据层，不是 UE 资产）：`interface_script_payload_decode_status`、`interface_script_charset_distribution`、`interface_script_block_counts`、`interface_script_property_counts`、`interface_script_text_id_candidates`、`renderer_font_cache_api_evidence`。
- 明确不许准入（`runtime_admitted=false`）：`widget_rectangle_pixels_relative_to_parent`、`anchor_selector_semantics`、`nine_slice_layout`、`z_order_and_modal_layering`、`child_clipping`、`input_event_dispatch`、`font_index_to_logfonta_mapping`、`text_id_to_display_text_mapping`、`runtime_pixel_format`、`pet_component_action_binding`、`map_ui_runtime_placement`。
- 结论：**不能宣称 UMG/原版 UI 完成**；A11 未闭合前不得进入正式 UI 资产，不得用自产字体/控件替代原版。

## 5. 覆盖、盲区与证据等级

- 覆盖：A11 七条（verified 4 / hypothesis_only 2 / blocked 1）与 C02 UI/pet/map 残余逐项对齐；冻结源与 DLL 哈希；12 个 holdout；`ui_staging` 允许/拒绝字段；12 个假通过/篡改负例（promote 未证布局、promote 事件、promote C02、篡改哈希、删 holdout、额外字段、runtime=true、改写 source status、删字体证据、promote 字体映射 holdout、把矩形字段加进 allowed、删 pet holdout 链接）。
- 盲区：未运行原客户端/GUI、无运行时 UI 状态、无输入注入/截图；未做新反汇编调用链扩展；不证明像素格式、字体索引映射、文本 ID 映射、控件布局、z-order、裁剪、事件派发、pet 数据语义或地图运行时应用；不证明 UE UMG/UMG 资产/运行时布局结果。
- 证据等级：`measured`（实际哈希、解码/解析重跑输出、schema/审计负例）叠加冻结 A11 的 `verified`/`hypothesis_only`/`blocked`；不提升为运行时事实。

## 6. 验收命令与证据（2026-12-30 实跑）

```text
py Tools/audit_ui_tree_contracts.py --all
UI_TREE_CONTRACT: SELF-TEST 12 false promotions rejected
UI_TREE_CONTRACT: PASS (A11+C02 residual; closed_or_explicit_holdout; runtime_admitted_false)

py Tools/audit_hfl_material_consumer_contracts.py --all
HFL_MATERIAL_CONSUMER_CONTRACT: SELF-TEST 9 false promotions rejected
HFL_MATERIAL_CONSUMER_CONTRACT: PASS (A09+A08 residual; closed_or_explicit_holdout; runtime_admitted_false)

py Tools/audit_material_texture_contracts.py --all
MATERIAL_TEXTURE_CONTRACT: SELF-TEST 8 false promotions rejected
MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)

py Tools/audit_bin_staging_audio_contracts.py --all
BIN_STAGING_AUDIO_CONTRACT: SELF-TEST 18 false promotions rejected
BIN_STAGING_AUDIO_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11

py Tools/preflight.py
PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 7. 偏差、风险与下一步

- 偏差：卡要求至少 6 个负例，实际实现并拒绝 12 个；schema 校验为此卡专用闭集（10 claims / 12 holdouts / 6 allowed / 11 not_admitted），未引入通用 schema 依赖。
- 风险：C02 的 `partial` 与 A11 的 `hypothesis_only` 均不等于运行时语义；任何把 `#POINT`、`#SCREENBASE`、`#FONTIDX`、文本 token、像素格式或事件/层叠当作已证语义的用法都会被审计/合同 holdout 拒绝。
- 下一步：P0-10（LXJ-706）建立 B01–B10 `needs_owner` 申请/观察表；不因本卡 holdout 阻塞 P0-10/P0-11。P0 阶段门在 A11 未判定前不得宣称通过。
