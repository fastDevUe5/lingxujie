# LXJ-645 报告：FlagNpcInfo.bin → DT_FlagNpcInfo（第三十九张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\FlagNpcInfo.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20040308`，simple 解码；源 **80 B** sha256 `a3fdb4dbeca6fcbe63668fa6af3d0bd1cc89cb456071f2f3fbae26738454ce7c` → 解码 **66 B** sha256 `9d0cf1ecaa73b7026fdd23c53dcac725c6ada2b8b4d6d4bac6eac6a6c74dcdc1`。
- 字符：严格 UTF-8（解码成功且重编码逐字节相等）。
- 行：17 行，CRLF × 16、无尾换行，无表头/注释：2 个 `#` 区块，每区块 7 个单整数行，区块间 1 个空行。
- 原文（CRLF）：`#GTDAY_FLG\r\n3\r\n1\r\n1\r\n1\r\n2\r\n0\r\n0\r\n\r\n#SGDAY_FLG\r\n3\r\n1\r\n1\r\n2\r\n2\r\n2\r\n3`。
- 复现探针：`Saved/AgentScratch/lxj645_probe.py/.txt`、`lxj645_xref.txt`（容器/解码/结构/xref）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 表头 10 列（第 1 列 `Name` 为行名）：
`Name,Key,Value1,Value2,Value3,Value4,Value5,Value6,Value7`。

- 行名 = 区块名去 `#`：`GTDAY_FLG`、`SGDAY_FLG`（Key 同值）。
- 区块 `#GTDAY_FLG` → `(3, 1, 1, 1, 2, 0, 0)`；区块 `#SGDAY_FLG` → `(3, 1, 1, 2, 2, 2, 3)`。
- 锚点行（全字段，实测，见 schema `anchor_rows`）：`GTDAY_FLG`、`SGDAY_FLG`。
- `not_interpreted`：Key 语义、Value1..Value7 语义、首值两区块同为 3 是否显著、无消费方。

## 3. 交叉引用与候选（measured）

- 扫描 client + `.scratch/lunaref_utf8` 共 5139 文件 / 628370016 B，搜 `FlagNpcInfo` / `FlagNpc` / `flagnpc` / `GTDAY_FLG` / `SGDAY_FLG` / `GTDAY` / `SGDAY` / `DAY_FLG` 均 **0 命中**（无消费方）。
- 同批未接候选：`TitanBreakList.bin`、`ModList_M.bin` / `ModList_W.bin` 等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_FlagNpcInfo`（官方 `UDataTable`，2 行，`Content/Data/DT_FlagNpcInfo.uasset` 2912 B sha256 `9f353505e34734a4fbf2b60e543f434404a672730723932cdf2b0940e7531733`，不入 git）。
- 行类型：`FLXJFlagNpcInfoRow : public FTableRowBase`（`Source/LingXuJie/LXJFlagNpcInfoTable.h`）；字段 `FString Key` + `int32 Value1..Value7`；行名 `GTDAY_FLG`/`SGDAY_FLG`。
- 运行时：`LXJFlagNpcInfos`（`Source/LingXuJie/LXJFlagNpcInfo.h/.cpp`）弱缓存懒加载 `DT_FlagNpcInfo`，缺表报一次错误并返回空；`All()` 按源区块顺序返回 2 条；`FindByKey(const FString&)` 大小写敏感查找。**未改任何玩法**。
- 测试：`LingXuJie.FlagNpcInfo.Table`（2 行、行名 == Key、2 锚点行全字段、Value 0..3、`#GTDAY_FLG`/`X` 不存在），`LingXuJie.FlagNpcInfo.Reader`（`All()` 2 条按源序、`FindByKey` 全命中、2 锚点字段、`#GTDAY_FLG`/`gtday_flg`/空串为 nullptr）。
- 冻结产物：`Assets/Data/FlagNpcInfo.csv` 126 B sha256 `d27a6aa696db1cb3d1875aefcff7fb2e77779c1274fb2ab678c5395befac74ab`；`Assets/Data/flag_npc_info_schema.json` 4711 B sha256 `1fa4e50966e254f379e813425747d186e3ddef2b1cbc1e0f9caf3bdf41f40e18`；`Assets/Data/authoritative_manifest.json` 73627 B sha256 `d81808b465ee2464b1c7c9252bbd20f98b01e18df916b55d77c673cb13b30219`（`flag_npc_info` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# FlagNpcInfo : 2 rows, Key GTDAY_FLG/SGDAY_FLG, Value1..7 GTDAY_FLG=3,1,1,1,2,0,0;SGDAY_FLG=3,1,1,2,2,2,3
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... item_mix_list_rows=65312 flag_npc_info_rows=2
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_FlagNpcInfo rows=2
bash Tools/run_tests.sh
# completed=101 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 无偏差：工具 `--check`、39/39 导入、101/101 测试、log_scan RESULT: 0 全部一次通过。
- 盲区：
  - 无消费方证据（5139 文件 / 628,370,016 B 扫描 0 命中）；`GTDAY_FLG`/`SGDAY_FLG` 与 `Value1..Value7` 的语义、单位、运行期机制全部 `not_interpreted`；未接玩法/UI。
  - 未重烤 Shipping、未跑 PIE（无视觉改动）。
  - 编辑器重启：本次 close 计入 08:30 的类布局重建窗口（限流 3 次/60 分钟，已用 3 次，下一次需等 60 分钟窗口滚动）。
