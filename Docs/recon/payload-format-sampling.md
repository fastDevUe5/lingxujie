# 载荷格式只读采样（LXJ-670）

> 任务卡：[`Docs/tasks/LXJ-670-payload-format-sampling.md`](../tasks/LXJ-670-payload-format-sampling.md)
> 日期：2026-12-29；基线：`f65f9a62`（LXJ-669 指针提交）
> 范围：固定源客户端 7 个 PAK 的**载荷**，只读采样；不运行原程序、不批量提取、不写盘解包、不改研究区。

## 结论摘要

- **`.chx`：确认是脚本/配置文本。** 5 个样本全部为纯 ASCII、CRLF、以制表符分隔/缩进的行式清单，NUL=0；研究区 `parse_chx_chr` 全部解析成功（5/5，issues=0），声明/解析模型数、motions 声明/引用数一致。样本内容是 `*MOD_FILE_NUM` / `*MOD_FILE_NAME` / `*MOTION_NUM` 指令和 `.MOD`→`.ANM` 动作文件名列表；本组 5 个样本均未出现材料段。未测试运行时加载/引用闭合。
- **`.tga`：6/6 通过现有 TGA 头解析与尺寸/位深一致性校验。** 6 个样本都是 `image_type=2`、24 位 BGR24、`pixel_offset=18`、`id_length=0`、`cmap_type=0`、`descriptor=0`、`x/y_origin=0`，像素字节数严格等于 `width×height×3`，尾部均为 26 字节 `TRUEVISION-XFILE` footer；与既有 image census 的容器解析结果、payload size、sha256 全部一致（`diffs=[]`）。
- **`.mod` / `.anm`：各 3 个样本，只记录首 128 字节 hex、u32 观察和待验证假设，不作格式/语义结论。** `.mod` 3 个头均恰好 128 字节可读，`.anm` 3 个头同样；完整 hexdump 见下。结构假设一律标为未验证，不作为已确认格式。
- **只读性**：`PAYLOAD_FILES_WRITTEN: 0`；脚本只写 2 个 scratch 元数据文件（结果 JSON 与表格 MD）；没有把任何载荷另存为文件。全量读取的 11 条载荷（5 `.chx` + 6 `.tga`）sha256 与台账一致；6 条 `.mod/.anm` 只读前 128 字节。研究区 `client/`、`Tools/`、`Reports/` 的 `git status --short` 为空。

## 1. 范围、样本与方法

- 数据源：`C:\Users\tk\Desktop\moxiang-study\client\*.pak`；条目元数据来自研究区 `Reports/pak-entries.jsonl`（只读）。TGA 对照台账为 `Reports/image-census-records.jsonl`（355 条 PAK TGA）。
- 解析器（研究区，只读 import）：
  - `Tools/legacy_containers.py::parse_chx_chr`（sha256 `B93BAB9948D3ACCC9C94F5F6BEF41E9E90AEE576A14410114851A56E063C9CE2`）
  - `Tools/legacy_images.py::parse_tga`（sha256 `37EA8F194AD12AE0522AE7CED6860A11FA7945705CAC900B8EA46596C6758393`）
- 选样规则（按 `pak-entries.jsonl` 中对应扩展名的 `payload_size` 全局排序，取分位）：
  - `.chx`：q0/q25/q50/q75/q100，共 5 条。
  - `.tga`：q0/q25/q50/q75/q100 + 额外 Map 128×92 样本，共 6 条。
  - `.mod`：q25/q50/q100，共 3 条（全部 ≥128 字节）。
  - `.anm`：q0/q50/q100，共 3 条。
- 每条样本的读取方式：先按 PAK 记录头重读 `record_offset`，校验记录头 `record_size/payload_size/record_offset`、名字长度、名字 `\0` 结束符、名字原始字节 hex 与 `pak-entries.jsonl` 一致；`.chx/.tga` 全量读入内存并校验 `payload_sha256`，`.mod/.anm` 只读前 128 字节（不计算整条 sha256）。
- 脚本：`Saved/scratch/payload_format_sampling.py`；输出 `Saved/scratch/payload_format_sampling_result.json`（45,081 B）与 `Saved/scratch/payload_format_sampling_tables.md`（9,994 B）。脚本在 `Saved/scratch` 只打开这两个写文件；报告是人工写入的第三个文件（`Docs/recon/payload-format-sampling.md`）。

## 2. `.chx`：文本脚本/配置结构解析

### 2.1 样本汇总

| PAK | index | 名字 | payload_size（字节） | 行数/非空行 | 制表符 | NUL | ASCII | 声明/解析模型 | motions 声明/引用 | 材料声明/引用 | 解析 issues |
|---|---:|---|---:|---:|---:|---:|:---:|---:|---:|---:|---:|
| NPC.pak | 138 | `n049.chx` | 60 | 6 / 3 | 4 | 0 | 是 | 1 / 1 | 0 / 0 | 0 / 0 | 0 |
| Effect.pak | 306 | `m031_attack1.chx` | 91 | 7 / 4 | 5 | 0 | 是 | 1 / 1 | 1 / 1 | 0 / 0 | 0 |
| Effect.pak | 750 | `eff_main_damage1_r.chx` | 101 | 7 / 4 | 5 | 0 | 是 | 1 / 1 | 1 / 1 | 0 / 0 | 0 |
| monster.pak | 2890 | `l012.chx` | 233 | 18 / 15 | 16 | 0 | 是 | 1 / 1 | 12 / 12 | 0 / 0 | 0 |
| Character.pak | 3059 | `man.chx` | 30,783 | 2,349 / 2,341 | 7,047 | 0 | 是 | 5 / 5 | 2,330 / 2,330 | 0 / 0 | 0 |

5 条均满足：`payload_sha256` 与台账一致；全部 ASCII；CRLF 存在；解析器 `issues` 为空。

### 2.2 可读文本与结构

`n049.chx`（NPC.pak #138）：

```text
*MOD_FILE_NUM	1



*MOD_FILE_NAME	mb.MOD
*MOTION_NUM		0
```

`m031_attack1.chx`（Effect.pak #306）：

```text
*MOD_FILE_NUM	1



*MOD_FILE_NAME	M031_attack1.MOD
*MOTION_NUM		1
	M031_attack1.ANM
```

`eff_main_damage1_r.chx`（Effect.pak #750）：

```text
*MOD_FILE_NUM	1



*MOD_FILE_NAME	eff_main_damage1.MOD
*MOTION_NUM		1
	eff_main_damage1_R.ANM
```

`l012.chx`（monster.pak #2890）：

```text
*MOD_FILE_NUM	1



*MOD_FILE_NAME	L012.MOD
*MOTION_NUM		12
	L012_01.anm
	L012_02.anm
	...
	L012_12.anm
```

`man.chx`（Character.pak #3059，仅摘录首 12 行与末尾 5 行；中间省略 2,332 行）：

```text
*MOD_FILE_NUM	5		
			
*MOD_FILE_NAME	M_HAIR01.MOD		
*MOTION_NUM		466	
m001.anm			
m002.anm			
m003.anm			
m004.anm			
m005.anm			
m006.anm			
m007.anm			
m008.anm			
... <2332 lines omitted> ...
null.anm			
null.anm			
null.anm			
null.anm			
null.anm			
```

`man.chx` 的 5 个模型段分别是 `M_HAIR01.MOD`、`M_face01.MOD`、`M_Body01.MOD`、`M_hand01.MOD`、`M_shoes01.MOD`（均位于第 3/473/942/1412/1882 行附近；每个声明 466 条 motion 引用，首两条为 `m001.anm`、`m002.anm`）。脚本解析出的每个模型的声明/引用数：466/466、466/466、466/466、466/466、466/466；总计 2,330/2,330。尾部包含大量 `null.anm` 行（空格填充项）。

### 2.3 结论（`.chx`）

- 依据：5/5 严格 ASCII 解码成功、NUL=0、CRLF 和制表符文本、`parse_chx_chr` 全部成功且 issues=0、声明/解析模型与 motions 引用计数一致、指令名和模型/动作文件名均可读。
- **`.chx` 是脚本/配置文本：** 行式、制表符分隔的模型—动作引用清单；不是二进制载荷，未见加密/压缩特征。本组样本的语法为 `*MOD_FILE_NUM` → `*MOD_FILE_NAME` → `*MOTION_NUM` → 动作文件名列表。
- 未覆盖：材料段的指令/引用（5 条样本均未出现）；引用文件在 PAK 中是否存在及运行时如何加载未验证。

## 3. `.tga`：现有 TGA 头解析验证尺寸/位深一致性

6 条样本共同的 18 字节头字段：`id_length=0`、`cmap_type=0`、`image_type=2`、`cmap_first=0`、`cmap_length=0`、`cmap_bits=0`、`x_origin=0`、`y_origin=0`、`descriptor=0`、`depth=24`；`pixel_offset=18`；尾部 26 字节 footer，签名为 `TRUEVISION-XFILE.\0`，extension/developer offset 均为 0，`trailing_bytes=0`。

| PAK | index | 名字 | payload_size | 宽×高 | depth | profile | pixel_size=宽×高×3 | 18+像素+26 | footer 起点 | 尺寸/位深一致 | census 一致 |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|:---:|:---:|
| Character.pak | 1001 | `fx02.tga` | 6,188 | 32×64 | 24 | BGR24 | 6,144 | 6,188 | 6,162 | 是 | 是 |
| Effect.pak | 37 | `dragonorb_yellow_000.tga` | 49,196 | 64×256 | 24 | BGR24 | 49,152 | 49,196 | 49,170 | 是 | 是 |
| Character.pak | 665 | `m_equip_weapon_01_amgi.tga` | 196,652 | 256×256 | 24 | BGR24 | 196,608 | 196,652 | 196,626 | 是 | 是 |
| Character.pak | 2492 | `amgi2.tga` | 786,476 | 512×512 | 24 | BGR24 | 786,432 | 786,476 | 786,450 | 是 | 是 |
| Character.pak | 868 | `m_costume_body_010.tga` | 3,145,772 | 1024×1024 | 24 | BGR24 | 3,145,728 | 3,145,772 | 3,145,746 | 是 | 是 |
| Map.pak | 178 | `101-geabong_03-4.tga` | 35,372 | 128×92 | 24 | BGR24 | 35,328 | 35,372 | 35,346 | 是 | 是 |

验证点：`parse_tga` 的返回值与直接从 18 字节头解出的 width/height/depth 一致；`pixel_size == width*height*(depth//8)`；载荷长度严格等于 `18 + pixel_size + 26`（footer 存在且为 `TRUEVISION-XFILE`）；`trailing_bytes=0`；与 `image-census-records.jsonl` 同一条目的 `container` 全部字段、`size`、`sha256` 一致（6/6，`diffs=[]`）。研究区既有 census 显示 PAK 内 355 条 `.tga` 均为 BGR24（depth 24）；本卡未复核 32 位深分支（它只在 loose `.tga` 中出现）。

## 4. `.mod` / `.anm`：128 字节头、u32 观察与结构假设（不作结论）

以下每一节只展示样本载荷的**前 128 字节**（8 行 × 16 字节的 hexdump；右侧为可打印 ASCII）。`u32` 为小端 32 位无符号值；未列出的偏移为 0（仅指本 128 字节窗口内）。**本节所有“假设”均未验证，不作为格式或语义结论。**

### 4.1 `.mod` 样本

样本（均读取 128 字节，且 3 个头部均恰好 128 字节）：

| PAK | index | 名字 | payload_size |
|---|---:|---|---:|
| Character.pak | 6628 | `w_face01.mod` | 7,220 |
| Character.pak | 3403 | `m_548.mod` | 19,184 |
| Map.pak | 24 | `map_17_redtree.mod` | 2,746,312 |

#### Character.pak #6628 `w_face01.mod`（payload 7,220 B；只读首 128 B）

```text
0000  02 00 00 00 01 00 00 00 01 00 00 00 01 00 00 00  |................|
0010  00 00 00 00 00 00 00 00 00 00 00 00 00 00 f0 00  |................|
0020  a4 05 00 00 00 00 00 00 ff ff ff 00 ff ff ff 00  |................|
0030  e5 e5 e5 00 00 00 00 00 cd cc cc 3d 00 00 00 00  |...........=....|
0040  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0050  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0060  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0070  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
```

u32 观察（非零）：`0=2, 4=1, 8=1, 12=1, 28=0x00f00000, 32=0x000005a4, 40=0x00ffffff, 44=0x00ffffff, 48=0x00e5e5e5, 56=0x3dcccccd`；其他偏移（16/20/24/36/52/60..124）为 0。ASCII 连续串：无。

#### Character.pak #3403 `m_548.mod`（payload 19,184 B；只读首 128 B）

```text
0000  02 00 00 00 03 00 00 00 02 00 00 00 03 00 00 00  |................|
0010  00 00 00 00 00 00 00 00 00 00 00 00 00 00 f0 00  |................|
0020  a4 05 00 00 00 00 00 00 ff ff ff 00 ff ff ff 00  |................|
0030  e5 e5 e5 00 20 d7 a3 3c cc cc cc 3d 00 00 00 00  |.... ..<...=....|
0040  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0050  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0060  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0070  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
```

u32 观察（非零）：`0=2, 4=3, 8=2, 12=3, 28=0x00f00000, 32=0x000005a4, 40=0x00ffffff, 44=0x00ffffff, 48=0x00e5e5e5, 52=0x3ca3d720, 56=0x3dcccccc`；其他偏移为 0。ASCII 连续串：无。

#### Map.pak #24 `map_17_redtree.mod`（payload 2,746,312 B；只读首 128 B）

```text
0000  02 00 00 00 5c 00 00 00 05 00 00 00 5c 00 00 00  |....\.......\...|
0010  00 00 00 00 00 00 00 00 00 00 00 00 00 00 f0 00  |................|
0020  a4 05 00 00 00 00 00 00 ff ff ff 00 ff ff ff 00  |................|
0030  e5 e5 e5 00 00 00 00 00 cd cc cc 3d 00 00 00 00  |...........=....|
0040  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0050  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0060  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
0070  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  |................|
```

u32 观察（非零）：`0=2, 4=0x5c, 8=5, 12=0x5c, 28=0x00f00000, 32=0x000005a4, 40=0x00ffffff, 44=0x00ffffff, 48=0x00e5e5e5, 56=0x3dcccccd`；其他偏移为 0。ASCII 连续串：无。

`.mod` 待验证假设（**均未验证，不是结论**）：

- **H-MOD-1**：三个样本在偏移 28 都出现 `00 00 f0 00`（小端 u32 `0x00F00000`），偏移 32 都为 `0xA405`（并接一个 0 字）——可能是一个固定的 28 字节头之后接块头/块长度；需要读更多字节并验证块边界。
- **H-MOD-2**：偏移 4 与 12 在样本内相等（`1=1`、`3=3`、`0x5c=0x5c`），偏移 8 分别 1/2/5——可能是某类计数/版本字段，但字段含义未知。
- **H-MOD-3**：偏移 40/44 的 `0x00FFFFFF` 两次、48 的 `0x00E5E5E5`，以及偏移 52/56 的 `0x3ca3d720`/`0x3dcccccc`（按 IEEE-754 float 读约 0.02/0.1）可能对应颜色/材质参数；样本 1/2/3 在 52 的差异（0 与非 0）需要更多样本来验证。**不作确认。**
- **H-MOD-4**：三个样本首 4 字节都是 2；偏移 4/8/12 随文件变化。可能是版本+数量组合，未验证。

### 4.2 `.anm` 样本

样本（均读取 128 字节，且 3 个头部均恰好 128 字节）：

| PAK | index | 名字 | payload_size |
|---|---:|---|---:|
| Effect.pak | 473 | `fog_test2.anm` | 320 |
| monster.pak | 444 | `l424_02.anm` | 48,416 |
| Character.pak | 4067 | `nature_light_01.anm` | 8,799,776 |

#### Effect.pak #473 `fog_test2.anm`（payload 320 B；只读首 128 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 4f 00 00 00  |............O...|
0010  1e 00 00 00 01 00 00 00 01 00 00 00 00 32 00 00  |.............2..|
0020  55 6e 6e 61 6d 65 64 20 4d 00 3b 12 90 38 2b 14  |Unnamed M.;..8+.|
0030  b0 59 2b 14 e0 3e 2b 14 40 00 98 10 00 00 00 00  |.Y+..>+.@.......|
0040  00 00 00 00 00 00 00 00 cb b7 48 00 11 01 00 00  |..........H.....|
0050  d2 35 74 0b 84 00 3b 12 f4 95 12 00 11 01 00 00  |.5t...;.........|
0060  ae 0d 83 00 b8 49 1a 01 ae 0d 83 00 b8 49 1a 01  |.....I.......I..|
0070  11 01 00 00 ae 0d 83 00 b8 49 1a 01 18 d0 19 01  |.........I......|
```

u32 观察（节选）：`0=1, 4=0xa0, 8=0, 12=0x4f, 16=0x1e, 20=1, 24=1, 28=0x3200, 32=0x616e6e55, 36=0x2064656d`；ASCII 连续串（4 字节以上）：offset 32 `Unnamed M`。

#### monster.pak #444 `l424_02.anm`（payload 48,416 B；只读首 128 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 1e 00 00 00  |................|
0010  1e 00 00 00 42 00 00 00 01 00 00 00 9b b8 cf 77  |....B..........w|
0020  55 6e 6e 61 6d 65 64 20 4d 00 9d 0a 00 00 00 00  |Unnamed M.......|
0030  00 d9 70 0e 00 00 00 00 c4 00 7c 0e 00 00 00 00  |..p.......|.....|
0040  01 00 00 00 01 00 00 00 1b 47 a8 66 c0 c9 12 00  |.........G.f....|
0050  52 29 74 0b 04 47 9d 0a 60 89 12 00 c0 c9 12 00  |R)t..G..`.......|
0060  d0 20 74 0b 00 00 00 00 d0 20 74 0b 00 00 00 00  |. t...... t.....|
0070  c0 c9 12 00 d0 20 74 0b 00 00 00 00 98 73 41 02  |..... t......sA.|
```

u32 观察（节选）：`0=1, 4=0xa0, 8=0, 12=0x1e, 16=0x1e, 20=0x42, 24=1, 28=0x77cfb89b, 32=0x616e6e55, 36=0x2064656d`；ASCII 连续串：offset 31 起 `wUnnamed M`（offset 31 的 `0x77` 属于前一字段；从 0x20 起按 NUL 截断为 `Unnamed M`）。

#### Character.pak #4067 `nature_light_01.anm`（payload 8,799,776 B；只读首 128 B）

```text
0000  01 00 00 00 a0 00 00 00 00 00 00 00 8d 01 00 00  |................|
0010  1e 00 00 00 88 01 00 00 01 00 00 00 c0 f8 00 00  |................|
0020  55 6e 6e 61 6d 65 64 20 4d 00 a2 19 80 01 10 16  |Unnamed M.......|
0030  b0 02 10 16 20 06 10 16 dc c9 be 18 01 00 00 00  |.... ...........|
0040  00 00 00 00 01 00 00 00 cb b7 48 00 11 01 00 00  |..........H.....|
0050  e2 35 74 0b c4 3a c9 09 e0 95 12 00 11 01 00 00  |.5t..:..........|
0060  9e 06 1e 00 f8 dc 1f 01 9e 06 1e 00 f8 dc 1f 01  |................|
0070  11 01 00 00 9e 06 1e 00 f8 dc 1f 01 40 84 23 01  |............@.#.|
```

u32 观察（节选）：`0=1, 4=0xa0, 8=0, 12=0x18d, 16=0x1e, 20=0x188, 24=1, 28=0xf8c0, 32=0x616e6e55, 36=0x2064656d`；ASCII 连续串：offset 32 `Unnamed M`。

`.anm` 待验证假设（**均未验证，不是结论**）：

- **H-ANM-1**：三个样本偏移 4 都为 `0xA0`（160），可能是某个头长/偏移字段；若要验证需另开只读卡片读取 0xA0 之后的结构并与既有研究区容器参考对照。
- **H-ANM-2**：三个样本在 offset 0x20 起都出现 ASCII `Unnamed M` 后跟 `\0`，其后仍有非零字节；这里可能是固定宽度的名称槽或内联名称，但长度/编码（ASCII/CP949/FixedString）未验证。
- **H-ANM-3**：偏移 12/16/20 随文件变化（`0x4f/0x1e/1`、`0x1e/0x1e/0x42`、`0x18d/0x1e/0x188`），28 也各不相同（`0x3200`、`0x77cfb89b`、`0xf8c0`）；可能是计数、长度或校验类字段，未知。仅记录观察。
- **H-ANM-4**：`fog_test2.anm` 仅 320 B，却同样有上述 160 附近/前后结构；小文件窗口可能覆盖头部+首块，需结合尾部实际偏移再判断（本卡不读尾部）。

完整 32 个 u32 值、hexdump 与 ASCII runs 见 `Saved/scratch/payload_format_sampling_result.json`、`Saved/scratch/payload_format_sampling_tables.md`。

## 5. 只读约束与复核证据

- 复现命令（工作区根）：
  ```powershell
  py Saved\scratch\payload_format_sampling.py
  ```
  本次实际输出：
  ```text
  CHX: samples=5 ascii=5 parse_ok=5 issues_total=0
  TGA: samples=6 parse_ok=6 size_depth_consistent=6 census_match=6
  MOD: samples=3 head128=3
  ANM: samples=3 head128=3
  PAYLOAD_FILES_WRITTEN: 0
  SCRATCH_OUTPUT: result json + markdown tables (bounded excerpts + requested 128-byte heads only)
  ```
  说明：`PAYLOAD_FILES_WRITTEN: 0` 是脚本内的固定自检声明；独立复核方式为：脚本源码只调用两次 `write_text`（分别写 `payload_format_sampling_result.json` 和 `payload_format_sampling_tables.md`），`Saved/scratch` 下本卡没有出现载荷副本；研究区 `git status --short -- client Tools Reports` 为空。没有运行任何原作可执行文件。
- 记录头重读校验：11 条全量读取的样本（5 `.chx` + 6 `.tga`）的 `payload_sha256`、记录大小/偏移、名字原始字节均与 `Reports/pak-entries.jsonl` 一致；6 条 `.mod/.anm` 的头重读校验同样通过，但未计算整条 sha256（按只读采样要求只取前 128 字节）。
- 写盘文件清单（本任务）：`Saved/scratch/payload_format_sampling.py`（脚本）、`Saved/scratch/payload_format_sampling_result.json`（元数据/短文本/128B 头）、`Saved/scratch/payload_format_sampling_tables.md`（报告表格/hexdump 草稿）、`Docs/recon/payload-format-sampling.md`（本报告）。以上均不含完整载荷。

## 6. 覆盖范围与盲区

- **覆盖**：
  - `.chx` 5 个样本的全文逐行解析、ASCII/NUL/CRLF/制表符统计、指令与模型/motion 计数闭合、文本摘录。
  - `.tga` 6 个样本的现有 TGA 头解析、尺寸×位深→像素字节→载荷长度的一致性、footer 检查、与既有 image census 的逐字段与 sha256 对照。
  - `.mod`、`.anm` 各 3 个样本的 128 字节头 hexdump、u32 与 ASCII 观察、明确标注的待验证结构假设。
  - 只读约束：未写研究区、未运行原程序、未提取/解包到磁盘、未批量提取。
- **盲区 / 未验证**：
  - ⚠️ 未对 4 类载荷的全量做解析；结论只覆盖选定样本（`.chx` 5、`.tga` 6、`.mod` 3、`.anm` 3）。
  - ⚠️ `.chx` 只证明文本语法与声明计数一致；未验证 `.MOD/.ANM` 引用在 PAK 中全部存在，也未验证客户端运行时如何加载；5 个样本均未见材料段。
  - ⚠️ `.tga` 未重跑像素解码；PAK 内 355 条 census 全为 24bpp BGR24，32bpp（loose 样本才出现）未在本卡复核；`image_type`/压缩类型仅按 6 个样本验证为 2。
  - ⚠️ `.mod/.anm` **只看首 128 字节，语义、字段含义和后续块结构均未确认**；H-MOD/H-ANM 只是后续验证假设，不得当作格式结论或实现依据。
  - ⚠️ 未运行原程序，未验证这些载荷对应的游戏内行为；未进入提取阶段。

## 7. 建议的下一步（仅只读侦察候选，不自动执行）

1. 另开只读卡对 `.mod/.anm` 的头部做更大窗口（例如先读到既有多区参考的首块边界）并只记录布局观察/验证 H-MOD/H-ANM，不写盘解包；或直接采用研究区已有的只读语义解析器做交叉核对（本卡未用其做结论）。
2. 若要补 `.chx` 引用闭合，可在只读范围内统计样本引用的 `.MOD/.ANM` 是否都存在于 `pak-entries.jsonl`（纯元数据比对，不提取）。
3. `.tga` 如需 32bpp 分支验证，应另选 loose `.tga`（不在 PAK 内）做只读头解析；本卡不扩大范围。
