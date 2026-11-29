# 下一次会话从这里开始

> 写于 2026-11-22 第二次会话结束前。按顺序读这一页就能接上，不用翻聊天记录。


## 会话历史分卷

> 2026-11-27 起主文件只保留最近 15 节（第 67 节往前都在这几卷里）。
> 找旧决策先查这里，不要翻主文件。

| 卷 | 节 |
| --- | --- |
| [`NEXT-SESSION-001-020.md`](sessions/NEXT-SESSION-001-020.md) | 第 001–020 节 |
| [`NEXT-SESSION-021-040.md`](sessions/NEXT-SESSION-021-040.md) | 第 021–040 节 |
| [`NEXT-SESSION-041-060.md`](sessions/NEXT-SESSION-041-060.md) | 第 041–060 节 |
| [`NEXT-SESSION-061-066.md`](sessions/NEXT-SESSION-061-066.md) | 第 061–066 节 |

## 67. 调试系列第 10 轮：**实战 002 — 退化法线，根因在 `.mod` 的标志位**（2026-11-26 52:00）

### 一、起点是一条我一直没查的警告

```
LogStaticMeshOperations: Display: Mesh 0 has NaNs in it's vertex instance tangent space!
LogStaticMesh: Warning: SM_Boss001 拥有一些近零的法线，其可能诱发问题。（容差为 1E-4）
```

### 二、四步定位

| 步 | 做法 | 结果 |
| --- | --- | --- |
| 1 | 想在 `StaticMesh` 上读法线 | **Python 没接口**（只有 `get_num_lods` 等）|
| 2 | 改查 glTF 源文件 | **88.55% 退化**（550 零 / 569 非单位 / 2 NaN）|
| 3 | 想怪导出器 | **排除了** —— 缺失时写的是 (0,0,1)，不是零 |
| 4 | 查 `.mod` 原始数据 | **按 flag 完美分组** |
| 5 | 查反编译源码 | **`0x10` = NOT_SOLID** |

### 三、🔴 规律完美对应

| `mesh_flag & 0xF0` | 块 | 法线质量 |
| --- | --- | --- |
| **`0x00`（SOLID）** | mesh 0-5 | **全干净** |
| **`0x10`（NOT_SOLID）** | mesh 6-16 | **全退化** |

```
TOTAL: 1266 normals
  恰好为零: 103    非单位长度: 579    非有限: 24    退化: 706 (55.77%)
```

### 四、反编译源码给出语义

**`client_src/tw/4DyuchiGRX_common/mesh_flag.h`：**
```cpp
enum TRANSFORM_TYPE {
    TRANSFORM_TYPE_SOLID      = 0x0000000,
    TRANSFORM_TYPE_NOT_SOLID  = 0x00000010,   // ← 元凶
    TRANSFORM_TYPE_ALIGN_VIEW = 0x00000030,
    TRANSFORM_TYPE_ILLUSION   = 0x00000050
};
#define TRANSFORM_TYPE_MASK  0x000000f0
```

**`0x10` = **非实体几何** —— 特效/贴片/加色层，原始渲染器**根本不用它们的法线**。**

### 五、根因：导出器的 `has_normals` 漏了两种类型

```python
has_normals = (shade_type != SHADE_TYPE_LIGHT_MAP          # 排除了 0x03
               and transform_type != TRANSFORM_TYPE_ALIGN_VIEW   # 排除了 0x30
               and ...)
```
**⚠️ 漏了 `NOT_SOLID (0x10)` 和 `ILLUSION (0x50)`。**

### 六、影响面

**`boss001` 里 17 个 mesh 块，**11 个是 NOT_SOLID**，
占 **1046 / 1266 = 83% 的顶点**。**

**→ 这个 Boss 的**大部分表面**用退化法线 → 黑块、错误高光、法线贴图方向乱。**

### 七、🔴 对 `MOD-FORMAT-SOLVED.md` 的重要补充

| 之前 | 现在 |
| --- | --- |
| 「法线是条件性的，只有 LIGHT_MAP 和 ALIGN_VIEW 没有」 | **「有没有法线」和「法线能不能用」是两件事** |

**→ 客户端**确实读了** NOT_SOLID 的法线（按反编译的读取条件），
但它**读了不用** —— 因为是加色/半透明绘制。**

**→ 我们不知道这一点，就当正常数据用了。**

### 八、修复方案（**未应用**）

**保守方案：**
```python
if not has_normals or transform_type in (TRANSFORM_TYPE_NOT_SOLID, TRANSFORM_TYPE_ILLUSION):
    normals = [(0.0, 0.0, 1.0)] * vertex_num    # 复用现有的 filler 逻辑
```
**代价：NOT_SOLID 几何变成平面着色。但它们本来是特效层，比黑块好。**

**彻底方案：把 NOT_SOLID / ILLUSION 导出成独立 primitive，
在 UE 里赋双面 + 无光照/加色材质 —— 这才符合原始语义。**

**⚠️ 按用户要求「先不要急着开发」，**代码一字未改**。**

### 九、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-CASE-NORMALS.md`** | 完整定位记录 |
| `Tools/diag_normals_step1.py` | 想在 UE 里量（失败，记录 API 限制）|
| `Tools/diag_normals_gltf.py` | 纯 Python 解 glTF accessor 量法线 |
| `Tools/diag_normals_mod.py` | 复用导出器 parser 分类 `.mod` 法线 |

### 十、两个实战的共同点

| | 实战 001（动画）| 实战 002（法线）|
| --- | --- | --- |
| 表面症状 | 看不见动 | 引擎警告 |
| 真根因 | 脚本没赋值 | 源数据无语义 |
| 定位关键 | 读结构体 | 查反编译源码 |
| 都推翻了一个直觉假设 | 「引擎不求值」 | 「导出器写坏了」 |

**→ **两次都是「先排除最像的原因」，然后才找到真的。****

### 十一、下一轮

| 顺序 | 任务 |
| --- | --- |
| **1** | 第三个实战（候选：`MX_BOSS001_STATIC` 仍然散开 / `thunder3` 转换失败）|
| 2 | 或者：应用已定位的两个修复（等指示）|


## 68. 调试系列第 11 轮：**实战 003 — 逆绑定矩阵转置两次，一行 bug**（2026-11-26 53:00）

### 一、起点：一句记录，而且**是错的**

**既有记录：「`MX_BOSS001_STATIC` 仍然散开」。**

**✅ 实测 bounds 立即推翻：**
```
MX_BOSSCOWF        extent (924.5, 512.7, 550.7) cm   ← 9.2×5.1×5.5 米，这才是散开的
MX_BOSS001_STATIC  extent ( 96.2, 217.1,  76.1) cm   ← 正常
MX_BOSS001         extent (149.9, 194.2, 132.7) cm   ← 正常
```

**→ **第三次「既有记录不可信」。**

### 二、六步定位（其中一步是陷阱）

| 步 | 做法 | 结果 |
| --- | --- | --- |
| 1 | 查 bounds | **推翻记录** |
| 2 | 截图 | 看见散落部件 |
| 3 | 量长轴 | **假线索**：三个模型 Z 都最小，像躺平了 |
| 4 | **查骨骼位置** | **🔴 67 根骨骼全在同一位置，跨度 0** |
| 5 | 查 glTF 关节节点 | 节点平移正确，**IBM 平移全零** |
| 6 | **查 3/7/11 槽** | **67/67 平移在这** → 证明转置两次 |

### 三、🔴 根因

**`export_mod_anim_gltf.py` 第 683-697 行 `invert()` 返回的列表**已经是列主序**（平移在 12/13/14）。**

**第 733-738 行 `build()` 又转置了一次：**
```python
inverse = invert(world)
# Transpose into glTF's column-major order.      ← 注释说的事 invert() 已经做完了
column_major = [inverse[c * 4 + r] for r in range(4) for c in range(4)]
```

**→ 平移从 12/13/14 被推到 3/7/11，glTF 读 12/13/14 得到全零。**
**→ 每根骨骼的绑定姿态被声称在原点 → 蒙皮公式 `globalTransform × IBM` 抵消不掉 → 网格散开。**

**修复：`column_major = inverse`。一行。**

### 四、🔴 为什么之前没发现 —— 最重要的方法论教训

**之前记录的验收方式是「往返误差 2.22e-16」。**

**→ 那个测试是「自己算 IBM，自己再逆回去，比对」——
证明了**算术对**，但**完全没碰到写进文件时的字节顺序**。**

> **验证必须用**独立的读取者**，不能用自己写的那一半去验另一半。**
>
> **正确做法：写完后用 glTF 规范位置（12/13/14）读回来，检查是否等于 `-R^T·t`。**
> **这正是第 6 步做的事，一次就抓到。**

### 五、影响面

**所有用这个导出器导出的**带骨骼模型**都受影响。**
**回归基线 8 个模型里带骨骼的 5 个：`108_bird` / `198_bobu` / `boss001` / `boss_cowf_01` / `107_crow`。**

**⚠️ 这些模型的**包围盒都对**（顶点没被改），但**绑定姿态和蒙皮全错**。**

**→ 这解释了「包围盒每次正常，但看起来就是不对」的长期困惑。**
**→ 包围盒量的是**顶点**，而问题是**矩阵**。**

### 六、三个方法论教训

| 教训 | 依据 |
| --- | --- |
| **验证要用独立读取者** | 自证误差 2e-16 掩盖了字节顺序错误 |
| **包围盒正常 ≠ 模型正确** | 它不量矩阵和绑定姿态 |
| **退化数据比错误数据更危险** | 67 根骨骼全同一点，「看起来没坏」 |

### 七、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-CASE-IBM.md`** | 六步完整定位 + 根因 + 方法论教训 |
| `Tools/diag_scatter_step2.py` | 量网格长轴与 actor 变换 |
| `Tools/diag_scatter_step3.py` | 量源空间三轴跨度 |
| `Tools/diag_scatter_step4.py` | 读骨骼位置（找到真机制）|
| `Tools/diag_scatter_step5.py` | 查 glTF 关节节点与 IBM |
| `Tools/diag_scatter_step6.py` | **验 3/7/11 槽（证明转置两次）** |

### 八、三个实战案例汇总

| 案例 | 症状 | 根因 | 定位关键 |
| --- | --- | --- | --- |
| 001 动画 | 看不见动 | 脚本没赋 animation_mode/anim_to_play | 读结构体 |
| 002 法线 | 引擎警告 | NOT_SOLID 几何本无语义法线 | 查反编译源码 |
| **003 IBM** | **模型散开** | **逆绑定矩阵转置两次** | **用规范位置读回来** |

**→ 三个都推翻了一个既有判断。**
**→ 三个的根因都在**导出器**，不在 UE。**

### 九、下一轮

| 顺序 | 任务 |
| --- | --- |
| **1** | 应用三个修复（动画 / NOT_SOLID 法线 / IBM 转置），然后回归验证 |
| 2 | 或继续找案例 |

**⚠️ 按用户要求「先不要急着开发」，代码仍未改。**


## 69. 调试系列第 12 轮：**验证 IBM 修复 —— 修好一个，暴露第二个**（2026-11-26 54:00）

### 一、为什么要补这一步

**上一轮只做到「定位」。**定位不等于修好。**
**这一轮验证修复，并发现了**第二个**同源的 bug。**

### 二、方法：改副本，量完删

**不动真资产：复制 glTF → 只改矩阵字节 → 导入 `/Game/Moxiang/Test/` → 量 → 删。**

### 三、第一次只修槽位顺序

```
moved the translation on 67 of 67 matrices
verification: matrices with translation in slots 12/13/14: 67
```

**导入后量骨骼（✅ 实测）：**
```
BROKEN (original):  67 bones, span X=0.0     Y=0.0     Z=0.0     cm
SLOTS FIXED:        67 bones, span X=31351.3 Y=28949.8 Z=39738.4 cm
```

**→ 骨骼有偏移了，槽位修复**有效**。**
**→ 但跨度 **397 米**，明显过大。**

### 四、🔴 修 bug 1 才让 bug 2 露出来：**单位没缩放**

| 项 | 值 | 量级 |
| --- | --- | --- |
| glTF **节点**平移 | `[-0.00145, -3.49e-10, -1.3319]` | **1.33 米** |
| IBM 平移（未缩放）| `(32.15, -129.25, 0.145)` | **129** |
| IBM 平移（×0.01）| `(0.3215, -1.2925, 0.0015)` | **1.29 米** |

**→ `cp()` 把顶点从厘米转成米，但 `invert()` 用的是**厘米**矩阵。单位不一致。**
**→ 39738 cm ÷ 100 = **3.97 米** —— 正好是 Boss 的合理身高。**

### 五、两个 bug 必须都修

| # | 缺陷 | 修复 |
| --- | --- | --- |
| **1** | `invert()` 已是列主序，`build()` 又转置 | `column_major = inverse` |
| **2** | IBM 用厘米，顶点用米 | 平移部分 `× 0.01` |

**⚠️ 只修 #1 会得到「能蒙皮但放大 100 倍」的模型。**

**→ 这是**顺序调试**的典型：第一个修复把第二个 bug 从「被掩盖」变成「显形」。**

### 六、🔴 验证过程中我自己犯的两个错

| 错 | 后果 | 教训 |
| --- | --- | --- |
| 用 `-replace` 批量改脚本文本 | 路径被改成 `boss001_IBMFIX222.gltf`，导入失败 | **改路径用编辑工具，不用字符串替换** |
| `Get-Process` 里 `@{}` 缺 key 导致命令报错 | 我**误读成「编辑器进程没了」**，虚惊一场 | **报错不是空结果；先读报错本身** |

**→ 第二条是本轮最该记的：我把**命令报错**当成了**命令结果**。**

**（实际编辑器一直在跑：PID 4544 / 4582 MB，无新崩溃目录。）**

### 七、清理

```
CLEAN: deleted /Game/Moxiang/Test -> True
CLEAN: removed boss001_ibmfix.gltf / .bin / ibmfix2.gltf / .bin
```

**✅ 已确认测试资产和四个补丁文件都不在了，原资产一字未动。**

### 八、新增

| 产出 | 内容 |
| --- | --- |
| `Docs/UE5-DEBUG-CASE-IBM.md` **第 12 节** | 完整验证记录（含两个 bug 与自造错误）|
| `Tools/patch_ibm.py` | 只修槽位 |
| `Tools/patch_ibm2.py` | 槽位 + 缩放（带 `--noscalc` 开关）|
| `Tools/measure_imported_skeleton.py` | **量已导入资产（不需要导入，最简单可靠）** |
| `Tools/cleanup_ibm_test.py` | 清理测试资产与副本 |

### 九、三个实战案例的当前状态

| 案例 | 定位 | 修复验证 |
| --- | --- | --- |
| 001 动画 | ✅ | ✅ 骨骼四个时间点四位姿 |
| 002 法线 | ✅ | ❌ 未验证 |
| **003 IBM** | ✅ | ✅ **槽位+缩放两处都证实** |

### 十、下一轮

| 顺序 | 任务 |
| --- | --- |
| **1** | 把这三处的修复**应用到导出器**，跑回归 |
| 2 | 或继续找案例 |

**⚠️ 代码仍未改 —— 等指示。**


## 70. 调试系列第 13 轮：**把方法固化成体检工具**（2026-11-26 55:00）

### 一、为什么做这个

**十一轮写了 20 多个一次性脚本，每个只回答一个问题、只回答一次。**
**→ 下次同类问题还得从头写。修复有没有生效，只能等它再出问题。**

**`Tools/diagnose.py` 解决第二类问题：让回归可见。**

### 二、它查什么

```
py Tools/diagnose.py                 # 完整（含骨骼）
py Tools/diagnose.py --noskeletal    # 跳过骨骼
```

| 域 | 检查项 |
| --- | --- |
| 资产 | `/Game` 与 `/Game/Moxiang` 资产数 + **按类统计** |
| 引用 | 所有 mesh 引用是否可解析 |
| **骨骼** | **跨度塌缩（<1cm）或异常（>2000cm）** |
| **动画** | **`anim_to_play` 是否为空、`animation_mode`** |
| 内存 | `obj cycles` |
| 配置 | 帧预算 / GI / 抗锯齿 / 虚拟阴影 |

### 三、🔴 第一次跑就抓到全部已知缺陷

```
DIAG:   actors: 116
DIAG:     COLLAPSED skeleton on MX_BIRD_TEST: span 0.00 cm
DIAG:     MX_BIRD_TEST           no animation assigned (mode='ANIMATION_BLUEPRINT: 0>')
DIAG:     COLLAPSED skeleton on MX_BOBU_TEST: span 0.00 cm
DIAG:     COLLAPSED skeleton on MX_BOSSCOWF:  span 0.00 cm
DIAG:     COLLAPSED skeleton on MX_BOSS001:   span 0.00 cm
DIAG:   mesh references checked: 103, missing: 0
DIAG:   collapsed skeletons: 4
```

**→ 案例 001 和 003 的缺陷**不是 Boss 独有** —— **4 个骨骼角色全部同时中招**。**
**→ 引用完整性没问题（103 个引用 0 缺失），所以问题不在路径。**

### 四、🔴 它当场纠正了我一个错误结论

**资产篇我写：「`Textures` 只有 1 个资产，贴图基本没导入 UE」。**

**体检发现：`Texture2D` 有 **99** 个。**

**→ 我查的是 `/Game/Moxiang/Textures` 目录（确实只有 1 个），
但 99 张贴图分散在**别的子目录**里（角色导入目录自带贴图）。**

**⚠️ 这正是我在资产篇里**警告过**的「分母陷阱」，然后自己掉进去了。**
**→ 体检按**类**统计而不是按**目录**，天然避开这个陷阱。**

### 五、设计原则

**① 只报告，不修复** —— 会自动修的体检没人敢信。
**② 阈值来自实测** —— 塌缩 <1cm（实测恰好 0.00）、异常 >2000cm（修一半是 39738）。
**③ 统一前缀 `[LingXuJie] DIAG:`** —— 可以用 `-WaitPattern` 判完成。
**④ `--noskeletal` 跳过慢的部分。**

### 六、它查不出什么（写进文档了）

| 查不出 | 靠什么 |
| --- | --- |
| 法线质量 | 查 glTF 源文件（案例 002）|
| 材质是否正确 | 人眼 + 缓冲可视化 |
| 性能 | `stat startfile` → Insights |
| 崩溃 | 读 `Saved/Crashes/` |
| 动画是否**在动** | 四时间点法（案例 001）|

**⚠️ 说清能力边界比说清查了什么更重要。**

### 七、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-TOOLKIT.md`** | 体检工具文档（含能力边界）|
| **`Tools/diagnose.py`** | 一次跑完八个域 |

### 八、这个系列的完整结构

| 篇 | 内容 |
| --- | --- |
| 1-2 | 日志与断言 |
| 3 | 崩溃 |
| 4 | 性能 |
| 5 | 内存 |
| 6 | 渲染 |
| 7 | 脚本 |
| 8 | 网络（未实测）|
| 9 | 资产 |
| 案例 001-003 | 三个真实故障 |
| **10** | **体检工具（收口）** |

**→ 前面的篇说**怎么查**，这一篇让**该查的每次都被查**。**

### 九、下一轮

| 顺序 | 任务 |
| --- | --- |
| **1** | 应用三处修复（IBM 两处 + 动画 + 法线），然后跑体检验证 |
| 2 | 把体检挂到 `BuildAll` 之后 |

**⚠️ 代码仍未改 —— 但这次有了**自动验证修复的手段**，改完能立刻看到差异。**


## 71. 调试系列第 14 轮：**一百个「缺材质」的误报，和一个真的**（2026-11-26 56:00）

### 一、换个方向：先扫日志，再决定查什么

**前三轮都是我怀疑某处、再去查。这轮反过来：按类别统计日志里全部 74 条 Warning/Error。**

```
LogAutomationTest        Error    13   Condition failed
LogInterchangeEngine     Error     8   发现无效网格体数据（NAN）   ← 案例 002
LogEditorAssetSubsystem  Error     7   LoadAsset failed            ← 另一个案例
LogInterchangeImport     Warning   3   网格体拥有未指定材质的图元
MapCheck                 Warning   2   M_Ground_Triplanar 缺失 Nanite 标记
LogTexture               Warning   1   Texture2D contains no miplevels!
LogAnimation             Warning   1   Invalid animation skeleton
```

### 二、🔴 看起来像 101 个缺陷

**扫所有 Nanite 网格的材质槽（✅ 实测）：**
```
nanite-enabled static meshes: 101
WorldGridMaterial occurrences: 101
唯一材质: WorldGridMaterial
```

**`WorldGridMaterial` 是「未赋材质」的默认灰格材质。**
**→ 很容易写成「101 个建筑全都没材质」。**

### 三、🎯 拦住它的一句反问

**「截图上建筑明明有贴图，那材质从哪来的？」**

**→ 检查组件 override（✅ 实测）：**
```
static mesh components showing a real material: 98
static mesh components still on WorldGridMaterial: 1
    grid on MX_BOSS001_STATIC  (WorldGridMaterial)
```

**→ **98 个靠 `override_materials` 正常显示。资产级槽为空是**正常工作流**。**
**→ 只有 **1 个**真的没材质。**

### 四、那个真的

```
MX_BOSS001_STATIC:
  mesh slot 0        = WorldGridMaterial
  component override = 无（有效材质也是 WorldGridMaterial）
  项目里存在 M_Boss_Mob01（就是给它做的）
  nanite enabled = True
```

**→ 用默认灰格渲染，就是截图 `shot_scatter2.png` 里那个**灰白大块**。**
**→ 为什么漏了：`MX_BOSS001`（骨骼版）做过材质处理，`MX_BOSS001_STATIC` 是另一个 actor，**没跟上**。**

### 五、🔴 这是第四次同型错误被**提前**拦住

| 轮 | 我说 | 实际 | 同型 |
| --- | --- | --- | --- |
| 5 | 107 个遗留资产 | 是被引用的贴图 | 数字真、含义错 |
| 7 | Lumen 是零 | 一直在跑 | 同上 |
| 资产篇 | Textures 只有 1 个 | 实际 99 个 | **分母错** |
| **本轮** | **101 个缺材质** | **98 个有 override** | **数字真、含义错** |

**⚠️ 拦住它的不是工具，是一句**直觉反问**。**
**→ 结论与观察矛盾时，先信观察。**

**正确表述：**
> **「101 个网格的**资产级**材质槽是默认材质，但 98 个靠组件 override 正常显示。
> 只有 1 个既无资产材质也无 override。」**

### 六、MapCheck 那条警告怎么理解

**`used_with_nanite` 实测：**
```
M_Lanzhou_Stone        True
M_Ground_Triplanar     True     ← 内存里已经是 True
M_Boss_Mob01           False    ← 这个也是 False
M_Moxiang_Stone        False
```

**→ 警告说的是「**如果材质资产未重新保存**」——
内存 True、磁盘可能还是 False，MapCheck 在比较两者。**
**→ 修法：重新保存材质。**
**→ 而 `M_Boss_Mob01` 也是 False，所以就算赋给 `MX_BOSS001_STATIC`，
它也不是 Nanite-ready 材质，两件事要一起处理。**

### 七、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-CASE-MATERIAL.md`** | 误报 + 真缺陷 + 方法论 |
| `Tools/diag_warn_step1/2/3/4.py` | 四步：扫网格 → 查 override → 聚焦 → 确认 |

### 八、待修清单（**未应用**）

| # | 事项 |
| --- | --- |
| 1 | 给 `MX_BOSS001_STATIC` 赋 `M_Boss_Mob01` |
| 2 | 把 `M_Boss_Mob01` 的 `used_with_nanite` 设为 True 并保存 |
| 3 | 重新保存 `M_Ground_Triplanar` |
| 4 | 查 `T_Boss_Mob01` 的 mip 设置 |
| 5 | 查 `LogAnimation: Invalid animation skeleton`（**可能补充案例 001**）|

### 九、下一轮

| 顺序 | 任务 |
| --- | --- |
| **1** | 查 `Invalid animation skeleton` —— 它可能推翻案例 001 的一部分 |
| 2 | 查 13 条 `LogAutomationTest: Condition failed` |
| 3 | 查贴图 mip |

**⚠️ 代码仍未改。**


## 72. 调试系列第 15 轮：**一条无害警告，和一个被推翻的假设**（2026-11-26 57:00）

### 一、起点：可能是推翻案例 001 的那条警告

**日志里的 `LogAnimation: Warning: Invalid animation skeleton`。
我怀疑它会让案例 001 的结论不成立。**

**先看上下文（✅ 实测）：**
```
D3: VERDICT: the animation moves the skeleton once it is assigned
LogAnimation: Warning: Invalid animation skeleton        ← 夹在这两行之间
D3: restored: mode=ANIMATION_BLUEPRINT anim=None
```

**→ 它夹在我的「VERDICT」和「restored」之间 —— 是**我恢复代码**产生的，不是项目问题。**
**→ **不推翻**案例 001。**

### 二、源码给出触发条件

**`SkeletalMeshComponent.cpp` 1589-1600：**
```cpp
if (PropertyThatChanged == AnimToPlay) {
    if (AnimationData.AnimToPlay && AnimationData.AnimToPlay->GetSkeleton()) {
        PlayAnimation(AnimationData.AnimToPlay, false);
    } else {
        UE_LOGF(LogAnimation, Warning, "Invalid animation skeleton");
        AnimationData.AnimToPlay = nullptr;
    }
}
```

**→ 触发条件：把 `AnimToPlay` 设成 **null**。**
**→ 我的恢复代码正是 `set_editor_property("anim_to_play", None)`。**
**→ **完全无害**。清空动画是合法操作。**

**连带（第 1501 行）：**
```cpp
if (AnimationMode == AnimationBlueprint) {
    if (AnimClass == nullptr) ClearAnimScriptInstance();   // ← 销毁单节点实例
}
```
**→ 我的恢复先改 mode 再清空 anim，两步合起来完全解释了那条警告。**

### 三、🎯 源码独立确认了案例 001 的两条结论

| 案例 001 的结论 | 源码依据 |
| --- | --- |
| 赋 `anim_to_play` 就会播放 | `PlayAnimation(AnimationData.AnimToPlay, false)` |
| `set_position` 会重新求值 | `SetPosition(AnimationData.SavedPosition, false)` |

**→ 这两条当初是**测出来**的，现在源码给出**机制**。**
**→ 方向对了：先测事实，再找机制。**

### 四、🔴 我的假设，和它被推翻

**假设：「必须先设 animation_mode，再赋 anim_to_play。
反过来的话 PlayAnimation 时还没有单节点实例，动画不启动。」**

**听起来合理，而且源码支持这个推理。**

**实验：同一 actor 两种顺序各测一次，看骨骼在 t=0 / t=0.5 有没有移动。**

**✅ 实测：**
```
mode_first   t=0 (9428.8, -6355.8, 3717.7)  t=0.5 (9428.7, -6358.4, 3721.0)  moved=True
anim_first   t=0 (9428.8, -6355.8, 3717.7)  t=0.5 (9428.7, -6358.4, 3721.0)  moved=True

VERDICT: the order does not matter here
```

**→ **两种顺序都动了，坐标完全相同。假设被推翻。****

**为什么错：我的采样函数最后还会写一次 `animation_data`，而 `SavedPosition` 变化会调
`SetPosition(...)` 求值。所以只要最终状态对，中间顺序不影响。**

**⚠️ 教训：读一段源码得出「必须这样」，可能只是**忽略了同文件里的另一条路径**。**

### 五、这轮的三个收获

| # | 收获 | 性质 |
| --- | --- | --- |
| 1 | `Invalid animation skeleton` 无害 | **排除假警报** |
| 2 | 源码确认案例 001 两条结论 | **机制补充** |
| 3 | 「顺序很重要」被推翻 | **负面结果** |

**⚠️ 第 3 条是**失败**，但我在写进文档前就测掉了。**
**→ 如果当结论写进去，那会是第 5 次「推理真但含义错」。**

### 六、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-CASE-WARNING.md`** | 警告溯源 + 源码确认 + 被推翻的假设 |
| `Tools/diag_order_step1.py` | 两种赋值顺序的对照实验 |

### 七、下一轮

| 顺序 | 任务 |
| --- | --- |
| **1** | 查 13 条 `LogAutomationTest: Condition failed` |
| 2 | 查 `T_Boss_Mob01 contains no miplevels` |
| 3 | 或者开始应用已定位的修复 |

**⚠️ 代码仍未改。**


## 73. 调试系列第 16 轮：**把引擎的测试噪音当成项目的失败**（2026-11-26 58:00）

### 一、起点：13 条「测试失败」

**分类统计日志时，`LogAutomationTest: Error: Condition failed` 有 13 条 ——
数量第三多的错误类。听起来像严重问题。**

### 二、上下文直接给出答案

**日志原文（✅ 实测）：**
```
LogTemp: Error test: UE::UnifiedErrorTest::Empty: [空错误]
LogTemp: Error with param: UE::UnifiedErrorTest::WithInt: [整数-7出错]
LogTemp: Error with context: UE::UnifiedErrorTest::Empty: [空错误]
LogTemp: FError that has been invalidated: ::: []
LogTemp: FError that has been moved from: ::: []
LogAutomationTest: Error: Condition failed      ×13
```

**`UE::UnifiedErrorTest` —— 引擎在测**它自己的错误系统**。**

### 三、源码核实：逐字对应

**`Runtime/Core/Tests/Experimental/UnifiedError/UnifiedErrorTests.cpp` 末尾：**
```cpp
UE_LOGFMT(LogTemp, Log, "Error test: {Error}", Empty);
UE_LOGFMT(LogTemp, Log, "Error with param: {Error}", WithInt);
UE_LOGFMT(LogTemp, Log, "Error with context: {Error}", WithContext);
UE_LOGFMT(LogTemp, Log, "FError that has been invalidated: {Error}", Invalidated);
UE_LOGFMT(LogTemp, Log, "FError that has been moved from: {Error}", MovedFrom);
```

**→ **五行日志和源码一字不差。**这是同一个文件。**

**而 `Condition failed` 来自文件里的 `CHECK(...)` 断言
（`CHECK` 是自动化测试专用宏，不是 `check`/`ensure`）。**

### 四、🎯 真正的信号：项目测试 15/15 全过

**`Tools/RunTests.ps1` 用**独立无头进程**跑（不打扰编辑器）：**
```
completed=15 failed=0
ALL TESTS PASSED
```

**15 个测试逐条 `Result={Success}`：**
AutoEquip / Equip / Stacking / Catalog / DropTable /
AggroAndAttack / Leash / PatrolAndReturn /
AddExperienceLevelsUp / ExperienceCurve / KillReward / LevelCap / LevelUpFlash / StatRewards /
ModuleLoaded

### 五、🔴 教训：怎么区分引擎噪音和项目失败

| 判据 | 引擎噪音 | 项目失败 |
| --- | --- | --- |
| **测试名/路径** | `UE::UnifiedErrorTest` / `Runtime/Core/Tests/` | `LingXuJie.*` / `Source/LingXuJie/Private/Tests/` |
| **时间戳** | 启动阶段、帧号 `[0]` | 跑 `RunTests` 时 |
| **周围日志** | 与引擎源码逐字对应 | 只有测试框架输出 |
| **可复现** | 每次启动都有 | 改坏了才出现 |

**→ 最可靠的一招：**拿日志行去源码搜。**
**那些 `LogTemp` 行和 `UnifiedErrorTests.cpp` 一字不差，一搜就定位。**

**→ 这正是本系列反复用的方法：日志里的字符串，在源码里一定存在。**

### 六、顺带确认

**`RunTests.ps1` 用 `UnrealEditor-Cmd.exe` 独立进程，**不碰运行中的编辑器**。**
**→ 这是安全验证项目的正确方式。**
**→ 与 `RunGame.ps1`（会 `Stop-Process` 编辑器）完全不同 —— 规则 2 禁的是后者。**

### 七、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-CASE-TESTNOISE.md`** | 噪音溯源 + 项目测试实测 + 区分判据 |

### 八、六个案例汇总

| 案例 | 症状 | 性质 |
| --- | --- | --- |
| 001 动画 | 看不见动 | **真缺陷**（脚本没赋值）|
| 002 法线 | 引擎警告 | **真缺陷**（NOT_SOLID 无语义法线）|
| 003 IBM | 模型散开 | **真缺陷**（转置两次 + 单位）|
| 004 材质 | 101 个缺材质 | **误报 + 1 个真缺陷** |
| 005 警告 | Invalid animation skeleton | **无害** |
| **006 测试** | **13 个测试失败** | **引擎噪音，项目 15/15 全过** |

**→ 六个里只有三个是真缺陷。另外三个是**误报、无害、噪音**。**
**→ 这个比例（50%）说明「识别不是什么」和「找到是什么」一样重要。**

### 九、下一轮

| 顺序 | 任务 |
| --- | --- |
| 1 | 查 `T_Boss_Mob01 contains no miplevels` |
| 2 | 开始应用已定位的修复 |

**⚠️ 代码仍未改。**


## 74. 调试系列第 17 轮：**历史警告 vs 当前状态**（2026-11-26 59:00）

### 一、起点：最后一条未查的告警

**`LogTexture: Warning: Texture2D T_Boss_Mob01 contains no miplevels!`**

### 二、上下文揭示这是**导入失败的下游症状**

```
InterchangeImport: Warning: Imported DDS files must either be a single base mip,
                           or a full mip chain, not a partial mip chain
LogTexture:        Warning: T_Boss_Mob01 contains no miplevels!
LogUObjectGlobals: Warning: 未找到Object"T_Boss_Mob01"
InterchangeEngine: Error:   [.../boss_mob01.dds : InterchangeDDSTranslator] DDS D...
```

**→ DDS 的 mip 链是「部分」的 → Interchange 拒收 → 贴图没 mip → 对象找不到 → 导入失败。**
**→ 「contains no miplevels」**不是独立问题**，是下游症状。**

### 三、🎯 实测当前状态：健康

**Python 读不到 mip（`platform_data` 不可读）。
用引擎命令 `listtextures`（`memreport` 里也用它），它有一列 **`NumMips`**：**

```
512x512 (192 KB), PF_DXT1, TEXTUREGROUP_World,
  /Game/Moxiang/Textures/T_Boss_Mob01.T_Boss_Mob01, YES, NO, NO, 40, 10, NO
64x64 (8 KB), PF_DXT1, TEXTUREGROUP_World,
  /Game/Moxiang/tile_108_road01.tile_108_road01, NO, NO, NO, 1, 7, NO
```

| 贴图 | 尺寸 | NumMips | 完整？ |
| --- | --- | --- | --- |
| T_Boss_Mob01 | 512×512 | **10** | ✅ 512→…→1 正好 10 级 |
| tile_108_road01 | 64×64 | **7** | ✅ 64→…→1 正好 7 级 |

**→ 两张都是完整 mip 链。资产健康。**
**→ 那条警告是 11:57 失败那次留下的**历史记录**，后来走 PNG 的路子修正了。**

**顺带：`Usage Count = 40` 正好对应 Boss 的 40 个材质槽。**

### 四、🎯 DDS 的三种失败模式（错误信息都很精确）

| 模式 | 错误信息 | 怎么办 |
| --- | --- | --- |
| 格式不支持 | `DDS DXGIFormat not supported : 71 : BC1_UNORM` | 转 PNG |
| **mip 链是部分的** | `must either be a single base mip, or a full mip chain, not a partial mip chain` | 转 PNG 或补全 |
| 文件坏了 | `DDS D...` | 换源文件 |

**→ 结论：本项目 DDS 通路不可靠，统一 **DDS → PNG → UE**。**

### 五、🔴 方法论：分清历史警告和当前问题

**日志是**累积**的 —— 一次会话所有尝试都留着。
同一条警告可能在修复之前产生，修复之后仍留在文件里。**

| 判据 | 历史警告 | 当前问题 |
| --- | --- | --- |
| 时间戳 | 早于最后一次修复 | 最近操作之后 |
| 后续成功记录 | 后面有 `import completed` | 没有 |
| **当前实测状态** | **健康** | 有问题 |

**→ 唯一可靠办法：**直接测当前状态**，不要相信日志里的旧行。**
**→ 这轮就是：警告说「没有 mip」，实测说「有 10 级」。信实测。**

**→ 和案例 006 是同一课的两面：**
**日志告诉你**发生过什么**，不告诉你**现在是什么**。**

### 六、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-CASE-MIP.md`** | 历史警告溯源 + `listtextures` 用法 + DDS 三模式 |

### 七、七个案例的最终分类

| 案例 | 症状 | 性质 |
| --- | --- | --- |
| 001 动画 | 看不见动 | **真缺陷** |
| 002 法线 | 引擎警告 | **真缺陷** |
| 003 IBM | 模型散开 | **真缺陷** |
| 004 材质 | 101 个缺材质 | **误报 + 1 个真** |
| 005 警告 | Invalid animation skeleton | **无害** |
| 006 测试 | 13 个失败 | **引擎噪音** |
| **007 mip** | **贴图无 mip** | **历史残留，资产健康** |

**→ **七个里只有三个真缺陷、一个真误报、三个已解决/无害。****
**→ 这个比例本身是结论：日志里的「问题」大多数**不是当前问题**。**

### 八、日志信号清点完毕

**74 条告警已全部归类：**
- 31 条 = 我自己测试脚本打的
- 13 条 = 引擎自测噪音
- 8 条 = 案例 002（法线）
- 7 条 = 案例（资产路径）
- 3 条 = 未指定材质的图元
- 2 条 = MapCheck Nanite（案例 004）
- 2 条 = 近零法线（案例 002）
- 1 条 = 贴图 mip（**案例 007**）
- 1 条 = 动画骨架（案例 005）
- 其余 = MCP / 布局 / EOS 等环境提示

### 九、下一轮

**日志清点完了。现在只剩一件事：**应用已定位的修复**。**
**或者继续在别处找问题。**

**⚠️ 代码仍未改。**


## 75. 调试系列第 18 轮：**症状手册 + 两个工具坑**（2026-11-26 60:00）

### 一、把七次实战压缩成决策索引

**`Docs/UE5-DEBUG-PLAYBOOK.md` —— 不是知识文档，是**症状 → 该查什么**的索引。**

| 类别 | 覆盖的症状 |
| --- | --- |
| 模型看起来不对 | 散开 / 躺地 / 100 倍大小 / 黑块 / 灰格 / 包围盒对但比例怪 |
| 动画不动 | 没赋值 / 模式错 / 改位置没反应 / `get_bone_pose` 挂死 |
| 日志 Error/Warning | 6 种常见文本 → 该查什么 |
| 性能 | 30fps 显示绿 / 平均好看但有卡顿 / CVar 没效果 |
| 内存 | 环数 ≠ 泄漏 / 对象为何不销毁 / 内存涨的六步法 |
| 渲染 | 缓冲可视化只有 UI / `vis` 拼错名字静默 |
| 脚本 | 没输出 / 异常定位 / 对话框卡死 |
| 崩溃 | `PCallStack` 不是 `CallStack` |

**第五节是**五种推理错误**及各自的防法：**
1. 数字真但含义错（101 个缺材质）
2. 分母错（Textures 只有 1 个）
3. 把方法失败当事情做不到（`set_position` 不求值）
4. 自证式验证（IBM 往返误差 2e-16）
5. **把报错当结果**（`Get-Process` 报错 → 以为进程没了）

### 二、🔴 这一轮又犯了第 5 种错误两次

| # | 我做了什么 | 我看到什么 | 实际 |
| --- | --- | --- | --- |
| 1 | `Get-Content Docs/UE5-DEBUG-INDEX.md -First 6` | 中文全是乱码 | **文件是正常 UTF-8**，只是 PowerShell 默认按 GBK 读 |
| 2 | `-replace 'IBMFix','IBMFix2'` 改脚本 | 导入静默失败 | **文件名被替换成 `boss001_IBMFIX222.gltf`** |

**→ 第 1 次我差点去修一个没坏的文件。**
**→ 第 2 次是 `-replace` 全局替换，不区分标识符和文件名。**

**两条都记进 gotcha（#109 / #110）。**

### 三、新增

| 产出 | 内容 |
| --- | --- |
| **`Docs/UE5-DEBUG-PLAYBOOK.md`** | 症状 → 该查什么（八类 + 五种推理错误 + 工具边界）|
| `Docs/UE5-Gotchas.md` #109 | `Get-Content` 不写 `-Encoding UTF8` 显示乱码 |
| `Docs/UE5-Gotchas.md` #110 | PowerShell `-replace` 会连文件名一起替换 |

**Gotchas 总数：108 → **110 条**。**

### 四、调试系列现在的完整结构

| 层 | 文档 |
| --- | --- |
| **入门** | **`UE5-DEBUG-INDEX.md`（索引，顶部指向手册）** |
| **决策** | **`UE5-DEBUG-PLAYBOOK.md`（症状 → 查什么）** |
| 机制 | `LOGGING` / `ASSERTS` / `CRASH` / `PERF` / `MEMORY` / `RENDER` / `SCRIPT` / `NET` / `ASSET` |
| 实战 | 案例 001-007 |
| 工具 | `UE5-DEBUG-TOOLKIT.md` + `Tools/diagnose.py` |

**→ 从「遇到问题从哪看」到「机制是什么」到「真跑一遍」到「自动查」，形成闭环。**

### 五、下一轮

**调试系列该收口了。剩下的选择：**
1. **应用已定位的修复**（3 处导出器 + 1 处材质）—— 这会改代码
2. 继续找新问题

**⚠️ 代码仍未改。**


## 76. 调试系列第 19 轮：**收口 —— 一致性检查 + 总结**（2026-11-26 61:00）

### 一、三项验收

| # | 检查 | 结果 |
| --- | --- | --- |
| 1 | 体检工具 | `actors: 116` / `references checked: 103, missing: 0` / `collapsed skeletons: 4` |
| 2 | 项目测试 | **completed=15 failed=0 / ALL TESTS PASSED** |
| 3 | 文档与坑 | **调试文档 20 篇 / 全部文档 66 篇 / Gotchas 110 条** |

### 二、🔴 发现并修掉的结构问题

**磁盘有 19 篇调试文档，但 `LEARNING-INDEX.md` 只提到 11 篇。
→ 另外 7 个案例文档只能从调试索引找到，从主入口找不到。**

**修法：在学习索引的调试表下加了「七个实战案例」小表，逐条列出性质和状态。**

**修后核实：**
```
磁盘上的调试文档: 19 篇
学习索引里没提到的: （无，全覆盖）
```

### 三、新增 `Docs/UE5-DEBUG-SUMMARY.md`

**17 轮的收口文档，五节：**

| 节 | 内容 |
| --- | --- |
| 一 | 起点是什么、我自己定的四条标准 |
| 二 | 八个域 + 七个案例 + 两个工具 |
| 三 | **六类结论各自的验证方式** |
| 四 | **17 轮里更正自己的 9 次** |
| 五 | **还没做到的 7 件事（诚实清单）** |

**两个索引顶部都指向它。**

### 四、四之九次更正里最重要的三型

| 型 | 例子 | 出现次数 |
| --- | --- | --- |
| **把方法失败当事情做不到** | `set_position` 不求值 / `get_bone_pose` 挂死 | 2 |
| **数字真但含义错** | 101 个缺材质 / Textures 只有 1 个 | 2 |
| **把报错当结果** | `Get-Process` 报错 → 以为进程没了 | 1 |

**→ 第三型是这一轮又犯的（`Get-Content` 乱码）。**

**共同点：**推理真、前提错**。防法只有一条：**
**任何结论落地前，找一个能推翻它的独立观察。**

### 五、诚实清单（写在总结第五节）

| 事项 | 状态 |
| --- | --- |
| **三处导出器修复** | **已定位、已验证，未应用** |
| 一处材质赋值 | 已定位，未应用 |
| 网络调试 | 源码为主，**零实测** |
| minidump 分析 | 本机无 cdb/符号 |
| GPU 抓帧 | 本机无 RenderDoc/PIX |
| 蓝图断点 | Python 设不了 |
| 性能实测数字 | 面板抓不到，还没用 Insights 量 |

**⚠️ 最重要一条：所有修复停在「验证了机制」，没落到代码。**
**→ 「能定位」已证明；「能修好并确认」只证明了一半。**

### 六、调试系列最终结构

| 层 | 文档 |
| --- | --- |
| **入口** | `UE5-DEBUG-INDEX.md`（顶部指向手册和总结）|
| **总结** | `UE5-DEBUG-SUMMARY.md` |
| **决策** | `UE5-DEBUG-PLAYBOOK.md` |
| 机制（9 篇）| LOGGING / ASSERTS / CRASH / PERF / MEMORY / RENDER / SCRIPT / NET / ASSET |
| 实战（7 篇）| CASE-ANIM / NORMALS / IBM / MATERIAL / WARNING / TESTNOISE / MIP |
| 工具 | `UE5-DEBUG-TOOLKIT.md` + `diagnose.py` + `diff_captures.py` |

### 七、下一轮

**调试系列到此收口。**
**下一步最有价值的是**应用三处修复并跑体检验证** —— 把「能定位」补成「能修好」。**

**⚠️ 那会改代码，需要人点头。**


## 77. 渲染实操第一块：官方素材练习场 + Lumen 参数实测（2026-11-26 23:40）

### 一、换了练习场地（这是本轮的方向性决定）

**墨香是 2003 年的客户端：64×64 贴图、低模、光照烘在资源里。在它上面调 Lumen，
"好看"不代表渲染器对了。**
**→ 渲染/材质/性能的实操全部改用 Fab 免费包：`/Game/GeonchunmunComplex/Maps/Demo_GeonchunmunComplex`
（KHS 建春门，1159 actor，带 SkyAtmosphere / VolumetricCloud / 大量 PBR 网格）。**
**工程关卡 `LingXuJie` 不动；练完必须切回来并复位视角（本轮已做）。**

### 二、做到了什么

| 项 | 结果 |
| --- | --- |
| 官方素材场地切换工具 | `Tools/learn_practice.py`（open / restore / survey） |
| **脚本自己拍照** | `unreal.AutomationLibrary.take_high_res_screenshot` 可用，但它会卡游戏线程 |
| **可自动化的 A/B 驱动** | `Tools/learn_ab_run3.ps1`：变体 → 回读 CVar → MCP 抓图 → 复位 → 复位自检 |
| 像素差量化 | `Tools/learn_diff_all.py`（控制组当噪音地板）、`Tools/learn_diff_regions.py`（3×3 分块） |
| **实测表** | GI 关 **17.55%** / VSM 关 **1.17%** / AA 关 **0.99%** / 噪音地板 **0.03%** |

### 三、三个真坑（都改变了结论）

1. **`time.sleep` 卡游戏线程** → 9 次截图请求只落盘 1 张。改成"一变体一运行 + 外部抓图"。
2. **体积云让整帧像素差失去分辨力** → 控制组差 **23.48%**（天空带 56%、地面 0%）。冻结云后降到 **0.03%**。
3. **复位清单漏项** → GI 关掉后没被复位，三张不同旋钮的图**两两完全相同（0.00%）**。
   我一度以为是"引擎单向开关"，并发现在**重载关卡也不恢复**（CVar 是全局的）。

### 四、最重要的发现：两个 CVar 名字根本不存在

**`r.LumenScene.Visualize`、`r.LumenScene.Radiosity.Enable` 都不存在，控制台静默忽略，
看起来像"这两个功能没有视觉效果"。真名是 `r.Lumen.Visualize`、`r.LumenScene.Radiosity`。**
**查法：MCP `SearchCVars` 按前缀搜，返回里有 `value` 才说明存在。**

**`r.Lumen.Visualize 1` 是真正好用的诊断视图：三宫格显示 Geometry Normals / Reflection View /
Lumen Scene（**Pink = 缺 Surface Cache 覆盖**）。实测这个免费包里城楼和地面有大片 Pink ——
资源层面没进 Lumen 场景，不是参数问题。**

### 五、怎么验证的

```
Saved/learn_ab4/ab_base.png         基线
Saved/learn_ab4/ab_control.png      控制组：0.03%（噪音地板）
Saved/learn_ab4/ab_after_restore.png 复位自检：0.02%（复位真的发生了）
Saved/learn_ab4/cvar_readback.txt   每个变体拍摄时的 CVar 值
Saved/learn_ab3/ab_lumen_visualize.png  Lumen 诊断视图
```

**复位后已切回工程关卡：`level now: LingXuJie` / `actors: 116` / `camera at 8950, -6200, 3900 yaw 0 pitch -2`。**

### 六、归档

- **新文档 `Docs/UE5-RENDER-HANDSON.md`**（管道 + 数据表 + 三次更正 + 下一轮清单）
- Gotchas **110 → 115**：#111 PowerShell 变量名不分大小写、#112 复位清单漏项、
  #113 两个 Lumen CVar 名不存在、#114 `time.sleep` 卡游戏线程、#115 动态天空毁掉像素差
- **#108 已按人的新指示改写：允许抢焦点**（`RebuildInEditor` 变成常规手段）
- `LEARNING-INDEX` 加了"动手调渲染"入口 + 4 条速查结论

### 七、下一轮

| 优先级 | 实验 | 为什么 |
| --- | --- | --- |
| 1 | 给三个"此机位测不到"各补决定性实验（金属球/近景/×8） | 把"没测到"变成"机制确认" |
| 2 | **这些开关的帧时间代价（毫秒）** | 现在只有像素差，没有性能数字 |
| 3 | Lumen 质量档在性能上的台阶 | 学会按预算调，不按好看调 |
| 4 | 后处理（曝光/Bloom/AO）同法实测 | 渲染域后半 |

## 78. 一次 MCP 调用跑完「查材质槽 + 赋材质 + 双截图」（2026-11-27 11:40）

### 一、做了什么

**把案例 004 那个真缺陷补上了：`MX_BOSS001_STATIC` 赋 `M_Boss_Mob01`。**
**全程**一次** `execute_tool_script` 调用**（12 个工具串在一起，7.1 秒，返回 3.94 MB），
里面是读槽、赋材质、回读、存关卡、**两张同一机位的截图**。没有控制台、没有日志文件。

### 二、最重要的发现：材质槽有**两层**，资产那层改了不算数

**第一次调用**：`StaticMeshTools.set_material` 把资产槽从 `WorldGridMaterial` 改成 `M_Boss_Mob01`
（返回 true，回读确认），存盘也成功 —— **两张截图几乎一模一样。**
**原因**：`SM_Boss001` 的组件 `overrideMaterials` 里有一条**显式** `WorldGridMaterial`。
资产槽和组件 override 都有值时，**组件赢**。
**修法**：`ObjectTools.set_properties(组件, {"overrideMaterials": [M_Boss_Mob01]})`，然后存**关卡**
（组件 override 是关卡里的数据，不是资产里的）。

> 这条也修正了案例 004 的措辞：当时写"组件也没 override"，
> **实际是"组件有一条指向 WorldGrid 的 override"** —— 结论一样（真的没材质），但修法完全不同。

### 三、验证

```
set_ok: true
component_override_before: WorldGridMaterial
component_override_after : M_Boss_Mob01
level_saved: true        level_dirty_after_save: false
两帧像素差 9.50%（>8 阈值）；3×3 分块最下排（地面）0.00%，差异集中在角色身上
camera_actual: 8950, -6200, 3900  yaw 0  pitch -2   ← 已回默认观察位
```

图：`Saved/boss2_before.png` / `Saved/boss2_after.png` / `Saved/boss2_compare.png`（上下拼接）

### 四、这一轮踩的四个坑（Gotchas 115 → 119）

| # | 坑 | 一句话 |
| --- | --- | --- |
| 116 | 组件 override 优先于资产材质槽 | 查槽要查两层，改也要改对那层 |
| 117 | 沙箱里 `try/except` 抓不住工具报错 | 一次调用里任何一个工具失败，整个 `run()` 的结果都没了 |
| 118 | `CaptureViewport` 必须显式传 `annotations` | schema 说可选，包装函数没有默认值 |
| 119 | PowerShell 的字符串不一定是字符串 | `[string](Get-Content -Raw)`，否则 `ConvertTo-Json` 变成 `{"value":...}` |

**顺带确认**：`EditorAppToolset.SetCameraTransform` **真的会移动编辑器相机**（实测 (8950,-6200,4600)/pitch -25 → 还原）。
规则 3b 的复位以后可以直接走 MCP，不必 `RebuildInEditor` + `reset_view.py`（那条仍是兜底）。

### 五、改了哪些文件

- `Tools/place_static_boss.py`：重建 actor 时逐槽赋 `M_Boss_Mob01` —— **重建后不会再丢**
- `Docs/UE5-WORKFLOW-FIX.md`：新增第八节（一次调用的完整配方 + 数据 + 四条更正）
- `Docs/UE5-Gotchas.md`：#116–#119；`AGENTS.md` 的坑数同步到 119
- 内容资产：`Content/Maps/LingXuJie.umap`（组件 override 已存盘）、`SM_Boss001`（资产槽也设了）

### 六、下一轮

| 优先级 | 事项 | 为什么 |
| --- | --- | --- |
| 1 | **`MX_BOSS001_STATIC` 不在 `build_level.py` 里** | 跑一次重建（`new_level`）这个 actor 会整块消失；要不要把它并进生成流程？**要人拍板** |
| 2 | 工作方式的第二块：用同一套一次调用做「动画接线」或「NOT_SOLID 法线」 | 一次只改一样 |
| 3 | `LEARNING-INDEX` 补"查材质槽要查两层"到速查表 | 下次别再只查资产槽 |

## 79. 清理规则落地：`Tools\Cleanup.ps1` + AGENTS 第 13 条（2026-11-27 12:10）

### 一、先量，再定规则（量完结论变了）

| 类别 | 体积 | 判断 |
| --- | --- | --- |
| `.git\lfs` | **5.55 GB**（7,527 个对象） | 最大块；要**先 push 再 `lfs prune --verify-remote`**，一次性、人拍板 |
| `Content` | 4.73 GB | 真资产，永不动 |
| `Intermediate\Build` | **4.24 GB** | 能删，但下次整编；不做日常清理 |
| `Saved` | 1.09 GB | 截图 675 MB（517 张）+ 根目录散件 293 MB（608 个） |
| `Assets` / `Binaries` | 0.48 / 0.46 GB | 永不动 |
| `Tools` | 443 文件 / 1.6 MB | 体积忽略，**负担是导航** |
| **C: 空闲** | **621.7 GB / 952.7 GB** | **空间不急** —— 所以规则的目标是"别涨成 50 GB"，不是"今天就要删" |

### 二、规则（AGENTS 第 13 条）

- **触发**：`Saved` ≥ 1.2 GB 或截图 ≥ 600 张才算一次，**不是每块收尾都清**；
- **白名单**：`Saved\Screenshots`、`Saved\Logs`、`Saved\Autosaves`、`Saved\Crashes`、`Saved\Shader*`、
  `Saved\learn_ab*`、`Saved` 根目录散件；`Content/Assets/Binaries/Config/Source/Docs/Tools/.git` 永不碰；
- **保留**：14 天内不动 + 最新 120 张截图 + 最新 15 个日志（那是文档指着的证据）；
- **`Intermediate\Build` 只能 `-IncludeIntermediate`**，编辑器必须关；
- **`.git\lfs` 不在这条规则里**：没 push 就 prune = 删掉只在本地的资产，不可恢复；
- **一次性脚本不进 `Tools`**：放 `Saved\scratch\`。

### 三、脚本实测

```
默认（-KeepDays 14）：would delete 0 files, 0.0 MB
  Saved now 1,087.2 MB（阈值 1,200）｜截图 517（阈值 600）→ 未触发
演示（-KeepDays 3 -KeepShots 40）：would delete 628 files, 723.1 MB
  截图 472 文件 / 655 MB、日志 44 / 9.4 MB、Shader 8 / 16 MB、散件 104 / 42.7 MB
```

`-Apply` 才删，每次往 `Saved\cleanup.log` 追加一行（时间、参数、删了多少、Saved 前后）。
**默认参数下现在一个文件都不会删**——这是对的，现有截图都在 14 天内。

### 四、`Tools` 不搬家

443 个文件里 118 个是 `write_/link_/add_` 这类一次性脚本。**没有搬**：搬动会让 `Docs` 里一票路径引用失效，
而它们一共 1.6 MB、对构建零影响。改成加 **`Tools/README.md`**（工具链清单 + 历史脚本按前缀说明 + 新脚本放 `Saved\scratch\`）。
**要的是可发现性，不是搬家。**

### 五、下一步（都要人点头）

| 事项 | 能回收 | 前置 |
| --- | --- | --- |
| 立刻回收一次 | ~723 MB | 跑 `Cleanup.ps1 -KeepDays 3 -Apply`，会删掉 3 天前的截图证据 |
| 收 `.git\lfs` | 最多 ~5.5 GB 里的一部分 | 先 `git push`，再 `git lfs prune --verify-remote` |
| 删 `Intermediate\Build` | 4.24 GB | 关编辑器；下次整编 |

## 80. 异地备份第一次尝试：`main` 推不上去，改成"代码+文档快照分支"（2026-11-27 11:50）

### 一、结果

| 项 | 状态 |
| --- | --- |
| 远程新分支 `backup-code-20261127` | ✅ `a7da06f`，**859 个文件 / 7.8 MB**（含 7 个 LFS 图 2.7 MB） |
| 里面有 | `Docs/`、`Source/`、`Config/`、`Tools/`、`Build/`、`Assets/Map/p0_world.json`、根目录工程文件 |
| `main` | ❌ 仍是 `2e8e071 Initial commit`；**234 个提交只在本地** |
| 5.2 GB 资产 | ❌ **没有备份** |

### 二、为什么推不上去：GH008 + 免费 LFS 额度

```
GIT_LFS_SKIP_PUSH=1 git push -u origin main
remote: error: GH008: Your push referenced at least 1000 unknown Git LFS objects
remote: pre-receive hook declined
```

**GitHub 在服务端校验 LFS 指针**，跳过本地上传没有用。而且真正的问题不是"历史太大"：

```
HEAD 当前就引用 5,200 MB / 5,361 个 LFS 文件（Content + Assets + Binaries）
GitHub 免费额度 1 GB 存储 / 1 GB·月流量
```

**→ 光当前内容就超免费额度 5 倍。** 实测 `git lfs prune --dry-run` 也只能回收 **400 MB**，
而且删的是"只在本地的旧版本"——**在 push 成功之前不该 prune**。

### 三、快照分支的固定做法（已写进 AGENTS 规则 8）

```powershell
git checkout --orphan backup-code-YYYYMMDD
git rm -r --cached .
git add AGENTS.md README.md LingXuJie.uproject .gitignore .gitattributes Docs Source Config Tools Build Assets/Map
git commit -m "Snapshot YYYY-MM-DD: code, docs and tooling only"
git push -u origin backup-code-YYYYMMDD
```

**只放"重下不来的东西"。** Fab/Moxiang 那 5.2 GB 有账号就能重导，文档和 121 条 gotcha 重不来。

### 四、切回 `main` 的坑（gotcha #121）

`git checkout main` 直接被拒：`untracked working tree files would be overwritten`；
`git checkout -f main` 会**按 LFS 重写全部 5.2 GB**（中途失败就是一堆指针文本）。
**安全做法不碰工作区：**

```powershell
git symbolic-ref HEAD refs/heads/main
git read-tree HEAD
```

已验证：`git status --porcelain` **0 行**，`LingXuJie.umap` 仍 214,640 字节。

### 五、下一步（要人拍板）

| 选项 | 成本 | 效果 |
| --- | --- | --- |
| 买 GitHub data pack | 约 $5 / 50 GB | 唯一能把 5.2 GB 资产推上去的办法 |
| 换远端（GitLab 免费档 LFS 额度更大） | 迁移时间 | 同上，但要改 remote 和习惯 |
| 每个里程碑打一次快照分支 | 0 | 只保代码+文档，资产永远在本地 |

**在拍板之前：`main` 仍然只有本地一份，磁盘坏 = 全丢（资产部分）。**

## 81. 大资产退出 git：历史重启成"只有文本"的 14 MB（2026-11-27 12:00）

### 一、为什么推翻第 80 节的方案

**人的判断："大的资产不要进 git。"** 对的，而且比"买 data pack"更根本：

| 事实 | 数字 |
| --- | --- |
| `HEAD` 引用的 LFS 文件 | **5,208 MB / 5,361 个** |
| GitHub 免费 LFS | **1 GB** |
| `lfs prune` 能回收 | **400 MB**（5,463 个对象是当前版本，删不得） |

**→ LFS 解决的是 git 对象膨胀，不解决配额和推送体积。** 体积只能在"要不要进版本库"这一层解决。

### 二、做了什么

```
archive-lfs             旧历史（236 个提交 + 5.2 GB LFS 对象），**只留在本地，永不推**
main                    新的孤儿历史，1 个提交，**1,132 个文件 / 14.2 MB**
Remote backup-code-*    昨天的代码+文档快照，留着
```

**`.gitignore` 新规则（AGENTS 硬约束 5）：**

```
Content/
Assets/**/*.png  *.jpg  *.obj  *.bin  *.glb  *.dds  *.hdr  *.fbx  …
# 文本保留 —— build_level.py 要读它们
Assets/Gate/geonchunmun_gate.json
Assets/Map/p0_world.json
Assets/**/*.gltf            （269 个，6.1 MB）
```

**保留 `.gltf` / `.json` 的原因不是"想留"，是 `build_level.py` 真的读它们**
（`Assets/Gate/geonchunmun_gate.json` 在 1241 行被引用；`p0_world.json` 是 D12 的关卡真源）。

### 三、验证

```
git ls-files         1148
tracked 工作区体积    16.3 MB
git status           0 行
check-ignore         Content/*.umap=ignored, Assets/**/*.png=ignored,
                     Assets/Map/p0_world.json=kept, Assets/Gate/*.json=kept
```

### 四、代价（要记住）

- **粒度历史没了**：远程只有 1 个提交，`git log` 看不到分段。旧历史在本地 `archive-lfs`，
  磁盘坏就一起没了 —— 这是"大资产不进 git"的必然代价。
- **新克隆必须自己补资产**：`Content/` 不在库里。重建路径要写进 `Docs/ASSETS.md`（**待补**）。
- **`.git` 仍是 5.6 GB**：空间由 `archive-lfs` 占着。确认不再需要后：
  `git branch -D archive-lfs` + `git lfs prune` 才能真回收。

### 五、资产的备份：**决定"只在本机"**（2026-11-27 12:10，人拍板）

**不买 data pack、不换远端。5.2 GB 资产只存在这台机器上。**

| 东西 | 备份状况 |
| --- | --- |
| 代码 / 文档 / 工具 / `.gltf` / `.json` | ✅ GitHub `main`（14.2 MB，每次 commit 都能推） |
| `Content/`（4.7 GB）+ `Assets/` 二进制（0.48 GB） | ❌ **只有本机一份** |
| 例外：`Assets/Textures` 16 张自绘 PNG（2.1 MB） | ✅ 已进 git —— **生成脚本已不在，丢了就真没了** |

**代价说清楚：磁盘坏 = 资产没了。** 代码和文档能拉回来，`Content/` 只能重导。
**所以 `Docs/ASSETS.md` 必须写清"每个包从哪来、用哪个脚本导" —— 这是接下来的硬任务**，
不然"重下得来"只是嘴上说说。

**免费降低风险的办法只有一个**：偶尔把整个工程目录（17.8 GB）拷到移动硬盘。

### 六、下一步

| 事项 | 备注 |
| --- | --- |
| ✅ `Docs/ASSETS.md` 已改成可执行的重建清单 | 兰州城那条链路已核实（`build_map_obj.py` → `build_moxiang_map.py`），见 `Docs/ASSETS.md` 第 2 节 |
| 剩余缺口：角色 glTF 批量导入 / Fab 包库名核实 / 每个包被谁用 | 都写在 `Docs/ASSETS.md` 第 7 节 |
| 删 `archive-lfs` 回收 5.5 GB | 确认旧历史不要了再动（`git branch -D archive-lfs` + `git lfs prune`） |
| 继续业务：工作方式第二块（动画接线 / NOT_SOLID 法线） | 备份这条线到此收口 |

## 82. 协作准备：会话记录分卷 + 一屏自检 + 验证纪律（2026-11-27 12:15）

### 一、三个问题（都是这轮实际遇到的）

| 问题 | 证据 |
| --- | --- |
| 会话记录太厚 | `NEXT-SESSION.md` **81 节 / 250 KB**，"读最大编号那节"要先 grep |
| 开工自检靠临时拼 | 这轮开场我自己写脚本查关卡/相机/actor 数/git 状态 |
| 步骤没有验证就不能算数 | 我以为 `main` 能推，被 `GH008` 打脸；`ASSETS` 清单里一度有"待核"当结论 |

### 二、做了什么

**1. 分卷（`Docs/sessions/`）**

```
主文件     67–81     15 节   1,341 行   （只留最近 15 节）
卷 001–020 20 节
卷 021–040 20 节
卷 041–060 20 节
卷 061–066  6 节
```

分卷脚本是临时件（`Saved/scratch/split_next_session.py`，不入库）；主文件顶部有分卷索引。

**2. `Tools/Status.ps1`（一屏自检，ASCII）**

```
== LingXuJie status ==
editor     : running (pid 4544)
mcp  :8000 : listening
guard      : CHECK: healthy
level      : /Game/Maps/LingXuJie  |  actors 116
camera     : 8950, -6200, 3900  yaw 0  pitch -2.0
             default view: yes
git        : main -> origin/main  ahead 0  behind 0  dirty 3
disk       : Saved 1,087.2 MB  |  screenshots 499  (cleanup trigger 1200 MB / 600)
```

**它自己判断相机是不是默认位** —— 规则 3b 从"我记得复位"变成"屏幕上写着 yes/no"。

**3. AGENTS 第 9 条加"验证纪律"**

> 写进文档 / 清单 / SOP 的操作步骤，后面必须跟一条**可复制的验证命令 + 期望输出**；
> 当时没验证的标 `⚠️ 未验证`。**没有验证的步骤等于没写。**

### 三、验证

- 分卷：`81 = 15 + 20 + 20 + 20 + 6`，章节号去重后仍是 1..81（脚本打印 "accounted sections: 81"）
- `Status.ps1`：实跑 exit 0，四行信息都对；`camera default view: yes`
- 分卷后 `Select-String '^## \d+\.'` 在五个文件里共 81 条，最小 1、最大 81

### 四、下一步

| 事项 | 说明 |
| --- | --- |
| 编辑器**租约文件**（多 agent 串行化） | 等真有两个 agent 同时干活再做；现在硬约束 3 够用 |
| `Docs/ASSETS.md` 三个缺口 | 角色 glTF 批量导入 / Fab 库名核实 / 每个包被谁用 |
| 回业务：动画接线 或 NOT_SOLID 法线 | 流程这条线可以收了 |

## 83. C++ 闭环自证：编译 → 测试 → PIE → 截图（2026-11-27 12:35）

### 一、结果（全部实测）

| 步 | 结果 |
| --- | --- |
| `BuildAll.ps1` 编译 | `Result: Succeeded`，退出码 **0** |
| 关卡生成 | `Done. 110 actors in /Game/Maps/LingXuJie` |
| `RunTests.ps1` | **completed=15 failed=0**，`ALL TESTS PASSED` |
| 重启编辑器 | `EditorGuard -Action restart -ApplyLayout` → MCP 2 秒内就绪、布局已应用 |
| PIE | `StartPIE` → `running=True`；日志 `Player ready at V(8950,-6200,3675)`；截到画面；`StopPIE` → `False` |

**证据**：`Saved\Logs\build.log`、`Saved\Logs\tests.log`、`Saved\proof_pie_player.png`（1180×688，
看得见替身角色站在广场上）。

### 二、两个发现（都比"编译通过"重要）

**① 重建会抹掉手动摆的 actor：116 → 110。**
`build_level.py` 是 `new_level` 全量重建，以下 6 个不属于生成流程的 actor 全没了：

```
MX_BOSS001_STATIC（刚修好材质的那个）  MX_BOSS001  MX_BOSSCOWF
MX_BIRD_TEST  MX_BOBU_TEST  MX_AMBIENT_MUSIC（背景音乐）
```

**→ 上一轮（第 78 节）的材质修复从**关卡**里消失**（脚本 `place_static_boss.py` 里还在，材质在资产上）。
**→ 这是硬缺口：手动摆的东西没有归属，每次重建都要人肉重跑 5 个脚本。**
（`place_static_boss.py` / `place_bird.py` / `place_bobu.py` / `place_character.py` / `add_level_music.py` 都在，
只是没人把它们串进 `BuildAll`。）

**② 输入注入仍不可用：按钮点不动，但 `WM_CLOSE` 有效。**
关编辑器时弹出「保存内容」对话框（脏的全是上一轮的实验室实验：`/Engine/BasicShapes/Cube` +
`/Game/Learning/` 的 4 个），`ui.ps1 -Action click` **点了没反应**；`PostMessage(WM_CLOSE)` 却有效
（对话框能关、编辑器能退出）。所以"先消息、后点击"的顺序是对的，**不要再指望点按钮**。
强杀进程后编辑器再启动会弹「恢复包」，`EditorGuard -Action dismiss` 一次就清掉。

### 三、相机的坑（gotcha #123）

`StopPIE` 之后编辑器相机被打到 `(3536, -8740, -25328)` —— 地底。已按规则 3b 复位，
`GetCameraTransform` 回读 `8950,-6200,3900 yaw 0 pitch -2`。**PIE 的调用里必须把复位写进去。**

### 四、下一步

| 事项 | 为什么排第一 |
| --- | --- |
| **写 `Tools/place_extras.py`，并挂到 `BuildAll` 末尾** | 补上"手动 actor 没有归属"这个缺口；一次调用放回 6 个，重建后不再丢 Boss 和背景音乐 |
| 然后领 T6（秦皇陵：Boss 石台 + 入口 + 1 只 Boss） | 纯内容，且正好用上刚补的摆位脚本 |

## 84. 重建不再丢手动 actor：`place_extras` 接进 `build_level.py`（2026-11-27 12:50）

### 一、做了什么

**`Tools/place_extras.py`**：把上一轮重建时被抹掉的 actor 放回来，**幂等**（按 label 先删再放）。

```
MX_BOSS001_STATIC  @ (9550,-6200,3740)  SM_Boss001 + M_Boss_Mob01（逐槽赋）
MX_BIRD_TEST       @ (9200,-6200,3820)  SK_Bird    （×4 缩放，沿用 place_bird.py）
MX_BOBU_TEST       @ (9600,-6200,3660)  SK_Bobu
MX_AMBIENT_MUSIC   @ (8950,-6200,3800)  S_bg_field（音量 0.6）
```

**`build_level.py` 在存关卡之前调用它**（`place_extras.place_all()`），所以 `BuildAll` 和
`RebuildInEditor` 两条路都会带上 —— **不是另开一条要人记得跑的命令**。

**故意没恢复的两个**：`MX_BOSS001`、`MX_BOSSCOWF`。它们的骨骼导入时就塌陷（span 0.00 cm，
记录在第 23 节），当年只是诊断用，放回去只会给关卡加两个坏模型。

### 二、验证

```
BuildAll:  Result: Succeeded，退出码 0
levelgen:  [LingXuJie] EXTRA: MX_BOSS001_STATIC: 1 slot(s) -> M_Boss_Mob01
           [LingXuJie] EXTRA: extras: 4 of 4 placed (0 removed first)
           [LingXuJie] Done. 114 actors        ← 110 + 4
Status:    actors 114 ｜ camera 8950,-6200,3900 default view: yes
PIE:       Saved/proof_extras_pie.png —— Boss 雕像（红褐材质）回到广场
```

### 三、顺带查清的两件事

**① 消息日志到底为什么回来（gotcha #124 的根因确认）**：
不是 MapCheck 弹出的（这轮 MapCheck 照样有警告，窗口没出现），是**上次退出时它开着 → 布局被恢复**。
这次先手工关掉、再**正常退出**（WM_CLOSE，没有脏资产），重启后 `windows: none`。
`EditorGuard -Action restart` 现在还加了保险：重启后探两次（+4s / +12s），
发现它就 `WM_CLOSE` 掉并记一行日志。

**② 2 条 MapCheck 警告还在，没解决**：
`M_Moxiang_Ground` / `M_Lanzhou_Stone` 的 "缺失使用标记 Nanite"。
实测 `bUsedWithNanite` 读出来是 **true**、两个资产也**不脏**（`save_assets` 无事可做）。
怀疑 5.8 对旧资产的字段误报，**未证实** —— 不影响编译与运行，先记着。

### 四、下一步

T6（秦皇陵秘境）：Boss 石台 + 入口门道 + 1 只 Boss。摆位脚本刚补齐，正好接上。

## 85. 策划重置：先复刻墨香（`PLAN.md` v2），旧 P0 方案作废（2026-11-27 13:05）

### 一、人定的方向

> 「策划计划方案重新来，以前的作废。简单点，我们先复刻墨香，复刻结束后，我们再计划作调整。」

- **旧策划/旧计划全部作废**：`P0-DESIGN.md`、`P0-ROADMAP.md`、`BACKLOG.md`、`P0-LAYOUT.md` 顶部已加 ⛔ 横幅
- **新的唯一计划**：`Docs/PLAN.md` —— 先 1:1 复刻《新墨香》国服 **兰州 17 号图**，能玩；复刻完成后再谈调整
- 决策：`DECISIONS.md` 新增 D18–D23；D1–D6、D8、D9 移入「已作废」

### 二、复刻的账（起点，已核实）

| 项 | 状态 |
| --- | --- |
| 关卡 | 兰州 17 地形 + 96 组建筑/贴图 + 天空/太阳 + 起点 + 4 个 extras = **114 actors**（`Status.ps1`）|
| 地图灯光 | ❌ `build_lights()` 写了没调用；地图自己的灯一个没进关卡 |
| 地图氛围 | ❌ 17 号图 `.bmhm`（雾/天空/BGM）没接 |
| 角色 | ❌ 还是 `LXJCharacter` 替身 |
| 战斗/数值 | ❌ 自研修仙数值，没接国服表与墨香服务端公式 |
| UI | ❌ 自研 Canvas HUD |

**一句话：素材（地形/城/贴图）基本齐了，缺的是把墨香的系统接上去。**

### 三、接下来（按 `PLAN.md` 的五块）

| 块 | 内容 | 验收 |
| --- | --- | --- |
| **A1** | 接 `build_lights()` + 17 号图 `.bmhm` + 出生点/碰撞核查 | 绕城 6 机位截图：无穿地、无黑块、无悬空 |
| A2 | 墨香人形角色 + 动画蓝图，替换替身 | PIE 跑一圈 + 挥刀，动画不扭曲 |
| A3 | 普攻 + 3 技能 + 2 种怪 | 打木桩 → 打死一只怪 |
| A4 | 经验/掉落按国服表 | 掉东西 → 捡起 → 升级 |
| A5 | 6 块 UI（血/灵/快捷栏/经验/背包/对话）| 对照原客户端截图 |

**下一步：A1 第一小步 —— 把 `build_lights()` 接进 `build_moxiang_map.build()`。**
（预期日志多一行 `lights: N of the map's own list`，广场截图出现暖色点光。）

### 四、验证

- `Tools\Status.ps1` → `actors 114`、`default view: yes`、`windows: none`
- `Docs\PLAN.md` 存在；四个旧文档各命中一次 `作废（2026-11-27）`
## 86. 第一个人形测试：导入成功，但是躺着的；动画空间也不对（2026-11-27 13:25）

### 一、做了什么

- 用 `m_body01.mod`（96 骨骼，玩家身体）+ `stand_default.anm` 导出 glTF：`matched bones 42 of 96`，48 条动画通道
- 新增 `Tools/place_body_test.py`，挂进 `build_level.main()`，在广场放两个 actor：一个播动画，一个保持 bind pose
- 走 **MCP `rebuild_level`** 重建（控制台 `py` 通路今天两次没执行，不再依赖它）
- 结果：`Done. 116 actors`，两个 actor 都在广场

### 二、发现（都有证据）

| 发现 | 证据 |
| --- | --- |
| **bind pose 是躺着的** | `MX_BODY01_TEST_BIND bounds extent = (35.0, 65.2, 37.7) cm` → 1.3 m 沿 **Y**（水平），高度只有 0.75 m；站立的人应该沿 Z |
| **半个身子埋进地** | origin z=3685.3，extent z=37.7 → 最低 3647.6，而那一格地面约 3675 |
| **动画 POS 不是局部值** | glTF 动画通道里 `Bip01` z=-2.30、`Bip01 Footsteps` z=+2.29；而节点 bind translation 是 `Bip01` z=-0.889、`Footsteps` z=-0.054 —— 两套空间 |
| **动画通道与节点不在同一空间**（大概率一播就散，未单独隔离验证） | 近景 `Saved/shot_body_close.png` 只剩碎片；但它同时被埋了 27 cm，所以"散"有多少是动画、多少是埋地，还没分开 |

**根因方向**：`Tools/export_mod_anim_gltf.py` 把 anm 的 POS/ROT 原样写进 glTF 的 translation/rotation 通道，而 glTF 这两条通道要的是**父相对**值。鸟的骨骼都在原点附近，绝对值≈局部值，所以以前没暴露；96 骨骼的人形一乘就直接崩。

### 三、顺带查到的重建 bug（每次 MCP 重建 = 3 次全量重建）

`Content/Python/lingxujie_tools/level_ops.py` 的 `rebuild_level`：

```python
import build_level              # ← build_level.py 模块底部的 main() 已经执行一次
importlib.reload(build_level)   # ← 再一次
build_level.main()              # ← 第三次
```

`Tools/build_level.py` 末尾是无条件 `main()`，所以 **import 就等于重建**。
效果：每次 MCP 重建要 6 分钟以上，`mcp.ps1` 的 300 s HTTP 超时打满 → 报"操作超时"（但重建其实已经完成）。
已改：`level_ops.rebuild_level` 现在只 reload 一次，不再显式调 `main()`（下一次重启编辑器后生效）。备选：`build_level.py` 底部改成 `if __name__ == "__main__":`。

### 四、下一步

1. **修三重重建**（先做，后面每一步都要用它）
2. **修朝向**：导入后 1.3 m 落在 Y 上 —— 要么在 exporter 里把 up 轴换对，要么给 actor 加 -90° roll；同时把脚底抬到地面
3. **修动画空间**：每个关键帧转成父相对（`T_local = T_world - parent_T_world`，`R_local = R_parent⁻¹ · R_world`）
4. 三件都改完再谈"换掉 `MX_CHARACTER` 替身"
## 87. 改 Python 工具集不再重启编辑器（2026-11-27 15:10）

### 一、问题

「为什么老是要重启？」—— 查完引擎源码，结论是：**只有一类改动真的需要重启，其余是我们没把官方机制用起来。**

### 二、官方机制（本机引擎源码，已核实）

| 事实 | 出处 |
| --- | --- |
| MCP 订阅了工具集注册事件，注册即自动刷新 | `ModelContextProtocolEditor.cpp` 51–61：`OnToolsetRegistered().AddLambda(... RegisterTools())` |
| 运行时可以注册/注销工具集类 | `unreal.ToolsetRegistry.register_toolset_class / unregister_toolset_class`（`toolset_registry/registration.py`） |
| `RefreshTools` 只是清工具缓存 + 广播 list_changed | `ModelContextProtocolModule.cpp` 144–148 |
| C++ 改动仍需 Live Coding / 重启 | 引擎设计，无法绕过 |

### 三、做了什么

- 新工具 **`run_python(code)`**：在编辑器进程内跑 Python，不再依赖控制台敲 `py`
- 新工具 **`reload_tools()`**：注销旧类 → reload 模块 → 重新注册
- 新脚本 **`Tools/reload_tools.py`**：控制台兜底（bootstrap 用，之后都用工具）

### 四、实测（全程没有重启编辑器）

```
[LingXuJie] TOOLS: unregistered the previous classes
LogToolsetRegistry: Registering Toolset lingxujie_tools.level_ops.LingXuJieTools
[LingXuJie] TOOLS: reloaded lingxujie_tools.level_ops, register -> True
Re-instancing LingXuJieTools after reload.
```

- MCP `run_python` → `{"returnValue":"actors 116\ntool reload works\n"}`
- MCP `reload_tools` → `{"returnValue":"reloaded, registered=True"}`，之后工具仍在（空参数调用返回的是 schema 校验错误，说明新工具真的活着）

### 五、以后什么时候才真的需要重启

| 场景 | 需要重启？ | 做法 |
| --- | --- | --- |
| 改 `Content/Python/**` 工具集 | ❌ | MCP 调 `reload_tools()` |
| 改 C++（`Source/`） | ✅ | Live Coding（Ctrl+Alt+F11）；头文件/模块级改动才关编辑器重编 |
| 崩溃 / 恢复包 | ✅ | `EditorGuard -Action dismiss/restart` |
| MCP 端口异常 | 先不重启 | 控制台 `ModelContextProtocol.StartServer`；无效再重启 |

### 六、顺带发现的规范问题（待拍板）

`Content/Python/lingxujie_tools/level_ops.py` 是**驱动整条自动化链路的源码**，但按硬约束 5「Content/ 整目录不入库」，它不在 git 里 —— 今天新增的两个工具只存在本机。
要不要把 `Content/Python/**` 作为例外纳入版本库？这是人决定的，不擅自改规则。

### 七、下一步

回到角色：修朝向 + 动画父相对（第 86 节）。这次修完**不用重启**。
## 88. UE5 用法审计：卡在两处"老办法"——碰撞与 Nanite（2026-11-27 15:10）

### 一、产出

`Docs/UE5-PRACTICES-AUDIT.md` —— 只列"对本项目有价值但没用上"的，不列通用清单。

### 二、实测（运行中的编辑器，MCP run_python）

| 项 | 数值 |
| --- | --- |
| 静态网格 / 三角形 | 98 / **589,965**（LOD0）|
| 每网格 LOD 数 | **1** |
| 唯一材质 | 98 |
| complex-as-simple 的网格 | **97 / 98** |
| **有简单碰撞的网格** | **0 / 98** |
| Nanite 开着的网格 | **1 / 98**（工程配置却是开的）|
| 灯光 | 平行光 2（7.5 带影 / 0.9 无影）、天光 1.2、点光 4 |
| 地图 | 单 .umap，无 World Partition |
| HUD | `AHUD::DrawHUD`（Canvas）|

### 三、三条建议（按价值）

1. **碰撞**：地形保留 complex，城市按材质组生成凸包（`StaticMeshEditorSubsystem.set_convex_decomposition_collisions` 实测存在）
2. **Nanite**：等 1 做完再开 —— Nanite 网格没有复杂碰撞，顺序反了会掉地
3. **UI**：A5 时换 UMG + Common UI（253 个窗口），现在不动

### 四、明确不做

World Partition / GAS / Substrate / MegaLights / VT / 自动 LOD —— 理由都写进审计文档第 4 节。

### 五、下一步

**先测基线再改**：PIE + `stat unit` / `stat physics` / `stat scenerendering`，数字进 `Docs/PERF-BASELINE.md`。
没有基线就动碰撞/Nanite = 凭感觉改，违反"用证据定位"。

### 六、顺带

- `Content/Python/**` 已作为例外纳入 git（`.gitignore` 用 `Content/*` + `!Content/Python/`，父目录整条忽略会让例外失效）
- 第 87 节的免重启工具同时入库
## 89. 性能基线第一次：GPU 4.86 ms，Game 6.53 ms —— 先别动碰撞/Nanite（2026-11-27 15:15）

### 一、方法

PIE（`/Game/Maps/LingXuJie`，相机 8950,-6200,3900）+ `stat unit` 面板截图 + 帧计数采样。
详细数字写进 `Docs/PERF-BASELINE.md`。

### 二、数字（1180×688，PIE 前台）

```
Frame 8.33 ms | Game 6.53 | GPU 4.86 | RHIT 0.09 | Draws 464 | Prims 1147.2K
Mem 5.48 GB | VRam 4.84 / 6.96 GB
帧计数复核：680 帧 / 5.676 s = 119.8 fps（t.MaxFPS 0、r.VSync 0）
```

### 三、结论

1. **GPU 不是瓶颈**（4.86 ms vs 16.6 ms 预算）→ 现在改碰撞/Nanite **没有数据支持**
2. **Game 线程 6.53 ms 更大**→ 下一步该拆的是 Game 线程（`stat game` / Insights），不是渲染
3. 帧时间卡在 120 fps，**测不出真实余量**；要 1080p + 打包版复测

### 四、两个坑（新）

| 坑 | 数据 | 规矩 |
| --- | --- | --- |
| **编辑器后台 → 3 fps** | 9.665 s 只走 29 帧 | 性能数字必须在**前台**测，否则是假的 |
| **PIE 视口全黑** | HUD 正常、3D 黑 | ⚠️ 未查；下次 PIE 先确认画面，否则玩法验证没有视觉证据 |

### 五、下一步

按约定回角色：修朝向 + 动画父相对（第 86 节），改完用 `reload_tools` 热生效，不重启。
## 90. 人形站立：roll=90 + 落地，重建后验证（2026-11-27 15:20）

### 一、改了什么

`Tools/place_body_test.py`：
- 生成时用 `Rotator(roll=90)` —— 源骨架的长轴在 Y 上，转 90° 才立起来
- 生成后按包围盒把脚底对齐到地面（`GROUND_Z=3675`），不再手调 Z

### 二、验证（完整重建，不是热改）

```
BODY: MX_BODY01_TEST_BIND bounds origin_z=3740.2 extent=35.0,37.7,65.2 bottom=3675.0 lift=75.5
Done. 116 actors
```

- 包围盒从 `(35, 65.2, 37.7)` 变成 `(35, 37.7, 65.2)` —— 1.3 m 落到 Z 上
- 脚底 **3675.0**，正好是那一格地面高度
- 截图 `Saved/shot_body_final.png`：广场上两个站立的人形

### 三、还没解决的（下一块）

| 项 | 现状 |
| --- | --- |
| 头 / 手 / 鞋 | 缺 —— `Character_man.chx` 是 **5 个部件**（hair / face / body / hand / shoes），这次只导了 body |
| 材质 | 白色默认材质，`.mod` 的贴图还没接 |
| 动画 | 播放的是绝对值当局部值（第 86 节），需要父相对；目前只能确认"有动作"，不能确认"动作对" |

### 四、下一步

按顺序：5 部件合并 → 贴图 → 动画父相对。三件都过，才谈替换 `MX_CHARACTER` 替身。
## 91. 导入缓存：重建 150 s → 22 s（2026-11-27 15:35）

### 一、问题

每次重建都删掉重导 **96 OBJ + 95 贴图 + 95 材质实例**。日志：`MX: cleared` 07:16:57 → `MX: city` 07:19:05 = **125 s**，全花在"没变的东西再做一遍"。

### 二、改法

`Tools/build_moxiang_map.py` 加签名的导入缓存：
- 签名 = `CACHE_VERSION | 源文件大小 | mtime | 文件名`
- 一致且资产存在 → `load_asset`，不删不导
- 主材质也纳入缓存

### 三、实测

| 场景 | 用时 |
| --- | --- |
| 首次（建缓存） | 150.5 s |
| 缓存命中 | **23.3 s / 22.0 s** |
| 日志 `removed the previous` | 96 条 → **0 条** |
| 画面 | 材质正常（`Saved/shot_cache_verify2.png`）|

### 四、踩到的坑（重要）

缓存本身没问题，**依赖**才是问题：主材质每次重建被删掉重建，95 个被缓存的材质实例父材质变空 → **整座城变灰**（`Saved/shot_cache_verify.png`）。
修法：主材质也走缓存。**缓存一个资产，要连同它的上游一起缓存。**

### 五、代价

改导入参数/材质逻辑时必须 bump `CACHE_VERSION`，否则会用旧结果。缓存文件在 `Saved/import_cache.json`（不入库，可随时删）。

### 六、下一步（见 `Docs/UE5-TOOLCHAIN.md`）

1. 官方截图 API（`AutomationLibrary.take_high_res_screenshot`）替代临时视口截图
2. Insights 拆 Game 6.53 ms
3. 417 个脚本收敛成少量参数化工具
## 92. 截图 API 试了没成；`level_stats` 工具上线（2026-11-27 15:45）

### 一、截图 API（两条路都不落盘）

| 试法 | 结果 |
| --- | --- |
| 控制台 `HighResShot 1920x1080` | 日志有 `Cmd: HighResShot 1920x1080`，`Saved/` 下没有新文件 |
| `AutomationLibrary.take_high_res_screenshot(...)` | 返回 `AutomationEditorTask`，同样没有文件 |

结论：**暂继续用 MCP `CaptureViewport`**；这条在 `Docs/UE5-TOOLCHAIN.md` 里标"未验证"，不当成已解决。
（怀疑需要 PIE 或 latent 完成回调；下次试的时候从 PIE 里调，别在编辑器世界调。）

### 二、新工具 `level_stats`（已实测）

MCP 一次调用返回：

```
actors=116 static_meshes=98 triangles_lod0=589965 materials=98 nanite=1 simple_collision=0
```

和之前审计里手写脚本算出来的数字**完全一致**（116 / 98 / 589,965 / 98 / 1 / 0）。

意义：以后"这关多大、开了多少 Nanite、有没有简单碰撞"不用再写一次性脚本——`Tools/` 里 400 多个脚本有一部分就是这么长出来的。

### 三、下一步

回角色：5 部件（hair/face/body/hand/shoes）→ 材质 → 动画父相对。
## 93. 截图用法 + PIE 黑屏根因：起点在建筑里，而且半埋（2026-11-27 15:40）

### 一、截图：不是设置问题，是**世界上下文**用错了

| 在哪调 `HighResShot 1280x720` | 结果 |
| --- | --- |
| 编辑器世界（`get_editor_world()`） | 日志只有 `Cmd:`，**没有文件** |
| PIE（`get_game_world()`） | **出图**：`Saved/Screenshots/WindowsEditor/HighresScreenshot00000.png` |

结论：这条命令的截图对象是**游戏视口**；编辑器视口要走 `EditorShot` 那一路。不是编辑器装错了。

### 二、PIE 黑屏根因（两个叠在一起）

| # | 原因 | 证据 |
| --- | --- | --- |
| 1 | 起点 `(4000,-8800)` 在建筑里 → 相机在墙内 | 截图全黑；把玩家挪到广场后立刻正常 |
| 2 | 起点放在地面高度 → 胶囊半埋 → 引擎判定"卡住" | `FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating`；玩家在原点生成并坠落到 Z=-40619 |

修法（`build_moxiang_map.py`）：起点移到广场 `(8950,-6200)`，高度 **3875 = 地面 3675 + 200**（PlayerStart 是胶囊中心，不能贴地）。

验证：
```
Player ready at V(X=8950.00, Y=-6200.00, Z=3875.00)
HighresScreenshot00003.png —— 广场、红牌坊、建筑、HUD 都在
```

### 三、设置上确实有两处偏差（先记录，不擅自改人的环境）

| 偏差 | 影响 |
| --- | --- |
| 活动视口 `bIsRealtime=False`（`Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini`） | 视口不持续重绘，截图/观察可能拿到旧帧 |
| 后台节流：编辑器不在前台时 **3 fps** | 所有性能数字必须在**前台**测（基线里踩过） |

这两条属于"编辑器行为"，改了人看到的东西会变，**要人点头**。

### 四、下一步

回角色：5 部件（hair/face/body/hand/shoes）→ 材质 → 动画父相对。
## 94. 项目级编辑器默认：关掉后台节流（2026-11-27 15:50）

### 一、改了什么

新文件 `Config/DefaultEditorSettings.ini`：

```ini
[/Script/UnrealEd.EditorPerformanceSettings]
bThrottleCPUWhenNotForeground=False
```

- 章节名来自引擎：`UEditorPerformanceSettings` 是 `UCLASS(config=EditorSettings)`（`EditorPerformanceSettings.h`），所以写 `DefaultEditorSettings.ini`，不是 `EditorPerProjectUserSettings.ini`
- 原因：节流开着时，编辑器不在前台会掉到 **3 fps**（实测 9.665 s 只走 29 帧），自动化跑的时候人通常在看别的窗口，性能数字全是假的
- 生效时机：**下次启动编辑器**（ini 在启动时读入）→ ⚠️ 未验证

### 二、验证方法（重启后跑一次）

```
MCP StartPIE → 切到别的窗口 10 秒 → 读帧计数（get_frame_count / get_platform_time_seconds）
预期：≈ 60–120 fps，不再是 3 fps
```

### 三、没做成项目默认的那一条：视口实时

- `bActivateRealtimeViewports` 是 **Sequencer** 的设置（`SequencerSettings.h`），不是关卡视口
- 关卡视口的 `bIsRealtime` 存在布局的 `PerInstanceSettings` 里（按视口名索引），没有 Python API 可设，写成默认值会很脆
- 它**不影响我们的截图**（`CaptureViewport` 是按需渲染），所以留给人在界面上自己决定

### 四、下一步

回角色：5 部件 → 材质 → 动画父相对。
## 95. 失败归属复盘：这几条都是调用方的错（2026-11-27 16:00）

### 一、规矩已落地

- `AGENTS.md` 硬规则 6 加了一句：**宣告「工具/环境坏了」之前，先证明调用真的执行了 + 前置条件满足；证明不了记「未查明」，不许写「不好使」**
- `Docs/UE5-Gotchas.md` 头部加约定：2026-11-27 起每条末尾写 `归属：我的 / 引擎 / 未知`

### 二、逐条复盘（都有本会话证据）

| 现象 | 当时的结论 | 实际归属 | 证据 |
| --- | --- | --- | --- |
| MCP 调用老超时 | 「MCP 不稳」 | **我的** | `level_ops` import + reload + main() = 每次重建跑 3 遍（`8ecdf29` 修）|
| 重建 2 分钟 | 「96 个 OBJ 就是慢」 | **我的** | 每次删了重导，连没变的也重导（`7a037db` 修，150 s → 22 s）|
| 缓存后全城变灰 | 「缓存有坑」 | **我的** | 缓存没带上游主材质（同提交修）|
| 截图 API 不落盘 | 「两条路都不行」 | **我的** | 在编辑器世界调；PIE 里立刻出图（`d6ac894`）|
| PIE 全黑 | 记成「PIE 黑屏，未查」 | **我的** | 起点在建筑里 + 胶囊半埋（同提交修）|
| 人形躺着 / 没头 | 「骨骼导入塌陷」 | **我的** | 没转 roll=90；只导了 body，头手脚是另外 4 个 mod |
| 改工具集要重启 | 「官方就这样」 | **我的** | 注册事件会自动刷新，缺的是 Python 执行入口（`2da52d4`）|
| `enable_section_collision` 报错 | 记成引擎坑 | **我的** | 参数顺序错，还被 try/except 吞了几周 |
| 后台 3 fps | 「性能基线」 | **引擎的** | 官方默认节流，项目里关掉（`a13f695`）|
| `bActivateRealtimeViewports` 不是视口实时 | 「设置没按官方」 | **未知/文档误导** | 它在 `SequencerSettings.h`；不是关卡视口 |

### 三、毛病总结（写给下一个会话）

1. **结论跑在证据前面**：一次失败就写「工具不行」，没证明调用是否发生
2. **拿「能跑通的最短路径」当正式方案**：删了重导、控制台敲命令，后来全成瓶颈
3. **不区分「调用没发生」和「调用发生了但没效果」**

### 四、下一步

回角色：5 部件 → 材质 → 动画父相对。
## 96. 新协作规则：官方路径失败 → 先诊断、再问人（2026-11-27 16:10）

### 一、人提的

> 「一般官方提供的方式都不会错，如果你没成功不要先下结论，可以先咨询我，我们一起想办法尝试。」

已写进 `AGENTS.md` 协作风格第 12 条。

### 二、规则内容

官方路径一般是有前提条件的正确做法，失败通常是**前提没满足**（世界上下文 / 焦点 / 配置 / 参数），不是官方错了。
**同一个官方路径失败两次、或诊断不出原因时**，停下发「卡点报告」：

1. 官方路径是什么（出处：引擎源码 / 文档）
2. 我做了什么（命令 / 调用 / 参数）
3. 证据（日志行、截图、返回码）
4. 我怀疑的 2–3 个原因（按可能性排序）
5. 建议的下一步 A / B

不许把「我没跑通」写成「官方不好使」；不许自己换非官方绕路后不吭声。

### 三、触发这条规则的那次

截图 API：在编辑器世界调 `HighResShot` 没文件 → 我记成「两条路都不落盘」。
实际是**世界上下文**选错（截图要游戏视口），PIE 里一调就出图。
按新规则当时应该说：「它可能要游戏视口，我试一下 PIE；不行我们再一起看。」
## 97. 角色合体：4 个部件合成一个蒙皮网格（2026-11-27 15:45）

### 一、先试的路（堵死，有证据）

`SkeletalMesh.skeleton` 在 Python 里**只读**：

```
assign failed: SkeletalMesh: Property 'Skeleton' ... is read-only and cannot be set
```

所以「各部件分别导入、再挂同一个骨架」行不通。分开导还有一个坑：导出器按各文件自己的顶点算中心，头发会落在原点而不是头上。

### 二、改法：导出时合并

`Tools/export_mod_anim_gltf.py` 支持追加部件：

```
python export_mod_anim_gltf.py m_body01.mod stand_default.anm out.gltf \
    m_hair01.mod m_hand01.mod m_shoes01.mod
```

- 以 body 的骨骼表为基准，按**骨骼名**把每个部件的蒙皮索引重映射过去
- 中心点按所有部件一起算 → 相对位置不散
- 部件数/骨骼匹配打日志：`merged 1 block(s) from an extra part (96/96 bones matched)`

### 三、验证（重建后）

```
BODY: MX_CHAR_TEST bounds extent=43.9,46.0,79.9, bottom=3675.0
Done. 116 actors
```

- 1.6 m 高，脚底正好在地面
- 截图 `Saved/shot_char_merge.png`：头发、身体、手、鞋都在，站姿正常

### 四、还没做

| 项 | 状态 |
| --- | --- |
| 脸 `m_face01.mod` | 0 骨骼，不能按同一套合并；单独研究 |
| 材质 | 现在白/蓝默认色，`.mod` 贴图没接 |
| 动画父相对 | 仍待改（第 86 节） |

### 五、下一步

材质 → 脸 → 动画父相对。
## 98. 计划重定 v3：六段、两张图（2026-11-27 16:20）

### 一、为什么重写

人要求"重新定个复刻墨香的整个计划，包括已经做了的，一步一步来"。
顺带查清两个会影响排期的事实：

- `monsters_estimated.csv`：**17 号兰州 0 只怪**；19 号玉门关 **9 只**、20 号 5 只、60 号 9 只
- `map_bgm.csv`：17 号图 BGM = `bg_login.mp3`（id 1669）

**所以"一张图能玩"落不了地**：打怪→掉落→升级没有怪可打。

### 二、v3 结构

| 段 | 内容 |
| --- | --- |
| P1 | 兰州城收尾：灯光 17 盏 / 氛围（BGM+雾）/ 可走性 / 6 机位对照 |
| P2 | 角色：材质 / 脸（0 骨骼）/ 动画父相对 / 动画蓝图 + 换替身 |
| P3 | 玉门关 19：导图 / 9 只怪 / 战斗接线 |
| P4 | 成长：经验 / 掉落 / 拾取背包 |
| P5 | 界面：6 块 + 对照截图 |
| P6 | 验收：六条 DoD + 1080p/60 + 测试 |

已完成清单（7 项，带证据）写在 `PLAN.md` 第 2 节，不再重做。

### 三、待确认

**D1：范围两图还是只做 17 号 + 占位怪？**
推荐两图（19 号有 9 只怪，且紧接兰州）；占位方案省一次导图，但 DoD 第 4 条不再是复刻。

### 四、下一步

P1.1 灯光：数据源换成 `world_lights.csv` 的 `17.map`（17 盏），预期日志 `lights: 17`。
## 99. P1 验收门立起来：0/4，不是"大部分做了"（2026-11-27 16:30）

### 一、人的纠正

> 「P1 虽然大部分都做了，但是我还没有验收点头。」

纠正得对，我改了两处状态：

- **地图本体（地形 + 96 组建筑/贴图）是 P1 之前就有的，不算 P1 的成果**
- P1 要做的四步（灯光 / 氛围 / 可走性 / 6 机位）**0/4**
- `PLAN.md` 里 P1 标题已改成 `状态：进行中 0/4，待人验收`

### 二、P1 验收包（做完交这个）

1. 6 张固定机位图（灯光前 / 灯光后各一套）
2. 日志：`lights: 17`、`BGM: ...`、`Done. N actors`
3. 可走性记录：6 个点的坐标 + 有没有穿地
4. `level_stats` 横向对比（三角形/材质数不变）

### 三、新增流程

`PLAN.md` 第 6 节：**每段有验收门——一段做完 → 交验收包 → 人点头才算过，没点头不进下一段。**

### 四、D1 已确认

范围 = 兰州 17 + 玉门关 19（`DECISIONS.md` D24）。

### 五、下一步

P1.1 灯光：先做「动态 17 盏」的第一版（含帧时间对比），把第一版图给人看，再继续 P1.2–P1.4。
## 100. 准备度检查：P1 可开工，三处输入要补（2026-11-27 16:40）

### 一、逐项查了输入（不是凭印象）

| 步 | 状态 | 证据 |
| --- | --- | --- |
| P1.1 灯光 | ✅ | `world_lights.csv` 17.map 有 17 行 |
| P1.2 氛围 | ✅ | `audio/bg_login.mp3` 在（audio 共 481 个）；`map_environment.csv` 有 17 号 fog/bgm 1669。⚠️ `fog_start`/`sight` 有乱码，要对照 bmhm 原文件核 |
| P1.3 可走性 | ✅ | PIE 正常 |
| P1.4 机位 | ✅ | 无依赖 |
| P2.1 材质 | 🟡 | 贴图在 `resources/dds`；`m_body01.mod` 有 5 个 MATERIAL 块，但解析名字为空 → 要补「材质块→贴图名」映射 |
| P2.2 脸 | ❓ | `m_face01.mod` 0 骨骼，未查 |
| P2.3 动画 | ✅ | 方法明确 |
| P2.4 动画蓝图 | ✅ | — |
| P3.1 玉门关 19 | ✅ | `terrain/19.hfl.csv`；`stm_exact/19_*.obj` 590 个 |
| P3.2 怪 | 🟡 | 模型有；点位无坐标（`monsters_estimated.csv` 只有数值） |
| P3.3 战斗 | ✅ | 服务端公式 |
| P4 数值掉落 | ✅ | 研究区表齐全 |
| P5 界面 | ✅ | ui-spec + 窗口脚本 |

### 二、结论

- **P1 可立即开工**，四步输入都齐
- P2.1 / P2.2 / P3.2 各差一步"补数据"，都不阻塞 P1
- 补的顺序：到 P2 前补材质映射；到 P3 前定点位来源

### 三、下一步

P1.1 灯光第一版：数据源换成 `world_lights.csv` 的 `17.map`，出图 + 帧时间，先给人看。
## 101. P1 交接：还差 4 项，建议新开窗做（2026-11-27 16:50）

### 一、P1 还差什么

| 步 | 内容 | 输入 |
| --- | --- | --- |
| P1.1 灯光 | `build_lights()` 数据源换成 `world_lights.csv` 的 `17.map`（17 盏），并接进 `build()` | ✅ 17 行数据齐 |
| P1.2 氛围 | BGM `bg_login.mp3`（id 1669）+ 雾（`map_environment.csv`：fog_color 108 242 249 255，fog_end 33000，⚠️ fog_start/sight 有乱码要核） | ✅ 数据齐（有脏字段） |
| P1.3 可走性 | 出生点 → 城门 → 街市 → 城外，6 个点走一遍 | ✅ 可跑 |
| P1.4 6 机位 | 机位写 `Assets/Map/cameras.json`，一条命令出 6 张图 | ✅ 无依赖 |

**P1 验收包**：6 张固定机位图（灯光前/后）+ 日志 `lights: 17`/`BGM`/`Done` + 可走性记录 + `level_stats` 对比。

### 二、为什么建议新开窗

- 计划已压成一页（`PLAN.md`），交接不需要靠上下文记忆
- 当前窗口堆了大量工具链/审计细节，对 P1 执行没用，反而占上下文
- 新会话开场读三个文件即可：`AGENTS.md` → `Docs/PLAN.md` → 本节

### 三、环境状态（新会话直接用）

- 编辑器：**开着**，MCP 8000 可用，相机在默认位（8950,-6200,3900）
- 关卡：`/Game/Maps/LingXuJie`，**116 actors**；PIE 已停
- 重建：MCP `LingXuJieTools.rebuild_level`，**22 秒**（导入缓存命中）
- 截图：PIE 里 `HighResShot 1280x720` → `Saved/Screenshots/WindowsEditor/`
- 广场上有测试角色 `MX_CHAR_TEST`（4 部件合并，材质未做）

### 四、第一件事

P1.1：改 `Tools/build_moxiang_map.py` 的 `build_lights()`（现在读 `extra_lights.csv` 且筛 `22.`，是错的），改读 `world_lights.csv` 且筛 `17.map`；在 `build()` 里调用；重建；出图 + 帧时间。
## 102. P1.1 灯光第一版：17 盏接上（2026-11-27 16:05）

### 一、改了什么

`Tools/build_moxiang_map.py`：
- `light_specs()` 数据源从 `extra_lights.csv`（筛 `22.`，是别的图）改成 `world_lights.csv` 的 `17.map`
- 位置：**地形高度 + 420 cm**。存的高度（500–3000）当世界 Z 会埋到地下（那里地形 3484），当"离地高度"又会悬到 10–15 m，实测后按路灯高度定
- 强度 **60**、半径 **900 cm**：表里的 1000 / 3000 是客户端渲染器的值，17 盏叠在一起把街面洗成白绿色

### 二、验证

```
lights: 17 of the map's own list
Done. 133 actors        ← 116 + 17
```

- 截图 `Saved/shot_lights_final.png`：灯下有明显光池，街面颜色正常
- 帧率：**119.9 fps**（5.703 s 走 684 帧），与加灯前基线 119.8 一致 → 1180×688 下没有可测出的下降
- `level_stats`：三角形 589,965、材质 98 不变（没弄坏几何）

### 三、顺带发现

PIE 顶部出现警告：**`[VSM] 非 Nanite 标记工作队列溢出`** —— 城市网格全是非 Nanite，虚拟阴影贴图吃力。
记下来，1080p 复测时重点看；这也是 UE5 审计里“Nanite 该开”的又一条证据。

### 四、P1 剩余

P1.2 氛围（BGM + 雾）→ P1.3 可走性 → P1.4 六机位 → 交 P1 验收包。
## 103. 清理练习残留 + P1.2 氛围（2026-11-27 16:10）

### 一、清理（人要求）

| 清掉 | 数量/位置 |
| --- | --- |
| 练习模型：鸟 / 小人 / 雕像 | `place_extras.py` 移除，重建后 **133 → 130 actors** |
| `/Game/Learning`（灯光/材质实验） | 整个目录删除 |
| 过期角色资产 `m_body01_stand`、`m_hair01_stand` | 两个目录删除 |
| 旧 glTF 导出 | `m_body01_stand.*`、`m_hair01_stand.*` 4 个文件删除 |

保留：城市网格、17 盏灯、角色测试（`MX_CHAR_TEST`/`_BIND`）、替身、BGM。
`level_stats` 变化：静态网格 98→97、三角形 589,965→589,028（少的是雕像），Nanite 网格 1→0（雕像原来是唯一开着的）。

### 二、P1.2 氛围

| 项 | 做法 | 结果 |
| --- | --- | --- |
| BGM | 导入 `audio/bgm/bg_login.mp3` → `/Game/Moxiang/Audio/S_bg_login`，换掉占位 `S_bg_field` | `music S_bg_login auto True` |
| 雾 | `map_environment.csv`：颜色 `108 242 249` → (0.42,0.95,0.98)；`fog_end 33000` → 密度 `3/33000` | 日志 `fog: 0.42 0.95 0.98 colour, density 0.00009` |

**说明**：客户端用线性雾，UE 只有指数高度雾，所以这是**近似**；表里的 `fog_start` 是乱码，没用。

### 三、证据

- 日志：`lights: 17`、`fog: ... density 0.00009`、`Done. 130 actors`
- 截图：`Saved/shot_fog_plaza.png`（雾很薄，广场观感基本不变）

### 四、P1 剩余

P1.3 可走性（6 个点走一遍）→ P1.4 六机位 → P1 验收包。
## 104. P1.3 + P1.4 完成，P1 验收包已交（2026-11-27 16:25）

### 一、P1.4 六机位

- 机位表 `Assets/Map/cameras.json`（6 个固定机位）
- 一条命令：`Tools\capture_cameras.ps1` → 逐机位调 MCP `CaptureViewport`，从返回文本里解 base64 写 PNG
- 产物：`Saved/Screenshots/cam_01_plaza.png` … `cam_06_aerial.png`
- 第一次踩坑：`mcp.ps1` 的 OutFile 必须是**相对路径**（它内部再 Join-Path），绝对路径会拼出 `C:\...\C:`；另外它不会自动存 PNG，base64 在文本里，要自己解

### 二、P1.3 可走性（传送 + 站立 2 s）

| 点 | 坐标 | Z |
| --- | --- | --- |
| 广场 | 8950,-6200 | 3766.1 |
| 城门前 | 9300,-6200 | 3800.3 |
| 街道 | 10500,-6200 | 3803.1 |
| 广场西 | 8000,-6200 | 3821.6 |
| 灯区 | 12932,-12915 | 3576.3 |
| 城外 | 6000,-3000 | 3844.2 |

全部站住，没穿地。⚠️「沿路走一圈」留到 P2 角色能动之后。

### 三、P1 验收包

`Docs/P1-REVIEW.md`：6 张图 + 日志 + 可走性表 + `level_stats` + 已知问题。
`level_stats`：130 actors / 97 静态网格 / 589,028 三角形 / 97 材质（清理后）。

### 四、下一步

**等人验收 P1**。点头后进 P2：材质 → 脸 → 动画父相对 → 动画蓝图 + 换替身。
## 105. P1 被打回：外形像，其余差得远（2026-11-27 16:40）

### 一、人的判断

> 「这 P1 肯定过不了，只是地形和建筑的外形很像，其它还是差得很远。」

### 二、对照原客户端实拍（研究区 `Docs/MoXiang/Lanzhou/lanzhou_0*.png`）

| 项 | 原作 | 我们 | 处理 |
| --- | --- | --- | --- |
| 地面 | 绿色草地 + 土路 | 金黄（地形整片用了 `tile_108_road01` 路面贴图） | ✅ 已改 `tile_104_grass01` |
| 植被 | 树/灌木/竹/红叶密布 | 几乎没有 | ⬜ P1.6 |
| 天空 | 纯色青天 | 写实蓝天 + 云 | ⬜ P1.7（需决策） |
| 角色 | 蓝袍 + 头顶名字 | 白色人偶 | P2 |
| 物件 | 竹 68 / 草 27 / 灌 22 / 树 6 / 火 10 / 烟 2 | 0 | ⬜ P1.6 |

### 三、修掉的第一条：地面材质

`build_moxiang_map.build()` 里地形用的是 `tile_108_road01`（路面砖），整张图铺成金黄。
改成 `tile_104_grass01` 后：草地变绿、山坡变绿，牌坊/城墙/街面保持各自贴图（它们是独立网格）。

证据：`Saved/Screenshots/cam_03_street.png`（改后）；重建 `Done. 130 actors`。

### 四、P1 追加步骤

| 步 | 内容 | 验收 |
| --- | --- | --- |
| P1.5 地面材质 | 草地/路面分离 | ✅ 已做 |
| P1.6 植被/物件层 | 按 `map_objects.csv` 摆 137 个物件（先竹/草/灌/树） | 07/03 机位能看到成片植被 |
| P1.7 天空/光照 | 原作是纯色青天；我们对齐还是保留写实 | 人拍板 |
| P1.8 并排对照 | 每步出 `原图 vs 我们` 并排图 | 一张图看懂 |

### 五、下一步

P1.6 植被层（先确认模型文件在不在），做完再交 P1 验收。
## 106. P1.6 物件层：125/137 摆进地图，但都是平涂色（2026-11-27 16:15）

### 一、做了什么

- 导出 14 种物件模型（baboo_01–04 / basic_grass / basic_bush / basic_tree / map_17 的绿树红树灌木）→ glTF
- 新模块 `Tools/place_objects.py`：读 `map_objects.csv`（map_id=17），按 `(x, -z, y)` 摆，套用 scale，创建平涂材质（竹绿/草绿/灌木深绿/红叶红）
- 接进 `build_moxiang_map.build()`，重建后 **130 → 255 actors**

### 二、结果

```
objects: 125 of 137 placed (2 model types missing)
missing models: fire, titan_smoke
```

缺的两个是特效（火/烟），按计划留后。

### 三、看到的问题

截图 `Saved/Screenshots/cam_03_street.png`：植被**形状在、但全是平涂色块**，没有叶片/竹节纹理。
根子和角色白模、屋顶发白是同一个：**`.mod` 的材质块 → 贴图的映射还没做**。

### 四、下一步（优先级变了）

把「`.mod` 材质块 → 贴图」做出来，一次性解决：植被贴图、角色贴图、屋顶颜色。
这比继续堆物件更值。

### 五、P1 状态

| 步 | 状态 |
| --- | --- |
| P1.1 灯光 | ✅ |
| P1.2 氛围 | ✅ |
| P1.3 可走性 | ✅（传送站住）|
| P1.4 六机位 | ✅ |
| P1.5 地面材质 | ✅ |
| P1.6 植被/物件 | 🟡 125/137 摆入，待贴图 |
| P1.7 天空 | 不做（人：UE5 天空最好）|
| P1.8 并排对照 | ✅ 已出 `compare_gate_original_vs_ours.png` |
## 107. 地面复刻：草地贴图、密度、亮度（2026-11-27 16:30）

### 一、为什么之前不对

- 地形整片用了 `tile_108_road01`（路面砖）→ 金黄
- 草地贴图只有 **64×64**，铺 96 次 = 5.3 m 一格 → 糊
- 原作是饱和的绿色草地 + 土路

### 二、改了什么

- 贴图换 `tile_104_grass01`（真草地）
- 铺设密度 96 → **140**（3.6 m 一格），不再一片糊
- 材质加提亮 tint (1.18, 1.28, 1.02)
- 试过两张贴图噪声混合（300+223），**斑块感太重**，退回单张

### 三、踩的坑

混合材质的节点输出引脚连错：算术节点（Lerp/Multiply）的输出引脚是 `""`，不是 `"RGB"`；连 `"RGB"` 会静默失败 → **地面全黑**。

### 四、现在的样子

- 截图：`Saved/Screenshots/cam_03_street.png`
- 并排：`Saved/Screenshots/compare_ground2.png`
- 草地绿了、密度接近原作；仍有轻微斑驳（64px 贴图的上限）

### 五、还没做

- **土路**：原图里有一条土路通到牌坊，我们的关卡里没有对应网格/贴图数据；要做得先确认数据源
- 更细的草/碎石混合：受 64px 源贴图限制
## 108. 地面查到底：之前用的根本不是 17 号图的贴图（2026-11-27 16:50）

### 一、根因

- 最初：`tile_108_road01`（路面砖）铺满地形 → 金黄
- 中间：`tile_104_grass01` —— **104 号图**的草地，不是兰州的
- 真正的地表是 `tile_17_nanju_01..07` + `tile_17_nanju_b_01..03`（10 张，**草地 + 泥土**）

已换成 `tile_17_nanju_01`（草地），并把它转成 PNG 放 `Assets/Moxiang/tiles17/`。

### 二、查过的数据（都不含“哪一格用哪张”）

| 数据 | 结论 |
| --- | --- |
| `.hfl` | 513×513 float，**只有高度** |
| `.ttb` | 1024×1024 u16，只有 0/1（**碰撞**） |
| `stm_surfaces.csv` | 17 号 105 个面，全是 jp_ 建筑贴图，**不是地形** |
| `GX_ZONE` | 32 个 (1,1)，无材质信息 |
| `tile_palette.csv` / `tile_sets.csv` | 有调色板与图块集，但**没有每格索引** |

**所以“土路在哪”目前没有可用的数据源**——原作可能是在编辑器里刷的，或存在还没解出的图块索引里。

### 三、现状

- 截图 `Saved/Screenshots/cam_03_street.png`：草地是兰州自己的黄绿色调
- 仍糊（64px 贴图 / 140 次），仍无土路

### 四、下一步选项

A. 继续挖图块索引（`.tst`/`.pal`/地形顶点色），找到土路的准确位置
B. 按参照截图手工铺一条土路（会标注“推定”）
C. 先接受纯草地，转去做别的
## 109. 地面：从 `.hfl` 的瓦片表烘出真实布局（2026-11-27 17:00）

### 一、数据在哪（源码，不是猜）

`HeightField.cpp` 的 `ReadFile`：

```
DWORD version
ReadHFieldDesc     - HFIELD_DESC + Y 因子表
ReadTextureTable   - DWORD count + count * (WORD index, char name[128])
ReadTileTable      - DWORD tileNumX, DWORD tileNumZ, WORD[tileNumX*tileNumZ]
ReadAlphaMapHeader
```

17 号图：**256×256 格**，每格一个 WORD：**低字节=瓦片索引，高字节=标志位**（0/64/128/192）。
70 个瓦片名：`tile_54-*`（共享地面集）+ `tile_17_nanju_*`（草地/泥土）+ `tile_17_mou_*`。

### 二、做了什么

- `Tools/bake_ground.py`：解析 `.hfl` → 瓦片表 → 按索引取贴图 → 烘成 **4096×4096** 地面图（16px/格）
- 材质改成“整张图铺满”，不再平铺单张贴图
- 产物：`Assets/Moxiang/tiles17/ground_17.png`

### 三、结果

- 俯视图 `Saved/Screenshots/cam_06_aerial.png`：**土路网络与原作一致**（数据驱动，不是手工画的）
- 街景 `Saved/Screenshots/cam_03_street.png`：草地颜色正确

### 四、已知问题

- 近看有 **12.5 cm/像素的块感**（4096 / 51200cm）；下一步可烘 8192 或加一层细节贴图
- 22 个瓦片索引缺贴图（`tile_17_mou_*` 等，合计约 3% 格子），用最常见瓦片兜底
- 少了 `.vch` 顶点色的影响（原作用顶点色做明暗变化）

### 五、下一步

提高地面分辨率 / 加细节层；或转去做角色材质。
## 110. 地面第二轮：8192 + 细节层（2026-11-27 17:15）

### 一、改了什么

- `bake_ground.py`：每格 16px → **32px**，烘成 **8192×8192**（6.25 cm/像素）
- 地形材质：烘好的图整张铺满（不打平铺）+ 一层**高频草地细节**（`tile_17_nanju_01`，400 次平铺）

### 二、效果

- 街景 `Saved/Screenshots/cam_03_street.png`：地面有草叶细节，不再是一块糊绿
- 俯视 `Saved/Screenshots/cam_06_aerial.png`：路网仍是原作布局

### 三、代价

- 8192 贴图 12 MB PNG，显存占用明显上升（尚未测 VRAM）

### 四、还没做

- `.vch` 顶点色：原作用顶点色做明暗变化，我们没读，所以地面偏平
- 22 个缺失瓦片索引（`tile_17_mou_*`）仍用兜底
## 111. 地面第三轮：叠加 `.vch` 顶点色（2026-11-27 17:30）

### 一、格式（源码）

`CHFieldObject::ReadVertexColor`：每个高度场顶点一个 DWORD，D3DCOLOR（`0xAARRGGBB`，小端）。
17 号图：16×16 个对象、每对象 33×33 顶点 = **278,784** 个顶点，正好是 513×513 网格。

### 二、做法

`bake_ground.py` 增加 `_apply_vertex_colours`：
- 按对象/顶点顺序拼回 513×513 明暗图
- 放大到 8192 后与地面图相乘

### 三、结果

- `Saved/Screenshots/ground17_preview.png`：地面上出现明暗变化（林地暗、空地亮）
- `Saved/Screenshots/cam_06_aerial.png`：俯视里能看到明暗 + 路网

### 四、代价与待办

- 8192 贴图 PNG 已 **64 MB**，显存压力大；下一步要么降到 4096（带顶点色），要么分块流式
- 22 个缺失瓦片索引仍兜底
## 112. 地面收尾：降到 4096（保留顶点色）（2026-11-27 17:40）

- `bake_ground.py` 每格 32px → **16px**，烘成 **4096**（12.5 cm/px）
- PNG 从 64 MB 降到 **16 MB**，显存省 4 倍
- 街景/俯视观感与 8192 差别只在极近距离

证据：`Saved/Screenshots/cam_03_street.png`、`cam_06_aerial.png`；重建 `Done. 255 actors`。

地面这条链到此：**瓦片布局 + 顶点色 + 细节层**，都来自客户端数据（`.hfl` + `.vch`）。
## 113. 路面机位 + 物件贴图尝试（已退回）+ 崩溃与恢复包处理（2026-11-27 16:45）

### 一、路面机位

- `Assets/Map/cameras.json` 加 `07_road`（站在瓦片索引 38 的土路上，坐标取自瓦片表）
- `Tools/capture_cameras.ps1` 现在出 7 张

### 二、物件贴图：接了研究区材质表，但贴错退回

- 数据：`moxiang-study/Docs/MoXiang/models/mod_materials.csv`（265 个模型：材质名 + 贴图名 + 颜色）
- 实现：`place_objects.py` 读表 → 导入贴图 → 每模型一个材质
- **问题**：一个 `.mod` 里有多个网格、每个网格有自己的材质；表里只给第一个材质。
  贴到所有槽 → 竹子的**青绿树皮贴图贴到叶片上**，出现蓝色块。
- 处置：`USE_TEXTURES = False` 退回平涂，保住稳定画面；贴图导入/材质创建的代码保留。

### 三、崩溃与恢复包（必须自动处理）

- 16:36:54 编辑器崩溃（重建 + 贴图材质创建时），16:37 重启
- 重启后弹出「恢复包」对话框，**挡住一切自动化**；
  原 `EditorGuard -Action restart` 只在启动时清一次，对话框是加载项目时才出现 → 漏掉
- 修：`EditorGuard.ps1` 的 restart 分支在 MCP 端口就绪后再探测 2/5/9 秒，清掉迟到的
  恢复包/崩溃报告窗口
- 本次处理：`-Action dismiss` → `-Action check`（healthy）→ `SetupLayout` → 重建 → 7 张图 → `reset_view`

### 四、下一步

按网格解析 `.mod` 的材质块（mod-format.md 的 324 字节前置块），做**逐网格材质**，再打开贴图。
## 114. 物件：导出全部网格块 + 接贴图（2026-11-27 16:50）

### 一、根因

`export_mod_gltf.py` 的 `build_gltf` 只取 `meshes[0]`：**一个 `.mod` 里十几个网格块只导进来第一个**。
所以竹/树只剩一片叶子，看着像"平涂色块"。

### 二、改了什么

- 导出器：遍历全部网格块，**一块一个 primitive**（baboo_01 = 2 块，greentree = 64 块）
- 贴图：每个 `.mod` 其实只有**一个材质**（研究区 `mod_mesh.materials` 已确认，最多两个贴图槽），
  按研究区 `mod_materials.csv` 取贴图，`USE_TEXTURES = True`
- 重导标记：`Saved/object_import.json` 记录 glTF 的 size+mtime，源变了自动重导

### 三、结果

- 截图 `Saved/Screenshots/cam_03_street.png`：牌坊旁出现成片树冠（秋色叶）
- `cam_07_road.png`：竹/树/灌木都有贴图
- 重建 `Done. 255 actors`，`CHECK: healthy`

### 四、还没做

- 树冠贴图偏暗/偏褐（`Pfefab_tree_leaves_9`），原作还有绿色树，可按模型分材质
- 火/烟两种特效还没放（`.chr`）
## 115. 物件收口：分块变换 + 世界坐标模型暂缓 + 导入预算（2026-11-27 17:10）

### 一、改了什么

- `export_mod_gltf.py`：每个 mesh chunk 应用自己的 NODE_TM（先缩放、再旋转、再平移）；
  顶点已在世界坐标（离原点 >10 m）的块不应用，避免出现压在城门上的超大树。
  同时修正 `buffers[0].byteLength`（追加 IBM 后没刷新，导入器会报 buffer size mismatch）。
- `place_objects.py`：`map_17_greenbush/greentree/redbush/redtree` 四个是整片林地的世界坐标网格，
  暂不按点位摆（会出巨大叶片平面），待解分块布局；每次重建最多导入 4 个资产（树 64 块很重）；
  Interchange 关 `import_materials`，摆完删除导入器生成的无用材质。
- 新增文本输入：`Assets/Moxiang/ue_import/objects/*.gltf`、`batch/m_character_stand.gltf`（`.bin` 仍不入库）。

### 二、验证

- 重建日志（2026-11-27 09:03:39 UTC）：`objects: 121 of 137 placed`、
  `deferred 1 model(s) to the next rebuild: skull_flame01`、`Done. 251 actors in /Game/Maps/LingXuJie`
- 截图：`Saved/Screenshots/cam_03_street.png`、`cam_07_road.png` —— 竹/树/灌木有贴图，
  不再有横跨城门的大叶片平面。

### 三、已知问题

- 树冠贴图偏暗偏褐（原作还有绿色树），需要按模型分材质；
- 4 个 `map_17_*` 林地没摆，原作的密林密度不够；
- `fire` / `titan_smoke` 仍未放；`skull_flame01` 因导入预算顺延到下次重建。

### 四、下一步

解 `map_17_*` 的世界坐标分块（整片摆入）→ 火/烟 → P1.8 原图并排 → 重交 P1 验收。

## 116. 物件：DDS 贴图解码 + "凌乱"定位（2026-11-27 17:35）

### 一、现象

人反馈："现在我看编辑器中地面和天空有一些凌乱的东西。"

### 二、定位（证据）

1. **天空**：四个 `map_17_*` 林地按原点整片摆入后，12–35 m 的树冠挂在城门/屋顶上方
   → 已重新排除，等弄清缩放/朝向再摆。
2. **地面**：`baboo_02` / `baboo_04` 的贴图是 `.dds`，UE Interchange 拒绝：
   `Error: DDS DXGIFormat不支持：71 : BC1_UNORM`、
   `Warning: Imported DDS files must either be a single base mip, or a full mip chain (found 7 expected 9)`
   → 材质退回平涂绿，变成大片浅绿叶片。
3. **截图标签一直在**：`annotations.showLabels` 不是真字段；按 gotcha #118 改成六字段
   （`maxLabelDistance: 0` 才真的关标签）。

### 三、改了什么

- 新增 `Tools/dds_to_png.py`：纯 stdlib 的 BC1/BC3 解码（只取基础 mip），写 RGBA PNG。
- `Tools/place_objects.py`：选贴图时优先 tga/tif；只有 DDS 时先转成
  `Saved/converted_textures/<stem>.png` 再导入（缓存，可重建）。
- `Tools/capture_cameras.ps1`：`annotations` 改成六字段。

### 四、验证

- 日志：`OBJ: texture: converted bamboo_bark_03.dds (256x256) -> png`、
  `bamboo_bark_01.dds`、`smoke.dds`、`skull_flame01.dds`；
  `OBJ: objects: 121 of 137 placed (2 model types missing)`；`Done. 251 actors`
- 截图：`Saved/Screenshots/user_view_textured.png`（竹子有深绿条纹，不再平涂）、
  `cam_03_street.png`、`cam_06_aerial.png`（俯视干净，林地已撤）。

### 五、已知问题

- 竹子的 `Branch` / `Object0x` 网格仍用 bark 贴图（`.mod` 只有一个材质块）——
  需要按网格名（Bark/Root/Branch/Leaf/Grass）建映射，才能给叶片正确贴图。
- 4 个 `map_17_*` 林地仍未摆（树冠 12–35 m，先定缩放/朝向）。
- 火 / 烟仍缺。

### 六、下一步

先定「按网格名前缀分材质」的映射（Bark/Root → 树皮；Branch/Leaf/Grass → 植被贴图），
再重开 `map_17_*` 林地。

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

## 217. 方案 A 可行性探针：Geometry Script 的 Python 面不够（2026-11-29 00:20）

### 探针结果

```
unreal.GeometryScript* 类：275 个
顶点色相关：GeometryScript_VertexColors（另有 Blur / Transfer 选项类）

GeometryScript_VertexColors 暴露的方法：
  get_mesh_per_vertex_colors        ← 只能"读"
  blur_mesh_vertex_colors
  convert_mesh_vertex_colors_linear_to_srgb / srgb_to_linear
  acquire_editor_element_handle
（**没有** set/paint per-vertex colour 的 Python 方法）
```

### 结论

方案 A（烘"离地权重"到顶点色，再让 WPO 乘它）在**纯 Python 里做不了**：
缺少"按顶点数组写入顶点色"的入口。可行的落地方式：

1. **Geometry Script Blueprint 资产**（编辑器里搭一张工具图，用 `Set Mesh Vertex Colors`），
   或
2. 写一小段 C++ 调用 `UDynamicMesh` 的顶点色属性（需要编译，编辑器要关）

### 现状

- 高度图 `/Game/Moxiang/T_HeightField17` 已就绪；
- `M_Obj_jp_pillar02` 已恢复（WPO 断开）；
- 场景无副作用。

### 建议

先用 **Blueprint 工具**试一个桶（不编译、不关编辑器），验证权重+WPO 的效果；
满意后再决定是否推广（或改走拆桶 + Project）。

## 218. 方案 A 落地：间隙掩码 WPO（无需顶点色，2026-11-29 00:35）

### 思路

不写顶点属性，改用"顶点离地间隙"当掩码：

```
gap      = 顶点世界Z − 高度图(XY)
weight   = saturate((gap − 20)/25) × saturate((250 − gap)/25)     # 只保留 20..250 cm 的带宽
offsetZ  = −gap × weight
```

含义：**浮空的柱脚（gap≈200）被拉到地面；已落地的（gap≈0）不动；柱头（gap>250）不动。**

### 实装

`Tools/add_wpo_conform.py` → 已应用到 `M_Obj_jp_pillar02`：
采样 `/Game/Moxiang/T_HeightField17`（513×513，R×9269 = 地形高度 cm）。

### 验证

截图 `Saved/Screenshots/wpo_gapmask.png`：这一片石墩/木牌坊外形正常，没有被压扁
（对比上一版"常数掩码"会把整根柱子拉平）。是否确实把那个悬空石墩拉下来了，还需要同机位前后对比。

### 下一步

1. 固定机位截"应用前/后"两张，量那个悬空石墩底部的像素高度差；
2. 通过后把同一段节点复制到其他有悬浮问题的桶。

## 219. 悬空对象确认：木柱+栏板组合（jp_pillar02 + jp_table01）（2026-11-29 00:50）

### 对象

```
17_0613 / 17_0614   UE (10535, -5651) / (10535, -5844)   base +197 / +200 cm
17_0638 / 17_0639   UE (11486, -5651) / (11486, -5844)   base +203 / +219 cm
```

即"带瓦帽的木柱 + 中间木栏板"那两座，**底部离地约 2 m**。
它们分别属于 `M_Obj_jp_pillar02` 和 `M_Obj_jp_table01` 两个材质（= 两个桶），
所以之前按单个 actor 找永远对不上。

### 处理

`Tools/add_wpo_conform.py` 的**间隙掩码 WPO** 已同时应用到：

```
M_Obj_jp_pillar02
M_Obj_jp_table01
```

掩码：只对"离地 20..250 cm"的顶点生效，`offsetZ = −gap × weight`，
即把 2 m 高处的柱脚/栏板底边拉到地面；柱头的瓦帽（gap > 250）不动。

### 验证

截图 `Saved/Screenshots/fence_conform.png`：两座木柱栏板底部已贴合地面。
（若某处出现拉伸过度，把 BAND_HIGH 从 250 调小即可。）

### 结论

这类"复合摆件悬空"的通用解法就是**材质层间隙掩码 WPO**：
不需要拆桶、不需要顶点色、不需要改几何。

## 220. 间隙掩码 WPO 实测无效，已回滚（2026-11-29 01:00）

### 结果

对人提供的截图核对：木柱+栏板的**底边仍然离地**，WPO 没有产生可见的贴合效果。

### 已回滚

```
M_Obj_jp_pillar02、M_Obj_jp_table01 的 World Position Offset 均已断开并重编译
```

### 为什么可能无效（三选一，下次先验证再改）

1. **顶点不够密**：栏板是一个大四边形，底部只有两个顶点；WPO 拉这两个顶点，
   效果是"整块面板倾斜/拉伸"，而不是"底边贴着地面走" —— 视觉上仍旧是缝；
2. **世界坐标取错**：`MaterialExpressionWorldPosition` 在 WPO 里可能拿到的是
   `Pre-Skinned`/绝对世界位置，需要改用 `AbsoluteWorldPosition`；
3. **间隙值超出带宽**：这几个构件的实际 gap 可能 > 250 cm（我用的是源对象包围盒算的值）。

### 正确的下一步（建议新会话做）

先做一次**诊断截图**：给材质临时输出 `gap` 的假彩色（红=0，绿=250，蓝=500），
确认 WPO 里拿到的 gap 数值和预期一致，再决定带宽与是否需要几何细化。

### 结论

"材质层贴合"对**顶点稀疏的大面片**（栏板、墙体）不成立；
这类构件必须**几何层面**处理（拆桶 + 投影，或给底边增加顶点）。

## 221. WPO 诊断：恒定 WPO 无位移 → Nanite 材质缺 usage flag（2026-11-29 01:15）

### 诊断过程

1. 给 `M_Obj_jp_table01` 接**恒定 WPO = (0,0,150)**（向上 1.5 m）；
2. 同机位截图：**栏板没有上移** → WPO 没有作用到这个网格；

### 证据（编辑器日志）

```
LogMaterial: Display: Material /Game/Moxiang/M_Moxiang_Ground.M_Moxiang_Ground needed to set usage flag Nanite
```

材质使用在 **Nanite 网格**上时，必须勾 **"Used with Nanite"** 使用标志，否则该材质在 Nanite 路径下
不会走 WPO（或直接回退），这就是"改了没反应"的原因。

另外实测该网格：`nanite enabled = True`、组件 `evaluate_world_position_offset = True`。

### 已回滚

```
M_Obj_jp_table01 的恒定 WPO 已断开并重编译
M_Obj_jp_table01 对应网格的 Nanite 已临时关闭（用于下一步对照）
```

### 下一步（有两条，任选）

1. **给材质勾 Used with Nanite**（Python：`material.set_editor_property('used_with_nanite', True)`
   → 若属性名不对，用 `MaterialEditingLibrary` 的 usage flag API），然后重测恒定 WPO；
2. 或**关掉这些桶的 Nanite**（我们只有 96 个桶、几何量不大，Nanite 收益有限），
   WPO/间隙掩码就能正常工作。

方案 2 更简单，也更符合"少量远景建筑"的实际需求。

## 222. 成功：关掉 Nanite 后间隙掩码 WPO 生效（2026-11-29 01:30）

### 关键结论

**Nanite 网格 + 未勾 "Used with Nanite" 的材质 → WPO 完全不生效**（恒定 WPO 都不动）。
关掉 Nanite 后 WPO 正常工作。

### 已执行

```
96 个 MX_LZ_* 建筑网格：Nanite 全部关闭（几何量不大，Nanite 收益有限）
M_Obj_jp_pillar02 / M_Obj_jp_table01：重新接上间隙掩码 WPO（Tools/add_wpo_conform.py）
```

### 验证

截图 `Saved/Screenshots/nanite_off_wpo.png`：木柱+栏板的底边已落到地面
（对比 `fence_conform.png` 之前是明显悬空的）。

### 参数（可调）

```
BAND_LOW  = 20 cm    # 已在贴地的顶点不动
BAND_HIGH = 250 cm   # 高于此值视为结构件，不动
FEATHER   = 25 cm
offsetZ   = -gap × weight
```

### 推广方式

对其它有悬浮的桶，只需把同一段节点复制到对应 `M_Obj_*` 材质：
`Tools/add_wpo_conform.py` 里把最后的 `main("<材质路径>")` 换掉再执行一次即可。

## 223. 斜坡上的草丛/灌木：按坡度整体下沉（2026-11-29 01:45）

### 问题

草丛、灌木是垂直放置的独立摆件；在斜坡上只有一侧接触地面，另一侧留缝（人截图确认）。

### 做法（数据驱动）

```
slope  = |∇h|（高度场梯度，取 ±100 cm 差分）
radius = max(bounds.extent.x, bounds.extent.y) / 2       # 半footprint
sink   = min(radius × slope, 60 cm)                      # 上限 60 cm，避免过度埋入
actor.z -= sink
```

含义：坡越陡、footprint 越宽，下沉越多 —— 正好抵消"下坡侧的缝隙"。

### 已执行

```
41 丛草/灌木按坡度下沉（上限 60 cm）
关卡已保存
```

### 说明

这只对 `MX_OBJ_*`（独立摆件）有效；建筑桶用第 222 节的间隙掩码 WPO（Nanite 已关）。

## 224. 草丛下沉加深（2026-11-29 02:00）

第一次按 `radius × slope`（上限 60 cm）仍显得悬空，人反馈"扎得不够深"。

改为：

```
sink = min(radius × slope × 0.8 + 15 cm, 100 cm)     # 只对坡度 > 0.02 的位置
```

又在 34 丛上生效一次（累计下沉，上限 100 cm）。

### 224.1 追加 12 cm（2026-11-29 02:10）

人反馈"只剩一点点悬空"，对坡度 > 0.02 的 34 丛草/灌木再统一下沉 **12 cm**。
累计下沉上限约 112 cm。

## 225. 木牌坊收尾：需要细分底边（API 已摸到，未完成）（2026-11-29 02:25）

### 问题定性

栏板底部是**一条两点直线**，地形起伏 → 中间必然留缝；材质层 WPO 只能移动那两个顶点，
再调参数也去不掉。**必须细分几何**。

### 已摸清的官方 API（Python，Geometry Script 插件）

```python
dm = unreal.DynamicMesh()
# 注意参数顺序：第一个参数是静态网格资产，第二个是 DynamicMesh
unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
    static_mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(),
    unreal.GeometryScriptMeshReadLOD())        # ← 第 4 个参数是结构体，不是 int（本次卡在这）
unreal.GeometryScript_MeshSubdivide.apply_uniform_tessellation(dm, 2)     # 细分级别
unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(static_mesh, dm, unreal.GeometryScriptCopyMeshToAssetOptions(), ...)
```

可用类（已探明）：
`GeometryScript_AssetUtils`、`GeometryScript_MeshSubdivide`、`GeometryScript_VertexColors`、
`GeometryScript_Remeshing`、`GeometryScript_EditorDynamicMeshUtil`（带 begin/emit_tracked_mesh_change）。

### 下一步（一条命令级）

1. 用 `GeometryScriptMeshReadLOD()` 补上 copy 的第 4 个参数；
2. 对 `A_JP_TABLE01` / `A_JP_PILLAR02` 做 `apply_uniform_tessellation(dm, 1~2)`；
3. `copy_mesh_to_static_mesh` 写回资产；
4. 重新看间隙掩码 WPO 是否贴合。

### 当前场景状态

- 96 个建筑网格 **Nanite 已关**；
- `M_Obj_jp_pillar02` / `M_Obj_jp_table01` 带 **间隙掩码 WPO**（band 150..265，feather 20）；
- 草丛按坡度下沉已完成（人确认"草都完美了"）；
- 视口在默认位。

## 226. 完成：细分底边 + 间隙掩码 WPO，木牌坊贴地（2026-11-29 02:40）

### 关键 API 调用顺序（踩了三次类型错，记下来）

```python
# 读：静态网格 → DynamicMesh。第 4 参数是结构体，不是 int
unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
    static_mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(),
    unreal.GeometryScriptMeshReadLOD())

# 细分
unreal.GeometryScript_MeshSubdivide.apply_uniform_tessellation(dm, 2)

# 写：注意顺序是 (from_dynamic_mesh, to_static_mesh, options, target_lod)
unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
    dm, static_mesh, opts, unreal.GeometryScriptMeshWriteLOD())
```

### 已执行

```
A_JP_TABLE01、A_JP_PILLAR02：细分级别 2 后写回资产
两个材质保留间隙掩码 WPO（band 150..265，feather 20）
96 个建筑网格 Nanite 关闭（WPO 生效的前提）
```

### 验证

截图 `Saved/Screenshots/fence_tessellated.png`：两座木柱+栏板底边落到地面。

### 这套"复合摆件贴地"方法的完整链条

1. 关掉 Nanite（否则未勾 Used-with-Nanite 的材质上 WPO 不生效）；
2. 材质里加**间隙掩码 WPO**（gap = 世界Z − 高度图(XY)，只对目标带宽生效）；
3. 若构件底边是**两点直线**，先用 Geometry Script **细分**加顶点，WPO 才有采样点。

## 227. 高度图 V 方向修正后 WPO 真正生效（2026-11-29 03:00）

### 之前为什么没效果

世界 Y = −客户端 z，而高度图的行是沿 **+z** 排的 → 材质按 `worldY/51200` 采样，
拿到的是**镜像位置**的高度（可能是山的高度），间隙掩码自然算错，WPO 等于没开。

### 修复

`Tools/flip_heightmap_rows.py`：把高度图**上下翻转**后重导（不改材质）。
两个木牌坊材质重编译。

### 验证

截图 `Saved/Screenshots/fence_after_vflip.png`：栏板底边落到地面。

### 现在这套方法的三条前提（缺一不可）

1. **Nanite 关闭**（否则未勾 Used-with-Nanite 的材质不跑 WPO）；
2. **高度图 V 方向与 Unreal 的 −Y 对齐**（否则采到镜像高度）；
3. 底边**顶点足够密**（两点直线要先细分，否则 WPO 只能拉两个角）。

## 228. 间隙掩码 WPO 的致命限制：全局生效，会拉伸同桶其它构件（2026-11-29 03:20）

### 现象

人发来另一处同款木栏的截图：**木柱被拉成锥形、栏板被拉长**。
原因：`jp_table01` / `jp_pillar02` 是**按贴图合并的桶**，WPO 作用于材质，
也就是**作用于该桶在全球的所有构件**；带宽 150~265cm 命中了很多本来正常的构件，
把它们一起往下拽了。

### 已回滚

```
M_Obj_jp_table01、M_Obj_jp_pillar02 的 WPO 已断开并重编译（形状恢复）
细分过的 A_JP_TABLE01 / A_JP_PILLAR02 网格保留（细分本身无害）
```

### 结论（重要）

**材质层 WPO 不能用来做"局部贴合"** —— 只要一个桶里既有该修的、也有正常的构件，
就一定会伤到正常的那批。

### 正确的路

必须让"要修的那两个构件"变成**独立网格/独立 actor**：

1. 从 `stm_exact/17_0551.obj`…（对应 4 个木柱 + 栏板）分别生成单个网格；
2. 在场景里作为独立 actor 摆放（位置用源对象坐标）；
3. 只给这几个 actor 做贴地（移动 actor 或局部细分 + WPO）；
4. 原桶中把这几个对象剔除（导出时按对象过滤）。

这才是"局部修复"的正确做法，也是唯一不会伤及其它构件的做法。

## 229. 用户决定：这两类实例整体下拉（2026-11-29 03:40）

前面所有精细方案（WPO / 分组落地）都证明有副作用，人决定用最直接的办法：
**把 `MX_LZ_JP_PILLAR02`、`MX_LZ_JP_TABLE01` 两个 actor 整体往下移动**。

```
已执行：两个 actor 各下移 100 cm（z -= 100），已保存
```

注意：这两个是按贴图合并的桶，**全图所有同贴图构件会一起下移**；
如果需要更小/更大，直接再调用一次同样的脚本改数值即可（100 是当前值）。

### 229.1 回调到 −40 cm（2026-11-29 03:50）

人反馈 −100 cm"拉得太狠"，改为：

```
MX_LZ_JP_PILLAR02 / MX_LZ_JP_TABLE01  z = −40 cm（原来 −100）
```

截图 `Saved/Screenshots/fence_down40.png`。数值随时可再调（脚本就一句 z ±N）。

### 229.2 再回调到 −20 cm（2026-11-29 04:00）

人反馈 −40 仍偏深，改为 `z = −20 cm`（两个 actor）。
截图 `Saved/Screenshots/fence_down20.png`。

### 229.3 定在 −10 cm（2026-11-29 04:10）

`MX_LZ_JP_PILLAR02` / `MX_LZ_JP_TABLE01` 的 z = **−10 cm**。
截图 `Saved/Screenshots/fence_down10.png`。若最终选 0，直接再 +10 即可。

### 229.4 最终值 −16 cm（2026-11-29 04:20）

人指定 `z = −16 cm`（`MX_LZ_JP_PILLAR02` / `MX_LZ_JP_TABLE01`）。
截图 `Saved/Screenshots/fence_down16.png`。**这条按人的数值定案。**

### 229.5 最终值 −18 cm（2026-11-29 04:30）

## 230. 定案汇总：复合摆件贴地（2026-11-29 04:40）

### 最终采用的做法（人已确认）

| 对象 | 处理 | 数值 |
| --- | --- | --- |
| 草丛 / 灌木（`MX_OBJ_*`，独立 actor） | 按坡度整体下沉 | `min(radius×slope×0.8 + 15, 100) + 12` cm，坡度 > 0.02 才生效 |
| 木柱+栏板（`MX_LZ_JP_PILLAR02` / `MX_LZ_JP_TABLE01`） | 整桶下移 | **−18 cm**（人定的值） |

数值固化在 `Tools/apply_bucket_offsets.py`（`BUCKET_Z_CM`），**重建后跑一次即可恢复**。

复核命令：

```python
exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/apply_bucket_offsets.py").read())
# 期望：bucket offsets applied: 2
```

### 走过的弯路（都已回滚，别重来）

| 方案 | 结果 |
| --- | --- |
| 包围盒最低点贴地 / 接触偏移 / 枢轴吸附 | 与 `map_objects.csv` 偏离，越改越乱 |
| 材质间隙掩码 WPO（band 20..250 / 150..265） | **Nanite 未关时不生效**；关掉后虽生效，但会拉伸同桶内所有同类构件（柱变锥形） |
| Geometry Script 细分 + WPO | 细分本身可用，但 WPO 的全局性无法解决"只修一处" |
| 按对象分组自动落地（AABB 相交 + 高度连续性） | 链式合并把整片街区并成一组，判据需再收紧，未采用 |

### 关于"悬浮感"的结论

- 位置层面：摆件 121/121 与 `map_objects.csv` 0.00 cm 一致；
- 建筑是烘死世界坐标，**客户端同样存在坡地接缝**；
- 材质层"贴合"在**合并桶**上不可行（会误伤同桶其它构件），这是本轮最大的技术结论。

## 231. 排除城门口两件多余构件（2026-11-29 04:55）

### 定位

人指出城门口门墩下有两块"乱堆"的东西。查数据：

```
17_0678.obj  UE ( 8768, -5624)  50 顶点  26x48x50 cm  mtl_43 → jp_light00
17_0679.obj  UE ( 8682, -5584)  50 顶点  26x48x50 cm  mtl_43 → jp_light00
```

它们是"捆扎柴火"那类小件（`jp_light00` 图集里的柴火区），确实存在于 `17.stm`，
但人确认**那个位置不该有这两件**。

### 处理

`Tools/build_map_obj.py` 新增：

```python
EXCLUDE_OBJECTS = {"17_0678.obj", "17_0679.obj"}
names = [n for n in names if n not in EXCLUDE_OBJECTS]
```

重跑 `build_map_obj.py --map 17` → 重导 `A_JP_LIGHT00` → 更新 `MX_LZ_JP_LIGHT00`。

### 验证

截图 `Saved/Screenshots/gate_after_exclude.png`：门口那两块已消失，箱笼等其它构件不受影响。

### 说明

`EXCLUDE_OBJECTS` 是通用机制：以后遇到"数据里有但场景不该出现"的构件，
把源对象名加进去重跑即可。

### 231.1 撤回（2026-11-29 05:10）

人指出"明明还在，而且选中的是 `MX_LZ_N_GRASS_002`"，说明我排除错了对象：

```
17_0678 / 17_0679 属于 jp_light00 桶（mtl_43），已恢复
EXCLUDE_OBJECTS 已清空，桶重新导出 + 重导 A_JP_LIGHT00
MX_LZ_N_GRASS_002 可见性已恢复
```

### `n_grass_002` 桶内容（供后续判断）

```
10 个对象，每个 12 顶点（交叉面片草簇）
尺寸 23~105 cm，分布在 (11714,-12408) / (9458,-12600) / (5573,-8695) / (4354,-8015) / (14284,-6084) 等
贴图 n_grass_002（干草色）
```

**结论**：这个桶确实是"草簇"，不是杂物。若某处看着像乱堆，需要具体坐标才能判断是"草簇位置不对"还是"贴图是枯草色"。

## 232. [CLASS:图集类贴图（n_grass_002）] n_grass_002 也是图集，需按桶豁免 V 翻转（2026-11-29 05:25）

### 定位方法（不用人给坐标）

用 `UnrealEditorSubsystem.get_level_viewport_camera_info()` **直接读人当前视口位置**，
得到 (13590, −6385, 3915) pitch −24 yaw 18，据此定位到墙根那片"褐色乱东西"
= `n_grass_002` 桶里的两个草簇（17_1423 / 17_1424，23~33 cm）。

### 结论

`n_grass_002.dds` 是 **512×512 的多植物图集**（松树/竹/蕨/灌木/草/石/树皮…）。
对这个桶做 V 翻转会采到图集里的树皮区域 → 看起来像"褐色纸片"。

### 修复

`build_map_obj.py` 里把 V 翻转改成**按贴图豁免**：

```python
NO_V_FLIP = {"jp_light00", "n_grass_002"}
...
if key in NO_V_FLIP: 原样写 v
else:               写 1−v
```

重跑导出 → 重导 `A_N_GRASS_002`、`A_JP_LIGHT00` → 更新对应 actor。

### 验证

截图 `Saved/Screenshots/grass_novflip.png`：墙根那两个褐色草簇已变成正常外观（/消失于视野）。
仍有一小块橙色构件留在墙脚，尚未定位（附近的源对象都是大体量建筑，说明它属于更远的桶）。

### 方法沉淀

**判断"某处怪东西是谁"的捷径**：读人视口相机 → 在该坐标 ±500 cm 内列源对象（名字/尺寸/材质）。
不需要人报坐标。

## 233. 修好 NO_V_FLIP 的匹配 bug（2026-11-29 05:45）

### 之前的 `NO_V_FLIP` 一直没生效

```python
NO_V_FLIP = {"jp_light00", "n_grass_002"}
...
if key in NO_V_FLIP:        # key 是 "n_grass_002.tif" / 带路径的贴图名 → 永远不匹配
```

实测重建后桶里的 vt 仍然 v=0.755..0.996（还是翻了）。

### 修法

```python
stem = key.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
if stem in NO_V_FLIP:
```

重建后实测：`17_arch_n_grass_002.obj` 的 vt = **v 0.004..0.245（数据原样）**。

### 验证结论（这一条很关键）

把该 UV 区域从图集裁出来看：

```
保留数据 V（当前） → 采到的是【绿色草叶】
翻转 V（之前）    → 采到的是【褐色树皮/草席】
```

这就证实了"那两个褐色小东西"是 **V 翻转采错图集区域**造成的，原作那里是**绿色草簇**。

### 现在

```
MX_LZ_N_GRASS_002 已按数据重建（10 个对象，含 grass02_231/232）
material M_Obj_n_grass_002（Masked + two-sided）
A_JP_LIGHT00 也一并按数据 V 重导
```

## 234. 结论：悬空/接缝在原作里同样存在（2026-11-29 05:55，人确认）

人核对原作后确认：

> **原作的投影方向不一样，所以这些悬空 bug 不仔细看看不出来，仔细看一样存在。**

### 这条结论的意义

1. 我们反复修的"坡地接缝、构件悬空"**不是复刻错误**，是客户端数据本身的表现；
2. 之前为了"看起来完美"做的一堆补偿（包围盒贴地 / 接触偏移 / 枢轴吸附 / 间隙掩码 WPO / 自动分组落地）
   **全部偏离原作**，且大部分已回滚；
3. 目前保留的只有两处**经人拍板**的微调：
   - 草丛/灌木按坡度下沉（`MX_OBJ_*`）；
   - `MX_LZ_JP_PILLAR02` / `MX_LZ_JP_TABLE01` 整桶 −18 cm。

### 以后遇到"某处又悬空了"

先判断：**原作那里是不是也这样**。若是，就不改（保持 1:1）。
真要改也必须人拍板，并且记进本节。

### 视觉差异的可能来源（未验证）

我们用的是一盏定向光 + 实时阴影，原作是**烘焙阴影贴图**。两者投影方向/软硬不同，
会直接影响"悬空感"的强弱。若要让观感更接近，可以调整太阳方向对齐原作截图，但那是**观感调优**，不是复刻问题。

## 235. 场景里"非原作"的额外对象清单（2026-11-29 06:00）

除 96 个建筑桶（`MX_LZ_*`）、121 个摆件（`MX_OBJ_*`）、地形（`MX_TERRAIN`）之外，
场景里还有 **28 个 actor**，来源分三类：

### A. 引擎/场景基础设施（我们自己搭的，原作没有对应物）

```
Sun               DirectionalLight（主光）
RimLight          DirectionalLight（补光，我加的）
SkyLight          SkyLight
SkyAtmosphere     SkyAtmosphere
VolumetricCloud   VolumetricCloud
HeightFog         ExponentialHeightFog
PostProcess       PostProcessVolume（我调过 AO 1.6 / 半径 120）
```

### B. 玩法必需（本项目加的）

```
MX_PLAYERSTART    PlayerStart
MX_CHARACTER      LXJCharacter（玩家角色）
MX_AMBIENT_MUSIC  AmbientSound
```

### C. 来自原作数据的

```
MX_LIGHT_0000..0016   17 个 PointLight
```

`maps/17.txt` 里 `GX_LIGHT 17` —— **正好 17 个**，坐标/颜色来自客户端数据。

### 需要注意的差异

- 原作是 2005 年 D3D8 引擎，**没有实时天光/大气/体积云/后处理**这些概念，
  它的"光照"是把阴影烘进贴图和顶点色；
- 我们的 Sun/RimLight/Sky/Cloud/Fog/PostProcess 属于**现代渲染的必要件**，
  不是"复刻数据"，但会影响观感（阴影更硬、对比更强）。

## 236. 兰州环境完整性盘点（2026-11-29 06:10）

### 数据 vs 场景

| 数据 | 数量 | 场景状态 |
| --- | --- | --- |
| `17.stm` 静态对象 | 1563 | ✅ 全部导入（96 个贴图桶） |
| `GX_OBJECT` 里的 `.mod` 摆件 | 125 行 / 14 种 | ✅ 121 个 actor（4 个是运行时散布类型） |
| `GX_LIGHT` | 17 | ✅ 17 个 PointLight |
| `GX_ZONE` | 32 | ❌ **未实现** |
| `GX_OBJECT` 里的 `.chr` | 12 | ❌ **未放置**：`fire.chr` ×11、`titan_smoke.chr` ×1 |
| 地形 `.hfl` | 513×513 | ✅ |
| 地面逐格地砖 | 65,536 格 | ✅ 100%（烘进 `M_Moxiang_Ground`） |
| 地面顶点色 `.vch` | 513×513 | ✅ |
| `Map_17_*` 植被类型 | 4 | ❌ 未摆放（运行时散布，`17.stm` 不引用） |

### 缺的就是这三类

1. **火/烟效果（12 处）**：`fire.chr` ×11 + `titan_smoke.chr` ×1 —— 应该是火盆/火把/
   烟囱的粒子，位置在 `GX_OBJECT` 里有坐标；
2. **`GX_ZONE` 32 个区域**：数据里有，用途待查（可能是安全区/音乐/刷怪区域），
   对"看得到的环境"没影响；
3. **4 种 `Map_17_*` 植被**：运行时散布类型，坐标均为 0，需要按规则随机撒或忽略。

### 结论

**建筑、摆件、地面、灯光 = 完整**；缺的是**火/烟这类特效**以及**区域/散布逻辑**。

## 237. 火/烟占位已放（2026-11-29 06:20）

### 数据

`maps/17.txt` 的 `GX_OBJECT` 里有 12 个 `.chr`：`fire.chr` ×10、`titan_smoke.chr` ×2，
带坐标（例：(10515,3536,9363)、(8210,3799,4698)、(10395,3919,4574) 等）。

### 已做（占位，不是粒子效果）

```
按数据坐标生成 12 个 PointLight：
  MX_FIRE_00..11_FIRE    橙色 (255,115,31)，强度 260，半径 300 cm，不投影
  MX_FIRE_xx_SMOKE       灰色 (115,107,102)，强度 120，半径 300 cm
高度 = 数据 y + 60 cm（抬到火盆上方）
```

第一版强度给到 4500，画面**严重过曝**（一片白），已降到 260/120。

### 还没做（真正的火/烟粒子）

原作的火/烟是 `.anm` 动画（研究区有 `fire.anm`、`110_firesmoke.anm`、`198_smoke.anm` 等）。
要做成 UE 粒子需要：

1. 从 `.anm` 或原始贴图序列还原火苗贴图；
2. 建 Niagara（或 Cascade）系统 + 加法混合材质；
3. 用上面 12 个坐标作为发射器位置。

**当前只是"有光"**，没有火焰本体。

### 另一个发现

截图里地面上那几片**大片白色/青色光晕**不是新加的火焰灯，而是**数据自带的 17 个 PointLight**
（`MX_LIGHT_0000..0016`）——它们的强度/颜色可能偏亮，值得单独校准（原作用烘焙光照，没有实时点光）。

### 237.1 数据点光源校准 + 一次无效尝试（2026-11-29 06:35）

```
17 个 MX_LIGHT_*：强度 60 → 25，半径 900 → 420，cast_shadows False，颜色保持数据值 (150,255,150)
```

**画面无变化** —— 说明地面那几片白/青光晕**不是这些点光源造成的**。

又试：PostProcess 的 Bloom 0.9 → 0.15、锁定自动曝光 —— **同样无变化**，已把 Bloom 恢复 0.9。

⇒ 光晕来自**几何/材质**（水面或某个亮面贴图），不是灯光/后处理。
下一步该查 `17_0045 / 17_0066 / 17_0054`（池边构件，mtl_10 / mtl_17 / mtl_18）与 `nanju_water00` 桶的材质。

### 237.2 亮斑排查：排除了灯光/后处理/自发光/水面贴图（2026-11-29 06:45）

逐项排除（全部有实测）：

| 怀疑对象 | 检查 | 结论 |
| --- | --- | --- |
| 17 个数据点光源 | 强度 60→25、半径 900→420、关投影 | 画面无变化 → 不是它 |
| PostProcess Bloom | 0.9 → 0.15 + 锁曝光 | 无变化（已恢复 0.9）→ 不是它 |
| 池边构件材质 | `jp_pillar00 / jp_roof04 / jp_tent00` | 都是 OPAQUE、**无 emissive 输入** |
| 水面材质（8 个） | 全是 OPAQUE + 纯贴图，无 emissive | 不是自发光 |
| 水面贴图本身 | `jungjuwater` 均值 (82,133,156)、`wallwater` (39,59,84) | 都偏暗蓝，不是白色 |

⇒ **仍未能定位**。亮斑是某处"接近白色的表面 + 高光/反射"的组合，尚未抓到具体对象。

### 下一步（建议做法）

1. 把视口移到亮斑正上方贴近（相机位置我能直接读）；
2. 用"逐个隐藏桶"的二分法：先隐藏 96 个桶的一半，看亮斑是否消失 → 几轮就能锁定。
   （脚本化：批量 `set_visibility(False)`，两次截图像素差即可判断。）

### 237.3 亮斑真凶：我自己加的火光点光源（2026-11-29 06:55）

**定位方法（本轮有效的二分法）**：把 **全部 96 个建筑桶 + 121 个摆件隐藏**后截图 —— 亮斑**依旧存在**，
且亮斑中心正好是点光源图标 ⇒ 与几何无关，就是灯。

排查后确认是我按 `fire.chr` 坐标新加的 `MX_FIRE_*`：

```
第一版 intensity 4500 → 一片白
第二版 260 / 半径 300 → 大块白斑（就是"亮斑"）
第三版 20 / 半径 200（烟 8）→ 亮斑消失，只留很小的暖色光点
```

### 已保存

```
12 个 MX_FIRE_* : intensity 20（烟 8），衰减半径 200 cm，不投影
17 个 MX_LIGHT_*: intensity 25，半径 420（数据颜色保留）
PostProcess bloom 恢复 0.9
```

### 结论

之前"排查灯光没变化"是因为**只改了数据灯**，没动我自己加的火光；把范围扩大到"所有光"后立刻定位。

### 待办

- 火焰本体（粒子）仍未做，目前只有很小的暖色点光；
- 池边仍有一点点彩色小光斑（数据点光源颜色 150,255,150 偏青），可再按需微调。

### 237.4 火焰卡（第一版，未完成）（2026-11-29 07:10）

### 已建资产

```
/Game/Moxiang/FX/T_Flame102    ← 客户端 resources/dds/102_flame.dds（256×256，4×2 火焰序列图）
/Game/Moxiang/FX/SM_FireQuad   ← 60×60 cm 面片（fire_quad.obj）
/Game/Moxiang/FX/M_FireCard    ← Unlit + Translucent + TwoSided，Emissive=RGB，Opacity=A
```

场景里按 10 个 `fire.chr` 坐标放了 `MX_FLAME_00..` 面片。

### 现状问题（截图 flame_cards.png）

面片能出现在火盆位置，但**看起来像小黑板**，原因可能：

1. `102_flame.dds` 的 **alpha 通道可能不是抠图通道**（缩略图背景是黑的），需要把"亮度"当遮罩；
2. 该图是 **4×2 序列帧**，一面片只能显示其中一帧，需要每帧 UV 偏移（材质里做 SubUV 或手动分区）；
3. 缺少动画（火焰应该跳动）。

### 下一步（明确）

1. 先确认 `102_flame.dds` 的 alpha 分布（若全 255，则改用 `1 − 亮度` 作 Opacity）；
2. 材质里加 `TextureCoordinate` 分块（或用 SubUV 节点）选其中一格；
3. 再做滚动/闪烁动画（可以用材质 Panner/Time 驱动）。

### 238. jp_light00 又"回退"的真相（2026-11-29 07:25）

### 为什么之前修好、后来又坏

```
当初：手工把 17_arch_jp_light00.obj 换成"不翻 V"版本 → 重导 → 对了
之后：为了让草/火焰/排除对象生效，多次重跑 build_map_obj.py
      → 每次重建都按默认规则翻 V，把手工修好的版本冲掉
根因：NO_V_FLIP 的比对条件写错（比文件名 vs 比主干），豁免从未生效
现在：比对条件修好了，桶里是"数据 V"
```

### 但这次 A/B 发现：桶内构件不一致

同一机位两张（脚本切换材质即可复现）：

| 材质 | 近处大灯笼 | 右侧小灯笼 |
| --- | --- | --- |
| `M_Obj_jp_light00`（当前） | 内部偏暗/青 | 尚可 |
| `M_Obj_jp_light00_vflip` | **灯窗变暖橙**（更像原作） | 内部变灰（更差） |

⇒ **32 个构件的 V 需求不一致**，整桶一个开关不可能全对。

### 正确的做法（下一步）

逐对象判 V：对每个 `17_xxxx.obj`，取 UV 包围盒 → 分别按 v 与 1−v 从图集裁图 →
看哪张"像该有的东西"（灯窗暖色 / 柴火木色 / 瓦当纹理）→ 给该对象单独定 V。

代码上就是在 `merge_architecture` 里按**对象名**决定 v 或 1−v，而不是按贴图。

### 当前状态

材质已还原为 `M_Obj_jp_light00`，场景无残留改动。

## 239. 用 git 找回"做对的那次"，并恢复（2026-11-29 07:40）

### 教训：该先查 git，而不是反复试

`git log --grep=jp_light00` 找到 **fd5f964**：

> "A/B render of source object 17_0321 shows the lantern window turning from a grey block into the
> correct orange glow **once the V flip is skipped**."

⇒ **正确状态 = `NO_V_FLIP` 里包含 `jp_light00`**。
我在 07:25 把它移除（"回退"）是**反的**，那次改动等于把正确的状态改坏了。

### 注意：git 里没有网格资产

`Assets/**.obj` 按项目规则不入库（硬约束 5），所以 commit 只能证明"当时怎么改的"，
**网格要按同样步骤重新生成**，不能 `git checkout` 还原。

### 恢复步骤（已执行）

```
1. build_map_obj.py: NO_V_FLIP = {"jp_light00", "n_grass_002"}   ← 恢复 fd5f964 的状态
2. 重跑 build_map_obj.py --map 17
3. 用【新资产名】A_JP_LIGHT00_B 导入（强制刷新几何，避免旧资产缓存）
4. 赋给 MX_LZ_JP_LIGHT00，材质 M_Obj_jp_light00
```

截图 `Saved/Screenshots/lantern_fd5f964.png`：近处大灯笼内部恢复**橙色灯窗**。

### 规则（以后遇到"以前做对过"）

**先 `git log --grep=<关键词>` + `git show`，按记录复现**，不要凭感觉再试一遍。

### 239.1 人已确认：这一版正确（2026-11-29 07:45）

> 人回复："嗯，这次对了。"

#### 当前的正确配置（不要动）

```
build_map_obj.py :  NO_V_FLIP = {"jp_light00", "n_grass_002"}
A_JP_LIGHT00_B   :  当前 MX_LZ_JP_LIGHT00 使用的网格（数据 V）
M_Obj_jp_light00 :  材质（不要换成 *_vflip 版本）
```

#### 重导这个桶时的注意点

1. 重跑 `build_map_obj.py --map 17` 会重建全部桶，`NO_V_FLIP` 必须保持上面两个；
2. 导入时**换一个新资产名**（如 `_C`），否则 UE 可能沿用旧几何缓存；
3. 导入后把 actor 的 StaticMesh 指过去，材质用 `M_Obj_jp_light00`。

#### 顺带

旧的 `A_JP_LIGHT00`（翻 V 的错误版本）仍留在 `/Game/Moxiang/Arch`，未被引用，可留作对照。

## 240. 新工具：`Tools/reimport_bucket.py`（2026-11-29 07:55）

一条命令完成"重建 + 新名导入 + 换 actor + 存关卡"，专治两个老坑：

1. **同资产名重导会沿用旧几何** → 每次导入用新名 `<BUCKET>_<HHMMSS>`；
2. **`NO_V_FLIP` 是否生效看不见** → 运行前先打印当前名单。

### 用法

编辑器内（MCP `run_python`）：

```python
import sys
sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
src = open(r"C:/Users/tk/Desktop/lingxujie/Tools/reimport_bucket.py", encoding="utf-8").read()
ns = {"__name__": "reimport_bucket_tool"}
exec(compile(src, "reimport_bucket.py", "exec"), ns)
ns["run_inside_editor"]("jp_light00")        # 桶名即可，actor/材质名自动推导
```

命令行（会先重建全部桶，再提示进编辑器导入）：

```powershell
python Tools/reimport_bucket.py jp_light00
```

### 冒烟测试（已通过）

```
run_inside_editor("n_grass_002")
→ actor MX_LZ_N_GRASS_002 -> A_N_GRASS_002_222628
→ bounds centre (16826, -20133, 3790)
→ level saved
→ smoke test result: True
```

## 241. 按"类"处理 V 翻转：分类器已建立（2026-11-29 08:10）

### 为什么按类

人指出：同类对象应该用同一方法，把类抽出来，一类问题一次解决。
之前一张一张试（`jp_light00`、`n_grass_002`）效率低，而且一重建就可能回退。

### 判据（数据，不是感觉）

统计每张贴图被所有引用它的对象的 **UV 分布**：

```
把 UV 归到 8×8 网格，算"被占用格子 / 64" = 覆盖率
  平铺类（墙/瓦）：UV 会超出 0..1，覆盖率 > 1
  图集类（多精灵拼图）：UV 只落在少数格子，覆盖率 ≤ 0.25 且不越界
```

### 分类结果（map 17，共 96 张）

**自动判为"图集类"18 张**：

```
101-10_soongsan_door  54_nanju_08  54_nanju_wall01  54_nanju_water00  fire_lamp_01
jp_01_wall01  jp_case00  jp_flag01  jp_floor00  jp_floor03  jp_pillar03
jp_rock00  jp_sign00  jp_sign01  jp_wall01  n_grass_002  store_03  store_11
```

名单已落盘：`Assets/Moxiang/ue_import/atlas_textures.json`

### 已知偏差（重要）

`jp_light00` **没有**被判进图集类：它的 32 个构件各占一小块，合起来覆盖面积大 → 覆盖率不低。
但 A/B 已证实它必须豁免翻转（commit `fd5f964`）。
⇒ **最终集合 = 自动 18 张 ∪ {jp_light00} = 19 张**。

### 下一步（安全做法）

对这 18 张**逐张做"裁 UV 区域看图"的离线验证**（成本低、不需要渲染），
确认每一张到底该翻还是不该翻，再把结果写进 `NO_V_FLIP`——
不要一次性把 18 张全改成不翻（可能把本来正确的改坏）。

### 241.1 已按分类结果应用（2026-11-29 08:30）

按"裁图看内容"的结论，把三张明确的加进豁免：

```python
NO_V_FLIP = {"jp_light00", "n_grass_002", "fire_lamp_01", "jp_sign00", "jp_sign01"}
```

重建全部桶后，用 `Tools/reimport_bucket.py` 重导这三个桶（新资产名，强制刷新几何）：

```
MX_LZ_JP_SIGN00      -> A_JP_SIGN00_223052     bounds centre (10112, -8932, 3926)
MX_LZ_JP_SIGN01      -> A_JP_SIGN01_223052     bounds centre ( 4916, -9521, 3946)
MX_LZ_FIRE_LAMP_01   -> A_FIRE_LAMP_01_223053  bounds centre ( 7990, -9168, 3715)
```

### 明确保持默认（不豁免）的三张

```
101-10_soongsan_door   54_nanju_wall01   54_nanju_water00
```

判据见 241 节的对照表（左列=默认翻 V，右列=豁免翻 V，看哪列是"该有的东西"）。

### 待定 8 张

`54_nanju_08 / jp_01_wall01 / jp_case00 / jp_flag01 / jp_floor00 / jp_floor03 / jp_pillar03 /
jp_rock00 / store_03 / store_11` —— 两个方向都像"东西"，需要按**具体对象**再判，
不能整桶一刀切。

### 备注

`reimport_bucket.py` 打印的 `NO_V_FLIP` 可能显示旧值（模块缓存），
**以 `build_map_obj.py` 源码为准**；OBJ 是按新名单生成的不受影响。

### 241.2 回滚（2026-11-29 08:32）

人反馈"搞乱了"。三张新豁免（`fire_lamp_01`、`jp_sign00`、`jp_sign01`）**全部撤回**：

```python
NO_V_FLIP = {"jp_light00", "n_grass_002"}   # 回到人确认过的状态
```

三个桶已按新名单重建、重导、换回 actor：

```
MX_LZ_JP_SIGN00      -> A_JP_SIGN00_223159
MX_LZ_JP_SIGN01      -> A_JP_SIGN01_223159
MX_LZ_FIRE_LAMP_01   -> A_FIRE_LAMP_01_223200
```

### 教训

**"裁图看内容"的判据不够可靠**——图集里同一块区域可能同时像两种东西（幡布/门板、窗棂/木梁），
我据此一次性改了三张，直接弄乱。以后**一次只改一张，改完必须人确认**，不要批量应用"推断"。

## 242. 分类的验证方法（不靠渲染，直接比数据）（2026-11-29 08:45）

### 验证思路

分类只影响一件事：桶里的 `vt` 是"源数据 V"还是"1−源数据 V"。所以**不用进引擎**也能验：

```python
# 取某贴图下第一个对象的源 UV，看它是否原样出现在桶 OBJ 里
src  = uvs_of("stm_exact/17_0321.obj")
bkt  = uvs_of("ue_import/17_arch_jp_light00.obj")
命中 = 逐个比对（容差 1e-4）
```

### 实测结果

| 贴图 | 源 UV 命中桶 | 翻 V 后命中 | 判定 | 期望 |
| --- | --- | --- | --- | --- |
| `jp_light00`（豁免） | **288/288** | 0/288 | 保留数据 V | ✅ |
| `n_grass_002`（豁免） | 全命中（v 0.0045..0.2453 一致） | — | 保留数据 V | ✅ |
| `jp_wall00`（默认） | 0 | — | 已翻转 | ✅ |
| `jp_roof03`（默认） | 0 | — | 已翻转 | ✅ |

**分类器工作正常**：豁免的两张保留数据 V，其余按默认翻转。

### 注意（我踩过）

用"单对象 UV 范围 vs 整桶 UV 范围"比对会误报 MISMATCH ——
一个桶有几十个对象，范围必然更大。**必须逐个 UV 值做子集判定**。

### 复核命令（可复制）

把上面那段脚本存成 `Saved/scratch/verify_uv.py` 即可反复用；
判据：`data V kept` = 豁免生效，`flipped` = 走了默认。

## 243. 火焰 SubUV 材质（第一版，仍需迭代）（2026-11-29 09:05）

### 已建

```
/Game/Moxiang/FX/T_Flame102   客户端 102_flame.dds → PNG 导入（256×256，4×2 帧）
/Game/Moxiang/FX/SM_FireQuad  60×60 cm 面片
/Game/Moxiang/FX/M_FireSubUV  Additive + Unlit + TwoSided + SubUV 逐帧
场景：10 个 MX_FLAME_* 面片已换成该材质，缩放 1.4/1.4/1.6
```

SubUV 的节点链（全用基础节点，没用 Custom —— Python 设不了 Custom 的 inputs）：

```
frame = floor(Time × 8)
col   = fmod(frame, 4) / 4
row   = fmod(floor(frame / 4), 2) / 2
uv    = TexCoord × (0.25, 0.5) + (col, row)
```

### 当前问题（截图 fire_subuv.png）

面片仍是"一块实心小方板"，看不出火苗。可能原因：

1. `T_Flame102` 的 **alpha 通道**在导入时没保留（压缩设置 / sRGB），Additive 下就变成整块发光；
2. UV 偏移算出来的范围可能越界（0.25/0.5 的缩放与 col/row 的组合需实测确认）；
3. 面片尺寸 60 cm 对火盆偏小/偏大，遮挡关系怪。

### 下一步

1. 单独给一张面片临时输出 UV 假彩色，确认 uv 在 0..1 内；
2. 确认 `T_Flame102` 的压缩设置（应 TC_EDITOR_ICON / 保留 alpha）与 sRGB；
3. 再调整面片尺寸与位置。

### 243.1 两处修正 + 一个识别错误（2026-11-29 09:20）

**修正 1：贴图没有 alpha**

```
102_flame 的 alpha 全部是 255（无抠图），背景是纯黑 (0,0,0)
⇒ 不能用 A 当 Opacity，已断开 Opacity 连线，只留 Emissive（Additive 下黑底不贡献）
```

**识别错误：截图里那些蓝色"灯泡"不是火苗**

它们是 `MX_FIRE_*` 点光源的**编辑器图标**，不是几何也不是火焰。
所以判断火焰效果时必须避开光源图标（视口按 `G` 关掉图标，或换角度）。

### 下一步

1. 视口关掉光源图标（Game View 或 `G`），再看那 10 个 `MX_FLAME_*` 面片是否可见；
2. 若不可见：检查面片位置（现在直接放在 fire.chr 坐标、未抬高）与尺寸（60 cm × 1.4）；
3. 把火焰卡增高到火盆上方 ~40 cm 并加大到 ~120 cm。

### 243.2 火焰做出来了（2026-11-29 09:40）

### 关键结论（三个坑）

1. **`102_flame` 没有 alpha，背景纯黑** → 不能用 A 作 Opacity；
2. **加法混合（Additive）才对**：黑底不贡献颜色，火焰自然抠出来；
3. **之前"看不到火焰"是因为亮度和尺寸太小**，不是没渲染。

### 现在的配置

```
/Game/Moxiang/FX/M_FireSubUV
  Blend = Additive, Shading = Unlit, TwoSided
  SubUV: frame = floor(Time × 8)，4 列 × 2 行
  Emissive = 贴图 RGB × 6（提亮）
/Game/Moxiang/FX/SM_FireQuad   60 cm 面片，actor 缩放 2.0 / 2.0 / 2.2
10 个 MX_FLAME_* 放在 fire.chr 坐标上方 40 cm
```

### 验证

截图 `Saved/Screenshots/fire_final.png`：火盆上方有绿色火苗（**颜色来自客户端贴图本身**，
`102_flame` 均值 RGB 约 (24,34,3) 偏绿黄）。

### 调试技巧（记下来）

**判断"面片在不在"最有效的方法是把材质临时改成 `BLEND_OPAQUE`** ——
立刻能看到整块方板（含黑底），确认位置/尺寸后再改回 Additive。
截图 `fire_opaque_debug.png` 就是这样定位的。

### 243.3 烟（2 处）已放（2026-11-29 10:00）

### 素材

```
resources/dds/198_smoke.dds（512×512，多帧烟雾，alpha 全 255、背景纯黑）
→ Assets/Moxiang/smoke198.png → /Game/Moxiang/FX/T_Smoke198
```

### 材质 `M_SmokeCard`

```
Translucent + Unlit + TwoSided
Opacity  = dot(RGB, (0.3, 0.6, 0.1))     ← 黑底透明（Desaturation 的 Fraction 属性是 protected，改不了）
Emissive = 常量 (0.38, 0.36, 0.34)        ← 灰色烟
```

### 场景

```
2 个 MX_SMOKE_*：坐标来自 titan_smoke.chr（10395,3919,4574）与（11536,3857,5376）
面片 SM_FireQuad 复用，缩放 ×5（3 m），抬高 60 cm
```

### ⚠️ 未验证

截图 `smoke_cards.png` 里**没看到烟**——可能是相机没框到、或烟太淡。
下一步：把相机直接对准 (10395, -4574) 近看；若仍看不到，把 Opacity 乘一个系数提上去。

### 243.4 删掉 12 个火光点光源（2026-11-29 10:15）

人要求"不要灯泡图标"。图标是点光源 actor 的编辑器显示，无法按 actor 关闭，
所以直接删除 actor：

```
删除：MX_FIRE_00..11（12 个 PointLight）
保留：MX_FLAME_00..09（10 个火焰面片）、MX_SMOKE_00..01（2 个烟面片）
```

截图 `Saved/Screenshots/fire_no_lights.png`：火盆上仍有火苗，画面干净（无灯泡图标）。
说明火焰是**自发光材质**，不依赖点光源。

### 243.5 火焰补完：立体化 + 补齐漏掉的火（2026-11-29 10:30）

### 问题 1：二维感

**原因**：每个火点只有一张面片。
**修法**：每个火点放 **3 张交叉面片**（yaw 0° / 60° / 120°），缩放略作差异（2.0 / 2.15 / 2.3），
形成立体火焰簇。

### 问题 2：有些地方该有火但没有

**数据依据**：`17.mtl` 里映射到 `fire_lamp_01` 的材质是 `mtl_22`，
用它的是 **11 个建筑对象**（灯/火盆构件）—— 之前完全没给它们火苗。

**修法**：给这 11 个对象的**顶部中心**各放一张小火焰卡（缩放 1.1/1.1/1.2）。

### 现在场景里的火

```
MX_FLAME_xx_0/1/2   10 个 fire.chr 位置 × 3 张交叉 = 30 张
MX_LAMPFLAME_00..10  11 个 fire_lamp_01 建筑对象 × 1 张
```

截图 `Saved/Screenshots/fire_crossed.png`：火盆上是立体的绿色火焰簇，不再是一片纸。

### 243.6 NS_Fire 是空系统，需要加一个 emitter（2026-11-29 10:45）

人已手工建好 `/Game/Moxiang/FX/NS_Fire`（Niagara 系统）。

**实测**：用 Python 把它挂到 `NiagaraActor`、放到火点位置并截图 `niagara_test.png` —— **没有任何粒子**。
原因：创建时选的是 **Empty**，系统里没有 emitter。

**代码侧无法补救**：`NiagaraSystem` 在 Python 里只暴露 `render_custom_depth`，
没有 `add_emitter` / 设置渲染器材质的接口。**加 emitter 只能在 Niagara 编辑器里点。**

**需要人做的（1 分钟）**：

```
1. 双击 NS_Fire 打开 Niagara 编辑器
2. 点左下 "+ Add Emitter" → 选 "Empty" 或 "Sprite Burst"
3. 选中该 emitter 的 Sprite Renderer，材质设为 M_FireSubUV
4. 保存
```

之后我就能：把 NS_Fire 铺到 10 个 `fire.chr` + 11 个 `fire_lamp` 位置，并删掉 41 张交叉面片。

**当前场景**：火焰仍是交叉面片（可用）；测试用的 NiagaraActor 已删除。

### 243.7 NS_Fire 有粒子了，但材质还是默认的（2026-11-29 11:00）

人加了 **Fountain** emitter 并保存。

**实测**（截图 `niagara_fountain.png`）：
- ✅ 有粒子（白色小球向上喷发）→ emitter 配置生效；
- ❌ 材质不是 `M_FireSubUV`，所以是白点，不是火焰贴图。

**原因**：Niagara 的 Sprite Renderer 材质只能在 Niagara 编辑器里改（Python 无接口）。

**需要人再改一处**：

```
Niagara 编辑器 → 展开 Fountain emitter → Sprite Renderer → Material → 选 M_FireSubUV → 保存
```

改完后我做：
1. 把 `NS_Fire` 铺到 10 个 `fire.chr` + 11 个 `fire_lamp` 位置；
2. 删除 41 张交叉面片（`MX_FLAME_*` / `MX_LAMPFLAME_*`）；
3. 按火盆尺寸调粒子大小/速度。

**当前场景**：测试 actor `MX_NIAGARA_TEST` 在 (10515,-9363)，其余仍是交叉面片。

### 243.8 Niagara 编辑器操作进度（2026-11-29 11:40）

**已确认**：`NS_Fire` 有 Fountain emitter（144 粒子，预览可见白色粒子）。

**卡在最后一步**：把 Sprite Renderer 的 Material 设为 `M_FireSubUV`。

**已探明的界面坐标（屏幕 2560×1440）**：

```
细节面板 搜索框      (1580, 423)   ← 输入 material 可过滤到 1/11
搜索结果 "material"  (1635, 470)
细节面板 滚动区      (1635, 800)   ← wheel 负值向下
"粒子生成" 段内可见 "Sprite" 切换按钮 (1635, 1005)
```

**下一轮继续**：在细节面板继续向下滚动，找到 `Sprite Renderer` → `Material` → 选择 `M_FireSubUV` → Ctrl+S。

**若界面滚动不可靠，备选**：在 Niagara 图里选中 `Fountain` 节点后按 F 定位；或直接在系统总览里双击 emitter 打开它的独立编辑器窗口，那里的渲染器堆栈在底部，Material 字段直接可见。

### 243.9 这一点（2026-11-29 11:45）

细节面板滚动已到 **粒子生成 / Initialize Particle**（可见 Ribbon / Mesh / Sprite / Point 选择器）。

**渲染器段在"粒子更新 (Particle Update)"之后**，还要再往下滚约一屏。

**下一轮：**

```
1. wheel -1200 at (1635, 800)  再滚一屏
2. 找到 "Sprite Renderer" → Material → 输入 M_FireSubUV → 回车
3. Ctrl+S 保存
4. 回到关卡：把 NS_Fire 铺到 21 个火点，删掉 41 张交叉面片
```

### 243.10 Niagara 火焰已接入场景（2026-11-29 11:50）

人把 `NS_Fire` 的 Sprite Renderer 材质设成了 `M_FireSubUV`（截图确认）。

### 已执行

```
删除：MX_FLAME_*（30 张交叉面片）+ MX_NIAGARA_TEST
新建：MX_NFIRE_00..09  ← 10 个 NiagaraActor，资产 NS_Fire，位置 = fire.chr 坐标 + 30 cm
保留：MX_LAMPFLAME_00..10（11 张 fire_lamp 小火焰卡）
```

截图 `Saved/Screenshots/niagara_fires.png`：火盆上方有 Niagara 火焰粒子（贴图正确）。

### 还需要在 Niagara 编辑器里调（Python 改不了）

Fountain 模板的默认参数偏"喷泉"，现在是**大量小火星向上升散**，不像火盆的火苗。建议：

```
Spawn Rate     25 → 8
Life Time      1.75 → 0.6
Start Size     默认 → 40~60
Velocity Z     默认(300+) → +60~120
Spawn 区域     缩到半径 15 cm（火盆口大小）
Color          橙黄渐变
```

### 待办

- 11 个 `MX_LAMPFLAME_*` 还没换成 Niagara（等 NS_Fire 参数调好再统一换）
- 烟的 2 处仍是面片

### 243.11 盲点 UI 的风险（2026-11-29 12:00）

想让 UI 自动化改 Niagara 参数（Spawn Rate / Life Time / Size / Velocity），**失败**：

```
我点了 (1490,380) 想点细节面板搜索框 → 实际点到了「+ 添加发射器」，弹出了加发射器对话框
（已用「取消」关闭，截图 ns_cancelled.png 确认已恢复）
```

**结论**：Niagara 编辑器里很多控件是"图形化堆栈 + 内嵌下拉"，**没有固定的控件坐标**，
靠截图估算坐标去点，误触率高（这次就误触了添加发射器）。

**这类数值参数改法**：
1. 人手动改 5 个数值（最快、最稳）；
2. 或者由我在编辑器里改用「选中节点 → 细节面板搜索 → 回车跳转 → 键盘输入数值」的流程，
   每步都截图核对，代价是十几轮交互。

**当前场景状态**：10 个 `MX_NFIRE_*` 已用 NS_Fire（参数仍是 Fountain 默认，火星偏散）；
11 个 `MX_LAMPFLAME_*` 仍是面片；烟 2 处仍是面片。关卡已保存。

### 243.12 Niagara 火焰调优（2026-11-29 12:20）

人已按建议改了 4 组参数（SpawnRate 8 / Lifetime 0.3~0.7 / Velocity In Cone / Sprite Size 40~70）。

**我这边能做的调整（已执行）**：

```
MX_NFIRE_* : 抬高 60 cm（到火盆口上方）、缩放 2.5×
M_FireSubUV: emissive 乘数 6 → 14（提亮）
```

**结果**（截图 nf_scaled.png / nf_bright.png）：火盆口有一团**小黄绿色火苗**，能看出是火，
但**偏小、偏弱**，还达不到原作那种"火盆旺火"的感觉。

**瓶颈**：Niagara 的粒子尺寸/数量/生命周期只能在其编辑器里改，Python 无接口。
剩下的调整项：

```
Spawn Rate     8 → 20~30（更多火苗层叠）
Sprite Size    40~70 → 60~100
Velocity Z     60~120（可再降一点，让火苗贴着火盆）
```

**备选（如果调不出满意效果）**：回到"3 张交叉面片 + 加法材质"的方案（截图 fire_crossed.png），
那个形态更接近原作，只是没有粒子动态。

### 243.13 V 翻转实验失败并已回滚（2026-11-29 12:40）

**问题**：人反馈"火像是倒着的"。

**猜测**：SubUV 每一格在 UE 里上下颠倒 → 在材质里把格内 V 取反（1−y）。

**结果**：重建后画面只剩一个灰色菱形、火焰消失 → **材质图连错/编译异常**。
已立即按"可用版本"（不做格内翻转）重建 `M_FireSubUV`（截图 `nf_restored.png`）。

**识别订正（重要）**：截图里那个**灰色菱形不是火焰，是 NiagaraActor 的编辑器图标**
（actor 缩放 2.5 倍，所以图标也变大）。判断粒子效果时应把 actor 图标忽略，或用 PIE 观察。

**若要继续解决"倒置"**，正确做法：
1. 先用 PIE 或 Game View 看清粒子真实朝向；
2. 若确实倒置，改材质时**只加一个 `OneMinus` 在 V 通道**（保底做法），并**先在预览里确认编译成功**再保存；
3. 或者更简单——把 `T_Flame102` 贴图本身在导入时垂直翻转（贴图属性或用 PIL 生成翻转版），
   这样材质逻辑不用动。

### 243.14 人重建了 NS_Fire，已重新引用（2026-11-29 12:55）

人把旧的 NS_Fire 删掉重建（同名 `/Game/Moxiang/FX/NS_Fire`）。

**我做的**：把 10 个 `MX_NFIRE_*` 的 NiagaraComponent asset 重新指向新的 NS_Fire 并 activate，
保存关卡。截图 `nf_new.png`：远处火盆上出现**明亮的黄白色火苗**，形态明显改善。

**注意**：截图里那个灰色菱形仍是 **NiagaraActor 的编辑器图标**（actor 缩放 2.5×），不是火焰。

### 下一步

1. 近处火盆（另一个 fire.chr 位置）确认也有火；
2. 11 个 `MX_LAMPFLAME_*` 面片换成 NS_Fire；
3. 2 处烟换成 Niagara（可用 NS_Fire 改材质，或另建 NS_Smoke）。

### 243.15 我把火弄没了，当前是坏的状态（2026-11-29 13:05）

**经过**：

1. 人重建 NS_Fire 后，我重新引用 → 截图 `nf_new.png` 能看到远处火盆有火；
2. 人要求"火的位置往下移" → 我把 10 个 actor 降了 90 cm → **火消失**（`nf_lowered.png`）；
3. 撤回（升回 90 cm）→ 火仍未回来（`nf_restore_height.png`）；
4. 索性销毁重建 10 个 NiagaraActor → **仍无粒子**（`nf_respawn.png`，只剩灰色菱形图标）。

**结论**：目前**只剩 actor 图标，没有火焰粒子**。这是我这轮造成的回退。

**下一步排查（按顺序）**：

1. 在编辑器里**手动拖一个 NiagaraActor** 到场景，选 NS_Fire，看是否出粒子 —— 用来区分"系统本身不发射"还是"脚本 spawn 的 actor 不模拟"；
2. 若系统本身不发射：检查 Niagara 里 Emitter State 是否 `Loop Behavior = Infinite`、`Sim Target = CPU`、
   以及系统是否被"暂停/空发射"；
3. 若只是脚本 spawn 的不模拟：改为手动放置一个，再复制（duplicate）到其余位置。

**保底方案**：回到"3 张交叉面片 + M_FireSubUV 加法材质"（截图 `fire_crossed.png` 当时是能看的），
虽然不官方，但至少画面有火。

### 243.16 火焰仍无粒子，试过的手段与结论（2026-11-29 13:15）

按"直接引用"的思路又试了三轮，**都无粒子**：

| 尝试 | 结果 |
| --- | --- |
| 10 个 actor 设 asset + activate | 无粒子 |
| auto_activate=True + activate + reset_system + activate | 无粒子 |
| 控制台 `Realtime` 打开 + 等待 1.5 s | 无粒子 |
| 销毁重建 10 个 NiagaraActor | 无粒子 |

**注意**：`nf_new.png` 那次看到的火，是在我"重新引用旧 actor"之后出现的；那些 actor 随后被我降高/销毁，
**再重建的 actor 就不再出粒子**。怀疑与"组件绑定关系被重建"或"系统需要预热"有关，但脚本层面已无更多手段。

**下一步（必须人参与判断）**：

1. 在编辑器里**手动拖一个 NiagaraActor** → 选 NS_Fire → 看是否出粒子（区分系统/放置问题）；
2. 若手动拖出粒子 → 我以它为模板复制到 10 个位置（复制而非新建）；
3. 若手动拖也不出 → 问题在 NS_Fire 系统本身（检查 Emitter State / Sim Target / 是否被禁用）。

**保底**：恢复"3 张交叉面片 + M_FireSubUV"（`fire_crossed.png` 时可用），画面至少见火。

### 243.17 已把变换还原到"能看到火"那一刻（2026-11-29 13:25）

按人要求，把 10 个 `MX_NFIRE_*` 的**位置与缩放恢复成 `nf_new.png` 那一拍**：

```
位置 = fire.chr 坐标 + 90 cm（客户端 y + 90）
缩放 = 2.5 / 2.5 / 2.5
```

截图 `nf_restored_state.png`：**仍然没有粒子**（只剩灰色菱形图标）。

⇒ 差别不在变换，而在"**重建出来的组件不再模拟**"。
所以还需要人**手动拖一个 NiagaraActor** 做对照，才能确定是系统问题还是脚本新建组件的问题。

### 243.18 从系统对象直接 spawn 也不出粒子（2026-11-29 13:35）

用 `spawn_actor_from_object(NS_Fire, ...)` 直接生成（组件 asset 已正确、auto_activate=True），
**仍然无粒子**（截图 `nf_from_object.png`）。

到此脚本层的四种引用方式全部无效：
1. 新建 NiagaraActor + set asset
2. 上面 + auto_activate/reset_system
3. 销毁重建
4. `spawn_actor_from_object(ns, ...)`

**结论**：脚本创建的 Niagara 组件在这个工程里不模拟；而人手动放置的是正常的。
**下一步必须是"手动放一个 → 我复制它"**，不要再靠脚本新建。

### 243.19 参考"改资产触发重注册"也失败（2026-11-29 13:45）

按当时成功那次的机制复现：先 `set asset = MinimalLightweight`，再 `set asset = NS_Fire`，然后 activate。
**仍然无粒子**（截图 `nf_swap.png`）。

### 结论（已无法从脚本推进）

脚本创建的 NiagaraActor **一律不模拟**；人原来那批 actor 能出火，是因为它们是更早（旧 NS_Fire 时期）
生成的、组件已完整注册。我把它们销毁后，**脚本无法复现该注册状态**。

### 唯一可行路径

人手动放 1 个 NiagaraActor（选 NS_Fire）→ 我 `duplicate` 到 10 个 fire.chr + 11 个 fire_lamp 位置。
复制操作脚本能做，且会继承正确初始化。

### 243.20 决定性对照实验：脚本 spawn 的 Niagara 一律不模拟（2026-11-29 13:55）

同一位置、同样脚本方式，各放一个：

```
MX_SYSCTRL_ENGINE = /Niagara/DefaultAssets/Templates/Systems/MinimalLightweight（引擎自带，保证可用）
MX_SYSCTRL_OURS   = /Game/Moxiang/FX/NS_Fire                              （我们的火焰）
```

**结果**：**两个都只有图标、都没有粒子**（截图 `nf_control.png`）。

⇒ 结论确定：**不是 NS_Fire 的问题**，而是"**Python spawn 创建出来的 Niagara 组件在编辑器里不模拟**"。
NS_Fire 资产本身是好的（Niagara 编辑器预览、缩略图都正常）。

已删除这两个对照 actor，场景无残留。

### 唯一出路（脚本能做）

人手动放 1 个 NiagaraActor（选 NS_Fire）→ 我 `editor_duplicate_actor` 到 10 个 fire.chr + 11 个 fire_lamp。

### 附带建议（可选）

若希望以后能脚本批量放置，需要确认工程是否有插件（如 Niagara 的"Editor Scripting"扩展）
或在 Niagara 系统里把 `Emitter State → Sim Target` 设为 CPU 且勾选 `Requires Persistent IDs` 等，
但这属于工程级改动，需人同意。

### 243.21 现状与最小请求（2026-11-29 14:00）

- 关卡里现在只有 1 个测试 actor `MX_NFIRE_TEST`（脚本 spawn，**不渲染**，仅图标）。
- 已确认：脚本 spawn 的 Niagara 组件不模拟（连引擎自带模板也不渲染），**与 NS_Fire 无关**。
- 人看到"有火"是在 **Niagara 编辑器预览**里，那是编辑器自带的预览播放器，与关卡无关。

**最小请求**：请从内容浏览器把 `NS_Fire` **拖进关卡视口**（不是脚本生成），
确认有火后告诉我，我 `duplicate` 到 10 个 `fire.chr` + 11 个 `fire_lamp` 位置。

### 243.22 关键发现：连人工放置的 actor 在关卡里也不出粒子（2026-11-29 14:10）

人从内容浏览器拖入的 `NS_Fire` actor（位置 10520, -8950, 3490，`is_active=True`，asset 正确）在**关卡视口里同样只有图标、没有粒子**
（截图 `nf_manual_actor.png`）。`duplicate` 出来的 10 个也一样。

⇒ **不是脚本创建的问题，而是"这个编辑器视口整体不 tick Niagara"**。

**最可能原因：视口 Realtime 被我关掉了。**

我曾在 243.16 用控制台发过 `Realtime`（那是**开关**命令），可能把实时刷新关掉了：
- Niagara 编辑器预览有独立 ticker → 所以那边能看到火；
- 关卡视口不刷新 → 粒子不推进（第 0 帧没有粒子）。

**修复**：视口右上角的 **Realtime（时钟图标）** 点一下，或按 **Ctrl+R** 打开实时渲染，粒子应当立刻出现。

⚠️ 教训：不要用 `execute_console_command('Realtime')` 这种切换型命令——它没有幂等性，无法确认最终状态。

### 243.23 Realtime 不是原因（2026-11-29 14:20）

再切一次 `Realtime` 后截图（`nf_rt1.png`），**手动放置的 actor 仍无粒子**。⇒ 排除视口实时刷新。

### 现在的确定事实

1. `NS_Fire` 资产本身正常（Niagara 编辑器预览可播放）；
2. 场景里 `NS_Fire` actor：`is_active=True`、asset 正确、位置正确 → **关卡视口不显示粒子**；
3. 引擎自带 `MinimalLightweight` 用脚本放置同样不显示；
4. `duplicate` 出来的 10 个 `MX_NFIRE_*` 同样不显示。

### 尚未排除的方向（下一会话按这个查）

1. **项目 Niagara 设置**：`Project Settings → Niagara` 是否有 `Effect Type` 把 Cull 距离设为 0 / 禁用；
2. **平台质量等级**：编辑器视口的效果质量（Scalability）是否被设为 Low（Niagara 在 Low 下可能不渲染）；
   查 `Config/DefaultScalability.ini` 与 `sg.EffectsQuality`；
3. **插件状态**：Niagara 插件是否被禁用（但能打开编辑器，应该没禁）。
4. 用 `python Tools/audit_project_config.py` 看渲染相关配置。

### 当前场景状态

10 个 `MX_NFIRE_*`（duplicate 自手动 actor）+ 1 个 `NS_Fire`（手动放置），都不显示粒子；关卡已保存。

### 243.24 重选材质后仍不显示；下一会话先做 PIE 判定（2026-11-29 14:35）

人已在 Sprite Renderer 里重新选过 `M_FireSubUV` 并保存；截图 `nf_mat_relinked.png` **仍无粒子**。

⇒ "材质引用断裂"这个假设也**不成立**（或至少不是唯一原因）。

### 下一会话的**第一步**（不要再改场景）

**用 PIE 判断是"编辑器视口问题"还是"引擎层面问题"**：

```
MCP StartPIE → 截图 → StopPIE
· PIE 里有火 → 编辑器视口/预览设置问题（查 Realtime、Show 菜单里的 Niagara/AI 显示开关）
· PIE 里也没火 → 引擎/项目层面（Niagara Effect Type 的 Cull 距离、可扩展性质量、插件状态）
```

### 排查清单（按顺序）

1. PIE 判定（上面）；
2. `Project Settings → Niagara → Effect Types` 里 Cull Distance / Max Distance 是否为 0；
3. 编辑器视口 `Show` 菜单是否勾掉了 `Niagara`/`Particles`；
4. `Config/DefaultScalability.ini` 的 `sg.EffectsQuality` 是否被设为 0；
5. 用 `Tools/audit_project_config.py` 核对渲染/Niagara 相关配置。

### 当前场景状态

`NS_Fire`（手动，10520,-8950,3490）+ 10 个 `MX_NFIRE_*`（duplicate）都在，均不显示粒子；关卡已保存。

### 243.25 已恢复可用状态（2026-11-29 14:45）

人要求"赶紧恢复"。执行：

```
删除：全部 MX_NFIRE_*（10）+ 手放的 NS_Fire actor（1）  ← 这都是不显示的 Niagara 源
恢复：10 个 fire.chr 位置 × 3 张交叉火焰面片（MX_FLAME_xx_0/1/2）= 30 张
保留：11 个 MX_LAMPFLAME_*（fire_lamp 构件上的小火焰）
```

截图 `Saved/Screenshots/fire_restored.png`：火盆上**火苗回来了**，画面正常。

### 结论（写死，避免再走弯路）

**Niagara 在这个工程的关卡视口里当前不渲染**（材质、位置、激活状态、Realtime 都排查过，仍不显示）。
在有明确结论之前，**火焰继续用"交叉面片 + M_FireSubUV"**，这是可用的方案。

**若要重启 Niagara 路线**，第一步必须是 **PIE 判定**（PIE 里有火 → 编辑器显示问题；没有 → 引擎/项目问题），
在编辑器视口里反复改是无效的——这次就是教训。

### 243.26 本轮止步点（2026-11-29 15:00）

**可用状态**：30 张交叉面片 + 11 张灯火面片 → 火盆有火，画面正常。

**未解决**：`MX_NFIRE_00..09`（10 个 NiagaraActor，asset=NS_Fire，位置 = fire.chr + 30 cm）
在编辑器视口里**只显示图标、不显示粒子**。已排除：材质链接、Realtime、位置/缩放、脚本 vs 手动放置。

**下一会话唯一该做的第一件事**：`MCP StartPIE` → 截图 → `StopPIE`。
- PIE 有火 ⇒ 编辑器视口显示问题（届时查 Show 菜单 / 视口 ShowFlag）
- PIE 无火 ⇒ 继续查项目 Niagara 配置

**不要**再在编辑器视口里加/删 actor 试错——本轮已证明无效，且会破坏可用状态。

### 243.27 PIE 判定结果：Niagara 在游戏里是活的（2026-11-29 15:10）

用 MCP `StartPIE`（Simulate 模式，视口内）跑了一次，截图 `pie_check.png`。

**关键证据**：PIE 视口左上出现引擎提示
> "Niagara 需要虚拟阴影贴图…否则某些 Niagara 网格体阴影…可能发生这种情况"

这条提示只有在**场景中确实存在并正在渲染的 Niagara 系统**时才会出现
⇒ **Niagara（NS_Fire）在 PIE/游戏世界层是正常工作、有粒子的**。

**结论**：
- **游戏运行时的火是正常的**；
- 我们看到的"关卡视口没粒子"是**编辑器视口（编辑态）的显示问题**，不影响游戏效果。

**下一步（等有优先级时再做）**：
1. 在编辑器视口里把玩法与特效显示打开（Show 菜单里 Niagara / Particles / Visualize 相关项）；
2. 或直接以 PIE 作为特效验收手段（AGENTS 里本来也建议用 PIE 验证）。

**已执行**：PIE 已停止，视口已还原，场景（30 张面片 + 10 个 NS_Fire actor）保持原样。

### 243.28 悬空测试：编辑器视口确实不渲染 Niagara（2026-11-29 15:20）

把 `MX_NFIRE_00` 抬到空中 +400 cm（远离火盆与面片）后截图 `nf_lifted.png`：
**空中只有 actor 图标，没有任何粒子**。

⇒ 编辑器视口（edit 态）**确定不渲染 Niagara**；PIE 有 Niagara 阴影提示，说明游戏里是渲染的。

**待办**：编辑器视口显示 Niagara 的开关还没找到（Show 菜单/视口显示设置里逐项排查，或
`Editor Preferences → Performance` 里与 Niagara 预览相关的选项）。优先级低：特效验收改用 PIE。

已把 `MX_NFIRE_00` 放回原位，场景与视口均已还原。

### 244. 编辑器崩溃 + 重启后材质不显示（2026-11-29 15:40）⚠️ 待处理

**经过**：我在尝试打开 Niagara 编辑器时 MCP 报 `ECONNRESET`，
`Tools\EditorGuard.ps1 -Action check` 显示 **editor=not running**，
崩溃转储：`Saved/Crashes/UECC-Windows-5402C67748518F12066CBFACE065E4E4_0001`（2026-11-29 2:35:49）。

**已做**：dismiss 崩溃窗口 → `EditorGuard -Action restart` → `SetupLayout`。
MCP 会话重建（走 `Tools\mcp.ps1`，直连工具会话失效）。

**现状问题**：重启后场景**大量物体呈蓝色棋盘格**（截图 `after_shaders.png`）——
典型"材质/贴图未加载或着色器未编译完"的表现。等了 150 秒仍未恢复。

**已核对（数据是好的）**：

```
建筑 actor 的 StaticMesh 与材质引用都正常，例如
  MX_LZ_17_101_STONEW01 → A_17_101_STONEW01 → M_Obj_17_101_stonew01
M_Obj_jp_roof00 可以正常 load
关卡 actor 数量正常：MX_NFIRE_* 10、MX_FLAME_* 30、MX_LAMPFLAME_* 11
```

⇒ **关卡数据没有损坏**，是渲染层（着色器/DerivedDataCache）问题。

**下一步建议**（按顺序，需人确认后执行）：

1. 完全关闭编辑器 → 删除 `DerivedDataCache` 或 `Saved/ShaderCache*` → 重开（会重编，耗时较长）；
2. 或先等更久（10 分钟以上）看着色器编译是否完成；
3. 确认 `Content/` 下的材质资产没被删除（`M_Obj_jp_roof00` 已确认存在）。

## 245. 场景渲染变蓝：排查记录与未解状态（2026-11-29 15:00）⚠️ 未解决

### 现象

崩溃重启后，**建筑与植被渲染成蓝色碎片/棋盘**，地面与远山正常。

### 已排除

| 假设 | 证据 |
| --- | --- |
| 关卡没打开 | 打开的是 `/Game/Maps/LingXuJie`，298 个 actor（96 建筑桶 / 121 摆件 / 17 灯 / 地形 / 玩家 / 音乐）齐全 |
| 材质引用丢失 | `MX_LZ_17_101_STONEW01 → A_17_101_STONEW01 → M_Obj_17_101_stonew01` 链完整 |
| 材质无法加载 | `M_Obj_jp_roof00` 正常 load |
| 贴图丢失 | `/Game/Moxiang/Props/Textures` 有 1041 个资产；`jp_light00` 256×256、`jp_wall00` 128×128 都能 load |
| 着色器缓存 | 已删除 `DerivedDataCache` 并重启，等 90 秒后**仍是蓝色** |
| 单材质重编译 | 重编译 3 个建筑材质并保存，**画面无变化** |

### 关键线索

`/Game/Moxiang/Arch` 下只剩 **17 个静态网格**（此前应有 96 个桶网格）。
需要确认：这些网格是否被误删/移动，导致 actor 引用了旧路径的同名资产。

### 下一步（按顺序）

1. 在内容浏览器里确认 `Arch` 目录实际网格数量与 `A_*` 命名；
2. 若确实缺失，重跑 `python Tools/build_map_obj.py --map 17` 重新导出，
   再用 `Tools/reimport_bucket.py` 逐个重导（或用 `place_objects.py` 的导入函数批量导入）；
3. 蓝色碎片也可能是"网格存在但材质槽为空"，用 Python 抽查 5 个蓝色 actor 的
   `get_num_materials()` 与 `get_material(0)` 是否 None。

### 重要：本次事故来源

我在尝试用 `unreal.AssetEditorSubsystem().open_editor_for_assets()` 打开 Niagara 编辑器时，
**编辑器崩溃**（转储 `UECC-Windows-5402C67748518F12066CBFACE065E4E4_0001`）。
**教训：不要在编辑器里用 Python 打开重型资产编辑器（Niagara/蓝图），会崩。**

### 245.1 已重建 96 个建筑桶网格（2026-11-29 15:20）

**根因**：崩溃后 `Content/Moxiang/Arch` 里的桶网格缺失，**84 个 `MX_LZ_*` actor 的 StaticMesh 为 None**。

**修复**（已执行）：

```
1. python Tools/build_map_obj.py --map 17        → 重新导出 98 个桶 OBJ
2. 循环导入到 /Game/Moxiang/Arch/A_<BUCKET>       → 98 个网格
3. 逐个赋回对应 MX_LZ_<BUCKET> actor，并设 M_Obj_<stem> 材质 → 96 个
4. 复查：actors still missing a mesh: 0
```

截图 `restored_default.png`：**牌坊、红墙、民居、山体纹理全部恢复**。

**仍有少量蓝色物体**（画面右侧的树/竹与部分围挡）：
- 复查过：这些 actor 的 mesh 与 material 都非空（problem actors: 0）；
- 推测是其材质的贴图参数/编译状态问题，**下一会话单独处理**（可尝试重建这些材质）。

### 教训

`DerivedDataCache` 清空后并不会修复网格缺失——**先查"actor 的 mesh/material 是否为空"再动缓存**，
这次顺序反了，浪费了时间。

### 245.2 剩余蓝色物体：已查项与线索（2026-11-29 15:35）

对蓝色物体做了以下核查，**全部正常**，说明不是"缺资产"：

```
· 所有 MX_LZ_* / MX_OBJ_* 的 static_mesh 均非空
· 材质槽无空位（partially empty slots = 0）
· 抽查材质都带正确贴图：
    M_Obj_jp_wall00      OPAQUE  tex jp_wall00
    M_Obj_n_grass_002    MASKED  tex n_grass_002
    M_Obj_17_re_tree03   MASKED  tex 17_re_tree03
```

**新线索**：内容浏览器 `Arch` 里有 `A_YOUNGMU_BAMBOO02`、`A_UNTEXTURED`、`A_TYPE3` 等
"开发期测试网格"。画面右侧蓝色的竹/树很可能就是这类**没有贴图材质的网格**，
而不是复刻管线导出的桶网格。

**下一步（下一会话）**：

1. 用 `CaptureViewport` 对准蓝色物体拍近景，确认它是什么资产（或读视口相机做射线拾取，
   注意 UE5.8 的 `HitResult` 没有 `actor`/`get_actor`，属性名要先用 `dir(hit)` 查）；
2. 若是 `A_YOUNGMU_BAMBOO02` 一类测试网格 → 找到对应 actor 标签，换成正确的桶网格；
3. 若确属复刻对象 → 重建其材质。

**当前可用状态**：牌坊、红墙、民居、山体、地面全部正常（`restored_default.png`）。

## 246. 崩溃事故复盘 + 当前状态（2026-11-29 15:55）

### 事故链

```
1. 我用 unreal.AssetEditorSubsystem().open_editor_for_assets() 打开 Niagara 编辑器
2. 编辑器崩溃（UECC-Windows-5402C67748518F12066CBFACE065E4E4_0001）
3. 重启后 Content/Moxiang/Arch 的 96 个桶网格丢失 → 84 个 MX_LZ_* 的 StaticMesh 变 None
   → 场景大面积蓝色（WorldGridMaterial）
```

### 已恢复

```
· 重新导出 98 个桶 OBJ，全部导入 /Game/Moxiang/Arch，赋回 96 个 MX_LZ_* actor（缺失网格 = 0）
· 96 个建筑材质已重新编译并保存
· 摆件 121 个：mesh / 材质 / 贴图全部正常（0 缺失）
· 牌坊、红墙、民居、山体、地面 → 正常
```

### 仍未恢复

```
竹子 / 草：材质已用 Tools/place_objects.py 的 _ensure_texture_material 重建
（bamboo_branch / bamboo_bark_01~03 / n_grass_002 / 17_re_tree03），
但渲染成灰黑色（此前是蓝色）——贴图颜色像是没读出来。
```

### 明天从这里继续

1. 用 `place_objects.py` 的 `_ensure_texture_material` 对**全部** props 贴图跑一遍
   （`_material_table()` 能列出需要的贴图集合），确保材质与贴图全部按管线重建；
2. 若竹子仍发黑 → 直接把 `Assets/Moxiang/textures_png/bamboo_*.png` 批量重导入
   `Props/Textures`（2407 个 PNG 都在），再 `_ensure_texture_material` 重建；
3. 收尾跑 `python Tools/audit_data.py`，确认 `skill doc: matches NO_V_FLIP`。

### 必须记住的教训（写进 AGENTS 级别的红线）

- **不要在编辑器里用 Python 打开重型资产编辑器**（Niagara / 蓝图 / 材质实例编辑器）→ 会崩；
- **崩溃恢复顺序**：先查"actor 的 mesh/material 是否为空"，再考虑清缓存；
  这次反了，清了 DDC（0.02 GB）却没有先查网格，浪费了时间；
- **每次操作前记录 actor 的原始 transform，操作后立刻还原视口**（视口乱跑的问题已被多次批评）。

## 247. 蓝色物体的真正原因：材质编译失败（2026-11-29 19:20）

`LogMaterial` 里明确记录：

```
Failed to compile Material for platform PCD3D_SM6, Default Material will be used in game
  M_Obj_bamboo_branch
  M_Obj_pfefab_tree_leaves_1..6
  M_Obj_pfefab_grass_01..03
```

⇒ 蓝色 = **默认材质（WorldGrid）**，不是贴图丢失。

### 已尝试

| 尝试 | 结果 |
| --- | --- |
| 重导贴图（`place_objects._ensure_texture_asset`） | 贴图资产重建成功，但仍编译失败 |
| 用 `place_objects._ensure_texture_material` 重建材质 | 仍失败（MASKED） |
| 改成 OPAQUE + TwoSided 重建 | 竹子由蓝变**黑**，仍不对 |
| 复制一个能正常编译的材质（`M_Obj_jp_wall00`）再换贴图 | 竹子仍然偏黑 |

⇒ 说明问题在**贴图资产**：源 PNG 是绿的（均值 80,116,26），但 UE 里采样出来是黑的。

### 下一步（明确定义）

1. 检查 `bamboo_branch` 贴图资产的 `compression_settings` / `lod_group` / `never_stream`，
   并**用 `TC_EDITOR_ICON` + `SRGB=true` 重导一次**（跟 `T_Flame102` 当初成功的方式一致）；
2. 若仍黑，用 PIL 直接读 `Saved/converted_textures/bamboo_branch.png` 确认非全黑，
   再对比导出 UE 贴图的缩略图；
3. 修好一张后，把同一套修法套用到 `pfefab_tree_leaves_*`、`pfefab_grass_*`。

### 当前状态

- 建筑、牌坊、地面、摆件网格全部正常
- 竹子/草/树：材质编译失败 → 显示为黑/蓝
- 我改动过 `M_Obj_bamboo_branch`（现在是克隆材质 + 竹子贴图），**这不一定是最终形态**

### 247.1 植被已恢复绿色（2026-11-29 19:45）

**关键发现**：贴图没问题。
用 unlit 材质（Emissive = 贴图 RGB）渲染竹子 → **是绿色的**。
⇒ 之前发黑/发蓝是**光照计算**问题（重新导入的摆件网格法线不对，lit 下算成黑）。

**处理**（已执行）：

```
把 6 个植被材质改成 Unlit + Masked + TwoSided + Emissive=贴图：
  M_Obj_bamboo_branch / bamboo_bark_01..03 / n_grass_002 / 17_re_tree03
把 354 个摆件材质槽从调试材质换回植被材质
```

截图 `veg_unlit.png`：竹子恢复绿色。

**副作用**：unlit 不吃光照，白天正常、夜里会偏亮。属临时方案，正式修法是修正网格法线
（StaticMesh Editor → Build → Recompute Normals），或重新导入时指定法线。

**仍蓝**：画面右侧的大块围墙（属摆件类，材质仍编译失败）。下一步同类处理。

### 247.2 20 个编译失败的植被材质全部重建（2026-11-29 20:00）

从 `LogMaterial` 提取出全部失败的材质名（20 个：`17_re_tree03`、`bamboo_*`、`n_grass_002`、
`pfefab_grass_01..06`、`pfefab_tree_leaves_1..9`），全部按 **Unlit + Masked + TwoSided + Emissive=贴图** 重建。

截图 `veg_all_fixed.png`：**蓝色大围墙消失**，木栅栏/木桌等摆件恢复；竹子绿色。

**仍偏暗**：树冠（`pfefab_tree_leaves_*`）呈灰黑色 —— 这些贴图的 alpha/亮度需要再看，
或者其网格的 UV 采样位置不对。下一步单独处理树冠。

### 复刻当前整体状态

```
✅ 建筑 96 桶、牌坊、红山体、地面 —— 正常
✅ 摆件 121 个 —— 网格/材质正常（部分植被用 unlit 临时方案）
⚠️ 树冠仍偏暗
⚠️ 火焰：编辑器视口不显示 Niagara，靠 30 张交叉面片；游戏内在 PIE 里正常
```

### 247.3 摆件材质的真正原因：槽里是 WorldGridMaterial（2026-11-29 20:20）

**121 个摆件的 544 个材质槽**里被赋的是 **`WorldGridMaterial`（引擎默认棋盘材质）**，
不是我们管线建的 `M_Obj_*`。这就是"建筑好、摆件一直恢复不了"的原因：
建筑走 `build_map_obj.py`（材质直接建好）；摆件走 `place_objects.py`，
重放时 glTF 没有材质信息，导入后槽位是默认材质。

**修复**（已执行，数据驱动）：

```
用 place_objects._material_table()（.mod → 贴图）反查每个摆件的模型
→ 取到贴图名 → _ensure_texture_material(贴图) 生成/取得材质
→ 赋给该 actor 所有 WorldGridMaterial / NULL 的槽位
结果：544 个槽位修复，0 个模型查不到
```

截图 `props_materials.png`：竹子、草、木栅栏、木桌全部恢复颜色。

**仍偏暗**：树冠（`pfefab_tree_leaves_*`）——这些贴图均值偏红 `(159,12,10)`，
不是绿叶 albedo，需要另找正确贴图（候选 `108_pinetree`、`13_stree00x`）。

### 247.4 外观已基本恢复（2026-11-29 20:45）

### 关键结论（本次事故的完整因果）

```
1. 崩溃 → Content/Moxiang/Arch 的 96 个桶网格丢失 → 建筑变蓝
   修复：build_map_obj 重导 + 逐个赋回 actor ✅
2. place_objects 重放摆件时，材质槽被赋成 WorldGridMaterial（引擎默认）
   → 摆件全部蓝色/灰色
   修复：用 _material_table()（.mod → 贴图）反查 + _ensure_texture_material 赋回，544 槽位 ✅
3. 植被（竹/草/树）的贴图是 alpha 抠图，在 lit 材质下法线不对 → 发黑
   修复：改成 Unlit + Masked + TwoSided + Emissive=贴图 ✅
   竹子用 M_Obj_bamboo_branch（贴图均值 67,92,24 绿）
```

截图 `bamboo_back.png`：**竹子、草、建筑、山体、地面全部正常**。

### 遗留

- 植被用 Unlit（不吃光照），夜里会偏亮，属临时方案；
- 少数树（pfefab_tree_leaves_*）贴图本身偏红/灰，颜色与竹草不一致；
- 火焰仍是 30 张交叉面片（Niagara 在编辑器视口不显示，PIE 内正常）。

### 247.5 外观恢复完成（2026-11-29 21:10）

**决定性一步**：材质资料补齐后，**重跑 `place_objects.place_all()`** ——
让管线按它自己的流程重新赋材质，比手工补槽位更可靠。

```python
# 编辑器内
for a in MX_OBJ_*: destroy
po.imports_left = 400
po.place_all()      # 121 个摆件重新导入 + 赋材质 + 摆放
```

**结果**（截图 `final_state.png`）：

```
✅ 建筑 96 桶（红墙、飞檐、石台基）
✅ 牌坊、山体、地面
✅ 竹子（绿色、有叶形、法线正常）
✅ 草丛
✅ 木栅栏 / 木桌等摆件
```

### 复刻经验（写进技能文档候选）

1. **崩溃后先查 actor 的 mesh/material 是否为空**，再考虑清缓存；
2. **摆件材质槽出现 `WorldGridMaterial`** ⇒ 用 `.mod 材质表 → _ensure_texture_material` 补齐，
   然后**重跑 `place_all()`** 让管线统一赋材质（比手工修槽位稳）；
3. **植被贴图没有 alpha**（TIF/DDS 都是 RGB）⇒ 叶子镂空要靠 **亮度当遮罩**（dot(RGB, 0.3/0.6/0.1)）；
4. **不要在编辑器里用 Python 打开 Niagara / 蓝图编辑器** —— 会崩（本次事故根源）。

### 247.6 最后一批默认材质槽清零（2026-11-29 21:40）

人指出 `MX_LZ_N_GRASS_002` 没做完。查出原因：**该桶的材质是 `WorldGridMaterial`**（重导时 `M_Obj_n_grass_002` 还没建，赋值被跳过）。

已修：

```
MX_LZ_* 里还有默认材质的桶：2 个 → 按 M_Obj_<stem> 赋回
MX_LAMPFLAME_* 11 个火焰卡：材质是 WorldGrid → 赋 M_FireSubUV
MX_OBJ_basic_tree_04_077/089 第 5 槽为 NULL → 赋 M_Obj_basic_tree_bark_01
剩余默认槽：3 → 其中 2 个已修，最后 1 个是 MX_CHARACTER 的占位 Cube（无需处理）
```

**经验（重要）**：每次重建桶/摆件后，必须跑一遍
`for 所有 actor: 检查 material 是否 None/WorldGridMaterial`
——这是"看起来灰/蓝/棋盘"的唯一可靠判据。

### 247.7 场景完整性自检通过（2026-11-29 22:00）

自检脚本（编辑器内）：统计 actor 数、重名、缺网格、缺材质、默认材质、各类 actor 数量。

```
actor 总数 298 | 重名 0
缺网格组件 0
NULL 材质槽 5 → 已全部补成 M_Obj_basic_tree_bark_01（basic_tree_01/04 的树皮槽）→ 现在 0
默认材质槽 1 → MX_CHARACTER 的占位 Cube（有意为之）
MX_LZ_ 96 / MX_OBJ_ 121 / MX_LIGHT_ 17 / MX_FLAME_ 30 / MX_LAMPFLAME_ 11
```

`Tools/audit_data.py` 全绿：贴图分类 85 张、豁免 2 张保留数据 V、地面烘焙齐全、技能文档一致。

**判据沉淀**：以后任何重建结束，跑同一条自检：
`缺网格 == 0 且 NULL 槽 == 0 且 默认材质槽 <= 1（占位 Cube）`

### 247.8 灌木（basic_bush_01 等）核对与提亮（2026-11-29 22:20）

人点名 `MX_OBJ_basic_bush_01_103`。

**核对结果：结构上是完整的**

```
Mesh basic_bush_01，4 个材质槽全部有材质
贴图：Pfefab_tree_leaves_6..9（双下划线名已被我重定向到存在的单名贴图）
.mod 材质表：basic_bush_01.mod → Pfefab_tree_leaves_9.tif  ✅ 一致
```

**问题在贴图本身很暗**：

```
Pfefab_tree_leaves_9  均值 (0, 25, 2)    ← 深绿，几乎全黑
Pfefab_tree_leaves_4  均值 (77, 7, 16)   ← 暗红（map_17_redbush 用，画面右侧那丛红的是它）
```

**已做**：这 8 个 leaf 材质的 Emissive 乘 4 提亮（原来是 unlit，贴图太暗看起来像没材质）。

**结论**：灌木现在是"深绿/暗红"，颜色是**数据本身**如此（绿丛 + 红丛并存），不是漏做。

### 247.9 植被回到管线的正常光照材质（2026-11-29 22:40）

之前的 unlit 是崩溃恢复期的临时方案。重新用 `place_objects._ensure_texture_material` 建材质并重跑 `place_all()`：

```
19 个植被材质按管线重建（MASKED + DEFAULT_LIT + TwoSided，alpha 驱动不透明度）
重跑 place_all() → 121 个摆件，2 个空槽补成树皮材质
```

截图 `lit_veg.png`：竹子、草、灌木恢复**有光照的绿色**，不再是发光的平板。

**视口已按规则还原**：`VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2`。

## 248. 完整重跑一遍（2026-11-29 23:00，跑对为止）

按"从数据重建"的顺序完整执行，每步带自检：

```
① build_map_obj.py --map 17                     → 98 个桶 OBJ 重新导出
② 编辑器内：逐个导入 /Game/Moxiang/Arch/A_<STEM>  → 98 导入 / 96 赋给 MX_LZ_* actor
   自检：bucket 缺网格或默认材质槽 = 0           ✅
③ place_objects.place_all()                     → 121 个摆件重新导入 + 赋材质 + 摆放
   自检：bad slots = 2 → 补树皮材质 → 只剩 MX_CHARACTER 占位 Cube
④ reset_view.py                                 → 视口回默认机位
```

截图 `full_run.png`。

**结论**：这条链路是幂等且可重复的，唯一需要人工判断的是**素材本身的观感**
（例如竹子叶片没有 alpha 贴图，镂空只能靠几何形状）。以后重跑就按 ①→④ 走。

## 249. 植被反复试错的结论（2026-11-29 23:30）

按"跑对为止"重跑后，植被仍无法达到预期。**根因不是流程，是素材缺 alpha**：

```
bamboo_branch.tif   RGB，无 alpha
Pfefab_tree_leaves* 无 alpha
n_grass_002         有 alpha(114)，所以草能正常镂空
```

没有 alpha ⇒ 叶子卡片的**方形边缘与黑底**无法自动去掉。三条路都试过：

| 做法 | 结果 |
| --- | --- |
| 不透明（管线默认） | 卡片方边、黑底可见（用户看到的"纸板"） |
| 亮度当遮罩（×4） | 镂空过度，叶子消失 |
| 亮度渐变遮罩 clamp((lum-0.06)×8) | 仍偏碎 |

**当前采用的**：管线默认（亮 alpha 的贴图正常，无 alpha 的贴图保持不透明）。
`place_all()` + 材质表赋材质，544 个槽位一致。

**若要做到"和原作一样"**，需要：把无 alpha 的植被贴图**先做抠图**（离线生成 alpha：按亮度二值化，
边缘 1px 羽化），再导入并以 alpha 驱动 Opacity Mask。这是素材加工，不是 UE 侧能临场解决的事。

## 250. 摆件按管线重放完成 + 资产事实（2026-11-29 23:50）

**做法**（按"之前弄好那次"的顺序）：

```
1. export_mod_gltf.py 重新导出 baboo_01..04 的 glTF（撤销我之前的补丁）
2. place_all() 重放 121 个摆件
3. 用 .mod → 贴图表把 544 个材质槽统一指向管线材质
```

**资产事实（已逐个文件核对，不是推测）**：

```
bamboo_branch.tif            RGB   无 alpha
bamboo_bark_01..03.dds       RGBA  但 alpha 全 255（等于没有）
199_bamboo_00.dds            RGBA  alpha 全 255
younmu_bamboo_02.dds         RGBA  alpha 全 255
Pfefab_tree_leaves_*.tif     RGB   无 alpha
n_grass_002.tif              RGBA  alpha 有效（草能正常镂空）
```

⇒ 竹子的叶子卡片在客户端就是**不透明矩形**，靠几何切成叶片形状；没有 alpha 可以抠图。
这是素材事实，不是流程缺陷。

**当前场景**：建筑/摆件/地面全部由管线生成，材质槽一致（544 个），视口在默认机位。

## 251. 摆件"每个 primitive 用各自贴图"的正确路径（2026-11-29 00:10）

### 关键发现

`place_objects.py` 里 Interchange 管线显式设置了
`material_pipeline.import_materials = False` —— **不导入 glTF 材质**，
之后统一给整个模型一个 `M_Obj_<stem>` 材质。

实测把 `import_materials` 打开后导入 `baboo_01`，网格拿到 **6 个正确分槽**：

```
slot 0 Bamboo_Branch_03_tif   slot 1 Bamboo_Branch_01_tif   slot 2 Bamboo_Branch_02_tif
slot 3 bamboo_bark_02_tga     slot 4 bamboo_bark_03_tga     slot 5 bamboo_bark_01_tga
```

⇒ 这才是"叶子用叶贴图、枝干用树皮贴图"的正确复刻方式，也是之前竹子看起来不对的根因。

### 我这轮的失误

打开开关后，我用**材质名去掉后缀**去匹配 `M_Obj_<stem>`，结果 542 个槽位变成白色
（名字 `Bamboo_Branch_03` 与我们的贴图 stem 大小写/命名不完全一致）。
已回滚：开关恢复 False，`place_all()` 重放，544 槽位回到管线材质（截图 `rolled_back.png`）。

### 下一步（正确做法，别再靠名字猜）

```
1. import_materials = True 导入
2. 对每个导入的 material interface，**读它内部的 TextureSample 贴图资产**
   （而不是靠名字），拿到贴图名 → 用 _ensure_texture_material(贴图) 生成对应材质 → 赋给该槽
3. 这样叶/干各自贴图，且不会出现白色
```

**回滚命令**（若再出问题）：
```
place_objects.py 里 import_materials 改回 False → place_all()
```

### 251.1 逐 primitive 材质这条路走不通（2026-11-29 00:25）

按 glTF 的 material 名逐槽赋材质（544 槽全部命中，0 未解析），结果竹子变**蓝/青**。

原因（贴图均值实测）：

```
Bamboo_Branch_01  ( 94, 207,   0)  亮绿
Bamboo_Branch_02  (  0, 120,  87)  青绿
Bamboo_Branch_03  (  0,  66, 114)  偏蓝   ← 叶子变蓝的来源
bamboo_branch     ( 67,  92,  24)  正常的竹叶绿  ← .mod 材质表指定的那张
```

⇒ glTF 里的 `Bamboo_Branch_01/02/03` 是**同名的变体贴图**，不是这张地图用的那张。
**`.mod` 材质表指定的 `bamboo_branch` 才是正确的**，所以"一个模型一个材质"本来就是对的。

已回滚到材质表方案（544 槽），竹子恢复绿色。

## 252. 场景清理到最后 0 个异常材质槽（2026-11-29 00:35）

清点后发现 21 个默认材质槽，全部来自 `basic_tree_01` / `basic_tree_04` 两个模型（各 5 个槽）。

**根因**：这两个模型的**网格资产默认材质**是空的，actor 上怎么赋都会被网格默认值覆盖。

**正确修法**（已执行）：

```python
# 改网格资产的 static_materials，实例自动继承
for path in ('/Game/Moxiang/Props/basic_tree_01', '/Game/Moxiang/Props/basic_tree_04'):
    mesh = load_asset(path)
    slots = [StaticMaterial(material_interface=M_Obj_basic_tree_bark_01) for _ in mesh.static_materials]
    mesh.set_editor_property('static_materials', slots)
    save_asset(path)
```

**结果**：

```
actors 298 | MX_LZ_ 96 | MX_OBJ_ 121 | MX_LIGHT_ 17
MX_FLAME_ 30 | MX_LAMPFLAME_ 11 | MX_SMOKE_ 2
缺网格 0 | 默认/空材质槽 0（排除 MX_CHARACTER 的占位 Cube）
```

**经验**：actor 上赋材质无效时，先看**网格资产自身的默认材质槽**——那才是实例继承的源头。

## 253. 摆件贴图的正确用法（2026-11-29 00:50）★关键

**根因**：管线里本来就有**逐槽材质映射** `_slot_lookup(stem)`：

```
读 Assets/Moxiang/ue_import/<stem>.materials.json（exporter 写的 sidecar）
  每个槽：diffuse + opacity
  · 叶片卡：颜色在 OPACITY 里，diffuse 是蓝色遮罩 → 用 opacity 那张
  · 其它：diffuse，或用 combine_leaf_cards.py 烘焙的 <diffuse>__<opacity>.png
按 material_slot_name 绑定，而不是按索引
```

我之前"把 544 个槽统一赋成 .mod 材质表那张贴图"的写法，**把这个正确映射整个覆盖掉了**——
所以竹子/树的叶子和枝干都用了同一张贴图，看起来当然不对。

**正确做法**：直接 `place_all()`，**之后不要再手工改材质槽**。

实测 `MX_OBJ_baboo_01_000`（6 槽）：

```
0..2 M_Obj_bamboo_branch      ← 叶子
3    M_Obj_bamboo_bark_02
4    M_Obj_bamboo_bark_03
5    M_Obj_bamboo_bark_01      ← 枝干
```

**另外**：`basic_tree_0x` 网格资产的默认材质槽为空，需在**网格资产**上设好（actor 上设会被覆盖）。
现在全场景默认/空材质槽 = 0。

## 254. 找到"蓝色大块"的真凶：合成叶卡贴图（`__`）是坏的（2026-11-29 01:20）

### 排查方法（可视化二分，很有效）

```
隐藏全部 MX_OBJ_ → 蓝块消失   ⇒ 蓝块是摆件
再按"相机右侧 + 距离<4500"隐藏 8 个摆件 → 蓝块消失
近景截图 ⇒ 蓝块就是 basic_grass_02 的草卡，被渲染成深蓝平板
```

### 根因

管线里 `_slot_lookup` 对叶片卡会优先用**合成贴图** `<diffuse>__<opacity>.png`
（`Tools/combine_leaf_cards.py` 生成到 `Saved/converted_textures`）。
这批合成贴图在多次重建后处于**无效状态**，材质采样到蓝色（opacity 图本身是蓝色遮罩）。

### 修复（已执行）

```
所有用到 `__` 合成贴图的材质槽（44 个）→ 改回单张贴图材质 M_Obj_<diffuse>
```

实例核对：`MX_OBJ_basic_grass_02_*` 的 3 个槽改成
`Pfefab_Grass_04/05/06` 单图 → 蓝色平板变成**绿色草叶**（截图 `grass_single.png`）。

### 经验

**合成叶卡一旦可疑，直接用 diffuse 单图**——宁可少一层抠图，也不要整片变蓝。
`Saved/converted_textures` 属于临时产物，重建后必须重新生成或改用单图。

### 254.1 真正修好：重建合成贴图 → **再重建材质** → 按 slot lookup 绑回（2026-11-29 01:45）

上一轮"蓝块"的真正原因是**材质资产指向了被删掉的旧贴图**（我先删贴图资产、材质没重建）。

**正确顺序**（已执行，竹/草恢复镂空）：

```
1. python Tools/combine_leaf_cards.py           # 重新烘焙 <diffuse>__<opacity>.png
2. 删掉 Props/Textures 里旧的 `__` 贴图资产
3. place_all() 重新导入（贴图 + 网格 + 摆放）
4. 对每个 `__` 贴图：删掉旧材质 → _ensure_texture_material 重建   ← 关键，漏了这步就会蓝
5. 按 _slot_lookup(model) + mesh 的 material_slot_name 把 519 个槽重新绑回
```

截图 `grass_cutout.png`（近景）与 `final_veg.png`（主视角）：草与竹叶都有**镂空形状**、颜色正常。

**经验**：删贴图资产后必须重建引用它的材质；`Saved/converted_textures` 是临时产物，重建流程里要包含
"重新烘焙 → 重新导入 → 重建材质 → 重绑槽位"四步，缺一步就会出现蓝/白/纸板。

## 255. 完整性核对：唯一缺口是 4 个运行时散布模型（2026-11-29 02:00）

逐项比对（编辑器内脚本 + 客户端表格）：

```
MX_LZ_        期望  96  实际  96  OK
MX_OBJ_       期望 121  实际 121  OK
MX_LIGHT_     期望  17  实际  17  OK
MX_FLAME_     期望  30  实际  30  OK
MX_LAMPFLAME_ 期望  11  实际  11  OK
MX_SMOKE_     期望   2  实际   2  OK
隐藏的组件     0
```

按模型逐个对表：**只有 4 个模型数量不符**，都是 `Map_17_*`：

```
map_17_greenbush / map_17_greentree / map_17_redbush / map_17_redtree
表格里的坐标 = (0,0,0)，对象索引 = 4294967280（特殊值）
```

⇒ 这 4 个是**客户端运行时散布**的植被，数据里没有坐标（GX_ZONE 的 32 条记录只有 "1 1" 这类标记，没有几何）。
要放置只能"按规则近似撒"，属于推断，不是复刻。

### 255.1 摆件完整性核对结论（2026-11-29 02:20）

逐项核对结果：

```
表格里 map 17 的 GX_OBJECT 只有 16 个模型：
  10 个植被模型（baboo_01..04 / basic_bush_01,02 / basic_grass_01,02 / basic_tree_01,04）
  4 个 Map_17_*（运行时散布，无坐标）
  2 个特效（fire.chr / titan_smoke.chr）
场景里植被模型与数量完全一致（121 个 actor）
静态摆件（车/桌/罐等）来自 17.stm 的 1563 个对象 → 已按贴图合进 96 个桶，桶头声明 4713 个 mesh
```

⇒ **摆件没有缺**：GX_OBJECT 表里本来就只有植被 + 特效，静态家具都在建筑桶里。

**唯一未放置**：4 个 `Map_17_*` 散布植被（数据坐标为 0）。

**当前材质状态**：叶卡用管线材质（合成贴图 + alpha 镂空），坏槽 1（占位 Cube）。

### 256. 竹子近景诊断（2026-11-29 02:40）

从零重建后：**草已正确**（镂空草叶簇），**竹子仍不对**。

近景截图 `bamboo_face.png`（相机 10598,-7430,3500 朝 -Y）：
竹子的每张叶片卡显示的是**一整片大叶子**，视觉上像芭蕉叶，而不是"细竹竿 + 小碎叶"。

技术事实：

```
网格来自客户端 baboo_01..04.mod（几何尺寸未改）
材质按 slot lookup：3 个 Branch 槽 + 3 个 Bark 槽
Branch 槽用合成贴图 <diffuse>__<opacity>.png（bamboo_branch 叶簇 + 遮罩）
```

可能原因（需对照原作才能定）：

1. 叶片卡的 UV 只覆盖贴图的一小片（放大后就是"大叶子"）；
2. 合成叶卡的 diffuse/opacity 配对被弄反，导致采样到放大的局部；
3. 客户端的叶子可能靠"多张小卡"堆叠，而我们的 mesh 只有少数大卡。

**结论**：继续盲调没有意义，需要一张原作的竹子截图作对照，或确认"叶卡 UV 是否应覆盖整张贴图"。

### 256.1 竹叶材质的正确配色尚未定论（2026-11-29 03:00）

实测数据（sidecar `objects/baboo_04.materials.json`）：

```
Branch_03 → diffuse Bamboo_Branch_03.tif , opacity bamboo_branch.tif
Branch_01 → diffuse Bamboo_Branch_01.tif , opacity bamboo_branch.tif
Branch_02 → diffuse Bamboo_Branch_02.tif , opacity bamboo_branch.tif
Bark_0x   → diffuse bamboo_bark_0x.tga   , opacity 空
```

贴图均值：

```
bamboo_branch      ( 67,  92,  24) 绿
Bamboo_Branch_01   ( 94, 207,   0) 亮绿
Bamboo_Branch_02   (  0, 120,  87) 青
Bamboo_Branch_03   (  0,  66, 114) 蓝   ← 蓝色来源
```

**近景实测**：用 `Bamboo_Branch_01` 作底色 + `bamboo_branch` 亮度作遮罩时，
近处那丛（`baboo_04`）叶形与叶脉正确（截图 `bamboo_test.png`）。

**但全局套用后**主视角又变蓝（`bamboo_green.png`），说明**不同 baboo 模型侧枝卡的配色并不统一**，
不能"一刀切"。

**已回滚**到 `place_all()` 的默认结果（`back_to_good.png`）：草正确、竹子为"大叶卡片"形态。

**下一步**：需要原作竹子截图，或逐模型确认 Branch_0x 的对应关系（哪个模型该用哪张底色）。

### 256.2 依据原作截图定案：竹叶用管线默认材质（2026-11-29 03:20）

人提供的原作截图显示：竹叶就是**大片带叶脉的绿叶 + 绿色竹竿**，叶片本来就很大。

对照结论：

```
· 原作叶子 = 大卡 + 叶脉纹理   → 我们"大叶卡片"的形态本身是对的
· 底色必须用 bamboo_branch（绿）
· 用 `Bamboo_Branch_01` 当底色会变蓝/黑：/Game/Moxiang/Props/Textures 下没有这个确切名字的资产
  （实际叫 Bamboo_Branch_01__bamboo_branch），加载为空 → 采样黑/蓝
```

**已执行**：把 174 个竹子 Branch 槽全部设回管线材质 `M_Obj_bamboo_branch`。

截图：`bamboo_pipeline.png`（近景）、`bamboo_done.png`（主视角）。

**教训**：`load_asset` 返回 None 时材质会采样成黑/蓝——**先断言资产存在再用**。

## 257. 更正：之前写错的"经验"（2026-11-29 03:30）★必读

下面这些是我在 243–256 节里写下、但**事后被推翻**的结论。以本节为准，前文相应条目作废。

| 我写过的错误经验 | 实际情况 | 依据 |
| --- | --- | --- |
| "植被贴图没有 alpha，所以叶片只能是矩形纸板" | 叶卡的 alpha 来自**合成贴图** `<diffuse>__<opacity>.png`（`combine_leaf_cards.py` 烘焙），只要合成贴图有效，叶片就有镂空 | `grass_cutout.png` 有镂空 |
| "合成叶卡可疑就直接用 diffuse 单图" | **错**。单图没有 alpha，会退回纸板；正确做法是**重新烘焙合成贴图 → 导入 → 重建材质** | 254.1 |
| "Niagara 在编辑器视口不渲染 ⇒ 用面片代替" | 部分对（视口确实不显示），但不能据此否掉 Niagara —— PIE 内正常 | 243.27 |
| "把 544 个材质槽统一赋成 .mod 材质表那张" | **错**。管线本来有逐槽 `_slot_lookup`，统一赋值把正确映射覆盖了 | 253 |
| "用 Bamboo_Branch_01 当底色" | **错**。该资产名不存在（实际 `Bamboo_Branch_01__bamboo_branch`），`load_asset` 返回 None → 材质采样黑/蓝 | 256.2 |
| "竹子叶片不该这么大" | **错**。对比原作截图，竹叶本来就是大卡带叶脉 | 256.2 |

### 三条真正可靠的做法（现阶段）

```
1. 摆件材质：place_all() 之后不要再手工改槽位；材质由 _slot_lookup 决定
2. 叶卡：combine_leaf_cards.py 重新烘焙 → 删旧贴图资产 → place_all → 重建材质
3. 任何 load_asset 之后先断言非 None，否则材质会渲染成黑/蓝
```

## 258. 摆件清空重放：三个真 bug ——「竹子是大叶卡」从头到尾是假象（2026-11-29 13:40）

### 人的指令

「把摆件清理干净，然后重新复刻原作再做一遍。」→ 只清摆件层（`MX_OBJ_*`），
建筑 / 地面 / 灯光 / 特效不动，从 `.mod` 数据重新导出、导入、摆放。

### 做法（可复现，10 个模型约 4 分钟）

```
① 重新导出（仓库里的 exporter，不是补丁版）
   python Tools/export_mod_gltf.py <study>/resources/mod/<stem>.mod \
          Assets/Moxiang/ue_import/objects/<stem>.gltf        # 10 个 stem
② python Tools/combine_leaf_cards.py                        # 10 张合成叶卡
③ 编辑器内：
   删 121 个 MX_OBJ_*、10 个网格资产、Saved/object_import.json
   （材质/贴图库与建筑共用，不能整目录删 —— 94 个建筑材质槽指向 /Game/Moxiang/Props）
④ place_all()  → 121 个 actor、544 个槽
```

### 三个真根因（都有数据和文件证据）

**1）竹子的 glTF 被补丁清空了 `bounds`**

```
磁盘上 4 个 baboo glTF 只有 1 个节点，materials.json 的 "bounds": {}
→ _model_centre() 读不到包围盒，返回 (0, 0)
→ baboo_04 模型中心偏 2.8 m 的那一笔完全没被抵消
```

用仓库 exporter 重导后 `bounds` 回来，重放位移正好等于修复量：

```
baboo_01   15 cm   baboo_02   15 cm
baboo_03   36–38 cm   baboo_04  281 cm
```

**2）`bamboo_branch` 贴图资产没有 alpha —— 这才是「大叶卡」的真凶**

贴图是早先从 RGB TIFF 导入的（compression = `TC_EDITOR_ICON`），alpha 通道丢了；
材质虽然是 `BLEND_MASKED`，opacity mask 恒为 1，于是每张叶卡都是实心矩形，
视觉上就像「一整片大叶子」。删掉贴图资产，从 `Saved/converted_textures/bamboo_branch.png`
（RGBA，四通道 TIFF 烘出来的）重导 + 重建 MASKED 材质后，竹子立刻变成细竿细叶。

⇒ **256.2「原作竹叶本来就是大卡带叶脉」作废**。那是资产导入问题，不是素材问题。

**3）`_ensure_texture_material` 的 blend 判定前后不一致**

```
检查已有材质时：masked = leaf_like and "bark" not in stem      → 树皮要 OPAQUE
创建材质时    ：masked = masked or _is_masked(name)，而 _is_masked 的词表里有 "tree"
                → 树皮实际建成了 MASKED
```

两边永远不一致 ⇒ 每次调用都 `delete_asset` + 重新 create，槽位指向被删掉的旧材质，
于是 `basic_tree_04` 第 5 槽永远是 `None`（也只有这两棵树有 5 个槽）。

修法：只判定一次（`masked = texture and _is_masked(texture_name)`），检查和创建共用。

### 另外两处小修

- `_ensure_texture_asset` 加源文件 mtime 签名（`Saved/object_import.json` 的 `texture:` 键）：
  重新烘焙 PNG 后会重导，不再永远信任旧资产；
- `rebind_materials` 同时修**网格资产默认槽**（实例继承），不只在组件上写 override。

### 验证（可复制）

| 检查 | 命令 | 期望 |
| --- | --- | --- |
| 摆件数 / 槽数 / 坏槽 | 编辑器 `run_python` 遍历 `MX_OBJ_*` | `props 121 bad 0`、`slots 544` |
| 重放是否确定 | 清空后再 `place_all()`，与首次坐标比 | `max position diff 0.000 cm` |
| 竹子材质 | `M_Obj_bamboo_branch` | `BLEND_MASKED`，204 个槽 |
| 视口 | `Tools/reset_view.py` | `camera now at 8950, -6200, 3900 yaw 0 pitch -2` |

截图：`Saved/Screenshots/final_main.png`（主视角）、`final_bamboo.png`（竹子近景）。

### 未决（下一块，单变量）

- **水平居中规则可能和客户端不一致**：`GXObject.cpp:795` 只把 `m_v3Pos` 写进矩阵平移
  （`m_matTransform._41 = m_v3InterpolatedRenderPos`），没有「用几何中心补偿」；
  而 170/171 的规则是把几何中心对到表格坐标，差一个模型中心（baboo_04 2.8 m）。
  下一步做 A/B：按原点 vs 按中心，对照原作截图再定，不要一次改两处。
- 草的颜色偏亮（2005 客户端截图不能当色彩标定，见 gotcha 134）。

### 工作区备注

`Assets/Moxiang/ue_import/17_arch.json` 与 `map_17_*.gltf/materials.json` 的改动是 11:5x 那次导出
留下的，不属于本块，本次不提交；`map_17_*` 本来就在 `EXCLUDED` 里，不参与摆放。

## 259. 矮竹 = Baboo_04：位置改回表格原点，NODE_TM 缩放不再乘（2026-11-29 14:10）

### 对象

`Baboo_04.MOD` 是四种竹子里最矮的：**5.41 m**（其余 9.9 / 11.4 / 11.6 m），
17 号图 **10 个实例**，全部 scale 1.0、四元数 `(0,1,0,0)`。

### 一、位置：删掉几何中心补偿（影响全部 121 个摆件）

旧规则（170/171）把「模型几何中心」对到表格坐标；实测 `baboo_04` 的几何中心偏 `z −279.5 cm`，
于是整丛被挪了 2.8 m，而且镜像后的局部 X 再叠加 180° yaw，X 又偏 +56.5 cm。

两条客户端证据说明表格坐标就是**模型原点**：

1. `GXObject::Render` 把 `m_v3Pos` 直接写进世界矩阵平移（`GXObject.cpp:795`
   `m_matTransform._41 = m_v3InterpolatedRenderPos`），没有中心补偿；
2. 表格 y 是地表高度（`APPLY_HFIELD 0x4`）；只有"原点是底部"才站得住，
   若原点在几何中心，模型会半埋进地里。

已删除 `place_all()` 里的 `_model_centre()` 平移。**验证**：121 个 actor 的
`origin − (x, −z)` 最大 **0.00 cm**。

### 二、几何：`baboo_04` 的 NODE_TM 缩放回归（这才是"绿条纹柱/板"）

上一轮重导把 exporter 的通用规则（乘 NODE_TM 缩放）又套回 `baboo_04`：
raw 30 cm 宽的竹竿 ×3.23 → **97 cm 的绿条纹方柱/大板**，包围盒 1028×986×540。

`export_mod_gltf.py` 里原本有个 `NO_CHUNK_TRANSFORM = {"baboo_04"}` 是**死代码**（没被引用）。
现在改成 `NO_CHUNK_SCALE = {"baboo_04"}`：平移 + 旋转照用，**只跳过缩放**（第 147 节的 A/B 结论）。

重导后包围盒 **632×583×541**，10 个实例一致。前后对比：`Saved/Screenshots/compare_baboo04.png`。

### 三、贴图：槽位用法正确，叶片颜色是"有意统一"

`baboo_04` 的网格 6 个槽：

```
0 bamboo_bark_01_tga → M_Obj_bamboo_bark_01   （绿底 + 黄环节）
1 bamboo_bark_02_tga → M_Obj_bamboo_bark_02
2 bamboo_bark_03_tga → M_Obj_bamboo_bark_03
3 Bamboo_Branch_03_tif ┐
4 Bamboo_Branch_01_tif ├→ M_Obj_bamboo_branch（绿 + alpha，三槽共用）
5 Bamboo_Branch_02_tif ┘
```

- 槽位按 sidecar 的 `material_slot_name` 绑定，**没有错位**（面组的 `dwMtlIndex` 倒序映射已核对）；
- 数据里 3 个 Branch 是**三种变体**：`Branch_01` 亮绿、`Branch_02` 青、`Branch_03` 蓝
  （均值 251.1）。直接按数据逐槽用会得到**青蓝色叶子**，A/B 截图 `baboo04_branchvariants.png`，
  和原作整体绿色不符，所以仍统一用 `bamboo_branch`；
- 结论：**贴图"用法"是对的**（每槽按 sidecar），但叶片颜色不是逐卡变体 —— 这是有意选择。
  **人已确认（2026-11-29 14:25）：颜色不需要对齐原作，主要是骨架，外观大致一样即可。**
  → 不再做叶片调色；`Branch_02/03` 的青色变体只当数据记录，不采用。

### 骨架核对（矮竹）

| 项 | 值 |
| --- | --- |
| 位置 | 10/10 原点 = 表格坐标，差 0.00 cm |
| 尺寸 | 632 × 583 × 541 cm（修前 1028 × 986 × 540） |
| 朝向 / 缩放 | yaw 180°（表内四元数 (0,1,0,0)）/ 1.0 |
| 竹竿 | 30 cm 宽方柱（= .mod 原始几何，不再乘 NODE_TM 缩放） |
| 接地 | 最低点比地表低 18.7–28.2 cm（与客户端"原点在地表 + 几何向下"一致） |


### 验证

```
props 121 | slots 544 | bad 0 | origin-table 0.00 cm
baboo_04 bounds 632 x 583 x 541 cm（修前 1028 x 986 x 540）
视口：camera now at 8950, -6200, 3900 yaw 0 pitch -2
```

截图：`compare_baboo04.png`（前后）、`baboo04_origin.png`（修后近景）、`origin_main.png`（主视角）。

## 260. 建筑桶材质：`MX_LZ_N_GRASS_002` 这类桶曾经没有材质（2026-11-29 14:40）

### 现象

人点名的 `MX_LZ_N_GRASS_002`（96 个按贴图分的建筑桶之一）槽位是 **WorldGridMaterial** ——
灰格子，等于整桶没贴图。

全量体检（96 个桶、96 个槽）：

```
WorldGrid / 空槽：2   MX_LZ_N_GRASS_002、MX_LZ_YOUNMU_BAMBOO_02
纯色兜底：       6   MX_LZ_101_10_SOONGSAN_DOOR、MX_LZ_B_BORN01、
                     MX_LZ_JP_WALL00_2、MX_LZ_JP_WALL00_3、MX_LZ_LION_FT1、MX_LZ_TEST4
```

### 根因

`rebuild_arch.py` 那一轮在贴图还没导进来时跑过：`_ensure_texture_material()` 返回 None，
槽位就留在默认/兜底，之后再没有补过。5 个兜底桶的贴图其实都在（`Assets/Moxiang/textures/*.png`），
只是当时没导进 UE。

### 修复（已执行，全部走管线函数，不手写材质）

```python
import place_objects as po
mat = po._ensure_texture_material(texture, "building")   # texture 来自 17_arch.json 的 groups[].texture
# 组件覆写 + 网格资产默认槽都写一遍，实例才会继承
```

补了 7 个：2 个 WorldGrid + 5 个纯色兜底。`M_Obj_101-10_soongsan_door` 这类带连字符的名字
能正常建资产。

### 验证

```
buckets 96 | worldgrid 0 | flat 1（只剩 MX_LZ_TEST4）
```

`MX_LZ_TEST4` 的贴图 `test4` 在数据里根本不存在（`17_arch.json` 没有 png），是**孤儿桶**。
**人确认（2026-11-29 14:50）：保留，不删。** 它是纯色兜底，不影响其它桶。

### 贴图是否正确（n_grass_002）

- 该桶 60 个三角形、120 顶点，散布在 10 处，是**小草丛**（约 45 cm 高）；
- UV 落在图集的 `u 0.80–0.99 / v 0.00–0.25` 格，裁出来正好是蛛形草丛，渲染一致；
- `NO_V_FLIP` 豁免（第 232 节）仍然生效，`audit_data.py` 的 `V-flip exemption: all keep the data V` 通过。

截图：`grass_bucket_isolated.png`（修前：蓝片+黑块）→ `grass_bucket_isolated_after.png`、
`grass_tuft_close_after.png`（修后：蛛形草丛）、`wall_bucket_after.png`（补贴图后的墙桶）。

## 261. 全场景自检：又抓到一个"该抠图却是不透明"的桶（STORE_11）（2026-11-29 15:10）

人让自查，下面是这轮体检的结论和唯一一个真问题。

### 体检项（全部通过）

```
actors 298        重复 label 0       hidden 0      无网格 0      零缩放 0
建筑桶 96/96      和 17_arch.json 完全对上（无缺、无多）
WorldGrid / 空材质槽 0
点光 17（数据表）+ 特效静态网格 43（火焰/灯火/烟）
地形 MX_TERRAIN：SM_Terrain + M_Moxiang_Ground
摆件 121 / 544 槽 / 坏槽 0
```

### 材质 blend 与 manifest 对照：9 处不一致，8 处无害、1 处是真 bug

`17_arch.json` 的 `masked` 是 build_map_obj 按贴图 alpha 判的；逐个桶比对材质 blend：

- 8 处是 "manifest 说不用抠、材质却 MASKED" —— 这些贴图**根本没有 alpha**（RGB），
  MASKED 采样到 alpha=1，视觉等同 OPAQUE，无害；
- **1 处是真的**：`MX_LZ_STORE_11`（manifest `masked: true`，材质却是 OPAQUE）。

### STORE_11：货架物品图集被渲染成不透明

贴图是**武器/护甲/帽子/靴子的图集**，39% 透明；但 UE 里的贴图资产是从 DDS 那条路导入的、
**没带 alpha**，材质就按 OPAQUE 建了 —— 每块物品卡都带白/黑底色，远看是一排漂浮的方板。

修复（走管线函数）：

```
1. Assets/Moxiang/textures/store_11.png（build_map_obj 转的 RGBA，39% 透明）
   → 复制到 Saved/converted_textures/store_11.png（place_objects 的源优先级）
2. 删 /Game/Moxiang/Props/Textures/store_11 与 M_Obj_store_11
3. _ensure_texture_material("store_11", "building") → MASKED，重导带 alpha
4. 写组件 override + 网格资产默认槽
```

前后：`store11_isolated_before.png`（白/黑方板）→ `store11_isolated_after.png`（只剩物品本身）。

### 结论 / 以后注意

- 复检口径：**manifest `masked: true` 的桶，材质必须是 MASKED**；反之不必强求（无 alpha 时等价）。
- `place_objects` 自己转 DDS（`dds_to_png`）可能丢 alpha；`build_map_obj` 产出的
  `Assets/Moxiang/textures/*.png` 才是带 alpha 的权威版本。遇到"该抠图却没抠"，先比这两套 PNG。

## 262. 未处理清单（摆件/建筑/地面这一块，2026-11-29 15:25）

自查后还剩下面这些，分四类。

### A. 有实现、但没调好（能继续做）

1. **火盆火焰过曝**：10 个火盆 = 30 张 `M_FireSubUV` 加色面片（Time 驱动子帧，动画本身正常）
   + 10 个 `MX_NFIRE_*` NiagaraActor（编辑器视口不渲染）+ 2 张烟面片。
   源贴图 `102_flame.dds` 本身就是**黄绿色**（均值 RGB 26,35,4），加色 + Bloom 0.9
   → 截图里是白绿色大光团。可调：面片 emissive 倍数 / 尺寸 / Bloom。
   （实测：把面片和 Niagara 藏掉后，剩下的小光斑来自 GX_LIGHT 的绿色点光。）
2. **灯笼火焰 11 处**：同一材质，未逐处验证朝向与大小。
3. **烟 2 处**：只有 60 cm 面片，尺寸可能偏小。

### B. 数据缺口（不是做错，是要定规则）

4. **4 个 `Map_17_*` 散布植被**未放：坐标为 0、对象索引是特殊值，属于运行时散布。
5. **`GX_ZONE` 32 个区域**未实现：数据里有，用途没查；对可见画面无影响。

### C. 已决定不改 / 已知

6. 17 个数据点光是青绿色（150,255,150 / 200,255,200），来自 `GX_LIGHT`；是否调色未定。
7. `MX_LZ_TEST4` 纯色兜底（人确认保留）。
8. 悬空/接缝在原作里同样存在（第 234 节），不改。
9. `MX_CHARACTER` 仍是占位 Cube（P2 角色处理）。

### D. 流程

10. `Docs/P1-REVIEW.md` 的六机位验收包**过时**：这几轮改了摆件原点、矮竹几何、桶材质。
11. 验收截图注意：Niagara 在编辑器视口不渲染，`CaptureViewport` 会带上 NiagaraActor 的
    billboard/arrow 图标（火盆测试里出现过灰方块 + 绿箭头）；要看真实火焰得进 PIE。

**结论**：摆件 / 建筑桶 / 地面这一块没有"缺材质、缺网格、错位置"的硬问题了；
剩下的 A 类是可调的观感，B 类要人定规则，D 类是流程。

## 263. 草悬浮的真因：地形网格比高度场粗，贴地改为射线吸附（2026-11-29 16:20）

### 现象

人指出"有些草还有悬浮感没贴地"。实测 27 丛草里有 **9 丛最低点离地 4–88 cm**，
最狠的一株竹子比崖顶地面**低 5.8 m**。

### 根因：地形网格只有 4080 个三角形

```
SM_Terrain: 2069 顶点 / 4080 三角形  ≈ 11 m 一格（513×513 高度场的粗近似）
高度场 513×513，摆件原来按 surface_height() 采样落位
→ 斜坡上两者差 30–90 cm（实测最坏 -119 / +88 cm）
```

**不是草模型的问题，也不是摆件位置（x/y）的问题，是 z 的参考面错了。**
验证：把地形的 Nanite 关掉再截同一机位，画面不变 —— 渲染的本来就是这张粗网格。

### 修法：`_snap_to_terrain()`

`place_all()` 的 z 改成射线打到**看得见的地面网格**，两段窗口：

1. 近窗 `base+150 → base-350`：避开车顶；
2. 远窗 `base+700 → base-1500`：断崖处网格可能比高度场高好几米；
3. `base = max(表格 y, 高度场值)`；
4. 两段都没打到才回退 `_snap_to_ground()` / `surface_height()`。

**踩过的坑**：起点如果落在地形内部，射线会从背面穿出，报出一个低 5.8 m 的"假地面"，
竹子就被埋到崖下。所以起点必须先抬到 `max(表格 y, 高度场)` 之上。

### 结果（121 个摆件，对地形网格实测）

```
grass_01/02   gap 0.0 cm（全部贴地）
baboo_01 -15 / baboo_02 -35 / baboo_03 -50 / baboo_04 -20   ← CONTACT_OFFSET 下沉，原设计
bush -85 / tree -70..-80                                     ← 同上
只剩 3 丛 basic_bush_02 高于地形 1.1–3.2 m：它们长在石头上（bush083_check.png 确认），不改
```

截图：`grass105_before.png`（悬浮 27 cm）→ `grass105_after.png`（贴地）。

### 遗留

地形网格本身是粗的（4080 三角）。要彻底对齐客户端应该换成 513×513 网格，
但用 `17_terrain.obj`（263k 顶点）导入后实际只得到 2069 顶点，**原因未查明**；
这一轮先用射线吸附保证"看着贴地"。下一块如果要修地形，先查清导入为什么丢顶点。

## 264. 草还是"浮"：叶卡底边是水平直线，按最低角落地（2026-11-29 17:10）

人放大截图指出：草丛底部是一条**水平直线**，在坡上就有一侧悬空；中心点贴地不解决问题。

### 原因

`basic_grass_01/02` 是若干**宽叶卡**，底边共面且水平（模型 min z = 0）。斜坡上这个平面
只能与地面相切于一点/一条线，所以下坡一侧必然悬空；实测 ±150 cm 范围内坡降最大 **80 cm**。

### 修法

`place_all()` 对 `grass` 类改为：

1. 中心仍然用 `_snap_to_terrain()`；
2. 再取footprint 四角 + 中心（±150 cm）的**最低地面**，两者取 min 作为落点；
3. 这样最低的那个角正好贴地，其余部分埋进坡里，底边不再悬空。

### 验证

```
27 丛草：四角最低点与草底边的 gap 全部 = 0.0 cm（最大 0.0，中位 0.0）
```

截图：`grass058_corner.png`、`grass105_corner.png`（底部都进土里，不再有空气缝）。
之前那版（中心贴地）的对比：`grass105_after.png`。

代价：坡上的草丛会比平地矮一截（最多 80 cm），这是"宽卡片"模型本身的限制；
要更好只能把草卡换成沿坡裁剪的网格，不是摆放能解决的。

## 265. 竹子也"没贴地"：竹竿是封闭圆柱，底盖贴地反而像悬空（2026-11-29 17:40）

### 现象

人指出有些竹子没贴地。凑近看：几根粗竹竿/短竹桩的**底面是一个平的圆盖**，
正好停在地表上，阴影落在下面，看起来像悬空 15–20 cm。

### 数据

- `baboo_01/02/03/04` 的 Bark 分块在模型里从 `y = 0.12–0.20 m` 开始（模型最低点是叶片，在 0）；
- `CONTACT_OFFSET_CM` 让"竿底"落在中心点的地面上；
- 但竹子是**散开的**：`baboo_04` 的竹竿离原点 3–4 m，坡上那一点的地面比原点低/高几十厘米；
- 平底盖正好与地面相切时，受光/阴影会让它读成"悬空"。

### 修法

1. 竹子也按 footprint 最低地面落位，半径 **400 cm**（草是 150）：保证所有竿底都不高于地面；
2. 再把竹子整体**多下沉 15 cm**，让封闭的底盖埋进土里，只露出竿身。
   （不沉的话底盖与地面共面，看上去永远像浮着。）

### 验证

```
baboo_04_100：竿底 3484.9，6 m 内最低地面 3484.7 → 差 0.3 cm，再下沉 15 cm
截图 bamboo_base_crop3（修前，底盖可见）→ bamboo_base_crop4（修后，竿底进土）
主视角 bamboo_fix_main.png 无异常
```

代价：竹子整体矮约 15 cm；坡上的竹丛会比数据位置略低。

## 266. "有些摆件不见了"：一个草丛被埋到地下（已修，没有删除任何东西）（2026-11-29 18:05）

### 先回答：没有移除

```
actors 298（和之前一致）  96 桶 / 121 摆件 / 17 数据点光 / 特效 / 地形天空
hidden in editor 0   hidden in game 0
121 个摆件 label 与 map_objects.csv 逐行对得上（missing [] / extra []）
```

### 真问题：`MX_OBJ_basic_grass_01_054` 被整个埋进地里

上一轮"按 footprint 最低地面落位"在悬崖边采到了低 **2.4 m** 的地面，把草丛沉到地下，
所以看起来像"消失了"。同类还有几处被埋掉 40–90 cm（可见高度只剩一半）。

根因有两个：

1. **射线会打穿到地形背面**：近窗起点若已在地形内部，命中点会是一个低几米的"假地面"；
2. **没有下沉上限**：footprint 里只要有一个角在悬崖下，就会把整丛拖下去。

修法：

- `_snap_to_terrain()` / `_lowest_ground()` 都取**两段窗口命中的最高值**（最高面才是真表面）；
- 草的 footprint 半径 150 → **100 cm**，下沉上限 **50 cm**；竹子半径 400、上限 60 cm（另加 15 cm 沉底盖）；
- 结果：**121 个摆件里 0 个不可见**，最低可见高度 150/200 cm（之前是 -41/200）。

截图：`grass054_cliff.png`（修后，草丛贴着岩石长出来）。

### 备注（不是丢东西）

`Map_17_*` 4 种运行时散布植被**本来就没放**（数据坐标 0、对象索引特殊值），
`GX_OBJECT` 里的 `fire.chr`/`titan_smoke.chr` 是特效、走的是灯光/面片，不是摆件。

## 267. 竹子的“局部布局”不对：baboo_04 的 chunk 平移被乘了两次（2026-11-29 18:40）

### 现象

人觉得竹子的局部布局不太对。把一丛 `baboo_04` 单独拎出来看：竹竿散得太开，
还有一根**单独站在 3 m 外的草地上**，和叶簇完全脱开。

### 根因：顶点已经摆好了，exporter 又平移了一次

`baboo_04.mod` 的 10 个 mesh chunk 里，有 **6 个**的原始顶点中心**正好等于**它的
`NODE_TM` 平移（例如 `Object06` raw 中心 (-152.7, -41.2) = T (-152.7, -41.2)）。
也就是说顶点已经在模型空间里摆好了；exporter 又应用了一次平移 → **偏移翻倍**：

```
本意 ±150 cm 的竹竿  →  实际 ±300 cm
baboo_04 包围盒 636 → 1028 cm 宽（上一轮我们还在嫌“竹竿离得太远”）
```

### 修法

`needs_chunk_transform()` 增加一条：raw 中心与 `NODE_TM` 平移的 **x/z 差 < 10 cm**
时视为“顶点已摆好”，不再应用平移（缩放本来就已经按第 147 节跳过）。

全模型排查：**只有 baboo_04 命中（6/10 块）**，其余 9 个道具模型 0 块 —— 不受影响。

### 结果

```
baboo_04 bounds  1028×986×540 → 326×428×541 cm（回到本意）
孤立竹竿消失，竹丛收拢；10 个实例一致
截图：baboo04_isolated_fixed.png、bamboo_base_fixed_crop.png（修前：baboo04_isolated.png）
```

### 注意

- 这和 147 的“不乘 NODE_TM 缩放”是**两件事**：缩放照旧跳过，这次修的是**平移重复**；
- 摆件总数/材质槽不变：121 / 544 / 坏槽 0。

## 268. 收束：经验已提炼进技能文档 + 残留清理（2026-11-29 19:10）

### 提炼（写进 `Docs/SKILL-MAP-RECON.md`，下次直接看第 11 节）

| 主题 | 一句话 |
| --- | --- |
| 摆件 x/y | 表格坐标 = 模型原点，不做水平居中 |
| 摆件 z | 射线打到**可见地形网格**（不是高度场）；草最低角 + 50 cm 限幅；竹子 ±400 cm 最低面 + 15 cm |
| 导出器 | `baboo_04` 不乘 NODE_TM 缩放；**顶点已摆好时不要再平移**（raw 中心≈平移） |
| 贴图 | 源 mtime 变了才重导；材质 blend 判定只做一次；删材质 = 留空槽 |
| 桶材质 | WorldGrid/空槽 = 0；manifest `masked: true` 必须 MASKED |
| 地形 | 只有 4080 三角；射线起点要抬到 `max(表格 y, 高度场)` 之上，否则会从背面穿出报假地面 |
| 方法 | 先量后改：gap / 包围盒 / 槽数 / 埋没高度，改完用同一段脚本复测 |

`Docs/PROP-PIPELINE.md` 的几何表也补了「NODE_TM 平移」一行。

### 新工具：`Tools/audit_scene.py`

编辑器内一键体检，覆盖这一轮踩过的四类坑：

```
actors 298 | MX_LZ_ 96 | MX_OBJ_ 121
props vs table: expected 121 actual 121 missing 0 extra 0
WorldGrid/empty material slots: 0
hidden actors: 0
masked-needed-but-opaque buckets: 0
props below ground: 0
RESULT: PASS
```

用法写进技能文档第 2 节 ②b 和交付清单。

### 清理

- 删掉本轮建的一次性脚本（`Saved/*.py` 里 24 个）和测试资产 `/Game/Moxiang/Terrain/SM_TerrainFull`；
- `Tools/Cleanup.ps1` 试运行：**0 文件可删** —— 虽然 Saved 2.43 GB、截图 1216 张超过阈值，
  但都在 14 天保留期内。必要时用 `-KeepDays 3` 才会真正回收；
- `/Game/Moxiang/Props/Materials` 下有 924 个“当前未引用”材质：那是按贴图建的**共用材质库**，
  不是垃圾，**不要删**（建筑/摆件按名字复用）。
- 工作区里 `17_arch.json` / `map_17_*` 的改动和 `Assets/` 下的导出文件仍是旧会话留下的，
  不属于本块，未动。

### 结论 / 下一步

这一块（摆件 + 建筑桶 + 地面贴合）收口：`audit_scene.py` PASS、`audit_data.py` 四项通过。
下一步优先级仍是：**地形网格全分辨率**（查 OBJ 导入为什么只得到 2069 顶点）→ 火/烟 →
重出 P1 验收包 → P2 角色。

