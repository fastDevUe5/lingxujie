# LXJ-651 报告：CharMake_SelectOption、SkinSelectItemList → DT_CharMakeSelectOption、DT_SkinSelectItemList（第 55–56 张权威表）

## 1. 源与解码（measured）

- 源文件（只读，固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`）：
  - `Resource/Client/CharMake_SelectOption.bin`：AES-256-ECB 零密钥（版本 base `20150413`），源 734 B → 解码 712 B，严格 GBK 解码并重编码一致；8 行、CRLF×7、无尾换行、tab 分隔；7 行 26 个 token（末尾空串保留）+ 1 行 `CMID_WeaponType` 20 个 token（无尾部空槽）；sha256 源 `9e81996a1ae4623cfb1e776c34d3a79d80636c663b55e1bdb643254a423268bf`，解码 `a15b8f2f07f29aeac2be9ef141b65ffc62c113126147c4bd5cede4186c7f859f`。
  - `Resource/SkinSelectItemList.bin`：CMHFile version base `20040308`、`simple`，源 1067 B → 解码 1053 B，严格 CP949 解码并重编码一致；24 行 × 6 个 tab token，CRLF×24，带尾随换行；sha256 源 `dcbc7923fe448de60519b6e725bd47c0d9c0d468a0f925c126377e051178c161`，解码 `36d1857add5630098f40dd04bf3b7a833577de4963b94a78557fb73f7242d342`。
- 复现探针：`Saved/AgentScratch/lxj651_probe.py/.txt`、`lxj651_probe2.txt`；交叉引用：`Saved/AgentScratch/lxj651_xref.txt`（client 5031 文件 / 2523792160 B + `.scratch/lunaref_utf8` 116 文件 / 1630873 B；`SelectOption` 命中 1 文件 `_Client_LUNA_interface_cScriptManager.cpp.txt`，`SkinSelectItemList` 0 命中；工程保存的反编译副本 `Saved/scratch/original_render_audit` 48 文件 / 4765393 B 中 `CharMakeManager.cpp` 命中 `SelectOption` 1 处、`GameResourceManager.cpp`/`.cp949.cpp` 命中 `SkinSelectItemList`/`SkinSelect` 各 2 处）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 首列 `Name` 为行名，数据列按源列顺序登记：

- `CharMake_SelectOption`（8 行，行名 = `OptionKey`）：`Name,OptionKey,OptionCount,Option1Name,Option1Value1,Option1Value2,…,Option8Name,Option8Value1,Option8Value2`（27 列）。
  - 源列 0 = `OptionCount`，源列 1 = `OptionKey`（如 `CMID_SexType`），其后 8 组 `(OptionName, Value1, Value2)`；源行 token 数 20 或 26（尾随空槽未写出），落表统一 8 槽，未用槽 `OptionNName=""`、`Value1=0`、`Value2=0`。
  - 数据：8 个 OptionKey 互异：`CMID_SexType`(count 2)、`CMID_ManHairType`(8)、`CMID_WomanHairType`(8)、`CMID_ManFaceType`(8)、`CMID_WomanFaceType`(8)、`CMID_ClothType`(1)、`CMID_BootType`(1)、`CMID_WeaponType`(6)；OptionCount 分布 `{1:2, 2:1, 6:1, 8:4}`，合计 42 槽、42 个名称互异；Value1 16 个不同值（`CMID_WeaponType` 6 槽 = 12050/14050/16050/18050/20050/22050，`CMID_ClothType` = 24250，`CMID_BootType` = 28250）；Value2 仅 `CMID_WeaponType` 非零（2/4/3/5/6/7）。
  - 消费方/加载器（`Saved/scratch/original_render_audit/CharMakeManager.cpp:148-229`）：`LoadUserSelectOption()` 循环 `num=GetInt(); ComboId=GetString(); num×(strName=GetString(), dwData=GetDword(), dwHelperData=GetDword())`，与表结构（count/key/三连槽）逐字段对应；`PATH_UOPTION` 宏定义未在反编译副本找到，`CharMake_SelectOption.bin` 路径链接为候选。
- `SkinSelectItemList`（24 行，行名 = 十进制 `Index`）：`Name,Index,SkinName,LimitLevel,EquipItem1,EquipItem2,EquipItem3`（7 列）。
  - 源列：Index、SkinName、LimitLevel、EquipItem1..3（数字顺序与 CSV 一致）；Index 1..24 连续；SkinName 24 个互异韩文 `…^s스킨^s세트`（`^s` 原样保留）；LimitLevel 14 个值 `[1,6,11,16,21,26,31,36,41,46,51,56,61,66]`；EquipItem1..3 共 72 个 id（每列 24 个递增：第一列 25000..25230 步长 10，第二列 23000..23230，第三列 27000..27230），72 个中 45 个命中 `ItemList.bin`，27 个不命中。
  - 消费方/加载器（`Saved/scratch/original_render_audit/GameResourceManager.cpp:2629-2681`）：`LoadNomalClothesSkinList()` 逐条 `dwIndex=GetDword(); szSkinName=GetString(); dwLimitLevel=GetDword(); 3×wEquipItem[i]=GetWord()`；`AppearanceManager.cpp:649,814,1154` 调用 `GetNomalClothesSkinList(...)`。

## 3. 交叉引用与消费方（measured）

- xref：client + `.scratch/lunaref_utf8` 中表名字面命中 `SkinSelectItemList` 0、`CharMake_SelectOption` 0（`SelectOption` 1 处为界面脚本）；工程反编译副本有上述加载器与调用（`CharMakeManager.cpp`、`GameResourceManager.cpp`、`AppearanceManager.cpp`）。
- 运行时效果均未证（`not_interpreted` 已记）；未接入任何玩法/角色创建/时装/外观/UI 系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：`/Game/Data/DT_CharMakeSelectOption`（8 行，9734 B，sha256 `1f355becead51e353a77e51570b9a38566972f8481b4b55cbacbd0bf1e9eee33`）、`/Game/Data/DT_SkinSelectItemList`（24 行，7816 B，sha256 `25b76b2bda7c840d6d03917de94c016b80475f7409518bfffb6cd22c7a70427a`）。
- 行类型：
  - `FLXJCharMakeSelectOptionRow : public FTableRowBase`（`Source/LingXuJie/LXJCharMakeSelectOptionTable.h`；`FString OptionKey`、`int32 OptionCount`、`FString Option1..8Name`、`int32 Option1..8Value1/Value2`）；
  - `FLXJSkinSelectItemListRow : public FTableRowBase`（`Source/LingXuJie/LXJSkinSelectItemListTable.h`；`int32 Index`、`FString SkinName`、`int32 LimitLevel`、`int32 EquipItem1..3`）。
- 只读访问层：`LXJCharMakeSelectOptions`（`LXJCharMakeSelectOption.h/.cpp`）`All()` 按 `OptionKey` 排序、`FindByOptionKey(const FString&)`（`Equals(..., ESearchCase::CaseSensitive)`，大小写敏感）；`LXJSkinSelectItemLists`（`LXJSkinSelectItemList.h/.cpp`）`All()` 按 `Index` 升序、`FindByIndex(int32)`。缺表报一次错误并返回空。未改任何玩法。
- 测试：`Source/LingXuJie/Private/Tests/LXJ651TablesTests.cpp`（4 条）：
  - `LingXuJie.CharMakeSelectOption.Table`：行数 8、3 个锚点行（CMID_SexType/CMID_WeaponType/CMID_ClothType）逐槽名称与 Value1/Value2、OptionCount、行名、缺行；
  - `LingXuJie.CharMakeSelectOption.Reader`：All 8 行、每行 8 槽、42 槽总数、3 锚点行、`FindByOptionKey` 大小写敏感与缺失返回 nullptr；
  - `LingXuJie.SkinSelectItemList.Table`：行数 24、锚点行 1/13/24 的 Index/SkinName/LimitLevel/EquipItem1..3、越界行 0/25 缺失；
  - `LingXuJie.SkinSelectItemList.Reader`：All 24 行升序、锚点行逐字段、`FindByIndex` 越界（0/25/-1）返回 nullptr。
- 冻结产物：`Assets/Data/CharMake_SelectOption.csv` 1346 B sha256 `e5d825273a3198b8b5014274af943080fb66d49f2b8e676ddce28f551b4242f1`；`char_make_select_option_schema.json` 16887 B `f56c2e55fab6a29439de2ba8978dd8ca54c8f81433ce37af7c6ea5f3a4054a50`；`SkinSelectItemList.csv` 1330 B `9a670ecb5735b0dde7cc9d554c95401db5ce578518b43e352f13c3024bd6caf6`；`skin_select_item_list_schema.json` 11054 B `0463280944038f75c7a90d8d148c3ce18fd8bffb16bfe663bbaa936579032f48`；`authoritative_manifest.json` 102902 B `5a4f519ad2465e695d6893ede6f710fd639814f18f2f9b5085c8395c9951c7db`。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... char_make_select_option_rows=8 skin_select_item_list_rows=24
bash Tools/build_all.sh --skip-level
# Result: Succeeded
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_CharMakeSelectOption rows=8
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkinSelectItemList rows=24
# 56 条 AUTHORITATIVE_TABLE_IMPORT: PASS（56 张不同 DT_*）
bash Tools/run_tests.sh
# completed=123 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- 初跑 `py Tools/authoritative_tables.py` 时锚点手写汉字三处错（`深绿芍药7`、`黑色龙簪7`、`杀戮3`），用 `Saved/AgentScratch/lxj651_diff_names.py` 定位、修正后 `--check` PASS。
- 关编辑器前 `py Tools/editor_restart.py --status`：60 分钟内 2 次（限 3）；`--action close --reason "LXJ-651 class layout: new FLXJCharMakeSelectOptionRow + FLXJSkinSelectItemListRow USTRUCTs for DT_CharMakeSelectOption, DT_SkinSelectItemList"` 成功；`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（11:23:25，一次通过）；`Tools\EditorGuard.ps1 -Action restart`（MCP 11:23:46 就绪）→ `Tools\SetupLayout.ps1`（layout applied）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：56/56 PASS（`DT_CharMakeSelectOption rows=8`、`DT_SkinSelectItemList rows=24`）。
- `bash Tools/run_tests.sh` → `completed=123 failed=0` / `ALL TESTS PASSED`；4 条新测试均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0`；门禁：`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`、`harvest_skill.py --check` `class register is up to date`、`preflight.py` `PREFLIGHT: ready`。

## 6. 偏差与盲区

- 偏差：任务卡验收块原写 `completed=123 failed=0`（基线 119 + 4），实测 123/123 一致；探针阶段锚点三处手写汉字错误已在工具修正后通过（不留偏差）。`CharMake_SelectOption` 源行有 20/26 两种 token 数，schema `source_columns` 记 26 并逐行保留源形态。
- 盲区：
  - `CharMake_SelectOption` 的 `PATH_UOPTION` 宏定义未找到，路径链接为候选；列语义（OptionCount/Value1/Value2）全部 `not_interpreted`。
  - `SkinSelectItemList` 的 `EquipItem1..3` 72 个 id 中 27 个不在 `ItemList.bin`；`SkinName` 的 `^s` 原样保留未作语义断言；LimitLevel 递增值的含义未证。
  - 两表未接入任何玩法/UI；未重烤 Shipping；未跑 PIE 截图（本卡无视觉改动）。
