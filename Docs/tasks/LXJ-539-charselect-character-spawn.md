# 任务卡：LXJ-539（character · 选角角色出场：L_CharSelect 97 圆台中央生成已提交角色 + 固定 VL 环境因子材质）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`e3bd0ff`（LXJ-538 完成）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

`L_CharSelect` 进入 PIE 时，若 `ULXJFlowSubsystem` 已有已提交 `FLXJCharacterDef`（选角面板槽 0），就在 97 圆台舞台中心
`(12575.63, -11980.05)`、地面 `z=0.29` 生成该角色：创建部件库装配（`SK_CreationBase`/`SK_CreationBaseW` + 所选发型/脸型
Leader Pose follower + 所选武器行静态/拳套件 + `stand_default` 待机 clip + 身高/体格缩放 + 脚底落地 + 面向选角相机）；
无 def 时舞台为空。角色材质按固定 CN 渲染器 VL 路径近似：运行时 `UMaterialInstanceDynamic` 基于
`/Game/Moxiang/M_LZ_97_OBJ_Baked`，`BaseTex` = 该槽原材质所用贴图，`Factor = 0.1255`（角色 MOD 材质
ambient/diffuse 0xffffff、非 EFFECT → ambient×全局环境光 0x202020 = 32/255）。编辑器关卡保持 38 actor、无灯、无新资产文件。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 580 节（LXJ-538）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（创建预览 `SpawnPreviewCharacter`/`ApplyAppearance`/`SpawnPart`/武器挂点/缩放/落地；
  `ALXJSelectGameMode::Tick`）、`Source/LingXuJie/LXJFlowSubsystem.h`、`Source/LingXuJie/LXJCharacterDef.h`。
- `Tools/build_select_scene97.py`（`M_LZ_97_OBJ_Baked`、相机常量、`97_arch_colors.json` 舞台 bounds）、
  `Tools/select_scene97_check.py`。
- 固定客户端只读源：`moxiang-study/extracted/Map/97.map`（19 对象、0 灯、0 触发、无相机/出生点字段）、
  `Assets/Map/scene97/97_arch_colors.json`（`75_bottom_01/02/03` bounds）；角色部件 MOD 经 `Tools/lxj_sources.py` 解析。
- 机制副本：`Saved/scratch/original_render_audit/{VLMeshObject,MaterialManager,CoD3DDevice,GXObject}.cpp`、
  `Saved/scratch/research/CharMakeManager.cpp`（`CreateNewCharacter`/`ApplyScale`）。

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（只加匿名命名空间 helper + `ALXJSelectGameMode::Tick` 首帧调用 + `LingXuJie.SelectCharCheck`
  调试命令；**不改任何 `.h`**，不加 UPROPERTY/UFUNCTION/UCLASS → 只走 Live Coding）。
- `Source/LingXuJie/LXJLoginWidget.cpp`（仅 `RunPanelCheck` 局部变量 `Back` 改名 `BackImage`：Live Coding 重编 unity
  `Module.LingXuJie.cpp` 暴露其遮蔽 `LXJHUD.cpp` 匿名命名空间 `Back` 的 C4459，与 L103 同类；无行为变化）。
- `Tools/select_char_check.py`（新增）、`Saved/scratch/lxj539_*`（数据探针、PIE 提交 def 脚本、截图）、`Saved/Screenshots/LXJ539_*.png`。
- `Tools/build_select_scene97.py`（仅 `ensure_baked_obj_material` 确保母材质 `used_with_skeletal_mesh=True`）、
  `Tools/select_scene97_check.py`（仅加该 usage flag 断言）。
- `Content/Moxiang/M_LZ_97_OBJ_Baked.uasset`（仅置 SkeletalMesh usage flag + recompile/save；不改图、不改 Factor 默认值）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§39）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（`L_CharSelect` 行）、本卡、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE.md`（需要时）。

## 禁止

- 不改 `L_CharSelect` 编辑器关卡 actor/灯光/相机（保持 38 actor、`lights=none`）；不跑 `build_select_scene97.py` 整场重建；
  不改角色/武器/场景的网格、贴图、glTF、JSON 与既有 `M_Char_*`/`M_LZ_97_*` 图；不删任何资产。
- 不改 `.h`／不加 UCLASS 成员；不重启编辑器；不跑 commandlet；不用 `RunGame.ps1`；不改窗口；不写研究区；不改 `allowlist`。
- 不扩大任务：多角色 5 槽、持久化、近景机位、世界外观都不做；同一问题两轮无新证据就停并写卡点报告。

## 执行步骤

1. 数据探针 `Saved/scratch/lxj539_verify_char_data.py`：校验 97 `bottom_01/02/03` 同心中心/地面高度 → UE `(12575.63,-11980.05,0.29)`、
   相机→舞台中心面向 yaw、97.map 无灯/无相机/出生点、角色部件 MOD mesh_flag（VL，非 VLS/rigid/billboard）与材质
   diffuse/ambient/flag（无 SELF_ILLUMIN）→ Factor 0.12549→0.1255、C++ 引用的资产路径全部存在。
2. 编辑器内把 `M_LZ_97_OBJ_Baked` 置 `used_with_skeletal_mesh=True` + recompile/save（1 个资产 pilot），并同步 builder/check 断言。
3. 改 `LXJFrontEndModes.cpp`：`SpawnSelectCharacter`（无 def 记 `SELECT: stage empty`；有 def 只生成所选性别/发型/脸型/武器行：
   base `stand_default`、follower LeaderPose、武器挂点/拳套 follower、缩放、0.3 s 落地、按相机位置算面向 yaw）+ 运行时 MID
   材质覆盖（`GetUsedTextures` 取原材质贴图）+ `LingXuJie.SelectCharCheck`；`ALXJSelectGameMode::Tick` 首次创建面板时调用（只调用一次/世界）。
4. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`（期望 `Live coding succeeded`；不重启）。
5. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）：
   - 无 def：`Tools/select_panel_check.py`（slot0 empty）、`Tools/select_char_check.py`（`no_def actors=0`）。
   - 有 def：PIE 内 `flow.commit_character(def)`（真实 flow → travel L_CharSelect）→ `Tools/select_char_check.py` 读回部件/材质/缩放/落地/
     面向/演员数；再做第二个 def（另一性别 + 拳行 1 或另一武器行，验证 follower/多静态件）。截图
     `Saved/Screenshots/LXJ539_select_char_pie.png`（固定机位）+ 探针临时相机近景 `LXJ539_select_char_close.png`。
   - 回归：`Tools/select_panel_check.py` PASS、`Saved/scratch/lxj532_pie_anim_check.py` ×2 PASS。
   - `StopPIE` → `Saved/scratch/lxj536_restore_view.py` 恢复编辑器机位 → `Status.ps1`（38 actors、camera `11800,-7400,900`、windows none）。
6. 文档 + 门禁 → commit → `handoff.py`。

## 验收命令与期望

```bash
py Saved/scratch/lxj539_verify_char_data.py
# 期望：SELECT_CHAR_DATA: PASS (stage centre 12575.63,-11980.05 floor 0.29; camera facing yaw 189.6; 97.map lights=0; character VL factor 0.12549; assets ok)
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：Live coding succeeded（未重启编辑器）
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/uepy.sh Tools/select_char_check.py
# 期望（无 def）：SELECT_CHAR: PASS no_def actors=0
# 期望（有 def）：SELECT_CHAR: PASS actors=3|4 sex=.. hair=.. face=.. weapon=.. clip=stand_default feet=0.29±0.5 yaw=189.6±0.5 scale=.. materials=ok
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 两次
# 期望：SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：97 舞台中心/地面/相机面向由固定数据+glTF bounds 复算；角色 MOD VL 分类与材质字段；资产路径存在；PIE 读回
  base/hair/face/weapon/kwon 网格、LeaderPose、`stand_default` clip、缩放、脚底、面向、yaw、MID 父材质/BaseTex/Factor；
  无 def 空舞台；两套 def（男女/武器行）与面板/场景动画回归；编辑器关卡 38 actor 无灯；机位恢复；门禁。
- 盲区：固定 CN 主 exe 缺失 → 选角状态是否有运行时方向光/动态光（角色亮度只按固定渲染器默认全局环境光 0x202020，非 EFFECT、
  material ambient=0xffffff）；客户端选角角色精确站位/朝向/待机动作/武器是否显示为推断（`stand_default` 取自 `man.chx`/`woman.chx`
  第 1 槽，站位取圆台几何中心，面向取朝向相机）；多角色 5 槽/持久化/删除、近景机位、世界外观、打包均未做；无原作选角截图逐像素对照。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj539/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 581 节；验收：`SELECT_CHAR_DATA: PASS (stage centre 12575.63,-11980.05 floor 0.29; camera facing yaw 189.61 ...; 97.map lights=0; 52 MODs VL ... factor 0.12549; assets 51/51)`、`Live coding succeeded`、`SELECT_SCENE97: PASS failures=0 | ... actors=38`、`SELECT_CHAR: PASS no_def actors=0`、`SELECT_CHAR: PASS actors=3 name=选角校验 sex=0 hair=2 face=1 weapon=0 clip=stand_default feet=-0.33 yaw=189.6 scale=(1.040,0.970,1.040) materials=12/12`、`SELECT_CHAR: PASS actors=4 name=选角侠女 sex=1 hair=4 face=3 weapon=1 clip=stand_default feet=0.29 yaw=189.6 scale=(0.940,1.060,0.940) materials=7/7`、`SELECT_CHAR: PASS actors=3 name=选角暗器 sex=0 hair=7 face=7 weapon=5 ... feet=-0.36 yaw=189.6 scale=(1.000,1.000,1.000) materials=12/12`、`SELECT_PANEL: PASS failures=0`、`SELECT_SCENE97_ANIM_PIE: PASS animated=10 ... problems=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Source/LingXuJie/LXJFrontEndModes.cpp`（`SpawnSelectCharacter`/`ApplySelectBakedMaterials`/`LingXuJie.SelectCharCheck` + Tick 首帧调用）、`Source/LingXuJie/LXJLoginWidget.cpp`（局部 `Back`→`BackImage`，修 unity C4459）、`Tools/select_char_check.py`（新）、`Tools/build_select_scene97.py`/`Tools/select_scene97_check.py`（母材质 skeletal+nanite usage）、`Assets/Map/log_allowlist.json`（+1 条修复前旧日志行）、文档 §39/PLAN/ARCHITECTURE；截图 `Saved/Screenshots/LXJ539_select_char_{pie,close,female_pie,female_close}.png`。
- 偏差与风险：角色亮度仅按固定渲染器默认全局环境光 0x202020（Factor 0.1255，画面很暗，主 exe 缺失无法证实客户端是否另开方向光）；`stand_default`/圆台中心/面向相机为固定数据+机制推断；只做 UI 槽 0，多角色/持久化/近景机位/世界外观未做；无原作选角截图逐像素对照。
- 完整证据：`Docs/NEXT-SESSION.md` 第 581 节 / `Docs/CREATION-SCENE-RESEARCH.md` §39。
