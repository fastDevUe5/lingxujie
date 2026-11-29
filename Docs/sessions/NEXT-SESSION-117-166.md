# 会话历史 117-166（第 117–166 节）

## 117. 地面还原度：细节对齐 2 m 格 + 亮度细节 + 只给草地调色（2026-11-27 17:50）

### 一、现象与度量

人反馈"地面复刻还原度还是很低"。
取原作 `lanzhou_02_gate_square.png` 草地平均色 **(134,132,75)**（橄榄黄绿），
当时我们渲染出来是 **(105,163,46)**（饱和绿）。

### 二、改了什么

1. 细节层重复次数 **400 → 256**：512 m / 200 cm 格 = 256，与原客户端"每格采样一次 64×64 瓦片"同频。
2. 细节层从"彩色相乘"改成**亮度相乘**：先用 `DotProduct(RGB, (0.299,0.587,0.114))` 取亮度，
   否则一层绿色细节会把整片地面推向饱和绿。
3. 颜色分级：`mask = saturate((G - R) * 20)`，只对草绿像素乘 tint
   **(1.45, 0.67, 2.40)**（线性空间）；土路的 G < R，掩码为 0，保持原色。

### 三、验证

- 同一机位草地平均色：**(105,163,46) → (129,135,58)**，原作 (134,132,75)。
- 截图：`Saved/Screenshots/ground_grade5_a.png`（近景）、`cam_03_street.png`（街景）、
  `cam_06_aerial.png`（俯视：土路仍是土黄，没有跟着变绿/变粉）。
- 重建 `Done. 251 actors`。

### 四、踩到的坑

材质引脚 API 有四个静默失败点，见 gotcha **#125**：数学节点输出名是 `""`、`Input` 引脚连不上、
`ComponentMask` 静默黑、tint 在线性空间。

### 五、还没做（下一块的正确做法）

- 现在仍是"4096 烘焙图（12.5 cm/px）+ 单一细节层"，每格真正的 64×64 瓦片被降采样成 16×16。
  要真正还原，应改成**按格索引 + 瓦片图集**：256×256 索引图 + 512×512 图集（8×8×64），
  材质里 `cellUV = frac(UV*256)`、`atlasUV = ((slot%8)+cellUV)/8`，每格拿到原生 64×64。
- `Tools/bake_ground.py` 依赖 PIL，**这个环境没有 PIL**（引擎 Python 3.11 无 Pillow），
  现在无法重跑；做图集前要把它改成纯 stdlib（PNG 读写 + BC1 解码已有 `dds_to_png.py`）。


## 118. 物件全部"躺倒"：导出器多做了一次轴交换（2026-11-27 18:05）

### 一、现象

人反馈："城内有很多乱东西，植物这些都是倒着的。"

### 二、根因（实测）

`.mod` 顶点是 **Y 轴朝上**（竹子高 11.6 m 在 Y 上）。`export_mod_gltf.convert_position`
把它换成 `(x, z, -y)` —— 这是"Y-up → Z-up"的交换，但 **UE 的 glTF 导入器自己还会再做一次**
（glTF Y-up → UE Z-up），等于转了两遍，所有物件侧躺 90°。

证据（编辑器内 `get_actor_bounds`）：
`MX_OBJ_baboo_01_000` 包围盒半尺寸 **(156, 454, 161) cm** —— 长轴在 Y（水平），
而竹子应该在 Z（竖直，半高约 580）。

### 三、修了什么

- `export_mod_gltf.convert_position`：`(p0, p1, p2) * 0.01`（只缩放到米，不做轴交换）
- `convert_normal`：恒等
- 用引擎 Python 重导 14 个物件 glTF（无 PIL 依赖）

### 四、验证

- 重导后 glTF 尺寸：`baboo_01` **(2.80, 11.60, 3.01)**，UE 侧即 (2.80, 3.01, 11.60) —— 高在 Z。
- 导入预算 4 个/次，连跑 3 次重建把 10 个模型全部导完；最后一次日志：
  `121 of 137 placed`、`missing models: fire, titan_smoke`、`Done. 251 actors`（无 deferred）。
- 截图：`Saved/Screenshots/cam_07_road.png`（竹子成丛直立）、`cam_03_street.png`、
  `cam_01_plaza.png`、`cam_02_gate.png`。

### 五、注意

- 只改了物件导出器。角色走 `export_mod_anim_gltf.py`（另一份转换），本就没问题，未动。
- 四个 `map_17_*` 林地 glTF 也已按新轴重导，但仍在 `EXCLUDED` 里（等缩放/朝向确定）。

### 六、下一步

物件层收尾：竹叶/草叶尺寸与按网格分材质 → 火/烟 → P1 并排对照。


## 119. 地面按格图集：每格原生 64×64（2026-11-27 18:40）

### 一、目标

4096 烘焙图每格只有 16×16，近看糊。改成和客户端一样：**每 200 cm 格采一次该格自己的
64×64 瓦片**。

### 二、做了什么

- `Tools/bake_ground.py` 重写为**纯 stdlib**（这台机器没有 PIL）：
  - 解析 `.hfl`（原逻辑不变）
  - 用 `Tools/dds_to_png.py` 解码 33 个 DXT1 瓦片
  - 输出 `ground_17_index.png`（256×256，R=图集槽号）、`ground_17_atlas.png`
    （8×8×64 = 512×512）、`ground_17_shade.png`（513×513，`.vch` 顶点色）
  - 22 个缺失瓦片按原逻辑用最常见瓦片兜底
- 材质 `make_atlas_ground_material`：`cellUV = frac(uv*256)`、
  `atlasUV = (frac + (col,row)) / 8`，再乘 `.vch` 明暗；索引贴图按
  **linear + nearest + uncompressed + no mips** 导入
- `place_body_test.py`：白色测试人偶默认不摆（`PLACE_IN_LEVEL=False`）

### 三、验证

- MCP `LingXuJieTools.rebuild_level` → `rebuilt: 249 actors`；材质链接全部 True
- 截图 `Saved/Screenshots/ground_atlas2_a.png` / `ground_atlas3_a.png`：
  近景能看到真实瓦片纹理（不再是糊绿）
- 平均色 **(167,176,76)**，原作 (134,132,75) —— **偏亮**，还没补偿

### 四、已知问题

1. **亮度偏亮**：图集路径没有旧细节层的约 0.7 亮度因子；需在线性空间乘
   `(0.61, 0.53, 0.97)`，或把宏图乘回来。
2. **每 2 m 的细网格接缝**：相邻格用了不同草瓦片（实测 slots 30/31/34/35 混排）。
   客户端用瓦片项高字节（0/64/128/192）+ alpha 混合过渡，我们还没有做混合。
   已排除：mip（关掉仍存在）、索引贴图过滤（已 nearest）、UV 边界（已做 0.5 纹素内缩）。
3. 索引贴图 256×256 必须 nearest + 非压缩，否则槽号会被滤波污染。

### 五、踩到的坑

- `TextureCoordinate` 的 `U`/`V` 输出**不能从 Python 连接**（`connect...` 返回 False），
  改用二维整体运算：`frac(uv*256) + (col,row)`（见 gotcha #125 一类问题）。
- 控制台方式 `RebuildInEditor.ps1` 今天多次超时（消息日志窗口/焦点），
  **改用 MCP `LingXuJieTools.rebuild_level`**，一次成功且自带视角还原。

### 六、下一步

亮度补偿 + 接缝混合（实现高字节过渡，或"归一化图集 × 宏图"方案）。


## 120. 地面收口：图集亮度补偿（2026-11-27 18:55）

- 图集路径比旧细节层亮：实测 **(169,176,76)**，原作 (134,132,75)。
- 在 `make_atlas_ground_material` 的绿色分级之后加线性空间乘 **(0.60, 0.53, 0.97)**。
- 结果：**(135,129,63)**（原作 134,132,75），近距离瓦片纹理清晰。
- 证据：`Saved/Screenshots/ground_atlas4_a.png`、`cam_03_street.png`、`cam_06_aerial.png`；
  MCP `rebuilt: 249 actors`。
- 剩下：2 m 格间接缝仍在（常规视角不明显）；后续实现高字节 alpha 混合。
- 下一步：植被按网格名分材质（Bark/Root → 树皮；Leaves/Branch/Grass → 植被贴图）。


## 121. 地面：邻格三瓦片混合，去掉"补丁感"（2026-11-27 19:20）

- 现象：按格硬切瓦片，相邻格常换草变种 → 2 m 网格/补丁感。
- 做法：`make_atlas_ground_material` 每像素采样 **本格 + 右格 + 下格** 三张瓦片，
  按 **0.5 / 0.25 / 0.25** 混合；邻格索引用 `uv ± 1/256` 偏移采样。
  （客户端用 `.hfl` 高字节 flag + alpha 混合；这是低成本近似。）
- 结果：平均色 **(137,134,71)**（原作 134,132,75）；近景 `ground_blend_a.png`、
  俯视 `cam_06_aerial.png` 补丁感明显下降，网格线变淡。
- 重建 `rebuilt: 249 actors`；材质链接无 False、无编译失败。

### 仍未完成

- 3.16% 格子仍用兜底瓦片（22 个索引缺贴图：`tile_17_mou_a_01..09` + 占位 "1" 组）；
- 客户端的高字节 alpha 混合还没实现（现在是固定 0.5/0.25/0.25）。


## 122. 植被按网格名分材质（2026-11-27 19:55）

### 一、做法

- 导入的网格**每个网格块一个材质槽**（实测 `basic_tree_01` 4 槽、`baboo_04` 10 槽）。
- `place_objects.py`：
  - `_mesh_parts()` 直接用 `export_mod_gltf.parse()` 读 `.mod`，按顺序拿网格块名字
    （`Bark`/`Root`/`Branch`/`Leaf`/`Bottom_Leaf`/`Grass`/`Object0x`）；
  - 槽位按名字分材质：`Bark/Root/Grass` → 模型自己的贴图；
    其余（`Leaf/Leaves/Bottom_Leaf/Branch/Object*`）→ 植被贴图；
  - `_foliage_texture()`：竹子 → `Bamboo_Branch_03.tif`；红树/`*_04` → `Pfefab_tree_leaves_4.tif`；
    其余 → `Pfefab_tree_leaves_9.tif`；
  - 材质按**贴图**缓存（`M_Obj_<贴图名>`），叶类贴图自动 Masked + 双面。
- 注意：带骨骼的物件（竹子/草/灌木）是 **SkeletalMeshActor**，材质在
  `SkeletalMeshComponent` 上，别只查 `StaticMeshComponent`。

### 二、验证

- 槽位实测：
  - `baboo_04`: `branch, bark, branch, branch, branch, bark, branch, branch, branch, bark`
  - `basic_tree_01`: `leaves_9, bark, bark, leaves_9`
  - `basic_tree_04`: `leaves_4, bark, bark, leaves_4`
- 截图 `Saved/Screenshots/cam_07_road.png` / `cam_03_street.png`：竹叶/树叶是叶片纹理，
  不再是树皮色大块。
- 重建 `rebuilt: 249 actors`。

### 三、遗留

- 竹子贴图偏青蓝（`Bamboo_Branch_03` 本身颜色），原作竹子更绿——需要按模型再挑；
- 城门旁有很粗的绿色竹竿（bark 网格尺度过大），待查；
- `tile_17_mou_*` 贴图 **不在任何 pak 的文件表里**（2026-11-27 复核，见第 126 节）——
  只在 `.hfl` 的 TEXTURE_TABLE 名字表里被引用；旧结论"已确认在 Map.pak"是字符串误判。


## 123. 路面"不对"的定位：不是网格，是瓦片格 + 混合（2026-11-27 20:20）

### 一、证据（不是猜）

- 路不是画上去的，来自 `.hfl` 瓦片表：城门格 (44,31) = index 41 = **Tile_54-92**，
  城内 (50,35)/(40,35) = index 42 = **Tile_54-93**，广场 (46,31) = Tile_54-83。
- 解码 `Tile_54-92/83` 确认是**土石路面**贴图（黄褐斑驳），与原作街面一致。
- 所以"路的位置"是客户端数据；地形网格（SM_Lanzhou_Terrain）来自同一份高度场，不是网格错。

### 二、观感问题与改法

- 200 cm 一格的硬切换 + 之前的固定 0.5/0.25/0.25 混合把路缘糊成一团。
- 改成**边缘加权混合**：`w = saturate((frac(uv*256) - 0.5) * 2)`，只在靠近格边的
  半格内混邻格，权重到 1（格中心保持本格瓦片清晰）。
- 重建 `rebuilt: 249 actors`；截图 `edge_a.png`、`roads_overview.png`、`cam_06_aerial.png`；
  平均色仍为 (137,134,71)。

### 三、还没做（路缘完全还原的关键）

- `.hfl` 的 **AlphaMap**（客户端 `ReadAlphaMapHeader`）没实现——客户端用它做亚格级过渡，
  路缘应该是曲线而不是 2 m 阶梯。研究区目前只有格式提纲，需要回客户端源码解。

### 四、下一步

选项 A：解 `.hfl` AlphaMap（根治路缘）；选项 B：先做植被/火烟，P1 验收后再回头。


## 124. 地面整块镜像：根因在 OBJ 的 V 轴（2026-11-27 20:25）

### 一、现象与根因（证据链）

人反馈"路的位置好不对，是不是贴图没用对"。

1. 客户端城门格 `(44,31)` = index 41 = `Tile_54-92.tga`（土路）；镜像格 `(44,224)` = index 0 = `tile_54-01.tga`（草）。
2. UE 的 OBJ 导入器 `Engine/Plugins/Interchange/.../InterchangeOBJTranslator.cpp` 的
   `UVToUEBasis()` 对每个 `vt` 做 **V = 1 - V_obj**。
3. `Tools/build_map_obj.py` 的地形 `vt` 原来写的是 `z/span` → 导入后 V = `1 - z/span`，
   烘好的 256×256 索引图（行 z = 客户端 z）被**上下镜像**采样：城门实际读到镜像格 → 整片草。

**不是瓦片选错，是整块地面沿 Y 镜像。**

### 二、修复

- `terrain_obj()` 的 `vt` 改成 `(x/span, 1 - z/span)`（按 OBJ 惯例 V 朝上写）；
  导入器翻转后正好是 `z/span`，索引图 / 顶点色 / 图集局部 UV 全部同向。
- 用一次性脚本 `Saved/scratch/regen_terrain_obj.py` 重生成 `Assets/Moxiang/ue_import/17_terrain.obj`。
- 重建走 MCP `lingxujie_tools.level_ops.LingXuJieTools.rebuild_level`；
  OBJ 签名变化触发地形重导 → `rebuilt: 249 actors; camera at 8950, -6200, 3900 yaw 0 pitch -2`。

### 三、验证

| 项 | 结果 | 文件 |
| --- | --- | --- |
| 城门俯视（修前） | 全草，路不在 | `Saved/Screenshots/gate_topdown.png` |
| 城门俯视（修后） | 土路铺满城门区，绿地在边缘 | `Saved/Screenshots/gate_topdown_fix1.png` |
| 街道机位 | 土黄铺面，与客户端 `lanzhou_02/03` 的土黄广场一致 | `cam_01_plaza.png`、`cam_03_street.png`、`cam_07_road.png` |
| 俯瞰路网 | 与客户端烘焙图 `Assets/Moxiang/tiles17/ground_17.png` 同向 | `cam_06_aerial.png`、`gate_wide_topdown_fix1.png` |

可复制验证（期望输出 `41 Tile_54-92.tga`）：

```powershell
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -c "import sys; sys.path.insert(0,'Tools'); import bake_ground as b; raw=open('C:/Users/tk/Desktop/moxiang-study/resources/hfl/17.hfl','rb').read(); names,nx,nz,grid=b._find_layout(raw); i=grid[44+31*nx]&255; print(i, names.get(i))"
```

### 四、AlphaMap 方向已证伪（2026-11-27 20:30）

- `moxiang-study/resources/am2/17.am2` 实测 **0 张 alpha 图**：`dwAlphaMapNum=0, totalSize=0`；
  已解包的 11 个 `.am2`（102/110/118/17/198/202/230–234）**全部是 67–68 字节空壳**。
- 结论：**零售客户端的地面没有亚格 alpha 混合**，2 m 硬切是原作行为。
  之前"AlphaMap 亚格过渡"的方向作废，不要再解 `ReadAlphaMap`。
- 瓦片项高 2 位才是被我们忽略的信息：`GetTileDir() = (wTileIndex & 0xc000) >> 14`，
  客户端按 dir 把 64×64 瓦片旋转 0/90/180/270°（`d3d_helper.cpp::SetHFieldTexMatrix4`）。
  地图 17 分布：dir0 48709 格，dir1 5207，dir2 5815，dir3 5805（约 26% 的格子带旋转）。
- 我们现在索引图只存了 R=槽号，G 未用；"邻格 0.5/0.25/0.25 混合"是自创的，客户端并没有。

### 五、仍未做

- 瓦片方向字节（每格旋转）尚未实现；
- 22 个缺失瓦片（`tile_17_mou_a_01..09` + 占位名 "1" 的 1..14）仍兜底成最常见草瓦片，约 2.9% 格子。

### 六、下一步

选项 A：实现每格瓦片方向（按客户端真实行为，替换自创混合）；
选项 B：补 22 个缺失瓦片；选项 C：转植被/火烟。


## 125. 地面每格瓦片方向：按客户端真实行为重做（2026-11-27 20:50）

### 一、做了什么

- `Tools/bake_ground.py`：索引图从 `R=槽号` 改为 `R=槽号、G=方向 0..3`。
  依据：tile WORD 的低 14 位是 tile、高 2 位是 dir（`typedef.h` `GetTileDir`）；
  `RotateSelecteTile` 每次把 dir +1 mod 4；`SetHFieldTexMatrix4` 按 dir 旋转瓦片 UV。
- `Tools/build_moxiang_map.py`（`make_atlas_ground_material`）：
  - 采样索引 G × 255 → dir；
  - 以格心 (0.5, 0.5) 为轴把 cellUV 旋转 `dir × 90°` 后采图集；
  - **删掉**自创的"本格 + 右格 + 下格 0.5/0.25/0.25 + 边缘权重"混合（客户端没有 alpha 混合）。
  - ⚠️ Sine/Cosine 节点的输入是**圈数**（`Period=1` 时编译为 `sin(input*2π)`），
    第一次按弧度写 `dir*π/2` 导致 UV 歪出瓦片、路面出现箭头状暗斑；改成 `dir*0.25`。
    见 gotcha #126。
- 重建：MCP `rebuild_level` → `rebuilt: 249 actors`；材质链接全 True
  （`dir_uv`/`dir_g`/`cos`/`sin`/`rot_append_*` 都在，旧的 `right_*`/`down_*`/`blend_*`/`fx_*`/`fy_*` 已消失）。

### 二、验证

| 项 | 结果 | 文件 |
| --- | --- | --- |
| 2 m 单元 + 每格旋转 | 路缘按格硬切，瓦片朝向有变化，无串图 | `gate_topdown_rot2.png` |
| 街景 | 土黄铺面干净，无箭头/暗斑 | `cam_07_road.png`、`cam_01_plaza.png` |
| 俯瞰 | 路网与客户端 `ground_17.png` 同向、同为 2 m 格 | `cam_06_aerial.png` |
| 亮度 | 混合版 vs 旋转版同一路面区域 (208,174,135) → (208,174,136)，无漂移 | 同上 |
| 反例 | 第一次重建的箭头暗斑 | `gate_topdown_rot1.png` |

### 三、注意

- 旋转按"UV 绕格心 90°×dir"实现；客户端矩阵在 wrap 下是转置，考虑其贴图 V 朝上后与我们等价，
  但**没有客户端俯视原图可逐像素核对**，标：语义正确、手性未逐像素验证。
- 22 个缺失瓦片仍兜底成最常见草瓦片（约 2.9% 格子）。

### 四、下一步

选项 B：补 22 个缺失瓦片；选项 C：转植被/火烟。


## 126. 缺失瓦片复核（B 作废）+ 图集 mip 平滑（2026-11-27 21:10）

### 一、B（补 22 个缺失瓦片）作废

- 用 pak 文件表行走（`PACK_HEADER=92, ENTRY=32`，Map.pak 声明 4381 条）核对：
  **没有任何 `tile_17_mou_*` 文件记录**；`client_paks` 和 `installer_cn2025_full` 两版国服都没有。
- `tile_17_mou_a_01..09` 只出现在 `.hfl` 的 TEXTURE_TABLE（130 字节/项的名字表，偏移 30809444 起），
  即"地图声明了但成品没带文件"。也没有名为 `1.dds/tga/tif` 的贴图（1–14 号索引同样无解）。
- 结论：1–14 + 54–62 共 22 个索引在客户端里同样缺文件，只能走客户端自己的兜底；
  我们保留"最常见瓦片"兜底（index 0），不再追。

### 二、图集 mip 平滑（本轮实际改动）

- 现象：关闭 mip 后远处地面像 2 m 马赛克；客户端截图（`lanzhou_04/06`）的地面是平滑的。
- 做法：
  - `ground_17_atlas` 导入改为**生成 mip**（`TMGS_SIMPLE_AVERAGE`）；
  - 材质不再用"每格 frac UV"的硬件导数选 mip（会在每格边缘跳变、出接缝），
    改为对**平滑 UV** `uv * 32` 取 `DDX`/`DDY`，TextureSample 设
    `MipValueMode = TMVM_DERIVATIVE`，把导数连到 `DDX(UVs)` / `DDY(UVs)`。
- 失败一次：按属性名连 `CoordinatesDX/CoordinatesDY` 返回 False，材质编译失败
  （`Failed to compile Material ... Default Material will be used in game`）——
  真实引脚名是 `GetInputName()` 返回的 **`DDX(UVs)` / `DDY(UVs)`**（gotcha #127）。
- 验证：重建 `rebuilt: 249 actors`；`atlas links` 里 `base_ddx=True, base_ddy=True`，
  无新的 `Failed to compile`；截图 `gate_topdown_mip1.png`、`cam_07_road.png`（远处瓦片平滑、近处仍有细节）。

### 三、下一步

地面数据链已到位（瓦片表 + 方向 + 顶点色 + mip）；再往上就是**光照/后处理**和**植被颜色**，
属于 P1 氛围与植被收尾。建议下一步做灯光 17 盏 + 雾/色调整（`Docs/PLAN.md` P1）。


## 127. 地面材质两处真 bug：图集采样越界 + 土路未校准（2026-11-27 21:45）

### 一、图集采样越界（每 2 m 格边一条暗缝）

- 内缩按"半纹素"算：`cell * 0.984375 + 0.0078125` → 最大坐标 **63.5/64**。
  双线性在 63.5/64 会以 50% 权重采到纹素 64，也就是**图集里下一张瓦片的第一列**——
  每个 200 cm 格边各一条暗缝。
- 改为安全范围 [0.5/64, 63/64]（`scale = 0.9765625`，offset 不变），不再碰相邻瓦片。
- 证据：`Saved/scratch/our_ground_crop.png`（前）vs `our_ground_crop2.png`（后）。

### 二、土路颜色校准（问题不在光照）

- 同机位实测：草地已对上（我们 130,122,82 vs 原作 139,120,63），
  但土路 **(217,190,162) vs 原作 (161,154,97)/(149,134,80)** —— 偏亮、蓝通道接近 2 倍。
- 根因：`_grade_green` 只给草绿像素（G>R）调色，非绿像素走 lerp 的白色分支，**土路完全没校准**；
  全局 correction (0.60,0.53,0.97) 又几乎不压蓝 → 粉。
- 修法：lerp 的 A 端从白改为实测土路 tint **(0.35, 0.48, 0.24)**（线性）。
- 结果：土路 **(160,145,88)**（原作 149–161），草地不变；`cam_01/04/07` 地面转为橄榄/土黄。

### 三、粉色斑块不是地面数据

- 取样 `cam_07` (520,380) = (183,146,143)：同位置瓦片 index 38 = `Tile_54-83`（土黄），
  .vch 顶点色 (220,235,220)（中性白）——粉色只能来自渲染。
- 同一画面：向阳土路 B≈92，阴影处 B≈143 → **阴影里的蓝色天光**（SkyLight 1.25 + 天空大气）。
  留给光照块；地面材质/数据侧已排除。

### 四、复核

- 用正确偏移（记录头 32 字节，名字从 +32 读）重扫两版国服的 Map.pak：
  `tile_17_mou_*` 均 0 条，第 126 节"B 作废"结论不变。
  （此前的跨 pak 扫描脚本名字偏移写成 +16，已作废，不要再用。）

### 五、下一步

只动一个参数：天光（SkyLight 1.25 的蓝色环境光）→ 收掉阴影里的蓝/粉；或转植被颜色。


## 128. 推倒重来：GROUND_ONLY（只留天空 + 地面）+ 粉色根因修复（2026-11-27 22:15）

### 一、背景

人判断场景"东西太多太杂"，要求推倒重来：**保留天空，其它全清理掉，地面重新还原**，
先看干净场景下的地面复刻效果。

### 二、改动

- `Tools/build_moxiang_map.py`：
  - 顶部新增 `GROUND_ONLY = True`。为 True 时 `build()` 放完地形就直接返回：
    `apply_map_fog()` + 出生点 + **二次清扫**（只留天空类 actor）；城市/物件/地图点光/替身全部跳过。
    `GROUND_ONLY` 改回 False 即可恢复完整城市（同一份代码，不需要还原文件）。
  - 清除列表加上 `QiLight*`（旧 P0 灵气灯，非天空）。
  - `spawn_plaza_start()` 提取为函数，两条路径共用。
- `Tools/build_level.py`：GROUND_ONLY 时跳过 `place_extras.place_all()` / `place_body_test.place_all()`
  （它们在 build 之后才生成音乐/替身，不走 build 的清除）。
- **粉色修复（按第 127 节的分析）**：
  - `Tools/bake_ground.py`：索引图新增 **B 通道 = 每格草/土类别**（按该槽瓦片平均色的线性 `G-R > 0.03` 判草，255/0）。
  - `Tools/build_moxiang_map.py`：`_grade_green` 接受调用方传入的 per-cell mask；atlas 材质从索引图 B 采样，
    不再逐像素用 `G-R` 分类。混草/土的瓦片和浅绿瓦片不会再逐纹素越过阈值被草绿 tint 推成粉色。
  - 兜底（macro）路径没有类别通道，仍用原来的颜色分类。

### 三、验证

- `rebuild_level` → `rebuilt: 9 actors`：Sun / SkyLight / SkyAtmosphere / VolumetricCloud / RimLight /
  PostProcess / HeightFog + `MX_TERRAIN` + `MX_PLAYERSTART`。
- 粉色像素 `cam_07 (520,380)`：**(183,146,143) → (104,124,95)**，不再偏粉。
- 土路：`cam_07` (151,136,90)、(162,141,86) —— 仍落在原作 (149–161, 134–154, 80–97) 范围。
- 截图：`cam_01_plaza.png`、`cam_04_back.png`、`cam_06_aerial.png`、`cam_07_road.png`（干净场景）。
- 已知：没有建筑遮挡后，背光山坡很黑（阴影 + 天光）；这是光照，不是地面数据。

### 四、恢复完整城市

把 `Tools/build_moxiang_map.py` 的 `GROUND_ONLY` 改成 `False`，跑一次 `rebuild_level` 即可。


## 129. 格子感定位：方向旋转 vs 瓦片变体 vs mip（2026-11-27 22:45）

### 一、问题

人问"格子感，是不是拼的方向或旋转角度问题"。

### 二、检查 1：瓦片能不能无缝平铺

比较每张 64×64 瓦片的"左↔右边缘差 / 上↔下边缘差"与"内部相邻像素差"：

- 多数瓦片：边缘差 ≈ 内部差（如槽 0：13.7/14.5 vs 14.4；槽 30：12.6/11.1 vs 11.7）→ **可平铺**。
- **不可平铺**：槽 28（31/28 vs 12.5）、**槽 29（13.7/55.6 vs 11.9）**、槽 31（31/32 vs 12）、槽 38（16.8/15.6 vs 9.9）。
  单张瓦片自己拼就会出缝，最明显的是槽 29 的横缝。

### 三、检查 2：把方向强制为 0（`FORCE_TILE_DIR = 0.0`）

- 同机位（cam_07）近景的 **2 m 格线明显消失**——同一张瓦片的相邻格恢复无缝。
- 剩下的方块是**不同瓦片变体**（同一块地里有 30/31/33 等不同槽），这是客户端瓦片表本身的数据。

### 四、检查 3：保留方向 + mip 偏一级（`MIP_BIAS = 1.0`）

- 导数 UV 再乘 2 → 图集多选一级 mip。
- cam_07：格线基本消失，变体方块仍在，近景细节略软；整体最接近客户端 800×600 的观感。

### 五、结论与当前参数

格子感 = **每格方向旋转**（近景主要来源）+ **瓦片变体**（客户端数据）+ **不可平铺瓦片**；
不是位置/角度映射错误（第 124/127 节的核对仍然成立）。

当前代码参数：
- `FORCE_TILE_DIR = None`（用客户端 2 位方向）
- `MIP_BIAS = 1.0`（比原生多一级 mip）

想回到最锐的细节：`MIP_BIAS = 0.0`；想完全关掉旋转：`FORCE_TILE_DIR = 0.0`。

截图：`cam_07_dir0.png`（关旋转）、`cam_07_mip1.png`（当前）、`cam_06_dir0.png`、`cam_06_mip1.png`。


## 130. 编辑器 MCP 接进 DSH：原生 `mcp__ue__*` 工具（2026-11-27 21:50）

### 一、做了什么

- 新建配置型 bundle `Saved/scratch/ue-mcp-bundle`（不入库），用 `plugin_manager install_bundle` 装进
  DSH `desktop` profile，插入 `@deepseek-ai/dsh-mcp-client`：
  `serverName: ue`、`streamable-http`、`http://127.0.0.1:8000/mcp`。
- 工具名：`mcp__ue__list_toolsets` / `mcp__ue__describe_toolset` / `mcp__ue__call_tool`。
- 参数取向：`failOnStartupError: false`（编辑器没开也能正常启动 DSH）、
  `toolCallTimeoutMs: 300000`（重建跑得久）、重连 1 s→30 s 退避、最多 60 次。
- 这是 **profile 级**改动：所有会话都能看到这三个工具；卸载用 Plugins 页或
  `plugin_manager action=remove_bundle target=@local/ue-editor-mcp`。
- `Tools\mcp.ps1` 保留作兜底（不用 DSH 的场景照旧）。

### 二、验证

- 安装返回 `application: "applied"`，工具立即出现在工具表里（无需重启）。
- `mcp__ue__describe_toolset` 传 `lingxujie_tools.level_ops.LingXuJieTools` → 返回 8 个工具定义。
- `mcp__ue__call_tool`（toolset 同上，`tool_name: get_view`）→
  `8950, -6200, 3900 yaw 0 pitch -2`，即默认观察位。

可复制验证（期望输出含 `lingxujie_tools.level_ops.LingXuJieTools`）：

```powershell
powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Top list_toolsets
```

### 三、注意

- `call_tool` 的 `tool_name` 传**短名**（`get_view`），不要带 toolset 前缀；
  带前缀会报 `Unknown tool ...`（已实测）。
- 编辑器关着时工具仍列出、调用失败；超过 60 次重连后工具消失，重载插件行或重启 DSH 恢复。

### 四、下一步

回到第 129 节留下的选择（天光调色 / 植被颜色），或继续地面收尾。


## 131. 地面推倒重做：新烘焙链 + 单次采样材质（2026-11-27 22:40）

### 一、背景

人要求「把地面全部清理干净，重新复刻地面」。当时的地面是坏的：整片沙色 + 2~5 m 的大块绿斑，
没有瓦片细节（见 `Saved/Screenshots/now_ground.png`）。根因是长期叠补丁：`_grade_green` 的
草/土双 tint 在 B 通道被写成 0 之后整片走「土色分支」，再加上 mip bias 1.0 把图集糊成大块。

### 二、改了什么（一次清干净）

- `Tools/bake_ground.py` 重写：
  - 输出四张：`ground_17_index`（R=图集槽、G=2 位方向）、`ground_17_atlas`（8×8，原生 64×64）、
    `ground_17_macro`（256×256，每格平均色）、`ground_17_shade`（.vch 顶点色 513×513）。
  - 删掉 B 通道草/土标记（写了又被下一行覆盖的死代码）和 4096 整图烘焙路径。
- `Tools/build_moxiang_map.py`：
  - 删掉 `_grade_green`、`make_baked_ground_material`、旧的单张贴图 `make_ground_material`。
  - 新增 `make_client_ground_material`：每格采样原生瓦片 + 方向旋转；mip 用平滑 UV（`uv*32`）的
    导数选，避免格边接缝；60–200 m 淡入 macro（每格平均色）避免远处的 2 m 棋盘格；乘 .vch 顶点色。
    **材质里没有任何调色/校正常数。**
  - `ground_17_shade` 改为 linear + 不压缩导入（之前按 sRGB 解码，等于整体压暗）。

### 三、验证

- 烘焙：`tiles used: 55`，`missing [1..14, 54..62]`（客户端这批索引本来就缺文件，用最常见瓦片兜底），
  `atlas: 55 slots`。
- 重建：MCP `rebuild_level` → `rebuilt: 9 actors; camera at 8950, -6200, 3900 yaw 0 pitch -2`；
  日志 `ground links: ...` **全部 True**，无 `Failed to compile`。
- 俯视对照：`Saved/Screenshots/ground_new2_top.png` 与 `Assets/Moxiang/tiles17/ground_17.png`
  路网形状一致；**但当时整个近景是草地，说明索引贴图读出来是 0**（第 132 节查到根因）。
- 近景：`Saved/Screenshots/ground_new2.png` 草地有原生瓦片细节，不再有 2 m 棋盘格；
  与改前 `now_ground.png` 对比。

### 四、五、已由第 132 节取代

色彩与路面问题在第 132 节定位并修复：不是调色问题，是 **索引贴图导入设置让材质读到全 0**。

可复制验证（期望 `ground links:` 行里**没有 `=False`**）：

```powershell
'{"category":"","pattern":"ground links","maxEntries":5}' | Set-Content Saved\mcp_args.json -Encoding ASCII
powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Toolset "EditorToolset.LogsToolset" -Tool "GetLogEntries" -ArgsFile Saved\mcp_args.json
```


## 132. 路面消失的真因：索引贴图导入设置（2026-11-27 22:45）

### 一、现象

第 131 节重建后，相机脚下（8950,-6200，客户端瓦片表里是 **index 41 = Tile_54-92 土路**）显示的是草地，
整张图只有草，没有路。而 `ground_17_macro.png` 在同一格是土色 (166,144,86)。

### 二、定位过程（证据，不是猜）

1. 用 UV 调试材质（emissive = (u,v,0)）在相机处取色 → u≈0.17、v≈0.12，正是 cell (44,31)，**UV 方向没问题**。
2. 用 macro 调试材质（emissive = macro.RGB）→ 相机脚下是**土色** → 数据与 UV 都对。
3. 用「索引 R 通道」调试材质（emissive = index.R）→ **整片全黑**。
4. 查贴图属性：`ground_17_index` 的 `compression_settings = TC_VECTOR_DISPLACEMENTMAP`。
   把它改成 `TC_HDR` 后同一材质立刻显示正确的槽号（相机处 R≈33/255）。

**结论：`TC_VECTOR_DISPLACEMENTMAP` 导入的索引图在材质里采样恒为 0**，所以每格读到 slot 0（最常见草地瓦片），
整张地图都画成同一张草瓦片 —— 之前的「近景全是沙/全是草」都是这一条。

### 三、改动

- `Tools/build_moxiang_map.py`：
  - `_configure_texture` 的 `uncompressed` 参数改为 `hdr`，用 `TC_HDR`（16-bit float，值 0..255 精确保留）。
  - `ground_17_index`、`ground_17_shade` 都用 `hdr=True` 导入。
  - 注释里写明这次踩的坑，避免下次又用 vector displacement。
- `Tools/build_level.py`（按人拍的 B 方案，调光照，不动地面材质）：
  - Sun 7.5 → **4.5 lux**，颜色 (255,246,228)；
  - SkyLight 1.25 → **2.5**，颜色 (150,205,245) 青色（原作天光是强青色）；
  - PP：`auto_exposure_bias` **0.0**（原来是默认 1.0，等于多一档曝光）、white_temp 5600 → **7000**、
    saturation 1.05 → **0.80**、gain (1.03,1.00,0.97) → **(0.98,1.00,1.07)**。

### 四、验证

- 重建：`rebuilt: 9 actors; camera at 8950, -6200, 3900 yaw 0 pitch -2`；
  `ground links` **全部 True**，无 `Failed to compile`。
- 近景 `Saved/Screenshots/ground_final_plaza.png`：相机脚下是**土路**（有泥地瓦片细节），两侧才是草地，
  远处能看到路。
- 俯视 `Saved/Screenshots/ground_final_top.png`：路网、林地、右上裸山与 `ground_17.png` 一致。
- 取色：土路 **(179,158,113)**（原作 161,154,97）；阴影草地 **(101,112,67)**（原作阴影 98,127,53）。
  ⚠️ 仍偏亮约 10%，属光照块，下一步再压。
- 调试材质（M_DebugGround/UV/Macro/Index）已全部删除，地形材质回到 `M_Moxiang_Ground`。

### 五、已知问题

- 200 cm 格之间的草/土边界是硬切（客户端本身也没有 alpha 混合，见第 124 节），近看有阶梯感；
- 格边偶见细缝（图集 mip 导数在格边跳变），`Saved/Screenshots/crop_dirt.png` 里能看到一条；
- 土路仍偏亮 10%，若要更准，下一步只动 `auto_exposure_bias` 或 sun intensity 一档。

### 六、下一步

地面数据链已通（瓦片表 + 方向 + 顶点色 + 图集 + macro 远景）。可继续：压曝光对准原作 → 再往上做建筑/植被。


## 133. 光照回退到默认（人：默认更漂亮，2026-11-27 23:30）

### 一、人的决定

第 132 节按 B 方案把光照调成客户端的青色氛围（sun 4.5 / SkyLight 2.5 青 / 曝光 0 / 白平衡 7000 / 饱和 0.80）。
人看了之后说：**不调整，默认的感觉更漂亮**。所以光照全部回退，只保留地面的数据修复。

### 二、回退内容（`Tools/build_level.py`）

| 项 | 回退后 |
| --- | --- |
| Sun | 7.5 lux，(255,243,230) |
| SkyLight | 1.25，(165,190,235) |
| PP white_temp | 5600 |
| PP saturation | 1.05 |
| PP contrast | 1.04 |
| PP gain | (1.03,1.00,0.97) |
| PP auto_exposure_bias | 不再覆盖（用默认） |

代码里留了两行注释说明「2026-11-27 试过客户端青色，已回退」，避免下次又照着截图去改一遍。

### 三、验证

- 重建：`rebuilt: 9 actors; camera at 8950, -6200, 3900 yaw 0 pitch -2`。
- 截图 `Saved/Screenshots/ground_default_light.png`：金色暖调回来，路面（土路）仍然正确显示。
- 与第 132 节的冷调版本 `ground_final_plaza.png` 对比即可看出差别。

### 四、关于「原作」的口径（本节确立）

- 「原作」= 研究区里的人拍实机截图：`moxiang-study/Docs/MoXiang/lanzhou/lanzhou_01..09.png`，
  研究区 `Docs/style-spec.md` §7 写明「2026-11-23，最可靠的一批，实机」。
- 实测数据（`.hfl` 瓦片表、`.vch` 顶点色、贴图）是**数据口径**；截图是**观感口径**，两者不混用。
- 截图带 2005 年客户端的色调映射/雾/低分辨率，**不能当色彩标定目标**（本次教训）。

### 五、下一步

地面只剩「数据正确 + 默认光」。可选：格边细缝、格间硬切（客户端本来也没有混合），或转建筑/植被。


## 134. 格子感定位：不是镜像，是每格换瓦片（2026-11-27 23:50）

### 一、人的问题

「目前地面上有格子感，是否是镜像贴图的原因？」

### 二、先排除镜像（证据）

- 第 132 节已经用调试材质验证过：UV 在相机处是 (0.175, 0.121)，正好是瓦片表的 cell (44,31)；
  macro 调试材质在同一位置显示的是**土色**（该格 index 41 = 土路）。UV 没有镜像/翻转。
- 本次实验进一步：把索引图强制成「全部 slot 0 + dir 0」，地面**完全平滑，没有任何格子**
  （`Saved/Screenshots/grid_slot0dir0_zoom.png`）。若 UV 镜像，换一张瓦片也照样会有接缝。

### 三、三组对照（同机位 7000,-6200）

| 索引图 | 结果 | 截图 |
| --- | --- | --- |
| 原始（客户端数据） | 2 m 阶梯块：草/土边界 + 草地变体之间的亮度差 | `grid_restored.png` |
| 全部 slot 0 + 客户端方向 | 平滑，只剩很淡的直线接缝（旋转造成） | `grid_slot0dirk_zoom.png` |
| 全部 slot 0 + dir 0 | 完全平滑 | `grid_slot0dir0_zoom.png` |

**结论：格子感 = 每格瓦片不同（草/土相邻 + 草地有 0/17/18/22/30 多个变体）；
方向旋转只贡献很淡的接缝。不是镜像贴图。**

### 四、为什么会比实机截图明显

- 客户端每格也是硬切（`.am2` 无 alpha 图，第 124 节已证），但它是 800×600 + mip，2 m 格只有几个像素；
  我们 1180×688 全屏看近景，一格有几十像素，阶梯就露出来了。

### 五、恢复

- 测试用的索引图已还原（md5 `0d7f8dbd880276316d1301617e0e19f4`），atlas mip 设置已还原，
  重建 `rebuilt: 9 actors`，当前关卡 = 原始数据 + 默认光照。

### 六、可选做法（等人拍板）

- A 保持现状（数据忠实，客户端就是这样）；
- B 格边羽化 20–30 cm（材质里混邻格，观感接近实机截图的柔和边界，但偏离客户端行为）；
- C 只做「同族变体亮度归一」，把草地变体之间的跳变压小，草/土边界保持真实。


## 135. 照客户端源码改地面采样：镜像重复 + 方向矩阵（2026-11-28 00:20）

### 一、人的质疑

「有没可能贴图反了或是旋转角度的问题？我这张截图明显不正常。」

### 二、源码事实（`client_src/.../HFieldObject.cpp` / `d3d_helper.cpp`）

- `HFieldObject::Render` 里地面纹理：`D3DTSS_ADDRESSU/V = D3DTADDRESS_MIRROR`
  —— **U/V 都是镜像重复**，不是普通 wrap。
- 纹理坐标：`D3DTSS_TEXCOORDINDEX = TCI_CAMERASPACEPOSITION` + 每 quad 乘逆视图矩阵再乘 UV 矩阵，
  也就是 **世界坐标 / tileSize（200 cm）** 的连续 UV。
- `SetHFieldTexMatrix4` 的方向矩阵（row-vector 约定，乘在 UV 上）：
  - dir0: (u, v)
  - dir1: `_12=1,_21=1,_41=0,_42=1` → **(v, u+1)**
  - dir2: `_11=1,_22=1,_41=1,_42=1` → (u+1, v+1)
  - dir3: `_12=1,_21=1,_41=1,_42=0` → **(v+1, u)**
  配合镜像，dir1 = -90°、dir3 = +90°。

### 三、我们错在哪

1. 旧材质 `frac(uv*256)` 每格从 0 重新开始 → **每 2 m 一条硬边**，这就是格子感的直接来源。
2. 旧材质转的是 +90°×dir；客户端 dir1 是 **-90°**，**方向反了**（人猜对了）。
3. 客户端用镜像重复，所以同一张瓦片跨格是连续的；我们不是。

### 四、已改（`Tools/build_moxiang_map.py`）

- 用 `tri(t) = 1 - |2*frac(t/2) - 1|` 复现 D3DTADDRESS_MIRROR。
- 方向按客户端矩阵：swap = dir%2，off_u = floor(dir/2)，off_v = swap XOR off_u。
- 保留两个调试开关：`TILE_DIR_INVERT`（AB 转号）、`FORCE_TILE_DIR`（强制方向，用于定位）。

### 五、实验结果（同机位 7000,-6200）

| 配置 | 结果 | 文件 |
| --- | --- | --- |
| 旧：每格硬重启 | 2 m 方块格 | `grid_restored.png` |
| 新：镜像 + 客户端 dir | 同瓦片跨格连续，剩下的是**对角过渡瓦片**拼出的锯齿边 | `mirror_grass_zoom.png` |
| 新 + dir 强制 0 | 锯齿仍在 → 锯齿来自瓦片内容，不是旋转 | `grid_dir0_mirror_zoom.png` |
| 新 + 瓦片 V 翻转 | 锯齿换向，不消失 → 不是贴图上下反 | `grid_vflip_zoom.png` |

结论：**不是镜像/翻转，旋转方向确实反了（已修）**；剩下的 2 m 结构来自瓦片表本身
（相邻格给了不同的草/土/过渡瓦片，如 z=30 行是 41,42,43,41,40,38…）。

### 六、待定

- 当前 = 照客户端的镜像重复（数据忠实），台阶感仍在；
- 若要更接近实机截图的柔和边界，需要做格边羽化（20–30 cm），那会偏离客户端行为。

### 七、验证

- 重建 `rebuilt: 9 actors`；地形材质 `M_Moxiang_Ground`；调试材质已删。
- 截图：`mirror_plaza_default.png`、`mirror_grass.png`、`mirror_grass_zoom.png`。


## 136. 复查「镜像 / 角度 / 180°」：全部排除（2026-11-28 00:50）

### 一、人的怀疑

「我始终坚信可能是镜像或角度问题；角度除了 90 度，有没考虑 180 度？」

### 二、180° 是否有实现

有。客户端矩阵配合镜像后：
- dir1 = (v, u+1) → **-90°**
- dir2 = (u+1, v+1) → **180°**
- dir3 = (v+1, u) → **+90°**

我们的材质按这三个式子实现（swap=dir%2、off_u=floor(dir/2)、off_v=swap XOR off_u），
所以 180° 是覆盖到的；第 135 节修的是 dir1 的转向（之前转反了）。

### 三、整块地面翻转 / 镜像的排除（三点采样）

| 格子 | 瓦片表 | 世界坐标 | 期望 | 实测 |
| --- | --- | --- | --- | --- |
| (44,31) | index 41 Tile_54-92（土路） | (8950,-6200) | 土 | ✅ 土 |
| (44,224) | index 0 tile_54-01（草） | (8950,-44800) | 草 | ✅ 草 |
| (2,2) | index 0（草） | (400,-400) | 草 | ✅ 草 |

若整块上下翻或转 180°，第一点会读成第 224 行 → 应该是草，但实测是土 → **整块没有翻**。

### 四、独立数据对照：客户端小地图

- `moxiang-study/Docs/MoXiang/minimaps/mini_17.jpg`（客户端自带区域图）
- 我们烘的 `Assets/Moxiang/tiles17/ground_17.png`
- 两者**同向**：城市密集区都在**左上**，山体/林地分布一致。

### 五、单张瓦片实验（决定性）

把索引图强制成全图同一张土瓦片（slot 30 = Tile_54-83），dir 0：
`Saved/Screenshots/single_tile_dirt_zoom.png` —— **完全没有格子**，只有连续噪声。

→ 采样链路本身不产生格子；一旦出现格子，必然是「相邻格用了不同的瓦片」。

### 六、格子的真正来源（瓦片内容）

`Saved/Screenshots/tile_sheet_big.png`（各瓦片放大）：
- `Tile_54-81` 是**对角草/土过渡瓦片**（左草右土）；
- `Tile_54-94` 是纯草，`Tile_54-83/92/93` 是纯土；
- 广场一带的瓦片表（z=30 行）：`41,42,43,41,40,38,38,…`，相邻格给的是不同瓦片，
  交界处再叠上 54-81 这类对角过渡片 → 2 m 阶梯 + 斜角。

### 七、可选下一步

- A 保持（数据忠实）；
- B 格边羽化 20–30 cm（把 2 m 台阶抹平，观感更接近实机截图，但客户端没有这个行为）；
- C 把 54-81 这类对角过渡瓦片限制到边界格（需要额外规则，属于改数据）。

### 八、验证

- 当前关卡 = 镜像采样 + 客户端方向 + 默认光照；重建 `rebuilt: 9 actors`。
- 截图：`single_tile_dirt_zoom.png`、`tile_sheet_big.png`、`orient_z44800.png`、`orient_origin.png`、
  `state_after_tests_zoom.png`。


## 137. 乱拼的真因：我把镜像用在了「全局坐标」上（2026-11-28 01:20）

### 一、人的观察（关键线索）

「有些地方衔接得很平滑，有些地方就明显是乱拼的。」

### 二、源码再读一遍（这次读到了差别）

`HeightField.h` 的 `HFIELD_DESC`（我直接从 17.hfl 头解出来，偏移 108 字节处）：

| 字段 | 值 |
| --- | --- |
| fFaceSize | **100 cm** |
| fTileSize | **200 cm** |
| dwFacesNumX/Z | 512 × 512 |
| dwTileNumX/Z | 256 × 256 |
| dwFacesNumPerTileAxis | 2 |

所以「一张瓦片 = 2×2 个 100 cm 面 = 200 cm」——我们的 200 cm 格子假设是对的。

`SetHFieldTexMatrix4` 的 UV 是 **格内局部坐标**：

```
u = (x - x0) / tileSize,  v = (z - z0) / tileSize      // x0, z0 = 该 quad 的原点
```

方向矩阵只做转置 + 平移（dir1 = (v, u+1)，dir2 = (u+1,v+1)，dir3 = (v+1,u)），
配 `D3DTADDRESS_MIRROR`：**+1 过镜像 = 把剩下 0..1 反转**。在局部坐标上就化简成四个纯旋转：

| dir | 采样 |
| --- | --- |
| 0 | (u, v) |
| 1 | (v, 1-u) = **-90°** |
| 2 | (1-u, 1-v) = **180°** |
| 3 | (1-v, u) = **+90°** |

### 三、我错在哪（第 135/136 节作废的那部分）

上一版我用 `tri()` 把镜像作用在**全局** `uv*256` 上，等于**每 200 cm 交替把瓦片镜像一次**。
瓦片本身对称度不够时，每个格子边界都会看到一次镜像翻转 —— 这就是「乱拼」；
而过渡瓦片（54-81 这类本身带柔和渐变）在数据里衔接是好的，所以看起来「有的平滑、有的乱」。

### 四、改动（`Tools/build_moxiang_map.py`）

- `cell = frac(uv * 256)` 回到**格内局部坐标**；
- 方向按上表实现：`swap = dir%2`、`flip_u = floor(dir/2)`、`flip_v = swap XOR flip_u`，
  再 `u' = lerp(u_swapped, 1-u_swapped, flip_u)`、`v'` 同理。
- 删掉 `mirror_map()/tri()` 那套全局镜像。

### 五、验证

- 重建 `rebuilt: 9 actors`；`ground links` 无 `=False`。
- 截图对比：
  - 乱拼（旧）：`mirror_grass_zoom.png`、`mirror_plaza_default.png`
  - 修正后：`local_dir_grass_zoom.png`（草/土边界是柔和过渡）、`local_dir_plaza.png`（广场干净）
- ⚠️ 仍未验证：和实机截图逐像素对比（客户端分辨率低，只做形制/氛围参考）。

### 六、下一步

地面采样已按源码对齐。可继续：把 7 机位重拍一遍存档，或往上做建筑/植被。


## 138. 剩余「拼感」复查：客户端也没有混合（2026-11-28 01:55）

### 一、这次查的是「还剩哪些拼」

1. **.hfl 的 alpha 混合段**：tile 表之后是一个 `dwBoundary` DWORD，
   其后才是 `ALPHA_MAP_HEADER`。17 号图这里 `boundary = 0`
   （`HeightField.cpp::ReadAlphaMapHeader`：`if (!dwBoundary) goto lb_return;`），
   `.am2` 也是 68 字节空壳 —— **客户端没有任何 tile 混合**，硬切是原作行为。
2. **异瓦片相邻统计**（全图 256×256 格）：
   - 相邻且瓦片不同：**59,414** 处；
   - 其中经过过渡瓦片（Tile_54-81 这类对角过渡片）：**7,020** 处；
   - 纯瓦片直接相邻（硬边）：**52,394** 处。
   所以「大部分正常、少部分还有拼」和数据结构一致：大多数相邻是同一套变体
   （Tile_54-91/92/93/94 之间色差只有 8–20），少数是跨材质（草↔土，色差 50–100）。
3. **方向分布**：每个瓦片的 dir 0/1/2/3 基本均分
   （Tile_54-81：347/357/362/362；Tile_54-37 类同），说明地图编辑器对方向做过随机化。
   过渡瓦片被随机转向后，对角方向和邻居对不上，就是零星「没拼对」的来源。

### 二、当前实现（保持客户端行为）

- 格内局部 UV + 四个纯旋转（第 137 节），无全局镜像；
- 无羽化、无颜色校正、无 alpha 混合。

### 三、验证

- 重建 `rebuilt: 9 actors`，`ground links` 无 False。
- `Saved/Screenshots/plaza_down_final.png`（客户端方向）对比 `plaza_down_dir0.png`（强制 dir0）：
  强制 dir0 反而出现更多方块阶梯 —— **旋转是对的，不能关**。

### 四、可选项（等人拍板，不擅自做）

- A 保持现状（客户端行为，硬边只出现在跨材质处）；
- B 只在「跨材质」的边上做 20–30 cm 过渡（观感更好，但偏离客户端）；
- C 把过渡瓦片（54-81/82）的 dir 一律当 0 试一版（如果作者本意如此，能消掉零星错角）。


## 139. 最后那一小块硬边：数据里就有一条 1 格宽的土带（2026-11-28 02:10）

### 一、现象

人截图指出「还有一小块没拼对」，问是数据本身还是没改全。

### 二、定位（按俯视图 → 世界坐标 → 格子表）

俯视图 `top_plaza.png`（从 z=7200 垂直向下看广场）里有一处直角缺口，
按相机参数换算到世界约 (7500, -4100)，对应格子 x≈37、z≈20。

打印该区域瓦片表（G=草，D=土，数字=dir）：

```
     33  34  35  36  37  38  39  40  41
z 19  G3  G1  G2  G2  G2  G2  G2  G2  G2
z 20  G2  G1  G0  G3  D0  D0  D0  D0  D0
z 21  G3  G0  G0  G3  G2  G2  G0  G0  G0
```

- z=20 整行从 x=37 起是 **Tile_54-83（土）**，上下两行（z=19、z=21）都是草；
- 这批相邻格里**没有**过渡瓦片（54-81），所以是硬边。

### 三、实景对照

`stripe_view2.png`：站在 (6900,-4100) 朝 +X 看，正中间就是这块带直角的土块，
和人的截图同一类形状 —— 说明渲染忠实于表格，不是采样漏改。

### 四、结论

- 这一块**是地图数据本身**（1 格宽的土带夹在草里，且没铺过渡片）；
- 客户端同样没有 tile 混合（第 138 节：`.hfl` 的 boundary=0、`.am2` 空），
  它在原作里也是硬边，只是 800×600 + mip 看不出来；
- 要消除只有两条路：改瓦片表（把这条土带换成过渡片）或加格边过渡（都需人同意）。


## 140. 完整城市 + 7 机位：地面在真实场景里成立（2026-11-28 02:40）

### 一、这一步做什么

`GROUND_ONLY` 改回 **False**，把 245 个 actor 的完整兰州城重新打开，
验证新的地面采样（格内局部 UV + 四个旋转）在有建筑、植被、灯光时是否仍然成立。

### 二、验证

- `rebuild_level` → **`rebuilt: 245 actors`**，相机复位 8950, -6200, 3900 yaw 0 pitch -2。
- `Tools\capture_cameras.ps1` → **7 ok, 0 failed**：
  `cam_01_plaza`、`cam_02_gate`、`cam_03_street`、`cam_04_back`、`cam_05_lights`、
  `cam_06_aerial`、`cam_07_road`。
- 观感结论：
  - 广场/街道：土路与草地的过渡是软的，没有 2 m 网格；
  - 俯视（cam_06）：路网与瓦片表一致，建筑压在正确的地面上；
  - 之前的「1 格土带」在城市里被建筑/物件遮住（人此前推测"那里有建筑"，成立）。

### 三、地面之外的已知问题（不属本块，记录备查）

- 竹子/草：贴图偏蓝（`Bamboo_Branch_03` 本身颜色）与纯绿柱状模型；
- 屋顶偏粉、部分建筑平涂（材质块→贴图映射仍不完整）；
- 空中零散黑色碎片（远景树卡）；
- 这些在 7 机位里都能看到，但都不是地面问题。

### 四、地面这块的结论

- **数据与采样层面复刻完成**：瓦片表 + 方向 + `.vch` 顶点色 + 图集 + 远景 macro，均按客户端源码实现；
- **已知差异**（无法在本工程补齐）：22 个瓦片索引客户端本身缺文件（2069 格 = 3.16%）用最常见瓦片兜底；
  200 m 外纯 macro；格边偶有图集 mip 渗色（未量化）；
- **未做**：与实机截图同机位逐像素对照（原作 800×600，只能做形制/氛围对照）。

### 五、下一步

P1 剩余：植被颜色/密度；之后按 `Docs/PLAN.md` 进 **P2 角色**（材质 → 脸 → 动画 → 换替身）。


## 141. 植被第一处修：竹子叶子贴图选错（蓝 → 绿，2026-11-28 03:05）

### 一、现象

人截图指出城门边植被「怪怪的」：蓝色竹子、亮绿条纹圆柱、荧光草。

### 二、定位

- `mod_materials.csv` 里 `baboo_01/03` 的贴图是 `Bamboo_Branch_03.tif | bamboo_branch.tif` 两张；
- 把两张调出来比对（`Saved/Screenshots/bamboo_tex.png`）：
  - `bamboo_branch.tif` = **绿色竹叶**（正确）；
  - `Bamboo_Branch_03.tif` = **蓝色竹叶**（另一个变体）。
- `Tools/place_objects.py::_foliage_texture` 选的是蓝色那张 → 所有竹子发蓝。

### 三、改动

`_foliage_texture`：竹子改为 `bamboo_branch.tif`，并加注释说明为什么不是 `Bamboo_Branch_03`。

### 四、验证

- 重建 `rebuilt: 245 actors`；
- 截图 `veg_after_plaza.png`、`veg_after_road.png`：竹子变绿，蓝色消失。

### 五、仍未修（已知）

- 城门右侧那根**亮绿条纹粗圆柱**：第 122 节记过的「bark 网格尺度过大」，待查；
- 荧光绿草 clump（`pfefab_grass_05` 饱和度/尺寸问题）；
- 叶片的背景没有 alpha 遮罩（TIF 是 RGB，没有 alpha 通道），近看仍是「叶子+背景色」的卡片；
- 屋顶偏粉/平涂（材质块→贴图映射仍不完整）。


## 142. 植被第二处修：竹竿用了竹叶贴图（蓝色竖条）（2026-11-28 03:25）

### 一、现象

竹子周围有**蓝色竖条纹**，看起来像悬空的碎片 / 没对上。

### 二、定位

- `mod_materials.csv`：`baboo_01/03` 只有一个材质 `Branch_03`（竹叶卡），没有竹竿贴图；
- `place_objects.place_all` 的分槽规则是「Bark/Root/Grass → 模型自己的贴图」，
  于是 baboo_01/03 的 **Bark 分块**拿到的是那张**蓝色竹叶**贴图；
- Bark 分块是很细的竖条几何 → 渲染成蓝色竖条，看起来像悬空碎片。

### 三、改动

`place_all`：当模型自己的贴图是竹叶卡（名字含 `branch`）时，Bark/Root/Grass 分块也改用
foliage 贴图（绿色竹叶），不再拿蓝卡。

### 四、验证

- 重建 `rebuilt: 245 actors`；
- `baboo01_after.png`：蓝色竖条消失，竹子主干与叶子都是绿的、直立；
- `veg_after2_plaza.png`：广场两侧竹子变绿。

### 五、关于「悬空 / 倒着」（测过，不是变换问题）

- 全部 121 个 `MX_OBJ_*`：actor 旋转 pitch/yaw/roll **全是 0**（没有倒置）；
- actor 包围盒底部与地面高度比较：**0 个悬空**（>150 cm 的为 0）；
- 网格资产本身：`baboo_01` 280×300×**1160** cm、原点在底部；`basic_grass_02` 681×545×**200** —— 都是 Z 朝上；
- 所以「悬空/倒着」的观感来自**蓝色叶卡 + 没有 alpha 遮罩**（卡片背景是实心的），不是坐标轴又错了。

### 六、仍未修

- 城门右侧那根**粗的亮绿条纹柱**：`baboo_04` 的 Bark 分块（圆柱）太大/贴图拉伸（第 122 节记过）；
- 荧光绿草 clump：`pfefab_grass_05` 没 alpha + 饱和度高 + 尺寸大；
- 叶卡的 alpha 遮罩（TIF 无 alpha 通道，需要按背景色抠）。


## 143. 植被第三处修：骨骼节点还在用旧的 (x, z, -y) 轴交换（2026-11-28 03:50）

### 一、现象

人截图：竹子变成一串「悬浮的卡片格子」——叶子卡在同一根竖线上按行排开。

### 二、根因（正是「轴/角度」那类错）

`export_mod_gltf.build_gltf` 里：

- **顶点**（第 118 节改过）：`convert_position` = `(x, y, z) * 0.01`，**不再交换轴**；
- **骨骼节点**（没跟着改）：
  `translation = (x, z, -y)`、`rotation = (q.x, q.z, -q.y, q.w)`、`scale = (sx, sz, sy)`
  —— 还是旧的 Y-up→Z-up 交换。

于是蒙皮网格按「顶点在一种坐标系、骨骼在另一种坐标系」变形：每张叶卡被拉到对应骨骼的错误位置，
就出现了那串悬浮卡片格子。所有带骨骼的物件（baboo_01/02/03、basic_grass_01/02、basic_bush_01/02）都中招。

### 三、改动

- `Tools/export_mod_gltf.py`：骨骼节点的 translation / rotation / scale 改成和顶点同一套
  （`(x,y,z)*0.01`、四元数不换分量、缩放不换分量）。
- 重新导出 **14 个物件 glTF**（`Saved/scratch/reexport_objects.py`），
  再重建两次让导入预算把所有模型重新导入（192 → 240 → **245 actors**）。

### 四、验证

- 重建 `rebuilt: 245 actors`；
- `Saved/Screenshots/baboo01_bones_fixed.png`、`baboo01_closeup.png`：竹子叶片回到竹竿上，
  不再是一排排悬浮方卡；
- `veg_after3_plaza.png`：广场两侧竹子正常。

### 五、仍未修

- 城门右侧那根**粗亮绿条纹柱**（`baboo_04` 的 Bark 圆柱过大 / 贴图拉伸，第 122 节已知）；
- **荧光绿草**：`pfefab_grass_05` 无 alpha + 饱和度高；
- 叶卡缺 alpha（TIF 无 alpha 通道），近看仍是实心背景。


## 144. 物件摆放：位置/朝向/缩放全部对齐数据表（2026-11-28 04:10）

### 一、人的要求

「摆放的位置朝向角度这些一定要与数据吻合。」

### 二、查出来的错

`tables/map_objects.csv` 每行是：

```
map_id, model, flag, scale_x..z, x, y, z, rot_x, rot_y, rot_z, rot_w, extra
```

`rot_*` 是**四元数**（研究区 `Tools/parse_map_objects.py`：源文件行格式
`<model> <flag> <sx sy sz> <x y z> <qx qy qz qw> <mode>`）。

- 17 号图 137 个物件：**135 个是 (0, 1, 0, 0) = 绕 Y 轴 180°**，另 2 个是 (0,1,0,0.91/0.99)；
- `place_objects.place_all` 里 spawn 时写死 `unreal.Rotator(0.0, 0.0, 0.0)`
  —— **朝向完全没读数据**，所有物件都朝同一方向（等于全部反了 180°）。

### 三、改动（`Tools/place_objects.py`）

- 新增 `_object_rotation(row)`：读四元数、归一化，按位置同一套基变换
  （客户端 X 右 / Y 上 / Z 前 → UE `(x, -z, y)`，等价绕 X +90°）转成 UE `Quat` 再 `.rotator()`；
- StaticMeshActor / SkeletalMeshActor 的 spawn 都改用这个 rotation。

### 四、验证（机器检查，不是眼看）

重建 `rebuilt: 245 actors` 后，把 121 个已摆放物件逐个和 CSV 对照：

```
checked 121 of 137 mismatch 0        # 位置差 ≤1 cm、缩放缓差 ≤0.01
```

- 旋转：119 个 yaw=180（对应 (0,1,0,0)）、2 个 91°/95°（对应两条非单位四元数，归一化后）；
- 截图 `rot_applied_plaza.png`、`rot_applied_road.png`。

### 五、仍未修

- 城门右侧粗亮绿条纹柱（baboo_04 Bark 圆柱）；
- 荧光绿草（pfefab_grass_05 无 alpha + 饱和度高）；
- 叶卡缺 alpha。


## 145. 「乱七八糟」的具体对象与原因（2026-11-28 04:30）

### 一、两张图里是什么

- 那根**亮绿带黄条纹的粗柱**：`Baboo_04.MOD` 的竹竿/木料 chunk。
  该模型有 10 个 chunk（8 个 box 状竿段 + 2 张叶卡），整体 10.3 m 宽、5.4 m 高；
  表里 10 个 Baboo_04 实例都是 `scale 1.0`、`rot (0,1,0,0)`，
  摆放与数据**逐项核对一致**（第 144 节：121/121，位置 ≤1 cm、缩放 ≤0.01）。
- 旁边的小绿「碗」、木块：同一个模型的其它 chunk —— 它们本来就散在 10 m 范围内。
- 所以「乱」不是摆错，是这三条：
  1. **树皮贴图被放大**：bamboo_bark_01（绿底黄条纹，竹子节）套在 1 m 粗的竿段上；
  2. **叶卡没有 alpha**：TIF 是 RGB 无 alpha 通道 → Masked 材质不遮罩，整张卡都是实心；
  3. 同一个模型 chunk 之间跨度大（模型本身如此）。

### 二、下一步（建议顺序）

1. **给叶/草卡片做 alpha 抠图**：按背景色生成 RGBA PNG（`Saved/converted_textures/*_cut.png`），
   导入后 Masked 材质才会真的切出叶子轮廓 —— 竹子、草、灌木、树一次性受益；
2. 再看 `Baboo_04` 的竿段粗细是否和客户端一致（需要与实机截图/模型缩略图对照）；
3. 草（pfefab_grass_05）饱和度。


## 146. 叶卡 alpha 抠图试过 → 更糟，已回退（2026-11-28 04:55）

### 一、试了什么

按背景色给叶片/草卡片生成 RGBA（`stem_cut.png`），让 Masked 材质真的切出叶子轮廓。

### 二、结果：更糟

- 竹子变成大片浅绿实心多边形、广场出现灰色大卡片 —— 比之前更难看；
- 原因（推断，未逐项验证）：masked + 图集/贴图 mip 平均后 alpha 变半透明，卡片边缘糊成大片；
  且 `_ensure_texture_asset` 用「文件名 stem」做资产名，`bamboo_branch_cut` 生成了新资产、
  旧材质仍指向被删的旧贴图，出现黑/灰材质。

### 三、处置（已回退）

1. 撤掉 `_find_texture_source` 里优先用 `_cut.png` 的分支；
2. 删掉 `_cut` 贴图资产与 `M_Obj_*` 材质，重建两次让贴图/材质按原流程重新生成；
3. 删除试验工具 `Tools/cutout_leaf_cards.py`；
4. 当前画面 = 第 144 节状态（`reverted_plaza2.png`）。

### 四、教训

- 改贴图导入路径会牵动「资产名 → 材质 → 实例」整条链，回退时必须**同时**清贴图和材质，
  只删贴图会留下指向空资产的材质（黑/灰块）；
- masked 材质对 mip 很敏感，叶片抠图不是「生成 alpha 就完事」，要么关 mip，要么用 alpha test 阈值。

### 五、下一步（未做）

- 先把 `Baboo_04` 的几何与数据对齐再谈观感：它的 `Bark` chunk 变换后是 97×433×102 cm，
  像一根 1 m 粗的「柱子」；需要确认 NODE_TM 的缩放是否该作用在它身上（对比 raw 尺寸）。


## 147. 第一处（Baboo_04）：NODE_TM 的缩放把竹竿吹成 1 m 粗（2026-11-28 05:20）

### 一、办法

人定的：**一处一处来**，先解决城门/广场边这丛 Baboo_04（粗条纹柱 + 散块）。

### 二、数据

`baboo_04.mod` 每个 chunk 原始尺寸 vs 应用 NODE_TM 之后：

| chunk | raw (x,y,z) cm | 应用 NODE_TM 后 | NODE_TM scale |
| --- | --- | --- | --- |
| Bark | 30 × 522 × 32 | **97 × 433 × 102** | (3.23, 0.83, 3.23) |
| Bark01 | 24 × 75 × 25 | 64 × 51 × 67 | (2.67, 0.68, 2.67) |
| Object01 | 31 × 398 × 32 | 100 × 330 × 102 | (3.23, 0.83, 3.23) |

raw 是「30 cm 宽、5.2 m 高的细竹竿」，NODE_TM 的非均匀缩放把它吹成 1 m 粗的柱子。
其它 chunk 的 scale 也都在 1.9–2.7 之间。

### 三、试法（只针对这一处）

用 `Saved/scratch/baboo04_no_scale.py` **只重导 baboo_04**：保留 NODE_TM 的平移和旋转，
**不乘缩放**，其余模型不动；重建后 `MX_OBJ_baboo_04_012` 包围盒从 1028×986×540 变成 632×582×540。

### 四、看到的结果

- `baboo04_open.png`（旷野里同一个模型）：竹竿变成细高、带节的竹竿，叶片成簇；
- 城门边那两张图里的「1 m 粗糖果柱」明显变细。

### 五、待确认 / 下一步

- 这个「不乘 NODE_TM 缩放」是否就是正确做法，需要人看一眼旷野那张图；
- 如果是：把规则限定成「竹子类模型（baboo_*）的 NODE_TM 缩放不参与」，逐个模型验证；
- 如果不是：回退到 `Saved/scratch/reexport_objects.py` 重导一遍即可（脚本保留）。

### 六、A/B 对照（同一机位 11029,-19944）

- `baboo04_A_scale.png`：乘 NODE_TM 缩放 → 1 m 粗的绿色柱状体、下方还有一块悬空绿块；
- `baboo04_B_noscale.png`：不乘缩放 → 细竹竿 + 顶部叶簇，比例正常。
结论：**这一处应不乘 NODE_TM 缩放**（baboo_04.gltf 已按此导出并提交 f75350e）。


## 148. 叶片卡片的真解法：TIF 第 4 通道就是 alpha（2026-11-28 05:45）

### 一、去研究区查到的

- 客户端 prop 渲染 `PLMeshObject.cpp` 用像素着色器做 **alpha test**：
  `dwAlphaRef = INL_GetAlphaRefVaule()`，把 `dwAlphaRef/255` 传给 shader。
- 叶/草卡片的源文件是 **32-bit TIFF**：`BitsPerSample=(8,8,8,8)`、`SamplesPerPixel=4`，
  但 `ExtraSamples=0`（未标注），**Pillow 按 RGB 解码、把第 4 通道丢了**。
- 把 ExtraSamples 标成 1（associated alpha）后重开：`mode=RGBA`，alpha 均值 49/255、约 72–80% 全透明
  —— 正好是叶片/草叶的镂空形状。

### 二、做法（`Tools/tif_alpha_png.py`，新增）

1. 读 TIF 原始字节，把 TIFF tag 338 写成 1；
2. Pillow 读出 RGBA，存成 `Saved/converted_textures/<stem>.png`；
3. `place_objects._find_texture_source` 本来就优先用这个目录的 `<stem>.png`，
   资产名不变（不会再出现上次那种 `*_cut` 新资产、材质指空的问题）。

运行（需要带 Pillow 的 Python，编辑器自带的没有）：

```bash
python Tools/tif_alpha_png.py bamboo_branch bamboo_branch_01 bamboo_branch_02 bamboo_branch_03 pfefab_grass_05 pfefab_tree_leaves_9 pfefab_tree_leaves_4
```

### 三、验证

- 删掉这些贴图与 `M_Obj_*` 材质后重建 → `rebuilt: 245 actors`；
- `alpha_bamboo.png`：竹叶成片、竹竿细，和实机那簇接近；
- `alpha2_plaza.png` / `alpha2_road.png`：广场、街道的竹子/草都变成镂空叶片。

### 四、下一步

- 把其余叶卡（灌木、树、远景树卡）也跑一遍这个工具；
- 草的颜色偏荧光（`pfefab_grass_05` 本身饱和度），下一步单独调。


## 149. 道具/植被改为「先理清再动手」：新增管线规范（2026-11-28 06:10）

### 一、人的要求

不要一处一处瞎修；把资源与数据的关系理清楚，按严谨流程一类一类做。

### 二、产出

新增 **`Docs/PROP-PIPELINE.md`**（道具/植被管线规范），把所有环节写成可核对清单：

1. 数据源：`map_objects.csv`（位置/四元数/缩放）、`maps/<n>.txt` 源格式、`mod_materials.csv`、贴图目录、源码；
2. `.mod` 结构：28 字节头（C=网格数）→ 1444 字节材质块（+0x9C 贴图1、+0x31C 贴图2、+0x50C 材质名、+0x04/08/0C 颜色）→ 网格分块（324 字节前置块含网格名与 NODE_TM、顶点 Y 上/厘米）；
3. 贴图规则：叶/草卡是 32-bit TIFF，第 4 通道=alpha，但 `ExtraSamples=0`，必须用 `Tools/tif_alpha_png.py` 改标注后导出 RGBA；
4. 几何规则：轴、NODE_TM（缩放不能一律乘）、骨骼必须与顶点同轴；
5. 摆放规则：`UE=(x,-z,y)`、四元数基变换、缩放照表；
6. **分类核对表**：草 / 竹 / 灌木树 三张，逐项填；
7. 每类固定 7 步流程（核对表 → .mod → 贴图 → 导入 → 材质 → 摆放 → 验收）。

### 三、核对中发现并纠正的

- `mod_materials.csv` 的 `meshes` 列（20/21）**不是网格分块数**：实测 `basic_grass_01/02` 各只有 **1 个** mesh chunk；
- `Pfefab_Grass_02` 也是 4 通道（alpha 80% 透明），已补跑 `tif_alpha_png.py`；
- 草模型 raw 高 **200 cm**（`basic_grass_02` 681×545×200），与实机草丛高度是否一致 ⚠️ 未核。

### 四、验证

- 重建 `rebuilt: 245 actors`；
- `grass_alpha.png`：草叶是细长叶片（不再是实心卡片），颜色仍偏荧光（贴图本身，未校正）。

### 五、下一步（按规范执行）

草这一类的核对表已填完，只差「荧光绿是否与实机一致」这一项；接着按同一模板做**竹 → 灌木/树 → 建筑摆件**，每类做完更新核对表并截图验收。


## 150. 竹这一类核对完成（2026-11-28 06:35）

按 `Docs/PROP-PIPELINE.md` 第 7 节的 7 步走完竹：

| 项 | 结论 |
| --- | --- |
| 实例 | `Baboo_01`×5、`_02`×26、`_03`×27、`_04`×10（共 68） |
| 分块 | `_01/_02/_03` 各 2 块（叶卡 + 竿，竿带 10 根骨骼）；`_04` 10 块 |
| 材质块（直接读 .mod） | `_01/_03`：`Bamboo_Branch_03.tif` + `bamboo_branch.tif`；`_02`：`bamboo_bark_03`；`_04`：`bamboo_bark_01` |
| 竿粗 | `_03` 的竿 raw 9×964×9 cm（正常）；`_01`/`_02` 的 Bark 块 103/171 cm 宽（⚠️ 可能含多根，未核） |
| NODE_TM 缩放 | `_01/_02/_03` = 1.0；`_04` 1.9–3.2 → 已按不乘导出 |
| alpha | `bamboo_branch` 72% 透明，Masked 生效 |
| 摆放 | 121/121 与表一致 |

验收截图：`bamboo_accept.png`（细竹竿 + 镂空叶）、`alpha_bamboo.png`。

待定：材质块两张贴图各是什么用途（颜色/alpha）尚未从源码确认，当前用 tex1 颜色 + 其第 4 通道 alpha。

下一步：按同一模板做 6.3 灌木/树/远景树卡。


## 151. 竹/草：两处被忽略的细节（alpha 阈值、骨骼 inverse bind）（2026-11-28 07:05）

### 一、alpha test 阈值

源码：`typedef.h:77 #define DEFAULT_ALPHA_REF_VALUE 200`，
`CoD3DDevice.cpp:210` 用它初始化，`PLMeshObject.cpp:284` 把 `dwAlphaRef/255` 传给像素着色器。
= 客户端只保留 **alpha > 0.784** 的像素；UE Masked 默认 clip 是 0.333，所以我们多留了一倍的半透明边缘。
已改：`place_objects._ensure_texture_material` 设 `opacity_mask_clip_value = 200/255`。

### 二、骨骼 inverse bind 矩阵

`add_inverse_bind` 原来写的是**单位矩阵**，但 `.mod` 顶点本身就是绑定姿态
（`anm` 文档：骨骼没有位置数据），所以 rest pose 必须是 `bone * IBM = I` →
IBM 应为骨骼绑定世界矩阵的逆。写单位矩阵等于让每个顶点被骨骼再变换一次，蒙皮物件会拉伸/错位。
已改为按骨骼层级组合世界矩阵再求逆。

### 三、贴图槽位结论（关掉待定项）

`material.cpp` 把材质块的三张槽位读成 **DIFFUSE / REFLECT / BUMP**：
tex1 = 漫反射（颜色+第 4 通道 alpha），tex2 = 反射贴图。我们之前"tex2 是不是 alpha"的疑问到此关闭。

### 四、验证

- 重导 14 个物件 glTF + 重建 `rebuilt: 245 actors`；
- `ibm_bamboo.png`、`ibm_grass.png`：竹竿贴图正常、草叶切割更干净（阈值 0.784）。

### 五、仍未解

- 草 2 m 高（数据如此）与实机观感的差异；
- `Baboo_01/02` 的 Bark 块 103/171 cm 宽是否为多根合块。


## 152. 竹叶偏移：竿块用叶卡纹理包了 12 圈（2026-11-28 07:30）

### 一、人的反馈

「竹还是有些不对，有些叶子都是偏离的，而且很厉害。」

### 二、排查

- 先怀疑「叶卡没蒙皮、竿有蒙皮」→ 把蒙皮整个关掉（`EXPORT_SKIN = False`，道具本来不动画），
  重导 14 个 glTF、重建 245 actors；
- 结果：竹竿仍是一根细柱，**沿柱身每隔一段一串叶子**（`noskin_bamboo2.png`），叶卡本身在底部。

### 三、读数据（关键）

| chunk | UV 范围 | 尺寸 |
| --- | --- | --- |
| `baboo_01 Branch`（叶） | u 0.63–1.0, v 0–1 | 280×1160×301 |
| `baboo_01 Bark`（竿） | **u 0–1, v 1.24–12.68** | 103×1085×92 |
| `baboo_03 竿` | u 0–1, v 0–13.8 | 9×964×9 |

也就是说：**竿块的 UV 把整张叶卡（含叶子和中间的竿）在竖直方向重复 12 次，横向铺满一圈**。
客户端材质只有一张 diffuse（叶卡），所以原作里竿子应该也是这样贴的 —— 这能解释「一串叶子」，
但也说明我们对 **竿块该用哪张贴图/哪段 UV** 还没真正搞懂。

### 四、当前处置

- 保留 `EXPORT_SKIN = False`（道具不蒙皮更稳，叶卡不再被骨骼二次变换）；
- 未做进一步改动，等确认「竿块到底该采叶卡的哪一段」再动。

### 五、下一步要查的

1. 叶卡纹理里竿所在的位置（u 区间）——如果竿块应该只采中间一列，那 UV 0..1 就是被我们读错了；
2. 或在客户端 `.mod` 里竿块是否有独立的 UV 通道/材质索引（面组 `g_mtl` 目前读到 0xFFFFFFFF）；
3. 对照实机截图：竿身是纯绿带节，说明**大概率不该用叶卡**，需要找到竿的贴图来源。


## 153. 竹叶偏移的根因：.mod 是「多材质 + 面组」，我们只读了 0 号材质（2026-11-28 07:50）

### 一、实测出的结构

- 文件头 7 个 DWORD：`[2] 材质数`、`[3] 网格数`、`[6] 骨骼数`；
- **材质表**：每块 1452 字节，`payload = 28 + i*1452 + 8`，
  块内 `+156` 纹理1、`+796` 纹理2、`+1308` 材质名；
- `baboo_01` 有 **6 个材质**：
  `Branch_03 / Branch_01 / Branch_02`（叶，Bamboo_Branch_0X.tif）
  + `Bark_02 / Bark_03 / Bark_01`（竿，bamboo_bark_0X）；
- 每个**面组**头第一个 DWORD 是 `dwMtlIndex`（`face_group.h`），指向材质表。

### 二、为什么现在不对

我们一直「整个模型用一张贴图 + 按 chunk 名字猜 Bark/Branch」，于是：
- 竹竿块被套上叶卡（UV 竖直重复 12 次 → 沿竿一串叶子）；
- 叶片和竿的材质关系完全错位 → 叶子看起来「偏离」。

### 三、结论

不是贴图坏、也不是蒙皮问题，是**解析器只读了 0 号材质、没有按面组分配材质**。

### 四、下一步（需要重写解析器）

按 `face_group.h` / geometry 读取器重写 `.mod` 解析：材质表 + 面组 → 每个面组一个 primitive 和材质，
再导入 UE 成多材质网格；然后所有 265 个道具都走同一套。


## 154. 多材质导出试过一版：导入后槽位顺序不对，已回退（2026-11-28 08:40）

### 一、做了什么

- 解析器读到「`.mod` 有 N 个材质 + 面组 dwMtlIndex」，按面组导出 primitive，并写 sidecar
  `<stem>.materials.json`（槽位 → diffuse/opacity）；
- `place_objects` 按 sidecar 给每个槽位挂贴图（opacity 非空则用 opacity 的彩色叶卡 + alpha）。

### 二、结果：画面坏掉

叶子变成巨大绿色平面（`slots_bamboo2.png`）。最可能：**导入到 UE 后材质槽顺序 ≠ 我们导出
primitive 的顺序**（导入器可能按材质名排序/合并），于是大几何被挂上叶卡材质。

### 三、处置（已回退）

`git checkout` 还原 `Tools/export_mod_gltf.py` 与 `Tools/place_objects.py`，
重新导出 glTF、清空 Props 贴图/材质、重建 242 actors，画面回到上一版（`reverted_bamboo3.png`）。

### 四、已确认、下次可用的结论

- baboo_01 的 6 个槽位（导出时顺序）：`Bark_01/03/02`（竿）+ `Branch_02/01/03`（叶卡）；
- 叶卡的彩色图在 **opacity 槽**（`bamboo_branch.tif`），diffuse 是蓝色遮罩；
- 所以「竿→bark、叶→opacity 彩图」这个映射是数据支持的。

### 五、下一步必须先查

**导入后 UE 里的槽位顺序和名字**（`component.get_material(i).get_name()` 与 sidecar 对照），
再决定按名字还是按索引绑定；不要假设 primitive 顺序。


## 155. 多材质打通：按面组导出 + 按槽位名绑材质（2026-11-28 09:20）

### 一、改了什么

1. `Tools/export_mod_gltf.py`
   - 新增 `parse_materials()`：按 `FILE_MATERIAL_HEADER` 读材质表（1444 + tag/size，stride 1452），
     取 **DIFFUSE（槽 1）**、**OPACITY（槽 6）**、材质名（payload+1308）；
   - `read_mesh()` 保留面组 `(dwMtlIndex, 起始三角形, 面数)`；
   - `build_gltf()` **每个面组一个 primitive**，材质名 = 该材质的 diffuse 贴图名；
   - 导出时写 sidecar `<stem>.materials.json`（槽位顺序的 material/diffuse/opacity）。
2. `Tools/place_objects.py`
   - 读 sidecar 建立 `槽名 → 贴图` 表：opacity 非空则用 opacity（叶卡的彩色图在 opacity 槽），
     否则用 diffuse（树皮）；
   - 绑定**按 UE 的 material_slot_name**，不按索引；UE 会把 `x.tga` 变成 `x_tga`，已做归一化；
   - `_mesh_material_slots()` 同时支持 `static_materials`（StaticMesh）和 `materials`（SkeletalMesh）。
3. `EXPORT_SKIN` 回到 **True**：叶卡块是蒙皮的，关掉蒙皮会让顶点（骨骼空间）散成巨大平面。

### 二、验证

- `baboo_01` 导入后 6 个槽、顺序与导出一致：
  `0 bamboo_bark_01_tga / 1 bamboo_bark_03_tga / 2 bamboo_bark_02_tga / 3 Bamboo_Branch_02_tif / 4 Bamboo_Branch_01_tif / 5 Bamboo_Branch_03_tif`；
- 场景里 `MX_OBJ_baboo_01_000` 的 6 个槽材质：
  `M_Obj_bamboo_bark_01 / _03 / _02 / M_Obj_bamboo_branch ×3` ✅（竿=树皮、叶=叶卡）；
- 重建 `245 actors`；截图 `skin_group_bamboo.png`（竹林成形）、`skin_group_city.png`（城内竹叶成簇）。

### 三、仍未解决

- 竹叶偏深（opacity 贴图本身颜色），与实机亮绿有差距；
- 草/灌木/树的材质现在也走同一套（需逐类核对槽位）。


## 156. 位置「倒着」的真因：蒙皮模型没做 Y-up→Z-up（2026-11-28 10:05）

### 一、人的反馈

「怎么位置是倒着的」「往侧面倒了，刚好与正立面成 90 度」。

### 二、定位（机器核对，不是看）

- 所有 props 的 pitch/roll 都在 ±20° 内 → **摆放数据没问题**；
- 但包围盒出卖了：`MX_OBJ_baboo_01_000` = **156 × 448 × 161 cm**（长轴在 Y、高只有 1.6 m），
  `baboo_03` = 222×505×221 —— **整株躺在地上**。

### 三、原因

glTF 的**蒙皮网格在导入时忽略节点变换**，UE 的 Y-up → Z-up 旋转到不了顶点；
静态网格靠节点变换做轴转换，所以只有带骨骼的（竹、草、灌木、树）躺下，摆件正常。

### 四、修法

`export_mod_gltf.py`：只要模型里有任何蒙皮块，就把轴转换**烘进几何**：
顶点 `(x,y,z) → (x, z, -y)`、法线同样、骨骼平移同样、骨骼四元数按 `R·q·R⁻¹`（R = 绕 X +90°）转换；
IBM 用转换后的骨骼世界矩阵重新求逆，静态模型仍交给导入器转。

### 五、验证

| 模型 | 修前包围盒 (X,Y,Z) | 修后 |
| --- | --- | --- |
| `baboo_01` | 156 × 448 × 161 | **140 × 150 × 580** |
| `baboo_03` | 222 × 505 × 221 | **198 × 215 × 571** |
| `baboo_02` | 153 × 394 × 124 | **178 × 208 × 496** |

长轴回到 Z（竖直），重建 `245 actors`；`ready_default.png`、`ready_city.png`。

### 六、附带修正

槽位配色规则：**颜色取 DIFFUSE**，只有名字以 `Branch` 开头的叶卡材质用 OPACITY 槽的彩色图
（竹叶的彩色图在 opacity 槽；草的颜色在 diffuse，opacity 是干草遮罩，套错会整片变橙）。


## 157. 道具全量机器核对（照地面那套方法）（2026-11-28 10:40）

### 一、方法（和地面一致：先有期望值，再逐项比对）

地面当时是「客户端采样公式 → 期望 → 逐格核对」；道具版把期望值做成三层：

| 层 | 期望值来源 | 比对对象 | 容差 |
| --- | --- | --- | --- |
| 摆放 | `map_objects.csv`（x,y,z / 四元数 / 缩放），`UE=(x,-z,y)`、四元数用 `place_objects._object_rotation` 同一份代码 | 场景里 actor 的位置/朝向/缩放 | 2 cm / 1° / 0.02 |
| 尺寸 | 导出 glTF 里 POSITION accessor 的 min/max（米 → 厘米） | 网格 `get_bounds()`（网格空间） | 5 cm 或 5% |
| 站姿 | 同一份尺寸：数据里最高的一轴必须是 Z | 实际包围盒 Z 是否为最大（仅对明显细高的模型生效） | — |
| 材质 | sidecar `<stem>.materials.json`（面组 → diffuse 名） | UE 网格的 `material_slot_name`（集合比较，UE 会合并同材质 primitive） | 名称必须齐全 |

工具：**`Tools/verify_props.py`**（可复用，编辑器内跑）

```python
exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/verify_props.py", encoding="utf-8").read())
```

期望输出：

```
verify_props: checked 121 of 137 rows (16 skipped: effects / distant tree cards), problems 0
verify_props materials: 10 models, problems 0
```

### 二、结果

- **121/121** 已摆放道具：位置、朝向、缩放、尺寸、站姿全部与数据一致，0 问题；
- **10 个模型**的材质槽与 sidecar 一致，0 问题；
- 跳过的 16 行是 `fire` / `titan_smoke`（特效）与 `map_17_*`（远景树卡，还没摆）。

### 三、核对过程中发现并修掉的（工具自身的坑，不是数据）

- 期望尺寸要按**排序后的三条边**比（蒙皮模型烘了 Z-up，轴序会变）；
- `mesh.get_bounds()` 是网格空间，**不要乘 actor 缩放**；
- UE 会把同材质 primitive **合并**，槽位数量要按集合比，不能按数量比；
- `MX_OBJ_<stem>_<index>` 里 stem 自己带下划线，按前缀切不能用 split。

### 四、下一步

按同一套把「灌木/树」这一类补完（目前 basic_bush_01/02、basic_tree_01/04 的位置和槽位都过，
但还缺：树叶颜色、密度、远景树卡 `map_17_*` 的摆放）。


## 158. 灌木/树这一类：叶卡「颜色 + 镂空」合图，以及导入预算的坑（2026-11-28 11:30）

### 一、数据核对（第 6.3 节）

| 模型 | 实例 | 网格块 | 材质 |
| --- | --- | --- | --- |
| `Basic_Bush_01` | 11 | 1 块（1916 顶点，带骨骼） | 4 个叶材质 `Leaves_Dark/Mid/End/#0` |
| `Basic_Bush_02` | 10 | 1 块（同上） | 4 个叶材质 |
| `Basic_Tree_01` | 3 | 4 块（Bottom_Leaf / Bark / Root / Leaves） | 树皮 + 4 种叶 |
| `Basic_Tree_04` | 2 | 4 块 | 树皮 + 4 种叶 |
| `Map_17_*` | 4 | — | 远景树卡，**尚未摆放** |

叶材质的 **DIFFUSE 和 OPACITY 是两张不同的图**（如 `Pfefab_tree_leaves_9.tif` + `Pfefab_tree_leaves_4.tif`）。

### 二、做法

新增 **`Tools/combine_leaf_cards.py`**：按客户端规则把两张图合成一张 RGBA
（RGB = diffuse，A = opacity TIFF 的第 4 通道），输出到 `Saved/converted_textures/<diffuse>__<opacity>.png`；
`place_objects` 若有合图就用它，没有才退回旧规则。共合成 10 张（竹 3、草 3、树 4）。

同时清理了 `Saved/converted_textures` 里上次失败实验留下的 `*_cut.png`（22:59 那批）；
所有卡片 TIFF 都重跑 `tif_alpha_png.py`（UE 不能直接导入 32-bit TIFF）。

### 三、发现并修掉的坑：导入预算

`MAX_IMPORTS_PER_RUN` 原来是 **16**，一次重建里贴图导入额度用完后，后面的槽位拿到空贴图，
直接退回纯色材质 `M_Obj_flat_tree` —— 树上那些巨大的深色四边形就是它。
改成 **400**，重建后 `basic_tree_01` 的 5 个槽位全部正确：
`Leaves_3 / Leaves_2 / Leaves_4 / basic_tree_bark_01 / Leaves_1`（4 个 MASKED + 1 个 OPAQUE）。

### 四、验证

- `verify_props`：**121/121 行、10 个模型，0 问题**；
- `tree_fixed.png`：叶卡已镂空（能看到一片片叶子），不再是实心大平面。

### 五、仍未解决

- 树/灌木的叶卡尺寸偏大、颜色偏暗（贴图本身暗 + 每张卡上的叶子被放大），与实机密度差距明显；
- `Map_17_*` 远景树卡还没摆（世界坐标待确认）。


## 159. 竹/草外形不对的真因：材质索引倒序（外加导出一直是旧文件）（2026-11-28 00:40）

### 一、症状

竹叶/竹竿的外形和位置都不对：叶卡挂着树皮贴图、竿子挂着叶卡，整丛看着像散开的绿叶扇。

### 二、根因（数据层面的三个问题）

1. **面组材质索引是倒序的**。`dwMtlIndex` 从材质表**末尾往前数**：
   | 模型 | 面组 mtl | 正向读（错） | 倒序读（对） |
   | --- | --- | --- | --- |
   | `baboo_01` 叶卡块 | 5,4,3 | Bark_01/03/02 | **Branch_03/01/02** |
   | `baboo_01` 竿块 | 2,1,0 | Branch_02/01/03 | **Bark_02/03/01** |
   | `baboo_03` 竿块 | 0 | Branch_03 | **Bark** |
   | `basic_tree_01` 树皮块 | 4 | Material #0 | **树皮** |
2. **蒙皮模型的导出一直在失败**：`add_inverse_bind` 改签名后调用点没跟上，
   批量导出对带骨骼的模型全部报错退出，`reexport_objects.py` 只在末行打印，
   于是 **glTF 和 sidecar 都是旧的**（baboo_01 的 sidecar 停在 23:41）。
3. **sidecar 不由批量路径生成**：`main()` 之外的调用不写 `.materials.json`，
   已抽出 `write_sidecar()` 供两边共用。

另外：**不要再把 Y-up 烘成 Z-up** —— UE 的 glTF 导入器（含蒙皮网格）已经做这一步，
再烘一次会变成躺倒。`bake_z_up` 置为 `False`。

### 三、验证

- 重导 14 个模型（全部 ok，含蒙皮）→ 清空 Props 网格/材质/贴图 → 重建 245 actors；
- `verify_props`：**121/121 行、10 个模型，0 问题**（位置/朝向/缩放/尺寸/站姿/材质槽）；
- `ok_default.png`：牌坊两侧出现**细竹竿 + 竹叶**；`ok_city.png`：城门边的竹竿清晰、草叶成片。

### 四、教训

- 批量脚本必须把每个模型的 stderr 打出来，不能只看 `returncode`；
- 改函数签名后要一次性搜完所有调用点（这次漏了 build_gltf 里的 IBM 调用）；
- 判断朝向：先比 glTF 里的 POSITION 包围盒，再看屏幕，别凭观感。


## 160. 竹/草/树收尾：材质倒序修正后外形正确；剩一处空槽（2026-11-28 01:05）

### 一、本轮做成

- 面组材质索引倒序修正后（第 159 节），竹、草、树的外形/位置经 `verify_props` 核对：
  **121/121 行、10 个模型，0 问题**；
- 带 alpha 的贴图统一走 MASKED（`_is_masked` 读 PNG 的 color type），
  树皮这类 90% 透明的卡片不再被画成实心黑块；
- 新增 `rebind_materials()`：重建末尾补一遍槽位，修“导入未完成时分配不到材质”的槽。

### 二、效果

- `tree_bark.png`：树是棕色树干 + 红/橙/绿叶片（与实机秋树一致）；
- `ok_default.png` / `ok_city.png`：牌坊两侧细竹竿 + 竹叶，城门边草成片。

### 三、未解决（记下来，下一步）

`basic_tree_01` / `basic_tree_04` 每次重建后**第 5 个槽（树皮）会是空**（None），
在编辑器里再跑一次 `place_objects.rebind_materials()` 才补上；补上后画面正确。
说明 `component.set_material(4, ...)` 在重建过程中没有生效（组件槽数与资产槽数不同步），
需要在重建流程里改成“先设资产默认材质、再设组件覆盖”，或者把 rebind 放到重建之后执行。

### 四、可复用的核对

```python
exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/verify_props.py", encoding="utf-8").read())
# 期望：121 of 137 rows ... problems 0 / materials: 10 models, problems 0
```


## 161. 位置核对：灌木/部分竹子陷地，已加“贴地”检查（2026-11-28 01:35）

### 一、新发现

`verify_props` 增加 `check_ground`：用 `terrain_height(x,z)` 对比每个道具的包围盒**底面**。
结果是灌木和部分竹子**陷进地面**：

```
basic_bush_01  bottom 4043 vs ground 4263  (delta -220)
baboo_03       bottom 3882 vs ground 4126  (delta -244)
```

（改动前是 -300，改成“按包围盒底面贴地”后变成 -220，说明偏移量没算全。）

### 二、已做

- `place_objects` 用 `_mesh_ground_offset(mesh)`（= bounds.origin.z - extent.z）抬高 spawn 位置；
- 但真实偏差还有 ~220 cm，说明这个模型的**局部原点不在包围盒底部**，
  导入后的 bounds 也不代表几何底面（蒙皮模型尤其如此）；
- 核对脚本已能稳定量化偏差（`verify_props ground: 121 props, problems 23`）。

### 三、下一步（明确）

从**导出的 glTF 顶点**直接算每个模型的 `min Y`（数据层面，不依赖导入后 bounds），
用 `actor.z = csv.y - minY * scale` 放置；再跑到 `ground problems 0` 为止。


## 162. 竹叶颜色与“镜像/局部坐标系”现状（2026-11-28 02:00）

### 一、修了什么

面组索引倒序修正后，竹叶卡拿到的材质是 `Branch_*`，其 **diffuse 是蓝色的遮罩**、彩色图在 **opacity** 槽。
`_slot_lookup` 现在对 `Branch_*` 直接用 opacity 贴图当颜色 → 竹叶恢复为绿色（`baboo04_green.png`）。

### 二、还没定的：镜像 / 局部坐标系

- 位置已逐项核对：10 个 `baboo_04` 的 (x, -z, y) 与 CSV 完全一致，**不是位置镜像**；
- 剩下的是**朝向/手性**：客户端在左手系里构建世界矩阵，我们现在的四元数共轭是保手性的，
  对“斜靠”的物件会出现“朝相反方向”的观感——这和地面当年的“局部坐标系”问题同类。

### 三、下一步（明确可执行）

把摆放从“四元数共轭”改成**显式基矩阵**：

```
UE = M · (T(pos) · R(quat) · S(scale)) · M⁻¹
M1 = (x, -z, y)   # 现状（右手）
M2 = (x,  z, y)   # 带一次镜像（左手）
```

用 `baboo_04`（斜靠明显）和一件不对称摆件各截一张，定下 M 后写进规范，所有对象共用。

### 四、另一处待修

`verify_props ground`：灌木/部分竹子仍低约 220 cm（导入后 bounds 不代表几何底面），
应从导出的 glTF 顶点取 `min Y` 来算偏移。

### 五、可复用命令

```python
exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/verify_props.py", encoding="utf-8").read())
```


## 163. 坐标契约：唯一真源 + 机器断言（2026-11-28 02:30）

### 一、为什么

地面那次的真因是「局部坐标系定义错了」，不是缺开关。为避免各工具各写一套 `(x,-z,y)`、`-90`、`1-v`，
新增**唯一真源** `Tools/moxiang_coords.py`：

```
客户端(X右, Y上, Z?) → UE(X前, Y右, Z上)：UE = (x, -z, y)
```

里面集中：`to_ue_point / to_ue_location / ue_to_client / quat_from_client / ground_uv / terrain_height`。
规则：**其它任何文件不许再手写这些换算**；某个域自己的局部约定（地面格内 UV+mirror+dir、
道具模型空间与材质槽）写在对应函数旁。

### 二、断言工具 `Tools/verify_coords.py`

```python
exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/verify_coords.py", encoding="utf-8").read())
```

- 地形：5 个地标点的 `terrain_height(x,z)` 与地形网格实测高度一致（±60 cm）；
- 道具：每行 CSV 经 `to_ue_point` 后的水平位置与场景 actor 一致（±3 cm）。

当前结果：

```
verify_coords terrain: 5 landmarks, problems 0
verify_coords props: 121 matched, problems 0
```

注意：地形射线必须忽略 `MX_OBJ_*`（否则岩石/树会当“地面”回答，树那个点会差 900 cm）。

### 三、后续（按契约收口）

1. `place_objects` 的位置/旋转改为调用 `moxiang_coords`；
2. `build_moxiang_map` 的地面 UV/dir 改为调用 `ground_uv`；
3. 每改一处，跑 `verify_coords` + `verify_props`，保持 0 problems。


## 164. 贴地：改用导出模型的 bounds + 官方做法（2026-11-28 03:00）

### 一、本轮改动

- `write_sidecar` 现在同时写 `"bounds": {"min","max"}`（导出 glTF 的 POSITION 包围盒，单位米）；
- `place_objects._model_min_z(stem)` 从 sidecar 读最低点，摆放时 `location.z -= min_z * scale`。

### 二、实测：数字没变

重建后 `verify_props ground` 仍是 23 个问题、偏差仍是 -220 左右 —— 说明新偏移**没有被用上**
（要么 `_model_min_z` 取到 0，要么重建没有重摆 actor）。这是下一步要查的第一个点。

sidecar 里的实测值：`basic_bush_01` `min.y = -0.784 m`（即模型最低点在原点下方 78 cm），
而偏差是 220 cm，两者不等，说明还有另一层偏移（可能来自导入时的骨骼参考姿势），需要一起算。

### 三、官方推荐（查到的）

UE 里这类“让模型底面贴地”的正规做法是**改枢轴**，而不是每次摆放加偏移：

1. **Static Mesh / Skeletal Mesh 的 Pivot Offset**（资产级，导入后在资产编辑器里改枢轴，
   或用 `Mesh.set_editor_property("pivot_offset", ...)`），枢轴落到脚底后，摆放直接用表里的高度即可；
2. 编辑器工具 **Snap to Ground / Align to Floor**（Place Actors 面板）；
3. 蒙皮模型还可以在导入选项里调整 **Skeletal Mesh 的导入枢轴/根骨**。

结论：应当**按模型把枢轴修到脚底**（一次性、写在导入流程里），这样 `place_objects` 不再需要任何 Z 偏移，
也不会再出现“不同工具各自加偏移”的问题——这与第 163 节的坐标契约是同一条思路。


## 165. 贴地按官方做法试了一轮：改枢轴没生效，定位到蒙皮参考姿势（2026-11-28 03:20）

### 一、试的做法（官方路线）

- 导入后把 **mesh 的 pivot 移到模型最低点**（`set_editor_property("pivot_offset", ...)`），
  摆放只用表里的高度，不再加任何 spawn 偏移；
- 偏移来源试过两种：sidecar 里的导出 bounds（灌木 min.y = −0.78 m）、导入后的 bounds。

### 二、结果：数字没动

`verify_props ground` 始终是 **22–23 处、−300 cm**，说明 `pivot_offset` 写进去没有生效
（或重建时被资产重新加载覆盖）。而之前用"spawn 时加偏移"能到 **−220 cm**。

### 三、定位到的关键事实

同一个灌木模型：

| 来源 | 最低点 |
| --- | --- |
| 导出 glTF 顶点（POSITION min.y） | **−78 cm** |
| 导入后 mesh bounds 的底面 | 约 **−220 cm** |

两者差 140 cm —— 这是**蒙皮参考姿势**造成的：网格导入成 SkeletalMesh 后，bounds 按参考姿势算，
和导出的绑定姿态不是同一回事。摆放无论用哪一个都会差。

### 四、下一步（二选一，需拍板）

1. **道具全部按 StaticMesh 导入**（道具本来不播动画）：绑定姿态即最终姿态，pivot/bounds 精确，
   贴地一次就对——最符合"官方做法"；
2. 保留 SkeletalMesh，则必须把**参考姿势**修正成绑定姿态（改导入设置或骨骼）。

倾向 1：地图道具没有动画，StaticMesh 更简单、更快，也避免这一类"参考姿势 vs 绑定姿态"的偏差。


## 166. 按方案 1：道具全部按 StaticMesh 导入（2026-11-28 03:40）

### 一、改动

`export_mod_gltf.EXPORT_SKIN = False`：地图道具不含动画，绑定姿势即最终姿势，
导入成 StaticMesh 后 bounds / pivot 都精确，不再有「参考姿势 ≠ 绑定姿势」的偏差。

### 二、结果

| 指标 | 之前（SkeletalMesh） | 现在（StaticMesh） |
| --- | --- | --- |
| `verify_props` 摆放/槽位 | 0 问题 | **0 问题** |
| `verify_props ground` | 22–23 处 | **5 处** |

剩 5 处：
```
baboo_03    -366 cm
baboo_02   -2617 cm   ← 最可疑，需要单独查
basic_bush_02  +368 / +392 / +430 cm
```

### 三、下一步

1. 单独查 `baboo_02`（-26 m 明显不是贴地问题，可能是匹配到了错误的 actor 行）；
2. 其余按模型做**枢轴到脚底**（StaticMesh 的 `pivot_offset` 现在应当生效），
   跑 `verify_props ground` 直到 0；
3. 之后再回到基矩阵 M1/M2 的 A/B。
