# LXJ-629 报告：GuildLevel.bin → DT_GuildLevel（第二十三张权威表）

> 状态：工作提交见 `git log`（LXJ-629），NEXT-SESSION 新节由 handoff 写入。
> 结论：`client/Resource/GuildLevel.bin`（4 行裸十进制整数）已解码冻结为 `Assets/Data/GuildLevel.csv` + `guild_level_schema.json`，导入官方 `UDataTable` `/Game/Data/DT_GuildLevel`（`FLXJGuildLevelRow : FTableRowBase`），新增只读 C++ 访问 `LXJGuildLevels::All()` / `FindByEntryId(int32)` 与 2 条自动化测试。**没有找到消费方源码**，4 个整数的运行时含义未证，只登记 `not_interpreted`、不接玩法。

## 1. 源与解码（measured）

| 项 | 值 |
| --- | --- |
| 源文件 | `client/Resource/GuildLevel.bin`（研究区只读） |
| 容器 | CMHFile，version base `20040308`，mode `simple`，源 45 B → 解码 31 B |
| 源 sha256 | `b88fc3af86e32a96135a7efefd15920a5674c623eb262f7257f6030500fac6b3` |
| 解码 sha256 | `20b2415432aad060ee821fdedd51968fcf10482b0fed7a7ea89df73172bccac5` |
| 解码文本 | `100000\r\n300000\r\n500000\r\n1000000`（head_hex `3130303030300d0a3330303030300d0a3530303030300d0a31303030303030`） |
| 编码 | UTF-8（纯 ASCII；CP949/GBK 也可解，取 UTF-8，重编码逐字节相等） |
| 行/分隔 | 4 行；每行 1 个裸十进制整数，**无空格/制表符分隔** |
| 行尾 | CRLF × 3，无尾换行，无表头/空行/注释 |

## 2. 列（字面命名，含义 `not_interpreted`）

| 列 | 类型 | 证据（measured） |
| --- | --- | --- |
| `EntryId` | int32 | 1..4（**1-based 行号**，源无 id 列），4 个互异 |
| `Value` | int32 | `100000` / `300000` / `500000` / `1000000`（4 个互异，严格升序） |

CSV：`Assets/Data/GuildLevel.csv`（64 B，`Name,EntryId,Value`，行名=十进制 `EntryId`，sha256 `137abece0c536d6227845b10ab2e52fab14124022c7565755c6f0903655b759a`）。
Schema：`Assets/Data/guild_level_schema.json`（3610 B，sha256 `65d1a397e7a3c64be3f6f76632497454541d2dedc78147d543b18b1652cca221`；2 列证据 + 4 行明细 + `not_interpreted` + 交叉引用 + provenance）。
Manifest：`Assets/Data/authoritative_manifest.json` 新增 `guild_level` 段（37242 B，sha256 `d23102158d9eecef6d3733638e7fa3b27e3b0110ad572f982a8499bbc536b7ab`）。

## 3. 消费方与交叉引用（measured）

- 扫描 `client` + `.scratch/lunaref_utf8`：5141 文件、674031328 B。
- `GuildLevel.bin` **0 命中**（无 `Resource/GuildLevel.bin` 读取方文本）。
- `GuildLevel` 3 命中全在 `GuildLevelUp` UI 对话框：`_Client_LUNA_interface_cScriptManager.cpp.txt`（`CGuildLevelUpDialog`、`$GUILDLEVELUPDLG`）、`_Client_LUNA_interface_cWindowManager.cpp.txt`（`CreateGuildLevelupDlg()` 读 `Data/Interface/Windows/GuildLevelUp.bin`）、`_Client_LUNA_interface_cWindowManager.h.txt`（声明）——**不是 `Resource/GuildLevel.bin` 的消费方**。
- 结论：没有读取本表的反编译源码/文档；4 个整数是否公会等级门槛、单位均未证。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_GuildLevel`（官方 `UDataTable`，4 行；行结构 `FLXJGuildLevelRow : public FTableRowBase`，`int32 EntryId`、`int32 Value`，见 `Source/LingXuJie/LXJGuildLevelTable.h`；`Name` 为行名 = 十进制 `EntryId`）。
- C++：`Source/LingXuJie/LXJGuildLevel.h/.cpp` 只读访问 `LXJGuildLevels::All()`（按 `EntryId` 升序 4 条）/`FindByEntryId(int32)`；懒加载 `/Game/Data/DT_GuildLevel.DT_GuildLevel`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`）。**没有改任何玩法**。
- 测试：`LingXuJie.GuildLevel.Table` 与 `LingXuJie.GuildLevel.Reader` 两条（4 锚点行逐字段；行名=EntryId、互异/范围/严格升序；`All()` 4 条 + 排序 + 查找命中/未命中 0/5/-1）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# GuildLevel : 4 rows, EntryId 1..4, Value 100000..1000000 (4 distinct, ascending True)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_GuildLevel rows=4
bash Tools/run_tests.sh
# completed=69 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：无测试失败/锚点错误；首轮 `editor_restart --action close` 在 00:15:19 仍处限流（3 条 close：23:20:47 / 23:58:50 / 00:09:00，按最早一条滑出），按卡等到 00:20:55 关闭成功 → 00:21:15 `build_all.sh --skip-level` `Result: Succeeded` → 00:21:35 MCP listening → `SetupLayout` `layout applied` → 00:22:20 `uepy.sh` 二十三张表全部 `AUTHORITATIVE_TABLE_IMPORT: PASS`（`DT_GuildLevel rows=4`，`Content/Data/DT_GuildLevel.uasset` 2580 B）→ 00:22:46 `run_tests.sh` `completed=69 failed=0 / ALL TESTS PASSED`（`Saved/Logs/tests.log` 中 `LingXuJie.GuildLevel.Table` / `.Reader` 均 `Result={Success}`，`Assertion failed|Result={Fail}` 0 行）→ `log_scan.sh` `RESULT: 0 problem(s) worth reading`（hard 0, new errors 0, new warnings 0）。
- 盲区：① `GuildLevel.bin` 无消费方源码/文档，4 个整数含义/单位未证（`not_interpreted`）；② `GuildLevel` 3 命中只是 `GuildLevelUp` UI 对话框，不能当作本表读取证据；③ `EntryId` 是 1-based 行号不是源字段；④ 未接入玩法/UI/公会系统，未改原型数值/HUD/关卡；⑤ 未重烤 Shipping、未跑 PIE（无视觉改动）；⑥ 不承诺法律零风险。
