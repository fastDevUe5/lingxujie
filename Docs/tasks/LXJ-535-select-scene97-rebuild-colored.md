# 任务卡：LXJ-535（character · `L_CharSelect` 重建：带 `COLOR_0` 的 18 arch glTF + 烘焙光母材质 + 披风新 yaw + 机位）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`c570643`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 LXJ-534 的数据落到 `L_CharSelect`（97 选角场景），修掉 owner 指出的画面问题：

- `Tools/build_select_scene97.py`：
  - `build_arch` 改读 `Assets/Map/scene97/97_arch_colors.json`（18 组）：贴图仍 `Assets/Moxiang/textures_png/<texture>.png` → `T_LZ_97_ARCH_<SLUG>`（复用现有）；网格改从 `Assets/Moxiang/ue_import/select_scene97_arch/<slug>.gltf` 经官方 Interchange（`AssetImportTask` + `InterchangeGenericAssetsPipeline`，无材质/不重算法线/无 Nanite/无碰撞/源名，同 `import_object_mesh`）导入 `SM_LZ_97_ARCH_<SLUG>`（先删旧的 18 个 OBJ 网格资产；glTF 导入保留全部 11059 三角形，修旧 OBJ 导入丢面）。
  - 新母材质 `M_LZ_97_ARCH_Baked`（`ensure_baked_arch_material`）：Unlit（`MSM_UNLIT`）、Opaque、TwoSided；`Emissive = BaseTex.RGB × VertexColor.RGB × Gain`，`TextureSampleParameter2D` 参数名 `BaseTex`，`ScalarParameter Gain` 默认 `2.0`（VCL 按线性光强乘，推断参数，见盲区）。18 个 `M_LZ_97_ARCH_<SLUG>` MIC 用 `bm.make_texture_instance(..., master_baked, texture)` 重建（父材质改为 `M_LZ_97_ARCH_Baked`，BaseTex 不变）。
  - 18 个 `MX_LZ_97_ARCH_<SLUG>` actor 同 label/类别；`bm.place(mesh, mic, label, quiet=True)`；并把 mesh 默认槽 `set_material(0, mic)` + 保存。
  - 机位改为构图机位（候选截图 `Saved/scratch/lxj534/candA.png` 已见完整圆形地板/正面 Titan/西墙/天窗）：`CAMERA_LOCATION=(14800,-9700,700)`、`CAMERA_TARGET=(10500,-12800,750)`（纯数据推断，无客户端相机字段）；`SelectScene97Camera` 仍 `auto_activate_for_player=PLAYER0`。
  - 4 灯保持 `Sun`/`SkyLight`/`SkyAtmosphere`/`HeightFog` 名称/基线值；只允许为观感微调强度/雾（每次记录推断值）。9 个静态对象 + 10 个动画对象放置不变（yaw 由更新后的 layout 提供：Titan 披风 line 13 = 124.4231，star line 30 = 290.0078）。构建摘要行格式不变。
- `Tools/select_scene97_check.py` 扩展：读 `97_arch_colors.json`（18 组、与 `97_arch.json` 的 slug/texture/vertices/triangles 一致）；母材质 `M_LZ_97_ARCH_Baked` 属性/表达式读回（`MSM_UNLIT`、`two_sided`、含 `BaseTex`/`VertexColor`/`Gain` 默认 2.0）；每个 arch MIC 父材质 = `M_LZ_97_ARCH_Baked`、BaseTex 正确；每个 arch mesh 三角数读回 == manifest triangles（合计 11059；`mesh.get_num_triangles(0)`），bounds 非空；42 actors/对象/相机/灯检查保留；摘要行格式不变。
- 重建流程（>12 资产：18 网格 + 18 MIC + 2 动画模型约 10 = 46）：
  1. `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: rebuild L_CharSelect with coloured arch glTF and corrected yaw (LXJ-535)"`（如遇「保存内容」模态框按既往做法置顶点「不保存」，不保存内存脏项）。
  2. 编辑器关闭时删除：`Content/Moxiang/SM_LZ_97_ARCH_*.uasset`（18）、`Content/Moxiang/M_LZ_97_ARCH_*.uasset`（18，旧母材质 MIC；新 `M_LZ_97_ARCH_Baked` 尚不存在）、`Content/Moxiang/Skeletal/SelectScene97/`（旧 2 动画模型 10 资产，因 `97_titan_mang_anim.gltf` IBM float 更新 `f5c2026b…`）→ 记录删除文件数。
  3. `bash Tools/build_select_scene97.sh` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 … objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`；查 `Saved/Logs/select_scene97.log` 无未解释 Error/Warning；确认 18 arch 导入日志与 anim 2 模型导入日志。
  4. `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart` + `Tools/SetupLayout.ps1`。
- 验证（重启后）：
  - `bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`。
  - 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）：`bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py` 两次（隔约 1.2 s）→ `SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`；`bash Tools/uepy.sh Tools/select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；截 PIE 窗口图（不猜旧 ref：先 Snapshot 新 PIE 窗）→ `Saved/Screenshots/LXJ535_select_scene97_pie.png`；另用编辑器 `CaptureViewport`（`captureTransform` 仅该次生效）抓场景机位/备用机位图 `Saved/Screenshots/LXJ535_select_scene97_view.png`（目视：烘焙光火池/星点/青色环/披风在 Titan 背后/洞顶圆窗/圆地板；如 Gain 或雾明显不对，可在编辑器内调母材质 `Gain` 默认值/灯参数后重跑 `bash Tools/uepy.sh Tools/build_select_scene97.py` 摆放-only，但最终数值必须回写 builder 并让 check 读回一致，最多两轮，第二轮仍不对则停写卡点报告）。`StopPIE`。
  - 恢复 `L_CharSelect` 场景机位（`set_level_viewport_camera_info` 到新相机位）→ `Status.ps1`：level L_CharSelect 42 actors、camera 14800,-9700,700、windows none。
  - `bash Tools/log_scan.sh` → `RESULT: 0`（新增可解释日志才允许 allowlist，记理由；不理解的写未查明）；`py Tools/preflight.py` → `PREFLIGHT: ready`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md` §35、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（`L_CharSelect` 行）、本卡结果、`NEXT-SESSION`、lesson（有返工/新发现时）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 576 节（LXJ-534）。
- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Assets/Map/scene97/97_arch_colors.json`、`Assets/Map/scene97/97_objects_layout.json`、`Assets/Map/scene97/97_anim_layout.json`。
- `Tools/build_moxiang_map.py`（`place`/`make_texture_instance`/`import_texture`）、`Tools/build_creation_scene.py`（Interchange glTF/Baked 类似做法可参考）。
- `Tools/editor_restart.py --status`；`Saved/scratch/{list_windows.py,raise_dialog.py,dialog_rect.py,crop_abs.ps1}`（保存内容对话框）。

## 允许修改

- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`。
- `Content/` 生成资产（不入库）：删除并重导 18 `SM_LZ_97_ARCH_*` + 18 `M_LZ_97_ARCH_*` + 新 `M_LZ_97_ARCH_Baked` + `/Game/Moxiang/Skeletal/SelectScene97` 2 模型 10 资产；`T_LZ_97_ARCH_*` 贴图复用；`Content/Maps/L_CharSelect.umap` 重建（42 actors）。
- 新增 scratch 探针脚本（`Saved/scratch/lxj535_*`）、`Saved/Screenshots/LXJ535_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§35）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lesson/WORKFLOW-CORE（需要时）。

## 禁止

- 不改 C++；不改 42 actor 数量/对象 label/9 静态对象位置/材质/`M_LZ_97_OBJ_FireCard`/对象 MIC 母材质/动画资产路径/骨骼槽绑定；不改 `97_arch_colors.json`/`prepare_select_scene97_arch.py`/`97_objects_layout.json`/`97_anim_layout.json`/`select_scene97_arch/*.gltf`（只读）；不改旧 `97_arch_*.obj`/`97_arch.json`/18 张 PNG；不删旧静态 `SM_LZ_97_OBJ_*`/Interchange 占位 `Materials/`；不改 `M_Moxiang_Building*`/`M_LZ_97_OBJ_Additive`/`M_LZ_97_OBJ_FireCard`。
- 编辑器的关闭/重启只走 sanctioned 入口（`editor_restart.py --action close --reason ...`，随后 `EditorGuard.ps1 -Action restart` + `SetupLayout.ps1`）；不直接 taskkill/Stop-Process；不在 GUI 编辑器批量导入/保存 >12 资产（走官方 commandlet）。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置（只跑 `SetupLayout.ps1`）；不碰研究区写操作；不提交 `Content/`；同一问题两轮没新证据就停并写卡点报告。

## 执行步骤

1. 改 `build_select_scene97.py`（`ensure_baked_arch_material`/`import_arch_mesh`/`build_arch`/相机常量）与 `select_scene97_check.py`；`py -m py_compile`。
2. sanctioned close → 删旧 18 SM + 18 MIC + `Skeletal/SelectScene97`（记录数）→ `bash Tools/build_select_scene97.sh` → `EditorGuard -Action restart` + `SetupLayout.ps1`。
3. 验证：`select_scene97_check.py` PASS；浮窗 PIE：`lxj532_pie_anim_check.py` 两次、`select_panel_check.py`、PIE 窗截图 + `CaptureViewport` 场景图；目视检查（必要时至多两轮参数修正，回写 builder）；`StopPIE`；恢复场景机位；`Status.ps1`；`log_scan`/`preflight`。
4. 文档 + 门禁（`audit_tooling`/`audit_data`/`harvest_skill`/`retro check`）→ commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/build_select_scene97.sh
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 浮窗 PIE 第 1 次
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 隔 ~1.2 s 第 2 次
# 期望（第 2 次）：SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：18 arch 网格经官方 Interchange glTF 导入（三角数读回 = 11059/组，顶点色参与 unlit 材质）；新母材质属性/表达式与 18 MIC 父材质/BaseTex 读回；42 actor/机位/灯光/对象/动画回归；浮窗 PIE 动画与面板；PIE 窗截图 + CaptureViewport 场景截图目视；门禁。
- 盲区：**无原作选角背景截图可逐像素对照**（机位/灯光/Gain 为数据推断与目视拟合）；VCL 组合公式未从渲染器代码证明；`star_L30` yaw 方向不可几何验证；UE 顶点色经 Interchange 的 8-bit 存储量化未逐顶点读回（以材质表达式存在 + 渲染火池/暗部目视佐证，如需可加顶点色读回探针）；`97_titan_mang` 动画首帧/循环闭合属原数据；未改 C++；未打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj535/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 577 节；验收：`SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`、`SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42`、`SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`、`SELECT_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`（18 arch 改官方 Interchange glTF 导入、`M_LZ_97_ARCH_Baked` 母材质 `BaseTex×VertexColor×Gain 1.0`、18 MIC 换父、机位 `(14100,-9600,620)→(10400,-12800,800)`、复用已存在资产并同步 Gain）、`Tools/select_scene97_check.py`（manifest/源 glTF sha256、母材质表达式、网格三角数==manifest 11059、`has_vertex_colors`、MIC 父材质、相机常量断言）；`Content/` 重导 46 资产（不入库）：删 18 SM+18 MIC+SelectScene97 10 文件 → commandlet 重建 `L_CharSelect` 42 actors + `M_LZ_97_ARCH_Baked`。
- 关键实测：`Saved/Logs/select_scene97.log` 18/18 arch 三角数全等（l181 3051/3051、wall_1 1052/1052 等）0 Error/Warning；独立探针 `probe_meshcounts.py` 18/18 相等；Gain 2.0 过曝→1.0（视口对比 `Saved/scratch/lxj534/lxj535_view_a.png`/`lxj535_view_g1.png`）；截图 `Saved/Screenshots/LXJ535_select_scene97_view.png`（1,182,574 B）/ `LXJ535_select_scene97_pie.png`（1,542,684 B）：内盘暗绿 vs 外圈浅褐证明 VCL 生效、Titan 披风在背后。
- 偏差与风险：无原作截图逐像素对照；VCL 组合公式/Gain/机位/4 灯为推断；`star_L30` yaw 方向未证；fire 卡片在机位下很小/融入神龛亮区（后续视觉细化）；未改 C++/未打包。
