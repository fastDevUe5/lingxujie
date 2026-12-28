# LXJ-609 报告：MonsterList.bin → /Game/Data/DT_Monster（659 行）

> 任务卡：`Docs/tasks/LXJ-609-monster-table.md`（owner lead，L2，scope `data_tables`）。
> 结论：固定 CN2025 客户端 `client/Resource/MonsterList.bin` 已按官方 `UDataTable` 管线接入为 `/Game/Data/DT_Monster`（659 行，8 个有证据的列），C++ 读表 `LXJMonsters` 与 `ALXJMonster::MonsterId`/`GetMonsterDisplayName()` 已接上；原型玩法数值（HP/攻击/经验/掉落/生成点）与原型外观未改，`MonsterId` 默认 0（原型怪物不绑定客户端行）。`run_tests.sh` **29/29** 全绿。

## 1. 来源与容器

- 源：`C:\Users\tk\Desktop\moxiang-study\client\Resource\MonsterList.bin`（只读；研究区固定 CN2025 客户端）。
- 容器：CMHFile，version base `20230131`（AES-256-ECB 零密钥），解码后 199,067 字节；`decode_record(data, path)` 在 `Tools/authoritative_tables.py`（与研究区 `Tools/mhfile_codec.py` 同一套规则；crc1==crc2 + 滚动校验才记 decoded）。
- 文本：严格 GBK（UTF-8 不可解），659 行 × 79 列（`\t` 分隔，每行都是 79 列）；id 唯一 `1..836`（缺号意味着客户端本身不留连续 id）。
- sha256：源/解码 sha256 写进 `Assets/Data/monster_schema.json` 与 `Assets/Data/authoritative_manifest.json` 的 `monsters.provenance`（由工具每次重算比对，`--check` 不一致即 FAIL）。

## 2. 列证据（只有 8 列进 CSV / 资产；其余 71 列只进 schema 台账）

| 字段（CSV/FLXJMonsterRow） | 源列 | 证据等级 | 依据 / 实测 |
| --- | --- | --- | --- |
| `MonsterId` | col0 | measured | 主键，1..836，659 个；`_Client_LUNA_MHMap.cpp.txt:141` 的 `GAMERESRCMNGR->GetMonsterListInfo(13)` / `:161` 的 `GetMonsterListInfo(pPreLoadInfo->Kind[ePreLoad_Monster][i])` 以 `BASE_MONSTER_LIST*` 按 id 取行 |
| `DisplayName` | col1 | measured | GBK 名字原样；448 个不同（不同 id 可同名，如 黄虎/罗罗/橼猿/裴元霸/山魈）；无空名 |
| `ChxName` | col6 | proven | 反编译源码 `_Client_LUNA_MHMap.cpp.txt:163` 读 `pBMonInfo->ChxName` 用于预载；659 个全以 `.chx` 结尾，321 个不同 |
| `Skill1` | col44 | referential | 572 个非零值**全部**命中 `SkillList.bin`（1907 个 id，`1..16005`）；与 `Skill2` 在同 87 行为 0 |
| `Skill2` | col45 | referential | 572 个非零值全部命中 `SkillList.bin`；两列零行完全一致（工具断言，否则报错） |
| `HitEffect` | col27 | named | 自描述文件名 `M###_hit.beff`：650 行以 `.beff` 结尾，9 行为 `-1`（客户端无） |
| `Die2Effect` | col28 | named | `M###_die2.beff`，659 行全 `.beff` |
| `DieEffect` | col29 | named | `M###_die.beff`，659 行全 `.beff` |

- 效果文件名前缀不一定等于模型号：id 836 百毒蜘蛛（`L836.chx`）的效果是 `M222_hit.beff` / `M222_die2.beff` / `M222_die.beff`；id 500 后门（`L484.chx`）是 `M484_hit.beff` / `M484_die.beff` / `M484_die.beff`。工具只按原值搬运，不推导。
- **71 个未解释列**：col3（候选等级：107 个不同值 1..110；col11/12/15/16/18–23 在 51/107 个 col3 组内恒定，含 1..14 级全部——**只是统计规律，无源码证据**）、col11/12/15/16/18–23（候选按级基准值，都是推测）、其余列无证据。它们都不进 CSV、不接入玩法，只在 `monster_schema.json` 的 `column_ledger`（每列 distinct 数、col3 组内恒定组数、状态）与 `candidate_columns`（文字说明）登记。
- 原型数值（HP 240、攻击 18、经验 55、掉落、生成点）**未改**：MonsterList 的 HP/攻击/经验列未被证实，不能拿来替换。

## 3. 产出

- 工具：`Tools/authoritative_tables.py` 新增 `MONSTER_*` 常量、`load_monsters()`（严格 GBK + 659×79 + id 唯一 + `.chx`/`.beff`/`-1` 格式 + 技能引用命中 SkillList + 名/模型数 + 列台账）、`render_monster_csv`、`render_monster_schema`、`import_monster_table`；`render_manifest` 增加 `monsters` 段；`--check` 重算全部 7 个输出文件并比对；`status_line` 末段加 `monster_rows=659`。既有 LevelExp / ItemList 输出与行为不变。
- 数据：`Assets/Data/Monster.csv`（表头 `Name,MonsterId,DisplayName,ChxName,Skill1,Skill2,HitEffect,Die2Effect,DieEffect`，行名 = 十进制 id，660 行含表头，54224 字节）、`Assets/Data/monster_schema.json`（8 字段证据 + 79 列台账 + 技能引用统计 + 候选列说明 + 源/解码 sha256）、`Assets/Data/authoritative_manifest.json` 的 `monsters` 段。
- 资产：`Content/Data/DT_Monster.uasset`（214,829 字节，官方 `UDataTable`，行类型 `FLXJMonsterRow : public FTableRowBase`，见 `Source/LingXuJie/LXJMonsterTable.h`；不在 git，由 `bash Tools/uepy.sh Tools/authoritative_tables.py` 重建）。
- C++：新增 `Source/LingXuJie/LXJMonsterTable.h`、`LXJMonsters.h/.cpp`（`FLXJMonsterDef` + `LXJMonsters::All()` / `FindMonster(int32)`；weak cache 懒加载 `/Game/Data/DT_Monster.DT_Monster`，缺表只记一次 `LogTemp Error` 并返回空集/`nullptr`）；`Source/LingXuJie/LXJMonster.h` 增加 `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="LingXuJie|Monster") int32 MonsterId = 0;` 与 `FString GetMonsterDisplayName() const`（有行→客户端名，`MonsterId==0` 或表/行缺失→`MONSTER` 占位名）；`BeginPlay` 新增一行 `[LingXuJie] Monster <name> id=<id> name=<display>` 日志。
- 测试：新增 `Source/LingXuJie/Private/Tests/LXJMonsterCatalogTests.cpp` —— `LingXuJie.Monsters.Table`（DT_Monster 659 行 + 7 锚点行逐字段 8 列）、`LingXuJie.Monsters.Reader`（`All().Num()==659`、`FindMonster(1)`/`FindMonster(500)`、未知 id 返回 nullptr）、`LingXuJie.Monsters.DisplayName`（MonsterId 0→占位、1→小呆呆、99999→占位）。

## 4. 验收命令与实测输出（2026-12-28）

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# ItemList : 18075 rows, ItemId 8000..65334, Part3DType 0..9999
# MonsterList : 659 rows, MonsterId 1..836, ChxName 321 distinct, skills 572/572
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659

bash Tools/run_tests.sh
# completed=29 failed=0 log=/c/Users/tk/Desktop/lingxujie/Saved/Logs/tests.log
# [15:38:10] ALL TESTS PASSED
# 新增三条均 Success：LingXuJie.Monsters.DisplayName / .Reader / .Table

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
```

- 锚点行（`Assets/Data/Monster.csv` 实测）：`1,1,小呆呆,L001.chx,1300,1301,M001_hit.beff,M001_die2.beff,M001_die.beff`；`6,6,干尸,L006.chx,1310,1311,M006_hit.beff,M006_die2.beff,M006_die.beff`；`7,7,巨双,L007.chx,1312,1313,...`；`21,21,烛龙,L021.chx,1340,1341,...`；`100,100,剑僵,L100.chx,1498,1499,...`；`500,500,后门,L484.chx,0,0,M484_hit.beff,M484_die.beff,M484_die.beff`；`836,836,百毒蜘蛛,L836.chx,2862,2863,M222_hit.beff,M222_die2.beff,M222_die.beff`。
- 构建路径（类布局变化，走真实链接）：`py Tools/editor_restart.py --action close --reason "LXJ-609 class layout: new FLXJMonsterRow USTRUCT for DT_Monster"`（记录 15:35）→ `bash Tools/build_all.sh --skip-level` → `Result: Succeeded` / `module: 15:36:02` → `EditorGuard.ps1 -Action restart` + `SetupLayout.ps1` → `bash Tools/uepy.sh Tools/authoritative_tables.py`（三条 import PASS）→ `bash Tools/run_tests.sh`（29/0）。
- 第一次 `run_tests.sh`（导入 DT_Monster 之前，编辑器关闭）期望性失败：`completed=29 failed=3`（`LingXuJie.Monsters.*` 全部 Fail，因为 `/Game/Data/DT_Monster` 尚不存在）。导入后重跑 29/0；新 `tests.log` 中 `MonsterTable: ... is missing` 错误行 0 条。

## 5. 盲区与未做

- 71 列语义未证（候选等级 col3、候选属性 col11/12/15/16/18–23 只是统计规律）；不接入、不命名。
- 原型怪物（`ALXJSpiritBeast` / `ALXJEvilCultivator`）仍是原型数值与外观：未绑定 `MonsterId`（默认 0）、未渲染 `.chx` 模型、未接 `Skill1/Skill2` 对应技能或 `HitEffect/Die2Effect/DieEffect` 特效；`build_level.py` 与 `p0_world.json` 未改。
- `MonsterInfoInMap.bin`（14 行，CP949，地图→等级范围）未接入（下一张候选）。
- 未做 Shipping 打包/启动器验证（项目门禁：启动器前必须 `check_package_freshness.py` + 重烤，本轮未动 Content 关卡与打包）。
- 未做 PIE 截图验证：本卡没有视觉改动（只换了 `GetMonsterDisplayName()` 的可用数据来源，未改 HUD/Canvas 绘制）。
- 结论覆盖范围：容器解码 + 表内容（659×79 逐列断言）+ 8 列表资产逐值 + C++ 读表 + 名称来源；看不到：未解释列、`.chx`/`.beff` 文件本体是否存在与可用、客户端的实际数值公式（未逆到）。

## 6. 复现（从零）

```bash
py Tools/authoritative_tables.py                      # 写 Assets/Data/*.csv|json
py Tools/authoritative_tables.py --check              # 期望末行 AUTHORITATIVE_TABLES: PASS ... monster_rows=659
bash Tools/uepy.sh Tools/authoritative_tables.py      # 编辑器内导入三张 DT（需编辑器已开）
bash Tools/run_tests.sh                               # 期望 completed=29 failed=0
```
