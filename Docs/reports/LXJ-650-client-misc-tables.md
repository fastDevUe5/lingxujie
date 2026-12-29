# LXJ-650 报告：PlusItemEffect、AvatarItemException、SMonsterList → DT_PlusItemEffect、DT_AvatarItemException、DT_SMonsterList（第 52–54 张权威表）

## 1. 源与解码（measured）

- 源文件（只读，固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`）：
  - `Resource/Client/PlusItemEffect.bin`：AES-256-ECB 零密钥（版本 base `20150413`），1742 B → 1728 B，严格 UTF-8 解码并逐字节重编码一致；72 行（6 空行、无表头）、CRLF、无尾随换行，共 126 个空白分隔 token；sha256 源 `26438a8fb2025ff1a833b737984ea3b0cb259a0261b52112f4bd4559d827ec12`，解码 `a91c588d5290b7bdf826c932cb779bd2efcbf4589320c8535e6c92b60daf2b9a`。
  - `Resource/Client/AvatarItemException.bin`：CMHFile version base `20040308`、`simple`，192 B → 178 B，严格 UTF-8；20 行（无表头、无空行）、CRLF、无尾随换行，2 个 tab 列；sha256 源 `e0ac9d886e0d7c6553df8fc713be868f4511904745b65add3e3510e892009158`，解码 `21c73b4c2b93ab848666b24584a45d26399f70fd5e565ca8c0420c39abffbc4f`。
  - `Resource/SMonsterList.bin`：同 `20040308`/`simple`，47 B → 33 B，严格 UTF-8；3 行（第 1 行 `2` 是声明数，2 行数据）、CRLF、无尾随换行，2 个 tab 列；sha256 源 `3a5ba0dffd1d3a954f7bc1a794710bc5de85570ef844df8af57fd45b4789eb11`，解码 `48324c50a0e6a5c456068e4fe95d710fa39aec07fd6e0996a86404e736f04d3d`。
- 复现探针：`Saved/AgentScratch/lxj650_probe.py/.txt`；交叉引用：`Saved/AgentScratch/lxj650_xref.txt`（client 5031 文件 / 2523792160 B + `.scratch/lunaref_utf8` 116 文件 / 1630873 B = 5147 文件 / 2525423033 B，三表名字面命中均为 0）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 首列 `Name` 为行名（十进制 id/序号），数据列按官方反编译加载器读法登记：

- `PlusItemEffect`（6 行，行名 `1..6`）：`Name,ItemType,ChxName1..ChxName20`（22 列）。
  - 加载器（`Saved/scratch/original_render_audit/GameResourceManager.cpp:3947-3983`）：每条记录 `GetWord()` 取 `wItemType`，随后循环 `MAX_PLUSITEM_EFFECT_NUM` 次 `GetString()` 读入 `szCHXName[i]`；126 token = 6 × (1 + 20)，故每条 20 个名字。
  - 数据：120 个名字（60 `m_*`、60 `w_*`；每个 ItemType 内 10 对 `m_/w_`，按 +10×3 对、+13×3 对、+16×4 对递增，6 种武器前缀 `gum/kwon/do/chang/gung/amki` 各一组）；`m_count=60`、`w_count=60`、`distinct_names=36`、名字长度 11..14。
- `AvatarItemException`（有效 19 行，行名=十进制 `ItemIndex`）：`Name,ItemIndex,Kind`（3 列）。
  - 加载器（`AppearanceManager.cpp:136-185`）：逐行 `GetDword()` 取 dwItemIndex、`GetDword()` 取 Kind；`dwItemIndex` 已存在时 `SAFE_DELETE` 并 `continue`（`:164-168`），**首条优先**。
  - 数据：源 20 行中 id `53226` 出现两次（源第 9 行 Kind=0、第 20 行 Kind=1），有效表保留 `53226→0`，丢弃源第 20 行（记录在 schema `dropped_rows`）；有效 `Kind` 分布 0×6、1×13。
- `SMonsterList`（2 行，行名=十进制 0 基 `EntryIndex`）：`Name,EntryIndex,LeadingValue,FileName`（4 列）。
  - 加载器（`GameResourceManager.cpp:1137-1158`）：先 `GetInt()` 取数量，再每行读一个整数后丢弃（`GetInt()` 未存）并 `LoadSMonsterInfo(i, GetString())`，`i` 为 0 基循环下标。
  - 数据：`(0, 0, sBoss001.bin)`、`(1, 1, sBoss002.bin)`；声明数 `2` 与 2 行一致。两张被引用文件 `Resource/sBoss001.bin`、`Resource/sBoss002.bin` 在固定客户端语料中不存在（探针实测）。

## 3. 交叉引用与消费方（measured）

- xref（5147 文件 / 2525423033 B）：三表名字面命中 0；`PlusItemEffect` 在 `Saved/scratch/original_render_audit` 命中 3 文件、`AvatarItemException` 1 文件、`SMonsterList` 2 文件。
- 消费方证据（工程保存的反编译副本）：
  - `GameResourceManager.cpp:3996-4006` `GetPlusItemEffectInfo(WORD wItemType)` 扫描匹配；`AppearanceManager.cpp:2381-2418` `SetPlusItemEffect` 在 `ItemGrade >= ePLUSITEM_EFFECT_10` 时 `wIndex = ItemGrade - ePLUSITEM_EFFECT_10`，取 `szCHXName[wIndex]`，按性别 `sprintf "m_%s"/"w_%s"` 后 `Init(...)` 并 `AttachWeapon`。
  - `AppearanceManager.cpp:652,690,763,1323` 调用 `GetAvatarItemExcetion(wItemIndex)` 并读取返回的 `AVATARITEM_EXCEPTION`。
  - `GameResourceManager.cpp:1159-1162,1164-1175` `GetMonsterListInfo`/`GetMonsterIndexForName`；`AppearanceManager.cpp:1689,1714,1804` 调用 `GetMonsterListInfo`。
- 运行时效果均**未证**（`not_interpreted` 已记）；`.chx` 文件存在性与格式未解释；未接入任何玩法/角色创建/外观/预加载系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：`/Game/Data/DT_PlusItemEffect`（6 行，8088 B）、`/Game/Data/DT_AvatarItemException`（19 行，3998 B）、`/Game/Data/DT_SMonsterList`（2 行，2561 B）。
- 行类型：
  - `FLXJPlusItemEffectRow : public FTableRowBase`（`Source/LingXuJie/LXJPlusItemEffectTable.h`；`int32 ItemType` + `FString ChxName1..ChxName20`）；
  - `FLXJAvatarItemExceptionRow : public FTableRowBase`（`Source/LingXuJie/LXJAvatarItemExceptionTable.h`；`int32 ItemIndex, Kind`）；
  - `FLXJSMonsterListRow : public FTableRowBase`（`Source/LingXuJie/LXJSMonsterListTable.h`；`int32 EntryIndex, LeadingValue` + `FString FileName`）。
- 只读访问层：`LXJPlusItemEffects`（`LXJPlusItemEffect.h/.cpp`）`All()` 按 `ItemType` 升序、`FindByItemType(int32)` 精确查找；`LXJAvatarItemExceptions`（`LXJAvatarItemException.h/.cpp`）`All()` 按 `ItemIndex` 升序、`FindByItemIndex(int32)`；`LXJSMonsterLists`（`LXJSMonsterList.h/.cpp`）`All()` 按 `EntryIndex` 升序、`FindByEntryIndex(int32)`。缺表报一次错误并返回空。**未改任何玩法。**
- 测试：`Source/LingXuJie/Private/Tests/LXJ650TablesTests.cpp`（6 条）：
  - `LingXuJie.PlusItemEffect.Table`：行数 6、逐行 `ItemType` 1..6、每行 20 个名字非空、前 10 个 `m_` 后 10 个 `w_`、名字前缀 `m_gum_`/`w_gum_` 等、行名=十进制 ItemType、越界/缺行。
  - `LingXuJie.PlusItemEffect.Reader`：All 6 行升序、`FindByItemType(3)` 命中、越界返回 nullptr。
  - `LingXuJie.AvatarItemException.Table`：行数 19、逐行 `ItemIndex` 与 `Kind`（硬编码 19 行期望）、53226→0 存在且唯一、越界/非数字行缺失。
  - `LingXuJie.AvatarItemException.Reader`：All 19 行升序、`FindByItemIndex(53226)` 返回 Kind=0、越界 nullptr。
  - `LingXuJie.SMonsterList.Table`：行数 2、行名 `0`/`1`、`EntryIndex 0/1`、`LeadingValue 0/1`、`FileName sBoss001.bin/sBoss002.bin`、越界/缺行。
  - `LingXuJie.SMonsterList.Reader`：All 2 行升序、`FindByEntryIndex(1)` 命中、越界 nullptr。
- 冻结产物：`Assets/Data/PlusItemEffect.csv` 1869 B sha256 `98dbd0dbdd4b4d3a6f69b7b4e9f86960eb0aff8714c71db6ea00f55ab65487a2`；`AvatarItemException.csv` 286 B `bdf0b68bec18ccf3760d2c1da74cdf7eab747ab0c2cfacb89aed7f99853a8518`；`SMonsterList.csv` 76 B `5d33d5cee74d36e50e733bfd50dfd300405f382e17e743082119d91325d6efea`；`plus_item_effect_schema.json` 12154 B `c6b5b652cbcb3aa5c34a7ba3b9fddecccdb93ccc3a2ce3ab8ad53a530d8d3aa7`；`avatar_item_exception_schema.json` 4657 B `d52680e345e278e27ebbe9a480cccc5959708c077542ff4b67d30335f40d28fa`；`smonster_list_schema.json` 5358 B `b83ada544639edb77a162e04cded4b0af9aea54e74596009902ec793aa981f5f`；`authoritative_manifest.json` 99163 B `9a0493bee16a4470b609cb151001fd88d13c4db62fad8f51751c6271cae10280`。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... plus_item_effect_rows=6 avatar_item_exception_rows=19 smonster_list_rows=2
bash Tools/build_all.sh --skip-level
# Result: Succeeded
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PlusItemEffect rows=6
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_AvatarItemException rows=19
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SMonsterList rows=2
# 54 条 AUTHORITATIVE_TABLE_IMPORT: PASS（54 张不同 DT_*）
bash Tools/run_tests.sh
# completed=119 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- `py Tools/authoritative_tables.py` 写出 CSV/schema/manifest；`--check` PASS（`plus_item_effect_rows=6 avatar_item_exception_rows=19 smonster_list_rows=2`）。
- `py Tools/editor_restart.py --action close --reason "LXJ-650 class layout: new FLXJPlusItemEffectRow + FLXJAvatarItemExceptionRow + FLXSMonsterListRow USTRUCTs for DT_PlusItemEffect, DT_AvatarItemException, DT_SMonsterList"`（10:51:25）→ `bash Tools/build_all.sh --skip-level` `Result: Succeeded`（10:51:40，一次通过）→ `Tools\EditorGuard.ps1 -Action restart`（MCP 10:52:02）→ `Tools\SetupLayout.ps1`（layout applied）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：第 1 次失败（`subprocess.CalledProcessError`：`openssl.exe` 返回 `3221225786` = `0xC000013A`，发生在 LevelExp/ItemMix 解码处，属外部工具瞬时退出），第 2 次成功：54/54 PASS（含 DT_PlusItemEffect 6 / DT_AvatarItemException 19 / DT_SMonsterList 2）；`Saved/Logs/lxj650_import.txt` 复核。
- `bash Tools/run_tests.sh` → `completed=119 failed=0` / `ALL TESTS PASSED`（10:53:55）；`Saved/Logs/tests.log` 中 6 条新测试均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0`；门禁：`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`、`harvest_skill.py --check` `class register is up to date`、`preflight.py` `PREFLIGHT: ready`。

## 6. 偏差与盲区

- 偏差：
  - 任务卡验收块原写期望 `completed=117 failed=0`，实际基线 LXJ-649 为 113 条、本卡新增 6 条，实测 `completed=119 failed=0`（卡已按实测更新）。
  - 任务卡所列 `GameResourceManager.cpp:1177-1370` 等为反编译副本行号，实际解码与消费方证据以当次探针与 schema `consumer_evidence` 为准。
- 盲区：
  - `PlusItemEffect` 的 `.chx` 名字运行时含义、`MAX_PLUSITEM_EFFECT_NUM` 的常量定义未在反编译语料中找到；`GetPlusItemEffectInfo` 调用链属 `SetPlusItemEffect`（外观）但运行时效果未证。
  - `AvatarItemException` 的 `Kind`（0/1）含义未证；`53226` 重复行按客户端加载器「首条优先」处理，未在游戏内验证。
  - `SMonsterList` 引用的 `Resource/sBoss001.bin`、`sBoss002.bin` 在固定客户端不存在，运行时填充行为未证。
  - 未接入玩法/UI；未重烤 Shipping；未跑 PIE 截图（本卡无视觉改动）。
