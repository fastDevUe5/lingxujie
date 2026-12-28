# LXJ-617 报告：`DealCashItem_N.bin` → `DT_DealCashItem`

- 卡：`Docs/tasks/LXJ-617-deal-cash-item.md`（data_tables，状态 done）
- 结论：固定 CN2025 客户端 `client/Resource/DealCashItem_N.bin`（402 行，11 个 `#TAB` 区块、368 条 `#CASHITEM`，
  GBK，13 字段行）已冻结为 CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_DealCashItem`，
  并提供只读 C++ `LXJDealCashItems`（`All()` 按 `(TabIndex, Pos)` 升序、`FindByCashId(int32)`、
  `FindByTabAndPos(int32, int32)`）。368 条 `ItemIdx` 368/368 命中 `ItemList.bin`（315 个不同）。
  **未改任何玩法**；`pos`/`BuyRight`/`LimitKind`/`LimitCount` 的运行时语义与 `TabName` 的 `*…*`、`|` 格式未证。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\DealCashItem_N.bin`
- CMHFile version base `20230131`，AES-256-ECB zero key；源 25,342 B → 解码 25,320 B
- 源 sha256 `c571736eae29b4211e756d83ae29abc4a73e1a022016e1237c18eecc0f5e9af4`
- 解码 sha256 `a6f82523d6c43a16210b8659c815c5c0e7b7967d8e8bbcf02f425ffbd2007a2a`
- 编码：严格 GBK 可解；402 行 = 1 行注释表头 + 1 行空分隔 + 11 个区块（`#TAB<TAB>index<TAB>name`
  → 若干 `#CASHITEM` → `#TAB_END`，区块间空行分隔）
- 表头 13 个 token（loader 逐 token 断言）：
  `//TAB(0~11)`、`CashID`、`pos(0~149)`、`ItemIdx`、`Count`、`Name(Line1)`、`Name(Line2)`、
  `CashPrice`、`CouponPrice`、`OriginalPrice`、`BuyRight`、`LimitKind`、`LimitCount`
- 每条 `#CASHITEM` 13 个 tab 字段：`#CASHITEM`、`CashID`、`pos`、`ItemIdx`、`Count`、
  `Name(Line1)`、`Name(Line2)`、`CashPrice`、`CouponPrice`、`OriginalPrice`、`BuyRight`、
  `LimitKind`、`LimitCount`

### 结构断言（全部 `measured`，loader 逐行强校验）

- 11 个 tab（0..10），每 tab 行数 `13/3/8/29/21/63/40/74/62/33/22`（合计 368）；
  每 tab 内 `pos` 唯一且 `min=0`，`pos` 最大值 `13/6/10/44/34/67/53/84/69/44/35`（总体 0..84，表头声明 `0~149`，有空位）
- `CashID` 368 个唯一，`150461010..261139001`；行名 = 十进制 `CashID`
- 11 个 tab 标签互不相同：`*最高优惠*`、`*限时特卖*`、`福缘阁`、`组合|强化`、`成长|消费`、`符文`、
  `卷轴`、`头饰`、`服饰`、`面具`、`宠物`（`*…*` 与 `|` 按字面保留，不当作格式指令）
- `CashPrice>0` 290 行；`CouponPrice>0` 78 行；二者恰好一个 >0（368/368）；`CashID` 首位 `1` ↔ `CashPrice>0`、
  首位 `2` ↔ `CouponPrice>0`（368/368）
- `OriginalPrice` 与 `BuyRight` 全 368 行为 0（保留列，含义未证）
- `LimitKind` ∈ {0,1,3,9}；`LimitKind==0` ⇔ `LimitCount==0`（350 行 0 / 18 行非零）；`LimitCount` ∈ {0,1,3,5,10,20}
- `Count` 直方图 `{1:346, 5:1, 10:19, 50:1, 100:1}`
- `ItemIdx` 368/368 命中 `ItemList.bin`，315 个不同
- 名称关系：`NameLine1` 是 `ItemList.DisplayName` 的前缀 368/368；与 `DisplayName` 相等 65 行；
  `NameLine1 + NameLine2` 相等 292 行；`NameLine2 == "NONE"` 39 行，去掉 `NONE` 后相等 331 行
  （`NameLine2` 常带数量/限购文案，如「(10个)」「每个账号限购5次」，拼接方式未解释）

### 关键锚点行（客户端原值）

| CashID | Tab | Pos | ItemIdx | Count | NameLine2 文本 | Cash | Coupon | LimitKind | LimitCount |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 160966001 | 0 | 0 | 60966 | 1 | 每个账号限购1次 | 2200 | 0 | 9 | 1 |
| 260969001 | 0 | 10 | 60969 | 1 | 每日限购1次 | 0 | 385 | 1 | 1 |
| 260626001 | 0 | 13 | 60626 | 1 | 每日限购1次 | 0 | 245 | 1 | 1 |
| 162196001 | 1 | 0 | 62196 | 1 | 每日20个 | 550 | 0 | 1 | 20 |
| 162196100 | 1 | 6 | 62196 | 100 | (100个)每日20个 | 53000 | 0 | 1 | 20 |
| 153900001 | 3 | 30 | 53900 | 1 | NONE | 980 | 0 | 0 | 0 |
| 153905001 | 3 | 44 | 53905 | 1 | — | 12070 | 0 | 0 | 0 |
| 160500050 | 4 | 16 | 60500 | 50 | (1个，共50个) | 2500 | 0 | 0 | 0 |
| 161466005 | 4 | 21 | 61466 | 5 | (5个) | 880 | 0 | 0 | 0 |
| 260501010 | 4 | 34 | 60501 | 10 | — | 0 | 1000 | 0 | 0 |
| 261100001 | 7 | 84 | 61100 | 1 | — | 0 | 795 | 0 | 0 |
| 260780001 | 10 | 35 | 60780 | 1 | NONE | 0 | 1134 | 0 | 0 |

逐行原值（含 UTF-8 中文 `TabName`/`NameLine1`/`NameLine2`）见 `Assets/Data/DealCashItem.csv`。

## 2. 冻结产物

- `Assets/Data/DealCashItem.csv`：`Name,CashId,TabIndex,TabName,Pos,ItemIdx,Count,NameLine1,NameLine2,CashPrice,CouponPrice,OriginalPrice,BuyRight,LimitKind,LimitCount`，
  行名 = `CashID`，368 行，30,942 B，sha256 `cfec1d455bcb2515849dc4f7bffe8e6993d8f4657958b2ced4c0351d412a5688`
- `Assets/Data/deal_cash_item_schema.json`：`fields` 14 列证据（`measured`）+ `tabs` 11 条明细（行数/`pos` 范围/CashID 范围）+
  `price_relation`/`limit_relation`/`name_relation`/`count_histogram` + `source_header` +
  `not_interpreted` + 源/解码 sha256，7,550 B，sha256 `84c6cb521f0f6ae83e377b3a19601f74170b35127e784dde8d7b55060fad725d`
- `Assets/Data/authoritative_manifest.json` 的 `deal_cash_item` 段（asset_path、CSV/schema sha256、columns、rows、tab_names、
  tab_rows、cash_id_min/max、item_refs_resolved=368、note、provenance）
- `Content/Data/DT_DealCashItem.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建，176,255 B）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_DealCashItem`（官方 `UDataTable`，行类型 `FLXJDealCashItemRow : public FTableRowBase`）
- `Source/LingXuJie/LXJDealCashItemTable.h`：`FLXJDealCashItemRow { int32 CashId; int32 TabIndex; FString TabName;
  int32 Pos; int32 ItemIdx; int32 Count; FString NameLine1; FString NameLine2; int32 CashPrice; int32 CouponPrice;
  int32 OriginalPrice; int32 BuyRight; int32 LimitKind; int32 LimitCount; }`（`Name` 列是行名，不是属性）
- `Source/LingXuJie/LXJDealCashItems.h/.cpp`：`FLXJDealCashItemDef` + `LXJDealCashItems::All()`（368 条按
  `(TabIndex, Pos)` 升序，`CashId` 兜底）、`FindByCashId(int32)`、`FindByTabAndPos(int32, int32)`；
  weak cache 懒加载 `/Game/Data/DT_DealCashItem.DT_DealCashItem`，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJDealCashItemTests.cpp`：
  - `LingXuJie.DealCashItem.Table`：368 行 + 15 锚点行 14 字段逐值 + 行名 = `CashId` 字符串 + 368 个 `CashId` 互异 +
    11 个 tab 行数/`pos` 最大值/`pos` 唯一/tab 名 11 个互异与长度 + 11 个价格/限购/名称关系计数 +
    368/368 `ItemIdx` 在 `DT_Item` 解析（315 个不同）+ 名称前缀/相等关系计数（368/65/292/331/39）
  - `LingXuJie.DealCashItem.Reader`：`All()` 368 且按 `(TabIndex, Pos)` 严格升序、首 `160966001`（tab0 pos0）/
    末 `260780001`（tab10 pos35）、`FindByCashId` 与 `FindByTabAndPos` 对 368 行全部回指同一元素、
    4 个锚点行逐字段（160966001/260969001/162196100/260780001）、`FindByTabAndPos(0,13)`→260626001、
    `(7,84)`→261100001、`(4,0)`→160100001、9 个未命中用例（999999999/0/-1、tab 11/-1、pos 149/-1、
    tab1 pos7、tab0 pos14）为 nullptr
- 未改原型玩法数值、关卡、HUD、其它十张表行为

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# DealCashItem : 368 rows, CashID 150461010..261139001, tabs 11, ItemIdx refs 368/368 (distinct 315)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368
py Tools/editor_restart.py --action close --reason "LXJ-617 class layout: new FLXJDealCashItemRow USTRUCT for DT_DealCashItem"
# recorded close 18:46:44（窗口已到期；近 60 分钟第 2 次 close）
bash Tools/build_all.sh --skip-level
# Result: Succeeded (18:47:04)
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart
# MCP server is listening on 127.0.0.1:8000 (18:47:24)
powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1
# layout applied
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLES: PASS ... deal_cash_item_rows=368
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100 ... DT_SkillTree rows=30,
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_DealCashItem rows=368（十一张全 PASS）
bash Tools/run_tests.sh
# completed=45 failed=0 log=.../tests.log / ALL TESTS PASSED
# （tests.log：LingXuJie.DealCashItem.Reader Success、LingXuJie.DealCashItem.Table Success）
```

偏差记录（已修复）：首轮 `py Tools/authoritative_tables.py` 在 `load_deal_cash_item` 报
`Resource/DealCashItem_N.bin: line 17 #TAB_END is malformed or closes an empty tab` —— 源文件里
区块间的 `#TAB_END` 带 12 个空尾字段（13 字段），最后一行的 `#TAB_END`（第 402 行）是裸标签（1 字段）。
改成「裸标签或 13 字段且尾 12 字段全空」两种形态都接受后重跑通过（`Saved/AgentScratch/lxj617_dbg.py`、
`lxj617_dbg.txt` 是定位证据）。

## 5. 盲区（如实披露）

- **没有找到读取 `DealCashItem_N.bin` 的反编译消费方源码/文档**：`lunaref_utf8` 与客户端二进制扫描
  `DealCashItem`/`CASHITEM`/`CashID` 均无命中。列名来自文件自带注释表头（`measured` 字面），但
  `pos`（0..84，与表头 `0~149` 上限不一致，有空位）的布局语义、`BuyRight`（全 0）、`LimitKind`/`LimitCount`
  的运行时行为、`*最高优惠*`/`*限时特卖*` 星号含义、`Name(Line1)`/`Name(Line2)` 如何拼接展示都只是
  `inferred`/`not_interpreted` 台账，不进玩法。
- 未接入任何玩法/商城 UI/经济系统；未改数值、HUD、关卡、其它十张表行为。
- 本卡无视觉改动：未重烤 Shipping、未跑 PIE 截图。
- 同批候选 `SkillOptionList.bin`、`Jobskill.bin`、`SkillAreaList.bin`、`TitanPartsKind.bin`、`TitanUpgradeInfo.bin`、
  `GuildLevel.bin` 等仍未接入（见 `Docs/AUTHORITATIVE-TABLES.md` 的「已解码、未接入」表）。
