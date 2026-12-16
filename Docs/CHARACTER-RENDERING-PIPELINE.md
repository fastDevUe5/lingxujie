# 原作角色：从部件选择、MOD／ANM、Physique 到 D3D 画面

> **2026-12-16 LXJ-487 玩家角色重建**：`ALXJCharacter` 改用当前固定客户端源重建的
> `PlayerCharacter` 网格与 4 条动画（旧 `m_character_stand/SK_Man` 在 PIE 中蒙皮散架，保留作
> 材质来源/回滚）；身高轴改取局部 Y；默认剑 `SM_PlayerSword` 挂 `Bone_R`。
> 详见 [CHARACTER-PLAYER-REBUILD.md](CHARACTER-PLAYER-REBUILD.md)、[CHARACTER-WEAPON.md](CHARACTER-WEAPON.md)。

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
- 国服 `HairList_M.bin.txt` 共 8 项，第 0～4 项依次是 `M_hair01.MOD`～`M_Hair05.MOD`，第 5～7 项是 `M_Hair_11.MOD`、`M_Hair_12.MOD`、`M_Hair_13.MOD`。因此当前 hair03 映射正确；`Tools/character_options.py` 原先的“所有项均 value+1”对后三项不成立。**2026-12-02 已改为直接读取 `HairList_M/W`（女性脸型同时改读 `FaceList_W`），`--check` 32/32 PASS；未改任何角色资产。**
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
| hair03 与完整 face/head 共同源 X 镜像、反转绕序 | `export_mod_anim_gltf.py` `emit_mesh()` | 第 432 节按原作向左方向保留；严禁只翻 hair03，必须同步完整头部。2026-12-02 修正：face01 只在同次导出含 hair03 时镜像，否则保留作者方向，避免“脸镜像、头发/骨链不镜像”的混合状态 |
| hair03／face01 共用镜像头骨链与专用动画轨道 | `export_mod_anim_gltf.py:588-595,695-746,1052-1090` | 保持发头相对位置与已验证的 112 骨根／IBM 布局；是工程视图转换，不是原作额外机制 |
| 条件式重建平滑法线 | `export_mod_anim_gltf.py:81-140,265` | 对零长度或判定朝内的网格重建；不是逐字保留原作者法线 |
| 非 hair01／hair03 的岛内 U 镜像 | `export_mod_anim_gltf.py:1121-1197` | 长袍等截图修正；hair03 当前保留作者 UV |
| 大于 100 m 的块过滤 | `export_mod_anim_gltf.py:628-669` | 通用异常块过滤；是否触发必须由导出日志证明 |
| 权重归一化 | `export_mod_anim_gltf.py:598-615` | 总权重大于零时归一化；不是 DLL 内额外步骤 |
| face01 眼部 UV、位置、旋转、间距、法线修正 | `build_character_replica.py:580-603` | 含 `clearance=0.003`、`open-scale=2.0`；间距放大是用户批准的可读性改动，不是原作数据 |
| face01 同纹理 Emissive=0.35 | `build_character_replica.py:228-266` | 眼睛可读性补光，不是原作固定管线的逐项复刻 |
| body04 World Position Offset=0.3 cm | `build_character_replica.py:267-280,355-359` | 穿衣穿插修正，不是原作运行时机制 |
| 所有 hair／face 按名称设双面 | `build_character_replica.py:47,355` | 当前 hair03／face01 与原作 `0x101` 吻合；其他部件仍应逐材质读 `MATERIAL_TYPE_2SIDE` |
| 发型 6～8 曾按 value+1 推文件名（已修正） | `character_options.py` | 2026-12-02 改为读取国服 `HairList_M/W`；`--check` 32/32 PASS；发型 6～8 现解析为 `m_hair_11/12/13`。保留此条作为改动记录。 |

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
| 原作数据口径 | `character_source_schema.py --check` 输出 `CHARACTER_SOURCE_SCHEMA: PASS`；ModList M/W=954、11,819 条非零外观记录均按 col32 解析，含禁止 col3 回退故障注入 |
| 创建选项 | `character_options.py --check` 输出 `CHECK: 32/32 parts resolved; PASS`（男/女各 8 发型、8 脸型） |
| 官方 UE 采样 | 本轮重新生成；`SK_Character_Replica112`、112 bones、908 render vertices |
| 材质与骨架 | 当前 9 个材质槽；`character_check.py` 输出 `RESULT: OK`、`TOTAL: OK` |
| UE／glTF 全网格 | 908 点全配对；最大误差 ≤ 0.1 mm；NaN/Inf=0 |
| 绑定坐标残差 | 最大误差 ≤ 0.01 mm |
| hair03 对原作 | 原作 hair03 与完整 face/head **共同源 X 镜像**目标；glTF、UE 最大误差均 ≤ 0.1 mm；UE `over_0_1mm=0` |
| face01 工程加工分账 | 只允许已记录的 20 个眼部加工点超过 0.1 mm；不把它写成原作零误差 |
| 截图与恢复 | 本轮新 PNG、签名和大小有效；临时机位 `(-7,-38,165)`、yaw 90、pitch -3、FOV 90；最后恢复 9 个 section 与真实视口 `(-29,-265,116)`、yaw 90、pitch -6 |
| 日志与工作流 | `log_scan.py --session` 为 `RESULT: 0`；前后 `preflight.py` 均为 `PREFLIGHT: ready` |

2026-12-02 接入创建选项门禁后实测 11 项全部 PASS（原 10 项 + 创建选项）：UE／glTF 全网格 mean/max=`0.007123/0.039858 mm`；绑定残差 mean/max=`0.000009/0.000039 mm`；hair03 220 点 glTF/source max=`0.000215503403 mm`，UE/source mean/max=`0.005329425/0.0117464961 mm`，`over_0_1mm=0`。

2026-12-02 20:27 接入原作数据口径门禁后实测 **12 项全部 PASS**：ModList M/W=954，11,819 条非零外观记录均按 col32 解析；原有上述蒙皮数值不变，固定机位截图 457602 bytes，真实视口恢复。

产物集中在 `Saved/CharacterAcceptance/`：

- `report.md`：人读报告；`report.json`：机器可读检查项与每一步返回码。
- `run.log`：完整命令与输出；`character.png`：固定机位验收图。
- `original_comparison.json`：原作／glTF／UE 对账；`Skinning/comparison.json`：全网格蒙皮对账。

实现收口：

- `Tools/compare_character_to_original.py` 从研究区原始 MOD／ANM 独立重建 `BONE.v3Offset × currentWorld` 和刚性头骨挂载，不做最佳拟合，不改源文件。
- `LingXuJie.DumpUpperBodySkinning` 直接运行同一个官方 CPU 蒙皮诊断，避免 `Automation RunTests` 初始化无关 MetaSound 测试。适配器与入口见 `LXJUpperBodySkinningDiagnostic.cpp:459-482`。
- 一键编排直接调用现有 `Tools/mcp.py` 截图客户端，并删除旧产物、验证新 PNG；不再把 PowerShell 转发层的标准输出当成截图成功的唯一证据。

覆盖范围：当前 Replica112、hair03／face01、`stand_default` 第 0 帧、固定机位、官方 CPU 蒙皮、材质状态、国服数据口径、创建选项解析与日志门禁。盲区：未覆盖其他动画帧、发型、脸型、机位或全项目测试；没有原客户端同条件高分辨率像素；没有完整三角穿透检测；颈侧细面与暗部仍未关闭。⚠️ 未验证：原有蒙皮阈值 FAIL 未做故障注入；新增数据口径的两个故障注入已通过，截图入口的真实异常已验证会写 FAIL 报告并恢复视口。

## 8. 角色原作规律与验收矩阵（2026-12-02）

### 8.1 边界：格式解开不等于可以批量复刻

研究区已经解决 MOD／ANM 的**数据读取**；当前工程另已闭环 hair03／face01 的**部分运行时与 UE 对照**。这两件事都不能扩大成“所有角色规律已经闭环”。后续每一项必须分清四层：

1. **L0 数据可读**：原始文件能按客户端结构精确读取。
2. **L1 原作可算**：能独立重建原作目标，不拿当前 UE 结果自我证明。
3. **L2 UE 可对账**：实际资产／蒙皮／材质与原作目标有自动比较。
4. **L3 画面可对照**：同姿态、同机位、同渲染条件下有原作像素证据。

状态含义：**✅ = 当前写明范围内闭环；🟡 = 原作机制已知或仅有样本，不能推广；❌ = 对应复刻前仍有硬缺口。** 工程追加加工不伪装成原作规律，统一见第 5 节。

矩阵按四类组织：**数据规律**（8.3：部件选择、索引映射、MOD／ANM、骨骼、权重、挂载）、**变换规律**（8.4：坐标系、单位、镜像、绑定姿态、动画矩阵、发头共同变换）、**渲染规律**（8.5：材质、透明、双面、排序、光照、脸与头发的提交方式）、**偏差分账**（第 5 节列工程加工；8.6 列覆盖范围与例外）。

### 8.2 可执行验证入口

**V1——当前角色数值、材质与固定机位验收：**

```bash
bash Tools/check_character_replica.sh
# 期望：12 项 CHECK PASS；CHARACTER_ACCEPTANCE: PASS。
# 只覆盖当前 hair03/face01、stand_default 第 0 帧、Replica112 与固定机位。
```

**V2——资产清单定位器（不是验收门禁）：**

```bash
source Tools/env.sh && py Tools/character_inventory.py
# 2026-12-02 本块实测：parts: 30；character definitions: 1211；
# equipment rows: 40；ModList entries: 954；animation families: 824；
# part textures located: 19。只打印，不写文档。
```

**V3——创建选项解析与门禁：**

```bash
source Tools/env.sh && py Tools/character_options.py --check
# 2026-12-02 本块实测：32/32 parts resolved；CHECK: 32/32 parts resolved; PASS。
# 覆盖男/女各 8 发型、8 脸型；hair 6～8 = m_hair_11/12/13，woman 使用 w_faceNN。

source Tools/env.sh && py Tools/character_options.py --hair 3 --face 1
# 实测：hair03/face01；不带 --run 也会重写 character_options.json，
# 但 hair03 内容哈希不变（本块已核对）；不带 --run 不导出、不重建。
```

### 8.3 数据、选择与装配规律

| 编号 | 规律 | 状态 | 已闭环范围与真实缺口 | 验证 |
| --- | --- | --- | --- | --- |
| A01 | 国服数据是内容基准，台服源码只解释字段与机制 | ✅ | 研究区规则明确；不得把台服数值、美术或表内容混入复刻 | 研究区 `AGENTS.md` |
| A02 | `man.chx` 基础对象为头发、脸、身体、手、鞋 5 个 MOD；衣服来自装备 | ✅ | `man.chx` 专项证据已闭环；通用 `.chx` 清单工具仍不是权威验收器 | `CHARACTER-ASSETS.md` §1；A05 |
| A03 | 发型由 `HairType → HairList_M[HairType]` 选择 | ✅ | 8 项选择规则已按既有国服解码列表解析；**hair03 仅有既有固定样本验收；hair02 于 2026-12-08 从当前 mx 包建立源目标，居中与源位置修复后 standalone/merged glTF 均 PASS；同一块已建独立 UE 资产 `SK_Character_Hair02`（MASKED/双面/Specular 0）并完成同机位 A/B（29.42% 像素变化）；owner 对照三版确认其岛内 U 镜像正确（作者 U 被否）；创建界面实时换发未接（部件库不同骨架）**。当前 raw 列表未重新解码，故不是 32/32 当前包复验；其余发型仍未闭环 | V3；第 1 节 R1；`Saved/CharacterExtraction/20261208-162400/hair02_fix_report.md`；NEXT-SESSION 441–443 |
| A04 | 脸型由创建表与对应 FaceList／ChangePart 选择 | 🟡 | 男/女 FaceList 各 8 项已改为直接读取，映射可解析；face01 已闭环，face02～08 未逐项完成原作目标、UE 对账与画面检查 | V1 仅 face01；V3 |
| A05 | 国服 2025 装备模型为 `ItemList.col32 → ModList_性别[col32]`，部位取 `col30` | 🟡 | 11,819 条非零外观记录全部可解析，col3 有 4,223 条旧口径差异且禁止回退；ModList 男女各 954。出生装备、衣鞋骨名映射与武器挂载仍未闭环 | `py Tools/character_source_schema.py --check`；V2；D27 |
| A06 | 武器是独立装备部件，创建时武器类型还影响持械站姿 | 🟡 | 类型与动作选择已有源码记录；当前 Replica112 不含武器，武器挂载和剑姿尚未进入 V1 | `NEXT-SESSION.md` 329；V1 盲区 |
| A07 | 换件走 `ChangePart → GXOReplaceModel → CoGXObject::Replace`，没有额外头发贴合矩阵 | ✅ | 原作调用链明确；hair03 的贴合不能靠额外平移或单独镜像修补 | 第 6 节；V1 |
| A08 | 不同装备的骨骼集合可不同，按骨骼名对齐，不能按局部骨下标硬套 | 🟡 | 衣装样本已有证据；当前基础 5 部件验收未覆盖装备骨架重映射 | 研究区 `item-model-to-mod.md` §3 |

### 8.4 MOD、ANM、坐标与蒙皮规律

| 编号 | 规律 | 状态 | 已闭环范围与真实缺口 | 验证 |
| --- | --- | --- | --- | --- |
| B01 | MOD 按 marker/size 块读取，对象基类头含 `NODE_TM` 与父索引 | ✅ | L0 格式与骨骼层级已解开；不等于每类角色都已完成 L1/L2 | `MOD-FORMAT-SOLVED.md` |
| B02 | 网格位置、UV、面组、法线与可变数量 BONE 影响按客户端结构读取 | ✅ | L0 已解开；不能以“固定 4 骨”或普通 position 数组替代源结构 | `MOD-FORMAT-SOLVED.md` |
| B03 | 位置为 `Σ weight × (BONE.v3Offset × Physique)` | ✅ | 国服 DLL 公式、hair03 与当前全网格第 0 帧已对账 | V1；第 3 节 R4 |
| B04 | 法线／切线使用各自 Offset，只乘旋转部分 | 🟡 | hair03 绑定与第 0 帧法线已三端闭环；切线及其他部件没有同等级常驻门禁 | 第 430 节；V1 不检查法线／切线 |
| B05 | ANM 块顺序为 POS→ROT→SCALE，ticks/4800 得秒，通常 30 fps | ✅ | L0 与帧率依据已记录；旧文档中“帧率未知／蒙皮未知”已被后续结论取代 | `ANM-FORMAT-SOLVED.md` |
| B06 | 节点世界、对象世界与 Physique 矩阵按原作顺序组合 | 🟡 | 第 0 帧已独立重建；关键帧之间插值、循环边界、动作切换与全时序尚未自动对账 | V1 仅 t=0 |
| B07 | 坐标与单位转换必须由绑定姿态和动画结果共同证明 | ✅ | 当前 Replica112 的转换、IBM 与 908 点第 0 帧已闭环；禁止凭“看起来朝上”重新翻轴 | V1 |
| B08 | 镜像必须同步几何、法线、绕序、骨骼矩阵与动画轨道 | 🟡 | hair03 与完整 face/head 共同镜像是已验证工程转换；2026-12-02 已修正 face01 的无条件镜像，hair01+face01 默认都保留作者方向。同机位 A/B 显示 hair01 作者方向刘海在画面左、与 hair03 同侧，但**待 owner 确认，仍不是原作像素闭环**；不得自动套用 hair03 规则。**2026-12-08 补充：hair02 的岛内 U 镜像经 owner 对照三版固定机位图后确认保留（“作者 U”被否），即 U 镜像例外同样是逐部件证据** | 第 432 节；2026-12-02 导出对照与 A/B 图；NEXT-SESSION 442/443；V1 |
| B09 | 脸是独立对象并刚性挂 `Bip01 Head`，头发是基础对象的蒙皮换件 | ✅ | 当前 face01／hair03 的挂载与共同头骨链已闭环 | V1；第 4 节 R7 |

### 8.5 材质、绘制与画面规律

| 编号 | 规律 | 状态 | 已闭环范围与真实缺口 | 验证 |
| --- | --- | --- | --- | --- |
| C01 | hair03 是动态蒙皮 VL 网格，原作逐帧更新动态 VB；UE 用官方 SkeletalMesh 蒙皮表达 | ✅ | 原作路径和当前第 0 帧 CPU 结果已对应；其他网格类型不能套用 hair03 结论 | V1；第 4 节 R5 |
| C02 | 材质／纹理 Alpha、Alpha Ref=200、双面由源材质共同决定 | 🟡 | V1 常驻检查 hair03／face01 的 Masked 与 200/255；双面有此前实测但不在 V1 断言中，其他发型、脸与装备也未逐项门禁 | V1；第 4 节 R6 |
| C03 | `fShineStrength` 控制原作高光；hair03 为 0 | 🟡 | hair03 的 UE Specular=0 已闭环；未推广为所有材质都为 0 | V1 |
| C04 | 原作默认环境光为每通道 32/255 | ❌ | 常量出处已知，但当前预览尚未复刻并做同机位 A/B；暗部观感不能算闭环 | 第 4 节 R6；⚠️ 未验证 UE 补光 |
| C05 | 原作按距离、对象／网格优先级排序；挂载脸与基础对象分别入队 | 🟡 | 源码机制已知；没有 UE 端等价顺序的自动验收，也没有证明它可解释颈侧细面 | 第 4 节 R7 |
| C06 | `SortWithAlpha` 会调整面组提交顺序 | 🟡 | 原作机制已知；当前 glTF／UE 是否需对应处理未闭环，禁止据此直接删面或改单面 | 第 4 节 R7 |
| C07 | UV 必须以最终顶点→最终贴图 texel 验证；源 V 不应全局翻转 | 🟡 | hair03 保留作者 UV；岛内 U 镜像是特定工程加工。缺少全角色自动 texel 门禁 | 第 5 节；V1 不检查 texel |
| C08 | 贴图色彩空间、Alpha 与纹理级联影响最终观感 | 🟡 | 角色贴图尚未全部纳入色彩空间与级联审计；当前材质槽正常不等于像素一致 | `CHARACTER-ASSETS.md` §5 |
| C09 | 原客户端同姿态、同机位像素是视觉金标准 | ❌ | 当前只有低分辨率方向参考；没有高分辨率同条件截帧，颈侧细面与暗部仍未关闭 | L3 缺证据 |

### 8.6 当前自动验收的真实覆盖

| 范围 | 状态 | 能否据此继续 |
| --- | --- | --- |
| hair03／face01、共同镜像、`stand_default` 第 0 帧、908 点、当前材质与固定机位 | ✅ | 可以冻结该几何基线；后续改动跑 V1 防回归 |
| 其他发型／脸型 | ❌ | 不能复用 hair03 的镜像假设或脸部 20 点加工白名单；先建立各自原作目标 |
| 其他动画帧、walk／run／attack／hit／death | ❌ | 先补全时序原作目标和动作选择规律，再扩 V1 |
| 衣服、鞋、武器及其骨架／挂载 | ❌ | 当前 V1 只验收基础 5 部件；先解决 A05/A06/A08 |
| 全角色材质、排序、光照与原客户端像素 | ❌ | 先补 C02～C09；不能用当前 PASS 宣称视觉复刻全部完成 |

**特殊资产与例外清单（只列指针，细节不重复）**：

- **hair03**：发头共同镜像与共用镜像头骨链（B08、第 432 节）；Specular=0（C03）。不得只镜像头发。
- **hair01**：保留作者 UV，导出器跳过其 U 镜像（`CHARACTER-PIPELINE.md` §8）。
- **face01**：20 个眼部工程加工点（第 5 节、V1）；不是原作零误差。
- **body04**：World Position Offset 0.3 cm 的穿衣穿插修正（第 5 节）。
- **m_shoes01**：影响记录步长为 32 字节，不是 44（`CHARACTER-PIPELINE.md` §3）。
- 以上都是**已验证的工程转换或修正**，不得自动套到其他发型、脸型、装备或部位；新部件失败时先建自己的目标，而不是复制 hair03 的假设。

### 8.7 清单工具边界与补缺顺序

- `character_inventory.py` 适合找资产和生成调研表，**不是运行时规律门禁**。其通用 `.chx` 行统计使用启发式扫描，现有表中的异常大数不能当客户端语义；`man.chx` 只采用专项解析证据。
- V2 旧输出的 478 项已查明是大小写敏感 `.mod$` 正则计数；2026-12-02 晚改为按客户端声明数读取，当前男女各 954 项，并由 `character_source_schema.py --check` 常驻验收。
- V1 是故意限定当前样本的严格门禁，不应为了让其他发型“通过”而删除共同镜像、顶点数或眼部加工断言；应增加独立目标与配置。

后续只按下列顺序补真实缺口，每块仍只处理一个主题：

1. **G1 创建部件通用化（发型 6～8 映射已于 2026-12-02 闭环）**：逐款建立男性发型／脸型原作目标与工程转换清单，再扩展自动验收。hair01/face01 混用镜像的结构问题已修正，并出了同机位 A/B 图；**hair01 方向待 owner 确认**。
2. **G2 动画全时序**：插值、循环、动作选择及 walk／run／attack 等多帧原作对账。
3. **G3 装备与武器**：ModList 与 col32 口径已于 2026-12-02 晚闭环；仍需确认出生装备、补衣鞋骨名映射和武器挂载／持械姿态。
4. **G4 渲染闭环**：逐部件材质、texel、排序与环境光；每项都先取得原作证据再做 UE 单变量。
5. **G5 视觉金标准**：取得原客户端同姿态同机位高分辨率参考，再处理只能靠像素判断的残余差异。

本节建立矩阵；复核轮补了选项映射、V3 门禁，并把 V3 接入 V1，没有修改角色资产、导出器或 V1 验收阈值。

### 8.8 本节复核记录（2026-12-02 18:06 起复核）

| 项 | 复核方式 | 结果 |
| --- | --- | --- |
| V1 一键验收 | 18:03 原报告；18:15 接入门禁；18:20 改导出器；18:29 恢复 hair03 后 | 四次均 PASS；最新 11 项全 PASS（截图 456577 bytes；视口已恢复） |
| V2 清单定位器 | 重跑 `py Tools/character_inventory.py` | 30／1211／40／478／824／19，与 8.2 六项数字逐项一致 |
| V3 选项解析 | 新增并运行 `py Tools/character_options.py --check` | 32/32 parts resolved；hair03 选择哈希不变 |
| hair01 镜像一致性 | 用 `git HEAD` 与当前导出器各导一次 hair01/hair03 临时文件，比较 face/hair 的镜像态 | HEAD：face01 镜像、hair01 不镜像（混合）；修正后两者一致；hair03 的 HEAD↔当前导出 **MATCH**（数值差 0） |
| hair01 同机位 A/B | 临时切 hair01 作者方向，固定机位截图；随后恢复 hair03 再跑 V1 | 刘海在画面左、与 hair03 同侧；恢复后 11 项 PASS；对照图 `Saved/Screenshots/hair01_vs_hair03.png` |
| A05 的 954 项 | 读 `moxiang-study/Docs/item-model-to-mod.md:38-39` | 原文确为 954 项，478 是工具口径，冲突成立 |
| C04 环境光常量 | 读 `Saved/scratch/original_render_audit/typedef.h:61` | `0xff202020` 成立 |
| 原客户端像素 | 未取得 | 仍为 L3 缺口，C09 保持 ❌ |

本轮改动只有 `Tools/character_options.py`（发型／脸型改读客户端列表，新增 `--check`）、`Tools/character_acceptance.py`（把 V3 接入一键验收）、`Tools/export_mod_anim_gltf.py`（face01 镜像跟随 hair03）、`Assets/Map/log_allowlist.json`（临时 96↔112 切换产生的 2 条已知骨架合并日志，3→4）和本文档；最终资产已恢复为 hair03/face01，hair03 导出对照 MATCH，V1 阈值未动。**V1 在 18:15、18:20、18:29 均通过 11 项**；下次改几何、材质、动画或截图路径仍必须先跑 V1。

## 9. 执行端模板（2026-12-02）

角色数据提取和偏差分账已有可直接交给执行端的模板：

- 字段提取清单：[`Docs/CHARACTER-EXTRACTION-CHECKLIST.md`](CHARACTER-EXTRACTION-CHECKLIST.md)
- 结构化偏差账：[`Docs/templates/CHARACTER-DEVIATION-LEDGER.template.json`](templates/CHARACTER-DEVIATION-LEDGER.template.json)

使用规则：

1. 提取阶段只读研究区，不修改 UE 资产、glTF、材质和验收阈值；
2. **2026-12-02 晚已定口径**：国服 2025 使用 `col32 → ModList[col32]`，禁止 `col3` 回退；ModList 按声明数读取，男女各 954 项。旧 478 为大小写敏感正则计数，已修复。门禁 `py Tools/character_source_schema.py --check`；
3. 偏差账必须区分 `ORIGINAL`、`LOSSLESS_CONVERSION`、`ENGINE_ADAPTATION`、`APPROVED_CHANGE`、`UNEXPLAINED`；
4. `UNEXPLAINED` 一律阻断批量，`APPROVED_CHANGE` 必须有 owner 批准和可测影响范围。
