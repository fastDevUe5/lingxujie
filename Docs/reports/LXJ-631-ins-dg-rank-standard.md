# LXJ-631 报告：InsDGRankStandard.bin → DT_InsDGRankStandard（第二十五张权威表）

> 状态：工作提交见 `git log`（LXJ-631），NEXT-SESSION 新节由 handoff 写入。
> 结论：`client/Resource/InsDungeonScript/InsDGRankStandard.bin`（9 行 × 9 个 tab 分隔整数）已解码冻结为 `Assets/Data/InsDGRankStandard.csv` + `ins_dg_rank_standard_schema.json`，导入官方 `UDataTable` `/Game/Data/DT_InsDGRankStandard`（`FLXJInsDGRankStandardRow : FTableRowBase`），新增只读 C++ 访问 `LXJInsDGRankStandards::All()` / `FindByEntryId(int32)` 与 2 条自动化测试。**没有找到消费方源码**，8 个 Value 列的运行时含义未证，只登记 `not_interpreted`、不接玩法。

## 1. 源与解码（measured）

| 项 | 值 |
| --- | --- |
| 源文件 | `client/Resource/InsDungeonScript/InsDGRankStandard.bin`（研究区只读） |
| 容器 | CMHFile，version base `20040308`，mode `simple`，源 437 B → 解码 423 B |
| 源 sha256 | `a4d856da07c88e14064d318267b5984f362f84a0d07d72e4f83d1a1da3ef1de7` |
| 解码 sha256 | `4d5ec6e866ff049d841e82bf716b1666a75a6bbb92f52a875c4d5f374804318d` |
| 编码 | UTF-8（纯 ASCII；重编码逐字节相等） |
| 行/分隔 | 9 行 × 9 个 tab 分隔规范整数；无表头、无空行 |
| 行尾 | CRLF × 8，无尾换行 |

首行解码内容（字面）：`1\t720000\t780000\t900000\t1000000\t100\t90\t80\t60\r\n`。

## 2. 列（字面命名，含义 `not_interpreted`）与 9 行值

| 列 | 类型 | 范围（measured） | 每行关系 |
| --- | --- | --- | --- |
| `EntryId` | int32 | 1..9 连续（行名 = 十进制 `EntryId`） | — |
| `Value1` | int32 | 720000..2400000（5 个不同） | 每行 V1<V2<V3<V4 |
| `Value2` | int32 | 780000..2800000（5 个不同） | 同上 |
| `Value3` | int32 | 900000..3200000（5 个不同） | 同上 |
| `Value4` | int32 | 1000000..3500000（5 个不同） | 每行最大 |
| `Value5` | int32 | 100..900（5 个不同） | 每行 V5>V6>V7>V8 |
| `Value6` | int32 | 90..650（5 个不同） | 同上 |
| `Value7` | int32 | 80..600（5 个不同） | 同上 |
| `Value8` | int32 | 60..500（5 个不同） | 每行最小 |

9 行（`EntryId`: `Value1..Value8`）：

| EntryId | Value1 | Value2 | Value3 | Value4 | Value5 | Value6 | Value7 | Value8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 720000 | 780000 | 900000 | 1000000 | 100 | 90 | 80 | 60 |
| 2 | 780000 | 900000 | 1140000 | 1300000 | 120 | 105 | 90 | 65 |
| 3 | 1860000 | 1890000 | 1980000 | 2100000 | 270 | 245 | 220 | 190 |
| 4 | 2100000 | 2220000 | 2520000 | 2700000 | 230 | 210 | 185 | 150 |
| 5 | 2400000 | 2800000 | 3200000 | 3500000 | 900 | 650 | 600 | 500 |
| 6 | 720000 | 780000 | 900000 | 1000000 | 100 | 90 | 80 | 60 |
| 7 | 720000 | 780000 | 900000 | 1000000 | 100 | 90 | 80 | 60 |
| 8 | 720000 | 780000 | 900000 | 1000000 | 100 | 90 | 80 | 60 |
| 9 | 720000 | 780000 | 900000 | 1000000 | 100 | 90 | 80 | 60 |

结构自洽（`measured`）：每列 5 个互异值；值行去重后 5 种（第 1/6/7/8/9 行同值，仅 EntryId 不同；第 2/3/4/5 行各自独立）。

CSV：`Assets/Data/InsDGRankStandard.csv`（503 B，`Name,EntryId,Value1,Value2,Value3,Value4,Value5,Value6,Value7,Value8`，行名=十进制 `EntryId` 后紧跟同值 `EntryId` 字段列，再 `Value1..Value8`；sha256 `c801368fead26501ce58aa5727b5255e77512f7d11c1fa436411033731230b9a`）。
Schema：`Assets/Data/ins_dg_rank_standard_schema.json`（7499 B，sha256 `d02a9f298bcbda5dbaabd285c06625933434a52f29146a73c9ec7c669d95b019`；9 列证据 + 9 行明细 + `not_interpreted` + 交叉引用 + provenance）。
Manifest：`Assets/Data/authoritative_manifest.json` 新增 `ins_dg_rank` 段（40781 B，sha256 `8cc407c47bb3322f281f60789ce66b5259b9135d2eef4ff159a5c24dc29eda65`）。

## 3. 交叉引用（measured）

- 扫描 `client` + `.scratch/lunaref_utf8`：5141 文件、674031328 B，`InsDGRankStandard` / `InsDGRank` / `RankStandard` / `RankStd` / `RankInfo` **0 命中**（无消费方源码）；`RankDlg` 2 命中是 `cWindowManager.cpp`/`.h` 的 `GuildRankDialog`、`CGuildWarehouseRankDialog` 条目，不是本表消费方。
- 同目录 6 个文件：本表 + 5 张 companion 表（`InsDGClearRequital` / `InsDGMission` / `InsDGMissionString` / `InsDG_EntranceCondition` / `InsDungeonInfo`）在 version base 15042016 下 blocked（未知密钥），未解析、未使用。
- `1000000` 与 `GuildLevel.bin` 第 4 行数值相同：纯数值巧合，不构成关联证据。
- 结论：没有读取本表的反编译源码/文档；`Value1..Value8` 的运行时含义（分数阈值/名次/奖励/百分比/时限均属 `hypothesis`）、单位与消费方未证；第 6-9 行为何与第 1 行同值未证。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_InsDGRankStandard`（官方 `UDataTable`，9 行；行结构 `FLXJInsDGRankStandardRow : public FTableRowBase`，9 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")` int32 字段：`EntryId`、`Value1`..`Value8`，见 `Source/LingXuJie/LXJInsDGRankStandardTable.h`；`Name` 为行名 = 十进制 `EntryId`）。
- C++：`Source/LingXuJie/LXJInsDGRankStandard.h/.cpp` 只读访问 `LXJInsDGRankStandards::All()`（按 `EntryId` 升序 9 条）/`FindByEntryId(int32)`；懒加载 `/Game/Data/DT_InsDGRankStandard.DT_InsDGRankStandard`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`）。**没有改任何玩法**。
- 测试：`LingXuJie.InsDGRankStandard.Table` 与 `LingXuJie.InsDGRankStandard.Reader` 两条（9 行全锚点逐字段；行名=十进制 `EntryId`；EntryId 9 个互异 1..9；每行 V1<V2<V3<V4 与 V5>V6>V7>V8；仅 5 种值行、第 1/6/7/8/9 行同值；9/10/0 不存在；`All()` 9 条 + 排序 + 查找命中/未命中 0/10/-1）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# InsDGRankStandard : 9 rows, EntryId 1..9, Value 60..3500000, distinct rows 5, rows equal to row1 1/6/7/8/9
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4 quest_regen_rows=16 ins_dg_rank_rows=9
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_InsDGRankStandard rows=9
bash Tools/run_tests.sh
# completed=73 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差/流程记录：**首轮测试返工 1 次**。第一次 `render_ins_dg_rank_csv` 只写了 8 个 Value + 首列 EntryId（共 9 字段），把行结构的 `EntryId` 字段列漏掉，DataTable 导入静默左移：`DT_InsDGRankStandard` 里 `EntryId` = 720000、`Value1` = 780000、…、`Value8` = 0（首轮 `run_tests.sh` `completed=73 failed=2`，`LingXuJie.InsDGRankStandard.Table/.Reader` 全部锚点报错，错误行 Evidence 指向 `LXJInsDGRankStandardTests.cpp` 第 59-67/159-176 行）；修复：CSV 数据行改为 `[十进制 EntryId, EntryId, Value1..Value8]`（行名 + 9 字段），重写 CSV/schema/manifest → `--check` PASS → `uepy.sh` 重导 25 表 PASS → `run_tests.sh` `completed=73 failed=0 / ALL TESTS PASSED`（`DT_InsDGRankStandard.uasset` 4996 B，01:11:35 重导；`LingXuJie.InsDGRankStandard.Table` / `.Reader` 均 `Result={Success}`，`Assertion failed|Result={Fail}` 0 行）；已加教训 L175（CSV 数据行必须 = 行名列 + 全部行结构字段列）。
- 构建链：01:09:13 查 `editor_restart.py --status` 2 条 close（00:09:00 滑出）→ 01:09:15 `--action close --reason "LXJ-631 class layout: new FLXJInsDGRankStandardRow USTRUCT for DT_InsDGRankStandard"` 成功 → `bash Tools/build_all.sh --skip-level` 01:09:35 `Result: Succeeded`（exit 0，关卡跳过）→ `EditorGuard.ps1 -Action restart` 01:09:55 `MCP server is listening on 127.0.0.1:8000` → `SetupLayout.ps1` `layout applied` → `uepy.sh` 25 表 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含 `DT_InsDGRankStandard rows=9`）→ `run_tests.sh` 73/0（重导后 01:12:02 `ALL TESTS PASSED`）→ `log_scan.sh` 01:12:09 `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 盲区：① `InsDGRankStandard.bin` 无消费方源码/文档（5141 文件扫描 0 命中），`Value1..Value8` 的运行时含义/单位未证（`not_interpreted`）；② 第 6-9 行为何与第 1 行同值未证；③ 同目录 5 张 companion 表 blocked 未解析；④ `1000000` 与 GuildLevel 第 4 行相同只是数值巧合；⑤ 该表未接入任何玩法/副本/排名/奖励逻辑（未改数值/HUD/关卡）；⑥ 未重烤 Shipping、未跑 PIE（无视觉改动）；⑦ 不承诺法律零风险。
