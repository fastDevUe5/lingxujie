# 任务卡：LXJ-637（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`07ab5ac2`（LXJ-636 收尾指针，工作提交 `5a0dd054`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/PetList.bin`（CMHFile base `20230131`，AES-256-ECB 零密钥解码，源 31550 B → 解码 31530 B，严格 GBK 且 `text.encode("gbk") == payload`，138 行 × 51 个 tab 分隔 token，CRLF × 137、无尾换行、无表头）冻结为 `Assets/Data/PetList.csv` + `Assets/Data/pet_list_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_PetList`（`FLXJPetListRow : FTableRowBase`，138 行，行名 = 十进制 `EntryId` 1..138），并提供只读 C++ 访问 `LXJPetLists::All()`（`EntryId` 升序）与 `FindByEntryId(int32)`。按 `MonsterList`（LXJ-609）的宽表先例：**只把有证据的列放进 CSV/结构体**（`EntryId`、`DisplayName`、`Grade`、`ChxName1..3`、`DieEffect1..3` 共 9 列），其余 42 列原样留在源文件、写进 `column_ledger` 与候选注释，不解释。

证据（`measured`，`Saved/AgentScratch/lxj637_probe.py` / `lxj637_columns.py` / `lxj637_analyze.py` / `lxj637_analyze2.py` / `lxj637_files2.py` / `lxj637_pick.py` 实测）：
源 sha256 `7a17bbc3…`、解码 sha256 `5efb448d…`（31530 B，text 30649 字符，138 行，每行 51 个 token，CRLF × 137，尾部 `\t0`）。
- `c0 EntryId`：1..138 连续、升序、138 个互异；行名 = 十进制 `EntryId`。
- `c1 DisplayName`：GBK 名称 138 个互异（长度 3..14 字符）；`(★…)` 星数后缀。星数与 `c2` 相等 137/138，**唯一例外 EntryId 8 `妮娜猫(★)` 星数 1 而 `Grade`=0**。
- `c2 Grade`：0..7 八种，直方图 `{0:6, 1:18, 2:19, 3:19, 4:19, 5:19, 6:19, 7:19}`；grade 0 六行 = EntryId 1 `小呆呆`、2 `雷族后裔`、8 `妮娜猫(★)`、9 `妮娜猫`、11 `墨香纸娃娃`、12 `香香纸娃娃`。
- `c5/c6/c7 ChxName1..3`：全部 `*.chx`，每列 23 个互异；三列并集 55 个互异；按 `c5` 分组 23 组（大小 1×4 = P001_A/P002_A/P011/P012，7×18，8×1 = P008_A）。研究区 `extracted/Pet` 大小写不敏感 55/55 命中（磁盘全小写，精确大小写仅 1/55：`p_capple.chx` 本身小写）。
- `c27/c28/c29 DieEffect1..3`：全部 `*_die.beff`，每列 11 个互异；并集 29 个互异；`client/Resource/EffectScript` 命中 27/29（缺 `P011_die.beff`、`P012_die.beff`；精确大小写 27/29）。
- 锚点（实测）：1=(1, 小呆呆, 0, P001_A.chx, P001_B.chx, P001_C.chx, P001_A_die.beff, P001_B_die.beff, P001_C_die.beff)；2=(2, 雷族后裔, 0, P002_A/B/C.chx, P002_A/B/C_die.beff)；3=(3, 红姬(★), 1, P003_A/B/C.chx, P003_A/B/C_die.beff)；8=(8, 妮娜猫(★), 0, P008_A.chx ×3, P008_A/B/C_die.beff)；11=(11, 墨香纸娃娃, 0, P011.chx ×3, P011_die.beff ×3)；13=(13, 神雕(★), 1, P013_C.chx, P013_B.chx, P013_A.chx, P003_A/B/C_die.beff)；16=(16, 吊睛白额虎(★), 1, P_TigerBaby.chx, P_Tiger.chx, P_WhiteTiger.chx, P003_A/B/C_die.beff)；96=(96, 青苹果(★), 1, p_capple.chx ×3, P007_A/B/C_die.beff)；138=(138, 大角羊(★★★★★★★), 7, P027_A.chx ×3, P007_A/B/C_die.beff)。
交叉与消费方：`PetMergeList.bin` 114 个 EntryId 114/114 在 PetList 的 `c0` 中；PetMergeList 源星数 = PetList 星数 114/114（LXJ-636 已测，本轮在 `load_pet_list(pet_merge_lists)` 里重算断言）。`client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）扫描 `PetList.bin`/PetList **0 命中**，无消费方。`c3/c13/c14..c20/c36/c43/c50` 恒 0（`c13` 恒 1）；其余 `c4`（23 值 752..2973）、`c8`（7 个十进制串 0.4/0.7/0.75/0.9/1/1.2/2.5，base 组内恒定）、`c9`（1 或 40，40 仅 EntryId 2）、`c10..c12`、`c21..c23`、`c24..c26`、`c30..c35`、`c37..c42`、`c44..c49`（三组相似整数带，`c37==c30+1` 62/138、`c44==c37+1` 66/138）**只作候选注释，不进 CSV**。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`MONSTER_*` 宽表先例、`PET_MERGE_LIST_*`、`load_pet_merge_list`、`render_monster_schema`、`render_pet_merge_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_pet_merge_list_table`、`main`）
- `Source/LingXuJie/LXJPetMergeListTable.h`、`LXJPetMergeList.h/.cpp`、`Private/Tests/LXJPetMergeListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-636-petmerge-list.md`、`Docs/tasks/LXJ-636-petmerge-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/PetList.csv`、`Assets/Data/pet_list_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJPetListTable.h`、`Source/LingXuJie/LXJPetList.h`、`Source/LingXuJie/LXJPetList.cpp`
- `Source/LingXuJie/Private/Tests/LXJPetListTests.cpp`
- `Docs/tasks/LXJ-637-pet-list.md`、`Docs/reports/LXJ-637-pet-list.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `PetList.bin` 接入玩法/宠物系统/伙伴/召唤；不把 `Grade`、`ChxName1..3`、`DieEffect1..3` 之外的列解释为已验证数值；不把 `c8` 当已验证缩放、`c4` 当已验证模型 ID；不改原型玩法数值、HUD、关卡与已接入三十张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanBreakList / FlagNpcInfo / TitanList / Suryundata 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJPetListRow`；重启限流 3 次/60 分钟：最近 close **02:59:41 / 03:09:56 / 03:21:35**，解锁 = **最早一条 02:59:41 + 60 分钟 = 03:59:41**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`PET_LIST_*` 常量（SOURCE/ROWS=138/SOURCE_LINES=138/SOURCE_COLUMNS=51/ENTRY_MIN=1/ENTRY_MAX=138/TABLE_NAME `DT_PetList`/CSV_COLUMNS `Name,EntryId,DisplayName,Grade,ChxName1,ChxName2,ChxName3,DieEffect1,DieEffect2,DieEffect3`/ENCODING `gbk`/VERSION_BASE 20230131/MODE/GRADE_COUNTS/STAR_MISMATCH/CHX_DISTINCT=55/CHX_COL_DISTINCT=23/BASE_GROUP_SIZES/DIE_DISTINCT=29/DIE_COL_DISTINCT=11/DIE_MISSING/ANCHORS/FIELDS/INTERPRETED_COLUMNS=(0,1,2,5,6,7,27,28,29)/CANDIDATE_NOTES/NOT_INTERPRETED）、`load_pet_list(pet_merge_lists)`（AES-256-ECB 零密钥 + 严格 GBK + 重编码相等、CRLF × 137 无尾换行、138 行 × 51 token、EntryId 1..138 连续升序、名称 138 互异与星数统计（唯一例外 EntryId 8）、Grade 直方图、.chx/.beff 命名与 23/55、11/29 互异、c5 分组 23 组及组大小、`extracted/Pet` 大小写不敏感 55/55 与精确 1/55、`EffectScript` 27/29 与缺 P011/P012、PetMergeList 114/114 EntryId 命中且源星数 = PetList 星数 114/114、51 列 column_ledger 与锚点逐 token 相等、统计写入 stats）、`render_pet_list_csv()`（10 列，行名 = 十进制 `EntryId`）、`render_pet_list_schema()`（fields 证据、138 行 rows_detail、candidate_columns、column_ledger、uninterpreted_columns、not_interpreted、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`pet_list_rows=138`）/ `check_outputs`（`PetList : 138 rows, EntryId 1..138, 23 base groups, 55 chx names, 29 die effects, Grade 0:6/1:18/2:19/3:19/4:19/5:19/6:19/7:19`）/ `import_pet_list_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJPetListTable.h`（`FLXJPetListRow`：`EntryId`、`DisplayName`、`Grade`、`ChxName1..3`、`DieEffect1..3` 共 9 个 UPROPERTY）、`LXJPetList.h/.cpp`（弱缓存 + 缺表报一次 + `All()` EntryId 升序 + `FindByEntryId()`）、`Private/Tests/LXJPetListTests.cpp`（`LingXuJie.PetList.Table`：138 行 + 行名=十进制 EntryId + 锚点行逐 token（1/2/3/8/11/13/16/96/138）+ 名称 138 互异 + Grade 直方图 + 星数仅 EntryId 8 例外 + 三列 .chx/.beff 及 23/11 互异；`LingXuJie.PetList.Reader`：`All()` 138 条升序 + `FindByEntryId` 命中（1,2,8,11,13,16,96,138）/未命中（0,139,-1））。
3. 等限流解锁（≥03:59:41）→ `py Tools/editor_restart.py --action close --reason "LXJ-637 class layout: new FLXJPetListRow USTRUCT for DT_PetList"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_PetList` 并核对前三十张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-637-pet-list.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十一张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj637_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# PetList : 138 rows, EntryId 1..138, 23 base groups, 55 chx names, 29 die effects, Grade 0:6/1:18/2:19/3:19/4:19/5:19/6:19/7:19
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... pet_merge_list_rows=114 pet_list_rows=138
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetList rows=138
bash Tools/run_tests.sh
# completed=85 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`PetList.bin` 解码逐字节可复现（源/解码 sha256 冻结、AES-256-ECB 零密钥、GBK 重编码相等）、138 行 × 51 token 完整解析、9 个有证据列逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 137 无尾换行、EntryId 1..138 连续升序、行名 = 十进制 EntryId、名称 138 互异与星数例外仅 EntryId 8、Grade 直方图、.chx 55/11?（23 列值 / 55 并集）与 `extracted/Pet` 55/55、`*_die.beff` 11 列值 / 29 并集与 `EffectScript` 27/29（缺两），PetMergeList 交叉 114/114；`not_interpreted` 台账与 42 列未解释清单。
- 盲区：**没有找到读取 `PetList.bin` 的反编译源码/文档**（扫描 0 命中）；`c4`/`c8`/`c9`/`c10..c12`/`c21..c26`/`c30..c49` 的语义未证；宠物系统/玩法未回接；两张 `P011_die.beff`/`P012_die.beff` 在源头缺失（研究区实测）；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj637_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj637_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交（本卡所在提交，`PetList.bin` → CSV/schema/manifest + `DT_PetList` 138 行 + `FLXJPetListRow` + `LXJPetLists::All()/FindByEntryId()` + 2 测试）；NEXT-SESSION 第 679 节。
- 验收：`py Tools/authoritative_tables.py --check` PASS（`PetList : 138 rows, EntryId 1..138, 23 base groups, 55 chx names, 29 die effects, Grade 0:6/1:18/2:19/3:19/4:19/5:19/6:19/7:19`）；`uepy` 31/31 PASS 含 `DT_PetList rows=138`；`run_tests` 85/0 ALL TESTS PASSED；`log_scan` RESULT: 0；`preflight` ready。
- 偏差：无（一次通过）。
- 风险/盲区：只暴露 9 个有证据列，其余 42 列语义未证；消费方 0 命中，不接玩法；`P011_die.beff`/`P012_die.beff` 在 `client/Resource/EffectScript` 缺失；未 Shipping/PIE。
