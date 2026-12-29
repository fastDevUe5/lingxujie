# LXJ-656 报告：最后四张已解码权威表 → DT_TooltipInfo / DT_FilterWord / DT_NewbieGuide / DT_QuestScript（第 72–75 张）

## 1. 源与解码（measured）

固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`（只读）。探针与事实：`Saved/AgentScratch/lxj656_probe*.py`、`lxj656_facts.py`、`lxj656_parsers.py`、`lxj656_anchors.json`、`lxj656_facts_ascii.json`、`lxj656_xref.py`；格式校验 `lxj656_check_csv.py`。

| 表 | 源路径 | version_base / mode | 源 → 解码 | 编码 / 行尾 | 行 / 结构 | sha256 源 / 解码 |
| --- | --- | --- | --- | --- | --- | --- |
| TooltipInfo | `Resource/Client/Tooltipinfo.bin` | 20230131 / aes-256-ecb-zero-key | 492654 → 492634 B | 严格 GBK；CRLF×26119，无尾换行 | 26120 行；4155 个 `#Msg <id>` / `{` / 正文 / `}` 块 | `83d924c85982f1e80730df562573bf5d1bc825cbc335ce112f09ddc8bfc0482e` / `3d777380b3809cbef5c0839552a53dbb57f039a7a23b27ab3f4e6a933dc55850` |
| FilterWord | `Resource/FilterWord.bin` | 20230131 / aes-256-ecb-zero-key | 82302 → 82286 B | 严格 GB18030；CRLF×9872，无尾换行 | 9873 行 = `#GM` 头 + 9872 词行 | `38c37d3b298229d214e60760c7f82c976777ef43a6b9b9ed825eb8af465c62aa` / `1b63a6fdd330e01649df6b196cd65d073b4a037eb67c431d474c67bf4cc6944c` |
| NewbieGuide | `Resource/QuestScript/NewbieGuide.bin` | 20040308 / simple | 1676 → 1662 B | 严格 CP949；CRLF×83，无尾换行 | 84 行 = `$NEWBIEGUIDE` + `{` + 72 数据行 + `}` + 5 个 `//` 节标题 + 3 空行 | `04730ab61858ea15358e0c6ede125f5b0578eaae206b52b0c8f1b47f6f9a243f` / `c080b5297bd670923e59739827c06e70fb357c26960554fb4e21af447796da38` |
| QuestScript | `Resource/QuestScript/QuestScript.bin` | 20230131 / aes-256-ecb-zero-key | 295614 → 295585 B | 严格 CP949；CRLF×7891，无尾换行 | 7892 行；165 个 `$QUEST`、1133 个 `$SUBQUEST` 块、2970 条指令 | `98af1218bdd2d28b00a483646a3774f16ac7e117101a996c3253a05474d18a4b` / `3547febbaade56e99c21748fe7bf9dd578d0157fea039ef5e55f7630e211048e` |

## 2. 字段（字面值，语义 `not_interpreted`）

- `TooltipInfo.csv`（4155 行，`Name,EntryIndex,MsgId,Body,LineCount,Closed`，行名 = 十进制 1 基 EntryIndex 1..4155）：MsgId 4151 个互异，重复 MsgId 11045/11166/59438/59902 共 8 行；`Body` 为块内各行用 `\n` 连接的字面文本（空正文 11 行、含逗号 142 行、含双引号 7 行、反斜杠 0 行、行数 0..34），引号/逗号按 CSV 规则转义、反斜杠原样；EntryIndex 1399（MsgId 6158）无闭合 `}`，`Closed=0` 原样保留；`LineCount`/`Closed` 为派生列。锚点行：1→`MsgId 0`、1399→`MsgId 6158 Closed=0`、4155→最后一块。
- `FilterWord.csv`（9872 行，`Name,EntryIndex,Word`，行名 = 十进制 0 基 EntryIndex 0..9871）：Word 9872 条，8436 个互异、重复 1436 行、长度 1..27、2 条首尾带空格、7 条含反斜杠，空词 0 条；`#GM` 头不入表。锚点行：0/1/2/10/100/1000/1379/4166/5000/8072/9871。
- `NewbieGuide.csv`（72 行，`Name,EntryId,SourceLine,Command,ArgCount,Value1,Value2,Section,Comment`，行名 = 十进制 EntryId 0..91，不连续）：72 行 `#<id> &CMD args [// comment]`，Command 25 个（&ABILITY/&CHAR/&DIE/&DIEAFTER5/&DIEFROMPK/&EXIT/&FRIEND/&HUNT/&INVEN/&ITEMSETTING/&JIDO/&KILLPK/&LEVEL/&LOGINPOINT/&MAP/&MUGONG/&MUGONG0/&MUGONG1/&MUNPA/&NOTE/&NPCCLICK/&OBTAINITEM/&OPTION/&PK/&QUEST），ArgCount 1:22/2:50，SourceLine 4..83，Comment 非空 13 行；5 个 `//` 节标题（interface/11~30 etc/31~45 ability/45~63 levelup/64~91 mapchange）与 3 个空行只入 schema 台账；`Section` 按节标题归到行。锚点行：0/10/31/45/55/64/78/91。
- `QuestScript.csv`（1133 行，`Name,EntryId,QuestId,SubQuestId,SourceLine,Comment,DirectiveCount,Directives,LimitCount,TriggerCount,NpcScriptCount,NpcAddCount`，行名 = 十进制 1 基 EntryId 1..1133）：165 个 quest、1133 个子任务块（(QuestId,SubQuestId) 1133 个互异），`Directives` 为 `#KIND rest` 行按原顺序以 `\n` 连接（DirectiveCount 1..18，最长 1074 字符），指令总计 2970（#LIMIT 176 / #TRIGGER 1790 / #NPCSCRIPT 873 / #NPCADD 131），`Comment` 非空 1 行，SourceLine 3..7888；`#KIND` 与各指令文本原样保留、语义未解释。锚点行：1/2/3/690/1133。
- 每表 schema 均含 `fields`（列出处/证据等级）、`anchor_rows`、`provenance`（size/sha/encoding/CRLF/mode）、`cross_reference`、`consumer_evidence`、`not_interpreted`；`--check` 时由 `lxj656_check_csv.py` 逐格对照锚点与实测事实（`CHECK: PASS`）。

## 3. 交叉引用与消费方（measured）

- 文本扫描 client + `.scratch/lunaref_utf8` + `Saved/scratch/original_render_audit`（5195 文件 / 2530188426 B）：`Tooltipinfo`/`tooltipinfo`/`ToolTip` 8 命中（MFC DLL 与 cScriptManager/cWindow*/cWindowManager* 同名符号，非读取本表）；`FilterWord`/`filterword` 0 命中；`NewbieGuide`/`NEWBIEGUIDE`/`$NEWBIEGUIDE` 0 命中；`QuestScript` 2 文件（GameResourceManager.cpp/.cp949.cpp）、`#TRIGGER` 1（EffectDesc.cpp）、`#LIMIT` 1（cScriptManager.cpp），均无直接读取 `QuestScript.bin` 的证据。
- 运行时语义全部 `not_interpreted`，未接入任何玩法/数值/界面/任务系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）：
  - `/Game/Data/DT_TooltipInfo`（4155 行）、`/Game/Data/DT_FilterWord`（9872 行）、`/Game/Data/DT_NewbieGuide`（72 行）、`/Game/Data/DT_QuestScript`（1133 行）
- 行类型：`Source/LingXuJie/LXJTooltipInfoTable.h`、`LXJFilterWordTable.h`、`LXJNewbieGuideTable.h`、`LXJQuestScriptTable.h`（`FLXJ*Row : FTableRowBase`）。
- 只读层：`LXJTooltipInfo.h/.cpp`（`LXJTooltipInfos::All()/FindByEntryIndex(int32)/FindByMsgId(int32)`）、`LXJFilterWord.h/.cpp`（`LXJFilterWords::All()/FindByEntryIndex(int32)`）、`LXJNewbieGuide.h/.cpp`（`LXJNewbieGuides::All()/FindByEntryId(int32)`）、`LXJQuestScript.h/.cpp`（`LXJQuestScripts::All()/FindByEntryId(int32)/FindByQuestAndSubQuest(int32,int32)`）；读取官方 `UDataTable`（`LoadObject` + `GetRowMap()` + `FindRow`），FString 匹配与排序用大小写敏感 `Equals`/`Compare`。
- 测试：`Source/LingXuJie/Private/Tests/LXJ656TablesTests.cpp`（8 条：`LingXuJie.TooltipInfo.Table/.Reader`、`LingXuJie.FilterWord.Table/.Reader`、`LingXuJie.NewbieGuide.Table/.Reader`、`LingXuJie.QuestScript.Table/.Reader`，断言行数与锚点全字段、查找命中/缺行、引号逗号多行正文原样、大小写敏感）。
- 生成器：`Saved/AgentScratch/gen_lxj656_cpp.py`（直接读生成的 CSV 生成 C++ 与测试，防列名漂移）；未入库。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前/收尾）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tooltip_info_rows=4155 filter_word_rows=9872 newbie_guide_rows=72 quest_script_rows=1133

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TooltipInfo rows=4155 等四表 PASS；75/75 张表 PASS

bash Tools/run_tests.sh
# completed=161 failed=0 / ALL TESTS PASSED

bash Tools/log_scan.sh
# RESULT: 0
```

实测记录（2026-12-29）：

- 工具补丁 `Saved/AgentScratch/lxj656_patch_tool.py`（21 个锚点）→ `Tools/authoritative_tables.py` 23261 行；`py Tools/authoritative_tables.py` 生成四表 CSV/schema 并更新 manifest → `AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35`（tooltip_info_rows=4155 filter_word_rows=9872 newbie_guide_rows=72 quest_script_rows=1133）；`--check` PASS；`lxj656_check_csv.py` → `CHECK: PASS tip_rows=4155 filter_rows=9872 newbie_rows=72 quest_rows=1133`。
- 任务卡 `Docs/tasks/LXJ-656-final-four-tables.md`（基线 a8d97d99）；`Docs/workflow/current.json` in_progress → 收尾 done。
- `py Tools/editor_restart.py --action close --reason "...TLXJ-656 class layout: new FLXJTooltipInfoRow/FLXJFilterWordRow/FLXJNewbieGuideRow/FLXJQuestScriptRow USTRUCTs"`（限流 0 次）；`bash Tools/build_all.sh --skip-level` 首跑 exit 6（四个新 .cpp 的 `Def.X == int32 Param` 非法），改为 `Def.X == Param` 后 `Result: Succeeded`（14:54:46）。
- `Tools\EditorGuard.ps1 -Action restart`（14:54:59 → 14:55:15 MCP 8000 就绪）→ `Tools\SetupLayout.ps1`（编辑器 0,0 1494×864；内容浏览器 0,870 1494×516；聊天 1500,646 1040×740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：75/75 `AUTHORITATIVE_TABLE_IMPORT: PASS`，含 `DT_TooltipInfo rows=4155`、`DT_FilterWord rows=9872`、`DT_NewbieGuide rows=72`、`DT_QuestScript rows=1133`。
- 测试修订：首跑发现 `LXJ656TablesTests.cpp` 中重复 EntryIndex 锚点常量写错（579 应为 2493，源码与 `Saved/AgentScratch/lxj656_gen_cpp.py` 均已改，`lxj656_fix_test.py`）；编译修正后重跑 `bash Tools/run_tests.sh` → `completed=161 failed=0`（基线 153 + 新 8 条；四表 8 条全 Success）；`bash Tools/log_scan.sh` → `RESULT: 0`。
- 门禁：`audit_tooling.sh` `RESULT: clean`；`audit_data.py` `matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` `class register is up to date`；`retro.py check` `RESULT: OK`；`preflight.py` `PREFLIGHT: ready`。

## 6. 覆盖范围与盲区

- 覆盖：四表字节级解码（size/sha/mode/version_base/编码/CRLF/行数/行锚点）、CSV/schema/manifest 一致性（逐格 check）、DataTable 导入行数与锚点行、C++ 读取层 8 条自动化测试、全量门禁。
- 盲区：四表均未找到直接读取方源码（同名/关键字命中未证明读取本表）；列义与指令语义全部 `not_interpreted`；`TooltipInfo` EntryIndex 1399 缺闭合 `}` 原样保留不补；`FilterWord` 重复词与首尾空格原样保留；`NewbieGuide` 5 个节标题与 3 个空行只入 schema 台账；`QuestScript` 的注释与指令体未解释；未接玩法、未跑 PIE/Shipping（无视觉改动）。
