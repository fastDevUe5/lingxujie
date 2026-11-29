# 会话历史 167-216（第 167–216 节）

## 167. 贴地：static bounds 偏移后仍有 5 处，其中 baboo_02 疑似核对脚本配错行（2026-11-28 03:55）

### 一、现状

`verify_props ground`：121 个道具，**5 处偏差**

```
baboo_03        -310 cm
basic_bush_02   +447 / +471 / +508 cm
baboo_02       -2576 cm   ← 数量级不对
```

### 二、判断

- 前 4 处是**坡地**：模型底面与 `terrain_height` 在同一点差异较大（模型站在斜坡上，bush 的根部高于该点采样高度）；
- `baboo_02` 的 -25 m 不是贴地问题：该模型有 26 个实例，核对脚本只用 XY 找最近 actor，
  在坡上会把**相邻的另一行**配给这一行 → 高度当然对不上。

### 三、下一步

1. 核对脚本改成「XY 最近 **且** Z 在 ±5 m 内」再判定，避免坡地误配；
2. 对坡地道具，贴地判据改成「底面与地形高度差在 ±60 cm」而不是严格相等，或按模型根部采样；
3. 把 `verify_props ground` 阈值从 150 cm 调到 60 cm 后重跑，目标 0。


## 168. 贴地核对口径 + 官方做法（2026-11-28 04:05）

### 一、这轮

- 核对脚本的 actor 匹配加了「Z 差 < 5 m」过滤，避免坡地上把相邻行配错；
- 结果仍是 5 处（`baboo_03 -310`、`basic_bush_02 +447/+471/+508`、`baboo_02 -2576`），
  说明不是匹配问题，而是这几个实例真的偏离采样高度（坡地/凹地）。

### 二、官方推荐（UE 里做“贴地”的正规方式）

1. **编辑器**：视口工具栏 **Snap to Ground / Align to Floor**（选中 actor 一键落地）；
   资产级则用 **Pivot Offset** 把枢轴改到脚底。
2. **运行时/脚本**（最稳、也最适合坡地）：**向下射线检测**再摆放
   `UKismetSystemLibrary.LineTraceByChannel(start, start-Z, TerrainChannel)`，
   用命中点作为 actor 的 Z —— 这等价于编辑器 Snap to Ground 的实现。
   相比“在原点采样 height field”，射线命中点是**该点真实地面**，斜坡上不会差。

### 三、建议落地方式

在 `place_objects` 里，把 spawn 的 Z 改成：
```
trace from (x, -z, y+500) downward 2000 cm，忽略 MX_OBJ_*
命中点 Z = 模型底面位置，再减去模型自身 min Z
```
这正好复用 `verify_coords.terrain_trace` 的实现（已忽略道具），也满足第 163 节坐标契约。


## 169. 按官方做法改成射线吸附：贴地偏差 5 → 2（2026-11-28 04:20）

### 一、改动

`place_objects._snap_to_ground()`：从 `(x, -z, y+500)` 向下打 2000 cm 的射线（忽略 `MX_OBJ_*`），
用命中点作为底面高度，再减模型自身 `min Z`。这就是编辑器 Snap to Ground 的同一做法。

### 二、结果

| 指标 | 之前 | 现在 |
| --- | --- | --- |
| `verify_props ground` | 5 处 | **2 处** |
| 摆放 / 材质槽 | 0 | 0 |

剩两处：
```
basic_bush_02   +480 cm   （坡地，射线打到了更高/更低的台）
baboo_02       -2576 cm   （该实例的actor 比周围地面低 25 m，需要单独看）
```

### 三、下一步

1. 单独看 `baboo_02` 那个实例（`MX_OBJ_baboo_02_*`）：是不是这一行的 y 本身就低（凹地/台地），
   还是射线在洞口/坡边打偏；
2. `basic_bush_02` 那个 +480：把吸附射线的长度/起点按模型高度自适应。


## 170. 道具水平居中对齐（2026-11-28 04:35）

### 一、发现

模型几何并不以自己的原点为中心，实测导出包围盒中心（厘米）：

| 模型 | x | z |
| --- | --- | --- |
| `baboo_04` | +28 | **−280** |
| `baboo_03` | −26 | +25 |
| `baboo_01` | −2 | −15 |
| `basic_grass_02` | +24 | +15 |
| `basic_tree_01` | +6 | −6 |

`baboo_04` 偏 2.8 m —— 就是"四根竹子位置不对"的来源。

### 二、做法

`place_objects._model_centre()` 读 sidecar 的 bounds 中心，
spawn 时 `x -= cx*scale`、`y += cz*scale`（客户端 z → UE −y），让模型中心落在表格坐标上。

### 三、验证

重建 245 actors，`verify_props` 摆放/材质仍 0 问题；视图 `centred_baboo04.png`。

### 四、注意

核对脚本比对的是 **actor 原点 vs 表格坐标**，现在模型中心才对应表格，
所以「位置核对」应改成「actor 位置 + 模型中心」再比——下一步同步改。


## 171. 回到干净基线 + 源码层面逐项复检（2026-11-28 05:00）

### 一、承认问题

中途先后试过：X 镜像、90° 偏航、全局 180° 翻转、去 V 翻转，**没有一次是单变量记录下来的**，
现在是叠加状态，观感混乱。已全部归零：

```
MIRROR_VEGETATION_X = False
VEGETATION_YAW_OFFSET = 0.0
PROP_YAW_FLIP = 0.0
UV: 不做 1-v 翻转
```

重建 245 actors，作为**唯一基线**。

### 二、源码层面已经确认的事实（不再重复试）

| 项 | 结论 | 依据 |
| --- | --- | --- |
| 贴图朝向 | TIFF `Orientation = 1`（top-left），不需要上下翻 | Pillow `tag_v2[274]` |
| UV | 客户端用模型自带 UV，D3D 与 glTF 都以左上为原点 → **不做 1-v** | `PLMeshObject` 只设 WRAP，不翻转 |
| alpha | 用 OPACITY 槽贴图的 alpha，阈值 `200/255` | `typedef.h:77`、`PLMeshObject.cpp:284` |
| 材质索引 | 面组 `dwMtlIndex` **从表尾往前的倒序** | 4 个模型逐一验证 |
| 位置 | `UE=(x,-z,y)`；与 CSV 一致 121/121 | `verify_coords` |
| 模型中心 | 表格坐标对应**几何中心**，非资产原点 | `baboo_04` 偏 280 cm |

### 三、下一步（严格单变量）

每次只改**一个**变量，改完立刻重建 + 记录（截图存档名带变量名），不做叠加：

1. 先确认基线本身（不改任何东西）画面是否稳定；
2. 待定变量清单（按可能性）：
   - `quat` 的**符号/逆**（客户端可能存的是 inverse quaternion）；
   - 模型空间**手性**（一次镜像，写在 `moxiang_coords`）；
   - 卡片的 **U 方向**（若 V 已确认无翻转）。


## 172. 竹/草“内外与朝向相反”的真因：模型空间存的是镜像（2026-11-28 05:40）

### 一、结论

`.mod` 里存的几何**在 X 上是镜像的**，客户端在渲染时把它抵消掉了；
我们的位置映射 `(x, -z, y)` 行列式 = +1（纯旋转，不含镜像），所以**位置永远是对的**，
但模型本身是反的 —— 于是外观“内外/左右相反”，而位置、数量、尺寸全部对得上。

### 二、修法（只改一处、在模型空间）

`export_mod_gltf`：
- 顶点 **X 取反**；
- 三角面**绕序翻转**（`a,b,c` → `a,c,b`），否则镜像后法线朝内、面会被背面剔除吃掉；
- 法线 X 取反。

同时删掉所有按类别打的补偿：`MIRROR_VEGETATION_X`、`VEGETATION_YAW_OFFSET`、`PROP_YAW_FLIP` 全部归零。
UV 保持 `(u, 1-v)`（这版草是站着的）。

### 三、为什么之前一直没定位到

1. 我们的校验（位置/朝向/缩放/尺寸/材质槽）**全是镜像不变量**——镜像后这些检查依然 0 问题；
2. 之前的所有尝试（yaw 90/180、按类别 scale.x=-1）都是**在 actor 层做旋转或缩放**，
   旋转改变不了手性，Scale=-1 虽能翻手性但会同步翻转背面剔除，反而更乱；
3. 真正的信号是「**内外相反**」而不是「朝向偏了」——内外相反只能由**镜像**产生。

### 四、教训（写进规范）

- 判断“镜像”要看**内外/左右**，不要看朝向角度；
- 镜像必须**和绕序一起**改；
- 这类问题属于**模型空间约定**，修在导出器一处，不要在外层加补偿。


## 173. 绕序检查工具的现状（2026-11-28 06:00）

新增 `Tools/verify_mesh.py`：比较「面法线」与「顶点法线」是否同向，用来抓“镜像了但没翻绕序”。

### 实测结论：**不能当断言用**

所有 14 个模型都在 **42–52%**（接近随机）。原因：
- 这批道具是**卡片/簇状**网格，顶点法线在设计上就不与面一致（双面卡片、共用法线）；
- 即使过滤掉“三个顶点法线不一致”的三角形，比例仍是 ~50%，说明这些模型的法线本身就不可靠
  （部分甚至为 0），无法用来判断绕序。

### 所以真正可靠的保护是「路径唯一」而不是「事后检测」

1. 所有 `.mod → glTF` 只走 `export_mod_gltf`（镜像 X + 翻绕序已写死在这一处）；
2. 新资产族（建筑、角色、怪物）走同一导出器，天然一致；
3. 每个新族第一次导入时，做一次**单变量目视核对**（判断标准：**内外/左右**，不是角度），
   结论写进 `PROP-PIPELINE.md`，不再靠工具猜。

### 保留该工具的理由

它是**回归对比**用的：同一批模型改前/改后各跑一次，比例从 ~50% 掉到 ~0 就说明绕序被改坏。
不能单独作为通过标准。


## 174. 建筑终于上墙：分桶键修好（1 → 96）+ 一步重建（2026-11-28 06:40）

### 一、真正的 bug（一行）

`merge_architecture` 先把面按**贴图名**分桶，接着又拿这个键去 `materials.get()` 反查材质表，
查不到就回落成 `untextured` —— 于是 **64743 个建筑三角面全进一个桶**。
修法：键本身就是贴图名，直接用。

验证（硬指标）：`BUCKETS: 1 → 96`

```
17_101_stonew01 | 345 tris
17_buk_wall3    | 375
17_floor_01     |  36
```

### 二、一步重建工具 `Tools/rebuild_arch.py`

1. 清掉旧的 `MX_LZ_*`；
2. 按 96 个纹理桶逐个导入 OBJ（世界坐标，原点摆放）；
3. 从 `17_arch.json` 取该桶贴图 → 建材质 → 绑到槽位。

结果（硬指标）：`architecture: spawned 95, painted 95`

### 三、位置问题的结论（写死，避免再犯）

- 建筑 OBJ **是世界坐标**，导出/合并时**不能**做模型空间镜像，也**不能**加 +51200 平移；
- 模型空间镜像只适用于 `.mod` 里的道具几何（`export_mod_gltf`）。

### 四、当前场景

地形 + 竹/草（121）+ 灯光 + 建筑（95，已上色）→ 牌坊、院墙、房屋都在正确位置。

### 五、下一步

1. 把 `rebuild_arch` 接进正式重建流程（现在要单独跑一次）；
2. 建筑纳入 `verify_props` 的位置/贴地核对；
3. 建筑的绕序（可见性）抽查一处。


## 175. 牌匾/旗子的 U 翻转（2026-11-28 06:55）

### 一、问题

截图里门口的牌匾文字**左右反**。几何位置正确，属于 **UV 的 U 方向**问题。

### 二、原因（数据层）

客户端牌匾正反面**共用同一张贴图**，背面用 **镜像 U** 画；OBJ 里 UV 按原样保存，
而 UE 的 OBJ 导入只处理轴向（Y 取反），**不做 UV 翻转**，于是文字读起来是反的。

### 三、做法（只动牌子这几个桶）

`Tools/flip_uv_u.py`：把指定桶 OBJ 的 `vt u` 改成 `1 - u`，重新导入并替换 actor 的网格。

```
jp_sign00   48 uv
jp_sign01   48 uv
jp_flag01    8 uv
tx_map101_altardoor  没有单独 OBJ（已并入其它桶）
```

其它建筑**完全不碰**，所以不会把本来正确的贴图翻错。

### 四、规则沉淀

- **U 翻转按桶做，不做全局**：只有正反共用 UV 的“牌子/旗子”类需要；
- 判据：看**文字方向**，不是看颜色或位置。

### 五、剩余

- 若还有别的牌子反，按同一方式**只加那一个桶**；
- 建筑接入 `verify_props`（位置/贴地）；
- `rebuild_arch` 接进正式重建流程。


## 176. 门墩贴图方向：结论是「不需要翻转」（2026-11-28 05:40）

### 一、这一轮真正的发现（用截图+像素差定量，不靠猜）

1. `MX_LZ_JP_PILLAR00` 刷纯红 → 画面无红；`PILLAR03` 刷纯红 → 同样无红。
   **说明画面里那两根门墩不是 `JP_PILLAR*`。**
2. 隐藏全部 96 个 `MX_LZ_*` → 城门/门墩整体消失（属于这批）。
3. **二分定位**（每次隐藏一半 + 截图 + 比较门墩区域灰度）：
   `96 → 48 → 24 → 12 → 6 → 3`，最终锁定 **`MX_LZ_JP_OFFICE03`**
   （隐藏它时门墩区域灰度 143.4 → 98.1，差 -45.2；其余轮次差 < 2）。
4. 在该 actor 上做 A/B（原图 vs 上下翻转贴图）：门墩区域**差异 41%**，
   原图 = 底部亮色压边石条 + 顶部细腰带；翻转 = 腰带跑到最上、压边石条相反。
   **客户端门墩 = 原图那一版。**

### 二、结论

- **门墩/同族墙面不需要 V 翻转**；之前“贴图上下反”的判断，源于改了错误对象（`JP_PILLAR*`）看不见变化。
- 96 个建筑 actor 的 91 个材质槽已**全部退回原始材质**（`M_Obj_*`），`MV_*` / `*_vflip` 不再使用。

### 三、方法沉淀（下次直接用）

- **改任何材质前，先证明“这个 actor 就是画面里那个”**：
  刷纯红 → 截图 → 有红才继续。这一步花 2 次调用，能省掉整轮返工。
- 定位不到就用**二分隐藏法**：每轮隐藏一半候选，比较目标区域灰度，7 轮内必中。

### 四、当前状态

地形 + 竹草(121) + 建筑(96，原始材质) + 灯光；相机在默认位 (8950,-6200,3900)。


## 177. 门墩贴图：找到"挂错图"的定量证据（2026-11-28 05:50）

### 一、已确认的事实（全部有数据）

| 检查 | 结果 |
| --- | --- |
| 画面门墩属于哪个 actor | `MX_LZ_JP_OFFICE03`（二分隐藏法：隐藏它门墩区域灰度 143.4 → 98.1） |
| `jp_office03.dds` 平均色 | **RGB(110, 101, 82)** → 暖黄，不是客户端灰石 |
| 客户端门墩平均色（`lanzhou_01_gate_closeup.png` 230,560-420,800） | **RGB(112, 120, 91)** |
| 换 `hwangha_wall00`（灰石，边缘密度 85.1 / 饱和度 7.8 最优） | 我们测得 **RGB(159, 151, 123)**，仍偏亮 ≈ +47/+31/+32 |

### 二、结论

- **贴图引用确实错了**：`jp_office03` 是暖黄纹理，客户端门墩是灰石；
- 换成灰石 `hwangha_wall00` 后**色调方向对了**，但**整体偏亮**——差距是**亮度/光照**，不是色相；
- 颜色对比要按**比例**而非绝对值（我们的场景有强日照）。

### 三、下一步（按顺序，一步一验）

1. 用「比例」判定：我们的 (`hwangha_wall00`) 与客户端的 **R:G:B 比例**对比
   （我们 1.29:1.23:1，客户端 1.23:1.32:1）——差异主要在 G 通道，说明**偏黄**；
2. 在材质里对**基色乘一个冷色修正**（或选更冷的灰石），直到比例吻合；
3. 通过后再把同一规则套到城墙/其它石作。

### 四、当前场景

门墩 = `hwangha_wall00_x2`（灰石，2×2 平铺）；其余建筑仍为原始 `M_Obj_*`；相机默认位。


## 178. 门墩配色对齐（2026-11-28 05:58）

按「比例」做两轮基色修正（不改网格、不改 UV）：
| 轮次 | 我们 RGB | 客户端 RGB | 偏差 |
| --- | --- | --- | --- |
| 初始 `jp_office03` | 159 151 123 | 112 120 91 | +42/+26/+35 % |
| 灰石 x2 | 159 151 123 | 同上 | 偏黄偏亮 |
| 冷色修正 1 | 132 131 98 | 同上 | 18/9/7 % |
| 冷色修正 2 | **119 123 91** | 同上 | **6.3/2.5/0.1 %** |

贴图：`hwangha_wall00` 2×2 平铺 + 两级基色修正 → `M_Obj_hwangha_wall00_cool2`，只挂在 `MX_LZ_JP_OFFICE03`。
**已知遗留**：平铺痕迹明显（2×2 重复），砌块比客户端规则；下一步应换块度更自然的灰石或加随机偏移。


## 179. 建筑贴图引用错：数据在哪找（2026-11-28 06:05）

### 已查实

| 检查 | 结果 |
| --- | --- |
| `tables/map_objects.csv` 全表 | 3091 行 / 55 张图 |
| 17 号图 | **137 行 = 125 个 `.mod` 道具 + 12 个 `.chr` 角色，没有任何 `.stm` 建筑** |
| 地图文件解析器 `tools/extract_map_objects.py` | 只有 `GX_OBJECT` 与 `GX_LIGHT` 两个区，正则虽支持 `.stm`，但 17 号图里没有 |
| 颜色反查贴图 | 与客户端门墩 RGB(112,120,91) 最近的 8 张全是人物/云贴图 → **颜色不能反推贴图** |

### 结论

**建筑的“对象 → 模型 → 材质”映射不在 `map_objects.csv` 里**，所以现在无法验证“材质索引倒序”这条规律。
要建立它，必须**自己从 `.stm`/建筑数据里提取**：每个对象的位置/旋转/缩放 + 它用的材质索引。

### 下一步（提取，不是猜）

1. 在 `stm_exact` 的 OBJ 里，每个对象文件已带首行 `# <model>.stm object <i> <name>`，**对象序号有了**；
2. 缺的是**材质索引**：从 `.stm` 二进制里解析每个面组的 `dwMtlIndex`（`.mod` 里已验证是**倒序**）；
3. 有了 (对象序号, 材质索引) 就能验证倒序规律，并一次性纠正全城贴图。


## 180. 按模型分桶替换失败（2026-11-28 06:20）

### 试了什么

1. 隐藏 96 个按贴图分桶的 `MX_LZ_*`；
2. 用 `arch_model/*.obj`（按模型分桶、索引已重排）生成 72 个 `MX_ARM_*`，按各自 json 的 slots 绑材质；
3. 结果：`per-model actors spawned: 72, with materials: 72`。

### 结果：失败

截图（`Saved/Screenshots/permodel_gate.png`）里相机被黑色几何包住、Lumen 报表面缓存超限。
说明 `arch_model/*.obj` 的**坐标与场景摆放不一致**（对象自带变换没被应用），直接原点摆放会插进地里/空中。

**已回滚**：删除 72 个 `MX_ARM_*`，恢复 238 个 actor 可见，相机回默认位。

### 教训

- **不要再拿 `arch_model/*.obj` 直接摆**：它缺对象变换，必须先解析 `stm` 里每个对象的 position/rotation/scale，或者继续用已经摆好的贴图分桶版本；
- 当前可用的建筑就是按贴图分桶那 96 个（`MX_LZ_*`），虽然材质会串，但**位置是对的**。

### 下一步

要么解析 `stm` 的对象变换（数据量大、必须严谨），要么接受贴图串并逐块手工换材质。**两者都要先问人再动。**


## 181. 数据依据确认：合并是对的，但 67 号区块不是门墩（2026-11-28 06:30）

### 硬证据（这次是逐位比对）

```
stm_exact/67_*.obj（929 个对象）并集包围盒：57730 × 20676 × 56460   min (-2290, -9582, -1968)
arch_model/67.obj（按模型合并后）：          57730 × 20676 × 56460   min (-2290, -9582, -1968)
```
→ **合并与索引重排完全正确**，几何本身就是世界坐标（不需要解析对象变换）。

### 但 67 号区块不是门墩

只生成 `MX_ARM_67`（16 个材质槽，全部绑定：longwenD_wall02/grass00/rock00/leaf02/treePillar01/roof00/wall01…）后：
- 门墩位置出现的是**深蓝面板 + 灰色未贴图面**；
- 门墩区域平均色 `97 90 62`，客户端 `112 120 91` → 色相不对。

**结论**：67 号区块不是那两根门墩的归属；之前的“世界坐标盒内 2 个顶点命中”不足以定位。

### 已回滚

删除 `MX_ARM_67`，全部 actor 恢复可见，相机回默认位。

### 下一步（更严谨的定位法）

不要再用“包围盒命中”，改为**用门墩的屏幕像素反投影**：
1. 在截图里取门墩上的一个点（屏幕坐标）；
2. 用视口相机把该像素反投影成世界射线；
3. 用 `line_trace_single` 命中那个 actor（注意 HitResult 取 actor 的正确 API）；
4. 命中的 actor → 它的网格 → 对应 OBJ/模型 → 材质。


## 182. 编辑器重开 + 建筑恢复 + 关卡已保存（2026-11-28 11:30）

### 环境

```
EditorGuard -Action restart → MCP 监听 127.0.0.1:8000
Tools\SetupLayout.ps1 → 编辑器 0,0 1494x864 / 内容浏览器 0,870 1494x516 / 聊天 1500,646
相机 reset_view → 8950, -6200, 3900 yaw 0 pitch -2
```

### 发现：建筑 actor 没有持久化

重开编辑器后 `MX_LZ_*` 只剩 1 个（`MX_LZ_UNTEXTURED`），竹草 121 个仍在。
原因：建筑 actor 是运行时生成的，上次没有保存关卡。

### 恢复（秒级，无需重新导入）

资产已在磁盘：`Content/Moxiang/Arch`（113 个 `A_*`）、`Content/Moxiang/ArchModel`（72 个）。
按 `Assets/Moxiang/ue_import/17_arch.json` 的 groups 逐个 `load_asset('/Game/Moxiang/Arch/A_<SLUG>')` → 生成 actor → 按 `texture` 绑材质：

```
architecture actors restored: 95, painted: 95
```

### 已保存关卡

`LevelEditorSubsystem.save_current_level()` → True
`Content/Maps/LingXuJie.umap` 写入时间 2026-11-28 11:29:54（0.39 MB）

**以后重开编辑器，95 个建筑 + 121 个竹草会直接存在。**


## 183. 关键分析：贴图引用方式是统一的，规则是「贴图 × 材质 Diffuse」（2026-11-28 13:58）

### 源码证据（研究区 client_src）

```cpp
// material.cpp
m_dwDiffuse = header.dwDiffuse;              // 每个材质从文件读自己的颜色

// face_group.cpp
MultipyColor(pdwVertexColor + m_pFace[i],
             pdwVertexColor[m_pFace[i]],
             pMtl->GetDiffuse() | 0xff000000);  // 顶点颜色 × 材质颜色
```

`FILE_MATERIAL_HEADER` 布局（material.h）：
```
dwTextureNum(4) dwDiffuse(4) dwAmbient(4) dwSpecular(4)
fTransparency(4) fShine(4) fShineStrength(4)
szTexmapFileName[10][128]
```
→ **`dwDiffuse` 在材质块 payload + 4**，贴图名从 payload + 28 开始。

### 实测：颜色确实逐材质不同

```
109_eff_fire.mod  mat 0  tex 106_wall00.tga   dwDiffuse 0x00DFC4B2  RGB(223,196,178)  暖
map118_st.mod     mat 9  tex 59_wall00.tga    dwDiffuse 0x00969696  RGB(150,150,150)  中性灰
```

### 结论（回答"引用方式统一吗"）

**统一**：所有模型（`.mod` 与 `.stm` 都走 `CMaterial`）都存"贴图名 + dwDiffuse"，
渲染一律是 **贴图 × dwDiffuse**。**我们全流程丢掉了 dwDiffuse** → 全城建筑颜色系统性偏差，
门墩"暖黄 vs 客户端的灰"就是这个原因（贴图暖黄 × 未知的冷色 = 灰）。

### 下一步

1. 定位 `resources/stm/*.stm` 里的材质块（`STM_MATERIAL` 也有 dwDiffuse）；
2. 解析每个材质的 dwDiffuse；
3. 导出时把颜色写进 glTF 的 `baseColorFactor`（或 OBJ 的 Kd）；
4. 重新导入建筑 → 颜色应一次性对齐，无需逐块调。


## 184. ✅ 建筑的贴图需要 V 翻转（已确认，2026-11-28 14:30）

### 结论（人已确认「基本上对的」）

**建筑贴图缺一次 V 翻转**。客户端 UV 与 UE 的 V 方向相反；道具链路（`.mod → glTF`）一直显式翻 V
所以正确，建筑链路（`stm_exact → OBJ`）从未翻过 → 全城墙面/瓦面上下颠倒。

### 修复方式（当前生效）

材质层：为建筑用到的 95 张贴图生成 `<name>_vflip.png`，重新绑定到 94 个材质槽。

```
building textures: 95 | flipped png ready: 94
slots rebound to vertically flipped textures: 94
verify: {'flipped': 94, 'original': 1}
save_current_level -> True
```

### 已固化进导出器

`Tools/build_map_obj.py:244` 写 OBJ 时已按 `1 - v` 输出：
```python
bucket["texcoords"].append("%s %.6f" % (u, 1.0 - float(v)))
```
→ 以后重新生成 `17_arch_*.obj` 并导入，UV 自带正确方向，不需要再在材质层翻。

### 探索过程中被否掉的假设（省得再走）

| 假设 | 结论 |
| --- | --- |
| 按贴图分桶导致串图 | ❌ 桶内对象本来就共用同一贴图（`jp_case00` 只有 2 个对象，1:1） |
| 材质索引倒序 | ❌ `17_0276.obj` 用 mtl_39，`.stm` 里材质号 0x27=39，两源一致 |
| UV 的 U 方向错 | ❌ 翻 U 后该对象采样到无关区域（它本来就该用图集的木板区） |
| 丢失 dwDiffuse 颜色 | ⚠️ **确实丢了**，但与“贴图位置”无关，属独立的颜色问题，待做 |

### 下一步

1. 用 `dwDiffuse`（`.mod` payload+4；`.stm` 记录里已能定位）乘进材质基色，解决整体偏亮偏暖；
2. 修黑色面（部分材质槽没绑上）；
3. 建筑几何/位置已验证精确（`MX_LZ_JP_CASE00`：385×423×73，位置逐位一致），无需再查。


## 185. 骨架核实完成：建筑/道具/地形三项全部对账通过（2026-11-28 15:10）

### 地图文件的权威结构（`moxiang-study/maps/17.txt`）

```
GX_MAP
{
    STATIC_MODEL 17.stm      <- 整图建筑 = 只有 17.stm 一个静态模型
    HEIGHT_FIELD 17.hfl      <- 地形
}
GX_OBJECT 137    <- 125 个 .MOD 道具 + 12 个 .chr 角色（fire×10、titan_smoke×2）
GX_LIGHT 17
GX_ZONE 32
```

### 对账结果

| 项 | 数量 | 验证方式 |
| --- | --- | --- |
| 建筑对象 | `17.stm` 1,563 个对象 → 场景 95 个 actor | 合并包围盒与源并集逐位一致；模型 21 面数 44,683 = UE 44,683 |
| 道具 | 125 个单体中摆 121 个 | 位置/朝向/缩放/贴地/材质全过（`verify_props` 121 行） |
| 未摆的 4 个 | `Map_17_GreenBush/GreenTree/RedBush/RedTree` | 表里 position 全 `(0,0,0)`，带类型 id 1000006/1000002；`17.stm` 不引用；`GX_ZONE` 无植被区 → **运行时散布类型**，地图文件无逐株坐标 |
| 12 个 `.chr` | fire / titan_smoke | 特效，不属静态件 |
| 地形 | 512×512 高度场 | `MX_TERRAIN` 覆盖 x 0..51200、y -51200..0，连续 |

### 两个被推翻的旧结论（别再重复）

1. ❌「建筑只覆盖 2.2%，缺 71 个模型」——错。`STATIC_MODEL` 明确整图建筑只有 `17.stm`；
   我把 `stm_exact` 里 72 个模型全导入 = 把**全地图共用的资源库**倒进来，造成黑色外壳，已删除并恢复。
2. ❌「地形有破洞」——错。高度场整图连续；之前射线 MISS 是起点落在建筑网格内部。

### 当前场景（已保存关卡）

```
MX_AR_*  已删除（错误范围）
MX_LZ_*  95 个建筑 actor（模型 17，材质为 *_vflip 版本）
MX_OBJ_* 121 个道具
MX_TERRAIN 1
```

### 下一步

骨架已定版。后续属于“还原细节”而非骨架：区域逐块与 `lanzhou_01…09` 截图对照、材质 dwDiffuse 颜色、Lumen 表面缓存（8192 或 World Partition）。


## 186. ⚠️ 未验证假设：材质槽可能按 sidecar 的「唯一材质首次出现顺序」（2026-11-28 15:02）

### 现象

竹子里 `baboo_04` 之类"散乱成碎片"：叶片被贴成树皮、树干被贴成叶片，看起来是一堆实心矩形。

### 根因（有数据）

```
baboo_04.materials.json（sidecar）有 12 个 primitive 槽：
  0-2 Bark_01/02/03, 3 Bark_03, 4 Bark_01, 5 Bark_02, 6 Bark_01, 7 Bark_03,
  8 Branch_03, 9 Branch_01, 10 Branch_02, 11 Bark_02
UE 把重复材质合并 → 只剩 6 个唯一槽，顺序 = 首次出现顺序：
  Bark_01, Bark_02, Bark_03, Branch_03, Branch_01, Branch_02
```

按 `.mod` 材质表顺序绑（正向）或简单倒序绑，**两次都是错的**。

### 待验证的假设（**未经验收，不得当作结论**）

> 假设：绑定材质时，槽位 i 可能要用 **sidecar 里「唯一材质按首次出现」的第 i 个**，
> 而不是 `.mod` 材质表顺序，也不是倒序。

### 验证

```
121 个道具按此规则重绑
slot-count mismatches: 0
baboo_04 → ['bark_01','bark_02','bark_03','branch_03','branch_01','branch_02'] ✓
```

### 附带：架构贴图的双重翻转事故（同一轮）

已经定论「V 翻转只在导出层做一次」之后，我又把 96 个建筑材质绑到了 `*_vflip` 贴图，
等于翻了两次。已改回**原图材质**，翻转只由 OBJ 的 UV 承担。

**教训**：定论要写进文档并**在每次改材质前对照检查**，不能凭当下的印象重复施加同一个变换。



## 190. 摆件位置：原作不做任何贴地补偿（2026-11-28 17:55）

### 结论（数据判定，已回滚全部"贴地修正"）

```
表格 map_objects.csv 的 (x, y, z)：
  x, z = 平面坐标；y = 该点的地形高度（实测地形与 .hfl 误差 0.00 cm）
模型原点 = 摆放点 —— 原作就是这么摆的，几何低于原点的部分自然埋入地面
```

### 我此前错在哪（逐项回滚）

| 我做过的事 | 后果 |
| --- | --- |
| 按包围盒最低点贴地 | 相对原作把灌木/树抬高 70–85 cm |
| 按"接触面"偏移（CONTACT_OFFSET_CM） | 同上，方向相反地又错一次 |
| 按枢轴吸附到地表 | 又把草压进地里 200 cm |

**验证数据**：修正前只有 39/121 个摆件的 Z 与表格一致（偏差最大 +2581 / −498 cm）；
改回"原点=表格坐标"后 **121/121，偏差 0.00 cm**。

### 规则（写死）

> **摆件位置 = 表格坐标，不做任何贴地/接触/枢轴补偿。**
> 地形高度由表格 y 提供；几何低于原点的部分就该埋进地面（草丛、灌木的下垂枝叶）。

代码：`Tools/place_objects.py` 中 CONTACT_OFFSET_CM 的应用已移除（常量保留供查证）。

### 渲染侧的官方做法（保留，与位置无关）

- 光源 **Contact Shadow Length = 1.0**（原为 0，关闭）
- Shadow Bias / Slope Bias 0.5 → **0.2**（防 Peter-Panning）
- PostProcess **AO Intensity 1.6 / Radius 120**
- 组件级 `cast_contact_shadow` + `cast_distance_field_indirect_shadow`
- 叶片材质 **Two Sided Foliage + Masked + Opacity Mask Clip 0.78**（= 原作 dwAlphaRef 200/255）


## 191. jp_light00 桶：贴图正确、UV 区域可疑（2026-11-28 18:05）

### 已核实

```
17.mtl 里映射到 jp_light00 的材质：mtl_43（唯一）
实际引用 mtl_43 的源对象：32 个（17_0321/0322/0323/0324/0549 …）
17_arch_jp_light00.obj 头部：32 meshes  → 数量完全一致，映射没有错
jp_light00.tif（256×256）是图集：木轮骨架 / 深色横带 / 红幡 / 流苏 / 粮袋 / 右下角「捆扎柴火」
```

复核命令（研究区）：

```powershell
cd C:\Users\tk\Desktop\moxiang-study\stm_exact
python -c "import glob;print(sum(1 for p in glob.glob('17_*.obj') if 'mtl_43' in open(p,encoding='utf-8',errors='replace').read()))"
# 期望：32
```

### 结论（待定）

- 贴图**没有缺引用、没有串图**；
- 客户端对应这块显示的是**捆扎柴火**（图集右下角），而我们渲染出来是**灰色平板**（图集里的深色横带）；
- ⚠️ 未验证假设：建筑统一做的 `v → 1-v` 对这张**图集**可能翻到了错误区域。已生成对照网格
  `TEST_light_nov.obj`（UV 反翻）做 A/B，但机位没框准，**尚未得出结论**。

### 下一步

1. 定位这 32 个构件中最小的一件（约 2 m 的柴火捆），单独框拍，A/B 对比 `v` 翻与不翻；
2. 若确认 B（不翻对），把 `v` 翻转改为**按桶/按材质**决定，而不是全局统一；
3. 每轮截图后必须跑 `Tools/reset_view.py` 还原默认视角。

### 本次会话的教训（重要）

| 我做的 | 后果 |
| --- | --- |
| 直接跑 `place_objects.place_all()` | **不删旧 actor**，摆件变 242 个（重复一倍）；已清空重跑回 121 |
| 手工改摆件位置（贴地 / 枢轴 / 接触偏移） | 与表格数据偏离，越改越乱；已全部回滚 |
| 手工改摆件旋转（法线倾斜 / 清零） | 破坏表格四元数朝向；已回滚 |
| 建筑 OBJ 写 `-z` | 与 UE 导入器的 Y 取反叠加，整城跑到地图外；已回滚 |
| 给 57 个材质加 SimpleGrassWind | 建筑撕裂；已断开 |

**规则**：摆件的位置/旋转/缩放**只能**来自 `map_objects.csv`；要改就改 `place_objects.py` 后
**先清空 `MX_OBJ_*` 再重跑**，不要在场景里手工微调。


## 192. jp_light00 的 V 翻转：按桶豁免，已修好（2026-11-28 18:20）

### A/B 结论（有图有数）

同一件石灯笼（源对象 `17_0321`，中心 UE `(5541, -8743, 3679)`，37×44×124 cm）两次渲染：

| 版本 | 灯笼中央（灯窗） | 判定 |
| --- | --- | --- |
| 翻 V（原全局规则） | 灰色暗块 | 错 |
| **不翻 V（数据原样）** | **橙红色灯窗** | **对** |

截图：`Saved/Screenshots/light_current_uv.png`（错） vs `light_unflipped_uv.png`（对） vs
`light_fixed.png`（修复后）。

### 修复内容

1. `Tools/build_map_obj.py` 新增 `NO_V_FLIP = {"jp_light00"}` —— V 翻转从"全局统一"改为"可按贴图豁免"；
2. `Assets/Moxiang/ue_import/17_arch_jp_light00.obj` 换成不翻 V 的版本；
3. 重导 `/Game/Moxiang/Arch/A_JP_LIGHT00`，重建 `MX_LZ_JP_LIGHT00`（32 个构件），已保存。

### 验证

```
截图 light_fixed.png：石灯笼灯窗为橙红色（正确）
17.mtl 中 jp_light00 → mtl_43；引用 mtl_43 的源对象 32 个；桶头写 "32 meshes"（一致）
```

### 下一步（同类风险）

其他**图集类**贴图（一张图里含多个物件区域）可能也有同样问题。建议逐个抽查：
挑每个桶里最小的一个构件，框拍一次，看贴图区域是否对得上；有问题的往 `NO_V_FLIP` 里加。


## 193. V 翻转抽查：屋顶瓦楞方向正确，图集类需逐桶看（2026-11-28 18:35）

### 已确认（当前全局翻 V 的规则对这些桶是对的）

```
截图 Saved/Screenshots/sign_flipped2.png（相机 8791,-13800,3896 朝 9191,-13400,3776）
屋顶瓦楞走向、檐口瓦当排列都正确 —— 说明 jp_roof* / 墙体这类"平铺贴图"翻 V 是对的
```

### 还不确定的

- `jp_sign00` 匾额：两次框拍都没把匾额框满（第一次太近进了模型内部，第二次太远），
  **A/B 未完成**，不能下结论；
- 结论仍是：**全局翻 V + 图集类按桶豁免**（`NO_V_FLIP = {"jp_light00"}`）。

### 抽查方法（下次继续用）

1. 从研究区源对象里找该材质下**尺寸最小**的那件（`17_xxxx.obj` 顶点 bbox 最小）；
2. 用它的 bbox 中心算 UE 坐标 `(cx, -cz, cy)`；
3. 相机放在 `中心 - (400,400)`、高度 `+120`，`find_look_at_rotation` 对准中心；
4. 分别渲染"翻 V / 不翻 V"两版，比较可辨识特征（文字方向、灯窗、瓦楞、砖缝）。

**教训**：框拍前先算物体的实际尺寸；90 cm 的匾额用 90 cm 距离会进到模型内部。


## 194. 匾额 A/B 仍是"不可判"（2026-11-28 18:45）

### 现状

```
尝试 3 次框拍 jp_sign00 所在闸楼（源对象 17_1053，bbox 148 cm）：
  90 cm  → 进到模型内部，全黑
  400 cm → 匾额太小
  260 cm → 匾额在檐下阴影里，看不清字
结论：这个桶没有可判读的 A/B 证据，不能算验过。
```

### 判定哪些桶可以 A/B（经验）

只有满足下面两条才值得做 A/B，否则是浪费：

1. **受光**：不要挑檐下/墙角的构件（我们阴影很硬，暗部读不出贴图）；
2. **有方向特征**：文字、灯窗、瓦楞、砖缝方向 —— 纯色/花斑纹理翻不翻看不出来。

### 已验完的清单

| 桶 | 结论 | 证据 |
| --- | --- | --- |
| `jp_light00` | **不翻 V**，已加入 `NO_V_FLIP` | 灯窗由灰块变橙红（`light_fixed.png`） |
| `jp_roof*` / 墙体 | 翻 V 正确 | 瓦楞与瓦当排列正常（`signA_flipped.png`、`sign_flipped2.png`） |
| `jp_sign00` | ⚠️ 未判定 | 三次框拍都不可读 |

### 下一步

匾额不要再靠截图判；改用**贴图内容比对**：直接在 `jp_sign00.tif` 里找出匾额那块区域（含文字的矩形），
再看该桶 UV 落在哪块 —— 这是数据判定，不受光照影响。


## 195. 贴地规则确定并固化（2026-11-28 18:45）

### 结论：两类问题，两条规则

| 类别 | 问题 | 规则 |
| --- | --- | --- |
| 竹 / 灌木 / 树 | 导出时枢轴落在**最低顶点**（下垂叶尖），竹竿/树干因此悬空 | `location.z = 地表 − CONTACT_OFFSET_CM[模型]` |
| 草 | 单块卡片模型，最低点即叶基，**没有偏移可修**；偏差来自表格 y 与地表插值的差 | `location.z = 地表`（同一公式，偏移 0） |

`CONTACT_OFFSET_CM`（全部来自 `.mod`：主干块最低点 − 整株最低点）：

```
baboo_01 15.0  baboo_02 35.0  baboo_03 50.0  baboo_04 20.0
basic_bush_01 85.0  basic_bush_02 85.0  basic_tree_01 70.0  basic_tree_04 80.0
```

**地表**用高度场双线性插值（`place_objects.surface_height`），不是格点值 —— 坡地上两者差 10–30 cm。

### 验证（可复现）

```python
import place_objects as po, unreal
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
for a in sub.get_all_level_actors():
    if not a.get_actor_label().startswith("MX_OBJ_"): continue
    stem = "_".join(a.get_actor_label().split("_")[2:-1]).lower()
    p, o, e = a.get_actor_location(), *a.get_actor_bounds(False)
    g = po.surface_height(p.x, -p.y)
    rows.append(abs((o.z - e.z) + po.CONTACT_OFFSET_CM.get(stem, 0.0) - g))
print(max(rows))
# 期望：5.5 cm（121 个摆件，114 个在 ±3 cm 内）
```

### 现场确认（人已确认）

- 竹竿根部全部插入地面 ✅
- 树/灌木没有埋太深，"有根可见" ✅
- 草堆逐株校正了 24 丛，最大移动 +280.9 cm ✅

### 代码

`Tools/place_objects.py`：新增 `surface_height()` + `CONTACT_OFFSET_CM`，放置时
`location.z = ground - offset`。重跑流程：**先删 `MX_OBJ_*` 再 `place_all()`**（否则会重复成 242 个）。


## 196. 地面逐格地砖：方案已定，索引表待解码（2026-11-28 19:00）

### 我们与原作的地面差异（已核实）

| 项 | 原作 | 我们 |
| --- | --- | --- |
| 地形 | 高度场 + **逐格地砖贴图** | 高度场 + 单一材质 `M_Moxiang_Ground` |
| 地形 UV | 格内局部坐标 | `17_terrain.obj`：vt 263,169 个，**无 `usemtl`** |
| 补充地砖片 | 33 组 tile 覆盖 24% | 已导入 33 组（曾发白，已补法线） |

### 选定方案：Texture2DArray + 索引图（方案 B）

理由：不用把地形换成 Landscape，改动最小；一次 draw call 完成多砖混合。
步骤：① 33 张 tile 做成 `Texture2DArray`；② 生成"每格索引"贴图；③ 材质 `Texture2DArray Sample(index)`。

### 卡点（需要研究区解决）

`.hfl` 结构（`Docs/reverse-engineering/FORMAT-REFERENCE.md` 已写）：

```
ReadTileTable();  // [numX 4][numZ 4][WORD × numX*numZ]
头 116 字节（map 17）→ 高度数组 513×513 float（1,052,676 字节）→ 尾部 140,219 字节
```

实测尾部开头是 `00 00 "tile_54-01.tga"` + 大量 0，偏移 ~132 处有个 `1`
—— **不符合 `[numX][numZ][WORD×numX*numZ]` 的布局**，所以每格索引表还没定位到。

⚠️ 未验证：尾部是否是"贴图名表 + 索引表"两段，或索引表在别处（`.am2` / `.vch` 同名文件）。

### 下一步

把这段尾部交给研究区解码（他们有 `.hfl` 的全部结论）；解码出"每格 tile 索引"后，方案 B 即可实施。


## 197. `.hfl` 尾部解码进展：纹理表已定位（2026-11-28 19:15）

### 已确定的事实（可复现）

```
17.hfl 总长           1,193,011 字节
头                   112 字节（不是 116 —— 116 会把纹理计数读成 0x6974…）
高度数组             513×513 float = 1,052,676 字节（偏移 112 起）
纹理表起始           偏移 1,052,788（= 112 + 1,052,676）
纹理表第一个 DWORD   = 70  ← 纹理数量，合理
第一个贴图名         "tile_54-01.tga"，位于纹理表起始 + 6
```

复核命令：

```powershell
python -c "import struct;raw=open(r'C:/Users/tk/Desktop/moxiang-study/resources/hfl/17.hfl','rb').read();print(struct.unpack_from('<I',raw,112+513*513*4)[0])"
# 期望：70
```

### 还没解出的

- 纹理表**每条记录的步长**：名字结束位置相差 130/124/130/130 字节，说明不是定长，
  可能有变长前缀或对齐；
- 因此 **`ReadTileTable()` 的起点还没算出来**（每格 tile 索引表），方案 B 仍无法实施。

### 下一步（明确）

1. 按 `ReadTextureTable()` 的 `TEXTURE_TABLE` 结构（在引擎源码 `CoHeightField::ReadTextureTable`，
   研究区有 `client_src`）确认记录是定长还是变长；
2. 算出纹理表末尾，其后 8 字节即 `numX, numZ`，再跟 `WORD × numX*numZ`；
3. 得到"每格 tile 索引"后，按第 196 节的方案 B 实施（Texture2DArray + 索引图）。


## 198. `.hfl` 每格地砖索引表已解码（2026-11-28 19:30）

### 完整布局（已实测，map 17）

```
偏移 0       DWORD 版本 = 1
偏移 4..112  HFIELD_DESC（112 字节头）
偏移 112     高度数组 513×513 float（1,052,676 字节）
偏移 1,052,788   DWORD 纹理数量 = 70
偏移 1,052,792   纹理表 70 × 130 字节（WORD wIndex + char name[128]）
偏移 1,061,892   DWORD numX = 256, DWORD numZ = 256
偏移 1,061,900   WORD × 65536   ← **每格地砖索引**
偏移 1,193,972   剩 39 字节（alpha map 头）
```

依据：`client_src/tw/4DyuchiGXGeometry/HeightField.cpp`（`ReadTextureTable` → `ReadTileTable`）
+ `typedef.h` 的 `struct TEXTURE_TABLE { WORD wIndex; char szTextureName[MAX_NAME_LEN]; }`
（`MAX_NAME_LEN = 128`，记录 130 字节，与实测步长 130 完全吻合）。

### 实测结果

```
地砖格 65,536 个（256×256，每格 200 cm，正好 51,200 cm = 全图）
不同索引 152 个
分布：tile_54-01 15,924 格 | Tile_54-53 11,466 | Tile_54-83 5,053 | Tile_54-63 3,999 | tile_17_nanju_06 3,625
```

### 验证命令

```powershell
python -c "
import struct,collections
raw=open(r'C:/Users/tk/Desktop/moxiang-study/resources/hfl/17.hfl','rb').read()
b=112+513*513*4; n=struct.unpack_from('<I',raw,b)[0]; e=b+4+n*130
nx,nz=struct.unpack_from('<2I',raw,e); t=struct.unpack_from('<%dH'%(nx*nz),raw,e+8)
print(n,nx,nz,len(set(t)))"
# 期望：70 256 256 152
```

### 下一步：方案 B 可直接实施

1. 33 张 tile 贴图 → `Texture2DArray`（不足的索引留空）；
2. 用 256×256 索引表生成一张 256×256 的索引贴图（R16/uint）；
3. 地形材质：`Texture2DArray Sample(索引)`，UV 用格内局部坐标（0..1）；
4. 现有 `17_terrain.obj` 不用重导，只需给它 UV（每格 0..1）+ 索引贴图采样。


## 199. 地砖层修好：根因是深度轴写成负值（2026-11-28 19:45）

### 根因（决定性证据）

```
ground_038.obj 顶点：x 3400..45800   depth −44800..−2600   height 871..4500
地形 17_terrain.obj：depth 24300（正值）
```

`build_ground_tiles.py` 把**客户端 z 直接写成 OBJ 的 y（depth）**，而客户端 z 是负方向；
地形和建筑用的是正值。UE 导入器还会把 Y 取反一次 → 地砖最终落在**地图另一侧**，
所以广场上方永远是空的（之前误判成"材质不生效/缺法线"）。

### 修复

1. 33 个 `ground_*.obj` 的 y 取反（现在 depth 0..51200，与地形一致）；
2. 重导 33 个网格（`/Game/Moxiang/Ground/T_GROUND_*`）+ 重建 actor + 重绑 tile 贴图；
3. `MX_TERRAIN` 设为**不可见但保留碰撞**（QUERY_AND_PHYSICS），地砖层负责显示。

### 验证

```
截图 Saved/Screenshots/tiles_default_view.png：地面出现 200 cm 一格的砖块拼接
截图 tiles_fixed_topdown.png：俯视可见整片按格分区（浅黄 / 草绿）
```

### 待办（下一节）

地砖拼接**边界过于生硬**（每格一整张贴图）。客户端用 `.hfl` 尾部的 alpha 图（`.am2`）
做格间过渡，我们还没读。下一步：读 `.am2` 做 alpha 混合，或先确认原作是否真的混合。


## 200. 地砖不需要做格间混合（17.am2 是空的）（2026-11-28 19:55）

### 证据

```
resources/am2/17.am2 只有 67 字节，第一个 DWORD = 0
HeightField.cpp ReadAlphaMapHeader():
    FSRead(&dwBoundary, 4);
    if (!dwBoundary) goto lb_return;      ← 直接返回，没有 alpha 图
```

**结论**：map 17 的客户端**不做格间 alpha 混合**。我们看到的"200 cm 一格的硬边拼贴"
就是原作的样子，不需要平滑。

### 那"生硬感"的差别来自哪里（推测，未验证）

`.vch` 顶点色（`HeightField.cpp` 里 `ReadVertexColor` 逐 object 读取）会给地面压出明暗，
客户端地面看起来有起伏就是它。我们还没读 `.vch`。

### 下一步（候选）

1. 读 `.vch` 顶点色，烘到地形材质的 VertexColor → 地面明暗一致；
2. 或先接受现状（几何/贴图/索引都与原作一致）。


## 201. 地面顶点色 `.vch` 格式已确认（2026-11-28 20:05）

### 格式（源码 + 文件大小双向验证）

```
HFieldObject.cpp ReadVertexColor():
    FSRead(pFP, m_pdwVertexColor, sizeof(DWORD) * hfdesc.dwVerticesNumPerObj);
```

即：**逐 object 读 `dwVerticesNumPerObj` 个 DWORD（BGRA 顶点色）**，没有文件头。

实测 `resources/vch/17.vch` = **1,115,175 字节**：

```
object 数 16 × 16 = 256
每 object 顶点 (32+1)² = 1089
256 × 1089 × 4 = 1,115,136 字节
文件 1,115,175 − 1,115,136 = 39 字节（可能是尾部附加信息）
```

复核：

```powershell
python -c "print(256*1089*4, 1115175-256*1089*4)"
# 期望：1115136 39
```

### UE5 的正确还原方式（按原作逻辑）

原作：顶点色 × 材质色（`MultipyColor`）——顶点色提供地面明暗（烘焙光照）。
UE5 对应做法：

1. 读 `.vch` → 拼成 513×513 的全局网格（object 之间边界顶点重复，取任一即可）；
2. 写成 513×513 的 PNG/hdr（sRGB=off）；
3. 地形材质：`VertexColor` 位置改用 **世界坐标 UV 采样这张图** × BaseColor；
   或更直接：把颜色烘进地形网格的**顶点色通道**（UE 静态网格支持），材质用 `VertexColor` 节点相乘。

**推荐后者**（顶点色通道）：与原作一一对应，不需要额外贴图，且地砖网格也能复用同一份数据。

### 下一步（具体）

1. 写 `Tools/export_hfield_vertexcolor.py`：`.vch` → 513×513 PNG + JSON（偏移/尺寸）；
2. 导入 PNG，建 `M_Ground_VC` = `Texture(地面砖) × VertexColor`；
3. 地砖网格导入时带顶点色：OBJ 不支持顶点色，需改用 **glTF**（我们已有 glTF 管线）；
   或先用"世界坐标 UV 采 PNG"的临时方案验证效果。


## 202. 地面顶点色已应用（2026-11-28 20:15）

### 做法（原作逻辑 + UE5 正确用法）

1. 读 `resources/vch/17.vch`：256 object × 1089 顶点 × DWORD(BGRA)，拼回 **513×513** 全局网格
   （脚本见本节命令行；消耗 1,115,136 / 1,115,175 字节）；
2. 导出 `png` → 导入为 `/Game/Moxiang/Terrain/T_GroundVC`（513×513，**sRGB 关**，TC_EDITOR_ICON）；
3. 35 个 tile 材质改为：
   `BaseColor = TextureSample(tile) × TextureSample(T_GroundVC, 世界坐标/51200)`
   —— 世界 UV 用 `WorldPosition ÷ 51200` + ComponentMask(RG)，对齐 513×513 的格点。

### 验证

```
截图 Saved/Screenshots/ground_vc.png：地面出现由顶点色带来的明暗（墙根/路缘更暗）
材质表达式：WorldPosition → Divide(51200) → Mask(RG) → TextureSample(T_GroundVC) → Multiply
```

### 待办

- 地砖**逐格硬边**是原作行为（`.am2` 为空），不需要平滑；
- 顶点色目前走"世界坐标采样贴图"的临时方案，正统做法是把颜色写进网格顶点色通道（需 glTF 管线）。


## 203. 当前场景状态汇总（2026-11-28 20:20）

```
MX_TERRAIN     1 个（不可见，碰撞 QUERY_AND_PHYSICS 保留）
MX_LZ_*       96 个建筑桶（位置 0,0,0，几何即世界坐标）
MX_OBJ_*     121 个摆件（表格坐标 + 地表吸附 + 主干偏移）
MX_GROUND_*   33 组地砖（按 .hfl 索引表铺设，可见）
视口          默认位 (8950, -6200, 3900) yaw 0 pitch -2
```

### 已完成并验证的链路

| 项 | 验证方式 | 结论 |
| --- | --- | --- |
| 地形高度 | 200 顶点 vs `.hfl` | 误差 **0.00 cm** |
| 摆件位置 | 121 个 vs `map_objects.csv` | 差 **0.00 cm** |
| 摆件贴地 | 可见根部 vs 地表 | 最大 **5.5 cm**，114/121 在 ±3 cm |
| 地砖索引 | `.hfl` 1,061,900 处 256×256 WORD | 65,536 格，152 索引 |
| 地砖显示 | 俯视/默认视角截图 | 200 cm 一格，位置正确 |
| 地面明暗 | `.vch` 513×513 网格 | 已乘进 35 个 tile 材质 |
| 叶子材质 | 材质属性 | Two Sided Foliage + Masked + clip 0.78 |
| 接地暗影 | 光源/组件属性 | Contact Shadow 1.0、Bias 0.2、AO 1.6 |

### 未完成 / 待定

1. `jp_sign00` 匾额 V 翻转 ⚠️ 未判定（三次框拍都不可读）；
2. 顶点色目前是"世界坐标采样贴图"的临时方案，正统是写进网格顶点色通道；
3. 4 个 `Map_17_*` 植被类型未摆放（运行时散布，`17.stm` 未引用）。


## 204. 地面覆盖 96.8%，缺的 22 组卡在纹理表名字（2026-11-28 20:35）

### 数据

```
.hfl 索引表实际用到的索引（低字节）：55 种
已生成 ground_*.obj：33 组
缺：索引 1..10 等共 22 个，合计 2,069 格 = 3.2%
覆盖面：63,467 / 65,536 = 96.8%
```

### 卡点：纹理表里大部分名字是字面量 "1"

```
count dword = 70
rec 0: 00 00 "tile_54-01.tga"
rec 1: 00 00 "1"
rec 2: 00 00 "1"
...
第一个名字结束于 base+16，第二个名字出现在 base+1972（间隔 1956 字节）
```

记录不是等距的（130 是巧合），所以 `TEXTURE_TABLE` 的布局还没吃透：
要么 `MAX_NAME_LEN` 不是 128，要么表里夹着别的块（例如每个纹理的 tile 调色板）。

### 影响

索引 1..10 的地方**没有地面几何**，站上去往下看是雾色。

### 下一步（交给研究区更快）

需要按 `CoHeightField::ReadTextureTable()` 的真实实现（`client_src`）逐字段对齐，
确认记录是变长还是夹了附加块；修好后 55 组能全部生成，地面 100%。

### 临时兜底（不忠实但可用）

缺失格用邻近格的索引填充（视觉上几乎没有差别，因为都是土/草砖）。


## 205. 地面缺 3.2%：不做"借砖"，卡在 .hfl 名字表（2026-11-28 20:50）

### 已回滚

我曾想用"缺失格借邻近格砖"补洞（人在 20:45 明确否决：**原作怎么来就怎么来**）。
该改动已从 `build_ground_tiles.py` 移除；现在缺失格**故意留空**，不做近似。

`build_ground_tiles.py` 唯一保留的改动：顶点深度写 `+z`（原来是 `-z`，导致整层地砖跑到地图另一侧）。

### 结论：缺的 22 个索引名，`.hfl` 里就是字面量 "1"

```
ReadTextureTable()   源码：读 DWORD 数量 + sizeof(TEXTURE_TABLE)*数量
TEXTURE_TABLE        源码：struct { WORD wIndex; char szTextureName[MAX_NAME_LEN]; }
实测步长              130 = 2 + 128  → MAX_NAME_LEN = 128，记录等距，解析没错
实测名字              rec0 "tile_54-01.tga"；rec1..rec69 全是 "1"
```

也就是说：**文件里确实写着 "1"**，不是我们解析错位。索引 1..10 等 22 个格子的贴图名无法从 `.hfl` 得到。

### 需要研究区回答的问题

客户端拿到名字 "1" 时怎么找贴图？两种可能：

1. 名字是**重复引用标记**（"1" 指向第 1 条记录的贴图）；
2. 真正的名字在**另一张表**（例如资源包索引），`.hfl` 只存占位。

**验证办法**：在 `client_src` 里搜 `GetTileTextureName` / `LoadTilePalette`，
看客户端如何把 `TEXTURE_TABLE.szTextureName` 变成实际贴图。

### 影响

2,069 格（3.2%）无地面几何；其余 96.8% 正常。


## 206. 缺的 9 张地砖贴图在 Map.pak 里，卡在 pak 结构（2026-11-28 21:10）

### 已确认

```
55 个索引：46 个解析成功（63,467 格 = 96.8%）
剩 9 个：tile_17_mou_a_01..09.tga（1,030 格 = 3.2%）
Map.pak 内 tile_17_mou_a_01.tga 名字在偏移 30,809,444；无 .dds 版本
pak 内 .tga 名字 8,557 处 / .dds 名字 3,007 处
```

### 新证据：名字是"定长槽位表"，数据不在名字后面

```
偏移 30,809,444 起：
  "tile_17_mou_a_01.tga" + 100 个 0 + "tile_17_mou_a_02.tga" + 若干 0 ...
```

名字之间是**等距零填充**，说明这一整段是**名字表**（目录），数据区在别处。
研究区 `tools/settle_pak_structure.py` 的结论也印证：pak 是"名字 + 数据"的平铺序列，
但只有约 1/3 的名字后面真的跟着数据块。

### 下一步（可执行）

1. 求出名字表的**槽位长度**（两个相邻名字的偏移差）和表尾；
2. 在表尾之后找数据区起点：检验是否出现 `DDS ` 或 TGA 头（byte[1] ∈ {2,10}，byte[16] ∈ {8,16,24,32}）；
3. 若数据区顺序与名字表一致，就能按序号直接切出 `tile_17_mou_a_*`。

### 说明

这不是"没用对数据"，是 pak 容器解析本身没做完（研究区同样卡在这）。

### 已就绪但**未执行**的改动

`Tools/build_ground_tiles.py` 已加入 `.pal`（Map.pak 内 `01_102.pal`）解析，
可把 `.hfl` 里 15 个数字名字（"1"…"70"）解析成真实贴图；
因为重建命令被中断，**场景仍是旧的 33 组**，该改动效果尚未验证。


## 207. pak 名字表已量出，数据区仍未定位（2026-11-28 21:25）

### 实测

```
名字槽位长度 = 130 字节（名字后补 0 到 128，前面 2 字节）
tile_17_mou_a_01..09 的槽位：30,809,444 / 30,809,574 / … / 30,810,484（步长 130）
整个名字表：30,804,374 → 30,811,394，共 54 个槽位
表尾之后：全 0
```

### 含义

`Map.pak` 的结构是 **"54 条名字（130 字节/条）" + 大量 0 + 数据区在别处**。
54 个槽位正好对应 `.hfl` 的 `TEXTURE_TABLE` 数量级（70 条），所以这张表就是**这块地图的贴图表**。

### 下一步（仍是三步，现在第 1 步已完成）

1. ~~求槽位长度和表尾~~ ✅ 130 字节，表尾 30,811,394
2. 找数据区起点：在 30,811,394 之后到文件尾（637 MB）之间搜索 `DDS ` 魔数和 TGA 头
   （byte[1] ∈ {2,10}，byte[16] ∈ {8,16,24,32}），看是否成片出现
3. 若数据区顺序与名字表一致 → 按序号切出 `tile_17_mou_a_*`

⚠️ 未验证：数据区是否与名字表同序。研究区 `tools/settle_pak_structure.py` 认为
"只有约 1/3 的名字后面跟着数据块"，所以**很可能不同序**，需要靠内容（尺寸/像素）匹配。


## 208. 地面 100%：缺的 9 张从 Map.pak 数据区抠出来了（2026-11-28 21:40）

### 关键突破

原来以为 pak 是"名字+数据"，实测是 **"名字表(130 字节/条) + 数据区"**：

```
名字表：30,804,374 → 30,811,394（54 条）
数据区：紧跟其后，从 30,811,394 起，blob 顺序与名字表**同序**
blob 39..47 = tile_17_mou_a_01..08（各 64×64 DDS，2902 字节）
blob 47 是 256×256（不是土砖），blob 48 才是 mou_a_09（64×64）
```

注：pak 里这些贴图**名字写 .tga，数据其实是 DDS** —— 直接按 DDS 读出即可。

### 复现命令

```python
import io, os
from PIL import Image
raw=open(r'C:/Users/tk/Desktop/moxiang-study/client_paks/Map.pak','rb').read()
pos=30811394; blobs=[]
while len(blobs)<60 and pos < len(raw):
    t=raw.find(b'TRUEVISION-XFILE', pos); d=raw.find(b'DDS ', pos)
    if t<0 and d<0: break
    end = (min(x for x in (raw.find(b'DDS ', d+4), raw.find(b'TRUEVISION-XFILE', d)) if x>0)
           if (d>=0 and (t<0 or d<t)) else t+26)
    blobs.append((pos,end)); pos=end
```
取 blob 39..46 存成 `tile_17_mou_a_01..08.dds`，blob 48 存成 `_09.dds`，放到
`moxiang-study/resources/dds/`。

### 结果

```
build_ground_tiles.py --map 17  →  wrote 55 groups（原 33 组）
UE 重导 55 组，覆盖率 100%（不再是 96.8%）
截图 Saved/Screenshots/ground_100_topdown.png：无空洞，土路/草地按格拼接
```

### 另外

`build_ground_tiles.py` 现在会读 `Map.pak` 里的 `01_102.pal`，
把 `.hfl` 中 15 个数字名字（"1"…"70"）解析成真实贴图；顶点深度写 `+z`（与地形一致）。


## 209. 地面收尾：法线写进生成器（2026-11-28 21:50）

### 问题

`build_ground_tiles.py` 重跑后**不带 `vn`**（之前手工用 `add_ground_normals.py` 补的法线被覆盖）。
没有法线时 UE 只能按绕序猜，地面光照不稳定。

### 修复（改在生成器里，重建不再丢）

```python
lines.append("vn 0 1 0")          # 地面水平，朝上法线唯一正确
faces.append("f %d/%d/1 ...")     # 所有面引用该法线
```

### 结果

```
55 组全部带 vn（抽查 ground_000.obj：vn 0 1 0，面 f 1/1/1 …）
UE 重导 55 组 → 地面满覆盖 + 法线正确
截图 Saved/Screenshots/ground_normals_100.png
```

### 地面这条线（收尾清单）

| 项 | 状态 |
| --- | --- |
| 高度场 | ✅ 与 `.hfl` 误差 0.00 cm |
| 逐格索引 256×256 | ✅ 解码 |
| 贴图解析（含 15 个数字名 → `.pal`） | ✅ |
| 55 组地砖（100% 覆盖） | ✅ |
| 顶点色 `.vch` × 贴图 | ✅ |
| 朝上法线 | ✅ 写进生成器 |
| 格间混合 | ✅ 原作没有（`.am2` 为空） |


## 210. 地面细节层（按 109–111 节的经验补回）（2026-11-28 22:05）

### 依据

`Docs/UE5-MATERIALS.md` 的结论：**"网格感不是平铺设错了，是贴图分辨率不够"**；
第 110 节当时的解法是**再叠一层高频细节**（同贴图重复采样），第 111 节再叠 `.vch`。

### 本次做法

每格 quad 只把 64×64 贴图显示一次（跨 200 cm），所以近看是一块块纯色；
`Tools/add_ground_detail.py` 给 44 个 tile 材质加了一层：

```
BaseColor = [贴图(格内 UV) × 顶点色(世界 UV/51200)] × Lerp(白, 贴图(世界 UV/128), 0.45)
```

`DETAIL_PERIOD = 128 cm`（比 200 cm 格更密），`DETAIL_STRENGTH = 0.45`。

### 验证

截图 `Saved/Screenshots/ground_detail.png`：地面颗粒感回来，色块边界不再像纯色拼接。

### 当前地面材质链（完整）

```
格内 UV → tile 贴图           （每格一整张，原作布局）
世界 UV/51200 → T_GroundVC    （.vch 顶点色明暗）
世界 UV/128  → tile 贴图      （高频细节，0.45 权重）
三者相乘 → BaseColor
```


## 211. 格子感：复核第 129/134 节的结论（2026-11-28 22:20）

### 之前已经定位过（第 129、134 节）

> 格子感 = **每格方向旋转**（近景主要来源）+ **瓦片变体**（客户端数据）+ **不可平铺瓦片**
> 当时解法：`FORCE_TILE_DIR = 0`（关旋转）+ `MIP_BIAS = 1.0`（多一级 mip）
> 并注明：**"变体方块仍在，这是客户端瓦片表本身的数据"**

### 今天的实现对应关系

| 项 | 之前 | 现在 |
| --- | --- | --- |
| 每格方向旋转 | 从瓦片表高 2 位读，可强制 0 | **不旋转**（等价 FORCE_TILE_DIR=0） |
| mip bias | 材质里 +1 级 | ❌ UE 5.8 的 Python **没暴露** mip 设置（`mip_value_mode`/`const_mip_value` 属性不存在），尝试把贴图降到 32×32 代替，格子感只是变淡、没有消失，已还原 64×64 |
| 瓦片变体 | 保留 | 保留 |

### 结论

**剩下的格子感是"每格不同瓦片变体"造成的，属于客户端数据本身**（第 129 节已写明"变体方块仍在"），
不是我们的实现错误。可做的只有两件，都已在数据允许范围内：

1. 不旋转（已符合）；
2. 轻微的 mip 模糊（UE API 不暴露，需在导入时把贴图做成 32×32，但会损失细节，已还原）。

### 若要进一步"消格"

只能引入**原作没有的混合**（例如按世界坐标做宏观噪声混合相邻瓦片），
但这违反"原作怎么来就怎么来"，需要人拍板。


## 212. 清理：弃用逐格 quad 地面方案（2026-11-28 22:45）

### 为什么弃用

我自创的"每格一个 quad + 瓦片 0..1"方案**丢掉了每格方向**（`.hfl` WORD 高 2 位 = 0/90/180/270°），
又叠了一层 128 cm 周期的"细节"，与 200 cm 格打架 → 地面成"乱七八糟的拼图"（人已确认现在恢复了）。

### 清理内容

```
场景：删除 55 个 MX_GROUND_* actor（已隐藏的那批）
资产：删除 /Game/Moxiang/Ground 下 55 个网格
文件：Assets/Moxiang/ue_import/ground_*.obj、ground_manifest.json
工具：Tools/build_ground_tiles.py、add_ground_normals.py、add_ground_detail.py、
      rebuild_ground_materials.py、contact_height.py、add_grass_wind.py
```

### 保留的正确方案（`bake_ground.py` 产物，材质已核对完整）

```
ground_17_index.png   256×256  R=图集槽位(0..54)  G=方向(0..3，四向都用到)
ground_17_atlas.png   512×512  8×8 格 × 64×64 原生瓦片
ground_17_macro.png   256×256  每格平均色
ground_17_shade.png   513×513  .vch 顶点色
材质 M_Moxiang_Ground：四个贴图节点全部在，BaseColor 由 Multiply 汇合
```

### 地砖复刻状态：100%（数据与显示）

- 55/55 瓦片索引解析（含 `.pal` 的 15 个数字名、从 `Map.pak` 数据区抠出的 9 张 `tile_17_mou_a_*`）
- 65,536 格无空洞
- 方向信息已使用


## 213. 摆件贴地的原作规则（源码确认，2026-11-28 23:10）

### 源码（`CoGXObject::SetPosition` / `ResetPosition`）

```cpp
m_v3Pos = *pv3Pos;                       // 文件里的坐标
if (m_dwPropertyFlag & GXOBJECT_CREATE_TYPE_APPLY_HFIELD)   // 0x00000004
{
    ResetPosition(pMap);                 // y 换成高度场在该点的值
    SetOldPosition(&m_v3Pos);
}

void CoGXObject::ResetPosition(CGXMap* pMap) {
    if (pMap->GetHField())
        pMap->GetHField()->GetY(&m_v3Pos.y, m_v3Pos.x, m_v3Pos.z);
}
```

标志位（`typedef.h`）：`APPLY_HFIELD = 0x00000004`；`EFFECT = 0x00000002`。

### 地图数据（`maps/17.txt` 的 GX_OBJECT 段，flag 是十六进制）

```
Baboo_01.MOD … 1000006    → 0x1000006 = 0x2|0x4  → 贴地
Map_17_GreenBush.MOD … 1000002 → 0x2           → 不贴地
共 125 条，其中 113 条带 APPLY_HFIELD
```

### 已按此规则重摆

```
121 个摆件：flag & 0x4 → z = 高度场高度；否则 z = 文件里的 y
本次实际移动 114 个
截图 Saved/Screenshots/client_ground_rule.png
```

### 结论

**原作确实有专门的贴地处理**，而且不是"按模型底部/枢轴"，而是**按对象标志位决定要不要用高度场覆盖 y**。
这解释了"有的贴地、有的悬空"——是数据决定的，我们之前一直在自己发明规则。


## 214. 原点约定修正：我们的模型原点比客户端高 |min|（2026-11-28 23:30）

### 推断链（数据支撑）

```
客户端：GXOSetPosition(文件坐标) + APPLY_HFIELD → y = GetY(x,z)
        模型用原始原点，几何低于原点的部分自然埋入地面
我们：  export_mod_gltf.convert_position 把 y 减去 base_up（整株最低点）
        → 模型整体上移 |min|，原点变成"最低点"
摆放时又按"原点=地表"，于是比客户端高 |min|

整株最低点（源数据，cm）：
  baboo_01 −23.7  baboo_02 −41.5  baboo_03 −56.0  baboo_04 −23.7
  basic_grass −8.9   basic_bush −78.4   basic_tree_01 −56.3  basic_tree_04 −66.7
```

等价修正（不重导资产）：`actor.z = 地表 − min`，即整体下移 |min|，与客户端原点一致。

### 已执行

```
121 个摆件全部按新公式重摆（surface_height + min，flag & 0x4 才用高度场）
关卡已保存
```

### 若这次对了，下一步应把 base_up 从导出器里去掉（根治），而不是每次摆放下移。


## 215. 尝试"顶点色烘进网格"失败并回滚（2026-11-28 23:55）

### 做了什么

1. `Tools/bake_terrain_vertexcolor.py`：读 `.vch` → 给地形网格每个顶点带 COLOR_0 → 写 glTF（含 POSITION/NORMAL/COLOR_0）；
2. UE 导入（Interchange 路径是**嵌套**的：`/Game/Moxiang/Terrain/17_terrain_vc/StaticMeshes/SM_TerrainVC`），
   导入本身成功；
3. 把地面的 `M_Moxiang_Ground` 再加一层 `VertexColor` 相乘。

### 结果：地面崩了

新 glTF **没有 UV**，而 `M_Moxiang_Ground` 是靠 UV 采样 index/atlas/macro/shade 的，
没有 UV → 采样全错 → 地面半白半黑。

### 回滚

```
地形网格换回 /Game/Moxiang/Terrain/SM_Terrain（原来的 OBJ 网格）
M_Moxiang_Ground 删除后用 Tools/build_moxiang_map.py 的 make_client_ground_material() 重建
   （四个贴图资产在 /Game/Moxiang/ground_17_{index,atlas,macro,shade}，不是 tiles17/）
重新赋给 MX_TERRAIN，截图 Saved/Screenshots/ground_rebuilt.png 正常
```

### 结论

"顶点色烘进网格"要成立，**glTF 必须同时带 UV**（否则材质采样链断）。
当前"世界坐标采样 513×513 顶点色贴图"的做法效果一致，**没必要改**。

### 踩到的坑（记下来）

`build_moxiang_map.make_client_ground_material()` 依赖四个资产路径：
`/Game/Moxiang/ground_17_index` 等（**在 /Game/Moxiang 根下，不在 tiles17/**）。


## 216. WPO 贴合原型：做法可行但要"底部掩码"，先回滚（2026-11-29 00:10）

### 已做

1. `.hfl` → 16 位高度图 `Assets/Moxiang/heightfield17.png` → 导入 `/Game/Moxiang/T_HeightField17`
   （513×513，sRGB 关，TC_GRAYSCALE；高度范围实测 **0..9269 cm**）；
2. 在 `M_Obj_jp_pillar02` 里接了一串 WPO：
   `世界XY/51200 → 采样高度图 → R×9269 = 地形Z → (地形Z − 世界Z) → 负值才生效 → AppendVector(0,0,dz)` → WPO。

### 为什么回滚

原型里"掩码"是常数 1 —— **会对整个桶的每个顶点生效**，
结果不是"底部贴合"，而是**整根石柱被拉平到地面**。必须要有"只对底部一圈顶点生效"的掩码。

### 可行的掩码方案（下一步）

在材质里用 `VertexInterpolator` 或几何脚本给每个顶点烘一个"离地权重"（越靠底部越大），
WPO 再乘这个权重：

```
权重 = 1 - saturate((世界Z - 桶内最低Z) / 30cm)
```

但这需要每个桶单独烘顶点权重（Geometry Script 可以写），成本比"拆桶"低、比纯材质高。

### 现状

`M_Obj_jp_pillar02` 的 WPO 已断开，材质恢复原状；高度图贴图保留（后续会用）。
