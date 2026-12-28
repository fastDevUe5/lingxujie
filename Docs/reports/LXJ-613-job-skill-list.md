# LXJ-613 报告：JobSkillList.bin → /Game/Data/DT_JobSkillList（2 行）

> 任务卡：`Docs/tasks/LXJ-613-job-skill-list.md`（owner lead，L1，scope `data_tables`）。
> 结论：固定 CN2025 客户端 `client/Resource/JobSkillList.bin`（CMHFile base `20150413`，AES-256-ECB 零密钥，462 B，严格 UTF-8，2 行）里的 `#HWAKUNG` / `#GEUKMA` 两个 keyword 组（各 42 个技能 id，共 84 个、互不重复、84/84 命中 `SkillList.bin` 的 1907 个 id）已按官方 `UDataTable` 管线接入为 `/Game/Data/DT_JobSkillList`（`FLXJJobSkillListRow : FTableRowBase`），新增只读 C++ 读表 `LXJJobSkillList::All()` / `LXJJobSkillList::FindKeyword(const FString&)`。keyword 的玩法语义未解释、未接入任何玩法。`run_tests.sh` **37/37** 全绿（新增 2 条）。

## 1. 来源与容器

- 源：`C:\Users\tk\Desktop\moxiang-study\client\Resource\JobSkillList.bin`（只读）；462 字节，源 sha256 `7110084e39d75a5b4e5b733079510c7100699148f88a0cb0fb0a3df2af2fc808`。
- 容器：CMHFile，version base `20150413`（AES-256-ECB 零密钥 + 字节滚动校验），解码 443 字节，解码 sha256 `787e07dc7e07cf00e519db15d87ecd652217c55f25c7fb525ec9e22033ee52e5`。
- 文本：严格 UTF-8（2 行，无表头），每行 `#KEYWORD<TAB>count<TAB>id<TAB>id…`：
  - `#HWAKUNG` / 42 个 id（`1204 1206 1210 1218 1220 1222 … 5054 5056 5058`）
  - `#GEUKMA` / 42 个 id（`1205 1207 1211 1219 1221 1223 … 5055 5057 5059`）
- 交叉验证：84 个 id / 84 个不同 / 范围 `1204..5059` / 两行互不相交；**84/84 命中 `SkillList.bin`（`Assets/Data/Skill.csv`，1907 行）**；每行 count 等于列出 id 数（42）。
- 读取方证据：`lunaref_utf8`（116 文件）里没有读取本表的文件；`JobSkill` 只作为 UI 对话框名出现（`WT_JOBSKILL_DLG` / `cJobSkillDlg`，`cScriptManager.cpp` / `cWindowDef.h`）。因此 keyword 的语义（门派/分支/技能组？）**未证**，只按字面落表。

## 2. 列证据（3 列进 CSV/资产）

| 字段（CSV / FLXJJobSkillListRow） | 源字段 | 证据等级 | 依据 / 实测 |
| --- | --- | --- | --- |
| `Keyword` | 行字段 0（带 `#`） | measured | 字面客户端 keyword，恰好 2 行 `#HWAKUNG` / `#GEUKMA`；含义无读取方源码证明；行名 = 去掉 `#` 的 keyword（`HWAKUNG` / `GEUKMA`） |
| `SkillCount` | 行字段 1 | measured | 两行都恒等于列出 id 数（各 42，总 84） |
| `SkillIds` | 行字段 2..n | measured | 空格分隔的 84 个技能 id，84 个不同、`1204..5059`，**84/84 解析到 `SkillList.bin` 的 1907 个 id**，行内无重复、两行不相交 |

- 锚点行（客户端原值）：
  - `HWAKUNG`：`#HWAKUNG` / 42 / `1204 1206 1210 1218 1220 1222 1224 1226 1230 1238 1240 1242 1244 1246 1250 1258 1260 1262 1264 1266 1270 1278 1280 1282 5000 5002 5006 5014 5016 5018 5020 5022 5026 5034 5036 5038 5040 5042 5046 5054 5056 5058`
  - `GEUKMA`：`#GEUKMA` / 42 / `1205 1207 1211 1219 1221 1223 1225 1227 1231 1239 1241 1243 1245 1247 1251 1259 1261 1263 1265 1267 1271 1279 1281 1283 5001 5003 5007 5015 5017 5019 5021 5023 5027 5035 5037 5039 5041 5043 5047 5055 5057 5059`

## 3. 产出

- 工具：`Tools/authoritative_tables.py` 新增 `JOB_SKILL_*` 常量（source/rows/table_name/columns/keywords/counts/fields）、`load_job_skill_list(skill_ids)`（AES 零密钥解码、严格 UTF-8、2 行断言、`#NAME` keyword 断言、`SkillCount ==` id 数、行内无重复、全部命中传入的 SkillList id 集合、总计/去重/范围断言、两行 keyword 顺序断言）、`render_job_skill_list_csv`、`render_job_skill_list_schema`（3 列证据 + 2 行明细 + `not_interpreted` 声明）、`import_job_skill_list_table()`；`render_manifest` 增加 `job_skill_list` 段；`build_outputs` 返回元组增加 `job_skill_lists` 并接入 `status_line`；`status_line` 末段加 `job_skill_list_rows=2`；`check_outputs` 增加 `JobSkillList : 2 rows, keywords HWAKUNG/GEUKMA, skill refs 84/84 (distinct 84)`；`main` 接入七表。既有六表输出不变（manifest 只增 `job_skill_list` 段与 `scope` 文案）。
- 数据：`Assets/Data/JobSkillList.csv`（表头 `Name,Keyword,SkillCount,SkillIds`，3 行含表头，491 字节，sha256 `004bad97510eb4f89f9abcc4826221444882b0df9240fe2e5e99a98fb5b9b49b`）、`Assets/Data/job_skill_list_schema.json`（2681 字节，sha256 `8c03a477b25cd5ea3534c0460e48bc2e3eed95c5394c110b608f1c0ecda9eaa8`，含 2 行明细、provenance、`not_interpreted`）、`Assets/Data/authoritative_manifest.json` 的 `job_skill_list` 段。
- 资产：`Content/Data/DT_JobSkillList.uasset`（2,978 字节，16:53:26，不在 git，由 `uepy.sh` 重建）；容器内行类型 `FLXJJobSkillListRow : FTableRowBase`（`Source/LingXuJie/LXJJobSkillListTable.h`）。
- C++：`Source/LingXuJie/LXJJobSkillListTable.h`（`FLXJJobSkillListRow : public FTableRowBase`：`FString Keyword` + `int32 SkillCount` + `FString SkillIds`）、`Source/LingXuJie/LXJJobSkillList.h`（`FLXJJobSkillListDef {FString Keyword; int32 SkillCount; TArray<int32> SkillIds;}`；`LXJJobSkillList::All()` / `FindKeyword(const FString&)`）、`Source/LingXuJie/LXJJobSkillList.cpp`（weak cache 懒加载 `/Game/Data/DT_JobSkillList.DT_JobSkillList`，缺表只记一次 `LogTemp Error` 并返回空集/`nullptr`；`SkillIds` 按空格 `ParseIntoArray` + `Atoi` 解析；`All()` 按 keyword 升序（`#GEUKMA`、`#HWAKUNG`）；`FindKeyword` 去掉前导 `#` 且忽略大小写；匿名命名空间用 `GetJobSkillListTable`/`MakeJobSkillListDef`/`BuildJobSkillListCatalog`/`JobSkillListCatalog`/`NormalizeJobSkillKeyword`，避开 unity build 同名坑 L168）、`Source/LingXuJie/Private/Tests/LXJJobSkillListTests.cpp`（`LingXuJie.JobSkillList.Table`：2 行 + 2 锚点行 `Keyword`/`SkillIds`/`SkillCount` + 全表行名=去掉 `#` 的 keyword + 总数 84；`LingXuJie.JobSkillList.Reader`：`All().Num()==2` 且 `[0] #GEUKMA`、`[1] #HWAKUNG`，`FindKeyword("#HWAKUNG")`/`FindKeyword("HWAKUNG")`/`FindKeyword("hwakung")` 同一行、42 个 id 首尾 1204/5058，`FindKeyword("#GEUKMA")` 首尾 1205/5059，84 个 id 全部能被 `LXJSkills::FindSkill` 解析，未知/空 keyword 为 `nullptr`）。
- 未改原型玩法数值/关卡/HUD；该表未被任何玩法读取。

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# JobSkillList : 2 rows, keywords HWAKUNG/GEUKMA, skill refs 84/84 (distinct 84)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Skill rows=1907
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PreLoad rows=15
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_JobSkillList rows=2

bash Tools/run_tests.sh
# completed=37 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
# [16:53:52] ALL TESTS PASSED
# 新增两条均 Success：LingXuJie.JobSkillList.Table / LingXuJie.JobSkillList.Reader
```

- 构建路径（类布局变化，走真实链接）：60 分钟重启限额（15:51:44 LXJ-610、16:04:20 LXJ-611、16:35:57 LXJ-612）到 16:51:44 过期 → 16:51:58 `py Tools/editor_restart.py --action close --reason "LXJ-613 class layout: new FLXJJobSkillListRow USTRUCT for DT_JobSkillList"` 成功 → `bash Tools/build_all.sh --skip-level` **Result: Succeeded**（16:52:20，module 16:52:19）→ `EditorGuard.ps1 -Action restart`（MCP 8000 16:52:41 就绪）+ `SetupLayout.ps1`（16:53:15 healthy）→ `uepy.sh` 七条 import PASS（16:53:26）→ `run_tests.sh` completed=37 failed=0、`[16:53:52] ALL TESTS PASSED`。
- 收尾门禁见 `Docs/NEXT-SESSION.md` 第 655 节。

## 5. 盲区与未做

- `#HWAKUNG` / `#GEUKMA` 的玩法语义未证（没有读取方源码；只作字面 keyword 落表）；42 个 id 的列出顺序是否含含义未证（输出保持客户端行内顺序）。
- `DT_JobSkillList` 未接入任何玩法：原型技能栏 / 角色成长 / HUD 都不读这张表；要接得另开卡并先立证据。
- 同批候选表（`Jobskill.bin` 13×14、`SkillOptionList.bin` 27×21、`skillTree.bin` 30 行、`SkillAreaList.bin` 3 行、`TitanRule.bin` 14 行等）仍未接入。
- 覆盖：容器解码（base 20150413，AES-256-ECB 零密钥）+ 2 行严格 UTF-8 断言 + keyword/count/id 逐行断言 + 84/84 命中 `SkillList.bin` + `DT_JobSkillList` 资产 2 行与锚点行逐值 + `LXJJobSkillList` 读表/查找/与 `LXJSkills` 的联合解析。看不到：keyword 的真实玩法语义、客户端运行时消费方式。

## 6. 复现（从零）

```bash
py Tools/authoritative_tables.py                      # 写 Assets/Data/*.csv|json（含 JobSkillList.csv/job_skill_list_schema.json）
py Tools/authoritative_tables.py --check              # 期望末行 AUTHORITATIVE_TABLES: PASS ... job_skill_list_rows=2
bash Tools/uepy.sh Tools/authoritative_tables.py      # 编辑器内导入七张 DT（需编辑器已开）
bash Tools/run_tests.sh                               # 期望 completed=37 failed=0
```
