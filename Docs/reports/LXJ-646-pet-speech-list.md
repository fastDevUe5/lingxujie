# LXJ-646 报告：PetSpeechList.bin → DT_PetSpeechList（第四十张权威表）

## 1. 源与解码（measured）

- 源文件：`C:\Users\tk\Desktop\moxiang-study\client\Resource\Client\PetSpeechList.bin`（只读，固定 CN2025 客户端）。
- 容器：CMHFile version base `20150413`，`aes-256-ecb-zero-key`；源 **14846 B** sha256 `a7d488ea590d99c00aeb4b9d2bbaa7070b1a3d38ce6bcfe64dfcbdf9ea0bf1b8` → 解码 **14826 B** sha256 `0857bf1e2d4d9c4d1a9b4430fc55ffb8c568394d9e3b7ebc6de3ff5f6009075e`。
- 字符：严格 GBK（解码成功且重编码逐字节相等；UTF-8 解码 FAIL，CP949 解码 FAIL）。
- 行：689 行，CRLF × 688、无尾换行，无表头/注释/空行；每行 2 个 tab token，token 1 全部以双引号包裹（0 个内嵌双引号、15 行含英文逗号、无首尾空格、无空文本）。
- 复现探针：`Saved/AgentScratch/lxj646_probe.py/.txt`、`lxj646_probe2.py/.txt`、`lxj646_probe3.py/.txt`（容器/解码/结构/统计/xref）。

## 2. 字段（字面值，语义 `not_interpreted`）

CSV 表头 3 列（第 1 列 `Name` 为行名）：
`Name,SpeechId,SpeechText`。

- 行名 = `SpeechId` 的规范十进制字符串（`SPEECH_ID` 1..762 共 689 个互异值、严格升序；缺 73 个 id，分布在 7 段缺口：506-520、526-540、546-550、556-560、571-585、588-590、596-610）。
- `SpeechText` = token 1 双引号内的原文（**660 个互异值**，长度 2..20，15 行含英文逗号，17 个文本重复出现、最多 5 次）。
- 锚点行（全字段，实测，见 schema `anchor_rows`）：1、2、3、43、301、501、761、762。抽样：`1 → 吱吱~`、`43 → 呀, 好饿喔..／＿＼!`、`761 → 没有你~我会很孤独的!`、`762 → 竟如此的弱，快些起来啦!`。
- `not_interpreted`：`SpeechId`/`SpeechText` 的运行时语义、消费者、是否宠物台词/宠物系统，全部未证。

## 3. 交叉引用与候选（measured）

- 扫描 client + `.scratch/lunaref_utf8` 共 5139 文件 / 628370016 B，搜 `PetSpeechList` / `PetSpeech` / `petspeech` / `PetSpeeches` / `PetSpeechList.bin` 均 **0 命中**（无消费方）。
- 已有交叉证据：无。同批未接候选：`TitanBreakList.bin`（1 行）、`ModList_M.bin` / `ModList_W.bin`（857 行、855 个 `.mod` 条目）等。

## 4. 官方资产与 C++

- 资产：`/Game/Data/DT_PetSpeechList`（官方 `UDataTable`，689 行，`Content/Data/DT_PetSpeechList.uasset` 73546 B sha256 `ed1bc6ac4dee88b451a43d1e3e757779fc61b533ea60f0a2c2e56dbe7f6ca87e`，不入 git）。
- 行类型：`FLXJPetSpeechListRow : public FTableRowBase`（`Source/LingXuJie/LXJPetSpeechListTable.h`）；字段 `int32 SpeechId` + `FString SpeechText`；行名 = 十进制 `SpeechId`。
- 运行时：`LXJPetSpeechLists`（`Source/LingXuJie/LXJPetSpeechList.h/.cpp`）弱缓存懒加载 `DT_PetSpeechList`，缺表报一次错误并返回空；`All()` 按 `SpeechId` 升序返回 689 条；`FindBySpeechId(int32)` 精确查找。**未改任何玩法**。
- 测试：`LingXuJie.PetSpeechList.Table`（689 行、8 锚点全字段、行名 == 十进制 SpeechId、ids 689 互异 1..762、文本 660 互异/长度 2..20/15 行含逗号/17 重复 max 5、73 缺口与 7 段缺口端点/邻接存在、非数字行名不存在）与 `LingXuJie.PetSpeechList.Reader`（首尾行、严格升序、`FindBySpeechId` 全命中、锚点 43/761、缺口 506/540/600/0/763 返回 nullptr）。
- 冻结产物：`Assets/Data/PetSpeechList.csv` 19496 B sha256 `e658017c322ad3b7fa030aaeb0c073a1c0ab90125757420c4151595e501b28c4`；`Assets/Data/pet_speech_list_schema.json` 5031 B sha256 `20bb257304892bc7832cb568ace2b6f93c72d78ba76e86a9ea2a3beedfcfb6f2`；`Assets/Data/authoritative_manifest.json` 75242 B sha256 `2c2421c38196b468ea3392168b9003787a8d33817b4dfb19e387af26eeeb2279`（`pet_speech_list` 段）。

## 5. 验收（复现命令 + 期望）

```bash
py Tools/authoritative_tables.py --check
# PetSpeechList : 689 rows, SpeechId 1..762 distinct 689 missing 73, texts 660 distinct, length 2..20, 15 with comma, 17 duplicated texts (max 5)
# AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 ... flag_npc_info_rows=2 pet_speech_list_rows=689
bash Tools/uepy.sh Tools/authoritative_tables.py
# AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PetSpeechList rows=689
bash Tools/run_tests.sh
# completed=103 failed=0 / ALL TESTS PASSED
py Tools/preflight.py
# PREFLIGHT: ready
```

## 6. 偏差与盲区

- 无偏差：工具 `--check`、40/40 导入、103/103 测试、log_scan RESULT: 0 全部通过。
- 盲区：
  - 无消费方证据（5139 文件 / 628,370,016 B 扫描 0 命中）；`SpeechId`/`SpeechText` 的语义、单位、运行期机制全部 `not_interpreted`；未接玩法/UI。
  - 未重烤 Shipping、未跑 PIE（无视觉改动）。
  - 编辑器重启：本次 close（09:03）为类布局重建（新 USTRUCT `FLXJPetSpeechListRow`）；09:04 MCP 就绪。60 分钟窗口内最近 3 次 close：08:18、08:30、09:03。
