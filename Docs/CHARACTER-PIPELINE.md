# 角色外观管线（五层验收）

> **2026-12-16 LXJ-487 玩家角色重建**：`ALXJCharacter` 改用当前固定客户端源重建的
> `PlayerCharacter` 网格与 4 条动画（旧 `m_character_stand/SK_Man` 在 PIE 中蒙皮散架，保留作
> 材质来源/回滚）；身高轴改取局部 Y；默认剑 `SM_PlayerSword` 挂 `Bone_R`。
> 详见 [CHARACTER-PLAYER-REBUILD.md](CHARACTER-PLAYER-REBUILD.md)、[CHARACTER-WEAPON.md](CHARACTER-WEAPON.md)。

> 这份文档是 2026-11-30 角色外观反复返工后的固化流程。开工前先读，按顺序过五层；
> **同一层两次没结论就停下来写测量报告**，不许继续换贴图/参数。

## 0. 事实来源（先查表，不猜）

| 物品 id | 名称 | col3 | 模型 | 贴图 |
| --- | --- | --- | --- | --- |
| **23000** | **轻罗衣** | 127 | `23000_lod2` | `M_MooMyung` |
| 23650 | 软猬甲 | 140 | `23130.mod` | `M_AkPi` |
| 23900 | 龙纹袍 | 145 | `23180` | `M_YongMoon`（红金） |
| 24000 | 梨花袍 | 147 | `23200`（裤子） | `sm_dress01` |
| 24250 | 衡山云雾衣 | 152 | `23250_lod2`（裤子） | `M_kinrin` |

**默认“穿好的身体”是 `m_body04` + `man_dopo_blue01`（蓝色道袍）**，不是裸体 `m_body01` 再套外衣。

身体变体：

| 模型 | 贴图 | 轮廓 |
| --- | --- | --- |
| m_body00 | gibon01-01 | 基础布衣 |
| m_body01 | m_nude | 裸体 |
| m_body02 | sm_dress02-01 | 宽腿裤 |
| m_body03 | duru-base01 | 浅蓝/青绿长袍（腰带更接近参考） |
| **m_body04** | **man_dopo_blue01** | **蓝色道袍、长袖、及踝** |
| m_body05 | gab001 | 短打 |

取名字必须用 `ItemList.bin.txt` 按 **GBK** 解码；`tables/*.csv` 里的名字是乱码。
国服 2025 装备模型下标使用 **`ItemList.col32 → ModList[col32]`**；清单按下标 0 开始的客户端数组读取，禁止用“行号 - 3”或旧 `col3` 回退。门禁：`py Tools/character_source_schema.py --check`。

## 1. 五层验收

| 层 | 检查 | 命令 / 证据 | 通过标准 |
| --- | --- | --- | --- |
| 1 轮廓 | 模型是不是目标那件 | `python Tools/render_silhouettes.py --out Saved/sil.png m_body04 23000` | 剪影与参考同型 |
| 2 骨骼/法线 | 零法线、朝内比例、骨骼数 | `py Tools/mod_inspect.py <mod>` | `zero=0`、`inward ≤ 20%`、骨骼数符合 |
| 3 材质槽 | 槽位是不是真 Material | `bash Tools/uepy.sh Tools/character_check.py` | 全部 `RESULT: OK`，没有 `MaterialInstanceConstant` |
| 4 块覆盖 | 每个 slot 覆盖上身/裙/袖/鞋 | `M_DebugBlock0..5` 纯色截图 | 每块归属与规格表一致 |
| 5 UV/绑定 | UV 是否落在贴图有效区、鞋是否在脚踝 | UV 盒叠加、参考并排 | 无灰块、无悬空鞋、无断脚 |

**不要用颜色判断对错。** 颜色受光照/图集/背光影响；先轮廓、再块、最后 UV。

## 2. 工具

| 工具 | 用途 | 运行 |
| --- | --- | --- |
| `Tools/mod_inspect.py` | 读 `.mod`：材质/贴图、骨骼、三角形、法线、影响记录步长 | `py Tools/mod_inspect.py <mod> [--json out]` |
| `Tools/render_silhouettes.py` | 批量模型剪影对照表 | 需 Pillow：`<dsh-python> Tools/render_silhouettes.py --range 23000 23290 --out Saved/cloth.png` |
| `Tools/character_check.py` | 编辑器内读回网格槽位/材质类/骨骼/包围盒 | `bash Tools/uepy.sh Tools/character_check.py` |
| `Tools/export_mod_anim_gltf.py` | `.mod` → glTF（含法线重算、影响记录步长自适应） | 见该文件头 |
| `Tools/lxj_sources.py` | 源文件解析：旧研究区 → 当前包解包 → 工程缓存 | `py Tools/lxj_sources.py mod m_hair02.mod` |
| `Tools/extract_character_sources.py` | 从当前 `Character.pak` 抽取角色 `.mod`/贴图/站姿到 `Assets/Moxiang/client_sources/` | `py Tools/extract_character_sources.py`（幂等，写 manifest） |
| `Tools/export_creation_previews.py` + `Tools/build_creation_previews.py` | 每个男发型一个合并预览角色，供创建界面按选择切可见性 | 见 `Docs/NEXT-SESSION.md` 第 446 节 |

`mod_inspect.py` 的 `RESULT` 行是机器判据；`character_check.py` 的 `TOTAL: OK` 是机器判据。

## 3. 已知坑（这轮踩过的）

1. `FSkeletalMaterial` 数组“改了再写回”是**静默无效**；必须新建 `unreal.SkeletalMaterial()` 再整体赋值。
2. `.mod` 法线可能大量为零/朝内；导出器必须调用 `recompute_normals()`，否则皮肤黑块。
3. 修改**已被网格引用**的材质会触发 `Assertion failed: !IsRooted()`；只能新建材质资产。
4. `m_shoes01` 的影响记录是 **32 字节**步长，不是 44；头部 `phy_bones=50` 但 68 个起点会复用记录。
5. **“断脚”不是鞋的 bind 问题**：`cp()` 取反 Y，鞋 z≈0.92~1.08 本来就在脚下；真正原因是把 body01 整段用隐藏材质，袍摆和鞋之间没有腿。把 body01 槽换回 `m_nude` 后空隙被腿/脚填满（L012，observed）。

6. **靴子发灰必须查 `MATUSAGE_SKELETAL_MESH`**：`M_Char_kinrin_boot` 缺 usage 时日志明确写 `Default Material will be used in game`，画面就是灰靴；补 usage 后才显示贴图（L013，enforced）。
   靴子候选（25 个模型实测）：`27250` 是红金 `m_kinrin_s`，不是参考的深色；**`27030` 皮靴（`m_sooheng_s`，平均色 45/64/73）最接近深蓝灰**，当前预览用它。
6. glTF 的 POSITION accessor **必须保留 `min/max`**，否则 Interchange 报 `mesh import failed`。

## 4. 和 agent 协作的提示词模板

> 只做第 N 层（例如材质槽），不改模型/鞋。  
> 先跑 `character_check.py`/`mod_inspect.py` 把当前报告贴出来；再改一样，重跑报告；通过后更新 `Docs/NEXT-SESSION.md` 并 commit。  
> 同一层两次没结论，停下来写“卡在哪一层、证据、下一步 A/B”，不要继续换参数。

## 5. 每次收尾

1. 五层里本次涉及的那层有**可复现命令 + 期望输出**；
2. `bash Tools/log_scan.sh` 期望 `RESULT: 0`；
3. `Docs/NEXT-SESSION.md` 写“做到哪/怎么验证/下一步”；
4. `git commit`。

## 6. 2026-12-01 实测补充：套装索引用 `col32`，不是 `col3`

**套装/时装物品的 `col3` 不是 `ModList` 下标**：`36300 帝龙冠` 的 `col3=2160` 越界，真正的模型号在 **`col32`（`Part3DModelNum`）**：

| 物品 | `col32` | 模型 |
| --- | --- | --- |
| 36300 帝龙冠 | 679 | `Champion_M_Head.MOD` |
| 36301+ | 679 | 同上 |
| 35500 皇陵守护 | 517 | `M_suho_body.mod` |
| 35900 蚩牛守护 | 475 | `m_475.mod` |

帝龙套主体/靴：**678 → `Champion_M_Body.MOD`，680 → `Champion_M_Shoes.MOD`**；贴图 `Champion_M_Body_01/02`、`Champion_M_Foot`。现有资源只有**黑金**版本，红金变体未在已提取的 `dds/tga` 里找到。

**Lv1 套实测**
- 23000 轻罗衣 → `23000_lod2.mod`（425 顶点 / 633 三角 / 6 groups，`M_MooMyung`）；
- 27000 土布鞋 → `27000.mod`（116 / 160，`M_MooMyung_s`）；
- `m_body01` 与衣服**重复叠加**会从袖口/腰/领口穿出；穿衣时隐藏 body01 只留头/手/脚；
- `m_body01` 每只手只有 **6 个腕部顶点**，必须另挂 `m_hand01`；
- `m_hand01` 94 顶点，手骨位置 R x=-24.3 / L x=+21.0；`m_hand01_lod1` 包围盒 **x=±46.1**，会双手悬空，已排除；
- `m_hand01` 左手在 bind pose 呈握拳/团状，是源模型手型，不是缺手/权重反/UV/动画。

**UV 朝向**
- `23000_lod2` 的 UV 三角方向是**混合**的（group2 +78/-101、group3 +13/-109、group4 +13/-133、group5 +88/-92）；
- **不能全局 U/V 翻转**：`23000_lod1` 的正确外观是**原始 UV**；领口黑边、白色围裙、蓝色前襟都来自原 UV。
- UV 岛实测（256×512）：group2 `x2–129,y332–505` 左下蓝前襟；group5 `x24–252,y323–509` 右下蓝前襟；group4 `x100–243,y2–346` 白围裙；group1 `y332–355` 青腰带。
- `23000_lod2` 是低 LOD，袖子被简化；参考对应 **`23000_lod1`**（长袖 + 完整前襟）。

## 7. 原客户端没有 PBR 贴图（2026-12-01 资源清单核实）

`Character.pak` 里 `M_MooMyung` 只有：

| 文件 | 用途 |
| --- | --- |
| `m_moomyung.dds` | 衣服 BaseColor |
| `m_moomyung_s.dds` | 鞋 BaseColor |
| `m_moomyung_h.dds` | 头发 BaseColor |
| `w_moomyung.uvw` | UV 数据 |

**没有** normal / roughness / metallic / specular 贴图。原客户端是 D3D8 固定管线 + `.mtl` 的 `*COLOR / *BRIGHT`，不是 PBR。
因此当前只用 BaseColor 的材质在“通道”上是忠于原作的；不要再找不存在的法线/粗糙度图，也不要为了“像 PBR”自造通道。

调用链：`ItemList` → `col32` → `ModList` → `.mod` 材质块 → 同名 `.dds/.tga`；`.mtl` 只提供颜色/亮度，不提供 PBR 贴图。

## 8. 2026-12-01 重开：干净命名空间 + 四元数归一化

旧的 45 个 `m_character_stand_*` 实验资产已清走（备份 `Saved/backup_characters_20261201/`），
角色从源头重做为一份：

| 项 | 值 |
| --- | --- |
| 网格 | `/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/SK_Character_Replica` |
| 部件 | `m_body04` + `m_hair01` + `m_face01` + `m_hand01`（**不含** `m_shoes01`，它会塌到原点） |
| 槽位 | 8 个，全部真 `Material` |
| 场景 | `/Game/Maps/L_Character`（摄影棚式 3D 关卡） |
| 构建 | `Tools/build_character_replica.py`（幂等） |

**新坑：glTF 四元数必须归一化。** `.mod` 的 NODE_TM 不是正交矩阵，反解出的四元数长度会出现
0.7071 / 0.9966；Interchange 会报 `Node.Transform.IsValid()`（`GLTFReader.cpp:1304`）。
`Tools/export_mod_anim_gltf.py` 的 `unit_quat()` 已在节点与动画轨道两处归一化。
判据：导入日志里应只有 `Interchange start/completed`，没有 `Node.Transform.IsValid`。

**当前已知缺陷**：`m_hand01` 的手曾以为是 UV 错，实测是**过曝**（lab 用 `auto_exposure_bias -1.5` 后恢复肤色；
UV 与玩家网格逐值相同）。**脚已补上**（2026-12-01）：`m_shoes01` 本身是好的，先前“塌到原点”是
非单位四元数导入失败的连带，归一化修好后 9 个槽、权重全在 Foot/Toe 骨上。

**UV 逐岛镜像（2026-12-01）**：袍前片的“虎”字渲染出来是反的。`.mod` 的 UV 在每个岛内部是镜像存储的，
但**全局 `u = 1 − u` 是错的**（每个岛会被搬到图集另一块，袍子变白/金）；正确做法是
`u' = umin + umax − u`（只在岛内翻）。`Tools/export_mod_anim_gltf.py --u-islands` 实现了这一步，
**只给角色加这个开关**，地图道具不要加。判据：袍子图案不变、字变正。

**hair01 例外（2026-12-02）**：袍字证据不能外推成“所有部件都要翻”。hair01 的不对称刘海经原始 UV
单变量 A/B 后保留作者 U，导出器跳过 `m_hair01_mat0`；其他部件继续镜像。正式重建实测镜像岛数
32 → 19（少 13 个头发岛），头发 `max_delta_from_authored_uv=0.0`，验收图
`Saved/Screenshots/hair_u_authored_fixed.png`。其他发型尚未逐项核验，不自动套用 hair01 例外。

## 9. 上半身观感：已测量，属原作特征（2026-12-12 结案）

**结论：不改贴图、不平滑几何。** 肩颈的棱角和胸腹的明暗不是导入缺陷，是原作本身：

| 证据 | 数值 | 出处 |
| --- | --- | --- |
| 源低模有多粗 | 颈部 `Bip01 Neck` 只有 **10 个**加权顶点；左右 `Clavicle` 各 7 个、`UpperArm` 各 28 个；胸 `Spine1/2/3` 合计 67 个 | NEXT-SESSION 409 |
| 源几何折角 | 颈部二面角 平均 **31.7°**／最大 **84.5°**；胸 24.3°／122.7°；锁骨 20.9°／61.4° | 同上 |
| 法线与权重 | glTF 与源逐顶点一致（法线最大差 0.000001°、权重 0 个不匹配） | 同上 |
| 引擎 CPU 蒙皮 | 与离线 glTF 独立采样**亚毫米一致**（颈 0.0002 mm、胸 0.031/0.41 mm） | NEXT-SESSION 411 |
| 资产健康 | `bash Tools/uepy.sh Tools/character_check.py` → 112 骨、9 槽全 `Material`、`RESULT: OK` / `TOTAL: OK` | 2026-12-12 复核 |

也就是说：**画面里看到的就是原作在 UE 里的忠实还原**。改任何一项都会让它偏离复刻目标（`Docs/PLAN.md`）。

### 将来若要“更好看”（需 owner 单独授权，不在复刻期）

| 路径 | 改什么 | 代价 |
| --- | --- | --- |
| A. 柔化贴图 | 编辑 `m_nude` 的胸腹高光/阴影 | 直接改原作画稿；`CHARACTER-ASSETS.md` 的“原作贴图”口径要同步改，所有体型共用这一张 |
| B. 平滑法线/几何 | 导出器加平滑组，或改源几何 | 偏离原作低模轮廓；影响用同一网格的所有部位与动画 |

两条都不是“修 bug”，是风格调整。因此本阶段**登记为不作**；等 owner 明确要“美化”时另开一块，一次只验一项。
