# LXJ-636 报告：PetMergeList.bin → DT_PetMergeList（第三十张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\PetMergeList.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20230131`，`aes-256-ecb-zero-key` 解码；源 **4558 B** sha256 `9c0de654b6f2c4925d20a2a72d7dc32568146fae47e6a08297bf89bb482d0b87` → 解码 **4530 B** sha256 `e1a83240ae4d189a2d07cad7d9e602f44f006661dbd79e17987a0e89e7cf375b`。
- 字符：严格 CP949（`text.encode("cp949") == payload` 成立，`cp949_reencode_identical: true`）；解码文本含 720 个非 ASCII 字符（韩文名称）。
- 行：114 行 × 5 个 tab 分隔 token（无表头、无计数行、无空行），CRLF × 113、无尾换行（`crlf=113 trailing=False`）。
- 布局：列 0 = `EntryId`（十进制 3..137，升序 114 个，同时是 CSV 行名）；列 1 = `SourceName`；列 2 = `TargetItemId`；列 3 = `TargetName`；列 4 = `Value`。
- 复现探针：`Saved/AgentScratch/lxj636_probe.py`（容器/解码）、`lxj636_analyze.py`（行与列统计、交叉核对，输出 `Saved/AgentScratch/lxj636_analyze.txt`，27 行）、`lxj636_analyze2.py`、`lxj636_xref.py`（消费方扫描）。

## 2. 行值（字面命名，含义 `not_interpreted`）

- `EntryId`：3..137，升序、114 个互异；缺口 1,2,9,11,12,102..117,124,131（前 10 个 [3,4,5,6,7,8,10,13,14,15]，末 5 个 [133,134,135,136,137]）；CSV 行名 = 十进制 `EntryId`。
- `TargetItemId`：60713..62084，114 个互异、不全升序（首段 60713..60722，末段 62080..62084）；`ItemList.bin`（18075 行）命中 114/114、missing 0。
- `SourceName` / `TargetName`：形如 `<base>^s(<grade>성)`（`^s` 共 114 行命中）；19 个 base（홍령 와룡 루루 마마꾸 귀령 어롱이 푼푼 신조 미유 닐슨 맹호 데몬 눈사람 초코 용용 캐플 자룡 펠리 아르），每个 base 6 行；源星 1..6、目标星 = 源星 + 1（`grade_pairs` 6 组 × 19 行），`name_pattern_bad=0`、`base_mismatch=0`。
- `Value`：∈ {5000:38, 6000:19, 7000:19, 8000:19, 9000:19}；与源星一一对应：1→9000, 2→8000, 3→7000, 4→6000, 5→5000, 6→5000（`val_by_grade_pair` 每组 19 行）。
- 锚点行（`EntryId = (EntryId, SourceName, TargetItemId, TargetName, Value)`）：
  - `3 = (3, 홍령^s(1성), 60713, 홍령^s(2성), 9000)`
  - `4 = (4, 와룡^s(1성), 60714, 와룡^s(2성), 9000)`
  - `5 = (5, 루루^s(1성), 60715, 루루^s(2성), 9000)`
  - `8 = (8, 어롱이^s(1성), 60718, 어롱이^s(2성), 9000)`
  - `20 = (20, 루루^s(2성), 60727, 루루^s(3성), 8000)`
  - `50 = (50, 미유^s(4성), 60757, 미유^s(5성), 6000)`
  - `101 = (101, 캐플^s(6성), 62063, 캐플^s(7성), 5000)`
  - `118 = (118, 자룡^s(1성), 62065, 자룡^s(2성), 9000)`
  - `130 = (130, 펠리^s(6성), 62077, 펠리^s(7성), 5000)`
  - `132 = (132, 아르^s(1성), 62079, 아르^s(2성), 9000)`
  - `137 = (137, 아르^s(6성), 62084, 아르^s(7성), 5000)`
- 完整 114 行见 `Assets/Data/PetMergeList.csv`。

## 3. 交叉引用（measured）

- `client` + `.scratch/lunaref_utf8`（5147 文件、2525423033 B）文本扫描 `PetMergeList` / `PetMerge` / `petmergelist` **0 命中**；没有找到消费方。
- `PetBuffList.bin`（LXJ-623，564 行）：`EntryId` 命中 114/114；仅作交叉核对。
- `PetList.bin`（138 行，GBK）与 `ItemList.bin`（LXJ-608，18075 行）：`TargetItemId` 114/114 命中 `ItemList`；名称去星后同名 114/114 为实测关系，不解释为规则。
- 含义与消费方未证，`not_interpreted` 见 schema。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_PetMergeList`（官方 `UDataTable`，114 行；`Content/Data/DT_PetMergeList.uasset` 26139 B sha256 `9360e6b9f123ae3aa6be0d034418a3cebd1c93308fc99e0ecebec30997d7d4ed`，03:11:14）。
- 行类型：`FLXJPetMergeListRow : public FTableRowBase`（`Source/LingXuJie/LXJPetMergeListTable.h`）：5 个 UPROPERTY `EntryId`（int32）、`SourceName`（FString）、`TargetItemId`（int32）、`TargetName`（FString）、`Value`（int32）；`Name` 为行名（十进制 `EntryId`）。
- 运行时：`LXJPetMergeLists`（`Source/LingXuJie/LXJPetMergeList.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_PetMergeList.DT_PetMergeList`，缺表报一次 `UE_LOG(LogTemp, Error, "[LingXuJie] PetMergeListTable: ... is missing ...")` 并返回空目录/空指针；`All()` 返回 114 条按 `EntryId` 升序（3..137），`FindByEntryId(int32)` 精确查。**未改任何玩法**：原型不读这张表。
- 测试：`LingXuJie.PetMergeList.Table`（114 行 + 行名 = 十进制 EntryId + 114 个互异、min 3 max 137 + 11 行锚点逐 token + `SourceName`/`TargetName` 的 `<base>^s(<grade>성)` 解析（GradeOf 从 `^s(` 起解析数字并要求后跟 U+C131 与 `)`）+ 源星 1..6、目标星 = 源星 + 1、同 base、Value 由源星决定、直方图、缺口行不存在）、`LingXuJie.PetMergeList.Reader`（`All()` 114 且 `EntryId` 升序、11 锚点、`FindByEntryId` 命中与未命中为 nullptr）。
- 冻结产物：`Assets/Data/PetMergeList.csv`（6 列 `Name,EntryId,SourceName,TargetItemId,TargetName,Value`，114 行，5548 B，sha256 `3b34d679fed324a511433a98643d92fe2ba9a87371a07bc337c9acada76bb670`）；`Assets/Data/pet_merge_list_schema.json`（24147 B，sha256 `2d96aa8acf8c6be16328265e5c49e71eb61d3a85f2d119eb9bb19eadc5e02636`）；`Assets/Data/authoritative_manifest.json`（51797 B，sha256 `16caef06ed1a0df1bf14ae85451b84af026e5cb12d6000e0ccb6c3fae61b7147`，`pet_merge_list` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# PetMergeList : 114 rows, EntryId 3..137, 19 bases x 6 grades, TargetItemId 60713..62084, Value 5000:38/6000:19/7000:19/8000:19/9000:19
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... suryun_level_change_rows=96 pet_merge_list_rows=114
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetMergeList rows=114
bash Tools/run_tests.sh
# completed=83 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：首轮 `run_tests.sh` 失败 1 条：`LingXuJie.PetMergeList.Table` 的 `GradeOf` 把 `^s(1성)` 中 `)` 前整段 `"1성"` 当数字串解析 → 星数全 0，导致 3 条断言失败（行 209/211/214 的源星/目标星/Value 均 0）。改为从 `^s(` 后逐位解析数字并要求后跟 U+C131 与 `)`，重编后通过。无其它实现偏差。
- 盲区：
  - 没有找到读取 `PetMergeList.bin` 的反编译消费方源码/文档（5147 文件 / 2525423033 B 扫描 0 命中）；列语义（合成/升星/材料/消耗/概率/货币）全部只是 `not_interpreted`（联想均属 hypothesis）。
  - `SourceName`/`TargetName` 的 `<base>^s(<grade>성)` 格式与「目标星 = 源星 + 1」是 `measured` 的字面规律，未解释为游戏内的升星步骤。
  - `Value` 按源星 1→9000, 2→8000, 3→7000, 4→6000, 5→5000, 6→5000 只是 `measured` 的分段映射，未解释为费用/概率/权重。
  - `PetList.bin`（138 行，GBK）与 `PetBuffList.bin`（LXJ-623）只作交叉核对（EntryId 114/114 命中、名称去星后同名 114/114），与它们的业务关系未证。
  - 该表未接入任何玩法/UI/数值逻辑（未改数值/HUD/关卡）；同批候选 `TitanBreakList.bin`、`Suryundata.bin`（blocked：unknown_aes_key_version_15042016）、`FlagNpcInfo.bin`、`PetList.bin` 等仍未接入，见上表；未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。

## 7. 最终验证（measured，2026-12-29）

- 首链（类布局）：限流解除后 `editor_restart.py --action close --reason "LXJ-636 class layout: new FLXJPetMergeListRow USTRUCT for DT_PetMergeList"` 03:09:56 成功（editor closed）；`bash Tools/build_all.sh --skip-level` 03:09:56 → **Result: Succeeded** 03:10:09（module 03:10:09）；`EditorGuard.ps1 -Action restart` 03:10:27 **MCP server is listening on 127.0.0.1:8000**；`SetupLayout.ps1` 03:10:59 layout applied（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：**30 张表导入全部 PASS**，含 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetMergeList rows=114`；`Content/Data/DT_PetMergeList.uasset` 26139 B 03:11:14。
- 首轮 `bash Tools/run_tests.sh`：`completed=83 failed=1`，`LingXuJie.PetMergeList.Table` 因 `GradeOf` 解析缺陷失败（3 条断言，行 209/211/214）→ 已修 `LXJPetMergeListTests.cpp` 的 `GradeOf`（从 `^s(` 起解析数字并校验后跟 U+C131 + `)`）。
- 修复链（仅测试代码变动，仍需重编 DLL）：限流 3/60min（02:21:25 / 02:59:41 / 03:09:56）→ 解锁 03:21:25；`editor_restart.py --action close --reason "LXJ-636 test fix: GradeOf parses the grade digits before the Korean suffix"` 03:21:35 成功（editor closed）；`bash Tools/build_all.sh --skip-level` 03:21:35 → **Result: Succeeded** 03:21:39（module 03:21:38）；`EditorGuard.ps1 -Action restart` 03:21:56 **MCP server is listening on 127.0.0.1:8000**；`SetupLayout.ps1` 03:22:29 layout applied（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/run_tests.sh`：**completed=83 failed=0 / ALL TESTS PASSED**（03:22:56）；`LingXuJie.PetMergeList.Table` Success、`LingXuJie.PetMergeList.Reader` Success；`Saved/Logs/tests.log` 中 `Assertion failed` / `Result={Fail}` **0 行**。
- `bash Tools/log_scan.sh`：**RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)**（03:23:03）。
- 门禁（提交前）：`py Tools/authoritative_tables.py --check` PASS（`PetMergeList : 114 rows, ...`、`pet_merge_list_rows=114`）；`py Tools/preflight.py` ready；`bash Tools/audit_tooling.sh` RESULT: clean；`py Tools/audit_data.py` inputs 11/11 match + outputs 115/115 hashes match + skill doc matches FIXED_PAYLOAD_17；`py Tools/harvest_skill.py --check` up to date；`py Tools/retro.py check` OK（lessons 176: enforced=56, documented=120, debt=0）。
