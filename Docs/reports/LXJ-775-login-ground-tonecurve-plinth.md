# LXJ-775 · 登录场景整幅偏亮收口（相机后处理身份开关）+ 地面材质复位 + 石台沿带只读归因

> 原资产修改：`否`（只读研究区 `extracted/Map/103.stm|103.vcl`、`Assets/Moxiang/ue_import/textures/103_*.png`、参考 01、2026 已装 `C:\MoyoI\新墨香\Image\2D|InterfaceScript` 只读清单与只读缩略；只改建 `L_Login` 相机后处理 / 地面材质重建 / 读回断言；重建 `L_Login.umap` + `M_LZ_103_GroundTile.uasset`（清除 2027-01-01 16:40 未提交实验的 `Power(2.2)`）；重烤 Shipping）
> 日期：2027-01-01　触发：`current.json` next_candidates 第 1 项（owner 2027-01-01「感觉不够精准，地面和花瓣动画相关的地方好像不对」的剩余项，LXJ-772 §5 第 3 步）
> 决策：`Docs/DECISIONS.md` D45（修订 D42/D43“无后处理 override”的写法为“身份开关 override”）

## 1. 结论

1. **整幅偏亮根因（归因到消费端后处理，不是贴图/材质槽/几何）**：`L_Login` 全部内容为 Unlit 自发光，emissive 已按固定源挂上贴图颜色
   （`M_LZ_103C_ARCH_Baked`：`Emissive = pow(pow(BaseTex,1/2.2)*VC,2.2)`；地面 `M_LZ_103_GroundTile`：sRGB 贴图线性 × shade→Emissive；
   道具/花瓣 `M_LZ_103_PROP_UNLIT[_MASKED]`：BaseTex→Emissive）。UE 默认后处理再套 Filmic 色调映射
   （`Scene.cpp:436-449` 默认 `FilmSlope 0.88 / FilmToe 0.55 / FilmShoulder 0.26 / ExpandGamut 1.0 / BlueCorrection 0.6 / BloomIntensity 0.675 /
   VignetteIntensity 0.4`）并在固定曝光上叠默认 `AutoExposureBias 1.0`（`SceneView.cpp` `r.DefaultFeature.AutoExposure.Bias` 默认 1.0；
   `PostProcessEyeAdaptation.cpp` `2^bias` = +1 stop ×2），把整幅提亮、去饱和。
   **固定源 / 参考校验**（射线投到 `103.stm` 再按 registry UV 方向采样固定源贴图 × VCL）：参考 01 的像素 ≈ 固定源 `tex×vcl` 字节：
   门木 (650,650) 参考 (132,20,8) = 贴图 (132,20,8)；门木 (700,700) 参考 (173,89,24) vs 贴图 (184,97,30)；墙 (150,700) 参考 (236,219,188) vs (230,219,181)；
   窗格 (450,700) 参考 (151,76,24) vs (151,77,27)；红牌 (630,640) 参考 (127,28,11) vs (123,20,8)。旧渲染则是 `tex^(1/2.2)`（门木 (650,650) (178,17,10)→新 (132,23,8)）。
2. **修正（官方身份开关，不是参考拟合）**：`Tools/build_creation_scene.py` 新增 `LOGIN_CAMERA_PP_IDENTITY`，在 `build_login_camera()` 写入相机
   `PostProcessSettings` 6 个开关：`ToneCurveAmount=0` + `ExpandGamut=0`（`Scene.h:1592` 官方说明“Set ToneCurveAmount and ExpandGamut to 0.0 to
   fully disable tone curve”）、`BlueCorrection=0`（`ComputeFilmColorNoGamma` 对 BlueCorrect/BlueCorrectInv 同权重 lerp，曲线关掉后不是恒等对）、
   `AutoExposureBias=0.0`（去掉固定曝光上默认 +1 stop ×2；`MinWhitePointLuminance=1` 时 `FixedExposure=2^bias`）、`BloomIntensity=0`、`VignetteIntensity=0`
   （原版 D3D8 固定管线没有这三样）。LXJ-589 的拟合 override（`override_white_temp` / `override_color_saturation`）仍保持 False。
   `Tools/login_scene_check.py` 断言同步：2 个拟合 override 仍 False + 6 个身份开关 True/0 + `pp=6/6`，并新增 `ground_emissive=MaterialExpressionMultiply`。
3. **实测结果（PIE `Saved/Screenshots/LXJ775_pie_login_1440.png` 2,653,245 B；真 Shipping `Saved/Screenshots/LXJ775_packaged_login.png` 2,417,716 B）**：

   | 项目 | 参考 01（client 帧） | 改前（LXJ-773 PIE） | 改后（LXJ-775 PIE） |
   | --- | --- | --- | --- |
   | 门木 (700,700) | (173,89,24) | (227,138,31) | (173,90,24) |
   | 门木 (650,650) | (132,20,8) | (178,17,10) | (132,23,8) |
   | 墙 (150,700) | (236,219,188) | (228,223,211) | (233,215,181) |
   | 窗格 (450,700) | (151,76,24) | (181,86,20) | (132,65,18)（±1px 落栅条，贴图预测 (151,77,27)） |
   | 天空 (150,150) | (61,141,255) | (119,201,235) | (79,158,255) |
   | 地面带均值 rows 830–880 | (183.9,156.4,147.3) | (207.1,193.8,187.3) | (180.0,155.5,146.7)（floor01 均值 (179,155,147)） |
   | 空中花瓣粉均值 | (222,174,179) | (223,174,196)（231 px 达标） | (221,173,184)（7127 px 达标） |
   | UMG-free 区灰度相关 | — | 0.7166 | **0.7301** |
   | UMG-free 区平均 abs RGB 差 | — | 41.8 | **30.5** |
   | UMG-free 区均值 | (146.2,125.8,113.7) | (181.7,154.9,127.1) | (153.3,127.7,110.9) |

   真 Shipping 同口径（`LXJ775_packaged_login.png` vs 改前 `LXJ774_packaged_login.png`）：灰度相关 **0.7321** vs 0.7172，平均 abs RGB 差 **30.4** vs 41.8；
   Shipping 地面带 rows 806–822 采样 (163..210, 150..165, 141..159) 与参考带 (183,156,147) 同量级。
4. **地面材质复位（清掉未提交实验状态）**：`Content/Moxiang/M_LZ_103_GroundTile.uasset` 在 2027-01-01 16:40 被一次**未提交实验**改成
   `Emissive ← Power(Multiply, 2.2)`（脚本已回退、资产未回退；`ground_shading_ok` 只查 `MSM_UNLIT + Emissive != None` 所以放过了它）。
   修：`Tools/replica_map_materials.py` `ground_shading_ok` 在 `want_unlit` 时要求 Emissive 输入节点类 = `MaterialExpressionMultiply`；
   `Tools/build_charmake_ground.py` 先 reload builder 模块（编辑器内缓存旧模块导致第一次 `created=0` 没重建）；
   重建后 `FIX_GROUND_MATERIAL` + `CREATED_GROUND_MATERIAL` + `GROUND_BUILD: PASS`（material created=1），回读 `ground_emissive=MaterialExpressionMultiply`。
5. **掠射角地面 mip/过滤：保持现状，不调**。改后地面就是固定源 `Tile_103_floor01`（64×64，200cm 格）按显式导数走 mip：砖缝压成横纹、花瓣成软斑，
   均值与参考带一致（180,155,147 vs 183.9,156.4,147.3）。但参考带的花瓣是**清晰、10–40px、不规则**的粉色花瓣形，与固定源 floor01 平铺相关 ≈0
   （LXJ-772 8 变换×16 相位 max 0.023；本次新渲染 vs 参考白粉差相关 −0.017..+0.011），且 200cm tile 在掠射下屏幕高只 ~6px，任何 mip/过滤都不可能把
   64×64 tile 变成 5–10px 高的清晰花瓣 → 属**2026 美术差异**（2026 只读 `Image/2D` 新增 `flower_soft_atlas.tga` 1024×256 4×16 粉色花瓣软粒子图集、
   `leaf/firefly/snow_soft_atlas`、`Weather_buff.png`）。固定源无此花瓣图；按 AGENTS 不造替身、不靠调过滤硬凑。
6. **全宽石台沿带：固定源无此浅灰石台（只读归因，未查明 2026 是否新增；不造替身）**。参考 01 底部浅暖灰石台沿（client y≈786.5..794.5，在墙脚/门基座前、
   遮住草卡下沿与车木轮底，界内 x≈18550..19800 等，颜色 (184,177,150)..(209,202,181)，G−B≈25 与地面 G−B≈6 明显不同）对应像素按 tryD 相机射线投到
   固定源 `103.stm` 命中：`Object2225`/`Object2361`（`103_pillar01` 低平台，x 19396..19811 / 18125..18540，y −4563..−4993，z 1..18.4；UV 采样
   `103_pillar01.tga` 深棕木 (90,45,16)/(115,57,16)）、`Object663`（`store_02` 低盒，z 2..3，贴图 (49,49,33)）、草卡（`103_daco00` 贴图）。
   我方渲染同像素 (100,33,8)/(79,20,2) 等深棕，参考为浅灰石。→ **固定源（CN2025）无此浅灰石台几何/贴图**；2026 `Map.pak` 仍被 `MHClient-Connect.exe`
   独占锁标 `blocked`（不绕过），无法核对是否 2026 新增/换贴图 → **未查明**。
   2026 只读检查：`Image/2D` 149 个文件 vs CN2025 127 个，2026 独有 22 项（`flower/leaf/firefly/snow_soft_atlas`、`Weather_buff.png`、`Title10-12`、`title_my_14-19`、
   `11..14.tif`、`4_2.tif`、`9.tif`、`Item_31.tif`、`npc_job_mark.tif`）；缩略查看 `4_2.tif`/`9.tif` 是深蓝 UI 面板图集、`Title*` 是称号图，**无石台条带**；
   `Image/InterfaceScript` 220→262 个，2026 独有 42 个（活动/对话框类 `*_N`/`MainEvent`/`LoginNoticeWebPage_N` 等），未见登录前景石条引用。

## 2. 改动清单

- `Tools/build_creation_scene.py`：`LOGIN_CAMERA_PP_IDENTITY`（6 组开关）+ `build_login_camera()` 写入相机 PP + 注释；`build_login_camera` docstring 同步。
- `Tools/login_scene_check.py`：相机 PP 断言改为「`override_white_temp`/`override_color_saturation` 仍 False + 6 个身份开关 True 且值 0」；
  新增地面材质 `MP_EMISSIVE_COLOR` 输入节点类检查；INFO 行追加 `pp=6/6 ground_emissive=MaterialExpressionMultiply`；docstring 同步。
- `Tools/replica_map_materials.py`：`ground_shading_ok` want_unlit 分支要求 emissive 节点类 `MaterialExpressionMultiply`。
- `Tools/build_charmake_ground.py`：`importlib.reload` 已加载的 `replica_map_materials` / `prepare_103_ground`（编辑器内缓存模块）。
- `Tools/build_login_scene.py`：docstring 同步（相机 PP 只剩 LXJ-775 身份开关）。
- 资产（不入库）：重建 `Content/Moxiang/M_LZ_103_GroundTile.uasset`、`Content/Maps/L_Login.umap`（并 `build_charmake_ground.py` 重存 `L_CharMake.umap` 的同材质引用）；重烤 Shipping。
- 文档：本报告、`Docs/DECISIONS.md` D45、`Docs/tasks/LXJ-775.md`、覆盖矩阵 `M0.LOGIN.SCENE` evidence、`Docs/NEXT-SESSION.md` 新节、`Docs/workflow/current.json`。

## 3. 归属

- **原版事实**：固定源 `103.stm/103.vcl/103_*.tga|dds`、参考 01 像素读数；参考像素 ≈ 固定源 `tex×vcl`（测量）；`103_pillar01` 低平台在固定源是深棕木贴图；
  2026 只读 `Image/2D`/`InterfaceScript` 文件清单与 2026 独有 22+42 项。
- **测量 / 推断**：UE 默认后处理（Filmic 曲线 + 默认 bias 1.0 ×2、ExpandGamut、BlueCorrection、Bloom、Vignette）是我方整幅偏亮的根因（引擎源码 + 改前/改后 PIE 对照）；
  “关闭后处理 = 身份显示”是我方消费端选择（引擎官方开关，非原版读数）。
- **新客户端自定义**：`LOGIN_CAMERA_PP_IDENTITY` 6 开关；`ground_shading_ok` 节点检查；不调地面过滤、不造石台替身。
- **未查明**：参考浅灰石台沿带 / 参考地面清晰花瓣的 2026 来源（2026 `Map.pak` blocked）；`L_CharMake`/`L_CharSelect` 同源默认 filmic 偏亮（未改，列 next_candidates）。

## 4. 验证（命令 + 实测）

```bash
bash Tools/uepy.sh Tools/build_charmake_ground.py
# GROUND_BUILD: PASS（material created=0 已是读回状态；首次重建经 reload 脚本 created=1 + FIX_GROUND_MATERIAL）
bash Tools/uepy.sh Tools/build_login_scene.py
# LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 weather=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 | ... actors=59
# INFO anim=11/11 static=25/25 prop_ok=36 mesh_ok=1/1 skel_mesh_ok=7/7 weather=LoginWeatherFlower(attached,loop) pp=6/6 ground_emissive=MaterialExpressionMultiply
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0 | ... actors=62
bash Tools/uepy.sh Tools/charmake_scene_check.py
# CHARMAKE_SCENE: PASS failures=0
py Saved/scratch/lxj775_pie_driver.py
# SHOT OK 2653245 bytes -> Saved/Screenshots/LXJ775_pie_login_1440.png ; 末尾还原 L_Character 默认视角
PYTHONPATH=Saved/scratch/pylibs "/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/ThirdParty/Python3/Win64/python.exe" Saved/scratch/lxj775/compare_ref.py
# gray corr vs ref: new 0.7301 old 0.7166 ; mean abs RGB diff vs ref: new 30.5 old 41.8
bash Tools/run_tests.sh          # completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py   # PACKAGE FRESH ... (by 2.4 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ775_packaged_login.png
# SHOT ok bytes=2417716 ; exit=0
PYTHONPATH=Saved/scratch/pylibs "/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/ThirdParty/Python3/Win64/python.exe" Saved/scratch/lxj775/compare_pkg.py
# packaged NEW vs ref: corr 0.7321 meanabs 30.4 ; packaged OLD: corr 0.7172 meanabs 41.8
```

## 5. 盲区与下一步

- 盲区：2026 `Map.pak` blocked → 石台沿带与花瓣图是否为 2026 新增/换贴图不可核对；地面 tile 只有固定源 floor01（64×64）可用；
  `L_CharMake` / `L_CharSelect` 两台相机仍用默认 filmic（同类同源偏亮未改）；地面 `shade<1` 区域（非登录可见区，如室内）的 gamma 约定未动；
  仅 1440×900 取景；PIE 截图为 HighResShot（无 UMG），真 Shipping 截图含 UMG。
- 下一步候选：`unlit_tonemap_other_scenes`（L_CharMake/L_CharSelect 同源偏亮，各自参考 05/07/08 复核后改）、`select_scene_owner_visual_check`、
  `runtime_observation_owner_review`（需 owner）、`research_unblock_static`、`map17_prototype_upgrade`、`gameplay_dt_2026_retake`（需 owner）。
