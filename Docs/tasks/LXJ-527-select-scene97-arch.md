# 任务卡：LXJ-527（character · 选角场景 97 静态建筑：18 组 `97_arch` 导入/材质/`L_CharSelect` 场景/灯光/机位基线）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`5563a5e`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

选角场景 97 的第二小步：用 LXJ-526 落盘的数据把 `L_CharSelect` 从"空图 + 日光"建成 97 静态建筑场景（**不含** 97.map 的 19 个放置对象 star/fire/titan/wood_lamp，另立下一卡）：

- 新增 `Tools/build_select_scene97.py`（官方 `/Game/Maps/L_CharSelect` commandlet 构建器，模式照 `Tools/build_creation_scene.py` + `Tools/build_moxiang_map.py` helper）：
  - `ensure_level()` 载入 `/Game/Maps/L_CharSelect`；`empty_level()` 清空 actor；`ensure_game_mode()` 设 `/Script/LingXuJie.LXJSelectGameMode`。
  - **18 组 arch**（读 `Assets/Moxiang/ue_import/97_arch.json`；18 个 `97_arch_<slug>.obj` 为世界坐标、OBJ 经 `bm.import_obj` 导入后 UE 自动 Y 翻转 → UE (x,-clientZ,height)）：
    - 贴图：`Assets/Moxiang/textures_png/<texture>.png` → `/Game/Moxiang/T_LZ_97_ARCH_<SLUG>`（`bm.import_texture` + 强制 sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD，同 103 `ensure_color_texture`）；
    - 网格：`/Game/Moxiang/SM_LZ_97_ARCH_<SLUG>`（`bm.import_obj`，单一材质槽）；
    - 材质：`/Game/Moxiang/M_LZ_97_ARCH_<SLUG>`（`bm.make_texture_instance` 用现有 `M_Moxiang_Building` 主材质 + BaseTex；`97_arch.json` 18 组 `masked` 全 False → opaque）；
    - actor：`bm.place(mesh, mic, "MX_LZ_97_ARCH_<SLUG>")` 一个 StaticMeshActor/组，共 18 个（原点、碰撞/Nanite 关闭逻辑沿用 bm.place）。
  - **灯光基线（推断）**：客户端 97.map `GX_LIGHT=0`、无 HFL；沿用项目 daylight 4 actor（`Sun` / `SkyLight` / `SkyAtmosphere` / `HeightFog`，数值同 `build_creation_scene.build_daylight`）让场景可见；不声称与原作灯光一致。
  - **机位（推断）**：spawn `CameraActor` 标签 `SelectScene97Camera`、`auto_activate_for_player = PLAYER0`（PIE 视角用），路径点取 97 几何内景（throne ~ (7245,-12000,360..2822)、Titan ~ (10308,-12841,68)）；同时 `set_level_viewport_camera_info` 设编辑器视口同机位并保存。卡内可按 PIE 截图微调一次机位/灯光常量。
  - 保存关卡，日志 `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 actors=23)`（或 FAIL 明细）。
- 新增 `Tools/build_select_scene97.sh`（官方 `UnrealEditor-Cmd.exe -run=pythonscript` commandlet 包装；>12 资产必须关 GUI 编辑器；`source Tools/env.sh`，ASCII-only）。
- 新增 `Tools/select_scene97_check.py`（`bash Tools/uepy.sh` 读回）：`level=/Game/Maps/L_CharSelect`、`mode=LXJSelectGameMode`、18 个 `MX_LZ_97_ARCH_*` StaticMeshActor 齐全且 mesh/material 槽绑定为 `SM_LZ_97_ARCH_*`/`M_LZ_97_ARCH_*`、材质 BaseTex 为 `T_LZ_97_ARCH_*`、总三角 11059（或与 97_arch.json 分组和一致）、bpy 4 灯 + 1 camera（`PLAYER0`）、actor 总数 23、无 `AR_97`/旧 97 actor；输出 `SELECT_SCENE97: PASS failures=0 | …`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 568 节（LXJ-526）、`Docs/MAP-RECONSTRUCTION-SOP.md`（编辑器/截图规则）。
- `Assets/Map/scene97/97_scene_layout.json`、`Assets/Moxiang/ue_import/97_arch.json`。
- `Tools/build_creation_scene.py`（`ensure_level/empty_level/ensure_game_mode/mesh_for/texture_for_slug/material_for/build_daylight/set_camera`）、
  `Tools/build_moxiang_map.py`（`import_obj/import_texture/make_texture_instance/place/make_building_master`）、`Tools/build_charmake_scene.sh`（commandlet 包装）。
- `Tools/charmake_scene_check.py`、`Tools/select_panel_check.py`、`Tools/set_scene_views.py`。
- `Saved/scratch/lxj527_probe97assets.py` / `lxj527_probe97mats.py`（研究草稿）。

## 允许修改

- 新增 `Tools/build_select_scene97.py`、`Tools/build_select_scene97.sh`、`Tools/select_scene97_check.py`。
- 生成的 UE 资产（`Content/` 不入库）：`/Game/Moxiang/T_LZ_97_ARCH_*`×18、`/Game/Moxiang/SM_LZ_97_ARCH_*`×18、`/Game/Moxiang/M_LZ_97_ARCH_*`×18、`/Game/Maps/L_CharSelect`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§27）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（`L_CharSelect` 行背景更新）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`（仅出现新教训时）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ527_*.png`。

## 禁止

- 不改 C++（不加 Camera 组件/不改 `ALXJSelectGameMode`；机位用放置的 `CameraActor` + `AutoActivateForPlayer`）；不改 `L_CharMake`/`L_Login`/`LingXuJie`；不改 `Tools/prepare_select_scene97.py`/`Assets/Map/scene97` 已落盘数据。
- 不放置/导入 97.map 的 19 个对象（9 star / 8 fire / 1 titan / 1 wood_lamp）；不导入 `97_bg.mod`（与 97_arch 重复几何）；不重建/改 103 场景资产或主材质 `M_Moxiang_Building[_Masked]`。
- 不覆盖旧资产 `/Game/Moxiang/ArchModel/AR_97`、`/Game/Moxiang/Props/*`；新资产全部用 `*_LZ_97_ARCH_*` 前缀。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/`；不碰研究区（只读）。
- >12 资产必须官方 commandlet（编辑器关闭）：`py Tools/editor_restart.py --action close --reason "pythonscript commandlet: build L_CharSelect 97 arch (18 textures + 18 meshes + 18 MICs; LXJ-527)"`（reason 不含 compile；等 14:46:42 账本条目 15:46:42 老化后 ≤3 才允许）→ `bash Tools/build_select_scene97.sh` → `powershell ... Tools\EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`。

## 执行步骤

1. 写三个工具；`py -m py_compile Tools/build_select_scene97.py Tools/select_scene97_check.py`、`bash -n Tools/build_select_scene97.sh`。
2. 等 15:46:42 账本老化 → `editor_restart.py --action close`（commandlet 理由）→ `bash Tools/build_select_scene97.sh`（期望 `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 actors=23)`）→ `EditorGuard -Action restart` + `SetupLayout.ps1`。
3. 编辑器内验证：`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | …`；加载 `L_CharSelect` 浮窗 PIE → `select_panel_check.py` PASS（面板仍在、场景替换背景）→ SlateInspector Screenshot `Saved/Screenshots/LXJ527_select_scene97.png`（如机位/灯光不合适，改常量后 `bash Tools/uepy.sh Tools/build_select_scene97.py` 重摆（资产已存在，不新增）并复验截图）；同时用编辑器 `CaptureViewport` 或 PIE 截图确认画面可见不是黑/空。
4. 恢复编辑器到干净可见状态（`L_CharSelect` 机位或按既有约定 `L_CharMake` 创建机位；`Status.ps1` 记录实际值）。
5. 文档 + 教训（出现返工才加）+ 门禁（`log_scan` 0、`preflight` ready、`audit_tooling` clean、`audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/build_select_scene97.sh
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 actors=23)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | … 18 arch actors, 4 lights, camera PLAYER0, actors=23
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0（浮窗 PIE L_CharSelect）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：18 组 97 arch 贴图/网格/MIC 导入与 actor 摆放（名称/槽/BaseTex/三角总 11059）；L_CharSelect 默认 GameMode 保留；4 灯 + 1 camera（PLAYER0）；场景检查；浮窗 PIE 面板检查 + 截图；门禁。
- 盲区：**灯光是项目 daylight 基线推断**（客户端 97.map 无 `GX_LIGHT`、无 HFL，是否内景/天光/火光未证）；**机位为内景推断**（无客户端相机数据/无原作选角背景截图对照）；`97_arch` 贴图色彩/朝向沿用旧 OBJ+PNG 约定（未逐像素对照）；`masked` 全按 97_arch.json False（RGBA 贴图是否需 alpha cutout 未证实）；**97.map 的 19 个对象（9 star/8 fire/1 titan/1 wood_lamp）未放置/未导入**（下一卡）；`97_bg.mod` 未单独导入（与 97_arch 同几何）；未做碰撞/可行走验证/打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 569 节；验收：PASS（`Tools/build_select_scene97.sh` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 mode=True actors=23 saved=True)`（15:47:12）；`Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=23`；浮窗 PIE `SELECT_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ527_select_scene97.png`；`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Tools/build_select_scene97.py/.sh`、`Tools/select_scene97_check.py`；L_CharSelect 18 arch actors + 4 灯 + `SelectScene97Camera`（PLAYER0）；文档 `CREATION-SCENE-RESEARCH` §27、`CREATION-PLAN`、`SCENE-ARCHITECTURE`、lessons L106 + WORKFLOW-CORE。
- 偏差/过程：首跑 `select_scene97_check.py` 38 FAIL 因检查误读 `mesh.static_materials` 资产默认槽（`bm.place` 设的是组件 override）+ 平面地板 z extent=0，改读 `component.get_material(0)` / `max(extents)>0` 后 PASS（L106 enforced measured）；首次截图偏暗 → SkyLight intensity 1.25→2.5、`cast_shadows=False` 后编辑器内重摆（资产缓存命中、无新导入）保存；最终灯光值未再跑 commandlet（commandlet 首跑为 1.25 版本）。
- 盲区：灯光/机位为推断（97.map 无 GX_LIGHT/无 HFL/无相机；无原作截图对照）；19 个 97.map 对象（star/fire/titan/wood_lamp）未放置；贴图色彩/朝向与 masked 未逐像素/逐 alpha 证；未碰撞/打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 569 节 / `Docs/CREATION-SCENE-RESEARCH.md` §27 / `Saved/Screenshots/LXJ527_select_scene97.png`。
