# 任务卡：LXJ-632（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`1559cb12`（LXJ-631 收尾指针，工作提交 `e6b7643a`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/FullMoonRate.bin`（CMHFile base `20150413`，aes-256-ecb-zero-key 解码，源 62 B → 解码 37 B，严格 UTF-8 且 `text.encode("utf-8") == payload`，3 行 `#key<TAB>[空 token<TAB>]value`，CRLF × 2、无尾换行、无表头无空行）解码冻结为 `Assets/Data/FullMoonRate.csv` + `Assets/Data/full_moon_rate_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_FullMoonRate`（`FLXJFullMoonRateRow : FTableRowBase`，3 行，行名 = 去掉 `#` 的 `Key`），并提供只读 C++ 访问 `LXJFullMoonRates::All()`（源文件顺序）与 `FindByKey(const FString&)`。

证据（`measured`，`Saved/AgentScratch/lxj632_probe.py` / `lxj632_xref.py` 实测）：
源 sha256 `ce22ea67bd8e2e8d8ace9a5c62b7db6c943fcff8a85d59ca8dfe38c2331b43b9`，解码 sha256 `ab314c5692a26928ec966b1ad54d81f96a8c8cec5b3d36e8b92dc356558787fb`，解码文本 repr `'#DUN\t\t0\r\n#CHINESECAKE\t60\r\n#NOTHING\t40'`（37 B）。
3 行：`DUN = 0`（源行 `#DUN\t\t0`，双 tab 含一个空 token）、`CHINESECAKE = 60`（源行 `#CHINESECAKE\t60`）、`NOTHING = 40`（源行 `#NOTHING\t40`）。
结构：3 行、CRLF × 2、无尾换行、无表头/空行；每行去掉前导 `#` 后取首个非空 token 为 `Key`，最后一个 token 为规范十进制整数 `Value`（`0`/`60`/`40`），中间空 token 允许且只出现在第 1 行；三个 Key 互异（`DUN`/`CHINESECAKE`/`NOTHING`）。
文本扫描 `client` + `.scratch/lunaref_utf8`（5147 文件、2525423033 B）：`FullMoonRate` / `FullMoon` / `FULLMOON` / `CHINESECAKE` / `NOTHING` **0 命中**。**Key 含义（地牢/月饼/无等）与 Value 单位（概率/倍率/百分比均属 `hypothesis`）及消费方未证，只登记 `not_interpreted`，不接玩法。**

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 673 节，先 grep 标题再按行范围读）
- `Tools/authoritative_tables.py`（`INS_DG_RANK_*` 常量段、`load_ins_dg_rank`、`render_ins_dg_rank_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_ins_dg_rank_table`、`main`）
- `Source/LingXuJie/LXJInsDGRankStandardTable.h`、`LXJInsDGRankStandard.h/.cpp`、`Source/LingXuJie/Private/Tests/LXJInsDGRankStandardTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-631-ins-dg-rank-standard.md`、`Docs/tasks/LXJ-631-ins-dg-rank-standard.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/FullMoonRate.csv`、`Assets/Data/full_moon_rate_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJFullMoonRateTable.h`、`Source/LingXuJie/LXJFullMoonRate.h`、`Source/LingXuJie/LXJFullMoonRate.cpp`
- `Source/LingXuJie/Private/Tests/LXJFullMoonRateTests.cpp`
- `Docs/tasks/LXJ-632-full-moon-rate.md`、`Docs/reports/LXJ-632-full-moon-rate.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `FullMoonRate.bin` 接入玩法/活动/掉落/概率系统；不把 `Value` 解释成已验证的百分比、倍率或概率——只在 schema 的 `not_interpreted` 台账里记字面证据。
- 不改原型玩法数值、HUD、关卡与已接入二十五张表的行为。
- 不重烤 Shipping；不扩到其它表（SiegeWarMapInfo / TitanBreakList / SuryunLevelChange 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJFullMoonRateRow`；重启限流 3 次/60 分钟：最近 close **00:20:59 / 00:59:06 / 01:09:15**，解锁 = **最早一条 00:20:59 + 60 分钟 = 01:20:59**（逐条滑出，见 L174），先查 `py Tools/editor_restart.py --status` 再决定；限流未解除前先做不依赖编辑器的部分）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py` 在编辑器内导入函数（幂等）执行。

## 执行步骤

1. 扩展 `Tools/authoritative_tables.py`：`FULL_MOON_RATE_*` 常量、`load_full_moon_rate()`（AES-256-ECB zero key 解码 + 严格 UTF-8 + 重编码相等、CRLF × 2 无尾换行、3 行、每行 tab 切分、去 `#` 的 Key、末 token 为规范十进制字面量、允许单个空 token 且只在第 1 行、逐行 == 实测值）、`render_full_moon_rate_csv()`（3 列 `Name,Key,Value`，行名 = `Key`，数据行 `[Key, Key, Value]`，见 L175）、`render_full_moon_rate_schema()`（fields 证据、行明细、`not_interpreted`、交叉引用、provenance），接入 `render_manifest` / `build_outputs` / `status_line`（`fullmoon_rate_rows=%d`）/ `check_outputs`（`FullMoonRate : 3 rows, Key DUN/CHINESECAKE/NOTHING, Value 0/60/40`）/ `import_full_moon_rate_table` / `main`；纯 py 写 CSV/schema/manifest，再 `--check`。
2. C++：`LXJFullMoonRateTable.h`（`FLXJFullMoonRateRow`：`Key` FString + `Value` int32 两个 UPROPERTY）、`LXJFullMoonRate.h/.cpp`（弱缓存 + 缺表报一次 + `All()` 源文件顺序 + `FindByKey()`）、`Private/Tests/LXJFullMoonRateTests.cpp`（`LingXuJie.FullMoonRate.Table`：3 行 + 逐行 Key/Value 锚点 + 行名=Key + 3 Key 互异 + 不存在 Key 断言；`LingXuJie.FullMoonRate.Reader`：`All()` 3 条 + 顺序 + `FindByKey` 命中/未命中）。
3. 等限流解锁（≥01:20:59）→ `py Tools/editor_restart.py --action close --reason "LXJ-632 class layout: new FLXJFullMoonRateRow USTRUCT for DT_FullMoonRate"` → `bash Tools/build_all.sh --skip-level` → `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart` → `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（导入 `DT_FullMoonRate` 并核对前二十五张表幂等）→ `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-632-full-moon-rate.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入二十六张），跑门禁，工作提交，`py Tools/handoff.py --spec Saved/AgentScratch/lxj632_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# FullMoonRate : 3 rows, Key DUN/CHINESECAKE/NOTHING, Value 0/60/40
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... quest_regen_rows=16 ins_dg_rank_rows=9 fullmoon_rate_rows=3
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FullMoonRate rows=3
bash Tools/run_tests.sh
# completed=75 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`FullMoonRate.bin` 解码逐字节可复现（源/解码 sha256 冻结、AES-256-ECB zero key 模式、UTF-8 重编码相等）、3 行 × 2 字段逐值落 CSV/schema/DataTable/C++ 读取；空 tab token、CRLF × 2 无尾换行、行名=Key 均有机器断言；`not_interpreted` 台账。
- 盲区：**没有找到读取 `FullMoonRate.bin` 的反编译源码/文档**（扫描 0 命中）；`Key` 的语义（`DUN`/`CHINESECAKE`/`NOTHING` 是否指地牢/月饼活动/无状态）与 `Value` 的单位、消费方未证；未接入原型玩法；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj632_section.md`，handoff 自动加编号标题），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj632_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 `LXJ-632`（见 `git log -1 --format=%h --grep=LXJ-632`），NEXT-SESSION 第 674 节。
- 验收：`--check` `FullMoonRate : 3 rows, Key DUN/CHINESECAKE/NOTHING, Value 0/60/40`；`AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FullMoonRate rows=3`；`run_tests.sh` `completed=75 failed=0`；`log_scan.sh` `RESULT: 0`；`preflight.py` `PREFLIGHT: ready`。
- 偏差：首跑 `completed=75 failed=2`（`FString::operator==`/`UDataTable::FindRow(FName)` 忽略大小写，测试误断言 `dun` 查不到）→ `FindByKey` 改 `Equals(Key, ESearchCase::CaseSensitive)`、表测试改为对行名 `ToString` 精确比较，修复后 75/0；教训 L176。
- 风险/blind spots：无消费方源码（5147 文件扫描 0 命中），`Key`/`Value` 语义与单位 `not_interpreted`；未接玩法、未重烤 Shipping、未跑 PIE。
