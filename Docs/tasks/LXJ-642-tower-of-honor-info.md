# 任务卡：LXJ-642（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`a1e03c97`（LXJ-641 收尾指针，工作提交 `55fe648c`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/TowerOfHonorInfo.bin`（CMHFile version base `20230131`，`aes-256-ecb-zero-key`，源 13614 B → 解码 13592 B，严格 CP949 且重编码逐字节相等，134 行 CRLF、无尾换行，135 行 × 42 tab 列）冻结为 `Assets/Data/TowerOfHonorInfo.csv` + `Assets/Data/tower_of_honor_info_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_TowerOfHonorInfo`（`FLXJTowerOfHonorInfoRow : FTableRowBase`，120 行），并提供只读 C++ 访问 `LXJTowerOfHonorInfos::All()`（行顺序与源一致）与 `FindByRowName(const FString&)`（大小写敏感）。

证据（`measured`，`Saved/AgentScratch/lxj642_probe*.py` / `lxj642_probe.txt` / `lxj642_analyze.txt` / `lxj642_dump.txt` / `lxj642_full.txt` 实测）：
- 135 行 = 8 条 `//` 表头注释 + 7 行空行 + 120 行数据；8 条 directive：`*FLOOR_MAX`(1 行: 50)、`*PLAYER_MAX_PER_FLOOR`(1 行: 50)、`*TIMES`(1 行: 5,20,5,2)、`*START_TIME`(6 行: day 1..6, 21, 35)、`*GROUP`(3 行: groupNo 1..3, mapNo 240/241/242, entryMapMoveNo 1310/1311/1312, 后 20 个楼层号，尾部补 0)、`*REVIVAL_POINT`(8 行: X Z 对)、`*RESULT_REWARD`(50 行: floor 1..50 + 61868,1 ×3)、`*RANKING_REWARD`(50 行: floor 1..50 + 20 对(索引,数))。
- 行名：单行段 `FLOOR_MAX` / `PLAYER_MAX_PER_FLOOR` / `TIMES`；多行段 `<SECTION>_<序号>`（`START_TIME_1..6`、`GROUP_1..3`、`REVIVAL_POINT_1..8`、`RESULT_REWARD_1..50`、`RANKING_REWARD_1..50`），共 120 行。
- 宽表 83 列（第 1 列 Name）：`Name,Section,FloorMax,PlayerMaxPerFloor,PrepMinutes,BattleMinutes,ResultMinutes,EarlyEndMinutes,StartDay,StartHour,StartMinute,GroupNo,MapNo,EntryMapMoveNo,Floor1..Floor20,RevivalX,RevivalZ,Floor,KeyRewardItemId,KeyRewardItemCount,KillRewardItemId,KillRewardItemCount,JoinRewardItemId,JoinRewardItemCount,Rank1ItemId,Rank1Count,Rank2ItemId,Rank2Count,...,Rank20ItemId,Rank20Count`。不适用单元格落 `-1` 哨兵；字面 0（如尾部补 0 楼层、未发放奖励对 0,0）保留 0。
- 列语义按源注释字面直译（`층(최대)` 最大层数、`한층에 최대 인원` 每层最大人数、`준비/전투/결과/조기 종료 시간(분)`、`요일 시 분`、`그룹번호 맵번호 입장 맵 이동 번호 층×20`、`부활지점 X Z`、`결과 보상(인덱스 0이거나 수가 0이면 지급 안함)`、`순위 보상(...)`）；运行期机制未证，标 `not_interpreted`。
- 4 个锚点行（全字段，实测）：`FLOOR_MAX`、`TIMES`、`GROUP_2`、`RANKING_REWARD_50`（完整原文见 schema `anchor_rows`）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 683 节 / LXJ-641）
- `Tools/authoritative_tables.py`（`AUTO_HUNTING_*`、`load_auto_hunting_info`、`render_auto_hunting_info_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_auto_hunting_info_table`、`main`）
- `Source/LingXuJie/LXJAutoHuntingInfoTable.h`、`LXJAutoHuntingInfo.h/.cpp`、`Private/Tests/LXJAutoHuntingInfoTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-641-auto-hunting-info.md`、`Docs/tasks/LXJ-641-auto-hunting-info.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TowerOfHonorInfo.csv`、`Assets/Data/tower_of_honor_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTowerOfHonorInfoTable.h`、`Source/LingXuJie/LXJTowerOfHonorInfo.h`、`Source/LingXuJie/LXJTowerOfHonorInfo.cpp`
- `Source/LingXuJie/Private/Tests/LXJTowerOfHonorInfoTests.cpp`
- `Docs/tasks/LXJ-642-tower-of-honor-info.md`、`Docs/reports/LXJ-642-tower-of-honor-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`，如需要）

## 禁止

- 不把 `TowerOfHonorInfo.bin` 接入玩法/塔层/奖励/排名；不把 `KeyRewardItemId/KillRewardItemId/JoinRewardItemId/Rank*ItemId` 当作已证玩法语义；不改原型玩法数值、HUD、关卡与已接入的三十五张表的行为。
- 不重烤 Shipping；不扩到其它表（ItemMixList / TitanMixList / FlagNpcInfo / TitanBreakList 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJTowerOfHonorInfoRow`；重启限流 3 次/60 分钟，逐条滑出，先查 `py Tools/editor_restart.py --status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `TOWER_OF_HONOR_*` 常量、`load_tower_of_honor_info(items)`（`decode_record` 校验 + strict CP949 + CRLF/行数/列数/锚点校验）、`render_tower_of_honor_info_csv/schema`，接入 `render_manifest` / `build_outputs` / `status_line` / `check_outputs` / `import_tower_of_honor_info_table` / `main`；纯 py 写盘并 `--check`。
2. C++：`LXJTowerOfHonorInfoTable.h`、`LXJTowerOfHonorInfo.h/.cpp`、`Private/Tests/LXJTowerOfHonorInfoTests.cpp`（`LingXuJie.TowerOfHonorInfo.Table` / `.Reader`）。
3. 等限流解锁 → close（原因：LXJ-642 class layout: new FLXJTowerOfHonorInfoRow USTRUCT for DT_TowerOfHonorInfo）→ `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-642-tower-of-honor-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十六张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj642_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# TowerOfHonorInfo : 120 rows, 8 sections (8 comments, 7 blank lines), 0 directive rows unparsed, 20 floor slots per group (floors 1..50), 20 rank slots, reward ids 59233,59234,59235,59241,61868 (ItemList 5/5) + AUTHORITATIVE_TABLES: PASS ... tower_of_honor_info_rows=120
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TowerOfHonorInfo rows=120
bash Tools/run_tests.sh
# completed=95 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：解码可复现（源/解码 sha256 冻结、AES zero key、strict CP949 重编码相等）、135 行 = 8 注释 + 7 空行 + 120 数据、8 条 directive 逐 token/逐行校验、120 行 83 列落 CSV/schema/DataTable/C++ 读取、行名规则、`-1` 哨兵与字面 0 保留、4 锚点行全字段、与 `ItemList.bin` 的奖励物品交叉验证（61868 / 59235 / 59241 / 59233 / 59234 全部命中）、`not_interpreted` 台账。
- 盲区：**没有找到读取 `TowerOfHonorInfo.bin` 的消费方**（xref 扫描 client + `.scratch/lunaref_utf8` 5139 文件、628,370,016 B，0 命中；`PreLoadData` 不含 240/241/242）；运行期机制（段语义、奖励发放条件、地图/传送含义）未证；未接玩法/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj642_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj642_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：本工作提交（`DT_TowerOfHonorInfo` 120 行 × 83 列；工具 + C++ 只读层 + 2 测试）；完整证据见 `Docs/reports/LXJ-642-tower-of-honor-info.md` 与 NEXT-SESSION 第 684 节。
- 验收：`py Tools/authoritative_tables.py --check` → `TowerOfHonorInfo : 120 rows, 8 sections ... 20 floor slots per group (floors 1..50) ... tower_of_honor_info_rows=120`；`uepy` → `DT_TowerOfHonorInfo rows=120`；`run_tests` completed=95 failed=0；`log_scan` RESULT: 0；门禁全绿。
- 偏差与风险：奖励物品 id 校验首版误含 `-1` 哨兵已改为只扫 RESULT_REWARD/RANKING_REWARD；盲区=无消费方证据（5139 文件 0 命中、PreLoad 不含 240..242）、8 段语义 `not_interpreted`、未接玩法、未重烤 Shipping/PIE。
