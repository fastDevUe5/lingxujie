# 任务卡：LXJ-641（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`；scope：`data_tables`；基线提交：`f8e551e8`（LXJ-640 收尾指针，工作提交 `55fe648c`）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险，+ 指向 NEXT-SESSION 节号）；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

把固定 CN2025 客户端 `client/Resource/AutoHuntingInfo.bin`（CMHFile version base `20230131`，`aes-256-ecb-zero-key`，源 862 B → 解码 844 B，严格 CP949 且重编码逐字节相等，23 行 CRLF、无尾换行）冻结为 `Assets/Data/AutoHuntingInfo.csv` + `Assets/Data/auto_hunting_info_schema.json`，导入官方 `UDataTable` 资产 `/Game/Data/DT_AutoHuntingInfo`（`FLXJAutoHuntingInfoRow : FTableRowBase`，18 行），并提供只读 C++ 访问 `LXJAutoHuntingInfos::All()`（HEALING 行在前、BUFF 行按 SkillIdx 升序）与 `FindByRowName(const FString&)`（大小写敏感）。

证据（`measured`，`Saved/AgentScratch/lxj641_probe*.py` 实测）：
- 源 sha256 `…`、解码 sha256 `…`（见 `Assets/Data/auto_hunting_info_schema.json` 的 provenance，完整值以该文件为准）；23 行 × tab 分隔，token 直方图 `{5: 20, 7: 3}`；2 条普通 `//` 表头注释（第 1、3 行，各 5 token）+ 3 条注释掉的 `//#BUFF_SKILL` 行（第 5、20、21 行，7 token，不落表）；无空行。
- 活动行 18 条：1 条 `#HEALING_SKILL`（第 2 行：`#HEALING_SKILL 900 910 태청진기 <空>` — SelfTarget 单元格为空，落表为 `-1` 哨兵）+ 17 条 `#BUFF_SKILL`（5 token：`#BUFF_SKILL SkillIdx JinSkillIdx SelfTarget DisplayName`）。
- 行名 = `Kind + '_' + SkillIdx`（如 `HEALING_SKILL_900`、`BUFF_SKILL_1100`）；字段 `Kind / SkillIdx / JinSkillIdx / SelfTarget / DisplayName` 全部字面值落表；`HEALING_SKILL` 1 行、`BUFF_SKILL` 17 行。
- `SkillIdx`：18 行 17 distinct；`900` 出现两次（`HEALING_SKILL_900` 与 `BUFF_SKILL_900`）；18/18 命中 `SkillList.bin`。`JinSkillIdx` 非零 10 行（10/10 命中 SkillList），为零 8 行 = SkillIdx `(118,218,318,418,518,618,1202,1203)`。
- `SelfTarget`：0 有 5 行、1 有 12 行；HEALING 行 `-1`（缺席哨兵）。`DisplayName` 17 distinct（韩文 CP949；长度 3:4 / 4:7 / 5:4 / 6:3），与 SkillList 中文名 18/18 不同。
- 注释掉的行：`1113`（不在 SkillList）、`1200`/`1201`（在 SkillList）—— 不落表；普通表头第 1/3 行原文见 schema `plain_headers`。
- 消费方：`client` + `.scratch/lunaref_utf8` 扫描 5147 文件、2,525,423,033 B，`AutoHuntingInfo` / `HEALING_SKILL` / `BUFF_SKILL` / `autoHunting` 0 命中；列语义全部 `not_interpreted`。
- 4 个锚点行（全字段，实测）：`HEALING_SKILL_900`、`BUFF_SKILL_900`、`BUFF_SKILL_1100`、`BUFF_SKILL_1203`。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 682 节 / LXJ-640）
- `Tools/authoritative_tables.py`（`TITAN_LIST_*`、`load_titan_list`、`render_titan_list_*`、`render_manifest`、`build_outputs`、`status_line`、`check_outputs`、`import_titan_list_table`、`main`）
- `Source/LingXuJie/LXJTitanListTable.h`、`LXJTitanList.h/.cpp`、`Private/Tests/LXJTitanListTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-640-titan-list.md`、`Docs/tasks/LXJ-640-titan-list.md`

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/AutoHuntingInfo.csv`、`Assets/Data/auto_hunting_info_schema.json`、`Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJAutoHuntingInfoTable.h`、`Source/LingXuJie/LXJAutoHuntingInfo.h`、`Source/LingXuJie/LXJAutoHuntingInfo.cpp`
- `Source/LingXuJie/Private/Tests/LXJAutoHuntingInfoTests.cpp`
- `Docs/tasks/LXJ-641-auto-hunting-info.md`、`Docs/reports/LXJ-641-auto-hunting-info.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）、`Docs/workflow/lessons.json`（经 `retro.py`）

## 禁止

- 不把 `AutoHuntingInfo.bin` 接入玩法/自动挂机/补血技能；不把 `SkillIdx/JinSkillIdx/SelfTarget` 当作已证语义；不改原型玩法数值、HUD、关卡与已接入的三十四张表的行为。
- 不重烤 Shipping；不扩到其它表（TowerOfHonorInfo / ItemMixList / TitanMixList / FlagNpcInfo 等留作后续候选）。
- 不擅自关闭编辑器；关编辑器只走 `py Tools/editor_restart.py --action close --reason "..."`（本次属类布局变化：新增 USTRUCT `FLXJAutoHuntingInfoRow`；重启限流 3 次/60 分钟，逐条滑出 L174，先查 `py Tools/editor_restart.py --status`）。
- 全量 DataTable 导入走 `bash Tools/uepy.sh Tools/authoritative_tables.py`（幂等）。

## 执行步骤

1. `Tools/authoritative_tables.py` 新增 `AUTO_HUNTING_*` 常量、`load_auto_hunting_info(skills)`、`render_auto_hunting_info_csv/schema`，接入 `render_manifest`/`build_outputs`/`status_line`/`check_outputs`/`import_auto_hunting_info_table`/`main`；纯 py 写盘并 `--check`。
2. C++：`LXJAutoHuntingInfoTable.h`、`LXJAutoHuntingInfo.h/.cpp`、`Private/Tests/LXJAutoHuntingInfoTests.cpp`（`LingXuJie.AutoHuntingInfo.Table` / `.Reader`）。
3. 等限流解锁 → close（原因：LXJ-641 class layout: new FLXJAutoHuntingInfoRow USTRUCT for DT_AutoHuntingInfo）→ `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` → `bash Tools/run_tests.sh`。
4. 写 `Docs/reports/LXJ-641-auto-hunting-info.md`、更新 `Docs/AUTHORITATIVE-TABLES.md`（已接入三十五张）、门禁、工作提交、`py Tools/handoff.py --spec Saved/AgentScratch/lxj641_handoff.json`。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# AutoHuntingInfo : 18 rows, 1 HEALING_SKILL + 17 BUFF_SKILL, SkillIdx 17 distinct (dup 900), SkillIdx in SkillList 18/18, JinSkillIdx nonzero 10/10 in SkillList, SelfTarget 0:5/1:12, DisplayName 17 distinct, commented-out rows 3
# AUTHORITATIVE_TABLES: PASS ... auto_hunting_info_rows=18
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_AutoHuntingInfo rows=18
bash Tools/run_tests.sh
# completed=93 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：解码可复现（源/解码 sha256 冻结、AES zero key、strict CP949 重编码相等）、23 行、2 表头 + 3 注释行 + 18 活动行逐 token 校验（直方图 `{5:20,7:3}`）、18 行 5 字段落 CSV/schema/DataTable/C++ 读取、行名 `Kind_SkillIdx`、SkillIdx/JinSkillIdx 与 SkillList 交叉验证、SelfTarget 直方图与 HEALING `-1` 哨兵、DisplayName 17 distinct 与全长一致、4 锚点行全字段、`not_interpreted` 台账。
- 盲区：**没有找到读取 `AutoHuntingInfo.bin` 的消费方**（扫描 0 命中）；列语义（尤其 JinSkillIdx、SelfTarget）未证；未接玩法/自动挂机/UI；未重烤 Shipping、未跑 PIE（无视觉改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件 `Saved/AgentScratch/lxj641_section.md`），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj641_handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`OK`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：`AutoHuntingInfo.bin` → `DT_AutoHuntingInfo`（18 行 × 5 字段，行名 `Kind_SkillIdx`）；工具 `Tools/authoritative_tables.py` + `Assets/Data/AutoHuntingInfo.csv` / `auto_hunting_info_schema.json` / `authoritative_manifest.json`；C++ `LXJAutoHuntingInfoTable.h` / `LXJAutoHuntingInfo.h/.cpp` + 2 测试；文档 `Docs/reports/LXJ-641-auto-hunting-info.md`、`Docs/AUTHORITATIVE-TABLES.md`；完整证据见 NEXT-SESSION 第 683 节。
- 验收 PASS：`py Tools/authoritative_tables.py --check`（`AutoHuntingInfo : 18 rows, ...` + `auto_hunting_info_rows=18`）；`uepy` 35/35 PASS incl. `DT_AutoHuntingInfo rows=18`；`run_tests.sh` `completed=93 failed=0`；`log_scan.sh` `RESULT: 0`；`audit_tooling` clean；`audit_data` 115/115 + `matches FIXED_PAYLOAD_17`；`harvest_skill --check` up to date；`retro check` OK；`preflight` ready。
- 偏差：工具常量改名一次（`AUTO_HUNTING_*`）、`kind_counts` 校验改 dict；close 理由里的类名笔误为 `FLXJTitanListRow`（实际 USTRUCT `FLXJAutoHuntingInfoRow`，不影响构建）。
- 风险：无消费方证据、5 列语义未证；未接玩法、未 Shipping/PIE。
