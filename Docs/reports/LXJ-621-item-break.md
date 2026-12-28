# LXJ-621 报告：`itembreak.bin` → `DT_ItemBreak`

- 卡：`Docs/tasks/LXJ-621-item-break.md`（data_tables，状态 in_progress → done）
- 结论：固定 CN2025 客户端 `client/Resource/itembreak.bin` 的 204 行 × 5 字段（严格 UTF-8，无表头）已冻结为
  CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_ItemBreak`，并提供只读 C++ `LXJItemBreaks`
  （`All()` 按 `ItemId` 升序 / `FindByItemId(int32)` / `FindByTargetItemId(int32)`）。
  `ItemId` 204 个互异（40003..61865，非升序）；`Kind` 恒 1；`Amount` 18 种取值（2..500，4:121、3:22、2:17、6:22、10:8、8:2、其余各 1），
  `TargetAmount` 恒等于 `Amount`；`TargetItemId` 38 个互异（40001..51510），全部命中 `DT_Item`，其中 30 个也是本表的 `ItemId` 行、
  8 个不是（40001,40002,50100,50200,50224,50464,50500,51510）；双端 item id 引用 408/408 命中 `DT_Item`。
  **未改任何玩法**；`Kind` 的含义与"高阶物品分解为低阶 × 数量"的业务语义（`hypothesis`）及方向均未证，无消费方源码。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\itembreak.bin`
- CMHFile version base `20230131`（aes-256-ecb-zero-key 模式，源 3950 B → 解码 3924 B）
- 源 sha256 `b248e78c1901d4c78ad7d1ef4332f54b5a8aafdbdbdf0412f9f8769a6dbaaf3f`
- 解码 sha256 `fb5bfa794a719c4335c4d608acf3dc33d7b161be15f260205667ab34d6867386`
- 编码：严格 UTF-8；204 行 × 5 个 tab 字段，无表头、无尾换行；字段全为非负整数
- 字段布局（按源列序，`measured`）：`ItemId / Kind / Amount / TargetItemId / TargetAmount`
- 探针：`Saved/AgentScratch/lxj621_probe.py`、`lxj621_itembreak_detail.py`（输出 `lxj621_itembreak_detail.txt`）、
  `lxj621_itembreak_stats.py`（输出 `lxj621_itembreak_stats.txt`）；均调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- `ItemId`：204 个互异，40003..61865（源顺序非升序），204/204 命中 `ItemList.bin`；行名 = 十进制 `ItemId`
- `Kind`：204 行全为 1
- `Amount`：18 种取值，2..500；直方图 `{2:17, 3:22, 4:121, 6:22, 8:2, 10:8, 15:1, 16:1, 25:1, 32:1, 50:1, 64:1, 80:1, 128:1, 150:1, 256:1, 280:1, 500:1}`
- `TargetAmount`：204/204 恒等于 `Amount`
- `TargetItemId`：38 个互异，40001..51510，全部命中 `ItemList.bin`；38 个中 30 个也是 `ItemId` 行、8 个不是
  （`40001, 40002, 50100, 50200, 50224, 50464, 50500, 51510`）；`ItemId` 与 `TargetItemId` 交集 30、永不相等
- 锚点行（ItemId, Kind, Amount, TargetItemId, TargetAmount）：
  `40003 → (40003, 1, 3, 40001, 3)`（灵魂石碎片:攻击型(E) → 攻击型(E)×3）；
  `50101 → (50101, 1, 2, 50100, 2)`（银线 → 线绒×2）；
  `50201 → (50201, 1, 2, 50200, 2)`（寒铁 → 钢铁×2）；
  `50465 → (50465, 1, 8, 50464, 8)`；`50472 → (50472, 1, 500, 50464, 500)`（武神徽章进阶石 → 星空石×500）；
  `50501 → (50501, 1, 10, 50500, 10)`（10万钱袋 → 1万钱袋×10）；
  `50510 → (50510, 1, 10, 50503, 10)`（1亿金块 → 1000万钱袋×10）；
  `50511 → (50511, 1, 10, 50510, 10)`；`51518 → (51518, 1, 256, 51510, 256)`（高阶原石+8 → 高阶原石×256）；
  `61865 → (61865, 1, 10, 50224, 10)`（龙灵珠进化石 → 龙心石×10）

### 1.2 交叉引用（`measured`）

- `ItemId` 204/204 命中 `ItemList.bin`；`TargetItemId` 204/204 命中 `ItemList.bin`；合计 408/408
- 消费方扫描：`lunaref_utf8`（116 文件）+ client 可执行文件扫描 `itembreak`/`ItemBreak` 0 命中
  （反编译源码/文档里没有读取这张表的代码）

## 2. 冻结产物

- `Assets/Data/ItemBreak.csv`：表头 `Name,ItemId,Kind,Amount,TargetItemId,TargetAmount`，行名 = 十进制 `ItemId`，
  204 行，4996 B，sha256 `83265591b949b29a2f5ee489ba9058decda0456cf5603df251495075463d7b5f`
- `Assets/Data/item_break_schema.json`：`fields` 5 列证据（`measured`）、`source_fields=5`、`source_lines=204`、`rows=204`、
  `item_id_min/max`、`kind_histogram`、`amount_min/max/histogram`、`target_item_id_min/max/histogram`、
  `target_item_ids_that_are_row_ids`（30）、`target_item_ids_not_row_ids`（8）、`rows_with_target_amount_equal_amount=204`、
  `cross_reference`（408/408）、`not_interpreted` 3 条、源/解码 sha256 provenance，4464 B，
  sha256 `f9ac6c9d22ec057b17a9c1ebc69c1aaa5625421f2cf691e6dfad1b7b642ccfd1`
- `Assets/Data/authoritative_manifest.json` 的 `item_break` 段（来源 sha256、行数、范围、列、note）
- `Content/Data/DT_ItemBreak.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_ItemBreak`（官方 `UDataTable`，行类型 `FLXJItemBreakRow : public FTableRowBase`）
- `Source/LingXuJie/LXJItemBreakTable.h`：`FLXJItemBreakRow { int32 ItemId/Kind/Amount/TargetItemId/TargetAmount; }`
  （5 个 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="ItemBreak")`）
- `Source/LingXuJie/LXJItemBreaks.h/.cpp`：`FLXJItemBreakDef` 同 5 字段；`LXJItemBreaks::All()`（204 条按 `ItemId` 升序）、
  `FindByItemId(int32)`、`FindByTargetItemId(int32)`（返回所有匹配行）；weak cache 懒加载 `/Game/Data/DT_ItemBreak.DT_ItemBreak`，
  缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJItemBreaksTests.cpp`（2 条测试）：
  - `LingXuJie.ItemBreak.Table`：`/Game/Data/DT_ItemBreak` 204 行；12 个锚点行（40003/40025/40051/50101/50201/50465/50472/50501/50510/50511/51518/61865）逐字段；
    行名 = 十进制 `ItemId`；204 个不同 `ItemId`；`Kind` 恒 1；`TargetAmount == Amount`；`ItemId != TargetItemId`；
    `ItemId` 与 `TargetItemId` 命中 `DT_Item` 204/204 各；38 个不同 `TargetItemId`；30 个目标 id 也是行 id；8 个非行目标 id 存在且不是行 id；
    `Amount` 范围 2..500、18 种取值与直方图锚点（2/3/4/6/10/500）
  - `LingXuJie.ItemBreak.Reader`：`All()` 204 且按 `ItemId` 严格升序；首 40003（1/3/40001/3）、末 61865（1/10/50224/10）；
    `FindByItemId` 对全部 204 条返回同一行；锚点 50101/50472/61865；`FindByTargetItemId(50464)` 8 行、`(50100)` 1 行、`(40003)` 0 行；
    未命中 0/40002/50100/61866/-1 返回 nullptr

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# ItemBreak : 204 rows, ItemId 40003..61865, Amount 2..500, targets 38 (40001..51510), item refs 408/408 (30 ids also rows)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_ItemBreak rows=204   （以及前十四张表逐表 PASS）

bash Tools/run_tests.sh
# completed=53 failed=0 / ALL TESTS PASSED
```

## 5. 偏差与返工

- 第一次 `run_tests.sh`（20:59）`completed=53 failed=1`：`LingXuJie.ItemBreak.Reader` 断言
  "unknown TargetItemId 40002 has no originating rows" 失败（实际 40002 有 25 条来源行，是 target 直方图里的真实数据）。
  修正：测试改用 `TargetItemId 40003`（40003 是本表 ItemId 行但不在 38 个 TargetItemId 里）断言 0 行。
- 修正后需重编（测试 .cpp 改动 → close → build → run_tests → restart → layout），受 3 次/60 分钟重启限流约束（20:08:05 那次 21:08:05 出窗）。

## 6. 盲区

- 没有消费方源码/文档证明 `itembreak.bin` 的读取方（`lunaref_utf8` 与 client 二进制扫描 0 命中）。
- `Kind` 恒 1 的含义以及 `(ItemId, TargetItemId, Amount/TargetAmount)` 的业务方向（分解/兑换/产出还是消耗）只是
  `not_interpreted`/`hypothesis`，不进玩法。
- 该表未接入任何玩法/UI/经济系统（未改数值/HUD/关卡）。
- 同批候选 `itemReinforceList.bin`、`UniqueItemMixList.bin`、`itemUpgradeList.bin` 等仍未接入。
- 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
