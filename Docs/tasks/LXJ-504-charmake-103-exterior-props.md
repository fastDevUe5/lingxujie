# 任务卡：LXJ-504（character · 103 场景细化 I：外景 B 聚落 12 组 + 36 个 login 道具）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`35e21a9`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把固定客户端 103 场景剩下的外景内容装进 `L_CharMake`：① `103_arch.json` 其余 12 组 arch（B 聚落：`103_daco00/103_door00/103_door01/103_house00/103_pillar00/103_pillar01/103_wall00/54_nanju_water00/58_event_wall01/bukkung_01/sky_creation00/store_02`）与 A 聚落 8 组合计 20/20 组上屏；② 固定客户端 `103.map` 的 36 条 `GX_OBJECT` 按客户端变换摆成 36 个 `MX_LZ_103_PROP_*` StaticMeshActor（8 个模型：`login_flower00/01/02/03`、`login_tree00`、`login_light00`、`20_horse_01/02`；模型从 `extracted/Map/*.mod` 转 glTF 导入，材质用 `/Game/Replica/Textures/Map/*` 已有贴图 + `M_Moxiang_Building[_Masked]` MIC）。已有 A 聚落、平地形、`CreationPreview`、面板/双性部件/站姿/缩放全部不回归。验收：`CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 ...)`；`bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`；PIE `charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；外景截图 + 创建视角截图。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 543–544 节。
- `Docs/CREATION-SCENE-RESEARCH.md`、`Docs/MAP-OBJECTS-17.md`（MOD→glTF→UE、slot 绑定、`rotation_4` 是 axis+angle：`actor yaw = client angle + 180`、`flags & 0x2` = EFFECT → `cast_shadow=false`）。
- `Tools/build_creation_scene.py`（A 聚落 builder）、`Tools/build_moxiang_map.py`（`import_obj/make_texture_instance/place`）、`Tools/build_charmake_scene.sh`。
- `Tools/export_mod_gltf.py`（`build_gltf`，MOD 静态导出；`EXPORT_SKIN=False`）、`Tools/export_mod_anim_gltf.py`（`parse_mod` 对尾部越界块有守卫，马 MOD 用得到）。
- `Tools/replica_map_convert.py` 的 `parse_map_text` 只适用于带 `GX_ZONE` 的 17.map；`103.map` 没有 `GX_ZONE`，需在本卡的新工具里用同样的行格式解析 `GX_OBJECT`（13 token，flags 为十六进制字符串）。

## 允许修改

- 新增 `Tools/prepare_103_props.py`（纯 Python，无 unreal）：读 `moxiang-study/extracted/Map/103.map` + 8 个 `.mod`（+ `.1` 之外无需求），产出 `Saved/CharMakeProps/gltf/*.gltf` 与 `Saved/CharMakeProps/plan.json`（模型/材质/36 条 placement）。
- 新增 `Tools/charmake_scene_check.py`（编辑器内读回检查，扩展 LXJ-492 的检查：20 组 arch + 36 个 prop + 位置/朝向/缩放 + preview + terrain + GameMode）。
- `Tools/build_creation_scene.py`：A 聚落扩展为 20 组 arch；新增 prop 材质/glTF 网格导入、槽绑定与 36 个 prop actor 摆放；PASS 条件加 props=36/36；其余（terrain/daylight/preview/stand-in）不变。
- `Tools/export_mod_gltf.py`：仅给 `build_gltf` 加 `bake_base=True` 可选参数（默认行为不变；login 道具传 False，因为 `login_tree00`/`login_light00` 的原点不在最低点，烘焙底点会把它们抬高约 8–9 m）。
- `Tools/build_charmake_scene.sh`：注释更新（A 聚落→103 全 arch + 36 道具），逻辑不变。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`（CREATE-003 状态）、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`、`Saved/Screenshots/LXJ504_*.png`。
- `Content/` 下由构建新建的 `SM_LZ_103_*`/`M_LZ_103_*`/`SM_LZ_103_PROP_*`/`M_LZ_103_PROP_*`（不入库）；不删除、不重建已有资产与共享主材质。

## 禁止

- 不改 `Source/**`、UMG、面板、创建逻辑；不改 A 聚落站位 `(2000,-2750,0)`、相机固定机位；不改地图 17 资产；不改研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置。
- 不进 GUI 编辑器批量导资产（>12 资产）：用官方 `UnrealEditor-Cmd.exe -run=pythonscript`（`Tools/build_charmake_scene.sh`，GUI 必须关闭；关闭走 `py Tools/editor_restart.py --action close --reason ...`）。
- 不按前缀清理资产；不改共享 `M_Moxiang_Building*`；不把未验证的旋转/缩放/道具方向写成已验证；不把地面的 tile 材质与登录条 UI 混进本卡（另卡）。
- 一次只做这一块：地面 tile 材质/登录条 UI/动态动画（ANM）本卡不做，写盲区。

## 执行步骤

1. 写 `Tools/prepare_103_props.py`：解析 `103.map` 的 `GX_OBJECT`（36 行：`source_name id scale_3 translation_3 rotation_4 flags`，flags 十六进制）；解析 8 个 MOD 的材质表（`export_mod_gltf.parse_materials`）与几何（静态 7 个用 `export_mod_gltf.parse`；`20_horse_01/02` 尾部越界用 `export_mod_anim_gltf.parse_mod` 适配 groups）；用 `export_mod_gltf.build_gltf(..., bake_base=False)` 写 8 个 glTF（材质按贴图去重：`flower00.TGA`→`flower00`、`103_tree00/01.TIF`、`103_daco00.TIF`、`b_horse01/02.tga`、`20_camel_01 add.tga`）；plan：
   - 每模型 `mesh_asset=/Game/Moxiang/SM_LZ_103_PROP_<STEM>`、`gltf=Saved/CharMakeProps/gltf/<stem>.gltf`、materials（slot 名按 Interchange 清洗规则 `sanitize_interchange_name`）、tris/verts、bounds；
   - 每材质 `/Game/Moxiang/M_LZ_103_PROP_<TEX>`，parent=`/Game/Moxiang/M_Moxiang_Building` 或 `_Masked`（`opacity` 非空 → masked；`.tif` 道具即 masked），texture=`/Game/Replica/Textures/Map/<stem>__<ext>`；
   - 36 条 placement：`label=MX_LZ_103_PROP_<STEM>_<源行号>`、`location=(x, -z, y)`、`yaw=(degrees(angle)+180)%360`、`scale=(sx, sz, sy)`（UE 本地 y=client z、z=client y）、`cast_shadow = not (flags & 0x2)`；`flags & 0x4`（APPLY_HFIELD）在 103 全平 HFL=0 下与 y 相同，记录字段不改变 z；`zx` 注意行 36 flags=0 的 flower03 保留投影。
2. 纯 Python 自检：`py Tools/prepare_103_props.py` 打印 8 模型 tris/verts/材质与 36 条 placement 摘要，`--verify` 重算哈希一致。
3. 扩展 `Tools/build_creation_scene.py`：`ARCH_CLUSTER` 20 组 + `build_props()`（材质 MIC 复用/新建 → Interchange glTF 导入 StaticMesh（`import_materials=False`、`build_nanite=False`、`collision=False`）→ 按槽名绑定 MIC → 摆 36 个 actor，标签/位置/旋转/缩放/cast_shadow）；PASS：`arch=20/20 props=36/36`。
4. 新增 `Tools/charmake_scene_check.py`：20 组 arch 标签、36 prop 标签与位置误差 ≤1 cm、yaw/scale 误差 ≤0.1、preview/terrain/GameMode；`CHARMAKE_SCENE: PASS failures=0`。
5. 关 GUI 编辑器（`py Tools/editor_restart.py --status` 看限额；`--action close --reason "commandlet: build L_CharMake 103 exterior + 36 login props (>12 assets)"`）→ `bash Tools/build_charmake_scene.sh`（期望 `CHARMAKE_SCENE_BUILD: PASS`）；再跑一次确认幂等（期望同 PASS、不重复新建资产）。
6. 重开编辑器（`Tools/EditorGuard.ps1 -Action restart` + `Tools/SetupLayout.ps1`）→ 加载 `L_CharMake` → `bash Tools/uepy.sh Tools/charmake_scene_check.py` → PASS。
7. 外景截图：MCP `EditorAppToolset.CaptureViewport` 的 `captureTransform`（B 聚落机位，如 UE (21400, -1800, 1600) 看向 (18950, -4800, 700)，可调一次）→ `Saved/Screenshots/LXJ504_exterior.png`；创建视角：浮窗 PIE 截图 `LXJ504_charmake_scene.png` 与 `charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；停 PIE、`windows: none`。
8. 文档同步；`log_scan`/`preflight`/`audit_tooling`/`audit_data.py`；结果写 `Docs/NEXT-SESSION.md` 新节 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_103_props.py
# 期望：8 models，materials 6（flower00/103_tree00/103_tree01/103_daco00/b_horse01/b_horse02/20_camel_01_add 去重后按实际），
#       placements 36（login_flower03 ×25、login_flower01 ×4、login_flower00 ×2、tree/light/flower02/horse ×1）；
#       wrote Saved/CharMakeProps/plan.json
py Tools/prepare_103_props.py --verify
# 期望：PROPS_PLAN: PASS（哈希/计数/36 条坐标与 103.map 一致）
bash Tools/build_charmake_scene.sh
# 期望：CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 terrain=True preview=True)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（arch=20 props=36 preview=ok mode=LXJCharMakeGameMode）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：103 20 组 arch 全部进关卡（贴图/MIC 复用）/新建；8 个 login 道具模型 MOD→glTF→StaticMesh 与 6 个材质贴图绑定；36 条 placement 的位置/朝向/缩放/cast_shadow；构建 commandlet 幂等；编辑器读回检查；PIE 面板回归；外景+创建视角截图；日志/数据/工具门禁。
- 盲区（不得声称）：道具不含 ANM 动画（`login_flower00/tree00/light00/horse` 在客户端有 `.anm` 动画，本卡静态摆放）；`login_flower02/03` 粒子/贴花类小物件仅按静态网格摆放；地面仍是 103 平地形+单色材质（tile 地面另卡）；登录条 UI 未做（另卡）；`54_nanju_water00` 无贴图用材质兜底（原有）；`rotation` 约定沿用 LXJ-478 实测的 `+180°`（MOD X 镜像补偿）与轴映射 `location=(x,-z,y)`；只测 B 聚落一个外景机位；不改 A 聚落/相机/面板。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖；commandlet 失败保留日志与已建资产清单，不删已有资产、不重试超过两次。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（确认 `matches FIXED_PAYLOAD_17`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 545 节；验收：PASS（`CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 terrain=True preview=True problems=0)`、`CHARMAKE_SCENE: PASS failures=0`、PIE `CHARMAKE_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ504_exterior*.png`、`LXJ504_charmake_scene.png`）。
- 偏差与风险：B 外景 12 组额外暴露旧资产并修正（旧 `SM_LZ_STORE_02`/`SM_LZ_54_NANJU_WATER00` 改用新 `SM_LZ_103_*`；旧研究区 TIF 贴图 `103_daco00/01`、`sky_creation00` 换新 `T_LZ_103_*` 并强制颜色贴图设置）；`rotation_rule=+180`、非均匀缩放轴映射 `(sx,sz,sy)`、flags 0x2/0x4 规则按 LXJ-478/地图 17 实测执行；道具不含 ANM 动画，地面 tile 与登录条另卡，`54_nanju_water00` 仍用旧贴图。
- 完整证据：`Docs/NEXT-SESSION.md` 第 545 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 6 节 / `Saved/CharMakeProps/plan.json`
