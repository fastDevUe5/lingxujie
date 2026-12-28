# LXJ-635 报告：SuryunLevelChange.bin → DT_SuryunLevelChange（第二十九张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\SuryunLevelChange.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20040308`，`simple` 解码；源 **1446 B** sha256 `c3e32c3a0de57a2ff6a471d7301a47e64cf4afc06258b9ba3faa1cb6f1c58c63` → 解码 **1432 B** sha256 `232d8f1ea216dd1a2de0a256692be0201ced61d347caf2a32ee22e4f15e1679e`。
- 字符：解码结果纯 ASCII（non_ascii=0；utf-8 / cp949 / gbk 均解码并与原字节重编码一致）；本项目采用严格 UTF-8 并做重编码相等断言（`text.encode("utf-8") == payload`）。
- 行：96 行 × 4 个 tab 分隔整数（无表头、无计数行、无空行），CRLF × 95、无尾换行（`crlf=95 lf=95 cr=95 trailing_lf=False`）。
- 布局：列 0 = `EntryId`（裸无符号规范十进制 5..100 连续升序，同时是 CSV 行名）；列 1/2/3 = `Value1/Value2/Value3`（带符号规范十进制字面量：正数显式 `+`、零为 `0`、负数为 `-`）。
- 复现探针：`Saved/AgentScratch/lxj635_probe.py`、`lxj635_analyze.py`（只读源字节；输出 `Saved/AgentScratch/lxj635_probe.txt`、`lxj635_analyze.txt`）。

## 2. 行值（字面命名，含义 `not_interpreted`）

- `EntryId`：第 i 行（1-based）= i+4，5..100 连续升序，96 个互异；CSV 行名 = 十进制 `EntryId`。
- `Value1`：-51..0，52 个不同值；符号计数（正/负/零）= 0 / 94 / 2；非单调不增。
- `Value2`：-46..10，57 个不同值；符号计数 = 14 / 79 / 3；非单调不增；`Value1 <= Value2` 96/96 成立。
- `Value3`：-65..11，77 个不同值；符号计数 = 23 / 69 / 4；非单调不增。
- `Value1 == Value3` 仅行 69/70/71/72（值 -34/-35/-36/-37）；`Value2 == Value3` 仅行 53/54（值 -18/-19）。
- 锚点行（EntryId → `EntryId,Value1,Value2,Value3`）：
  - 5: `5,-3,7,8`
  - 6: `6,-2,8,9`
  - 8: `8,0,10,11`
  - 32: `32,-14,-6,-1`
  - 53: `53,-26,-18,-18`
  - 69: `69,-34,-28,-34`
  - 100: `100,-51,-46,-65`
- 完整 96 行见 `Assets/Data/SuryunLevelChange.csv`。

## 3. 交叉引用（measured）

- `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）文本扫描 `SuryunLevelChange` / `SuryunMonster` / `LevelChange` **0 命中**；没有找到消费方。
- 同目录兄弟表：`SuryunMonster.bin`（4235 B，LXJ-634 已接入）、`Suryundata.bin`（10094 B，未接入）。
- 三个带符号列的值域/符号统计/非单调性/相等行均为实测断言；`Value1 <= Value2` 96/96 为实测关系，不解释为规则。
- 含义与消费方未证，`not_interpreted` 4 条。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_SuryunLevelChange`（官方 `UDataTable`，96 行；`Content/Data/DT_SuryunLevelChange.uasset` 16062 B sha256 `2a64531b9cd7a9baddfa925c6c7c1a7436144f2e4e4061dd3144571063fb5a17`，03:00:58）。
- 行类型：`FLXJSuryunLevelChangeRow : public FTableRowBase`（`Source/LingXuJie/LXJSuryunLevelChangeTable.h`）：4 个 `int32` UPROPERTY `EntryId, Value1, Value2, Value3`；`Name` 为行名（十进制 `EntryId`）。
- 运行时：`LXJSuryunLevelChanges`（`Source/LingXuJie/LXJSuryunLevelChange.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_SuryunLevelChange.DT_SuryunLevelChange`，缺表报一次 `UE_LOG(LogTemp, Error, "[LingXuJie] SuryunLevelChangeTable: ... is missing ...")` 并返回空目录/空指针；`All()` 返回 96 条按 `EntryId` 升序（5..100），`FindByEntryId(int32)` 精确查。**未改任何玩法**：原型不读这张表。
- 测试：`LingXuJie.SuryunLevelChange.Table`（`/Game/Data/DT_SuryunLevelChange` 96 行 + 7 锚点行 5/6/8/32/53/69/100 逐字段 + 行名=十进制 EntryId + 96 个互异 EntryId + min 5 max 100 + `Value1 <= Value2` 96/96 + 行 5 存在、4 与 101 非行）、`LingXuJie.SuryunLevelChange.Reader`（`All()` 96 且 `EntryId == Index+5`、7 锚点、`FindByEntryId` 全命中、0/4/101/-1 为 nullptr）。
- 冻结产物：`Assets/Data/SuryunLevelChange.csv`（5 列 `Name,EntryId,Value1,Value2,Value3`，96 行，1619 B，sha256 `438f6d455ca2e647dbc776dc6e7af75e71b92707b8285193d05f0a6c16bbfb1f`）；`Assets/Data/suryun_level_change_schema.json`（12558 B，sha256 `19135035707c0170e8064951e2cf1e1bed006ad3b68eebd62b73ef8e66fb7d46`）；`Assets/Data/authoritative_manifest.json`（49202 B，sha256 `d7d79767372ab77bcd3de93ce0207f2c3dfa8bb82767db1a5d7772fab190d1ae`，`suryun_level_change` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# SuryunLevelChange : 96 rows, EntryId 5..100, Value1 -51..0, Value2 -46..10, Value3 -65..11
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... suryun_monster_rows=100 suryun_level_change_rows=96
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SuryunLevelChange rows=96
bash Tools/run_tests.sh
# completed=81 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：无实现偏差（首版 apply_patch 末尾 import 链 hunk 未命中被拒，未改动文件，修正后一次成功）。
- 盲区：
  - 没有找到读取 `SuryunLevelChange.bin` 的反编译消费方源码/文档（5141 文件 / 674031328 B 扫描 0 命中）；`EntryId` 是否表示等级、`Value1..Value3` 是否表示阈值/变化值/比率/加成只是 `not_interpreted`（相关联想均属 hypothesis）。
  - 三个带符号列都不单调（是 `measured` 的否定结果），行间差值分布（`Value3-Value2`、`Value2-Value1`）未被解释；`Value1 <= Value2` 96/96 与两处相等行（69..72、53/54）只是观察。
  - `SuryunMonster.bin`（LXJ-634）与本表同属 Suryun 前缀，但两者之间没有测定到键或语义关联；同目录 `Suryundata.bin`（10094 B）未接入。
  - 该表未接入任何玩法/UI/数值逻辑（未改数值/HUD/关卡）；同批候选 `TitanBreakList.bin`、`PetMergeList.bin` 等仍未接入；未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。

## 7. 最终验证（measured，2026-12-29）

- 限流解除后关编辑器重编：`editor_restart.py --status` 显示 3 次（01:59:22 / 02:09:41 / 02:21:25），解锁 02:59:22；`editor_restart.py --action close --reason "LXJ-635 class layout: new FLXJSuryunLevelChangeRow USTRUCT for DT_SuryunLevelChange"` 02:59:35 成功（editor closed）。
- `bash Tools/build_all.sh --skip-level`：02:59:41 开始，**Result: Succeeded**，exit 0，02:59:55 Done（module 02:59:54）。
- `EditorGuard.ps1 -Action restart`：03:00:12 **MCP server is listening on 127.0.0.1:8000**；`SetupLayout.ps1` 03:00:44 layout applied（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：**29 张表导入全部 PASS**，含 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SuryunLevelChange rows=96`；`Content/Data/DT_SuryunLevelChange.uasset` 16062 B 03:00:58。
- `bash Tools/run_tests.sh`：**completed=81 failed=0 / ALL TESTS PASSED**（03:01:25）；`LingXuJie.SuryunLevelChange.Table` Success、`LingXuJie.SuryunLevelChange.Reader` Success；`Saved/Logs/tests.log` 中 `Assertion failed` / `Result={Fail}` **0 行**。
- `bash Tools/log_scan.sh`：**RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)**（03:01:31）。
- 门禁（提交前）：`py Tools/authoritative_tables.py --check` PASS（`suryun_level_change_rows=96`）；`py Tools/preflight.py` ready；`bash Tools/audit_tooling.sh` RESULT: clean；`py Tools/audit_data.py` 115/115 hashes match + skill doc matches FIXED_PAYLOAD_17；`py Tools/harvest_skill.py --check` up to date；`py Tools/retro.py check` OK。
