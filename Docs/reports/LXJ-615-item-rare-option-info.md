# LXJ-615 报告：Item_RareOptionInfo.bin → DT_ItemRareOptionInfo

> 状态：完成；工作提交 `4a307d0`，NEXT-SESSION 第 657 节。
> 一句话：把固定 CN2025 客户端的 14 个 `#KIND` 稀有属性矩阵（19 组 Min/Max 整数）冻结成 CSV + schema + 官方 `UDataTable` `/Game/Data/DT_ItemRareOptionInfo`，并加只读 C++ 读取器与 2 条自动化测试；属性含义/单位未解释、不接玩法。

## 1. 来源与证据

| 项 | 值 |
| --- | --- |
| 源文件 | `C:\Users\tk\Desktop\moxiang-study\client\Resource\Item_RareOptionInfo.bin`（只读） |
| 容器 | CMHFile base `20150413`，AES-256-ECB 零密钥，源 1,822 B，解码 1,799 B |
| 源 sha256 | `03739d51ad6bcbbb8e6cf1bceaa10d8efdd3fa2ba8669bf2824514d176c3310b` |
| 解码 sha256 | `1ba8b214ec0198c521203b986192bc9aef80533eebeabf54ba6cfa2d65f9f09c` |
| 编码 / 形状 | 严格 UTF-8，18 行 = 1 行表头（39 个 tab token）+ 3 行 `@` 分组 + 14 行 `#KIND`（每行 39 字段 = `#KIND` + 38 个整数） |
| 表头 token | `@KIND` + 19 组（`Min`, 统计名）：`GENGOL(Max)`、`MINCHUB`、`CHERYUK`、`SIMMEK`、`LIFE`、`NAERYUK`、`SHIELD`、`PHYATT`、`PHYDEF`、`FIRE_AT`、`EARTH_AT`、`IRON_AT`、`WATER_AT`、`TREE_AT`、`FIRE_DF`、`EATRH_DF`（原样拼写）、`IRON_DF`、`WATER_DF`、`TREE_DF` |
| 分组 | `@WEAPONS` 6 行（GUM..AMGI）、`@PROTECTOR` 3 行（DRESS/HAT/SHOES）、`@ACCESSARY` 5 行（RING..BELT） |
| kind | 14 个、互不重复，源顺序 `#GUM #GWUN #DOW #CHANG #GOONG #AMGI #DRESS #HAT #SHOES #RING #CAPE #NECKLACE #ARMLET #BELT` |
| 值 | 532 个整数，26 个不同，范围 `0..7500`；列对 = (Min 列, Max 列)，值列 `2j`/`2j+1` 对应第 j 个统计 |
| 消费方证据 | `lunaref_utf8`（116 文件）、`Docs`、`Reports`、源码搜 `RareOption`/`Item_RareOption`/`GENGOL`/`MINCHUB` 0 命中 → 无消费方源码证据，属性含义/单位只按字面记录 |

原始探测：`Saved/AgentScratch/lxj615_probe.py` → `Saved/AgentScratch/lxj615_probe.txt`（18 行全文 + 统计）。
逐行解析：`Saved/AgentScratch/lxj615_structure.py` → `Saved/AgentScratch/lxj615_structure.txt`（39 列表头 token、14 个 kind、532 个值为整数）。

## 2. 全部 14 行（客户端原值，非零项；未列出的 19 对均为 0）

| 行名 | 分组 | 非零属性对（Min, Max） |
| --- | --- | --- |
| GUM / GWUN / DOW / CHANG / GOONG | @WEAPONS | LIFE(50,375) NAERYUK(25,188) SHIELD(60,450) PHYATT(10,150) |
| AMGI | @WEAPONS | 同上 + FIRE_AT/EARTH_AT/IRON_AT/WATER_AT/TREE_AT 各 (15,225) |
| DRESS / HAT / SHOES | @PROTECTOR | LIFE(100,2500) NAERYUK(50,1250) SHIELD(120,3000) PHYDEF(20,375)；FIRE_DF/EATRH_DF/IRON_DF/WATER_DF/TREE_DF 各 (200,3750) |
| RING / CAPE / NECKLACE / ARMLET | @ACCESSARY | GENGOL/MINCHUB/CHERYUK/SIMMEK 各 (5,75) |
| BELT | @ACCESSARY | GENGOL/MINCHUB/CHERYUK/SIMMEK 各 (2,25)；LIFE(150,6250) NAERYUK(75,3125) SHIELD(180,7500) |

完整 14×38 矩阵见 `Assets/Data/ItemRareOptionInfo.csv`。

## 3. 冻结产物

- `Assets/Data/ItemRareOptionInfo.csv`：表头 `Name,Kind,Section` + 19 组 `<STAT>_Min,<STAT>_Max` 共 41 列；行名 = 去掉 `#` 的 Kind；14 行，2087 B，sha256 `e3361451f46b3bedc2699815d164771ac1d6d304fa0aa71601614b76ce8cbd34`。
- `Assets/Data/item_rare_option_info_schema.json`：`fields`（Kind/Section + 38 列证据级 `measured` + 字面说明）、`header_tokens`、`stat_names`、`sections`、`kind_names`（源顺序）、`value_total=532 / value_distinct=26 / value_min=0 / value_max=7500`、`kind_rows`（14 行 38 值明细）、`not_interpreted`、`provenance`（source/decoded sha256、version_base 20150413、encoding utf-8）。19802 B，sha256 `36ff8749c81ead2af74ff30148ac5d0d14411c3dc57be556cb5816ea3ffb491d`。
- `Assets/Data/authoritative_manifest.json`：新增 `item_rare_option_info` 段 + scope 更新。
- `Content/Data/DT_ItemRareOptionInfo.uasset`：官方 `UDataTable`，行类型 `FLXJItemRareOptionInfoRow`（见 `Source/LingXuJie/LXJItemRareOptionInfoTable.h`：`FString Kind` + `FString Section` + 19×2 个 `int32`，共 40 个 `UPROPERTY`），由 `bash Tools/uepy.sh Tools/authoritative_tables.py`（`FillDataTableFromCSVFile`）导入。

## 4. C++ 与测试

- `Source/LingXuJie/LXJItemRareOptionInfoTable.h`：`FLXJItemRareOptionInfoRow : public FTableRowBase`。
- `Source/LingXuJie/LXJItemRareOptionInfo.h/.cpp`：`FLXJItemRareOptionInfoDef{Kind, Section, TArray<int32> Values(38)}`；`LXJItemRareOptionInfo::StatNames()`（19 个字面 token）、`All()`（14 条按 Kind 升序，首 `#AMGI` 末 `#SHOES`，静态缓存）、`FindKind(const FString&)`（`#` 可省、忽略大小写、Trim）、`FindStat(const FLXJItemRareOptionInfoDef&, const FString&, int32& OutMin, int32& OutMax)`（精确匹配字面 token，保留 `EATRH_DF` 拼写）、`GetMin/GetMax(kind, stat, default)`；懒加载 `/Game/Data/DT_ItemRareOptionInfo.DT_ItemRareOptionInfo` 弱缓存，缺表只记一次 `LogTemp Error`，不崩、不造数值。**没有任何玩法读取它**。
- `Source/LingXuJie/Private/Tests/LXJItemRareOptionInfoTests.cpp`：
  - `LingXuJie.ItemRareOptionInfo.Table`：表加载、行数 14、5 个锚点行（GUM/AMGI/DRESS/RING/BELT）Kind/Section + 38 个整数逐列比对（含客户端原值如 AMGI FIRE_AT 15/225、DRESS EATRH_DF 200/3750、BELT SHIELD 180/7500）、全表行名 = Kind 去掉 `#`、14 个不同 kind、分组行数 6/3/5。
  - `LingXuJie.ItemRareOptionInfo.Reader`：`StatNames().Num()==19`（`GENGOL`、`EATRH_DF`、`TREE_DF`）、`All().Num()==14` 且首 `#AMGI`（@WEAPONS）/末 `#SHOES`（@PROTECTOR）、`Values.Num()==38`、`FindKind("#GUM")`/`FindKind("GUM")`/`FindKind("gum")` 同一行、`FindStat` 对 BELT LIFE=150/6250、SHIELD=180/7500、AMGI FIRE_AT=15/225、GENGOL=0/0、DRESS EATRH_DF=200/3750、`EARTH_DF` 不被接受（保留原拼写）、未知 stat/kind/空为 false/nullptr、`GetMin/GetMax` 命中与默认值 `-7` 回退（`#belt` + `tree_df` → 0）。

## 5. 验收记录（2026-12-28 17:37 实测）

```
py Tools/authoritative_tables.py --check
# ItemRareOptionInfo : 14 rows, kinds GUM..BELT, sections 3, stats 19, values 532 (distinct 26, 0..7500)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemRareOptionInfo rows=14   （其余 8 张表同 PASS）

bash Tools/run_tests.sh
# completed=41 failed=0  /  ALL TESTS PASSED
# 新增：LingXuJie.ItemRareOptionInfo.Table Result={Success}；LingXuJie.ItemRareOptionInfo.Reader Result={Success}
```

- 编译：`py Tools/editor_restart.py --action close --reason "LXJ-615 class layout: new FLXJItemRareOptionInfoRow USTRUCT for DT_ItemRareOptionInfo"`（17:36:10，限流窗口 17:36:01 之后）→ `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（exit 0）→ `Tools\EditorGuard.ps1 -Action restart`（MCP 127.0.0.1:8000 就绪）→ `Tools\SetupLayout.ps1`（layout applied，editor pid 20072，MCP True，CHECK healthy）。
- 门禁与提交记录见 `Docs/NEXT-SESSION.md` 第 657 节与提交信息。

## 6. 覆盖与盲区

- 覆盖：`Item_RareOptionInfo.bin`（AES-256-ECB 零密钥）解码 1,799 B 并严格 UTF-8 解出 18 行；表头 39 个 token 逐 token 断言、3 个 `@` 分组、14 个 `#KIND` 精确元组、每行 39 字段、38 个值逐值整数解析、532 个值 / 26 个不同 / `0..7500` 断言；CSV/schema/manifest 与源逐字节重算一致；`/Game/Data/DT_ItemRareOptionInfo` 14 行 + 5 个导入锚点行 + 测试 5 锚点行 38 列逐值 + 分组行数；`LXJItemRareOptionInfo::StatNames()/All()/FindKind()/FindStat()/GetMin()/GetMax()` 来源可测。
- 盲区：① 19 个属性代号（`GENGOL`/`MINCHUB`/`CHERYUK`/`SIMMEK`/`LIFE`/`NAERYUK`/`SHIELD`/`PHYATT`/`PHYDEF`/`FIRE_AT`..`TREE_AT`/`FIRE_DF`..`TREE_DF`）只在源表头作为字面 token 存在，单位（平值？百分比？）与玩法含义未证——无反编译消费方源码（`lunaref_utf8` 与项目文本搜 `GENGOL`/`RareOption` 0 命中）；`Min`/`Max` 配对只按表头字面列位置（`Min` 在奇数列、属性名在偶数列，仅首组写 `GENGOL(Max)`），`EATRH_DF` 拼写按字面保留；② 不接任何玩法（物品/掉落/装备随机属性都不读它，未改数值/HUD/关卡）；③ 同批候选 `SkillOptionList.bin`、`Jobskill.bin`、`skillTree.bin`、`SkillAreaList.bin`、`DealCashItem_N.bin`、`TitanPartsKind.bin`、`TitanUpgradeInfo.bin` 等仍未接入；④ 未重烤 Shipping、未跑 PIE 截图（本卡无视觉改动）。
