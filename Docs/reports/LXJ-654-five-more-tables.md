# LXJ-654 报告：五张小型权威表 → DT_EffectList / DT_KyungGongInfo / DT_ItemRandomboxCeiling / DT_ItemDragonBlessingOptionInfo / DT_MotionList（第 63–67 张）

## 1. 源与解码（measured）

固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`（只读）。复现探针：`Saved/AgentScratch/lxj654_probe.py`、`lxj654_probe2.py` → `lxj654_probe.txt`、`lxj654_probe2.txt`。

| 表 | 源路径 | version_base / mode | 源 → 解码 | 编码 / 行尾 | 行 × 源列 | sha256 源 / 解码 |
| --- | --- | --- | --- | --- | --- | --- |
| EffectList | `Resource/Client/EffectList.bin` | 20040308 / simple | 2605 → 2591 B | UTF-8（严格 roundtrip utf-8/gbk/cp949）；CRLF×131，带尾换行；131 物理行（末行为空） | 130 × 1 | `dfb38d09b860a81a8ef98358402cd98b951da42bd89bcf49942b719e35edc63d` / `a762d5b14d7f2e0a70b4380cb02930c909728317cedf9c73c84dab3925ff33b3` |
| KyungGongInfo | `Resource/KyungGongInfo.bin` | 20040308 / simple | 208 → 194 B | 严格 GBK/CP949（按 GBK 解码，韩文）；CRLF×4，无尾换行 | 5 × 9 | `65bebd576f930a9b73c0aa802d590a742fd4c5084babd82e9e5c6c3620305f62` / `9a9e6a78594adada35bbd935754d52ff01144ad4df12ba259e0a0c20370209b2` |
| ItemRandomboxCeiling | `Resource/ItemRandomboxCeiling.bin` | 20230131 / aes-256-ecb-zero-key | 638 → 609 B | 严格 GBK/CP949（韩文）；CRLF×17，无尾换行；18 非空行 = 10 注释行（含第 11–18 行注释样例）+ 3 空 tab 行 + 5 数据 directive | 5 × 5 | `31ce6de383e7a09aaeefb5ae4437106dea43a0627dff63f9a3a4d9dd238b2f00` / `0fabb4274b8381b0631130b0d42175806be3f3f4f4aa72cbe9785211a52263b7` |
| Item_DragonBlessingOptionInfo | `Resource/Item_DragonBlessingOptionInfo.bin` | 20230131 / aes-256-ecb-zero-key | 862 → 838 B | 严格 GBK/CP949（韩文）；CRLF×4，无尾换行 | 5 行（1 表头 + 4 数据 × 33 列） | `083452c6b8d2cb45c297412b6ed0bfe89f969a65f3a8136c2e27d70344f6c435` / `89c701f121b730202a1158f69a54801751ef1c5d0b619ce711be1bd5f932b41b` |
| motionList | `Resource/Client/motionList.bin` | 20040308 / simple | 65 → 51 B | 严格 UTF-8（roundtrip utf-8/gbk/cp949）；CRLF×3，带尾换行；首行计数 `2` + 2 条记录 | 2 × 2（另 1 计数头） | `1d0b2cd93c05e083ce09eb3fcd957696bbcc1ed8787b7abbd84d13308adc83c7` / `9204e37c28b596349609b2cd70cbf6497b1d3fad927751396ba497996e3badac` |

## 2. 字段（字面值，语义 `not_interpreted`）

- `EffectList.csv`（130 行，`Name,EntryIndex,EffectFile`，行名=十进制 0 基 EntryIndex 0..129）：130 个互异 `.chx`/`.mod` 文件名。锚点行：`0 become_h.chx`、`1 become_k.chx`、`2 eff_allfill.chx`、`63 eff_ex_hitt_01.chx`、`64 eff_ex_hitw_01.chx`、`126 effc016_c.chx`、`127 effc016_r.chx`、`128 effc016_v.chx`、`129 effc003.mod`。
- `KyungGongInfo.csv`（5 行，`Name,EntryId,DisplayName,Value2..Value8`，行名=十进制 EntryId 2600..2604）：`2600 신행백변 5 1 600 2500 -1 151 152`、`2601 제운종 7 1 750 2500 -1 154 155`、`2602 초상비 10 2 900 2000 -1 157 158`、`2603 허공답보 13 2 1050 1500 -1 160 161`、`2604 능공허도 15 3 1200 1000 -1 163 164`。
- `ItemRandomboxCeiling.csv`（5 行，`Name,LineNumber,Directive,Arg1..Arg4`，行名=指令名）：`RANDOMBOXIDX / 2 / RANDOMBOXIDX / 62196 / -1 / -1 / -1`、`CEILING_01_MAXCOUNT / 3 / CEILING_01_MAXCOUNT / 190 / -1 / -1 / -1`、`CEILINGITEM_01_1 / 4 / CEILINGITEM_01 / 62193 / 1 / 500000 / 4`、`CEILINGITEM_01_2 / 5 / CEILINGITEM_01 / 62195 / 1 / 500000 / 6`、`RANDOMBOXEND / 6 / RANDOMBOXEND / -1 / -1 / -1 / -1`（空参数归一为 -1；注释/样例行不进 CSV，记入 schema 台账）。
- `Item_DragonBlessingOptionInfo.csv`（4 行，`Name,Kind,Value1..Value32`，行名=去 `#` 的宝珠名）：`BLUEORB / #BLUEORB / 75,75,75,75,5,20,20,70,0…`、`REDORB / #REDORB / 0×8,6,6,15,60,25,10,8,8,0…`、`WHITEORB / #WHITEORB / 0×16,8,2000,700,2500,5,80,12,12,0…`、`YELLOWORB / #YELLOWORB / 0×24,45,10,50,50,5,70,22,65`。源表头 33 个韩文列名（`@KIND `、`근골`、`민첩`、`체력`、`심맥`、`몬스터 공격력 감소%` …）原样保留在 schema 的 `header_tokens`；CSV 列名用 `Value1..Value32` 候选序号，不把表头语义当已证。
- `MotionList.csv`（2 行，`Name,EntryIndex,LeadingValue,FileName`，行名=十进制 EntryIndex 0..1）：`0 / 0 / 1 / Client/default.bin`、`1 / 1 / 2 / Client/shadowGhost.bin`；首行计数 `2` 记入 schema。两个被引用文件在 client 中均存在（`Resource/Client/default.bin`、`Resource/Client/shadowGhost.bin`）。
- 每表 schema 均含 `fields`（列出处/证据等级）、`anchor_rows`、`provenance`（size/sha/encoding/CRLF/mode）、`cross_reference`、`not_interpreted`。

## 3. 交叉引用与消费方（measured）

- 文本扫描 `client` + `Saved/scratch`, 以及 `.scratch/lunaref_utf8` 共 **5195** 文件 / **2530188426** B（`Saved/AgentScratch/lxj654_xref.txt`）：
  - `EffectList` / `LoadEffectList` 3 处命中：`CEffectDescManager::LoadEffectList`（`_Client_LUNA_Effect_EffectDescManager.cpp.txt:39`）按 `DWORD index + string` 读另一种效果脚本列表，不读本表（本表无计数头、无 index）；`EffectManager.cpp/.h` 只引用函数名。
  - `KyungGong` 6 处命中均为同词字段（`KyungGongIdx`/`KyungGongSpeed`），非本表读取方；`MOTIONID` 3 处命中是 `monster.pak` 与 `GameResourceManager.cpp:1292` 的 `CMD_CS("#MOTIONID")`，非 `motionList.bin` 读取方。
  - `ItemRandomboxCeiling`、`Item_DragonBlessingOptionInfo`、`motionList` **0 命中**。
- `EffectList` 的 130 个文件名在 `client/extracted/Effect/` 中 **130/130 存在**（`lxj654_probe6_out.txt`：presence counts `extracted: 130`）；`motionList` 引用的 2 个 `.bin` 存在。
- 运行时语义全部 `not_interpreted`，未接入任何玩法/数值/界面/命令系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：
  - `/Game/Data/DT_EffectList`（130 行，15801 B，sha256 `32292462ee29156942e3f951d97f3af08749d8e28a475cf77664ebb91f176016`）
  - `/Game/Data/DT_KyungGongInfo`（5 行，3898 B，`b11ecead4218f16e8e0a67450c40e830333af84164f4409c3676d5b609788cbb`）
  - `/Game/Data/DT_ItemRandomboxCeiling`（5 行，3532 B，`18d995d79963f563ed21eb43ca3453d5726246a40cfa3a2fc3bdab91930f7847`）
  - `/Game/Data/DT_ItemDragonBlessingOptionInfo`（4 行，6910 B，`93da8c51f47e367770d65538da42c482b2070406e4605e326c7912b82cab9e8b`）
  - `/Game/Data/DT_MotionList`（2 行，2559 B，`9a22fdf052f33cd24afc1984910bbd15f189c85b60b71c087b3f72fbf4c6432f`）
- 行类型：`Source/LingXuJie/LXJEffectListTable.h`、`LXJKyungGongInfoTable.h`、`LXJItemRandomboxCeilingTable.h`、`LXJItemDragonBlessingOptionInfoTable.h`、`LXJMotionListTable.h`（`FLXJ*Row : FTableRowBase`）。
- 只读层：`Source/LingXuJie/LXJEffectList.h/.cpp`（`LXJEffectLists::All()`、`FindByEntryIndex(int32)`）、`LXJKyungGongInfo.h/.cpp`（`LXJKyungGongInfos`、`FindByEntryId`）、`LXJItemRandomboxCeiling.h/.cpp`（`LXJItemRandomboxCeilings`、`FindByLineNumber`）、`LXJItemDragonBlessingOptionInfo.h/.cpp`（`LXJItemDragonBlessingOptionInfos`、`FindByKind(const FString&)`，大小写敏感相等；排序用 `Compare(..., CaseSensitive)`）、`LXJMotionList.h/.cpp`（`LXJMotionLists`、`FindByEntryIndex`）；读取官方 `UDataTable`（`LoadObject` + `GetRowMap()` + `FindRow`），缺表报一次错误并返回空目录/`nullptr`。
- 测试：`Source/LingXuJie/Private/Tests/LXJ654TablesTests.cpp`（10 条：五张表的 `.Table/.Reader`，断言行数、锚点全字段、按 Key 查找命中/缺行与升序排序）。
- 生成器：`Saved/AgentScratch/gen_lxj654_cpp.py`（直接读生成的 CSV 生成 C++ 与测试，防列名漂移）。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... effect_list_rows=130 kyung_gong_info_rows=5 item_randombox_ceiling_rows=5 item_dragon_blessing_option_info_rows=4 motion_list_rows=2

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_EffectList rows=130 等五表 PASS；73/73 张表 PASS

bash Tools/run_tests.sh
# completed=145 failed=0 / ALL TESTS PASSED

bash Tools/log_scan.sh
# RESULT: 0

py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- 探针 `lxj654_probe.py/.txt`、`lxj654_probe2.py/.txt` 通过（size/sha/encoding/行尾/计数与锚点）。
- 关编辑器前 `py Tools/editor_restart.py --status`：60 分钟内 2 次（限 3）；`py Tools/editor_restart.py --action close --reason "LXJ-654 class layout: new FLXJEffectListRow/FLXJKyungGongInfoRow/FLXJItemRandomboxCeilingRow/FLXJItemDragonBlessingOptionInfoRow/FLXJMotionListRow USTRUCTs"`；`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（12:42:02）；`Tools\EditorGuard.ps1 -Action restart` → MCP 8000 就绪（12:42:40），`Tools\SetupLayout.ps1` 布局应用。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：`AUTHORITATIVE_TABLES: PASS` + `AUTHORITATIVE_TABLE_IMPORT: PASS` 73/73（含 `DT_EffectList rows=130`、`DT_KyungGongInfo rows=5`、`DT_ItemRandomboxCeiling rows=5`、`DT_ItemDragonBlessingOptionInfo rows=4`、`DT_MotionList rows=2`）。
- `bash Tools/run_tests.sh` → `completed=145 failed=0` / `ALL TESTS PASSED`（基线 135 + 新 10 条）；`Saved/Logs/tests.log` 中 10 条新测试全 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；门禁：`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`、`harvest_skill.py --check` `class register is up to date`、`retro.py check` `RESULT: OK`。
- 产物：`Assets/Data/EffectList.csv`（3306 B，`272e70a2…`）、`effect_list_schema.json`（4041 B，`44bb15dc…`）、`KyungGongInfo.csv`（308 B，`2be70e97…`）、`kyung_gong_info_schema.json`（5352 B，`e4c1c9ea…`）、`ItemRandomboxCeiling.csv`（286 B，`5ea5732f…`）、`item_randombox_ceiling_schema.json`（6657 B，`e4242f0f…`）、`Item_DragonBlessingOptionInfo.csv`（614 B，`f0f9adf5…`）、`item_dragon_blessing_option_info_schema.json`（17054 B，`d7a2330b…`）、`MotionList.csv`（92 B，`74b21dff…`）、`motion_list_schema.json`（3456 B，`c53e32e9…`）、`authoritative_manifest.json`（119160 B，`1e17b484…`）。

## 6. 偏差与盲区

- 偏差：无验收偏差。施工中修正三处：工具补丁脚本里一个韩文转义字打错（改回正确字面）；`ITEM_DRAGON_BLESSING_OPTION_INFO_HEADER_TOKENS` 初值缺 8 个 token 导致 `IndexError`（补齐 33 个）；`EffectList` 的锚点校验从「整表 == 锚点」改为「锚点逐行匹配」（130 行 > 9 锚点）；测试生成器的 `TEXT("row %s %s")` 单参数触发 UE5.8 格式串常量校验 `error C7595`，改为把字段名直接写进格式串。均为生成器/测试修正，未改契约。
- 盲区：
  - 五表均未找到直接读取方源码（EffectList/KyungGong/MOTIONID 的同名命中已核实为其它函数/字段），运行时语义全部 `not_interpreted`。
  - `Item_DragonBlessingOptionInfo` 的 33 个源表头只作为字面台账保留在 schema；`Value1..Value32` 是候选序号列名，属性含义/单位未证。
  - `ItemRandomboxCeiling` 仅把 5 条有效 directive 落表，注释行（含 8 行注释样例）与空行只在 schema 台账；`-1` 哨兵表示源空参数。
  - 反编译扫描仅覆盖已解出文本与反编译源码目录，未覆盖加密/压缩资源与运行时内存使用；`monster.pak` 为二进制模糊命中。
  - 未接入玩法/UI/命令系统；未重烤 Shipping；未跑 PIE 截图（本卡无视觉改动）。
