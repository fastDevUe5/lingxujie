# 任务卡：LXJ-536（character · `L_CharSelect` 机位按固定数据修正：火焰 billboard 朝 ±Z → 南侧看北 + 舞台居中）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`ffcf8a9`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

修正 LXJ-535 凭观感选的东南对角机位：固定客户端数据给出三条硬约束，必须按它们重定 `SelectScene97Camera`：

1. **火焰 billboard 朝向 ±Z**：`fire.mod` 原始顶点在 client X-Y 平面（z 常数 ≈ 0.058 m，法线 ±Z），`97.map` 8 条 `fire.chr` 的 `rotation_4` 均为 `(0,1,0,0)`（angle 0）→ 世界法线仍 ±client Z；选角相机视线必须沿 Z 轴（否则火焰卡片侧立不可见）。`star_001.mod` 5 张卡片同为 X-Y 平面（法线 ±Z），9 个 star 中 8 个 yaw 也沿 ±Z。
2. **舞台是全朝向 0..270° 的剖面布景**：`97.stm` 顶点绕房间中心 `(12575.633, 11980.048)` 的方位角统计——`wall_1`/`wall_2`/`roof` 只覆盖 0..270°（SE 象限 270..360° 无墙无顶；天花板另有半径 ~23.5 m 中央圆孔）；相机应位于南侧（az≈260°，仍在有墙扇区内贴近剖面边缘）朝北看，使 SE 剖面在镜头后/画外（现行对角机位让剖面/空洞干扰画面）。
3. **舞台居中**：圆形雕花台 `bottom_01/02/03` 圆心即房间中心；南→北构图下：左侧西墙神龛 + 4 张 west fire 火焰、左中静态 Titan（面向东=镜头偏右前）、中央圆形台、右侧东侧 `L181` 蓝水晶金框法坛与红岩座、上方洞顶圆孔。选机位 `(11800,-7400,900) → (11277,-12373,900)`（UE；`yaw -96.0° pitch 0.0°`，FOV 90 保持相机默认），已用编辑器视口抓图 `Saved/scratch/lxj534/lxj536_C1.png` 验证：神龛/火焰/圆形台/Titan/蓝水晶法坛/圆孔同框，火焰卡片正对镜头可见。

改动：
- `Tools/build_select_scene97.py`：`CAMERA_LOCATION`/`CAMERA_TARGET` 改为上述值并更新注释（保留证据要点）；其它（arch/materials/Gain 1.0/42 actors/4 灯/对象）不变。
- `Tools/select_scene97_check.py`：`CAMERA_LOCATION`/`CAMERA_TARGET` 常量同步。
- 编辑器内重摆（资产复用、无需关编辑器/commandlet）：`bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (… camera=1 … actors=42 saved=True)`，日志 `camera SelectScene97Camera at (11800,-7400,900) yaw -96.0 pitch 0.0 auto_activate=True`；`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0`。
- 验证截图：编辑器 `CaptureViewport`（相机 C1 位姿）→ `Saved/Screenshots/LXJ536_select_scene97_view.png`；浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）：`lxj532_pie_anim_check.py` 两次 → `SELECT_SCENE97_ANIM_PIE: PASS …`；`Tools/select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；`SlateInspector.Snapshot` 新 PIE 窗 ref → `Screenshot` → `Saved/Screenshots/LXJ536_select_scene97_pie.png`；`StopPIE` → 恢复编辑器视口到新相机位（`Saved/scratch/lxj536_restore_view.py`）→ `Status.ps1`：level L_CharSelect 42 actors、camera `11800,-7400,900 yaw -96 pitch 0`、windows none。
- 目视要点：神龛内/柱旁火焰在镜头中可见（正面卡片）、圆形雕花台居中、Titan 左中、蓝水晶法坛右侧、洞顶圆孔在画外上方/顶中；SE 剖面墙边不在画面内。可裁切 `Saved/scratch/lxj534/C1_shrine.png` 类放大证明火焰。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md` §36、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（机位更新）、本卡、`NEXT-SESSION`、lesson（若适用）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 577 节（LXJ-535）。
- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Saved/scratch/lxj534/lxj536_C1.png`、`Saved/scratch/lxj534/C1_shrine.png`。
- 固定客户端只读源：`extracted/Map/fire.mod`、`star_001.mod`、`97.map`、`97.stm`（数据探针可复跑：`py Saved/scratch/lxj534/probe_...` 或新 scratch 探针）。

## 允许修改

- `Tools/build_select_scene97.py`（仅相机常量/注释/文档串）、`Tools/select_scene97_check.py`（仅相机常量）。
- `Saved/scratch/lxj536_*` 新 scratch 探针/恢复脚本；`Saved/Screenshots/LXJ536_*.png`。
- `Content/Maps/L_CharSelect.umap`（编辑器重摆保存，不入库）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§36）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE.md`（需要时）。

## 禁止

- 不改 C++；不改母材质/Gain/18 arch/19 对象/4 灯/42 actors/对象材质/动画资产；不改 `97_arch_colors.json`/`select_scene97_arch/*.gltf`/`97_objects_layout.json`/`97_anim_layout.json`（只读）。
- 不关编辑器/不重启/不跑 commandlet（本卡只重摆 actor + 相机，资产复用；若构建器意外删资产/新建资产则停，写卡点报告）。
- 不跑 `RunGame.ps1`；不改窗口；不碰研究区写操作；同一问题两轮没新证据就停并写卡点报告。

## 执行步骤

1. 写独立数据探针 `Saved/scratch/lxj536_verify_camera_evidence.py`（读固定客户端 fire.mod/star_001.mod/97.map/97.stm）：验证 fire/star 卡片平面法线 ±clientZ、8 fire 行 rotation angle=0、墙/顶覆盖方位 0..270° 与 SE 缺口；打印 `SELECT_SCENE97_CAMERA_EVIDENCE: PASS (...)`。
2. 改 builder/check 相机常量；`py -m py_compile`；编辑器内 `bash Tools/uepy.sh Tools/build_select_scene97.py` → PASS；`bash Tools/uepy.sh Tools/select_scene97_check.py` → PASS；`Status.ps1`。
3. 截图与 PIE 回归：CaptureViewport → `LXJ536_select_scene97_view.png`；StartPIE → anim 两次 + panel + SlateInspector Screenshot → `LXJ536_select_scene97_pie.png`；StopPIE → `lxj536_restore_view.py` → `Status.ps1`。
4. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill`/`retro check`）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Saved/scratch/lxj536_verify_camera_evidence.py
# 期望：SELECT_SCENE97_CAMERA_EVIDENCE: PASS (fire 8/8 angle=0 normal=+/-Z ...)
bash Tools/uepy.sh Tools/build_select_scene97.py
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 浮窗 PIE 第 1 次
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 隔 ~2 s 第 2 次
# 期望（第 2 次）：SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定数据探针（fire/star 平面法线与 8 fire rotation_0、墙/顶方位缺口、房间中心）；相机常量 builder/check 一致性与读回；编辑器重摆 PASS；42 actor/19 对象/18 arch/4 灯回归；PIE 动画 10/10 + 面板 PASS；新 PIE 窗截图 + 编辑器视口截图目视（火焰可见、舞台居中、Titan/神龛/蓝水晶/圆孔同框）；恢复编辑器视口；门禁。
- 盲区：**97.map 无相机字段、主客户端 exe 不在固定包内**——南向北机位仍是由 fire/star billboard 朝向 + 剖面布景 + 舞台圆心推导的推断（精确位置/高度/FOV 未证）；无原作选角截图逐像素对照；选角角色尚未在场景中出生（本轮只改机位）；VCL 组合公式/Gain=1.0、灯光、天空均为推断（未改）；未改 C++/未打包。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj536/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 578 节；验收：`SELECT_SCENE97_CAMERA_EVIDENCE: PASS (fire 8/8 angle=0 normal=+/-Z; star cards 5/5 plane XY; walls/roof az 0..270 with SE gap 280..350 empty; south->north |dot|=1.0)`、`SELECT_SCENE97_FIRE_FACING: PASS (8 fire cards normal=local Y, min |dot| with camera forward=0.9945)`、`SELECT_SCENE97_BUILD: PASS (… camera=1 … actors=42 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … camera=SelectScene97Camera(PLAYER0) actors=42`、`SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0`、`SELECT_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`/`Tools/select_scene97_check.py` 相机常量改 `(11800,-7400,900)→(11277,-12373,900)`（yaw -96.0 pitch 0.0）并注释证据；编辑器内重摆 `L_CharSelect`（资产复用、42 actors）；新增探针 `lxj536_verify_camera_evidence.py`（数据侧）与 `lxj536_verify_fire_facing.py`（编辑器读回）；截图 `Saved/Screenshots/LXJ536_select_scene97_view.png`（1,180,705 B）/`LXJ536_select_scene97_pie.png`（1,573,181 B）。
- 关键发现：fire.mod 4 顶点 X-Y 平面法线 ±Z、97.map 8/8 fire rotation angle 0（旧对角机位让火焰近侧立，|dot| 0.654/0.120；新机位 1.000/读回 0.9945）；97.stm 墙/顶只覆盖圆台中心 0..270°，SE 280..350° 为剖面缺口；圆台 `bottom_01/02/03` 同心 → 南侧看北机位把神龛火焰/圆台舞台/Titan/蓝水晶法坛/洞顶圆孔同框。
- 偏差与风险：97.map 无相机字段、主客户端 exe 缺失，精确机位/高度/FOV 仍为约束内推断；无原作截图逐像素对照；选角角色尚未在场景出生；VCL 公式/Gain/灯光未改（仍推断）；未改 C++/未打包。
