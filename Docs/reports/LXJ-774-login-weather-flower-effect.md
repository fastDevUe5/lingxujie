# LXJ-774 · 登录天气花瓣层 `flower.chx`（固定源天气特效 → `L_Login` 相机挂载循环播放）

> 原资产修改：`否`（只读研究区 `extracted/Effect/flower.mod|anm`、`client/Resource/Client/WeatherEffect.bin`；新增 `Tools/prepare_flower_weather.py`；改 `Tools/build_creation_scene.py`、`Tools/login_scene_check.py`；新增资产 `SK_LZ_103_PROP_FLOWER_WEATHER` + `_Anim`；重建 `Content/Maps/L_Login.umap`；重烤 Shipping）
> 日期：2027-01-01　触发：owner 2027-01-01「同意，继续下一步」（LXJ-772 报告 §5 第 2 步）
> 决策：`Docs/DECISIONS.md` D44

## 1. 结论

- **固定源依据（原版事实）**：`Resource/Client/WeatherEffect.bin` 解码 = `Snow.chx\r\nflower.chx`（客户端天气特效表）；
  `Effect.pak` 的 `flower.chx` → `flower.mod`（34 个花瓣网格对象 f01..f36，46 顶点/片）+ `flower.anm`（150 键 @30fps = 4.97s 循环，
  物体级轨道，无骨骼）+ `flower00.dds`（与 `Map/flower00.dds` 同字节 `6ce55100…`）。LXJ-772 已证参考三张截图的空中花瓣是动画层（地面带静止、空中花瓣动）。
- **实现（新客户端消费端）**：`Tools/prepare_flower_weather.py` 复用 `prepare_103_prop_anim.build_model`（MAP_DIR 指到 `extracted/Effect`）
  导出 `Saved/FlowerWeather/gltf/flower_weather.gltf`（426,207 B，sha256 `2408d3c8…`，objects=34 joints=35 duration=4.9667s channels=63）；
  `build_creation_scene.py` 登录模式 `build_login_weather(camera)`：Interchange 导入得到 `SK_LZ_103_PROP_FLOWER_WEATHER` + `..._Anim`（材质槽绑到既有 Unlit 花瓣 MIC `/Game/Moxiang/M_LZ_103_PROP_FLOWER00`），
  生成 `SkeletalMeshActor` 标签 `LoginWeatherFlower`，**attach 到 `LoginSceneCamera`**，相机局部偏移 `(500, 0, −120)`（X 前 / Y 右 / Z 上），
  单节点循环播放（`saved_looping/saved_playing=True`，cast_shadow=False）。
- **归属**：特效资产/循环时长/34 片 = 原版事实；「挂相机 + 相机局部偏移 (500,0,−120) + 循环」= **新客户端自定义**（原版挂载逻辑在受保护 exe 内不可读；
  该偏移让 34 片花瓣体积（局部 x −265..188, y −229..190, z −160..440 cm）落在镜头前方约 3–7m、眼高附近，PIE 实测帧内 20 个关节点（含根）可见）。
- **残留差异（如实记录）**：我方花瓣偏白（PIE 采样 (236,225,228) / (240,190,199)，参考粉色 (243,176,185)）——与 LXJ-772 记录的地面/整幅偏亮同源（渲染 ≈ 贴图^(1/2.2) 的全局色调/曝光问题，未查明未改）；花瓣数量/尺寸与参考接近（参考 10–25px，我方 3–7m 处 5cm 花瓣约 12–30px）。

## 2. 改动

- `Tools/prepare_flower_weather.py`（新，纯标准库）：INPUT_SHA256 冻结 `flower.mod f1a1e8ea…`、`flower.anm dae60fac…`；输出 glTF + plan.json；`--verify` 重算比对。
- `Tools/build_creation_scene.py`：`WEATHER_FLOWER_STEM/GLTF/LABEL/MIC/RELATIVE` 常量；`build_login_weather(camera)`；`LOGIN_MODE` 分支调用并把 `weather=1` 纳入 `LOGIN_SCENE_BUILD` 判定；日志 `login weather: LoginWeatherFlower attached to LoginSceneCamera ...`。
- `Tools/login_scene_check.py`：新增 `LoginWeatherFlower` 断言（存在、attach 父 = `LoginSceneCamera`、世界位置 = 相机局部 (500,0,−120) 推算 ≤0.5cm、骨骼网格/动画资产路径、单节点、`saved_looping/saved_playing`、时长 4.9667±0.02、cast_shadow False、槽材质 = `M_LZ_103_PROP_FLOWER00`）；actor 数 58 → 59；INFO 增 `weather=...`。
- 新资产（Content，不入库）：`/Game/Moxiang/Skeletal/CharMakeProps/flower_weather/flower_weather/SkeletalMeshes/SK_LZ_103_PROP_FLOWER_WEATHER` 与 `..._Anim`。
- `Content/Maps/L_Login.umap` 重建；`Docs/DECISIONS.md` D44；覆盖矩阵 `M0.LOGIN.SCENE` evidence。

## 3. 验证（命令 + 实测）

```bash
py Tools/prepare_flower_weather.py
# FLOWER_WEATHER: WROTE Saved/FlowerWeather/gltf/flower_weather.gltf (426207 bytes) objects=34 joints=35 duration=4.9667s channels=63
py Tools/prepare_flower_weather.py --verify
# FLOWER_WEATHER: PASS objects=34 joints=35 duration=4.9667s channels=63 ...
bash Tools/uepy.sh Tools/build_login_scene.py
# login weather: LoginWeatherFlower attached to LoginSceneCamera anim=SK_LZ_103_PROP_FLOWER_WEATHER_Anim length=4.967s slots=1 changed=0 looping=True
# LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 weather=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=59
# INFO anim=11/11 static=25/25 prop_ok=36 mesh_ok=1/1 skel_mesh_ok=7/7 weather=LoginWeatherFlower(attached,loop)
bash Tools/uepy.sh Tools/select_scene_check.py     # SELECT_SCENE: PASS failures=0 ... actors=62
py Saved/scratch/lxj774_pie_driver.py
# phase2: WEATHER_PIE: PASS dt=1.78s pos 2.775 -> 4.560 (advanced=1.785) parent=LoginSceneCamera anim=SK_LZ_103_PROP_FLOWER_WEATHER_Anim mesh=SK_LZ_103_PROP_FLOWER_WEATHER playing=True looping=True problems=0
# SHOT OK 2555082 bytes -> Saved/Screenshots/LXJ774_pie_login_1440.png ; 还原 L_Character 默认视角
py Saved/scratch/lxj774_pie_probe_driver.py
# POSITIONS cam_loc=(18983,-458,215) joints=35 infront=35 inside=20 (f3 647,-126,-13 ... f35 326,117,32)
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py    # PACKAGE FRESH ... (by 1.9 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ774_packaged_login.png
# SHOT ok bytes=2334904 ; exit=0
```

- 截图：PIE `Saved/Screenshots/LXJ774_pie_login_1440.png`（2,555,082 B；局部放大 `Saved/scratch/lxj772/lxj774_crop_center.png` 可见屋顶/墙前花瓣）；真 Shipping `Saved/Screenshots/LXJ774_packaged_login.png`（2,334,904 B，含 UMG，树/屋顶/墙前可见漂浮花瓣）。
- 门禁：`run_tests` 185/0；`log_scan RESULT: 0`；`audit_tooling RESULT: clean`；`preflight PREFLIGHT: ready`；`replica_coverage --check` PASS。

## 4. 盲区

- 原版 `flower.chx` 的挂载点/跟随方式/是否随机相位在受保护 exe 内，不可读 → 挂相机与偏移 (500,0,−120) 是新客户端选择；
- 花瓣偏白属全局偏亮问题（与地面同源，未查明）；
- 未与参考逐帧对齐相位/数量（参考截图时刻不同，相位不可比）；
- 只在 1440×900 下看过取景。
