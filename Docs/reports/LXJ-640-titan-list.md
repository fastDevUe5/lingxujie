# LXJ-640 报告：TitanList.bin → DT_TitanList（第三十四张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\TitanList.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20040308`，`simple` 解码；源 **6223 B** sha256 `19caa99c0a04b4aab0ff09608ef0874d6838f56aa279d1dd7917ac988745c640` → 解码 **6209 B** sha256 `91f5bc066695eef63f6c4a18aaf0b138865a1df8ec7ee789a83bf9d50c66536a`。
- 字符：严格 CP949（`cp949` 解码成功且重编码逐字节相等）。
- 行：21 行 = 头行 `20` + 20 个数据行，每行 97 个 tab 分隔 token；CRLF × 20、无尾换行。
- 复现探针：`Saved/AgentScratch/lxj640_probe.py`（容器/解码）、`lxj640_probe2.py`（逐列形态）、`lxj640_analyze.py`（三块直方图、块间关系）、`lxj640_xref.py`（消费方/模型文件扫描）。

## 2. 全 94 列（字面值，语义 `not_interpreted`）

CSV 列：`Name,EntryId,DisplayName,ChxName,ModName,Value1..Value90`（95 列，含行名列 `Name`）；`Name` = 十进制 `EntryId`。

- `EntryId`（源列 0）：1..20，20 个连续升序互异值。
- `DisplayName`（源列 1）：韩文 20 个互异值（2..6 字）。
- `ChxName`（源列 2）：`titan_b.chx` 20/20；`ModName`（源列 3）：`t_bone_h01_lod2.mod` 20/20。
- 源列 4/35/66 为字面 `#` 分隔符 20/20，不落字段。
- `Value1..Value90`（源列 5..34 / 36..65 / 67..96）：三个 30 列整数块。全体最大值 **3420000**；块 1 在 `EntryId` 4/8/12/16/20 全零（5 行）；块 1 ≤ 块 2 位置 0..27 全 20/20、位置 28 5/20、位置 29 17/20；块 2 ≤ 块 3 位置 0..27 全 20/20、位置 28 0/20、位置 29 5/20；块 2 == 块 3 相等单元 471/600，前 6 位 120/120。
- 5 个锚点行（实测，94 字段全值）：`EntryId` 1 / 2 / 4 / 13 / 20（详见 `.csv` 与测试）。
- 头行 `20` 已校验收敛（等于数据行数），不落表。

## 3. 交叉引用与候选（measured）

- `client` + `.scratch/lunaref_utf8`（5139 文件、628370016 B）扫描 `TitanList` / `titan_b.chx` / `t_bone_h01_lod2.mod` **0 命中**；无消费方证据。
- 磁盘：`moxiang-study\extracted\Titan\titan_b.chx`（30370 B）与 `t_bone_h01_lod2.mod`（3148 B）精确大小写存在 2/2。
- 同批未接候选：`TitanMixList.bin`、`TitanBreakList.bin`、`TowerOfHonorInfo.bin`、`ItemMixList.bin` 等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_TitanList`（官方 `UDataTable`，20 行）。
- 行类型：`FLXJTitanListRow : public FTableRowBase`（`Source/LingXuJie/LXJTitanListTable.h`）：94 个 UPROPERTY —— `EntryId`、`DisplayName`、`ChxName`、`ModName`、`Value1..Value90`；`Name` 为行名（十进制 `EntryId`）。
- 运行时：`LXJTitanLists`（`Source/LingXuJie/LXJTitanList.h/.cpp`）弱缓存懒加载 `/Game/Data/DT_TitanList.DT_TitanList`，缺表报一次错误并返回空；`All()` 返回 20 条按 `EntryId` 升序，`FindByEntryId(int32)` 精确查。**未改任何玩法**。
- 测试：`LingXuJie.TitanList.Table`（20 行 + 行名 = 十进制 EntryId + 5 锚点行 × 94 字段 + ChxName/ModName 恒值 + MaxValue 3420000 + 块 1 全零行集合 + 块 2==块 3 相等单元 471 且前 6 位 120 + 越界行名 0/21）、`LingXuJie.TitanList.Reader`（`All()` 20 条升序 + `FindByEntryId` 命中 13/20 + 未命中 0/21/-1）。
- 冻结产物：`Assets/Data/TitanList.csv` 6931 B sha256 `eee34c0264546e228d847851a002fa5444bb96a9e4f4ee2beb4c53dc40d8ed48`；`Assets/Data/titan_list_schema.json` 36450 B sha256 `86b9d824d176d400313fd950e536415b46f1296858399d121b5633f59cdf3cdd`；`Assets/Data/authoritative_manifest.json` 61811 B sha256 `c55929fbd47d784fe6a417cfb84b62a5472c226f6d4fbb0c34d5d799be995b19`（`titan_list` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# TitanList : 20 rows, EntryId 1..20, 20 names, chx titan_b.chx, mod t_bone_h01_lod2.mod, Value 3x30, max 3420000, block1 all-zero rows 4,8,12,16,20, block2==block3 lead 1/1/1/1/1/1, block2==block3 equal cells 471/600, model files 2/2 (exact case 2/2)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... tactic_start_info_rows=17 titan_list_rows=20
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_TitanList rows=20
bash Tools/run_tests.sh
# completed=91 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 偏差：`TITAN_LIST_FIELDS` 里 Value 列的源列号首版写错（写成分隔符列），已用 `apply_patch` 修正为源列 5..34 / 36..65 / 67..96 并重算 schema。
- 盲区：
  - 没有消费方证据（5139 文件 / 628370016 B 扫描 0 命中）；94 列语义、单位全部 `not_interpreted`。
  - 三个 30 列整数块、块 1 全零行、块 2==块 3 前 6 位关系只是字面关系，未证。
  - 两个模型文件仅验证 `extracted/Titan` 下精确大小写存在与字节大小（2/2），未证明被谁加载。
  - 原文件头行 `20` 已校验收敛、不落表。
  - 未做 Shipping 打包验证、未跑 PIE 截图（本卡无视觉改动）。

## 7. 最终验证（measured）

- `py Tools/authoritative_tables.py --check` → exit 0，`TitanList : 20 rows, EntryId 1..20, 20 names, chx titan_b.chx, mod t_bone_h01_lod2.mod, Value 3x30, max 3420000, block1 all-zero rows 4,8,12,16,20, block2==block3 lead 1/1/1/1/1/1, block2==block3 equal cells 471/600, model files 2/2 (exact case 2/2)`，`titan_list_rows=20`。
- 关闭编辑器（`editor_restart.py --action close`，理由 "LXJ-640 class layout: new FLXJTitanListRow USTRUCT for DT_TitanList"）→ `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart`（MCP listening）→ `Tools\SetupLayout.ps1`，全链见 `Saved/AgentScratch/lxj640_chain.log`。
- `bash Tools/uepy.sh Tools/authoritative_tables.py` → 写盘 67 个产物 + `AUTHORITATIVE_TABLES: PASS ... titan_list_rows=20` + 34 条 `AUTHORITATIVE_TABLE_IMPORT: PASS`，最后一条 `table=/Game/Data/DT_TitanList rows=20`。
- `Content/Data/DT_TitanList.uasset` 59577 B sha256 `c0d921e3a717a4a78bc1f96627671302ec502508ee71d0513fb52ec2474ed8f7`（Content 不入 git）。
- `bash Tools/run_tests.sh` → `completed=91 failed=0` / `ALL TESTS PASSED`；`LingXuJie.TitanList.Table` 与 `LingXuJie.TitanList.Reader` 均 `Result={Success}`；`tests.log` 中 `Assertion failed` / `Result={Fail` 计数 0。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`。
- 门禁：`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → `110/110` 产物 sha256 匹配 + `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/retro.py check` → `lessons: 177 (enforced=57, documented=120, debt=0) RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
