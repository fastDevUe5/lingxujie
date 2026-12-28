# 任务卡：LXJ-636（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`1ee1207c`（LXJ-635 收尾指针，工作提交 `53b3b01c`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/PetMergeList.bin`（CMHFile base `20230131`，AES-256-ECB 零密钥解码，源 4558 B → 解码 4530 B，严格 CP949 且 `text.encode("cp949") == payload`，114 行 × 5 个 tab 分隔 token，CRLF × 113、无尾换行、无表头）解码冻结为 `Assets/Data/PetMergeList.csv` + `Assets/Data/pet_merge_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_PetMergeList`（`FLXJPetMergeListRow : FTableRowBase`，114 行，行名 = 十进制 `EntryId`），并提供只读 C++ 访问 `LXJPetMergeLists::All()`（`EntryId` 升序）与 `FindByEntryId(int32)`。

证据（`measured`，`Saved/AgentScratch/lxj636_probe.py` / `lxj636_analyze.py` / `lxj636_analyze2.py` / `lxj636_xref.py` 实测）：
源 sha256 `9c0de654…`、解码 sha256 `e1a83240…`（4530 B）。列：`EntryId` 3..137 升序 114 个（缺口 1, 2, 9, 11, 12, 102..117, 124, 131；与 `PetList.bin` col0 114/114 命中）；`SourceName` / `TargetName` 为韩文 CP949 字面量 `<base>^s(<grade>성)`（`grade` 1..6 → 目标 `grade+1` 2..7，114/114；base 19 个：홍령 와룡 루루 마마꾸 귀령 어롱이 푼푼 신조 미유 닐슨 맹호 데몬 눈사람 초코 용용 캐플 자룡 펠리 아르，每个 base 6 行）；`TargetItemId` 60713..62084 114 个互异，全部存在于 `ItemList.bin`（114/114）；`Value` ∈ {5000:38, 6000:19, 7000:19, 8000:19, 9000:19}，按源星数 1→9000, 2→8000, 3→7000, 4→6000, 5→5000, 6→5000（114/114）。
交叉与消费方：`client` + `.scratch/lunaref_utf8`（5147 文件、2525423033 B）文本扫描 `PetMergeList` / `PetMerge` / `petmergelist` **0 命中**；同目录兄弟表 `PetList.bin`（138 行，GBK）与 `PetBuffList.bin`（564 行，已接入，LXJ-623）仅作交叉核对。**列语义（合成/升星/材料/消耗含义）与消费方均未证，只登记 `not_interpreted`，不接玩法；不解释为合成规则/概率/货币。**
锚点行（实测，逐 token 写进工具/测试/报告）：`3=(3, 홍령^s(1성), 60713, 홍령^s(2성), 9000)`；`4=(4, 와룡^s(1성), 60714, 와룡^s(2성), 9000)`；`5=(5, 루루^s(1성), 60715, 루루^s(2성), 9000)`；`8=(8, 어롱이^s(1성), 60718, 어롱이^s(2성), 9000)`；`20=(20, 루루^s(2성), 60727, 루루^s(3성), 8000)`；`50=(50, 미유^s(4성), 60757, 미유^s(5성), 6000)`；`101=(101, 캐플^s(6성), 62063, 캐플^s(7성), 5000)`；`118=(118, 자룡^s(1성), 62065, 자룡^s(2성), 9000)`；`130=(130, 펠리^s(6성), 62077, 펠리^s(7성), 5000)`；`132=(132, 아르^s(1성), 62079, 아르^s(2성), 9000)`；`137=(137, 아르^s(6성), 62084, 아르^s(7성), 5000)`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`SURYUN_LEVEL_CHANGE_*` 常量段、`load_suryun_level_change`、`render_suryun_level_change_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_suryun_level_change_table`、`main`）
- `Source/LingXuJie/LXJSuryunLevelChangeTable.h`、`LXJSuryunLevelChange.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJSuryunLevelChangeTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-635-suryun-level-change.md`、`Docs/tasks/LXJ-635-suryun-level-change.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/PetMergeList.csv`、`Assets/Data/pet_merge_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJPetMergeListTable.h`、`Source/LingXuJie/LXJPetMergeList.h`、`Source/LingXuJie/LXJPetMergeList.cpp`
- `Source/LingXuJie/Private/Tests/LXJPetMergeListTests.cpp`
- `Docs/tasks/LXJ-636-petmerge-list.md`、`Docs/reports/LXJ-636-petmerge-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `PetMergeList.bin` 接入玩法/宠物合成/升星/背包/商店系统；不把列语义解释成已验证的合成规则、消耗材料、概率或货币；不改原型玩法数值、HUD、关卡与已接入二十九张表的行为。
- 不重烤 Shipping；不扩到其它表（PetList / TitanBreakList / Suryundata / FlagNpcInfo 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJPetMergeListRow`；重启限流 3 次/60 分钟：最近 close **02:09:41 / 02:21:25 / 02:59:41**，解锁 = **最早一条 02:09:41 + 60 分钟 = 03:09:41**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`PET_MERGE_LIST_*` 常量（SOURCE/ROWS=114/ENTRY_MIN=3/ENTRY_MAX=137/ENTRY_GAPS/TARGET_ITEM_MIN=60713/MAX=62084/BASE_COUNT=19/ROWS_PER_BASE=6/CSV_COLUMNS `Name,EntryId,SourceName,TargetItemId,TargetName,Value`/VALUE_BY_GRADE/VALUE_COUNTS/GRADE_COUNTS/BASES/ANCHORS {3,4,5,137}）、`load_pet_merge_list(item_names)`（AES-256-ECB 零密钥 + 严格 CP949 + 重编码相等、CRLF × 113 无尾换行、114 行 × 5 token、EntryId 行号关系与 114 个升序唯一值、行名=十进制 EntryId、114 个 TargetItemId 互异且全部命中 ItemList 名称、源/目标名称均 `<base>^s(<grade>성)` 且目标星 = 源星 + 1、同 base、Value 由源星决定、19 base × 6 行、Value 直方图、锚点逐 token 相等、统计写入 stats）、`render_pet_merge_list_csv()`（6 列，行名 = 十进制 `EntryId`）、`render_pet_merge_list_schema()`（fields 证据、114 行 rows_detail、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`pet_merge_list_rows=114`）/ `check_outputs`（`PetMergeList : 114 rows, EntryId 3..137, 19 bases x 6 grades, TargetItemId 60713..62084, Value 5000:38/6000:19/7000:19/8000:19/9000:19`）/ `import_pet_merge_list_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJPetMergeListTable.h`（`FLXJPetMergeListRow`：`EntryId`、`SourceName`、`TargetItemId`、`TargetName`、`Value` 共 5 个 UPROPERTY）、`LXJPetMergeList.h/.cpp`（弱缓存 + 缺表报一次 + `All()` EntryId 升序 + `FindByEntryId()`）、`Private/Tests/LXJPetMergeListTests.cpp`（`LingXuJie.PetMergeList.Table`：114 行 + 行名=十进制 EntryId + 11 行锚点逐 token + 行名精确大小写 + 星数/同 base/Value 由源星决定 + 直方图 + 缺口；`LingXuJie.PetMergeList.Reader`：`All()` 114 条升序 + `FindByEntryId` 命中（3,5,20,50,101,132,137）/未命中（0,1,2,9,11,12,102,131,138,-1））。
3. 等限流解锁（≥03:09:41）→ `py Tools/editor_restart.py --action close --reason "LXJ-636 class layout: new FLXJPetMergeListRow USTRUCT for DT_PetMergeList"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_PetMergeList` 并核对前二十九张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-636-petmerge-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj636_handoff.json`。

## 验收命令与期望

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

## 覆盖范围与盲区

- 覆盖：`PetMergeList.bin` 解码逐字节可复现（源/解码 sha256 冻结、AES-256-ECB 零密钥、CP949 重编码相等）、114 行 × 5 token 逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 113 无尾换行、EntryId 3..137 升序 114 个（缺口实测）、行名 = 十进制 EntryId、11 行锚点、TargetItemId 114 个互异且全部命中 ItemList、源/目标名称格式 `<base>^s(<grade>성)`、目标星 = 源星 + 1、同 base、19 base × 6 行、Value 由源星决定与直方图均有机器断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `PetMergeList.bin` 的反编译源码/文档**（扫描 0 命中）；列语义与消费方未证；`PetList.bin` / 宠物系统关联未回接；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj636_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj636_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交（本卡所在提交，`PetMergeList.bin` → CSV/schema/manifest + `DT_PetMergeList` 114 行 + `FLXJPetMergeListRow` + `LXJPetMergeLists::All()/FindByEntryId()` + 2 测试）；NEXT-SESSION 第 678 节。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`PetMergeList : 114 rows, EntryId 3..137, 19 bases x 6 grades, TargetItemId 60713..62084, Value 5000:38/6000:19/7000:19/8000:19/9000:19`）；`uepy` 30/30 PASS 含 `DT_PetMergeList rows=114`；`run_tests` 83/0 ALL TESTS PASSED；`log_scan` RESULT: 0；`preflight` ready。
- 偏差：首轮测试 1 条失败（`GradeOf` 把 `1성` 当数字串）→ 改为解析 `^s(` 后数字并校验后缀，重编后 83/0。
- 风险/盲区：列语义与消费方未证（扫描 0 命中），不接玩法；`Suryundata.bin` blocked（未知 AES key 15042016）；未 Shipping/PIE。
