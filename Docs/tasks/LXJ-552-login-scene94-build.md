# 任务卡：LXJ-552（character · 登录场景 94 搭建：`L_Login` = 2 平面贴图 + `login_mang` 动画披风 + 登录相机）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`7302ffc`（LXJ-551 交接指针，NEXT-SESSION §593）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

按 `Assets/Map/scene94/94_scene_layout.json`（LXJ-551 / `Docs/CREATION-SCENE-RESEARCH.md` §48）把固定 CN2025 map 94 的登录场景落进 `/Game/Maps/L_Login`：
1. 新增纯 Python 资产准备 `Tools/prepare_login_scene94_assets.py`（`--check` 逐字节复算）→ `Saved/LoginScene94/`：
   - `textures/login_bg.png`（固定 `login_bg.dds` DXT1 mip0 解码为 RGBA 1024²）、`textures/login_ch.png`（固定 `login_ch.tif` RGBA8→PNG，
     **保留 alpha**）、`textures/login_mang.png`（固定 `login_mang.tif` RGBA8→PNG，保留 alpha）；
   - `login_bg.obj` / `login_ch.obj`（各 4v/4vt/2f，顶点/UV/绕序取自 `login_bgall.mod` Plane02/Plane01 原始值，按 103 arch 约定：
     OBJ `v=(clientX, clientZ, clientHeight)` → UE `(x,-z,y)`；`vt=(u, v)` 写**原始 v**（UE OBJ 导入器会再翻一次 V，LXJ-552 实测：
     初版沿用 103 arch 的 `1-v` 导致两平面上下颠倒，改原始 v 后正立）；面索引反转）；
   - `gltf/login_mang.gltf`（`login_mang.mod`+`login_mang.anm`：10 骨 + mesh `c` 158v/208tri + 79 帧@30fps 旋转动画 6 轨，沿用 103 动画道具
     导出约定：gltf=(-clientX/100, H/100, Z/100)、UV `1-v`、rotation `q=(-qx,qy,qz,qw)`、首帧 0、时长 2.6s、skin bind identity ≤1e-3）；
   - `plan.json`（资产名/路径/哈希、贴图规格、MIC 规格、摆放与相机；`--check` 复算）。
2. 新增 `Tools/build_login_scene94.py` + 包装 `Tools/build_login_scene94.sh`（官方 `UnrealEditor-Cmd.exe -run=pythonscript`，GUI 编辑器关闭，
   资产 ~13–15 条 >12 → 走 commandlet）：
   - 重建 `L_Login`：`empty_level()`（清掉 `build_frontend_maps.py` 的 4 个占位日光 actor）、GameMode=`LXJLoginGameMode`；
   - 导入 `/Game/Moxiang/T_LZ_94_{BG,CH,MANG}`（sRGB/TC_DEFAULT/TEXTUREGROUP_WORLD；CH/MANG 保留 alpha）；
   - 新建未受光主材质 `/Game/Moxiang/M_LZ_94_Unlit`（opaque，Emissive=BaseTex）、`M_LZ_94_Unlit_Masked`（BLEND_MASKED，OpacityMask=BaseTex.A）、
     `M_LZ_94_Unlit_Front`（BLEND_TRANSLUCENT + `disable_depth_test=True`，Opacity=BaseTex.A——对应 94.map 行 18 flags 1000002 的 `0x2 (EFFECT)`
     自发光/置顶线索，行为推断记盲区）；MIC `M_LZ_94_BG`/`M_LZ_94_CH`/`M_LZ_94_MANG`（父级对应主材质 + `BaseTex`）；
   - `bm.import_obj` 导入 `SM_LZ_94_BG`/`SM_LZ_94_CH` 并绑槽 0 = 对应 MIC；Interchange 导入 `login_mang` →
     `/Game/Moxiang/Skeletal/LoginScene94/login_mang/login_mang/SkeletalMeshes/SK_LZ_94_LOGIN_MANG`（+ Skeleton/PhysicsAsset）与
     `SK_LZ_94_LOGIN_MANG_Anim`，材质槽绑 `M_LZ_94_MANG`；
   - 摆 actor（共 4）：`MX_LZ_94_BG`、`MX_LZ_94_CH`（StaticMeshActor @ 原点恒等）、`MX_LZ_94_MANG`（SkeletalMeshActor，单节点循环 AnimationData，
     位置 UE `(-497.1844,-2000.5155,-222.1217)`、yaw `(180-deg(1.079999))%360≈118.1202`、scale `(0.659533,1.0,1.05413)`、cast_shadow=false；
     **只摆 94.map 行 18 那 1 个**，5 行零变换行不摆并记盲区）、`LoginSceneCamera`（CameraActor：eye=固定 `login_bgall.mod` Camera01 平移
     UE `(-8.9345,-11.7283,0.0)`，target=背景平面 Plane02 中心，朝向=look-at，FOV=按眼到背景平面 3D 距离与 1286×760 视口 16:9 让背景平面高度入画
     反算（见 plan.json），`auto_activate_for_player=PLAYER0`）；保存关卡 → `LOGIN_SCENE94_BUILD: PASS (...)`。
3. 新增读回检查 `Tools/login_scene_check.py`：`LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode planes=2/2 mang=1/1
   camera=LoginSceneCamera(PLAYER0) actors=4`（actor/材质/MIC/贴图/动画/相机读回 + 背景平面 4 角 1286×760 针孔投影 |NDC|≤1.01 + 无日光占位残留）。
4. PIE 复核：编辑器载入 `L_Login` → 浮窗 PIE → `Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；SlateInspector Snapshot 确认连接面板
   （`连接`/`登录`/`取消`）仍在场景上 → Screenshot `Saved/Screenshots/LXJ552_login_scene_pie.png`（目视检查背景/雕像/披风/面板；必要时只调
   UV 朝向/相机后重跑）→ `StopPIE` → `lxj540_restore_view.py` 恢复 `L_CharSelect`（62 actors、camera 2624,-1853,156）→ `Status.ps1` windows none。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 593 节（LXJ-551）、第 592 节（LXJ-550）。
- `Docs/CREATION-SCENE-RESEARCH.md` §48（94 数据表）、§47、`Assets/Map/scene94/94_scene_layout.json`。
- `Tools/prepare_103_prop_anim.py`（动画道具导出约定/helper）、`Tools/prepare_103_props.py`（GX 摆放换算）、`Tools/build_creation_scene.py`（103
  场景构建 helper：`bm.import_obj`、`make_texture_instance`、`master_material`、`import_anim_prop`、`place_animated_prop`、`build_select_camera`）、
  `Tools/build_moxiang_map.py`（`bm.import_obj`/`bm.import_texture`/`bm.place`）、`Tools/select_scene_check.py`（检查脚本模板）、
  `Tools/build_charmake_scene.sh`（commandlet 包装模板）、`Tools/editor_restart.py`（唯一合法关/重启编辑器入口，理由写 commandlet）。

## 允许修改

- 新增 `Tools/prepare_login_scene94_assets.py`、`Tools/build_login_scene94.py`、`Tools/build_login_scene94.sh`、`Tools/login_scene_check.py`。
- 生成（不入库二进制）：`Saved/LoginScene94/*`、`Saved/scratch/lxj552_*`、`Saved/Screenshots/LXJ552_*.png`；
  Content：`Content/Maps/L_Login.umap`、`Content/Moxiang/T_LZ_94_*`、`M_LZ_94_*`、`SM_LZ_94_*`、`Content/Moxiang/Skeletal/LoginScene94/*`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§49）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、lessons（需要时用 `py Tools/retro.py add`）。

## 禁止

- 不改 C++/`.h`/UMG 面板/登录逻辑；不改 `L_CharMake`/`L_CharSelect`/`L_ReplicaMap17`/`LingXuJie` 及其资产；不改/不删既有旧资产
  （`/Game/Moxiang/Props/*login*`、`AR_login`、`S_Audio` 等）；不改 `Assets/UI/*`、`Assets/Map/log_allowlist.json`、`Assets/Map/scene94/*`；
- 不写研究区；不改窗口尺寸/位置；不跑 `RunGame.ps1`；不关/重启编辑器走非 `editor_restart.py` 入口；不宣称未证语义（客户端相机 FOV、
  `disable_depth_test`/置顶、5 行零变换含义、光照）。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（editor pid / `L_CharSelect` 62 actors / camera 2624,-1853,156 / windows none）。
2. 写 `Tools/prepare_login_scene94_assets.py`：生成 `Saved/LoginScene94/{textures/*.png, login_bg.obj, login_ch.obj, gltf/login_mang.gltf, plan.json}`，
   `--check` 复算一致；打印 `LOGIN_SCENE94_ASSETS: PASS (...)`。
3. 写 `Tools/build_login_scene94.py` + `Tools/build_login_scene94.sh` + `Tools/login_scene_check.py`；`py Tools/editor_restart.py --action close
   --reason "pythonscript commandlet: build login scene 94 assets (textures, masters, MICs, planes, login_mang skeletal+anim)"` →
   `bash Tools/build_login_scene94.sh` → `LOGIN_SCENE94_BUILD: PASS (...)`（失败看 `Saved/Logs/login_scene94.log`）→
   `py Tools/editor_restart.py --reason "reopen editor after login scene 94 commandlet import"` → `Tools/SetupLayout.ps1` → `Tools/Status.ps1`。
4. `bash Tools/uepy.sh Tools/login_scene_check.py`（会载入 `L_Login`）→ `LOGIN_SCENE: PASS failures=0 ... actors=4`；浮窗 PIE（`StartPIE`
   `PlayMode_InEditorFloating` warmup 3）→ `bash Tools/uepy.sh Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`；SlateInspector
   `Snapshot {"ref":""}` 取 PIE 窗 ref → `Snapshot` 看 `连接/登录/取消` → `Screenshot` → `Saved/Screenshots/LXJ552_login_scene_pie.png` → 读图确认画面 →
   `StopPIE` → `lxj540_restore_view.py` → `Status.ps1`（`L_CharSelect` 62 actors、camera 2624,-1853,156、windows none）。
5. 文档（CREATION-SCENE-RESEARCH §49、CREATION-PLAN、SCENE-ARCHITECTURE、卡结果）→ 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py`
   `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py` `FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）
   → 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/prepare_login_scene94_assets.py
# 期望：LOGIN_SCENE94_ASSETS: PASS (...)
py Tools/prepare_login_scene94_assets.py --check
# 期望：同上 PASS 行（逐字节复算 Saved/LoginScene94 输出）
bash Tools/build_login_scene94.sh
# 期望：LOGIN_SCENE94_BUILD: PASS (... problems=0)（GUI 编辑器关闭时运行）
bash Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode planes=2/2 mang=1/1 camera=LoginSceneCamera(PLAYER0) actors=4
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（PIE L_Login）：LOGIN_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624.0,-1853.0,156.0 yaw 0.3 pitch -6.4
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：资产准备输出（PNG/OBJ/glTF/plan）可复算；`L_Login` 关卡 4 actor（2 平面 + 1 `login_mang` 动画 + 1 相机）与材质/贴图/动画读回；
  背景平面入画投影；PIE 连接面板 + 场景截图；视口恢复；全门禁。
- 盲区：客户端登录相机 FOV/朝向未在固定数据中给出（相机位置取 `login_bgall.mod` NODE_TM 原始平移；目标/FOV 为几何推断）；5 行零变换
  `login_mang` 的运行时含义未证（本卡不摆）；`M_LZ_94_Unlit_Front` 的 `disable_depth_test` 置顶行为来自 flags 0x2 线索（研究副本
  `GXObject.cpp` 提示），非固定数据直接证明；光照未在 94.map 出现（平面/披风均未受光）；无原作登录截图逐像素对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。
若 commandlet 或导入反复失败两次，停下记录日志证据并问人。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff_lxj552.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：`Tools/prepare_login_scene94_assets.py`（`--check` 复算）→ `LOGIN_SCENE94_ASSETS: PASS (textures 3 (1024x1024x2 + 256x256 RGBA), planes 2 (4v/2tri each), login_mang 158v 208tri 10 bones 6 channels 2.6s, camera eye [-8.9345, -11.7283, 0.0] fov 56.62 max|ndc|=0.9950)`；`Tools/build_login_scene94.py/+.sh`（commandlet，`editor_restart.py --action close` 合法关闭后，`EditorGuard -Action restart` 重开）→ `LOGIN_SCENE94_BUILD: PASS (planes=2/2 mang=1/1 camera=1 saved=True mode=True textures=3/3 masters=3/3 mics=3/3 problems=0)`。
- 读回/PIE：`Tools/login_scene_check.py` → `LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode planes=2/2 mang=1/1 camera=LoginSceneCamera(PLAYER0) actors=4`（INFO textures/masters/mics 3/3、max|ndc|=0.9951、mang_anim 2.600s）；浮窗 PIE `LOGIN_PANEL: PASS failures=0` + Slate 面板（连接/账号/密码/登录/取消 disabled）；截图 `Saved/Screenshots/LXJ552_login_scene_pie.png`（586,469 B：金色浮空岛在上、云海太阳在下、披甲雕像正立左下、蓝金披风左下置顶、连接面板居中）；`stopPIE` → `lxj540_restore_view.py` → `L_CharSelect` 62 actors camera 2624,-1853,156、Status windows none、`log_scan RESULT 0`。
- 偏差/风险：初版平面 OBJ 沿用 103 arch `vt=1-v` → UE OBJ 导入再翻 V 导致两平面上下颠倒（截图目视 + 行亮度相关），改原始 v 重建后正立（已写入脚本注释与 §49）；相机 aim/FOV 为几何推断（eye 取 `login_bgall.mod` Camera01 原始平移）；5 行零变换 `login_mang` 未摆；`M_LZ_94_Unlit_Front` 的 `disable_depth_test` 置顶来自 flags 0x2 线索；无灯；16:9 视口周边黑底；未改 C++/旧资产/allowlist。
- 完整证据：`Docs/NEXT-SESSION.md` 第 594 节 / `Docs/CREATION-SCENE-RESEARCH.md` §49。
