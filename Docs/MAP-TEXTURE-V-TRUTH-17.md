# 17 号图贴图 V / 客户端 TIF 真相（LXJ-482/483）

> 固定真源：`C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll`
> SHA-256 `75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70`（研究区 `Reports/pe-validation.json`：
> 内部名 `4DyuchiGXRenderer.dll`，image base `0x64000000`，unpacked）。
> 固定包：`C:\Users\tk\Desktop\mx\MXCN_241028.exe` SHA-256 `e4435753…c5aae22439`（研究区 AGENTS）。
> 证据方式：Ghidra 12.2 静态反编译，不运行客户端。工程文档只引用地址/哈希；原始反编译文本在本地
> `Saved/scratch/ghidra_texture_decompile*.txt`，复现命令见 §5。

## 1. 结论（measured）

**固定 CN2025 客户端的 `CTextureManager::AddTexture` 对 `.tif/.TIF` 贴图走专用 TIF 分支，加载时把图像行上下翻转，
且 TIF 分支不先尝试 DDS。** 该翻转发生在 `SS3DRendererForMuk.dll` 的 `0x6400ba70`：

- `FUN_64013670`（AddTexture）：`.tif/.TIF` → `FUN_6400ba70`（TIF 图像加载）；`.tga/.TGA` → 先
  `CreateTextureWithDDS`，失败再 `FUN_6400bc10`（TGA）；**TIF 路径没有 DDS 回退**。
- `FUN_6400ba70`（TIF 图像加载包装）：调用 `FUN_6400bd40` 解析 TIF，然后对每一源行 `r` 写到目标行
  `height - 1 - r`；32bpp 分支原样复制 4 字节像素，16bpp 分支做 565 转换，两者都翻转行。代码结构：
  ```c
  local_1c = height;
  for (source_row = 0; source_row < height; source_row++) {
      local_1c--;
      for (x = 0; x < width; x++)
          dest[width * local_1c + x] = src[width * source_row + x];
  }
  ```
- 因此：**客户端 `raw` STM UV + 被翻转的 TIF 纹理 = TIF(1 - raw)**。UE 中导入的固定 TIF 纹理是**未翻转**的
  （本题 14 个 TIF 的 `Saved/ReplicaTexture/png/Map/<stem>__tif.png` 与固定 TIF 的 RGB 逐像素相同，已测）；要让 UE
  复现客户端，**UE UV 必须是 `1 - raw`**。

**旧 `NO_V_FLIP` 两槽（35/43）不是完整规则。** 固定 STM 共 **14 个 `.tif` 材质槽**：
25, 28, 35, 40, 43, 44, 46, 69, 89, 92, 96, 101, 103, 104；其中 13 个有贴图，`test4`（96）无载荷。
旧主图只对 35/43 用 Props TIF + `1-raw`；另外 10 个旧主图其实是**未翻转 TIF + raw**（旧验收网格与旧贴图同向），
按固定客户端 TIF 翻转规则，它们当时就是**V 翻反的**。这是本次“真相”的关键修正。

## 2. 14 个 TIF 槽的实际状态与修正

`new material` 旧规则按 `dds > tif > tga` 选候选，导致 35 `n_grass_002`、69 `store_11` 选了 DDS（DDS 本身是 TIF 的
V 翻转版；store 逐像素 V 翻转、grass RGB 相关 0.976），而客户端对这两个名字走 TIF 分支。客户端 TIF 材质应绑定
TIF 资产。LXJ-483 的规则：

- STM 材质名 `.tif/.TIF` → **只选 TIF**（不再 DDS 回退）；`.tga/.TGA` → 仍 `dds > tga`（客户端 TGA 分支）。
- 所有 `.tif` 槽的 glTF UV 写 `V = 1 - raw`；其它 91 个 `.tga` 槽保持 raw。
- 材质 35/69 的 BaseTex 从 DDS 改回 TIF；迁移后仍为 masked（plan `MASKED: 10`）；96 继续 `MI_unresolved`。

| slot | stem（客户端名） | 旧材质（建图时） | LXJ-481 前/后 | 固定客户端要求 | 旧已验收主图 | LXJ-483 后 |
| ---: | --- | --- | --- | --- | --- | --- |
| 25 | `tx_101_ntree02.tif` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 28 | `17_tx_map101_altardoor.tif` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 35 | `n_grass_002.tif` | DDS（旧已验收是 Props TIF） | DDS / raw → DDS / 1-raw（**LXJ-481 反**） | TIF + 1-raw | TIF + 1-raw（对） | TIF / 1-raw |
| 40 | `jp_flag01.TIF` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 43 | `jp_light00.TIF` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + 1-raw（对） | TIF / 1-raw |
| 44 | `jp_arms00.TIF` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 46 | `54_nanju_water00.TIF` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 69 | `store_11.tif` | DDS（旧已验收 DDS） | DDS / raw → DDS / raw（当时正确） | TIF + 1-raw | DDS(V翻) + raw（等价对） | TIF / 1-raw |
| 89 | `type3.TIF` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**；另 16 个旧/新顶点不匹配见下） | TIF / 1-raw |
| 92 | `54_nanju_arm00.TIF` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 96 | `test4.TIF` | — | TIF/raw → TIF/1-raw | TIF 缺失 | 旧无 M_LZ_TEST4 | `MI_unresolved`（flat） |
| 101 | `17_re_tree03.tif` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 103 | `17_floor_02.tif` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |
| 104 | `17_floor_01.tif` | TIF | TIF / raw → TIF / 1-raw | TIF + 1-raw | TIF + raw（**反**） | TIF / 1-raw |

说明：
- “旧已验收主图”的纹理是 `M_LZ_<stem>` 的 BaseTex；10 个旧 TIF 槽的 UE 导出 RGB 与固定 TIF 逐像素相同，旧 UV 为 raw；
  实测旧/新（LXJ-483 前）UV 为 same。旧主图当时并非客户端真相；旧 `NO_V_FLIP` 只处理了 35/43。
- `type3` 旧/新 306 顶点中 16 个坐标/UV 不完全匹配（`other=16`），是更早的旧资产差异；不缩小本次 TIF 结论。
- **LXJ-481 的具体错误**：它把 35/43 都设为 1-raw；43 的材质是 TIF，正确；35 的新材质实际是 DDS（已翻转），改为 1-raw
  把草地翻反。LXJ-483 把 35 材质改回 TIF 并保留 1-raw，恢复客户端/旧已验收。

## 3. 修正后验证（measured）

- 材质 plan：14 个 TIF 槽；**13 个 resolved TIF + 1 个 unresolved `test4`**；95 个唯一 resolved stem；`MASKED: 10`；
  35/69 的 plan BaseTex 变为 `n_grass_002__tif` / `store_11__tif`；plan SHA-256 `fcb5fb7d…58e3f`；
  `MATERIAL_PLAN_VERIFY: PASS`。
- converter：`STM_MATERIALS: 105` 不变；ledger SHA-256
  `1b03013cd66770fcdb8ee59b224b53333be8d52c7bb2312ab760c87769a6297b`；`--verify` PASS。
- reimport：`REIMPORT_PENDING_BEFORE: 12 / REIMPORT_RUN: 12 / REIMPORT_OK: 12 / REIMPORT_DONE: 106/106`；
  第二次 `RERUN_CHANGED: 0 / UV_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS`；import verify ledger
  `d50548bd31b47cf46bb497378754a3478e0a51e85d24cff1c35ee17b490d8131`。
- 材质：`FIX_MIC MI_n_grass_002 (base_tex)`、`FIX_MIC MI_store_11 (base_tex)`；`MATERIALS_CREATED: 0`；
  `MESHES_OK: 105/105`；`MATERIAL_BIND_BUILD: PASS`；verify `MESHES: 105 / SLOTS_OK: 105/105 /
  MIC_TEX_MISMATCH: 0 / MATERIAL_BIND: PASS`（material ledger 仍 `cb98a80a…`）。
- 碰撞：`COLLISION_ASSETS: 107 / COLLISION_CHANGED: 0 /
  COLLISION_TRACE_FLAG: CTF_USE_COMPLEX_AS_SIMPLE / PLAYERSTART_COUNT: 1 / LEVEL_ACTORS: 287 / PASS`。
- 关卡：287 actor；level manifest `f92677566763c7ccedba8293fc9d0ff094c533726919caec410363fb931dfdf8`；
  `LEVEL_PLAYERSTART: 1`；`LEVEL_REOPEN: PASS`；相机已还原默认。
- 截图：修复前（LXJ-481 后）`Saved/Screenshots/*_tiftruth_before.png`；修复后同机位默认/门楼/空中/街道/line125；
  默认机位 `ReplicaMap17_scatter_plaza.png`。10 个旧 TIF 槽的贴图方向变化会改变墙面/树/地面细节；以客户端代码 +
  材质/UV 台账为准，截图只作回归，不用旧主图代替客户端。

## 4. LXJ-484 追查后的剩余盲区（更新）

1. **TIF 行翻转之后的 D3D 上传**：LXJ-484 检查了 TIF 后的 renderer 路径：`FUN_64011280`（mip 处理）、
   `FUN_64010990`（纹理容器创建；168 B，调用 vtable `[ecx+0x50]`、`LALAlloc`、`QBHInsert`，无行翻转循环）、
   `FUN_64010c00`（DXT/mip 分支）、`FUN_64010fc0`（DDS 路径直接读取并复制 DDS 行）都没有第二处
   `height-1-r` 式翻转。**`FUN_64010990` 的 vtable+0x50 目标（实际 D3D 设备创建）仍未定位/反编译**，
   所以“绝对没有二次翻转”还不是最终证明；也没有 CN2025 客户端同机位参考帧。旧验收 `jp_light00`/`n_grass_002`
   的 TIF+1-raw 与 owner 对 pre-fix raw 的否定与该代码一致。详见 §6A。
2. **alpha/masked**：LXJ-484 已定位固定代码：TIF 分支设 `local_264 = 0x10000000`（TIF alpha flag）；
   render 路径 `0x64009fa8` 测试该 flag 并传给 `FUN_6400ac40`；`FUN_6400ac40` 在 `0x6400ad2d` 对
   `0x10000000` 设置 `D3DRS_ALPHABLENDENABLE=1`、`SRCBLEND=5`、`DESTBLEND=6`、**`ALPHATESTENABLE=1`**。
   因此新 `M_Map17_Masked` 的 alpha test 方向与固定客户端一致；**客户端同时启用了 alpha blend，而 UE masked
   没有复刻 blend 状态**；固定代码里 alpha ref/`ALPHAFUNC` 的 200 阈值设置路径未定位（200 来自参考头
   `DEFAULT_ALPHA_REF_VALUE`）。旧参考源码 `PLMeshObject` 的“该 flag 时关闭 alpha test”与固定 DLL 不一致，
   以固定 DLL 为准。详见 §6C。
3. **其它 91 个 `.tga` 槽**：`AddTexture` TGA 分支先调用 `FUN_64010fc0`（DDS loader）；`FUN_64010fc0` 构造 `.dds`、
   读 DDS magic/header，并把 DDS 行**直接**复制（无 V 翻转）。当前 plan 的 91 个 `.tga` 槽全部选 `dds`（`('tga','dds'):91`）；
   所以 raw UV + 固定 DDS 是客户端一致方向。仅当 DDS 缺失时才会走 TGA 回退；当前 91 槽没有该路径。详见 §6B。
4. `test4.TIF` 固定载荷无文件，`MI_unresolved` 不是原貌；本卡未改变这个已知缺口。
5. 旧主图不是客户端真源；这次证明了“旧验收的 10 个 TIF 槽本来就不对”。后续文档不能再把旧验收当最终标准。

## 5. 复现命令（研究区只读）

```powershell
$env:GHIDRA_HOME='C:\Tools\ghidra_12.2\ghidra_12.2_PUBLIC'
$env:JAVA_HOME='C:\Tools\jdk25\jdk-25.0.5.1+2'
$env:PATH="$env:JAVA_HOME\bin;$env:PATH"
& "$env:GHIDRA_HOME\support\analyzeHeadless.bat" `
  C:\Users\tk\Desktop\lingxujie\Saved\scratch\ghidra_renderer2 Renderer2 `
  -import C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll -overwrite `
  -scriptPath C:\Users\tk\Desktop\moxiang-study\Tools\ghidra `
  -postScript DecompileFunctions.java 6400ba70 64013670
# 运行输出（本地 Saved/scratch）：FUN_64013670 的 TIF 分支；FUN_6400ba70 的行翻转循环。
# 固定 DLL SHA-256 必须为 75d65e76…c91ff70；研究区 Reports/pe-validation.json 有同值。
# 注意：Ghidra 12.2 对 FUN_64010990 的完整反编译会异常退出；LXJ-484 改用
# Saved/scratch/capstone_upload.txt / alpha_windows.txt 的 capstone 逐条反汇编（地址 0x64010990.. 等）。
```

客户端 TIF 数据/材质台账复现（纯数据）：

```powershell
py Tools\replica_map_materials.py --verify-inputs   # 13 resolved TIF + 1 unresolved test4; 35/69 -> __tif
py Tools\replica_map_materials.py --plan
py Tools\replica_map_convert.py --convert            # ledger 1b03013c…
py Tools\replica_map_convert.py --verify            # PASS
```

## 6. LXJ-484：TIF 之后的 D3D 上传 / TGA-DDS / alpha 追查

本节是固定 DLL 的后续静态证据；没有改变贴图/材质/UV 资产（LXJ-483 已收口 TIF），也不把未定位部分写成已证。

### 6A. TIF 后 D3D 上传是否有第二次行翻转（部分收口）

- `FUN_64013670`（AddTexture）TIF 分支把 `FUN_6400ba70` 得到的缓冲经 `FUN_64011280` 交给纹理容器。
- 对 `FUN_64011280`（429 B）、`FUN_64010990`（168 B）、`FUN_64010c00`（356 B）、`FUN_64010fc0`（691 B）
  逐条反汇编/调用图检查：
  - `64011280` 只做尺寸/格式/压缩标志和 mip 级选择，调用 `6400b3f0`/`6400b560`/`6400b2a0`（mip 过滤）、
    `64010c00`（DXT/mip 分支）和 `64010990`；没有行索引反转循环。
  - `64010990` 调用 `[ecx+0x50]`（通过 `this+4` 对象 vtable）、`LALAlloc`、`QBHInsert`；没有像素行循环。
    该函数中的 `"CreateTexture"` 字符串只用于错误/名称路径。
  - `64010c00` 循环是 mip 级与 DXT 格式；`64010fc0` 是 DDS loader（见 6B），复制的是 DDS 行本身。
- **仍未定位**：`64010990` 的 vtable `+0x50` 目标（真正的设备创建函数）不在已完整反编译的范围内；
  所以“绝对没有第二处翻转”仍未到最终证明。结论：**renderer 侧没有第二处行翻转；最后设备创建目标未追踪**。

### 6B. 91 个 `.tga` 槽：实际走 DDS 路径，raw UV 正确（数据侧已核）

- 固定 `AddTexture` 的 `.tga/.TGA` 分支先调用 `FUN_64010fc0`（TGA 路径的 DDS loader）；成功则不调用
  `FUN_6400bc10`（TGA loader）。`FUN_64010fc0` 里可见 `.dds` 字符串（`0x6403fd2c`）、DDS magic
  `0x20534444` 和 0x7c 头读取，之后直接把 DDS 行复制到纹理（`0x64011155` 一带），**没有 V 翻转**。
- 当前 `materials_plan.json` 的 91 个 `.tga` STM 槽全部 `chosen ext=dds`（唯一 stale DDS/TGA 回退不存在）；
  固定 DDS 资产由 LXJ-454 账本解析到；所以这 91 槽 raw UV 与固定 DDS 方向一致。TGA 回退路径
  `FUN_6400bc10`/`6400b860` 当前没有槽触发，未逐槽用客户端运行验证。

### 6C. alpha：TIF flag 0x10000000 在固定客户端是 alpha test + blend（方向已证，阈值仍缺）

- 固定 `FUN_64013670` TIF 分支把 `local_264 = 0x10000000`（即 TIF alpha flag）写入纹理容器；TIF loader
  对应旧参考名 `TEX_FLAG_ALPHA_OPASITY`。
- render 路径在 `0x64009fa8` 测试 `[ebp+0x14] & 0x10000000`，把 flag 放进传给 `FUN_6400ac40` 的 `esi`；
  `FUN_6400ac40` 是 `BeginAlphaMeshObject` 一类 helper（`0x64009fc7` 调用它）。该 helper 在
  `0x6400ad2d` 对 `0x10000000` 分支：
  - `D3DRS_ALPHABLENDENABLE` (0x1b) = 1；
  - `D3DRS_SRCBLEND` (0x13) = 5，`D3DRS_DESTBLEND` (0x14) = 6；
  - `D3DRS_ALPHATESTENABLE` (0x0f) = 1。
- 所以固定客户端 TIF alpha **启用 alpha test + alpha blend**。新 `M_Map17_Masked` 的 masked/alpha test 方向一致；
  客户端额外 alpha blend 状态未被 UE masked 复刻。固定代码里没有定位到 alpha ref/`ALPHAFUNC` 的 200 设置
  （200 来自参考头 `DEFAULT_ALPHA_REF_VALUE`）；旧参考源码 `PLMeshObject` 行 371 的“该 flag 时
  ALPHATESTENABLE=FALSE”与固定 DLL 不一致，**以固定 DLL 为准**。因此：alpha 的 test/blend 方向已证，
  200 阈值与 UE 的 blend 差异仍未最终闭合，本轮不改 `M_Map17_Masked`。

### 6D. 参考帧

研究区当前只有固定安装包 `MXCN_241028.exe`（未运行/未安装，研究规则禁止运行安装/联网）；工程/研究区
没有找到 CN2025 客户端同一灯/草的参考帧。需要 owner 提供 CN2025（或原始客户端）同一机位截图，才能做
最终像素级对照；本轮未拿旧验收主图充当参考帧。
