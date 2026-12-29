# 任务卡：LXJ-662（data_tables）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`data_tables`；基线提交：`f04a7816`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

把固定 CN2025 客户端的 3 张配置表（`Ini/GameDesc.bin`、`Ini/ServerList.bin`、`Resource/Client/light.cfg`）接入权威表管线：生成 `Assets/Data/{GameDesc,ServerList,LightCfg}.csv` + `*_schema.json` + manifest，导入官方 `/Game/Data/DT_GameDesc`、`DT_ServerList`、`DT_LightCfg`（16 / 3 / 16 行），并加只读 C++ 读取器与自动化测试（`LingXuJie.{GameDesc,ServerList,LightCfg}.{Table,Reader}`）。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新一节（先 grep 标题，再按行范围读）
- `Docs/AUTHORITATIVE-TABLES.md`（表台账与列语义约定）
- `Tools/authoritative_tables.py`（`_load_small_table_text` / `render_manifest` / `build_outputs` / `import_*` 模式）
- `AGENTS.md` 硬约束 0/1/2b/0c

## 允许修改

- `Tools/authoritative_tables.py`
- `Assets/Data/GameDesc.csv`、`ServerList.csv`、`LightCfg.csv`、对应 `*_schema.json`、`authoritative_manifest.json`
- `Source/LingXuJie/LXJGameDescTable.h`、`LXJGameDesc.h/.cpp`、`LXJServerListTable.h`、`LXJServerList.h/.cpp`、`LXJLightCfgTable.h`、`LXJLightCfg.h/.cpp`、
  `Source/LingXuJie/Private/Tests/LXJ662ConfigTablesTests.cpp`
- `Docs/tasks/LXJ-662-config-tables.md`、`Docs/reports/LXJ-662-config-tables.md`、`Docs/AUTHORITATIVE-TABLES.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`

## 禁止

- 不接入玩法行为、不改关卡/打包/Shader/已有 75 张表的数据；不猜未证语义（light.cfg 的 Value1..4 与 6 个 reader-only 指令保持 `not_interpreted` / 注明缺失）。
- 不扩大任务；同一问题两轮没有新证据就停；不擅自关闭编辑器（`AGENTS.md` 硬规则 1/2b；关编辑器先 `py Tools/editor_restart.py --status`，60 分钟限流 3 次）。
- 不改系统/配置/其他资产阈值；不把未验证写成已验证。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 在 `Tools/authoritative_tables.py` 中按既有模式加 GameDesc / ServerList / LightCfg 常量、loader、CSV/schema 渲染、manifest 追加、`--check`、`build_outputs`、import 函数与 `main` 调用（`py Tools/authoritative_tables.py --check` 期望 PASS）。
2. 加 C++ 结构体（`USTRUCT(BlueprintType) FLXJ*Row : FTableRowBase`）+ 读取器（`All()` / `FindBy*`，`UDataTable` + `FindRow` 官方路径）+ 6 条自动化测试。
3. 关编辑器 → `bash Tools/build_all.sh --skip-level` → `powershell Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入（期望 `AUTHORITATIVE_TABLES: PASS` 含 3 张新表）→ `bash Tools/run_tests.sh`（6 条新测试全绿）。
4. 门禁：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（ready）、`bash Tools/audit_tooling.sh`（clean）、`py Tools/audit_data.py`（`skill doc : matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`、`py Tools/retro.py check`；更新 `Docs/AUTHORITATIVE-TABLES.md`、写 `Docs/reports/LXJ-662-config-tables.md`、卡结果 → 提交 → `py Tools/handoff.py --spec Saved/AgentScratch/lxj662_handoff.json`。
5. 每步给证据（日志行、文件、测试结果）；不得在结果里夸大（未验证写盲区）。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# 期望最后一行：AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... game_desc_rows=16 server_list_rows=3 light_cfg_rows=16（含全部既有行数；无 FAIL）

bash Tools/run_tests.sh
# 期望：Completed ... failed=0 且 ALL TESTS PASSED，含 LingXuJie.GameDesc.Table/Reader、LingXuJie.ServerList.Table/Reader、LingXuJie.LightCfg.Table/Reader
```

## 覆盖范围与盲区

- 覆盖：3 个文件经管线解码/解析、manifest 登记、UDataTable 导入行数与 6 条读取器/表测试；`--check` 重算 CSV/schema/manifest；门禁脚本可复现 PASS。
- 盲区：未在原型玩法中读取这 3 张表（`no prototype gameplay reads`）；light.cfg 的 Value1..Value4 语义未解（无 reader），GameDesc 的 6 个 reader-only 指令在文件中不存在；不证明游戏运行时行为。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/lxj662_handoff.json`；卡改 `done`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 提交：工作提交（见 `git log -1`）；验收：`py Tools/authoritative_tables.py --check` → `AUTHORITATIVE_TABLES: PASS ... game_desc_rows=16 server_list_rows=3 light_cfg_rows=16`；`bash Tools/run_tests.sh` → completed=169 failed=0 ALL TESTS PASSED（6 条新测试 Success）；`build_all.sh --skip-level` Result: Succeeded；`uepy.sh` 导入 PASS（78 条 PASS，含 DT_GameDesc 16 / DT_ServerList 3 / DT_LightCfg 16）；`log_scan.sh` RESULT: 0；`preflight.py` ready。
- 偏差与风险：三表均无原型玩法读取（`not_interpreted`），light.cfg 的 Value1..4 无读取方语义未解释，GameDesc 6 个 reader-only 指令不在文件中；新增 3 个 Content DT 后 Shipping STALE，未重烤未跑 PIE。`status_line` 追加 3 个行数（仅打印，输出经 `--check` 一致）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 704 节 / `Docs/reports/LXJ-662-config-tables.md`
