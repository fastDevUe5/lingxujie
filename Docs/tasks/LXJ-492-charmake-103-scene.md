# 任务卡：LXJ-492（character · CREATE-003 第一块：L_CharMake 装 103 A 聚落）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`fac007a`（LXJ-491 卡片补记）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把**固定客户端 103 的 A 聚落（客栈/店铺区，8 组）+ 103 平地形 + 项目天光**装进 `L_CharMake`，并把现有创建预览的站位（`CreationPreview` 的 actor 位置）从 `(0,0,0)` 改到能看见 A 聚落墙面的院落位置：卡片原计划 `(2650,-1800,0)`，实测那里看向天空/暗墙，最终用 **(2000,-2750,0)**（wall01 前，见结果偏差）。`L_CharMake` 的 GameMode 仍是 `ALXJCharMakeGameMode`，面板/两套部件/站姿/缩放运行时逻辑不改。验收：PIE 里角色出现在 103 场景中、面板仍可用、面板检查仍 PASS，并留一张场景+角色的截图。

## 官方机制三问

1. **官方机制**：场景装配走既有官方 StaticMesh/材质/关卡路径：`UAssetImportTask` 导入 103 OBJ 与贴图，`UStaticMeshComponent` 放置建筑，`UDirectionalLight/SkyLight/SkyAtmosphere/ExponentialHeightFog` 光照，`LevelEditorSubsystem` 读写关卡；预览站位仍是项目已有的 `CreationPreview` 标签 actor（`ALXJCharMakeGameMode::SpawnPreviewCharacter` 用它读位置）。**不改 UMG、不新增动画/姿态系统、不重开架构**。
2. **官方名字**：`UAssetImportTask`、`UStaticMesh`、`UMaterialInstanceConstant`、`ULevelEditorSubsystem`、`ADirectionalLight`、`ASkyLight`、`ASkyAtmosphere`、`AExponentialHeightFog`、`USkeletalMeshActor`；已有 103 素材来自 `Assets/Moxiang/ue_import/103_arch_*.obj`、`103_arch.json`、`Assets/Moxiang/ue_import/textures`。
3. **与官方差**：当前 `L_CharMake` 是 `build_frontend_maps.py` 建的裸地图（天空+灯光+预览 stand-in），`build_creation_scene.py` 还是旧的 `/Game/Maps/LXJCharMake`、20 组、旧角色单网格版本，且贴图查找指向已删除的旧研究区 `resources/` 目录；`M_LZ_103_*`/`SM_LZ_103_*` 资产当前不存在。本轮把旧建造器改成 L_CharMake 的 A 聚落建造器，复用已有 `M_Moxiang_Building*` 主材质和已导入的 103 贴图，避免重建共享主材质。

## 先读

- `Docs/CREATION-PLAN.md` 的 CREATE-003、`Docs/CREATION-SCENE-RESEARCH.md`（A 聚落 8 组、坐标换算 `engine=(obj.x,-obj.y,obj.z)`、角色/相机建议）、`Docs/SCENE-ARCHITECTURE.md`（L_CharMake = 客栈大堂、只放 A 聚落 8 组）、`Docs/MAP-RECONSTRUCTION-SOP.md`。
- `Tools/build_creation_scene.py`（旧版 103 建造器）、`Tools/build_moxiang_map.py` 的 `import_obj/import_texture/make_building_master/make_texture_instance/place/load_city_manifest/ground_height`、`Tools/build_frontend_maps.py`（当前 L_CharMake 的 daylight/预览 stand-in）。
- 素材：`Assets/Moxiang/ue_import/103_arch.json`（20 组；A 聚落 slug：`103_daco01, 103_floor00, 103_floor01, 103_light00, 103_pillar02, 103_wall01, 103_wall02, wall_inn_04`）、`103_arch_*.obj`、`103_terrain.obj`；`Assets/Moxiang/ue_import/textures` 与 `Assets/Moxiang/textures_png`（8 组贴图基本已有，`wall_inn_04.png` 在 ue_import/textures）；现有 `/Game/Moxiang/103_*` Texture2D、`/Game/Moxiang/M_Moxiang_Building*` 主材质。
- `Saved/scratch/probe_103_terrain.py`（实测 103 地形 51200×51200、全平 z=0）；`Saved/scratch/probe_103_assets.py`（当前 103 资产现状）。

## 允许修改

- `Tools/build_creation_scene.py`：目标改 `/Game/Maps/L_CharMake`；只放 A 聚落 8 组 + 103 地形；贴图/主材质优先复用现有 `/Game/Moxiang` 资产（不重建共享 `M_Moxiang_Building*`）；新增/改为 `build_preview_standin()`（带 `CreationPreview` 标签的 stand-in 放在 A 聚落院落，最终为 `(2000,-2750, z)`，用现有 SK_Man 仅作编辑器可见；不再 spawn 旧单网格角色）；daylight 去重；保存/日志；保留旧 `--map` 仅作 103 参数。
- 新增 `Tools/build_charmake_scene.sh`：检查 GUI 编辑器已关后，用官方 `UnrealEditor-Cmd.exe -run=pythonscript -script=Tools/build_creation_scene.py` 跑场景构建，日志落 `Saved/Logs/charmake_scene.log`，打印 PASS/FAIL（>12 资产必须关 GUI）。
- `Tools/build_frontend_maps.py`：仅改注释/`L_CharMake` 说明，说明场景内容由 `build_creation_scene.py` 建；不改其他地图构建逻辑。
- 本卡、`Docs/CREATION-PLAN.md`（CREATE-003 状态）、`Docs/CREATION-SCENE-RESEARCH.md`（如果结果有坐标/机位修正）、`Docs/SCENE-ARCHITECTURE.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/` 验证脚本/日志/截图、`Saved/Screenshots/LXJ492_*.png`。
- `Content/` 下由本构建产生的 `SM_LZ_103_*`、`M_LZ_103_*`、`M_LZ_103_Ground`、导出的 103 贴图/主材质若缺失才新建（不入库）；**不删除**现有资产、不重建已存在的 `M_Moxiang_Building*`。
- `Assets/Map/log_allowlist.json`：把已知 `GetCurrentLevel` 工具竞态条目的 count 从 1 提到 2（本轮 PIE 起停验证触发一次），并为新地形材质 `M_LZ_103_Ground` 的 Nanite usage MapCheck 警告加一条带原因/日期/count=1 的条目（已把材质 `used_with_nanite=True` 保存）；不改其他条目。

## 禁止

- 不改 `Source/**`（场景不改 C++；面板/预览逻辑留原样）、不改 UMG、不改玩家角色/地图 17、不改其他前端口（L_Login/L_CharSelect）的场景、不改 UI 字体/流程；不改 `run_tests` 或门禁阈值。
- 不重新启用创建相机的竖直旋转/滚轮缩放（owner 2026-12-01 已定固定机位；本卡不改相机/输入代码）；不替换现有预览站位的运行时逻辑，只改 stand-in 位置。
- 不在 GUI 编辑器里批量导入 >12 资产：103 的 8 个 arch + 地形 + 材质 >12，必须用官方 commandlet 且关闭 GUI；先 `py Tools/editor_restart.py --status` 看 1 小时限额；不要用 `taskkill`/`Stop-Process`。
- 不按前缀 `SM_LZ_*`/`M_LZ_*` 清理资产（曾误删兰州资产）；不重建共享 `M_Moxiang_Building*`；不改 `MAP` 以外的地图；失败先还原到上一个可用状态并记录。
- 每步结束恢复 `L_ReplicaMap17` 默认机位；不跑 `RunGame.ps1`；不读旧研究区 `resources/` 路径（已删）当素材来源。

## 执行步骤

1. 用现有 `Assets/Moxiang/ue_import` 的 A 聚落 OBJ/贴图和 `103_terrain.obj`，改 `build_creation_scene.py`：只放 A 聚落 8 组 + 地形；贴图按 `/Game/Moxiang/{slug}` 现有资产优先、缺失再从 `Assets/Moxiang/ue_import/textures`/`textures_png` 导入；主材质 `M_Moxiang_Building`/`_Masked` 已存在则直接加载；材料实例 `M_LZ_103_*` 不存在才创建；日志记录每个组的 mesh/material/贴图来源与放置结果。
2. 改 stand-in：`CreationPreview` 标签的 actor 放到 A 聚落院落（初测 `(2650,-1800)`，最终 `(2000,-2750, 0)`；地形全平 z=0），用现有 SK_Man、scale 1.743 仅作编辑器可见；不再放旧单网格角色；地图 GameMode 仍是 `ALXJCharMakeGameMode`；daylight 去重后保存。
3. 关 GUI 编辑器，跑 `bash Tools/build_charmake_scene.sh`（官方 commandlet；先看 restart 限额）；日志期望 `CHARMAKE_SCENE_BUILD: PASS`（或 builder 的 `saved /Game/Maps/L_CharMake` / `arch: 8 of 8` 明确标记）。重开编辑器/布局。
4. 重开后打开 `L_CharMake` 检查：`Saved/scratch/check_charmake_scene.py` → `CHARMAKE_SCENE: PASS`（8 组 actor、terrain、preview 位置、GameMode、无旧 MX_CHARACTER）；PIE 截图（`LXJ492_scene.png`，含面板/角色/103 建筑）；跑 `charmake_panel_check.py` 期望 `CHARMAKE_PANEL: PASS failures=0`（场景改动不破坏预览/面板）。
5. 若场景/机位不理想，记下证据和下一步（本轮不追加大改）；停 PIE、恢复 `L_ReplicaMap17` 默认机位、跑门禁、改文档、提交、handoff。

## 验收命令与期望

```bash
py Tools/editor_restart.py --status
# 期望：显示当前 1 小时重启计数；<3 才可 close

py Tools/editor_restart.py --action close --reason "commandlet: build L_CharMake 103 A-cluster creation scene (>12 assets)"
bash Tools/build_charmake_scene.sh
# 期望：CHARMAKE_SCENE_BUILD: PASS；
#       日志含 arch: 8 of 8 group(s) placed、terrain placed、saved /Game/Maps/L_CharMake、
#       GameMode ALXJCharMakeGameMode、preview stand-in at (2000,-2750,...)

bash Tools/uepy.sh Saved/scratch/check_charmake_scene.py
# 期望：CHARMAKE_SCENE: PASS（8 groups + terrain + 1 CreationPreview；GameMode=LXJCharMakeGameMode）

# PIE L_CharMake 后：
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0

bash Tools/log_scan.sh
# 期望：RESULT: 0
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：103 A 聚落 8 组 + 平地形 + 项目天光进 `L_CharMake`；8 组贴图/主材质复用；`CreationPreview` 站位到 `(2000,-2750)`；GameMode 不变；面板/两套部件/站姿/缩放回归；PIE 场景截图；日志/工作流门禁。
- 盲区（不得声称）：完整 103 场景（天安楼外景 B 聚落、36 个 login 道具、103 原地表瓦片/真实地面材质）未做（本轮地面是 103 平地形+单色/项目地面材质，非原作 tile 地面）；创建机位/角色朝向与原作参照（本机只有 `Docs/reference/charmake_front.png` 角色裁切，没有完整 103 背景参照）未逐项对比；相机仍固定（owner 2026-12-01 决定，未恢复竖直旋转/滚轮）；103 A 聚落的贴图 alpha/材质 MASKED 规则未逐组核对；场景光照是项目日光，不是 103 原作光照；旧 `/Game/Maps/LXJCharMake` 不删。

## 止损

同一问题两轮没有新证据就停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）；不得用改阈值/删测试/白名单或猜资产掩盖。地形/OBJ 导入若失败或过慢，先保留已成功的 8 组/或仅 A 聚落墙体做最小可用场景，记录缺失，不删已有资产、不重建主材质。commandlet 失败保留日志与失败资产清单，不强行用 GUI 批量导入。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（`handoff.py` 的 `session.body_file`），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `344e4a9`（handoff 指针 `051fae2`）；验收：`CHARMAKE_SCENE_BUILD: PASS (arch=8/8 terrain=True preview=True)`、`CHARMAKE_SCENE: PASS`、PIE `CHARMAKE_PANEL: PASS failures=0`、`Saved/Screenshots/LXJ492_scene.png`（最终站位 (2000,-2750) 的红窗墙/地面+角色+面板）。
- 偏差与风险：站位从计划的 (2650,-1800) 改为 (2000,-2750)：前者 PIE 只看到天空/暗墙，后者在 wall01 红窗墙前，构图贴近参考裁切（人物贴近墙面、右留面板）；地表仍是 103 平地形+单色材质（未做 tile 地面），墙面是红窗（参考图中浅色墙/招牌未核对），相机仍为 owner 指定的固定机位；log_allowlist 加了 2 条已知项（GetCurrentLevel count 1→2、M_LZ_103_Ground Nanite flag 已保存）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 533 节 / `Saved/scratch/`。
