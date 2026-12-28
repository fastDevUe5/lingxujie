# LXJ-641 报告：AutoHuntingInfo.bin → DT_AutoHuntingInfo（第三十五张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\AutoHuntingInfo.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20230131`，`aes-256-ecb-zero-key`；源 **862 B** sha256 `774d580492fc5a640aec862d0402a2bef1f20a9ab2185e82687f843645a0d7b5` → 解码 **844 B** sha256 `416c1871094e35ddd2d186d5ae0bd55acca486c3f1256bc698488f4729990af0`。
- 字符：严格 CP949（`cp949` 解码成功且重编码逐字节相等；`utf-8` 解码失败）。
- 行：23 行（2 条 `//` 注释表头 + 3 条 `//#BUFF_SKILL` 被注释行 + 18 数据行）× tab 分隔；CRLF × 22、无尾换行；行 token 直方图 `{5: 20, 7: 3}`。
- 复现探针：`Saved/AgentScratch/lxj641_probe.py`（容器/解码/逐行 dump）、`lxj641_probe2.py`、`lxj641_probe3.py`、`lxj641_analyze.py`（直方图、交叉验证）、`lxj641_scan.py`（对照表）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 列：`Name,Kind,SkillIdx,JinSkillIdx,SelfTarget,DisplayName`（6 列，含行名列 `Name`）；`Name` = `Kind + '_' + SkillIdx`。

- `Kind`：源列 0 directive 去掉前导 `#`；`#HEALING_SKILL` 1 行、`#BUFF_SKILL` 17 行。
- `SkillIdx`：18 个无符号十进制；17 distinct（`900` 在 `HEALING_SKILL_900` 与 `BUFF_SKILL_900` 各出现一次）；18/18 命中 `SkillList.bin`。
- `JinSkillIdx`：18 个无符号十进制；非零 10 行（10/10 命中 `SkillList.bin`），为零 8 行；`SkillIdx` 为零 `JinSkillIdx` 的集合 = `(118, 218, 318, 418, 518, 618, 1202, 1203)`。
- `SelfTarget`：`#BUFF_SKILL` 行 0:5 / 1:12；唯一 `#HEALING_SKILL` 行（第 2 行）只有 4 个非空 token、无 SelfTarget 格，落表 `-1`（缺席哨兵）。
- `DisplayName`：韩文 CP949，长度 3:4 / 4:7 / 5:4 / 6:3，17 distinct（`태청진기` 出现两次）；与 `SkillList.bin` 名称 18/18 不同。
- 5 个锚点行（实测，全字段）：`HEALING_SKILL_900`、`BUFF_SKILL_900`、`BUFF_SKILL_1100`、`BUFF_SKILL_118`、`BUFF_SKILL_1203`。
- 被注释行（`//#BUFF_SKILL`，7 token）：`1113`（不在 SkillList）、`1200`/`1201`（在 SkillList）—— 只进 schema `commented_out_rows`，不落表。

## 3. 交叉引用与候选（measured）

- `client` + `.scratch/lunaref_utf8`（5147 文件、2,525,423,033 B，内容 ≤ 8 MiB）扫描 `AutoHuntingInfo` / `HEALING_SKILL` / `BUFF_SKILL` / `autoHunting` **0 命中**；无消费方证据。
- 对照 `SkillList.bin`（1907 ids）：`SkillIdx` 18/18、`JinSkillIdx` 非零 10/10 命中。
- 同批未接候选：`TowerOfHonorInfo.bin`、`ItemMixList.bin`、`TitanMixList.bin`、`FlagNpcInfo.bin`、`TitanBreakList.bin` 等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_AutoHuntingInfo`（官方 `UDataTable`，18 行，`Content/Data/DT_AutoHuntingInfo.uasset`）。
- 行类型：`FLXJAutoHuntingInfoRow : public FTableRowBase`（`Source/LingXuJie/LXJAutoHuntingInfoTable.h`）：`Kind`(FString)、`SkillIdx`(int32)、`JinSkillIdx`(int32)、`SelfTarget`(int32)、`DisplayName`(FString)；`Name` 为行名。
- 运行时：`LXJAutoHuntingInfos`（`Source/LingXuJie/LXJAutoHuntingInfo.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_AutoHuntingInfo.DT_AutoHuntingInfo`，缺表报一次错误并返回空；`All()` 返回 18 条，顺序 = HEALING 行在前、BUFF 行按 `SkillIdx` 升序（`900` 之后按 `118, 218, 318, ...` 即先 HEALING_900，同 SkillIdx 的 BUFF_900 紧随）；`FindByRowName(const FString&)` 大小写敏感（`ESearchCase::CaseSensitive`，记 L176）。**未改任何玩法**。
- 测试：`LingXuJie.AutoHuntingInfo.Table`（18 行 + 行名 Kind_SkillIdx + 5 锚点行全字段 + Kind 1/17 + SelfTarget 直方图 + JinSkillIdx 零/非零计数 + SkillIdx 900 两行 + 17 distinct + DisplayName 17 distinct + 被注释行不在表）、`LingXuJie.AutoHuntingInfo.Reader`（`All()` 18 条顺序 + `FindByRowName` 命中 + 小写名返回 null）。
- 冻结产物：`Assets/Data/AutoHuntingInfo.csv` 961 B sha256 `96f3816578f9e954b1d2a026ef4b935d8056734267cafced90f09f1aa05cc8da`；`Assets/Data/auto_hunting_info_schema.json` 7184 B sha256 `092fbdf20d94ae9f83de2fd03b2dd1b8f3145a2f22365db71a9f0538a19c3911`；`Assets/Data/authoritative_manifest.json` 63880 B sha256 `bce9dc7a244d26a4c174bbcf3ae950accdb1d545d59d90a2edcdb2938bac74c5`（`auto_hunting_info` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# AutoHuntingInfo : 18 rows, 1 HEALING_SKILL + 17 BUFF_SKILL, SkillIdx 17 distinct (dup 900), SkillIdx in SkillList 18/18, JinSkillIdx nonzero 10/10 in SkillList, SelfTarget 0:5/1:12, DisplayName 17 distinct, commented-out rows 3
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... titan_list_rows=20 auto_hunting_info_rows=18
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_AutoHuntingInfo rows=18
bash Tools/run_tests.sh
# completed=93 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：工具常量名首版误写 `AUTO_HUNTING_INFO_*`（与其它表 `AUTO_HUNTING_*` 命名不一致，且 `kind_counts` 用 list 比较），已用 `apply_patch` 统一为 `AUTO_HUNTING_CSV` / `AUTO_HUNTING_SCHEMA_PATH` / `AUTO_HUNTING_TABLE_PATH` 并把 `kind_counts` 校验改为 dict 比较后重算 schema/manifest。
- 构建链里的 close 理由写成了 `new FLXJTitanListRow placeholder USTRUCT for DT_AutoHuntingInfo`（类名笔误，实际提交的 USTRUCT 是 `FLXJAutoHuntingInfoRow`；不影响构建与导入，记录在案）。
- 盲区：
  - 没有消费方证据（5147 文件 / 2,525,423,033 B 扫描 0 命中）；5 列语义、单位全部 `not_interpreted`。
  - 2 条注释表头、3 条被注释行只逐字节记录、不落表；`SkillIdx` 900 重复分别对应 HEALING 与 BUFF 两种 Kind。
  - `SelfTarget=-1` 是 HEALING 行缺列的落表表示，未证运行期含义。
  - 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。

## 7. 最终验证（measured）

- `py Tools/authoritative_tables.py --check` → exit 0，`AutoHuntingInfo : 18 rows, 1 HEALING_SKILL + 17 BUFF_SKILL, SkillIdx 17 distinct (dup 900), SkillIdx in SkillList 18/18, JinSkillIdx nonzero 10/10 in SkillList, SelfTarget 0:5/1:12, DisplayName 17 distinct, commented-out rows 3`，`auto_hunting_info_rows=18`（输出存 `Saved/AgentScratch/lxj641_check_final.txt`）。
- 关闭编辑器（`py Tools/editor_restart.py --action close --reason "..."`，05:30 实测）→ `bash Tools/build_all.sh --skip-level` 05:30:52 `Result: Succeeded` exit 0 → `EditorGuard.ps1 -Action restart` 05:31:12 `MCP listening` → `Tools\SetupLayout.ps1`（三窗布局应用）。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 写盘产物 + `AUTHORITATIVE_TABLES: PASS ... auto_hunting_info_rows=18` + 35 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`，最后一条 `table=/Game/Data/DT_AutoHuntingInfo rows=18`。
- `Content/Data/DT_AutoHuntingInfo.uasset` 5700 B sha256 `18215c69753b288b7c089ae2cd863f5a41d6c6659d7fa4f609039b510b725983`（05:31:59，Content 不入 git）。
- `bash Tools/run_tests.sh` → `completed=93 failed=0` / `ALL TESTS PASSED`；`LingXuJie.AutoHuntingInfo.Table` 与 `LingXuJie.AutoHuntingInfo.Reader` 均 `Result={Success}`。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 门禁：`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → ledger sha256 `1b03013cd66770fcdb8ee59b224b53333be8d52c7bb2312ab760c87769a6297b` + `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `lessons: 177 (enforced=57, documented=120, debt=0) RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
