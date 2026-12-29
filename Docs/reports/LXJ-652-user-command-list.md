# LXJ-652 报告：UserCommandList → DT_UserCommandList（第 57 张权威表）

## 1. 源与解码（measured）

- 源文件（只读，固定 CN2025 客户端 `C:\Users\tk\Desktop\moxiang-study\client\Resource\`）：`Resource/Client/UserCommandList.bin`
  - CMHFile version base `20150413`，mode `aes-256-ecb-zero-key`，源 62 B → 解码 34 B；
  - 严格 GBK 解码并重编码一致（CP949 也严格可解码但产出 Hangul 乱码，非真实文本——按同系 CN 客户端表约定选 GBK）；
  - 3 行 × 2 个 tab token，CRLF×2，无尾随换行；sha256 源 `7274f3348a203cb22196bbe25920693d5d204af7a27358f6b228a59160309eae`、解码 `359f22910cb5bdc3eef0ab11ab7391f7d8afe9d001982a11e9b19f243fa8b087`。
- 复现探针：`Saved/AgentScratch/lxj652_probe.py` → `Saved/AgentScratch/lxj652_usercommand_probe.txt`；GBK 对照 `Saved/AgentScratch/lxj652_gbk_alt.txt`。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 首列 `Name` 为行名（= 十进制 `ActionNumber`），数据列按源列顺序登记：

- `UserCommandList`（3 行，行名 1/2/3）：`Name,ActionNumber,UserAction`
  - 源列 0 = `ActionNumber`（1..3，3 个互异、递增）；源列 1 = `UserAction`（三个互异简体中文标签）。
  - 锚点行：`1,1,门派狩猎`、`2,2,门派资料`、`3,3,队伍资料`（UTF-8 原样写入 CSV，无空值）。
- schema：`Assets/Data/user_command_list_schema.json`（3 列证据 + 3 行明细 + 3 锚点行 + `source_format`（base/mode/encoding=gbk/cp949_also_strict_decode/CRLF/列数）+ `not_interpreted` 4 条）。

## 3. 交叉引用与消费方（measured）

- 反编译副本 `Saved/scratch/original_render_audit/GameResourceManager.cpp:975-1002`（`.cp949.cpp` 同段）：`LoadUserCommendList()` 循环 `int ActionNumber = file.GetInt(); szUserAction = file.GetString(); m_UserCommendList.push_back(szUserAction);`，读 (int,string) 但只暂存字符串；字面函数名 `LoadUserCommendList` 与文件名 `UserCommandList` 不一致。
- xref：`Saved/AgentScratch/lxj652_xref.py` → `lxj652_xref.txt`，扫描 client 5147 文件 / 2525423033 B，`UserCommandList` / `UserCommend` / `LoadUserCommend` 0 命中。
- 运行时效果全部未证（`not_interpreted`）；未接入任何玩法/UI/命令系统。

## 4. 官方资产与 C++

- 资产（官方 `UDataTable`，`Content/*` 不入 git）：`/Game/Data/DT_UserCommandList`（3 行，2601 B，sha256 `b58205284ece6fccedb438c48cf89db2538bb022376c71d5311595de2fa9aa8f`）。
- 行类型：`Source/LingXuJie/LXJUserCommandListTable.h` 的 `USTRUCT(BlueprintType) FLXJUserCommandListRow : public FTableRowBase`（`int32 ActionNumber`、`FString UserAction`）。
- 只读层：`Source/LingXuJie/LXJUserCommandList.h/.cpp` 的 `FLXJUserCommandListDef` 与 `LXJUserCommandLists::All()`、`LXJUserCommandLists::FindByActionNumber(int32)`；读取官方 `UDataTable`（`LoadObject` + `GetRowMap()` + `FindRow`，按 ActionNumber 升序排序并缓存）；缺表报一次错误并返回空目录/`nullptr`。
- 测试：`Source/LingXuJie/Private/Tests/LXJ652TablesTests.cpp`（`LingXuJie.UserCommandList.Table` 断言 3 行、三行锚点、缺行 0/4 为 null；`LingXuJie.UserCommandList.Reader` 断言排序、FindByActionNumber、缺行语义）。

## 5. 验收（可复现命令 + 期望）

```bash
py Tools/preflight.py
# PREFLIGHT: ready（开工前）

py Tools/authoritative_tables.py --check
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... user_command_list_rows=3

bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_UserCommandList rows=3
# 57 张表全部 PASS

bash Tools/run_tests.sh
# completed=125 failed=0 / ALL TESTS PASSED

bash Tools/log_scan.sh
# RESULT: 0

py Tools/preflight.py
# PREFLIGHT: ready
```

实测记录（2026-12-29）：

- 工具首次跑 `py Tools/authoritative_tables.py` 报 `TableError: Resource/Client/UserCommandList.bin: decode mode 'aes-256-ecb-zero-key' != 'simple'`，把 `USER_COMMAND_LIST_MODE` 改为 `"aes-256-ecb-zero-key"` 后产物通过。
- 关编辑器前 `py Tools/editor_restart.py --status`：60 分钟内 2 次（限 3）；`--action close --reason "LXJ-652 class layout: new FLXJUserCommandListRow USTRUCT for DT_UserCommandList"` 成功；`bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（11:37:46，一次通过）；`Tools\EditorGuard.ps1 -Action restart`（MCP 11:38:08 就绪）→ `Tools\SetupLayout.ps1`（layout applied）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py`：57/57 PASS（`DT_UserCommandList rows=3`）。
- `bash Tools/run_tests.sh` → `completed=125 failed=0` / `ALL TESTS PASSED`；2 条新测试均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0`；门禁：`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `skill doc : matches FIXED_PAYLOAD_17`、`harvest_skill.py --check` `class register is up to date`、`retro.py check` `RESULT: OK`、`preflight.py` `PREFLIGHT: ready`。
- 产物：`Assets/Data/UserCommandList.csv`（80 B，sha256 `9cebc555…c55e7f44`）、`Assets/Data/user_command_list_schema.json`（4210 B，sha256 `da90502d…bf98a60`）、`Assets/Data/authoritative_manifest.json`（104345 B，sha256 `2ebc8936…56491f3`）。

## 6. 偏差与盲区

- 偏差：无验收偏差。探针阶段一次模式配置错误已修正；GBK vs CP949 的编码歧义在卡与 schema 中如实登记。
- 盲区：
  - 反编译加载器名 `LoadUserCommendList` 与文件名 `UserCommandList` 不一致；xref 0 命中；`m_UserCommendList` 后续调用方未找到。
  - `ActionNumber`/`UserAction` 运行时含义（指令/按钮/热键绑定）全部 `not_interpreted`，中文标签只作字面量保留。
  - 未接入任何玩法/UI/命令系统；未重烤 Shipping；未跑 PIE 截图（本卡无视觉改动）。
