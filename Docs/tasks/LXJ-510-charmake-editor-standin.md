# 任务卡：LXJ-510（character · L_CharMake 编辑器创建视角的预览 stand-in 立起来：真实创建 base + 剑姿 + 剑）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`66c6b85`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 看编辑器视口（不是 PIE）时，`L_CharMake` 创建机位里的 `MX_CREATION_PREVIEW` stand-in 还是旧的 `SK_Man`（scale 1.743）半埋在地里（只露胸口以上）——「人物角色还没弄好」。把编辑器世界里的 stand-in 换成**真实创建预览**：网格 `SK_CreationBase`（真实默认装 `M_Char_sm_dress02_push`/`M_Char_m_foots_push` 等）、scale 1、旋转 `(pitch 0, yaw -90, roll 90)`、播放默认剑姿 `SK_CreationBasestand_gum`（`AnimationData` 存 looping/playing + `set_animation`/`play`）、按包围盒把脚底落到 z=0，并挂 `SM_PlayerSword` 到 `Bone_R`（编辑器里也可见持剑）。PIE 不受影响：`ALXJCharMakeGameMode::SpawnPreviewCharacter` 从 stand-in 读位置后把 `SpawnLocation.Z` 置 0（创建图地面是平的 z=0），PIE 仍用两性部件库在 (3160,-1880,0) 生成、面板检查不变；`charmake_scene_check.py` 改查 stand-in 的 x/y、脚底 z≈0（±1 cm）、网格=`SK_CreationBase`、scale=1。验收：编辑器视角截图 `Saved/Screenshots/LXJ510_editor_view.png` 里角色完整站在地面上、青绿腰带蓝衣+深色靴、持剑；`CHARMAKE_SCENE: PASS failures=0`；浮窗 PIE `CHARMAKE_PANEL: PASS failures=0`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 551 节。
- `Tools/build_creation_scene.py`（`PREVIEW_MESH`/`MODEL_SCALE`/`STANDIN_YAW`/`build_preview_standin`）、`Tools/charmake_scene_check.py`（`SPOT`/preview 检查）。
- `Source/LingXuJie/LXJFrontEndModes.cpp::SpawnPreviewCharacter`（读 tag 定位、隐藏 stand-in、按 `FloorZ` 抬脚）；`Source/LingXuJie/LXJCharMakePawn.cpp::FindVisibleCreationPreview`（只认 tag `CreationPreview`）。
- `Docs/CREATION-SCENE-RESEARCH.md` 第 9–10 节；LXJ-507 的 `place_animated_prop`（`AnimationData` 存盘的写法）。

## 允许修改

- `Tools/build_creation_scene.py`：`PREVIEW_MESH` 改为 `SK_CreationBase` 路径、`MODEL_SCALE` 1.0、`build_preview_standin` 设置剑姿动画/脚底落地/挂 `SM_PlayerSword` 组件（`unreal.new_object(unreal.StaticMeshComponent, outer=actor)` + `register_component` + `attach_to_component(base, "Bone_R", KEEP_RELATIVE×3)`，失败只记日志不使构建失败）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SpawnPreviewCharacter` 读 `SpawnLocation` 后 `SpawnLocation.Z = 0.f`（创建图地面 z=0；编辑器 stand-in 为落地把 actor 下移了脚底偏移）。
- `Tools/charmake_scene_check.py`：preview 检查改为 x/y=`SPOT`（±1）、脚底世界 z ≈ 0（±1）、网格=`SK_CreationBase`、scale=1（不再要求 actor z=0）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ510_*.png`、文档（`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`）。

## 禁止

- 不改 `SK_CreationBase`/材质/动画资产；不改 `ALXJCharMakePawn::ApplyCamera` 取景与 PIE 固定机位（`OrbitYaw=0`/`CharacterYaw=-90`）；不改 PIE 部件库生成/可见性/`CreationWeapon` 逻辑；不改面板/登录条/道具/地面/arch/光照。
- 不新增 UPROPERTY/UFUNCTION/UCLASS；不新建/删除资产；不碰研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制。

## 执行步骤

1. 改 `build_creation_scene.py` 的 stand-in（真实 base、scale 1、剑姿、脚底落地、挂剑）与 `LXJFrontEndModes.cpp` 的 `SpawnLocation.Z = 0.f`；改 `charmake_scene_check.py` 的 preview 检查。
2. `bash Tools/uepy.sh Tools/build_creation_scene.py`（GUI 内，资产全复用 0 新建）→ `CHARMAKE_SCENE_BUILD: PASS`，保存关卡；日志里应有 `preview stand-in at (3160, -1880, -<脚底偏移>)`、`preview sword attached`（或失败日志）。
3. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`（`SpawnLocation.Z` 改动）。
4. 编辑器视角验证：`CaptureViewport(captureTransform=(2624,-1853,156,yaw 0.3,pitch -6.4))` → `Saved/Screenshots/LXJ510_editor_view.png`（完整站立 + 持剑 + 不再埋地）；`charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`。
5. 浮窗 PIE 回归：`charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；`lxj509_probe_weapon.py` → `LXJ509_PIE: PASS …`；`StopPIE`；恢复编辑器创建视角并保存。
6. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/build_creation_scene.py
# 期望：preview stand-in at (3160, -1880, -<lift>) tag CreationPreview …；CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True preview=True problems=0)
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（preview x/y=3160,-1880 feet≈0 mesh=SK_CreationBase scale=1）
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

- 覆盖：编辑器视角 stand-in（网格/scale/rotation/脚底/剑/剑姿存盘）经 builder 日志、`CaptureViewport` 截图与 `charmake_scene_check.py` 断言；PIE 位置不回归（`CHARMAKE_PANEL` rotation/scale/feet 断言 + `lxj509_probe_weapon.py`）；日志/数据/工作流/教训门禁。
- 盲区：stand-in 只显示默认男性外观（无发型/脸型切换，那是 PIE 部件库的事）；编辑器世界不一定 tick 骨骼动画（若视口显示 bind pose 而非剑姿，属编辑器预览限制，PIE 正常——截图说明）；只修「编辑器里预览角色埋地/旧模型」这一个可见问题，创建界面服装 UV/露肩（上衣覆盖）等参考对照问题另卡。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 552 节；验收：PASS（`preview sword SM_PlayerSword … attached=True socket=Bone_R`；`Live coding succeeded`；`CHARMAKE_SCENE: PASS failures=0` actors=63 preview=True；PIE `CHARMAKE_PANEL: PASS failures=0`、`LXJ509_PIE: PASS`）。
- 偏差与风险：编辑器 stand-in 只显示默认男性且编辑器世界不 tick 动画（视口截图是 bind pose 不是剑姿，PrintWindow 灰度只作布局证据）；服装 UV（露肩/白裤）另卡；C++ 仅 Live Coding（磁盘 12:33）；未跑 run_tests；linter 一次性中间运行 AttributeError 已 allowlist 并记 L083。
- 完整证据：`Docs/NEXT-SESSION.md` 第 552 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 11 节 / `Saved/Screenshots/LXJ510_editor_window.png`、`LXJ510_charmake_pie.png`
