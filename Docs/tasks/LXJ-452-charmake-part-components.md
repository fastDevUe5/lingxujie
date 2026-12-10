# 任务卡：LXJ-452

> owner：`当前会话`；状态：`completed`（块 1–4 完成；块 4 为自动结构/像素验收，未宣称目视审美或原作一致性）；基线提交：`见 git log -1`。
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
- **关键修正 2（块 3 当时结论，块 4 已取代）**：共享 `SK_Manstand_default` 靠“兼容骨架”播到部件骨架会躺倒；
  块 3 因而临时让每个部件播自己的 glTF `_Anim`。现行实现不再让 follower 独立播动画，见块 4。
- **新库**：`/Game/Moxiang/Skeletal/CreationParts`（17 个部件 + 导入来源/回退用的 `_Anim`，共同中心导出）。
- 实测：PIE 日志 `parts spawned - 1 base, 8 hair, 8 face (index 0 visible)`；默认站姿完整
  （`charmake_parts_clips.png`）；`CharMakeHair 2` → hair03（`charmake_parts_hair03.png`）；
  `CharMakeFace 3` → face03（`charmake_parts_face03.png`）。
- 未做：8 发型 + 8 脸的自动门禁（现有 `charmake_framing.py` 还按 hair 包围盒测，需要改成测 base）；
  旧 8 张合并预览未删、保留回退。

## 块 4：8 发型 + 8 脸自动切换门禁（已完成，2026-12-10）

### 官方机制三问

1. **官方机制**：`USkinnedMeshComponent::SetLeaderPoseComponent` 让 follower 复用 leader 的已求值骨骼姿势。
2. **名称/源码**：声明在 `Engine/Source/Runtime/Engine/Classes/Components/SkinnedMeshComponent.h:1884`；
   实现在 `Engine/Source/Runtime/Engine/Private/Components/SkinnedMeshComponent.cpp:3178`，按骨骼名映射在 `:3470–3499`。
   上述为本机 UE 5.8.4 引擎源码证据；本块不凭旧示例或“能跑”推断实现。
3. **与块 3 的差别**：旧做法让 16 个部件各播自己的单帧 `_Anim`；现在只有 base 播放站姿，16 个 follower
   调 `SetLeaderPoseComponent(BasePose, true)` 且不独立播放。跟随的是骨骼姿势，不是逐部件平移/缩放补偿。

### 实现与实测

- `SpawnPart` 接收 leader；base 播放自己的 stand clip，所有 hair/face follower 共用 base 姿势。base 缺失时记录
  `CHARMAKE: base body missing` 并中止 follower 创建。切换仍只改可见性，相机仍以 base 为唯一目标。
- `Saved/scratch/charmake_part_switch.json`：`PASS`，16/16；每例 17 个 tagged actors、恰好一档 hair/face 可见、
  leader 引用有效、公共变换一致；头/骨盆骨骼位置误差均 `0 cm`，follower `playing=0`。
- base 取景覆盖高度 `0.5864568–0.5864824`，水平中心 `0.4347325–0.4348218`，均在任务卡阈值内。
- `Saved/scratch/charmake_pie_capture_all.json`：`PASS`，16 例、`errors=[]`。截图来自 PIE game world 的
  `HighResShot 1`，不是编辑器 `CaptureViewport`；16 张 PNG 非空、16 个 SHA-256 全不同。
- `Saved/scratch/charmake_png_pixel_diff.json`：`PASS`；14 个非基准选项对各自 hair01/face01 基准均有有效像素差异，
  通道差 `>8` 的变化像素为 `1510–9238`。联系表：`Saved/Screenshots/charmake_gate_contact_sheet.png`。
- 唯一结构警告：hair03/index 2 有 112 bones，base 为 95；当前命名骨骼 leader 映射及头/骨盆位置实测通过，
  但额外骨骼的长期兼容仍未证明。**当前模型未做图像目视检查，自动 PASS 不等于审美或原作一致性通过。**

### 可复验命令（前置：编辑器打开 `L_CharMake`，PIE 正常运行）

```powershell
powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Saved\scratch\charmake_pie_capture_all.py
# 等异步回调结束后，期望 MCP 日志：CHARMAKE PIE CAPTURE: PASS cases=16 errors=[]
powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Saved\scratch\charmake_part_switch.py
# 等异步回调结束后，期望 MCP 日志：CHARMAKE PART GATE: PASS (16/16 cases)
```

像素/文件检查用带 Pillow 的工作区 Python，不用引擎自带 Python：

```powershell
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved\scratch\charmake_validate_pngs.py
# 期望：PNG_GATE: count=16 unique=16 nonempty=True
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Saved\scratch\charmake_compare_pngs.py
# 期望：PIXEL_DIFF_GATE PASS cases=14 min_changed=1510 max_changed=9238
```

## 允许修改

- `Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/export_mod_anim_gltf.py`
- `Source/LingXuJie/LXJFrontEndModes.cpp`、`LXJCharMakePawn.*`、`LXJCharMakeController.*`
- `Docs/*`、`Saved/scratch/*`

## 禁止

- 不再给 8 张合并预览加功能（保留作回退，不删资产）。
- 不改原客户端源数据；不擅自关编辑器；不重建关卡。

## 块 1–3 历史验收命令与期望（现行块 4 命令见上节）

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

- 覆盖：17 部件的共同中心、base stand + leader-pose 部件装配、8 发型 + 8 脸逐档可见性/结构/真实 PIE 截图/
  像素差异自动门禁；旧 `Creation` 库与 8 张合并预览仍保留回退。
- 盲区：未做图像目视审美或原作一致性判定；hair03 的 112 bones 与 base 95 bones 的长期兼容未证明；
  `_Anim` 是 glTF 单帧来源，不证明原动画时序；服装/鞋/武器随身高体型缩放、女性一套、整包 cooking 未做。
  全局 `log_scan` 尚含本轮早期调试异常，最终干净结论只限最后 capture→gate→视口还原的 MCP 区间。

## 止损

同一部件两轮仍错位/脱头就停，保留该部件的 bounds、导出参数与截图，写卡点报告；不得用改取景或
单独位移补丁掩盖共同中心问题。

## 交接

- 完成后：更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、修改文件、8 发型/8 脸 PASS/FAIL、偏差与风险（≤15 行）。
