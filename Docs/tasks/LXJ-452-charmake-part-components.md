# 任务卡：LXJ-452

> owner：`当前会话`；状态：`in_progress`（块 1 spike 已过，块 2 待做）；基线提交：`见 git log -1`。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 唯一目标

把创建界面从「8 张整身合并网格」改为**一套骨架 + 独立部件组件**（body + 当前 hair + 当前 face），
让切发型/切脸只切可见性，不再重导整身；最终 8 发型 + 8 脸在同一固定机位下正确显示。

## 块 1：spike（已完成，2026-12-09）

- 三套 95 骨骨架（`SK_CreationBase` / `SK_CreationMHair01` / `SK_CreationMFace01`）**骨名集合完全相同**；
  `add_compatible_skeleton(SK_Man_Skeleton)` 后，三个组件播放同一个 `SK_Manstand_default` 并对齐。
- 单独导出时每个部件按**自身质心**居中，同一点摆放会让脸/发落在腰（bounds 102–137 vs 身体 39–227）。
  `export_mod_anim_gltf.py` 新增 `--centre x y z`；用 body01 质心 `1.469718 99.852274 -4.405626`
  重导后，三组件 bounds 重叠：身体 40.5–170.2、头发 159.8–195.0、脸 161.8–186.9。
- 证据：`Saved/Screenshots/part_spike_common_centre.png`；脚本 `Saved/scratch/part_spike_*.py`；
  记录见 `Docs/NEXT-SESSION.md` 第 453 节。

## 块 2：全量部件重导（已完成，2026-12-09）

- `Tools/export_creation_parts.py` 统一计算 body01 质心并给 17 条导出命令加 `--centre`；实测
  `shared centre (source cm): 1.469718 99.852274 -4.405626`，**17 of 17 exported**。
- `Tools/build_creation_parts.py` 全量重导：**17 of 17 part(s) imported**（creation_base 13 槽、
  hair 1–2 槽、face 1 槽）。
- 对齐验证（生产库，不是 scratch）：`base` bounds z **10.6–198.8**、`hair01` **159.8–195.0**、
  `face01` **158.5–179.3**——头/发/脸重叠；截图 `Saved/Screenshots/part_library_check.png`
  （有材质，完整角色）。
- 临时 actor 已清理，`MX_CHAR_REPLICA` 已恢复。

## 块 3：GameMode 改组件（已完成，2026-12-09）

- `ALXJCharMakeGameMode::SpawnPreviewCharacter` 现在生成 **1 个 base + 8 个 hair + 8 个 face** 共 17 个
  `SkeletalMeshActor`，全部同一变换、同一个 0.3 s 落地定时器；base 带 `CreationPreview`（相机目标）+
  `CreationPreviewBody`，每档带 `CreationPreviewHair{n}` / `CreationPreviewFace{n}`。
- `ApplyAppearance` 改为 `SetHairVisible` + `SetFaceVisible` 两个可见性开关；新增调试命令
  `LingXuJie.CharMakeFace`，`CharMakeHair` 只切头发、不再重置脸。
- 相机目标仍是带 `CreationPreview` 的 **base body**（bounds 是整个人），不是头发/脸的小包围盒。
- **关键修正 1**：预置 actor 的旋转不能拿来用（会把 Y-up 部件放倒），装配一律 `roll 90`。
- **关键修正 2（本块最大发现）**：共享 `SK_Manstand_default` **不能**靠“兼容骨架”重定向到这些部件
  骨架，播上去人直接躺倒；每个部件必须播 **自己 glTF 里的 `_Anim`**。`build_creation_parts.py`
  已改为 `import_animations=True`，`SpawnPart` 按 `<Mesh>_Anim` 路径加载各自 clip。
- **新库**：`/Game/Moxiang/Skeletal/CreationParts`（17 个部件 + 各自 `_Anim`，共同中心导出）。
- 实测：PIE 日志 `parts spawned - 1 base, 8 hair, 8 face (index 0 visible)`；默认站姿完整
  （`charmake_parts_clips.png`）；`CharMakeHair 2` → hair03（`charmake_parts_hair03.png`）；
  `CharMakeFace 3` → face03（`charmake_parts_face03.png`）。
- 未做：8 发型 + 8 脸的自动门禁（现有 `charmake_framing.py` 还按 hair 包围盒测，需要改成测 base）；
  旧 8 张合并预览未删、保留回退。

## 允许修改

- `Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/export_mod_anim_gltf.py`
- `Source/LingXuJie/LXJFrontEndModes.cpp`、`LXJCharMakePawn.*`、`LXJCharMakeController.*`
- `Docs/*`、`Saved/scratch/*`

## 禁止

- 不再给 8 张合并预览加功能（保留作回退，不删资产）。
- 不改原客户端源数据；不擅自关编辑器；不重建关卡。

## 验收命令与期望

```powershell
py Tools/export_creation_parts.py                     # 17/17 exported（共同 centre）
bash Tools/uepy.sh Saved/scratch/import_parts_newdest.py   # 导入到 /Game/Moxiang/Skeletal/CreationParts
# 期望：17 个部件 + 各自 _Anim（import_animations=True）

bash Tools/uepy.sh Saved/scratch/load_charmake.py
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json
# 期望日志：parts spawned - 1 base, 8 hair, 8 face (index 0 visible)

bash Tools/uepy.sh Saved/scratch/charmake_set_hair.py      # hair_index.txt = 2
bash Tools/uepy.sh Saved/scratch/charmake_set_face.py      # face_index.txt = 3
bash Tools/uepy.sh Saved/scratch/charmake_shot.py
# 期望：切 hair/face 后人保持站姿，只有对应那一档可见，头/脸贴合
```

## 覆盖范围与盲区

- 覆盖：17 部件的共同中心、独立组件装配、部件自带 clip 的站姿、切 hair/face 的可见性。
- 盲区：8 发型 + 8 脸**逐档自动门禁未写**（现有 framing 脚本测的是 hair 包围盒，要改成 base）；
  脸部各档的像素差异未逐项截图；旧 `Creation` 库与 8 张合并预览未清理（保留回退）；
  服装/鞋/武器随身高体型的缩放未接；女性一套未做。

## 止损

同一部件两轮仍错位/脱头就停，保留该部件的 bounds、导出参数与截图，写卡点报告；不得用改取景或
单独位移补丁掩盖共同中心问题。

## 交接

- 完成后：更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、修改文件、8 发型/8 脸 PASS/FAIL、偏差与风险（≤15 行）。
