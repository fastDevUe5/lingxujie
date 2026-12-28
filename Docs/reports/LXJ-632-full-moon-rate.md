# LXJ-632 报告：FullMoonRate.bin → DT_FullMoonRate（第二十六张权威表）

> 状态：工作提交见 `git log`（LXJ-632），NEXT-SESSION 新节由 handoff 写入。
> 结论：`client/Resource/FullMoonRate.bin`（3 行 `#directive<TAB>整数`）已解码冻结为 `Assets/Data/FullMoonRate.csv` + `full_moon_rate_schema.json`，导入官方 `UDataTable` `/Game/Data/DT_FullMoonRate`（`FLXJFullMoonRateRow : FTableRowBase`，3 行，行名 = 去 `#` 的 `Key`），新增只读 C++ 访问 `LXJFullMoonRates::All()`（源文件顺序 DUN/CHINESECAKE/NOTHING）与 `FindByKey(const FString&)`（精确大小写）与 2 条自动化测试。**没有找到消费方源码**，directive 含义与 `Value` 单位未证，只登记 `not_interpreted`、不接玩法。

## 1. 源与解码（measured）

| 项 | 值 |
| --- | --- |
| 源文件 | `client/Resource/FullMoonRate.bin`（研究区只读） |
| 容器 | CMHFile，version base `20150413`，mode `aes-256-ecb-zero-key`，源 62 B → 解码 37 B |
| 源 sha256 | `ce22ea67bd8e2e8d8ace9a5c62b7db6c943fcff8a85d59ca8dfe38c2331b43b9` |
| 解码 sha256 | `ab314c5692a26928ec966b1ad54d81f96a8c8cec5b3d36e8b92dc356558787fb` |
| 解码文本 repr | `'#DUN\t\t0\r\n#CHINESECAKE\t60\r\n#NOTHING\t40'` |
| 编码 | UTF-8（纯 ASCII；重编码逐字节相等） |
| 行/分隔 | 3 行 tab 分隔；第 1 行 3 个 token（含 1 个空 token），第 2/3 行 2 个 token；无表头、无空行 |
| 行尾 | CRLF × 2，无尾换行 |

## 2. 行值（字面命名，含义 `not_interpreted`）

| 行名 / `Key` | `Value` | 源行（字面） |
| --- | --- | --- |
| `DUN` | 0 | `#DUN\t\t0`（空中间 token 仅此一行） |
| `CHINESECAKE` | 60 | `#CHINESECAKE\t60` |
| `NOTHING` | 40 | `#NOTHING\t40` |

结构自洽（`measured`）：3 行 3 个互异 Key（最短 3 字符）；`Value` 最小值 0、最大值 60；`#DUN`/`X` 不是行名；stored row name == `Key`（精确大小写）。

CSV：`Assets/Data/FullMoonRate.csv`（71 B，`Name,Key,Value`，行名 = `Key` 后紧跟同值 `Key` 字段列与 `Value`；sha256 `17b5427275c1634e9223f14102ec7438a3be946e9ce043dad4cc69df4e1a1bde`）。
Schema：`Assets/Data/full_moon_rate_schema.json`（3456 B，sha256 `b0dac20165a9472174c1f2605a3866a1a59702f42db52a326fe8a6159a9f7df1`；2 列证据 + 3 行明细 + `not_interpreted` + 交叉引用 + provenance）。
Manifest：`Assets/Data/authoritative_manifest.json` 新增 `full_moon_rate` 段（42306 B，sha256 `4131c25b38afbb117726f147aa4cb3cd2fdcc6343750f665c699ea0158a8bef9`）。

## 3. 交叉引用（measured）

- 扫描 `client` + `.scratch/lunaref_utf8`（5147 文件、2525423033 B）：`FullMoonRate` / `FullMoon` / `FULLMOON` / `CHINESECAKE` / `NOTHING` **0 命中**（无消费方源码）。
- 同目录 `Titan*` 6 个 `.bin`（`TitanBreakList`/`TitanList`/`TitanMixList`/`TitanPartsKind`/`TitanRule`/`TitanUpgradeInfo`）只是同目录 companion，无引用关系证据。
- 结论：没有读取本表的反编译源码/文档；三个 directive 与 `Value` 的运行时含义、单位、消费方未证（满月/年糕/无事等联想均属 `hypothesis`）；第 1 行为何多一个空 tab token 未证，按源字面冻结。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_FullMoonRate`（官方 `UDataTable`，3 行；行结构 `FLXJFullMoonRateRow : public FTableRowBase`，`UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FullMoonRate")` 字段 `FString Key`、`int32 Value`，见 `Source/LingXuJie/LXJFullMoonRateTable.h`；`Name` 为行名 = `Key`）。
- C++：`Source/LingXuJie/LXJFullMoonRate.h/.cpp` 只读访问 `LXJFullMoonRates::All()`（源文件顺序 3 条：DUN → CHINESECAKE → NOTHING）/`FindByKey(const FString&)`（`Equals(Key, ESearchCase::CaseSensitive)` 精确匹配，不剥 `#`）；懒加载 `/Game/Data/DT_FullMoonRate.DT_FullMoonRate`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`）。**没有改任何玩法**。
- 测试：`LingXuJie.FullMoonRate.Table` 与 `LingXuJie.FullMoonRate.Reader` 两条（Table：3 行 + 3 锚点行 Key/Value 逐字段 + 行名=Key（精确大小写）+ 3 Key 互异 + 行名恰为 DUN/CHINESECAKE/NOTHING + 最短 Key 3 + Value 0..60 + `#DUN`/`X` 非行；Reader：`All()` 3 条源顺序 + `FindByKey` 全部命中 + CHINESECAKE 60 / NOTHING 40 + `#DUN`/`dun`/空串为 `nullptr`）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# FullMoonRate : 3 rows, Key DUN/CHINESECAKE/NOTHING, Value 0/60/40
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4 quest_regen_rows=16 ins_dg_rank_rows=9 fullmoon_rate_rows=3
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FullMoonRate rows=3
bash Tools/run_tests.sh
# completed=75 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差/流程记录：**首轮测试返工 1 次**。首跑 `run_tests.sh` `completed=75 failed=2`（`Saved/Logs/tests.log`：`Expected 'Key dun is not a row' to be null [LXJFullMoonRateTests.cpp(135)]`、`Expected 'Key dun is not a row' to be 0, but it was 1 [LXJFullMoonRateTests.cpp(87)]`）；根因是 UE 的 `FString::operator==` 默认忽略大小写、`UDataTable::FindRow(FName)` 也忽略大小写 —— 测试却断言 `dun` 必须查不到。修复：`FindByKey` 改用 `Equals(Key, ESearchCase::CaseSensitive)` 保持精确匹配契约；Table 测试删去对 FName 查找大小写敏感的断言，改为对行名 `ToString` 用 `Equals(..., ESearchCase::CaseSensitive)` 断言精确大小写（行名恰为 DUN/CHINESECAKE/NOTHING）；已加教训 L176。修复后重编并重跑见下。
- 构建链（measured）：`--check` PASS → 01:21:06 `editor_restart.py --action close --reason "LXJ-632 class layout: new FLXJFullMoonRateRow USTRUCT for DT_FullMoonRate"` 成功 → `build_all.sh --skip-level` 01:21:27 `Result: Succeeded`（exit 0）→ `EditorGuard.ps1 -Action restart` 01:21:47 `MCP server is listening on 127.0.0.1:8000` → `SetupLayout.ps1` `layout applied` → `uepy.sh` 26 表 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含 `DT_FullMoonRate rows=3`）→ 首跑测试 75/2 → 修复 → 01:59 后限流解锁重编重跑（最终结果以本文件末尾「最终验证」为准）。
- 盲区：① `FullMoonRate.bin` 无消费方源码/文档（5147 文件 / 2525423033 B 扫描 0 命中），directive 含义/单位与 `Value` 运行时含义未证（`not_interpreted`）；② 第 1 行双 tab 空 token 原因未证，按源冻结；③ `FindByKey` 为精确大小写匹配，而 `UDataTable` 的 FName 行查找忽略大小写（引擎语义），两者行为差异已写入文档；④ 该表未接入任何玩法/活动/掉落/概率系统（未改数值/HUD/关卡）；⑤ 未重烤 Shipping、未跑 PIE（无视觉改动）；⑥ 不承诺法律零风险。

## 7. 最终验证（修复后，measured）

- `bash Tools/build_all.sh --skip-level`：01:59:27 `Result: Succeeded`（exit 0，module 01:59:26 在源码修改之后）；`EditorGuard.ps1 -Action restart` 01:59:44 `MCP server is listening on 127.0.0.1:8000`；`SetupLayout.ps1` `layout applied`。
- `bash Tools/run_tests.sh`：02:00:44 `completed=75 failed=0`；`Saved/Logs/tests.log` 中 `Path={LingXuJie.FullMoonRate.Reader}` 与 `Path={LingXuJie.FullMoonRate.Table}` 两条 `Test Completed. Result={Success}`；`ALL TESTS PASSED`。
- `bash Tools/log_scan.sh`：`RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`，exit 0。
- 门禁：`py Tools/audit_data.py` `outputs : 115/115 hashes match` + `skill doc : matches FIXED_PAYLOAD_17`；`bash Tools/audit_tooling.sh` `RESULT: clean`；`py Tools/harvest_skill.py --check` `class register is up to date`；`py Tools/retro.py check` `lessons: 176 (enforced=56, documented=120, debt=0) RESULT: OK`；`py Tools/preflight.py` `PREFLIGHT: ready`。
- 结论：本卡的 4 条验收命令全部达到期望；首轮 2 条失败由 FString/FName 大小写语义引起，已修复并留教训 L176，不涉及数值/语义变更。
