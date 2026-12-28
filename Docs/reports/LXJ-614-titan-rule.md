# LXJ-614 报告：TitanRule.bin → DT_TitanRule

> 状态：完成；工作提交 `LXJ-614: import TitanRule.bin as DT_TitanRule`（提交号见提交记录）。
> 一句话：把固定 CN2025 客户端的 14 条 `#NAME<TAB>整数` 泰坦规则冻结成 CSV + schema + 官方 `UDataTable` `/Game/Data/DT_TitanRule`，并加只读 C++ 读取器与 2 条自动化测试；规则含义/单位未解释、不接玩法。

## 1. 来源与证据

| 项 | 值 |
| --- | --- |
| 源文件 | `C:\Users\tk\Desktop\moxiang-study\client\Resource\TitanRule.bin`（只读） |
| 容器 | CMHFile base `20040308`，simple，源 501 B，解码 487 B |
| 源 sha256 | `c07e4e2ee73f7bea4fdf66ccbceda1898556a16336afd954da0aa349c498bad5` |
| 解码 sha256 | `6ca6d10b6ee316d87f3c4e0c1b32edd6fc55e24d7e673b9a43f4492fad29a9cc` |
| 编码 / 形状 | 严格 UTF-8，14 行，每行 2 个 `\t` 字段：`#UPPER_SNAKE` + 十进制整数 |
| 规则名 | 14 个、互不重复、全部 `#` 前缀大写/下划线；源顺序见下表 |
| 值 | 14 个值、11 个不同、范围 5..600000 |
| 消费方证据 | `lunaref_utf8` 116 文件 grep 4 个 `TITAN_*` 键名 + `TitanRule` = 0 命中；client 目录（除 Resource/.scratch 等 2091 文件）二进制扫描同 6 个键名/文件名 = 0 命中 → **无消费方源码证据**，语义只按名字面自述记录 |

原始探测：`Saved/AgentScratch/lxj614_probe.py` → `Saved/AgentScratch/lxj614_probe.txt`（14 行全文 + 统计）。
候选调研：`Saved/AgentScratch/lxj614_survey.py` → `Saved/AgentScratch/lxj614_survey.txt`（68 张未接入已解码表形状）。

## 2. 全部 14 行（客户端原值）

| 行名（去掉 `#`） | RuleName（原样） | Value |
| --- | --- | ---: |
| TITAN_RECALL_VALID_TIME_ZEROFUEL | `#TITAN_RECALL_VALID_TIME_ZEROFUEL` | 300000 |
| TITAN_RECALL_VALID_TIME_SEAL | `#TITAN_RECALL_VALID_TIME_SEAL` | 30000 |
| TITAN_RECALL_VALID_TIME_GENERAL | `#TITAN_RECALL_VALID_TIME_GENERAL` | 600000 |
| TITAN_VAMP_VALID_TIME | `#TITAN_VAMP_VALID_TIME` | 30000 |
| TITAN_FUELRATE_FOR_VAMP | `#TITAN_FUELRATE_FOR_VAMP` | 5 |
| MASTER_LIFERATE_FROM_TITANVAMP | `#MASTER_LIFERATE_FROM_TITANVAMP` | 50 |
| FUEL_CONVERTRATE_FROM_TITANVAMP | `#FUEL_CONVERTRATE_FROM_TITANVAMP` | 50 |
| MASTER_LIFERATE_ALLOWFOR_TITANVAMP | `#MASTER_LIFERATE_ALLOWFOR_TITANVAMP` | 80 |
| MASTER_LIFERATE_FOR_TITANCALL | `#MASTER_LIFERATE_FOR_TITANCALL` | 10 |
| TITAN_DAMAGE_SHARERATE | `#TITAN_DAMAGE_SHARERATE` | 90 |
| PROB_DECREASE_ENDURANCE | `#PROB_DECREASE_ENDURANCE` | 10 |
| PROB_DECREASE_ARMOR_ENDURANCE_ATK | `#PROB_DECREASE_ARMOR_ENDURANCE_ATK` | 20 |
| PROB_DECREASE_ARMOR_ENDURANCE_DEF | `#PROB_DECREASE_ARMOR_ENDURANCE_DEF` | 60 |
| TITAN_MAINTAIN_TIME | `#TITAN_MAINTAIN_TIME` | 45000 |

## 3. 冻结产物

- `Assets/Data/TitanRule.csv`：`Name,RuleName,Value`，行名 = 去掉 `#` 的规则名；14 行，898 B，sha256 `a0d2b0e0…1e08381d`。
- `Assets/Data/titan_rule_schema.json`：`fields`（RuleName/Value 证据级 `measured` + 未解释声明）、`rule_names`（源顺序）、`rule_rows`（14 行明细）、`value_total=14 / value_distinct=11 / value_min=5 / value_max=600000`、`not_interpreted`、`provenance`（source/decoded sha256、version_base 20040308、encoding utf-8）。3866 B，sha256 `9548791f…fab751f7`。
- `Assets/Data/authoritative_manifest.json`：`titan_rule` 段 + scope 更新。
- `Content/Data/DT_TitanRule.uasset`：官方 `UDataTable`，行类型 `FLXJTitanRuleRow`（见 `Source/LingXuJie/LXJTitanRuleTable.h`：`FString RuleName` + `int32 Value`），由 `bash Tools/uepy.sh Tools/authoritative_tables.py`（`FillDataTableFromCSVFile`）导入。

## 4. C++ 与测试

- `Source/LingXuJie/LXJTitanRuleTable.h`：`FLXJTitanRuleRow : public FTableRowBase`。
- `Source/LingXuJie/LXJTitanRule.h/.cpp`：`FLXJTitanRuleDef{RuleName, Value}`；`LXJTitanRule::All()`（14 条按规则名升序，静态缓存）；`LXJTitanRule::FindRule(const FString&)`（`#` 可省、忽略大小写、Trim）；`LXJTitanRule::GetValue(const FString&, int32 Default)`；懒加载 `/Game/Data/DT_TitanRule.DT_TitanRule` 弱缓存，缺表只记一次 `LogTemp Error`，不崩、不造数值。**没有任何玩法读取它**。
- `Source/LingXuJie/Private/Tests/LXJTitanRuleTests.cpp`：
  - `LingXuJie.TitanRule.Table`：表加载、行数 14、14 个锚点行逐字段（RuleName 原样含 `#`，Value 逐值）、每行行名 = RuleName 去掉 `#`、14 个不同规则名。
  - `LingXuJie.TitanRule.Reader`：`All().Num()==14`、首 `#FUEL_CONVERTRATE_FROM_TITANVAMP`/50、末 `#TITAN_VAMP_VALID_TIME`/30000、`FindRule` 带 `#`/不带 `#`/小写命中同一行、`TITAN_MAINTAIN_TIME=45000`、`PROB_DECREASE_ARMOR_ENDURANCE_ATK=20`、`GetValue("TITAN_DAMAGE_SHARERATE",0)=90`、未知规则返回默认值 `-7`、未知/空规则 `nullptr`。

## 5. 验收记录（2026-12-28 17:06 实测）

```
py Tools/authoritative_tables.py --check
# TitanRule : 14 rows, RuleName FUEL_CONVERTRATE_FROM_TITANVAMP..TITAN_VAMP_VALID_TIME, Value 5..600000
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanRule rows=14   （其余 7 张表同 PASS）

bash Tools/run_tests.sh
# completed=39 failed=0  /  ALL TESTS PASSED
# 新增：LingXuJie.TitanRule.Table Result={Success}；LingXuJie.TitanRule.Reader Result={Success}
```

- 编译：`py Tools/editor_restart.py --action close --reason "LXJ-614 class layout: new FLXJTitanRuleRow USTRUCT for DT_TitanRule"` → `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（exit 0）→ `Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`（editor pid 18340，MCP True）。
- 门禁与提交记录见 `Docs/NEXT-SESSION.md` 第 655 节与提交信息。

## 6. 覆盖与盲区

- 覆盖：`TitanRule.bin` 解码、14 行名称/值逐字节冻结（sha256）、名字集合精确断言、值域/去重/整数解析断言、CSV/schema/manifest 与源重算一致、`DT_TitanRule` 行数 + 5 个导入锚点行 + 测试 14 锚点行逐字段、C++ 读取器与查找规范化可测。
- 盲区：① 规则名只是字面 `#UPPER_SNAKE` 自描述（`TITAN_RECALL_VALID_TIME_*`、`TITAN_VAMP_VALID_TIME`、`TITAN_FUELRATE_FOR_VAMP`、`MASTER_LIFERATE_*`、`FUEL_CONVERTRATE_FROM_TITANVAMP`、`TITAN_DAMAGE_SHARERATE`、`PROB_DECREASE_ENDURANCE`/`_ARMOR_ENDURANCE_ATK/DEF`、`TITAN_MAINTAIN_TIME`），无消费方源码，单位（毫秒？百分比？概率？）与玩法含义未证；② 不接任何玩法（原型泰坦/召唤/吸血/耐久/护甲系统不存在，未改数值/HUD/关卡）；③ 同批候选 `SkillOptionList.bin`、`Jobskill.bin`、`skillTree.bin`、`SkillAreaList.bin`、`Item_RareOptionInfo.bin`、`DealCashItem_N.bin` 等仍未接入；④ 未重烤 Shipping、未跑 PIE 截图（本卡无视觉改动）。
