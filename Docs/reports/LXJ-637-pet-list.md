# LXJ-637 报告：PetList.bin → DT_PetList（第三十一张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\PetList.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20230131`，`aes-256-ecb-zero-key` 解码；源 **31550 B** sha256 `7a17bbc3921258f5c95327255a34fbf111f724183718b0bbadc9b22a0380ce22` → 解码 **31530 B** sha256 `5efb448d7e0f927d679d169039905cf947ed6cef4184d852c40a1ef8b353e96e`。
- 字符：严格 GBK（`utf-8` FAIL、`cp949` FAIL、`gbk` PASS；`text.encode("gbk") == payload` 成立）；解码文本 30649 字符、881 个非 ASCII 字符。
- 行：138 行 × 51 个 tab 分隔 token（每行均 51 个；无表头、无计数行、无空行），CRLF × 137、无尾换行（`crlf=137 lf=137 cr=137 trailing=False`）；首行首 token `1 小呆呆 …`，末行 `138 大角羊(★★★★★★★) 7 …`。
- 复现探针：`Saved/AgentScratch/lxj637_probe.py`（容器/解码，输出 `lxj637_probe.txt`）、`lxj637_columns.py`（51 列统计，`lxj637_columns.txt`）、`lxj637_analyze.py` / `lxj637_analyze2.py` / `lxj637_anchors.py` / `lxj637_dump.py` / `lxj637_files2.py` / `lxj637_pick.py`。

## 2. 暴露的 9 列（有证据；其余 42 列只登记台账）

- `EntryId`（源列 0）：1..138 连续升序、138 个互异；CSV 行名 = 十进制 `EntryId`。
- `DisplayName`（源列 1）：GBK 名称 138 个互异；96 行带 `(★…)` 后缀（1..7 颗 U+2605）。
- `Grade`（源列 2）：0..7 八种，直方图 `0:6 / 1:18 / 2:19 / 3:19 / 4:19 / 5:19 / 6:19 / 7:19`；grade 0 六行 = EntryId 1 `小呆呆`、2 `雷族后裔`、8 `妮娜猫(★)`、9 `妮娜猫`、11 `墨香纸娃娃`、12 `香香纸娃娃`。
- 星数与 `Grade` 相等 137/138；**唯一例外 EntryId 8 `妮娜猫(★)`：星数 1、Grade 0**（实测，未解释）。
- `ChxName1..3`（源列 5/6/7）：全部 `*.chx`，每列 23 个互异，三列并集 55 个互异；按 `ChxName1` 分组 23 组：1 行 × 4（P001_A/P002_A/P011/P012）、7 行 × 18、8 行 × 1（P008_A）。
- `DieEffect1..3`（源列 27/28/29）：全部 `*_die.beff`，每列 11 个互异，三列并集 29 个互异。
- 磁盘核对：研究区 `extracted/Pet` 下 `.chx` 按大小写不敏感 55/55 命中（该目录共 61 个 `.chx`；精确大小写 1/55，磁盘名全小写）；`client/Resource/EffectScript` 下 `*_die.beff` 命中 27/29，缺 `P011_die.beff`、`P012_die.beff`（精确大小写 27/29）。
- 9 行锚点（`EntryId = (EntryId, DisplayName, Grade, ChxName1, ChxName2, ChxName3, DieEffect1, DieEffect2, DieEffect3)`）：
  - `1 = (1, 小呆呆, 0, P001_A.chx, P001_B.chx, P001_C.chx, P001_A_die.beff, P001_B_die.beff, P001_C_die.beff)`
  - `2 = (2, 雷族后裔, 0, P002_A/B/C.chx, P002_A/B/C_die.beff)`
  - `3 = (3, 红姬(★), 1, P003_A/B/C.chx, P003_A/B/C_die.beff)`
  - `8 = (8, 妮娜猫(★), 0, P008_A.chx ×3, P008_A/B/C_die.beff)`
  - `11 = (11, 墨香纸娃娃, 0, P011.chx ×3, P011_die.beff ×3)`
  - `13 = (13, 神雕(★), 1, P013_C.chx, P013_B.chx, P013_A.chx, P003_A/B/C_die.beff)`
  - `16 = (16, 吊睛白额虎(★), 1, P_TigerBaby.chx, P_Tiger.chx, P_WhiteTiger.chx, P003_A/B/C_die.beff)`
  - `96 = (96, 青苹果(★), 1, p_capple.chx ×3, P007_A/B/C_die.beff)`
  - `138 = (138, 大角羊(★★★★★★★), 7, P027_A.chx ×3, P007_A/B/C_die.beff)`
- 其余 42 列（含 c4 23 值 752..2973、c8 7 个十进制串 0.4/0.7/0.75/0.9/1/1.2/2.5、c9 为 1 或 40、c10..c12、c21..c23、c24..c26、c30..c35、c37..c42、c44..c49 三组相似整数带，c3/c13/c14..c20/c36/c43/c50 恒 0 或 1）只进 `column_ledger` 与候选注释，语义未证、不进 CSV。

## 3. 交叉引用（measured）

- `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）文本扫描 `PetList.bin` **0 命中**；没有找到消费方。
- `PetMergeList.bin`（LXJ-636，114 行）：114 个 EntryId 114/114 命中 PetList `c0`；PetMergeList 源星数 = PetList 星数 114/114（已在 `load_pet_list(pet_merge_lists)` 重算断言）。
- `PetBuffList.bin`（LXJ-623，564 行）：覆盖 1..564 全段，PetList 三组整数槽位列命中 138/138 属平凡巧合，不构成外键证据。
- `ItemList.bin`（LXJ-608，18075 行）：`c2/c3/c4/c13/c24..c26` 命中 0。
- 含义与消费方未证，`not_interpreted` 见 schema。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_PetList`（官方 `UDataTable`，138 行；`Content/Data/DT_PetList.uasset`，见第 7 节大小与 sha256）。
- 行类型：`FLXJPetListRow : public FTableRowBase`（`Source/LingXuJie/LXJPetListTable.h`）：9 个 UPROPERTY —— `EntryId`（int32）、`DisplayName`（FString）、`Grade`（int32）、`ChxName1/2/3`（FString）、`DieEffect1/2/3`（FString）；`Name` 为行名（十进制 `EntryId`）。
- 运行时：`LXJPetLists`（`Source/LingXuJie/LXJPetList.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_PetList.DT_PetList`，缺表报一次 `UE_LOG(LogTemp, Error, "[LingXuJie] PetListTable: ... is missing ...")` 并返回空目录/空指针；`All()` 返回 138 条按 `EntryId` 升序（1..138），`FindByEntryId(int32)` 精确查。**未改任何玩法**：原型不读这张表。
- 测试：`LingXuJie.PetList.Table`（138 行 + 行名 = 十进制 EntryId + 9 锚点行逐 token（1/2/3/8/11/13/16/96/138）+ EntryId 138 互异、min 1、max 138、连续 + Grade 直方图 + 星数==Grade 137/138 且 mismatch 1 + 23 个 base / 55 chx / 11 DieEffect1 / 29 beff + 分组 4×1 / 18×7 / 1×8 + 缺行 0/139 不存在）、`LingXuJie.PetList.Reader`（`All()` 138 且升序、首 1 末 138、5 锚点、`FindByEntryId` 命中全集、0/139/-1 为 nullptr）。
- 冻结产物：`Assets/Data/PetList.csv`（10 列 `Name,EntryId,DisplayName,Grade,ChxName1,ChxName2,ChxName3,DieEffect1,DieEffect2,DieEffect3`，138 行，15582 B，sha256 `3db0ae016dbd1f3f93605e44d8004fda26f72e3d82203dcf3c265cb5a48aba11`）；`Assets/Data/pet_list_schema.json`（55361 B，sha256 `b5c886ac5ae9107eeb47e214428103e8ab6599f1529a8662fc0a109bb9327f08`）；`Assets/Data/authoritative_manifest.json`（54361 B，sha256 `dbb56dda9c22bd02e111712638d577c16d4dcb3ad18e624f2990e3415aba28db`，`pet_list` 段）。

## 5. 验收（复现命令 + 期望）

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

## 6. 偏差与盲区

- 偏差：暂无（待验证节补记）。
- 盲区：
  - 没有找到读取 `PetList.bin` 的反编译消费方源码/文档（5141 文件 / 674031328 B 扫描 0 命中）；列语义全部只是 `not_interpreted`。
  - 只暴露 9 个有结构证据的列；其余 42 列（含 5 组三连整数、按 base 恒定的列 4/列 8）语义、单位、业务关系未证。
  - `Grade` 与显示名星数 137/138 行相等、1 行例外（第 8 行 `妮娜猫(★)` Grade 0）只是 `measured` 记录，未解释为设计还是数据异常。
  - `.chx` 55/55 仅在研究区 `extracted/Pet` 大小写不敏感存在（精确大小写 1/55），`*_die.beff` 27/29 在 `client/Resource/EffectScript`（缺 P011/P012）；未解析模型/特效。
  - 跨表命中（PetMergeList 114/114、PetBuffList 平凡对应）只作交叉核对，不构成外键；该表未接入任何玩法/UI/宠物系统；同批候选 `TitanBreakList.bin`、`Suryundata.bin`（blocked）、`FlagNpcInfo.bin` 等仍未接入；未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。

## 7. 最终验证（measured，2026-12-29）

- 限流解除后 `py Tools/editor_restart.py --action close --reason "LXJ-637 class layout: new FLXJPetListRow USTRUCT for DT_PetList"` 03:59:50 成功（editor closed）；`bash Tools/build_all.sh --skip-level` 03:59:55 → **Result: Succeeded** 04:00:09（module 04:00:08，exit 0）；`Tools\EditorGuard.ps1 -Action restart` 04:00:26 **MCP server is listening on 127.0.0.1:8000**；`Tools\SetupLayout.ps1` 04:00:58 layout applied（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`（04:01:12）：**31 张表导入全部 PASS**，含 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetList rows=138`（前 30 张幂等）；`Content/Data/DT_PetList.uasset` 55989 B 04:01:12 sha256 `45230aff09dd46ba6cfc6297954c9f91ed7742419e69756506f8041a32b22b89`。
- `bash Tools/run_tests.sh`（04:01:40）：**completed=85 failed=0 / ALL TESTS PASSED**；`tests.log` 中 `LingXuJie.PetList.Table` 与 `.Reader` 均 `Result={Success}`，`Assertion failed` 0、`Result={Fail}` 0。
- `bash Tools/log_scan.sh`（04:01:46）：**RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)**。
- 门禁（提交前）：`py Tools/authoritative_tables.py --check` PASS（`PetList : 138 rows, ...`、`pet_list_rows=138`，PASS 行 `files=110 decoded=75 blocked=35`）；`bash Tools/audit_tooling.sh` RESULT: clean；`py Tools/audit_data.py` outputs 115/115 hashes match + skill doc matches FIXED_PAYLOAD_17；`py Tools/harvest_skill.py --check` class register is up to date；`py Tools/retro.py check` RESULT: OK（lessons 177: enforced=57, documented=120, debt=0）；`py Tools/preflight.py` PREFLIGHT: ready。
