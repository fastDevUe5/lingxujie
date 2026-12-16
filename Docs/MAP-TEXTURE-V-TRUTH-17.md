# 17 号图贴图 V / 客户端 TIF 真相（LXJ-482..486）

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

## 4. 剩余盲区（LXJ-485 更新）

1. **TIF 后的 D3D 上传（LXJ-485 收口）**：`FUN_64010990` 的 vtable `+0x50` 目标是
   **d3d8.dll 的 `IDirect3DDevice8::CreateTexture`**（不是本 DLL 内的设备创建函数）。`CreateTexture`
   只分配纹理，7 个参数不含像素数据；像素行由 `FUN_64010c00` 顺序复制、DDS 由 `FUN_64010fc0` 直读，
   都没有第二处 `height-1-r`。所以“TIF 后无第二次行翻转”已收口；详见 §7A。旧验收 `jp_light00`/`n_grass_002`
   的 TIF+1-raw 与 owner 对 pre-fix raw 的否定与该代码一致。
2. **alpha/masked（LXJ-485 定位阈值路径；LXJ-486 已按客户端 flag 改分类）**：固定 TIF 分支设 `local_264 = 0x10000000`；
   `FUN_64011f80` 把 TIF diffuse 纹理 flag 传播到材质 dwAlpha；render 路径 `0x64009fa8` 测试该 flag 后
   传给 `FUN_6400ac40`，后者在 `0x6400ad2d` 设置 `ALPHABLENDENABLE=1`、`SRCBLEND=5`(SRCALPHA)、
   `DESTBLEND=6`(INVSRCALPHA)、`ALPHATESTENABLE=1`。alpha 阈值：构造 `FUN_6400fe00` 在 `0x64010108`
   写 `[renderer+0x9f74]=200`；setter `FUN_6400c530`（vtable `+0x140`）设 `ALPHAREF=val&0xff`、
   `ALPHAFUNC=5`(D3DCMP_GREATER)；由 init/reset 例程 `FUN_6400d3a0` 调用（0x6400d5ef），不在 per-material 改。
   `M_Map17_Masked` 的 `Masked` + `OpacityMaskClip=200/255` 与客户端 test 方向一致（只在 alpha==200 差一档）；
   **客户端额外 alpha blend 未复刻**。LXJ-485 发现客户端对所有 TIF diffuse 材质都加该 flag，而当时 plan 的
   13 个已解析 TIF 槽里只有 10 个 masked；**46/103/104 仍是 base，与客户端不符**。LXJ-486 已按客户端 flag
   把 13 个 resolved TIF 槽全部改为 masked（46/103/104 的 MIC parent 改 Masked）；blend 仍未复刻。详见 §7B/§8。
3. **其它 91 个 `.tga` 槽**：`AddTexture` TGA 分支先调用 `FUN_64010fc0`（DDS loader）；`FUN_64010fc0` 构造 `.dds`、
   读 DDS magic/header，并把 DDS 行**直接**复制（无 V 翻转）。当前 plan 的 91 个 `.tga` 槽全部选 `dds`（`('tga','dds'):91`）；
   所以 raw UV + 固定 DDS 是客户端一致方向。仅当 DDS 缺失时才会走 TGA 回退；当前 91 槽没有该路径。详见 §6B。
4. `test4.TIF` 固定载荷无文件，`MI_unresolved` 不是原貌；本卡未改变这个已知缺口。
5. 没有 CN2025 客户端同机位参考帧；需 owner 提供才能做 alpha/blend 的像素级验证。详见 §7C。
6. 旧主图不是客户端真源；这次证明了“旧验收的 10 个 TIF 槽本来就不对”。后续文档不能再把旧验收当最终标准。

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

## 7. LXJ-485：三项收尾（D3D8 CreateTexture / alpha ref 200 / 参考帧与 test4）

本节只补固定客户端证据；没有改贴图、材质、UV 或关卡资产。证据级别：measured（静态指令/接口布局/数据台账）。
固定 DLL 仍为 SHA-256 `75d65e76…c91ff70`。

### 7A. A 尾巴：vtable +0x50 = `IDirect3DDevice8::CreateTexture`（收口）

- 固定 DLL 的图形导入只有 `d3d8.dll` 的 `Direct3DCreate8`（IAT `0x6403f2fc`），没有 D3D9。
- `FUN_64010990` 在 `0x640109be` 是 `call dword ptr [ecx + 0x50]`；调用前压入 7 个参数，成功/失败路径用
  `CreateTexture` 字符串（`0x6403fd10`，已核字节）。参数顺序为 `width,height,levels,usage,format,pool,&out`。
- `IDirect3DDevice8` 接口（D3D8）自 0 起索引：`CreateTexture`=20 → **+0x50**；`SetRenderState`=50 → **+0xC8**；
  `SetTextureStageState`=63 → **+0xFC**；`DrawIndexedPrimitive`=71 → **+0x11C**；`SetVertexShader`=76 → **+0x130**；
  `SetStreamSource`=83 → **+0x14C**；`SetIndices`=85 → **+0x154**。固定 DLL 的 render 路径正好以这些偏移调用
  （`0x6400ac96`、`0x6400acd8`、`0x64009f4b`、`0x64009f64` 等），参数个数/状态值（0x0F/0x13/0x14/0x1B）与 D3D8
  常量吻合。接口声明参考：Wine [`d3d8.h`](https://cdn.jsdelivr.net/gh/wine-mirror/wine@master/include/d3d8.h)
  （与 MS D3D8 接口同序）与 [`d3d8types.h`](https://cdn.jsdelivr.net/gh/wine-mirror/wine@master/include/d3d8types.h)（常量/枚举值）。
- 结论：**vtable +0x50 不是内部设备创建函数，而是系统 `d3d8.dll` 的 `IDirect3DDevice8::CreateTexture`**。
  它只分配纹理（7 个参数没有像素数据），不可能翻转行。像素上传全部在 renderer 里：`FUN_64010c00` 的锁面→
  逐行复制循环（`0x64010ce6..0x64010d16`）源指针 `+= bpp*width`、目标 `+= pitch`，同向；`FUN_64010fc0`
  直读 DDS 行（§6B）；TIF 唯一行翻转仍是 `FUN_6400ba70`。因此 **“TIF 后无第二次翻转”收口**。
- 盲区：未反编译系统 d3d8.dll（按 COM/API 契约它不接收像素行）；本结论不需要它。

### 7B. alpha ref 200 / ALPHAFUNC 与 alpha blend（C 收口，资产不动）

- TIF flag 到达材质：`FUN_64013670` TIF 分支写 `local_264=0x10000000` 到纹理容器（字段由
  `FUN_64006020` 从 container `+0x28` 复制到 handle `[2]`）；材质构建 `FUN_64011f80` 在
  `0x640120fe..0x64012110` 检查 `param_1[2] & 0x10000000`，把 `param_1[0x1b]`（材质 dwAlpha）OR 上
  `0x10000000`。render 路径 `0x64009fa8` 测试 `[ebp+0x14]&0x10000000`，再交给 `FUN_6400ac40`。
- `FUN_6400ac40`（`0x6400ad2d` 分支）：`D3DRS_ALPHABLENDENABLE(0x1B)=1`、`D3DRS_SRCBLEND(0x13)=5`
  (`D3DBLEND_SRCALPHA`)、`D3DRS_DESTBLEND(0x14)=6` (`D3DBLEND_INVSRCALPHA`)、`D3DRS_ALPHATESTENABLE(0x0F)=1`。
- **ALPHAREF=200 路径（本轮定位）**：
  - `FUN_6400fe00`（renderer 构造）在 `0x64010108` 写 `[renderer+0x9f74]=0xC8`（Ghidra `param_1[0x27dd]=200`）；
  - `FUN_6400c530`（renderer vtable `+0x140`）设设备 `D3DRS_ALPHAREF(24)=value&0xff`、
    `D3DRS_ALPHAFUNC(25)=5`（`D3DCMP_GREATER`），并回写 `[renderer+0x9f74]`；
  - 该 setter 只由 init/reset 例程 `FUN_6400d3a0` 末尾调用（`0x6400d5ef`，经 vtable+0x140）；`FUN_6400d3a0`
    的两个调用点是 `0x6400e0c7` 与 `0x6400f188`（设备创建/重置路径）。
  - 结论：固定 STM/PLMesh 路径的 alpha test 阈值 = **200**、比较 = **GREATER**（alpha > 200 通过）；不是
    per-material 设置。常量由 `d3d8types.h` 核对（ALPHAREF=24、ALPHAFUNC=25、D3DCMP_GREATER=5）。
  - 边界：DLL 里另一条非 STM 路径 `FUN_6401a356` 设 `ALPHAREF=0x7f`/`ALPHAFUNC=7`（GREATEREQUAL）；
    未分析它是否跨帧遗留状态（盲区）。
- 对照 UE `M_Map17_Masked`：`BLEND_MASKED` + `opacity_mask_clip_value=200/255`，`clip(mask-200/255)` 在
  alpha≥200 保留；与 client 的 `>200` 只在 alpha==200 差一档。**test 方向一致、阈值已对齐**。
- **新发现（LXJ-485 当时不改资产；LXJ-486 已改分类）**：客户端把 flag 应用到所有 TIF diffuse 材质；当时 plan 的 13 个 resolved TIF 槽里
  10 个 masked（25/28/35/40/43/44/69/89/92/101），3 个是 base：**46 `54_nanju_water00`、103 `17_floor_02`、
  104 `17_floor_01`**；按客户端这三槽同样是 alpha test+blend。105 个 STM 材质的 flag 分布为 0x1(×88)/0x101(×17)，
  全部 `TRANSP_TYPE_FILTER`、transparency=0.0；只有 TIF 纹理附加 `0x10000000`。所以 plan 的
  `masked = alpha_min<128 且 semi≤30%` 是视觉近似，不是客户端判据；修复应改用客户端 flag（LXJ-486 已完成，见 §8）。
- **alpha blend 是否复刻**：客户端在 test 后还有 `SRCALPHA/INVSRCALPHA` blend；当前 Masked 母材质没有 blend。
  UE 5.8 legacy 的 blend mode 单选（Opaque/Masked/Translucent；`EngineTypes.h`），Masked 只 clip，Translucent 才
  blend，没有官方“Masked+blend”组合。忠实复刻要把 TIF 材质改 Translucent 并在 Opacity 里手工做
  `alpha>200/255 ? alpha : 0` 的收缩，会改变深度写入/排序/光照；没有 CN2025 参考帧无法验证。
  **LXJ-485 当时不改材质**；建议 owner 拍板后另开卡，先改 46/103/104 的分类（LXJ-486 已完成分类；blend 仍未复刻）。
- 影响量（固定 TIF 解码 RGBA 的 alpha 直方图；像素数/总数）：
  - masked 10 槽中 `200<alpha<255` 的占比 0.00%–3.44%（最高 slot 69 store_11：2253/65536=3.44%）；
  - 3 个 base TIF 槽 `alpha>200` 占比：slot 46 5056/16384=30.86%，slot 103 11446/32768=34.93%，
    slot 104 5793/16384=35.36%；对这三槽而言 alpha-test 分类差异大于 blend 差异。

### 7C. 参考帧与 test4（未收口，需 owner）

- 研究区/工程没有 CN2025 客户端同机位参考帧；研究规则禁止运行安装/联网，固定客户端只作静态解包/反汇编。
  需要 owner 提供一张 CN2025 同机位场景截图（建议同时对应 `Saved/Screenshots/ReplicaMap17_scatter_plaza.png`
  视角，并给 alpha 边缘特写）才能做像素级验证。
- `test4.TIF` 仍无载荷：`Reports/image-census-records.jsonl` 无 test4 记录，固定 STM 槽 96 仍为 `MI_unresolved`；
  `py Tools\replica_map_materials.py --verify-inputs` 输出 `MATERIALS: 105 / RESOLVED: 104 / MISSING: 1
  (slot 96 test4.TIF) / INPUTS: PASS`。

### 7D. 复现（研究区只读；本地 scratch）

- Ghidra 项目 `Saved/scratch/ghidra_renderer2/Renderer2`，脚本 `Saved/scratch/ghidra/DecompileFunctions.java`；
  运行 `analyzeHeadless.bat <project> Renderer2 -process SS3DRendererForMuk.dll -noanalysis -scriptPath
  Saved/scratch/ghidra -postScript DecompileFunctions.java 64010990 64010c00 6400fe00 6400c530 6400d3a0 64011f80`
  期望看到：`640109be call [ecx+0x50]`、`FUN_6400fe00` 的 `param_1[0x27dd]=200`、`0x6400d5ef` 调
  `[eax+0x140]`、`FUN_64011f80` 的 `param_1[2]&0x10000000`。文本存 `Saved/scratch/ghidra_*.utf8.txt`。
- 字节级复核：`0x64010108` 为 `c7 86 74 9f 00 00 c8 00 00 00`（`mov dword ptr [esi+0x9f74],0xC8`）；
  `0x6403fd10` 为 ASCII `CreateTexture`；DLL IAT `0x6403f2fc` 指向 `Direct3DCreate8`。
- 数据：`py Tools\replica_map_materials.py --verify-inputs`（上面）；plan `Saved/ReplicaMapMaterials/17/materials_plan.json`
  的 `stm.rows` 里 46/103/104 `master="base"`、其余 TIF 槽 `masked=true`；13 个 TIF 槽的 alpha 直方图与计数
  来自按固定 payload 解码的脚本，输出在 `Saved/scratch/alpha_threshold_hist.txt`（本地 scratch，非入库）。
- 本轮没有改资产；没有新增关卡重建/截图。门禁记录见 NEXT-SESSION 第 526 节。

## 8. LXJ-486：按客户端 TIF flag 修正 46/103/104 的 masked 分类

- 变更：`Tools/replica_map_materials.py` 的 `build_plan()` 现在对解析成功的 STM 源名 `.tif/.TIF` 直接设
  `masked`（`source_is_tif`），不再用 alpha_min/semi 直方图；`rule.masked` 文本同步为客户端语义。保留 alpha
  统计字段与 `--verify` 数据检查；TGA、地面、摆件规则未动。3 个 MIC 的父级在运行中的编辑器内用既有
  `mode=build` / `mode=verify` 更新和读回（未关编辑器；只保存这 3 个资产）。
- 数据：`--verify-inputs`：`MATERIALS 105 / RESOLVED 104 / MISSING 1 (slot 96 test4.TIF) / INPUTS PASS`；
  `--plan`：`MASKED: 13 / PLAN: PASS`；`--verify`：`RERUN_CHANGED: 0`、
  `PLAN_SHA256: 35a57c835edffb1d9a7b048213dcbd6d8c31fd608828c877e6c0cd13dd55d9af`、
  `MATERIAL_PLAN_VERIFY: PASS`。plan 的 13 个 resolved TIF 槽全部 `masked=true`、`master="masked"`；
  91 个 TGA 槽保持 base。
- UE（运行中编辑器，仅 3 个 MIC）：`mode=build` 输出 `FIX_MIC MI_17_floor_01 (parent)`、
  `FIX_MIC MI_17_floor_02 (parent)`、`FIX_MIC MI_54_nanju_water00 (parent)`、
  `MATERIALS_CREATED: 0 / MATERIALS_EXPECTED: 104 / MESHES_SLOT_SET: 0 / MESHES_OK: 105/105 / TERRAIN_OK: 1 /
  BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS`。`mode=verify` 输出 `MESHES: 105 / SLOTS_OK: 105/105 /
  WORLDGRID: 0 / MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0 / MASTER_PROBLEMS: 0 / GROUND_PROBLEMS: 0 /
  TERRAIN_MATERIAL: PASS / ASSETS: expected=104 registry=104 missing=0 extra=0 / RERUN_CHANGED: 0 /
  MATERIAL_BIND: PASS`。Live actor 读回（`Saved/scratch/probe_after_lxj486.txt`）：
  `stm_material_046`→`MI_54_nanju_water00` parent Masked、`stm_material_103`→`MI_17_floor_02` parent Masked、
  `stm_material_104`→`MI_17_floor_01` parent Masked；三个组件 `OVERRIDE_COUNT 0`。
- 截图：`Saved/Screenshots/LXJ486/before_final/` 与 `after_final/` 是同一 `captureTransform` 的改前/改后对。
  `cam_103_top.png`、`cam_104_top.png` 改前可见两个方形 TIF 地板盖片（黄绿纹理），改后盖片按 alpha clip 被裁掉、
  露出下方地形；`cam_046_top.png` 的水面盖片在这些机位被地形/植被遮住，视觉差异不明显，靠 parent 读回确认。
  截图用 `CaptureViewport` 临时机位，未改编辑器实际相机；收尾已把实际视口还原到
  `8950,-6200,3900 yaw 0 pitch -2`（`Status.ps1` 显示 `default view: yes`）。
- 仍未闭合：alpha blend（客户端 SRCALPHA/INVSRCALPHA，201–254 半透明像素）未复刻；无 CN2025 参考帧；
  `test4.TIF` 仍无载荷。`masked` 的 alpha-test 阈值已与客户端 `ALPHAREF=200/ALPHAFUNC=GREATER` 对齐
  （UE clip 200/255 只在 alpha==200 差一档）。
