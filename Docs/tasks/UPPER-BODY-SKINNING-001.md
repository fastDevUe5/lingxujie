# UPPER-BODY-SKINNING-001：UE 实际蒙皮逐顶点对账

- 状态：**可交给 Kimi Code**
- 问题基线：`b4af03a`（`角色：完成肩颈胸部网格蒙皮法线测量`）
- 交接：`Docs/NEXT-SESSION.md` 第 409 节；本卡建立后的新提交只提供任务说明，不改变测量基线。
- 类型：**只读诊断，不是外观修复**
- 预计范围：一个测试专用 C++ 诊断、一个离线 Python 比较器、必要的执行记录。

## 1. 目标与完成定义

用 UE 5.8.4 官方 CPU 蒙皮接口，导出当前角色 LOD0 在指定动画、指定时间的**组件空间逐顶点位置**；在 Python 中对当前 glTF 的同一帧独立采样、蒙皮并转换到同一坐标系，逐项比较颈、锁骨、肩和胸部顶点。

同时用 UE 的 `RefToLocal`、参考骨骼和 glTF `inverseBindMatrices` 解释第 409 节留下的离线绑定矩阵异常。

本任务的“完成”是得到**可复核的数据和结论**，不是让误差必须为零：

- 找到差异并定位，是成功；
- 证明在所测姿态和覆盖范围内一致，也是成功；
- 顶点映射、姿态或坐标系无法可靠对齐时，明确报阻断，也是合格的停止结果；
- **不得宣称“上半身已修复”**，不得为了测试变绿隐藏差异或修改资产。

## 2. 已知事实，不要重复盲测

第 409 节已实测：

- `m_body01` 为 355 顶点、558 三角、96 源骨骼；正确蒙皮记录步长 32 字节，298/298 条合法，355/355 条单位法线，`tail=0`。
- 源影响分布：345 个单骨顶点、10 个双骨顶点。
- 源 `.mod` 到当前 glTF：法线最大差约 `0.000001°`，权重零不匹配。
- 颈部 10 个加权顶点；左右锁骨各 7 个；左右 UpperArm 各 28 个；`Spine1/2/3` 共 67 个。
- 胸腹大块明暗主要来自原贴图；肩颈棱角与源低模几何一致。
- 离线 glTF `globalJoint × inverseBindMatrix` 没有回到单位阵，身体 355 顶点的离线绑定位移均大于 1 mm；UE 当前动画画面没有同量级整体错位。**这只是未解释差异，不是已确认根因。**

临时测量证据位于 `Saved/scratch/upper_body/`；可读取，不得把它们当正式运行时数据源。

## 3. 官方路线与源码出处

开工记录先回答并保留官方三问：机制是什么、正式类／函数叫什么、当前离线算法差在哪。不得用手写运行时蒙皮替代引擎结果。

### 3.1 UE 实际蒙皮

- `USkinnedMeshComponent::ComputeSkinnedPositions`：`Engine/Source/Runtime/Engine/Classes/Components/SkinnedMeshComponent.h:1497`。
- `USkinnedMeshComponent::GetSkinnedVertexPosition`：同文件 `:1477/:1487`。
- `USkinnedMeshComponent::GetCurrentRefToLocalMatrices`：同文件 `:1503`。
- `USkinnedMeshComponent::GetSkinWeightBuffer(int32 LODIndex)`：同文件 `:1601`。
- 实现：`Engine/Source/Runtime/Engine/Private/Components/SkinnedMeshComponent.cpp:4328-4354`。输出按 LOD 顶点数分配，以 `RenderSections` 的 `BaseVertexIndex/NumVertices` 定位；结果是**组件空间**。
- 官方调用范例：`Engine/Source/Runtime/Engine/Private/PhysicsEngine/PhysAnim.cpp:753-761`，取 LOD0 和 `*GetSkinWeightBuffer(0)`，缓存 RefToLocal 后调用 `ComputeSkinnedPositions`。
- `USkeletalMesh::GetResourceForRendering()`：`Engine/Source/Runtime/Engine/Classes/Engine/SkeletalMesh.h:732`。
- `USkeletalMesh::GetImportedModel()`：同文件 `:704`；`GetNumImportedVertices()`：`:701`。

### 3.2 section 与映射线索

- `FSkelMeshRenderSection::BaseVertexIndex/NumVertices/BoneMap`：`Engine/Source/Runtime/Engine/Public/Rendering/SkeletalMeshLODRenderData.h:54/:71/:74`。
- `FSkelMeshRenderSection::DuplicatedVerticesBuffer`：同文件 `:86`。
- `FDuplicatedVerticesBuffer::DupVertData/DupVertIndexData`：`Engine/Source/Runtime/Engine/Public/Rendering/SkeletalMeshDuplicatedVerticesBuffer.h:36-37`。它描述重复／重叠顶点，**不保证是 glTF 原始编号映射**。
- `FSkeletalMeshLODModel::MeshToImportVertexMap`：`Engine/Source/Runtime/Engine/Public/Rendering/SkeletalMeshLODModel.h:333-336`，映射到产生它的 `FMeshDescription` 顶点。
- `GetRawPointIndices()`：同文件 `:341-350`，注释称原始 point／wedge 索引。
- `FSkelMeshSection::OriginalDataSectionIndex/ChunkedParentSectionIndex`：同文件 `:105-118`。

这些字段是首选调查线索，**都不能未经实测就当作 glTF accessor 下标**。

## 4. 固定输入与比较口径

```text
Mesh:
/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/SK_Character_Replica112.SK_Character_Replica112

Animation:
/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/SK_Character_Replica112_Anim.SK_Character_Replica112_Anim

glTF:
Assets/Moxiang/ue_import/character/character_replica.gltf

LOD: 0
主比较姿态：上述 AnimSequence，t = 0.000 秒
辅助比较：参考／绑定姿态（仅在能确定官方设置方法时执行）
空间：组件空间；UE 长度单位 cm；误差报告 mm
组件变换：位置 (0,0,0)、旋转 (0,0,0)、缩放 (1,1,1)
```

硬要求：

1. 使用 Single Node／单动画模式，明确设置同一 AnimSequence 和时间；不得只读取“编辑器当前看起来是什么姿态”。
2. 主比较关闭循环播放和自动推进，确认采样后时间仍为 0；不启用 Leader Pose、后处理 AnimBP、根运动或 actor 世界变换。
3. 若需要 Tick／Refresh 才能求值，使用引擎正式接口并记录调用；不得拿未初始化的矩阵。
4. 记录实际加载的 mesh、clip、clip 时长、LOD、时间、骨骼数和组件变换。
5. glTF 使用文件中对应名称的 animation；若名称不能一一对应，停止并报告，不选“第一个看起来相近的”。

## 5. 允许与禁止改动

### 允许

建议新增：

- `Source/LingXuJie/Private/Tests/LXJUpperBodySkinningDiagnostic.cpp`
- `Tools/compare_upper_body_skinning.py`
- 必要的任务执行说明或测试数据格式说明。

可以调整上述新增文件的实现；不为本诊断修改既有 gameplay 类。

### 禁止

- 修改 IBM、glTF 导出器、现有 glTF、骨骼、网格、权重、法线、贴图或材质。
- 修改 `ALXJCreationPreviewActor`、运行时角色、眼片、地图、灯光或 `CREATE-002`。
- 新增／删除 `UCLASS`、`UPROPERTY`、`UFUNCTION`，避免类布局变化和编辑器重启。
- 重导入或保存角色资产、保存 `L_Character`、重建关卡。
- 擅自关闭／重启编辑器，或直接 UBT；确需这样做时先向人说明原因并等待许可。
- 新建另一套角色导入管线，或用最近点匹配冒充同顶点。

## 6. 实施步骤

### 第 0 步：门禁与基线

```bash
git status --short
source Tools/env.sh && py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

`PREFLIGHT: blocked` 或存在别人的未提交改动时，停止并报告，不覆盖、不混入本任务。

### 第 1 步：测试专用 UE 导出器

首选新增自包含 `IMPLEMENT_SIMPLE_AUTOMATION_TEST`，使用 `EditorContext | EngineFilter`，名称建议：

```text
LingXuJie.Diagnostics.UpperBodySkinning
```

要求：

- 在临时世界／临时组件中加载现有 mesh 和 AnimSequence，只读使用资产；不打开或保存 `L_Character`。
- 使用第 3 节官方接口计算 LOD0 CPU 蒙皮位置；不要复制一份 C++ 蒙皮公式冒充引擎结果。
- 同时导出绑定位置、section 范围、骨骼名／父子关系、组件空间骨骼矩阵、RefToLocal 和映射调查字段。
- 输出到 `Saved/UpperBodySkinning/ue_lod0_t0.json`；辅助参考姿态可另写 `ue_lod0_ref.json`。
- 检查数组边界、空资产、LOD 数量、SkinWeightBuffer、输出顶点数、NaN／Inf。前置条件不满足时测试失败并写清原因。
- 诊断输出差异本身不应让自动化测试变红；测试负责“数据是否正确取得”，比较器负责报告差异。

若自包含测试世界连续两次不能可靠求值，停止重试并记录卡点。可降级为**当前编辑器专用诊断**，但必须：

- 不改运行时类，不保存世界；
- 测试名改成不匹配普通 `LingXuJie` 全量过滤的独立名称，例如 `LingXuJieDiagnostics.UpperBodySkinningEditorOnly`；
- 明确它依赖当前世界，列出这一盲区和复现步骤。

### 第 2 步：建立可审计的顶点对应

这是任务核心，不能跳过。

1. 分别保留 UE render vertex、imported source vertex、raw point／wedge、section local index 和 glTF primitive vertex 的编号，不用一个 `index` 混称。
2. 调查 `MeshToImportVertexMap`、`GetRawPointIndices()`、section 原始编号及索引缓冲能否形成稳定链路。
3. 用实际属性验证链路：绑定位置、UV、JOINTS、WEIGHTS、primitive／材质及三角关联。允许合法的一对多 UV／法线拆分，但必须列出所有副本。
4. 坐标和单位转换先按绑定顶点验证。exporter 的 `cp=(x,z,-y)` 只是待验证线索；必须记录最终矩阵、平移和尺度，并用绑定顶点残差证明。
5. **禁止无校验最近点匹配。** 若使用属性指纹，必须验证候选唯一性、全部副本和覆盖数；相同位置不是充分条件。
6. 找不到可靠映射时输出 `RESULT: BLOCKED`，列出已确认链路、歧义样例和缺失环节，然后停止动画误差结论。

映射报告至少包含：

```text
mapping_source / 证据字段
UE LOD0 render 顶点总数
imported source 顶点总数、glTF 顶点总数
唯一匹配、合法一对多、多义、未匹配数量
按 section 的覆盖数
绑定位置转换残差（平均／最大，mm）
至少 3 个可人工复核的跨编号样例
```

### 第 3 步：独立 glTF 采样与蒙皮

Python 直接读取现有 `.gltf + .bin`，按 glTF 2.0 标准：

- 在 t=0 对 translation／rotation／scale 采样；无 track 的节点保留静态 TRS；四元数按标准处理。
- 从场景根计算 joint global transform；读取 skin joints 与 IBM。
- 使用每个 primitive 的 POSITION、JOINTS_0、WEIGHTS_0 做标准线性混合蒙皮。
- 不归一化或改写源文件，不“修正”IBM 来迎合 UE。
- 在比较前应用第 2 步已验证的坐标转换；不得通过整体平移或最佳拟合把动画误差隐藏掉。

实现必须能独立重复运行，并将关键输入摘要、animation 名称／时间、转换矩阵和源顶点位置写入输出。

### 第 4 步：IBM 与顶点误差报告

输出 `Saved/UpperBodySkinning/comparison.json` 和便于阅读的 `report.md`。

区域按 glTF 源影响骨骼归类，骨骼名固定为：

| 区域 | 骨骼 |
| --- | --- |
| 颈 | `Bip01 Neck` |
| 左／右锁骨 | `Bip01 L Clavicle`、`Bip01 R Clavicle` |
| 左／右肩 | `Bip01 L UpperArm`、`Bip01 R UpperArm` |
| 胸 | `Bip01 Spine1`、`Bip01 Spine2`、`Bip01 Spine3` |

每区至少报告：

- 源顶点数、匹配源顶点数、UE 副本对数、未匹配数、多义数；
- 位置误差的 pair mean／max（mm）；
- 按源顶点聚合后的 mean／max（mm），避免 UV 副本权重造成偏差；
- 最大误差的源顶点、UE render 顶点、骨骼影响和两侧位置；
- NaN／Inf 数。

另给全网格统计和骨骼矩阵统计：参考姿态与 t=0 分开，列出最大差异骨骼。矩阵比较必须先做已验证的坐标基底变换，不能直接把不同轴序的 16 个数相减。

最终结论必须区分：

1. 映射／坐标转换是否可靠；
2. 绑定／参考姿态是否一致；
3. t=0 实际蒙皮是否一致；
4. 旧离线 IBM 异常来自算法、矩阵约定、参考姿态还是资产差异；
5. 证据覆盖范围与盲区。

若只能解释其中一部分，保留“未查明”，不要强行定根因。

## 7. 建议输出结构

JSON 字段可按实现细化，但至少保留：

```text
schema_version, status, git_revision
mesh_path, animation_path, gltf_path, lod, animation_time, clip_duration
coordinate_space, length_unit, component_transform
render_vertex_count, imported_vertex_count, gltf_vertex_count
bones[], sections[], vertices[], mapping{}
```

`vertices[]` 至少能区分：

```text
render_vertex_index, section_index, section_vertex_index
source_mesh_vertex_id, raw_point_index, gltf_primitive, gltf_vertex_index
bind_position, skinned_position
```

没有可靠来源的编号填 `null` 并说明，不填猜测值。

## 8. 验证命令与期望输出

### 8.1 当前编辑器主验证路径

```powershell
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded；PID 不变、世界保留。不要用 DLL 时间戳判断。
```

用 MCP 只运行新诊断，`Saved/mcp_args.json` 内容为：

```json
{"filterExpression":"LingXuJie.Diagnostics.UpperBodySkinning"}
```

```powershell
powershell -ExecutionPolicy Bypass -File Tools/mcp.ps1 -Toolset "AutomationTestToolset.AutomationTestToolset" -Tool "RunTestsByFilter" -ArgsFile Saved/mcp_args.json
# 期望：新测试 Success，failed=0；输出 JSON 完整且前置断言通过。
```

```bash
source Tools/env.sh && py Tools/compare_upper_body_skinning.py \
  --ue Saved/UpperBodySkinning/ue_lod0_t0.json \
  --gltf Assets/Moxiang/ue_import/character/character_replica.gltf \
  --out-dir Saved/UpperBodySkinning
# 期望：映射与输入合法时 RESULT: COMPARED，退出 0；差异可以非零，必须如实报告。
# 映射／姿态／坐标不可靠时 RESULT: BLOCKED，非零退出，不得输出“已对齐”结论。

bash Tools/uepy.sh Tools/character_check.py
# 期望：9 槽均 Material；RESULT: OK；TOTAL: OK。

bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading。新错误先查清，不得直接加白名单。

source Tools/env.sh && py Tools/preflight.py
# 期望：PREFLIGHT: ready

bash Tools/audit_tooling.sh
# 期望：RESULT: clean

git diff --check
# 期望：无输出，退出 0

powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action check
# 期望：editor=running；mcp=True；CHECK: healthy
```

独立 `bash Tools/run_tests.sh` 启动另一个 `UnrealEditor-Cmd`，**不一定包含只存在于当前进程的 Live Coding 新测试**。因此：

- 不得把一次没有新测试条目的 `run_tests.sh` 当成本诊断已验证；
- 如需独立进程最终回归，先向人申请关闭编辑器和 UBT 的许可；
- 获准后才走项目正式构建／测试流程，并确认日志明确包含新测试；否则标为 `⚠️ 未验证`。

### 8.2 回归边界

- 本块没有视觉改动，不制造无意义截图，不重建角色或关卡。
- 若真实编辑器视口被临时诊断移动，恢复到第 409 节的 `L_Character` 全身机位 `(-29,-263,118)`、yaw 90、pitch -6；不得套用兰州坐标。
- `git status` 最终只能包含本卡允许的新诊断／比较器／文档；`Saved` 结果不入库。

## 9. 停止与提问条件

出现以下任一情况就停止扩大实现，发卡点报告：

- 同一自包含世界／姿态求值问题连续两次未解决；
- 需要新增反射成员、关编辑器、UBT 或修改资产才能继续；
- 映射不能唯一验证，或目标区域有未解释缺失；
- 官方接口调用没有执行证据、矩阵尚未初始化或动画时间无法固定；
- 需要改 exporter、IBM、材质或运行时类才能“让结果一致”。

卡点报告包含：官方路径与出处、实际命令／参数、日志证据、按可能性排序的 2–3 个原因、建议下一步 A/B。不得把“我没跑通”写成“官方不好使”。

## 10. 交付清单

完成后返回：

1. 改动文件和提交号；
2. 实际 mesh／clip／LOD／时间／组件变换；
3. 顶点映射来源、覆盖率、多义数、未匹配数及验证样例；
4. glTF → UE 坐标转换及绑定残差；
5. 颈、左右锁骨、左右肩、胸的匹配数与平均／最大误差；
6. IBM 差异的实测解释，或明确未查明；
7. 所有验证命令和结果，注明证据覆盖范围与盲区；
8. 未验证项和下一步建议。

提交信息建议：`诊断：对账上半身UE实际蒙皮逐顶点位置`。

**本任务只允许诊断与报告，不允许顺手修复。**
