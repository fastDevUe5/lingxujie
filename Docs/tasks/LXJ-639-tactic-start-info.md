# 任务卡：LXJ-639（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`9bcd38a9`（LXJ-638 收尾指针，工作提交 `c651c546`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/tacticstartinfo.bin`（CMHFile base `20040308`，simple 解码，源 1514 B → 解码 1500 B，严格 CP949 且重编码逐字节相等，17 行 × 20 个 tab 分隔 token，CRLF × 16、无尾换行、无表头）冻结为 `Assets/Data/TacticStartInfo.csv` + `Assets/Data/tactic_start_info_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_TacticStartInfo`（`FLXJTacticStartInfoRow : FTableRowBase`，17 行，行名 = 十进制 `TacticId` 2000..2016），并提供只读 C++ 访问 `LXJTacticStartInfos::All()`（`TacticId` 升序）与 `FindByTacticId(int32)`。按 `PetBuffList`（LXJ-623）「全列落表、语义不解释」先例，把 20 列全部以字面值暴露：`TacticId`（列 0）/`DisplayName`（列 1 韩文 CP949）/`MemberCount`（列 2）/`Value3`（列 3）/`Value4`（列 4）/`Value5`（列 5）/`StartEffect`（列 6）/`TacticIdCopy`（列 7）/`PosX1,PosY1..PosX6,PosY6`（列 8..19）。

证据（`measured`，`Saved/AgentScratch/lxj639_probe.py` / `lxj639_analyze.py` / `lxj639_analyze2.py` / `lxj639_xref.py` / `lxj639_beff.py` 实测）：
源 sha256 `2fa652d7429be2ae860f46beeaf0212ad109b203fa4e123a9350d458c67d7000`、解码 sha256 `e9c2a49b64e4de264d0928409a42f9cb248ae52dab692c70ef253b3625a3b701`（1500 B，17 行，每行 20 个 token，CRLF × 16，无尾换行，无表头，非 ASCII 字符 63）。
- `c0 TacticId`：2000..2016 共 17 个连续、升序、互异；行名 = 十进制 `TacticId`。
- `c1 DisplayName`：韩文 17 个互异值（2000 `삼진법`、2004 `태극진`、2009 `어망진`、2013 `한매검진`、2014 `천강북두진`、2016 `진무칠절진`）。
- `c2 MemberCount`：直方图 `{3:7, 4:2, 5:2, 6:3, 7:3}`；非零坐标对数 == `MemberCount - 1` 17/17。
- `c3 Value3`：恒定 8000（17/17）。
- `c4 Value4`：14 个不同值（`0,22,30,40,51,64,93,111,129,149,171,245,272,295`）；原始 token 16 行带一个尾随空格（除 2013 行），按整数落表。
- `c5 Value5`：直方图 `{10:13, 100:1 (2000), 200:3 (2006/2012/2013)}`。
- `c6 StartEffect`：`jin01_start.beff`..`jin17_start.beff` 按行序一一对应 17/17；磁盘 `client/Resource/EffectScript/JinNN_Start.beff` 大小写不敏感 17/17、精确大小写 0/17（文件实际名大写的 `JinNN_Start`）。
- `c7 TacticIdCopy`：== `TacticId` 17/17。
- `c8..c19`：六组有符号整数坐标对 `(PosX1,PosY1)..(PosX6,PosY6)`，逐字段落表（语义 `not_interpreted`）。
- 6 个锚点行（20 列全值，实测）：2000=(2000,삼진법,3,8000,0,100,jin01_start.beff,2000,200,200,-200,200,0,0,0,0,0,0,0,0)；2004=(2004,태극진,4,8000,51,10,jin05_start.beff,2004,-150,-450,-300,0,-150,450,0,0,0,0,0,0)；2009=(2009,어망진,6,8000,129,10,jin10_start.beff,2009,400,0,600,300,400,600,0,600,-200,300,0,0)；2013=(2013,한매검진,3,8000,0,200,jin14_start.beff,2013,200,0,-200,0,0,0,0,0,0,0,0,0)；2014=(2014,천강북두진,7,8000,245,10,jin15_start.beff,2014,200,0,400,-200,400,-400,-300,0,-600,200,-500,400)；2016=(2016,진무칠절진,7,8000,295,10,jin17_start.beff,2016,200,0,-200,0,100,200,300,200,-100,200,-300,200)。
- 消费方：`client` + `.scratch/lunaref_utf8` 扫描 5139 文件、628370016 B，`tacticstartinfo` / `tacticstart` / `TacticStart` / `jin01_start` 0 命中，无消费方；20 列语义均未证，全部写 `not_interpreted`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 680 节）
- `Tools/authoritative_tables.py`（`AVATAR_EQUIP_*`、`load_avatar_equip`、`render_avatar_equip_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_avatar_equip_table`、`main`）
- `Source/LingXuJie/LXJAvatarEquipTable.h`、`LXJAvatarEquip.h/.cpp`、`Private/Tests/LXJAvatarEquipTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-638-avatar-equip.md`、`Docs/tasks/LXJ-638-avatar-equip.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/TacticStartInfo.csv`、`Assets/Data/tactic_start_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJTacticStartInfoTable.h`、`Source/LingXuJie/LXJTacticStartInfo.h`、`Source/LingXuJie/LXJTacticStartInfo.cpp`
- `Source/LingXuJie/Private/Tests/LXJTacticStartInfoTests.cpp`
- `Docs/tasks/LXJ-639-tactic-start-info.md`、`Docs/reports/LXJ-639-tactic-start-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `tacticstartinfo.bin` 接入玩法/技能/阵法/UI 系统；不把 `MemberCount`/`Value3/4/5`/`TacticIdCopy`/`PosX1..PosY6` 解释为已验证数值；不改原型玩法数值、HUD、关卡与已接入三十二张表的行为。
- 不重烤 Shipping；不扩到其它表（TitanList / TowerOfHonorInfo / ItemMixList / TitanMixList / FlagNpcInfo 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJTacticStartInfoRow`；重启限流 3 次/60 分钟，先查 `py Tools/editor_restart.py --status`；最近 close 03:59:55 / 04:12:41 → 解锁 = 最早一条 03:59:55 + 60 = 04:59:55，逐条滑出 L174）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`TACTIC_START_INFO_*` 常量（SOURCE `Resource/tacticstartinfo.bin`/ROWS=17/SOURCE_LINES=17/SOURCE_COLUMNS=20/TABLE_NAME `DT_TacticStartInfo`/CSV_COLUMNS `Name,TacticId,DisplayName,MemberCount,Value3,Value4,Value5,StartEffect,TacticIdCopy,PosX1,PosY1..PosX6,PosY6`/ENCODING `cp949`/VERSION_BASE 20040308/MODE `simple`/ANCHORS/BEFF_DISK_NAMES/FIELDS/CANDIDATE_NOTES/NOT_INTERPRETED）、`load_tactic_start_info()`（strict CP949 + 重编码相等、CRLF × 16 无尾换行、17 行 × 20 token、C0..C7 整数列 + 字符串列 1/6、C4 容忍尾随空格且仅 2013 无空格、TacticId 2000..2016、17 名互异、MemberCount/Value4/Value5 直方图、Value3 恒 8000、StartEffect == jin01..jin17、TacticIdCopy == TacticId、非零对数 == MemberCount-1、EffectScript/JinNN_Start.beff 大小写不敏感 17/17 精确 0/17；provenance/stats）、`render_tactic_start_info_csv()`、`render_tactic_start_info_schema()`，接入 `render_manifest`（scope + `tactic_start_info` 段）/ `build_outputs` / `status_line`（`tactic_start_info_rows=17`）/ `check_outputs`（`TacticStartInfo : 17 rows, TacticId 2000..2016, 17 names, MemberCount 3:7/4:2/5:2/6:3/7:3, Value3=8000, Value4 14 distinct (16 rows with a trailing space), Value5 10:13/100:1/200:3, 17 start effects, nonzero pairs == count-1 17/17`）/ `import_tactic_start_info_table`（`FLXJTacticStartInfoRow`，锚点行 2000/2004/2009/2013/2014/2016）/ `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJTacticStartInfoTable.h`（`FLXJTacticStartInfoRow`：20 个 UPROPERTY：`TacticId, DisplayName, MemberCount, Value3, Value4, Value5, StartEffect, TacticIdCopy, PosX1, PosY1, PosX2, PosY2, PosX3, PosY3, PosX4, PosY4, PosX5, PosY5, PosX6, PosY6`）、`LXJTacticStartInfo.h/.cpp`（弱缓存 + 缺表报一次 + `All()` TacticId 升序 + `FindByTacticId()`）、`Private/Tests/LXJTacticStartInfoTests.cpp`（`LingXuJie.TacticStartInfo.Table`：17 行 + 行名=十进制 TacticId + 6 锚点行 × 20 字段 + MemberCount/Value5 直方图 + Value3 恒 8000 + Value4 14 值 + StartEffect == jinNN + TacticIdCopy == TacticId + 非零对数 == MemberCount-1 + 越界行名 1999/2017；`LingXuJie.TacticStartInfo.Reader`：`All()` 17 条升序 + `FindByTacticId` 命中 2013 / 未命中 0/1999/2017/-1）。
3. 等限流解锁（≥04:59:55）→ `py Tools/editor_restart.py --action close --reason "LXJ-639 class layout: new FLXJTacticStartInfoRow USTRUCT for DT_TacticStartInfo"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_TacticStartInfo` 并核对前三十三张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-639-tactic-start-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十三张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj639_handoff.json`。

## 验收命令与期望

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

## 覆盖范围与盲区

- 覆盖：`tacticstartinfo.bin` 解码逐字节可复现（源/解码 sha256 冻结、simple 解码、strict CP949 重编码相等）、17 行 × 20 token 完整解析、20 列逐值落 CSV/schema/DataTable/C++ 读取；CRLF × 16 无尾换行、TacticId 2000..2016 连续升序、行名 = 十进制 TacticId、MemberCount/Value5 直方图、Value3 恒 8000、Value4 14 值且 16 行尾随空格记入 provenance、StartEffect == jin01..jin17 且磁盘 JinNN_Start.beff 17/17、TacticIdCopy == TacticId、非零坐标对 == MemberCount-1 17/17、6 锚点行 × 20 字段；`not_interpreted` 台账。
- 盲区：**没有找到读取 `tacticstartinfo.bin` 的反编译源码/文档**（扫描 0 命中）；20 列语义、单位全部未证；17 个 `.beff` 只验证文件名存在、未证明被谁加载；玩法/技能/阵法/UI 系统未回接；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj639_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj639_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 工作提交：见 `git log -1`（LXJ-639）；NEXT-SESSION 第 681 节。
- 验收：`authoritative_tables.py --check` PASS（`tactic_start_info_rows=17`）；uepy 33/33 PASS 含 `DT_TacticStartInfo rows=17`；`run_tests completed=89 failed=0`；`log_scan RESULT: 0`；`preflight READY`。
- 产物：`TacticStartInfo.csv` 1773 B、`tactic_start_info_schema.json` 14310 B、`DT_TacticStartInfo.uasset` 13392 B（sha256 见报告第 4/7 节）。
- 偏差与风险：20 列语义/消费方未证（`not_interpreted`）；未接玩法、未重烤 Shipping。
