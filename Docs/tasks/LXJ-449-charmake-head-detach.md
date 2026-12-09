# 任务卡：LXJ-449

> owner：`下一会话`；状态：`done`；基线提交：`见 git log -1`（LXJ-448 之后）。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 完成记录（2026-12-09）

- **结论：MESH（合并导出/绑定），不是动画。** `index 2` = `m_hair03`，是 8 个预览里唯一带
  `__hair03_mirror` 骨架的（112 骨；其余 96 骨）。`m_face01` 在这份导出里 118 个顶点
  **100% 绑到 joint 103 `Bip01-Head__hair03_mirror`**；其余 7 个预览都绑 joint 7 主骨 `Bip01-Head`。
- **动画排除**：`index 2` 与 `index 0` 的头/颈骨间距都是 **9.72 cm**，头骨 `delta_from_ref = 0`，
  镜像头骨与主头骨只差 **2.25 cm**；两套骨架都不是“被动画搬走”。
- **UE 侧根因**：主骨架的参考姿势头骨在 component `(46.98,-22.05,0.97)`，镜像头骨在
  `(-46.13,-21.54,0.83)`——**相差 93 cm（X 轴反射）**。身体/衣/手/鞋仍走主骨架，face01+hair03 走镜像骨架，
  于是脸和头发被翻到身体另一侧。隐藏材质槽 14（face）后，浮空处只剩 hair03，身体没有头 → 两者是一起位移的。
- **glTF 自身数学一致**：按 glTF 蒙皮公式在第一个动画帧算 face 质心，
  hair01 `(0.104,0.176,-2.156)`、hair03 `(-0.115,0.168,-2.158)`——只在 X 上差 22 cm（镜像），Y/Z 一致。
  即导出器“只镜像 hair03+face01、不镜像基础 5 部件”才是断点，不是 UE 蒙皮求解。
- **修复方案（未执行，需 owner 批准，因本卡禁止改导出参数）**：
  - A：hair03 预览把**整套部件**一起镜像（body/衣/手/鞋 + hair03/face01），与已验证的单角色
    `SK_Character_Replica112` 约定一致；代价是 hair03 预览左右翻转、与其他发型朝向不同。
  - B：预览里**取消** hair03 的镜像（保留作者朝向）；代价是 hair03 刘海方向与单角色验收版不同。
  - 涉及 `Tools/export_mod_anim_gltf.py` 的 `mirror_head_group` / `emit_mesh`（第 564、621-623 行）与
    `Tools/export_creation_previews.py`；改后要重导 hair03、重导 UE 资产并做固定机位 A/B。

## 唯一目标

查清 **`index 2`（`SK_CreationPreview03`）在创建界面换发后头/颈与身体分离**的原因，并给出可执行的
修复方案：是合并网格的骨骼/权重问题，还是动画把头部骨位移。**本卡只做定位，不改资产导出参数。**

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 448/449 节
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SpawnPreviewCharacter`（8 个合并网格 + 各自 `_Anim`）
- `Docs/CHARACTER-RENDERING-PIPELINE.md` 第 307 行 A03：创建界面部件库与骨架的历史结论
- 截图 `Saved/Screenshots/charmake_hair2_pie.png`（头/颈分离）、`charmake_hair0_pie.png`（正常）

## 允许修改

- `Saved/scratch/*.py`
- `Docs/*`（只写诊断报告与结论，不改流程判据）

## 禁止

- 不重导出/不修改 `SK_CreationPreview*`、`_Anim`、材质与任何资产参数（owner 明确禁止）。
- 不改创建界面的取景/相机代码（LXJ-448 已验收）。
- 不擅自关编辑器；不重建关卡（本卡只需要 PIE + Python 读取）。

## 执行步骤

1. **排除取景因素**：用 LXJ-448 的 `Saved/scratch/charmake_framing.py` 驱动到 index 2，确认
   分离在画面里稳定存在（不是单帧或投影误差）。
2. **分离归属**：在 PIE 里对 index 2 的 `SkeletalMeshActor` 记录头骨与颈骨的 **world 位置差**，
   分别在 `AnimationSingleNode` 播放状态、`Stop()` 后（参考姿势）各测一次。
   - 播放时分离、停止后贴合 → 动画轨（头部骨位移）问题；
   - 两者都分离 → 合并网格/骨骼绑定或权重问题。
3. **对照**：用同一脚本测 index 0（正常）与 index 2，输出两组数值与结论。
4. 把结论写进 `Docs/NEXT-SESSION.md` 新节（含证据、可执行的修复方案 A/B，不施工）。

## 验收命令与期望

```powershell
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json
bash Tools/uepy.sh Saved/scratch/charmake_head_diag.py
# 实测：index2_live / index0_live 的 playing head-neck 都是 9.72 cm；head delta 0,0,0
#      （只有这条路无法给 ANIMATION/MESH 结论，见下一步的静态证据）

& "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" Saved\scratch\charmake_face_joints_all.py
# 实测：m_hair03 joints 112 face joints [103] -> ['Bip01 Head__hair03_mirror']
#      其余 7 个 m_hairNN joints 96 face joints [7] -> ['Bip01 Head']

& "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" Saved\scratch\charmake_gltf_faceskin.py
# 实测：m_hair01 face centroid (0.104,0.176,-2.156) m；m_hair03 (-0.115,0.168,-2.158) m
#      -> 仅 X 镜像 22 cm，Y/Z 一致（导出数据本身一致）
```

另有截图 `Saved/Screenshots/charmake_hair2_neck_crop.png`（4x 放大，分离处）、
`charmake_hair2_face_hidden.png`（隐藏材质槽 14 后浮空处只剩 hair03）。

## 覆盖范围与盲区

- 覆盖：8 个预览的 face01 关节归属（静态 glTF）；hair01/hair03 的 face 质心离线蒙皮；
  UE 内主/镜像头骨的参考姿势与世界位置；index 2 的材质分段隐藏截图；index 0/2 的头颈骨动画量。
- 盲区：其余 6 个发型的**画面**未逐个截图（只用 glTF 关节归属证明它们绑主骨）；修复未施工；
  没有原客户端同姿态截帧；镜像骨架的 IBM 未逐元素复核（只用到蒙皮结果与关节归属）。

## 止损

两轮没有新证据就停，写卡点报告（骨名、两次测得的 world 位置/距离、截图路径、怀疑原因 A/B/C），
不得用改材质、换发型或重导资产掩盖。

## 交接

- 完成后：更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、修改文件、诊断结论、偏差与风险（≤15 行）。
