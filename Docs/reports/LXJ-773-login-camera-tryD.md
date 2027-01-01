# LXJ-773 · 登录相机采纳 tryD（2026 基准标定重测）

> 原资产修改：`否`（只改 `Tools/build_creation_scene.py` 登录相机常量 / `Tools/login_scene_check.py` 期望 / `Tools/build_login_scene.py` docstring；重建 `Content/Maps/L_Login.umap`；重烤 Shipping）
> 日期：2027-01-01　触发：owner 2027-01-01「感觉不够精准，地面和花瓣动画相关的地方好像不对」→「同意，继续下一步」（LXJ-772 报告 §5 第 1 步）
> 决策：`Docs/DECISIONS.md` D43（修订 D42 相机数值）

## 1. 结论

- 参考 01（`Docs/reference/login_flow/01_server_list.png`；3D 视口 1434×742 @ (5,103)，窗口 1441×921）实测：
  - 匾 `103_door01`：162×55 px，中心 (710, 404.5)（3D 370×125 cm @ y −4400, z 923.5）
  - 门 `103_door00`：x 576..847（宽 271 px），门木底沿 row 812；地面自 row 814 起
  - 马腿底 row ≈807（旁证）
- 由匾+门标定（6 个量：eye/yaw/pitch/水平 FOV 中匾的宽/高/中心 + 门宽/门底行）拟合得 **tryD**：
  **eye (18983.19, −457.69, 215.29)、yaw −89.79、pitch 8.01、水平 FOV 44.09**。
- PIE 实拍 `Saved/Screenshots/LXJ772_tryD_landmark.png`（LXJ-772）读回（1440×900 渲染帧，参考目标平移 (−2,−23.5) 对齐）：
  匾 x 627..790（目标 627..788）、门 x 572..845（目标 574..845）、门底 row ≈786.5（目标 788.5）→ **残差 ≤2 px**；
  全图灰度相关 **0.558**（D42 tryC1 0.514、LXJ-589 tryB 0.350）。
- 视口安全：相机 y −457.7 在 103.hfl 地形内（UE y ≤ 0）；水平半角 22.05° 在天空 quad 平面（y −7846.9，深度 7389）半宽 2992 →
  x 15991..21975 ⊂ 15549.3..22394.6；16:10 竖直半角 14.2°，画面上沿仰角 22.2° → z 3231 < 4418.8。
- 保持：MaintainXFOV override、`constrain_aspect_ratio=False`、无后处理 override、无自造日光。

## 2. 改动

- `Tools/build_creation_scene.py`：`LOGIN_CAMERA_EYE=(18983.19,-457.69,215.29)`、`LOGIN_CAMERA_YAW=-89.79`、`LOGIN_CAMERA_PITCH=8.01`、`LOGIN_CAMERA_FOV=44.09`；注释改为 LXJ-773 实测标定与历史（LXJ-746/771 作废依据保留）。
- `Tools/login_scene_check.py`：`CAMERA_EYE`、`CAMERA_TARGET=(18986.82,-1447.93,354.64)`、`CAMERA_FOV=44.09`、docstring 同步。
- `Tools/build_login_scene.py` docstring 同步。
- 重建 `Content/Maps/L_Login.umap`（`bash Tools/uepy.sh Tools/build_login_scene.py`）。
- `Docs/DECISIONS.md` D43；覆盖矩阵 `M0.LOGIN.SCENE` evidence 追加。

## 3. 验证（命令 + 实测）

```bash
bash Tools/uepy.sh Tools/build_login_scene.py
# LOGIN_SCENE_BUILD: PASS (... camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=58
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20 props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62
py Saved/scratch/lxj773_pie_driver.py
# SHOT OK 2551006 bytes -> Saved/Screenshots/LXJ773_pie_login_1440.png ; 还原 L_Character 默认视角
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py
# PACKAGE FRESH ... (by 1.0 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ773_packaged_login.png
# SHOT ok bytes=2331861 ; exit=0
```

- 截图：PIE `Saved/Screenshots/LXJ773_pie_login_1440.png`（2,551,006 B）；真 Shipping `Saved/Screenshots/LXJ773_packaged_login.png`（2,331,861 B，含 UMG）。
- 收尾：`lxj773_pie_driver.py` 末尾已还原 L_Character + reset_view（`LXJ745_STATE world=/Game/Maps/L_Character.L_Character camera loc=(8950.0,-6200.0,3900.0) yaw=0.00 pitch=-2.00 game_world=None`）。
- 门禁：`bash Tools/run_tests.sh` → `completed=185 failed=0`；`bash Tools/log_scan.sh` → `RESULT: 0`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/replica_coverage.py --check` → PASS。

## 4. 归属与盲区

- **实测/测量**：参考 01 的匾/门/马腿像素读数；tryD 拟合与 PIE 实拍读回残差、相关度。
- **新客户端自定义**：tryD 相机数值（原版相机数值固定源仍无记录，`103.map` 无相机对象）；非原版运行时读数。
- **盲区**：仅用匾+门标定（马腿仅旁证）；树/灯笼/酒旗等未标定元素未逐一核对；参考为窗口截图（1441×921，3D 视口 1434×742），PIE 渲染帧 1440×900 的坐标换算按视口中心平移 (−2,−23.5) 处理（±1px）。
