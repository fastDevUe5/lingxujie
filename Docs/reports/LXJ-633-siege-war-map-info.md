# LXJ-633 报告：SiegeWarMapInfo.bin → DT_SiegeWarMapInfo（第二十七张权威表）

> 状态：工作提交见 `git log`（LXJ-633），NEXT-SESSION 新节由 handoff 写入。
> 结论：`client/Resource/SiegeWarMapInfo.bin`（5 条 `#VILLAGEMAP<TAB>2<TAB><MapId><TAB>5` + 空行 + `END`）已解码冻结为 `Assets/Data/SiegeWarMapInfo.csv` + `siege_war_map_info_schema.json`，导入官方 `UDataTable` `/Game/Data/DT_SiegeWarMapInfo`（`FLXJSiegeWarMapInfoRow : FTableRowBase`，5 行，行名 = 十进制 `MapId`），新增只读 C++ 访问 `LXJSiegeWarMapInfos::All()`（`MapId` 升序）与 `FindByMapId(int32)` 与 2 条自动化测试。**没有找到消费方源码**，`Directive`/`Kind`/`Value` 的语义与单位未证，只登记 `not_interpreted`、不接玩法。

## 1. 源与解码（measured）

| 项 | 值 |
| --- | --- |
| 源文件 | `client/Resource/SiegeWarMapInfo.bin`（研究区只读） |
| 容器 | CMHFile，version base `20040308`，mode `simple`，源 116 B → 解码 102 B |
| 源 sha256 | `16decccb59cac2c260e2d4f85962ff3ece5ab458c6640ed62757b60931fb316a` |
| 解码 sha256 | `14f07940f18ea3ada4b85c52d8903624988f2ad8cab15b1fcf9ee020360bd1d4` |
| 解码文本 repr | `'#VILLAGEMAP\t2\t1\t5\r\n#VILLAGEMAP\t2\t6\t5\r\n#VILLAGEMAP\t2\t7\t5\r\n#VILLAGEMAP\t2\t12\t5\r\n#VILLAGEMAP\t2\t17\t5\r\n\r\nEND'` |
| 编码 | UTF-8（纯 ASCII；重编码逐字节相等） |
| 行/分隔 | 7 行：5 条 4-token tab 行 + 1 空行 + `END` 终止行；无表头 |
| 行尾 | CRLF × 6，无尾换行 |

## 2. 行值（字面命名，含义 `not_interpreted`）

| 行名 / `MapId` | `Directive` | `Kind` | `MapId` | `Value` | 源行（字面） |
| --- | --- | --- | --- | --- | --- |
| `1` | `VILLAGEMAP` | 2 | 1 | 5 | `#VILLAGEMAP\t2\t1\t5` |
| `6` | `VILLAGEMAP` | 2 | 6 | 5 | `#VILLAGEMAP\t2\t6\t5` |
| `7` | `VILLAGEMAP` | 2 | 7 | 5 | `#VILLAGEMAP\t2\t7\t5` |
| `12` | `VILLAGEMAP` | 2 | 12 | 5 | `#VILLAGEMAP\t2\t12\t5` |
| `17` | `VILLAGEMAP` | 2 | 17 | 5 | `#VILLAGEMAP\t2\t17\t5` |

结构自洽（`measured`）：5 条数据行首 token 均为裸 `#VILLAGEMAP`（去 `#` 存入 CSV 的 `Directive` 列），后三个 token 为规范十进制整数；`Kind` 恒 2、`Value` 恒 5、`MapId` 1/6/7/12/17 互异且升序；第 6 行为空行、第 7 行为 `END`；行名 = 十进制 `MapId`。

CSV：`Assets/Data/SiegeWarMapInfo.csv`（131 B，`Name,Directive,Kind,MapId,Value`，行名 = 十进制 `MapId`；sha256 `d7ca8f9ef2ddfeb92cb6e03ef103a22b2e8eba543d96e4016daac224d3c9917e`）。
Schema：`Assets/Data/siege_war_map_info_schema.json`（4482 B，sha256 `4458bb36b7ec845d30f4902f4519da42b1bb275781e6eef52e80f8c5b9f34171`；4 列证据 + 5 行明细 + `not_interpreted` + 交叉引用 + provenance）——注：sha256 由 `Get-FileHash` 取大写转小写。
Manifest：`Assets/Data/authoritative_manifest.json` 新增 `siege_war_map_info` 段（43890 B，sha256 `65c378dad9f169bae4dc447ab9171303d5488eb30815bfc424efc81360897575`）。

## 3. 交叉引用（measured）

- 扫描 `client` + `.scratch/lunaref_utf8`（5141 文件、674031328 B）：`SiegeWarMapInfo` / `VILLAGEMAP` / `VillageMap` / `siegemap` / `Siegemap` / `siegewar` **0 命中**（无消费方源码）。
- `PreLoadData.bin` 的 15 个 `#MAPNUM` 地图 id（6,7,8,12,13,15,17,18,19,20,35,40,59,60,65）命中 **4/5**（`6/7/12/17`；`1` 不在其中）。
- `Client/MonsterInfoInMap.bin` 的 14 个 map id（2,9,10,11,14,18,21,25,35,66,67,68,69,70）命中 **0/5**。
- 同目录 `FortWarReward.bin`（62 B）、`GuildTournamentReward.bin`（238 B）、`SiegeWarReward.bin`（574 B）只是 companion，无引用关系证据。
- 结论：没有读取本表的反编译源码/文档；`Directive`/`Kind`/`Value` 的运行时含义、单位、消费方未证（"攻城战地图列表"等联想均属 `hypothesis`）；`END` 与空行的解析器行为未证。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_SiegeWarMapInfo`（官方 `UDataTable`，5 行；行结构 `FLXJSiegeWarMapInfoRow : public FTableRowBase`，`UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SiegeWarMapInfo")` 字段 `FString Directive`、`int32 Kind`、`int32 MapId`、`int32 Value`，见 `Source/LingXuJie/LXJSiegeWarMapInfoTable.h`；`Name` 为行名 = 十进制 `MapId`）。
- C++：`Source/LingXuJie/LXJSiegeWarMapInfo.h/.cpp` 只读访问 `LXJSiegeWarMapInfos::All()`（`MapId` 升序 1/6/7/12/17）/`FindByMapId(int32)`；懒加载 `/Game/Data/DT_SiegeWarMapInfo.DT_SiegeWarMapInfo`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`）。**没有改任何玩法**。
- 测试：`LingXuJie.SiegeWarMapInfo.Table` 与 `LingXuJie.SiegeWarMapInfo.Reader` 两条（Table：5 行 + 5 锚点行 Directive/Kind/MapId/Value 逐字段 + 行名=十进制 MapId（`ESearchCase::CaseSensitive`）+ MapId 5 个互异 + 行名恰为 1/6/7/12/17 + 最小 1/最大 17 + `2`/`END`/`#VILLAGEMAP` 非行；Reader：`All()` 5 条按 1,6,7,12,17 升序逐条断言 + `FindByMapId` 全部命中 + `FindByMapId(17)`/`FindByMapId(1)` 字段校验 + `0`/`2`/`-1` 返回 `nullptr`）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# SiegeWarMapInfo : 5 rows, Directive VILLAGEMAP, MapId 1/6/7/12/17, Kind 2, Value 5
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30 deal_cash_item_rows=368 titan_upgrade_rows=55 titan_parts_kind_rows=92 skill_option_list_rows=27 item_break_rows=204 item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4 job_skill_rows=13 unique_item_mix_list_rows=126 unique_item_option_list_rows=411 skill_area_list_rows=3 guild_level_rows=4 quest_regen_rows=16 ins_dg_rank_rows=9 fullmoon_rate_rows=3 siege_war_map_info_rows=5
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SiegeWarMapInfo rows=5
bash Tools/run_tests.sh
# completed=77 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：无（首轮编译/导入/测试按计划）。流程记录：本轮重启限流 3 次（01:09:20 / 01:21:11 / 01:59:22），解锁时刻 = 最早一条 + 60 分钟 = 02:09:20（逐条滑出，见 L174）；`Saved/AgentScratch/lxj633_chain.sh` 在 02:09:36 启动并自动执行 close → build → restart → layout（见第 7 节）。
- 盲区：① `SiegeWarMapInfo.bin` 无消费方源码/文档（5141 文件 / 674031328 B 扫描 0 命中），`Directive`/`Kind`/`Value` 的运行时含义与单位未证（`not_interpreted`）；② `MapId` 与 `PreLoadData` 4/5 命中（缺 `1`）的原因未证，`MapId` 与 `MonsterInMap` 0/5 命中；③ 空行 + `END` 只按字面核对为终止标记，加载器行为未证；④ 该表未接入任何玩法/UI/攻城/地图加载逻辑（未改数值/HUD/关卡）；⑤ 未重烤 Shipping、未跑 PIE（无视觉改动）；⑥ 不承诺法律零风险。

## 7. 最终验证（measured）

- 构建链（measured）：02:09:41 `editor_restart.py --action close --reason "LXJ-633 class layout: new FLXJSiegeWarMapInfoRow USTRUCT for DT_SiegeWarMapInfo"` 成功（`editor: closed`、`recorded close`）→ `bash Tools/build_all.sh --skip-level` 02:09:54 `Result: Succeeded`（`build exit code: 0`，module 02:09:54）→ `EditorGuard.ps1 -Action restart` 02:10:12 `MCP server is listening on 127.0.0.1:8000`（restart exit=0）→ `SetupLayout.ps1` 02:10:45 `layout applied`（编辑器 0,0 1494x864、内容浏览器 0,870 1494x516、聊天 1500,646 1040x740）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：02:10:56 写入 `Content/Data/DT_SiegeWarMapInfo.uasset`（3105 B），`AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SiegeWarMapInfo rows=5`；27 张表全部 `PASS`（前 26 张幂等）。
- `bash Tools/run_tests.sh`：02:11:23 `completed=77 failed=0` / `ALL TESTS PASSED`；`Saved/Logs/tests.log` 中 `Path={LingXuJie.SiegeWarMapInfo.Reader}` 与 `Path={LingXuJie.SiegeWarMapInfo.Table}` 两条 `Test Completed. Result={Success}`，无 `Assertion failed` / `Result={Fail}`。
- `bash Tools/log_scan.sh`：`RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`，exit 0。
- 门禁：`py Tools/audit_data.py` `outputs : 115/115 hashes match` + `skill doc : matches FIXED_PAYLOAD_17`；`bash Tools/audit_tooling.sh` `RESULT: clean`；`py Tools/harvest_skill.py --check` `class register is up to date`；`py Tools/retro.py check` `lessons: 176 (enforced=56, documented=120, debt=0) RESULT: OK`；`py Tools/preflight.py` `PREFLIGHT: ready`。
- 结论：本卡的 4 条验收命令全部达到期望，首轮即通过，无返工。
