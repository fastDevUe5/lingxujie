# 任务卡：LXJ-529（character · 97.map 19 个放置对象导入与摆放：4 glTF + 6 纹理/MIC + `L_CharSelect` 19 actors）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`8ca89af`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

选角场景 97 的第四小步：把 LXJ-528 的 4 个静态 glTF + 6 张纹理 + 19 条 placement 真正导入并摆进 `L_CharSelect`（可复用 LXJ-527 的 `build_select_scene97.py` 场景重建）。

- 扩展 `Tools/build_select_scene97.py`（官方 commandlet；同一次重建 `L_CharSelect`：18 arch + 4 灯 + camera + 19 objects = 42 actors；`empty_level()` 清空后全量重造）：
  - 读 `Assets/Map/scene97/97_objects_layout.json`（模型/材质/纹理/19 placements）；4 个 glTF 从 `Assets/Moxiang/ue_import/select_scene97/<stem>.gltf` 用官方 Interchange（`AssetImportTask` + `InterchangeGenericAssetsPipeline`，无材质、无 Nanite、无碰撞、固定名，照 `build_creation_scene.make_gltf_override/import_prop_mesh`）导入：
    - `SM_LZ_97_OBJ_FIRE`、`SM_LZ_97_OBJ_STAR_001`、`SM_LZ_97_OBJ_WOOD_LAMP01`、`SM_LZ_97_OBJ_97_TITAN_MANG`；
  - 6 张纹理（layout `textures[]`，`texture_png` 实际项目 PNG，大小写不敏感）：`T_LZ_97_OBJ_<TEXTURE_STEM.upper()>`（强制 sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD，`bm.import_texture` + `ensure_color_texture`）；
  - 6 个 MIC：`M_LZ_97_OBJ_<TEXTURE_STEM.upper()>`（`bm.make_texture_instance`；`masked` 用 `M_Moxiang_Building_Masked`（`titana_v3_c` layout masked True），其余 `M_Moxiang_Building`）；将导入 StaticMesh 的材质槽按槽名（大小写不敏感）/顺序绑定到对应 MIC 并保存（槽名若被 Interchange 改成别的，按 `models[stem]["materials"]` 唯一顺序兜底并在日志打印实际槽名）；
  - 19 个 actor：按 `placements[]` 的 `proposed` 值 `ue_location/ue_yaw_deg/ue_scale` 在 `L_CharSelect` spawn `StaticMeshActor`（label `MX_LZ_97_OBJ_<MODEL>_L<line>`，例如 `MX_LZ_97_OBJ_FIRE_L14`/`MX_LZ_97_OBJ_STAR_001_L22`/`MX_LZ_97_OBJ_97_TITAN_MANG_L13`/`MX_LZ_97_OBJ_WOOD_LAMP01_L31`；`component.cast_shadow = not bool(flags&0x2)` 按 `proposed.cast_shadow`）；material 默认槽来自绑定后的 mesh 资产；
  - 日志/摘要：`SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)`。
- 扩展 `Tools/select_scene97_check.py`：在原有 18 arch/4 灯/camera/mode/23→**42 actors** 基础上，新增：
  - 4 个 `SM_LZ_97_OBJ_*` 网格存在、槽材质绑定为 `M_LZ_97_OBJ_*`；6 个 `T_LZ_97_OBJ_*` 存在且 sRGB、6 个 MIC BaseTex 正确；
  - 19 个 actor 按 label 齐全、class StaticMeshActor、mesh 对应模型、`actor.get_actor_location()/rotation/scale` 与 `placements[].proposed` 一致（容差 0.01/0.1）；cast_shadow 一致；
  - 输出 `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42`。
- 用浮窗 PIE 截图核对 19 对象是否可见、尺寸/朝向是否合理；如 proposed 变换（尤其 fire 负 scale / yaw）导致明显错误，按实测修正 `build_select_scene97.py` 的摆放映射并在 `97_objects_layout.json` 或 builder 常量/文档记录修正理由（不假称原值正确）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 570 节（LXJ-528）、`Assets/Map/scene97/97_objects_layout.json`、`Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`。
- `Tools/build_creation_scene.py`（`make_gltf_override/import_prop_mesh/bind_prop_slots/build_daylight`）、`Tools/build_creation_weapons.py`（`import_mesh` Interchange 模式）、`Tools/charmake_panel_check.py` / `Tools/select_panel_check.py`、`Tools/set_scene_views.py`。

## 允许修改

- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`（必要时 `Tools/build_select_scene97.sh` 注释）。
- `Content/` 生成资产（不入库）：`/Game/Moxiang/SM_LZ_97_OBJ_*`×4、`T_LZ_97_OBJ_*`×6、`M_LZ_97_OBJ_*`×6、`/Game/Maps/L_CharSelect`（42 actors）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§29）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（`L_CharSelect` 行更新）、若修正摆放映射则 `Assets/Map/scene97/97_objects_layout.json` 或 builder 说明（同步 `prepare_select_scene97_objects.py --check` 不能漂移）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons/WORKFLOW-CORE（出现新教训时）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ529_*.png`。

## 禁止

- 不改 C++（`ALXJSelectGameMode`/`ULXJSelectWidget` 不动）；不改 `L_CharMake`/`L_Login`/`LingXuJie`；不改 97 arch 18 组/4 灯/camera 的已有行为（除 actor 总数与检查扩展）。
- 不导出/播放 `.anm` 动画（只摆静态 bind pose；动画另卡）；不改 `Export_mod_gltf`/`prepare_103_props` 等共享导出器（不改已冻结 glTF/布局数据，除非发现必须修正并记录）。
- 不覆盖旧 `/Game/Moxiang/Props/*`、`ArchModel/AR_97`、`Assets/Moxiang/ue_import/objects/wood_lamp01.*`；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/`；不碰研究区（只读）。
- 资产导入（4 glTF + 6 纹理 + 6 MIC + 重建 actor >12）必须官方 commandlet（编辑器关闭）：`py Tools/editor_restart.py --action close --reason "pythonscript commandlet: build L_CharSelect 97 objects (4 glTF + 6 textures + 6 MICs + 19 actors; LXJ-529)"`（reason 不含 compile）→ `bash Tools/build_select_scene97.sh` → `EditorGuard -Action restart` + `SetupLayout.ps1`。

## 执行步骤

1. 扩展 `build_select_scene97.py` 与 `select_scene97_check.py`；`py -m py_compile` 语法检查。
2. 关编辑器（commandlet 理由；当前账本 2 条 ≤3）→ `bash Tools/build_select_scene97.sh`（期望摘要见上）→ `EditorGuard -Action restart` + `SetupLayout.ps1`。
3. 验证：`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`；浮窗 PIE `L_CharSelect`：`select_panel_check.py` PASS、SlateInspector Screenshot `Saved/Screenshots/LXJ529_select_scene97_objects.png`（+ 必要时 `LXJ529_*.png` 角落/对象）；查看截图确认对象可见/尺寸合理；如发现 fire/star 卡片朝向/负 scale/发光/尺寸问题，按实测修正（优先 builder 常量，若改 layout 需同步 `prepare_select_scene97_objects.py --check`）并重摆/重验。
4. 恢复编辑器可见状态（`L_CharSelect` 新场景机位；`Status.ps1` 记录实际值）。
5. 文档 + 教训（有返工才加）+ 门禁 → commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/build_select_scene97.sh
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42
bash Tools/uepy.sh Tools/select_panel_check.py   # 浮窗 PIE L_CharSelect
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：4 个静态 glTF / 6 纹理 / 6 MIC 导入与材质槽绑定；19 个 actor 的 label/mesh/transform/cast_shadow 与 `97_objects_layout.json` 对账；场景检查 PASS；浮窗 PIE 面板检查 + 截图；门禁。
- 盲区：**只摆静态 bind pose**（无 `.anm` 动画/粒子/发光；fire/star 贴图可能实际需要透明/发光材质，本轮按 `material_metadata` 的 masked/opaque 绑定）；proposed UE 变换（负 scale、yaw +180、`rotation_4` 语义）若未逐像素对照仅以 PIE 人工确认；灯光/机位仍是 LXJ-527 推断基线；无原作选角截图对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 571 节；验收：`SELECT_SCENE97_BUILD: PASS (… objects=19/19 obj_textures=6/6 obj_materials=6/6 … actors=42 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`、`SELECT_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`（4 glTF/6 纹理/6 MIC + 19 actors + `M_LZ_97_OBJ_Additive` additive 母材质修正 fire/star 黑块）、`Tools/select_scene97_check.py`；`L_CharSelect` 42 actors；文档/allowlist 1 条。
- 盲区：静态 bind pose 无 `.anm`（fire 单帧无序列帧）；additive 母材质无 SubUV/底边淡出/倍率；wood_lamp01/东侧 fire 画外；无原作截图对照；未打包。
- 完整证据：`Docs/NEXT-SESSION.md` 第 571 节；截图 `Saved/Screenshots/LXJ529_select_scene97_objects.png`。
