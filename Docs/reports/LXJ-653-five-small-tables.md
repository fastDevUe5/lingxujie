# LXJ-653 报告：五张极小权威表 → DT_BRTList_N / DT_WeatherEffect / DT_IllusionMaterial / DT_PyogukListInfo / DT_HideItemLock（第 58–62 张）

## 1. 源与解码（measured）

固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`（只读）。复现探针：`Saved/AgentScratch/lxj653_probe.py` → `lxj653_probe.txt`。

| 表 | 源路径 | version_base / mode | 源 → 解码 | 编码 / 行尾 | 行 × 源列 | sha256 源 / 解码 |
| --- | --- | --- | --- | --- | --- | --- |
| BRTList_N | `Resource/Client/BRTList_N.bin` | 20150413 / aes-256-ecb-zero-key | 46 → 28 B | 仅严格 GBK（UTF-8、CP949 严格解码均 FAIL）；CRLF×4，无尾换行 | 5 × 1 | `3feee289a0dd38bf7faa8f5cefeca36887a96e9d1547948cb208ce51775e89e8` / `307f1d84c1a41d021eafff9d539034e3a2467ab9efb12840336d4f41024fb889` |
| WeatherEffect | `Resource/Client/WeatherEffect.bin` | 20040308 / simple | 34 → 20 B | UTF-8；CRLF×1，无尾换行 | 2 × 1 | `2c3fd28adcbeeb1ebb9d46249024218e7010499eee6322b13771105427675d2a` / `c3a3988550b0278b077cbaa772e363ab7b784ab680cb747d14efda33c86c69f1` |
| IllusionMaterial | `Resource/Client/IllusionMaterial.bin` | 20040308 / simple | 101 → 87 B | UTF-8；CRLF×1，无尾换行；tab 分隔 | 2 × 6 | `3c745180ca7a776bf7c7b5fd157c4931c41cf68f6184ade960ffd2e1e8f690be` / `2df00255693fc46881faac4c4c782d70114c0a39fe91f29b1a5ab1249158ec9b` |
| PyogukListInfo | `Resource/PyogukListInfo.bin` | 20150413 / aes-256-ecb-zero-key | 94 → 72 B | UTF-8；CRLF×4，无尾换行；单空格分隔 | 5 × 1（每行 2 整数） | `08001c2296a775a49dec4db273e01e82cc2cbd1a71713f488e061cada6bd43fa` / `22e11dcfc87001324f656975cef1164cce4d4f590f69ce1d2a0cfcc3458e0691` |
| hideitemlock | `Resource/hideitemlock.bin` | 20040308 / simple | 166 → 152 B | UTF-8；CRLF×21，无尾换行 | 22 × 1 | `c8f025a9a712dc98ecb381bf5589fef8fc80a0f99682d5c1a5c0d02f22317e1a` / `5ffcaa18c2cf50fdfbee150c086a7b2aff527ca5645793f77f703fb90bded689` |

## 2. 字段（字面值，语义 `not_interpreted`）

- `BRTList_N.csv`（5 行，`Name,EntryIndex,Label`，行名=十进制 0 基 EntryIndex 0..4）：`材料`、`恢复`、`商城`、`装备`、`其它`。
- `WeatherEffect.csv`（2 行，`Name,EntryIndex,EffectFile`，行名=0..1）：`Snow.chx`、`flower.chx`。
- `IllusionMaterial.csv`（2 行，`Name,EntryId,TextureFile,Empty2,ColorRGBA,Empty4,BlendMode`，行名=十进制 EntryId 1/2）：
  - `1,1,arrow_red.tga,,255 255 255 255,,ADDITIVE`、`2,2,arrow_blue.tga,,255 255 255 255,,ADDITIVE`（Empty2/Empty4 源为空串，schema 中列为 `Empty*`）。
- `PyogukListInfo.csv`（5 行，`Name,Value1,Value2`，行名=十进制 Value1）：`10000000/10000`、`50000000/100000`、`500000000/0`、`1000000000/0`、`4000000000/0`。
- `HideItemLock.csv`（22 行，`Name,ItemId`，行名=十进制 ItemId，升序）：`35001,35002,55301,55302,55303,55304,55331,55352,55354,55355,55357,55360,55362,55365,55371,55383,55386,55631,55632,55901,55902,55903`。
- 每表 schema 均含 `fields`（列出处/证据等级）、`anchor_rows`（全部行值为锚点）、`provenance`（size/sha/encoding/CRLF/mode）、`cross_reference`、`not_interpreted`。

## 3. 交叉引用与消费方（measured）

- 文本扫描 `client` + `Saved/scratch/original_render_audit` 共 5079 文件 / 2528557553 B，五表名（BRTList_N / WeatherEffect / IllusionMaterial / PyogukListInfo / hideitemlock）全部 0 命中。
- `WeatherEffect` 引用的 `Snow.chx`、`flower.chx` 与 `IllusionMaterial` 引用的 `arrow_red.tga`、`arrow_blue.tga` 在 client 目录不存在。
- `IllusionMaterial` 相关线索仅有 `Saved/scratch/original_render_audit/ModelRefManager.cpp:93 InitializeIllusionEffect`，不读该表。
- `hideitemlock` 与 `Assets/Data/Item.csv` 对照：22 个 ItemId 中仅 `35001`/`35002` 命中 ItemList（小呆呆/雷族后裔），其余 20 个缺失。
- 运行时语义全部 `not_interpreted`，未接入任何玩法/数值/界面。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：`/Game/Data/DT_BRTList_N`（5 行，2706 B，sha256 `4c8b1c27…`）、`DT_WeatherEffect`（2 行，2487 B，`83408e93…`）、`DT_IllusionMaterial`（2 行，2869 B，`26c27234…`）、`DT_PyogukListInfo`（5 行，2782 B，`f23764b9…`）、`DT_HideItemLock`（22 行，3545 B，`42b991e3…`）。
- 行类型：`Source/LingXuJie/LXJBRTListNTable.h`、`LXJWeatherEffectTable.h`、`LXJIllusionMaterialTable.h`、`LXJPyogukListInfoTable.h`、`LXJHideItemLockTable.h`（`FLXJ*Row : FTableRowBase`）。
- 只读层：`Source/LingXuJie/LXJBRTListN.h/.cpp`（`LXJBRTListN::All()`、`FindByEntryIndex(int32)`）、`LXJWeatherEffect.h/.cpp`（`FindByEntryIndex`）、`LXJIllusionMaterial.h/.cpp`（`FindByEntryId`）、`LXJPyogukListInfo.h/.cpp`（`FindByValue1(int64)`）、`LXJHideItemLock.h/.cpp`（`FindByItemId(int32)`）；读取官方 `UDataTable`（`LoadObject` + `GetRowMap()` + `FindRow`），缺表报一次错误并返回空目录/`nullptr`。
- 测试：`Source/LingXuJie/Private/Tests/LXJ653TablesTests.cpp`（10 条：`LingXuJie.BRTListN.Table/.Reader`、`WeatherEffect.Table/.Reader`、`IllusionMaterial.Table/.Reader`、`PyogukListInfo.Table/.Reader`、`HideItemLock.Table/.Reader`，断言行数与锚点、查找命中/缺行）。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... brt_list_n_rows=5 weather_effect_rows=2 illusion_material_rows=2 pyoguk_list_info_rows=5 hide_item_lock_rows=22

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_BRTList_N rows=5 等五表 PASS；62/62 张表 PASS

bash Tools/run_tests.sh
# completed=135 failed=0 / ALL TESTS PASSED

bash Tools/log_scan.sh
# RESULT: 0

py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- `saved/AgentScratch/lxj653_probe.py` 五表字节级探针通过（size/sha/encoding/行锚点）。
- 关编辑器前 `py Tools/editor_restart.py --status`：60 分钟内 2 次（限 3）；关闭编辑器后 `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（11:55:16–11:55:32，一次通过）；`Tools\EditorGuard.ps1 -Action restart` → MCP 8000 就绪，`Tools\SetupLayout.ps1` 布局应用。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：`AUTHORITATIVE_TABLES: PASS` + `AUTHORITATIVE_TABLE_IMPORT: PASS` 62/62（含 `DT_BRTList_N rows=5`、`DT_WeatherEffect rows=2`、`DT_IllusionMaterial rows=2`、`DT_PyogukListInfo rows=5`、`DT_HideItemLock rows=22`）。
- `bash Tools/run_tests.sh` → `completed=135 failed=0` / `ALL TESTS PASSED`（基线 125 + 新 10 条）。
- `bash Tools/log_scan.sh` → `RESULT: 0`；门禁：`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`、`harvest_skill.py --check` `class register is up to date`、`retro.py check` `RESULT: OK`。
- 产物：`Assets/Data/BRTList_N.csv`（77 B，`38a1b141…`）、`brt_list_n_schema.json`（3264 B，`f91d3322…`）、`WeatherEffect.csv`（55 B，`736b0cad…`）、`weather_effect_schema.json`（2930 B，`396ec028…`）、`IllusionMaterial.csv`（150 B，`d36ddbf1…`）、`illusion_material_schema.json`（3916 B，`283d06f3…`）、`PyogukListInfo.csv`（138 B，`67ce55f5…`）、`pyoguk_list_info_schema.json`（3374 B，`dd97ad19…`）、`HideItemLock.csv`（276 B，`58a50484…`）、`hide_item_lock_schema.json`（4432 B，`e2c78694…`）、`authoritative_manifest.json`（111145 B，`7bfdac07…`）。

## 6. 偏差与盲区

- 偏差：无验收偏差。生成器 `Saved/AgentScratch/gen_lxj653_cpp.py` 首跑因字符串占位符计数报错，经 `lxj653_fix_gen.py` 改为 token 替换后重跑通过；未改契约。
- 盲区：
  - 五表反编译消费方 0 命中，运行时语义全部 `not_interpreted`；`IllusionMaterial` 的 Empty2/Empty4 源为空串；`WeatherEffect` / `IllusionMaterial` 引用的资源文件不存在于 client。
  - `hideitemlock` 22 个 ItemId 中 20 个未在 ItemList 命中。
  - 反编译扫描仅覆盖已解出文本与反编译源码目录，未覆盖加密/压缩资源与运行时内存使用。
  - 未接入玩法/UI/命令系统；未重烤 Shipping；未跑 PIE 截图（本卡无视觉改动）。
