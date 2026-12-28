# LXJ-634 报告：SuryunMonster.bin → DT_SuryunMonster（第二十八张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\SuryunMonster.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20040308`，`simple` 解码；源 **4235 B** sha256 `995f7abaa2104048861430ad550d6284087570fc6cb6b49f1055cd44200e7071` → 解码 **4221 B** sha256 `981f2c69947138cdcf26d3bdb77e0d5ab3f9a64a6afc4d8a372d17e6d52bab86`。
- 字符：源为纯 ASCII（utf-8/cp949/gbk 均可解码）；本项目采用严格 UTF-8 并做重编码相等断言（`text.encode("utf-8") == payload`）。
- 行：100 行 × 16 个 tab 分隔规范十进制整数（无表头、无计数行、无空行），CRLF × 99、无尾换行。
- 布局：列 0 = `EntryId`（1-based 行号 1..100，同时是 CSV 行名）；列 1..15 = 5 组三连 `(MonsterId, AuxA, AuxB)`，slot s（1..5）的三列为 `1+3*(s-1)`, `2+3*(s-1)`, `3+3*(s-1)`。
- 复现探针：`Saved/AgentScratch/lxj634_probe.py`、`lxj634_analyze.py`、`lxj634_stats.py`、`lxj634_stats2.py`（只读源字节；输出在 `Saved/AgentScratch/lxj634_*.txt`）。

## 2. 行值（字面命名，含义 `not_interpreted`）

- `EntryId` 1..100 连续升序，100 个互异；CSV 行名 = 十进制 `EntryId`。
- `MonsterId`（5 列 × 100 行 = 500 格）：5 列各 **100/100** 命中 `Monster.csv`（659 个怪物 id，1..836），值域 1..154；每列去重 75/76/76/76/76，五列并集 **77** 个不同 id。
- `AuxA`（5 列）：每列非零 28/28/28/28/29，合计 **141/141** 命中 `Monster.csv`；值域 0..128，去重 27/27/27/27/28。
- `AuxB`（5 列）：取值集合恒 **{0, 31, 101}**，每列非零 2/100（合计 10）；`(AuxA, AuxB)` 组合仅出现 `(14, 31)` 与 `(49, 101)`（在 5 个 slot 里滑过）；`AuxB` 非零行 = 10..14（31）与 32..36（101）；非零值 10/10 也命中 `Monster.csv`。
- 行模式：行 L 的前 4 个 slot 基本等于行 L-1 的后 4 个 slot（滑窗）；全表 396 次比较 393 次成立，**3 处例外**：行 26 slot5 `(24,30,0)` ≠ 行 27 slot4 `(24,0,0)`；行 30 slot2 `(30,0,0)` ≠ 行 31 slot1 `(24,0,0)`；行 38 slot2 `(54,0,0)` ≠ 行 39 slot1 `(93,0,0)`；只登记为实测事实，不解释。
- 均一行：行 1 与行 87..100 共 15 行的 5 个 slot 全相等（行 1 = 5×(1,0,0)；行 87..100 = 5×(132,0,0)）。
- 锚点行（EntryId 为 1,5,10,32,80,100，原值 16 元组）：
  - 1: `1,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0`
  - 5: `5,1,0,0,2,0,0,3,0,0,4,0,0,5,0,0`
  - 10: `10,6,11,0,7,15,0,9,16,0,8,12,0,13,14,31`
  - 32: `32,36,46,0,47,100,0,27,92,0,48,67,0,37,49,101`
  - 80: `80,121,0,0,122,0,0,119,0,0,118,128,0,129,0,0`
  - 100: `100,132,0,0,132,0,0,132,0,0,132,0,0,132,0,0`
- 完整 100 行见 `Assets/Data/SuryunMonster.csv`。

## 3. 交叉引用（measured）

- `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）文本扫描 `SuryunMonster` / `SuryunLevelChange` / `Suryun` / `suryun` / `SURYUN` **0 命中**。
- 同目录兄弟表 `SuryunLevelChange.bin`（1446 B）、`Suryundata.bin`（10094 B）未接入、不解释。
- `DT_Monster` 659 行；本表 MonsterId 500/500、AuxA 非零 141/141、AuxB 非零 10/10 命中其 MonsterId 列。
- `AuxA`/`AuxB` 语义与消费方未证，`not_interpreted` 4 条；`MonsterId` 只按「值命中 MonsterList」登记，不解释为生成规则。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_SuryunMonster`（官方 `UDataTable`，100 行；`Content/Data/DT_SuryunMonster.uasset` 51644 B sha256 `2b1f4890c1e16051349502ee63e7089cd93b26771f9da9d5adc85f5fea36b692`，02:22:40）。
- 行类型：`FLXJSuryunMonsterRow : public FTableRowBase`（`Source/LingXuJie/LXJSuryunMonsterTable.h`）：16 个 `int32` UPROPERTY：`EntryId` + `Slot1MonsterId, Slot1AuxA, Slot1AuxB` … `Slot5AuxB`；`Name` 为行名（十进制 `EntryId`）。
- 运行时：`LXJSuryunMonsters`（`Source/LingXuJie/LXJSuryunMonster.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_SuryunMonster.DT_SuryunMonster`，缺表报一次 `UE_LOG(LogTemp, Error, "[LingXuJie] SuryunMonsterTable: ... is missing ...")` 并返回空目录/空指针；`All()` 返回 100 条按 `EntryId` 升序（1..100），`FindByEntryId(int32)` 精确查。**未改任何玩法**：原型不读这张表。
- 测试：`LingXuJie.SuryunMonster.Table`（`/Game/Data/DT_SuryunMonster` 100 行 + 6 锚点行 1/5/10/32/80/100 逐字段 + 行名=十进制 EntryId + 100 个互异 EntryId + min 1 max 100 + AuxB 取值仅 3 种 + 行 100 存在、101 与 0 非行）、`LingXuJie.SuryunMonster.Reader`（`All()` 100 且 `EntryId==index+1`、6 锚点、`FindByEntryId` 全命中、0/101/-1 为 nullptr）。
- 冻结产物：`Assets/Data/SuryunMonster.csv`（17 列 `Name,EntryId,Slot1MonsterId,Slot1AuxA,Slot1AuxB,...,Slot5AuxB`，100 行，4603 B，sha256 `23738b68a42f2d7441a7f53194998f1d9adaa1965b1dd1406ccc046dd9086b68`）；`Assets/Data/suryun_monster_schema.json`（33475 B，sha256 `6716a41d9e87817a0b325a0fccd1261cc628604214a6eb02986cf42838e2d460`）；`Assets/Data/authoritative_manifest.json`（46978 B，sha256 `453c28aed98d5dfcf760ae216db411c8252ac248442ae7b34381baf3fc99b574`，`suryun_monster` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# SuryunMonster : 100 rows, EntryId 1..100, MonsterId 500/500 hit MonsterList (77 distinct), AuxA nonzero 141/141 hit, AuxB nonzero 10 (0/31/101), window shift 393/396
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... siege_war_map_info_rows=5 suryun_monster_rows=100
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SuryunMonster rows=100
bash Tools/run_tests.sh
# completed=79 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：无实现偏差。`AuxB` 的取值集合按实测排序串写为 `(0/31/101)`（含 0）；卡与文档已按实测值记录。
- 盲区：
  - 没有找到读取 `SuryunMonster.bin` 的反编译消费方源码/文档（5141 文件 / 674031328 B 扫描 0 命中）；5 个槽位、`MonsterId`/`AuxA`/`AuxB` 的运行时含义、单位与业务语义只是 `not_interpreted`（刷怪波次/阵容等联想均属 hypothesis）。
  - `AuxB` 取值 {0,31,101} 与「0 = 空位」、窗口 393/396 且 3 处断点在第 26→27/30→31/38→39 行的规律只是观察，未证。
  - `EntryId` 是 1-based 行号（源无 id 列），不是源字段；100 行是否构成固定队列未证。
  - 该表未接入任何玩法/UI/刷怪/地图逻辑（未改数值/HUD/关卡）；同批候选 `TitanBreakList.bin`、`SuryunLevelChange.bin`、`Suryundata.bin`、`FlagNpcInfo.bin`、`PetMergeList.bin` 等仍未接入；未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。

## 7. 最终验证（measured，2026-12-29）

- 限流解除后关编辑器重编：`editor_restart.py --status` 显示 3 次（01:21:11 / 01:59:22 / 02:09:41），解锁 02:21:11；`editor_restart.py --action close --reason "LXJ-634 class layout: new FLXJSuryunMonsterRow USTRUCT for DT_SuryunMonster"` 02:21:20 成功（editor closed）。
- `bash Tools/build_all.sh --skip-level`：02:21:25 开始，**Result: Succeeded**，exit 0，02:21:39 Done（module 02:21:38）。
- `EditorGuard.ps1 -Action restart`：02:21:56 **MCP server is listening on 127.0.0.1:8000**；`SetupLayout.ps1` 02:22:28 layout applied（editor 0,0 1494x864；content 0,870 1494x516；chat 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：**28 张表导入全部 PASS**，含 `AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SuryunMonster rows=100`；`Content/Data/DT_SuryunMonster.uasset` 51644 B 02:22:40。
- `bash Tools/run_tests.sh`：**completed=79 failed=0 / ALL TESTS PASSED**（02:23:06）；`LingXuJie.SuryunMonster.Table` Success、`LingXuJie.SuryunMonster.Reader` Success；`Saved/Logs/tests.log` 中 `Assertion failed` / `Result={Fail}` **0 行**。
- `bash Tools/log_scan.sh`：**RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)**（02:23:11）。
- 门禁（提交前）：`py Tools/authoritative_tables.py --check` PASS（`suryun_monster_rows=100`）；`py Tools/preflight.py` ready；`bash Tools/audit_tooling.sh` RESULT: clean；`py Tools/audit_data.py` 115/115 hashes match + skill doc matches FIXED_PAYLOAD_17；`py Tools/harvest_skill.py --check` up to date；`py Tools/retro.py check` OK。
