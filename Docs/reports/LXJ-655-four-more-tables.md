# LXJ-655 报告：四张权威表 → DT_SFList / DT_TCImgList / DT_DefaultMotion / DT_ShadowGhostMotion（第 68–71 张）

## 1. 源与解码（measured）

固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`（只读）。复现探针：`Saved/AgentScratch/lxj655_probe*.py`、`lxj655_hashes.py`、`lxj655_xref.py`。

| 表 | 源路径 | version_base / mode | 源 → 解码 | 编码 / 行尾 | 行 × 源列 | sha256 源 / 解码 |
| --- | --- | --- | --- | --- | --- | --- |
| SFList | `Resource/Client/SFList.bin` | 20040308 / simple | 14745 → 14731 B | 严格 UTF-8；CRLF×1337，无尾换行 | 1338 × 3 | `00986ad9ac22fcf706ad56168f1c908bf8f26809567ce56fe0328b5553767eab` / `3b825827fc41d08a1b67c19bff156a833ef91405c41a6b10a7b06d67d0e71de9` |
| TCImgList | `Resource/Client/TCImgList.bin` | 20230131 / aes-256-ecb-zero-key | 22526 → 22509 B | 严格 UTF-8；CRLF×254，无尾换行；1 计数头（254）+ 254 行 × 30 token | 254 × 30 | `7c1ddbdfd03c995dfc45c364af77b1d36ddead8a6473f416e98d2585…` / `3f84dedb8039f97fcf11bdc665145c3f131a3e958fadeba60f32121b1b4fe6cb` |
| default | `Resource/Client/default.bin` | 20040308 / simple | 205 → 191 B | 严格 UTF-8；CRLF×24，无尾换行；`#MOTIONID` 头 + 6 组 CHT | 6 组（行名=组名） | `f177c4ec…43fe` / `ab7caf195a2b7f8eb6e2c0c5d269435ec828f96dc4924d5037d51d136e8babfd` |
| shadowGhost | `Resource/Client/shadowGhost.bin` | 20040308 / simple | 233 → 219 B | 严格 UTF-8；CRLF×25，无尾换行；1 空行 + `#MOTIONID` 头 + 6 组 CHT | 6 组（行名=组名） | `17213e26…eeca` / `e5bab679fc52b832087145bcf5ae1da6e778c477836c991cc66d241d77d69e3e` |

## 2. 字段（字面值，语义 `not_interpreted`）

- `SFList.csv`（1338 行，`Name,EntryIndex,Value1,Value2,Value3`，行名 = 十进制 0 基 EntryIndex 0..1337）：Value1 8 个不同值、Value2 11 个不同值、Value3 1335 个不同值（11000..55389）；重复行 (5,11,50400)/(6,1,36001)/(6,1,36002) 各 2 次，无唯一键，按源顺序保留。锚点行：0→`1 1 11000`、1→`1 1 11010`、2→`1 1 11020`、9→`1 1 11090`、100→`1 5 19120`、500→`3 4 29010`、639→`5 11 50400`、656→`5 11 50400`、886→`6 1 36001`、887→`6 1 36002`、901→`6 1 36001`、902→`6 1 36002`、1335→`8 3 8505`、1336→`8 3 8506`、1337→`7 2 55389`。
- `TCImgList.csv`（254 行，`Name,EntryIndex,IdCount,Id1..Id25,Value1,Value2,Value3`，行名 = 十进制 EntryIndex 1..254）：IdCount 1..25（最多 25 个 id），3146 个 id 全部互异（id_value_min 205 / id_value_max 3353）；Value1 恒 155；Value2 {35:27, 70:225, 105:2}；Value3 {0:38, 15:216}；空槽归一 0。锚点行：1→`IdCount 1 [205] 155/35/0`、2→`1 [206] 155/35/0`、15→`1 [264] 155/70/0`、252→`10 [3342..3351] 155/70/15`、254→`1 [3353] 155/70/0`。
- `DefaultMotion.csv`（6 行，`Name,Group,MotionId,GroupIndex,GroupCount,MotionCount,MotionIds`，行名 = 组名）：STAND(1){1}、WALK(1){2}、ATTACK(2){3 4}、DIE(4){8 9 10 11}、DAMAGE(3){5 6 7}、RUN(1){12}，MotionId 0，12 个动作引用；源首行 `#MOTIONID 0` 只入 schema。
- `ShadowGhostMotion.csv`（6 行，同列，行名 = 组名）：STAND(2){3 4}、WALK(2){1 2}、ATTACK(9){6 7 8 9 10 11 12 13 16}、DIE(4){14 15 14 15}、DAMAGE(3){5 5 5}、RUN(2){1 2}，MotionId 1，22 个动作引用；DIE 与 DAMAGE 的重复 id 原样保留，不去重；首行空行只入 schema。
- 每表 schema 均含 `fields`（列出处/证据等级）、`anchor_rows`、`provenance`（size/sha/encoding/CRLF/mode）、`cross_reference`、`not_interpreted`。

## 3. 交叉引用与消费方（measured）

- 文本扫描 client + `.scratch/lunaref_utf8` + `Saved/scratch/original_render_audit` 共 5195 文件 / 2530188426 B：`SFList`/`sf_list`、`TCImgList`/`TCImg`、`default.bin`、`shadowGhost`/`shadowghost` 均 0 命中。
- 唯一引用关系：`motionList.bin`（LXJ-654 已接入）的 FileName 列把 default.bin / shadowGhost.bin 作为动作文件列出（`Client/default.bin`、`Client/shadowGhost.bin`）；研究区解析器 `Tools/legacy_small_formats.py:98-139 parse_cht` 记录 CHT 块形状，不证明游戏内解释。
- 运行时语义全部 `not_interpreted`，未接入任何玩法/数值/界面系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：
  - `/Game/Data/DT_SFList`（1338 行，195142 B，sha256 `942535dd3bd276e7a5a71e996ca9ebad5cb3d0bd339f58fc3f8bccadba47b119`）
  - `/Game/Data/DT_TCImgList`（254 行，230585 B，`760d84895327588bc92f892355285d212ec25ebc842cec19749b7ee76688f518`）
  - `/Game/Data/DT_DefaultMotion`（6 行，3649 B，`22002d37b8e372ffd2f7f5756d0283ad1c7801ec3b8845e060494371176d6c3c`）
  - `/Game/Data/DT_ShadowGhostMotion`（6 行，3711 B，`efe4284f2e28142010d5df453d50611406c07bbd69819ee702e0709cfe129c6d`）
- 行类型：`Source/LingXuJie/LXJSFListTable.h`、`LXJTCImgListTable.h`、`LXJDefaultMotionTable.h`、`LXJShadowGhostMotionTable.h`（`FLXJ*Row : FTableRowBase`）。
- 只读层：`Source/LingXuJie/LXJSFList.h/.cpp`（`LXJSFLists::All()/FindByEntryIndex(int32)`）、`LXJTCImgList.h/.cpp`（`LXJTCImgLists::All()/FindByEntryIndex(int32)`）、`LXJDefaultMotion.h/.cpp`（`LXJDefaultMotions::All()/FindByGroup(const FString&)`）、`LXJShadowGhostMotion.h/.cpp`（`LXJShadowGhostMotions::All()/FindByGroup(const FString&)`）；读取官方 `UDataTable`（`LoadObject` + `GetRowMap()` + `FindRow`），缺表报一次错误并返回空目录/`nullptr`；FString 匹配与排序用大小写敏感 `Equals`/`Compare`。
- 测试：`Source/LingXuJie/Private/Tests/LXJ655TablesTests.cpp`（8 条：四张表的 `.Table/.Reader`，断言行数、锚点全字段、按 Key 查找命中/缺行与排序）。
- 生成器：`Saved/AgentScratch/gen_lxj655_cpp.py`（直接读生成的 CSV 生成 C++ 与测试，防列名漂移）。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... sf_list_rows=1338 tc_img_list_rows=254 default_motion_rows=6 shadow_ghost_motion_rows=6

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SFList rows=1338 等四表 PASS；71/71 张表 PASS

bash Tools/run_tests.sh
# completed=153 failed=0 / ALL TESTS PASSED

bash Tools/log_scan.sh
# RESULT: 0

py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- 工具补丁 `Saved/AgentScratch/lxj655_patch_tool.py`（首次 status_line 调用锚点缩进不匹配 → 修正后 `PATCH OK lines=22233`）；`py Tools/authoritative_tables.py` 生成四表 CSV/schema 并更新 manifest；`--check` PASS（四表行计数 1338/254/6/6）。
- 关编辑器前 `py Tools/editor_restart.py --status`：60 分钟内 1 次（限 3）；`py Tools/editor_restart.py --action close --reason "LXJ-655 class layout: new FLXJSFListRow/FLXJTCImgListRow/FLXJDefaultMotionRow/FLXJShadowGhostMotionRow USTRUCTs"`；`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（13:37:05）；`Tools\EditorGuard.ps1 -Action restart` → MCP 8000 就绪（13:37:28），`Tools\SetupLayout.ps1` 布局应用。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：`AUTHORITATIVE_TABLES: PASS` + `AUTHORITATIVE_TABLE_IMPORT: PASS` 71/71（含 `DT_SFList rows=1338`、`DT_TCImgList rows=254`、`DT_DefaultMotion rows=6`、`DT_ShadowGhostMotion rows=6`）。
- `bash Tools/run_tests.sh` → `completed=153 failed=0` / `ALL TESTS PASSED`（基线 145 + 新 8 条）。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；门禁：`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`、`harvest_skill.py --check` `class register is up to date`、`retro.py check` `RESULT: OK`。
- 产物：`Assets/Data/SFList.csv`（24592 B，`8a934388…`）、`sf_list_schema.json`（5224 B，`83f9a643…`）、`TCImgList.csv`（26520 B，`90290eed…`）、`tc_img_list_schema.json`（12232 B，`71238de8…`）、`DefaultMotion.csv`（205 B，`bda49cee…`）、`default_motion_schema.json`（4983 B，`3b564987…`）、`ShadowGhostMotion.csv`（231 B，`421bfa14…`）、`shadow_ghost_motion_schema.json`（5138 B，`43212554…`）、`authoritative_manifest.json`（125793 B，`ede5e412…`）。

## 6. 偏差与盲区

- 偏差：无验收偏差。施工中修正：补丁脚本一个 status_line 调用锚点缩进（21→20 空格）；测试生成器格式串 `C7595` 已在 LXJ-654 修正，本轮直接沿用；无契约偏差。
- 盲区：
  - 四表均未找到直接读取方源码；default/shadowGhost 只被 `motionList.bin`（LXJ-654）的文件名引用，运行时语义全部 `not_interpreted`。
  - SFList 的三列与 TCImgList 的 Value1..3 只有字面值；TCImgList 的 3146 个 id 与其它表未做外键核对。
  - CHT 组内重复 motion id（shadowGhost 的 DIE、DAMAGE）原样保留，游戏如何解释未验证。
  - 反编译扫描仅覆盖已解出文本与反编译源码目录，未覆盖加密/压缩资源与运行时内存使用。
  - 未接入玩法/UI/数值系统；未重烤 Shipping；未跑 PIE 截图（本卡无视觉改动）。
