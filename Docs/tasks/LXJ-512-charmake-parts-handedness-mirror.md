# 任务卡：LXJ-512（character · 创建部件库左右手性根因修正：导出统一 X 镜像 + 原始 UV）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`f0d725f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

从底层修正创建预览「整组左右与参考图相反」的根因：`export_mod_anim_gltf.py` 的 `cp()`（x→x, y→z, z→−y）把左手法（D3D8）源坐标当右手 glTF 坐标写出，Interchange 再按 glTF（右手）→ UE（左手）转换 → **UE 里所有部件显示为源数据的镜像**（证据：PIE 探针 `Bone38` 世界 y=-1896.6 = 相机右向 +Y 反侧；源 `Bone38` 在角色左 +x；离线原始 UV 渲染 `Saved/scratch/lxj511/combo_replace_front.png` 与参考 `Docs/reference/charmake_front.png` 一致）。旧 `--u-islands` 只镜像 UV 岛内贴图，修了字但几何侧仍反（斜襟/腰带垂带/发型）。

做法：① 导出器加 `--mirror-x`（在 glTF 空间对整份数据做 S=diag(-1,1,1) 反射：POSITION/NORMAL x 取反 + 三角绕序反向 + 所有节点 translation x 取反 + 四元数 (x,y,z,w)→(x,−y,−z,w) + 动画 translation/rotation 轨道同规则 + IBM 共轭 S·IBM·S；`--u-islands` 之后执行）与 `--no-part-mirror`（创建部件路径停用 hair03 专用内部镜像链）；② `export_creation_parts.py` 不再传 `--u-islands`（全部部件用作者原始 UV），每件传 `--mirror-x --no-part-mirror`；③ 34 个部件 glTF 重导出，GUI 编辑器关闭后用官方 pythonscript commandlet 重导两性全库（新 `Tools/import_creation_male.py` + `Tools/import_creation_libraries.sh` 改跑 female+male 全库）；④ 重开编辑器（`EditorGuard restart` + `SetupLayout`），`build_creation_scene.py` 重设创建视角/stand-in，验证 PIE 男/女 + 编辑器视角：斜襟开口/青绿腰带垂带回到参考一侧（viewer-right）、脸/发方向正确、剑仍在右手；`charmake_scene_check`/`charmake_panel_check`/`lxj509_probe_weapon`/`check_creation_parts_libraries` 全 PASS。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 553 节。
- `Tools/export_mod_anim_gltf.py`（`build()` 的 nodes/animation/IBM 写出、`mirror_u_islands`、`main()` 参数）、`Tools/export_creation_parts.py`、`Tools/import_creation_female.py`、`Tools/import_creation_male_hair.py`、`Tools/import_creation_libraries.sh`、`Tools/build_creation_parts.py`、`Tools/build_creation_scene.py`、`Tools/charmake_scene_check.py`、`Tools/editor_restart.py`、`Tools/CloseEditor.ps1`、`Tools/SetupLayout.ps1`。
- `Saved/scratch/research/AppearanceManager.cpp`、`CharMakeManager.cpp`（已核对：来源 `cCharMakeManager::CreateNewCharacter` 用 `ChangeMotion(eMotion_Battle_Gum_Standard + weapon idx)` → 默认剑姿 `stand_gum` 是客户端行为，本卡不动站姿）。

## 允许修改

- `Tools/export_mod_anim_gltf.py`：新增 `--mirror-x`（`mirror_gltf_x(gltf, blob)` 后处理）与 `--no-part-mirror`（停用 hair03 专用镜像链：`mirror_joint_of_bone` 块与 `mirror_head_group`）；`Tools/export_creation_parts.py`：导出命令改 `--mirror-x --no-part-mirror`（去掉 `--u-islands`）。
- `Tools/import_creation_male.py`（新，男性全库 commandlet 入口，与 `import_creation_female.py` 同构）、`Tools/import_creation_libraries.sh`（两性全库各一次 commandlet 导入）、`Tools/build_creation_parts.py`（导入后清除 Interchange 生成的 PhysicsAsset 引用：女性 base 的自动 PhysicsAsset 使 CalcBounds 报 253 cm / 相机退进墙里黑屏）。
- `Assets/Moxiang/ue_import/batch/creation/*.gltf|*.bin`（重导出产物，文本 glTF 入库）。
- `Tools/build_creation_scene.py` / `Tools/charmake_scene_check.py`（仅在镜像后需要时：stand-in/camera/断言，最小改动）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ512_*.png`、文档（`Docs/CHARACTER-ASSETS.md`、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`）。

## 禁止

- 不改 C++（站姿/剑/机位/面板不动；如真需要才 Live Coding 并注明）；不改 `TEXTURE_OVERRIDES`、玩家 `SK_Man` 路径、合并玩家导出（`build_character_replica.py` 等其它路径的 `--u-islands` 不动）。
- 不改其他部件/场景资产（arch/props/terrain/UI 等）；不删资产。
- 编辑器关闭后必须先跑完 commandlet 再重开；重启遵守 `editor_restart.py` 记录与 1 小时 ≤3 次；不得用 `taskkill`。
- >12 资产导入只能走官方 commandlet（GUI 关闭时）；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制。

## 执行步骤

1. 实现 `mirror_gltf_x` + 两个 CLI 参数；`export_creation_parts.py` 传新参数；单件试导 `creation_base` 用离线脚本核对镜像后的骨架/动画/IBM 数学一致（顶点与 IBM 由 S 共轭、绑定姿态自洽、动画轨道同步镜像）。
2. `py Tools/export_creation_parts.py` 全量重导出（两性 34 glTF）；`--check` 通过。
3. `bash Tools/uepy.sh Tools/save_all.py` → `py Tools/editor_restart.py --action close --reason "pythonscript commandlet: reimport 34 mirrored creation parts (batch rule)"`；确认编辑器退出（若被模态框挡住按 L082 处理）。
4. `bash Tools/import_creation_libraries.sh` → `FEMALE_LIBRARY_IMPORT: PASS` + `MALE_LIBRARY_IMPORT: PASS`（两性各 17/17 部件；读 commandlet 日志无 Error/Exception）。
5. `py Tools/editor_restart.py --reason "commandlet import finished; reopen editor for verification"`（编辑器未运行时按 L082/LXJ-490 用 `Tools/EditorGuard.ps1 -Action restart` 拉起）→ `powershell -ExecutionPolicy Bypass -File Tools/SetupLayout.ps1`。
6. `bash Tools/uepy.sh Tools/build_creation_scene.py`（重设创建视角/stand-in，保存；清除 PhysicsAsset 后脚底落地变为 48.85）→ `charmake_scene_check.py` PASS；`CaptureViewport` → `Saved/Screenshots/LXJ512_editor_view.png`。
7. 浮窗 PIE：`charmake_panel_check.py` PASS；`lxj509_probe_weapon.py` PASS；SlateInspector Screenshot → `LXJ512_charmake_pie.png`（男）、切女 → `LXJ512_charmake_pie_female.png`、切回；`StopPIE`；检查斜襟/腰带垂带在 viewer-right（同参考图）。
8. `bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py` PASS；文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/export_creation_parts.py --library all --check
# 期望：34 part glTF(s) present；creation_base/creation_base_w clips 7 支
bash Tools/import_creation_libraries.sh
# 期望：FEMALE_LIBRARY_IMPORT: PASS（17 of 17）；MALE_LIBRARY_IMPORT: PASS（17 of 17）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True；preview stand-in feet 48.85）
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# 期望：CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=22 failures=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj509_probe_weapon.py    # 浮窗 PIE 中
# 期望：LXJ509_PIE: PASS bases=2 weapons=2 male_visible=True female_visible=False problems=0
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

- 覆盖：镜像后 glTF 的 POSITION/NORMAL/绕序/节点/动画/IBM 一致性与绑定姿态自洽（离线核对 + `check_creation_parts_libraries` 槽/动画读回）；两性 34 部件 commandlet 导入 PASS；编辑器视角 + PIE 男/女截图与参考图同向（斜襟/垂带/发型）；既有面板/武器/缩放回归断言；日志/工作流/数据门禁。
- 盲区：无女性官方参考图（女部件按同规则镜像，只验证自洽）；参考图为站姿/游戏内截图，PIE 姿态仍是客户端剑姿 `stand_gum`（不动）；材质/光照未改（颜色差异属场景光）；未重跑 `run_tests.sh`（无 C++ 改动）；未逐像素对照。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 554 节；验收：PASS（`FEMALE_LIBRARY_IMPORT: PASS`、`MALE_LIBRARY_IMPORT: PASS`；`CHARMAKE_SCENE: PASS failures=0` actors=65 base_slots=7；`CHARMAKE_PANEL: PASS failures=0`；`LXJ509_PIE: PASS`；`CREATION_PARTS_LIBRARIES: PASS … slots_ok=22`；`log_scan RESULT 0`；`preflight ready`）。
- 偏差与风险：执行中修了两处实测回归——m_hair03 旧 112 骨骨架与新 96 骨 glTF 无法合并（删旧资产后重导 PASS）；Interchange 生成的女性 base PhysicsAsset 让组件包围盒 149→253 cm（PIE 相机退进墙黑屏），`build_creation_parts` 导入后清除 PhysicsAsset 引用；commandlet 重开编辑器后用 `build_all.sh --skip-level` 把 LXJ-508/509/510 的 C++ 落盘（否则 Live Coding 只在内存）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 554 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 13 节 / `Saved/Screenshots/LXJ512_charmake_pie.png`、`LXJ512_charmake_pie_female.png`、`LXJ512_editor_view.png`
