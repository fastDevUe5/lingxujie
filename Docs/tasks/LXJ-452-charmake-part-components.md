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

## 块 3：GameMode 改组件

- `ALXJCharMakeGameMode::SpawnPreviewCharacter`：生成 body 组件 + 8 个 hair 组件（只显示选中的）
  + 8 个 face 组件（只显示选中的），不再 spawn 8 个整身 actor；`ApplyAppearance` 改为切组件可见性。
- 相机目标（LXJ-448 的 `FindVisibleCreationPreview`）改为 body 组件所在 actor。
- 调试命令 `LingXuJie.CharMakeHair` 保留，再补 `CharMakeFace`。

## 允许修改

- `Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/export_mod_anim_gltf.py`
- `Source/LingXuJie/LXJFrontEndModes.cpp`、`LXJCharMakePawn.*`、`LXJCharMakeController.*`
- `Docs/*`、`Saved/scratch/*`

## 禁止

- 不再给 8 张合并预览加功能（保留作回退，不删资产）。
- 不改原客户端源数据；不擅自关编辑器；不重建关卡。

## 验收命令与期望

```powershell
py Tools/export_creation_parts.py            # 期望 17 个部件全导出
bash Tools/uepy.sh Tools/build_creation_parts.py
# 期望 17 个部件导入、材质槽完整

# PIE 固定机位：
bash Tools/uepy.sh Saved/scratch/load_charmake.py
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json
bash Tools/uepy.sh Saved/scratch/charmake_part_switch.py
# 期望：8 发型 + 8 脸逐档切换，每次都只有一个 hair/face 可见，头/脸贴合，
#       FRAMING: PASS（top/feet 在 [0,1]，coverage 0.50-0.75）
```

## 覆盖范围与盲区

- 覆盖：部件共享中心、独立组件对齐、发型/脸可见性切换、固定机位取景。
- 盲区：兼容骨架需要**保存**（spike 只在内存里加过）；创建界面自己的 clip 选型（`SK_Manstand_default`
  vs 每部件 `_Anim`）未定；服装/鞋/武器随身高体型的缩放未接；女性一套未做。

## 止损

同一部件两轮仍错位/脱头就停，保留该部件的 bounds、导出参数与截图，写卡点报告；不得用改取景或
单独位移补丁掩盖共同中心问题。

## 交接

- 完成后：更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、修改文件、8 发型/8 脸 PASS/FAIL、偏差与风险（≤15 行）。
