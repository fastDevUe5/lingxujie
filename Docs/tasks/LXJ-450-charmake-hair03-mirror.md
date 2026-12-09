# 任务卡：LXJ-450

> owner：`当前会话`；状态：`done`（owner 选 A，2026-12-09 完成）；基线提交：`见 git log -1`。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 完成记录（2026-12-09）

- **方案 A 实施**：`export_mod_anim_gltf.py` 新增 `--mirror-whole`（默认关闭，单角色/其他导出不受影响）；
  打开时镜像链覆盖**整套部件**的骨骼，且 body/衣/手/鞋/hair03/face01 全部参与 S=diag(-1,1,1) 镜像。
  `export_creation_previews.py` 对预览导出传 `--mirror-whole`；`build_creation_previews.py` 增加 `--hair N`。
- **只重导 hair03**：`py Tools/export_creation_previews.py --hair 3`；glTF 从 112 骨变为 **136 骨**
  （96 主 + 39 镜像 + 公共根），全部 15 个材质段都绑 `__hair03_mirror` 链，face01 仍绑 joint 103 镜像头骨；
  随后 `build_creation_previews.py --hair 3` 重导 `SK_CreationPreview03`（15 槽）。
- **验收**：PIE index 2 头贴回脖子（`Saved/Screenshots/charmake_hair2_mirror_fixed.png`）；
  `charmake_framing.py` 0/2/7 → `FRAMING: PASS`（top 0.231 / feet 0.818 / coverage 0.586）；
  m_hair01 重导哈希不变（默认路径未受影响）。
- **代价（owner 已知）**：hair03 预览**整体左右翻转**，与其他发型朝向相反；这是单角色
  `SK_Character_Replica112` 的已验证镜像约定。若 owner 改主意，回到方案 B 只需去掉 `--mirror-whole`。
- 验证方式：`Saved/Screenshots/charmake_hair03_mirror_fix.png`（hair01 vs hair03 并排）。

## 唯一目标

修掉 `m_hair03` 创建预览的**镜像不一致**：让 face01 + hair03 与身体/衣/手/鞋落在同一侧，
`index 2` 的头不再离开脖子；其余 7 个预览外观不变。

## 证据与根因（LXJ-449 已定位，不要重查）

- `m_hair03.gltf` 有 112 骨、多出 `__hair03_mirror` 链；`m_face01` 118 顶点 100% 绑 joint 103
  `Bip01-Head__hair03_mirror`（其余 7 个预览都绑 joint 7 主 `Bip01-Head`）。
- 镜像链是 X 轴反射；身体不镜像 → 脸/发被翻到 92 cm 外的另一侧。UE 参考姿势：
  主头骨 `(46.98,-22.05,0.97)`、镜像头骨 `(-46.13,-21.54,0.83)`。
- 离线 glTF 蒙皮 face 质心：hair01 `(0.104,0.176,-2.156)`、hair03 `(-0.115,0.168,-2.158)`——
  只差 X 22 cm，Y/Z 一致（导出数据自身一致，问题在“哪些部件参与镜像”）。
- 截图 `Saved/Screenshots/charmake_hair2_neck_crop.png`、`charmake_hair2_face_hidden.png`。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 451 节
- `Tools/export_mod_anim_gltf.py`：`mirror_head_group`、`emit_mesh`（第 564、621-623 行）
- `Tools/export_creation_previews.py`、`Tools/build_creation_previews.py`

## 允许修改（owner 同意后）

- `Tools/export_mod_anim_gltf.py`、`Tools/export_creation_previews.py`、`Tools/build_creation_previews.py`
- 重导后的 `Assets/Moxiang/ue_import/batch/creation_preview/m_hair03.gltf/.bin` 与对应 UE 资产
  （`Content/Characters/CreationPreview/m_hair03/**`）
- `Docs/*`、`Saved/scratch/*`

## 禁止

- 不改其余 7 个发型的导出参数、材质或朝向；不动 `L_Character` 的角色资产。
- 不擅自关编辑器；不重建关卡；不重跑整批 8 个预览（只重导 hair03）。

## 方案（二选一，owner 定）

- **A（推荐）整套镜像**：hair03 预览把 body/衣/手/鞋 与 hair03/face01 一起做 S=diag(-1,1,1)，
  与已验证的单角色 `SK_Character_Replica112` 一致。代价：hair03 预览左右翻转，与其他发型朝向不同。
- **B 取消镜像**：预览里 hair03+face01 都保留作者朝向（不镜像）。代价：hair03 刘海方向与单角色验收版不同。

## 验收命令与期望

```powershell
py Tools/export_creation_previews.py --hair 3
# 期望：1 of 1 preview(s) exported

& "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" Saved\scratch\charmake_face_joints_all.py
# 期望：m_hair03 joints 96（方案 B）或 face 绑主骨 Bip01 Head；不再出现 joint 103 绑 face

py Tools/build_creation_previews.py        # 只重导 hair03（或按现有脚本的 --hair 参数）
bash Tools/uepy.sh Saved/scratch/load_charmake.py
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json
bash Tools/uepy.sh Saved/scratch/charmake_refshot.py   # 切到 index 2 并截 HighResShot
# 期望：头贴在脖子上，没有浮空；与 index 0 同机位对比只看发型差异
```

## 覆盖范围与盲区

- 覆盖：hair03 重导后的 face 关节归属、PIE 固定机位截图、index 2 与 index 0 的并排对比。
- 盲区：不做原客户端同姿态像素对照；服装/饰品的左右不对称在方案 A 下会整体翻转，需 owner 目视确认；
  其余 7 个预览不重导，只跑一次 V1/截图防回归。

## 止损

重导后仍分离，保留截图、face 关节归属与 GLTF 版本，写卡点报告；不得用改材质、换发型或改取景掩盖。

## 交接

- 完成后：更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、修改文件、截图路径、A/B 选择、偏差与风险（≤15 行）。
