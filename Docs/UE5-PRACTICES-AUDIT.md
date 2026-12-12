# UE5 用法审计：官方推荐 vs 我们现状（2026-11-27）

> **状态：历史快照（2026-11-27）｜2026-12-12 复核**：第 1 节实测数字（98 网格 / 97 complex-as-simple /
> 1 Nanite）仍可引用；「第三：UI 栈，到 A5 再换」**已作废**——硬规则 0 要求新界面一律 UMG。

> 目的：只找**对本项目有价值但没用上**的东西，不列通用功能清单。
> 方法：读工程配置 + 在运行中的编辑器里实测关卡（MCP `run_python`），不靠印象。
> 结论一句话：**渲染栈用得对，卡在两处"老办法"上 —— 碰撞和 Nanite；动画栈等到对应阶段再换。
> （2026-12-12 更正：**UI 不再等 A5** —— 硬规则 0 已要求新界面一律 UMG。）**

---

## 0. 结论先行

| 结论 | 依据 |
| --- | --- |
| **最该改：碰撞** | 98 个静态网格里 **98 个都是 complex-as-simple、0 个有简单碰撞**；590k 面的城市每次查询都在测三角形 |
| **第二该改：Nanite** | 工程开了 Nanite（`r.Nanite.ProjectEnabled=True`），但**97/98 个网格的 Nanite 是关的** —— 导入代码为了拿到碰撞把它关了 |
| 第三：UI 栈 | 现在是 `AHUD::DrawHUD`（Canvas）；253 个窗口的复刻应该用 UMG + Common UI。**2026-12-12 更正：不再「到 A5 再换」，硬规则 0 已要求新界面一律 UMG**（先例 `LXJCreationWidget` + `UWidgetComponent`） |
| 第四：动画 | C++ 里没有 `PlayAnimMontage`，攻击时序全是代码写死；A3 应该用 Montage + Notify |
| **先别做**：World Partition / GAS / Substrate / MegaLights | 单图 98 个 actor、3 个技能 —— 现在上这些是增加复杂度，不是收益 |

---

## 1. 现状实测（2026-11-27，运行中的编辑器）

| 项 | 数值 | 怎么测的 |
| --- | --- | --- |
| 静态网格 actor | **98** | `get_all_level_actors` 按类计数 |
| LOD0 三角形 | **589,965** | `get_num_triangles(0)` 累加 |
| 每个网格的 LOD 数 | **1** | `get_num_lods()` 全为 1 |
| 唯一材质 | **98** | 组件材质槽去重 |
| 用 complex-as-simple 的网格 | **97 / 98** | `body_setup.collision_trace_flag` |
| **有简单碰撞形状的网格** | **0 / 98** | `get_simple_collision_count()` |
| Nanite 开着的网格 | **1 / 98** | `get_nanite_settings().enabled` |
| 灯光 | 平行光 2（Sun 7.5 带阴影 / RimLight 0.9 无阴影）、天光 1.2、点光 4（600，无阴影） | 读组件属性 |
| 地图存储 | 单个 `.umap`，**无 `__ExternalActors__`** | 目录检查 → 没有 World Partition |
| HUD | `ALXJHUD : AHUD`，`DrawHUD()` | 源码 |
| C++ 指针风格 | `TObjectPtr` 25 处，裸指针 UPROPERTY 0 处 | 源码统计 |
| 自动化测试 | 15 条 | `Tools\RunTests.ps1` |

---

## 2. 我们已经在用的好实践（别动）

| 实践 | 状态 |
| --- | --- |
| Lumen（GI + 反射）+ 虚拟阴影贴图 + TSR + SM6 | ✅ `DefaultEngine.ini`，新项目官方默认栈 |
| Enhanced Input | ✅ `DefaultInput.ini` |
| C++ 用 `TObjectPtr`，UPROPERTY 指针不裸奔 | ✅ 25 处 |
| 自动化测试（15 条） | ✅ `RunTests.ps1` |
| 数据驱动关卡生成（Python 幂等重建） | ✅ `build_level.py` + `build_moxiang_map.py` |
| **MCP Toolset 扩展编辑器** | ✅ `Content/Python/lingxujie_tools` —— 这是 Epic 自己给 AI/自动化留的官方扩展点 |

---

## 3. 值得补的（按价值排序）

### 3.1 碰撞：98/98 是 complex-as-simple，没有一个简单碰撞【最该改】

**现状**：所有城市网格、地形都是 `CTF_USE_COMPLEX_AS_SIMPLE`，而 `get_simple_collision_count()` 全是 0 —— 也就是说 complex 是唯一可用的碰撞。角色每走一步、每个射线检测，都在和 590k 个三角形求交。

**为什么是无意的**：OBJ 里本来就没有碰撞，导入代码为了让角色站得住，直接把 complex-as-simple 打开（`build_moxiang_map.place()`）。这是能跑通的最短路径，不是设计选择。

**官方口径**：简单碰撞（凸包/盒子/胶囊）是给世界几何用的；complex-as-simple 是"没有别的办法时"的兜底，代价是查询成本高。Nanite 网格更是**只支持简单碰撞**。

**怎么做（API 实测存在）**：
```
StaticMeshEditorSubsystem.get_simple_collision_count
StaticMeshEditorSubsystem.set_convex_decomposition_collisions
StaticMeshEditorSubsystem.bulk_set_convex_decomposition_collisions
```
- 地形：保留 complex-as-simple（1 个网格，角色只走地面）
- 城市：按材质组生成凸包；门洞是独立网格，凸包不会把门封死
- 门/墙这类可穿行的，保留 complex

**风险**：凸包会把凹形填平（比如屋檐下），要靠截图 + 走位验证；这一步必须"改一类、看一遍"。

### 3.2 Nanite：工程开了，网格全关【依赖 3.1】

**现状**：`r.Nanite.ProjectEnabled=True`，但 97/98 个网格 Nanite 关闭。原因写在导入代码里：**Nanite 网格不提供复杂碰撞**，角色会掉下去，所以必须关。

**为什么值得开**：590k 面正好是 Nanite 的甜区；开了以后不用再管 LOD（现在全是 1 级 LOD），远景/近景都按屏幕像素开销。

**顺序**：先有简单碰撞（3.1），再开 Nanite；反过来做会掉地。

### 3.3 UI：Canvas → UMG + Common UI【A5 再做】

**现状**：`ALXJHUD : AHUD` + `DrawHUD()`，手绘血条/技能栏。

**为什么该换**：复刻目标是 **253 个窗口脚本**；Canvas 画不了可交互窗口（背包、对话、商店），也没有 Common UI 的层级栈/输入路由。官方给多窗口 UI 的答案就是 UMG + Common UI，数据绑定用 MVVM。

**现在不换的理由**：A5 之前没有窗口需求，Canvas 够用；先换会增加每轮重建的心智负担。

### 3.4 动画：Montage + Notify【A3 再做】

**现状**：C++ 里没有 `PlayAnimMontage` / `AnimInstance`，攻击时序写在代码里。

**官方做法**：攻击用 Anim Montage，命中窗口用 Anim Notify —— 美术改动作不用改代码，时序跟动作对齐。这条在 A3 做战斗时顺手就做了，不算额外成本。

### 3.5 资源加载：Asset Manager【多图/商店时再做】

**现状**：所有资产都是关卡硬引用；`DirectoriesToAlwaysCook` 只写了 `/Game/Materials`。

**风险点**：一旦按路径软加载（切图、UI 图标、怪物表），没注册 Primary Asset 的资产**打包后会丢**，而且编辑器里看不出来。等做第二张图时再补，但要记住这个坑。

---

## 4. 明确不做（附理由）

| 功能 | 为什么不做 |
| --- | --- |
| World Partition / OFPA | 单图 98 个 actor，开了只增加复杂度；75 张图时再评估 |
| GAS | 现在 3 个技能、单机切片；等 A3 技能表接进来时再评估 |
| Substrate / MegaLights / Virtual Texture | 没有对应需求（材质简单、光源 7 个、贴图几百像素） |
| 自动 LOD 生成 | 3.2 开 Nanite 后不需要 |
| RayTracingMode=Full | 配置里开着，但 `r.Lumen.HardwareRayTracing=False`；⚠️ 未验证是否有多余开销，先记着 |

---

## 5. 下一步：先测再改

三条建议（碰撞/Nanite/UI）里，前两条是**性能动机**，而我们**没有基线数字**。按规矩不能凭感觉改：

1. PIE 起来，截图 `stat unit` / `stat physics` / `stat scenerendering` / `stat gpu`；
2. 数字写进 `Docs/PERF-BASELINE.md`（含机位、分辨率、是否编辑器内）；
3. 只有碰撞或 GPU 真成为瓶颈，才动 3.1 / 3.2。

**验证命令（未执行，⚠️ 未验证）**：
```
MCP StartPIE → 截图 → 读 Saved/Logs/LingXuJie.log
```
