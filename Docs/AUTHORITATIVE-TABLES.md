# 权威数据表资料表（AUTHORITATIVE-TABLES）

> 结论先行：固定 CN2025 客户端 `client/Resource/**/*.bin` 共 **110** 个 CMHFile 表，容器层解码 **75 通过 / 35 blocked**（版本基 `15042016`，未知密钥，不猜）。已接入十张：`characterExpPoint.bin` → `/Game/Data/DT_LevelExp`（100 行，LXJ-607，`ULXJProgressComponent` 升级经验读表，旧的 `50 + 50*Level` 自造曲线已删除）；`ItemList.bin` → `/Game/Data/DT_Item`（18075 行，LXJ-608，`LXJItems` 物品目录的名称/类型/价格/模型下标读表）；`MonsterList.bin` → `/Game/Data/DT_Monster`（659 行，LXJ-609，`LXJMonsters` 怪物目录的 8 个有证据列，`ALXJMonster::MonsterId`/`GetMonsterDisplayName()` 可读客户端名）；`Client/MonsterInfoInMap.bin` → `/Game/Data/DT_MonsterInMap`（14 行，LXJ-610，`LXJMonsterInMap` 的地图 id / 韩文地图名 / 候选等级范围读表，`RangeMin/RangeMax` 只按 `inferred` 登记、不被任何玩法消费）；`SkillList.bin` → `/Game/Data/DT_Skill`（1907 行，LXJ-611，`LXJSkills` 技能目录的 5 个有证据列：SkillId/DisplayName/三列 `.beff` 文件名引用，151 列台账全记录，数值列只作候选、不接玩法）；`Client/PreLoadData.bin` → `/Game/Data/DT_PreLoad`（15 行，LXJ-612，`LXJPreLoad` 每地图预载怪物种类清单 `#MAPNUM`：MapId/MonsterCount/MonsterIds，179 个怪物引用 179/179 命中 `MonsterList.bin`；`#MAPEFFECT`/`#EFFECT` 只进 `preload_schema.json` 台账，不进表）；`JobSkillList.bin` → `/Game/Data/DT_JobSkillList`（2 行，LXJ-613，`LXJJobSkillList` 两行 keyword 组 `#HWAKUNG`/`#GEUKMA`：Keyword/SkillCount/SkillIds，84 个技能引用 84/84 命中 `SkillList.bin`，keyword 语义未解释、不接玩法）；`TitanRule.bin` → `/Game/Data/DT_TitanRule`（14 行，LXJ-614，`LXJTitanRule` 的 14 条 `#NAME<TAB>整数` 引擎规则：RuleName/Value，值 5..600000、11 个不同，名字仅字面自述、单位/含义未证、不接玩法）；`Item_RareOptionInfo.bin` → `/Game/Data/DT_ItemRareOptionInfo`（14 行，LXJ-615，`LXJItemRareOptionInfo` 的 14 个 `#KIND` 稀有属性矩阵：Kind/Section + 19 组 Min/Max 整数，532 个值、26 个不同、0..7500，属性含义/单位未证、不接玩法）；`skillTree.bin` → `/Game/Data/DT_SkillTree`（30 行，LXJ-616，`LXJSkillTree` 的 30 对「基础技能 id → 真版本技能 id + 韩文树名」：TreeName/SkillId/TrueSkillId，行名 = 基础技能 id，60 个 id 60/60 命中 `SkillList.bin`，每对满足 `DisplayName(真)` = U+771F + `DisplayName(基础)` 30/30，韩文树名含义未证、不接玩法）。其余已解码表的**列语义未证**，只登记库存，不接玩法。
>
> 证据等级：本页数值均为 `measured`（2026-12-28 实测，命令与期望输出见下）。

## 复现（固定源、只读）

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ChxName 321 distinct, skills 572/572
# MonsterInMap : 14 rows, MapId 2..70, RangeMin/Max 29..84
# SkillList : 1907 rows, SkillId 1..16005, effect refs 305/1655/280
# PreLoad : 15 rows, MapId 6..65, monster refs 179/179 (distinct 33)
# JobSkillList : 2 rows, keywords HWAKUNG/GEUKMA, skill refs 84/84 (distinct 84)
# TitanRule : 14 rows, RuleName FUEL_CONVERTRATE_FROM_TITANVAMP..TITAN_VAMP_VALID_TIME, Value 5..600000
# ItemRareOptionInfo : 14 rows, kinds GUM..BELT, sections 3, stats 19, values 532 (distinct 26, 0..7500)
# SkillTree : 30 rows, SkillId 100..604, TrueSkillId 105..609, skill refs 60/60
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Skill rows=1907
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PreLoad rows=15
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_JobSkillList rows=2
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanRule rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemRareOptionInfo rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkillTree rows=30

bash Tools/run_tests.sh
# completed=43 failed=0 / ALL TESTS PASSED
```

- 固定源：`C:\Users\tk\Desktop\moxiang-study\client\Resource`（只读；`LXJ_RESEARCH_ROOT` 可覆盖研究区根）。
- 容器解码规则与研究区 `Tools/mhfile_codec.py` 一致，但项目内实现在 `Tools/authoritative_tables.py`，不依赖研究区工具运行。
- 产物：`Assets/Data/authoritative_inventory.json`（110 条库存）、`Assets/Data/LevelExp.csv`、`Assets/Data/Item.csv`、`Assets/Data/item_schema.json`（列语义与证据等级）、`Assets/Data/Monster.csv`、`Assets/Data/monster_schema.json`（8 列证据 + 79 列台账）、`Assets/Data/MonsterInMap.csv`、`Assets/Data/monster_in_map_schema.json`（4 列证据/字段说明）、`Assets/Data/Skill.csv`、`Assets/Data/skill_schema.json`（5 列证据 + 151 列台账 + 候选列说明）、`Assets/Data/PreLoad.csv`、`Assets/Data/preload_schema.json`（3 列证据 + 15 行明细 + `effects` 台账）、`Assets/Data/JobSkillList.csv`、`Assets/Data/job_skill_list_schema.json`（3 列证据 + 2 行明细）、`Assets/Data/TitanRule.csv`、`Assets/Data/titan_rule_schema.json`（2 列证据 + 14 行明细 + 未解释声明）、`Assets/Data/ItemRareOptionInfo.csv`、`Assets/Data/item_rare_option_info_schema.json`（Kind/Section + 38 列证据 + 14 行 38 值明细 + `not_interpreted`）、`Assets/Data/SkillTree.csv`、`Assets/Data/skill_tree_schema.json`（3 列证据 + 30 行明细 + 配对规则 + `not_interpreted`）、`Assets/Data/authoritative_manifest.json`（接入表来源 sha256 与口径）。`Content/Data/DT_LevelExp.uasset`、`Content/Data/DT_Item.uasset`、`Content/Data/DT_Monster.uasset`、`Content/Data/DT_MonsterInMap.uasset`、`Content/Data/DT_Skill.uasset`、`Content/Data/DT_PreLoad.uasset`、`Content/Data/DT_JobSkillList.uasset`、`Content/Data/DT_TitanRule.uasset`、`Content/Data/DT_ItemRareOptionInfo.uasset`、`Content/Data/DT_SkillTree.uasset` 不在 git（`Content/*` 忽略），由上面的 `uepy.sh` 命令重建。

## 容器解码规则（CMHFile）

头：`u32 version, type, payload_size | crc1 | payload | crc2`，`base = version - type - payload_size`。

| version base | 规则 | 本库存 |
| --- | --- | --- |
| `20040308` | simple 字节变换 + 滚动校验 | 42 decoded |
| `20090506` | AES-256-ECB 标准密钥（研究区其它目录出现） | 0 |
| `20150413` | AES-256-ECB 零密钥 | 12 decoded |
| `20230131` | AES-256-ECB 零密钥 | 21 decoded |
| `15042016` | 未知密钥 → `unknown_aes_key_version_15042016` | 35 blocked |

- 解码要求 `crc1 == crc2` 且滚动校验和相等；不通过即报错，不算"疑似解码"。
- 文本判定：UTF-8 优先 → GBK / CP949 双试；两者都能解码标 `ambiguous-gbk-cp949`，不猜编码。
- 35 张 blocked（不得进玩法）：`AbilityBaseInfo_N.bin`、`AbilityCalcInfo.bin`、`CastleGateList.bin`、`Client/ItemEffect.bin`、`Client/ItemPairEffect.bin`、`Client/MonsterSpeechList.bin`、`Client/WearedHatListIncludeHair.bin`、`Client/cash_shop_icon_decoration.bin`、`Dealitem.bin`、`FortWarReward.bin`、`GuildAgitInfo.bin`、`GuildTournamentReward.bin`、`InsDungeonScript/InsDGClearRequital.bin`、`InsDungeonScript/InsDGMission.bin`、`InsDungeonScript/InsDGMissionString.bin`、`InsDungeonScript/InsDG_EntranceCondition.bin`、`InsDungeonScript/InsDungeonInfo.bin`、`MapChange.bin`、`MapKindInfo.bin`、`NpcList.bin`、`PetRule.bin`、`PremierSkill.bin`、`QuestScript/QuestItemList.bin`、`QuestScript/QuestString.bin`、`QuestScript/questnpclist.bin`、`RebornStat.bin`、`Setitem_Opt.bin`、`SiegeWarReward.bin`、`SkillLevelSwapList.bin`、`SkillchangeList.bin`、`SpecialFeatureItem.bin`、`StateInfo.bin`、`StaticNpc.bin`、`Suryundata.bin`、`sat.bin`。

## 已接入玩法（authoritative，已验）

### LevelExp — `characterExpPoint.bin`

- 来源：`client/Resource/characterExpPoint.bin`（version base `20150413`，AES 零密钥，100 行 × 2 列，UTF-8/ASCII）。
- 冻结：`Assets/Data/LevelExp.csv`（`Name,Level,ExpRequired`，行名 = 十进制等级）；清单 `Assets/Data/authoritative_manifest.json`（源/解码 sha256、100 行、范围）。
- 资产：`/Game/Data/DT_LevelExp`（官方 `UDataTable`，行类型 `FLXJLevelExpRow : public FTableRowBase`，见 `Source/LingXuJie/LXJLevelExpTable.h`；`int32 Level` + `int64 ExpRequired`，因为第 91–100 行超过 int32）。
- 运行时：`ULXJProgressComponent::ExperienceRequiredForLevelExact(int32)`（`Source/LingXuJie/LXJProgressComponent.cpp`）按行名查表、clamp 1..`LevelCap`（60）；`Experience` 用 `double` 精确累加；表/行缺失只记错误日志并返回 0，升级循环遇 0 停止，不造数值。旧的 `ExperienceRequiredForLevel` 保留为 `float` 显示包装（HUD/蓝图接口不变）。
- 关键值：L1=12、L2=33、L3=80、L4=147、L5=236、L6=347、L10=1662、L30=115342、L59=30564588、L60=36618471、L100=5089088105；1..59 合计 **181,048,074**（到 60 级）。游戏上限仍为 60，表保留 100 行不动。
- 验收：`LingXuJie.Progress.LevelExpTable`、`ExperienceCurve`、`AddExperienceLevelsUp`、`LevelCap`、`LevelUpFlash`、`StatRewards`、`InitializeLevel` 全 Success（`run_tests.sh` 25/25）。

### Item — `ItemList.bin`

- 来源：`client/Resource/ItemList.bin`（version base `20230131`，AES 零密钥，解码 2,972,863 字节；源 sha256 `eafc0e88…e7d458534`，解码 sha256 `6bafa169…1b1e87285`），严格 GBK 解码（UTF-8 不可解），18075 行 × 61 列（`\t` 分隔），id 唯一 `8000..65334`，名称最长 24 字符、无空名、无逗号/引号（有 `|` 字面字符，按普通字符保留）。
- 冻结：`Assets/Data/Item.csv`（`Name,ItemId,DisplayName,Part3DType,ModelIndex,LegacyModelIndex,TypeCode,BuyPrice,SellPrice`，行名 = 十进制 id，18075 行）；`Assets/Data/item_schema.json`（列映射/证据等级/Part3DType 直方图/价格关系统计/未解释列清单）；清单 `Assets/Data/authoritative_manifest.json` 的 `items` 段。
- 资产：`/Game/Data/DT_Item`（官方 `UDataTable`，行类型 `FLXJItemRow : public FTableRowBase`，见 `Source/LingXuJie/LXJItemTable.h`；`int32 ItemId/Part3DType/ModelIndex/LegacyModelIndex/TypeCode`、`FString DisplayName`、`int64 BuyPrice/SellPrice`）。
- 列语义（`measured`）：col0=ItemId、col1=DisplayName、col3=LegacyModelIndex、col4=TypeCode、col5=BuyPrice、col6=SellPrice、col30=Part3DType、col32=ModelIndex（0..854，对应 `Client/ModList_M/W.bin` 855 条目）。价格关系 `SellPrice == (BuyPrice + 10) // 20` 在 **15369 / 18075** 行成立（不成立的为免费/新手/时限物品）；BuyPrice 0 行 4186、SellPrice 0 行 2380。Part3DType 直方图：0:5600、1:6773、2:1014、3:1014、4:580、6:580、7:580、8:498、9:580、10:841，另有 50:1、70:1、150:3、5170:2、5199:2、7099:3、7199:2、9999:1（语义未证，只登记）。**未解释列（不接入玩法）**：2、7..29、31、33..60（含疑似属性/伤害的 13/14/15/33/34/46，只是数值规律，不当作已验证）。
- 运行时：`LXJItems`（`Source/LingXuJie/LXJItems.cpp`）把原型目录的 4 件装备绑定到权威行（按原型角色与价格档位选定）：`iron_sword→11000 桃木`（买 680/卖 34/模型 0/Part3DType 1）、`spirit_blade→11800 玄铁`（761000/38050/16/1）、`jade_armor→23000 轻罗衣`（590/30/127/2）、`cloud_robe→24000 梨花袍`（404510/20226/147/2）；`spirit_stone` 在 ItemList 无对应行，保留原型名 `LING SHI`（`AuthoritativeId=0`，不造权威 id）。显示名/类型（Part3DType 1=Weapon、2..9=Armor、其余 Material）/BuyPrice/SellPrice/Part3DType/ModelIndex 读 `/Game/Data/DT_Item`，首次使用时懒加载并缓存；缺表/缺行只记 `UE_LOG` 错误并保留原型占位名，不崩溃、不造数值。攻击/生命加成（0.12/0.22、60/120）、掉落概率、灵石掉落数量仍是原型值。
- 关键行（客户端原值）：8000 肉包（10/0/242/512/100/5）；11000 桃木（1/0/0/2049/680/34）；11800 玄铁（1/16/16/2049/761000/38050）；12050 定秦（1/21/21/2049/1301000/65050）；23000 轻罗衣（2/127/127/2055/590/30）；24000 梨花袍（2/147/147/2055/404510/20226）；36300 帝龙冠（0/679/2160/2056/480500/24025）。（格式：Part3DType/ModelIndex/LegacyModelIndex/TypeCode/BuyPrice/SellPrice）
- 验收：`LingXuJie.Items.ItemTable`（`/Game/Data/DT_Item` 18075 行 + 7 个锚点行逐字段）、`LingXuJie.Items.Catalog`（原型目录名称/类型/价格来自该表、spirit_stone 非权威）、`DropTable`、`Stacking`、`Equip`、`AutoEquip` 全 Success（`run_tests.sh` 26/26）。

### Monster — `MonsterList.bin`

- 来源：`client/Resource/MonsterList.bin`（version base `20230131`，AES 零密钥，解码 199,067 字节），严格 GBK（UTF-8 不可解），659 行 × 79 列（每行 79 列），id 唯一 `1..836`，名 448 个不同（不同 id 可同名），`ChxName` 659 个全以 `.chx` 结尾（321 个不同）。
- 冻结：`Assets/Data/Monster.csv`（`Name,MonsterId,DisplayName,ChxName,Skill1,Skill2,HitEffect,Die2Effect,DieEffect`，行名 = 十进制 id，659 行）；`Assets/Data/monster_schema.json`（8 列证据 + 79 列 `column_ledger` + 技能引用统计 + 候选列说明 + 源/解码 sha256）；清单 `Assets/Data/authoritative_manifest.json` 的 `monsters` 段。详见 `Docs/reports/LXJ-609-monster-table.md`。
- 资产：`/Game/Data/DT_Monster`（官方 `UDataTable`，行类型 `FLXJMonsterRow : public FTableRowBase`，见 `Source/LingXuJie/LXJMonsterTable.h`）。
- 列语义（只有这 8 列进表）：col0=`MonsterId`、col1=`DisplayName`（`measured`）；col6=`ChxName`（`proven`，反编译 `_Client_LUNA_MHMap.cpp.txt:163` 的 `pBMonInfo->ChxName`）；col44/col45=`Skill1`/`Skill2`（`referential`：非零各 572 行且**全部**命中 `SkillList.bin` 1907 个 id，同一批 87 行为 0）；col27/col28/col29=`HitEffect`/`Die2Effect`/`DieEffect`（`named` 自描述 `.beff` 文件名；col27 有 9 行 `-1`、650 行 `.beff`；col28/col29 659 行全 `.beff`；效果前缀不必等于模型号，如 836 百毒蜘蛛 → `M222_*`，500 后门 → `L484.chx` + `M484_*`）。**未解释列（不接入玩法）**：其余 71 列，含候选等级 col3（107 个不同值 1..110；col11/12/15/16/18–23 在 51/107 个 col3 组内恒定，只是统计规律）与候选属性 col11/12/15/16/18–23，均只在 schema 登记。
- 运行时：`LXJMonsters`（`Source/LingXuJie/LXJMonsters.h/.cpp`）懒加载 `/Game/Data/DT_Monster.DT_Monster`（weak cache），`All()` 返回 659 条、`FindMonster(int32)` 按 id 查；缺表只记一次 `LogTemp Error` 并返回空集/`nullptr`。`ALXJMonster` 新增 `MonsterId`（默认 0 = 原型怪物不绑定，未改原型 HP/攻击/经验/掉落/生成点）与 `GetMonsterDisplayName()`（有权威行 → 客户端名；0/缺表缺行 → `MONSTER` 占位名）；`BeginPlay` 记一行 `[LingXuJie] Monster <name> id=<id> name=<display>`。
- 关键行（客户端原值）：1 小呆呆 `L001.chx` 1300/1301 `M001_hit.beff`/`M001_die2.beff`/`M001_die.beff`；6 干尸 `L006.chx` 1310/1311；7 巨双 `L007.chx` 1312/1313；21 烛龙 `L021.chx` 1340/1341；100 剑僵 `L100.chx` 1498/1499；500 后门 `L484.chx` 0/0 `M484_hit.beff`/`M484_die.beff`/`M484_die.beff`；836 百毒蜘蛛 `L836.chx` 2862/2863 `M222_hit.beff`/`M222_die2.beff`/`M222_die.beff`。
- 验收：`LingXuJie.Monsters.Table`（`/Game/Data/DT_Monster` 659 行 + 7 锚点行逐字段）、`LingXuJie.Monsters.Reader`、`LingXuJie.Monsters.DisplayName` 全 Success（`run_tests.sh` 29/29）。

### MonsterInMap — `Client/MonsterInfoInMap.bin`

- 来源：`client/Resource/Client/MonsterInfoInMap.bin`（version base `20040308`，simple 容器，源 sha256 `e6218e47…ca5769a`，解码 253 字节 sha256 `03ee1672…d1d50b48`），严格 CP949（UTF-8 不可解；GBK 也能解码但首行成名乱码，所以固定 CP949），14 行 × 3 个 `\t` 字段：字段 0 = MapId、字段 1 = 韩文地图名、字段 2 = 空格分隔的两个整数。14 个 MapId 全部同时有 `client/Resource/Map/<id>.ttb` 与 `Map/Map<id>.bmhm`（14/14，交叉验证）。
- 冻结：`Assets/Data/MonsterInMap.csv`（`Name,MapId,MapName,RangeMin,RangeMax`，行名 = 十进制 MapId，14 行，UTF-8 韩文名）；`Assets/Data/monster_in_map_schema.json`（4 列字段与证据等级、门禁值 `map_id_min=2/map_id_max=70/range_low=29/range_high=84`、`resources_found=14`、prov/sha256）；清单 `Assets/Data/authoritative_manifest.json` 的 `monster_in_map` 段。
- 资产：`/Game/Data/DT_MonsterInMap`（官方 `UDataTable`，行类型 `FLXJMonsterInMapRow : public FTableRowBase`，见 `Source/LingXuJie/LXJMonsterInMapTable.h`；`int32 MapId/RangeMin/RangeMax` + `FString MapName`）。
- 列语义：MapId（`measured`，行名与 `Map/<id>.ttb` 对应 14/14）、MapName（`decoded`，CP949 韩文原名，未翻译）；`RangeMin/RangeMax` 只有 `inferred` 级——字段 2 恒为「较小 较大」两个整数、14 行不下降（29..36 → 80..84 随地图 id 大致递增），解释为候选怪物等级范围**未证明**（无任何反编译引用证据），因此不消费。
- 运行时：`LXJMonsterInMap`（`Source/LingXuJie/LXJMonsterInMap.h/.cpp`）懒加载 `/Game/Data/DT_MonsterInMap.DT_MonsterInMap`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`All()` 返回 14 条按 MapId 升序、`FindMap(int32 MapId)` 按 id 查（未知 id / 0 / 17 返回 `nullptr`）。**没有改任何玩法**：原型怪物、地图生成、HUD 都还没读这张表。
- 关键行（客户端原值，MapId/MapName/RangeMin/RangeMax）：2 태산남쪽 46/51；9 막고굴입구 35/42；10 숭산 53/61；11 용문석굴 37/44；14 만리장성 74/80；18 돈황 80/84；21 막고굴1층 45/47；25 동정호 42/50；35 황하 29/36；66 황하주변 45/51；67 용문석굴입구 29/36；68 태산정상 52/60；69 태산북쪽 66/74；70 소림사 61/69。注意本项目 17 号图（兰州）**不在这张表里**。
- 验收：`LingXuJie.MonsterInMap.Table`（`/Game/Data/DT_MonsterInMap` 14 行 + 14 锚点行逐字段 + 全表 RangeMin<=RangeMax）、`LingXuJie.MonsterInMap.Reader`（`All()` 14、`FindMap(18)` 돈황 80/84、`FindMap(9)` 막굴입구 35/42、`FindMap(17/0/99999)` 为 `nullptr`）全 Success（`run_tests.sh` 31/31）。

### Skill — `SkillList.bin`

- 来源：`client/Resource/SkillList.bin`（version base `20230131`，AES 零密钥，源 sha256 `706c6e79…5ef1c9c0c`，解码 779,755 字节 sha256 `a7b123a5…214a5d40b04`），严格 GBK（UTF-8 不可解），1907 行 × 151 列（每行 151 个 `\t` 字段，无表头，末尾无换行），id 唯一 `1..16005`（源行顺序不是严格升序，输出按 SkillId 升序）。名称 1433 个不同，304 行以字面 `?` 开头（原样保留，如 10800 `?????`），886 行是 `.MOD` 动作名（如 `L001_1.MOD`）；无逗号/引号/换行。
- 冻结：`Assets/Data/Skill.csv`（`Name,SkillId,DisplayName,EffectScript1,EffectScript2,EffectScript3`，行名 = 十进制 SkillId，1907 行，88,069 字节）；`Assets/Data/skill_schema.json`（5 列证据 + 151 列 `column_ledger`（interpreted 5 / candidate_* 86 / uninterpreted 60）+ 候选列说明 + 源/解码 sha256）；清单 `Assets/Data/authoritative_manifest.json` 的 `skills` 段。详见 `Docs/reports/LXJ-611-skill-table.md`。
- 资产：`/Game/Data/DT_Skill`（官方 `UDataTable`，行类型 `FLXJSkillRow : public FTableRowBase`，见 `Source/LingXuJie/LXJSkillTable.h`；`int32 SkillId` + `FString DisplayName/EffectScript1/EffectScript2/EffectScript3`）。
- 列语义（只有这 5 列进表）：col0=`SkillId`（`measured`，1907 唯一 `1..16005`；`MonsterList` 非零 col44/45 共 572 个引用全部命中本表、`JobSkillList` 84/84 命中、`skillTree` 非零 60/60 命中）；col1=`DisplayName`（`measured`，GBK 原文）；col24/25/28=`EffectScript1/2/3`（`named`，值全是 `.beff` 文件名：305 行 63 个不同 / 1655 行 1001 个不同 / 280 行 18 个不同；源里"无效果"写 `0`（col24 1602、col25 252、col28 1627），不是 `-1`；字段角色未证；1081 个不同 `.beff` 中客户端 `client/Resource/EffectScript`（3267 文件）命中 970、缺 111）。**未解释列（不接入玩法）**：其余 146 列，其中候选：col3（100 个不同值 1..100，候选等级）、col8/17/23/29/55、六组「类型号 + 12 列成长数组」col69/82/95/108/121/134 + 其后 12 列、col148/149（候选技能家族引用），均只在 schema 登记。
- 运行时：`LXJSkills`（`Source/LingXuJie/LXJSkills.h/.cpp`）懒加载 `/Game/Data/DT_Skill.DT_Skill`（weak cache，缺表只报一次 `LogTemp Error` 并返回空集/`nullptr`），`All()` 返回 1907 条按 SkillId 升序、`FindSkill(int32 SkillId)` 按 id 查。**没有改任何玩法**：原型技能数值/冷却/范围/HUD 都还没读这张表。
- 关键行（客户端原值，SkillId/DisplayName/EffectScript1/EffectScript2/EffectScript3）：1 剑术连击1 / 0 / m_combo_gum01.beff / 0；1001 风雷破 / m_mu00_010.beff / m_mu10_003.beff / 0；1204 罗汉伏魔功_1层 / 0 / m_mu13_001_h.beff / 0；1300 L001_1.MOD / 0 / M001_attack1.beff / 0；1301 L001_2.MOD / 0 / M001_attack2.beff / 0；5000 罗汉伏魔功_5层 / 0 / m_mu13_001_h.beff / 0；10800 ????? / t_mu00_008.beff / t_mu08_002.beff / maintain_slow_s.beff；16005 ??? / 0 / t_co_012.beff / 0。
- 验收：`LingXuJie.Skill.Table`（`/Game/Data/DT_Skill` 1907 行 + 8 锚点行逐字段 + 全表行名 = 十进制 SkillId）、`LingXuJie.Skill.Reader`（`All()` 1907、`FindSkill(1001)` 风雷破 等、`FindSkill(0/999999)` 为 `nullptr`）全 Success（`run_tests.sh` 33/33）。

### PreLoad — `Client/PreLoadData.bin`

- 来源：`client/Resource/Client/PreLoadData.bin`（version base `20040308` simple 容器，源 1,431 B sha256 `cdabce2d…f6a24c05862`，解码 1,417 B sha256 `90eff44f…5aeac584d6a83c`），严格 CP949，26 行：`#MAPNUM` 15 行 / `#MAPEFFECT` 1 行 / `#EFFECT` 10 行（带 `;` 韩文注释）。`#MAPNUM` 每行 = 地图 id + 数量 + 空格分隔的怪物 id 列表；15 个地图 `6,7,8,12,13,15,17,18,19,20,35,40,59,60,65`（每个都有 `Map/<id>.ttb` 与 `Map<id>.bmhm`，15/15）；179 个怪物引用、33 个不同、`1..40`，**179/179 命中 `MonsterList.bin`（`Assets/Data/Monster.csv`）**。客户端读取方：`CMHMap::LoadPreData`（`lunaref_utf8/_Client_LUNA_MHMap.cpp:159-163`）`GetPreDataInfo(MapNum)->Count/Kind[ePreLoad_Monster][i]` → `GetMonsterListInfo(id)` → `ChxName`；200–277 行读 `#MAPEFFECT`（`GetPreEffectInfo`）/`#EFFECT`（`GetPreLoadEfflist`）。语义是「该地图预载的怪物种类」，**不是刷新配置**。
- 冻结：`Assets/Data/PreLoad.csv`（`Name,MapId,MonsterCount,MonsterIds`，行名 = 十进制 MapId，15 行，668 B，sha256 `05d2bfda…7de9f0d`）；`Assets/Data/preload_schema.json`（3 列证据 + 15 行明细 + `effects` 台账（1 个 `#MAPEFFECT` 地图 72 的 9 项、10 条 `#EFFECT`）+ 门禁值 `map_id_min=6/map_id_max=65/monster_id_min=1/monster_id_max=40/monster_value_total=179/monster_value_distinct=33` + `source_lines` + 源/解码 sha256）；清单 `Assets/Data/authoritative_manifest.json` 的 `preload` 段。详见 `Docs/reports/LXJ-612-preload-table.md`。
- 资产：`/Game/Data/DT_PreLoad`（官方 `UDataTable`，行类型 `FLXJPreLoadRow : public FTableRowBase`，见 `Source/LingXuJie/LXJPreLoadTable.h`；`int32 MapId/MonsterCount` + `FString MonsterIds`）。
- 列语义（3 列进表，均 `measured`）：`MapId`（`#MAPNUM` 字段 1，15 唯一 `6..65`）、`MonsterCount`（字段 2，= 列表长度，6..20）、`MonsterIds`（字段 3..n，空格串，179 值 / 33 不同）。`#MAPEFFECT`/`#EFFECT` 只作 `named` 台账，不进表；10 个全局 `.chx` 与 9 个 `eff_boss01_*.chx` 在 `client/Resource/EffectScript`（只存 `.beff`）找不到，原因未查明。
- 运行时：`LXJPreLoad`（`Source/LingXuJie/LXJPreLoad.h/.cpp`）懒加载 `/Game/Data/DT_PreLoad.DT_PreLoad`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`All()` 返回 15 条按 MapId 升序、`FindMap(int32 MapId)` 按 id 查，`MonsterIds` 解析为 `TArray<int32>`。**没有改任何玩法**：原型 17 号图的怪物投放/数值/HUD 都还没读这张表。
- 关键行（客户端原值，MapId/MonsterCount/MonsterIds）：6/10 `16 17 20 21 22 23 25 26 27 28`；17/11 `1 5 6 7 9 10 11 12 13 14 15`；18/6 `1 5 6 7 9 10`；59/20 `20 21 22 23 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40`；65/6 `1 5 6 7 9 10`。
- 验收：`LingXuJie.PreLoad.Table`（`/Game/Data/DT_PreLoad` 15 行 + 5 锚点行逐字段 + 全表行名 = 十进制 MapId + 总数 179）、`LingXuJie.PreLoad.Reader`（`All()` 15、`FindMap(17)` 11 个 `1..15`、`FindMap(65)` 6 个、`FindMap(1/0)` 为 `nullptr`）全 Success（`run_tests.sh` 35/35）。

### JobSkillList — `JobSkillList.bin`

- 来源：`client/Resource/JobSkillList.bin`（version base `20150413`，AES-256-ECB 零密钥，源 462 B sha256 `7110084e…2fc808`，解码 443 B sha256 `787e07dc…ee52e5`），严格 UTF-8，2 行、无表头：每行 `#KEYWORD<TAB>count<TAB>id<TAB>id…`。两行是 `#HWAKUNG` 与 `#GEUKMA`，各 42 个技能 id（84 个、84 个不同、`1204..5059`、两行互不相交），**84/84 命中 `SkillList.bin`（`Assets/Data/Skill.csv`）的 1907 个 id**。keyword 含义（门派/分支/技能组？）未证明：`lunaref_utf8`（116 文件）里没有读取本表的文件，`JobSkill` 只作为 UI 对话框名（`WT_JOBSKILL_DLG`/`cJobSkillDlg`，`cScriptManager.cpp`/`cWindowDef.h`）出现。
- 冻结：`Assets/Data/JobSkillList.csv`（`Name,Keyword,SkillCount,SkillIds`，行名 = 去掉 `#` 的 keyword：`HWAKUNG`/`GEUKMA`，2 行，sha256 `004bad97…b49b`）；`Assets/Data/job_skill_list_schema.json`（3 列证据 + 2 行明细 + 门禁值 `skill_id_total=84/skill_id_distinct=84/skill_id_min=1204/skill_id_max=5059` + 源/解码 sha256，`not_interpreted` 字段声明 keyword 语义未证）；清单 `Assets/Data/authoritative_manifest.json` 的 `job_skill_list` 段。详见 `Docs/reports/LXJ-613-job-skill-list.md`。
- 资产：`/Game/Data/DT_JobSkillList`（官方 `UDataTable`，行类型 `FLXJJobSkillListRow : public FTableRowBase`，见 `Source/LingXuJie/LXJJobSkillListTable.h`；`FString Keyword` + `int32 SkillCount` + `FString SkillIds`）。
- 运行时：`LXJJobSkillList`（`Source/LingXuJie/LXJJobSkillList.h/.cpp`）懒加载 `/Game/Data/DT_JobSkillList.DT_JobSkillList`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`All()` 返回 2 条按 keyword 升序（`#GEUKMA`、`#HWAKUNG`），`FindKeyword(const FString&)` 按 keyword 查（`#` 可省、忽略大小写），`SkillIds` 解析为 `TArray<int32>`。**没有改任何玩法**：原型技能栏/角色成长/HUD 都不读这张表。
- 关键行（客户端原值，Keyword/SkillCount/SkillIds 首尾）：`#HWAKUNG`/42/首 1204、尾 5058；`#GEUKMA`/42/首 1205、尾 5059。完整 42 个 id 见 `Assets/Data/JobSkillList.csv`。
- 验收：`LingXuJie.JobSkillList.Table`（`/Game/Data/DT_JobSkillList` 2 行 + 2 锚点行逐字段 + 全表行名 = 去掉 `#` 的 keyword + 总数 84）、`LingXuJie.JobSkillList.Reader`（`All()` 2 且 `[0]` `#GEUKMA` / `[1]` `#HWAKUNG`、`FindKeyword("#HWAKUNG")`/`FindKeyword("HWAKUNG")`/`FindKeyword("hwakung")` 同一行且 42 个 id 首尾 1204/5058、`FindKeyword("#GEUKMA")` 首尾 1205/5059、84 个 id 全部能被 `LXJSkills::FindSkill` 解析、未知/空 keyword 为 `nullptr`）全 Success（`run_tests.sh` 37/37）。

### TitanRule — `TitanRule.bin`

- 来源：`client/Resource/TitanRule.bin`（version base `20040308` simple 容器，源 501 B sha256 `c07e4e2e…c498bad5`，解码 487 B sha256 `6ca6d10b…fad29a9cc`），严格 UTF-8，14 行、无表头：每行 `#UPPER_SNAKE<TAB>十进制整数`。14 个规则名互不重复；值 14 个、11 个不同、`5..600000`（`TITAN_FUELRATE_FOR_VAMP=5` 最小、`TITAN_RECALL_VALID_TIME_GENERAL=600000` 最大）。**无消费方证据**：`lunaref_utf8`（116 文件）grep `TITAN_RECALL_VALID_TIME_ZEROFUEL`/`TITAN_MAINTAIN_TIME`/`TITAN_DAMAGE_SHARERATE`/`TITAN_VAMP_VALID_TIME`/`MASTER_LIFERATE_FROM_TITANVAMP`/`TitanRule` 0 命中，client 目录（2091 文件）二进制扫描同键名/文件名 0 命中 → 名称只是字面自描述，单位与玩法含义未证。
- 冻结：`Assets/Data/TitanRule.csv`（`Name,RuleName,Value`，行名 = 去掉 `#` 的规则名，14 行，898 B，sha256 `a0d2b0e0…1e08381d`）；`Assets/Data/titan_rule_schema.json`（2 列证据 `measured` + `rule_names` 源顺序 + `rule_rows` 14 行明细 + `value_total=14/value_distinct=11/value_min=5/value_max=600000` + `not_interpreted` + 源/解码 sha256，3866 B）；清单 `Assets/Data/authoritative_manifest.json` 的 `titan_rule` 段。详见 `Docs/reports/LXJ-614-titan-rule.md`。
- 资产：`/Game/Data/DT_TitanRule`（官方 `UDataTable`，行类型 `FLXJTitanRuleRow : public FTableRowBase`，见 `Source/LingXuJie/LXJTitanRuleTable.h`；`FString RuleName` + `int32 Value`）。
- 运行时：`LXJTitanRule`（`Source/LingXuJie/LXJTitanRule.h/.cpp`）懒加载 `/Game/Data/DT_TitanRule.DT_TitanRule`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`All()` 返回 14 条按规则名升序（首 `#FUEL_CONVERTRATE_FROM_TITANVAMP`、末 `#TITAN_VAMP_VALID_TIME`），`FindRule(const FString&)` 按名查（`#` 可省、忽略大小写、Trim），`GetValue(name, default)` 缺规则返回默认值。**没有改任何玩法**：原型不读这张表。
- 关键行（客户端原值，RuleName/Value）：`#TITAN_RECALL_VALID_TIME_ZEROFUEL`/300000；`#TITAN_RECALL_VALID_TIME_SEAL`/30000；`#TITAN_RECALL_VALID_TIME_GENERAL`/600000；`#TITAN_VAMP_VALID_TIME`/30000；`#TITAN_FUELRATE_FOR_VAMP`/5；`#MASTER_LIFERATE_FROM_TITANVAMP`/50；`#FUEL_CONVERTRATE_FROM_TITANVAMP`/50；`#MASTER_LIFERATE_ALLOWFOR_TITANVAMP`/80；`#MASTER_LIFERATE_FOR_TITANCALL`/10；`#TITAN_DAMAGE_SHARERATE`/90；`#PROB_DECREASE_ENDURANCE`/10；`#PROB_DECREASE_ARMOR_ENDURANCE_ATK`/20；`#PROB_DECREASE_ARMOR_ENDURANCE_DEF`/60；`#TITAN_MAINTAIN_TIME`/45000。
- 验收：`LingXuJie.TitanRule.Table`（`/Game/Data/DT_TitanRule` 14 行 + 14 锚点行逐字段 + 行名 = RuleName 去掉 `#` + 14 个不同名）、`LingXuJie.TitanRule.Reader`（`All()` 14 且排序首尾、`FindRule("#TITAN_MAINTAIN_TIME")`/`FindRule("TITAN_MAINTAIN_TIME")`/`FindRule("titan_maintain_time")` 同一行且值 45000、`PROB_DECREASE_ARMOR_ENDURANCE_ATK`=20、`GetValue("TITAN_DAMAGE_SHARERATE",0)`=90、未知规则返回 `-7`、未知/空为 `nullptr`）全 Success（`run_tests.sh` 39/39）。

### ItemRareOptionInfo — `Item_RareOptionInfo.bin`

- 来源：`client/Resource/Item_RareOptionInfo.bin`（version base `20150413`，AES-256-ECB 零密钥；源 1,822 B sha256 `03739d51…d176c3310b`，解码 1,799 B sha256 `1ba8b214…d65f9f09c`），严格 UTF-8，18 行 = 1 行表头（39 个 tab token：`@KIND` + 19 组（`Min`, 统计名），仅首组写 `GENGOL(Max)`，其余为裸名）+ 3 行单字段 `@` 分组 + 14 行 `#KIND`（每行 39 字段 = `#KIND` + 38 个整数）。统计 token（源顺序）：`GENGOL`、`MINCHUB`、`CHERYUK`、`SIMMEK`、`LIFE`、`NAERYUK`、`SHIELD`、`PHYATT`、`PHYDEF`、`FIRE_AT`、`EARTH_AT`、`IRON_AT`、`WATER_AT`、`TREE_AT`、`FIRE_DF`、`EATRH_DF`（原样拼写）、`IRON_DF`、`WATER_DF`、`TREE_DF`。分组：`@WEAPONS` 6 行（GUM..AMGI）、`@PROTECTOR` 3 行（DRESS/HAT/SHOES）、`@ACCESSARY` 5 行（RING..BELT）。值 532 个、26 个不同、范围 `0..7500`；第 j 个统计对应值列 `2j`（Min 列）/`2j+1`（Max 列）。**无消费方证据**：`lunaref_utf8`（116 文件）、`Docs`、`Reports`、源码搜 `RareOption`/`Item_RareOption`/`GENGOL`/`MINCHUB` 0 命中 → 属性含义/单位只按字面记录。
- 冻结：`Assets/Data/ItemRareOptionInfo.csv`（`Name,Kind,Section` + 19 组 `<STAT>_Min,<STAT>_Max`，41 列，行名 = 去掉 `#` 的 Kind，14 行，2087 B，sha256 `e3361451…6ce8cbd34`）；`Assets/Data/item_rare_option_info_schema.json`（`fields` Kind/Section + 38 列证据 + `header_tokens`/`stat_names`/`sections`/`kind_names` + `value_total=532/value_distinct=26/value_min=0/value_max=7500` + `kind_rows` 14 行明细 + `not_interpreted` + 源/解码 sha256，19802 B，sha256 `36ff8749…a3ffb491d`）；清单 `Assets/Data/authoritative_manifest.json` 的 `item_rare_option_info` 段。详见 `Docs/reports/LXJ-615-item-rare-option-info.md`。
- 资产：`/Game/Data/DT_ItemRareOptionInfo`（官方 `UDataTable`，行类型 `FLXJItemRareOptionInfoRow : public FTableRowBase`，见 `Source/LingXuJie/LXJItemRareOptionInfoTable.h`；`FString Kind` + `FString Section` + 19×2 个 `int32`：`GENGOL_Min`/`GENGOL_Max` … `TREE_DF_Min`/`TREE_DF_Max`，`Name` 为行名）。
- 运行时：`LXJItemRareOptionInfo`（`Source/LingXuJie/LXJItemRareOptionInfo.h/.cpp`）懒加载 `/Game/Data/DT_ItemRareOptionInfo.DT_ItemRareOptionInfo`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`StatNames()` 返回 19 个字面 token，`All()` 返回 14 条按 Kind 升序（首 `#AMGI`、末 `#SHOES`，每条 `Values` 38 个整数），`FindKind(const FString&)` 按 Kind 查（`#` 可省、忽略大小写、Trim），`FindStat(const FLXJItemRareOptionInfoDef&, const FString&, int32& OutMin, int32& OutMax)` 精确匹配字面 token（保留 `EATRH_DF` 拼写，`EARTH_DF` 不接受），`GetMin/GetMax(kind, stat, default)` 缺失返回默认值。**没有改任何玩法**：原型不读这张表。
- 关键行（客户端原值，非零属性对 Min/Max）：`#GUM`..`#GOONG`（@WEAPONS）`LIFE` 50/375、`NAERYUK` 25/188、`SHIELD` 60/450、`PHYATT` 10/150；`#AMGI` 追加 `FIRE_AT`/`EARTH_AT`/`IRON_AT`/`WATER_AT`/`TREE_AT` 各 15/225；`#DRESS`/`#HAT`/`#SHOES`（@PROTECTOR）`LIFE` 100/2500、`NAERYUK` 50/1250、`SHIELD` 120/3000、`PHYDEF` 20/375，`FIRE_DF`/`EATRH_DF`/`IRON_DF`/`WATER_DF`/`TREE_DF` 各 200/3750；`#RING`/`#CAPE`/`#NECKLACE`/`#ARMLET`（@ACCESSARY）`GENGOL`/`MINCHUB`/`CHERYUK`/`SIMMEK` 各 5/75；`#BELT` 同四属性 2/25、`LIFE` 150/6250、`NAERYUK` 75/3125、`SHIELD` 180/7500。未列出的属性对为 0。完整 14×38 矩阵见 `Assets/Data/ItemRareOptionInfo.csv`。
- 验收：`LingXuJie.ItemRareOptionInfo.Table`（`/Game/Data/DT_ItemRareOptionInfo` 14 行 + 5 锚点行 Kind/Section/38 列逐值 + 行名 = Kind 去掉 `#` + 14 个不同 kind + 分组行数 6/3/5）、`LingXuJie.ItemRareOptionInfo.Reader`（`StatNames()` 19 且含 `GENGOL`/`EATRH_DF`/`TREE_DF`、`All()` 14 且首 `#AMGI`/末 `#SHOES`、`Values.Num()==38`、`FindKind("#GUM")`/`FindKind("GUM")`/`FindKind("gum")` 同一行、`FindStat` BELT `LIFE`=150/6250、`SHIELD`=180/7500、AMGI `FIRE_AT`=15/225、`GENGOL`=0/0、DRESS `EATRH_DF`=200/3750、`EARTH_DF` 不接受、未知 stat/kind/空为 false/nullptr、`GetMin/GetMax` 命中与 `-7` 默认回退）全 Success（`run_tests.sh` 41/41）。

### SkillTree — `skillTree.bin`

- 来源：`client/Resource/skillTree.bin`（version base `20040308` simple 容器；源 792 B sha256 `3d691d13…e6713a`，解码 778 B sha256 `e3301735…2e281c4`），严格 CP949（GBK 为乱码、UTF-8 解不开），30 行 × 6 个 tab 字段：`<韩文树名><TAB><基础技能 id><TAB><真版本技能 id><TAB>0<TAB>0<TAB>0`。30 个韩文树名互不相同且全为 Hangul 音节（`U+AC00..U+D7A3`），长度 3..7；尾 3 字段恒为 `0`，只进 schema 台账不进表；`SkillId` 30 个互异 `100..604`，`TrueSkillId` 30 个互异 `105..609`，两集合不相交。**配对规则**：对全部 30 行，`SkillList.bin` 里 `DisplayName(TrueSkillId)` 恰好等于 `U+771F`（"真"）+ `DisplayName(SkillId)`（30/30；如 100 苍松迎客 → 105 真苍松迎客、300 旋风斩 → 303 真旋风斩、310 无处藏身 → 308 真无处藏身、510 万箭齐发 → 508 真万箭齐发、604 银鞍照白马 → 609 真银鞍照白马）；60 个 id 全部在 `SkillList.bin` 命中（60/60）。**没有找到读取 `skillTree.bin` 的消费方源码**：`lunaref_utf8` 里 `SkillTree` 只在 UI 对话框（`cScriptManager`/`cWindowDef`/`cWindowManager` 的窗口类）与菜单注册，`"skillTree.bin"` 在 `lunaref_utf8` 与 client 二进制扫描 0 命中 → 「韩文名是招式树名、第二列是基础技能、第三列是 '真' 版本」只是字面 + 配对规则的结论，玩法语义未证。
- 冻结：`Assets/Data/SkillTree.csv`（`Name,TreeName,SkillId,TrueSkillId`，行名 = 基础技能 id，30 行，874 B，sha256 `fd08a012…d532eea`）；`Assets/Data/skill_tree_schema.json`（`fields` 3 列证据 + `tree_names`/`skill_ids`/`true_skill_ids`/`pair_rows` 30 行明细 + `pair_rule`/`pair_rule_rows=30`/`resolved_total=60` + `not_interpreted` + 源/解码 sha256，6918 B，sha256 `298e4db3…38d347`）；清单 `Assets/Data/authoritative_manifest.json` 的 `skill_tree` 段。详见 `Docs/reports/LXJ-616-skill-tree.md`。
- 资产：`/Game/Data/DT_SkillTree`（官方 `UDataTable`，行类型 `FLXJSkillTreeRow : public FTableRowBase`，见 `Source/LingXuJie/LXJSkillTreeTable.h`；`FString TreeName` + `int32 SkillId` + `int32 TrueSkillId`，`Name` 为行名）。
- 运行时：`LXJSkillTree`（`Source/LingXuJie/LXJSkillTree.h/.cpp`）懒加载 `/Game/Data/DT_SkillTree.DT_SkillTree`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`All()` 返回 30 条按 `SkillId` 升序（首 100、末 604），`FindBySkillId(int32)` 按基础技能 id 查，`FindByTrueSkillId(int32)` 按真版本 id 查（返回同一行指针）。**没有改任何玩法**：原型技能栏/成长/HUD 不读它。
- 关键行（客户端原值）：`100,<韩文>,100,105`、`102,<韩文>,102,107`、`103→108`、`104→109`、`200→205`、`204→209`、`300→303`、`302→306`、`304→307`、`310→308`（真版本 id 不是简单 +5）、`402→407`、`403→408`、`500→504`、`503→507`、`510→508`、`600→605`、`603→608`、`604→609`。完整 30 行（含韩文树名）见 `Assets/Data/SkillTree.csv`。
- 验收：`LingXuJie.SkillTree.Table`（`/Game/Data/DT_SkillTree` 30 行 + 30 锚点行 SkillId/TrueSkillId/TreeName 长度/纯 Hangul + 行名 = 十进制 `SkillId` + 30 个韩文名互异 + 60 个 id 全在 `DT_Skill` 解析 + 30/30 满足 `DisplayName(真)` = `TCHAR(0x771F)` + `DisplayName(基础)`）、`LingXuJie.SkillTree.Reader`（`All()` 30 且按 `SkillId` 严格升序、首 100→105、末 604→609、310→308、`FindByTrueSkillId(308)`→310、`FindByTrueSkillId(303)`→300、`FindBySkillId(105)`/`FindByTrueSkillId(100)`/未知 id/0/-1 为 nullptr、`FindByTrueSkillId` 对 30 行全部回指同一行、30 对全部在 `DT_Skill` 解析）全 Success（`run_tests.sh` 43/43）。

## 已解码、未接入（列语义未证；只登记库存）

| 表 | 形状（行/最大列） | 字集 | 已知（证据等级） | 状态 |
| --- | --- | --- | --- | --- |
| `ItemList.bin` | 18075 / 61 | GBK | col0=id、col1=名称、col30=Part3DType、col32=模型下标等 8 列已验（`measured`）；其余列语义未证 | **已接入（DT_Item，LXJ-608）** |
| `MonsterList.bin` | 659 / 79 | GBK | 8 列已验（col0/1/6/27/28/29/44/45）；其余 71 列语义未证（col3 候选等级） | **已接入（DT_Monster，LXJ-609）** |
| `SkillList.bin` | 1907 / 151 | GBK | 5 列已验（col0/1/24/25/28）；其余 146 列语义未证（col3 候选等级、col69/82/95/108/121/134 后各 12 列候选成长数组等） | **已接入（DT_Skill，LXJ-611）** |
| `SkillOptionList.bin` | 27 / 21 | UTF-8 | 只有形状 | 未接入 |
| `JobSkillList.bin` | 2 / 44 | UTF-8 | `#HWAKUNG` / `#GEUKMA` 两行各 42 个技能 id，84/84 命中 SkillList；keyword 语义未证 | **已接入（DT_JobSkillList，LXJ-613）** |
| `TitanRule.bin` | 14 行 × 2 列 | UTF-8 | 14 条 `#NAME<TAB>整数` 规则，值 5..600000（11 个不同），名字仅字面自述、无消费方与单位证据 | **已接入（DT_TitanRule，LXJ-614）** |
| `Item_RareOptionInfo.bin` | 18 行（1 表头 + 3 `@` 分组 + 14 `#KIND`）× 39 列 | UTF-8 | 19 组 Min/Max 属性矩阵（`GENGOL`..`TREE_DF`，`EATRH_DF` 原拼写），532 个值、26 个不同、0..7500，属性含义/单位未证、无消费方证据 | **已接入（DT_ItemRareOptionInfo，LXJ-615）** |
| `skillTree.bin` | 30 行 × 6 列 | CP949（韩文） | 30 行 = 韩文树名 + 基础技能 id + 真版本技能 id + 3 个常数 `0`；`DisplayName(真)` = U+771F + `DisplayName(基础)` 30/30，60/60 命中 `SkillList.bin`，树名含义未证、无消费方源码 | **已接入（DT_SkillTree，LXJ-616）** |
| `Client/MonsterInfoInMap.bin` | 14 / 3 字段 | CP949（韩文） | MapId→韩文名→候选等级范围（inferred） | **已接入（DT_MonsterInMap，LXJ-610）** |
| `Client/ModList_M.bin` / `_W.bin` | 857 行 | UTF-8 | 首行 `man.chx`、次行 `855`，实际 855 个 `.mod` 条目 | 未接入 |
| `Client/PreLoadData.bin` | 26 行（15 `#MAPNUM` + 1 `#MAPEFFECT` + 10 `#EFFECT`） | CP949 | `#MAPNUM` 15 张图的预载怪物种类（179 引用/33 不同，179/179 命中 MonsterList）；`#MAPEFFECT`/`#EFFECT` 只在 schema 台账 | **已接入（DT_PreLoad，LXJ-612）** |
| `Client/CharMake_SelectOption.bin` | 8 / 26 | GBK | 选角选项（另有 UI 表管线 LXJ-577） | 已有管线 |
| `Client/HairList_M/W.bin`、`FaceList_M/W.bin` | 9 行 | UTF-8 | 8 项/性别 | 已有管线 |
| `Client/NpcChxList.bin` / `SFList.bin` / `Tooltipinfo.bin` / `ItemMixList.bin` / `PetList.bin` | 88 / 1338 / 26065 / 65312 / 138 | UTF-8 / GBK / 混合 | 只有形状 | 未接入 |

完整 110 条（含 sha256、字节数、mode、行列数）见 `Assets/Data/authoritative_inventory.json`。

## 证据覆盖与盲区

- 覆盖：110 个 `.bin` 的容器解码状态（校验和通过才记 decoded）；`characterExpPoint.bin` 100 行与 CSV/`DT_LevelExp` 资产逐值一致；进度组件单测按权威值驱动升级/上限/属性奖励。
- 覆盖（LXJ-608 增量）：`ItemList.bin` 严格 GBK 解出 18075×61 并逐列断言（id 唯一、名称非空、模型下标 0..854、Part3DType 直方图、价格关系行数），`Item.csv`/`item_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_Item` 18075 行 + 7 锚点行字段逐值；`LXJItems` 目录名称/类型/价格来自该表。
- 覆盖（LXJ-609 增量）：`MonsterList.bin` 严格 GBK 解出 659×79 并逐列断言（id 唯一 1..836、名非空、`.chx` 全 659、col27 为 `-1`(9) 或 `.beff`(650)、col28/29 全 `.beff`、技能非零 572 且全部命中 `SkillList.bin` 1907 个 id、技能零行 87、名 448 不同、模型 321 不同），`Monster.csv`/`monster_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_Monster` 659 行 + 7 锚点行 8 列逐值；`LXJMonsters` 读表与 `GetMonsterDisplayName()` 来源可测。
- 盲区：① 容器解码通过 ≠ 列语义正确；除 LevelExp 与 ItemList/MonsterList 已证列外，列义未证，不能直接进玩法（ItemList col13/14/15/33/34/46、MonsterList col3/11/12/15/16/18–23 只是数值规律）；② 35 张 blocked 表需研究区给出密钥来源后再解；③ HUD 的 `float` 显示接口对 >2^24 的数值按 float 显示（内部 `double` 判定是精确整数）；④ 未做 Shipping 打包验证，未验证真实 PIE 画面（单测与表资产已验）；⑤ `Item.csv`/`Monster.csv` 为 UTF-8 中文名，Canvas HUD 用 `GEngine->GetSmallFont()` 绘制时的字形显示未做 PIE 截图确认；⑥ 原型攻击/生命加成、掉落概率与灵石数量仍是原型值；`spirit_stone` 无权威行保留原型名；⑦ 原型怪物 `ALXJSpiritBeast`/`ALXJEvilCultivator` 仍用原型数值与外观，未绑定 `MonsterId`（默认 0）、未渲染 `.chx`、未接 `Skill1/Skill2` 或 `.beff` 特效；`MonsterInfoInMap.bin`（14 行 CP949）未接入。
- 覆盖（LXJ-610 增量）：`Client/MonsterInfoInMap.bin` 严格 CP949 解出 14×3 并断言（MapId 唯一 2..70、名非空、字段 2 恰 2 整数且 lo<=hi、14 个 MapId 都有 `Map/<id>.ttb` 与 `Map/Map<id>.bmhm`），`MonsterInMap.csv`/`monster_in_map_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_MonsterInMap` 14 行 + 14 锚点行逐字段；`LXJMonsterInMap::All()/FindMap()` 来源可测。
- 盲区（LXJ-610 增量）：⑧ `RangeMin/RangeMax` 的「候选等级范围」解释是 `inferred`，没有反编译/服务端证据，未接入任何玩法（`ALXJMonster`/地图生成/HUD 不读它），要证明它还得找 `MonsterInfoInMap` 的读取方或实测；⑨ 地图名是 CP949 韩文原名，未做中文本地化；⑩ 17 号图不在表内，原型场景仍无权威地图→等级绑定；⑪ 未跑 PIE 画面确认（单测已验）。
- 覆盖（LXJ-611 增量）：`SkillList.bin` 严格 GBK 解出 1907×151 并断言（id 唯一 1..16005、名非空、1433 不同、304 个 `?` 名、`.MOD` 名 886、col24/25/28 为 `0` 或 `.beff` 且行数/去重数 305/63、1655/1001、280/18），`Skill.csv`/`skill_schema.json`/manifest 与源逐字节重算一致；与 `MonsterList`（572/572）、`JobSkillList`（84/84）、`skillTree`（60/60）外键交叉命中；`/Game/Data/DT_Skill` 1907 行 + 8 锚点行逐字段；`LXJSkills::All()/FindSkill()` 来源可测。
- 盲区（LXJ-611 增量）：⑫ SkillList 数值列（等级/范围/冷却/成长/伤害等）语义无客户端源码/文档证明，只在 schema 作 `candidate_*`；`skillTree.bin` 与 col149、`SkillOptionList.bin` 与 10800..10826 的关系未证，未接入；⑬ 1081 个 `.beff` 中 111 个在 `client/Resource/EffectScript` 找不到同名文件（原因未查明）；⑭ 原型技能数值/冷却/范围/快捷键仍为原型值（`ULXJCombatComponent`），未读 `DT_Skill`。
- 覆盖（LXJ-612 增量）：`Client/PreLoadData.bin` 严格 CP949 解出 26 行并分类断言（`#MAPNUM` 15 / `#MAPEFFECT` 1 / `#EFFECT` 10），15 行 `#MAPNUM` 的 `MonsterCount` 与列表长度逐行相等、`MonsterIds` 179/179 命中 `MonsterList.bin`、15 个 MapId 与 `Map/<id>.ttb`/`Map<id>.bmhm` 15/15 交叉命中，`PreLoad.csv`/`preload_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_PreLoad` 15 行 + 5 锚点行逐字段 + 全表行名 = 十进制 MapId；`LXJPreLoad::All()/FindMap()` 来源可测。
- 盲区（LXJ-612 增量）：⑮ `DT_PreLoad` 的语义是「该地图预载的怪物种类（.chx）」，不是地图刷新/投放配置（系数/坐标/NPC/时间/刷新点均无数据），未接入任何玩法（17 号图怪物生成仍不读它）；⑯ `#MAPEFFECT`/`#EFFECT` 的读取方解释只到 `named` 级，10 个全局 `.chx` 与 9 个 `eff_boss01_*.chx` 在 `client/Resource/EffectScript`（只存 `.beff`）找不到同名文件（原因未查明），只在 `preload_schema.json` 台账；`ePreLoad_Monster = 0` 枚举值与 `Kind[ePreLoad_Item]`/`GetPreLoadItemlist()` 在文件中无对应行，未证、未接；⑰ 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
- 覆盖（LXJ-613 增量）：`JobSkillList.bin`（AES-256-ECB 零密钥）解码 443 字节并严格 UTF-8 解出 2 行，逐行断言 `#KEYWORD` 前缀、`SkillCount ==` 列出 id 数（42）、行内无重复 id、84 个 id 84 个不同且在 `1204..5059`、**84/84 命中 `SkillList.bin` 1907 个 id**、两行不相交；`JobSkillList.csv`/`job_skill_list_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_JobSkillList` 2 行 + 2 锚点行逐字段 + 全表行名 = 去掉 `#` 的 keyword；`LXJJobSkillList::All()/FindKeyword()` 来源可测。
- 盲区（LXJ-613 增量）：⑰ `#HWAKUNG`/`#GEUKMA` 的玩法语义未证（无读取方源码；只作字面 keyword 落表）；两行 42 个 id 的列出顺序是否含含义未证（输出保持客户端行内顺序）；该表未接入任何玩法（原型技能栏/成长/HUD 不读它）；⑱ 同批候选 `Jobskill.bin`（13×14）、`SkillOptionList.bin`（27×21）、`skillTree.bin`（30 行）等仍未接入，见下表；⑲ 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
- 覆盖（LXJ-614 增量）：`TitanRule.bin`（base 20040308 simple，501 B → 487 B）严格 UTF-8 解出 14 行逐行断言 `#UPPER_SNAKE` + 整数、规则名 14 个互不重复且按精确元组逐项匹配源顺序、值 14 个 / 11 个不同 / 5..600000；`TitanRule.csv`/`titan_rule_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_TitanRule` 14 行 + 5 个导入锚点行 + 测试 14 锚点行逐字段；`LXJTitanRule::All()/FindRule()/GetValue()` 来源可测。
- 盲区（LXJ-614 增量）：⑳ 规则名只是字面 `#UPPER_SNAKE` 自描述，含义与单位（毫秒/百分比/概率？）未证——`lunaref_utf8` 与 client 二进制扫描 0 命中，无消费方源码；该表未接入任何玩法（原型无泰坦/召回/吸血/耐久/护甲系统，未改数值/HUD/关卡）；㉑ 同批候选 `SkillOptionList.bin`、`Jobskill.bin`、`skillTree.bin`、`SkillAreaList.bin`、`Item_RareOptionInfo.bin`、`DealCashItem_N.bin`、`TitanPartsKind.bin`、`TitanUpgradeInfo.bin` 等仍未接入，见下表；㉒ 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
- 覆盖（LXJ-615 增量）：`Item_RareOptionInfo.bin`（base 20150413，AES-256-ECB 零密钥，1,822 B → 1,799 B）严格 UTF-8 解出 18 行：表头 39 个 token 逐 token 断言、3 个 `@` 分组、14 个 `#KIND` 精确元组、每行 39 字段、38 个值逐值整数解析、532 个值 / 26 个不同 / `0..7500`；`ItemRareOptionInfo.csv`/`item_rare_option_info_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_ItemRareOptionInfo` 14 行 + 5 个导入锚点行 + 测试 5 锚点行 38 列逐值 + 分组行数；`LXJItemRareOptionInfo::StatNames()/All()/FindKind()/FindStat()/GetMin()/GetMax()` 来源可测。
- 盲区（LXJ-615 增量）：㉓ 19 个属性代号（`GENGOL`/`MINCHUB`/`CHERYUK`/`SIMMEK`/`LIFE`/`NAERYUK`/`SHIELD`/`PHYATT`/`PHYDEF`/`FIRE_AT`..`TREE_AT`/`FIRE_DF`..`TREE_DF`）只在源表头作为字面 token 存在，单位（平值？百分比？）与玩法含义未证——无反编译消费方源码（`lunaref_utf8` 与项目文本搜 `GENGOL`/`RareOption` 0 命中）；`Min`/`Max` 配对只按表头字面列位置，`EATRH_DF` 拼写按字面保留；㉔ 该表未接入任何玩法（物品/掉落/装备随机属性都不读它，未改数值/HUD/关卡）；㉕ 同批候选 `SkillOptionList.bin`、`Jobskill.bin`、`skillTree.bin`、`SkillAreaList.bin`、`DealCashItem_N.bin`、`TitanPartsKind.bin`、`TitanUpgradeInfo.bin` 等仍未接入，见上表；㉖ 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
- 覆盖（LXJ-616 增量）：`skillTree.bin`（base 20040308 simple，792 B → 778 B）严格 CP949 解出 30 行 × 6 字段：每行韩文名非空且全为 Hangul 音节（`U+AC00..U+D7A3`）、30 个互异，尾 3 字段恒 `0`，`SkillId`/`TrueSkillId` 两列等于精确的 30 元组（`100..604` / `105..609`）且两集合不相交，60 个 id 60/60 命中 `SkillList.bin`，每行 `DisplayName(真) == U+771F + DisplayName(基础)` 30/30；`SkillTree.csv`/`skill_tree_schema.json`/manifest 与源逐字节重算一致；`/Game/Data/DT_SkillTree` 30 行 + 30 锚点行 + 测试 30 行逐字段；`LXJSkillTree::All()/FindBySkillId()/FindByTrueSkillId()` 来源可测。
- 盲区（LXJ-616 增量）：㉗ 没有找到读取 `skillTree.bin` 的消费方源码（`lunaref_utf8` 里的 `SkillTree` 只在 UI 对话框与菜单注册，`"skillTree.bin"` 文本 0 命中）——韩文树名的含义（招式树？职业分支？）、两列 id 是「基础 → 真」还是别的字面对应，只有字面 + `U+771F` 前缀规则作证；`U+771F` 规则是 `measured`（30/30），玩法语义仍是 `inferred`；㉘ 该表未接入任何玩法（技能栏/成长/HUD/战斗数值都不读它，未改数值/关卡）；㉙ 同批候选 `SkillOptionList.bin`、`Jobskill.bin`、`SkillAreaList.bin`、`DealCashItem_N.bin`、`TitanPartsKind.bin`、`TitanUpgradeInfo.bin`、`GuildLevel.bin` 等仍未接入；㉚ 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
