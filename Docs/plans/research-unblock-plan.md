# 研究区 dispatch 阻塞域排解阻计划（LXJ-763）

> 日期：2026-12-31；任务卡：`Docs/tasks/LXJ-763.md`；报告：`Docs/reports/LXJ-763-research-unblock-supply.md`。
> 机器账本：`Docs/plans/research-unblock-plan.json`（closed shape）；只读门禁：`Tools/audit_research_unblock_plan.py`。
> 真源：研究区 `Docs/replica-manifest.json` 的 `dispatch`（只读；写入时 sha256 `883c4cfb…`，ready=7 / blocked=4）与 `Docs/REPLICATION-PACKAGE.md`「保持 blocked」。
> 本文件是**计划**，不是解阻结果：4 个 scope 仍 blocked；不运行原客户端、不联网、不绕过保护、不写研究区。

## 0. 一张表

| scope（blocked） | 域 | 阻塞项（gap id，均为 blocking） | 判定 | 被挡的工程单元 | 下一步（候选） |
| --- | --- | --- | --- | --- | --- |
| `effect_content` | effect | `effect_semantics`、`runtime_binding` | `static_partial_possible` | `M3.EFFECTS` | U-EFF-1 静态语法/引用普查（研究区）；U-EFF-2 运行时观察 C6（owner） |
| `ui_layout_events` | ui | `ui_layout_events_fonts` | `static_partial_possible` | `M2.UI.WINDOWS`、`M3.NPC.SHOPS` | U-UI-1 220 脚本窗口/控件树模型（研究区）；U-UI-2 运行时观察 C1/A6（owner） |
| `data_tables` | data | `table_schema`、`runtime_binding` | `static_partial_possible` | `M2.CATALOG.TABLES`、`M3.NPC.SHOPS`、`M3.PET.TITAN` | U-TAB-1 候选列语义/跨表引用（研究区）；U-TAB-2 运行时观察 B4/B5（owner） |
| `network_protocol` | modules | `main_client_absent`、`wire_format` | `owner_required` | （无） | U-NET-1 动态抓包或解壳（owner 明确批准；默认不批准） |

合计：scopes 4 / blockers 6（去重）/ candidates 7（static_research 3、owner 4）/ 被挡工程单元 5（去重）。

## 1. 规则与边界

- 研究区派工门禁（`Docs/REPLICATION-PACKAGE.md`「保持 blocked」）：`dispatch.blocked` 的域不得开工；blocked 项必须有**原生 reader、解壳或动态抓包等新证据**才能重开；两轮无新证据即停。
- 本计划不改研究区 manifest/dispatch（研究区自己的 git）；研究区重新 `build_replica_package.py` 后才可能改 dispatch。
- `static_research` 候选 = 离线、只读、对已解码载荷的静态分析（研究区可接的块候选）；`owner_runtime_observation` = 需 owner 本人启动已装 2026 客户端录屏/截图（`Docs/plans/runtime-observation-checklist.md`）；`owner_dynamic_capture` = 需 owner 明确批准的联网动态抓包或解壳研究（默认禁止）。
- **任何 owner_* 候选未获 owner 明确批准前不执行**；不运行原客户端、不联网、不绕过/解壳保护、不改原版资产。
- 候选的静态可行性只依据现有证据面（报告/计数）判断；**没有执行任何候选块**，不写列名、不写 wire format、不写特效时间轴语义。

## 2. 逐域

### 2.1 `effect_content`（effect）→ `static_partial_possible`

- 已解：CMHFile 解码 BEFF 3,264/3,264 + BEFL 3/3（文本；全量 3,702/3,702 decoded）；`#SOUNDNUM` 5,844 次 / 399 唯一 SNDIDX 全部命中 SoundList（1,675 条）；固定 11 个游戏/引擎模块无 `BEFF/BEFL/.beff/BSAD` token、无 zlib/通用压缩导入（无静态 reader）；`wire_format=unclassified`、`dynamic_validation=not_run`。
- 阻塞项（原文要点）：`effect_semantics` —「文本已解码，但 effect 时间轴/粒子/网格/材质语义未映射」；`runtime_binding` —「No effect runtime evidence」。partial gap `effect_reference_binding` —「`#OBJECTNAME` 等引用闭包未枚举」。
- 候选：
  - **U-EFF-1**（static_research，→ effect_semantics）：BEFF/BEFL 段/键/# 指令字典（频次、参数类型、取值域、未识别行）+ `#OBJECTNAME` 等资源引用闭包（对 MOD/ANM/贴图/BSAD）。输入：`Reports/mhfile-codec.json`、`Reports/mhfile-records.jsonl`、`Tools/mhfile_codec.py`。验收：3264/3264 可解析、未识别行=0 或列清单、闭包未解析项列清单、校验器（负例）入研究区。
  - **执行记录（2027-01-01，LXJ-768；研究区提交 `338df7d`，块 4AG）**：已在研究区执行——`Tools/effect_script_census.py` + `Tools/validate_effect_script_census.py`（OpenSSL 独立 AES 重算 + 负例 7/7 全拒）+ `Tests/test_effect_script_census.py`（19 条）→ `Reports/effect-script-census.json`（sha `a1e74d8c…`）+ `Reports/effect-script-census-validation.json`：BEFF 3,264/3,264 + BEFL 3/3 可解析；行 229,814（blank 48,508 / comment 21,142 / section 5,858 / brace 46,523 / directive 107,696 / **unrecognized 87 行列清单**，48 个脚本）；45 个 `#` 指令字典（含源拼写变体原样入账）；`#NEWEFFECTUNIT` 6 种 KIND 21,228 单位（OBJECT 5,696 / SOUND 5,828 / ANIMATION 3,414 / MOVE 2,510 / DAMAGE 2,276 / LIGHT 1,504）+ TRIGGER 块 2,034；结构一致（MAXEFFECTUNIT/索引/MAXTRIGGER 0 不符；花括号失衡 1 脚本 `t_ba_031.beff`；TRIGGER 单位越界 6 行/5 脚本）；引用闭包（大小写不敏感 basename 名称命中，非 loader 证据）：`#OBJECTNAME`+`#OBJECTNAMECRITICAL` 5,743 次/536 名 → 解析 5,130/495、**未解析 613/41 名列清单**（`eff_ex_critical1.chx` 326、`effc099.chx` 84、`OPERATOR` 64…）；`#NEXTEFFECT` 255 次 → 文件解析 207/190、**未解析 30/29**；BEFL 9,193 行（声明==行==索引连续；`null.beff` 331）→ 解析 3,924、**未解析 5,269 行/945 名**；`#SOUNDNUM` 5,828 有效（int 5,804/399 id + 复合 `a;b` 24 次 + `;` 注释行 16 个 = 4AD 5,844；对 1,675 SNDIDX 未解析 0）。**只到语法/引用层**：不写时间轴/粒子/网格/材质语义、不改研究区 manifest/dispatch，`effect_content` 仍 blocked（未宣称解阻）。
  - **U-EFF-2**（owner_runtime_observation，→ runtime_binding）：运行时观察清单 C6（技能/受击/环境特效录屏）。只给观感/时长/循环证据，不给 BEFF 指令语义。
- 边界：时间轴/粒子/网格/材质语义若需引擎 reader，只能靠主客户端（Themida 加壳 → 解壳属绕过保护，不做）或运行时观察。

### 2.2 `ui_layout_events`（ui）→ `static_partial_possible`

- 已解：220 个 InterfaceScript `.bin` 全解码为文本（cp949 191 / utf-8 29；版本基 20150413×130、15042016×65、20040308×13、20230131×12）；UI 分母 877（547 图像 / 2,148 表面、311 .bin 容器、10 CUR、1 ICO、启动器 8/8 图像引用）；固定客户端无字体资产（`.ttf/.otf/.fnt`）；LXJ-705 已做 220/220 语法覆盖：225 个属性名（#POINT 6069、#BASICIMAGE 3342、#ID 2913、#HYPERLINK 2810、#PAGEINFO 2767、#DIALOGUE 2561），布局/锚点/九宫格/文本映射/字体映射仍 `hypothesis_only`，窗口层级/裁剪/事件 holdout；工程已用脚本字段生成前端 5 块面板（`M0.FRONT.PANELS` readback_verified）。
- 阻塞项（原文要点）：`ui_layout_events_fonts` —「UI BIN 载荷全解码；window hierarchy、event model、font rendering 未知；固定客户端无字体资产」。
- 候选：
  - **U-UI-1**（static_research）：220 个脚本 → 窗口/控件树/属性/文本与图像引用机器账本；与 D23 253 窗口表对账；未解析行列清单；语义只标 hypothesis。输入：`Reports/mhfile-codec.json`、`Reports/mhfile-records.jsonl`、`Docs/reports/LXJ-705-p0-ui-tree-boundaries.md`、`Tools/prepare_login_ui.py`。
  - **执行记录（2027-01-01，LXJ-769；研究区提交 `dbb191e`，块 4AH）**：已在研究区执行——`Tools/ui_script_census.py` + `Tools/validate_ui_script_census.py`（OpenSSL 独立 AES 批量 + 独立重算 + 负例 9/9 全拒 + 台账 sha 逐字节）→ `Reports/ui-script-census.json`（sha `90a85f37…`）+ `Reports/ui-script-records.jsonl`（220 行，sha `e5202875…`）+ `Reports/ui-script-census-validation.json`（sha `d47f228d…`）+ `Tests/test_ui_script_census.py`（16 条）：220/220 decoded（15042016×65 / 20040308×13 / 20150413×130 / 20230131×12；cp949 191 / utf-8 29；1,365,117 B）；行 72,397（blank 1,179 / `@` 注释 1,541 / `;` 7 / `{` 9,091 / `}` 9,088 / `$BLOCK` 9,095 / `#` 属性 42,379 / **unrecognized 17 行列清单**）+ `@` 注释行内 `#` token 1,050 行另计 + 内联 `@` 注释 615 行；控件树 9,095 块 / 227 型、父子边 656 对 / 207 父、根块 310 / 196 型（== A11）、单根窗口名 195 + `Npc_Script.bin` 92 根 + `barInfo.bin` 0 块、花括号失衡 9 脚本（+1×6 / −1×3）、块头无独立 `{` 6 处；属性字典 112 键（POINT 6,069 / BASICIMAGE 3,442 / ID 2,913 / HYPERLINK 2,811 / PAGEINFO 2,767 / DIALOGUE 2,561…；异拼写不同键 FONTINDEX/PAGEINOF/DAILOGUE/POINT_/MOVABLE 原样）；引用（仅计数）：文本 id `#TEXT` 1,465 + `#BTNTEXT` 611 → 2,076 次 / 841 id（2..1444；无文本表绑定，全部列 unresolved_ids）、图像 tuple 22 属性 8,341 次（distinct 934、idx 0..209、变体 64 行、malformed 0）、`#ID` 2,913 / 2,003 唯一、`#FUNC` 1,217 / 184 唯一；**D23 253 窗口无枚举表** → 不逐项对账（如实记）。**只到语法/引用层**：不写布局/锚点/九宫格/层叠/裁剪/事件/字体/文本映射语义（A11 12 holdout 保持）、不改研究区 manifest/dispatch，`ui_layout_events` 仍 blocked（未宣称解阻）。
  - **U-UI-2**（owner_runtime_observation）：运行时观察清单 C1（逐窗口打开/关闭截图）+ A6（字体/字号观感）。
- 边界：Renderer 字体链只有 API 级静态证据；字体渲染/事件派发/窗口层叠只能靠运行时观察。

### 2.3 `data_tables`（data）→ `static_partial_possible`

- 已解：424/424 BIN 解码；110 个 Resource 表全解码（15042016×35）并画像：86 个等宽表 1,073 列 / 137,413 行、24 个变宽表，**列未命名/未解释**；CHI 72 行 / CHT 5 组 / UVW 2,790 条 / TMP 278,784 RGBA；固定模块无 `.bin`/`SoundList`/`BEFF` token（无静态表 loader）；工程已做 `M2.CATALOG.TABLES`（shape-only，110 表，readback_verified）与 LXJ-755（2026 版 22 张不同 C03 表重新解码：rows 140,878→145,997、common 107,515，shape 级）。
- 阻塞项（原文要点）：`table_schema` —「per-file table schemas 仍 partial；CHI/CHT/UVW/TMP 语义 partial」；`runtime_binding` —「No table loader or runtime rule evidence」。
- 候选：
  - **U-TAB-1**（static_research，→ table_schema）：列统计（类型/唯一性/值域/空值）+ 跨表键连接 + 内嵌文本列 + 2026 vs 2025 值差（`Assets/OriginalClient/manifests/c03-tables-2026-diff.json`）逐列给候选语义与证据（hypothesis 级）；CHI/CHT/UVW/TMP 同轮列清单。输入：`Reports/table-column-census.json`、`Reports/mhfile-records.jsonl`、`Assets/OriginalClient/manifests/c03-tables-2026-diff.json`。
  - **U-TAB-2**（owner_runtime_observation，→ runtime_binding）：运行时观察清单 B4/B5（数值/掉落/成长受控记录），交叉证实候选列语义与加载规则。
- 边界：不把候选列语义写成最终列名/玩法公式；运行时规则只能靠 owner 观察。

### 2.4 `network_protocol`（modules）→ `owner_required`

- 已解：37 PE（4 EXE + 30 DLL + 2 ASI + 1 DES）结构层 37/37 复核；`protectors={MHClient-Connect.exe: Themida/Winlicense (1.XX-2.22)}`、`packers={GameGuard.des: UPX (3.08) [NRV, brute]}`、其余 39 无保护签名；11 个游戏/引擎模块无 zlib/压缩导入、无协议 token；静态候选只有 `MHAutoPatch.exe` host `mx.down.moyoi.cn`（WinINET 9 函数）与 `INetwork.dll` 的 WS2_32 22 函数 IOCP 框架（无 opcode/message schema）；`wire_format=unclassified`、`dynamic_validation=not_run`。
- 阻塞项：`main_client_absent`（无明文主客户端，唯一候选 Themida 加壳、是否完整未证明）、`wire_format`（无 opcode/message schema）。
- 候选：**U-NET-1**（owner_dynamic_capture）——只能靠 ① owner 明确批准的联网动态抓包/wire 观察，或 ② owner 明确批准的解壳研究（涉绕过保护，默认禁止）。**默认均不批准、不执行**。
- 边界与影响：**无静态可推进路径**；但离线复刻不依赖原版联网协议（前端用本地状态机，`M0.FLOW.STATE_MACHINE` readback_verified；服务端不在安装包覆盖内），因此 `network_protocol` 不阻塞 M0–M3 的离线单元。

## 3. M2/M3 供给映射

- 被这 4 个 blocked scope 挡住的工程单元（`replica-coverage.json` 现存 id）：`M3.EFFECTS`（status blocked）、`M2.UI.WINDOWS`（not_started）、`M3.NPC.SHOPS`（not_started）、`M2.CATALOG.TABLES`（readback_verified，但只到 shape-only）、`M3.PET.TITAN`（not_started）。
- 工程当前可继续、不等这些 scope 的：M0/M1 已完成项（离线前端、17/19 图场景与动画）、`map19_collision_pie`、`ui_atlas_2026_reextract_apply`、`c03_tables_2026_downstream`（都是工程侧静态差异/重接，不改研究区 dispatch 判定）。
- 若研究区接 U-EFF-1 / U-UI-1 / U-TAB-1 并重新生成 manifest 把对应 blocker 降级/关闭，`py Tools/next_task.py` 的 ready/blocked 计数会变化，届时再开对应 M2/M3 工程卡；在此之前不把 blocked 域写成已开工、不写「已解阻」。

## 4. 明确不做

- 不运行原客户端、不联网、不抓包、不读原客户端内存、不绕过/解壳 Themida/UPX 保护、不改原版资产或研究区文件。
- 不把候选写成已执行、不写列名/协议字段/特效语义、不把 hypothesis 写成原版事实。

## 5. 门禁与验证

```powershell
py Tools\audit_research_unblock_plan.py --self-test
# RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5
# RESEARCH_UNBLOCK_PLAN_SELF_TEST: PASS 10/10
py Tools\next_task.py
# RESEARCH_DISPATCH: ready=7 blocked=4 (…replica-manifest.json)
py Tools\replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=38 m0=8 m1=10 m2=2 m3=7 x=11 unverified_claims=0
```

- 门禁只读研究区 manifest 与工程覆盖矩阵，交叉校验：scope 集合 == `dispatch.blocked`、blockers == manifest、blocker 是所属 domain 的 blocking gap、每个 blocker 有候选认领、候选种类/输入/owner_decision 合规、`gated_units` 存在于覆盖矩阵、`X.RESEARCH.SUPPLY` 的 verify 指向本门禁；负例 10 条全部拒绝。
- 维护规则：研究区 manifest 变化导致 blocked 集合/blockers 改变时门禁会 FAIL（按提示更新本计划与 JSON）；`research_manifest_sha256_at_write` 只是写入时快照，不参与判定。
