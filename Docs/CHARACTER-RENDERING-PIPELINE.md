# 原作角色：从部件选择、MOD／ANM、Physique 到 D3D 画面

## 0. 结论与边界

**原作机制已还原到 D3D 的逐面组 `DrawIndexedPrimitive`；UE 的视觉复刻尚未完成，hair03 颈侧黑线仍未关闭。**

- 当前“飞龙在天”是 `HairType=2 → HairList_M[2] → M_Hair03.MOD`，没有选错文件。`character_options.json` 的 `index=3` 是界面 1 基序号，`CharMakeOptions.csv` 的 `Value=2` 是客户端 0 基值，两者一致。
- 原作位置蒙皮公式已由国服 `SS3DGFunc.dll` 反汇编确认；不需要再翻坐标轴。
- hair03 的**单独**源 X 镜像会破坏原作发脸接触，已于第 431 节撤销。第 432 节根据人指出的原作刘海方向，改为 hair03 与完整 face/head **共同镜像并共用镜像头骨链**，同时满足画面向左与发头贴合。它是工程视图转换，不是发现的原客户端额外头发矩阵；眼睛可读性修正仍是工程追加加工。
- 原作脸是独立对象并刚性挂到头骨；头发是基础角色的替换部件。两者分别进入渲染队列，不能合并后假定材质、排序完全相同。
- 目前缺少原客户端在 `stand_default` 第 0 帧、同发型、同机位的高分辨率像素证据。**没有证据时不再删面、翻轴、外推发丝或改单面。**

### 证据分级

| 级别 | 本文含义 |
| --- | --- |
| **国服实测** | 国服解包文件、当前安装客户端 DLL 的静态反汇编；资产、数值和指令以它为准 |
| **台服源码机制** | `client_src/tw/` 只解释调用链和字段语义，不取其中数值或美术 |
| **UE 实测** | 当前工程最终 glTF、UE 实际蒙皮点、材质节点与固定机位截图 |
| **未知** | 尚未取得的原客户端同姿态／同机位最终像素；不得用推测补齐 |

研究区原件不修改。本轮源码、国服 `man.chx`、`HairList_M.bin.txt` 和 DLL 的工作副本均在 `Saved/scratch/original_render_audit/`。

## 1. 部件选择与默认角色

### R1：发型索引不是文件名加一的通用规则

- `GameResourceManager.cpp:3112-3171`：`LoadHairModFileList()` 先读数量，再按原顺序读字符串到 `ModFile[0..N)`。
- `AppearanceManager.cpp:229-242`：`DataInfo.hair = CharacterInfo.HairType`，并检查它小于 `MaxModFile`。
- `AppearanceManager.cpp:1163`：实际路径为 `ChangePart(eAppearPart_Hair, pHairList->ModFile[pDataInfo->hair])`。
- 国服 `HairList_M.bin.txt` 共 8 项，第 0～4 项依次是 `M_hair01.MOD`～`M_Hair05.MOD`，第 5～7 项是 `M_Hair_11.MOD`、`M_Hair_12.MOD`、`M_Hair_13.MOD`。因此当前 hair03 映射正确，但 `Tools/character_options.py:62-79` 的“所有项均 value+1”对后三项不成立；这是另案的选择表债务，不在本轮改资产。
- 国服 `man.chx` 有 5 个 MOD：初始 hair01、face01、body01、hand01、shoes01。当前预览选择 hair03 是后续 `ChangePart`，不是 `man.chx` 初始文件被改写。

验证：

```bash
bash Tools/bin/py Tools/character_options.py --hair 3 --face 1
# 实测：hair : 3 飞龙在天 -> m_hair03.mod；face : 1 鹰眼 -> m_face01.mod。
# 不带 --run，不导出、不重建。

sed -n '1,9p' Saved/scratch/original_render_audit/HairList_M.bin.txt
# 期望：8；随后第 3 个文件名为 M_Hair03.MOD，末三项为 M_Hair_11/12/13.MOD。

sed -n '1,4p' Saved/scratch/original_render_audit/man.chx.text.txt
# 期望：MOD_FILE_NUM=5；首个 MOD_FILE_NAME=M_HAIR01.MOD。
```

当前 `ALXJCharMakeGameMode` 的独立 follower 数量为 0，预览使用合并网格（`LXJFrontEndModes.cpp:270-274`）。因此创建界面的独立换件路径不是本轮 hair03 黑线的执行路径。

## 2. MOD 绑定数据与坐标

### R2：位置必须使用 BONE.v3Offset

44 字节 BONE 记录：

| 偏移 | 字段 | 输入／输出含义 |
| --- | --- | --- |
| `+0` | 骨索引 | 选择该影响对应的 Physique 矩阵 |
| `+4` | 权重 | 多骨结果按它加权 |
| `+8` | `v3Offset` | 顶点相对绑定骨骼的位置；运行时位置输入 |
| `+0x14` | `v3NormalOffset` | 法线相对绑定骨骼的向量 |
| `+0x20` | `v3TangentOffset` | 切线相对绑定骨骼的向量 |

- `MAXEXP_geom_obj.cpp:321-339`：3ds Max 导出 Offset 时做 `(x,z,y)`。
- `MAXEXP_Physique.cpp:27-70`：绑定骨骼逆矩阵去掉平移后生成 NormalOffset／TangentOffset。
- 工程解析在 `Tools/export_mod_anim_gltf.py:205-265`；hair03 绑定姿态位置还原在 `:446-465`。
- **MOD 的普通 position 数组不能覆盖 BONE.v3Offset 所表达的运行时位置。** 当前对 hair03 的 Offset 还原符合原作公式；点面距离证据只否定“头发单独镜像”，第 432 节采用发头共同镜像以同时满足原作刘海方向与贴合，见第 5 节。

验证：

```bash
nl -ba Saved/scratch/original_render_audit/MAXEXP_geom_obj.cpp | sed -n '321,339p'
nl -ba Saved/scratch/original_render_audit/MAXEXP_Physique.cpp | sed -n '27,70p'
# 期望：看到 Offset 的 x/z/y 赋值，以及去掉逆矩阵平移后的法线、切线变换。
```

## 3. 动画与 Physique 矩阵

### R3：节点世界矩阵与骨骼蒙皮矩阵

原作采用行向量，矩阵乘法按源码顺序理解：

```text
节点局部 = Scale × Rot × Pos
节点世界 = 节点局部 × ParentWorld
对象世界 = Transform × Parent（存在父矩阵时）
Physique[bone] = BoneWorld × inverse(WorldForPhysique)
```

出处：`model.cpp:1295-1483`，其中 `:1380-1397` 组合对象世界，`:1473-1483` 逐骨计算 Physique 矩阵。`CoModel::Render()` 在 `:859-864` 先 `SetFrame`，再在 `:997-1040` 提交网格。

UE 对应是 `USkeletalMeshComponent` 的官方骨骼蒙皮；工程通过 glTF 的节点、inverse bind matrix 和动画轨道表达同一关系。坐标、单位、行／列向量转换属于必要适配，不等于改变原作造型。

### R4：国服 DLL 的最终位置、法线公式

国服 `SS3DGFunc.dll` 静态反汇编导出：

| 函数 | RVA | 作用 |
| --- | --- | --- |
| `_PhysiqueTransform@20` | `0x4420` | 只写位置 |
| `_PhysiqueTransformPosAndWriteUV@24` | `0x44B0` | 位置并写 UV |
| `_PhysiqueTransformPosAndNormal@20` | `0x4560` | 位置和法线 |
| `_PhysiqueTransformPosAndNormalAndUV@24` | `0x46C0` | 位置、法线和 UV |

对每个顶点：

```text
P' = Σ weight[i] × (BONE[i].v3Offset × Physique[bone[i]])
N' = Σ weight[i] × (BONE[i].v3NormalOffset × Rotation(Physique[bone[i]]))
```

法线／切线使用各自 Offset，只乘矩阵旋转部分，不加平移；这些导出函数本身不归一化。D3D 在需要光照时另开 `D3DRS_NORMALIZENORMALS`（`VLMeshObject.cpp:230-249`）。

验证：

```bash
dumpbin="C:/Program Files/Microsoft Visual Studio/18/Community/VC/Tools/MSVC/14.52.37025/bin/Hostx64/x86/dumpbin.exe"
"$dumpbin" -nologo -exports Saved/scratch/original_render_audit/SS3DGFunc.dll
"$dumpbin" -nologo -disasm Saved/scratch/original_render_audit/SS3DGFunc.dll
# 期望：导出表包含上述四函数；对应 RVA 的位置循环含 weight 乘法与加权累加。
# 注意 Git Bash 使用 -exports/-disasm，不使用会被转成路径的 /exports。

source Tools/env.sh && py Saved/scratch/hair_review/compare_head_group_to_original.py
# 第 432 节实测：hair03 220 点；glTF 对共同镜像原作目标 mean/max=0.000110800/0.000215503 mm；
# UE 对该目标 mean/max=0.005329425/0.011746496 mm；over_0_1mm=0。
```

覆盖：hair03、`stand_default` 第 0 帧、当前 hair03 与完整 face/head 共同镜像工程及相应参考公式。盲区：不是原客户端屏幕像素；body/face 仍有文档化的工程眼部修正等差异，不能扩大成全角色零误差。

## 4. 动态顶点、材质、排序与绘制

### R5：hair03 是动态蒙皮 VL 网格

- hair03 `mesh_flag=0x10`，即 `TRANSFORM_TYPE_NOT_SOLID`，不是 VLS 刚性网格，也不是 PL。
- `CoD3DDevice.cpp:1636-1646` 选择设备网格类型；普通非刚性对象走 `CVLMeshObject`。
- `VLMeshObject.cpp:150-186`：`NOT_SOLID` 在需要更新时锁动态 VB，调用 `ApplyPhysique`，再设置 `WorldForPhysique`。
- `geom_obj.cpp:242-284` 根据标志选择上述四个 DLL 入口。

UE 对应仍为官方 SkeletalMesh 蒙皮，不需要自写逐帧 VB 渲染器。

### R6：材质不是现代 PBR 的等价物

- `MaterialManager.cpp:257-285`：先由材质透明度生成 `dwAlpha`；漫反射贴图有 `TEX_FLAG_ALPHA_OPASITY` 时并入纹理 Alpha 标志。
- `CoD3DDevice.cpp:210,223-227` 与 `typedef.h:77`：默认 Alpha Ref=200，比较方式为 `D3DCMP_GREATER`。
- `d3d_helper.cpp:125-181`：按对象／材质／纹理 Alpha 配置混合与 Alpha Test。
- `VLMeshObject.cpp:249`：固定管线 Lighting 开启；`:266-356` 设置 D3D Material、两级纹理；`:315-322` 应用材质与双面；`:393-426` 按面组 Draw。
- 原作 `MATERIAL_TYPE_2SIDE` 在 `MaterialManager.cpp:308-309` 转为双面属性，再于 `VLMeshObject.cpp:317-319,428-429` 切换 `D3DCULL_NONE/CCW`。

UE 的对应项是 `UMaterial` 的 Blend Mode、Opacity Mask、OpacityMaskClipValue 和 Two Sided。当前 hair03／face01 的 Masked、阈值 `200/255` 与双面已实测；但 Default Lit PBR 并不等价于原作完整固定管线。第 428 节 Unlit A/B 中黑线仍在，因此光照不是该黑线的充分根因。

hair03 的国服材质头还明确给出 `fShineStrength=0`（材质 payload `+0x18`），`VLMeshObject.cpp:297-300` 因此关闭 `D3DRS_SPECULARENABLE`。UE 默认 `Specular=0.5` 不符合它；当前构建器与 `character_check.py` 已把 hair03 的官方 `UMaterial.Specular` 输入固定并验证为 **0**。原作全局环境光常量是 `DEFAULT_AMBIENT_COLOR=0xff202020`（`typedef.h:61`，每通道 `32/255`），而当前角色预览只有方向光；**这一环境光项尚未复刻，不能把高光归零扩大解释为完整光照一致。**

### R7：队列排序与挂载脸

网格排序键：

```text
camera-plane distance
+ model.fDistanceFactor
+ mesh.ZPriority × -10
+ mesh.RenderPriorityFactor       # VL = -300000
+ billboard factor（仅 DISABLE_ZCLIP 时）
```

出处：`model.cpp:1003-1010`、`CoD3DDevice.cpp:1131-1177`、`render_type.h:24-31`。`RenderQ.h:22` 用 `QSortFloatDSC` 降序，`CoD3DDevice.cpp:1874-1885` 依次绘制。

- `AppearanceManager.cpp:796-802`：脸新建独立 `CEngineObject`，`AttachDress(...,"Bip01 Head")`。
- `GXObject.cpp:335-445`：挂载保存父对象及头骨结果矩阵。
- `GXObject.cpp:784-893`：父对象先提交，子脸随后经 `RenderByParent` 以父矩阵提交；这是不同队列项，不是同一 primitive。
- 普通对象默认标志在 `GXObject.cpp:104-108`，没有 `DISABLE_ZCLIP`。`RenderByParentDirectModel` 虽带该标志（`:896-928`），但不是上述角色脸部创建路径，不能混用。

面组另有 `CVLMeshObject::SortWithAlpha()`（`VLMeshObject.cpp:745-776`）：`dwAlpha != 0` 的组从原数组尾部向头部复制，其余组正向复制。hair03 最终 `dwAlpha` 非零，因此不能只看 MOD 原始组号就声称原作提交顺序与当前 glTF 相同。**但该排序差异尚未被证明会隐藏第 238 面，不能据此再改正式几何或材质。**

验证：

```bash
nl -ba Saved/scratch/original_render_audit/VLMeshObject.cpp | sed -n '150,186p;217,249p;264,356p;393,443p;745,776p'
nl -ba Saved/scratch/original_render_audit/GXObject.cpp | sed -n '784,893p'
nl -ba Saved/scratch/original_render_audit/AppearanceManager.cpp | sed -n '796,802p'
# 期望：动态 Physique、Lighting、双面、两级纹理、逐面组 Draw、父对象后挂载脸均可直接读到。
```

## 5. 当前工程追加加工清单

下面只列会改变源数据、着色或可见性的加工；坐标／单位转换、共享原点、合法 IBM 与骨骼索引重映射是跨引擎表达所必需，不与这些混为一谈。

| 项 | 工程位置 | 当前性质与处理 |
| --- | --- | --- |
| hair03 与完整 face/head 共同源 X 镜像、反转绕序 | `export_mod_anim_gltf.py:529-538` | 第 432 节按原作向左方向保留；严禁只翻 hair03，必须同步完整头部 |
| hair03／face01 共用镜像头骨链与专用动画轨道 | `export_mod_anim_gltf.py:588-595,695-746,1052-1090` | 保持发头相对位置与已验证的 112 骨根／IBM 布局；是工程视图转换，不是原作额外机制 |
| 条件式重建平滑法线 | `export_mod_anim_gltf.py:81-140,265` | 对零长度或判定朝内的网格重建；不是逐字保留原作者法线 |
| 非 hair01／hair03 的岛内 U 镜像 | `export_mod_anim_gltf.py:1121-1197` | 长袍等截图修正；hair03 当前保留作者 UV |
| 大于 100 m 的块过滤 | `export_mod_anim_gltf.py:628-669` | 通用异常块过滤；是否触发必须由导出日志证明 |
| 权重归一化 | `export_mod_anim_gltf.py:598-615` | 总权重大于零时归一化；不是 DLL 内额外步骤 |
| face01 眼部 UV、位置、旋转、间距、法线修正 | `build_character_replica.py:580-603` | 含 `clearance=0.003`、`open-scale=2.0`；间距放大是用户批准的可读性改动，不是原作数据 |
| face01 同纹理 Emissive=0.35 | `build_character_replica.py:228-266` | 眼睛可读性补光，不是原作固定管线的逐项复刻 |
| body04 World Position Offset=0.3 cm | `build_character_replica.py:267-280,355-359` | 穿衣穿插修正，不是原作运行时机制 |
| 所有 hair／face 按名称设双面 | `build_character_replica.py:47,355` | 当前 hair03／face01 与原作 `0x101` 吻合；其他部件仍应逐材质读 `MATERIAL_TYPE_2SIDE` |
| 发型 6～8 仍按 value+1 推文件名 | `character_options.py:62-79` | 与国服 HairList 不符；当前 hair03 不受影响，做选择功能时另案修正 |

贴图解码和必要的导入行序转换另属格式适配。它们必须用“最终顶点 UV → 最终贴图 texel”验收，不能凭图片看起来正反而翻转。

## 6. 当前可执行结论

1. **冻结当前 hair03 与完整 face/head 的共同镜像几何、共用镜像头骨链、作者 UV、双面和 Masked 路径。** 第 432 节方向与贴合同时验收，220 发点与全网格 908 点回归通过，但不能扩大成视觉复刻完成。
2. `ChangePart → GXOReplaceModel → CoGXObject::Replace` 没有额外头发贴合矩阵；原作未镜像头发相对完整 face/head 最近 `0.00014398 mm`，只镜像头发后最近 `92.152336 mm`。因此方向修正必须发头共同变换，不再单独镜像头发。
3. 最终近景为 `Saved/Screenshots/hair03_head_group_mirror.png`：刘海与长侧发偏向画面左，发头仍贴合。第 431 节 `hair03_unmirrored_verified.png` 仅保留为方向反例；颈侧细面与暗部仍属未关闭的独立问题。
4. 精简为 97 骨的尝试产生约 2 米动画矩阵误差，已放弃。后续若要清理骨链，必须独立成块并重跑第 432 节全部回归。
5. 创建界面通用发型列表、独立 follower 换件、肩颈／胸部测量均另案处理，不与本次发脸方向与贴合混成同一根因。

## 7. 一键角色复刻验收

当前 hair03／face01 的固定回归入口如下。**它只验收，不导出、不重建、不修改角色资产。**

```bash
bash Tools/check_character_replica.sh
# 期望最后一行结果：CHARACTER_ACCEPTANCE: PASS
# 报告：Saved/CharacterAcceptance/report.md
# 画面：Saved/CharacterAcceptance/character.png
```

编排器 `Tools/character_acceptance.py` 会执行前置门禁、重新取得官方 UE CPU 蒙皮、材质／骨架检查、UE／glTF 全网格比较、原始 MOD／ANM 独立重建比较、固定机位截图、section／真实视口恢复和验收后门禁。任何步骤失败或阈值不合格，最终都返回非零退出码并保留 FAIL 报告。

| 验收项 | 当前门禁 |
| --- | --- |
| 官方 UE 采样 | 本轮重新生成；`SK_Character_Replica112`、112 bones、908 render vertices |
| 材质与骨架 | 当前 9 个材质槽；`character_check.py` 输出 `RESULT: OK`、`TOTAL: OK` |
| UE／glTF 全网格 | 908 点全配对；最大误差 ≤ 0.1 mm；NaN/Inf=0 |
| 绑定坐标残差 | 最大误差 ≤ 0.01 mm |
| hair03 对原作 | 原作 hair03 与完整 face/head **共同源 X 镜像**目标；glTF、UE 最大误差均 ≤ 0.1 mm；UE `over_0_1mm=0` |
| face01 工程加工分账 | 只允许已记录的 20 个眼部加工点超过 0.1 mm；不把它写成原作零误差 |
| 截图与恢复 | 本轮新 PNG、签名和大小有效；临时机位 `(-7,-38,165)`、yaw 90、pitch -3、FOV 90；最后恢复 9 个 section 与真实视口 `(-29,-265,116)`、yaw 90、pitch -6 |
| 日志与工作流 | `log_scan.py --session` 为 `RESULT: 0`；前后 `preflight.py` 均为 `PREFLIGHT: ready` |

2026-12-02 实测 10 项全部 PASS：UE／glTF 全网格 mean/max=`0.007123/0.039858 mm`；绑定残差 mean/max=`0.000009/0.000039 mm`；hair03 220 点 glTF/source max=`0.000215503403 mm`，UE/source mean/max=`0.005329425/0.0117464961 mm`，`over_0_1mm=0`。

产物集中在 `Saved/CharacterAcceptance/`：

- `report.md`：人读报告；`report.json`：机器可读检查项与每一步返回码。
- `run.log`：完整命令与输出；`character.png`：固定机位验收图。
- `original_comparison.json`：原作／glTF／UE 对账；`Skinning/comparison.json`：全网格蒙皮对账。

实现收口：

- `Tools/compare_character_to_original.py` 从研究区原始 MOD／ANM 独立重建 `BONE.v3Offset × currentWorld` 和刚性头骨挂载，不做最佳拟合，不改源文件。
- `LingXuJie.DumpUpperBodySkinning` 直接运行同一个官方 CPU 蒙皮诊断，避免 `Automation RunTests` 初始化无关 MetaSound 测试。适配器与入口见 `LXJUpperBodySkinningDiagnostic.cpp:459-482`。
- 一键编排直接调用现有 `Tools/mcp.py` 截图客户端，并删除旧产物、验证新 PNG；不再把 PowerShell 转发层的标准输出当成截图成功的唯一证据。

覆盖范围：当前 Replica112、hair03／face01、`stand_default` 第 0 帧、固定机位、官方 CPU 蒙皮、材质状态与日志门禁。盲区：未覆盖其他动画帧、发型、脸型、机位或全项目测试；没有原客户端同条件高分辨率像素；没有完整三角穿透检测；颈侧细面与暗部仍未关闭。⚠️ 未验证：阈值 FAIL 未做故障注入；截图入口的真实异常已验证会写 FAIL 报告并恢复视口。
