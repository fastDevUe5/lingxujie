# LXJ-684：`.tga` 冻结样本只读导出与独立工具验证

- 任务：LXJ-684（可验证的复刻就绪 · `.tga`）
- 日期：2026-12-30
- 样本：`Character.pak#1001:fx02.tga`（已冻结样本，见 `Docs/recon/payload-format-sampling.md:131` 与研究区 `Reports/image-census-records.jsonl` 同条；载荷 6,188 B；SHA-256 `cfc09830f6f3c24a368d93d8534dfe62d65d9d3685d5fa6630d994d19b1321e5`）。
- 范围：只读解析 1 个已冻结 `.tga` 样本，把派生图像（PNG）与 manifest JSON 导出到临时目录并做独立工具验证。**不批量提取、不写盘解包原载荷、不运行游戏/编辑器、不改研究区、不改 `Docs/blockers.md`**；`BLK-001`/`BLK-002` 保持 open、未修。
- 判定：**verified（限本卡覆盖范围）**。

## 1. 只读解析与导出物

- 只读入口：`Saved/AgentScratch/lxj684_export_tga.py`。它自带只读 PAK 记录读取（按研究区只读台账 `Reports/pak-entries.jsonl` 重读记录头、名称原始字节、偏移、大小与载荷 SHA-256），TGA 头/尾部解析与 PNG 编码均为本卡独立实现；**不 import 任何研究区解析器/辅助模块**。
- 读取方式：载荷整段读入内存后解析；**没有把原载荷字节（.tga）写到磁盘**（脚本输出 `ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`）。
- 导出目录（临时目录）：`C:\Users\tk\AppData\Local\Temp\lxg-replica-ready\lxg684\`

| 导出文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `fx02.png` | 1,840 | `3d0800f07b627d9a3e5675d76ce22f04a5b48a37c84eb21b34b820a6dbf6b5b8` |
| `fx02.manifest.json` | 1,177 | `b4e0490caadbc180d297e2e1e30c7e06dcf627aeb3ee5acb7044a4f2d367d7f6` |

导出内容与语义边界：

- `.png`：32×64、8 位 RGBA、单帧、非隔行；由本卡 TGA 解析器把底部起行的 BGR24 像素按 `descriptor=0`（bottom-to-top、left-to-right）翻转为顶部起行、BGR→RGB、A=255 后写 PNG（每行 filter 0，zlib level 9）。**不做缩放/裁剪/色彩管理/gamma 变换**；PNG 文件字节 SHA-256 依赖本卡的 zlib 压缩参数，已记录在期望块中，重建导出需用同一脚本。
- `.manifest.json`：样本来源、TGA 18 字节头、26 字节 footer、容器字段、解码结果（32×64、1 帧、RGBA、8,192 B、RGBA SHA-256）与 PNG 导出物字节数/SHA-256。

冻结样本核对（导出前重新校验）：

| 项 | 值 |
| --- | --- |
| PAK / 索引 | `Character.pak` / 索引 1001 |
| 名称 | `fx02.tga` |
| 载荷大小 / SHA-256 | 6,188 B / 与冻结报告及 census 一致（上列） |
| TGA 头 | `id_length=0`, `cmap_type=0`, `image_type=2`, `width=32`, `height=64`, `depth=24`, `descriptor=0`, `x_origin=0`, `y_origin=0` |
| 像素区 | `pixel_offset=18`, `pixel_size=6,144`（= 32×64×3）, `profile=BGR24` |
| 尾部 | 像素结束于字节 6,162；26 字节 TGA 2.0 footer（extension/developer offset 均为 0，签名 `TRUEVISION-XFILE.\0`）；`trailing_bytes=0`（footer 之后） |
| 与 census 容器对账 | 10 个字段逐一比对，`diffs=0`；载荷 SHA-256 一致；本卡解码 RGBA SHA-256 与 census `rgba_sha256`/`pillow_sha256` 一致 |
| 解码结果 | 32×64 × 4 通道 = 8,192 B；RGBA SHA-256 `24f5d56f4d72399ae521940be09de10a0df4c58ecb7b387058eabd774692fffc` |

说明：`image_type=2`、24 位 BGR24、无 RLE/无颜色表/无 alpha 是本样本的实测字段；32 位深分支、RLE、颜色表、TGA 2.0 扩展区均**不在本卡覆盖范围**，未验证也未为其实现。

## 2. 报告期望值（机器可读）

独立验证脚本只从本报告的下面这个块读取期望值，再与实际文件和导出 manifest 比对。

```
<!-- LXJ684-EXPECTED
TGA_SOURCE_SHA256=cfc09830f6f3c24a368d93d8534dfe62d65d9d3685d5fa6630d994d19b1321e5
TGA_PAYLOAD_BYTES=6188
TGA_WIDTH=32
TGA_HEIGHT=64
TGA_DEPTH=24
TGA_IMAGE_TYPE=2
TGA_DESCRIPTOR=0
TGA_PIXEL_OFFSET=18
TGA_PIXEL_SIZE=6144
TGA_FOOTER_OFFSET=6162
TGA_RGBA_BYTES=8192
TGA_RGBA_SHA256=24f5d56f4d72399ae521940be09de10a0df4c58ecb7b387058eabd774692fffc
TGA_EXPORT_PNG_BYTES=1840
TGA_EXPORT_PNG_SHA256=3d0800f07b627d9a3e5675d76ce22f04a5b48a37c84eb21b34b820a6dbf6b5b8
TGA_EXPORT_MANIFEST_BYTES=1177
TGA_EXPORT_MANIFEST_SHA256=b4e0490caadbc180d297e2e1e30c7e06dcf627aeb3ee5acb7044a4f2d367d7f6
LXJ684-EXPECTED -->
```

## 3. 独立工具验证（Pillow 12.3.0）

- 独立工具：`Pillow 12.3.0`（DSH 捆绑 Python 运行时自带，未安装新包、未写入仓库/系统 Python 环境）；验证脚本不 import 本卡导出器，也不 import 任何研究区解析器。
- 运行命令：

```powershell
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj684_verify_tga.py
# 期望（exit 0）：
# TGA_VERIFY: tool=Pillow/12.3.0 python=3.12.14 report=replica-ready-684-tga-export.md
# TGA_VERIFY: opened=...\fx02.png format=PNG mode=RGBA size=32x64 frames=1
# TGA_VERIFY: original_tga_in_memory format=TGA mode=RGB size=32x64
# TGA_VERIFY: png sha256_match=True bytes_match=True manifest sha256_match=True bytes_match=True
# TGA_VERIFY: rgba bytes_match=True sha256_match=True original_tga_in_memory_match=True
# TGA_VERIFY: source sha256_match=True bytes_match=True manifest fields_match=True
# TGA_VERIFY: PASS
```

验证脚本实际做的事：

1. 读取本报告 `LXJ684-EXPECTED` 块，作为期望值的唯一来源；
2. 对临时目录里的 `fx02.png` / `fx02.manifest.json` 重算 SHA-256 与字节数，与报告交叉核对；
3. 用 Pillow 打开导出的 PNG：检查 `format=PNG`、`mode=RGBA`、`size=32x64`、单帧（`n_frames=1`），另起句柄 `verify()` 校验 PNG 结构/CRC；取 RGBA 原始字节重算长度与 SHA-256；
4. 用自己的只读 PAK 读取器把冻结载荷读入内存，**不落盘**，用 Pillow 直接在内存中打开原始 TGA（`format=TGA`、`mode=RGB`、`size=32x64`），转 RGBA 后与 PNG 的 RGBA 字节逐一比对，并与报告 RGBA SHA-256 核对；
5. 检查 manifest 的来源/头/footer/容器/解码字段/PNG 哈希与字节数。

实际运行输出：

```
TGA_VERIFY: tool=Pillow/12.3.0 python=3.12.14 report=replica-ready-684-tga-export.md
TGA_VERIFY: opened=C:\Users\tk\AppData\Local\Temp\lxg-replica-ready\lxg684\fx02.png format=PNG mode=RGBA size=32x64 frames=1
TGA_VERIFY: original_tga_in_memory format=TGA mode=RGB size=32x64
TGA_VERIFY: png sha256_match=True bytes_match=True manifest sha256_match=True bytes_match=True
TGA_VERIFY: rgba bytes_match=True sha256_match=True original_tga_in_memory_match=True
TGA_VERIFY: source sha256_match=True bytes_match=True manifest fields_match=True
TGA_VERIFY: PASS
```

（2026-12-30 实测：exit 0。）

覆盖范围：导出的 PNG 能被 Pillow 打开（PNG/RGBA/32×64/单帧，`verify()` 通过），PNG 与 manifest 的字节数/SHA-256 与报告一致；PNG 的 RGBA 字节哈希与报告期望的 `24f5d56f…` 一致；Pillow 独立解码原始 TGA（内存中）得到相同的 RGBA 字节，manifest 字段交叉核对一致。

盲区：只覆盖 1 个 32×64、24 位 BGR24、`image_type=2`、无 RLE/无颜色表/无 alpha 的 PAK 内 `.tga` 样本；不验证其他 354 条 PAK TGA 或 loose `.tga`，不验证 32 位深、RLE、颜色表或 TGA 2.0 扩展/开发区（本样本 footer 两个 offset 均为 0）；不验证 PNG 在图像查看器里的显示观感、色彩空间/gamma 或游戏内贴图绑定；临时目录内容不入库，重建需重跑导出命令。

## 4. 复现命令与期望

```powershell
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj684_export_tga.py
# 期望关键行：
# TGA_SOURCE: Character.pak#1001 name=fx02.tga payload_bytes=6188 payload_sha256=cfc09830...
# TGA_HEADER: width=32 height=64 depth=24 type=2 profile=BGR24 descriptor=0 pixel_offset=18
# TGA_CENSUS: container_fields=10 diffs=0 payload_sha256_match=True decoded_rgba_match=True
# TGA_DECODED: width=32 height=64 frames=1 mode=RGBA rgba_bytes=8192 rgba_sha256=24f5d56f...
# TGA_EXPORT_PNG: path=...\fx02.png bytes=1840 sha256=3d0800f0...
# TGA_EXPORT_MANIFEST: path=...\fx02.manifest.json bytes=1177 sha256=b4e0490c...
# ORIGINAL_PAYLOAD_FILES_WRITTEN: 0
& $py Saved\AgentScratch\lxj684_verify_tga.py
# 期望：TGA_VERIFY: PASS（exit 0）
```

## 5. 收口说明

- 本卡只覆盖 `.tga` 这一个格式/样本；`.anm` 与最终定性分属后续卡。
- 只读边界：未写盘解包原载荷，未运行游戏，未启动编辑器，未改研究区；`BLK-001`/`BLK-002` 保持 open，未修复。
- 可验证的复刻就绪贡献：`.tga` 冻结样本的导出物可重现、可哈希对账、可被仓库外的独立工具打开，且其解码像素哈希与冻结 census 记录一致。
