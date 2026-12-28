# LXJ-607 报告：权威数据表管线（2026-12-28）

## 目标

把固定 CN2025 官方客户端 `client/Resource/**/*.bin` 落成可复现的解码库存，并把第一张玩法表 `characterExpPoint.bin`（升级经验）经官方 `UDataTable` 接入 `ULXJProgressComponent`，删除自造线性曲线 `50 + 50*Level`。

## 改了什么

| 文件 | 变更 |
| --- | --- |
| `Tools/authoritative_tables.py`（新） | CMHFile 五版本基解码（`20040308` simple / `20090506` AES 标准键 / `20150413`、`20230131` AES 零密钥 / `15042016` blocked）；扫 `client/Resource/**/*.bin` 110 个文件写 `Assets/Data/authoritative_inventory.json`；`characterExpPoint.bin` → `Assets/Data/LevelExp.csv`（`Name,Level,ExpRequired`，100 行）+ `Assets/Data/authoritative_manifest.json`（sha256/行数/范围）；`--check` 只算不写；无 `--check` 的 plain 模式写文件；编辑器内模式（`uepy.sh`）用 `UDataTableFactory` + `FillDataTableFromCSVFile` 导入 `/Game/Data/DT_LevelExp` |
| `Source/LingXuJie/LXJLevelExpTable.h`（新） | `USTRUCT(BlueprintType) FLXJLevelExpRow : public FTableRowBase`：`int32 Level`、`int64 ExpRequired`（第 91–100 行超过 int32） |
| `Source/LingXuJie/LXJProgressComponent.h/.cpp` | 新增 `static int64 ExperienceRequiredForLevelExact(int32)`：`LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_LevelExp.DT_LevelExp"))` + `TWeakObjectPtr` 缓存；按行名 `FString::FromInt(Level)` 查行、clamp `1..LevelCap(60)`；缺表/缺行只记 `UE_LOG` 并返回 0。`Experience` 改 `double`，`AddExperience` 用精确整数判定，`GetExperiencePercent` double 判定；旧 `float` 接口 `ExperienceRequiredForLevel` 保留为显示包装；删除 `50.f + 50.f * Level` |
| `Source/LingXuJie/Private/Tests/LXJProgressTests.cpp` | 旧断言换权威值；新增 `LingXuJie.Progress.LevelExpTable`（资产 100 行、行 1=12、行 100=5089088105、Level 字段=行号） |
| `Docs/AUTHORITATIVE-TABLES.md`（新） | 权威表资料表：复现命令、解码规则、35 blocked 名单、已接入/未接入表清单、盲区 |
| `Assets/Data/`（新，3 个 JSON/CSV，入库） | 库存/CSV/清单。`Content/Data/DT_LevelExp.uasset` 被 `Content/*` 忽略不入库，由 `uepy.sh` 重建 |

## 验证（2026-12-28 实测，全部通过）

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100

bash Tools/build_all.sh --skip-level
# Result: Succeeded ; module timestamp after source edit

bash Tools/run_tests.sh
# completed=25 failed=0 ; ALL TESTS PASSED（含 LevelExpTable Success）

py Tools/preflight.py        # PREFLIGHT: ready
bash Tools/log_scan.sh       # RESULT: 0
bash Tools/audit_tooling.sh  # RESULT: clean
py Tools/audit_data.py       # skill doc : matches FIXED_PAYLOAD_17
py Tools/harvest_skill.py --check  # class register is up to date
```

流程合法性：类布局变化（新 USTRUCT + 字段 float→double）走合法关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-607 class layout change: new FLXJLevelExpRow USTRUCT plus progress Experience float-to-double needs a full link (AGENTS 2b case 1)"`）→ `build_all.sh --skip-level` → 重启编辑器（`EditorGuard.ps1 -Action restart`）+ `Tools\SetupLayout.ps1` → 导入表 → 测试。

## 数据（客户端权威值，`measured`）

- `characterExpPoint.bin`：20150413 基、AES 零密钥、100 行 × 2 列（UTF-8/ASCII）。L1=12、L2=33、L3=80、L4=147、L5=236、L6=347、L10=1662、L30=115342、L59=30564588、L60=36618471、L100=5089088105。1..59 合计 181,048,074（到 60 级）。
- 库存：110 文件；75 decoded（`20040308`=42、`20150413`=12、`20230131`=21）、35 blocked（`15042016` 未知密钥，不猜）。已解码但未接入的关键表：`ItemList` 18075×61 GBK、`MonsterList` 659×79 GBK、`SkillList` 1907×151 GBK、`ItemMixList` 65312×28、`PetList` 138×51、`Tooltipinfo` 26065 行、`ModList_M/W` 857 行（855 条目）。35 张 blocked 含 `MapChange`、`MapKindInfo`、`NpcList`、`StaticNpc`、`StateInfo`、`PremierSkill`、`SkillLevelSwapList`、`SkillchangeList`、`AbilityBaseInfo_N`、`AbilityCalcInfo`、`ItemEffect`、`MonsterSpeechList` 等。
- 重要发现（旧工程常量与研究区旧 `tables/` 未入库不一致）：`ModList_M/W.bin` 实有 **855** 个条目（次行声明 855）；旧脚本写死 954。本次只登记不修改旧常量（不在本卡范围）。
- 玩法占位值（自造）未动：其他升级相关、技能、怪物数值与地图生成器等仍为原型自造值，仅 LevelExp 已换权威源。

## 证据覆盖与盲区（硬约束 21）

- 覆盖：110 文件容器层解码状态（CRC + 滚动校验都通过才 decoded）；`characterExpPoint.bin` 100 行与 CSV、资产逐值一致（单测按权威值驱动实际组件逻辑）；类布局变化走全编；所有验收命令已在本机执行并取得期望输出。
- 盲区：① 解码通过 ≠ 列语义正确；ItemList/MonsterList/SkillList 等列义未证，仅库存登记，不能进玩法。② 35 张 blocked 表需研究区给出密钥来源。③ HUD 的 `float` 显示接口对 >2^24 的值按 float 显示（内部 `double` 判定精确）。④ 内存缺表时无经验曲线（有意不设自造回退）。⑤ 仅编辑器模式/PIE 自动化测试验证，未重烤 Shipping（本轮不改 Shipping 相关）。⑥ 编辑器当前仍运行于测试完成后的状态（未关闭）。
