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

## 4. 还没钉死的部分（必须保留）

1. **TIF 行翻转之后的 D3D 上传**：本次反编译证明 `0x6400ba70` 在载入 TIF 时翻转行；`FUN_64011280` 把该缓冲交给
   `FUN_64010990` 创建纹理，但 `FUN_64010990` 未成功完整反编译，尚未逐行证明上传阶段没有第二次翻转。
   旧已验收 `jp_light00`/`n_grass_002` 是 TIF + `1-raw` 且被 owner 接受，新的 pre-fix raw 被 owner 指出问题；
   固定客户端翻转代码与这两条独立现象一致，但**还没有 CN2025 客户端同机位参考帧**做最终像素级确认。
2. **alpha/masked**：固定客户端 TIF 分支在参考源 `texture_manager.cpp` 中设置 `TEX_FLAG_ALPHA_OPASITY`；
   本卡未在固定 DLL 中逐条重证 `MaterialManager`/`PLMeshObject` 的 alpha test/blend 状态。新材质仍按
   `M_Map17_Masked` / clip 200/255，旧主图 `jp_light00` 是 opaque（旧 Pillow 丢 TIF alpha）。**本卡解决的是
   TIF 身份 + UV V，不把 alpha 说成已彻底解决**；如果灯/草的透明边缘仍与客户端不同，需单独查 fixed alpha 路径/参考帧。
3. **其它 91 个 `.tga` 槽**：本次没有逐槽核对其客户端 DDS/TGA 身份与 V 方向；当前仍 raw，新材质优先绑 DDS
   （客户端 TGA 分支也是先 DDS 后 TGA）。旧验收/新管线在多数平铺纹理上无法用肉眼区分，不等于已验证。
4. `test4.TIF` 固定载荷无文件，`MI_unresolved` 不是原貌；本卡未改变这个已知缺口。
5. 旧主图不是客户端真源；这次证明了“旧验收的 10 个 TIF 槽本来就不对”。后续文档不能再把旧验收当最终标准。

## 5. 复现命令（研究区只读）

```powershell
$env:GHIDRA_HOME='C:\Tools\ghidra_12.2\ghidra_12.2_PUBLIC'
$env:JAVA_HOME='C:\Tools\jdk25\jdk-25.0.5.1+2'
$env:PATH="$env:JAVA_HOME\bin;$env:PATH"
& "$env:GHIDRA_HOME\support\analyzeHeadless.bat" `
  C:\Users\tk\Desktop\lingxujie\Saved\scratch\ghidra_renderer Renderer1 `
  -import C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll -overwrite `
  -scriptPath C:\Users\tk\Desktop\moxiang-study\Tools\ghidra `
  -postScript DecompileFunctions.java 6400ba70 64013670 64010990
# 运行输出（本地 Saved/scratch）：FUN_64013670 的 TIF 分支；FUN_6400ba70 的行翻转循环。
# 固定 DLL SHA-256 必须为 75d65e76…c91ff70；研究区 Reports/pe-validation.json 有同值。
```

客户端 TIF 数据/材质台账复现（纯数据）：

```powershell
py Tools\replica_map_materials.py --verify-inputs   # 13 resolved TIF + 1 unresolved test4; 35/69 -> __tif
py Tools\replica_map_materials.py --plan
py Tools\replica_map_convert.py --convert            # ledger 1b03013c…
py Tools\replica_map_convert.py --verify            # PASS
```
