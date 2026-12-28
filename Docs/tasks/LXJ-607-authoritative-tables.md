# 任务卡：LXJ-607（data_tables）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`data_tables`；基线提交：`e760aa3`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 新节与 `Docs/reports/LXJ-607-authoritative-tables.md`。

## 唯一目标

把固定 CN2025 官方客户端的权威数据表落成可复现管线，并把首张玩法表（`characterExpPoint.bin` → 升级经验）接进游戏：`Tools/authoritative_tables.py` 解码 `client/Resource/**/*.bin` 产出库存/清单与 `Assets/Data/LevelExp.csv`，导入官方 `UDataTable` `/Game/Data/DT_LevelExp`；`ULXJProgressComponent` 的升级所需经验改为读表，自造线性曲线（`50 + 50*Level`）从运行时代码与测试中全部删除。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节
- `Source/LingXuJie/LXJProgressComponent.h` / `.cpp`、`Source/LingXuJie/Private/Tests/LXJProgressTests.cpp`
- `Source/LingXuJie/LXJSoundTable.h`、`LXJCharMakeTable.h`（UDataTable + FTableRowBase 先例）
- `Tools/build_charmake_table.py`、`Tools/build_audio_event_tables.py`、`Tools/uepy.sh`
- 研究区 `C:\Users\tk\Desktop\moxiang-study`（只读）：`Tools/mhfile_codec.py`、`client/Resource/characterExpPoint.bin`

## 允许修改

- 新增 `Tools/authoritative_tables.py`、`Source/LingXuJie/LXJLevelExpTable.h`
- `Source/LingXuJie/LXJProgressComponent.h` / `.cpp`、`Source/LingXuJie/Private/Tests/LXJProgressTests.cpp`
- 新增 `Assets/Data/authoritative_inventory.json`、`Assets/Data/LevelExp.csv`、`Assets/Data/authoritative_manifest.json`
- 新增 `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-607-authoritative-tables.md`、本卡
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不保留 `50 + 50*Level` 或任何自造数值作为回退；表/行缺失时只记错误日志与返回 0，不造数值（且不得让升级循环死循环）。
- 不在 CMHFile 解码里猜未知密钥：版本基 `15042016` 永远 `blocked`。
- 不改 `LevelCap = 60` 玩法上限与任何玩法规则；不扩大任务到 Item/Monster/Skill 字段语义（只在库存/资料表登记状态与盲区）。
- 不改研究区文件；不擅自动 Content 之外的二进制资产；不手动改编辑器/内容浏览器布局；不用 `Tools/RunGame.ps1` 做日常验证。

## 执行步骤

1. `Docs/workflow/current.json` 置 `in_progress` + 本卡指针；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
2. 写 `Tools/authoritative_tables.py`：CMHFile 五版本基解码（simple / AES 标准键 / AES 零键×2 / 15042016 blocked），扫描 `client/Resource/**/*.bin` 生成库存；由 `characterExpPoint.bin` 生成 `Assets/Data/LevelExp.csv`（`Name,Level,ExpRequired`，100 行=客户端原值）与 manifest；`--check` 重算逐文件比对；编辑器内模式导入 `/Game/Data/DT_LevelExp`。
3. 新增 `LXJLevelExpTable.h`（`FLXJLevelExpRow : public FTableRowBase`，`int32 Level`、`int64 ExpRequired`）；`ULXJProgressComponent` 新增 `ExperienceRequiredForLevelExact(int32)` 读表（clamp 1..LevelCap，按行名=十进制等级查行），`Experience` 改 `double` 精确累加，既有 `float` 显示/蓝图接口保持不变；删除旧 `50 + 50*Level`。
4. 更新 `LXJProgressTests.cpp` 到权威数值（L1=12、L2=33、L3=80、L4=147、L5=236、L59=30564588、L60=36618471；到 60 级累计需 181,048,074），新增 DataTable 资产测试（`/Game/Data/DT_LevelExp` 100 行、行 1=12、行 100=5089088105、Level 字段=行名）。
5. 合法关闭编辑器（`py Tools/editor_restart.py --action close --reason "...class layout: new FLXJLevelExpRow USTRUCT..."`）→ `bash Tools/build_all.sh --skip-level` → 重启编辑器（`EditorGuard.ps1 -Action restart` + `powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1`）→ `bash Tools/uepy.sh Tools/authoritative_tables.py` 导入表 → `bash Tools/run_tests.sh` → `py Tools/authoritative_tables.py --check`。
6. 写 `Docs/AUTHORITATIVE-TABLES.md`（110 文件 / 75 解码 / 35 blocked 清单、各表证据状态、精度与盲区）、报告、NEXT-SESSION 新节；`log_scan.sh`、`preflight.py`、`audit_tooling.sh`、`audit_data.py`、工作提交；卡改 `done` 后 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 提交指针。

## 验收命令与期望

```bash
py Tools/authoritative_tables.py --check
# inventory: 110 file(s) decoded=75 blocked=35 (by base 15042016=35, 20040308=42, 20150413=12, 20230131=21)
# LevelExp : 100 rows, Level 1..100, ExpRequired 12..5089088105
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100

bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100

bash Tools/run_tests.sh
# completed=25 failed=0 / ALL TESTS PASSED

py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`client/Resource/**/*.bin` 110 个文件的容器解码状态（校验和通过才记 decoded）；`characterExpPoint.bin` 100 行与 CSV/资产逐值一致；进度组件单测按权威值驱动升级/上限/属性奖励；表资产 100 行原始字段。
- 盲区：容器解码只证明字节级可读，**不证明**各表列语义（ItemList/MonsterList/SkillList 的字段含义仍是待证假设，只在资料表登记不接入玩法）；`float` 显示接口（HUD 文本/百分比）对 >2^24 的值仍按 float 显示精度截断（内部 `double` 累加与判定是精确整数）；内存中表缺失时游戏无经验曲线（有意不设自造回退）；未做 Shipping 打包验证。

## 止损

同一问题两轮没有新证据就停；不猜密钥、不改玩法数值、不改 `LevelCap`、不删测试掩盖失败。表缺失不造数值。

## 交接

- 工作提交完成后：写 `Docs/NEXT-SESSION.md` 新节 → 本卡结果（≤5 行）→ 卡状态改 `done` → `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写指针并提交。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（skill doc `matches`）。

## 结果（≤5 行）

- 新增 `Tools/authoritative_tables.py`：110 文件 → decoded 75 / blocked 35（15042016 未知密钥不猜）；`characterExpPoint.bin` → `Assets/Data/LevelExp.csv` + `/Game/Data/DT_LevelExp`（100 行）。
- `ULXJProgressComponent` 升级经验改为读表（`Experience` 改 `double`，`ExperienceRequiredForLevelExact` 精确 int64），`50 + 50*Level` 自造曲线从运行时代码/测试删除；玩法上限仍 60。
- 验收：`authoritative_tables.py --check` PASS、`AUTHORITATIVE_TABLE_IMPORT: PASS rows=100`、`build_all.sh --skip-level` Succeeded、`run_tests.sh` completed=25 failed=0。
- 偏差与风险：35 张 blocked 未解；ItemList/MonsterList/SkillList 等列语义未证仅登记库存；ModList_M/W 实有 855 条目（旧常量 954）只登记不改；未重烤 Shipping。
- 完整证据：`Docs/NEXT-SESSION.md` 第 649 节 / `Docs/reports/LXJ-607-authoritative-tables.md` / `Docs/AUTHORITATIVE-TABLES.md`
