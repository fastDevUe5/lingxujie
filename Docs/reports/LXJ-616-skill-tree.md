# LXJ-616 报告：`skillTree.bin` → `DT_SkillTree`

- 卡：`Docs/tasks/LXJ-616-skill-tree.md`（data_tables，状态 done）
- 结论：固定 CN2025 客户端 `client/Resource/skillTree.bin` 的 30 行（韩文树名 + 基础技能 id + 真版本技能 id + 3 个常数 `0`，CP949）
  已冻结为 CSV/schema/manifest、导入官方 `UDataTable` `/Game/Data/DT_SkillTree`，并提供只读 C++ `LXJSkillTree`；
  60 个技能 id 60/60 命中 `SkillList.bin`，30/30 行满足 `DisplayName(TrueSkillId) == U+771F + DisplayName(SkillId)`。
  **未改任何玩法**；韩文树名与配对语义只按字面记录，含义未证。

## 1. 源与解码（固定源、只读）

- 文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\skillTree.bin`
- CMHFile version base `20040308`（simple 字节变换 + 滚动校验）
- 源 792 B，sha256 `3d691d137ae659ff478cc120137411699d0af17ccc93384f322932418ae6713a`
- 解码 778 B，sha256 `e330173563af1625d0ef6ba885aa7bb418f5d1ca59e2dbcce68de8c202e281c4`
- 编码：严格 CP949 可解（GBK 为乱码、UTF-8 解不开）；30 行 × 6 个 tab 字段：
  `<韩文树名><TAB><基础技能 id><TAB><真版本技能 id><TAB>0<TAB>0<TAB>0`
- 事实（loader 逐行断言，全部 `measured`）：
  - 韩文树名 30 个、非空、互不相同、全为 Hangul 音节（`U+AC00..U+D7A3`），长度 3..7
  - 尾 3 字段 30 行恒为 `"0"`（只进 schema 台账，不进 CSV）
  - `SkillId` 30 个互异 `100..604`；`TrueSkillId` 30 个互异 `105..609`；两集合不相交
  - 60 个 id 60/60 命中 `SkillList.bin`（`Assets/Data/Skill.csv`）
  - 每对（30/30）满足 `SkillList.DisplayName(TrueSkillId) == U+771F（"真"）+ DisplayName(SkillId)`：
    例 100 苍松迎客 → 105 真苍松迎客、300 旋风斩 → 303 真旋风斩、310 无处藏身 → 308 真无处藏身、
    510 万箭齐发 → 508 真万箭齐发、604 银鞍照白马 → 609 真银鞍照白马

### 完整 30 对（客户端原值）

| SkillId | 真版本 | | SkillId | 真版本 | | SkillId | 真版本 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 105 | | 200 | 205 | | 300 | 303 |
| 101 | 106 | | 201 | 206 | | 301 | 305 |
| 102 | 107 | | 202 | 207 | | 302 | 306 |
| 103 | 108 | | 203 | 208 | | 304 | 307 |
| 104 | 109 | | 204 | 209 | | 310 | 308 |
| 400 | 405 | | 500 | 504 | | 600 | 605 |
| 401 | 406 | | 501 | 505 | | 601 | 606 |
| 402 | 407 | | 502 | 506 | | 602 | 607 |
| 403 | 408 | | 503 | 507 | | 603 | 608 |
| 404 | 409 | | 510 | 508 | | 604 | 609 |

韩文树名逐行原文见 `Assets/Data/SkillTree.csv`（UTF-8，表格用第 2 列 `TreeName`）。

## 2. 冻结产物

- `Assets/Data/SkillTree.csv`：`Name,TreeName,SkillId,TrueSkillId`，行名 = 基础技能 id，30 行，874 B，
  sha256 `fd08a0121ee2d3c78f8ce4e417be230f6f62624ae119666a9ee006ba0d532eea`
- `Assets/Data/skill_tree_schema.json`：`fields` 3 列证据（`measured`）、`tree_names`/`skill_ids`/`true_skill_ids`、
  `pair_rows` 30 行明细、`pair_rule`/`pair_rule_rows=30`/`resolved_total=60`、`not_interpreted`、源/解码 sha256，
  6918 B，sha256 `298e4db33d394d532ef8a53e12e149196659d7d0e653795821cb58e88d38d347`
- `Assets/Data/authoritative_manifest.json` 的 `skill_tree` 段（来源 sha256、行数、口径）
- `Content/Data/DT_SkillTree.uasset`（不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）

## 3. 资产与 C++

- 资产：`/Game/Data/DT_SkillTree`（官方 `UDataTable`，行类型 `FLXJSkillTreeRow : public FTableRowBase`）
- `Source/LingXuJie/LXJSkillTreeTable.h`：`FLXJSkillTreeRow { FString TreeName; int32 SkillId; int32 TrueSkillId; }`
- `Source/LingXuJie/LXJSkillTree.h/.cpp`：`LXJSkillTree::All()`（30 条按 `SkillId` 升序）、
  `FindBySkillId(int32)`、`FindByTrueSkillId(int32)`；weak cache 懒加载 `/Game/Data/DT_SkillTree.DT_SkillTree`，
  缺表只报一次 `LogTemp Error` 并返回空/`nullptr`
- `Source/LingXuJie/Private/Tests/LXJSkillTreeTests.cpp`：
  - `LingXuJie.SkillTree.Table`：30 行 + 30 锚点行 SkillId/TrueSkillId/TreeName 长度/纯 Hangul + 行名 = 十进制 `SkillId`
    + 30 个韩文名互异 + 60 个 id 全在 `DT_Skill` 解析 + 30/30 真前缀规则（`TCHAR(0x771F)`）
  - `LingXuJie.SkillTree.Reader`：`All()` 30 且严格升序、首 100→105、末 604→609、310→308、
    `FindByTrueSkillId(308)`→310、`FindByTrueSkillId(303)`→300、`FindBySkillId(105)`/`FindByTrueSkillId(100)`/未知/0/-1
    为 nullptr、`FindByTrueSkillId` 对 30 行全部回指同一行、30 对全部在 `DT_Skill` 解析
- 未改原型玩法数值、关卡、HUD、其它九张表行为

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# SkillTree : 30 rows, SkillId 100..604, TrueSkillId 105..609, skill refs 60/60
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15 job_skill_list_rows=2 titan_rule_rows=14 item_rare_option_info_rows=14 skill_tree_rows=30
py Tools/editor_restart.py --action close --reason "LXJ-616 class layout: new FLXJSkillTreeRow USTRUCT for DT_SkillTree"
# recorded close 18:36:15
bash Tools/build_all.sh --skip-level
# Result: Succeeded (18:36:41)
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart
# MCP server is listening on 127.0.0.1:8000 (18:37:00)
powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1
# layout applied
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100 ... DT_SkillTree rows=30（十条全 PASS）
bash Tools/run_tests.sh
# completed=43 failed=0 / ALL TESTS PASSED（LingXuJie.SkillTree.Table 与 .Reader 均 Success）
```

偏差记录（已修复）：首轮 `uepy.sh` 导入时 `import_skill_tree_table()` 的锚点行误写成 `TrueSkillId`（如 `"105"`），
行名其实是十进制 `SkillId`，报 `PROBLEM: /Game/Data/DT_SkillTree is missing the anchor row 105`；改为
`("100","101","104","200","204","300","310","403","510","603","604")` 后重跑十条全 PASS。

## 5. 覆盖与盲区

- 覆盖：`skillTree.bin` 容器解码 + CP949 严格解码逐行可复现（源/解码 sha256 冻结）；30 行逐行进 CSV/schema/DataTable；
  loader 断言 30/30 真前缀规则、60/60 外键命中；C++ `All()`/两个查找函数有两条自动化测试覆盖。
- 盲区：
  - **没有找到读取 `skillTree.bin` 的消费方源码**：`lunaref_utf8`（116 文件）里 `SkillTree` 只在 UI 对话框
    （`cScriptManager`/`cWindowDef`/`cWindowManager` 的窗口类）与菜单注册；`"skillTree.bin"` 在 `lunaref_utf8` 与
    `client` 二进制扫描 0 命中。因此「韩文树名 = 招式树名、第二列 = 基础技能、第三列 = 真版本」只有字面 + `U+771F`
    前缀规则作证；**韩文树名的含义 / 游玩语义仍是 `inferred`**，未做中文本地化。
  - 该表未接入任何玩法（技能栏/成长/HUD/战斗数值都不读它）；原型技能数值/冷却/范围/快捷键仍为原型值，未读 `DT_Skill`。
  - 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。
  - 同批候选 `SkillOptionList.bin`（27×21）、`Jobskill.bin`（13×14）、`SkillAreaList.bin`、`DealCashItem_N.bin`、
    `TitanPartsKind.bin`、`TitanUpgradeInfo.bin`、`GuildLevel.bin` 等仍未接入。
