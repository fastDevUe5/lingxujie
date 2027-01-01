# LXJ-787 · 选角/建角场景偏暗偏冷 + 建角取景残差：103 arch UV-V 方向整类复核（6 组 flip_v→raw）+ 建角相机 SIFT+PnP 重解 + 昼光/雾校准

> 原资产修改：`否`（只读固定源 CN2025 `103.stm/103.vcl/103_*.dds`、只读 2026 基准参考 `Docs/reference/login_flow/0{1,5,7,8}_*.png` 与对齐副本 `Saved/scratch/owner0101/ref_0{5,7,8}_1440.png`；只改工程 Source/Tools/Docs 并重导工程内 glTF/UE 资产（`SM_LZ_103C_*` 6 个）与重建工程关卡 `L_CharMake/L_CharSelect/L_Login`，原包/原资产未动）。
> 日期：2027-01-02　触发：`current.json` next_candidates 第 1 项「`charmake_select_scene_light`：选角/建角场景偏暗偏冷（p90 68/69 vs 83/88）+ 建角侧相机/取景残差未修」。
> 任务卡：`Docs/tasks/LXJ-787.md`；相关：LXJ-775/776（身份后处理）、LXJ-779/780（审计/外观）、LXJ-784（选角相机 PnP）、LXJ-786。

## 0. 结论

1. **「偏暗偏冷」第一根因 = 103 arch UV-V 方向登记错误（导入器/材质绑定侧）**：`103_floor00 / 103_floor01 / 103_wall01 / 103_wall02 / wall_inn_04 / store_02` 六组仍按 `flip_v`（v→1−v）采样，而 2026 基准参考（01/05/07/08）逐像素匹配的是 **raw STM UV**。改 raw 后，固定源 `103.stm` 射线预测（tex×vcl）与参考的逐像素中位误差：**选角 ref05 10.6→2.3 px**（agree ratio 0.991/0.99/0.967）、**建角 ref07 10.6→2.8 px**（agree ratio 0.998/0.996/1.004、bias −0.1/−0.2/0.0）、ref08 3.0 px。最显眼的差是客栈木地板：flip_v 采到 `103_floor00.dds` 的暗影半边（ours [33,16,0]），raw 采到亮木纹半边（raw 预测 [81,45,0]）= 参考 [81,45,2]。改 `RAW_UV_SLUGS`（10→16）+ 登记表 20 组逐组参考证据 → 重导 6 个 `SM_LZ_103C_*` → 重建三张 103 场景。
2. **建角相机重解（SIFT+PnP）**：以 LXJ-780 真 Shipping 截图在实测运行时投影（FieldOfView 44.39 经 MaintainYFOV × 相机 16:9 AspectRatio 折成有效 HFOV 40.326）下反投 `103.stm`，对参考 07/08 独立稳健 LS：ref07 eye (3426.68,−1475.14,150.78) yaw −66.120 pitch −5.896 hfov 44.947（162/393 内点，中位 0.43 px），ref08 (3426.62,−1475.14,150.69) yaw −66.114 pitch −5.928 hfov 44.959（169/367，0.39 px）→ 取 **eye (3426.65,−1475.14,150.73)、yaw −66.117、pitch −5.912、HFOV 44.953（MaintainXFOV）**。旧 C++ 值 (3432.67,−1376.95,188.33)/−69.04/−8.724/44.39（无 AspectRatioAxisConstraint override，MaintainYFOV 下有效 40.326°）对 ref07 预测中位 17.0 px（解值 2.8）。`ALXJCharMakePawn` 改为新机位 + `bOverrideAspectRatioAxisConstraint=true, AspectRatio_MaintainXFOV`、`FieldOfView 44.953`；`CHARMAKE_CAMERA_*`、GameMode Orbit 值/注释同步。方法校验：对选角 ref05 用 LXJ-786 截图反解回 (1857.86,−936.64,360.25)/−68.323/−15.031/44.982 ≈ LXJ-784 值（±1.5 cm、0.03°）。
3. **角色站位随新相机重投影**：参考角色地面根点用 SIFT 角色仿射（ours→ref07：scale 1.020、rot −2.10°、49 内点）把我们的地面根像素 (700.5,799.1) 映到 ref (716.3,782.5)，再沿解相机反投 z=0 → **CHAR_SPOT (3628.7,−1934.1,0)**（原 (3625,−1895)；到 103.stm 家具最小 2D 距离 35.9 cm）；`charmake_scene_check.SPOT` 同步。
4. **雾蓝偏**：我们的 `HeightFog`（density 0.004、inscattering (0.55,0.66,0.85)）给 arch 加了 +3～+5 蓝（raw 修后 ours−pred = +0.02/+0.45/+3.06），参考 bias ≈ 0（−0.1/−0.2/0.0）→ **fog density 0**（保留 actor，select_scene_check 计 4 个昼光 actor）；修后 arch bias −0.51/−1.33/−1.32，背景（去角色）灰度相关 0.8626→**0.9583**、meanabs 4.7→**3.4**。
5. **角色受光（daylight 是自造灯组，只照角色）**：原 rig（Sun yaw 35 pitch −42 / 7.5 lux / 投影阴影 + 蓝 SkyLight + SkyAtmosphere）在室内被 Unlit arch 遮住阳光（无阴影贴图的固定源客户端不存在这种遮挡），角色只吃到蓝色天光捕获 → 暗且冷，亮度 ≈ 参考 0.35×（推断角色均值 ours (52,36,28) vs ref (144,107,83)）。参考 07 角色像素分布（p50 (136,87,61)/p90 (230,197,159)）≈ KINRIN 贴图字节分布（p50 (144,103,77)/p90 (219,180,160)），说明原作角色近「烘焙平光/贴图直出」。改 `build_daylight`：Sun 转向两台场景相机方向（yaw −67.2 pitch −10.5）、`cast_shadows False`、`atmosphere_sun_light False`（天光捕获变黑、无蓝环境光）、强度按参考角色像素校准 **6.0 lux**（7.5→45/3.75→64/1.25→27.4→33→28→9.0→6.5→6.0 逐档实测，见 §3）。终值：PIE 角色均值 ours (140.2,103.1,72.7) vs ref (136.7,101.4,78.5)（比值 1.026/1.017/0.926）；整幅掩码相关 **0.7093**、meanabs **11.9**（原 0.288/31.1）、p50/p90 50/109 vs ref 50/108。
6. **Shipping 重烤真启动（PACKAGE FRESH by 6.1 min）**：建角男/女 `LXJ787_ship_charmake[_female].png` 掩码灰度相关 **0.7309 / 0.7328**（原 0.288）、meanabs 11.7/11.5（原 31.1）、均值 ours (88.9,52.8,23.7) vs ref (85.9,51.4,24.1)、p50/p90 50/115 vs 50/108、最佳平移 (0,0)；SIFT ship↔ref07 2141 匹配 1630 内点、scale 1.0005、rot 0.03°、shift (−0.1,−0.6) px、中位 0.68 px（旧相机 ~10 px 级偏移）。选角 `LXJ787_ship_select.png` 掩码相关 0.6793（原 0.5155）、meanabs 13.7（原 19.5）、平移 (0,0)；SIFT vs orig5：1793 匹配 **1581 内点**（原 978/759）、scale 0.9932、rot −0.01°、中位 0.33 px；底条左下白字 0 px（3 张）。
7. **剩余（不在本卡改，如实记录）**：① 选角场景均值仍比 ref05 亮（ours (83.6,48.7,20.6) vs ref (74.3,43.9,17.3)，p90 115 vs 90）——名册差异：参考 05 是 4 套不同装备（红金/蓝袍/黄绿/棕皮），我们是 5 席全 KINRIN 红金（`select_roster_outfit_preview`）；② 角色高光仍有 ~16% 像素 R 通道封顶（ref 3.8%）——自造灯组是单方向光、非原版未明的 VL 动态对象光照；③ 参考 07 左下香香助手气泡文字未实现（Helper_Msg.bin blocked，既有）。
8. **门禁**：`audit_arch_uv` 20/20 登记（raw=16、verified=19、`54_nanju_water00` default_unverified=1：三张参考 0 命中不可观测）；`prepare_creation_scene103_arch --check` PASS；三场景 check PASS；`run_tests` 185/0；`log_scan` 0；`audit_tooling` clean；`audit_data` matches；`retro` OK；`preflight` ready。

## 1. 证据（参考图直接匹配，脚本 `Saved/scratch/lxj787/`）

**方法**：对每个采样像素用固定源 `103.stm`（`prepare_creation_scene103_arch` 解析，28,803 tri）从相机打射线，取最近命中，按 4 种 UV 方向（raw / flip_u / flip_v / flip_u+v）在固定源贴图采样并乘 `103.vcl` 插值色（= 身份 Unlit 管线的显示值 tex×vcl），与 2026 基准参考对应像素比较。相机：选角用 LXJ-784 解值；建角用本节 §2 新解值；登录用 LXJ-773 tryD 值。

| 组 | 参考视图 | raw 中位 | flip_v 中位 | 判定 |
| --- | --- | --- | --- | --- |
| 103_floor00 | 选角 ref05 | **1.0** (frac<20 0.89) | 26.2 (0.41) | → raw |
| 103_wall01 | ref05；ref07 | **1.7** (0.98)；**4.2** (0.84) | 15.2 (0.62)；22.5 (0.45) | → raw |
| 103_wall02 | ref05；ref07 | **2.3** (0.97)；**0.9** | 9.6 (0.84)；4.2 | → raw |
| wall_inn_04 | ref05 | **5.8** (0.85) | 21.5 (0.48) | → raw |
| 103_floor01 | ref07；ref08 | **1.7** (0.90)；**1.7** | 23.1 (0.41)；24.7 | → raw |
| store_02 | 登录 ref01 低盒像素 (1181..1199,754)：ref (52,48,33)/(58,55,39)/(63,61,46) = raw (58,56,36)/(58,57,41)/(66,64,49)；flip_v (107,150,132)/(66,110,91) | 全扫 raw 更近 378 vs flip 299 | — | → raw |
| 103_daco00 | ref05 / ref07 / ref01 | 22.0 / 50.2 / 133.2 | **1.3** (0.96) / **8.7** / **47.7** | 保持 flip_v |
| 103_daco01 | ref05 / ref07 | 15.4 / 25.1 | **5.0** (0.76) / **10.8** | 保持 flip_v（verified） |
| sky_creation00 | ref01 y<330 | 更近 2964 | **3587** (中位 24.0 vs 29.7) + LXJ-574/575 | 保持 flip_v |
| 54_nanju_water00 | 三个参考 0 命中（总被遮挡） | — | — | 保持 flip_v default_unverified |

其余既有 raw 组（house00/door00/door01/bukkung_01/wall00/pillar00/pillar01/pillar02/light00/58_event_wall01）登录/选角/建角扫描 raw 仍最优，保留。

**修后参考=tex×vcl 的证明**（agree 像素，|ref−pred|<20）：选角 ref05 n=5366 中位 2.3 px、agree ratio [0.991,0.99,0.967]、bias [−0.6,−0.4,−0.4]；建角 ref07 n=5586 中位 2.8、agree ratio [0.998,0.996,1.004]、bias [−0.1,−0.2,0.0]；ref08 中位 3.0。→ 2026 参考的室内 arch 就是固定源 `tex×vcl` 字节（无雾、无色调曲线），LXJ-775/776 的身份管线本身正确，错的是 6 组 UV 方向。

## 2. 建角相机 SIFT+PnP（`Saved/scratch/lxj787/solve_cam.py`）

- 运行时投影实测：旧 pawn 未设 AspectRatioAxisConstraint override、`FieldOfView 44.39` 经 MaintainYFOV（BaseEngine.ini 默认）+ `CameraComponent AspectRatio 1.7778`（CameraComponent.h:81/89-90）→ 1440×900 有效水平 FOV 40.326°（`CameraStackTypes.cpp:326-329`）。用渲染 vs 预测一致度验证：ours(3432.67,−1376.95,188.33 / −69.04 / −8.724) 在 HFOV 44.39 下 mean|ours−pred|=24.0（1462 像素 830 agree），40.35 下 8.1（1317 agree）。
- SIFT：ref07↔LXJ780_packaged_charmake（掩码去顶/底条/右面板/助手气泡）438 匹配 → 393 反投 3D-2D；稳健 LS 迭代 8 轮：**162 内点（<4 px），内点中位 0.43 px**，解 eye (3426.68,−1475.14,150.78) yaw −66.120 pitch −5.896 hfov 44.947。ref08 同法 169 内点 0.39 px，eye (3426.62,−1475.14,150.69) yaw −66.114 pitch −5.928 hfov 44.959。两独立参考一致（≤0.1 cm、≤0.03°）。
- 方法校验：选角 ref05↔LXJ786_ship_arrival 用 LXJ-784 相机反投：584 内点 0.58 px，解回 (1857.86,−936.64,360.25) yaw −68.323 pitch −15.031 hfov 44.982 ≈ 已知值。
- 终值 C++/builder：eye (3426.65,−1475.14,150.73)、yaw −66.117、pitch −5.912、FieldOfView **44.953** + `bOverrideAspectRatioAxisConstraint=true` / `AspectRatio_MaintainXFOV`（PIE 读回：`cam=(3426.65,-1475.14,150.73) rot=(pitch -5.912, yaw -66.117) fov=44.953 override_aspect=True axis=MAINTAIN_XFOV constrain_aspect=False`）。
- 角色落点：SIFT 角色仿射（参考角色红/肤色掩码走廊内 156 匹配 → 49 内点，scale 1.020、rot −2.10°、shift crop (−11.9,−22.4)）把我们的地面根像素 (700.5,799.1) 映到 ref (716.3,782.5) → 解相机反投 z=0 → (3628.7,−1934.1,0)。新机位下 PIE 角色包围盒/可见轮廓与 ref07 对齐（`charmake787h_char_ours_left_ref_right.png`）。

## 3. 昼光/雾校准（`build_daylight`，逐档实测）

- 雾：density 0.004→0：arch bias (+0.02,+0.45,+3.06)→(−0.51,−1.33,−1.32)，bg corr 0.8626→0.9550。
- 角色（PIE 1440×900 HighResShot；角色盒 562..808×226..758 推断均值，背景扣除法；f=差异占比）：
  | 配置 | 角色均值 ours | ref | 比值 | 封顶像素 | 备注 |
  | --- | --- | --- | --- | --- | --- |
  | 原 rig（Sun 35/−42 7.5、阴影开、天光联动） | (52,36,28) | (144,107,83) | 0.35 | — | 室内被 arch 遮光，只吃蓝天光 |
  | Sun 45 / Sky 3.75（阴影开） | (99,92,92) | (137,101,77) | 0.72/0.92/1.20 | — | 蓝天光过强 → 发蓝 |
  | Sun 64 / Sky 1.25（阴影开） | (87,76,73) | (138,103,79) | 0.63/0.74/0.93 | — | 仍发蓝 |
  | 阴影关 Sun 7.5 | (84,59,43) | (143,107,83) | 0.59/0.55/0.52 | — | 色平衡对，偏暗 |
  | 阴影关 Sun 27.4 | (117.5,92.7,74.8) | (138.8,103,79.5) | 0.85/0.90/0.94 | — | 高光开始封顶 |
  | 阴影关 Sun 33 | (122,98,80) | (138,102,79) | 0.88/0.96/1.02 | 18% vs ref 3.7% | 高光过曝 |
  | Sun 朝相机 28 / 无大气 | (177.6,151.5,126.6) | (134.6,98.9,75.4) | 1.32/1.53/1.68 | 54% | 过强 |
  | 朝相机 9.0 | (154,118,86) | (136,101,78) | 1.13/1.17/1.11 | 27% | |
  | 朝相机 6.5 | (143.3,106.2,75.4) | (136.6,101.3,78.3) | 1.049/1.049/0.962 | 18% | |
  | **朝相机 6.0（终值）** | (140.2,103.1,72.7) | (136.7,101.4,78.5) | **1.026/1.017/0.926** | 16% vs 3.8% | p50/p90 50/109 vs 50/108 |
- 参考角色「平光」证据：ref07 角色盒 d>25 像素 p50 (136,87,61)/p90 (230,197,159) ≈ KINRIN 纹理字节 p50 (144,103,77)/p90 (219,180,160)；我们单一方向光在提亮后必然带来 N·L 方差（高光封顶 16% vs ref 3.8%）——如实记录，VL 动态对象受光机制未明。

## 4. 改动文件

- `Tools/prepare_creation_scene103_arch.py`：`RAW_UV_SLUGS` += `103_floor00, 103_floor01, 103_wall01, 103_wall02, wall_inn_04, store_02`（10→16）；头注释 LXJ-787 依据。
- `Assets/Map/scene103/103_arch_uv_orientation.json`：6 组改 raw/verified（参考证据数字）；daco00/daco01/sky 保持 flip_v/verified + LXJ-787 数字；54_nanju_water00 default_unverified 说明；note 更新。`Assets/Map/scene103/103_arch_colors.json` + 6 个 `creation_scene103_arch/*.gltf` 重生成。
- `Source/LingXuJie/LXJCharMakePawn.cpp`：构造函数 FieldOfView 44.953 + `bOverrideAspectRatioAxisConstraint=true` / `SetAspectRatioAxisConstraint(AspectRatio_MaintainXFOV)`；`ApplyCamera` 新机位/朝向/FOV；注释。
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`ALXJCharMakeGameMode::StartPlay` OrbitYaw −66.117 / OrbitPitch −5.912 + 注释（CharacterYaw 不变 −156.35）。
- `Tools/build_creation_scene.py`：`CHAR_SPOT (3628.7,-1934.1,0)`、`CHARMAKE_CAMERA_EYE/TARGET (3426.65,-1475.14,150.73)→(3829.4,-2384.7,47.7)`；`SUN_YAW/SUN_PITCH/SUN_INTENSITY=6.0/SKY_INTENSITY=1.25`；`build_daylight` 重写（Sun 朝相机无阴影不驱动大气、fog density 0、日志）；注释。
- `Tools/charmake_scene_check.py`：`SPOT (3628.7,-1934.1,0)` + 注释。
- 工程资产（不入库）：重导 `SM_LZ_103C_103_FLOOR00/FLOOR01/WALL01/WALL02/WALL_INN_04/STORE_02`；重建 `L_CharMake/L_CharSelect/L_Login.umap`；重烤 `Saved/Package/Shipping`。
- 文档：本报告、`Docs/SKILL-MAP-RECON.md`、`Docs/plans/replica-coverage.json` + `Docs/REPLICA-COVERAGE.md`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/tasks/LXJ-787.md`。

## 5. 验证（命令 + 实测）

```bash
py Tools/prepare_creation_scene103_arch.py --check
# CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records; gltfs 20; matches 103_arch.json)
py Tools/audit_arch_uv.py
# ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=16; verified=19; default_unverified=1)
bash Tools/uepy.sh Saved/scratch/lxj787/reimport_six.py      # 6 个 SM_LZ_103C_* 重导 PASS（--reimport-arch）
bash Tools/uepy.sh Saved/scratch/lxj787/build_charmake_run.py # CHARMAKE_SCENE_BUILD: PASS (arch=20/20 props=36/36 ... preview=True problems=0)
bash Tools/uepy.sh Tools/build_select_scene.py               # SELECT_SCENE_BUILD: PASS (arch=20/20 ... camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/build_login_scene.py                # LOGIN_SCENE_BUILD: PASS (... weather=1 foreground=1 saved=True problems=0)
bash Tools/uepy.sh Tools/select_scene_check.py               # SELECT_SCENE: PASS failures=0 | ... lights=4 actors=62
bash Tools/uepy.sh Tools/charmake_scene_check.py             # CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/login_scene_check.py                # LOGIN_SCENE: PASS failures=0 (注：编辑器刚重启后第一次跑曾误报 T_LoginForegroundRef 32x32 占位，立即重跑 PASS)
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1   # Live coding succeeded
py Tools/editor_restart.py --action close --reason "LXJ-787 disk build ..."   # （保存内容模态框：Tab→不保存→Enter）
bash Tools/build_all.sh --skip-level                         # Result: Succeeded (module 02:11:04)
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0, Executable 165.3 MB
py Tools/check_package_freshness.py                          # PACKAGE FRESH (by 6.1 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart ; Tools/SetupLayout.ps1 ; lxj745_restore ; reset_view
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj787_pie_charmake.py  # LXJ787_CHARMAKE_SHOT OK 1810436 bytes；saves bd71c988/ff9f6547 不变
PYTHONPATH=Saved/scratch/pylibs312 py -X utf8 Saved/scratch/lxj787_ship_center.py  # 真启动：LXJ787_ship_select/charmake/charmake_female.png 1440x900；saves restored==backup
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785/sift_cmp.py Saved/Screenshots/LXJ787_ship_select.png
# matches=1793 inliers=1581 scale=0.9932 rot=-0.01 deg median_res=0.33 px p90=1.01 px
# charmake ship vs ref07 SIFT: matches=2141 inliers=1630 scale=1.0005 rot=0.03 deg shift=(-0.1,-0.6) median_res=0.68 px p90=1.26 px
bash Tools/run_tests.sh               # completed=185 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh                # RESULT: 0 problem(s) worth reading
bash Tools/audit_tooling.sh           # RESULT: clean
py Tools/audit_data.py                # skill doc : matches FIXED_PAYLOAD_17
py Tools/retro.py check               # RESULT: OK
py Tools/preflight.py                 # PREFLIGHT: ready
```

**参考对照汇总**（1440×900，掩码：顶/底条 + 面板 + 助手气泡）：
| 项 | 改前 | 改后 | 参考 |
| --- | --- | --- | --- |
| 建角男 掩码相关 / meanabs | 0.2880 / 31.1 | **0.7309 / 11.7** | — |
| 建角女 掩码相关 / meanabs | — | **0.7328 / 11.5** | — |
| 建角男 均值 RGB | (75.9,45.6,23.7) | (88.9,52.8,23.7) | (85.9,51.4,24.1) |
| 建角男 p50/p90 | 43/88 | 50/115 | 50/108 |
| 选角 掩码相关 / meanabs | 0.5155 / 19.5 | **0.6793 / 13.7** | — |
| 选角 均值 RGB | (66.3,38.7,20.5) | (83.6,48.7,20.6) | (74.3,43.9,17.3)（4 套不同装备名册） |
| 选角 SIFT 内点 / 中位 | 759 / 0.34 px | **1581 / 0.33 px** | — |
| 建角 SIFT ship↔ref07 | — | 1630 内点 / 0.68 px / shift (−0.1,−0.6) px | — |
| 底条左下白字（3 张） | 0 | 0 | — |

## 6. 归属 / 盲区

- **原版事实**：固定源 `103.stm/103.vcl/103_*.dds`（20 组纹理、28,803 tri）、2026 基准参考 01/05/07/08 像素；参考 arch = tex×vcl（agree ratio 0.99–1.00）；参考角色像素分布 ≈ KINRIN 贴图字节（平光）。
- **测量/推断**：UV 方向 4 向扫描；SIFT+PnP 相机解（ref07/ref08 独立一致；select 复核）；CHAR_SPOT 由角色仿射+地面反投影；雾蓝偏与日光遮挡归因（PIE 逐档）；角色光照强度 6.0 lux 为自造灯组按参考像素校准。
- **新客户端自定义**：`RAW_UV_SLUGS` 16 组表、MaintainXFOV 钉法（同登录/选角相机）、昼光单方向无阴影无大气联动灯组、fog density 0、CHAR_SPOT。
- **盲区**：① 参考相机解的 FOV/距离存在折中（三处 hfov 44.95–44.98 一致支持解值），但单视反解不能完全排除小量耦合；② ref07/08 内点只占 SIFT 匹配 162–169/393（其余被角色/道具/前景栏杆遮挡或误配）；③ `54_nanju_water00` 三参考 0 命中未验证；④ 角色受光机制（VL 动态对象）无固定源证据，自造灯组只能匹配均值与分布，高光封顶 16% vs ref 3.8%，色相 B 通道偏低 7%；⑤ 选角场景角色为 5 席全 KINRIN（名册/装备数据差异，`select_roster_outfit_preview`）；⑥ 参考 07 助手气泡文字未实现（既有 blocked）；⑦ 只验 1440×900、默认体型/默认外观/默认男女预览；未运行原客户端。
