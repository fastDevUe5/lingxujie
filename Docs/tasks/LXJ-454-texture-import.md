# 任务卡：LXJ-454（texture_import）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L1 稳定执行`。
> 状态：`资料 ready / 工程 blocked`——资料门禁为 `dispatch.ready` 的 `texture_import`；
> 但工程 `py Tools/preflight.py` 仍为 `PREFLIGHT: blocked`（既有 UE 日志门禁，13,848 条）。
> **门禁未清前不得开工；本卡不负责清门禁，也不得删日志或加白名单。**
> 资料包：`C:\Users\tk\Desktop\moxiang-study`（只读）。基线：工程 `4d17fbd`。

## 唯一目标

把研究 census 的 **7,135 张 base surface** 按 pack-qualified 身份无损转成 PNG、导入为
**7,135 个 `UTexture2D`**，再用官方导出器逐张核对
**导入资产 source mip0 的 RGBA8 == census `rgba_sha256`**（0 mismatch）；
重复运行不新增、不改写资产。**不绑定材质，不声明 sRGB/采样/运行时语义。**

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/tasks/LXJ-453-client-source-recovery.md`（块 4S/4T）。
- 研究区 `Docs/REPLICATION-PACKAGE.md` 的「派工门禁」与 `Docs/replica-manifest.json` 的 `dispatch.ready[0]`。
- `Docs/UE-Gotchas.md` #100（客户端 DDS 导入失败）与 `Tools/dds_to_png.py` 文件头（实测记录）。
- `Tools/build_character.py:231-238`、`Tools/add_level_music.py:43-50`（当前仅有的导入先例）。

## 输入（只读；每一项开工前用 SHA-256 复核）

| 研究区文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `Docs/source-manifest.json` | `bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348` | 固定安装包/PAK 总索引 |
| `Docs/extraction-manifest.json` | `be0f0b8b3bae2f4379686f8f9cb509a5f43edf9b22da5790124f26aa082a3191` | 抽取凭据 |
| `Docs/extraction-verification.json` | `78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406` | 逐字节抽取复核 |
| `Reports/image-census.json` | `0d1ac51b7c13ebae4684ab71f9937c4e45822132e21faa4b5c14c1d8368a9039` | 图像 census 汇总 |
| `Reports/image-census-records.jsonl` | `97dbb9a76479bfbf258d4ca8fe6cb6dcd8424d0b8cd8ef99b819a7f9e82fbf0e` | 7,135 条逐图记录（本卡主账） |
| `Docs/replica-manifest.json` | `0f10a3b09ac5fa8358d7cc7592248843764f5c4ae488e64a90dd802b6e17a21b` | 派工门禁 `texture_import` |
| `Reports/replica-package-validation.json` | `617c60e9cf795da178ee54fcf9475c5d6127d5fe5c4b0b4293fad669abb286e8` | 4S 独立校验 |
| 安装包 `Desktop/mx/MXCN_241028.exe` | `e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b` | 全部载荷的来源 |

- 逐图记录字段：`identity`（`pak:<pak>#<index>:<logical>` 或 `loose:<logical>`）、`kind`、`source`、
  `logical_path`、`extension`、`size`、`sha256`（载荷文件哈希）、
  `pixels[0]{width,height,surface,mip_level,rgba_bytes,rgba_sha256}`、`container{kind,profile}`。
- 载荷路径规则（研究区 `Tools/payloads.py` 的契约，只读复原）：
  `loose` → `<research>/client/<logical_path>`；`pak` → `<research>/extracted/<PakStem>/<logical_path>`，
  `PakStem` = `Map.pak` → `Map`。
- 研究侧已测量（**直接引用，不要重新推导**）：
  - 数量/字节：DDS 5,539（DXT1 5,504、BGRA8888 35）、TGA 521（BGR24 515、BGRA32 6）、
    TIF 1,075 条（1,100 个 image surface）；base surface RGBA8 合计 **2,165,857,280 bytes**；
    最大 **1024×1024**，非方图 1,373 张，49 种尺寸。
  - DDS 中 **4,757/5,539 的 mip 链不完整**（UE 全链定义为 `floor(log2(max(w,h)))+1`，
    例如 1024² 只到 4×4 = 9 级而非 11 级）——这是 Interchange 拒绝客户端 DDS 的实测原因之一。
  - TGA 全部 521 张为 `bottom_to_top`（原点左下）；TIFF 全部 1,100 个 surface `orientation=1`
    （1,099 个 4 样本、1 个 3 样本）。
  - 命名：按「PAK 桶 + 逻辑目录 + 文件名 + 扩展名」规则（见执行步骤 3），7,135 条**零碰撞**，
    最长 48 字符；4 条韩文路径需转 ASCII。

## 官方 UE 机制三问（实现前必须按官方改，不按“能跑就行”）

1. **官方机制是什么？引擎源码位置：**
   - 编辑器自动化导入：`UAssetImportTask`（`Engine/Source/Editor/UnrealEd/Public/AssetImportTask.h:25`；
     字段 `Filename:36`、`DestinationPath:40`、`DestinationName:44`、`bAutomated:56`、`bSave:60`、
     `Factory:68`）+ `IAssetTools::ImportAssetTasks`（`Engine/Source/Developer/AssetTools/Public/IAssetTools.h:542`）。
   - 贴图工厂：`UTextureFactory`（`Engine/Source/Editor/UnrealEd/Classes/Factories/TextureFactory.h:48`；
     `CompressionSettings:65`、`MipGenSettings:109`、`bCreateMaterial:69`、`SRGB:23`）。
   - 资产类型：`UTexture2D`（`Engine/Source/Runtime/Engine/Classes/Engine/Texture2D.h:25`）。
   - 核验导出：`UExporter::RunAssetExportTask`（`Engine/Source/Runtime/Engine/Classes/Exporters/Exporter.h:255`，
     `BlueprintCallable`）+ `UTextureExporterPNG`（`Editor/UnrealEd/Classes/Exporters/TextureExporterPNG.h:16`）；
     导出内容为 **Source mip0**（`Editor/UnrealEd/Private/Factories/EditorFactories.cpp:4528`
     的 `ExportTextureSourceGeneric` 调 `Texture->Source.GetMipImage(...,0)`）。
2. **官方叫什么：** `UAssetImportTask`、`IAssetTools::ImportAssetTasks`、`UTextureFactory`、`UTexture2D`、
   `FTextureSource`（`Runtime/Engine/Classes/Engine/Texture.h:133`，`GetMipData:329`、`GetNumMips:420`）、
   `UAssetExportTask`、`UTextureExporterPNG`。
3. **我们与官方的差：**
   - 工程现在只有 `Tools/build_character.py:231-238`：按 basename 导入 4 张角色贴图，无 pack 身份、
     无 ledger、无核验、无批量/幂等；`Tools/add_level_music.py` 同理只导 2 条音频。
   - `Tools/dds_to_png.py` 的 565 展开是 5-bit `(v*255+15)//31`、6-bit `(v*255+31)//63`；
     研究 census/Pillow 的规则是 `(v<<3)|(v>>2)`、`(g<<2)|(g>>4)`。
     **实测：抽样 41 个 DDS，41/41 的 RGBA 哈希与 census 不等（单通道差 1–2）。**
     本卡禁止用 `dds_to_png.py` 充当“逐字节一致”的转换器，也不得改它（另有角色管线在用）。
   - 直接导 DDS 会撞上 Interchange 的 partial-mip 限制（见上）。PNG 是官方导入器支持的
     无损容器；先把 base surface 无损转成 PNG 再导入，是转换步骤，不是绕路。

## 允许修改

- 新增 `Tools/replica_texture_import.py`、`Tools/replica_texture_verify.py`、
  `Tools/replica_texture_png.py`（纯 stdlib，禁止 Pillow/numpy：引擎自带的 `py` 两者都没有，已实测）。
- `Saved/ReplicaTexture/**`（PNG、ledger、验证导出，均为本地中间物）。
- `Docs/tasks/LXJ-454-texture-import.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不修改 `Content/` 已有资产、`Source/` C++、关卡、材质、设备配置、阈值；不跑 `build_level`/`BuildLevel`。
- 不改 `Tools/dds_to_png.py`、`Tools/build_character.py` 等既有工具；不装 Pillow/numpy。
- 不绑定材质（`bCreateMaterial=False`）、不建 MaterialInstance、不声明 sRGB/TextureGroup 语义。
- 不把 mismatch 用容差、降采样、跳记录或 `--force` 掩盖；一条不合格就整批回退（见止损）。
- 不关闭编辑器；编译/导入只用 `bash Tools/uepy.sh`；不操作 MCP/PIE。

## 执行步骤

0. **门禁**：`py Tools/preflight.py` 不得是 `PREFLIGHT: blocked`。否则停在卡点报告，不开始。
1. **冻结输入**：逐项复核上表 SHA-256；再逐条复核 `Reports/image-census-records.jsonl` 的
   7,135 条 `sha256` 与真实载荷文件一致（`INPUT_HASH_MISMATCH: 0`），账本写
   `Saved/ReplicaTexture/inputs.json`（含研究区路径与全部哈希）。
2. **base surface → PNG（转换门）**：只取 `pixels[0]`，输出 8-bit RGBA8、非交错、行序自上而下。
   - DDS `DXT1`：4×4 块，每块 8 bytes（c0/u16、c1/u16、4×2bit 索引）；颜色展开
     `r=(c>>11)&31`、`g=(c>>5)&63`、`b=c&31`，
     `R=(r<<3)|(r>>2)`、`G=(g<<2)|(g>>4)`、`B=(b<<3)|(b>>2)`；
     `c0>c1` 用 4 色：`(2a+b)//3`、`(a+2b)//3`，alpha=255；
     `c0<=c1` 用 3 色：`(a+b)//2`，索引 3 为透明（RGB=0、A=0）；按块行主序拼图后裁剪到 `width/height`。
   - DDS `BGRA8888`：每像素 4 bytes 按 B,G,R,A 读，换成 R,G,B,A。
   - TGA：每像素 BGR(24)/BGRA(32)，**全部 521 张 origin 左下，需上下翻转**；A 缺省 255。
   - TIFF：uncompressed RGB/RGBA8 条带，`orientation=1` 不翻转；3 样本补 A=255。
   - 参考实现（研究区，已与 Pillow 12.3.0 在 35,773 个 surface 上逐字节一致）：
     `Tools/image_pixels.py`（SHA-256 `273b051b9cbf58decc1e2d4aed7482e67095afd963caaf1c1d3a20be183ed11d`）、
     `Tools/legacy_images.py`（`37ea8f194ad12ae0522ae7ced6860a11fa7945705cac900b8ea46596c6758393`）。
     可读、可照抄算法，不得调用其 numpy 依赖、不得改其文件。
   - 门：PNG 解码回 RGBA8 的 SHA-256 必须等于 census `rgba_sha256`，**7,135/7,135，0 mismatch**；
     每条写 `conversion.jsonl`（identity、source sha、png 相对路径、png sha、width、height、rgba sha）。
3. **资产命名（pack-qualified，禁 basename）**：`/Game/Replica/Textures/<Bucket>/<dirs>/<stem>__<ext>`
   - `<Bucket>`：PAK 记录 = PAK 名去扩展名（`Map`/`Character`/`monster`/`Effect`/`NPC`/`Pet`/`Titan`）；
     松散记录 = `Loose`。
   - 路径与文件名只保留 `[A-Za-z0-9_-]`，其余逐字符替换为 `_`；扩展名小写作为 `__<ext>` 后缀。
   - 该规则已实测 7,135 条零碰撞、最长 48 字符；仍保留碰撞守卫：目标已存在且 identity/哈希不同 → **失败中止**，
     不得覆盖。映射表（identity → object path → 哈希）写 `Saved/ReplicaTexture/assets.jsonl`。
4. **试点**：先导 12 个覆盖三类容器、两种 DDS profile、非方图、带透明（DXT1 透明模式）的资产；
   用官方 `UTextureExporterPNG` 导出并核对；试点 12/12 通过才进批量。
5. **批量导入**：每 250–300 个一批，`UAssetImportTask` 显式 `factory=unreal.TextureFactory()`（不走 Interchange 默认），
   `destination_path`/`destination_name` 按步骤 3，`automated=True`、`save=True`、`replace_existing=False`；
   `compression_settings` 用引擎默认（`TC_Default`，平台压缩不在本卡验收），
   `mip_gen_settings=TMGS_NO_MIPMAPS`（只要 base），`srgb=True`，`bCreateMaterial=False`。
   每批结束保存并追加 ledger；中途失败允许重跑（已存在且哈希一致则跳过）。
6. **全量核验**：`replica_texture_verify.py` 只按 ledger 枚举，用 `unreal.Exporter.run_asset_export_task`
   + `unreal.TextureExporterPNG` 把每个资产 source mip0 导出为临时 PNG，再用纯 stdlib PNG 解码
   比对 `rgba_sha256`；同时扫 `/Game/Replica/Textures` 计缺失/多余/重名与误建的 Material 资产。
7. **幂等**：清空临时导出目录后重跑步骤 5+6；`RERUN_CHANGED: 0`，`LEDGER_SHA256` 与首轮一致。
8. **收尾**：只写本卡结果与 `Docs/NEXT-SESSION.md`、`current.json`，`git commit`；截图/关卡不动。

## 验收命令与期望

```bash
py Tools/preflight.py                          # 前置：不得输出 PREFLIGHT: blocked
bash Tools/uepy.sh Tools/replica_texture_import.py --verify-inputs
# TEXTURE_RECORDS: 7135
# INPUT_HASH_MISMATCH: 0
# INPUTS: PASS

bash Tools/uepy.sh Tools/replica_texture_import.py --convert
# CONVERTED_PNG: 7135/7135
# CONVERSION_RGBA_MISMATCH: 0
# CONVERSION: PASS

bash Tools/uepy.sh Tools/replica_texture_import.py --import
# IMPORTED: 7135/7135
# IMPORT_FAILED: 0
# MATERIAL_ASSETS_CREATED: 0
# IMPORT: PASS

bash Tools/uepy.sh Tools/replica_texture_verify.py
# ASSETS: 7135   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
# SOURCE_RGBA_MISMATCH: 0
# LEDGER_SHA256: <首轮值>
# TEXTURE_IMPORT: PASS

bash Tools/uepy.sh Tools/replica_texture_import.py --import
bash Tools/uepy.sh Tools/replica_texture_verify.py
# RERUN_CHANGED: 0
# LEDGER_SHA256: <与首轮相同>
# TEXTURE_IMPORT: PASS
```

失败时保留真实 FAIL 与计数；不得删行、不得改期望值。

## 覆盖范围与盲区

- 覆盖：7,135 条身份/载荷哈希、base surface 的 RGBA8 逐字节相等、资产数量与命名唯一性、
  导入幂等、无材质资产副作用。核验用的是**官方导出器的 Source mip0**，与平台压缩数据无关。
- 盲区：平台 mip 数据（BC1/BC3/BC7）未逐字节核对；mip 链未导入（只到 base，符合派工前置）；
  sRGB/TextureGroup/LODGroup 语义未设置也未被证明；材质/模型/地图/UI 的贴图绑定未建立；
  未做渲染或原作画面对照；`Loose` 桶只是路径分类，不是运行时加载证明。
- 7,135 条中若出现官方导入器无法处理的单条记录，必须记 `BLOCKED_RECORDS` 并交回研究侧，
  不得用降采样/换格式掩盖。

## 两轮回退（止损）

同一问题（同一记录、同一哈希/导入症状）两轮没有新证据即停：写卡点报告（官方路径、命令、
证据、怀疑原因 A/B/C），并**整批回退**：
删除 `/Game/Replica/Textures` 整棵子树与 `Saved/ReplicaTexture/**`，用资产注册表确认该子树为空
（`Content/` 不入库，`git status` 看不到资产），在 `Docs/NEXT-SESSION.md` 记“已回退+原因”。
**禁止留下半批资产**——半批会让计数永久失真。
禁止用非官方绕路（Pillow 转换、手写 .uasset、Interchange 默认路径重试）掩盖失败。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json` 再 `git commit`；未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（2026-12-11 完成，工程侧）

**状态：完成。** 7,135 张 base surface → PNG → `UTexture2D` 全部通过；重复导入/核验幂等。
新增工具：`Tools/replica_texture_png.py`（纯 stdlib 解码 + PNG 编解码 + 账本）、
`Tools/replica_texture_import.py`、`Tools/replica_texture_verify.py`。本地中间物在
`Saved/ReplicaTexture/**`（PNG、ledger、导出核验图），资产在 `/Game/Replica/Textures/**`（不入库）。

### 与卡片的偏差（均有证据，期望值未改）

1. **执行入口**：`Tools/uepy.sh` 只把代码文件转成 `run_python(code)`，不支持脚本 argv
   （`-*` 会 `die`），所以模式与每批数量放在 `Saved/ReplicaTexture/command.json`
   （如 `{"mode": "convert", "limit": 600}`）。直接 `py Tools/replica_texture_import.py --convert` 仍可用。
   验收输出行不变。
2. **命名规则对韩文产生 1 处碰撞**：卡里写的“逐字符替换为 `_`”会把
   `monster.pak#72:녹림도_하급.tga` 和 `#73:녹림도_중급.tga` 都压成 `________tga`（实测，非推测）。
   owner 在会话里选定：非 ASCII 字符编码为 `u<hex>`（如 `uB179uB9BCuB3D4__uD558uAE09__tga`），
   其余 7,131 条仍按卡的规则。结果 `DUPLICATE_PATHS: 0`，最长资产路径 71 字符
   （卡里的“48”应指资产名/逻辑名，不是含 `/Game/...` 的全路径）。
3. **PNG 必须带 `.png` 扩展名**：第一次转换按 object path 去掉了扩展名，`TextureFactory` 按文件
   扩展名选导入器，扩展名缺失时 `import_asset_tasks` 不报错、`imported_object_paths` 为空
   （pilot 12/12 全失败）。去掉该问题后 12/12 PASS。转换账本已整体重跑，旧的无扩展名文件已删除。
4. **官方导出器的目标文件探测**：`UExporter::RunAssetExportTask` 在 `replace_identical=false`
   时会先 `LoadFileToArray` 读目标文件比较（引擎源码 `Runtime/Engine/Private/UnrealExporter.cpp:400-410`），
   首次导出目标不存在 → 每张一条 `LogStreaming: Warning: Failed to read file`（实测 7,136 条，
   preflight 因此 blocked）。现在两个工具都设 `task.replace_identical = True`、并保留导出文件，
   单资产测试与完整第三轮均 **0 新警告**。
5. **导出循环禁用 `collect_garbage`**：verify 在 4,500+ 处两次 `EXCEPTION_ACCESS_VIOLATION`
   （同址 `0x7465736c6f18`，`Saved/Crashes/UECC-Windows-*` 有记录）。移除每 100 次的
   `unreal.SystemLibrary.collect_garbage()` 后 7,135 全过，工作集稳定在 5.0 GB 左右。
   这是 observed：崩溃与 GC 的相关性有两次证据，但没有最小复现，未写成规则。

### 验收（可复制，均已实跑）

```bash
# command.json 见上；每条命令前把 mode 写成对应值
bash Tools/uepy.sh Tools/replica_texture_import.py            # mode=verify-inputs
# TEXTURE_RECORDS: 7135 / INPUT_FILE_MISSING: 0 / INPUT_HASH_MISMATCH: 0 / INPUTS: PASS

bash Tools/uepy.sh Tools/replica_texture_import.py            # mode=convert, limit=600（循环到完）
# CONVERTED_PNG: 7135/7135 / CONVERSION_RGBA_MISMATCH: 0 / CONVERSION: PASS

bash Tools/uepy.sh Tools/replica_texture_import.py            # mode=names
# NAMED_ASSETS: 7135 / DUPLICATE_PATHS: 0 / LONGEST_ASSET_PATH: 71 / NAMING: PASS

bash Tools/uepy.sh Tools/replica_texture_import.py            # mode=pilot
# PILOT: 12/12 / PILOT: PASS（12 条含 loose+6 个 PAK 桶、DXT1 transparent、BGRA8888、
#                             BGR24、BGRA32、TIFF 3/4 样本、非方图 565x14/48x16/40x20）

bash Tools/uepy.sh Tools/replica_texture_import.py            # mode=import, limit=250（循环到完）
# IMPORTED: 7135/7135 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS

bash Tools/uepy.sh Tools/replica_texture_verify.py            # mode=verify, limit=250（循环到完）
# ASSETS: 7135   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
# SOURCE_RGBA_MISMATCH: 0
# RERUN_CHANGED: 0
# LEDGER_SHA256: fb3d44660b583c19910db3561bd6edc9e96bf63d22031d4286e23f31defdc2ca
# TEXTURE_IMPORT: PASS

# 幂等重跑：import 一次 -> 0 新导入 / 7135 skipped；verify 再跑完整一轮 -> RERUN_CHANGED: 0、同一 LEDGER_SHA256
bash Tools/uepy.sh Tools/replica_texture_import.py            # mode=import
# RUN_IMPORTED: 0 / SKIPPED_EXISTING: 7135 / IMPORTED: 7135/7135 / IMPORT_FAILED: 0 / IMPORT: PASS
```

### 覆盖与盲区（补充）

- 额外覆盖：官方导出 Source mip0 为 **G8（灰度）PNG** 的资产（如 `Titanlogo_black__dds`）按
  R=G=B、A=255 展开后仍与 census 哈希一致；PNG 解码支持 color type 0/2/4/6 + 五种 filter。
- 盲区（新增）：DXT1 的“非 4 倍尺寸裁剪”分支在本批数据中**没有样本**（实测只有 8 条 w/h 非 4 倍数，
  且全是 TGA/TIFF），该分支未被执行；平台压缩数据（BC1/BC3/BC7）仍未核对；sRGB/TextureGroup/
  LODGroup 仍未设置也未被证明；材质/模型/地图/UI 绑定未建立；未做渲染对照。
- 环境副作用：导入 7,135 个资产后编辑器启动扫描变慢（Content 增加约 2 GB 资产，不入库）；
  `Saved/ReplicaTexture` 约 2 GB（PNG + 导出件），按清理规则属于“到点算一次”，未删。
