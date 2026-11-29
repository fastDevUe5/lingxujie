# 道具/植被管线规范（数据 → 模型 → 材质 → 摆放）

> 2026-11-28 起草。**每一类（草、竹、灌木、树、建筑摆件）都按这一份逐项核对**，
> 不再"看到不对就改一处"。所有结论都标出处；未核实的标 ⚠️。

---

## 0. 一句话

**一行数据（map_objects.csv）→ 一个 .mod（几何 + 材质块）→ 一张贴图（含 alpha）→ UE 资产（网格 + 材质）→ 按表摆放。**
每一环的字段和单位都在下面，按顺序核对。

---

## 1. 数据源（都在研究区，只读）

| 文件 | 内容 | 出处/工具 |
| --- | --- | --- |
| `moxiang-study/tables/map_objects.csv` | 每行一个物件：`map_id, model, flag, scale_x..z, x, y, z, rot_x..w, extra` | `Tools/parse_map_objects.py`（源格式 `<model> <flag> <sx sy sz> <x y z> <qx qy qz qw> <mode>`） |
| `moxiang-study/maps/<map>.txt` | 原始场景行（上面 CSV 的源） | 从 `.map` 场景块导出 |
| `moxiang-study/Docs/MoXiang/models/mod_materials.csv` | 每个 .mod 的材质名 + 贴图名（1–2 张）+ 三个颜色 | `Tools/mod_material_table.py` |
| `moxiang-study/resources/{tif,tga,dds}/` | 贴图源文件 | 从 pak 解包 |
| `moxiang-study/client_src/...` | 渲染源码（alpha test、UV 矩阵等） | 反汇编项目 |

## 2. `.mod` 结构（`Docs/MoXiang/models/mod-format.md`）

```
[u32 × 7] 28 字节文件头：A B C D E F G，C = 网格数
[材质块] 固定 1444 字节，tag 0x00F00000：
    +0x04 / +0x08 / +0x0C  三个颜色（0x00RRGGBB；通常 漫反射/环境/自发光）
    +0x10                  高光强度（float）
    +0x9C                  贴图 1 名字（128 字节定长，如 Pfefab_Grass_05.tif）
    +0x31C                 贴图 2 名字（间隔 640 字节）
    +0x50C                 材质名（128 字节，如 Grass_02）
[网格分块流] [u32 tag][u32 size][payload]，tag 0xF4 = 网格：
    payload+0    324 字节  前置块（网格名 + NODE_TM）
    payload+324  48 字节   网格头（+0x04 顶点数 V，…）
    顶点 V×12  float32 厘米、**Y 轴朝上**
    UV B×8、C×4、28 字节记录、u16 索引、法线 V×12
```

**已核实**：`basic_box_01.mod` raw 尺寸 140.8 × 147.9 × 149.0 cm，与 `mod-format.md` 的
`149 × 141 × 148`（W×D×H）一致，缩放矩阵 1、无旋转 → 我们的解析和单位是对的。

## 3. 贴图规则

| 项 | 规则 | 出处 |
| --- | --- | --- |
| 通道 | 叶/草/树卡片是 **32-bit TIFF**，第 4 通道就是镂空 alpha，但 `ExtraSamples=0`（未标注）→ Pillow 按 RGB 解码会丢 | 实测：`BitsPerSample=(8,8,8,8)`、`SamplesPerPixel=4`；把 tag 338 改 1 后读出 alpha，草 80% / 竹 72% 透明 |
| 转换工具 | `Tools/tif_alpha_png.py <stem...>`：改 tag 338 → 存 `Saved/converted_textures/<原名>.png`（资产名不变） | 本工程新增 |
| 客户端行为 | prop 渲染 `PLMeshObject.cpp` 用像素着色器做 **alpha test**：`dwAlphaRef = INL_GetAlphaRefVaule()`，常量 `fAlpha[7] = dwAlphaRef/255` | 源码 |
| sRGB | 颜色贴图 sRGB；alpha 通道不受 sRGB 影响 | 常规 |

## 4. 几何规则

| 项 | 规则 | 状态 |
| --- | --- | --- |
| 坐标轴 | `.mod` 顶点 **Y 上、厘米** → glTF 仍 Y-up、米，交给 UE 的 glTF 导入器做 Y→Z | ✅ 已按 118 节修正 |
| NODE_TM | 每块有平移/旋转/缩放；**旋转和平移要用** | ✅ |
| NODE_TM 缩放 | ⚠️ **不能一律乘**：`baboo_04` 的竹竿 raw 30 cm 宽，乘 `(3.23,0.83,3.23)` 变 97 cm 柱子。已写进 exporter：`NO_CHUNK_SCALE = {"baboo_04"}`（平移/旋转照用，只跳过缩放，第 147/259 节） | ✅ |
| NODE_TM 平移 | ⚠️ **顶点已摆好时不要再加**：raw 中心 ≈ 平移（差 <10 cm）→ 跳过，否则偏移翻倍（baboo_04 竹竿跑到 ±3 m，第 267 节） | ✅ |
| 骨骼 | 骨节点必须和顶点同一套轴（x,y,z），否则蒙皮炸成卡片格 | ✅ 第 143 节 |

## 5. 摆放规则（`map_objects.csv` → UE）

```
UE location = (x, -z, y)               # 单位 cm；模型原点 = 表格坐标，不做水平居中
UE rotation = 四元数 (rot_x, rot_y, rot_z, rot_w) 经基变换：客户端 X右/Y上/Z前 → UE (x,-z,y)，即绕 X +90°
UE scale    = (scale_x, scale_y, scale_z)
```
**z 不是直接用表格 y**：`place_all()` 用 `surface_height()`（513² 高度场 = 客户端 APPLY_HFIELD
= Nanite 渲染面），草再沉 20 cm、竹再沉 15 cm（遮住卡片底边/竹竿底盖）。
**不要用射线量地面**：`SM_Terrain` 的 Nanite 数据是全分辨率（263k 顶点），但碰撞回退只有
2,069 顶点，射线打中的是回退，和渲染面差 30–90 cm（NEXT-SESSION 270）。
**已核实**：17 号图 121 个已放置物件，actor 原点与表格坐标差值 **0.00 cm**（第 259 节）。
客户端依据：`GXObject::Render` 把 `m_v3Pos` 直接写进世界矩阵平移（`GXObject.cpp:795`），
且表格 y 是地表高度（`APPLY_HFIELD`），只有"原点是底部"才成立 —— 所以不做几何中心补偿。
旋转分布：119 个 yaw=180（对应 `(0,1,0,0)`），2 个归一化后 91°/95°。

## 6. 分类核对表（逐类填，填完才动手）

### 6.1 草（grass）——先做这一类

| 项 | 值 |
| --- | --- |
| 表内实例 | **27 个**：`Basic_Grass_02.MOD` × 22、`Basic_Grass_01.MOD` × 5 |
| 网格分块 | 实测 **每个模型只有 1 个 mesh chunk**（带骨骼）；`mod_materials.csv` 的 `meshes` 列写 20/21，⚠️ 含义未核实（可能指面组数） |
| 材质名 | `Grass_02`（两个模型同名） |
| 贴图 | `basic_grass_02`：`Pfefab_Grass_05.tif` + `Pfefab_Grass_02.tif`；`basic_grass_01`：`Pfefab_Grass_02.tif` ×2 |
| 颜色 | 三个 `#FFFFFF/#FFFFFF/#E5E5E5`（不额外调色） |
| alpha | `Pfefab_Grass_05` 抠好后 80% 透明 ✅（已跑 `tif_alpha_png.py`） |
| 骨骼 | `basic_grass_02` 的块带 `bone_records` → 走蒙皮；骨节点轴已修 |
| 现状问题 | ① 颜色偏荧光（贴图本身饱和度）；② `Pfefab_Grass_02` 还没跑 alpha（只在表里作为贴图 2） |
| 验收标准 | 与实机图并排：草叶是**细长叶片**、成丛、颜色是黄绿不是荧光绿 |

### 6.2 竹（bamboo）——已核对

| 项 | 值 |
| --- | --- |
| 表内实例 | `Baboo_01` ×5、`_02` ×26、`_03` ×27、`_04` ×10（共 68） |
| 网格分块 | `_01/_02/_03` 各 2 块（Branch 叶卡 + Bark 竿，Bark 带 10 根骨骼）；`_04` 10 块（8 个箱状竿段 + 叶卡 + 竿） |
| 材质块（直接读 .mod） | `_01/_03`：tex1 `Bamboo_Branch_03.tif`、tex2 `bamboo_branch.tif`；`_02`：`bamboo_bark_03`；`_04`：`bamboo_bark_01`；颜色均为 `#000000/#FFFFFF/#FFFFFF` |
| raw 尺寸 | `_03` 竿 **9×964×9 cm**（正常竹子粗细）；`_01` Bark 103×1085×92、`_02` 171×912×238（可能含多根，未核） |
| NODE_TM 缩放 | `_01/_02/_03` 全 1.0 ✅；`_04` 1.9–3.2 → 按「不乘」导出（第 147 节 A/B） |
| alpha | `bamboo_branch` 72% 透明 ✅（`Bamboo_Branch_03` 是蓝色变体，不用） |
| 摆放 | 121/121 与表一致（第 144 节） |
| 贴图槽位 | ✅ 已从源码确认：material.cpp 把三张槽位读成 **DIFFUSE / REFLECT / BUMP**，tex2 是反射贴图，不是 alpha；alpha 来自 diffuse 贴图的第 4 通道 |

### 6.3 灌木/树/远景树卡

⚠️ 未开始。模型：`basic_bush_01/02`、`basic_tree_01/04`、`map_17_redtree/greentree/redbush/greenbush`。

---

## 7. 每类的执行流程（固定步骤，不许跳）

1. **核对表**：把这一类在 `map_objects.csv` 的实例数、模型、材质、贴图、颜色填进第 6 节；
2. **核对 .mod**：分块数、NODE_TM（平移/旋转/缩放）、是否带骨骼；
3. **核对贴图**：文件存在、尺寸、是否 4 通道、alpha 比例（`tif_alpha_png.py`）；
4. **导出/导入**：按第 4 节规则；改了导出器就重新导出该类所有 glTF；
5. **建材质**：alpha → Masked + 双面；颜色不额外调（除非有实测依据）；
6. **摆放**：按第 5 节；改完跑一次"表 vs 场景"机器核对；
7. **验收**：同一机位截图 + 与实机图并排；把结论写回本节表格。

## 8. 已知未解

- `NODE_TM` 缩放该不该乘：需要按模型与实机截图逐个确认（`baboo_04` 已倾向不乘）；
- 草的颜色偏荧光：是贴图本身还是我们的 sRGB/光照，未量化；
- 远景树卡（`map_17_*`）还没摆（世界坐标块）。

### 9. ⚠️ 2026-11-28 新发现：.mod 是「多材质 + 面组」结构（我们的解析器不完整）

从 aboo_01.mod 实测：

- 文件头 7 个 DWORD：[2] = 材质数（baboo_01=6、baboo_03=4、grass_02=3）、[3] = 网格数、[6] = 骨骼数；
- 紧接着是**材质表**：每个材质块 **1452 字节**（tag+size 8 + 1444），
  payload = 28 + i*1452 + 8，块内：+156 纹理1 名、+796 纹理2 名、+1308 材质名；
- baboo_01 的 6 个材质（实测字符串）：
  Branch_03 (Bamboo_Branch_03.tif)、Branch_01 (Bamboo_Branch_01.tif)、Branch_02 (Bamboo_Branch_02.tif)、
  Bark_02 (bamboo_bark_02.tga)、Bark_03 (bamboo_bark_03.tga)、Bark_01 (bamboo_bark_01.tga)；
- 每个**面组**头 FILE_FACE_GROUP_HEADER 的第一个 DWORD 是 **dwMtlIndex**（ace_group.h），
  指向材质表 —— 这就是「贴图引用有名字或索引」的索引。

**这意味着**：模型不是「一个材质一张图」，而是「每个面组一个材质」；
竹竿该用 Bark_*、叶子该用 Branch_*。我们现在的做法（整模型一张图 + 按 chunk 名前缀猜）
是错的，这也是竹竿包着叶卡、叶子到处偏的根因。

**待办（下一块的正确做法）**：
1. 按客户端 geometry 读取器重写 .mod 解析（材质表 stride 1452、mesh 头、面组）；
2. 每个面组导出为一个 primitive，带自己的材质索引；
3. UE 侧按材质索引建 MaterialInstance（各自 diffuse + alpha），网格多槽位；
4. 用同样的方式处理全部 265 个道具模型。

### 10. 权威结构（从 client_src 结构体直接推，2026-11-28）

| 结构 | 字段（源码 #pragma pack 原样） | 大小 |
| --- | --- | --- |
| FILE_MATERIAL_HEADER（material.h） | dwTextureNum, dwDiffuse, dwAmbient, dwSpecular, fTransparency, fShine, fShineStrength, szTexmapFileName[10][128], szMtlName[128], dwIndex, dwFlag | **28 + 1280 + 128 + 8 = 1444**，加 tag+size = **1452** |
| TEXTURE_MAP_TYPE（typedef.h:356） | 0=AMBIENT 1=**DIFFUSE** 2=SPECULAR 3=SHINE 4=SHINESTRENGTH 5=SELFILLUM 6=**OPACITY** 7=FILTERCOLOR 8=BUMP 9=REFLECT | — |
| NODE_TM | fRotAng, fPosXYZ, fRotAxisXYZ, fScaleXYZ, fScaleAxisXYZ, fScaleAngle, mat4, mat4Inverse | **184** |
| FILE_BASE_OBJECT_HEADER | dwIndex, TM(184), dwChildObjectNum, dwParentObjectIndex, szObjName[128] | **324** |
| FILE_FACE_GROUP_HEADER | **dwMtlIndex**, dwIndex, dwFacesNum, dwMaxFacesNum, dwVertexIndexNum, dwLightUVNum1, dwLightUVNum2 | 28 |

**所以**：
- 材质表：块 i 在 28 + i*1452，payload +8；**DIFFUSE 在 payload+28+1*128 = +156**、**OPACITY 在 +28+6*128 = +796**、材质名在 **+1308**；
- 我们之前读到的「tex2 = +796」其实是 **OPACITY 贴图**，不是反射贴图 —— 第 151 节那条结论要按这里更正；
- 每个面组的 dwMtlIndex 确实指向材质表（baboo_01 读出的 0–5 全部有效，且总面数吻合），
  所以「竿用 Bark_*、叶用 Branch_*」这件事**数据里是明确的**，只是我们之前整模型只用一个材质。

### 11. 重写计划（待执行）

1. export_mod_gltf.py：解析材质表（10 个贴图槽）+ 每个面组独立 primitive（材质索引）；
2. glTF 每个 primitive 用自己的 PBR 材质（baseColor = DIFFUSE，opacity = OPACITY 的 A 或 alpha 通道）；
3. place_objects.py：按 glTF 的材质槽建 MaterialInstance（不再按 chunk 名猜）；
4. 先拿 baboo_01 一个模型验证（竿、叶分别正确），再跑全部道具。

### 12. 模型空间约定（2026-11-28 定，硬规则）

`.mod` 里的几何是**镜像**存的（X 反），客户端在渲染时抵消；我们必须在**导出器一处**一次补回：

| 项 | 规则 | 依据 |
| --- | --- | --- |
| 顶点 | **X 取反** | 竹/草/灌木/树整类“内外相反”，取反后正确（第 172 节） |
| 三角面 | **绕序翻转** `a,b,c → a,c,b` | 镜像后法线朝内，不翻会被背面剔除吃掉 |
| 法线 | X 取反 | 与顶点一致 |
| UV | **`(u, 1 - v)`** | 去掉 V 翻转草会倒着长；U 不再翻 |
| 位置 | `UE = (x, -z, y)`（`moxiang_coords`） | 121/121 与表一致 |
| 旋转 | 表里的四元数经基变换，**不加任何按类别的补偿** | `PROP_YAW_FLIP`、`MIRROR_VEGETATION_X`、`VEGETATION_YAW_OFFSET` 全部为 0 |

**判断标准**：出问题时先分「位置错」还是「内外/左右错」——后者是镜像，查本节；前者查坐标契约。
**绕序检查**：`Tools/verify_mesh.py` 只能做改前/改后的回归对比，不能当通过标准（卡片网格法线不可靠）。
