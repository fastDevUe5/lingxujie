# LXJ-625 报告：`Jobskill.bin` → `DT_JobSkill`

- 卡：`Docs/tasks/LXJ-625-job-skill.md`（data_tables，状态 in_progress → done）
- 结论：固定 CN2025 客户端 `client/Resource/Jobskill.bin` 的 **13 行 × 14 字段**（严格 UTF-8、行尾 CRLF、带尾 CRLF、无表头无空行、
  无注释）已冻结为 CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_JobSkill`，并提供只读 C++ `LXJJobSkill`
  （`All()` 按 `EntryId` 升序 / `FindByEntryId(int32)`）。`EntryId` 1..13 唯一升序；字段 1..13 即 `Value1`..`Value13`：
  全部 0..100 整数、按 `EntryId` 非降序，字段 2/4/6/7/9/10/12 在 13 行上恒 0。
  **未改任何玩法**；`Value1..Value13` 的运行时含义、单位与消费方都未证，只做 `not_interpreted` 登记。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\Jobskill.bin`
- CMHFile version base `20040308`（mode=simple，源 466 B → 解码 452 B）
- 源 sha256 `6301726d0ada62b1a0295ec8c4e60ae5f957811cd7ba192e5f354a64f3b4dfe8`
- 解码 sha256 `f943f2509d0be5edece8fbae40627ac4c2f0d628b7b5a9c8b6454065e0d86659`
- 编码：UTF-8（严格解码，`text.encode("utf-8") == payload` 重编码逐字节相等）；13 行 × 14 个 tab 字段，CRLF × 13，带尾 CRLF
- 字段布局（按源列序，字面 `measured`）：`EntryId / Value1 / Value2 / … / Value13`
- 探针：`Saved/AgentScratch/lxj625_probe.py`（`lxj625_probe.txt`）、`lxj624_probe.py/.txt`、`lxj624_probe2.py/.txt`、
  `lxj624_probe3.py/.txt`；均调用研究区 `Tools/mhfile_codec.py` 的 `decode_record`

### 1.1 逐行事实（loader 逐行断言，全部 `measured`）

- 13 行数据（无计数头、无空行、无注释），每行 14 个十进制字段：

```
1:  60 0 0 0 0 0 0 0 0 0 0 0 0
2:  70 0 30 0 0 0 0 0 0 0 0 0 0
3:  80 0 60 0 0 0 0 0 0 0 0 0 0
4:  90 0 70 0 30 0 0 0 0 0 0 0 0
5:  100 0 80 0 60 0 0 0 0 0 0 0 0
6:  100 0 90 0 70 0 0 0 0 0 0 0 0
7:  100 0 100 0 80 0 0 20 0 0 0 0 0
8:  100 0 100 0 90 0 0 60 0 0 0 0 0
9:  100 0 100 0 100 0 0 70 0 0 0 0 0
10: 100 0 100 0 100 0 0 80 0 0 10 0 0
11: 100 0 100 0 100 0 0 90 0 0 70 0 0
12: 100 0 100 0 100 0 0 100 0 0 80 0 10
13: 100 0 100 0 100 0 0 100 0 0 90 0 60
```

- `EntryId`（col0）：1..13 连续升序互异；行名 = 十进制 `EntryId`
- `Value1`：取值 {60,70,80,90,100}（5 个不同，100 出现 9 次）
- `Value2`/`Value4`/`Value6`/`Value7`/`Value9`/`Value10`/`Value12`：13/13 行恒 0
- `Value3`：{0,30,60,70,80,90,100}（7 个不同，100 出现 7 次）
- `Value5`：{0,30,60,70,80,90,100}（7 个不同，0 出现 3 次、100 出现 5 次）
- `Value8`：{0,20,60,70,80,90,100}（7 个不同，0 出现 6 次、100 出现 2 次）
- `Value11`：{0,10,70,80,90}（5 个不同，0 出现 9 次）
- `Value13`：{0,10,60}（3 个不同，0 出现 11 次）
- 关系（`measured`）：14 列（含 `EntryId`）按 `EntryId` 非降序；每个非零列都是阶梯式抬升后持平

### 1.2 消费方与交叉引用

- 文本扫描：`lunaref_utf8`（116 文件）与 client 目录中 `Jobskill` / `JobSkillList` / `jobskill` 0 命中；
  `JobSkill` 1 命中（`_Client_LUNA_interface_cScriptManager.cpp.txt` 的 `cJobSkillDlg` / `$JOBSKILLDLG` /
  `WT_JOBSKILL_DLG` 对话框名），不是 `Jobskill.bin` 的消费方
- 因此 `Value1..Value13` 的运行时含义/单位、14 列在原型里的用途都只是 `not_interpreted`；`Jobskill.bin`
  是否被职业/技能系统读取未证

## 2. 冻结产物与资产

- `Assets/Data/JobSkill.csv`（577 B，UTF-8，LF；表头 `Name,EntryId,Value1,Value2,Value3,Value4,Value5,Value6,Value7,Value8,Value9,Value10,Value11,Value12,Value13`；
  sha256 `69d4cb07d49708b1f92937d92a8abeecc590031b968b41bc226c7169d4f9168d`）
- `Assets/Data/job_skill_schema.json`（8633 B，UTF-8；含 `all_zero_fields` [2,4,6,7,9,10,12]、`entry_id_min/max` 1/13、
  `value_min/max` 0/100、`field_ranges`、`rows_detail` 13 条、`source_format`（utf-8、CRLF、trailing_newline true、
  utf8_reencode_identical true）、`fields`（15 列证据：Name/EntryId/Value1..Value13）、`cross_reference`
  （hits 0、dialog_ui_hits 1）、`not_interpreted`、`provenance`；sha256
  `bf97ccd6ace5147f50684bf2c16759e34cc1010bb1e0d5207ba979ac9c094fd8`）
- `Assets/Data/authoritative_manifest.json`（30239 B；新增 `job_skill` 段；sha256
  `df54a5ebba89a01c44bc1a16bca03273aa4452121191a148f333cdc6ded62c67`）
- 官方资产：`/Game/Data/DT_JobSkill`（`UDataTable` 行类型 `FLXJJobSkillRow : public FTableRowBase`，见
  `Source/LingXuJie/LXJJobSkillTable.h`；`int32 EntryId`、`int32 Value1..Value13`，`Name` 为行名）
- 运行时：`LXJJobSkill`（`Source/LingXuJie/LXJJobSkill.h/.cpp`）懒加载 `/Game/Data/DT_JobSkill.DT_JobSkill`
  （weak cache，缺表只报一次 `LogTemp Error` `[LingXuJie] JobSkillTable: %s is missing; the job skill list stays empty until the table is imported`
  并返回空/`nullptr`），`All()` 返回 13 条按 `EntryId` 升序（1..13），`FindByEntryId(int32)` 按 id 查。
  **没有改任何玩法**：原型不读这张表
- 工具：`Tools/authoritative_tables.py` 新增 `JOBSKILL_*` 常量、`load_jobskill`、`render_jobskill_csv/schema`、
  `render_manifest` 段、`build_outputs`/`status_line`/`check_outputs`、`import_job_skill_table()`、`main` 接线
  （19 张表；`JOB_SKILL` 名已被 LXJ-613 JobSkillList 占用，故新表内部用 `JOBSKILL_*`/`jobskill_*` 前缀）

## 3. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check
# JobSkill : 13 rows, EntryId 1..13, Value1 60..100, Value3 0..100, Value5 0..100, Value8 0..100, Value11 0..90, Value13 0..60, zero columns 2/4/6/7/9/10/12
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 ... guild_point_plus_time_list_rows=4 job_skill_rows=13

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_JobSkill rows=13

bash Tools/run_tests.sh
# completed=61 failed=0 / ALL TESTS PASSED
# tests.log: LingXuJie.JobSkill.Table 与 LingXuJie.JobSkill.Reader 均 Result={Success}；Result={Fail} 0 条、Assertion failed/Fatal error 0 条
```

- 编译：`py Tools/editor_restart.py --action close --reason "LXJ-625 class layout: new FLXJJobSkillRow USTRUCT for DT_JobSkill"`
  → `bash Tools/build_all.sh --skip-level` → `Result: Succeeded`（22:18:59）→ `powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart`
  （22:19:18 MCP listening）→ `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1`（layout applied）
- 导入：`bash Tools/uepy.sh Tools/authoritative_tables.py` → 19 张表全部 `AUTHORITATIVE_TABLE_IMPORT: PASS`（`DT_JobSkill rows=13`）
- 测试覆盖：Table 测试断言 13 行、6 个锚点行（1/2/7/10/12/13）全 14 字段、行名 = 十进制 EntryId、13 个不同 EntryId
  1..13、14 列 0..100、非降序、零列集合、6 个 distinct 计数（5/7/7/7/5/3）与值集合；Reader 测试断言 `All()` 13 条按
  EntryId 升序、首尾行字段、`FindByEntryId` 全命中与未命中 0/14 为 nullptr
- 门禁：见工作提交前输出

## 4. 偏差与返工

- 工具语法错误：`render_manifest` 的 `job_skill_provenance` 与 LXJ-613 的 `JobSkillList` 参数重名（`SyntaxError: duplicate argument 'job_skill_provenance' in function definition`）；
  新表参数/局部变量全改为 `jobskill_*` / `JobSkill_*` 前缀，旧 `job_skill_lists` 不动
- 测试代码错位：首轮 `run_tests.sh` 为 `completed=61 failed=1`，`LingXuJie.JobSkill.Table` 失败
  （`LXJJobSkillTests.cpp(139)`：`Expected 'columns 2,4,6,7,9,10,12 are zero on all 13 rows' to be 0, but it was 35`），
  原因是测试里零列循环写错一列（`Column - 1` 与 `Values[Column]` 错位）；改为 `for (Field = 1..13) if (Field ∈ {2,4,6,7,9,10,12}) if (Values[Field] != 0) ++` 后重建复测
- 编辑器关闭前重启限流 3 次/60 分钟（21:57:40、22:08:37、22:18:41），等 22:57:40 窗口过期后才再次 close

## 5. 盲区

- 没有找到读取 `Jobskill.bin` 的消费方源码/文档（`lunaref_utf8` 116 文件 + client 扫描 0 命中；`JobSkill` 仅对话框名）
- `Value1..Value13` 的运行时含义、单位、与职业/技能的对应关系只是 `not_interpreted`
- 该表未接入任何玩法/UI/经济/技能/职业系统（未改数值/HUD/关卡）
- 同批候选 `SkillAreaList.bin`、`GuildLevel.bin`、`TitanBreakList.bin`、`PetMergeList.bin` 等仍未接入
- 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）
