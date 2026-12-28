# LXJ-638 报告：AvatarEquip.bin → DT_AvatarEquip（第三十二张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\AvatarEquip.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20230131`，`aes-256-ecb-zero-key` 解码；源 **99934 B** sha256 `99633e86a224f44ca2d2fa3a2760957ee18b8eca83038266d77f43724c48708e` → 解码 **99915 B** sha256 `cfe6cc2188c109e590c2fb25edabb3dedbe2c35d6db669b6a5d3507e43f38eb8`。
- 字符：严格 UTF-8/ASCII（`utf-8` 解码成功、重编码逐字节相等，非 ASCII 字符 0）。
- 行：1745 行 × 26 个 tab 分隔规范非负十进制整数 token（每行均 26 个；无表头、无计数行、无空行），CRLF × 1744、无尾换行。
- 复现探针：`Saved/AgentScratch/lxj638_probe.py`（容器/解码，输出 `lxj638_probe.txt`）、`lxj638_columns.py`（26 列直方图，`lxj638_columns.txt`）、`lxj638_analyze.py`、`lxj638_anchors.py`、`lxj638_xref.py`。

## 2. 全 26 列（字面整数，语义 `not_interpreted`）

- `ItemId`（源列 0）：51107..65334，1745 个互异、升序、连续无缺口；CSV 行名 = 十进制 `ItemId`；1745/1745 命中 `DT_Item`（ItemList.bin 18075 行）。
- `Value1..Value25`（源列 1..25）：全部字面非负整数落表。
  - `Value1`（列 1）：`{0:47, 1:47, 2:1651}`。
  - `Value2`（列 2）：16 个互异值。
  - `Value11` / `Value12` / `Value13`（列 11/12/13）：1745 行恒为 1（常量列）。
  - `Value15`（列 15）：`{0:356, 1:1383, 3:6}`；`Value15==3` 的 6 行 = 51178、59617、61326、61366、61370、61444。
  - `Value5`（列 5）：仅 1 行等于 0（65173），其余 1744 行全为 1。
  - 其余列直方图完整写入 schema 的 `value_histograms`。
- 8 个锚点行（实测，26 列全值）：
  - `51107=(51107,2,17,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1)`
  - `51178=(51178,2,1,0,1,1,1,1,1,1,1,1,1,1,1,3,1,0,1,1,1,1,1,1,1,1)`
  - `51184=(51184,0,6,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1)`
  - `51185=(51185,1,6,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1)`
  - `52258=(52258,2,8,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1)`
  - `61246=(61246,2,6,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1)`
  - `63344=(63344,2,3,1,1,1,1,0,0,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1)`
  - `65334=(65334,2,1,0,1,1,1,1,1,1,1,1,1,1,1,0,1,0,1,1,1,1,1,1,1,1)`

## 3. 交叉引用与候选（measured）

- `client` + `.scratch/lunaref_utf8`（5139 文件、628370016 B）文本扫描 `AvatarEquip` / `AvatarEquip.bin` / `DT_AvatarEquip` **0 命中**；无消费方。
- 候选注释（未证）：`Value1=0` 的 47 行中 45 行 ItemList 名称含「男」；`Value1=1` 的 47 行中 45 行含「女」。只记入 `candidate_notes`，不当作语义。
- 同批候选 `FlagNpcInfo.bin`、`TitanBreakList.bin`、`ItemMixList.bin`、`TitanMixList.bin` 等仍未接入。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_AvatarEquip`（官方 `UDataTable`，1745 行；`Content/Data/DT_AvatarEquip.uasset` 1370709 B sha256 `66b0ac8cc8e64db4d0305bd8933f40aea52df1af481f676a045556ef6a5d8869`）。
- 行类型：`FLXJAvatarEquipRow : public FTableRowBase`（`Source/LingXuJie/LXJAvatarEquipTable.h`）：26 个 int32 UPROPERTY —— `ItemId`、`Value1..Value25`；`Name` 为行名（十进制 `ItemId`）。
- 运行时：`LXJAvatarEquips`（`Source/LingXuJie/LXJAvatarEquip.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_AvatarEquip.DT_AvatarEquip`，缺表报一次错误并返回空；`All()` 返回 1745 条按 `ItemId` 升序，`FindByItemId(int32)` 精确查。**未改任何玩法**：原型不读这张表。
- 测试：`LingXuJie.AvatarEquip.Table`（1745 行 + 行名 = 十进制 ItemId + 8 锚点行 × 26 token + ItemId 1745 互异 / 51107..65334 / Value1 直方图 / Value2 16 值 / Value11..13 恒 1 / Value15 直方图与六 id / Value5==0 仅 65173 / 越界行名 51106、65335）、`LingXuJie.AvatarEquip.Reader`（`All()` 1745 条升序 + `FindByItemId` 命中 51107/51178/63344/65334 + 未命中 0/51106/65335/-1）。
- 冻结产物：`Assets/Data/AvatarEquip.csv`（27 列 `Name,ItemId,Value1..Value25`，1745 行，108845 B，sha256 `0dc06dadbd3ed7efc8b05bbd83ac7180ef572057ce0e9696c8a87c213fdceb7a`）；`Assets/Data/avatar_equip_schema.json`（13040 B，sha256 `b6431d7281739eef077573af191ad862dd043e9f810e7ba70f28d6c2d7001997`）；`Assets/Data/authoritative_manifest.json`（56466 B，sha256 `65119d8b47e3cfa19fc0bb5611d4917ec21c7a9b01288c7689a92c0fe1e8cf6d`，`avatar_equip` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# AvatarEquip : 1745 rows, ItemId 51107..65334, 1745 distinct, ItemList 1745/1745, Value1 0:47/1:47/2:1651, Value2 16 distinct, Value15 0:356/1:1383/3:6
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... pet_list_rows=138 avatar_equip_rows=1745
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_AvatarEquip rows=1745
bash Tools/run_tests.sh
# completed=87 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：暂无。
- 盲区：
  - 没有找到读取 `AvatarEquip.bin` 的反编译消费方源码/文档（5139 文件 / 628370016 B 扫描 0 命中）；26 列语义、单位全部 `not_interpreted`。
  - `Value1` 与 ItemList 名称「男/女」字样的关联只是候选注释（各 45/47），未证；`Value11..13` 恒 1、`Value15==3` 六行只是字面记录。
  - 该表未接入任何玩法/UI/外观/装备/商城系统（未改数值/HUD/关卡）；未重烤 Shipping、未跑 PIE 截图（本卡无视觉改动）。
  - 同批候选 `FlagNpcInfo.bin`、`TitanBreakList.bin`、`ItemMixList.bin`、`TitanMixList.bin` 等仍未接入。

## 7. 最终验证（measured，2026-12-29）

- 04:12:36 `py Tools/editor_restart.py --action close --reason "LXJ-638 class layout: new FLXJAvatarEquipRow USTRUCT for DT_AvatarEquip"` 成功（`editor: closed`，限流前 60 分钟内 2 次可关）；`bash Tools/build_all.sh --skip-level` 04:12:44 → **Result: Succeeded** 04:12:57（exit 0，level skipped）；`Tools\EditorGuard.ps1 -Action restart` 04:13:18 **MCP server is listening on 127.0.0.1:8000**；`Tools\SetupLayout.ps1` 04:13:51 layout applied（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`（04:14:05）：**32 张表导入全部 PASS**，含 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_AvatarEquip rows=1745`（前 31 张幂等）；`Content/Data/DT_AvatarEquip.uasset` 1370709 B sha256 `66b0ac8cc8e64db4d0305bd8933f40aea52df1af481f676a045556ef6a5d8869`。
- `bash Tools/run_tests.sh`（04:14:33）：**completed=87 failed=0 / ALL TESTS PASSED**；`tests.log` 中 `LingXuJie.AvatarEquip.Table` 与 `.Reader` 均 `Result={Success}`，`Assertion failed` 0、`Result={Fail}` 0。
- `bash Tools/log_scan.sh`：**RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)**。
- 门禁（提交前）：`py Tools/authoritative_tables.py --check` PASS（`AvatarEquip : 1745 rows, ...`、`avatar_equip_rows=1745`，PASS 行 `files=110 decoded=75 blocked=35`）；`bash Tools/audit_tooling.sh` RESULT: clean；`py Tools/audit_data.py` outputs 115/115 hashes match + skill doc matches FIXED_PAYLOAD_17；`py Tools/harvest_skill.py --check` class register is up to date；`py Tools/retro.py check` RESULT: OK；`py Tools/preflight.py` PREFLIGHT: ready。
