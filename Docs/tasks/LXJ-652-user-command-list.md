# 任务卡：LXJ-652（data_tables）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`data_tables`；基线提交：`9590fa0d`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据、日志、台账写 NEXT-SESSION 或报告文件，不往卡里贴。卡正文控制在约 1 页，引用细节用「先读」指向。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

把尚未接入的客户端权威表 `Resource/Client/UserCommandList.bin`（3 行 × `ActionNumber/UserAction`）接入只读数据层（第 57 张）→ `Assets/Data/UserCommandList.csv` + `Assets/Data/user_command_list_schema.json` + `/Game/Data/DT_UserCommandList`，配套 C++ 只读访问层 `LXJUserCommandLists` 与 2 条自动化测试（Table/Reader），不改玩法。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 693 节（LXJ-651 完成记录）
- `Saved/AgentScratch/lxj652_usercommand_probe.txt`（源/解码 hex、sha256、行/列、编码对照）
- `Saved/scratch/original_render_audit/GameResourceManager.cpp:975-1002`（`LoadUserCommendList`，同时见 `.cp949.cpp` 同段）
- `Tools/authoritative_tables.py` 的 SKIN_SELECT_ITEM_LIST 段（常量 L2700-2797、loader L9090、renderer L14017/14029）与 USER_COMMAND 待新增位置

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/UserCommandList.csv`、`Assets/Data/user_command_list_schema.json`
- `Assets/Data/authoritative_manifest.json`
- `Source/LingXuJie/LXJUserCommandListTable.h`、`LXJUserCommandList.h/.cpp`
- `Source/LingXuJie/Private/Tests/LXJ652TablesTests.cpp`
- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-652-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- `Content/Data/DT_UserCommandList.uasset`（编辑器导入生成，不入 git）

## 禁止

- 不改玩法数值／关卡／HUD；不把表接进玩法逻辑。
- 不接入 `Suryundata.bin` 等 blocked 表；不修改研究区源文件。
- 不重烤 Shipping；不跑 PIE 截图（本卡无视觉改动）。
- 不在脚本里直接 taskkill/Stop-Process；关编辑器前查 `py Tools/editor_restart.py --status`（60 分钟限流 3 次）。
- 编码必须 GBK：字节同时能被 CP949 严格解码，但 CP949 解出的 Hangul 是假阳性（`门派狩猎/门派资料/队伍资料` 只有 GBK 可读），CSV/schema 禁止 CP949 文本；不得把 `ActionNumber` 未使用的加载器行为写成已证实语义。

## 执行步骤

1. 探针复核：`UserCommandList.bin` base 20150413 aes-256-ecb-zero-key，源 62 B → 解码 34 B，GBK；3 行 × 2 tab 列 `ActionNumber`（1..3）与 `UserAction`（门派狩猎/门派资料/队伍资料），CRLF×2、无尾换行；sha256 源/解码见探针文件。
2. 在 `Tools/authoritative_tables.py` 增加常量／`load_user_command_list`／render CSV+schema／`render_manifest` 条目／`build_outputs`／`status_line`／`check_outputs`／`import_user_command_list_table`／`main` 接线；`py Tools/authoritative_tables.py` 写出产物，`--check` PASS。
3. 写 C++ 只读层（`FLXJUserCommandListRow : FTableRowBase` + `FLXJUserCommandListDef` + `LXJUserCommandLists::All()/FindByActionNumber`）+ 测试（行数 3、锚点三行、缺行返回 nullptr）。
4. 关编辑器 → `bash Tools/build_all.sh --skip-level` → 重启编辑器 → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入 57 张 → `bash Tools/run_tests.sh` 全绿（125/125）。
5. 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`；更新 `Docs/AUTHORITATIVE-TABLES.md`（五十六→五十七张）、写报告、卡结果、提交、交接。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=... decoded=... blocked=... user_command_list_rows=3

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_UserCommandList rows=3
# 全部 57 张表 PASS

bash Tools/run_tests.sh
# completed=125 failed=0（基线 123 + 新增 UserCommandList.Table/Reader 2 条）

bash Tools/log_scan.sh
# RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：字节级 decode（sha256、GBK、行数、CRLF、列数、锚点）与 DataTable 导入行数；C++ 只读访问层断言行数、行名、锚点行与缺失语义；`GameResourceManager.cpp:975-1002` 加载器读法（`GetInt + GetString`，读取 `ActionNumber` 但只 `push_back(szUserAction)`）。
- 盲区：编码歧义——同一字节序列 CP949 也严格可解码但给出 mojibake；选择 GBK 的解码依据是语义可读 + 同系 CN 客户端表（ItemList/CharMake）的 GBK 约定，未做运行时验证；`UserAction` 三个中文动作名的运行时用途未证（`not_interpreted`）；`m_UserCommendList` 后续调用方未找到；未接入玩法；未重烤 Shipping；未跑 PIE 截图。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用阈值放宽、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 完成：接入第 57 张权威表 `UserCommandList.bin` → `DT_UserCommandList`（3 行 × 3 CSV 列 `Name,ActionNumber,UserAction`，行名=十进制 ActionNumber），C++ 只读层 `LXJUserCommandLists` + 2 条测试。
- 验收：`--check` PASS（`user_command_list_rows=3`）；build `Result: Succeeded`；导入 57/57 PASS；`run_tests` `completed=125 failed=0`；`log_scan` `RESULT: 0`；门禁 clean/matches/up to date/ready。
- 偏差：首次工具运行因 decode mode 写 `simple` 报错，改 `aes-256-ecb-zero-key` 后通过；无其他偏差。风险：列语义 `not_interpreted`，未接玩法，未重烤 Shipping、未跑 PIE。
- 完整证据见 `Docs/reports/LXJ-652-user-command-list.md`；NEXT-SESSION 第 694 节。
