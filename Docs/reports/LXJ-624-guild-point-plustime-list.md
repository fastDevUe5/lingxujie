# LXJ-624 报告：`GuildPointPlustimeList.bin` → `DT_GuildPointPlusTimeList`

- 卡：`Docs/tasks/LXJ-624-guild-point-plustime-list.md`（data_tables，状态 in_progress → done）
- 结论：固定 CN2025 客户端 `client/Resource/GuildPointPlustimeList.bin` 的 **4 行 × 6 字段**（GBK、行尾 CRLF、无尾换行、
  第 1 行为计数头 `4` + 5 个空字段、第 2 行为 6 个空字段）已冻结为 CSV/schema/manifest、导入官方 `UDataTable`
  `/Game/Data/DT_GuildPointPlusTimeList`，并提供只读 C++ `LXJGuildPointPlusTimeList`（`All()` 按 `EntryId` 升序 / `FindByEntryId(int32)`）。
  `EntryId` 1..4、`Kind` 0..3、`DisplayName` 为 4 个不同的中文字面量、`Value1` 恒 60、`Value2` = 7000/7000/8500/9500、
  `Value3` = 20/20/20/10，且 `DisplayName` 里的数字与 `Value3` 4/4 相等（仅作 measured 一致性，不作语义解释）。
  **未改任何玩法**；`Kind`/`Value1`/`Value2`/`Value3` 的运行时含义、单位与消费方都未证，只做 `not_interpreted` 登记。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\GuildPointPlustimeList.bin`
- CMHFile version base `20150413`（aes-256-ecb-zero-key，源 174 B → 解码 151 B）
- 源 sha256 `a7751c9be2142dbfc57d4234ac62e11354dc47886be06ea521e2d19269272385`
- 解码 sha256 `14cb37742ad1d0b19a3c3cfd1b6ef5788def07408cbad51069973ec29ef1968c`
- 编码：GBK（严格解码，`text.encode("gbk") == payload` 重编码逐字节相等）；6 行（1 行计数头 + 1 行空行 + 4 行数据）× 6 个 tab 字段，CRLF 5 行，无尾换行
- 字段布局（按源列序，字面 `measured`）：`EntryId / Kind / DisplayName / Value1 / Value2 / Value3`
- 探针：`Saved/AgentScratch/lxj624_probe.py`（`lxj624_probe.txt`）、`lxj624_probe2.py`（`lxj624_probe2.txt`）、`lxj624_probe3.py`（`lxj624_probe3.txt`）；均调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- 第 1 行 = `4\t\t\t\t\t`（值 = 数据行数 4 + 5 个空字段）；第 2 行 = 5 个 tab 即 6 个空字段
- 数据行 4 行、每行 6 个字段，`DisplayName` 非空：
  - `1 → 1, 0, [门派]技能点20%, 60, 7000, 20`
  - `2 → 2, 1, [门派]武功经验20%, 60, 7000, 20`
  - `3 → 3, 2, [门派]角色经验20%, 60, 8500, 20`
  - `4 → 4, 3, [门派]攻击伤害上升10%, 60, 9500, 10`
- `EntryId`（col0）：1..4 连续升序互异；行名 = 十进制 `EntryId`
- `Kind`（col1）：0..3 各 1 行、4 个不同值
- `DisplayName`（col2）：4 个不同的 GBK 中文/数字/百分号字面量；中文字符为 GBK 双字节（`门派`、`技能点`、`武功经验`、`角色经验`、`攻击伤害上升`）
- `Value1`（col3）：4/4 恒 60
- `Value2`（col4）：取值 {7000, 8500, 9500}（3 个不同），行序 7000/7000/8500/9500
- `Value3`（col5）：取值 {20, 10}（2 个不同），行序 20/20/20/10
- 关系（`measured`）：每行 `DisplayName` 内的数字串 == `Value3` 4/4（如 `技能点20%` ↔ 20、`攻击伤害上升10%` ↔ 10）；`Kind` 与 `EntryId` 本表一一对应（0↔1、1↔2、2↔3、3↔4）

### 1.2 消费方与交叉引用

- 文本扫描：`lunaref_utf8`（116 文件）与 client 目录（5031 文件、2523792160 B）中 `GuildPointPlustimeList` / `GuildPointPlustime` 0 命中
- `GuildLevel` 在 `lunaref_utf8` 有 3 处命中（`cScriptManager.cpp`、`cWindowManager.cpp/.h`），但那是 `GuildLevelupDialog` 的 UI 名，与本表无引用证据，且与本卡无关
- 因此 `Kind`（0..3）/`Value1`（60）/`Value2`/`Value3` 的运行时含义、单位、与 `DisplayName` 尾数相等的原因都只是 `not_interpreted`；`GuildPointPlustimeList` 是否被帮派系统或任何玩法读取未证

## 2. 冻结产物与资产

- `Assets/Data/GuildPointPlusTimeList.csv`（218 B，UTF-8，LF；表头 `Name,EntryId,Kind,DisplayName,Value1,Value2,Value3`；sha256 `051c93ca2251d4d7e6648344b743738ed029ebb9a37e47c63d5603a975f32ee2`）
- `Assets/Data/guild_point_plus_time_list_schema.json`（5116 B，UTF-8；含 `count_header`（line 1 value "4"、empty_fields 5、blank_line 2）、`source_format`（CRLF 5、无尾换行、gbk、gbk_reencode_identical true）、`rows_detail` 4 条、`entry_id`/`kind` 范围、`value1_value` 60、`value2_values`、`value3_values`、`name_digit_matches_value3_rows` 4、`display_name_gbk_bytes`、`cross_reference`（client_files_scanned 5031、client_bytes_scanned 2523792160、lunaref_files_scanned 116、hits 0）、`fields`（7 列证据：Name/EntryId/Kind/DisplayName/Value1/Value2/Value3）、`not_interpreted`、`provenance`；sha256 `3d50eb012c4ea39e9a62f924b8ba9b47f00a65fcdeefd4609effd8c9c0f2d5db`）
- `Assets/Data/authoritative_manifest.json`（28653 B；新增 `guild_point_plus_time_list` 段；sha256 `f2f3dd446cdb2c1f2f9b777f75fc0d48da972faa477102ae084b230b9197de98`）
- 官方资产：`/Game/Data/DT_GuildPointPlusTimeList`（`UDataTable` 行类型 `FLXJGuildPointPlusTimeListRow : public FTableRowBase`，见 `Source/LingXuJie/LXJGuildPointPlusTimeListTable.h`；`int32 EntryId/Kind`、`FString DisplayName`、`int32 Value1/Value2/Value3`，`Name` 为行名）
- 运行时：`LXJGuildPointPlusTimeList`（`Source/LingXuJie/LXJGuildPointPlusTimeList.h/.cpp`）懒加载 `/Game/Data/DT_GuildPointPlusTimeList.DT_GuildPointPlusTimeList`（weak cache，缺表只报一次 `LogTemp Error` 并返回空/`nullptr`），`All()` 返回 4 条按 `EntryId` 升序（1..4），`FindByEntryId(int32)` 按 id 查。**没有改任何玩法**：原型不读这张表
- 工具：`Tools/authoritative_tables.py` 新增 `GUILD_POINT_PLUS_TIME_*` 常量、`load_guild_point_plus_time_list()`、`render_guild_point_plus_time_list_csv/schema()`、`render_manifest` 段、`build_outputs`/`status_line`/`check_outputs`、`import_guild_point_plus_time_list_table()`、`main` 接线（18 张表）；CSV/schema/manifest 由它统一生成

## 3. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# GuildPointPlusTimeList : 4 rows, EntryId 1..4, Kind 0..3, Value1 {60}, Value2 {7000, 8500, 9500}, Value3 {20, 10}, name percent matches 4/4
# AUTHORITATIVE_TABLES: PASS ... item_reinforce_list_rows=40 pet_buff_list_rows=564 guild_point_plus_time_list_rows=4

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_GuildPointPlusTimeList rows=4

bash Tools/run_tests.sh
# completed=59 failed=0 / ALL TESTS PASSED
# tests.log: LingXuJie.GuildPointPlusTimeList.Reader / .Table Result={Success}，无 Assertion failed
```

- 编译：`py Tools/editor_restart.py --action close --reason "LXJ-624 class layout: new FLXJGuildPointPlusTimeListRow USTRUCT for DT_GuildPointPlusTimeList"` → `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（22:08:56）→ `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`（22:09:15 MCP listening）→ `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1`（layout applied）
- 导入：`bash Tools/uepy.sh Tools/authoritative_tables.py` → 18 张表全部 `AUTHORITATIVE_TABLE_IMPORT: PASS`（`DT_GuildPointPlusTimeList rows=4`）
- 测试：`bash Tools/run_tests.sh` → `completed=59 failed=0 / ALL TESTS PASSED`（新增 `LingXuJie.GuildPointPlusTimeList.Table` 与 `.Reader` 均 `{Success}`）
- 测试覆盖：Table 测试断言 4 行、4 个锚点行逐字段（中文 DisplayName 用 `\u` 转义码位）、行名 = 十进制 EntryId、EntryId/Kind/DisplayName 互异、Value1 恒 60、Value2/Value3 取值集合、DisplayName 数字 == Value3 4/4；Reader 测试断言 `All()` 4 条按 EntryId 升序、首尾行字段、`FindByEntryId` 命中 3/4 与未命中 0/5 为 nullptr
- 门禁：`python Tools/audit_data.py`、`py Tools/harvest_skill.py --check`、`python Tools/log_scan.py`、`python Tools/audit_tooling.py`、`py Tools/preflight.py` 见工作提交前的输出

## 4. 偏差与返工

- 工具输出格式 bug：`",".join(str(sorted(set(...))))` 对 list 调用 `str` 后再按字符 join，`--check` 打印成 `Value1 {[,6,0,]}`；改为 `", ".join(str(value) for value in gp_v1)` 后输出正确（`Value1 {60}`、`Value2 {7000, 8500, 9500}`、`Value3 {20, 10}`）
- 中文 DisplayName 写入 C++ 测试时用 `\u` 转义序列（UTF-16 码位：门派 `\u95e8\u6d3e` 等），文件本身保持 ASCII/UTF-8 无 BOM
- 编辑器关闭前重启限流 3 次/60 分钟；等窗口过期（21:08:21 记录过期后 22:08:21）才执行 close

## 5. 盲区

- 没有找到读取 `GuildPointPlustimeList.bin` 的消费方源码/文档（`lunaref_utf8` 116 文件 + client 5031 文件扫描 0 命中）
- `Kind`/`Value1`/`Value2`/`Value3` 的运行时含义、单位、与 `DisplayName` 尾数相等的原因只是 `not_interpreted`
- 该表未接入任何玩法/UI/经济/帮派系统（未改数值/HUD/关卡）
- 同批候选 `Jobskill.bin`、`SkillAreaList.bin`、`GuildLevel.bin`、`TitanBreakList.bin`、`PetMergeList.bin` 等仍未接入
- 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）
