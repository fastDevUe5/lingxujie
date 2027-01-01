# LXJ-784 · 选角多角色精准复刻：seat4 盘腿家族 m257→m258→m001/256 + 选角相机 PnP 反解 + 底条去左下白字

> 原资产修改：`否`（只读固定源 CN2025 `Character.pak` 的 `m001/m256/m257/m258`、`w001/w256/w257/w258` `.anm`（`Tools/prepare_seated_anims.py` 提取）与 `man.chx`/`woman.chx`；只读工程内 103 几何 glTF `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`；只改工程 Source/Tools/Docs 与 Content 导入动画资产 `SeatedMalem{257,258,001,256}`/`SeatedFemalew{257,258,001,256}`）
> 日期：2027-01-01　触发：owner「继续精准复刻多角色相关的功能，目前好像还是没对，盘腿坐地目前还是不对，请依据逆向不靠猜。还有其它两个问题也提一下，1.视口和镜头是否也与原作有偏离，2.最下方区域最左边有白色字母的部分。」
> 任务卡：`Docs/tasks/LXJ-784.md`；相关：LXJ-602/606/770/781/782/783（选角五席/状态机/朝向/相机）。

## 0. 结论（三件都是真问题，全部按逆向证据修）

1. **盘腿坐地（seat4）还是不对——LXJ-783 选的 m041 是错的**。m041 是「单膝抬起、一手搭膝一手撑地」的 40/41/42 坐姿族，不是参考里的盘腿。固定源里**唯一完整连续的四段家族**是
   `m257/w257`（Before，盘腿直立、双手搭膝循环）→ `m258/w258`（After，坐→站）→ `m001/w001`（AfterStop，默认站立待机循环）→ `m256/w256`（Back，站→坐）。
   连续性（all_male/all_female.gltf）：女 `w257→w258` 0.00°、`w258→w001` 0.02°/0.00 cm、`w001→w256` 0.02°/0.00 cm、`w256→w257` 0.00°；男 `m257→m258` 0.02°、`m258→m001` 0.29°/0.12 cm、`m001→m256` 0.29°/0.12 cm、`m256→m257` 0.02°。对照：`m258→m002` 27.5°（女 `w258→w002` 41.7°）、`m041→m002` 66.4°。姿态拟合（真相机，参考 05/orig5 关键点）：`m257` RMS **9.54 px** vs `m037` 10.97、`m041` 13.75；双手间距 63 cm 搭膝（m037 25 cm 合于腹前，m041 81 cm 单膝）。ref06 选中站立姿态：`m001`/`m258` 末帧 RMS 10.33/10.34 vs `m002` 11.64。LUNA Motion.h 的 `256/257/258 = Society_Sit_Start/Sit_Ing/Stand`、`1 = Peace_Standard` 与墨香数据一致。
2. **视口/镜头确实偏离原作（回答「是否偏离」）**。当前选角相机 `(1920,-1013,420) → (2237.4,-1894.9,71.4)`、yaw -70.21°、pitch -20.44°、FieldOfView 50（经 16:9 AspectRatio 的 MaintainYFOV 理解为垂直 29.36°，16:10 下等效 HFOV 45.53°）是 LXJ-589 肉眼候选。用 orig5_1440x900.png 对固定源 103 几何做 SIFT + 射线求交 + PnP 反解（512 对匹配 → 315 内点，中位重投影 ~0.4–1 px）：
   **eye (1857.5,-935.3,359.9)，yaw -68.33°，pitch -15.00°，垂直 FOV 28.92°（1434×894 客户区 HFOV 44.95°；1440×900 下 44.84°）**。旧机位偏 1.1 m、俯角多 5.4°、yaw 偏 1.9°，混合图上书架/楼梯/柱子重影 25–70 px。已替换并锁定 MaintainXFOV（同 login LXJ-771/773）；修正后 Shipping 对 orig5 SIFT 残差中位 0.35 px。
3. **最下方最左边的白色字母** = 底条把**徽标贴图** `T_LoginBarBottomLogo` 整宽平铺，tile 原点 -816 时贴图右缘（eyasoft 字样尾巴，贴图 x 816..826）卷到屏幕 x 0..10（白像素 x0..10 / y842..867，132 px；login/char-make/select 三屏都有，LXJ-777 引入）。原作合成（orig5/参考 01/05/07 实测）：纯底纹 `T_LoginBarBottom` 整宽平铺（左缘 0..208 匹配纯底纹 816..1024，无白）+ 徽标 `T_LoginBarBottomLogo` 1:1 居中（白列 423..523 / 793..1034 = 贴图白列 214..315 / 585..826 + 208）。已按此改三屏。

## 1. 逆向证据

### 1.1 seat4 动作家族（固定源数据）

脚本：`Saved/scratch/lxj784/families.py`（全 221 条男动作端帧→首帧连续性矩阵）、`continuity.py`/`continuity2.py`/`continuity3.py`、`find_stand.py`、`seatfit_all.py`/`seatfit_modes.py`/`simfit_true.py`。

- 4 个已知 Sel 家族（290-305）每段衔接 0.0°——「Sel 家族=首尾严格连续的四段」是数据里的硬结构。seat4 只有 `256-258 + 001` 满足：`m257→m258→m001→m256→m257` 闭环（男 0.02/0.29/0.29/0.02°，女 0.00/0.02/0.02/0.00°）。
- 全库里别的低姿态循环：`m037/m039`（37/38/39 家族本体，`m036→m037→m038→m036` 0.04–0.74°）低头合手；`m041`（40/41/42 家族，`m040` 与 `m041/m042` 不闭合：m040 末→m041 首 9.6°、m042 末→m327 首 0.73°）单膝抬起——都不是参考 05/orig5 的姿态。
- `m001/w001` 是 Peace_Standard 站立待机（60 帧 2.0 s 自闭环 0.01°）；`m258/w258` 末帧 = `m001/w001` 首帧（女 0.02°/0.00 cm，男 0.29°/0.12 cm），`m001/w001` 末帧 = `m256/w256` 首帧同值。
- 姿态几何（`seatfit_all.py`/`seatfit_modes.py`，真相机 + LXJ-606 关键点（LXJ604 坐标 → orig5 −24y → 客户区 −3/−6））：
  m257 自由 3D 拟合 pos (2240.2,-1958.6,101.1) yaw 195.3–196.0 frame 54–55 scale 0.87–0.91 RMS 9.54 px；m037 RMS 10.97；m041 RMS 13.75。
  ref06 站立：m001 f47 RMS 10.33、m258 f64 10.34、m002 f8.3 11.64。
- 参考 05/orig5 中央角色=盘腿坐地、上身直立、双手搭膝（放大 `Saved/scratch/lxj784/cmp_ref_orig_vs_m257.png`、叠加 `ov_m257.png` vs `ov_m037.png`/`ov_m041.png`）。

### 1.2 选角相机（PnP 反解）

脚本：`Saved/scratch/lxj784/sift_match.py`、`pnp.py`、`solve_cam.py`、`render103.py`、`camfit.py`。

- 输入：`orig5_1440x900.png`（2026 基准，= 参考 05 同图，`orig5[y,x]=ref05[y+21,x]` 差 0.12；客户区 (3,6)-(1437,900) = 1434×894）；我方 `LXJ783_ship_arrival.png`（旧机位渲染）；103 几何 = `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf` 9 个室内组（40,553 顶点 / 25,175 三角）。
- SIFT 512 对好匹配 → 用旧机位（等效 HFOV 45.53，已由合成 vs 实拍图核对；FieldOfView 50 经 16:9 AspectRatio 的 MaintainYFOV 路径=垂直 29.36°）射线求交得 3D 点 → PnP 6 参数（eye xyz/yaw/pitch/hfov）稳健最小二乘 + 内点迭代：**315/512 内点，中位重投影 0.4→1.05 px，解 eye=(1857.51,-935.32,359.93) yaw=-68.33° pitch=-15.00° hfov=44.95°@1434×894（垂直 28.92°；16:10 等效 HFOV 44.84°）**。
- 视觉复核：解相机合成投影 50% 叠 orig5（`Saved/scratch/lxj784/synth_origcam_blend.png`）房间全部对齐；旧机位合成叠 ship（`synth_effective_fov_blend.png`）与叠 orig5（`synth_vs_orig_blend.png`）明显重影。
- 旧机位（LXJ-589 W1）与新机位对比：eye Δ=(62.5,-77.7,60.1) cm；yaw +1.88°；pitch +5.44°（旧机位俯得更多）；垂直 FOV 29.36 vs 28.92。

### 1.3 底条（左下白字）

脚本/证据：`Saved/scratch/lxj784/render103.py` 旁边的一次性测量（orig5/参考 01/07 的白列与纯底纹匹配）：
- orig5：条带白像素 x 组 (423,523)/(793,1034)（= 徽标贴图白 214..315/585..826 + 208）；顶条中心 0.0 差、左右缘 0.99 差（单贴图平铺 tile 原点 -816）；底条左缘 0..208 匹配纯底纹 816..1024（差 5.62 vs 徽标尾 7.31），无白。
- 参考 01（登录）与 07（建角）同构：01 白列 425..659/795..1043 区域含页面文字，底条徽标位置同；07 白列 (422,522)/(792,1033)。
- 我方三屏（LXJ783_ship_arrival / LXJ780_packaged_charmake / LXJ777_packaged_login）：白组 (0,10)/(423,523)/(793,1034)——多出来的 (0,10) 即徽标贴图右缘卷出的 eyasoft 尾。

## 2. 改动

- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SELECT_SEAT_SPECS[4]` 四段 `041/042/002/040` → `257/258/001/256`；seat4 位置 (2200,-1930)→(2240,-1960)；`SelectSeatActorZ` 地席 `男 105/女 107` → `男 101.3/女 111.5`（m257/w257 网格底界 1.013/1.115 m，m001/w001 站立 1.001/1.022 m：女站起浮 9.3 cm 属固定源 w 家族根部偏移）；五席 yaw offset 重拟：seat0 98.9→102.1、seat1 -7.9→-9.8、seat2 168.7→170.7、seat3 275.4/29.4→281.6/35.6、seat4 -9.5→-3.4（基准 yaw 用新相机位置）；注释同步。
- `Source/LingXuJie/LXJSelectWidget.cpp` / `LXJLoginWidget.cpp` / `LXJCreationWidget.cpp`：底条改「`T_LoginBarBottom` 纯底纹整宽平铺 `LoginBarBottomTile` + `T_LoginBarBottomLogo` 1:1 居中非平铺 `LoginBarBottom`（anchor (0.5,1)、alignment (0.5,1)、pos (0,0)、1024×128）」；LoginWidget `RunPanelCheck` 同步断言；CreationWidget 新增 `MakeBarLogoImage` 与 Required 名单。
- `Tools/prepare_seated_anims.py`：MALE_CLIPS +m001/m256/m257/m258、FEMALE_CLIPS +w001/w256/w257/w258（共 53 clip；保留旧候选），docstring 记录家族证据。
- `Tools/build_seated_anims.py`：EXPECTED 45→53；`Tools/build_seated_anims.sh` 期望 expected=53。
- `Tools/build_creation_scene.py`：`SELECT_CAMERA_FOV` 50→44.84；`CAMERA_EYE=(1857.5,-935.3,359.9)`、`CAMERA_TARGET=(2214.2,-1833.0,101.1)`（yaw -68.33 / pitch -15.00）；`build_select_camera()` 加 `override_aspect_ratio_axis_constraint=True` + `MaintainXFOV`。
- `Tools/select_scene_check.py`：相机期望同步 + MaintainXFOV 断言。
- `Docs/SKILL-MAP-RECON.md` 选角段、覆盖矩阵 `M0.SELECT.SCENE` evidence、本报告、卡 LXJ-784、retro 新条。

## 3. 验证（命令 + 实测）

```bash
py Tools/prepare_seated_anims.py
# SEATED_ANIMS extracted 53 clip(s) from Saved/CharacterExtraction/.../Character.pak ... SEATED_ANIMS: PASS
bash Tools/build_seated_anims.sh
# SEATED_IMPORT: PASS expected=53 missing=[] wrong_skeleton=[]  (SeatedMalem257/258/001/256 len 2.17/2.17/2.00/2.17; 女 2.00/2.00/2.00/2.17)
bash Tools/build_all.sh --skip-level
# Result: Succeeded (module 23:03:39)
bash Tools/uepy.sh Tools/build_select_scene.py
# select camera SelectSceneCamera at (1857.5, -935.3, 359.9) yaw -68.33 pitch -15.00 fov 44.84 maintain_xfov auto_activate=True
# SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0 | ... INFO anim=11/11 static=25/25 prop_ok=36 mesh_ok=1/1 skel_mesh_ok=7/7 pp=6/6
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj784_pie_center.py 1   # 女
# arrival5 SELECT_CHAR: PASS seats=5 roster=5 actors=15 names=云娘,甲士,青衫客,陈掌柜,女戊
#   seat4 女戊 clip=SeatedFemalew257 -> after_mid w258 -> after_done w001 -> back_mid w256 -> back_done w257
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj784_pie_center.py 0   # 男
#   seat4 男戊 clip=SeatedMalem257 -> m258 -> m001 -> m256 -> m257
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj784_panel_checks.py
# LOGIN_PANEL: PASS failures=0 ; SELECT_PANEL: PASS failures=0 ; CHARMAKE_PANEL: PASS failures=0
bash Tools/run_tests.sh
# completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping
# exit 0, 165.3 MB
py Tools/check_package_freshness.py
# PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 6.3 min) ; INTEGRITY ... (ok)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj784_ship_center.py
# LXJ784_ship_arrival.png / _row5_mid / _row5_done / _row1_mid / _row1_done.png (1440x900)
bash Tools/log_scan.sh      # RESULT: 0
py Tools/preflight.py       # PREFLIGHT: ready
py Tools/replica_coverage.py --check   # REPLICA_COVERAGE: PASS units=40
bash Tools/audit_tooling.sh # RESULT: clean
py Tools/audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
```

- **画面/几何复核（数值）**：
  - PIE（女/男）截图 vs orig5 SIFT：840 内点，scale 0.9967、rot 0.00°、shift (-1.6,-9.0)（PIE 窗口 1442×908 与 orig 1434×894 的纵横比差所致），内点残差中位 0.60 px。
  - Shipping `LXJ784_ship_arrival.png` vs orig5：696 内点，scale 0.9932（=1434×894→1440×900 的比例）、rot -0.01°、shift (4.7,6.5)，中位 0.35 px。
  - Shipping `LXJ784_ship_row5_done.png` vs 参考 06（选中态）：813 内点，scale 0.9983、shift (1.3,1.0)，站立角色同框重合（`Saved/scratch/lxj784/bl_ref06_vs_ship_row5done.png`）。
  - 逐席 50% 叠图 `Saved/scratch/lxj784/bl_s0_left/s1_front/s2_right/s3_pillar/s4_center.png`：五席角色与 orig5 重合（体型差来自参考角色 Build/Height 为 owner 名册数据）。
- **白字**：Shipping 5 张图 bottom-left 白像素 = 0；底条白列 = (423,523)/(793,1034) 与 orig5 完全一致。
- 截图：`Saved/Screenshots/LXJ784_pie_center_male.png` / `LXJ784_pie_center_female.png` / `LXJ784_pie_center_*_backdone.png` / `LXJ784_ship_*.png`；对照 `Saved/scratch/lxj784/{blend_pie_vs_orig5,blend_ref06_vs_ship_row5done,synth_origcam_blend}.png`。

## 4. 归属与盲区

- **原版事实（只读）**：固定源 256/257/258/001（女 w）动作及其端首帧连续性；man.chx 槽位；103 几何（原版 Map.pak 共享条目）；orig5/参考 01/05/06/07 像素（2026 基准）；2026 版与 CN2025 `man.chx`/`woman.chx` 逐字节一致（LXJ-748：共享 17,752 条全等）。
- **导入器推断**：由连续四段结构 + 参考姿态拟合 + ref06 站立拟合判定 seat4 家族 = 257/258/001/256；相机 PnP 解（SIFT+射线求交+稳健 LS）；五席 yaw 在真相机下重拟；seat4 站位 (2240,-1960)。
- **新客户端自定义**：`SelectSeatActorZ` 地席常量 101.3/111.5（按导出网格底界，不是原版公式）；五席位置里 seat0-2 锚定 103 凳（Box66685/66680/66677），seat3/seat4 为参考反推；底条两图层 UMG 结构。
- **盲区**：相机 PnP 有 ±1–2 px / ±0.2° 量级误差（SIFT 内点中位 0.4–1 px）；参考名册角色 Build/Height 未知，五席拟合自由 scale 0.87–1.05（结论是 yaw/位置，不是体型）；seat3 标注噪声大（RMS 20 px，yaw ±数度）；循环相位未定；女 w001 站立比 w257 根部高 9.3 cm 是固定源数据本身（未改动）；参考 07 建角底条 y 位置与 orig5 差约 2 px（未改）；其它宽高比（非 1440×900）下相机行为未验（MaintainXFOV 固定水平 FOV）；未运行原客户端。

## 5. Shipping 重烤 + 真启动

- 关编辑器（`py Tools/editor_restart.py --action close --reason "package Shipping after LXJ-784 ..."`）→ `Tools/Package.ps1 -Config Shipping` exit 0（165.3 MB）→ `check_package_freshness.py` → `PACKAGE FRESH (by 6.3 min)` + `INTEGRITY ok` → `Saved/scratch/lxj784_ship_center.py` 真启动打包客户端（1440×900，owner 5 人名册）：`LXJ784_ship_arrival.png`（新机位与 orig5 对齐、中央席 m257 盘腿直立双手搭膝、底条无左下白字）→ 点行5 `row5_mid/done`（m258 起身 → m001 站立待机）→ 点行1 `row1_mid/done`（中央 m256 坐下 → m257）。
- 编辑器重启（pid 见 Status）+ `SetupLayout` + `lxj745_restore` + `reset_view`（L_Character，默认视角 8950,-6200,3900 yaw 0 pitch -2）。
