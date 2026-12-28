# LXJ-630 报告：QuestRegen.bin → DT_QuestRegen（第二十四张权威表）

> 状态：工作提交见 `git log`（LXJ-630），NEXT-SESSION 新节由 handoff 写入。
> 结论：`client/Resource/QuestScript/QuestRegen.bin`（16 个 `$REGENTYPE` 区块 × 8 行 = 128 行）已解码冻结为 `Assets/Data/QuestRegen.csv` + `quest_regen_schema.json`，导入官方 `UDataTable` `/Game/Data/DT_QuestRegen`（`FLXJQuestRegenRow : FTableRowBase`），新增只读 C++ 访问 `LXJQuestRegens::All()` / `FindByRegentype(int32)` 与 2 条自动化测试。**没有找到消费方源码**，五条指令的运行时含义未证，只登记 `not_interpreted`、不接玩法。

## 1. 源与解码（measured）

| 项 | 值 |
| --- | --- |
| 源文件 | `client/Resource/QuestScript/QuestRegen.bin`（研究区只读） |
| 容器 | CMHFile，version base `20040308`，mode `simple`，源 2075 B → 解码 2061 B |
| 源 sha256 | `f5f11d46b47298c7307521e4257f7199d119ad0eff0feceeaf980b7091d59365` |
| 解码 sha256 | `fef7da8448ada8a23e379780bdeee133938022c1a841031d42d39cbf6eba8bea` |
| 编码 | UTF-8（纯 ASCII；重编码逐字节相等） |
| 行/分隔 | 128 行；16 个区块 × 8 行；tab 分隔（空 tab token 按实测剥除，指令行以 tab 开头）；无表头 |
| 行尾 | CRLF × 127，无尾换行 |

块格式（每个 `$REGENTYPE` 区块 8 行）：

```
$REGENTYPE<TAB><n>
{
<TAB>#CONDITION ...
<TAB>#MONSTER ...
<TAB>#RADIUS ...
<TAB>#ONEPOS ...
<TAB>#POSITION ...
}
```

## 2. 列（字面命名，含义 `not_interpreted`）

| 列 | 类型 | 证据（measured） |
| --- | --- | --- |
| `Regentype` | int32 | 1..16（行名 = 十进制 `Regentype`；区块头 `$REGENTYPE<TAB><n>` 的 `<n>`） |
| `Condition` | int32 | `#CONDITION` 指令第 1 个值，16 块恒 1 |
| `MonsterArg` | int32 | `#MONSTER` 指令第 1 个值，16 块恒 1 |
| `MonsterId` | int32 | `#MONSTER` 指令第 2 个值；16 值序列 `163,162,164,165,179,180,179,180,399,399,399,400,400,400,400,400`（8 个不同） |
| `Radius` | int32 | `#RADIUS` 指令第 1 个值；1-8 块 10、9-16 块 5 |
| `OnePosX` | FString | `#ONEPOS` 指令第 1 个值，两位小数字面量 |
| `OnePosY` | FString | `#ONEPOS` 指令第 2 个值，两位小数字面量（X/Y 共 10 个不同对） |
| `PosType` | int32 | `#POSITION` 指令第 1 个值，16 块恒 0 |
| `PosX` | FString | `#POSITION` 指令第 2 个值，16 块恒 `12499.63` |
| `PosY` | FString | `#POSITION` 指令第 3 个值，16 块恒 `5933.75` |
| `PosTail` | int32 | `#POSITION` 指令第 4 个值，16 块恒 10 |

CSV：`Assets/Data/QuestRegen.csv`（953 B，`Name,Regentype,Condition,MonsterArg,MonsterId,Radius,OnePosX,OnePosY,PosType,PosX,PosY,PosTail`，行名=十进制 `Regentype`，sha256 `f8e69cf4cb963d1a1a7b557cdde0c222dde5d68359ab7cbbd85fa01775f1b74d`）。
Schema：`Assets/Data/quest_regen_schema.json`（10132 B，sha256 `33bd3e76ccd583f50b05bc53b1e0c7148e409a1eed8453d1bdb2798c4905b637`；11 列证据 + 16 行明细 + 块格式 + `not_interpreted` + 交叉引用 + provenance）。
Manifest：`Assets/Data/authoritative_manifest.json` 新增 `quest_regen` 段（39139 B，sha256 `d39a49f26916b03ebd29ad99b9c6431cc816e94f34750b06c03b0e3296110117`）。

## 3. 交叉引用（measured）

- `MonsterId` 16 个引用：8 个不同 id `162,163,164,165,179,180,399,400`，**16/16** 命中 `MonsterList.bin`（`Assets/Data/Monster.csv`，659 行）。
- 扫描 `client` + `.scratch/lunaref_utf8`：5141 文件、674031328 B，`QuestRegen`/`QuestRegen.bin`/`REGENTYPE`/`ONEPOS` **0 命中**（无消费方源码）。
- 结论：没有读取本表的反编译源码/文档；五条指令与 token 的运行时含义、单位、坐标/半径语义均未证。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_QuestRegen`（官方 `UDataTable`，16 行；行结构 `FLXJQuestRegenRow : public FTableRowBase`，11 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")` 字段：`int32 Regentype/Condition/MonsterArg/MonsterId/Radius`、`FString OnePosX/OnePosY`、`int32 PosType`、`FString PosX/PosY`、`int32 PosTail`，见 `Source/LingXuJie/LXJQuestRegenTable.h`；`Name` 为行名 = 十进制 `Regentype`）。
- C++：`Source/LingXuJie/LXJQuestRegen.h/.cpp` 只读访问 `LXJQuestRegens::All()`（按 `Regentype` 升序 16 条）/`FindByRegentype(int32)`；懒加载 `/Game/Data/DT_QuestRegen.DT_QuestRegen`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`）。**没有改任何玩法**。
- 测试：`LingXuJie.QuestRegen.Table` 与 `LingXuJie.QuestRegen.Reader` 两条（16 锚点行逐字段；行名=十进制 `Regentype`、互异/范围、MonsterId 8 个不同、OnePos 10 对、Radius 10×8 + 5×8、Condition/MonsterArg/PosType/PosX/PosY/PosTail 常量、16/16 MonsterId 命中 `DT_Monster`；`All()` 16 条 + 排序 + 查找命中/未命中 0/17/-1）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# QuestRegen : 16 rows, Regentype 1..16, MonsterId 8 distinct, monster refs 16/16, Radius {5, 10}, OnePos pairs 10 distinct
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4 quest_regen_rows=16
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_QuestRegen rows=16
bash Tools/run_tests.sh
# completed=71 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差/流程记录：无测试失败/锚点错误；关编辑器前按 L174 等到限流解锁（00:30:36 查状态为 3 条 close：23:58:50 / 00:09:00 / 00:20:59 → 00:58:59 查为 2 条，最早一条已滑出）→ 00:59:00 `py Tools/editor_restart.py --action close --reason "LXJ-630 class layout: new FLXJQuestRegenRow USTRUCT for DT_QuestRegen"` 关闭成功并记入重启表 → 00:59:22 `bash Tools/build_all.sh --skip-level` `Result: Succeeded`（00:59:09 起编，exit 0，2/2 关卡跳过）→ 00:59:43 `EditorGuard.ps1 -Action restart` `MCP server is listening on 127.0.0.1:8000` → `SetupLayout.ps1` `layout applied` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 二十四张表全部 `AUTHORITATIVE_TABLE_IMPORT: PASS`（`DT_QuestRegen rows=16`，`Content/Data/DT_QuestRegen.uasset` 8471 B，01:00:28）→ `bash Tools/run_tests.sh` 01:00:54 `completed=71 failed=0 / ALL TESTS PASSED`（`Saved/Logs/tests.log` 中 `LingXuJie.QuestRegen.Table` / `.Reader` 均 `Result={Success}`，`Assertion failed|Result={Fail}` 0 行）→ `bash Tools/log_scan.sh` 01:01:02 `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（exit 0）→ `GuildLevel` 与 `QuestRegen` 两行 + `AUTHORITATIVE_TABLES: PASS ... guild_level_rows=4 quest_regen_rows=16` 实测一致 → `py Tools/preflight.py` `PREFLIGHT: ready`。
- 盲区：① `QuestRegen.bin` 无消费方源码/文档，五条指令与 token 的运行时含义/单位未证（`not_interpreted`）；② `OnePosX`/`OnePosY`/`PosX`/`PosY` 按源字面两位小数字符串冻结，未做浮点/单位/坐标系换算；③ 空 tab token 的位置按源实测（`#RADIUS` 后、`#ONEPOS` 内、`#POSITION` 末值前），不把它当语义；④ 该表未接入任何玩法/刷新/地图逻辑（未改数值/HUD/关卡）；⑤ 未重烤 Shipping、未跑 PIE（无视觉改动）；⑥ 不承诺法律零风险。
