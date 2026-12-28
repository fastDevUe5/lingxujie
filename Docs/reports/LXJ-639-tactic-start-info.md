# LXJ-639 报告：tacticstartinfo.bin → DT_TacticStartInfo（第三十三张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\tacticstartinfo.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20040308`，`simple` 解码；源 **1514 B** sha256 `2fa652d7429be2ae860f46beeaf0212ad109b203fa4e123a9350d458c67d7000` → 解码 **1500 B** sha256 `e9c2a49b64e4de264d0928409a42f9cb248ae52dab692c70ef253b3625a3b701`。
- 字符：严格 CP949（`cp949` 解码成功且重编码逐字节相等，非 ASCII 字符 63）。
- 行：17 行 × 20 个 tab 分隔 token（每行均 20 个；无表头、无计数行、无空行），CRLF × 16、无尾换行。
- 复现探针：`Saved/AgentScratch/lxj639_probe.py`（容器/解码，输出 `lxj639_probe.txt`）、`lxj639_analyze.py`、`lxj639_analyze2.py`（列分析、坐标对、beff 检查，输出 `lxj639_analyze2.txt`）、`lxj639_xref.py`、`lxj639_beff.py`。

## 2. 全 20 列（字面值，语义 `not_interpreted`）

CSV 列：`Name,TacticId,DisplayName,MemberCount,Value3,Value4,Value5,StartEffect,TacticIdCopy,PosX1,PosY1,PosX2,PosY2,PosX3,PosY3,PosX4,PosY4,PosX5,PosY5,PosX6,PosY6`（21 列，含行名列 `Name`）。

- `TacticId`（源列 0）：2000..2016，17 个连续、升序、互异；CSV 行名 = 十进制 `TacticId`。
- `DisplayName`（源列 1）：韩文 17 个互异值。
- `MemberCount`（源列 2）：直方图 `{3:7, 4:2, 5:2, 6:3, 7:3}`；非零坐标对数 == `MemberCount - 1` 17/17。
- `Value3`（源列 3）：17 行恒 8000。
- `Value4`（源列 4）：14 个不同值（0,22,30,40,51,64,93,111,129,149,171,245,272,295）；原始 token 16 行带一个尾随空格（除 2013 行），按整数落表，原始形态记入 provenance。
- `Value5`（源列 5）：`{10:13, 100:1 (2000), 200:3 (2006/2012/2013)}`。
- `StartEffect`（源列 6）：`jin01_start.beff`..`jin17_start.beff` 按行序一一对应 17/17。
- `TacticIdCopy`（源列 7）：== `TacticId` 17/17。
- `PosX1,PosY1..PosX6,PosY6`（源列 8..19）：六组有符号整数坐标对逐字段落表（语义未证）。
- 6 个锚点行（实测，20 列全值）：2000 / 2004 / 2009 / 2013 / 2014 / 2016（详见 `.csv` 与测试）。

## 3. 交叉引用与候选（measured）

- `client` + `.scratch/lunaref_utf8`（5139 文件、628370016 B，文件 ≤ 8 MiB）文本扫描 `tacticstartinfo` / `tacticstart` / `TacticStart` / `jin01_start` / `TACTICSTART` **0 命中**；无消费方。
- 17 个 `jinNN_start.beff` 文件名在 `client/Resource/EffectScript/JinNN_Start.beff` 大小写不敏感 17/17 命中、精确大小写 0/17（磁盘文件名为大写 `JinNN_Start.beff`，表内为小写 `jinNN_start.beff`）。
- 同批候选 `TitanList.bin`（21 × 97，CP949 韩文名）、`TowerOfHonorInfo.bin`（135 × 42）、`ItemMixList.bin`（65312 × 28）、`TitanMixList.bin`（1404 × 27）、`FlagNpcInfo.bin`、`TitanBreakList.bin` 等仍未接入。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_TacticStartInfo`（官方 `UDataTable`，17 行；`Content/Data/DT_TacticStartInfo.uasset` 见第 7 节实测大小与 sha256）。
- 行类型：`FLXJTacticStartInfoRow : public FTableRowBase`（`Source/LingXuJie/LXJTacticStartInfoTable.h`）：20 个 UPROPERTY —— `TacticId`、`DisplayName`、`MemberCount`、`Value3`、`Value4`、`Value5`、`StartEffect`、`TacticIdCopy`、`PosX1..PosY6`；`Name` 为行名（十进制 `TacticId`）。
- 运行时：`LXJTacticStartInfos`（`Source/LingXuJie/LXJTacticStartInfo.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_TacticStartInfo.DT_TacticStartInfo`，缺表报一次错误并返回空；`All()` 返回 17 条按 `TacticId` 升序，`FindByTacticId(int32)` 精确查。**未改任何玩法**：原型不读这张表。
- 测试：`LingXuJie.TacticStartInfo.Table`（17 行 + 行名 = 十进制 TacticId + 6 锚点行 × 20 字段 + MemberCount/Value5 直方图 + Value3 恒 8000 + Value4 14 值 + StartEffect == jinNN + TacticIdCopy == TacticId + 非零对数 == MemberCount-1 + 越界行名 1999、2017）、`LingXuJie.TacticStartInfo.Reader`（`All()` 17 条升序 + `FindByTacticId` 命中 2013 + 未命中 0/1999/2017/-1）。
- 冻结产物：`Assets/Data/TacticStartInfo.csv` 1773 B sha256 `04f00dcf51f02fc464ba9d610ebf9150ca9655bdbabd840dece6feffd68a8082`；`Assets/Data/tactic_start_info_schema.json` 14310 B sha256 `45239aa537739a3e9fb6884ef9b45cc3d3ae4703e5ca24b5d226b49f325be25a`；`Assets/Data/authoritative_manifest.json` 58840 B sha256 `1f17e0ef9dc4354498373f4d66f31f9cd92caabea91c756ef2417630c0fec3d1`（`tactic_start_info` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# TacticStartInfo : 17 rows, TacticId 2000..2016, 17 names, MemberCount 3:7/4:2/5:2/6:3/7:3, Value3=8000, Value4 14 distinct (16 rows with a trailing space), Value5 10:13/100:1/200:3, 17 start effects, nonzero pairs == count-1 17/17
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... avatar_equip_rows=1745 tactic_start_info_rows=17
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TacticStartInfo rows=17
bash Tools/run_tests.sh
# completed=89 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：暂无。
- 盲区：
  - 没有找到读取 `tacticstartinfo.bin` 的反编译消费方源码/文档（5139 文件 / 628370016 B 扫描 0 命中）；20 列语义、单位全部 `not_interpreted`。
  - `MemberCount` 与非零坐标对数的相等关系、`TacticIdCopy==TacticId` 只是字面关系，未证；`Value3/4/5`、`PosX1..PosY6` 含义未证。
  - 列 4 原始 token 的尾随空格只作为源格式记录，CSV 落表为解析后的整数。
  - 17 个 `jinNN_start.beff` 仅验证文件名在 `client/Resource/EffectScript/JinNN_Start.beff` 存在（大小写不敏感 17/17、精确 0/17），未证明被谁加载。
  - 该表未接入任何玩法/技能/阵法/UI 系统（未改数值/HUD/关卡）；未重烤 Shipping、未跑 PIE 截图（本卡无视觉改动）。
  - 同批候选 `TitanList.bin`、`TowerOfHonorInfo.bin`、`ItemMixList.bin`、`TitanMixList.bin`、`FlagNpcInfo.bin`、`TitanBreakList.bin` 等仍未接入。

## 7. 最终验证（measured，2026-12-29）

- 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-639 class layout: new FLXJTacticStartInfoRow USTRUCT for DT_TacticStartInfo"`）：04:59:58 `editor: sent WM_CLOSE to pid 19704 (posted=True)` / `editor: closed` / `recorded close`。
- `bash Tools/build_all.sh --skip-level`：05:00:17 `Result: Succeeded`，`build exit code: 0`，`2/2 skipped (--skip-level): the level is untouched`。
- `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`：05:00:34 `MCP server is listening on 127.0.0.1:8000`；`Tools/SetupLayout.ps1` 05:01:07 `layout applied`（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`（05:01:10–05:01:21）：33 张表全部 `AUTHORITATIVE_TABLE_IMPORT: PASS`；末尾 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TacticStartInfo rows=17`；`AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... avatar_equip_rows=1745 tactic_start_info_rows=17`。
- `bash Tools/run_tests.sh`：05:02:00 `completed=89 failed=0` / `ALL TESTS PASSED`；`LingXuJie.TacticStartInfo.Table` / `.Reader` 均 `Result={Success}`，无 `Assertion failed`。
- `bash Tools/log_scan.sh`：05:02:06 `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 产物：`Content/Data/DT_TacticStartInfo.uasset` 13392 B sha256 `bb8f9ee6d4853228e9fb6d7a1fa86811c0fd804c03ce84ada5095a137026b4d9`（与 `TacticStartInfo.csv` 1773 B sha `04f00dcf51f02fc464ba9d610ebf9150ca9655bdbabd840dece6feffd68a8082`、`tactic_start_info_schema.json` 14310 B sha `45239aa537739a3e9fb6884ef9b45cc3d3ae4703e5ca24b5d226b49f325be25a`、`authoritative_manifest.json` 58840 B sha `1f17e0ef9dc4354498373f4d66f31f9cd92caabea91c756ef2417630c0fec3d1` 一致）。
- 门禁：`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → `115/115 hashes match` + `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `lessons: 177 (enforced=57, documented=120, debt=0)` + `RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
