# DeepSeek UE5 执行经验知识库

> **引擎：UE 5.8.4｜核对：2026-12-09｜本机源码：已核对关键 API｜性质：长期维护**
>
> 读者：在本工程执行 C++、编辑器 Python、MCP、资产导入、测试与打包任务的 DeepSeek/agent。
>
> **这不是任务授权书。** 当前做什么只由 [`Docs/workflow/current.json`](../workflow/current.json) 及其任务卡决定；
> 本手册只回答“怎样用 UE5 正确地做、怎样证明做对了”。阅读本手册不代表可以重建地图、继续角色创建、
> 批处理资产、重启编辑器或打包。

## 0．先记住这十条

1. **官方机制优先**：本机引擎源码 → 对应版本官方文档 → 本工程最小实测；旧研究和示例只提供参照。
2. **当前任务优先**：先读 `current.json`、任务卡、最新交接；不要通读全部历史，不要凭记忆续作。
3. **UMG、Enhanced Input、DataTable 是硬约束**：不要退回 Canvas HUD、逐帧按键轮询、生成 C++ 常量表。
4. **导入成功 ≠ 数据正确；编译成功 ≠ 功能正确；打包成功 ≠ 整包可玩。**
5. **一个样本的规律不是格式规范。** 坐标、缩放、材质、透明、骨骼和动画修正都必须有样本外验证。
6. **缺失源数据就停止。** 不允许跨版本静默替代，不允许把占位值写成“国服原值”。
7. **一次只改一个变量。** 改前留基线，改后跑门禁；同类尝试两轮没有新证据就停下重推。
8. **编辑器是用户正在看的现场。** 不擅自关闭，不改窗口布局，不用 `Tools/RunGame.ps1` 做日常验证。
9. **证据必须打在最外层。** 脚本返回 0、Actor 数量正确、截图看似正常，各自都可能漏掉另一类错误。
10. **提交前写清覆盖与盲区。** 没验证的项目写 `⚠️ 未验证`，不要用肯定语气掩盖。

## 1．知识的可信度与冲突处理

### 1.1 四种标签

| 标签 | 含义 | 可以怎样使用 |
| --- | --- | --- |
| **[官方]** | 本机 5.8.4 源码或对应版本 Epic 文档证实 | 可作为实现机制依据，仍需检查参数与生命周期 |
| **[项目实测]** | 本工程某日期的日志、测试、截图或测量证实 | 可复现该场景；不能自动推广到其他资产/版本 |
| **[启发式]** | 有助于定位问题的经验，不是引擎保证 | 只用于提出假设，必须再实验 |
| **⚠️ 未验证** | 有入口或推测，但当轮没有跑通 | 不得写成“已支持”“已恢复”“已完成” |

### 1.2 冲突时听谁的

- **任务范围**：`current.json` → 任务卡 → 用户当轮明确指令。
- **UE API/机制**：本机 `Engine/Source` → 对应 5.8 官方文档 → 本工程实测。
- **原客户端事实**：固定版本源文件与解析证据 → 可复核转换结果 → 旧笔记。
- **项目历史做法**：只说明当时发生过什么，不能压过当前官方机制与最新实测。

本机引擎根目录：

```text
C:\Program Files\Epic Games\UE_5.8
```

查到 API 后记录 `文件:行号`、引擎版本和日期。不要只写“UE 会自动处理”“官方推荐如此”。

### 1.3 每条新经验的最小记录

```text
结论：
标签：[官方] / [项目实测] / [启发式] / [未验证]
版本与日期：
证据：源码文件:行 / 官方 URL / 日志 / 测试 / 截图 / 测量文件
可复制验证命令：
期望输出：
覆盖范围：
没有证明什么：
升级或换资产时要复核什么：
```

## 2．开工与收尾：DeepSeek 的固定闭环

### 2.1 开工只读必要状态

1. 读 [`Docs/workflow/current.json`](../workflow/current.json)，确认 `status`、`next_task`、`blocked`。
2. 读 `next_task.file` 指向的任务卡，不自行扩大允许修改的文件。
3. 从 [`Docs/NEXT-SESSION.md`](../NEXT-SESSION.md) 的标题定位最新节，只读相关范围。
4. 用 `git status --short` 区分既有改动与本轮改动；不得覆盖他人未提交工作。
5. 查现有脚本和测试，优先复用，不重新造一套同名管线。

**门禁命令（项目既有；[项目实测] 2026-12-09 本轮复跑通过）：**

```powershell
py Tools/preflight.py
```

**期望：** 退出码 `0` 且输出 `PREFLIGHT: ready`。`1/2/3/4` 分别表示日志、工作流、经验文件、
接续指针有问题。非零时先读具体分组，不得把它改写成“环境正常”。

### 2.2 实现循环

```text
明确唯一验收目标
→ 找官方机制及本机源码签名
→ 保存可复现基线
→ 只改一个变量
→ 静态检查/自动测试
→ 编辑器或 PIE 行为验证（任务需要时）
→ 截图、日志、资源存在性验证（任务需要时）
→ 记录覆盖与盲区
→ 更新交接并只提交本任务相关文件
```

**差异检查命令：**

```powershell
git diff --check
git status --short
```

**期望：** `git diff --check` 无输出且退出码为 `0`；状态列表只包含本任务及已说明的既有改动。
该检查不能证明 UE 功能正确。

### 2.3 两轮止损

同一问题连续两次尝试仍失败，且没有新增日志、最小复现、源码证据或测量差异时：

- 停止继续换参数；恢复到最后一个可用状态。
- 写下“已排除什么 / 仍未区分什么 / 下一个最小实验是什么”。
- 若需要新格式逆向、缺失源文件、关闭编辑器、重建冻结地图或扩大任务范围，交给用户决定。
- 不许用“工具不好使”“UE 有 bug”结束；证据不足就写“未查明”。

## 3．先建立正确的 UE5 心智模型

### 3.1 四种运行环境不是一回事

| 环境 | 能证明什么 | 常见假象 |
| --- | --- | --- |
| 普通 Python | 文件解析、表生成、哈希、静态门禁 | 不能证明 `.uasset`、反射属性或运行时行为正确 |
| 编辑器进程 | 资产导入、Asset Registry、编辑器序列化 | 编辑器世界存在的对象，PIE/整包未必存在 |
| PIE | 大多数游戏流程、输入、UI、场景交互 | 已加载资产和编辑器模块可能掩盖 Cook 漏项 |
| 独立整包 | 真正启动、Cook/Stage、运行时加载、日志位置 | 启动成功仍可能缺输入、材质、动画或后续资产 |

**结论：** 验收命令必须针对声明的那一层。不要用编辑器截图替代整包验收，也不要用整包启动替代玩法验收。

### 3.2 Gameplay Framework 的职责边界

- **GameMode**：当前关卡/玩法的规则与流程，不适合当跨关卡永久数据库。
- **PlayerController**：本地玩家输入、视角与玩家相关 UI 控制。
- **Pawn/Character**：世界中的可控制实体及其表现。
- **UUserWidget**：界面；不要把核心战斗规则全部塞进 UI 回调。
- **UGameInstanceSubsystem**：同一游戏进程内、跨关卡保留的流程/会话状态；不是磁盘存档，也不是网络服务器。
- **DataTable/DataAsset**：结构化配置；运行状态与静态配置分开。

本工程流程子系统可见 [`LXJFlowSubsystem.h`](../../Source/LingXuJie/LXJFlowSubsystem.h)。引擎获取子系统入口见
`Engine/Source/Runtime/Engine/Classes/Engine/GameInstance.h:431-475`。

## 4．必须使用的官方机制

### 4.1 UI：`UUserWidget` / UMG

**[官方]** 本机源码：

- `Engine/Source/Runtime/UMG/Public/Blueprint/UserWidget.h:335-358`：`AddToViewport`、
  `AddToPlayerScreen`；`RemoveFromViewport` 自 5.1 弃用，改用 `RemoveFromParent`。
- 同文件 `:1576-1585`：`RebuildWidget`、`NativeConstruct`、`NativeDestruct`。
- 需要世界空间 UI 时使用 `UWidgetComponent`，不是因为“3D 场景里有面板”就把 HUD 都放进世界。

**本工程取舍：**

- 角色创建是固定屏幕空间 HUD，使用 `UUserWidget`，不是 `AHUD + Canvas`。
- 当前实现由 C++ 构造 WidgetTree，见 [`LXJCreationWidget.cpp`](../../Source/LingXuJie/LXJCreationWidget.cpp)；
  创建和加入视口见 [`LXJFrontEndModes.cpp`](../../Source/LingXuJie/LXJFrontEndModes.cpp)。
- `RebuildWidget` 建 Slate/UMG 树，`NativeConstruct` 做构造期刷新；反复重建时防止重复创建子控件。
- 当前 `0.3 s` 后 `AddToPlayerScreen` 是针对本工程 StartPlay 布局问题的**项目实测变通**，
  不是“所有 UMG 都必须延迟 0.3 秒”的 UE 规则。其他 UI 不得盲抄。
- 旧笔记若推荐 Canvas，只保留为历史排查材料；当前实现以本节为准。

**验收必须同时检查：** C++ 类型确为 `UUserWidget`、视口中实际存在、目标分辨率下布局正确、
键鼠输入到达、切换/销毁后无重复面板、日志无新增错误。

### 4.2 输入：Enhanced Input

**[官方]** 本机源码：

- `Engine/Plugins/EnhancedInput/Source/EnhancedInput/Public/EnhancedInputSubsystems.h:19-40`：
  `UEnhancedInputLocalPlayerSubsystem`、`AddMappingContext`、`RemoveMappingContext`。
- `.../Public/EnhancedInputComponent.h:475-524`：`BindAction` 与 `BindActionValue`。
- 同文件 `:429-475`：清理绑定与按绑定句柄移除的入口。

**本工程标准链路：**

```text
UInputAction（动作语义）
+ UInputMappingContext（键到动作及当前上下文）
→ LocalPlayer 的 EnhancedInput subsystem 添加 IMC
→ UEnhancedInputComponent::BindAction 绑定处理函数
→ 离开该输入上下文时移除对应 IMC
```

参考 [`LXJCharMakeController.cpp`](../../Source/LingXuJie/LXJCharMakeController.cpp)。注意：

- `IA_*`/`IMC_*` 资产缺失、LocalPlayer 为空、输入组件类型不对、上下文未添加，都会让“代码绑了但没反应”。
- 不要退回 `IsInputKeyDown` 逐帧轮询来实现玩法输入。
- 不要在共享输入组件上粗暴清空其他系统的绑定；按所有者/句柄/上下文管理生命周期。
- `Started/Triggered/Completed` 的选择取决于动作与 Trigger，不能仅凭名称猜；验证按下、持续、松开及 UI 焦点。

**验收：** 日志证明 IMC 添加成功；每种输入至少有一次行为证据；离开界面后旧输入不再触发；
打包版还要重新测，因为 PIE 焦点与独立进程不同。

### 4.3 配置数据：`UDataTable + FTableRowBase`

**[官方]** 本机源码：

- `Engine/Source/Runtime/Engine/Classes/Engine/DataTable.h:29-58`：行结构继承 `FTableRowBase`，
  可在导入/修改时做 fix-up。
- 同文件 `:211-227`：`GetAllRows`、`FindRow<T>`；`FindRow` 需要正确行类型与 RowName。

**本工程：** [`LXJCharMakeTable.h`](../../Source/LingXuJie/LXJCharMakeTable.h) 定义行结构，
[`build_charmake_table.py`](../../Tools/build_charmake_table.py) 走 JSON → CSV → `UDataTable`，
不再生成 C++ 选项数组。

**已有只读校验：**

```powershell
py Tools/build_charmake_table.py --check
```

**期望：** 退出码 `0`，输出 `table matches the JSON source: 42 row(s) in 8 group(s)`，并在括号中列出
各组数量（当前为 `2/8/8/8/8/1/1/6`）。**[项目实测] 2026-12-09 本轮复跑通过。**

**这个命令没有证明：** JSON 仍能从原始客户端重新生成、DataTable 已导入最新 CSV、UE 运行时读取成功、
每个 AssetPath 有效。当前 `creation_data.py --check` 等上游检查存在源目录缺失记录，因此不得擅自重新生成并覆盖现有表。
缺源时报告阻塞，不跨版本补一个“差不多”的表。

### 4.4 分部件骨骼：`SetLeaderPoseComponent`

**[官方]** `Engine/Source/Runtime/Engine/Classes/Components/SkinnedMeshComponent.h:1876-1887`：
`SetLeaderPoseComponent(NewLeader, bForceUpdate=false, bInFollowerShouldTickPose=false)`；
`SetMasterPoseComponent` 自 5.1 弃用并转发到新 API。

适用前提是部件确实能共享领导姿势/骨骼映射。**“骨架名字相似”“能导入”“能挂到同一 Actor”都不足以证明兼容。**

**本工程必须保留的例外知识：**

- 旧预览代码在 [`LXJCreationPreviewActor.cpp`](../../Source/LingXuJie/LXJCreationPreviewActor.cpp) 使用 LeaderPose。
- LXJ-452 最新实测发现：给另一套部件强套共享 clip/兼容骨架会导致躺倒或绑定姿势；当前部件库改为
  每个部件播放自己 glTF 的 `_Anim`。这是**该批资产的项目实测回退**，不是宣布 LeaderPose 无效。
- 新任务先核对当前任务卡和部件库，不要盲目把最新实现改回共享 clip，也不要把例外推广到所有角色。

**验收：** 默认姿势、每个切换档、动画中、不同身高/体型下都检查；仅看绑定姿势会漏掉动画不兼容。

### 4.5 UI 内嵌 3D 预览：`SceneCaptureComponent2D`

**[官方]** `Engine/Source/Runtime/Engine/Classes/Components/SceneCaptureComponent2D.h:78-80`：
`TextureTarget` 是可被材质读取的 `UTextureRenderTarget2D`。

需要把 3D 角色嵌进 UMG 时，采用 SceneCapture → RenderTarget → UI 材质/图像。当前独立预览关卡 + 相机
可继续用于全屏展示；**不要为了“用了 SceneCapture 才高级”重写已验收流程。** 若改用 Capture，还要单独验收
透明度、灯光、更新频率、分辨率、RenderTarget 生命周期和整包资源引用。

### 4.6 跨关卡流程：`UGameInstanceSubsystem`

适合保存当前角色定义、前端流程状态等进程内状态。不要把静态物品表、每一帧临时对象或永久存档都塞进去。
地图切换后验证状态是否保留；进程重启后是否恢复必须由显式 SaveGame/文件流程另行证明。

## 5．编辑器 Python 与 MCP：安全、可复核地操作

### 5.1 手段优先级

1. MCP 工具（编辑器进程内、参数结构化）。
2. 编辑器 Python/API。
3. 已封装控制台脚本，如 `RebuildInEditor.ps1`。
4. 坐标点击只作最后兜底，并记录原因。

**硬禁令：** 不擅自关闭编辑器；不改编辑器/内容浏览器尺寸位置；不用 `Tools/RunGame.ps1` 做日常验证；
不打开会遮挡自动化的 Message Log；PIE 中不要重建关卡；文档任务不得顺手操作当前地图。

### 5.2 MCP 调用先做能力发现

```powershell
powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Top "list_toolsets"
```

**期望：** 退出码 `0`，返回可用 toolset 的结构化列表。**⚠️ 本轮未调用，编辑器/PIE 保持原状。**

读取日志的既有方式：

```powershell
'{"category":"","pattern":"LingXuJie","maxEntries":20}' | Set-Content Saved\mcp_args.json -Encoding ASCII
powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 `
  -Toolset "EditorToolset.LogsToolset" -Tool "GetLogEntries" `
  -ArgsFile "Saved\mcp_args.json" -OutFile "Saved\mcp_log.txt"
```

**期望：** 退出码 `0`，输出文件包含最近匹配条目；没有匹配不等于没有错误，必要时调整 pattern。
这是读日志操作，不是截图或行为验收。**⚠️ 本轮未调用。**

### 5.3 Python 的特殊边界

- MCP `run_python` 可能以 `exec` 方式运行，不能依赖 `__file__` 或 `if __name__ == "__main__"` 才执行。
- 引擎反射属性以实际 API 为准；Python 风格猜测失败后查 `unreal` 类型/引擎源码，不连续乱试。
- 游戏线程中的长时间 `sleep`/等待会阻塞编辑器；跨帧任务用引擎回调/Ticker/异步机制，并做生命周期清理。
- 返回 `True` 只证明调用层返回成功；还要查资产是否存在、属性是否改变、日志是否有错误、画面是否符合预期。
- 新增 Python 校验器、MCP 工具或反射扩展时，从**最外层调用入口**验证，不只直接调用内部函数。

### 5.4 地图重建是破坏性操作

[`RebuildInEditor.ps1`](../../Tools/RebuildInEditor.ps1) 会触发构建器，而地图构建器可能先清空现有 Actors。
只有任务卡明确允许地图重建时才运行：

```powershell
powershell -ExecutionPolicy Bypass -File Tools\RebuildInEditor.ps1
```

**期望：** 退出码 `0`，日志出现 `Done. N actors`；随后检查 MANIFEST 的 `LOST/CHANGED`，`LOST` 必须当场解释或修复。
**⚠️ 本轮未运行，也严禁因阅读本手册而运行。**

重建/长操作后的日志门禁：

```powershell
bash Tools/log_scan.sh
```

**期望：** 退出码 `0`、`RESULT: 0`。白名单只能收编已查明问题，不能用来隐藏新错误。
**⚠️ 本轮未运行。**

若任务确实移动过兰州观察相机，结束时用真实相机 API 恢复，不能只改截图的临时 transform：

```powershell
powershell -ExecutionPolicy Bypass -File Tools\RebuildInEditor.ps1 `
  -Script Tools\reset_view.py -TimeoutSeconds 60 -WaitPattern 'VIEW: camera now'
```

**期望：** 退出码 `0`，日志出现 `VIEW: camera now`，真实编辑器视口回到可辨认的兰州默认观察位。
该命令会经编辑器控制台执行脚本，只能在任务允许且当前确为兰州场景时使用；**⚠️ 本轮未运行。**
当前其他关卡不得机械套兰州坐标；按该任务卡恢复其安全默认视角。

## 6．资产管线：从“能导入”到“证据可信”

### 6.1 固定来源与产物链

现有主路线：

```text
.mod / .anm / .chx → glTF → UE SkeletalMesh/AnimSequence
地图 OBJ / 贴图 → UE StaticMesh/Texture/Material → 关卡
原始表 → 可审计中间 JSON/CSV → UDataTable
```

每次转换至少记录：源根目录、版本标识、相对路径、文件长度、SHA-256、转换器提交/参数、输出哈希、
已知修正和验证结果。缺源时停止，不自动从另一版本找同名文件替代。

### 6.2 不得泛化的样本结论

| 已知事实 | 正确用法 | 禁止误用 |
| --- | --- | --- |
| ANM scale key 当前证据为 **36 字节**，不是旧笔记的 40 | 用长度/块边界验证解析器 | 看到一个新解析器沿用 40 仍当“兼容” |
| `Boss_cowf_01.anm`：`152 + 51 × 36 = 1988`，69 块 | 做该样本的回归断言 | 把 51、69 当所有 ANM 常量 |
| `man.chx` 有 5 个基础模型、466 个 motion 条目 | 验证遍历完整集合 | 只读第一个模型就宣称导出完整 |
| `NO_CHUNK_SCALE = {"baboo_04"}` | 仅作为该样本的显式例外 | 全模型关闭 chunk scale |
| 某些部件需要特定旋转/共同中心 | 固定样本+独立复验+记录资产范围 | 给所有 glTF 再统一乘一个 ±90° |
| 某些材质需要透明/特殊纹理通道 | 按原材质和用途逐项判定 | 全部材质统一 Opaque 或统一 sRGB/线性 |

**最小解析门禁：** 除“脚本退出 0”外，还要断言消费长度等于文件长度、块数/条目数符合独立证据、
无静默跳过、未知块有报告。抽样视觉检查不能替代结构完整性。

### 6.3 材质按槽名，不按 primitive 顺序猜

**[官方]** `Engine/Source/Runtime/Engine/Classes/Components/PrimitiveComponent.h:1578-1600` 提供
`GetMaterialIndex(FName)`、`GetMaterialSlotNames()` 和 `SetMaterial()`。

glTF primitive 顺序、导入后的 section 顺序都可能变化。使用稳定的材质槽名/源语义建立映射，再解析为实际索引；
索引越界、槽名冲突、缺失纹理必须让门禁失败。不要盲目“遍历 primitive，第 N 个就贴第 N 张图”。

### 6.4 动画必须分层验收

1. **结构：** 骨骼、轨道、时长、帧率、循环标记、根运动数据存在。
2. **姿势：** 绑定姿势与目标骨架匹配，不无异常旋转/缩放。
3. **运动：** 站/走/跑/攻击等实际播放，逐段看脚底、朝向、位移和部件同步。
4. **原作语义：** 与固定客户端证据对照；没有证据时标“占位动作”。

“有 `_Anim` 资产”只说明导入产物存在。当前 CreationParts 的单帧 glTF 动画不能被描述成已经复刻原作动作。

### 6.5 地图和手工修改

兰州等冻结场景不得因新任务顺手重建。编辑器手摆 Actor/属性不等于进入可重复构建：按项目规定采集 delta 或写入构建器，
重建后核对 `LOST/CHANGED`。不要为了验证一个材质而重造整张地图。

## 7．最小单机功能的实现纪律

当前长期方向是本地单机基础闭环，不是联网商业服：一张既有地图、一个默认角色、最小动作、一个怪物、
基础战斗/经验/掉落/背包和一个可运行整包。活动、商城、公会、组队、交易、PVP、反作弊和运营功能不扩张进来。

- 静态配置用 DataTable/PrimaryDataAsset；运行时状态用明确的 UObject/Subsystem/Component。
- 原客户端数值缺失时使用带 `placeholder`/来源标记的显式占位数据，并在 UI/文档/测试命名中可追溯。
- 不把占位经验、伤害、掉率写成“CN2025 已恢复”。版本号、表哈希和证据范围必须随数据走。
- 先做可测的纯逻辑（伤害、经验、背包容量、掉落选择），再接表现；纯逻辑测试不替代 PIE 和整包。
- 不为了单机原型提前建设账号服、网关、数据库集群或反作弊；也不把未来联网权威问题伪装成已经解决。

## 8．测试与验收：建立证据链

### 8.1 四层门禁

| 层 | 必查内容 | 不能替代什么 |
| --- | --- | --- |
| 静态/数据 | 编译前检查、JSON/CSV 行数、哈希、引用路径、git diff | 不能证明 UE 资产和视觉正确 |
| 自动化测试 | 纯逻辑、DataTable 行类型与关键不变量 | 不能证明输入焦点、材质、动画、打包正确 |
| PIE | 实际输入、UI、Actor 行为、截图、运行时日志 | 不能证明 Cook 后资源完整 |
| 独立整包 | 启动、资源加载、输入、截图、日志、存档位置 | 不能只凭进程存活就判通过 |

项目已有测试入口 [`run_tests.sh`](../../Tools/run_tests.sh)，测试示例见
[`LXJCreationStateTests.cpp`](../../Source/LingXuJie/Private/Tests/LXJCreationStateTests.cpp)：

```powershell
bash Tools/run_tests.sh
```

**期望：** `completed` 大于 0、`failed=0`、最后输出 `ALL TESTS PASSED`，退出码 `0`。
`completed=0` 也是失败。编辑器已运行时第二实例可能遇锁；不得为了跑测试擅自关编辑器，按任务卡选择安全窗口。
**⚠️ 本轮未运行。**

### 8.2 截图也有盲区

- 必须有“整体 + 关键局部”，必要时做同机位 A/B；单张漂亮图可能隐藏缺失部件。
- 自动像素差只证明像素变化，不证明变化符合原作。
- Actor 数、组件数和日志是成功条件的辅助证据，不是最终视觉验收。
- 截图工具临时机位不等于真实编辑器相机；操作结束恢复真实视口。
- 本轮是纯文档交付，未操作 UI，因此没有新增 PIE/整包截图，也不得声称有。

### 8.3 日志要分清“旧错、新错、已批准白名单”

记录日志文件、时间范围和过滤条件。`LogScanner` 的 `RESULT: 0` 只表示其扫描范围内没有未收编问题；
整包还需看整包自己的日志，不能只读编辑器的 `Saved/Logs/LingXuJie.log`。

## 9．构建、Cook 与独立整包

### 9.1 本工程两步打包

[`Package.ps1`](../../Tools/Package.ps1) 先分别编译 Editor/Game 目标，再让 `BuildCookRun -skipbuild` 执行
Cook/Stage/Pak/Archive，以避开本机 Live Coding 互斥问题。

```powershell
powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Development
```

**期望：** 退出码 `0`，末尾输出实际 `Packaged: <可执行文件绝对路径>`（并显示文件大小）。
**警告：脚本会删除并重建对应的 `Saved/Package/<Config>` 归档目录；执行前必须确认路径和任务授权。
⚠️ 本轮未运行。**

编辑器目标固定 Development；游戏目标按所选配置构建。不要把 `-NoHotReloadFromIDE` 错写成 `-NoHotReload`，
也不要期待把它直接塞给 BuildCookRun 就解决同一问题。

### 9.2 字符串路径加载的资产要主动证明被 Cook

[`DefaultGame.ini`](../../Config/DefaultGame.ini) 当前只显式配置了 `/Game/Materials` 的 AlwaysCook 目录；
代码里还有 `LoadObject`/字符串路径资源。**编辑器能加载不代表引用已被 Cook 发现。**

新增运行时路径资产时，选择明确且可审计的引用方案：硬引用、PrimaryAsset/资产管理规则、地图引用、
精确的 AlwaysCook 目录或其他官方打包规则。不要一上来把整个 Content 无差别 AlwaysCook；那会增加包体和 Cook 成本。

**验收：** Cook 日志无缺失/失败；Staged 内容能找到目标资产或 Pak 内容审计能证明其存在；
断开到源 Content 的隐式依赖后，独立整包实际执行该加载路径并成功。

### 9.3 整包运行验收

[`VerifyPackage.ps1`](../../Tools/VerifyPackage.ps1) 默认验证 Shipping，启动真实游戏二进制，发送
`W:3|J:0.4|J:0.4`，抓图并检查进程/日志：

```powershell
powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1 -Config Development
```

**期望：** 进程在观察期存活、截图文件生成、输出 `DONE`，并人工检查整包日志与截图。
**⚠️ 本轮未运行。该输入序列面向走/攻击场景，不足以验收角色创建 UI；其他流程必须写自己的输入与断言。**

## 10．高频反模式速查

| 反模式 | 为什么错 | 正确动作 |
| --- | --- | --- |
| 用 Canvas 继续加 HUD | 违反当前 UMG 架构 | `UUserWidget`；世界空间才考虑 WidgetComponent |
| 每帧 `IsInputKeyDown` 做玩法 | 绕开动作/上下文生命周期 | Enhanced Input IA + IMC + BindAction |
| 把表生成成 C++ 数组 | 数据更新与导入不可审计 | `UDataTable + FTableRowBase` |
| `LoadObject` 不查空 | 缺资产变成后续随机崩溃 | 检查指针，输出具体路径并失败/降级 |
| 编辑器有资产就认为整包有 | Cook 不一定发现字符串引用 | 做引用/Cook/整包加载三层验证 |
| `FindRow` 不检查 nullptr | RowName/类型错误会崩溃 | 检查表、RowStruct、返回行和必要字段 |
| 只看 `NativeConstruct` 是否调用 | 不证明布局与 Slate 树正确 | 同时查 `RebuildWidget`、视口和交互 |
| 所有 UI 都复制 0.3 秒延迟 | 把项目变通误当引擎规则 | 先定位生命周期/布局，再做最小修复 |
| 所有部件强套同一动画 | 骨架兼容不等于动画可重定向 | 测 rest pose、轨道与实际运动，必要时用部件自身动画 |
| 把 `SetMasterPoseComponent` 当新 API | 5.1 起弃用 | 5.8.4 使用 `SetLeaderPoseComponent` |
| primitive 顺序决定贴图 | 导入/合并可改变顺序 | 按材质槽名和源语义映射 |
| 所有纹理统一 sRGB | 颜色与数据纹理用途不同 | 按实际采样用途核验 |
| 全模型套一个旋转/缩放修正 | 样本局部规则被泛化 | 明确适用集合，做多样本回归 |
| 转换器返回 0 就通过 | 可能漏块、漏模型、静默跳过 | 断言消费长度、条目数、未知块和输出完整性 |
| 缺源时换同名文件 | 混合版本且来源不可追 | 停止并报告缺失，等固定版本来源 |
| 截图好看就判定通过 | 可能隐藏错误部件/错误状态 | 加日志、状态断言、局部图和反例 |
| 测试 0 个也显示成功 | 实际什么都没测 | `completed > 0` 是硬门禁 |
| 打包退出 0 就判可玩 | 只证明构建管线结束 | 启动真实 exe、输入、截图、整包日志 |
| 为跑脚本擅自关编辑器 | 破坏用户现场，违反硬规则 | 选择编辑器内工具或等待授权窗口 |
| 同类失败反复换随机参数 | 没有增加可区分证据 | 两轮止损，恢复基线，设计最小实验 |
| 顺手修无关系统 | 无法归因，扩大回归面 | 一次一个验收目标，单独任务处理 |

## 11．给 DeepSeek 的可复制任务卡模板

```markdown
# 任务：<ID + 唯一目标>

## 当前真源
- current.json 的 next_task：
- 允许修改的文件：
- 明确禁止的操作：
- 已知未提交改动及归属：

## 官方机制（开工前填写）
1. 这件事官方机制是什么：
2. 类/函数/资产类型及本机源码 文件:行：
3. 当前实现与官方机制的差距：

## 基线
- 提交/资源版本/源文件 SHA-256：
- 基线命令与精确输出：
- 基线截图/日志（如适用）：

## 实现边界
- 本轮只改：
- 不改：
- 可复用脚本：
- 缺失数据及占位标记：

## 验收（每一步都可复制）
1. 命令：
   期望：退出码、关键行、数量、文件路径。
2. PIE/整包行为：
   输入：；期望状态：；截图：；日志：
3. 反向门禁：
   缺行/缺资产/重复组件/0 测试必须失败。

## 覆盖与盲区
- 证明了：
- 没证明：
- ⚠️ 未验证：

## 止损
- 同一问题两轮无新证据即停。
- 哪些情况必须恢复基线：
- 哪些情况必须问用户：

## 收尾
- 更新 NEXT-SESSION 最新节。
- current.json 只推进实际完成的任务，不偷跑 next_task。
- git diff --check；只提交本任务文件。
```

### 每次派工可附的短前缀

```text
先读 AGENTS.md、Docs/workflow/current.json、当前任务卡，以及
Docs/UE5-Knowledge/deepseek-agent-handbook.md。只完成任务卡目标。
实现机制先查本机 UE5.8.4 源码；旧研究只作数据/行为参照。
不得擅关编辑器、不得用 RunGame.ps1、不得改窗口布局、不得重建未授权地图。
每条验收给可复制命令、精确期望、证据路径与盲区；未运行就标“⚠️ 未验证”。
同一问题两轮无新证据即停，不跨版本补源，不伪造原作数值，不扩大范围。
```

## 12．维护与升级清单

- UE 小版本升级：重新核对本手册第 4 节所有 API 签名、弃用信息和默认参数。
- 改输入架构：更新当前控制器示例、IMC/IA 清单和 PIE/整包输入门禁。
- 改表结构：同步行结构、导入器、CSV/JSON 校验、自动化测试与下游读取。
- 改资产管线：记录转换器版本，重跑已知好样本和至少一个不同类别样本；不能只看单个成功用例。
- 改打包规则：检查 AlwaysCook/PrimaryAsset 规则、Cook 日志、Stage 内容和真实整包加载。
- 新经验写入前必须带证据与适用范围；旧结论被推翻时在原处加更正，不只在新会话里说一次。
- 本手册与最新任务卡冲突时，任务范围听任务卡；API 事实回源码复核，并修正手册。

## 13．继续阅读

- 项目执行规则与硬禁令：[`AGENTS.md`](../../AGENTS.md)
- 省钱与分工：[`Docs/COST-SOP.md`](../COST-SOP.md)
- 地图操作：[`Docs/MAP-RECONSTRUCTION-SOP.md`](../MAP-RECONSTRUCTION-SOP.md)
- 学习资料索引：[`Docs/LEARNING-INDEX.md`](../LEARNING-INDEX.md)
- Python 历史实测：[`editor-python-boundaries.md`](editor-python-boundaries.md)（Canvas 取舍已过期）
- MCP 实测：[`unreal-mcp-practice.md`](unreal-mcp-practice.md)
- 大量故障样本：[`Docs/UE5-Gotchas.md`](../UE5-Gotchas.md)（先按主题查，不全文照搬）

---

**本轮验证声明：** 本手册编写时做了文档、项目源码和本机引擎头文件的只读核对，并复跑
`py Tools/build_charmake_table.py --check`（退出码 `0`，42 行、8 组）和
`py Tools/preflight.py`（退出码 `0`，`PREFLIGHT: ready`）。
Markdown 本地链接检查为 `checked=38 missing=0`，文档尾随空白检查为 `issues=0`，`git diff --check` 通过。
未运行编辑器、MCP、PIE、自动化测试、地图重建、资产转换或打包；这些项目保持 **⚠️ 未验证**。
命令的其他“期望输出”来自现有脚本/历史门禁，本轮未复跑处均已标注。
