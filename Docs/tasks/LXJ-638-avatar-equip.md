# 任务卡：LXJ-638（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`938d8707`（LXJ-637 收尾指针，工作提交 `8039368e`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/AvatarEquip.bin`（CMHFile base `20230131`，AES-256-ECB 零密钥解码，源 99934 B → 解码 99915 B，严格 UTF-8/ASCII 且重编码逐字节相等，1745 行 × 26 个 tab 分隔整数 token，CRLF × 1744、无尾换行、无表头）冻结为 `Assets/Data/AvatarEquip.csv` + `Assets/Data/avatar_equip_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_AvatarEquip`（`FLXJAvatarEquipRow : FTableRowBase`，1745 行，行名 = 十进制 `ItemId` 51107..65334），并提供只读 C++ 访问 `LXJAvatarEquips::All()`（`ItemId` 升序）与 `FindByItemId(int32)`。按 `PetBuffList`（LXJ-623）「全列落表、语义不解释」先例，把全部 26 列以字面整数暴露：`ItemId` 为列 0，列 1..25 命名为 `Value1..Value25`。

证据（`measured`，`Saved/AgentScratch/lxj638_probe.py` / `lxj638_columns.py` / `lxj638_analyze.py` / `lxj638_anchors.py` / `lxj638_xref.py` 实测）：
源 sha256 `99633e86a224f44ca2d2fa3a2760957ee18b8eca83038266d77f43724c48708e`、解码 sha256 `cfe6cc2188c109e590c2fb25edabb3dedbe2c35d6db669b6a5d3507e43f38eb8`（99915 B，1745 行，每行 26 个 token，CRLF × 1744，无尾换行，无表头，非 ASCII 字符 0）。
- `c0 ItemId`：51107..65334，1745 个互异、升序；1745/1745 命中 `DT_Item`（ItemList.bin 18075 行）；行名 = 十进制 `ItemId`。
- `c1 Value1`：`{0:47, 1:47, 2:1651}`；其中 `c1=0` 行 ItemList 名 45/47 含「男」；`c1=1` 行 45/47 含「女」。
- `c2 Value2`：16 个互异值（0..0 范围按实测直方图）。
- `c11 Value11`、`c12 Value12`、`c13 Value13`：全部 1745 行恒为 1（常量列）。
- `c15 Value15`：`{0:356, 1:1383, 3:6}`；`Value15==3` 的 6 行 = 51178、59617、61326、61366、61370、61444。
- `c5 Value5`：仅 1 行等于 0（65173）；其余全为 1。
- 各列直方图完整写入 `AvatarEquip_AVATAR_EQUIP_COLUMN_HISTOGRAMS` 与 schema 的 `value_histograms`。
- 8 个锚点行（实测，26 列全值）：51107=(51107,2,17,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1)；51178=(51178,2,1,0,1,1,1,1,1,1,1,1,1,1,1,3,1,0,1,1,1,1,1,1,1,1)；51184=(51184,0,6,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1)；51185=(51185,1,6,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1)；52258=(52258,2,8,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1)；61246=(61246,2,6,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1)；63344=(63344,2,3,1,1,1,1,0,0,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1)；65334=(65334,2,1,0,1,1,1,1,1,1,1,1,1,1,1,0,1,0,1,1,1,1,1,1,1,1)。
- 消费方：`client` + `.scratch/lunaref_utf8` 扫描 5139 文件、628370016 B，`AvatarEquip` / `AvatarEquip.bin` / `DT_AvatarEquip` 0 命中，无消费方；26 列语义均未证，全部写 `not_interpreted`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 679 节）
- `Tools/authoritative_tables.py`（`PET_LIST_*`、`PET_BUFF_LIST_*`、`load_pet_list`、`render_pet_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_pet_list_table`、`main`）
- `Source/LingXuJie/LXJPetListTable.h`、`LXJPetList.h/.cpp`、`Private/Tests/LXJPetListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-637-pet-list.md`、`Docs/tasks/LXJ-637-pet-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/AvatarEquip.csv`、`Assets/Data/avatar_equip_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJAvatarEquipTable.h`、`Source/LingXuJie/LXJAvatarEquip.h`、`Source/LingXuJie/LXJAvatarEquip.cpp`
- `Source/LingXuJie/Private/Tests/LXJAvatarEquipTests.cpp`
- `Docs/tasks/LXJ-638-avatar-equip.md`、`Docs/reports/LXJ-638-avatar-equip.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `AvatarEquip.bin` 接入玩法/外观/装备/商城；不把 `Value1..Value25` 解释为已验证数值（`Value1` 与名称男女字样的关联只记候选注释）；不改原型玩法数值、HUD、关卡与已接入三十二张表的行为。
- 不重烤 Shipping；不扩到其它表（FlagNpcInfo / TitanBreakList / ItemMixList / TitanMixList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJAvatarEquipRow`；重启限流 3 次/60 分钟，先查 `py Tools/editor_restart.py --status`；最近 close 03:09:56 / 03:21:35 / 03:59:55 → 解锁 = 最早一条 03:09:56 + 60 = 04:09:56，逐条滑出 L174）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`AVATAR_EQUIP_*` 常量（SOURCE/ROWS=1745/SOURCE_LINES=1745/SOURCE_COLUMNS=26/ITEM_MIN=51107/ITEM_MAX=65334/TABLE_NAME `DT_AvatarEquip`/CSV_COLUMNS `Name,ItemId,Value1..Value25`/ENCODING `utf-8`/VERSION_BASE 20230131/MODE/COLUMN_HISTOGRAMS/C15_TRIPLE_ITEM_IDS/C05_ZERO_ITEM_ID/VALUE1_GENDER_TOKENS/ANCHORS/FIELDS/CANDIDATE_NOTES/NOT_INTERPRETED）、`load_avatar_equip(items)`（严格 UTF-8 + 重编码相等、CRLF × 1744 无尾换行、1745 行 × 26 token、ItemId 1745 互异升序 51107..65334 且 1745/1745 ∈ ItemList、列 1..25 直方图、常量列 11..13、Value15==3 六行、Value5==0 仅 65173、Value1 gender token 计数、8 锚点行逐 token、provenance/stats）、`render_avatar_equip_csv()`、`render_avatar_equip_schema()`，接入 `render_manifest`（scope + `avatar_equip` 段）/ `build_outputs` / `status_line`（`avatar_equip_rows=1745`）/ `check_outputs`（`AvatarEquip : 1745 rows, ItemId 51107..65334, 1745 distinct, ItemList 1745/1745, Value1 0:47/1:47/2:1651, Value2 16 distinct, Value15 0:356/1:1383/3:6`）/ `import_avatar_equip_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJAvatarEquipTable.h`（`FLXJAvatarEquipRow`：`ItemId` + `Value1..Value25` 共 26 个 int32 UPROPERTY）、`LXJAvatarEquip.h/.cpp`（弱缓存 + 缺表报一次 + `All()` ItemId 升序 + `FindByItemId()`）、`Private/Tests/LXJAvatarEquipTests.cpp`（`LingXuJie.AvatarEquip.Table`：1745 行 + 行名=十进制 ItemId + 8 锚点行 × 26 token + ItemId 1745 互异 / 51107..65334 / Value1 直方图 / Value2 16 值 / Value11..13 恒 1 / Value15 直方图与六 id / Value5==0 仅 65173 / 越界行名 51106、65335；`LingXuJie.AvatarEquip.Reader`：`All()` 1745 条升序 + `FindByItemId` 命中（51107/51178/63344/65334）/未命中（0/51106/65335/-1））。
3. 等限流解锁（≥04:09:56）→ `py Tools/editor_restart.py --action close --reason "LXJ-638 class layout: new FLXJAvatarEquipRow USTRUCT for DT_AvatarEquip"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_AvatarEquip` 并核对前三十二张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-638-avatar-equip.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十二张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj638_handoff.json`。

## 验收命令与期望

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

## 覆盖范围与盲区

- 覆盖：`AvatarEquip.bin` 解码逐字节可复现（源/解码 sha256 冻结、AES-256-ECB 零密钥、UTF-8 重编码相等）、1745 行 × 26 token 完整解析、26 列逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 1744 无尾换行、ItemId 1745 互异升序 51107..65334、行名 = 十进制 ItemId、ItemList 1745/1745 命中、Value11..13 恒 1、Value15 六行、Value5 仅 65173 为 0、8 锚点行 × 26 token；`not_interpreted` 台账。
- 盲区：**没有找到读取 `AvatarEquip.bin` 的反编译源码/文档**（扫描 0 命中）；26 列语义（含 `Value1` 与「男/女」名称的关联）未证；外观/装备/商城系统未回接；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj638_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj638_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 工作提交：见 `git log -1`（LXJ-638）；NEXT-SESSION 第 680 节。
- 验收：`authoritative_tables.py --check` PASS（`avatar_equip_rows=1745`）；uepy 32/32 PASS 含 `DT_AvatarEquip rows=1745`；`run_tests completed=87 failed=0`；`log_scan RESULT: 0`；`preflight READY`。
- 产物：`AvatarEquip.csv` 108845 B、`avatar_equip_schema.json` 13040 B、`DT_AvatarEquip.uasset` 1370709 B（sha256 见报告第 4 节）。
- 偏差与风险：26 列语义/消费方未证（`not_interpreted`）；未接玩法、未重烤 Shipping。
