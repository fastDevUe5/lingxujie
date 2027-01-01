# 决策记录（避免重复讨论）

> 每条 = 已定的事 + 为什么 + 谁定的。新会话**不要重新论证**，除非人明确推翻。
> **2026-11-27 方向重置**：先复刻墨香，复刻完成后再调整。新决策从 **D18** 编号；
> D1–D6、D8、D9 已作废（见第 4 节），不要再引用。

## 1. 产品方向（2026-11-27 重置）

| # | 决策 | 理由 |
| --- | --- | --- |
| D18 | **先以《新墨香》国服为原型验证玩法/技术，再调整为新作**（2026-12-27 由 D28 修订：不以 1:1 还原为验收目标） | 人明确：复刻只是低成本、高效开发、无版权风险的手段 |
| D19 | 复刻范围 = **兰州 17 号图一张图垂直切片**（地图/角色/战斗/UI）；其余 74 张图不铺开 | 先把"一张图复刻"走通，再照同一套流程铺下一张 |
| D20 | 原型阶段可在**隔离的原型区**直接使用国服客户端资源（模型/贴图/UI/地图）验证流程；任何发行/对外版本不得包含原作或未授权资源，必须整体替换 | 内部验证；版权风险由人拍板；来源与替换状态按 D29 登记 |
| D21 | **数值/名字/内容只取国服**；台服源码只用来解释字段含义 | 研究区 `moxiang-study/AGENTS.md` 同级规则 |
| D22 | 复刻期**不做原创修仙内容**（灵兽/符箓/四张原创图） | 全部留到阶段 B |
| D23 | 本期不做：任务链、联机、特效解释器、253 个窗口全套 UI | 只验"能玩"闭环 |
| D24 | 复刻范围 = **兰州 17 + 玉门关 19 两张图**（2026-11-27 人确认） | `monsters_estimated.csv`：17 号图 **0 只怪**、19 号 **9 只**；一张图没有怪可打，闭环落不了地 |
| D25 | **17 盏数据灯保持原作颜色**（10 盏 `FFC8FFC8` / 7 盏 `FF96FF96`，都是淡绿），不调暖（2026-11-29 人：\"颜色也是按原作来的就不动了\"） | 颜色/位置/盏数来自 `world_lights.csv`（`GX_LIGHT`，`declared_count=17`）；**只有强度 25、半径 420、离地 420 cm（初值曾用 60/900，验收时下调；代码已按 25/420 定稿）、不投影是我们按观感定的**——原表的 1000/3000 会让 17 盏叠成一团白 |
| D26 | **烟只许在原作给定的点上**，可以改高度让它落在该点本来就有的炉口/火堆上，**不许挪到别的对象上**（2026-11-29 人明确） | `audit_fx.py` 对烟的水平坐标做 1 cm 漂移检查；塔尖"烽烟"、别人家火盆两个方案都被人否掉 |

## 2. 美术

| # | 决策 | 理由 |
| --- | --- | --- |
| D7 | **简洁优先**：低饱和、少装饰 | 人明确："太花哨太乱"，要参照墨香的简洁 |
| D10 | 写实 PBR，拒绝卡通/toon | 见 `AGENTS.md` §0.55 |
| D11 | 贴图上限 2K | `AGENTS.md` §0.6 |

> D8（城门/园林/贴花默认不进生成流程）与 D9（建筑沿街两排）随旧策划一起作废 ——
> 复刻期的几何来自原图数据，不做程序化生成。

## 3. 工程

| # | 决策 | 理由 |
| --- | --- | --- |
| D12 | 关卡**数据驱动**：`Assets/Map/p0_world.json` → `Tools/build_world.py`（旧 P0 沙盒用；复刻期关卡由 `build_moxiang_map.py` 从研究区数据重建） | 改数字不改编排逻辑，一轮重建 2 分钟 |
| D13 | 玩法逻辑写在 C++，蓝图只做胶水 | `AGENTS.md` §6 |
| D14 | 关卡的唯一真源是 `Tools/build_level.py`（幂等重建） | 手工摆的 actor 下次重建会丢 |
| D15 | 采集→重建：Fab 演示图的摆法用 `Tools/dump_level_layout.py` 导出 JSON 再重建 | 城门 444 件、园林 560 件都是这样进来的 |
| D16 | 改 Python **一律用 edit 工具**，不用 PowerShell 字符串替换 | CRLF 失配，一个晚上坑了 5 次 |
| D17 | 不要改编辑器窗口尺寸/位置 | `AGENTS.md` §0.5，人看着不舒服 |
| D27 | **国服 2025 装备模型映射固定为 `ItemList.col32 → ModList_性别[col32]`；`col3` 只作对账，禁止回退。ModList 按客户端声明数读取，当前男女各 954 项，不按 `.mod` 正则计数** | 全量 11,819 条非零外观记录均可由 col32 解析；col3 有 4,223 条不一致。旧 478 是大小写敏感扩展名计数。门禁 `py Tools/character_source_schema.py --check` |

## 4. 已作废（2026-11-27 方向重置）

| 旧决策 | 原文 | 作废原因 |
| --- | --- | --- |
| D1 | 东方**修仙**（不是武侠） | 先复刻墨香（武侠）；题材调整留到阶段 B |
| D2 | 对标墨香：地名/布局/路网照搬 | 复刻期不只是照搬，直接用原图数据（D20） |
| D3 | **不使用**墨香的模型/贴图/UI/地图 | 复刻期直接用（D20）；发布前替换 |
| D4 | P0 = 四张图（桃源村/兰州/敦煌/秦皇陵） | 只做兰州 17 号一张（D19） |
| D5 | P0 15–20 分钟、5 环主线、1 个 Boss | 任务链不在本期（D23） |
| D6 | 不做岔路、不做探索迷宫 | 复刻期不做原创关卡设计 |
| D8 | 城门综合体/园林/水塘/叠石/贴花不进生成流程 | 复刻用原图几何，不生成 |
| D9 | 建筑沿街两排，不散点 | 复刻期由原图数据决定 |

## 5. 仍然有效的其它否决

| 方案 | 否决原因 |
| --- | --- |
| 卡通/toon 渲染 | 已否，见 gotcha #50 |
| 用 JPG 贴花做地面脏迹 | 无 alpha，变成不透明"纸带"（gotcha #57） |
| 泥土/草地色块方片铺地 | 明显的"纸带感" |
| 椭圆盆造池塘 | 驳岸是不规则形状，椭圆永远对不上；正解是用包自带岸网格 |
| 太阳染成橙色 | SkyAtmosphere 用太阳颜色给天空上色，整片天变橄榄色（gotcha #54） |
| 整包买入"完整游戏工程"（Lyra/MMO Kit 等） | 蓝图堆的架构与我们 C++ 冲突；Lyra 只是 GAS 教材 |
| 用墨香解包资源**对外发布** | 版权：内部复刻可用（D20），发布前必须替换 |

## D13. 复刻对象的分类：按"管线"分，UV 翻转走受控白名单（2026-11-29）

### 第一层：按数据来源分（确定、不需判断）

| 类 | 数据来源 | 管线 |
| --- | --- | --- |
| A 建筑 | `17.stm` 的 1563 个对象 | `Tools/build_map_obj.py` → 按贴图合桶 → 导入 |
| B 摆件 | `GX_OBJECT` 的 125 条 `.mod` | `Tools/export_mod_gltf.py` + `Tools/place_objects.py` |
| C 地面 | `.hfl` / `.vch` | `Tools/bake_ground.py` 烘焙 |
| D 特效 | `GX_OBJECT` 的 12 条 `.chr` | 尚未实现（先放占位点光） |

### 第二层：UV 翻转**不做类推断**，用受控白名单

```python
# Tools/build_map_obj.py
NO_V_FLIP_REASONS = {
    "jp_light00":  "灯笼窗在翻 V 下变灰；A/B 渲染，commit fd5f964",
    "n_grass_002": "草簇在翻 V 下采到树皮；图集裁图验证，NEXT-SESSION 232",
}
NO_V_FLIP = set(NO_V_FLIP_REASONS)
```

规则：

1. **默认翻 V**（对绝大多数贴图正确）；
2. 只有**人确认过**的贴图才能进白名单；
3. 每条必须带**理由 + 证据**（commit / 截图 / 章节号）；
4. 工具只能读，**不许自己扩展**；
5. **一次只加一张**，加完重导并截图给人确认。

### 为什么不用自动分类

实测三条判据都不可靠：

| 判据 | 失败原因 |
| --- | --- |
| 透明像素占比 | 只挑出 2 张，漏掉灯笼 |
| UV 覆盖率（图集 vs 平铺） | 分出的 18 张里混进不该改的，批量应用直接弄乱场景 |
| UV-v 与世界上方向相关性 | 一个对象多个朝向的面，结果几乎全是 mixed |

**结论**：只有"裁出该对象 UV 区域看图 + 人确认"可靠，所以判断权固化成白名单 + 记录。

## 6. 2026-12-27 方向澄清（owner 确认）

| # | 决策 | 理由 |
| --- | --- | --- |
| D28 | **复刻是原型与验证手段，不是最终产品；验收看低成本、高效、可复用、可替换与版权风险，不看“像不像原作”**。默认停止像素级还原/镜头复刻类工作（除非它影响功能、性能、可用性或原型完整性） | owner 2026-12-27：「像不像原作其实并不重要，我复刻再创新的目的是为了低成本的高效开发并且无版权风险」 |
| D29 | **资产来源与发布门禁**：原型可参考原作的功能、流程、数值、数据结构与操作感，并在隔离原型区使用原素材；最终美术、名称、Logo、UI、文本、音效与代码必须是原创、采购或明确可商用，逐项记录来源/授权/替换状态。发行包不得含原作素材或未清除的原作标识；对外发布前由人做版权/商标审核 | 原素材直接入发行包仍有版权/商标风险；工具与流程只能降低并记录风险，不能代替法律意见或保证零风险 |

## 7. 新客户端原型补充（2026-12-30，LXJ-693）

| # | 决策 | 理由 |
| --- | --- | --- |
| D30 | **LXJNewClient 原型的边界**：独立模块 `Source/LXJNewClient/`、独立内容 `/Game/NewClient/`、独立源 `SourceArt/NewClient/`；不复刻旧 `LingXuJie` 玩法、不联网原客户端、不做逐字节还原。默认运维路径是 `Tools/newclient/` 下的可重复命令与 headless 自测 | 把“可玩闭环 + 可重复资产管线”先做成可验证原型，避免把旧图/旧玩法/联网问题混进验收 |
| D31 | **新客户端技术选型**：`ACharacter` + 官方 `UCharacterMovementComponent`；输入用 Enhanced Input（`UInputAction` + `UInputMappingContext` + `UEnhancedInputComponent`）；HUD 用 C++ 构造的 UMG `UUserWidget`；存档用 `USaveGame` 槽位 `NXJ_Prototype_Save` + `UGameInstanceSubsystem`；战斗/生命拆成普通组件与委托，不引入 GAS；自测走 `-game -nullrhi -NoSound -NXJSelfTest`。glTF 源按米、UE 厘米，生成器固定 `cm * 0.01`；网格导入用官方 Interchange 配置 `use_source_name_for_asset=True`、禁用子目录/材质导入，避免嵌套路径 | 全部遵循官方推荐机制，不增加影响验收的依赖；headless 日志断言使闭环可复现、可交给下个会话验证（文档与报告见 `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`、`Docs/NEW-ASSET-PIPELINE.md`、`Docs/reports/LXJ-693-new-client-playable.md`） |

## 8. 复刻路线纠正（2026-12-30，LXJ-694，owner m00001/m00101/m00178）

| # | 决策 | 理由 |
| --- | --- | --- |
| D32 | **目标与实际资产路线纠正**：本轮要的是“原作客户端复刻”，不是方块占位的最小工程原型；原版文件 `.mod/.anm/.tga/.chx/.bin` 是唯一资产真源，直接经确定性导入生成 UE 官方原生资产并由客户端消费，不使用自产美术/UI/动画替换。原“全新自产资产管线/先占位后替换”的路线作废、不用于本轮复刻。`LXJ-693` 与 `/Game/NewClient` 22 条占位资产只保留工程验证身份，不计入复刻交付。 | owner 2026-12-30 明确纠正；以原版客户端为表现/流程/行为参考，必须先复刻客户端再把它当原型使用。 |
| D34 | **版本唯一真源 = 研究区「目前解出的那个原作客户端」**：研究区当前解的是哪个客户端，就按它来复刻，**不要再去比较不同版本**（不再写"CN2025 为准、2026 仅参考"，不把两版差异列为待裁事项）；只按研究区当前固定源解码结果落地。 | owner 2026-12-30 提醒（m02331 原文："研究区目前解的哪个原作客户端就按哪个的来复刻就行了不要去作比较。"）；覆盖此前"CN2025 为准 / 2026 仅参考"的比较口径。 |
| D33 | **复刻交付边界与证据分类**：方块场景/占位美术从交付与常规启动路径退场（清理列为后续 P0 卡，本轮仅规划）；运行原客户端做行为对照必须另行申请，不联网、不运行官方服、不绕过反作弊；消费端语义按 A=静态反汇编未加壳 `SS3D*ForMuk.dll` 模块族、B=原客户端运行时观察（需单独申请）、C=静态数据推断（不等于运行时已验证）分类，受保护主程序/服务端不在静态反汇编范围。存档只做本地离线适配，不能冒充原版服务器持久化。 | 结构可解码不等于消费端行为正确；BLK-002、ANM 哨兵、材质/动画绑定等缺口必须逐项取得证据；保持合规与如实披露。 |
| D35 | **已装客户端是唯一参照基线；字体无所谓**（owner 2026-12-30 22:41 三条裁决）：以**本机安装的原作客户端 `C:\MoyoI\新墨香`** 的文件与实测截图为准，不再比较版本，也不用研究区里兄弟版本的源码/解码结果覆盖已装客户端实际表现；`2002_EYA.ttf`「这个字体无所谓」，接受现有 SimSun 替代（`owner_waived`），该字体获取项关闭不再阻塞。 | owner 原话（m00481）："1. 这个字体无所谓 2. 按目前所复刻的原作客户端参照，而且我不是说了吧不要去纠结版本，请记住按现在我电脑上安装的原作客户端为准 3. 与第2点一样"；覆盖 D34「研究区解出的那个」口径。落地见 `Docs/reports/LXJ-739-installed-client-baseline.md`。

## 9. 打包与启动器验证（2026-12-30，LXJ-740，owner m01000/m01032）

| # | 决策 | 理由 |
| --- | --- | --- |
| D36 | **打包不关闭编辑器，走官方 UAT `-build -nocompileeditor`**：`Tools/Package.ps1` 在运行中的 `UnrealEditor` 存在（或 `/ -NoEditorBuild`）时跳过 Editor 目标，只编游戏目标（Build.bat 带 `-NoHotReloadFromIDE`），再 `BuildCookRun -build -nocompileeditor -cook -stage -pak -archive`；旧包改名为 `<Archive>.prev`；内容变更后要重烤 Shipping 并用真实启动器验证，只有编辑器 PIE 不算交付。 | owner 问「为什么一定要关编辑器？官方推荐方式应该不是这样的吧」（m01032）；查 `Engine/Source/Programs/UnrealBuildTool/System/HotReload.cs:270-277` 与 UAT `ProjectParams.cs:743` / `BuildProjectCommand.Automation.cs:90`，`-nocompileeditor` 就是官方跳过 Editor 目标的开关。落地与证据见 `Docs/reports/LXJ-740-launcher-repack.md`。 | |

## 10. 复刻基准改为本机已装 2026 版（2026-12-31，LXJ-742，owner m00001）

| # | 决策 | 理由 |
| --- | --- | --- |
| D37 | **（被 D38 修订）复刻基准 = 本机已装 2026 版客户端 `C:\MoyoI\新墨香`**：以它的实际文件与实测表现为准；研究区固定源 CN2025 **仅作历史参考**，不再是唯一基准。**允许只读消费 2026 版 `Map.pak` 等资产**（不得写入/替换/绕过保护），每次读取记录条目名、大小与 SHA-256 版本哈希。原客户端仍不修改、不绕过保护；**需要运行原客户端或联网的动作仍标 `needs_owner`**。覆盖 D34 的“研究区解出的客户端”口径，并把 D35 的“已装客户端基线”从行为参照升级为含 2026 版资产的唯一复刻基准。 | owner 2026-12-31 00:46 指令（m00001）；落地证据见 `Docs/reports/LXJ-742-installed-2026-baseline.md`。当前 7 个 `.pak` 被 `MHClient-Connect`(pid 19040) 独占锁，只读打开失败 → blocked，不绕过，等 owner 关闭客户端或提供只读副本后补哈希与条目清单。**2026-12-31 m00148 后主基准口径由 D38 取代（固定源 CN2025 恢复为主基准，2026 版仅按需补缺）。** |
| D38 | **主基准仍为固定源 CN2025；2026 已装版仅按需补缺（“2026 补充项”）**：固定源 CN2025 是主基准；只有在固定源缺失时才允许只读读取 2026 版 `Map.pak` 对应条目做差异比对与补充导入（首例：固定源缺失的 103 灰石路缘）。每条补充记录必须带 来源 PAK／条目名／大小／SHA-256／版本（`MHVerInfo.ver = CNMX26122301 15090101`），报告中**单独列为“2026 补充项”**，**不得写成固定源 verified**。不造替身、不改原资产、不跨版本移植原包、不绕过保护；运行原客户端/联网仍标 `needs_owner`。修订 D37 的主基准口径；D35 的“已装客户端行为参照”保留。 | owner 2026-12-31 00:50 指令（m00148 原文：“同意按需以 2026 已装版补缺，但主基准仍为固定源 CN2025。固定源缺失的 103 灰石路缘，允许只读读取 2026 版 Map.pak 对应条目做差异比对与补充导入；每条记录来源 PAK/条目/SHA-256/版本，报告中单独列为‘2026 补充项’，不写成固定源 verified。”）；落地证据见 `Docs/reports/LXJ-743-2026-supplement-policy.md`。 |
| D39 | **103 灰石路缘地面问题的最终处理口径**：① 固定源 CN2025 无灰石路缘 → 报告写法“2025 无此几何”（D38 的“固定源无此几何”同义，地面问题统一用 owner 指定写法）；② 2026 版若有该几何 → 作为**“2026 补充几何”只读提取并导入**，报告中明确版本来源（PAK 路径、条目名、大小、SHA-256、版本 `CNMX26122301 15090101`，并列为“2026 补充项”）；③ 若 2026 版也没有 → 如实记录“2026 也无此几何”，**不再猜替身**。不造替身、不改原资产、不跨版本移植原包、不绕过保护。 | owner 2026-12-31 00:52 指令（m00309 原文：“地面问题按此处理：固定源 103 无灰石路缘记为‘2025 无此几何’；2026 版若有，作为‘2026 补充几何’只读提取并导入，报告中明确版本来源。若 2026 也没有，则如实记录无此几何，不再猜替身。”） |
| D40 | **更正 D39 ① / D38 首例的事实前提：固定源 CN2025 的 103 灰石路缘几何存在，不是缺失项。** `103.stm` 的 `58_event_wall01`（Object4441 + Object4440，各 128 顶点）经连通块解析 = 两根纵向浅色路缘石条带（x∈[187.37,187.71] 与 [191.90,192.25]，y∈[-0.09,0.07]，三段 z 各约 10.2m）+ 四个段端石墩（加宽至 y∈[-0.10,0.11]、长约 0.93m）；早已导入为 `/Game/Moxiang/SM_LZ_103C_58_EVENT_WALL01`（`M_LZ_103C_58_EVENT_WALL01`）并以 `MX_LZ_58_EVENT_WALL01` loc=(18980,-1530,1) 摆在 `L_CharSelect`，与 owner 截图（两条平行路缘+石墩）一致。此前“103.stm 20 组 / 103.map 36 对象不含路缘”是把 58 误读作“远处地平线细长条带”的误判。**D39 ①（记“2025 无此几何”）撤销；D38 补缺机制保留但本首例（103 路缘）撤回，不得以 2026 版载荷补一个固定源已有的几何。** 2026 `Map.pak` 只读比对仍 blocked/needs_owner，但仅作版本差异核对，不再是路缘缺失的前提。证据：`Docs/reports/LXJ-743-2026-supplement-policy.md` 第 7 节、第 8 节（01:05 hide-test 实测隐藏 `MX_LZ_58_EVENT_WALL01` 两条路缘+石墩全消失、隐藏 `MX_LZ_103_DOOR00` 只消失牌坊门板；固定源 `Map.pak` sha256 `35ef6454…` [286] `103.stm` sha256 `44206aa0…`、[1154] `58_event_wall01.dds` sha256 `bfc019f3…`；材质贴图同源；地面材质实测 `MSM_UNLIT`，与 LXJ-741 旧报告 L102 不一致已在报告末更正）；`Saved/AgentScratch/lxj743_components.py`、`lxj743_mtl58.py`。 | owner 2026-12-31 00:53 附图 + 斥责（m00353：“我在编辑器都看到了有固定源，你这不打胡乱说吗？”）；现场只读核查（编辑器关卡 actor 清单 + 58_event_wall01 glTF 逐连通块 + 103.stm 对象名）复证。 |

## 11. 验收基准定为本机已装 2026 版（2026-12-31，LXJ-747，owner 会话指令）

| # | 决策 | 理由 |
| --- | --- | --- |
| D41 | **验收基准 = 本机已装 2026 版客户端 `C:\MoyoI\新墨香`（`MHVerInfo.ver` = `CNMX26122301 15090101`）；CN2025 固定源降为“等价解码证据源”。** 修订 D38 的“主基准为 CN2025、2026 仅按需补缺”与 D37 的“固定源仅作历史参考”表述；D39/D40 的事实结论不变（共享条目逐字节一致）。规则：① 与 2026 已装包逐字节相同的条目（已证 `Map.pak` 4,381 条共享条目 SHA-256 全一致、新增 117 条 `xmas*`；`Effect.pak` 1,729/1,729、`NPC.pak` 422/422、`Titan.pak` 264/264 零差异）可直接沿用固定源 CN2025 的解码/提取证据，按“等价解码证据源”使用；② 2026 独有差异条目（`Character.pak` +386、`monster.pak` +23、`Pet.pak` +17、`Map.pak` +117 `xmas*`）必须只读从 2026 已装包提取并逐条登记为“2026 差异条目”，记录 来源 PAK／条目／大小／SHA-256／版本，不得用 2025 载荷冒充，不得写成固定源 verified；③ 逐包逐条差异以 `baseline-diff` 台账为准，未逐条比对的包/条目写 `pending_diff`，不得写成“2026 一致”；④ 原资产只读、不改、不绕过锁、不跨版本移植原包；运行原客户端/联网/绕过保护仍必须停等 owner 批准；⑤ 全局进度以 `Docs/REPLICA-COVERAGE.md`（`Docs/plans/replica-coverage.json`）为唯一覆盖矩阵，路线见 `Docs/plans/replica-global-plan.md`。 | owner 2026-12-31 会话指令「要，基准选2026已装版」（本次会话原话）；证据：`Docs/reports/LXJ-742-installed-2026-baseline.md`、`Docs/reports/LXJ-743-2026-supplement-policy.md` §9、`Docs/reports/LXJ-744-login-scene-source.md`；落盘：`Docs/plans/replica-global-plan.md`、`Docs/plans/replica-coverage.json`、`Docs/reports/LXJ-747-global-plan.md`。 |

## 12. 登录相机口径修正（2027-01-01，LXJ-771，owner「登录场景背景的天安楼相关场景也看下，要严格按原作逆向可靠事实为依据复刻」）

| # | 决策 | 理由 |
| --- | --- | --- |
| D42 | **登录场景 `L_Login` 相机改用 2026 基准参考截图测量（LXJ-589 六点求解：height 419、距门板平面 4079 cm、pitch +5.916°、水平 FOV 50.65°）并按提取轴心重定心（x=18972 = `sky_creation00` 天空 quad / 正门中线，yaw −90）；UE `UCameraComponent::FieldOfView` 是水平 FOV，必须 `override_aspect_ratio_axis_constraint=True` + `AspectRatio_MaintainXFOV`；LXJ-746 的「纯几何推导相机（eye y 712 / z 170 / 竖直 FOV 40）」作废。** | ① LXJ-746 把推导的竖直 40° 直接写进水平 FOV 字段（引擎默认 `BaseEngine.ini [LocalPlayer] AspectRatioAxisConstraint=MaintainYFOV` + CameraComponent `AspectRatio=16:9`），实际视场只有竖直 23.1°/水平 36.3°，天安楼屋顶与两翼被裁掉（LXJ746_pie_login_1440.png）；② 即使按推导的竖直 40°（16:10 水平 60.42°）正确实装，相机 y=712 位于 103.hfl 地形（UE y≤0）之外、画面超出 `sky_creation00` 天空 quad（x 15549.3..22394.6、z −199.5..4418.8 @ y −7846.9）覆盖 → 左右/底部黑边（LXJ771_pie_login_1440 首版）；③ 重定心的 2026 基准相机（y=−897 在地形内、整幅落在天空 quad 内、无黑边）与参考 01 取景一致（相关度 0.50 vs 离轴拟合 0.35）；原版相机数值固定源仍无记录（盲区不变）。 |

## 13. 登录相机重测（2027-01-01，LXJ-773，owner「感觉不够精准，地面和花瓣动画相关的地方好像不对」→「同意，继续下一步」）

| # | 决策 | 理由 |
| --- | --- | --- |
| D43 | **`L_Login` 相机采纳 tryD：eye (18983.19,−457.69,215.29)、yaw −89.79、pitch 8.01、水平 FOV 44.09（MaintainXFOV 保持）；D42 的 tryC1 相机（eye 18972,−897,419 yaw −90 pitch 5.916 HFOV 50.65）作废。** 本决策修订 D42 的相机数值。 | 参考 01 直接像素实测：匾（103_door01）162×55 px 中心 (710,404.5)、门（103_door00）x 576..847（宽 271）底沿 row 812、马腿底 row≈807；按匾+门标定拟合 tryD，PIE 实拍读回匾 x 627..790（目标 627..788）、门 x 572..845（目标 574..845）、门底 row 786.5（目标 788.5，残差 ≤2px）；全图灰度相关 0.558（tryC1 0.514、LXJ-589 tryB 0.350）；tryC1 在匾/门上偏 9–22px。整幅落在 `sky_creation00` quad（x 15991..21975、顶 z 3231）与 103.hfl 地形（y −458≤0）内。原版相机数值固定源仍无记录（盲区不变）；证据 `Docs/reports/LXJ-773-login-camera-tryD.md`。 |

## 14. 登录天气花瓣层（2027-01-01，LXJ-774，owner「同意，继续下一步」）

| # | 决策 | 理由 |
| --- | --- | --- |
| D44 | **`L_Login` 新增天气花瓣层 `LoginWeatherFlower`：固定源 `WeatherEffect.bin` → `flower.chx` → `Effect/flower.mod`+`flower.anm`（34 片花瓣 / 4.9667s 循环），新客户端以 `SkeletalMeshActor` 挂在 `LoginSceneCamera` 下、相机局部偏移 (500,0,−120)、单节点循环、Unlit 花瓣 MIC `M_LZ_103_PROP_FLOWER00`、无阴影；仅 `LOGIN_MODE`。** | 原版事实：`WeatherEffect.bin` 解码 `Snow.chx`/`flower.chx`；`flower.chx` → `flower.mod`(34 网格 f01..f36)+`flower.anm`(150 键@30fps)；LXJ-772 实测参考空中花瓣为动画层（地面带静止、空中花瓣动）。新客户端自定义：挂相机 + 偏移 + 循环（原版挂载逻辑在受保护 exe 内不可读）。证据 `Docs/reports/LXJ-774-login-weather-flower-effect.md`。 |

## 15. 登录场景后处理身份开关（2027-01-01，LXJ-775，owner「感觉不够精准，地面和花瓣动画相关的地方好像不对」剩余项）

| # | 决策 | 理由 |
| --- | --- | --- |
| D45 | **`LoginSceneCamera` 的 `PostProcessSettings` 设 6 个“身份开关” override（`ToneCurveAmount=0`、`ExpandGamut=0`、`BlueCorrection=0`、`AutoExposureBias=0.0`、`BloomIntensity=0`、`VignetteIntensity=0`），使 `L_Login` 的 Unlit 固定源贴图颜色按 `tex×vcl` 字节 1:1 显示；D42/D43 的“无后处理 override（UE CameraActor 默认保持）”修订为“只允许身份开关 override，禁止参考拟合色彩 override（`override_white_temp`/`override_color_saturation` 仍须 False，bias 钉中性 0.0 而非拟合的 −0.65 EV）”。** | 原版事实/测量：参考 01 像素 ≈ 固定源 `tex×vcl`（门木 (650,650) 参考 (132,20,8)=贴图；墙 (150,700) 参考 (236,219,188)≈贴图 (230,219,181)）；我方旧渲染 ≈ `tex^(1/2.2)`，根因是 UE 默认 Filmic 曲线（`Scene.cpp` 默认值）+ 固定曝光上的默认 `AutoExposureBias 1.0`（`2^bias`=×2）+ ExpandGamut/BlueCorrection/Bloom/Vignette 叠加在已含固定源颜色的 Unlit emissive 上（引擎官方开关 `Scene.h:1592`）。实测改后：门木 (173,90,24) vs 参考 (173,89,24)、门木2 (132,23,8) vs (132,20,8)、墙 (233,215,181) vs (236,219,188)、地面带均值 (180.0,155.5,146.7) vs (183.9,156.4,147.3)、UMG-free 区灰度相关 0.7301（改前 0.7166）、平均 abs RGB 差 30.5（改前 41.8）；真 Shipping 同口径 0.7321/30.4。同时 `ground_shading_ok` 加 emissive 节点类型检查（`MaterialExpressionMultiply`）并重建 `M_LZ_103_GroundTile`，清掉 2027-01-01 16:40 未提交实验留在资产里的 `Power(2.2)`。固定源无参考的浅灰石台沿带/清晰花瓣（`103_pillar01` 低平台在固定源是深棕木贴图），2026 `Map.pak` blocked → 如实记录未查明，不造替身；不调地面过滤硬凑。其余场景（L_CharMake/L_CharSelect）同源偏亮未改，列 next_candidates。 |

## 16. 身份开关推广到选角/创建场景相机（2027-01-01，LXJ-776，D45 同类同源项）

| # | 决策 | 理由 |
| --- | --- | --- |
| D46 | **LXJ-775 的 6 个后处理身份开关（`ToneCurveAmount=0`、`ExpandGamut=0`、`BlueCorrection=0`、`AutoExposureBias=0.0`、`BloomIntensity=0`、`VignetteIntensity=0`）推广到另外两台 103 Unlit 场景相机：`L_CharSelect` 的 `SelectSceneCamera`（`Tools/build_creation_scene.py` 共享 `UNLIT_VIEW_PP_IDENTITY` + `apply_unlit_view_post_process`，重建 `L_CharSelect.umap`）与 `L_CharMake` 的 `ALXJCharMakePawn::Camera`（`Source/LingXuJie/LXJCharMakePawn.cpp` 构造函数写 `PostProcessSettings` 6 个 override，Live Coding）。** | 两场景与 `L_Login` 共用同一套 103 Unlit 美术（`M_LZ_103C_*` arch/地面/props），默认 Filmic+bias×2 对室内暗部≈恒等但把中间调抬高发黄（L_CharSelect 楼梯木栏 (232,157,46)→(194,109,35)；L_CharMake 柱子 (148,46,1)→(117,46,4)、地板 (162,86,9)→(120,68,14)）。实测：`select_scene_check` 断言 `pp=6/6`、PIE 读回 SELECT_PP/CHARMAKE_PP 均 `PASS pp=6/6`；`LXJ776_pie_select.png` 与改前同机位比，vs 参考 05 同口径 abs RGB 差 34.4→29.2、灰度相关 0.110→0.128；`LXJ776_pie_charmake.png` 与同 PIE 清 override 对照 `LXJ776_pie_charmake_ab.png` 平均 abs 差 12.06（旧 PP 偏亮偏黄）；登录/选角/创建三份 scene check 均 PASS、`run_tests` 185/0、Shipping 重烤 `PACKAGE FRESH` + 真启动登录图无回归（与 LXJ775 差 0.80 = 花瓣相位）。盲区：参考 05/07 含不同角色/装备/UI，未做整幅相关；真 Shipping 内选角/创建画面未直接目视；`L_Character` lit 场景不改。 |

## 17. 登录界面按参考 1:1 复刻：上下条 1:1 居中回绕 + 厂牌底条；石台沿带 = 相机挂载前景层（2027-01-01，LXJ-777）

| # | 决策 | 理由 |
| --- | --- | --- |
| D47 | **登录界面（`L_Login`/`L_CharMake`/`L_CharSelect`）按参考 01/05/07/08 复刻**：① 上下登录条按 1024×128 原尺寸 **1:1 水平居中**（偏移 (W−1024)/2 = 208 @1440）+ 两侧回绕绘制（`FSlateBrush::Tiling=Horizontal`，anchors 0.5..1、Left=−1536/Right=−2560），底条用**厂牌版** `login_bar_bm_logo_1024.tif`（`T_LoginBarBottomLogo`）；`LXJSelectWidget` 补上登录条。② 参考底部「浅灰石台沿带」判定为**相机挂载前景层**（不是 103.stm 世界几何；遮挡木车 y −4178..−3676 而自身底边贴地线对应 y≈−4460；颜色均值 ≈ `58_event_wall01` 浅色石区；段端石墩位与参考凸起块吻合）→ 用固定源 `58_event_wall01` 条（Object4440）裁门洞导出 `SM_LZ_LOGIN_FOREGROUND_STRIP`，作为 `LoginForegroundBand` 挂 `LoginSceneCamera`（相对位置 (2800,1040.7,−11718.2)、缩放 (0.596,0.680,1.0)、门洞 mesh y −1885..−1242）。③ 厂牌底条是原厂商标：原型复刻期按参考（与 D28/D29「现阶段复刻跟原作一样」一致），**发行前必须替换**。 | owner 2027-01-01：「你之前说登录场景无石台沿带。有没可能你没有把石台沿带放对位置，以前我好像在UE编辑器看到是有两条石台沿带的。还有整个界面的最上下两块区域的纹理好像也跟原作不太一样。」→「你就不应该这么问，一直都说按原作复刻」。证据：`Docs/reports/LXJ-777-login-bars-logo-foreground-band.md`（参考实测：顶条周期 90px、厂牌列 424..525/794..1036、前景带顶行 785/断口 567..844/块 936..983、1396..1436；真 Shipping `Saved/Screenshots/LXJ777_packaged_login.png` 复测通过）。 |

## 18. 登录底部前景层（石台沿带 + 花瓣地面）= 参考 01/02/04 静态中值导出的新客户端自定义前景层；glTF 轴映射修正（2027-01-01，LXJ-778）

| # | 决策 | 理由 |
| --- | --- | --- |
| D48 | **修订 D47 ②：登录底部前景层（rows 786..823）不再用 58_event_wall01 条卷放，改为参考 01/02/04 静态中值导出的完整前景条带**：`Tools/prepare_login_foreground.py`（纯 Python）三张客户区对齐 1440×900 → 逐像素中值（去动态花瓣）→ 亮石分类逐列量沿台顶边（门洞列 566..845 从 786）→ 1440×140 RGBA（`T_LoginForegroundRef`，sha256 `5969b1ab…`，rows 824..899 填地面均色）+ 相机局部四边 glTF（深度 800cm，`SM_LZ_LOGIN_FOREGROUND_REF`）；`LoginForegroundBand` 挂 `LoginSceneCamera` 相对 (0,0,0) 恒等旋转 scale 1，masked Unlit MIC `M_LZ_LOGIN_FOREGROUND_REF`（母材质 `M_LZ_103_PROP_UNLIT_MASKED`，BaseTex=新贴图，A 裁剪沿台顶边）；深度 800cm 落在天气花瓣层（235..688cm）之后。**前景条带 = 新客户端自定义、参考像素复刻（原型期按参考，发行前必须替换）**——原版前景层资产在 2026 `Map.pak`（只读 blocked），固定源无此前景层也无此地面（拟合 ≤0.36、无 200cm 周期）。glTF 轴映射：UE glTF 导入 `(x,y,z)→UE(x,z,y)`（`103_arch_colors.json` axes），逆变换 `glTF=(UE_x,UE_z,UE_Y)/100`；`(UE_x,UE_z,−UE_y)` 会左右镜像（首版右角大石板跑到左边，粉色相关 0.277→0.98）。 | owner 2027-01-01：「石台沿带好像还是不对，估计是在摆放相关的逻辑上，是不是忽略了UV或其它地方的处理逻辑，还有地面感觉还是没对，估计是材质/贴图/纹理上的方面。」+「按原作复刻、不要问」。测量：参考 01/02/04 rows 786..823 静态（diff 0.54/0.78）、遮住整个世界（射线求交 103.stm 逐列核对）、仅门洞 566..845 断；沿台竖剖面 亮台面/阴面/地面 三段；参考地面对 floor01/tile_58_00 在 100..6400cm 全尺度拟合粉色相关 ≤0.36、水平自相关无 ~100px 周期（我们地面 0.886）。真 Shipping `LXJ778_packaged_login.png`：rows 786..823 对参考中值 3.12 / 对参考 01 5.16 / 粉色相关 0.928（LXJ-777 旧带 25.40 / 26.80 / 0.057）；整幅灰度相关 0.8251（旧 0.8178）。与 gotcha #172「不要照参考图造几何」的取舍：不改原资产、不冒充固定源几何，归属明确写参考像素复刻 + 原型期 + 发行前替换。证据 `Docs/reports/LXJ-778-login-foreground-ref-strip.md`、gotcha #173。 |
