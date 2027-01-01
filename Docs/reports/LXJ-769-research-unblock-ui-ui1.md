# LXJ-769 报告：研究区 U-UI-1 —— 220 个 InterfaceScript 窗口/控件树/属性/引用机器账本（块 4AH）

日期：2027-01-01；任务卡：`Docs/tasks/LXJ-769.md`；原资产修改：`否`（只读研究区固定源 5,031 文件与 `client/` 解码载荷；
研究区只写 `Tools/`、`Reports/`、`Tests/`、`Docs/`；工程只写 `Docs/`）。
研究区提交：`dbb191e`（`research: InterfaceScript window/control-tree/attribute/reference ledger census (block 4AH, U-UI-1)`）。

## 1. 做了什么

在研究区（`C:\Users\tk\Desktop\moxiang-study`，研究区自己的 git）执行 `Docs/plans/research-unblock-plan.md` §2.2 的静态候选
**U-UI-1**（只到语法/引用层；不写布局/锚点/九宫格/层叠/裁剪/事件/字体映射/文本 id→显示文本语义；A11 12 holdout 保持；
不改研究区 `Docs/replica-manifest.json` / dispatch，`ui_layout_events` 等 4 个 scope 仍 blocked，不宣称解阻）：

- 新增 `Tools/ui_script_census.py`（`--check` 幂等）→ `Reports/ui-script-census.json`（387,736 B，sha
  `90a85f3708fbc4a861d992e7a077eca4ef31d671935b03ea23b78c3a40b32501`）+ 逐脚本台账
  `Reports/ui-script-records.jsonl`（220 行，182,013 B，sha `e52028753dcf9d814e53800e183a8d595753e43a28e8797562281ff5341a790a`）：
  - `payloads.load_payloads()` + `mhfile_codec.decode_record()` 解码全部 220 个 `Image/InterfaceScript/*.bin`（220/220 decoded，blocked 0）；
    记录 version_base / encoding / decoded_bytes / 每条解码后 sha256；
  - 逐行分类：blank / `@` 注释行 / `;` 注释行 / `{` / `}` / `$BLOCK [@caption]` / `#ATTRIBUTE args…`（含行内 `@` 注释切分）/ 未识别 →
    **未识别行全列清单**；`@` 注释行里出现的 `#NAME` token 另计（不进属性字典）；内联 `@` 注释属性行计数；
  - **控件树**：`$BLOCK` 块按栈构建 parent→child 树（含块头类型、块名、深度、脚本内行号），块型频次、深度分布、父子边计数、
    根块（depth 0）统计；异常清单：花括号失衡脚本（final_depth ±）、块头后不是独立 `{` 行、多根脚本、无根脚本（0 块文件）；
  - **属性字典**：每个 `#KEY` 的频次 / 脚本数 / 参数个数分布 / 逐参数 distinct、kinds、int 范围、top5、所在块型上下文；
    原始拼写原样保留（不合并异拼写）；
  - **引用（仅计数）**：`#TEXT <id>`、`#BTNTEXT <id> <9 nums>` → 文本 id 引用（列出全部未绑定 id，不映射显示文本）；
    图像 tuple 属性 `( idx x1 y1 x2 y2 )` → tuple 总数 / distinct / idx 范围 / 带尾随 token 的变体行清单 / malformed 清单；
    `#ID`、`#FUNC` 频次与唯一值、脚本内重复；
  - **D23 253 窗口对账（如实）**：`windows.d23_enumerated_table_in_fixed_source=false`，写明固定源/研究区没有枚举的 253 窗口表，
    只能给 220 脚本实测的根块清单，无法逐项回答「哪些窗口没有脚本」；
  - `limits` 明写：无语义、无运行时证据、与 A11/LXJ-705 计数口径差异（A11 属性计数含 `@` 注释行内 token，如 `#BASICIMAGE` 3,592 vs 有效行 3,442）。
- 新增 `Tools/validate_ui_script_census.py`（`--check` 幂等）→ `Reports/ui-script-census-validation.json`
  （4,344 B，sha `d47f228de9dd608f7c596a2f0a9844e4dbcf30ba4aa2ff10341c0af0d05c6c92`）：简单 CMHFile 层在本工具重实现、
  AES-256-ECB 用 OpenSSL CLI 按版本基批量解密（OpenSSL 3.5.9）、独立紧凑解析器重新推导全部 checks / 属性字典 / 块树 /
  引用 / 窗口 / 异常清单并逐项对比报告、逐字节校验台账 decoded sha256；**负例 9/9 全拒**（checks 属性计数、属性频次、
  块频次、未识别行、文本 id 唯一数、tuple 计数、根块表、单根窗口名清单、台账 sha 篡改）。
- 新增 `Tests/test_ui_script_census.py`（16 条：token 类型、行分类含内联注释/变体拼写、参数画像、tuple 解析 exact/variant/malformed）。
- 研究区文档：`Docs/NEXT-SESSION.md` 第 36 节（块 4AH）、`Docs/capability-report.md` 块 4AH 节 + UI 行（已证明/未证明）。

## 2. 结果（固定 CN2025 解码文本；原版事实）

**工具 PASS 行**：

```
UI_SCRIPT_CENSUS: scripts=220 decoded=220 blocks=9095 block_types=227 attributes=112 attr_occurrences=42379 unrecognized=17 text_ids=841 image_tuples=8341
UI_SCRIPT_CENSUS: PASS
UI_SCRIPT_CENSUS: CHECK_PASS
UI_SCRIPT_CENSUS_VALIDATION: scripts=220 negative_cases=9
UI_SCRIPT_CENSUS_VALIDATION: PASS
UI_SCRIPT_CENSUS_VALIDATION: CHECK_PASS
```

- **语料**：220/220 decoded（blocked 0）；version_base {15042016: 65, 20040308: 13, 20150413: 130, 20230131: 12}；
  encoding cp949 191 / utf-8 29；decoded_bytes 1,365,117。
- **行分类**：72,397 行 = blank 1,179 + `@` 注释 1,541 + `;` 注释 7 + `{` 9,091 + `}` 9,088 + `$BLOCK` 9,095 +
  `#` 属性 42,379 + **unrecognized 17**（逐条 `{path, line, text}` 在 `anomalies.unrecognized_lines`：`barInfo.bin` 14 行
  〔`13` + 13 行 `a b c d` 数字行，该文件 0 块〕、合并写 `{\t#BASICIMAGE …` 2 行〔CharChange 155 / CharMakeNewDlg 263〕、
  缺 `#` 的 `OVERIMAGE ( … )` 1 行〔17.bin 26〕）；`@` 注释行内 `#` token 1,050 行 / 1,050 token 另计（不进字典）；
  属性行内联 `@` 注释 615 行。
- **控件树**：`$BLOCK` 9,095 / 227 型（PAGE 2,769、STATIC 2,687、BTN 1,498、CHECKBOX 461、PUSHUPBTN 315、SPIN 315、NPC 254…）；
  父子边 656 对 / 207 父块型；根块（栈深 0）**310 块 / 196 型**（== A11 的 top blocks 310 / distinct dialog tops 196）；
  单根脚本 219 个（195 个唯一根名）+ 多根 1 个（`Npc_Script.bin` 92 个根 `$NPC`，final_depth +1）+ 无根 1 个（`barInfo.bin`）；
  花括号失衡 9 脚本（final_depth +1 6 个：CharSelectDlg / InsDGMissionInfoDlg / Npc_Script / PartyCreate /
  TitanPartsChangePreview / Titan_inventory；−1 3 个：CharMakeNewDlg / CostumeSkinSelectDlg / SkinSelectDlg）；
  块头后不是独立 `{` 行 6 处（2 处合并写 + 4 处缺 `{`：CostumeSkinSelectDlg 47、GFWarInfo 31/36、SkinSelectDlg 76）。
- **属性字典**（112 个 `#` 键，42,379 次）：POINT 6,069、BASICIMAGE 3,442、ID 2,913、HYPERLINK 2,811、PAGEINFO 2,767、
  DIALOGUE 2,561、PRESSIMAGE 1,801、FGCOLOR 1,752、OVERIMAGE 1,683、FONTIDX 1,576、TEXT 1,465、TEXTALIGN 1,259、
  FUNC 1,217、TEXTXY 971、ACTIVE 715、BTNTEXT 611…；异拼写不同键原样登记不合并：FONTINDEX 1（vs FONTIDX）、
  PAGEINOF 2（vs PAGEINFO）、DAILOGUE 1（vs DIALOGUE）、POINT_ 6（vs POINT）、MOVABLE 1（vs MOVEABLE）。
- **引用（仅计数，无解析目标表、无语义）**：
  - 文本 id：`#TEXT <id>` 1,465（671 id；top 1145×35、1146×31、1147×31）+ `#BTNTEXT <id> <9 nums>` 611（214 id；top 224×75、221×46）
    → 合并 2,076 次 / **841 个 id**（min 2 / max 1444）；无文本资源表绑定，841 个 id 全部列在 `references.text_ids.unresolved_ids`。
  - 图像 tuple：22 个 tuple 属性共 **8,341 次**（BASICIMAGE 3,442、PRESSIMAGE 1,801、OVERIMAGE 1,683、CHECKIMAGE 461、
    CHECKBOXIMAGE 461…）→ distinct tuple 934、atlas idx distinct 20（0..209）、top `0 963 13 973 23`×576；
    带尾随 token 的变体 64 行（`#TOPIMAGE ( … ) 7` 等，清单 `references.image_tuples.variant_lines`）；malformed 0。
  - `#ID` 2,913 次 / 2,003 唯一（脚本内重复 10 次；top CMI_CLOSEBTN 106）；`#FUNC` 1,217 次 / 184 唯一（top OTI_DlgFunc 149）。
  - D23 253 窗口对账（如实）：固定源/研究区**没有枚举的 253 窗口表** → 无法逐项对账；`windows.d23_*` 已写。
- 研究区回归：`validate_replica_package.py --check` → `REPLICA_PACKAGE_VALIDATION: CHECK_PASS`；
  `build_replica_package.py --check` → `REPLICA_PACKAGE: CHECK_PASS`（manifest sha 仍 `883c4cfb…`，dispatch 仍 7 ready / 4 blocked）。
- 测试：研究区 runtime Python（3.12.14）`python -m unittest discover -s Tests` → `Ran 242 tests`，1 error =
  `test_scene_native_evidence` 缺 `capstone`（本环境既有项，与本块无关）；新 `Tests/test_ui_script_census.py` 单独跑
  `Ran 16 tests OK`；两个新工具在另一 Python 3.12.10 下 `--check` 均 PASS（输出逐字节一致）。

## 3. 覆盖矩阵与计划

- 工程 `Docs/plans/research-unblock-plan.md` §2.2：U-UI-1 下加「执行记录（2027-01-01，LXJ-769；研究区提交 `dbb191e`，块 4AH）」
  （只记事实，不改 `research-unblock-plan.json` 闭形，不写解阻）。
- 工程 `X.RESEARCH.SUPPLY`：evidence/notes 追加 LXJ-769（U-UI-1 已执行、研究区报告路径/sha、数字、未解阻声明）；
  状态保持 `extracted`；`py Tools/replica_coverage.py --write && --check` →
  `REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0`。
- `py Tools/audit_research_unblock_plan.py` → `RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3
  owner=4 gated_units=5`；`--self-test` → `PASS 10/10`；研究区 `Docs/replica-manifest.json` sha 仍 `883c4cfb…`（at_write 一致）。

## 4. 怎么验证的

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
# 研究区（cd C:\Users\tk\Desktop\moxiang-study；$python = 研究区 runtime Python；$env:PYTHONPATH='Tools'）
& $python Tools\ui_script_census.py
# UI_SCRIPT_CENSUS: scripts=220 decoded=220 blocks=9095 block_types=227 attributes=112 attr_occurrences=42379 unrecognized=17 text_ids=841 image_tuples=8341
# UI_SCRIPT_CENSUS: PASS
& $python Tools\ui_script_census.py --check
# UI_SCRIPT_CENSUS: CHECK_PASS
& $python Tools\validate_ui_script_census.py
# UI_SCRIPT_CENSUS_VALIDATION: scripts=220 negative_cases=9
# UI_SCRIPT_CENSUS_VALIDATION: PASS
& $python Tools\validate_ui_script_census.py --check
# UI_SCRIPT_CENSUS_VALIDATION: CHECK_PASS
& $python Tests\test_ui_script_census.py
# Ran 16 tests ... OK
& $python Tools\validate_replica_package.py --check
# REPLICA_PACKAGE_VALIDATION: CHECK_PASS
& $python Tools\build_replica_package.py --check
# REPLICA_PACKAGE: CHECK_PASS
# 工程：
py Tools\audit_research_unblock_plan.py
# RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5
py Tools\audit_research_unblock_plan.py --self-test
# RESEARCH_UNBLOCK_PLAN_SELF_TEST: PASS 10/10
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

- 研究区 git：`git -C C:\Users\tk\Desktop\moxiang-study log -1 --oneline` → `dbb191e research: InterfaceScript
  window/control-tree/attribute/reference ledger census (block 4AH, U-UI-1)`。
- 报告/校验器哈希：`Reports/ui-script-census.json` `90a85f37…`（387,736 B）、`Reports/ui-script-records.jsonl`
  `e5202875…`（220 行，182,013 B）、`Reports/ui-script-census-validation.json` `d47f228d…`（4,344 B，输入报告 sha `90a85f37…` + 台账 sha `e5202875…`）。

## 5. 覆盖范围与盲区

- 覆盖：固定 CN2025 全部 220 个 InterfaceScript `.bin` 的解码 / 行分类 / `$BLOCK` 控件树（9,095 块 / 227 型 / 父子边 / 根块）/
  属性字典（112 键）/ 文本 id、图像 tuple、`#ID`、`#FUNC` 引用计数 / 花括号与未识别行异常清单 / D23 253 无枚举表的事实记录；
  独立校验（OpenSSL 独立 AES 重算 + 负例 9/9 + 台账 sha 逐字节）与 16 条 unittest。
- 盲区：**只有语法与引用计数**——不写布局 / 锚点 / 九宫格 / 层叠 / 裁剪 / 事件派发 / 字体映射 / 文本 id→显示文本语义
  （A11 12 holdout 保持）；`@` 注释行内 `#` token 与合并写/残缺结构只按原文登记；与 A11/LXJ-705 的计数口径差异只注明：
  A11 `keywords_top` 含注释行/合并行 token（已核对：BASICIMAGE 3,592 = 有效 3,442 + `@` 注释行 147 + `;` 注释行 1 + 合并行 2；
  HYPERLINK 2,816 = 2,811 + 5；ID 3,070 = 2,913 + 157；POINT 6,231 = 6,069 + 161 + 1；PRESSIMAGE 1,845 = 1,801 + 44；
  OVERIMAGE 1,723 = 1,683 + 40），A11 `property_counts_top` 里 POINT / ID / FGCOLOR / PAGEINFO / DIALOGUE / FONTIDX / TEXT /
  TEXTALIGN / FUNC / TEXTXY / ACTIVE / BTNTEXT / CHECKIMAGE / CHECKBOXIMAGE 与本账本一致，但 BASICIMAGE（3,442 vs A11 3,342）、
  PRESSIMAGE（1,801 vs 1,760）、OVERIMAGE（1,683 vs 1,610）、HYPERLINK（2,811 vs 2,810）不一致——A11 解析器代码不在研究区工具里，
  差异原因**未查明**、未逐条追（本账本按有效行计数，口径自洽且经独立校验）；A11 `property_names_distinct` 225 vs 本账本 112 键
  （异拼写 FONTINDEX/PAGEINOF/DAILOGUE/POINT_/MOVABLE 按原样分计入字典），该口径差同样未查明；
  D23 253 窗口无可核枚举表，无法逐项「哪些没有」；引用未绑定文本表/atlas 身份；研究区 dispatch 未改（`ui_layout_events` 等 4 scope 仍 blocked）；
  未重跑 `build_replica_package.py`（`--check` 仍 PASS）；未运行原客户端、未联网、未碰 UE/编辑器；工程未重烤 Shipping（`PACKAGE STALE` 预期）；
  U-TAB-1 与 4 个 owner_* 候选未执行。

## 6. 下一步（候选）

1. **research_unblock_static（余项）**：研究区 `U-TAB-1`（110 表列候选语义/跨表引用，hypothesis 级）——静态只读，不需 owner。
2. **runtime_observation_owner_review**（需 owner）：`Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **map17_prototype_upgrade**（依赖 B02/B03/B04/B05 与 U-* 候选）；**gameplay_dt_2026_retake**（需 owner 对 B02/B03/B04/B05 决策）。
