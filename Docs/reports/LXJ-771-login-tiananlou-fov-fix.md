# LXJ-771 · 登录场景天安楼背景按逆向几何复核 + 登录相机 FOV 语义修正

> 原资产修改：`否`（只读固定源 103 / 2026 基准参考图；写工程 `Tools/`、`Content/Maps/L_Login.umap`、`Docs/`）
> 日期：2027-01-01　任务卡：`Docs/tasks/LXJ-771.md`　触发：owner 2027-01-01「很好，登录场景背景的天安楼相关场景也看下，要严格按原作逆向可靠事实为依据复刻」
> 决策：`Docs/DECISIONS.md` D42

## 1. 结论

1. **当前登录画面是坏的（LXJ-746 引入的消费端 bug）**：LXJ-746 的相机推导写的是「**竖直** FOV 40°（16:10）」，
   但实现把 `40` 直接写进 `UCameraComponent::FieldOfView`。UE 里 `FieldOfView` 是**水平** FOV
   （`Engine/Source/Runtime/Engine/Classes/Camera/CameraComponent.h:37-44`：*The horizontal field of view (in
   degrees) in perspective mode*；投影路径 `Engine/Source/Runtime/Engine/Private/Camera/CameraStackTypes.cpp:321-341`），
   而引擎默认 `BaseEngine.ini [/Script/Engine.LocalPlayer] AspectRatioAxisConstraint=AspectRatio_MaintainYFOV` +
   `CameraComponent` 默认 `AspectRatio=1.777778`（16:9）会把 40 解释为：竖直半角 `atan(tan20°/1.7778)=11.57°`
   （VFOV 23.1°）、16:10 屏幕水平半角 `atan(tan11.57°×1.6)=18.13°`（HFOV 36.3°）。
   结果：天安楼屋顶被上边裁掉、两翼被左右裁掉、看不到天空（`LXJ746_pie_login_1440.png`、`LXJ751_packaged_login.png` 实测）。
2. **按推导的竖直 40° 正确实装后也不成立（与提取几何冲突）**：16:10 水平 60.42° 时整幅超出提取场景自己的边界——
   ① 相机 `y=712` 在 `103.hfl` 地形之外（地形覆盖 UE y ≤ 0），画面底部一条黑带；
   ② 画面左右超出 `sky_creation00` 天空 quad（x 15549.3..22394.6、z −199.5..4418.8 @ y −7846.9），两侧黑条
   （`LXJ771` 首版 PIE 截图）。→ LXJ-746 的「几何推导相机位置」与提取数据不一致，作废。
3. **采用的相机（D42）**：2026 基准参考截图测量（LXJ-589 六点求解：高度 419、距门板平面 4079 cm、
   pitch +5.916°、水平 FOV 50.65°），**按提取轴心重定心**：x=18972（`sky_creation00` quad 与正门中心）、yaw −90。
   该相机：y=−897 在 103.hfl 地形内、整幅落在天空 quad 内（四角无黑边）、天安楼整栋在画面内；
   与 2026 基准参考 01 的取景一致（见 §3 实测对比）。FOV 用 `override_aspect_ratio_axis_constraint=True` +
   `AspectRatio_MaintainXFOV` 显式钉成水平 FOV。

## 2. 逆向 / 引擎事实

| 项 | 事实 | 出处 |
| --- | --- | --- |
| 103 无相机记录 | `103.map` 只有 `GX_OBJECT 36 / GX_LIGHT 0 / GX_TRIGGER 0`，无相机字段；无 camera.cfg（CN2025/2026 均无，pak 清单零命中） | `Assets/Map/103.map` / 研究区 pak 清单 |
| 地形覆盖 | `103.hfl` 1024×1024 格覆盖地图 x/z 0..51200 → UE x 0..51200、y −51200..0（相机 y=712 在地形外） | `103.hfl` / 场景构建 `MX_LZ_103_TERRAIN`；LXJ771 首版截图底部黑带 y≈0 |
| 天空 backdrop | `sky_creation00`：单竖直 quad，x 15549.3..22394.6（半宽 3422.65）、z −199.5..4418.8、y −7846.9 | `Assets/Map/scene103/103_arch_colors.json` bounds |
| 天安楼几何 | `103_house00` x 16425.0..21538.6、y −6818..−3675.7、z −5.2..1699.8；`103_door00` x 18625..19317.8、y −4976.2、z 1..736.6；`103_door01`（匾额）x 18786..19157、z 860..986 | 同上 |
| 路缘 | `58_event_wall01` x 18732..19229、y −3198..+137、z −9.5..10.9（相机在 y=−897 时在路缘跨度内，不抢前景；y=712 时整条 V 形路缘抢镜） | 同上 bounds；LXJ746 截图 |
| UE FOV 语义 | `UCameraComponent::FieldOfView` = 水平 FOV（除非约束改为 MaintainYFOV）；`BaseEngine.ini [LocalPlayer] AspectRatioAxisConstraint=AspectRatio_MaintainYFOV`（默认）、`CameraComponent` 默认 `AspectRatio=1.777778` | `CameraComponent.h:37-44`、`CameraStackTypes.cpp:284-341`、`BaseEngine.ini:2899-2900`、`CameraComponent.cpp:78-90` |
| 2026 基准参考 | `Docs/reference/login_flow/01_server_list.png`（1441×921，Windows 标题栏 32px；LXJ-589 六点求解出拍屏相机：eye(19621.267,−896.823,419.001) yaw −98.946 pitch 5.916 FOV 50.648，残差 ≤4 px） | `Saved/scratch/lxj589_fit_login2.py` |

## 3. 候选相机 PIE 渲染对比（实测）

实验脚本：`Saved/scratch/lxj771_set_test_cam.py` + `lxj771_try_cam.py`（不保存关卡，PIE 1440×900 HighResShot）。
与参考 01 内容区（(0,32)-(1441,921) 缩放 1440×900）的灰度归一化相关度（144×90，±6 格平移取最大）：

| 候选 | eye / yaw / pitch / FOV | 画面 | 相关度 | 备注 |
| --- | --- | --- | --- | --- |
| LXJ-746 现状（`LXJ746_pie_login_1440.png`） | (18972,712,170) / −90 / 0 / 水平 40°（默认约束→实际 VFOV 23.1） | 屋顶与两翼被裁、无天空 | −0.113 | 当前包里的坏画面 |
| 修正版竖直 40（首版 `LXJ771_pie`） | 同上 / 水平 60.43° + MaintainXFOV | 整栋可见但左右/底部黑边 | 0.114 | 暴露地形/sky quad 不一致 |
| tryA（sky-quad 中心对齐推导） | (18972,−1347,170) / −90 / +15.0 / VFOV 36.4（HFOV 55.49） | 构图接近但底边切到台基、顶角黑三角（quad 角不足） | 0.448 | 需假设 quad 恰好填满取景，角上不成立 |
| tryB（LXJ-589 拟合原样） | (19621.267,−896.823,419.001) / −98.946 / 5.916 / HFOV 50.65 | 构图接近参考；左上角黑楔（离轴 + 未拉伸天空 quad 覆盖不到） | 0.350 | 离轴解 |
| **tryC1（采用，D42）** | **(18972,−897,419) / −90 / 5.916 / HFOV 50.65 + MaintainXFOV** | 整幅无黑边、天安楼居中完整、天空/云/树/酒旗/木车/马/墙齐 | **0.502** | 轴心 = 提取几何中心 |
| 旧构建（`LXJ745_pie_login_1440.png`） | 拟合相机 + 默认约束（实际 HFOV 46.1）+ 天空 quad ×1.25 + 太阳 | 接近参考 | 0.339 | 当日靠 ×1.25 拉伸天空 quad 遮盖 |

## 4. 改动

- `Tools/build_creation_scene.py`：`LOGIN_CAMERA_EYE=(18972,-897,419)`、`LOGIN_CAMERA_PITCH=5.916`、
  `LOGIN_CAMERA_YAW=-90`、`LOGIN_CAMERA_FOV=50.65`（水平 FOV）；`build_login_camera` 设
  `override_aspect_ratio_axis_constraint=True` + `aspect_ratio_axis_constraint=ASPECT_RATIO_MAINTAIN_XFOV`；
  注释写明引擎语义出处与 LXJ-746 相机被否的两条提取数据依据（地形 y≤0、sky quad 范围）。
- `Tools/login_scene_check.py`：相机期望改为 (18972,−897,419) / pitch 5.916 / 水平 FOV 50.65，校验
  `override_aspect_ratio_axis_constraint=True` 且 `aspect_ratio_axis_constraint=MaintainXFOV`。
- `Tools/build_login_scene.py` docstring 同步。
- `Content/Maps/L_Login.umap`：`bash Tools/uepy.sh Tools/build_login_scene.py` 重建（20 arch + 36 道具 + 地形 + 相机，无灯光）。
- `Docs/DECISIONS.md` D42。

## 5. 验证（命令 + 实测）

```bash
bash Tools/uepy.sh Tools/build_login_scene.py
# ... login camera LoginSceneCamera at (18972, -897, 419) yaw -90.0 pitch 5.92 hfov 50.65 maintain_xfov auto_activate=True
# LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=58
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py
# PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 1.1 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ771_packaged_login.png
# SHOT ok bytes=2335409 ... exit=0
bash Tools/run_tests.sh        # completed=185 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh         # RESULT: 0 problem(s) worth reading
py Tools/preflight.py          # PREFLIGHT: ready
```

- PIE HighResShot（`Saved/scratch/lxj771_pie_driver.py`，载 L_Login → PIE floating → HighResShot 1440×900 → StopPIE →
  `lxj745_restore.py` 载回 L_Character + `Tools/reset_view.py`；LXJ745_STATE world=L_Character camera (8950,-6200,3900) yaw 0 pitch -2）：
  最终图 `Saved/Screenshots/LXJ771_pie_login_1440.png`（2,556,462 B，四角非黑：左上 (36,144,228) 天空、右下 (188,177,167) 地面）。
- 真启动 Shipping（`lxj797_ship_autoshot.ps1`，`-LXJAutoShot` 引擎内截图含 UMG）：`Saved/Screenshots/LXJ771_packaged_login.png`
  （1440×900，2,335,409 B）——天安楼居中完整、天空在上、服务器列表对话框叠加，与参考 01 取景一致。
- 对比拼图：`LXJ771_cmp_ref_vs_tryA.png` / `LXJ771_cmp_ref_vs_tryB.png` / `LXJ771_cmp_ref_vs_tryC1.png`。

## 6. 覆盖范围与盲区

- 覆盖：登录相机 FOV 语义（引擎源码 + 默认配置）→ builder 常量/约束 → L_Login 读回（`LOGIN_SCENE: PASS`）→ PIE 与真 Shipping
  截图；103 arch 20/20、道具 36/36、地形、0 灯光、选角场景回归（`SELECT_SCENE: PASS`）。
- 盲区：原版登录相机数值/视场固定源无记录；本卡采用的相机是 2026 基准参考截图测量（LXJ-589）+ 提取轴心重定心（x=18972、yaw −90），
  属「2026 基准观测 + 提取几何」而非原版运行时读数；与参考残留差异（103 地面贴图粉色 vs 参考浅灰、飘落花瓣缺失、色调）是此前已登记的
  固定源/版本差异，本卡未动；LXJ-746 的 PP 去拟合（无后处理 override）与无自理日光保持。
