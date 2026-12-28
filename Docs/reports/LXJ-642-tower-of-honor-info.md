# LXJ-642 报告：TowerOfHonorInfo.bin → DT_TowerOfHonorInfo（第三十六张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\TowerOfHonorInfo.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20230131`，`aes-256-ecb-zero-key`；源 **13614 B** sha256 `8c0cf0d8724f8c0d99a088daaba0c397d0afb056e45976757e…21b2`（完整值见 `Assets/Data/tower_of_honor_info_schema.json` 的 `provenance.source_sha256`）→ 解码 **13592 B** sha256 `4953a2a153dc41b7ae15e663a29a1726c751705b73a280bdc0b6abb2d3e6c612`。
- 字符：严格 CP949（`cp949` 解码成功且重编码逐字节相等；`utf-8` 解码失败）。
- 行：135 行 = 8 条 `//` 注释（源行号 0/3/6/9/17/22/32/84）+ 7 行空行（2/5/8/16/21/31/83）+ 120 行数据；每行 tab 分隔、固定 42 列（尾部补空列）；CRLF × 134、无尾换行。
- 复现探针：`Saved/AgentScratch/lxj642_probe.py`（容器/解码/逐行 dump）、`lxj642_model.py`、`lxj642_full.py`（直方图/锚点）、`lxj642_scan.py`（交叉扫描）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 表头 83 列（第 1 列 `Name` 为行名）：
`Name,Section,FloorMax,PlayerMaxPerFloor,PrepMinutes,BattleMinutes,ResultMinutes,EarlyEndMinutes,StartDay,StartHour,StartMinute,GroupNo,MapNo,EntryMapMoveNo,Floor1..Floor20,RevivalX,RevivalZ,Floor,KeyRewardItemId,KeyRewardItemCount,KillRewardItemId,KillRewardItemCount,JoinRewardItemId,JoinRewardItemCount,Rank1ItemId,Rank1Count,...,Rank20ItemId,Rank20Count`。

- 8 条 directive / 120 数据行（段计数）：`*FLOOR_MAX` 1 行（50）、`*PLAYER_MAX_PER_FLOOR` 1 行（50）、`*TIMES` 1 行（5,20,5,2）、`*START_TIME` 6 行（day 1..6, 21, 35）、`*GROUP` 3 行（groupNo 1..3, mapNo 240/241/242, entryMapMoveNo 1310/1311/1312 + 20 个楼层号尾部补 0：G1 1,4,…,49+0×3；G2 2,5,…,50+0×3；G3 3,6,…,48+0×4）、`*REVIVAL_POINT` 8 行（X Z）、`*RESULT_REWARD` 50 行（floor 1..50 + 61868,1 ×3 全相同）、`*RANKING_REWARD` 50 行（floor 1..50 + 20 对 (索引,数)）。
- 排名奖励三甲按段：floor 1..19 = 59235（3/2/1）；20..39 = 59233（5/3/1）；40..50 = 59234（5/3/1）；4..10 名恒 59241（10,8,5,4,3,2,1）；11..20 名恒 (0,0)。
- 行名：单行段 `FLOOR_MAX` / `PLAYER_MAX_PER_FLOOR` / `TIMES`；多行段 `<SECTION>_<序号>`（`START_TIME_1..6`、`GROUP_1..3`、`REVIVAL_POINT_1..8`、`RESULT_REWARD_1..50`、`RANKING_REWARD_1..50`），共 120 行。
- 不适用单元格落 `-1` 哨兵；字面 0（尾部补 0 楼层、未发放奖励对 0,0）保留 0。
- 列语义来自源注释字面直译（`층(최대)`、`한층에 최대 인원`、`준비/전투/결과/조기 종료 시간(분)`、`요일 시 분`、`그룹번호 맵번호 입장 맵 이동 번호 층×20`、`부활지점 X Z`、`결과 보상(인덱스 0이거나 수가 0이면 지급 안함)`、`순위 보상(...)`）；运行期机制 `not_interpreted`。
- 4 个锚点行（全字段，实测，见 schema `anchor_rows`）：`FLOOR_MAX`、`TIMES`、`GROUP_2`、`RANKING_REWARD_50`。

## 3. 交叉引用与候选（measured）

- 扫描 client + `.scratch/lunaref_utf8` 共 5139 文件 / 628,370,016 B，搜 `TowerOfHonor` / `TowerOfHonorInfo` / `TOWER_OF_HONOR` / `FLOOR_MAX` / `PLAYER_MAX_PER_FLOOR` / `REVIVAL_POINT` / `RESULT_REWARD` / `RANKING_REWARD` / `START_TIME` 均 **0 命中**；无消费方证据。
- 5 个奖励物品 id 59233/59234/59235/59241/61868 在 `ItemList.bin` 全部命中 5/5（原石+4袋 / 原石+5袋 / 圣石+4袋 / 金蛋蛋袋 / 龙灵珠进化石碎片袋子）；`PreLoadData` 不含地图 240/241/242。
- 同批未接候选：`ItemMixList.bin`、`TitanMixList.bin`、`FlagNpcInfo.bin`、`TitanBreakList.bin` 等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_TowerOfHonorInfo`（官方 `UDataTable`，120 行，`Content/Data/DT_TowerOfHonorInfo.uasset` 292985 B sha256 `f8c1499901fdda251c4e71000065584f0f927d6041daf1376dc6c9d5fa032a28`）。
- 行类型：`FLXJTowerOfHonorInfoRow : public FTableRowBase`（`Source/LingXuJie/LXJTowerOfHonorInfoTable.h`）：`Section`(FString) + 81 个 int32（FloorMax / PlayerMaxPerFloor / PrepMinutes / BattleMinutes / ResultMinutes / EarlyEndMinutes / StartDay / StartHour / StartMinute / GroupNo / MapNo / EntryMapMoveNo / Floor1..Floor20 / RevivalX / RevivalZ / Floor / KeyRewardItemId..JoinRewardItemCount / Rank1ItemId..Rank20Count）；`Name` 为行名。
- 运行时：`LXJTowerOfHonorInfos`（`Source/LingXuJie/LXJTowerOfHonorInfo.h/.cpp`）弱缓存懒加载 `DT_TowerOfHonorInfo`，缺表报一次错误并返回空；`All()` 返回 120 条（段序：FLOOR_MAX → PLAYER_MAX_PER_FLOOR → TIMES → START_TIME → GROUP → REVIVAL_POINT → RESULT_REWARD → RANKING_REWARD，段内按数字后缀升序）；`FindByRowName(const FString&)` 大小写敏感（`ESearchCase::CaseSensitive`）。**未改任何玩法**。
- 测试：`LingXuJie.TowerOfHonorInfo.Table`（120 行 + 8 段计数 + 行名规则 + 4 锚点行 + 三甲排名奖励 + GROUP 尾部 0 + 不存在行），`LingXuJie.TowerOfHonorInfo.Reader`（`All()` 顺序锚点 + 全名命中 + 重复名 0 + 小写名 null + 不存在名 null）。
- 冻结产物：`Assets/Data/TowerOfHonorInfo.csv` 34119 B sha256 `a8987940e89bd8bf16bb629a832149d3a58dc76ac36d983cddd53a741fe7ccc2`；`Assets/Data/tower_of_honor_info_schema.json` 30679 B sha256 `cd9d70d7f86d966a022f49163dd118db4dfa5cb005b04f71fdf96962754e0f0a`；`Assets/Data/authoritative_manifest.json` 67418 B sha256 `9875fcc1428794f90e77071f8d4f218f0af4cd11c06b01638b424014127a0af9`（`tower_of_honor_info` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# TowerOfHonorInfo : 120 rows, 8 sections (8 comments, 7 blank lines), 0 directive rows unparsed, 20 floor slots per group (floors 1..50), 20 rank slots, reward ids 59233,59234,59235,59241,61868 (ItemList 5/5)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tower_of_honor_info_rows=120
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TowerOfHonorInfo rows=120
bash Tools/run_tests.sh
# completed=95 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：首次写盘时奖励物品 id 校验扫了全部 120 行的 Rank*/Reward 列，把 `-1` 哨兵也算进去导致 `reward item ids [-1, 59233, 59234, 59235, 59241, 61868] != measured (59233, 59234, 59235, 59241, 61868)`；已改为只扫 `RESULT_REWARD`、`RANKING_REWARD` 两段（RANKING 的 0,0 对不计），`check_outputs` 同步修正后写盘通过。
- 偏差：任务卡验收期望行原写「50 floor slots per group」，实测每组 20 个楼层槽（覆盖 1..50 层），已把卡与工具摘要统一为实测文案「20 floor slots per group (floors 1..50)」。
- 盲区：
  - 没有消费方证据（5139 文件 / 628,370,016 B 扫描 0 命中）；8 段语义、单位、奖励发放条件、地图/传送含义均 `not_interpreted`；未接玩法/UI。
  - `PreLoadData` 不含地图 240/241/242，无法证明地图资源已存在。
  - 未重烤 Shipping、未跑 PIE（无视觉改动）。

## 7. 最终验证（measured）

- `py Tools/authoritative_tables.py --check` → exit 0，`TowerOfHonorInfo : 120 rows, 8 sections (8 comments, 7 blank lines), 0 directive rows unparsed, 20 floor slots per group (floors 1..50), 20 rank slots, reward ids 59233,59234,59235,59241,61868 (ItemList 5/5)`，`tower_of_honor_info_rows=120`（输出存 `Saved/AgentScratch/lxj642_check_final.txt`）。
- 关编辑器（`py Tools/editor_restart.py --action close --reason "LXJ-642 class layout: new FLXJTowerOfHonorInfoRow USTRUCT for DT_TowerOfHonorInfo"`，06:32 实测）→ `bash Tools/build_all.sh --skip-level` 06:34 `Result: Succeeded` exit 0 → `EditorGuard.ps1 -Action restart` 06:34:16 `MCP server listening` → `Tools\SetupLayout.ps1` 布局应用。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 写盘产物 + `AUTHORITATIVE_TABLES: PASS ... tower_of_honor_info_rows=120` + 36 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`，含 `table=/Game/Data/DT_TowerOfHonorInfo rows=120`。
- `bash Tools/run_tests.sh` → `completed=95 failed=0` / `ALL TESTS PASSED`；`LingXuJie.TowerOfHonorInfo.Table` 与 `LingXuJie.TowerOfHonorInfo.Reader` 均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 门禁：`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → 末行 `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `lessons: 177 (enforced=57, documented=120, debt=0) RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
