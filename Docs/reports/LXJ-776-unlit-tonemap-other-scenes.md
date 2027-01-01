# LXJ-776 · 身份开关推广到 L_CharSelect / L_CharMake 相机（同源 103 Unlit 场景）

> 原资产修改：`否`（只读参考 05/07、固定源 `103.stm/vcl` 贴图预测；只改 `Tools/build_creation_scene.py` / `Tools/select_scene_check.py` / `Source/LingXuJie/LXJCharMakePawn.cpp`；重建 `Content/Maps/L_CharSelect.umap`；Live Coding 编译；重烤 Shipping）
> 日期：2027-01-01　触发：`current.json` next_candidates 第 1 项（LXJ-775 D45 留下的同类同源项）
> 决策：`Docs/DECISIONS.md` D46（把 D45 的 6 个身份开关推广到另外两台 103 Unlit 场景相机）

## 1. 结论

1. **同源问题**：`L_CharSelect`（`SelectSceneCamera`）与 `L_CharMake`（`ALXJCharMakePawn::Camera`，C++ 构造函数创建）
   与 `L_Login` 共用同一套 103 Unlit 美术（`M_LZ_103C_*` arch / 地面 / props），两台相机此前仍是默认后处理
   （`ToneCurveAmount 1.0 / ExpandGamut 1.0 / BlueCorrection 0.6 / AutoExposureBias 1.0 / Bloom 0.675 / Vignette 0.4`）。
   室内暗部走 Filmic 趾部 ≈ 恒等（暗木像素本来就 ≈ 贴图），但中间调被抬高、发黄（例：L_CharSelect 楼梯木栏
   (232,157,46) → 改后 (194,109,35)；L_CharMake 柱子 (148,46,1) → (117,46,4)、地板 (162,86,9) → (120,68,14)）。
2. **改动**：
   - `Tools/build_creation_scene.py`：`LOGIN_CAMERA_PP_IDENTITY` 泛化为共享 `UNLIT_VIEW_PP_IDENTITY`（保留旧名别名）+
     新增 `apply_unlit_view_post_process(component)`；`build_login_camera()` 与 `build_select_camera()` 都调用（登录行为不变）；
     重建 `L_CharSelect`。
   - `Source/LingXuJie/LXJCharMakePawn.cpp`：构造函数给 `Camera->PostProcessSettings` 写同样 6 个 override
     （`bOverride_ToneCurveAmount/ToneCurveAmount=0`、`ExpandGamut=0`、`BlueCorrection=0`、`AutoExposureBias=0`、
     `BloomIntensity=0`、`VignetteIntensity=0`）；只改构造函数 → `Tools/live_compile.ps1` → `Live coding succeeded`。
   - `Tools/select_scene_check.py`：`SelectSceneCamera` 6 开关断言 + INFO `pp=6/6`；docstring 同步。
3. **实测**：
   - `select_scene_check` → `SELECT_SCENE: PASS failures=0 | ... actors=62`；`INFO ... pp=6/6`。
   - PIE 帧内读回：`SELECT_PP: PASS pp=6/6 actor=SelectSceneCamera`；`CHARMAKE_PP: PASS pp=6/6 pawn=LXJCharMakePawn
     cam=(3432.7,-1376.9,188.3) rot=(-8.72,-69.04) fov=44.39`。
   - `LXJ776_pie_select.png`（1,981,724 B）vs 改前 `LXJ770_pie_row0_selected.png`（同机位）：与参考 05 同口径
     （去 UMG 对话框区）平均 abs RGB 差 34.4 → **29.2**，灰度相关 0.110 → **0.128**；PIE 里固定源预测对照点
     `(700,700)` PIE (50,30,6) vs `103_floor00` tex (49,28,0)；(150,750) (39,21,6) vs (38,20,4)；(800,600) (57,32,6) vs (49,28,0)。
   - `LXJ776_pie_charmake.png`（1,804,198 B）vs 同 PIE 清掉 6 个 override 的对照 `LXJ776_pie_charmake_ab.png`
     （1,896,935 B）：整幅均值 (75.2,45.2,23.7) vs 旧 PP (84.6,45.6,22.8)，平均 abs 差 12.06；柱子 (117,46,4) vs (148,46,1)、
     地板 (120,68,14) vs (162,86,9)——旧 PP 中间调偏亮偏黄，身份管线回到固定源字节。
   - 回归：`LOGIN_SCENE: PASS ... actors=59 ... pp=6/6 ground_emissive=MaterialExpressionMultiply`；
     `CHARMAKE_SCENE: PASS failures=0`；`run_tests` 185/0；Shipping 重烤 `PACKAGE FRESH`（by 4.4 min）+ 真启动
     `LXJ776_packaged_login.png`（2,412,395 B；与 LXJ775 打包登录图平均差 0.80 = 花瓣动画相位）。
4. **归属**：原版事实/测量 = 参考 05/07、固定源 `tex×vcl` 预测、PIE 读回数值；新客户端自定义 = 6 个身份开关
   （与 LXJ-775 同口径，非参考拟合）；盲区 = 参考 05/07 含不同角色/装备/UI 状态，未做整幅相关；真 Shipping 内
   进入选角/创建画面未直接目视（沿 LXJ-770/LXJ-595 同口径）；`L_Character` 主游戏 lit 场景后处理未改。

## 2. 验证（命令 + 实测）

```bash
bash Tools/uepy.sh Tools/build_select_scene.py
# SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0 | ... actors=62 ; INFO anim=11/11 ... skel_mesh_ok=7/7 pp=6/6
bash Tools/uepy.sh Tools/login_scene_check.py      # LOGIN_SCENE: PASS failures=0 ... pp=6/6 ground_emissive=MaterialExpressionMultiply
bash Tools/uepy.sh Tools/charmake_scene_check.py   # CHARMAKE_SCENE: PASS failures=0
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1   # Live coding succeeded
py Saved/scratch/lxj776_select_pie.py
# SELECT_PP: PASS pp=6/6 actor=SelectSceneCamera ... ; SELECT_SHOT OK 1981724 bytes -> LXJ776_pie_select.png
py Saved/scratch/lxj776_charmake_ab_pie.py
# CHARMAKE_PP: PASS pp=6/6 pawn=LXJCharMakePawn ... ; A_SHOT OK 1804198 bytes -> LXJ776_pie_charmake.png ; CHARMAKE_AB_SHOT OK 1896935 bytes -> LXJ776_pie_charmake_ab.png
bash Tools/run_tests.sh                            # completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py                # PACKAGE FRESH ... (by 4.4 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ776_packaged_login.png   # SHOT ok bytes=2412395 ; exit=0
```

- 门禁记账：`Assets/Map/log_allowlist.json` 的 `Exporting collision geometry with too many triangles` 计数 26→30（本编辑器会话跨 LXJ-775/776 的建图保存 + PIE 关卡加载各加一行，属保存次数不是缺陷，按既有先例写明理由）。

对比脚本：`Saved/scratch/lxj775/cmp_select3.py`、`Saved/scratch/lxj775/cmp_charmake_ab.py`、`Saved/scratch/lxj775/raycast_charmake_sel.py`、`Saved/scratch/lxj775/cmp_pkg776.py`。

## 3. 盲区与下一步

- 盲区：参考 05/07 含不同角色/装备/UI（未做整幅像素相关）；真 Shipping 内选角/创建画面未直接目视；`L_Character`
  lit 场景不改；角色预览（lit PBR）在身份管线下的观感仅 PIE 目视确认（`LXJ776_pie_select.png` / `LXJ776_pie_charmake.png`）。
- 下一步候选：`select_scene_owner_visual_check`、`runtime_observation_owner_review`（需 owner）、`research_unblock_static`、
  `map17_prototype_upgrade`、`gameplay_dt_2026_retake`（需 owner）。
