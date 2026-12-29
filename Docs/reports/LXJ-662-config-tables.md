# LXJ-662 报告：三张客户端配置表 → DT_GameDesc / DT_ServerList / DT_LightCfg（2026-12-29）

**结论**：`Ini/GameDesc.bin`（16 条 directive）、`Ini/ServerList.bin`（3 行）、`Resource/Client/light.cfg`（16 行 × 4 整数）经 `Tools/authoritative_tables.py` 接入权威表管线：生成 CSV + schema + manifest，导入官方 `/Game/Data/DT_GameDesc`(16)、`DT_ServerList`(3)、`DT_LightCfg`(16)；新增 C++ 只读层 3 组与 6 条自动化测试。`--check` PASS、`run_tests.sh` completed=169 failed=0、`log_scan.sh` RESULT: 0、全部门禁通过。不改玩法。

## 源与解析（只读研究区）

| 文件 | 容器/编码 | 解析结果 |
| --- | --- | --- |
| `Ini/GameDesc.bin` | CMHFile base 20150413，aes-256-ecb-zero-key，302 B → 286 B，strict GBK，CRLF×23 无尾换行 | 23 行 = 16 条 `*NAME value` directive（混合 TAB/空格）+ 8 个空行分隔；dword 6 / bool 1 / byte 1 / string 2 / float 4 / float2 2；行名 = 去掉 `*` 的指令名；reader 另有 6 条指令（DISTRIBUTESERVERIP/DISTRIBUTESERVERPORT/AGENTSERVERPORT/LIMITDAY/LIMITID/LIMITPWD）文件中不存在 |
| `Ini/ServerList.bin` | CMHFile base 20230131，aes-256-ecb-zero-key，174 B → 153 B，strict GBK，CRLF×2 无尾换行 | 3 条 `*USERSERVER<tab>Enter<tab>IP<tab>Port<tab>"Name"<tab>ServerNo`：ServerNo 4/1/3（行名），Enter 均 1，Port 均 14400，IP 118.184.169.78/.82/.77，名称 金戈铁马（新服）/群雄逐鹿/破釜沉舟 |
| `Resource/Client/light.cfg` | 纯 UTF-8 文本（CMHFile 容器外），237 B，17 行，CRLF×16 无尾换行 | 1 行 `total<TAB>16<TAB><TAB>` 头 + 16 行 × 4 个整数 token；行名 = 0 基 EntryIndex 0..15；重复行 5=7、4=8、13=15；未找到反编译读取方 |

CSV/schema（`Assets/Data/`）：
- `GameDesc.csv` 7 列（`Name,Directive,ValueType,TextValue,IntValue,FloatValue,FloatValue2`）× 16 行；`game_desc_schema.json`（含 anchor_rows、value_type_counts、reader_directives_not_in_file、reader_types）。
- `ServerList.csv` 7 列（`Name,EntryIndex,ServerNo,Enter,DistributeIP,DistributePort,ServerName`）× 3 行；`server_list_schema.json`。
- `LightCfg.csv` 6 列（`Name,EntryIndex,Value1,Value2,Value3,Value4`）× 16 行；`light_cfg_schema.json`（`not_interpreted`：无语义解释、无玩法读取）。
- `authoritative_manifest.json` 追加 `game_desc` / `server_list` / `light_cfg` 三段（scope 尾带 `(LXJ-662)`）。

## 代码改动

- `Tools/authoritative_tables.py`（+744 行）：常量块（源路径/表名/列名/锚点/说明）、`load_game_desc` / `load_server_list` / `load_light_cfg`、`render_*_csv` / `render_*_schema`、`augment_manifest_with_config`（在 `build_outputs` 内调用）、`import_*_table`、`build_outputs` 输出与返回、`main` 导入调用与解包；`status_line` 末尾追加 `game_desc_rows=%d server_list_rows=%d light_cfg_rows=%d`（`check_outputs` 签名/调用同步加 3 个参数；仅打印行变化，输出文件经 `--check` 验证一致）。
- C++ 新增：`LXJGameDescTable.h`（`FLXJGameDescRow`）、`LXJGameDesc.h/.cpp`（`FLXJGameDescDef`，`LXJGameDescs::All()/FindByName`，大小写敏感）；`LXJServerListTable.h`、`LXJServerList.h/.cpp`（`LXJServerLists::All()/FindByServerNo`）；`LXJLightCfgTable.h`、`LXJLightCfg.h/.cpp`（`LXJLightCfgs::All()/FindByEntryIndex`）。均走官方 `UDataTable` + `GetRowMap()` + `FindRow`，缺表一次性 `UE_LOG`。
- 测试：`Source/LingXuJie/Private/Tests/LXJ662ConfigTablesTests.cpp` 6 条：`LingXuJie.GameDesc.Table/Reader`、`LingXuJie.ServerList.Table/Reader`、`LingXuJie.LightCfg.Table/Reader`（18 / 3 / 4 个锚点行逐字段 + 缺行断言 + 排序/大小写）。
- 文档：`Docs/AUTHORITATIVE-TABLES.md`（七十五 → 七十八张、3 条表台账行、示例 PASS 行、覆盖/盲区增量）、`Docs/tasks/LXJ-662-config-tables.md`、本报告。

## 实测证据

| 步骤 | 命令 | 结果 |
| --- | --- | --- |
| 开工门禁 | `py Tools/preflight.py` / `py Tools/editor_restart.py --status` / `Tools\EditorGuard.ps1 -Action check` | `PREFLIGHT: ready`；60 分钟内 1 次 close（18:27:23，限流 3）；editor pid 16576 running、mcp=True、healthy |
| 关编辑器（类布局） | `py Tools/editor_restart.py --action close --reason "LXJ-662 add new USTRUCT/UPROPERTY table row structs (class layout change), rebuild C++"` | WM_CLOSE → `editor: closed`；recorded close |
| 编译 | `bash Tools/build_all.sh --skip-level` | `Result: Succeeded`；`build exit code: 0`；module 19:04:33；skipped level（untouched） |
| 重启+布局 | `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` | `MCP server is listening on 127.0.0.1:8000`（19:04:57）；layout applied |
| 生成+导入 | `bash Tools/uepy.sh Tools/authoritative_tables.py` | `AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... quest_script_rows=1133`（status_line 扩展前的那一跑）；`AUTHORITATIVE_TABLE_IMPORT: PASS` 全部，含 `DT_GameDesc rows=16`、`DT_ServerList rows=3`、`DT_LightCfg rows=16`、`DT_PhysiqueHairList rows=193`；log 中 `AUTHORITATIVE_TABLE_IMPORT: PASS` 共 78 条 |
| `--check`（status_line 扩展后） | `py Tools/authoritative_tables.py --check` | 末行 `AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... quest_script_rows=1133 game_desc_rows=16 server_list_rows=3 light_cfg_rows=16`，exit 0 |
| 自动化测试 | `bash Tools/run_tests.sh` | `completed=169 failed=0 log=.../Saved/Logs/tests.log`；`[19:06:36] ALL TESTS PASSED`；tests.log 含 6 条新测试 `Result={Success}`（GameDesc.Table 等） |
| 收尾门禁 | `log_scan.sh` / `audit_tooling.sh` / `audit_data.py` / `harvest_skill.py --check` / `retro.py check` / `preflight.py` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`RESULT: clean`；`skill doc : matches FIXED_PAYLOAD_17`；`class register is up to date`；`RESULT: OK`；`PREFLIGHT: ready` |

## 偏差 / 盲区

- 三张表均无原型玩法读取（`not_interpreted` 已写入 schema）；light.cfg 的 Value1..Value4 无语义解释；GameDesc 的 6 个 reader-only 指令不在文件中；ServerList 端点仅数据登记，原型不连接。
- 未重烤 Shipping、未跑 PIE 截图（本卡无视觉/玩法改动）；新增 `Content/Data/DT_GameDesc|DT_ServerList|DT_LightCfg` 后 Shipping 包相对新内容为 STALE，下次验证块按 `check_package_freshness.py` → 重烤 → `VerifyPackage.ps1` 复验。
- C++ 新结构为类布局变化，按硬约束 1.2 关编辑器走 UBT（非 Live Coding）；`build_all.sh --skip-level` 未动关卡。
