# LXJ-628 — `SkillAreaList.bin` → `DT_SkillAreaList`（3 行，技能范围资源路径）

状态：已编译/已导入/测试 67/67 通过；工作提交见 `git log`（LXJ-628），NEXT-SESSION 新节由 handoff 写入。
关联任务卡 `Docs/tasks/LXJ-628-skill-area-list.md`；数据表总表 `Docs/AUTHORITATIVE-TABLES.md`。

## 1. 源与解码

- 源：`moxiang-study/client/Resource/SkillAreaList.bin`，CMHFile 版本基 `20040308`，`mode=simple`
  （无加密），源 137 B → 解码 123 B；源 sha256
  `32a137706bc0a9d525d6e7a88a58072fc61a08f18bd3ed7dcea0345ab2fe9b85`；解码 sha256
  `0b17225ab719e15ffb213547acc9a7019bd386cdc990c78e118734467d1e94d8`。
- 解码后严格 UTF-8（`text.encode("utf-8") == payload`），行结束 CRLF × 2、无尾换行；3 行，每行 2 个
  **单空格**分隔字段（无 tab、无空字段、无表头/空行/注释）。
- 列（字面命名，含义均**未解释**）：
  - line field 0：`SkillAreaId`（十进制整数，3 个互异，升序 1..3）；
  - line field 1：`FilePath`（文本，3 个互异字面路径，均 `Resource/SkillArea/` 开头、`.bsad` 结尾）。
- 全部 3 行（客户端原值）：
  - `1 Resource/SkillArea/11x11_wall.bsad`
  - `2 Resource/SkillArea/13x13_spikewall.bsad`
  - `3 Resource/SkillArea/17x17_lineAttack.bsad`
- 磁盘核对（`client/Resource/SkillArea` 目录实有 11 个 `.bsad`）：三行所指文件在 Windows 大小写不敏感语义下
  都存在（3/3），**逐字节大小写一致只有 1/3**；大小与头 16 字节 hex：
  - 1 → `11x11_wall.bsad`（一致）279 B，头 `cdcb3101500000000901000057850e0c`
  - 2 → 源 `13x13_spikewall.bsad` ↔ 磁盘 `13x13_Spikewall.bsad`（大小写不一致）373 B，头
    `3ccd310161010000670100000f970e0c`
  - 3 → 源 `17x17_lineAttack.bsad` ↔ 磁盘 `17X17_lineAttack.bsad`（大小写不一致）610 B，头
    `a8cd3101e00000005402000036180e0c`
  - 源文本按字面冻结，不改写大小写；`.bsad` 内容未解析。

### 1.2 交叉引用

- 消费方文本扫描（`lunaref_utf8` 116 文件 + `client` 文件）：`SkillAreaList`/`SkillAreaList.bin`/`.bsad`
  **0 命中**（schema `cross_reference`：files_scanned 5141、bytes_scanned 674031328）。
- **列含义（是否技能作用范围资源表）、单位、消费方未证**，只登记 `not_interpreted`，不接玩法。

## 2. 冻结产物（`--check` 逐字节重算）

- `Assets/Data/SkillAreaList.csv`（154 B，sha256
  `5d05e72c1d36762f19c6262681da08564c7265061025d1e6e236913908b0a9e0`），列
  `Name,SkillAreaId,FilePath`，行名 = 十进制 `SkillAreaId`。
- `Assets/Data/skill_area_list_schema.json`（4655 B，sha256
  `5a32c9a74868ae3b77ba435c3eacbe7d654e755ce9afe545715ad177a9680f0e`）：2 列证据、3 行明细、
  `file_checks`（磁盘名/大小写一致/大小/头 hex）、`not_interpreted`（4 条）、`cross_reference`、`provenance`。
- `Assets/Data/authoritative_manifest.json`（35802 B，sha256
  `c2a272959870fa91de8f0ac68e5881f6915ddb32cb8c33b125264bee06986b1e`）新增 `skill_area_list` 段。
- 复现：`py Tools/authoritative_tables.py --check` → `SkillAreaList : 3 rows, SkillAreaId 1..3,
  FilePath 3 distinct, paths exist 3/3 (exact case 1/3)` 与 `AUTHORITATIVE_TABLES: PASS ...
  skill_area_list_rows=3`。

## 3. 资产与 C++

- 官方 `UDataTable` + `FTableRowBase`：`/Game/Data/DT_SkillAreaList`，行结构
  `FLXJSkillAreaListRow`（`Source/LingXuJie/LXJSkillAreaListTable.h`：`SkillAreaId`、`FilePath`）。
- 只读查询 `Source/LingXuJie/LXJSkillAreaList.h/.cpp`：`LXJSkillAreas::All()`（3 条按 `SkillAreaId` 升序）、
  `FindBySkillAreaId(int32)`；缺表 `UE_LOG(LogTemp, Error, ...)` 一次、空目录/null、不崩溃。
- 测试 `Source/LingXuJie/Private/Tests/LXJSkillAreaListTests.cpp`：
  `LingXuJie.SkillAreaList.Table`（DataTable 3 行、3 锚点行逐字段、行名=十进制 SkillAreaId、id 互异/范围
  1..3、FilePath 3 互异且前缀/后缀/非空/无空格断言、未知行 4 不存在）与
  `LingXuJie.SkillAreaList.Reader`（All() 3、首末行、升序、FindBySkillAreaId 命中 2 与未命中 0/4/-1）。
- 未接入任何玩法/UI/技能范围判定；未改 HUD、关卡、配置。

## 4. 验证（可复现）

```bash
py Tools/authoritative_tables.py --check          # 期望：SkillAreaList : 3 rows, SkillAreaId 1..3, FilePath 3 distinct, paths exist 3/3 (exact case 1/3) 与 AUTHORITATIVE_TABLES: PASS ... skill_area_list_rows=3
bash Tools/uepy.sh Tools/authoritative_tables.py  # 期望：AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_SkillAreaList rows=3（22 张表全 PASS）
bash Tools/run_tests.sh                           # 期望：completed=67 failed=0 / ALL TESTS PASSED（含 2 个 SkillAreaList 测试）
py Tools/preflight.py                             # 期望：PREFLIGHT: ready
```

实测记录（2026-12-29）：
- 00:06:51 `editor_restart.py --action close` 被限流拒绝（3 次/60 分钟）；按最早一条 23:08:50 + 60 分钟
  等到 00:08:55 再 close → `editor: closed` / `recorded close`。
- 00:09:03 `build_all.sh --skip-level`（`1/2 building LingXuJieEditor`）→ 00:09:16 `Result: Succeeded`。
- 00:09:21 EditorGuard restart → 00:09:37 `MCP server is listening on 127.0.0.1:8000` → SetupLayout
  `layout applied`。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → `AUTHORITATIVE_TABLES: PASS files=110 decoded=75
  blocked=35 ... skill_area_list_rows=3` + 22 张表 `AUTHORITATIVE_TABLE_IMPORT: PASS`（含
  `DT_SkillAreaList rows=3`）。
- `bash Tools/run_tests.sh` → `completed=67 failed=0` / `ALL TESTS PASSED`；`Saved/Logs/tests.log` 中
  `LingXuJie.SkillAreaList.Table` 与 `LingXuJie.SkillAreaList.Reader` 均 `Result={Success}`，
  `Assertion failed|Result={Fail}` 0 行。
- 门禁：`log_scan.sh` → `RESULT: 0`；`audit_tooling.sh` → `RESULT: clean`；`audit_data.py` →
  `matches FIXED_PAYLOAD_17`；`harvest_skill.py --check` → `up to date`；`preflight.py` → `PREFLIGHT: ready`。

## 5. 偏差与返工

1. 卡片写的重启解锁窗口 00:58:50 是按最后一条 close + 60 分钟算的；实际限流是逐条滑出，最早一条
   23:08:50 在 00:08:50 过期即可 close（已在 lessons `L174` 记录）。
2. 其余按卡执行，无测试失败/锚点错误。

## 6. 盲区

- 无消费方源码/文档（client 与 `lunaref_utf8` 扫描 0 命中），列名 `SkillAreaId`/`FilePath` 的运行时含义、
  单位、业务关系均属 `not_interpreted`。
- `.bsad` 文件只核对存在、大小与头 16 字节 hex，未解析内容，客户端如何加载未证；源路径两行与磁盘文件名
  大小写不同（按字面冻结不改写）。
- 未接任何玩法、未跑 PIE 截图、未做 Shipping 打包验证（本卡无视觉改动）。
